"""AutoPrevias — los registros de diagnóstico no crecen sin fin (v6.8.3).

`startup.log`, `crash.log` y los registros de la carpeta temporal se escribían siempre «a continuación»: tras meses de
uso podían ocupar decenas de MB. `trim()` deja solo el final (lo reciente, lo útil para diagnosticar) cuando el archivo
pasa de un tamaño. Es barato (un `stat`) y se hace como mucho una vez por archivo y por arranque.
"""
from __future__ import annotations

import os
import threading

MAX_BYTES = 1_000_000          # al pasar de ~1 MB…
KEEP_BYTES = 256_000           # …se conservan los últimos ~250 KB

_done: set = set()
_lock = threading.Lock()


def trim(path, max_bytes: int = MAX_BYTES, keep_bytes: int = KEEP_BYTES) -> bool:
    """Recorta `path` a sus últimos `keep_bytes` si pasa de `max_bytes`. Devuelve True si lo recortó. Nunca falla."""
    p = os.fspath(path)
    with _lock:
        if p in _done:
            return False
        _done.add(p)
    try:
        size = os.path.getsize(p)
    except OSError:
        return False
    if size <= max_bytes:
        return False
    try:
        with open(p, "rb") as f:
            f.seek(max(0, size - keep_bytes))
            tail = f.read()
        nl = tail.find(b"\n")                    # empezar en una línea entera
        if 0 <= nl < len(tail) - 1:
            tail = tail[nl + 1:]
        tmp = p + ".trim"
        with open(tmp, "wb") as f:
            f.write(b"[... registro antiguo recortado ...]\n")
            f.write(tail)
        os.replace(tmp, p)
        return True
    except OSError:
        try:
            os.remove(p + ".trim")
        except OSError:
            pass
        return False
