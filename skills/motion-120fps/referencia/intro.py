"""
AutoPrevias — apertura animada («motion graphics») al abrir la app (v6.9.0).

Una tarjeta de bienvenida con el emblema de Radical Records que se descubre con una pincelada, un trazo de luz que
recorre el borde, anillos que se dibujan, una onda de audio que se levanta barra a barra, el nombre letra a letra y un
destello final. Después la tarjeta se funde mientras la ventana principal aparece.

Cómo se consigue que vaya a ≥120 fps:
  · Todo se dibuja en función del TIEMPO (`IntroArt.paint(p, t)`): el mismo instante da siempre el mismo dibujo, aunque
    algún fotograma llegue tarde no se acumula retraso, y se puede renderizar fuera de pantalla (pruebas y vídeo).
  · Lo caro (fondo, brillo rojo difuminado, emblema escalado, ruido) se prepara UNA vez a la resolución real de la
    pantalla; cada fotograma solo compone esas imágenes: ~1-3 ms en una pantalla Retina.
  · La ventana principal se construye ANTES de empezar (en ~0,15 s): durante la animación la interfaz no hace nada más.
  · Los fundidos de ventana (tarjeta y ventana principal) los hace la tarjeta gráfica del sistema (`windowOpacity`).
  · Lo mueve el reloj de fotogramas de la app (`frameclock`), a la frecuencia de la pantalla y nunca a menos de 120 fps.

Se salta con un clic o cualquier tecla. No sale con «Ahorro de recursos», con «reducir movimiento» del sistema, en el
modo seguro de Windows ni en las pruebas (`anim.enabled()`).
"""
from __future__ import annotations

import gc
import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetricsF, QGuiApplication, QImage,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient)
from PySide6.QtWidgets import QWidget

# ── tiempos (ms) ─────────────────────────────────────────────────────────────────────────────────────────────────────
OUTRO_START = 820           # la tarjeta empieza a fundirse y la ventana principal a aparecer
OUTRO_MS = 260
TOTAL_MS = OUTRO_START + OUTRO_MS

W, H = 640, 400             # tamaño lógico de la tarjeta
RADIUS = 22.0

ACCENT = QColor(255, 30, 56)
ACCENT_HOT = QColor(255, 84, 106)
WHITE = QColor(244, 245, 248)
MUTED = QColor(140, 147, 164)

EDITION_STYLE = {           # (texto, color de arriba, color de abajo, texto)
    "plus": ("PLUS", QColor(124, 58, 237), QColor(91, 33, 182), QColor(245, 243, 255)),
    "basic": ("BASIC", QColor(29, 78, 216), QColor(30, 58, 95), QColor(219, 234, 254)),
    "demo": ("DEMO", QColor(255, 30, 56), QColor(153, 0, 20), QColor(255, 241, 242)),
}


# ── curvas de movimiento ─────────────────────────────────────────────────────────────────────────────────────────────

def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else 1.0 if x >= 1.0 else x


def seg(t: float, a: float, b: float) -> float:
    """Progreso 0→1 de un tramo [a, b] (ms)."""
    return clamp01((t - a) / (b - a)) if b > a else (1.0 if t >= b else 0.0)


def out_cubic(x: float) -> float:
    return 1.0 - (1.0 - x) ** 3


def out_quint(x: float) -> float:
    return 1.0 - (1.0 - x) ** 5


def out_expo(x: float) -> float:
    return 1.0 if x >= 1.0 else 1.0 - 2.0 ** (-10.0 * x)


def in_out_cubic(x: float) -> float:
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def in_cubic(x: float) -> float:
    return x ** 3


def out_back(x: float, s: float = 1.9) -> float:
    x -= 1.0
    return 1.0 + (s + 1.0) * x ** 3 + s * x ** 2


