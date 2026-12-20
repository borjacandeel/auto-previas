"""
AutoPrevias — Sombras suaves bajo las tarjetas (v7.0.0), sin QGraphicsEffect.

Un QGraphicsDropShadowEffect vuelve a pintar toda la tarjeta (con la onda dentro) en una imagen aparte en cada
fotograma: a 120 fps se nota. Aquí la sombra es una imagen difuminada que se calcula UNA vez por radio y se pinta en
el widget padre (detrás de la tarjeta) troceada en 9 partes, así que vale para cualquier tamaño y no cuesta nada.

En los temas oscuros la «sombra» es un halo muy tenue del color de la marca (sobre negro puro una sombra negra no se
vería); en el tema claro, una sombra gris normal.
"""
from __future__ import annotations

import weakref

from PySide6.QtCore import QEvent, QObject, QRect, QRectF, Qt
from PySide6.QtGui import QImage, QPainter, QPixmap

BLUR = 10           # px lógicos de difuminado (cabe en el hueco entre tarjetas)
OFFSET_Y = 4        # la luz viene de arriba
_cache: dict = {}


def _shadow_pixmap(radius: int, dpr: float, dark: bool) -> QPixmap:
    key = (radius, round(dpr, 2), dark)
    pm = _cache.get(key)
    if pm is not None:
        return pm
    from src import themes
    core = radius * 2 + 8
    size = core + BLUR * 2
    px = int(round(size * dpr))
    img = QImage(px, px, QImage.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.scale(dpr, dpr)
    col = themes.raw_qcolor("#ff1e38" if dark else "#000000")
    p.setPen(Qt.NoPen)
    # difuminado aproximado: muchas capas concéntricas de poca opacidad (más barato que un desenfoque real)
    steps = 12
    peak = 0.045 if dark else 0.14
    for i in range(steps):
        grow = BLUR * (1 - i / steps)
        col.setAlphaF(peak / steps * 2.2)
        p.setBrush(col)
        r = QRectF(BLUR - grow, BLUR - grow, core + grow * 2, core + grow * 2)
        p.drawRoundedRect(r, radius + grow, radius + grow)
    p.end()
    pm = QPixmap.fromImage(img)
    pm.setDevicePixelRatio(dpr)
    _cache[key] = pm
    return pm


def _draw_nine(p: QPainter, pm: QPixmap, target: QRect, edge: int) -> None:
    """Pinta `pm` estirado a `target` sin deformar las esquinas (9 trozos de `edge` px lógicos)."""
    dpr = pm.devicePixelRatio()
    sw = pm.width() / dpr
    sh = pm.height() / dpr
    e = float(edge)
    xs_src = (0.0, e, sw - e, sw)
    ys_src = (0.0, e, sh - e, sh)
    xs_dst = (target.left(), target.left() + e, target.right() + 1 - e, target.right() + 1)
    ys_dst = (target.top(), target.top() + e, target.bottom() + 1 - e, target.bottom() + 1)
    for iy in range(3):
        for ix in range(3):
            if ix == 1 and iy == 1:
                continue                          # el centro queda tapado por la tarjeta
            d = QRectF(xs_dst[ix], ys_dst[iy], xs_dst[ix + 1] - xs_dst[ix], ys_dst[iy + 1] - ys_dst[iy])
            if d.width() <= 0 or d.height() <= 0:
                continue
            s = QRectF(xs_src[ix] * dpr, ys_src[iy] * dpr, (xs_src[ix + 1] - xs_src[ix]) * dpr,
                       (ys_src[iy + 1] - ys_src[iy]) * dpr)
            p.drawPixmap(d, pm, s)


class _ParentPainter(QObject):
    """Filtro del widget padre: antes de que se pinte, dibuja la sombra de sus tarjetas."""

    def __init__(self, parent_widget):
        super().__init__(parent_widget)
        self.cards: list = []
        self._busy = False

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Paint and not self._busy:
            # Primero el fondo propio del widget (si no, lo taparía) y después las sombras; los hijos (las tarjetas)
            # se pintan luego encima, como siempre.
            self._busy = True
            try:
                obj.paintEvent(ev)
                self._paint(obj, ev.rect())
                return True
            except Exception:
                return False
            finally:
                self._busy = False
        return False

    def _paint(self, host, clip: QRect):
        from src import themes
        alive = []
        p = None
        dark = themes.get(themes.current()).dark
        from shiboken6 import isValid
        for ref, radius in self.cards:
            card = ref()
            if card is None or not isValid(card):
                continue
            alive.append((ref, radius))
            if not card.isVisible() or card.parentWidget() is not host:
                continue
            g = card.geometry()
            target = g.adjusted(-BLUR, -BLUR + OFFSET_Y, BLUR, BLUR + OFFSET_Y)
            if not target.intersects(clip):
                continue
            if p is None:
                p = QPainter(host)
                p.setClipRect(clip)
            r = int(min(radius, g.height() // 2, g.width() // 2))
            pm = _shadow_pixmap(r, host.devicePixelRatioF(), dark)
            _draw_nine(p, pm, target, BLUR + r + 4)
        if p is not None:
            p.end()
        self.cards = alive


class _CardWatcher(QObject):
    def __init__(self, card, radius):
        super().__init__(card)
        self.radius = radius
        self.host = None

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.Show, QEvent.ParentChange):
            self._register(obj)
        return False

    def _register(self, card):
        host = card.parentWidget()
        if host is None or host is self.host:
            return
        self.host = host
        painter = host.__dict__.get("_ap_shadow_painter")
        if painter is None:
            painter = _ParentPainter(host)
            host.__dict__["_ap_shadow_painter"] = painter
            host.installEventFilter(painter)
        painter.cards.append((weakref.ref(card), self.radius))
        host.update()


def attach(card, radius: int) -> None:
    """Da a `card` una sombra suave (se pinta en su widget padre en cuanto lo tenga)."""
    if card.__dict__.get("_ap_shadow"):
        return
    from src import themes
    w = _CardWatcher(card, int(themes.radius(radius)))
    card.__dict__["_ap_shadow"] = w
    card.installEventFilter(w)
    if card.parentWidget() is not None:
        w._register(card)
