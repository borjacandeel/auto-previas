"""Pantalla de análisis con motion graphics y porcentaje REAL (v6.9.1).

- El porcentaje sigue al análisis de verdad: el trabajador avisa en cada paso «estoy en el X % y espero llegar al
  Y % en Z segundos» (lo que tarda cada paso se aprende en cada equipo, ver `src/analysis/eta.py`). Entre avisos la
  cifra avanza con el reloj real, nunca adelanta al siguiente paso, nunca retrocede y, si un paso acaba antes de lo
  previsto, se pone al día deslizándose (sin saltos). Al terminar llega al 100 %, celebra un instante y sigue.
- Se dibuja todo con QPainter al ritmo del reloj de la app (≥120 fps) en un lienzo de tamaño fijo: anillo de
  progreso con punta brillante, órbitas, el logo que respira, la forma de onda REAL del tema que se va «escaneando»,
  los datos que ya se conocen (BPM y tonalidad) y los cuatro pasos con su marca de hecho.
"""
from __future__ import annotations

import math
import time

from PySide6.QtCore import Qt, QPointF, QRect, QRectF
from PySide6.QtGui import (
    QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from src import i18n
from src.ui import intro as _ix

W, H = 600, 560
CX = W / 2
RING_CY = 142.0
R = 96.0
WAVE_X0, WAVE_X1 = 50.0, 550.0
WAVE_CY, WAVE_H = 450.0, 52.0
STEP_Y = 512.0
TEXT_TOP, TEXT_H = 256.0, 158.0          # capa de textos (cifra, nombre, estado, datos)
STEPS_TOP, STEPS_H = 494.0, 50.0         # capa de la fila de pasos
STEPS = ("Audio", "BPM y tono", "Estructura", "Previa")

BG = "#0a0b0e"
TRACK = "#1b1e26"
TEXT = "#eceef2"
TEXT_MID = "#8c93a4"
TEXT_DIM = "#555b6a"
ACCENT = "#ff1e38"
ORANGE = "#ff8c00"
HOT = "#ff546a"

GLOW_ALPHA = 0.62    # resplandor del logo
RING_BOX = (CX - R - 44, RING_CY - R - 44, 2 * R + 88, 2 * R + 88)
HOLD_S = 0.38        # el 100 % se ve un instante antes de pasar a la previa
CATCH_TAU = 0.11     # suavidad al ponerse al día con un paso real (s)
FINAL_TAU = 0.075


def _ease_seg(x: float) -> float:
    """Avance dentro de un paso según el tiempo: casi lineal hasta lo esperado y, si se alarga, se acerca muy
    despacio al siguiente hito sin llegar nunca (así nunca dice más de lo que de verdad lleva)."""
    if x <= 0:
        return 0.0
    k = 2.2
    base = (1 - math.exp(-k * min(x, 1.0))) / (1 - math.exp(-k))
    if x <= 1.0:
        return 0.93 * base
    return 0.93 + 0.06 * (1 - math.exp(-(x - 1.0) * 0.9))


class ProgressModel:
    """Lógica del porcentaje (sin Qt): avance por tiempo real entre hitos, monótono y suave."""

    def __init__(self, now: float = 0.0):
        self.reset(now)

    def reset(self, now: float) -> None:
        self.seg = (0.0, 0.0, 1.0, now)
        self.shown = 0.0
        self.final = False
        self.full_at: float | None = None
        self._last = now

    def on_stage(self, a: float, b: float, expected: float, now: float) -> None:
        if a >= 100.0:
            self.final = True
            return
        a = max(a, self.seg[0])                 # un hito nunca va hacia atrás
        b = max(a, b)
        self.seg = (a, b, max(0.05, float(expected)), now)

    def target(self, now: float) -> float:
        if self.final:
            return 100.0
        a, b, exp, t0 = self.seg
        return a + (b - a) * _ease_seg((now - t0) / exp)

    def step(self, now: float) -> float:
        dt = max(0.0, now - self._last)
        self._last = now
        tgt = self.target(now)
        tau = FINAL_TAU if self.final else CATCH_TAU
        nv = self.shown + (tgt - self.shown) * (1 - math.exp(-dt / tau)) if dt > 0 else self.shown
        if self.final and 100.0 - nv < 0.35:
            nv = 100.0
        self.shown = min(100.0, max(self.shown, nv))
        if self.shown >= 100.0 and self.full_at is None:
            self.full_at = now
        return self.shown

    def snap(self, value: float) -> None:
        """Sin animaciones: se enseña el valor real al momento."""
        self.shown = min(100.0, max(self.shown, value))


class AnalysisStage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(W, H)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.model = ProgressModel(time.perf_counter())
        self._live = False
        self._t0 = time.perf_counter()
        self._now = self._t0
        self._file = ""
        self._status = ""
        self._status_prev = ""
        self._status_t = -10.0
        self._env: list[float] | None = None
        self._env_t = 0.0
        self._facts: dict | None = None
        self._facts_t = 0.0
        self._step_idx = -1
        self._step_t: list[float] = [-10.0] * (len(STEPS) + 1)
        self._done_cb = None
        self._dpr = 0.0
        self._fonts = None

    # ── recursos (a la resolución de la pantalla) ───────────────────────────────────────────────────────────
    def _ensure_assets(self, dpr: float | None = None):
        dpr = max(1.0, float(dpr if dpr is not None else self.devicePixelRatioF()))
        if abs(dpr - self._dpr) < 1e-3 and self._fonts is not None:
            return
        self._dpr = dpr
        self._fonts = {
            "pct": _ix._load_font(50), "pct_s": _ix._load_font(20), "file": _ix._load_font(15),
            "status": _ix._load_font(11.5, QFont.Medium), "chip": _ix._load_font(12), "step": _ix._load_font(10.5),
        }
        self._fm_pct = QFontMetricsF(self._fonts["pct"])
        self._fm_pct_s = QFontMetricsF(self._fonts["pct_s"])
        self._fm_file = QFontMetricsF(self._fonts["file"])
        self._fm_chip = QFontMetricsF(self._fonts["chip"])
        # halo de fondo (precalculado)
        hs = 2 * (R + 120)
        halo = QImage(int(hs * dpr), int(hs * dpr), QImage.Format_ARGB32_Premultiplied)
        halo.setDevicePixelRatio(dpr)
        halo.fill(Qt.transparent)
        p = QPainter(halo)
        p.setRenderHint(QPainter.Antialiasing)
        g = QRadialGradient(QPointF(hs / 2, hs / 2), hs / 2)
        c0 = QColor(ACCENT); c0.setAlpha(46)
        c1 = QColor(ACCENT); c1.setAlpha(14)
        c2 = QColor(ACCENT); c2.setAlpha(0)
        g.setColorAt(0.0, c0); g.setColorAt(0.45, c1); g.setColorAt(1.0, c2)
        p.fillRect(QRectF(0, 0, hs, hs), g)
        p.end()
        self._halo, self._halo_s = halo, hs
        bg = QImage(int(W * dpr), int(H * dpr), QImage.Format_ARGB32_Premultiplied)
        bg.setDevicePixelRatio(dpr)
        bg.fill(QColor(BG))
        q = QPainter(bg)
        q.drawImage(QRectF(CX - hs / 2, RING_CY - hs / 2, hs, hs), halo)
        q.end()
        self._bg = bg
        base = bg.copy()
        q = QPainter(base)
        q.setRenderHint(QPainter.Antialiasing)
        tp = QPen(QColor(TRACK), 6.0)
        q.setPen(tp)
        q.drawEllipse(QPointF(CX, RING_CY), R, R)
        q.end()
        self._base = base                  # fondo + halo + pista del anillo + logo (cuando ya ha entrado)
        self._wave_cache = None
        self._layers = {}
        self._arc_img = None
        # logo y su resplandor
        src = _ix._emblem_image()
        self._emb = None
        if src is not None:
            eh = 104.0
            ew = eh * src.width() / max(1, src.height())
            img = src.scaled(int(ew * dpr), int(eh * dpr), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            img.setDevicePixelRatio(dpr)
            pad = 34
            gl = QImage(int((ew + 2 * pad) * dpr), int((eh + 2 * pad) * dpr), QImage.Format_ARGB32_Premultiplied)
            gl.setDevicePixelRatio(dpr)
            gl.fill(Qt.transparent)
            q = QPainter(gl)
            q.drawImage(QRectF(pad, pad, ew, eh), _ix._tinted(img, QColor(ACCENT)))
            q.end()
            self._emb = (img, _ix._soft_blur(gl, factor=10, passes=2), ew, eh, pad)
            q = QPainter(self._base)
            q.setOpacity(GLOW_ALPHA)
            q.drawImage(QPointF(round((CX - ew / 2 - pad) * dpr) / dpr, round((RING_CY - eh / 2 - pad) * dpr) / dpr),
                        self._emb[1])
            q.setOpacity(1.0)
            q.drawImage(QPointF(round((CX - ew / 2) * dpr) / dpr, round((RING_CY - eh / 2) * dpr) / dpr), img)
            q.end()

    # ── API ──────────────────────────────────────────────────────────────────────────────────────────────────
    def start(self, filename: str, live: bool) -> None:
        now = time.perf_counter()
        self.model.reset(now)
        self._t0 = self._now = now
        self._file = filename
        self._status = ""
        self._status_prev = ""
        self._status_t = -10.0
        self._env = None
        self._facts = None
        self._step_idx = -1
        self._step_t = [-10.0] * (len(STEPS) + 1)
        self._done_cb = None
        self._live = bool(live)
        self._arc_img = None
        self.update()

    def set_status(self, msg: str) -> None:
        text = i18n.translate(msg or "")
        if text != self._status:
            self._status_prev = self._status
            self._status = text
            self._status_t = self._now - self._t0
            if not self._live:
                self.update()

    def set_stage(self, a: float, b: float, expected: float, msg: str) -> None:
        now = time.perf_counter()
        self.model.on_stage(a, b, expected, now)
        if a >= 100.0:
            self._advance_step(len(STEPS), now)
        else:
            self._advance_step(min(len(STEPS) - 1, self._step_idx + 1), now)
        self.set_status(msg)
        if not self._live:
            self.model.snap(100.0 if a >= 100 else a)
            self.update()

    def _advance_step(self, idx: int, now: float) -> None:
        while self._step_idx < idx:
            self._step_idx += 1
            self._step_t[self._step_idx] = now - self._t0

    def set_progress(self, pct: float, msg: str) -> None:
        """Compatibilidad: un aviso suelto (sin tiempos) solo cambia el texto; sin animaciones, también la cifra."""
        self.set_status(msg)
        if not self._live:
            self.model.snap(float(pct))
            self.update()

    def set_envelope(self, env) -> None:
        try:
            self._env = [max(0.0, min(1.0, float(v))) for v in env][:400] or None
        except Exception:
            self._env = None
        self._env_t = time.perf_counter() - self._t0
        if not self._live:
            self.update()

    def set_facts(self, facts: dict) -> None:
        self._facts = dict(facts or {})
        self._facts_t = time.perf_counter() - self._t0
        if not self._live:
            self.update()

    def finish(self, callback) -> None:
        """Llega al 100 %, lo enseña un instante y llama a `callback`. Sin animaciones, al momento."""
        self.model.final = True
        self._advance_step(len(STEPS), time.perf_counter())
        if not self._live:
            self.model.snap(100.0)
            self.update()
            if callback:
                callback()
            return
        self._done_cb = callback

    def tick(self, now: float) -> None:
        self._now = now
        before = self.percent
        self.model.step(now)
        cb = self._done_cb
        if cb is not None and self.model.full_at is not None and now - self.model.full_at >= HOLD_S:
            self._done_cb = None
            cb()
        # Solo se repinta lo que se mueve (anillo, onda y paso en curso); el resto, cuando cambia.
        t = now - self._t0
        full_t = (now - self.model.full_at) if self.model.full_at is not None else -1.0
        busy_text = (self.percent != before or t - self._status_t < 0.4 or
                     (self._facts is not None and t - self._facts_t < 0.7))
        busy_steps = any(0 <= t - st < 0.45 for st in self._step_t)
        if t < 1.0 or 0 <= full_t < 0.8:
            self.update()
            return
        self.update(int(CX - R - 44), int(RING_CY - R - 44), int(2 * R + 88), int(2 * R + 88))
        self.update(int(WAVE_X0 - 30), int(WAVE_CY - WAVE_H / 2 - 10), int(WAVE_X1 - WAVE_X0 + 60), int(WAVE_H + 20))
        if busy_text:
            self.update(0, int(TEXT_TOP), W, int(TEXT_H))
        if busy_steps:
            self.update(0, int(STEPS_TOP), W, int(STEPS_H))
        elif 0 <= self._step_idx < len(STEPS):
            x = self._step_xs()[self._step_idx]
            self.update(int(x - 16), int(STEP_Y - 16), 32, 32)

    @property
    def percent(self) -> int:
        return int(math.floor(self.model.shown + 1e-6))

    # ── dibujo ───────────────────────────────────────────────────────────────────────────────────────────────
    def paintEvent(self, _e):
        self._ensure_assets()
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            self.paint_frame(p, _e.region())
        finally:
            p.end()

    def paint_frame(self, p: QPainter, region=None) -> None:
        t = (self._now - self._t0) if self._live else 10.0      # s desde que empezó (entradas)
        v = self.model.shown
        full_t = (self._now - self.model.full_at) if (self._live and self.model.full_at is not None) else (
            10.0 if v >= 100 else -1.0)
        # Cada fotograma solo dibuja lo que se mueve; lo demás son capas ya hechas que se copian (así la animación
        # apenas ocupa al programa y el análisis, que corre a la vez, no se frena).
        def need(x, y, w, h):
            return region is None or region.intersects(QRect(int(x), int(y), int(w), int(h)))

        steady = self._live and t >= 1.0 and not (0 <= full_t < 0.8)
        p.setRenderHint(QPainter.SmoothPixmapTransform, not steady)   # en reposo nada se escala: copias directas
        p.save()
        p.setCompositionMode(QPainter.CompositionMode_Source)
        src = self._base if steady else self._bg
        if region is None:
            p.drawImage(QPointF(0, 0), src)
        else:
            d = self._dpr
            for r in region:                       # solo los trozos que se repintan (copias pequeñas)
                p.drawImage(QRectF(r), src, QRectF(r.x() * d, r.y() * d, r.width() * d, r.height() * d))
        p.restore()
        if need(*RING_BOX):
            if steady:
                self._paint_ring_steady(p, t, v)
            else:
                self._paint_ring(p, t, v, full_t)
        if not need(0, TEXT_TOP, W, H - TEXT_TOP):
            return
        q = lambda x: int(round(x * 240))
        e1 = q(_ix.clamp01((t - 0.12) / 0.45))
        e2 = q(_ix.clamp01((t - 0.22) / 0.45))
        sdt = (t - self._status_t) if self._live else 1.0
        cdt = (t - self._facts_t) if (self._live and self._facts) else 9.0
        key = (int(math.floor(v + 1e-6)), self._file, self._status, self._status_prev, e1, e2,
               q(sdt) if sdt < 0.4 else -1, repr(sorted((self._facts or {}).items())), q(cdt) if cdt < 0.7 else -1)
        if need(0, TEXT_TOP, W, TEXT_H):
            img = self._layer("texts", TEXT_TOP, TEXT_H, key,
                              lambda pp: (self._paint_texts(pp, t, v), self._paint_chips(pp, t)))
            p.drawImage(QPointF(0, TEXT_TOP), img)
        if need(WAVE_X0 - 30, WAVE_CY - WAVE_H / 2 - 10, WAVE_X1 - WAVE_X0 + 60, WAVE_H + 20):
            self._paint_wave(p, t, v, full_t)
        if not need(0, STEPS_TOP, W, STEPS_H):
            return
        live_t = (self._now - self._t0) if self._live else 10.0
        skey = (self._step_idx, q(_ix.clamp01((t - 0.4) / 0.5)),
                tuple(q(live_t - st) if 0 <= live_t - st < 0.45 else -1 for st in self._step_t))
        img = self._layer("steps", STEPS_TOP, STEPS_H, skey, lambda pp: self._paint_steps(pp, t, pulse=False))
        p.drawImage(QPointF(0, STEPS_TOP), img)
        self._paint_active_step(p, t)

    def _layer(self, name, top, height, key, fn):
        c = self._layers.get(name)
        if c is not None and c[0] == key:
            return c[1]
        d = self._dpr
        img = QImage(int(W * d), int(height * d), QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(d)
        img.fill(Qt.transparent)
        q = QPainter(img)
        q.setRenderHint(QPainter.Antialiasing)
        q.translate(0, -top)
        fn(q)
        q.end()
        self._layers[name] = (key, img)
        return img

    def _paint_ring(self, p, t, v, full_t):
        ent = _ix.out_expo(_ix.clamp01(t / 0.55))
        # destello del halo al llegar al 100 % (el halo en reposo ya va en el fondo)
        if 0 <= full_t < 0.8:
            p.save()
            p.setOpacity(0.9 * math.exp(-full_t * 4.0))
            hs = self._halo_s
            p.drawImage(QRectF(CX - hs / 2, RING_CY - hs / 2, hs, hs), self._halo)
            p.restore()
        self._orbits(p, t, ent)
        p.save()
        # pista del anillo (se dibuja al entrar; después ya va en la capa de fondo)
        ring = QRectF(CX - R, RING_CY - R, 2 * R, 2 * R)
        track = QPen(QColor(TRACK), 6.0)
        track.setCapStyle(Qt.RoundCap)
        p.setPen(track)
        p.setBrush(Qt.NoBrush)
        p.drawArc(ring, 90 * 16, int(-360 * 16 * _ix.out_cubic(_ix.clamp01(t / 0.6))))
        # progreso
        if v > 0.05:
            span = -360.0 * v / 100.0
            glow = QPen(QColor(ACCENT), 16.0)
            gc = QColor(ACCENT); gc.setAlpha(46); glow.setColor(gc)
            glow.setCapStyle(Qt.RoundCap)
            p.setPen(glow)
            p.drawArc(ring, 90 * 16, int(span * 16))
            pen = QPen(QColor(ACCENT), 6.0)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.drawArc(ring, 90 * 16, int(span * 16))
            # punta brillante
            ang = math.radians(90.0 + span)
            tip = QPointF(CX + R * math.cos(ang), RING_CY - R * math.sin(ang))
            tg = QRadialGradient(tip, 15.0)
            tg.setColorAt(0.0, QColor(255, 236, 228, 235))
            tg.setColorAt(0.35, QColor(255, 84, 106, 140))
            tg.setColorAt(1.0, QColor(255, 30, 56, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(tg)
            p.drawEllipse(tip, 15.0, 15.0)
        # onda expansiva al llegar al 100 %
        if 0 <= full_t < 0.6:
            k = full_t / 0.6
            rr3 = R + 8 + 44 * _ix.out_cubic(k)
            c3 = QColor(ACCENT); c3.setAlpha(int(150 * (1 - k)))
            p.setPen(QPen(c3, 2.0 + 3.0 * (1 - k)))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(CX, RING_CY), rr3, rr3)
        p.restore()
        # logo que respira
        if self._emb is not None:
            img, glow, ew, eh, pad = self._emb
            p.save()
            # el resplandor va sin escalar (copia directa, barata); solo el logo respira
            p.setOpacity(ent * GLOW_ALPHA)
            gx = round((CX - ew / 2 - pad) * self._dpr) / self._dpr
            gy = round((RING_CY - eh / 2 - pad) * self._dpr) / self._dpr
            p.drawImage(QPointF(gx, gy), glow)
            pulse = 0 <= full_t < 0.45
            if ent >= 1.0 and not pulse:
                # en reposo: copia directa, alineada a los píxeles (respira el resplandor, no hace falta escalar)
                p.setOpacity(1.0)
                ex = round((CX - ew / 2) * self._dpr) / self._dpr
                ey = round((RING_CY - eh / 2) * self._dpr) / self._dpr
                p.drawImage(QPointF(ex, ey), img)
            else:
                s = 0.86 + 0.14 * ent
                if pulse:
                    s *= 1.0 + 0.05 * math.sin(math.pi * _ix.clamp01(full_t / 0.45))
                p.translate(CX, RING_CY)
                p.scale(s, s)
                p.setOpacity(ent)
                p.drawImage(QRectF(-ew / 2, -eh / 2, ew, eh), img)
            p.restore()

    def _orbits(self, p, t, ent=1.0):
        p.save()
        p.setOpacity(ent)
        rr = R + 17
        pen = QPen(QColor(255, 255, 255, 34), 1.3)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        rect = QRectF(CX - rr, RING_CY - rr, 2 * rr, 2 * rr)
        rot = t * 28.0
        for i in range(3):
            p.drawArc(rect, int(-(rot + i * 120) * 16), int(-46 * 16))
        rr2 = R + 26
        c = QColor(ACCENT); c.setAlpha(70)
        p.setPen(QPen(c, 1.0))
        rect2 = QRectF(CX - rr2, RING_CY - rr2, 2 * rr2, 2 * rr2)
        for i in range(2):
            p.drawArc(rect2, int((t * 46.0 + i * 180) * 16), int(-22 * 16))
        p.restore()

    def _arc_layer(self, v: float) -> QImage:
        """Arco de progreso en una capa que solo crece: cada fotograma se añade el trocito nuevo (nunca se repinta
        entero). Así el anillo cuesta casi nada aunque vaya a ≥120 fps."""
        d = self._dpr
        bx, by, bw, bh = RING_BOX
        if self._arc_img is None or self._arc_img[0] != d:
            img = QImage(int(bw * d), int(bh * d), QImage.Format_ARGB32_Premultiplied)
            img.setDevicePixelRatio(d)
            img.fill(Qt.transparent)
            self._arc_img = [d, img, 0.0]
        _, img, drawn = self._arc_img
        span = 360.0 * min(100.0, v) / 100.0
        if span - drawn >= 0.05:
            q = QPainter(img)
            q.setRenderHint(QPainter.Antialiasing)
            q.translate(-bx, -by)
            ring = QRectF(CX - R, RING_CY - R, 2 * R, 2 * R)
            gc = QColor(ACCENT); gc.setAlpha(46)
            if drawn <= 0.0:                        # extremo redondeado del principio, una sola vez
                q.setPen(Qt.NoPen)
                q.setBrush(gc)
                q.drawPie(QRectF(CX - 8, RING_CY - R - 8, 16, 16), 90 * 16, 180 * 16)
                q.setBrush(QColor(ACCENT))
                q.drawPie(QRectF(CX - 3, RING_CY - R - 3, 6, 6), 90 * 16, 180 * 16)
            gp = QPen(gc, 16.0)
            gp.setCapStyle(Qt.FlatCap)
            q.setPen(gp)
            q.setBrush(Qt.NoBrush)
            q.drawArc(ring, int(round((90.0 - drawn) * 16)), -max(1, int(round((span - drawn) * 16))))
            sp = QPen(QColor(ACCENT), 6.0)
            sp.setCapStyle(Qt.FlatCap)
            q.setPen(sp)
            a0 = max(0.0, drawn - 0.8)              # el trazo sólido se solapa un poco: sin costuras
            q.drawArc(ring, int(round((90.0 - a0) * 16)), -max(1, int(round((span - a0) * 16))))
            q.end()
            self._arc_img[2] = span
        return img

    def _paint_ring_steady(self, p, t, v):
        bx, by = RING_BOX[0], RING_BOX[1]
        if v > 0.05:
            p.drawImage(QPointF(bx, by), self._arc_layer(v))
        self._orbits(p, t)
        if v > 0.05:
            span = -360.0 * v / 100.0
            ang = math.radians(90.0 + span)
            tip = QPointF(CX + R * math.cos(ang), RING_CY - R * math.sin(ang))
            d = self._dpr
            p.drawImage(QPointF(round((tip.x() - 16) * d) / d, round((tip.y() - 16) * d) / d), self._tip_sprite())

    def _tip_sprite(self) -> QImage:
        sp = getattr(self, "_tip_img", None)
        if sp is not None and sp[0] == self._dpr:
            return sp[1]
        d = self._dpr
        img = QImage(int(32 * d), int(32 * d), QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(d)
        img.fill(Qt.transparent)
        q = QPainter(img)
        q.setRenderHint(QPainter.Antialiasing)
        q.setPen(Qt.NoPen)
        q.setBrush(self._tip_brush(QPointF(16, 16)))
        q.drawEllipse(QPointF(16, 16), 15.0, 15.0)
        q.setBrush(QColor(ACCENT))
        q.drawEllipse(QPointF(16, 16), 3.0, 3.0)
        q.setBrush(QColor(255, 236, 228, 200))
        q.drawEllipse(QPointF(16, 16), 1.6, 1.6)
        q.end()
        self._tip_img = (d, img)
        return img

    @staticmethod
    def _tip_brush(tip):
        tg = QRadialGradient(tip, 15.0)
        tg.setColorAt(0.0, QColor(255, 236, 228, 235))
        tg.setColorAt(0.35, QColor(255, 84, 106, 140))
        tg.setColorAt(1.0, QColor(255, 30, 56, 0))
        return tg

    def _paint_texts(self, p, t, v):
        f = self._fonts
        e1 = _ix.out_cubic(_ix.clamp01((t - 0.12) / 0.45))
        p.save()
        p.setOpacity(e1)
        dy = 10 * (1 - e1)
        num = str(int(math.floor(v + 1e-6)))
        wn = self._fm_pct.horizontalAdvance(num)
        ws = self._fm_pct_s.horizontalAdvance("%")
        x = CX - (wn + 4 + ws) / 2
        base = 312 + dy
        p.setPen(QColor(TEXT))
        p.setFont(f["pct"])
        p.drawText(QPointF(x, base), num)
        p.setPen(QColor(TEXT_MID))
        p.setFont(f["pct_s"])
        p.drawText(QPointF(x + wn + 4, base - 4), "%")
        # nombre del tema
        e2 = _ix.out_cubic(_ix.clamp01((t - 0.22) / 0.45))
        p.setOpacity(e2)
        p.setFont(f["file"])
        p.setPen(QColor(TEXT))
        name = self._fm_file.elidedText(self._file, Qt.ElideMiddle, 520)
        p.drawText(QRectF(0, 324 + 8 * (1 - e2), W, 22), Qt.AlignHCenter | Qt.AlignVCenter, name)
        # estado (fundido cruzado al cambiar)
        p.setFont(f["status"])
        # primero se va el texto anterior (0-0,12 s) y después entra el nuevo (0,12-0,32 s): nunca se pisan
        dt = (t - self._status_t) if self._live else 1.0
        p.setPen(QColor(TEXT_MID))
        if self._status_prev and dt < 0.12:
            k = _ix.clamp01(dt / 0.12)
            p.setOpacity(e2 * (1 - k))
            p.drawText(QRectF(0, 350 - 5 * k, W, 20), Qt.AlignHCenter | Qt.AlignVCenter, self._status_prev)
        else:
            k = _ix.out_cubic(_ix.clamp01((dt - (0.12 if self._status_prev else 0.0)) / 0.2))
            p.setOpacity(e2 * k)
            p.drawText(QRectF(0, 350 + 5 * (1 - k), W, 20), Qt.AlignHCenter | Qt.AlignVCenter, self._status)
        p.restore()

    def _paint_chips(self, p, t):
        if not self._facts:
            return
        items = []
        bpm = self._facts.get("bpm")
        if bpm:
            items.append(f"{bpm:.1f}".rstrip("0").rstrip(".") + " BPM")
        cam, key = self._facts.get("camelot") or "", self._facts.get("key") or ""
        if cam or key:
            items.append(" · ".join(x for x in (cam, key) if x))
        if not items:
            return
        f = self._fonts["chip"]
        widths = [self._fm_chip.horizontalAdvance(s) + 26 for s in items]
        gap = 10
        x = CX - (sum(widths) + gap * (len(items) - 1)) / 2
        y, h = 380.0, 26.0
        p.save()
        p.setFont(f)
        for i, (s, w) in enumerate(zip(items, widths)):
            k = _ix.clamp01(((t - self._facts_t - i * 0.08) if self._live else 1.0) / 0.42)
            sc = _ix.out_back(k, 1.6) if k < 1 else 1.0
            p.save()
            p.translate(x + w / 2, y + h / 2)
            p.scale(max(0.01, 0.6 + 0.4 * sc), max(0.01, 0.6 + 0.4 * sc))
            p.setOpacity(_ix.clamp01(k * 1.6))
            r = QRectF(-w / 2, -h / 2, w, h)
            bgc = QColor(ACCENT); bgc.setAlpha(30)
            bdc = QColor(ACCENT); bdc.setAlpha(120)
            p.setPen(QPen(bdc, 1.0))
            p.setBrush(bgc)
            p.drawRoundedRect(r, h / 2, h / 2)
            p.setPen(QColor(TEXT))
            p.drawText(r, Qt.AlignCenter, s)
            p.restore()
            x += w + gap
        p.restore()

    def _paint_wave(self, p, t, v, full_t):
        e = _ix.out_cubic(_ix.clamp01((t - 0.3) / 0.5))
        if e <= 0:
            return
        span = WAVE_X1 - WAVE_X0
        px = WAVE_X0 + span * v / 100.0
        p.save()
        p.setOpacity(e)
        p.setPen(Qt.NoPen)
        lit = QLinearGradient(WAVE_X0, 0, WAVE_X1, 0)
        lit.setColorAt(0.0, QColor(ACCENT))
        lit.setColorAt(0.6, QColor(HOT))
        lit.setColorAt(1.0, QColor(ORANGE))
        dim = QColor(TEXT_DIM); dim.setAlpha(120)
        env = self._env
        kt_all = ((t - self._env_t) if self._live else 10.0) if env else 0.0
        if env and kt_all > len(env) * 0.0035 + 0.4:
            dimg, limg = self._wave_images(env)
            x0, top, hh = WAVE_X0, WAVE_CY - WAVE_H / 2 - 1, WAVE_H + 2
            d = self._dpr
            cut = round(max(0.0, min(span, px - WAVE_X0)) * d) / d      # alineado a píxeles: copia directa
            if cut > 0:
                p.drawImage(QRectF(x0, top, cut, hh), limg, QRectF(0, 0, cut * d, hh * d))
            if cut < span:
                p.drawImage(QRectF(x0 + cut, top, span - cut, hh), dimg, QRectF(cut * d, 0, (span - cut) * d, hh * d))
            env = None
            drawn = True
        else:
            drawn = False
        if env:
            n = len(env)
            bw = span / n
            barw = max(1.2, bw * 0.58)
            kt = (t - self._env_t) if self._live else 10.0
            for i, a in enumerate(env):
                ki = _ix.clamp01((kt - i * 0.0035) / 0.38)
                if ki <= 0:
                    continue
                hgt = max(2.0, (0.10 + 0.90 * a) * WAVE_H) * _ix.spring(ki)
                x = WAVE_X0 + i * bw + (bw - barw) / 2
                p.setBrush(lit if x + barw / 2 <= px else dim)
                p.drawRoundedRect(QRectF(x, WAVE_CY - hgt / 2, barw, hgt), barw / 2, barw / 2)
        elif not drawn:
            n = 70
            bw = span / n
            barw = bw * 0.5
            for i in range(n):
                a = 0.5 + 0.5 * math.sin(t * 5.0 - i * 0.32)
                hgt = 3.0 + 7.0 * a
                x = WAVE_X0 + i * bw + (bw - barw) / 2
                p.setBrush(lit if x + barw / 2 <= px else dim)
                p.drawRoundedRect(QRectF(x, WAVE_CY - hgt / 2, barw, hgt), barw / 2, barw / 2)
        # cabezal que escanea
        if 0.2 < v < 100.0 or (0 <= full_t < 0.3):
            d = self._dpr
            p.drawImage(QPointF(round((px - 26.0) * d) / d, WAVE_CY - WAVE_H / 2 - 8), self._scan_sprite())
        p.restore()

    def _scan_sprite(self) -> QImage:
        sp = getattr(self, "_scan_img", None)
        if sp is not None and sp[0] == self._dpr:
            return sp[1]
        d = self._dpr
        gw, hh = 26.0, WAVE_H + 16
        img = QImage(int(2 * gw * d), int(hh * d), QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(d)
        img.fill(Qt.transparent)
        q = QPainter(img)
        q.setRenderHint(QPainter.Antialiasing)
        hg = QLinearGradient(0, 0, 2 * gw, 0)
        c0 = QColor(ACCENT); c0.setAlpha(0)
        c1 = QColor(HOT); c1.setAlpha(70)
        hg.setColorAt(0.0, c0); hg.setColorAt(0.5, c1); hg.setColorAt(1.0, c0)
        q.fillRect(QRectF(0, 0, 2 * gw, hh), hg)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor(255, 236, 228, 230))
        q.drawRoundedRect(QRectF(gw - 1.0, 0, 2.0, hh), 1.0, 1.0)
        q.end()
        self._scan_img = (d, img)
        return img

    def _wave_images(self, env):
        """Barras ya crecidas, en dos versiones (apagada y encendida); cada fotograma solo copia trozos."""
        key = (id(env), len(env), self._dpr)
        if self._wave_cache and self._wave_cache[0] == key:
            return self._wave_cache[1], self._wave_cache[2]
        d = self._dpr
        span = WAVE_X1 - WAVE_X0
        hh = WAVE_H + 2
        out = []
        lit = QLinearGradient(0, 0, span, 0)
        lit.setColorAt(0.0, QColor(ACCENT)); lit.setColorAt(0.6, QColor(HOT)); lit.setColorAt(1.0, QColor(ORANGE))
        dim = QColor(TEXT_DIM); dim.setAlpha(120)
        for brush in (dim, lit):
            img = QImage(int(span * d), int(hh * d), QImage.Format_ARGB32_Premultiplied)
            img.setDevicePixelRatio(d)
            img.fill(Qt.transparent)
            q = QPainter(img)
            q.setRenderHint(QPainter.Antialiasing)
            q.setPen(Qt.NoPen)
            q.setBrush(brush)
            n = len(env)
            bw = span / n
            barw = max(1.2, bw * 0.58)
            for i, a in enumerate(env):
                hgt = max(2.0, (0.10 + 0.90 * a) * WAVE_H)
                x = i * bw + (bw - barw) / 2
                q.drawRoundedRect(QRectF(x, hh / 2 - hgt / 2, barw, hgt), barw / 2, barw / 2)
            q.end()
            out.append(img)
        self._wave_cache = (key, out[0], out[1])
        return out[0], out[1]

    def _step_xs(self):
        n = len(STEPS)
        x0, x1 = 120.0, 480.0
        return [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]

    def _paint_active_step(self, p, t):
        """El paso en curso late: es lo único de la fila de pasos que se dibuja en cada fotograma."""
        cur = self._step_idx
        if not (0 <= cur < len(STEPS)):
            return
        e = _ix.out_cubic(_ix.clamp01((t - 0.4) / 0.5))
        if e <= 0:
            return
        x = self._step_xs()[cur]
        live_t = (self._now - self._t0) if self._live else 10.0
        pul = 0.5 + 0.5 * math.sin(live_t * 6.0)
        p.save()
        p.setOpacity(e)
        halo = QColor(ACCENT); halo.setAlpha(int(40 + 50 * pul))
        p.setPen(Qt.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QPointF(x, STEP_Y), 8.0 + 4.0 * pul, 8.0 + 4.0 * pul)
        p.setBrush(QColor(BG))
        p.setPen(QPen(QColor(ACCENT), 2.0))
        p.drawEllipse(QPointF(x, STEP_Y), 7.0, 7.0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ACCENT))
        p.drawEllipse(QPointF(x, STEP_Y), 2.6, 2.6)
        p.restore()

    def _paint_steps(self, p, t, pulse: bool = True):
        e = _ix.out_cubic(_ix.clamp01((t - 0.4) / 0.5))
        if e <= 0:
            return
        n = len(STEPS)
        x0, x1 = 120.0, 480.0
        xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
        p.save()
        p.setOpacity(e)
        cur = self._step_idx
        live_t = (self._now - self._t0) if self._live else 10.0
        # línea que une los pasos (se rellena según avanzan)
        base = QPen(QColor(TRACK), 2.0)
        p.setPen(base)
        p.drawLine(QPointF(xs[0], STEP_Y), QPointF(xs[-1], STEP_Y))
        for i in range(n - 1):
            done_t = self._step_t[i + 1]
            if cur >= i + 1:
                k = _ix.out_cubic(_ix.clamp01((live_t - done_t) / 0.35))
                pen = QPen(QColor(ACCENT), 2.0)
                p.setPen(pen)
                p.drawLine(QPointF(xs[i], STEP_Y), QPointF(xs[i] + (xs[i + 1] - xs[i]) * k, STEP_Y))
        p.setFont(self._fonts["step"])
        for i, label in enumerate(STEPS):
            x = xs[i]
            done = cur > i
            active = cur == i
            if done:
                k = _ix.clamp01((live_t - self._step_t[i + 1]) / 0.3)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(ACCENT))
                rr = 8.0 * (1.0 + 0.25 * math.sin(math.pi * k))
                p.drawEllipse(QPointF(x, STEP_Y), rr, rr)
                path = QPainterPath(QPointF(x - 3.6, STEP_Y + 0.2))
                path.lineTo(QPointF(x - 1.0, STEP_Y + 2.8))
                path.lineTo(QPointF(x + 3.8, STEP_Y - 2.6))
                pen = QPen(QColor("#ffffff"), 1.8)
                pen.setCapStyle(Qt.RoundCap)
                pen.setJoinStyle(Qt.RoundJoin)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                if k < 1:
                    seg = path.length() * _ix.out_cubic(k)
                    # trazo parcial de la marca
                    pts = [path.pointAtPercent(path.percentAtLength(seg * j / 8)) for j in range(9)]
                    for a_, b_ in zip(pts[:-1], pts[1:]):
                        p.drawLine(a_, b_)
                else:
                    p.drawPath(path)
                col = QColor(TEXT)
            elif active and not pulse:
                p.setBrush(QColor(BG))
                p.setPen(QPen(QColor(ACCENT), 2.0))
                p.drawEllipse(QPointF(x, STEP_Y), 7.0, 7.0)
                col = QColor(TEXT)
            elif active:
                pul = 0.5 + 0.5 * math.sin(live_t * 6.0)
                halo = QColor(ACCENT); halo.setAlpha(int(40 + 50 * pul))
                p.setPen(Qt.NoPen)
                p.setBrush(halo)
                p.drawEllipse(QPointF(x, STEP_Y), 8.0 + 4.0 * pul, 8.0 + 4.0 * pul)
                p.setBrush(QColor(BG))
                p.setPen(QPen(QColor(ACCENT), 2.0))
                p.drawEllipse(QPointF(x, STEP_Y), 7.0, 7.0)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(ACCENT))
                p.drawEllipse(QPointF(x, STEP_Y), 2.6, 2.6)
                col = QColor(TEXT)
            else:
                p.setBrush(QColor(BG))
                p.setPen(QPen(QColor(TRACK), 2.0))
                p.drawEllipse(QPointF(x, STEP_Y), 7.0, 7.0)
                col = QColor(TEXT_DIM)
            p.setPen(col)
            p.drawText(QRectF(x - 60, STEP_Y + 13, 120, 18), Qt.AlignHCenter | Qt.AlignTop, i18n.translate(label))
        p.restore()

    def render(self, now: float | None = None, dpr: float = 2.0) -> QImage:
        """Fotograma suelto (pruebas, capturas y vídeo de muestra)."""
        if now is not None:
            self._now = now
        self._ensure_assets(dpr)
        img = QImage(int(W * dpr), int(H * dpr), QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        self.paint_frame(p)
        p.end()
        return img
