"""
AutoPrevias — motion graphics de la v7.1 (a ≥120 fps, movidos por `frameclock`, fase por TIEMPO).

Todas las capas siguen el mismo método que «¡previa lista!» (`success_burst`): al empezar hacen UNA foto de lo que tapan
y en cada fotograma pintan esa foto + la animación (capa opaca, sin clics). Así no se vuelve a dibujar la onda ni nada
pesado mientras se anima, y si el equipo va justo se saltan fotogramas pero la animación dura lo mismo.

  · `cuts_sweep(view, rects)`      — los cortes de la onda «se dibujan»: borde que se traza y barrido de luz.
  · `stretch_swap(view, old, ratio)` — al cambiar la duración, la onda vieja se estira/encoge y se funde en la nueva.
  · `ripple(host, pos)`              — onda expansiva con chispas (al soltar un efecto en la onda).
  · `celebrate(host)`                — ✓ + confeti (licencia activada).
  · `cascade_rows(view, rects)`      — filas que entran en cascada (Recientes).
  · `install_menu_fx(app)`           — los menús se despliegan con fundido y un pequeño deslizamiento.
  · `spring(x)`                      — muelle amortiguado (rebote de los avisos).
  · `cut_grow(view, old, rect)`      — v7.2: el corte nuevo crece desde su centro hasta su tamaño.
  · `cut_dissolve(view, old, rect)`  — v7.2: el corte quitado se deshace en trocitos que se los lleva el aire.
  · `row_shift(view, old, moves)`    — v7.2: las filas de una tabla se deslizan a su nuevo sitio.

Con las animaciones apagadas (`anim.enabled()` falso: modo ahorro, «reducir movimiento», pruebas) nada de esto hace
nada y todo funciona igual.
"""
from __future__ import annotations

import math
import random

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QMenu, QWidget

ACCENT = (255, 30, 56)
ACCENT_HI = (255, 84, 106)


# ── curvas ──────────────────────────────────────────────────────────────────────────────────────────
def clamp(v: float) -> float:
    return 0.0 if v < 0 else 1.0 if v > 1 else v


def seg(t: float, a: float, b: float) -> float:
    return clamp((t - a) / (b - a)) if b > a else float(t >= b)


def out_cubic(x: float) -> float:
    return 1 - (1 - x) ** 3


def out_quint(x: float) -> float:
    return 1 - (1 - x) ** 5


