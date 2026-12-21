"""
AutoPrevias — autoguardado del trabajo (v7.2).

Mientras se retoca una previa, lo que hay en pantalla (cortes, efectos, ajustes, orden, firma, seed y paso) se guarda solo
en `<datos de usuario>/autosave.json`, junto con el análisis del tema. Si la app se cierra (o se va la luz), «Seguir con…»
lo deja todo como estaba y SIN volver a analizar, siempre que el archivo de audio sea el mismo.

No se guarda nada secreto: ni claves de licencia ni correos. Todo ocurre en el equipo del usuario.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

VERSION = 1


def _dir() -> Path:
    from src.config import get_user_data_dir
    return get_user_data_dir()


def autosave_file() -> Path:
    return _dir() / "autosave.json"


def lock_file() -> Path:
    return _dir() / "session.lock"


# ── el análisis, a JSON y de vuelta (idéntico) ───────────────────────────────────────────────────────────────────────

def _plain(v):
    if hasattr(v, "item"):                       # números de numpy
        v = v.item()
    return v


def pack_analysis(analysis, grid, bpm: float, dur: float, key_res=None) -> dict:
    import dataclasses
    secs = []
    for s in analysis.sections:
        d = {f.name: _plain(getattr(s, f.name)) for f in dataclasses.fields(s) if f.name != "type"}
        d["type"] = s.type.value
        secs.append(d)
    out = {"sections": secs, "duration": float(analysis.duration), "analysis_bpm": float(analysis.bpm),
           "bpm": float(bpm or 0.0), "dur": float(dur or 0.0)}
    if grid is not None:
        out["grid"] = {"bpm": float(grid.bpm), "beat_times": [float(x) for x in grid.beat_times],
                       "beat_frames": [int(x) for x in grid.beat_frames], "sr": int(grid.sr),
                       "hop_length": int(grid.hop_length)}
    if key_res is not None:
        out["key"] = {k: _plain(v) for k, v in dataclasses.asdict(key_res).items()}
    return out


def unpack_analysis(d: dict):
    """→ (StructureAnalysis, BeatGrid | None, bpm, duración, KeyResult | None)."""
    import dataclasses

    import numpy as np

    from src.analysis.structure import Section, SectionType, StructureAnalysis
    names = {f.name for f in dataclasses.fields(Section)}
    secs = [Section(**{**{k: v for k, v in s.items() if k in names}, "type": SectionType(s["type"])})
            for s in d["sections"]]
    analysis = StructureAnalysis(sections=secs, duration=float(d["duration"]), bpm=float(d["analysis_bpm"]))
    grid = key_res = None
    if d.get("grid"):
        from src.analysis.bpm import BeatGrid
        g = d["grid"]
        grid = BeatGrid(bpm=float(g["bpm"]), beat_times=np.asarray(g["beat_times"], dtype=float),
                        beat_frames=np.asarray(g["beat_frames"], dtype=int), sr=int(g["sr"]), hop_length=int(g["hop_length"]))
    if d.get("key"):
        from src.analysis.key import KeyResult
        key_res = KeyResult(**d["key"])
    return analysis, grid, float(d["bpm"]), float(d["dur"]), key_res


# ── archivo ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def fingerprint(source: str) -> dict:
    st = os.stat(source)
    return {"size": int(st.st_size), "mtime": round(float(st.st_mtime), 3)}


def same_file(data: dict) -> bool:
    """¿El audio sigue siendo exactamente el mismo que se analizó?"""
    try:
        fp = fingerprint(data["source"])
        return fp["size"] == int(data.get("size", -1)) and abs(fp["mtime"] - float(data.get("mtime", -1))) < 2.0
    except Exception:
        return False


def save(data: dict, path: Path | None = None) -> bool:
    path = path or autosave_file()
    tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps({"v": VERSION, "ts": time.time(), **data}, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return True
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def load(path: Path | None = None) -> dict | None:
    """Lo último autoguardado, o None si no hay, está estropeado o el tema ya no existe."""
    try:
        d = json.loads((path or autosave_file()).read_text(encoding="utf-8"))
        if d.get("v") != VERSION or not d.get("source") or not Path(d["source"]).is_file():
            return None
        return d
    except Exception:
        return None


def clear() -> None:
    try:
        autosave_file().unlink(missing_ok=True)
    except OSError:
        pass


# ── ¿la última vez se cerró bien? ────────────────────────────────────────────────────────────────────────────────────

def _alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    try:
        if sys.platform == "win32":
            import ctypes
            k = ctypes.windll.kernel32
            k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x1000, False, int(pid))              # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return False
            code = ctypes.c_ulong()
            ok = k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
            k.CloseHandle(ctypes.c_void_p(h))
            return bool(ok) and code.value == 259                   # STILL_ACTIVE
        os.kill(int(pid), 0)
        return True
    except PermissionError:
        return True
    except Exception:
        return False


def begin_session() -> bool:
    """Apunta que la app está abierta. Devuelve True si la vez anterior NO se cerró con normalidad."""
    f = lock_file()
    crashed = False
    try:
        if f.exists():
            crashed = not _alive(int(f.read_text(encoding="utf-8").strip() or 0))
    except Exception:
        crashed = False
    try:
        f.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass
    return crashed


def end_session() -> None:
    """Cierre normal: quita el apunte (solo si es el nuestro: puede haber otra ventana abierta)."""
    f = lock_file()
    try:
        if f.read_text(encoding="utf-8").strip() == str(os.getpid()):
            f.unlink()
    except Exception:
        pass
