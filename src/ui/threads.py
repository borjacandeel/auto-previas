"""AutoPrevias — retirar hilos de trabajo sin bloquear la ventana (v6.7.3).

Antes, al cambiar de tema, cerrar un diálogo o salir, la interfaz ESPERABA (`wait()`) a que acabara el hilo en marcha
(hasta 2-9 s con la ventana congelada) y, si no acababa, lo mataba con `terminate()`. En Windows `terminate()` corta el
hilo aunque tenga cogido un cerrojo interno (el de Python, el de la memoria, el del decodificador): el resto de la app se
queda esperando ese cerrojo para siempre → la ventana «No responde».

Ahora el hilo se «retira»: se le desconectan las señales, se le pide que pare y se guarda una referencia hasta que
termina por sí solo (destruir un QThread en marcha cierra toda la app). Nunca se usa `terminate()`.
"""
from __future__ import annotations

import time

_RETIRED: list = []
_timer = None


def _purge() -> None:
    global _timer
    _RETIRED[:] = [t for t in _RETIRED if _is_running(t)]
    if not _RETIRED and _timer is not None:
        _timer.stop()


def _is_running(t) -> bool:
    try:
        return bool(t.isRunning())
    except RuntimeError:          # el objeto C++ ya no existe
        return False


def _ensure_timer() -> None:
    global _timer
    try:
        from PySide6.QtCore import QTimer, QCoreApplication
        if QCoreApplication.instance() is None:
            return
        if _timer is None:
            _timer = QTimer()
            _timer.setInterval(500)
            _timer.timeout.connect(_purge)
        if not _timer.isActive():
            _timer.start()
    except Exception:
        pass


_SIGNALS = ("progress", "finished", "error", "done", "failed", "cover_ready", "update_available", "check_done",
            "item_done", "item_failed", "all_done")


def _own_signals(thread) -> list:
    """Nombres de las señales definidas en la clase del hilo (y sus clases madre propias, no las de Qt)."""
    try:
        from PySide6.QtCore import Signal, QThread
    except Exception:
        return []
    names = []
    for cls in type(thread).__mro__:
        if cls is QThread or cls.__module__.startswith(("PySide6", "shiboken")):
            break
        for k, v in vars(cls).items():
            if isinstance(v, Signal) and k not in names:
                names.append(k)
    return names


def retire(thread, signals=_SIGNALS) -> None:
    """Desconecta las señales del hilo, le pide que pare y, si sigue en marcha, lo guarda hasta que termine.
    No bloquea nunca la interfaz."""
    if thread is None:
        return
    if signals is _SIGNALS:                   # por defecto: TODAS las señales propias de la clase del hilo
        signals = _own_signals(thread) or _SIGNALS
    import warnings
    for name in signals:
        sig = getattr(thread, name, None)
        if sig is None:
            continue
        try:
            with warnings.catch_warnings():          # «Failed to disconnect» si no tenía nada conectado
                warnings.simplefilter("ignore", RuntimeWarning)
                sig.disconnect()
        except (RuntimeError, TypeError, AttributeError):
            pass
        except Exception:
            pass
    for meth in ("cancel", "requestInterruption"):
        try:
            getattr(thread, meth)()
        except Exception:
            pass
    if not _is_running(thread):
        return
    try:
        thread.setParent(None)
    except Exception:
        pass
    if thread not in _RETIRED:
        _RETIRED.append(thread)
    _ensure_timer()


def running() -> list:
    """Hilos retirados que aún no han terminado."""
    _RETIRED[:] = [t for t in _RETIRED if _is_running(t)]
    return list(_RETIRED)


def wait_all(timeout_ms: int = 1500) -> bool:
    """Al salir: espera (como mucho `timeout_ms` EN TOTAL) a que terminen los hilos retirados.
    Devuelve True si ya no queda ninguno en marcha."""
    deadline = time.monotonic() + max(0, timeout_ms) / 1000.0
    for t in list(_RETIRED):
        left = int((deadline - time.monotonic()) * 1000)
        if left <= 0:
            break
        try:
            t.wait(left)
        except Exception:
            pass
    return not running()