def spring(x: float, k: float = 7.5, damp: float = 5.2) -> float:
    """Muelle amortiguado (se pasa un poco y se asienta): 0→1."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    return 1.0 - math.exp(-damp * x) * math.cos(k * x)


# ── utilidades de imagen ─────────────────────────────────────────────────────────────────────────────────────────────

def _soft_blur(img: QImage, factor: int = 10, passes: int = 2) -> QImage:
    """Desenfoque suave y barato (reducir y volver a ampliar con interpolación): para los halos de luz."""
    out = img
    for _ in range(passes):
        small = out.scaled(max(1, out.width() // factor), max(1, out.height() // factor),
                           Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        out = small.scaled(img.width(), img.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return out


def _tinted(img: QImage, color: QColor) -> QImage:
    out = QImage(img.size(), QImage.Format_ARGB32_Premultiplied)
    out.setDevicePixelRatio(img.devicePixelRatio())
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.drawImage(0, 0, img)
    p.setCompositionMode(QPainter.CompositionMode_SourceIn)
    p.fillRect(out.rect(), color)
    p.end()
    return out


def _load_font(px: float, weight=QFont.Bold) -> QFont:
    family = None
    try:
        from src.config import get_assets_dir
        f = get_assets_dir() / "fonts" / "Inter-Bold.otf"
        if f.exists():
            fid = QFontDatabase.addApplicationFont(str(f))
            fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            family = fams[0] if fams else None
    except Exception:
        family = None
    font = QFont(family) if family else QFont()
    font.setPixelSize(int(round(px)))
    font.setWeight(weight)
    font.setHintingPreference(QFont.PreferNoHinting)
    return font


def _emblem_image() -> QImage | None:
    try:
        from src.config import get_assets_dir
        for name in ("logo_emblem.png", "logo.png"):
            f = get_assets_dir() / name
            if f.exists():
                img = QImage(str(f))
                if not img.isNull():
                    return img.convertToFormat(QImage.Format_ARGB32_Premultiplied)
    except Exception:
        pass
    return None


# ── el dibujo ────────────────────────────────────────────────────────────────────────────────────────────────────────

class IntroArt:
    """Dibuja la apertura en cualquier instante `t` (ms). Prepara sus imágenes al crearse, a la resolución `dpr`."""

    EMBLEM_H = 132.0
    HALO_REST = 0.55
    EMBLEM_CY = 128.0
    RING_R = (88.0, 100.0)
    BARS = 33
    BAR_W = 4.0
    BAR_GAP = 4.0
    BARS_Y = 246.0
    TITLE = "AutoPrevias"
    TITLE_Y = 318.0
    SUB = "RADICAL RECORDS"
    SUB_Y = 352.0

    def __init__(self, edition: str = "plus", dpr: float = 1.0, w: int = W, h: int = H):
        self.w, self.h = w, h
        self.dpr = max(1.0, float(dpr))
        self.edition = edition if edition in EDITION_STYLE else "plus"
        self._rng = random.Random(1979)
        self._build_static()
        self._build_emblem()
        self._build_bars()
        self._build_text()
        self._build_sparks()

    # preparación ─────────────────────────────────────────────────────────────────────────────────────────────────────
    def _image(self, w: float, h: float) -> QImage:
        img = QImage(max(1, int(math.ceil(w * self.dpr))), max(1, int(math.ceil(h * self.dpr))),
                     QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(self.dpr)
        img.fill(Qt.transparent)
        return img

    def _build_static(self):
        w, h = self.w, self.h
        self.card = QPainterPath()
        self.card.addRoundedRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0), RADIUS, RADIUS)
        total = self.card.length()
        n = 720
        self._border_pts = [self.card.pointAtPercent(self.card.percentAtLength(total * i / n)) for i in range(n)]
        self._border_top = min(range(n), key=lambda i: abs(self._border_pts[i].x() - w / 2) + abs(self._border_pts[i].y()))
        bg = self._image(w, h)
        p = QPainter(bg)
        p.setRenderHint(QPainter.Antialiasing)
        p.setClipPath(self.card)
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor(16, 17, 23))
        g.setColorAt(1.0, QColor(7, 8, 11))
        p.fillRect(QRectF(0, 0, w, h), QBrush(g))
        # viñeta
        v = QRadialGradient(QPointF(w / 2, h * 0.42), w * 0.75)
        v.setColorAt(0.0, QColor(0, 0, 0, 0))
        v.setColorAt(1.0, QColor(0, 0, 0, 150))
        p.fillRect(QRectF(0, 0, w, h), QBrush(v))
        # grano de película (muy sutil, fijo)
        rng = random.Random(7)
        p.setPen(Qt.NoPen)
        for _ in range(int(w * h / 90)):
            a = rng.randint(4, 13)
            p.setBrush(QColor(255, 255, 255, a) if rng.random() < 0.5 else QColor(0, 0, 0, a + 6))
            p.drawRect(QRectF(rng.uniform(0, w), rng.uniform(0, h), 1.0, 1.0))
        # líneas finas de «escenario»
        p.setPen(QPen(QColor(255, 255, 255, 5), 1.0))
        for k in range(1, 8):
            y = h * k / 8.0
            p.drawLine(QPointF(0, y), QPointF(w, y))
        p.end()
        self.bg = bg
        # halo carmesí detrás del emblema
        glow = self._image(w, h)
        p = QPainter(glow)
        r = QRadialGradient(QPointF(w / 2, self.EMBLEM_CY + 6), 250)
        r.setColorAt(0.0, QColor(255, 30, 56, 120))
        r.setColorAt(0.35, QColor(255, 30, 56, 46))
        r.setColorAt(1.0, QColor(255, 30, 56, 0))
        p.fillRect(QRectF(0, 0, w, h), QBrush(r))
        p.end()
        self.halo = glow
        hr = QRectF(w / 2 - 250, self.EMBLEM_CY + 6 - 250, 500, 500).intersected(QRectF(0, 0, w, h))
        self.halo_rect = hr                                  # solo se compone donde hay halo
        self.halo_src = QRectF(hr.x() * self.dpr, hr.y() * self.dpr, hr.width() * self.dpr, hr.height() * self.dpr)
        # fondo con el halo ya «asentado» (a partir de ~0,8 s solo se dibuja esta imagen: una capa en vez de dos)
        settled = QImage(bg)
        p = QPainter(settled)
        p.setOpacity(self.HALO_REST)
        p.drawImage(self.halo_rect, glow, self.halo_src)
        p.end()
        self.bg_settled = settled

    def _build_emblem(self):
        src = _emblem_image()
        eh = self.EMBLEM_H
        if src is None:
            self.emblem = None
            self.emblem_glow = None
            self.ew, self.eh = eh * 1.2, eh
            return
        ew = eh * src.width() / max(1, src.height())
        self.ew, self.eh = ew, eh
        # el emblema se guarda a 1,2× para poder llegar desde «más cerca» sin perder nitidez
        big = src.scaled(int(ew * self.dpr * 1.2), int(eh * self.dpr * 1.2), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        big.setDevicePixelRatio(self.dpr * 1.2)
        self.emblem = big
        pad = 40
        gl = self._image(ew + pad * 2, eh + pad * 2)
        p = QPainter(gl)
        p.drawImage(QRectF(pad, pad, ew, eh), _tinted(big, ACCENT))
        p.end()
        self.emblem_glow = _soft_blur(gl, factor=12, passes=2)
        self.glow_pad = pad

    def _build_bars(self):
        n = self.BARS
        rng = random.Random(42)
        hs = []
        for i in range(n):
            x = (i - (n - 1) / 2) / ((n - 1) / 2)                 # -1 … 1
            env = math.exp(-2.2 * x * x)                          # más alto en el centro, como una previa
            beat = 0.62 + 0.38 * abs(math.sin(i * 1.7 + 0.4))
            hs.append(3.0 + 23.0 * env * beat * (0.75 + 0.25 * rng.random()))
        self.bar_heights = hs

    def _build_text(self):
        self.title_font = _load_font(34)
        self.title_font.setLetterSpacing(QFont.AbsoluteSpacing, -0.4)
        fm = QFontMetricsF(self.title_font)
        total = fm.horizontalAdvance(self.TITLE)
        x = (self.w - total) / 2
        self.title_glyphs = []
        for i, ch in enumerate(self.TITLE):
            path = QPainterPath()
            path.addText(QPointF(0, 0), self.title_font, ch)
            self.title_glyphs.append((x, path))
            x += fm.horizontalAdvance(self.TITLE[: i + 1]) - fm.horizontalAdvance(self.TITLE[:i])
        self.title_w = total
        self.sub_font = _load_font(10.5)
        self.pill_font = _load_font(10.5)
        self.pill_font.setLetterSpacing(QFont.AbsoluteSpacing, 2.0)

    def _build_sparks(self):
        rng = random.Random(9)
        self.sparks = []
        for _ in range(16):
            self.sparks.append((rng.uniform(-150, 150), rng.uniform(0, 1), rng.uniform(26, 70), rng.uniform(0.9, 2.2),
                                rng.uniform(380, 760)))

    # dibujo de un fotograma ──────────────────────────────────────────────────────────────────────────────────────────
    def paint(self, p: QPainter, t: float, outro: bool = True) -> None:
        """Dibuja el instante `t` (ms) en (0, 0, w, h). `outro=False` deja fuera el zoom de salida (vídeo de muestra)."""
        w, h = self.w, self.h
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        if outro and t > OUTRO_START:
            k = in_cubic(seg(t, OUTRO_START, TOTAL_MS))
            sc = 1.0 + 0.035 * k
            p.translate(w / 2, h / 2)
            p.scale(sc, sc)
            p.translate(-w / 2, -h / 2)
        # halo: aparece con el emblema, da un golpe y se asienta
        halo = self.HALO_REST * out_cubic(seg(t, 60, 420)) + 0.45 * math.exp(-((t - 470) / 170.0) ** 2) * (1.0 if t > 0 else 0)
        if t >= 420 and abs(halo - self.HALO_REST) < 0.004:
            p.drawImage(QRectF(0, 0, w, h), self.bg_settled)   # el fondo ya trae las esquinas redondeadas (sin recorte)
        else:
            p.drawImage(QRectF(0, 0, w, h), self.bg)
            if halo > 0.01:
                p.setOpacity(min(1.0, halo))
                p.drawImage(self.halo_rect, self.halo, self.halo_src)
                p.setOpacity(1.0)
        self._paint_rings(p, t)
        self._paint_emblem(p, t)
        self._paint_bars(p, t)
        self._paint_sparks(p, t)
        self._paint_title(p, t)
        self._paint_sub(p, t)
        self._paint_pill(p, t)
        self._paint_border(p, t)
        p.restore()

    def _paint_border(self, p: QPainter, t: float):
        k = in_out_cubic(seg(t, 40, 560))
        base = QColor(ACCENT)
        settle = seg(t, 560, 820)
        if k >= 1.0:
            base.setAlpha(int(150 - 75 * settle))
            p.setPen(QPen(base, 1.4))
            p.setBrush(Qt.NoBrush)
            p.drawPath(self.card)
            return
        if k <= 0.0:
            return
        # dos trazos que salen del centro de arriba y se encuentran abajo (puntos del borde precalculados)
        pts_all, top = self._border_pts, self._border_top
        n = len(pts_all)
        reach = int(k * n / 2)
        for direction in (1, -1):
            idx = [(top + direction * i) % n for i in range(0, reach + 1, 2)]
            if len(idx) < 2:
                continue
            path = QPainterPath(pts_all[idx[0]])
            for j in idx[1:]:
                path.lineTo(pts_all[j])
            col = QColor(ACCENT)
            col.setAlpha(200)
            p.setPen(QPen(col, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            head = pts_all[idx[-1]]
            g = QRadialGradient(head, 16)
            g.setColorAt(0.0, QColor(255, 210, 216, 230))
            g.setColorAt(0.25, QColor(255, 60, 84, 150))
            g.setColorAt(1.0, QColor(255, 30, 56, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(head, 16, 16)

    def _paint_rings(self, p: QPainter, t: float):
        cx, cy = self.w / 2, self.EMBLEM_CY
        for idx, r in enumerate(self.RING_R):
            a0 = 160 + idx * 90
            k = out_quint(seg(t, a0, a0 + 640))
            if k <= 0:
                continue
            fade = 1.0 - 0.45 * seg(t, 700, 1000)
            rot = (t * (0.055 if idx == 0 else -0.04)) % 360
            span = (300 if idx == 0 else 220) * k
            col = QColor(ACCENT if idx == 0 else WHITE)
            col.setAlpha(int((95 if idx == 0 else 38) * fade))
            pen = QPen(col, 1.3 if idx == 0 else 1.0, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            rect = QRectF(cx - r, cy - r, 2 * r, 2 * r)
            p.drawArc(rect, int((90 + rot) * 16), int(span * 16))
            if idx == 0 and k < 1.0:                          # punta brillante del anillo
                ang = math.radians(90 + rot + span)
                tip = QPointF(cx + r * math.cos(ang), cy - r * math.sin(ang))
                g = QRadialGradient(tip, 9)
                g.setColorAt(0.0, QColor(255, 220, 225, 220))
                g.setColorAt(1.0, QColor(255, 30, 56, 0))
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(g))
                p.drawEllipse(tip, 9, 9)

    def _paint_emblem(self, p: QPainter, t: float):
        cx, cy = self.w / 2, self.EMBLEM_CY
        reveal = out_cubic(seg(t, 110, 560))
        if reveal <= 0:
            return
        sc = 1.18 - 0.18 * out_expo(seg(t, 90, 760))
        ew, eh = self.ew * sc, self.eh * sc
        if self.emblem_glow is not None:
            g_op = 0.9 * math.exp(-((t - 480) / 190.0) ** 2) + 0.42 * out_cubic(seg(t, 300, 700))
            if g_op > 0.01:
                pad = self.glow_pad * sc
                p.setOpacity(min(1.0, g_op) * reveal)
                p.drawImage(QRectF(cx - ew / 2 - pad, cy - eh / 2 - pad, ew + 2 * pad, eh + 2 * pad), self.emblem_glow)
                p.setOpacity(1.0)
        if self.emblem is None:
            return
        sweep = seg(t, 640, 960)
        if reveal >= 1.0 and not (0.0 < sweep < 1.0):       # ya entero y sin destello: la imagen tal cual
            p.drawImage(QRectF(cx - ew / 2, cy - eh / 2, ew, eh), self.emblem)
            return
        # pincelada: una máscara diagonal suave que avanza de abajo-izquierda a arriba-derecha
        img = QImage(self.emblem.size(), QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(self.emblem.devicePixelRatio())
        img.fill(Qt.transparent)
        q = QPainter(img)
        q.drawImage(0, 0, self.emblem)
        iw, ih = img.width() / img.devicePixelRatio(), img.height() / img.devicePixelRatio()
        if reveal < 1.0:
            q.setCompositionMode(QPainter.CompositionMode_DestinationIn)
            diag = iw + ih
            pos = -0.25 * diag + reveal * 1.5 * diag
            g = QLinearGradient(QPointF(0, ih), QPointF(iw, 0))
            a = clamp01((pos - 0.18 * diag) / diag)
            b = clamp01(pos / diag)
            g.setColorAt(0.0, QColor(0, 0, 0, 255))
            g.setColorAt(max(0.0, min(a, 0.999)), QColor(0, 0, 0, 255))
            g.setColorAt(max(0.001, b), QColor(0, 0, 0, 0))
            g.setColorAt(1.0, QColor(0, 0, 0, 0))
            q.fillRect(QRectF(0, 0, iw, ih), QBrush(g))
        if 0.0 < sweep < 1.0:                                 # destello que cruza el emblema
            q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
            x = -0.4 * iw + in_out_cubic(sweep) * 1.8 * iw
            g = QLinearGradient(QPointF(x - 0.22 * iw, 0), QPointF(x + 0.22 * iw, ih * 0.35))
            g.setColorAt(0.0, QColor(255, 255, 255, 0))
            g.setColorAt(0.5, QColor(255, 255, 255, 235))
            g.setColorAt(1.0, QColor(255, 255, 255, 0))
            q.fillRect(QRectF(0, 0, iw, ih), QBrush(g))
            q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
            tint = QColor(255, 70, 92, int(70 * math.sin(math.pi * sweep)))
            q.fillRect(QRectF(0, 0, iw, ih), tint)
        q.end()
        p.drawImage(QRectF(cx - ew / 2, cy - eh / 2, ew, eh), img)

    def _paint_bars(self, p: QPainter, t: float):
        n = self.BARS
        step = self.BAR_W + self.BAR_GAP
        x0 = self.w / 2 - (n * step - self.BAR_GAP) / 2
        cy = self.BARS_Y
        mid = (n - 1) / 2
        p.setPen(Qt.NoPen)
        for i, hmax in enumerate(self.bar_heights):
            start = 300 + abs(i - mid) * 13
            k = spring(seg(t, start, start + 520))
            if k <= 0.0:
                continue
            live = 1.0 + 0.16 * math.sin(t / 95.0 + i * 0.62) * seg(t, start + 300, start + 600)
            hh = max(1.2, hmax * k * live)
            x = x0 + i * step
            dist = abs(i - mid) / mid
            col = QColor(ACCENT_HOT) if dist < 0.18 else QColor(ACCENT)
            col.setAlpha(int(255 * (1.0 - 0.55 * dist) * clamp01(k * 2)))
            p.setBrush(col)
            p.drawRoundedRect(QRectF(x, cy - hh, self.BAR_W, hh * 2), self.BAR_W / 2, self.BAR_W / 2)
        # línea base que se dibuja desde el centro
        k = out_cubic(seg(t, 230, 620))
        if k > 0:
            half = (n * step) / 2 * k + 30 * k
            g = QLinearGradient(QPointF(self.w / 2 - half, cy), QPointF(self.w / 2 + half, cy))
            g.setColorAt(0.0, QColor(255, 30, 56, 0))
            g.setColorAt(0.5, QColor(255, 30, 56, 120))
            g.setColorAt(1.0, QColor(255, 30, 56, 0))
            p.setPen(QPen(QBrush(g), 1.0))
            p.drawLine(QPointF(self.w / 2 - half, cy), QPointF(self.w / 2 + half, cy))
            p.setPen(Qt.NoPen)

    def _paint_sparks(self, p: QPainter, t: float):
        p.setPen(Qt.NoPen)
        for dx, ph, rise, r, t0 in self.sparks:
            life = seg(t, t0, t0 + 650)
            if life <= 0.0 or life >= 1.0:
                continue
            a = math.sin(math.pi * life)
            x = self.w / 2 + dx + 8 * math.sin(life * 6 + ph * 6)
            y = self.BARS_Y - 8 - rise * out_cubic(life)
            col = QColor(255, 90, 110, int(170 * a))
            p.setBrush(col)
            p.drawEllipse(QPointF(x, y), r, r)

    def _paint_title(self, p: QPainter, t: float):
        p.setPen(Qt.NoPen)
        n = len(self.title_glyphs)
        for i, (x, path) in enumerate(self.title_glyphs):
            a0 = 400 + i * 26
            k = out_cubic(seg(t, a0, a0 + 420))
            if k <= 0:
                continue
            dy = 18.0 * (1.0 - k)
            col = QColor(WHITE)
            col.setAlpha(int(255 * k))
            p.save()
            p.translate(x, self.TITLE_Y + dy)
            if k < 1.0:
                sk = 1.0 - 0.06 * (1.0 - k)
                p.scale(1.0, sk)
            p.setBrush(col)
            p.drawPath(path)
            p.restore()
        # brillo que recorre el título al final
        sweep = seg(t, 700, 1000)
        if 0 < sweep < 1:
            x0 = (self.w - self.title_w) / 2
            x = x0 - 60 + in_out_cubic(sweep) * (self.title_w + 120)
            g = QLinearGradient(QPointF(x - 40, 0), QPointF(x + 40, 0))
            g.setColorAt(0.0, QColor(255, 255, 255, 0))
            g.setColorAt(0.5, QColor(255, 120, 138, 200))
            g.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.save()
            clip = QPainterPath()
            for gx, path in self.title_glyphs:
                clip.addPath(path.translated(gx, self.TITLE_Y))
            p.setClipPath(clip, Qt.IntersectClip)
            p.fillRect(QRectF(x - 40, self.TITLE_Y - 40, 80, 50), QBrush(g))
            p.restore()

    def _paint_sub(self, p: QPainter, t: float):
        k = out_cubic(seg(t, 560, 900))
        if k <= 0:
            return
        f = QFont(self.sub_font)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 4.0 + 10.0 * (1.0 - k))
        p.setFont(f)
        col = QColor(ACCENT)
        col.setAlpha(int(230 * k))
        p.setPen(col)
        fm = QFontMetricsF(f)
        tw = fm.horizontalAdvance(self.SUB)
        line = 26.0 * out_cubic(seg(t, 620, 900))
        p.drawText(QPointF((self.w - tw) / 2, self.SUB_Y), self.SUB)
        if line > 0.5:
            c2 = QColor(ACCENT)
            c2.setAlpha(int(140 * k))
            p.setPen(QPen(c2, 1.0))
            yl = self.SUB_Y - fm.capHeight() / 2
            p.drawLine(QPointF((self.w - tw) / 2 - 12 - line, yl), QPointF((self.w - tw) / 2 - 12, yl))
            p.drawLine(QPointF((self.w + tw) / 2 + 12, yl), QPointF((self.w + tw) / 2 + 12 + line, yl))

    def _paint_pill(self, p: QPainter, t: float):
        k = seg(t, 620, 900)
        if k <= 0:
            return
        text, c1, c2, ct = EDITION_STYLE[self.edition]
        fm = QFontMetricsF(self.pill_font)
        pw, ph = fm.horizontalAdvance(text) + 26, 24.0
        x, y = self.w - 22 - pw, 22.0
        s = out_back(k)
        p.save()
        p.translate(x + pw / 2, y + ph / 2)
        p.scale(max(0.0, s), max(0.0, s))
        p.setOpacity(clamp01(k * 1.6))
        g = QLinearGradient(QPointF(-pw / 2, 0), QPointF(pw / 2, 0))
        g.setColorAt(0.0, c2)
        g.setColorAt(1.0, c1)
        p.setPen(QPen(QColor(255, 255, 255, 46), 1.0))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(QRectF(-pw / 2, -ph / 2, pw, ph), ph / 2, ph / 2)
        p.setFont(self.pill_font)
        p.setPen(ct)
        p.drawText(QRectF(-pw / 2, -ph / 2, pw, ph), Qt.AlignCenter, text)
        p.restore()

    def render(self, t: float, outro: bool = True) -> QImage:
        """Un fotograma suelto (fuera de pantalla): para pruebas y el vídeo de muestra."""
        img = self._image(self.w, self.h)
        p = QPainter(img)
        self.paint(p, t, outro=outro)
        p.end()
        return img


# ── la ventana ───────────────────────────────────────────────────────────────────────────────────────────────────────

def should_play() -> bool:
    try:
        from src.ui import anim
        return anim.enabled()
    except Exception:
        return False


class OpeningIntro(QWidget):
    """Tarjeta de apertura. `play(main_window)` la enseña, anima y al final funde a la ventana principal (que ya debe
    estar construida). Emite `finished` al acabar (también si se salta o si algo falla)."""

    finished = Signal()

    def __init__(self, edition: str = "plus", screen=None):
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(W, H)
        self.setWindowTitle("AutoPrevias")
        scr = screen or QGuiApplication.primaryScreen()
        dpr = scr.devicePixelRatio() if scr is not None else 1.0
        self.art = IntroArt(edition, dpr=dpr)
        self._t0 = None
        self._t = 0.0
        self._main = None
        self._done = False
        self._skip_at = None
        self._gc_was = gc.isenabled()
        self.frames = 0

    # ciclo ───────────────────────────────────────────────────────────────────────────────────────────────────────────
    def play(self, main_window=None, center=None) -> None:
        from src.ui import frameclock
        self._main = main_window
        if center is None and main_window is not None:
            center = main_window.frameGeometry().center()
        if center is None:
            scr = QGuiApplication.primaryScreen()
            center = scr.availableGeometry().center() if scr is not None else None
        if center is not None:
            self.move(int(center.x() - W / 2), int(center.y() - H / 2))
        clk = frameclock.clock()
        if clk is None:
            self._finish()
            return
        if self._main is not None:
            try:                                   # la ventana principal ya está pintada (invisible): sin tirones luego
                self._main.setWindowOpacity(0.0)
                self._main.show()
            except Exception:
                pass
        self.setWindowOpacity(1.0)
        self.show()
        self.raise_()
        gc.disable()                               # sin pausas del recolector de basura durante la animación
        self._t0 = clk.now()
        clk.subscribe(self._tick, self)
        QTimer.singleShot(TOTAL_MS + 1500, self, self._finish)     # red de seguridad: nunca se queda a medias

    def skip(self) -> None:
        """Salta directamente al fundido final."""
        if self._done or self._t0 is None:
            return
        if self._t < OUTRO_START:
            self._t0 -= (OUTRO_START - self._t)

    def _tick(self, ms: int) -> None:
        if self._done or self._t0 is None:
            return
        self._t = float(ms - self._t0)
        self.frames += 1
        t = self._t
        if t >= OUTRO_START:
            k = seg(t, OUTRO_START, TOTAL_MS)
            self.setWindowOpacity(1.0 - in_cubic(k) * 1.0 if k < 1 else 0.0)
            if self._main is not None:
                try:
                    self._main.setWindowOpacity(out_cubic(k))
                except RuntimeError:
                    self._main = None
        if t >= TOTAL_MS:
            self._finish()
            return
        self.update()

    def _finish(self) -> None:
        if self._done:
            return
        self._done = True
        try:
            from src.ui import frameclock
            clk = frameclock.clock()
            if clk is not None:
                clk.unsubscribe(self._tick)
        except Exception:
            pass
        if self._main is not None:
            try:
                self._main.setWindowOpacity(1.0)
                if not self._main.isVisible():
                    self._main.show()
                self._main.raise_()
                self._main.activateWindow()
            except RuntimeError:
                pass
        try:
            self.hide()
        except RuntimeError:
            pass
        if self._gc_was:
            gc.enable()
        try:
            gc.freeze()                            # lo creado al arrancar ya no lo revisa el recolector: pausas más cortas
        except Exception:
            pass
        self.finished.emit()
        self.deleteLater()

    # eventos ─────────────────────────────────────────────────────────────────────────────────────────────────────────
    def paintEvent(self, _e):
        p = QPainter(self)
        try:
            self.art.paint(p, self._t)
        finally:
            p.end()

    def mousePressEvent(self, e):
        self.skip()
        e.accept()

    def keyPressEvent(self, e):
        self.skip()
        e.accept()


def run(main_window, edition: str = "plus", on_done=None) -> OpeningIntro | None:
    """Enseña la apertura y al terminar deja `main_window` visible y llama a `on_done()`.
    Si no toca animar (o algo falla) enseña la ventana al instante y llama a `on_done()` igualmente."""
    def _plain():
        try:
            main_window.setWindowOpacity(1.0)
            main_window.show()
        except Exception:
            pass
        if on_done:
            on_done()

    if not should_play():
        _plain()
        return None
    try:
        intro = OpeningIntro(edition, screen=main_window.screen() if main_window is not None else None)
        if on_done:
            intro.finished.connect(on_done)
        intro.play(main_window)
        main_window._opening_intro = intro
        return intro
    except Exception:
        _plain()
        return None
