"""
AutoPrevias — el progreso también en el icono de la app (v7.2).

  · Mac:     una pastilla con el «45 %» sobre el icono del Dock.
  · Windows: la barra verde del icono de la barra de tareas (ITaskbarList3).

Todo es opcional y silencioso: si el sistema no lo admite (o es Linux), no pasa nada. Se llama siempre desde el hilo de la
interfaz y no repite el mismo valor dos veces.
"""
from __future__ import annotations

import sys

_last: object = None
_win = None              # (puntero ITaskbarList3, hwnd)
_failed = False


# ── Mac ──────────────────────────────────────────────────────────────────────────────────────────────────────────────

def _mac_badge(text: str) -> bool:
    import ctypes
    import ctypes.util
    objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc") or "/usr/lib/libobjc.A.dylib")
    P = ctypes.c_void_p
    objc.objc_getClass.restype, objc.objc_getClass.argtypes = P, [ctypes.c_char_p]
    objc.sel_registerName.restype, objc.sel_registerName.argtypes = P, [ctypes.c_char_p]
    addr = ctypes.cast(objc.objc_msgSend, P).value
    send = ctypes.CFUNCTYPE(P, P, P)(addr)                            # (en ARM cada firma necesita su propio prototipo)
    send_p = ctypes.CFUNCTYPE(None, P, P, P)(addr)
    send_s = ctypes.CFUNCTYPE(P, P, P, ctypes.c_char_p)(addr)
    sel = objc.sel_registerName
    app = send(objc.objc_getClass(b"NSApplication"), sel(b"sharedApplication"))
    if not app:
        return False
    tile = send(app, sel(b"dockTile"))
    if not tile:
        return False
    label = send_s(objc.objc_getClass(b"NSString"), sel(b"stringWithUTF8String:"), text.encode("utf-8")) if text else None
    send_p(tile, sel(b"setBadgeLabel:"), label)
    return True


# ── Windows ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def _win_iface():
    """ITaskbarList3 por COM con ctypes (sin dependencias nuevas)."""
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

    def guid(a, b, c, *d):
        return GUID(a, b, c, (ctypes.c_ubyte * 8)(*d))
    clsid = guid(0x56FDF344, 0xFD6D, 0x11D0, 0x95, 0x8A, 0x00, 0x60, 0x97, 0xC9, 0xA0, 0x90)
    iid = guid(0xEA1AFB91, 0x9E28, 0x4B86, 0x90, 0xE9, 0x9E, 0x9F, 0x8A, 0x5E, 0xEF, 0xAF)
    ole = ctypes.windll.ole32
    ole.CoInitialize(None)                                            # (Qt ya lo ha hecho en su hilo: devuelve S_FALSE)
    ptr = ctypes.c_void_p()
    hr = ole.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(ptr))
    if hr != 0 or not ptr.value:
        return None
    if _win_call(ptr, 3, []) != 0:                                    # HrInit
        return None
    return ptr


def _win_call(ptr, index: int, args: list) -> int:
    """Llama al método `index` de la tabla de la interfaz COM. `args` = [(tipo, valor)]."""
    import ctypes
    vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *[t for t, _v in args])(vtbl[index])
    return fn(ptr, *[v for _t, v in args])


def _win_progress(window, pct: int | None, error: bool) -> bool:
    global _win
    import ctypes
    hwnd = int(window.winId())
    if _win is None:
        _win = _win_iface()
        if _win is None:
            return False
    h = ctypes.c_void_p
    if pct is None:
        _win_call(_win, 10, [(h, hwnd), (ctypes.c_int, 0)])                                         # SetProgressState: nada
        return True
    _win_call(_win, 10, [(h, hwnd), (ctypes.c_int, 4 if error else 2)])                             # rojo / verde
    _win_call(_win, 9, [(h, hwnd), (ctypes.c_ulonglong, int(pct)), (ctypes.c_ulonglong, 100)])      # SetProgressValue
    return True


# ── uso ──────────────────────────────────────────────────────────────────────────────────────────────────────────────

def set_progress(window, pct: int | None, error: bool = False) -> bool:
    """Enseña `pct` (1-99) en el icono de la app; None, 0 o 100 lo quitan. Devuelve True si el sistema lo admite."""
    global _last, _failed
    if pct is not None and not 0 < int(pct) < 100:
        pct = None
    key = (pct, bool(error))
    if _failed or key == _last or (_last is None and pct is None):
        return False
    _last = key if pct is not None else None
    try:
        if sys.platform == "darwin":
            return _mac_badge("" if pct is None else f"{int(pct)}%")
        if sys.platform == "win32":
            return _win_progress(window, pct, error)
    except Exception:
        _failed = True                                               # a la primera que falla, no se vuelve a intentar
    return False
