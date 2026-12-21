"""
AutoPrevias — la onda «viva» (v7.2).

  · `BeatItem`          — la onda late alrededor del cabezal con el bombo mientras suena (se dibuja solo ese trocito).
  · `WaveShot`          — foto de la onda para que el zoom vaya a 120 fps.
  · `HoverTime`         — línea fina y burbuja con el minuto exacto (y la parte del tema) al pasar el ratón.
  · `place_labels(...)` — reparte las etiquetas de los cortes para que no se pisen: hasta tres alturas, texto corto si
                          no cabe el largo y, si aún chocan, se apartan lo justo. Función pura (se prueba sin ventana).
"""
from __future__ import annotations

import numpy as np

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPolygonF

import pyqtgraph as pg


def fmt_clock(t: float) -> str:
    """Segundos → «3:42.5» (minutos:segundos.décimas; con horas si hacen falta)."""
    t = max(0.0, float(t))
    tenths = int(round(t * 10))
    s, d = divmod(tenths, 10)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}.{d}" if h else f"{m}:{s:02d}.{d}"


def fmt_len(sec: float) -> str:
    """Duración corta para las etiquetas: «24 s» o «2:01»."""
    sec = max(0.0, float(sec))
    if sec < 60:
        return f"{sec:.1f}".rstrip("0").rstrip(".") + "s"
    s = int(round(sec))
    return f"{s // 60}:{s % 60:02d}"


def place_labels(items: list, width: float, rows: int, gap: float = 6.0) -> list:
    """`items` = [(centro_px, [ancho_largo, ancho_corto…])] → [(x_px, fila, variante) | None] en el mismo orden.
    `None` = no cabe en ningún sitio (se queda sin etiqueta antes que pisar a otra)."""
    rows = max(1, int(rows))
    used: list[list[tuple]] = [[] for _ in range(rows)]
    out: list = [None] * len(items)

    def _clamp(c, w):
        return min(max(c, w / 2 + 2), max(w / 2 + 2, width - w / 2 - 2))

    def _free(row, x, w):
        a, b = x - w / 2, x + w / 2
        return all(b + gap <= u0 or a >= u1 + gap for u0, u1 in used[row])

    def _nearest(row, c, w):
        """Hueco libre más cercano a `c` en esa fila (o None)."""
        cands = [c]
        for u0, u1 in used[row]:
            cands += [u0 - gap - w / 2, u1 + gap + w / 2]
        best = None
        for x in cands:
            if x - w / 2 < 1 or x + w / 2 > width - 1 or not _free(row, x, w):
                continue
            if best is None or abs(x - c) < abs(best - c):
                best = x
        return best

    for i in sorted(range(len(items)), key=lambda k: items[k][0]):
        c, widths = items[i]
        pick = None
        for v, w in enumerate(widths):                       # 1) en su sitio: primera fila libre, primero el texto largo
            x = _clamp(c, w)
            row = next((r for r in range(rows) if _free(r, x, w)), None)
            if row is not None:
                pick = (x, row, v, w)
                break
        if pick is None:                                     # 2) apartándose lo mínimo, con el texto más corto
            v, w = len(widths) - 1, widths[-1]
            best = None
            for r in range(rows):
                x = _nearest(r, _clamp(c, w), w)
                if x is not None and (best is None or abs(x - c) < abs(best[0] - c)):
                    best = (x, r)
            if best is not None:
                pick = (best[0], best[1], v, w)
        if pick is not None:
            x, row, v, w = pick
            used[row].append((x - w / 2, x + w / 2))
            out[i] = (x, row, v)
    return out


class WaveShot(pg.GraphicsObject):
    """Foto de la onda que se enseña SOLO mientras dura el zoom: dibujar la onda de verdad en cada fotograma costaba ~9 ms
    (un contorno de miles de puntos) y la foto escalada, menos de 1 ms. Al terminar vuelve la onda nítida."""

    def __init__(self):
        super().__init__()
        self._pix, self._rect = None, QRectF()
        self.setAcceptedMouseButtons(Qt.NoButton)

    def shoot(self, rms, dur: float, brush, x0: float, x1: float, height: int, width: int):
        """Dibuja el tramo [x0, x1] de la onda en una foto de `width` × `height` píxeles (con numpy: ~3 ms)."""
        from PySide6.QtGui import QImage, QPixmap
        self.prepareGeometryChange()
        w, h = max(8, int(width)), max(8, int(height))
        rms = np.abs(np.asarray(rms, dtype=np.float32))
        top = max(1e-6, float(rms.max()))
        # una columna con el degradado de la onda (va de pico a pico, como en la onda de verdad)
        col = QImage(1, h, QImage.Format_ARGB32_Premultiplied)
        col.fill(Qt.transparent)
        p = QPainter(col)
        p.fillRect(QRectF(0, h * (1.15 - top) / 2.3, 1, h * 2 * top / 2.3), brush)
        p.end()
        column = np.frombuffer(col.constBits(), dtype=np.uint32).reshape(h, -1)[:, :1]
        amp = np.interp(np.linspace(x0, x1, w), np.linspace(0.0, dur, len(rms)), rms)
        y = np.abs(np.linspace(-1.15, 1.15, h, dtype=np.float32))[:, None]
        img = np.where(y <= amp[None, :].astype(np.float32), column, np.uint32(0)).astype(np.uint32)
        q = QImage(img.tobytes(), w, h, 4 * w, QImage.Format_ARGB32_Premultiplied)
        self._pix, self._rect = QPixmap.fromImage(q), QRectF(x0, -1.15, x1 - x0, 2.3)
        self.update()

    def boundingRect(self) -> QRectF:
        return self._rect

    def paint(self, p: QPainter, *_):
        if self._pix is not None:
            p.drawPixmap(self._rect, self._pix, QRectF(self._pix.rect()))       # (la onda es simétrica: da igual el eje Y)


