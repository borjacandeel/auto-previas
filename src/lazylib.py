"""AutoPrevias — carga perezosa de librerías pesadas (v6.7.3: arranque más rápido).

librosa y scipy tardan más de un segundo en cargarse y antes se cargaban al abrir la app, aunque solo hacen falta al
analizar un tema. Ahora los módulos del motor usan estos «sustitutos», que cargan la librería de verdad la primera vez
que se usa (y, tras abrir la ventana, se precargan en segundo plano para que el primer análisis no espere).

Los resultados son EXACTAMENTE los mismos: se llama a las mismas funciones de las mismas librerías.
"""
from __future__ import annotations

import importlib
import threading

_LOCK = threading.RLock()
_PATCHED = False


def _patch_librosa_once() -> None:
    global _PATCHED
    if _PATCHED:
        return
    _PATCHED = True
    try:
        from src.compat import apply_librosa_patches
        apply_librosa_patches()
    except Exception:
        pass


class LazyModule:
    """Se comporta como el módulo `name`, pero solo lo importa al usar uno de sus atributos."""

    __slots__ = ("_lazy_name", "_lazy_mod")

    def __init__(self, name: str):
        object.__setattr__(self, "_lazy_name", name)
        object.__setattr__(self, "_lazy_mod", None)

    def _load(self):
        mod = object.__getattribute__(self, "_lazy_mod")
        if mod is None:
            with _LOCK:
                mod = object.__getattribute__(self, "_lazy_mod")
                if mod is None:
                    name = object.__getattribute__(self, "_lazy_name")
                    if name.split(".")[0] == "librosa":
                        _patch_librosa_once()          # parche de llvmlite + import de librosa + parches de librosa
                    mod = importlib.import_module(name)
                    object.__setattr__(self, "_lazy_mod", mod)
        return mod

    def __getattr__(self, attr):
        return getattr(self._load(), attr)

    def __setattr__(self, attr, value):          # p. ej. parches de compatibilidad sobre el módulo
        setattr(self._load(), attr, value)

    def __dir__(self):
        return dir(self._load())

    def __repr__(self):
        return f"<lazy module {object.__getattribute__(self, '_lazy_name')}>"


def lazy_function(module: str, name: str):
    """Función que importa `module.name` la primera vez que se llama."""
    holder: dict = {}

    def _fn(*args, **kwargs):
        f = holder.get("f")
        if f is None:
            with _LOCK:
                f = holder.get("f")
                if f is None:
                    f = getattr(importlib.import_module(module), name)
                    holder["f"] = f
        return f(*args, **kwargs)

    _fn.__name__ = name
    _fn.__qualname__ = name
    _fn.__doc__ = f"(carga perezosa de {module}.{name})"
    return _fn


librosa = LazyModule("librosa")


_ANALYSIS_STARTED = threading.Event()


def mark_analysis_started() -> None:
    """Un análisis de verdad ha empezado: el calentamiento deja paso (no compite por la CPU)."""
    _ANALYSIS_STARTED.set()


def warm_engine(seconds: float = 30.0, stop=None) -> bool:
    """v6.8.1: «calienta» el motor analizando una pista sintética corta. La primera vez que se usan, las partes
    compiladas del análisis (numba) tardan varios segundos en prepararse; así ese coste se paga en segundo plano y no
    en el primer tema del usuario. No cambia ningún resultado. Devuelve False si se cortó antes de acabar."""
    import numpy as np
    from src.analysis.bpm import detect_beat_grid, SR_ANALYSIS
    from src.analysis.key import detect_musical_key
    from src.analysis.structure import analyze_structure
    from src.analysis import fastdsp
    stop = stop or _ANALYSIS_STARTED.is_set
    sr = SR_ANALYSIS
    t = np.arange(int(sr * seconds)) / sr
    rng = np.random.default_rng(7)
    kick = np.sin(2 * np.pi * 55 * t) * np.exp(-((t * 2.1) % 1) * 12)
    pad = 0.2 * np.sin(2 * np.pi * 440 * t) * (np.sin(2 * np.pi * t / 8) > 0)
    y = (0.6 * kick + pad + 0.05 * rng.standard_normal(len(t))).astype(np.float32)
    try:
        if stop():
            return False
        grid = detect_beat_grid(y, sr)
        if stop():
            return False
        detect_musical_key(y, sr)
        if stop():
            return False
        analyze_structure(y, sr, grid)
        try:
            from src.analysis import eta as _eta
            _eta.mark_warm()                    # el primer tema ya no paga el arranque del motor (barra de % real)
        except Exception:
            pass
        return True
    finally:
        fastdsp.clear_hpss_cache_if(y)


def preload(log=None, warm: bool = True) -> None:
    """Precarga en segundo plano todo lo pesado del análisis (no bloquea la ventana)."""
    def _run():
        import time
        t0 = time.perf_counter()
        try:
            import scipy.signal  # noqa: F401
            import scipy.ndimage  # noqa: F401
            librosa._load()
            from src.analysis.fastdsp import warm_librosa
            warm_librosa()
            import src.analysis.key  # noqa: F401
            import src.engine.effects  # noqa: F401
        except Exception as exc:
            if log:
                try:
                    log(f"Precarga del motor falló: {exc}")
                except Exception:
                    pass
            return
        t1 = time.perf_counter()
        done = None
        if warm:
            try:
                done = warm_engine()
            except Exception as exc:
                done = f"falló: {exc}"
        if log:
            try:
                log(f"Motor precargado en segundo plano ({t1 - t0:.2f} s; calentamiento "
                    f"{'completo' if done is True else 'cortado por un análisis' if done is False else done} "
                    f"en {time.perf_counter() - t1:.2f} s)")
            except Exception:
                pass
    threading.Thread(target=_run, name="preload-engine", daemon=True).start()
