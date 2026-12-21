"""
AutoPrevias — la carátula del tema gira como un disco de vinilo mientras suena (v7.2).

El disco (surcos, brillo y carátula en la etiqueta) se dibuja una vez y en cada fotograma solo se gira esa imagen. Como
en un plato de verdad, coge velocidad al darle al play y frena poco a poco al pararlo. Parado no gasta nada. Con las
animaciones apagadas se queda quieto (la carátula se ve igual).
"""
from __future__ import annotations

import math
import os

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QConicalGradient, QImage, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

from src.i18n import tr

RPM = 100.0 / 3.0                    # 33⅓ revoluciones por minuto
DEG_PER_SEC = RPM * 360.0 / 60.0     # 200°/s
LABEL = 0.56                         # diámetro de la etiqueta (la carátula) respecto al disco


def load_square(path: str, px: int) -> QImage | None:
    """Imagen cuadrada de `px` píxeles (recortada al centro) o None. Vale para hilos: no usa QPixmap."""
    try:
        if not path or not os.path.exists(path):
            return None
        img = QImage(path)
        if img.isNull():
            return None
        s = min(img.width(), img.height())
        img = img.copy((img.width() - s) // 2, (img.height() - s) // 2, s, s)
        return img.scaled(px, px, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    except Exception:
        return None


def paint_disc(p: QPainter, rect: QRectF, cover: QImage | None) -> None:
    """Disco completo (sin girar): vinilo negro con surcos y la carátula en el centro."""
    from src.themes import raw_qcolor as C                 # un vinilo es negro en todos los temas
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    c, r = rect.center(), rect.width() / 2.0
    g = QRadialGradient(c, r)
    g.setColorAt(0.0, C("#26262b"))
    g.setColorAt(0.60, C("#141417"))
    g.setColorAt(0.97, C("#0b0b0d"))
    g.setColorAt(1.0, C("#2b2b31"))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawEllipse(c, r, r)
    p.setBrush(Qt.NoBrush)
    n = max(3, int(r * (1 - LABEL) / 3.2))
    for i in range(n):                                      # surcos
        rr = r * (LABEL + (0.95 - LABEL) * (i + 0.5) / n)
        col = C("#ffffff")
        col.setAlpha(26 if i % 3 == 0 else 12)
        p.setPen(QPen(col, 0.7))
        p.drawEllipse(c, rr, rr)
    lr = r * LABEL
    path = QPainterPath()
    path.addEllipse(c, lr, lr)
    p.setPen(Qt.NoPen)
    if cover is not None and not cover.isNull():
        p.save()
        p.setClipPath(path)
        p.drawImage(QRectF(c.x() - lr, c.y() - lr, 2 * lr, 2 * lr), cover)
        p.restore()
    else:                                                   # sin carátula: etiqueta carmesí
        lg = QRadialGradient(QPointF(c.x() - lr * 0.3, c.y() - lr * 0.4), lr * 1.6)
        lg.setColorAt(0.0, C("#ff4a60"))
        lg.setColorAt(1.0, C("#8d0b1c"))
        p.setBrush(lg)
        p.drawEllipse(c, lr, lr)
        col = C("#ffffff")
        col.setAlpha(120)
        p.setPen(QPen(col, max(1.0, r * 0.03)))
        p.drawArc(QRectF(c.x() - lr * 0.66, c.y() - lr * 0.66, lr * 1.32, lr * 1.32), 30 * 16, 95 * 16)
        p.setPen(Qt.NoPen)
    ring = C("#000000")
    ring.setAlpha(150)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(ring, max(1.0, r * 0.025)))
    p.drawEllipse(c, lr, lr)
    p.setPen(Qt.NoPen)
    p.setBrush(C("#0a0a0c"))                                # agujero
    p.drawEllipse(c, r * 0.055, r * 0.055)


def disc_image(size: int, cover: QImage | None, dpr: float = 1.0) -> QImage:
    img = QImage(int(size * dpr), int(size * dpr), QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    img.setDevicePixelRatio(dpr)
    p = QPainter(img)
    paint_disc(p, QRectF(0.5, 0.5, size - 1, size - 1), cover)
    p.end()
    return img


class VinylDisc(QWidget):
    """Disco que gira mientras suena. Pulsarlo es reproducir / pausar."""
    clicked = Signal()
    SIZE = 78

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tr("Reproducir / pausa"))
        self._cover_key = None
        self._cover = None
        self._pix = None
        self.angle = 0.0
        self.speed = 0.0                 # °/s ahora mismo
        self._playing = False
        self._on = False
        self._ms = None

    # ── carátula ──────────────────────────────────────────────────────────────
    def set_cover(self, path: str | None) -> bool:
        """Carátula del tema (None o ruta que no existe → etiqueta carmesí). True si ha cambiado."""
        try:
            key = (str(path), os.path.getmtime(path)) if path and os.path.exists(path) else None
        except OSError:
            key = None
        if key == self._cover_key:
            return False
        self._cover_key = key
        self._cover = load_square(str(path), 220) if key else None
        self._pix = None
        self.update()
        return True

    def has_cover(self) -> bool:
        return self._cover is not None

    # ── giro ──────────────────────────────────────────────────────────────────
    def set_playing(self, on: bool) -> None:
        self._playing = bool(on)
        try:
            from src.ui import anim
            clk = anim._fc.clock()
            ok = anim.enabled() and clk is not None
        except Exception:
            clk, ok = None, False
        if not ok:
            if self._on and clk is not None:
                clk.unsubscribe(self._tick)
            self._on = False
            self.speed = 0.0
            return
        if self._playing and not self._on:
            self._on = True
            self._ms = None
            clk.subscribe(self._tick, self)

    def _tick(self, ms: int) -> None:
        dt = 0.0 if self._ms is None else min(0.1, (ms - self._ms) / 1000.0)
        self._ms = ms
        goal = DEG_PER_SEC if self._playing else 0.0
        tau = 0.28 if self._playing else 0.42              # coge velocidad rápido; frena con más calma
        self.speed += (goal - self.speed) * (1 - math.exp(-dt / tau))
        if not self._playing and self.speed < 2.0:
            self.speed = 0.0
            self._on = False
            from src.ui import frameclock
            c = frameclock.clock()
            if c is not None:
                c.unsubscribe(self._tick)
            return
        if not self.isVisible():
            return
        self.angle = (self.angle + self.speed * dt) % 360.0
        self.update()

    # ── dibujo y clic ─────────────────────────────────────────────────────────
    def paintEvent(self, _e):
        dpr = self.devicePixelRatioF()
        if self._pix is None or abs(self._pix.devicePixelRatio() - dpr) > 0.01:
            self._pix = QPixmap.fromImage(disc_image(self.SIZE, self._cover, dpr))
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        c = QPointF(self.width() / 2.0, self.height() / 2.0)
        p.save()
        p.translate(c)
        p.rotate(self.angle)
        p.drawPixmap(QPointF(-self.SIZE / 2.0, -self.SIZE / 2.0), self._pix)
        p.restore()
        # brillo del plato: se queda quieto mientras el disco gira por debajo
        from src.themes import raw_qcolor as C
        g = QConicalGradient(c, 62)
        for pos, a in ((0.0, 46), (0.07, 0), (0.43, 0), (0.5, 40), (0.57, 0), (0.93, 0), (1.0, 46)):
            col = C("#ffffff")
            col.setAlpha(a)
            g.setColorAt(pos, col)
        r = self.SIZE / 2.0 - 1.5
        ring = QPainterPath()
        ring.addEllipse(c, r, r)
        inner = QPainterPath()
        inner.addEllipse(c, r * LABEL, r * LABEL)
        p.setPen(Qt.NoPen)
        p.fillPath(ring.subtracted(inner), g)
        p.end()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)
