"""
AutoPrevias — miniaturas de carátulas para «Recientes» (v7.2).

Se leen en un hilo aparte (primero la etiqueta del archivo; si no, con FFmpeg) y se guardan ya reducidas en
`<datos de usuario>/covers`, así la segunda vez salen al instante. Los temas sin carátula llevan un disco de vinilo.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QImage

SIZE = 96                # píxeles guardados (se enseñan a 44 puntos: nítidas también en Retina)
MAX_FILES = 300


def cache_dir() -> Path:
    from src.config import get_user_data_dir
    d = get_user_data_dir() / "covers"
    d.mkdir(parents=True, exist_ok=True)
    return d


def cache_path(audio: str) -> Path:
    p = Path(audio)
    try:
        stamp = int(p.stat().st_mtime)
    except OSError:
        stamp = 0
    return cache_dir() / (hashlib.sha1(f"{p}|{stamp}".encode("utf-8", "ignore")).hexdigest()[:20] + ".png")


def _square(img: QImage) -> QImage:
    s = min(img.width(), img.height())
    return img.copy((img.width() - s) // 2, (img.height() - s) // 2, s, s).scaled(
        SIZE, SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def _read_cover(audio: str) -> bytes:
    try:
        from src.engine.sign import read_embedded_cover
        data = read_embedded_cover(audio)
        if data:
            return bytes(data)
    except Exception:
        pass
    if Path(audio).suffix.lower() in (".m4a", ".mp4", ".aac", ".ogg", ".aif", ".aiff", ".wma", ".mp3"):
        try:
            import subprocess

            from src.config import get_ffmpeg_path
            ff = get_ffmpeg_path()
            if ff:
                r = subprocess.run([ff, "-v", "error", "-i", str(audio), "-an", "-frames:v", "1", "-f", "image2pipe",
                                    "-c:v", "mjpeg", "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, timeout=6)
                return r.stdout or b""
        except Exception:
            pass
    return b""


def thumb(audio: str) -> QImage | None:
    """Miniatura cuadrada de la carátula de `audio`, o None si no tiene. Guarda el resultado (también el «no tiene»)."""
    if not audio or not Path(audio).is_file():
        return None
    f = cache_path(audio)
    if f.exists():
        if f.stat().st_size == 0:
            return None
        img = QImage(str(f))
        if not img.isNull():
            return img
    img = QImage.fromData(_read_cover(audio))
    if img.isNull():
        f.write_bytes(b"")
        return None
    img = _square(img)
    img.save(str(f), "PNG")
    return img


def trim_cache() -> None:
    """No más de `MAX_FILES` miniaturas (se van las más antiguas)."""
    try:
        files = sorted(cache_dir().glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in files[MAX_FILES:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass


class ThumbWorker(QThread):
    """Lee las miniaturas de `jobs` = [(clave, [archivos por orden de preferencia])] y las va entregando."""
    ready = Signal(object, object)                       # (clave, QImage)

    def __init__(self, jobs, parent=None):
        super().__init__(parent)
        self._jobs = list(jobs)

    def run(self):
        for key, files in self._jobs:
            if self.isInterruptionRequested():
                return
            for f in files:
                try:
                    img = thumb(f)
                except Exception:
                    img = None
                if img is not None:
                    self.ready.emit(key, img)
                    break
        trim_cache()
