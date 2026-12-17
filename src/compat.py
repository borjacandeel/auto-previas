"""
Compatibilidad de librerías para ejecutables compilados con Nuitka.
Garantiza rutas de búsqueda de DLLs, plugins de Qt y parches de introspección para Librosa.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
import numpy as np

# Módulos estándar requeridos para inspección de bytecode en Numba/Librosa
import uuid
import dis
import inspect
import opcode

# Asegurar flag frozen para permitir a librerías nativas resolver rutas virtuales en standalone
if not hasattr(sys, "frozen"):
    setattr(sys, "frozen", True)

# Configuración de rutas nativas en Windows
if sys.platform == "win32":
    # Forzar modo de renderizado por software seguro
    os.environ.setdefault("QT_OPENGL", "software")
    os.environ.setdefault("QT_QUICK_BACKEND", "software")
    os.environ.setdefault("QMLSCENE_DEVICE", "softwarecontext")
    os.environ.setdefault("QSG_RHI_BACKEND", "software")
    os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")

    exe_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    for d in [
        exe_dir,
        exe_dir / "llvmlite" / "binding",
        exe_dir / "PySide6",
        exe_dir / "PySide6" / "plugins",
        exe_dir / "PySide6" / "qt-plugins",
        exe_dir / "qt-plugins",
    ]:
        if d.is_dir():
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(str(d))
                except Exception:
                    pass
            cur_path = os.environ.get("PATH", "")
            if str(d) not in cur_path:
                os.environ["PATH"] = f"{d};{cur_path}"

def _silence_console_windows() -> bool:
    """Windows: la app es gráfica, así que cada FFmpeg (o cualquier programa de consola) que lanza abriría una
    ventana negra un instante. Se añade CREATE_NO_WINDOW por defecto a todo subprocess.Popen sin flags propios."""
    if sys.platform != "win32":
        return False
    import subprocess
    if getattr(subprocess.Popen, "_ap_no_window", False):
        return True
    _orig_init = subprocess.Popen.__init__

    def _init(self, *args, **kwargs):
        if not kwargs.get("creationflags"):
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        # Una app gráfica de Windows no tiene consola: heredar stdin/stdout/stderr da «[WinError 6] Controlador no
        # válido» al lanzar FFmpeg (vista previa y exportación de vídeo). Lo que no se pide se manda a NUL.
        if len(args) < 4 and kwargs.get("stdin") is None:
            kwargs["stdin"] = subprocess.DEVNULL
        if len(args) < 5 and kwargs.get("stdout") is None:
            kwargs["stdout"] = subprocess.DEVNULL
        if len(args) < 6 and kwargs.get("stderr") is None:
            kwargs["stderr"] = subprocess.DEVNULL
        _orig_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = _init
    subprocess.Popen._ap_no_window = True
    return True


try:
    _silence_console_windows()
except Exception:
    pass

# Registrar rutas de plugins de Qt (multimedia, platforms, styles) en standalone
try:
    from PySide6.QtCore import Qt, QCoreApplication
    if sys.platform == "win32":
        try:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_UseSoftwareOpenGL, True)
        except Exception:
            pass
    _base_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    for p_dir in [
        _base_dir / "PySide6" / "qt-plugins",
        _base_dir / "PySide6" / "plugins",
        _base_dir / "qt-plugins",
        _base_dir / "plugins",
    ]:
        if p_dir.is_dir():
            _p_str = str(p_dir)
            if _p_str not in QCoreApplication.libraryPaths():
                QCoreApplication.addLibraryPath(_p_str)
except Exception:
    pass


_LLVM_PATCHED = False
_LIBROSA_PATCHED = False


def _apply_llvmlite_patch():
    """Parche de carga directa para llvmlite en ejecutables standalone."""
    global _LLVM_PATCHED
    if _LLVM_PATCHED:
        return
    _LLVM_PATCHED = True
    try:
        import llvmlite.binding.ffi as _ffi
        import ctypes

        _orig_load_lib = _ffi._lib_wrapper._load_lib

        def _robust_load_lib(self):
            test_sym = "LLVMPY_GetVersionInfo"
            exe_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
            candidates = [
                exe_dir / "llvmlite.dll",
                exe_dir / "llvmlite" / "binding" / "llvmlite.dll",
                exe_dir / "libllvmlite.dylib",
                exe_dir / "llvmlite" / "binding" / "libllvmlite.dylib",
                exe_dir / "libllvmlite.so",
                exe_dir / "llvmlite" / "binding" / "libllvmlite.so",
            ]
            for c in candidates:
                if c.exists() and c.is_file():
                    try:
                        self._lib_handle = ctypes.CDLL(str(c.resolve()))
                        getattr(self._lib_handle, test_sym)()
                        return
                    except Exception:
                        pass
            _orig_load_lib(self)

        _ffi._lib_wrapper._load_lib = _robust_load_lib
    except Exception:
        pass


def numba_cache_dir() -> Path:
    """Carpeta (del usuario, siempre escribible) donde numba guarda lo que compila del motor de análisis."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "AutoPrevias"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches" / "AutoPrevias"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache")) / "autoprevias"
    return base / "numba_cache"


def _set_numba_cache_dir() -> None:
    """v6.8.1: lo que numba compila la primera vez se guarda en una carpeta del usuario y se reutiliza en los siguientes
    arranques (antes intentaba escribir junto al programa instalado, donde no puede, y lo recompilaba cada vez)."""
    if os.environ.get("NUMBA_CACHE_DIR"):
        return
    try:
        d = numba_cache_dir()
        d.mkdir(parents=True, exist_ok=True)
        probe = d / ".w"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        os.environ["NUMBA_CACHE_DIR"] = str(d)
    except Exception:
        pass


def apply_early_patches():
    """Lo único que debe ir antes de cargar numba (barato). librosa se parchea cuando se carga (src/lazylib.py)."""
    _set_numba_cache_dir()
    _apply_llvmlite_patch()


def apply_librosa_patches():
    """
    Parchea librosa para ejecutables standalone donde lazy_loader o numba
    no pueden resolver referencias de módulos dinámicos.
    v6.7.3: idempotente; ya no se llama al arrancar (librosa se carga cuando hace falta, ver src/lazylib.py).
    """
    global _LIBROSA_PATCHED
    _apply_llvmlite_patch()
    if _LIBROSA_PATCHED:
        return
    _LIBROSA_PATCHED = True

    try:
        import librosa
        import librosa.version
        if not hasattr(librosa, "__version__"):
            setattr(librosa, "__version__", librosa.version.version)
    except Exception:
        pass

    try:
        import librosa.util.utils as _lu
        import librosa.util as _lutil

        def _clean_abs2(x, dtype=None):
            if np.iscomplexobj(x):
                y = x.real**2 + x.imag**2
                return y.astype(dtype) if dtype else y
            return np.square(x, dtype=dtype)

        def _clean_phasor(angles, mag=1.0):
            return mag * (np.cos(angles) + 1j * np.sin(angles))

        _lu.abs2 = _clean_abs2
        _lutil.abs2 = _clean_abs2
        _lu.phasor = _clean_phasor
        _lutil.phasor = _clean_phasor
    except Exception:
        pass
