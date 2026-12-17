"""AutoPrevias — vigilante de cuelgues (v6.7.3).

Si la ventana deja de responder durante más de `seconds` segundos, se guarda en `hang.log` (junto a `crash.log`)
dónde estaba atascado cada hilo. No cambia nada de la app: solo deja pistas para arreglar el cuelgue.
Windows: %LOCALAPPDATA%\\AutoPrevias\\hang.log · Mac: ~/Library/Logs/AutoPrevias/hang.log
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

_state: dict = {}


def log_dir() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "AutoPrevias"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "AutoPrevias"
    return Path.home() / ".local" / "share" / "autoprevias"


def start(seconds: int = 12, path: Path | None = None) -> bool:
    """Arranca el vigilante (llamar desde el hilo de la interfaz, con la QApplication creada)."""
    if _state.get("timer") is not None:
        return True
    try:
        import faulthandler
        from PySide6.QtCore import QTimer
        p = path or (log_dir() / "hang.log")
        p.parent.mkdir(parents=True, exist_ok=True)
        try:                                          # que no crezca sin fin
            if p.exists() and p.stat().st_size > 512 * 1024:
                p.unlink()
        except OSError:
            pass
        f = open(p, "a", encoding="utf-8", buffering=1)
        f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} vigilante activo pid={os.getpid()} =====\n")

        def _rearm():
            try:
                faulthandler.dump_traceback_later(seconds, repeat=False, file=f, exit=False)
            except Exception:
                pass

        t = QTimer()
        t.setInterval(1000)
        t.timeout.connect(_rearm)
        t.start()
        _rearm()
        _state.update(timer=t, file=f)
        return True
    except Exception:
        return False


def stop() -> None:
    try:
        import faulthandler
        faulthandler.cancel_dump_traceback_later()
    except Exception:
        pass
    t = _state.pop("timer", None)
    if t is not None:
        try:
            t.stop()
        except Exception:
            pass
    f = _state.pop("file", None)
    if f is not None:
        try:
            f.close()
        except Exception:
            pass
