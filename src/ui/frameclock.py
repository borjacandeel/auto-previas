"""
AutoPrevias — reloj de fotogramas de las animaciones (v6.9.0).

Qt mueve sus animaciones (QPropertyAnimation / QVariantAnimation) con un temporizador fijo de 16 ms: 60 fps como
mucho, también en pantallas de 120/144 Hz. Este reloj las mueve a **la frecuencia de la pantalla y nunca a menos de
120 fps** (120 Hz → cada 8 ms; 144 Hz → cada 6 ms…):

  · `run(anim)` arranca una animación de Qt y la pone en pausa al instante (así sale del temporizador de 16 ms) y desde
    ese momento es este reloj quien le dice en qué milisegundo está. El resultado es idéntico (misma curva, mismos
    valores, misma señal `finished`); solo hay más fotogramas.
  · `subscribe(fn, owner)` llama a `fn(ms)` en cada fotograma (para dibujos propios: la apertura, el logo que late…).

El reloj solo corre mientras hay algo animándose: en reposo no gasta nada.
"""
from __future__ import annotations

import os

from PySide6.QtCore import QAbstractAnimation, QCoreApplication, QElapsedTimer, QObject, Qt, QTimer

MIN_HZ = 120.0


def screen_hz() -> float:
    """Frecuencia de refresco de la pantalla principal (60 si no se sabe)."""
    try:
        from PySide6.QtGui import QGuiApplication
        scr = QGuiApplication.primaryScreen()
        hz = float(scr.refreshRate()) if scr is not None else 60.0
        return hz if 20.0 <= hz <= 1000.0 else 60.0
    except Exception:
        return 60.0


def target_hz() -> float:
    """Fotogramas por segundo a los que se anima: los de la pantalla, y nunca menos de 120."""
    env = os.environ.get("AUTOPREVIAS_FPS", "").strip()
    if env:
        try:
            return max(MIN_HZ, min(1000.0, float(env)))
        except ValueError:
            pass
    return max(MIN_HZ, screen_hz())


def interval_ms(hz: float | None = None) -> int:
    """Milisegundos entre fotogramas, redondeando HACIA ABAJO para no quedarse nunca por debajo de `hz`
    (120 Hz → 8 ms = 125 fps; 144 Hz → 6 ms; 240 Hz → 4 ms)."""
    hz = target_hz() if hz is None else max(1.0, float(hz))
    return max(1, int(1000.0 / hz))


class FrameClock(QObject):
    """Un único temporizador preciso para todas las animaciones de la ventana."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.setInterval(interval_ms())
        self._timer.timeout.connect(self._tick)
        self._anims: list = []          # [animación de Qt, ms en que arrancó]
        self._subs: list = []           # [función, dueño o None]
        self.frames = 0                 # fotogramas dados (para pruebas y mediciones)

    # ── API ─────────────────────────────────────────────────────────────────────────────────────
    def now(self) -> int:
        return int(self._clock.elapsed())

    def run(self, anim: QAbstractAnimation, policy=None) -> QAbstractAnimation:
        """Arranca `anim` movida por este reloj (en vez del temporizador de 60 fps de Qt)."""
        if policy is None:
            anim.start()
        else:
            anim.start(policy)
        if anim.state() != QAbstractAnimation.Running:      # duración 0 u otra cosa: ya terminó sola
            return anim
        anim.pause()
        self._anims.append([anim, self.now()])
        self._ensure_running()
        return anim

    def subscribe(self, fn, owner: QObject | None = None):
        """`fn(ms)` en cada fotograma hasta `unsubscribe(fn)` (o hasta que se destruya `owner`)."""
        for s in self._subs:
            if s[0] == fn:
                return fn
        entry = [fn, owner]
        self._subs.append(entry)
        if owner is not None:
            try:
                owner.destroyed.connect(lambda *_a, f=fn: self.unsubscribe(f))
            except Exception:
                pass
        self._ensure_running()
        return fn

    def unsubscribe(self, fn) -> None:
        self._subs = [s for s in self._subs if s[0] != fn]
        self._maybe_stop()

    def active(self) -> bool:
        return bool(self._anims or self._subs)

    def retime(self) -> None:
        """Vuelve a leer la frecuencia de la pantalla (p. ej. si la ventana pasa a otro monitor)."""
        self._timer.setInterval(interval_ms())

    # ── interno ─────────────────────────────────────────────────────────────────────────────────
    def _ensure_running(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def _maybe_stop(self) -> None:
        if not self._anims and not self._subs and self._timer.isActive():
            self._timer.stop()

    def _tick(self) -> None:
        now = self.now()
        self.frames += 1
        if self._anims:
            keep = []
            for entry in self._anims:
                anim, t0 = entry
                try:
                    st = anim.state()
                    if st == QAbstractAnimation.Stopped:
                        continue                            # terminó o alguien la paró
                    if st == QAbstractAnimation.Running:   # alguien la reanudó con resume(): vuelve a ser nuestra
                        anim.pause()
                    anim.setCurrentTime(max(0, now - t0))
                    if anim.state() != QAbstractAnimation.Stopped:
                        keep.append(entry)
                except RuntimeError:
                    continue                                # el objeto de Qt ya no existe
                except Exception:
                    continue
            self._anims = keep
        if self._subs:
            for entry in list(self._subs):
                fn, owner = entry
                try:
                    fn(now)
                except RuntimeError:                        # su widget ya no existe
                    self.unsubscribe(fn)
                except Exception:
                    self.unsubscribe(fn)
        self._maybe_stop()


_CLOCK: FrameClock | None = None


def clock() -> FrameClock | None:
    """El reloj de la aplicación (se crea la primera vez que se pide; None si aún no hay QApplication)."""
    global _CLOCK
    app = QCoreApplication.instance()
    if app is None:
        return None
    if _CLOCK is not None:
        try:
            _CLOCK.objectName()                             # ¿sigue vivo?
            return _CLOCK
        except RuntimeError:
            _CLOCK = None
    _CLOCK = FrameClock(app)
    return _CLOCK


def run(anim: QAbstractAnimation, policy=None) -> QAbstractAnimation:
    """Arranca una animación de Qt a ≥120 fps (si no hay reloj, la arranca como siempre)."""
    c = clock()
    if c is None:
        if policy is None:
            anim.start()
        else:
            anim.start(policy)
        return anim
    return c.run(anim, policy)