class BeatItem(pg.GraphicsObject):
    """Un trozo de la onda, junto al cabezal, que crece y se enciende con cada golpe. Solo se repinta ese trozo."""
    POINTS = 72

    def __init__(self):
        super().__init__()
        self._rms = None
        self._dur = 0.0
        self._t = 0.0
        self._half = 1.0
        self._k = 0.0
        self.color = (255, 84, 106)
        self.setZValue(5)
        self.setAcceptedMouseButtons(Qt.NoButton)

    def set_wave(self, rms, dur: float, color=(255, 84, 106)):
        self.prepareGeometryChange()
        self._rms = np.asarray(rms, dtype=float) if rms is not None and len(rms) else None
        self._dur = float(dur)
        self.color = tuple(color)
        self._k = 0.0
        self.update()

    def set_beat(self, t: float, k: float, half: float):
        """Cabezal en `t`, fuerza del golpe `k` (0..1), medio ancho `half` en segundos."""
        k = 0.0 if k < 0.02 else min(1.0, float(k))
        if k == 0.0 and self._k == 0.0:
            return
        if abs(k - self._k) < 0.015 and abs(t - self._t) < half * 0.01:
            return
        self.prepareGeometryChange()
        self._t, self._k, self._half = float(t), k, max(1e-3, float(half))
        self.update()

    def boundingRect(self) -> QRectF:
        return QRectF(self._t - self._half, -1.15, 2 * self._half, 2.3)

    def paint(self, p: QPainter, *_):
        if self._rms is None or self._k <= 0.0 or self._dur <= 0:
            return
        xs = np.linspace(self._t - self._half, self._t + self._half, self.POINTS)
        amp = np.interp(xs, np.linspace(0.0, self._dur, len(self._rms)), self._rms, left=0.0, right=0.0)
        fall = np.clip(1.0 - np.abs(xs - self._t) / self._half, 0.0, 1.0) ** 1.6
        amp = np.minimum(1.12, amp * (1.0 + 0.34 * self._k * fall))
        pts = [QPointF(x, y) for x, y in zip(xs, amp)] + [QPointF(x, -y) for x, y in zip(xs[::-1], amp[::-1])]
        g = QLinearGradient(self._t - self._half, 0, self._t + self._half, 0)
        r, gg, b = self.color
        g.setColorAt(0.0, QColor(r, gg, b, 0))
        g.setColorAt(0.36, QColor(r, gg, b, int(90 * self._k)))
        g.setColorAt(0.5, QColor(255, 226, 230, int(215 * self._k)))
        g.setColorAt(0.64, QColor(r, gg, b, int(90 * self._k)))
        g.setColorAt(1.0, QColor(r, gg, b, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawPolygon(QPolygonF(pts))


class HoverTime:
    """Línea y burbuja con el minuto exacto bajo el ratón. `section_at(t)` da (nombre, color) de esa parte del tema."""

    def __init__(self, plot, section_at):
        self.plot = plot
        self.section_at = section_at
        self.line = pg.InfiniteLine(pos=0, angle=90, movable=False,
                                    pen=pg.mkPen(color=(255, 255, 255, 95), width=1, style=Qt.DashLine))
        self.line.setZValue(16)
        self.label = pg.TextItem(html="", anchor=(0.5, 1.0))
        self.label.setZValue(30)
        self._txt = ""
        self.hide()

    def items(self):
        return (self.line, self.label)

    def visible(self) -> bool:
        return self.line.isVisible()

    def hide(self):
        self.line.setVisible(False)
        self.label.setVisible(False)

    def show_at(self, t: float):
        name, color = self.section_at(t)
        txt = (f"<div style='background:rgba(10,11,15,0.94); border:1px solid {color}; color:#ffffff; font-size:9pt;"
               f" font-weight:800; padding:2px 8px;'>&nbsp;{fmt_clock(t)}"
               + (f"&nbsp;·&nbsp;<span style='color:{color};'>{name}</span>" if name else "") + "&nbsp;</div>")
        if txt != self._txt:
            self._txt = txt
            self.label.setHtml(txt)
        vb = self.plot.getViewBox()
        (x0, x1), (y0, y1) = vb.viewRange()
        w = max(1.0, vb.width())
        half = (self.label.boundingRect().width() / 2 + 3) * (x1 - x0) / w
        self.line.setValue(t)
        self.label.setPos(min(max(t, x0 + half), max(x0 + half, x1 - half)), y0 + (y1 - y0) * 0.02)
        self.line.setVisible(True)
        self.label.setVisible(True)