def in_out_cubic(x: float) -> float:
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def spring(x: float, bounces: float = 2.2, damping: float = 6.5) -> float:
    """Muelle amortiguado: 0 → 1 pasándose un poco y rebotando (x en 0..1)."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-damping * x) * math.cos(bounces * math.pi * x)


def _col(rgb, a: float) -> QColor:
    c = QColor(*rgb)
    c.setAlphaF(clamp(a))
    return c


def _enabled() -> bool:
    try:
        from src.ui import anim
        return anim.enabled()
    except Exception:
        return False


# ── capa base ───────────────────────────────────────────────────────────────────────────────────────
class SnapFx(QWidget):
    """Capa animada sobre `host` (en `rect`): foto de lo de debajo + `paint_fx(p, t)` cada fotograma durante
    `DURATION` s. No recibe clics y se borra sola al acabar."""
    DURATION = 0.6

    def __init__(self, host: QWidget, rect: QRect | None = None, under=None):
        super().__init__(host)
        self._under = QPixmap()
        self.t = 0.0
        self.setVisible(False)                              # que la foto de abajo no la incluya a ella misma
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        r = QRect(rect) if rect is not None else host.rect()
        r = r.intersected(host.rect())
        self.setGeometry(r)
        self._under = under if under is not None else host.grab(r)
        self._t0 = None
        self.t = 0.0
        self._done = False
        old = getattr(host, "_motion_fx_" + type(self).__name__, None)
        if old is not None:                                 # una sola capa de cada tipo a la vez
            try:
                old.finish()
            except RuntimeError:
                pass
        setattr(host, "_motion_fx_" + type(self).__name__, self)

    def start(self) -> "SnapFx | None":
        from src.ui import frameclock as _fc
        c = _fc.clock()
        if c is None or self.width() < 4 or self.height() < 4:
            self.finish()
            return None
        self.show()
        self.raise_()
        c.subscribe(self._tick, self)
        return self

    def _tick(self, ms: int) -> None:
        if self._t0 is None:
            self._t0 = ms
        self.t = (ms - self._t0) / 1000.0
        if self.t >= self.DURATION:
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
        try:
            self.hide()
            self.deleteLater()
        except RuntimeError:
            pass

    def paintEvent(self, _e):
        p = QPainter(self)
        p.drawPixmap(0, 0, self._under)
        p.setRenderHint(QPainter.Antialiasing, True)
        self.paint_fx(p, self.t)
        p.end()

    def paint_fx(self, p: QPainter, t: float) -> None:          # pragma: no cover - lo definen las subclases
        pass


# ── 2 · los cortes «se dibujan» ─────────────────────────────────────────────────────────────────────
class CutsSweep(SnapFx):
    """Sobre cada corte: el borde se traza desde el centro hacia los lados y un barrido de luz lo recorre de izquierda
    a derecha, uno detrás de otro."""
    STAGGER = 0.11
    EACH = 0.62

    def __init__(self, host, rects, delay: float = 0.0):
        super().__init__(host)
        self.rects = [QRectF(r) for r in rects if r.width() >= 2][:12]
        self.delay = float(delay)
        self.DURATION = self.delay + self.EACH + self.STAGGER * max(0, len(self.rects) - 1) + 0.05

    def paint_fx(self, p, t):
        for i, r in enumerate(self.rects):
            x = seg(t, self.delay + i * self.STAGGER, self.delay + i * self.STAGGER + self.EACH)
            if x <= 0 or x >= 1:
                continue
            fade = 1 - seg(x, 0.72, 1.0)
            # barrido de luz (banda vertical que cruza el corte)
            bx = r.left() + r.width() * out_cubic(x) * 1.15 - r.width() * 0.08
            bw = max(18.0, r.width() * 0.22)
            g = QLinearGradient(bx - bw, 0, bx, 0)
            g.setColorAt(0.0, _col((255, 255, 255), 0.0))
            g.setColorAt(0.8, _col(ACCENT_HI, 0.22 * fade))
            g.setColorAt(1.0, _col((255, 255, 255), 0.42 * fade))
            p.save()
            p.setClipRect(r)
            p.fillRect(QRectF(bx - bw, r.top(), bw, r.height()), g)
            p.restore()
            # borde que se traza desde el centro
            k = out_quint(seg(x, 0.0, 0.55))
            cx, half = r.center().x(), r.width() / 2 * k
            pen = QPen(_col(ACCENT_HI, 0.95 * fade), 2.2)
            p.setPen(pen)
            p.drawLine(QPointF(cx - half, r.top() + 1), QPointF(cx + half, r.top() + 1))
            p.drawLine(QPointF(cx - half, r.bottom() - 1), QPointF(cx + half, r.bottom() - 1))
            vk = out_cubic(seg(x, 0.35, 0.75))
            if vk > 0:
                h = r.height() * vk
                p.drawLine(QPointF(r.left() + 1, r.center().y() - h / 2), QPointF(r.left() + 1, r.center().y() + h / 2))
                p.drawLine(QPointF(r.right() - 1, r.center().y() - h / 2), QPointF(r.right() - 1, r.center().y() + h / 2))


def cuts_sweep(host: QWidget, rects, delay: float = 0.0):
    if host is None or not _enabled() or not host.isVisible() or not rects:
        return None
    return CutsSweep(host, rects, delay).start()


# ── 3 · la onda se estira al cambiar la duración ────────────────────────────────────────────────────
class StretchSwap(SnapFx):
    """La imagen anterior se estira (o encoge) desde el centro mientras se funde con la nueva, que hace el gesto
    contrario hasta quedar en su sitio."""
    DURATION = 0.42

    def __init__(self, host, old_pix, ratio: float):
        super().__init__(host)                     # `_under` = cómo queda ahora (la nueva)
        self._old = old_pix
        self.ratio = max(0.7, min(1.4, float(ratio or 1.0)))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        w, h = self.width(), self.height()
        x = out_cubic(seg(self.t, 0.0, self.DURATION))
        p.fillRect(self.rect(), QColor(0, 0, 0))
        for pix, s, a in ((self._old, 1 + (self.ratio - 1) * x, 1 - x),
                          (self._under, 1 / self.ratio + (1 - 1 / self.ratio) * x, x)):
            if a <= 0.001 or pix is None:
                continue
            p.setOpacity(a)
            tw = w * s
            p.drawPixmap(QRectF((w - tw) / 2, 0, tw, h), pix, QRectF(pix.rect()))
        p.setOpacity(1.0)
        # brillo sutil en los bordes durante el gesto
        glow = math.sin(math.pi * x) * 0.35
        if glow > 0.01:
            for edge in (0, w):
                g = QLinearGradient(edge, 0, w / 2, 0)
                g.setColorAt(0.0, _col(ACCENT, glow))
                g.setColorAt(0.18, _col(ACCENT, 0.0))
                p.fillRect(self.rect(), g)
        p.end()


def stretch_swap(host: QWidget, old_pix, ratio: float):
    if host is None or old_pix is None or not _enabled() or not host.isVisible():
        return None
    return StretchSwap(host, old_pix, ratio).start()


# ── 4 / 9 · onda expansiva con chispas ──────────────────────────────────────────────────────────────
class Ripple(SnapFx):
    DURATION = 0.75

    def __init__(self, host, pos: QPoint, color=ACCENT, radius: int = 70, sparks: int = 10, seed: int = 7):
        r = QRect(0, 0, radius * 2, radius * 2)
        r.moveCenter(pos)
        super().__init__(host, r)
        self.color = tuple(color)
        self.radius = radius
        rnd = random.Random(seed)
        self.sparks = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.55, 1.0), rnd.uniform(2.0, 3.6)) for _ in range(sparks)]

    def paint_fx(self, p, t):
        x = seg(t, 0, self.DURATION)
        c = QPointF(self.width() / 2, self.height() / 2)
        R = self.radius
        # destello central
        f = 1 - seg(t, 0.0, 0.28)
        if f > 0:
            g = QRadialGradient(c, R * 0.55)
            g.setColorAt(0.0, _col((255, 255, 255), 0.75 * f))
            g.setColorAt(0.35, _col(self.color, 0.5 * f))
            g.setColorAt(1.0, _col(self.color, 0.0))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(c, R * 0.55, R * 0.55)
        # dos anillos
        for d, wdt in ((0.0, 3.0), (0.12, 1.6)):
            k = out_cubic(seg(t, d, d + 0.6))
            if 0 < k < 1:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(_col(self.color, 0.9 * (1 - k)), wdt * (1 - k * 0.5)))
                rr = R * (0.18 + 0.78 * k)
                p.drawEllipse(c, rr, rr)
        # chispas
        k = out_quint(seg(t, 0.04, 0.6))
        a = 1 - seg(t, 0.35, 0.72)
        if a > 0:
            p.setPen(Qt.NoPen)
            for ang, sp, sz in self.sparks:
                d = R * (0.2 + 0.75 * sp * k)
                p.setBrush(_col(ACCENT_HI if sz > 3 else (255, 255, 255), a))
                p.drawEllipse(QPointF(c.x() + math.cos(ang) * d, c.y() + math.sin(ang) * d), sz * (1 - 0.4 * k), sz * (1 - 0.4 * k))


def ripple(host: QWidget, pos: QPoint, color=ACCENT, radius: int = 70):
    if host is None or not _enabled() or not host.isVisible():
        return None
    return Ripple(host, pos, color, radius).start()


# ── v7.2 · corte nuevo que crece ────────────────────────────────────────────────────────────────────
GREEN = (46, 213, 115)
RED = (255, 71, 87)


class CutGrow(SnapFx):
    """Se ve la onda de antes y, desde el centro del corte nuevo, se abre una ventana con la de ahora: los bordes verde y
    rojo salen disparados, se pasan un poco y vuelven a su sitio."""
    DURATION = 0.62

    def __init__(self, host, old_pix, rect):
        super().__init__(host)
        self._old = old_pix
        self.r = QRectF(rect)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.drawPixmap(0, 0, self._old)
        r, t = self.r, self.t
        k = spring(seg(t, 0.0, 0.58), bounces=1.6, damping=6.0)
        cx, half = r.center().x(), r.width() / 2 * k
        # la etiqueta del corte sobresale de él: el resto de lo nuevo entra con un fundido
        f = out_cubic(seg(t, 0.12, 0.5))
        if f > 0:
            p.setOpacity(f)
            p.drawPixmap(0, 0, self._under)
            p.setOpacity(1.0)
        win = QRectF(cx - half, r.top(), 2 * half, r.height())
        p.save()
        p.setClipRect(win)
        p.drawPixmap(0, 0, self._under)
        glow = (1 - seg(t, 0.0, 0.5)) * 0.42
        if glow > 0.01:
            p.fillRect(win, _col((255, 255, 255), glow))
        p.restore()
        p.setRenderHint(QPainter.Antialiasing, True)
        a = 1 - seg(t, 0.42, 0.62)
        for x, c in ((win.left(), GREEN), (win.right(), RED)):
            g = QLinearGradient(x - 14, 0, x + 14, 0)
            g.setColorAt(0.0, _col(c, 0.0))
            g.setColorAt(0.5, _col(c, 0.55 * a))
            g.setColorAt(1.0, _col(c, 0.0))
            p.fillRect(QRectF(x - 14, r.top(), 28, r.height()), g)
            p.setPen(QPen(_col(c, a), 2.6))
            p.drawLine(QPointF(x, r.top()), QPointF(x, r.bottom()))
        p.end()


def cut_grow(host: QWidget, old_pix, rect):
    if host is None or old_pix is None or rect is None or not _enabled() or not host.isVisible():
        return None
    return CutGrow(host, old_pix, rect).start()


# ── v7.2 · corte quitado que se deshace ─────────────────────────────────────────────────────────────
class CutDissolve(SnapFx):
    """El trozo de onda del corte se rompe en cuadraditos, de izquierda a derecha, que suben y se apagan; debajo ya está
    la onda sin él."""
    DURATION = 0.85
    MAX_BITS = 420

    def __init__(self, host, old_pix, rect, seed: int = 5):
        super().__init__(host)
        self._old = old_pix
        r = QRect(rect).intersected(self.rect())
        side = max(7, int(math.ceil(math.sqrt(max(1, r.width() * r.height()) / self.MAX_BITS))))
        rnd = random.Random(seed)
        self.bits = []
        for y in range(r.top(), r.bottom() + 1, side):
            for x in range(r.left(), r.right() + 1, side):
                w, h = min(side, r.right() + 1 - x), min(side, r.bottom() + 1 - y)
                sweep = (x - r.left()) / max(1, r.width())
                self.bits.append((QRectF(x, y, w, h), 0.26 * sweep + rnd.uniform(0.0, 0.10), rnd.uniform(-26, 46),
                                  rnd.uniform(-74, -14), rnd.uniform(0.75, 1.15)))
        self._d = old_pix.devicePixelRatio()

    def paint_fx(self, p, t):
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        d = self._d
        for q, t0, dx, dy, sp in self.bits:
            x = seg(t, t0, t0 + 0.46 * sp)
            if x >= 1:
                continue
            src = QRectF(q.x() * d, q.y() * d, q.width() * d, q.height() * d)
            if x <= 0:
                p.setOpacity(1.0)
                p.drawPixmap(q, self._old, src)
                continue
            k = 1 - 0.75 * x
            c = q.center() + QPointF(dx * x * x + 10 * x, dy * out_cubic(x))
            p.setOpacity((1 - x) ** 1.3)
            p.drawPixmap(QRectF(c.x() - q.width() * k / 2, c.y() - q.height() * k / 2, q.width() * k, q.height() * k),
                         self._old, src)
        p.setOpacity(1.0)


def cut_dissolve(host: QWidget, old_pix, rect):
    if host is None or old_pix is None or rect is None or not _enabled() or not host.isVisible():
        return None
    return CutDissolve(host, old_pix, rect).start()


# ── v7.2 · filas que se deslizan a su nuevo sitio ───────────────────────────────────────────────────
class RowShift(SnapFx):
    """Cada fila va de donde estaba a donde está ahora. `moves` = [(rect de antes, rect de ahora)]; `lead` es la que ha
    movido el usuario (pasa por encima, con brillo); `gone` son filas quitadas (salen por la izquierda)."""
    DURATION = 0.40

    def __init__(self, host, old_pix, moves, lead: int = -1, gone=()):
        super().__init__(host)
        self._old = old_pix
        self.moves = [(QRect(a), QRect(b)) for a, b in moves]
        self.lead = lead
        self.gone = [QRect(g) for g in gone]
        img = self._under.toImage()
        self.bg = img.pixelColor(max(0, img.width() - 2), max(0, img.height() - 2)) if not img.isNull() else QColor(0, 0, 0)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.drawPixmap(0, 0, self._under)
        for _a, b in self.moves:
            p.fillRect(b, self.bg)
        x = out_quint(seg(self.t, 0.0, self.DURATION))
        d_new, d_old = self._under.devicePixelRatio(), self._old.devicePixelRatio()
        for g in self.gone:
            y = out_cubic(seg(self.t, 0.0, self.DURATION * 0.7))
            if y < 1:
                p.setOpacity(1 - y)
                p.drawPixmap(QRectF(g).translated(-90 * y, 0), self._old,
                             QRectF(g.x() * d_old, g.y() * d_old, g.width() * d_old, g.height() * d_old))
        p.setOpacity(1.0)
        order = [i for i in range(len(self.moves)) if i != self.lead] + ([self.lead] if 0 <= self.lead < len(self.moves) else [])
        for i in order:
            a, b = self.moves[i]
            dst = QRectF(b).translated(0, (a.y() - b.y()) * (1 - x))
            if i == self.lead:
                h = math.sin(math.pi * seg(self.t, 0.0, self.DURATION))
                p.fillRect(dst.adjusted(0, 3, 0, 5), _col((0, 0, 0), 0.5 * h))
            p.drawPixmap(dst, self._under, QRectF(b.x() * d_new, b.y() * d_new, b.width() * d_new, b.height() * d_new))
            if i == self.lead:
                p.fillRect(dst, _col(ACCENT, 0.16 * h))
                p.setPen(QPen(_col(ACCENT_HI, 0.95 * h), 1.6))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(dst.adjusted(1, 1, -1, -1), 6, 6)
        p.end()


def row_shift(host: QWidget, old_pix, moves, lead: int = -1, gone=()):
    if host is None or old_pix is None or not _enabled() or not host.isVisible() or not (moves or gone):
        return None
    return RowShift(host, old_pix, moves, lead, gone).start()


# ── 9 · licencia activada: ✓ + confeti ──────────────────────────────────────────────────────────────
class Confetti(SnapFx):
    DURATION = 1.6
    COLORS = [ACCENT, ACCENT_HI, (255, 255, 255), (255, 199, 0), (168, 85, 247), (59, 130, 246)]

    def __init__(self, host, n: int = 46, seed: int = 11):
        super().__init__(host)
        rnd = random.Random(seed)
        w, h = self.width(), self.height()
        self.bits = []
        for _ in range(n):
            ang = rnd.uniform(-math.pi * 0.92, -math.pi * 0.08)     # hacia arriba, en abanico
            v = rnd.uniform(0.55, 1.05) * h
            self.bits.append(dict(x=w / 2 + rnd.uniform(-w * 0.05, w * 0.05), y=h * 0.52, vx=math.cos(ang) * v * 0.9,
                                  vy=math.sin(ang) * v, rot=rnd.uniform(0, 360), vr=rnd.uniform(-540, 540),
                                  w=rnd.uniform(5, 9), h=rnd.uniform(9, 15), c=rnd.choice(self.COLORS),
                                  d=rnd.uniform(0.0, 0.12)))

    def paint_fx(self, p, t):
        p.setPen(Qt.NoPen)
        g = self.height() * 1.9                               # gravedad (px/s²)
        fade = 1 - seg(t, 1.15, self.DURATION)
        for b in self.bits:
            tt = t - b["d"]
            if tt <= 0:
                continue
            drag = 1 - math.exp(-2.2 * tt)                    # el aire frena el impulso
            x = b["x"] + b["vx"] / 2.2 * drag
            y = b["y"] + b["vy"] / 2.2 * drag + 0.5 * g * 0.35 * tt * tt
            p.save()
            p.translate(x, y)
            p.rotate(b["rot"] + b["vr"] * tt)
            sx = abs(math.cos(tt * 7 + b["rot"]))             # gira sobre sí mismo
            p.setBrush(_col(b["c"], fade))
            p.drawRoundedRect(QRectF(-b["w"] / 2, -b["h"] / 2 * sx, b["w"], b["h"] * sx + 0.5), 1.5, 1.5)
            p.restore()


def celebrate(host: QWidget):
    """✓ con onda expansiva (la de «¡previa lista!») + confeti."""
    if host is None or not _enabled() or not host.isVisible():
        return None
    conf = Confetti(host).start()
    try:
        from src.ui import success_burst
        success_burst.play(host)
    except Exception:
        pass
    return conf


# ── 10 · filas en cascada ───────────────────────────────────────────────────────────────────────────
class RowCascade(SnapFx):
    STAGGER = 0.045
    EACH = 0.34

    def __init__(self, host, rects, bg: QColor):
        super().__init__(host)
        self.rects = [QRect(r) for r in rects][:14]
        self.bg = QColor(bg)
        self.DURATION = self.EACH + self.STAGGER * max(0, len(self.rects) - 1) + 0.02

    def paintEvent(self, _e):
        p = QPainter(self)
        p.fillRect(self.rect(), self.bg)
        covered = QRect()
        for r in self.rects:
            covered = covered.united(r)
        # lo que no son filas (cabecera, hueco de abajo) se ve tal cual
        p.save()
        p.setClipRegion(_minus(self.rect(), covered))
        p.drawPixmap(0, 0, self._under)
        p.restore()
        for i, r in enumerate(self.rects):
            x = out_quint(seg(self.t, i * self.STAGGER, i * self.STAGGER + self.EACH))
            if x <= 0:
                continue
            p.setOpacity(min(1.0, x * 1.25))
            dx = int((1 - x) * 46)
            p.drawPixmap(r.translated(dx, 0), self._under, r)
            if x < 1:                                         # filo carmesí que entra con la fila
                p.setOpacity(0.8 * (1 - x))
                p.fillRect(QRect(r.left() + dx, r.top(), 3, r.height()), QColor(*ACCENT))
        p.end()


def _minus(full: QRect, cut: QRect):
    from PySide6.QtGui import QRegion
    return QRegion(full).subtracted(QRegion(cut))


def cascade_rows(host: QWidget, rects, bg=None):
    if host is None or not _enabled() or not host.isVisible() or not rects:
        return None
    if bg is None:
        bg = host.palette().color(host.backgroundRole())
    return RowCascade(host, rects, bg).start()


# ── 8 · menús que se despliegan ─────────────────────────────────────────────────────────────────────
class MenuFx(QObject):
    """Cada menú aparece con un fundido corto y bajando unos píxeles (lo mueve el compositor: casi gratis)."""
    MS = 170
    DY = 8

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Show and isinstance(obj, QMenu) and _enabled():
            try:
                self._play(obj)
            except RuntimeError:
                pass
        return False

    def _play(self, menu: QMenu):
        from src.ui import frameclock as _fc
        c = _fc.clock()
        if c is None:
            return
        end = menu.pos()
        state = {"t0": None}
        menu.setWindowOpacity(0.0)
        menu.move(end.x(), end.y() - self.DY)

        def _tick(ms, m=menu, end=end):
            try:
                if state["t0"] is None:
                    state["t0"] = ms
                x = min(1.0, (ms - state["t0"]) / self.MS)
                e = out_cubic(x)
                m.setWindowOpacity(e)
                m.move(end.x(), int(round(end.y() - self.DY * (1 - e))))
                if x >= 1:
                    c.unsubscribe(_tick)
            except RuntimeError:
                c.unsubscribe(_tick)
        c.subscribe(_tick, menu)


def install_menu_fx(app) -> None:
    if app is None or getattr(app, "_menu_fx", None) is not None:
        return
    app._menu_fx = MenuFx(app)
    app.installEventFilter(app._menu_fx)
