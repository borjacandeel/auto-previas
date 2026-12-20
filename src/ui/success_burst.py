"""
AutoPrevias — Animación de «¡Previa lista!» al terminar de exportar (v7.0.0), con motion graphics a ≥120 fps.

Un disco carmesí entra con rebote, se dibuja el ✓, sale una onda expansiva y un estallido de partículas, y todo se
desvanece en ~1,3 s. Va movida por el reloj de fotogramas (`frameclock`) y su fase depende del TIEMPO, no de los
fotogramas: si el equipo va justo, se salta fotogramas pero dura lo mismo.

Para no repintar lo que hay debajo (la onda, el reproductor…) en cada fotograma, la capa es OPACA: al empezar hace una
foto de la zona de la ventana que tapa y en cada fotograma pinta esa foto + la animación. No recibe clics.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

DURATION = 1.30         # s
SIZE = 300              # px lógicos de la zona animada
N_PARTICLES = 16


def _clamp(v: float) -> float:
    return 0.0 if v < 0 else 1.0 if v > 1 else v


def _seg(t: float, a: float, b: float) -> float:
    return _clamp((t - a) / (b - a)) if b > a else float(t >= b)


def _out_cubic(x: float) -> float:
    return 1 - (1 - x) ** 3


def _out_quint(x: float) -> float:
    return 1 - (1 - x) ** 5


def _out_back(x: float, s: float = 1.9) -> float:
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


class SuccessBurst(QWidget):
    def __init__(self, host: QWidget):
        super().__init__(host)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        size = min(SIZE, host.width(), host.height())
        r = QRect(0, 0, size, size)
        r.moveCenter(host.rect().center())
        r.translate(0, -int(host.height() * 0.04))
        self.setGeometry(r)
        self._under = host.grab(r)                          # lo que hay debajo, una sola vez
        self._t0 = None
        self._t = 0.0
        self._done = False

    # ── reloj ──────────────────────────────────────────────────────────────────────────────────────
    def start(self) -> bool:
        from src.ui import frameclock as _fc
        c = _fc.clock()
        if c is None:
            return False
        self.show()
        self.raise_()
        c.subscribe(self._tick, self)
        return True

    def _tick(self, ms: int) -> None:
        if self._t0 is None:
            self._t0 = ms
        self._t = (ms - self._t0) / 1000.0
        if self._t >= DURATION:
            self.finish()
            return
        self.update()

    def finish(self) -> None:
        if self._done:
            return
        self._done = True
        from src.ui import frameclock as _fc
        c = _fc.clock()
        if c is not None:
            c.unsubscribe(self._tick)
        self.hide()
        self.deleteLater()

    # ── dibujo ─────────────────────────────────────────────────────────────────────────────────────
    def paintEvent(self, _e):
        p = QPainter(self)
        p.drawPixmap(0, 0, self._under)
        self.paint_frame(p, self._t)
        p.end()

    def paint_frame(self, p: QPainter, t: float) -> None:
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        c = QPointF(w / 2, h / 2)
        out = 1.0 - _out_cubic(_seg(t, 0.98, DURATION))        # desvanecido final
        if out <= 0:
            return
        base_r = min(w, h) * 0.16
        # halo de fondo
        hal = _out_cubic(_seg(t, 0.0, 0.4))
        if hal > 0:
            g = QRadialGradient(c, base_r * 2.6)
            col = QColor(255, 30, 56)
            col.setAlphaF(0.30 * hal * out)
            g.setColorAt(0.0, col)
            col2 = QColor(255, 30, 56)
            col2.setAlphaF(0.0)
            g.setColorAt(1.0, col2)
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(c, base_r * 2.6, base_r * 2.6)
        # onda expansiva
        sw = _seg(t, 0.12, 0.85)
        if 0 < sw < 1:
            rr = base_r * (1.0 + 1.9 * _out_quint(sw))
            col = QColor(255, 84, 106)
            col.setAlphaF((1 - sw) * 0.85 * out)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(col, max(0.6, 3.2 * (1 - sw))))
            p.drawEllipse(c, rr, rr)
        # partículas
        ps = _seg(t, 0.14, 0.95)
        if 0 < ps < 1:
            e = _out_quint(ps)
            for i in range(N_PARTICLES):
                ang = (i / N_PARTICLES) * 2 * math.pi + 0.21
                spread = 1.0 + 0.35 * ((i * 7) % 5) / 4.0
                r0 = base_r * 1.05
                r1 = base_r * (2.2 + 0.7 * spread)
                rad = r0 + (r1 - r0) * e
                length = max(2.0, base_r * 0.62 * (1 - 0.85 * e) * spread)
                col = QColor(255, 30, 56) if i % 3 == 0 else QColor(255, 140, 0) if i % 3 == 1 else QColor(255, 236, 240)
                col.setAlphaF((1 - ps) ** 0.8 * out)
                p.setPen(QPen(col, 3.4 * (1 - 0.55 * e), Qt.SolidLine, Qt.RoundCap))
                dx, dy = math.cos(ang), math.sin(ang)
                p.drawLine(QPointF(c.x() + dx * rad, c.y() + dy * rad),
                           QPointF(c.x() + dx * (rad + length), c.y() + dy * (rad + length)))
        # disco
        dk = _seg(t, 0.0, 0.42)
        if dk > 0:
            s = max(0.0, _out_back(dk))
            s *= 1.0 - 0.06 * _seg(t, 0.98, DURATION)
            r = base_r * s
            g = QRadialGradient(QPointF(c.x() - r * 0.3, c.y() - r * 0.35), r * 1.6)
            a = QColor(255, 84, 106)
            b = QColor(200, 10, 34)
            a.setAlphaF(out)
            b.setAlphaF(out)
            g.setColorAt(0.0, a)
            g.setColorAt(1.0, b)
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(c, r, r)
        # ✓
        ck = _seg(t, 0.20, 0.56)
        if ck > 0 and dk > 0:
            e = _out_cubic(ck)
            r = base_r
            pts = [QPointF(c.x() - r * 0.42, c.y() + r * 0.02), QPointF(c.x() - r * 0.10, c.y() + r * 0.33),
                   QPointF(c.x() + r * 0.46, c.y() - r * 0.30)]
            l1 = math.dist((pts[0].x(), pts[0].y()), (pts[1].x(), pts[1].y()))
            l2 = math.dist((pts[1].x(), pts[1].y()), (pts[2].x(), pts[2].y()))
            done = (l1 + l2) * e
            path = QPainterPath(pts[0])
            if done <= l1:
                f = done / l1
                path.lineTo(pts[0] + (pts[1] - pts[0]) * f)
            else:
                path.lineTo(pts[1])
                f = (done - l1) / l2
                path.lineTo(pts[1] + (pts[2] - pts[1]) * f)
            col = QColor(255, 255, 255)
            col.setAlphaF(out)
            pen = QPen(col, max(2.0, r * 0.15), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)


def play(host: QWidget) -> "SuccessBurst | None":
    """Lanza la animación sobre `host` (la ventana). Sin animaciones activadas o con la ventana oculta, no hace nada."""
    try:
        from src.ui import anim as _anim
        if host is None or not _anim.enabled() or not host.isVisible() or host.width() < 200 or host.height() < 200:
            return None
        old = host.__dict__.get("_ap_burst")
        if old is not None:
            try:
                old.finish()
            except RuntimeError:
                pass
        b = SuccessBurst(host)
        host.__dict__["_ap_burst"] = b
        return b if b.start() else None
    except Exception:
        return None


def render(t: float, size: int = SIZE, dpr: float = 2.0):
    """Un fotograma suelto sobre fondo negro (para pruebas y vídeos de muestra)."""
    from PySide6.QtGui import QImage

    class _Fake(SuccessBurst):
        def __init__(self):                               # sin host ni foto de fondo
            QWidget.__init__(self)
            self.resize(size, size)

    img = QImage(int(size * dpr), int(size * dpr), QImage.Format_ARGB32_Premultiplied)
    img.setDevicePixelRatio(dpr)
    img.fill(QColor(0, 0, 0))
    w = _Fake()
    p = QPainter(img)
    w.paint_frame(p, t)
    p.end()
    w.deleteLater()
    return img
