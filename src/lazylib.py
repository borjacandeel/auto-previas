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


def preload(log=None) -> None:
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
        if log:
            try:
                log(f"Motor precargado en segundo plano ({time.perf_counter() - t0:.2f} s)")
            except Exception:
                pass
    threading.Thread(target=_run, name="preload-engine", daemon=True).start()
