"""
AutoPrevias — Firmar un tema entero (no una previa).

Solo mete la carátula y las etiquetas (artista, sello…) y guarda el tema en FLAC o WAV a máxima calidad:
· NO se masteriza, NO hay efectos, NO se cambia el volumen, la duración ni la frecuencia de muestreo.
· Se conserva la frecuencia de muestreo y los canales del archivo original; la profundidad es la del original
  (16 o 24 bits) y, si el original es de 32 bits o coma flotante, se guarda en 24 bits (el máximo del FLAC).
· Si el original es un MP3/M4A/OGG se decodifica a 24 bits sin tocar nada más (no mejora la calidad, la conserva).
"""
from __future__ import annotations

import os
import sys
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Optional

import numpy as np

SUPPORTED_FORMATS = ("flac", "wav")
AUDIO_EXTENSIONS = (".wav", ".flac", ".aiff", ".aif", ".mp3", ".m4a", ".ogg", ".opus", ".wma")
LOSSY_EXTENSIONS = (".mp3", ".m4a", ".ogg", ".opus", ".wma")
COVER_SIZE = 1400                     # px (cuadrada) para la carátula incrustada


def unique_path(path: Path) -> Path:
    """Si ya existe, añade « (2)», « (3)»… para no pisar nada."""
    if not path.exists():
        return path
    n = 2
    while True:
        cand = path.with_name(f"{path.stem} ({n}){path.suffix}")
        if not cand.exists():
            return cand
        n += 1


def is_lossy(path: str) -> bool:
    return Path(path).suffix.lower() in LOSSY_EXTENSIONS


def probe(path: str) -> dict:
    """Frecuencia, canales, duración y profundidad del original (sin cargarlo entero)."""
    import soundfile as sf
    try:
        info = sf.info(path)
        sub = info.subtype or ""
        bits = {"PCM_16": 16, "PCM_24": 24, "PCM_32": 32, "PCM_S8": 8, "PCM_U8": 8, "FLOAT": 32, "DOUBLE": 64}.get(sub, 24)
        return {"sr": int(info.samplerate), "channels": int(info.channels), "duration": float(info.duration),
                "bits": bits, "subtype": sub, "format": info.format, "readable": True}
    except Exception:
        return {"sr": 0, "channels": 0, "duration": 0.0, "bits": 24, "subtype": "", "format": "", "readable": False}


def _decode_with_ffmpeg(ffmpeg: str, src: str, dst: str) -> None:
    """Decodifica cualquier formato a WAV PCM de 24 bits conservando frecuencia y canales."""
    res = subprocess.run([ffmpeg, "-y", "-v", "error", "-i", src, "-vn", "-c:a", "pcm_s24le", dst],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=900)
    if res.returncode != 0 or not Path(dst).exists():
        raise RuntimeError("No se pudo leer el audio: " + res.stderr.decode("utf-8", "ignore").strip()[-200:])


def _to_pcm_wav(src: str, dst: str, info: dict, progress_cb: Optional[Callable[[int], None]] = None) -> int:
    """Copia el audio a un WAV PCM de 16 o 24 bits SIN tocar las muestras (por bloques, sin cargar el tema entero).
    Devuelve la profundidad usada."""
    import soundfile as sf
    bits = 16 if info["bits"] == 16 else 24
    subtype = "PCM_16" if bits == 16 else "PCM_24"
    frames_total = max(1, int(info["duration"] * info["sr"]))
    done = 0
    with sf.SoundFile(src) as fin, sf.SoundFile(dst, "w", samplerate=fin.samplerate, channels=fin.channels,
                                                  format="WAV", subtype=subtype) as fout:
        for block in fin.blocks(blocksize=1 << 20, dtype="float64" if info["bits"] >= 24 else "float32", always_2d=True):
            fout.write(np.clip(block, -1.0, 1.0))
            done += len(block)
            if progress_cb:
                progress_cb(min(99, int(100 * done / frames_total)))
    return bits


# ── Etiquetas ID3 dentro del WAV (FFmpeg no deja adjuntar carátula a un WAV) ─────────────────

def _syncsafe(n: int) -> bytes:
    return bytes([(n >> 21) & 0x7F, (n >> 14) & 0x7F, (n >> 7) & 0x7F, n & 0x7F])


def _frame(fid: str, payload: bytes) -> bytes:
    import struct
    return fid.encode("ascii") + struct.pack(">I", len(payload)) + b"\x00\x00" + payload


def _text_frame(fid: str, text: str) -> bytes:
    return _frame(fid, b"\x01\xff\xfe" + text.encode("utf-16-le") + b"\x00\x00")


def build_id3v23(tags: dict, cover_jpeg: Optional[bytes]) -> bytes:
    """Etiqueta ID3v2.3 con título, artista, álbum, sello, género, comentario, año, BPM, tonalidad y carátula."""
    frames = b""
    for fid, key in (("TIT2", "title"), ("TPE1", "artist"), ("TALB", "album"), ("TPUB", "publisher"),
                     ("TCON", "genre"), ("TYER", "year"), ("TBPM", "bpm"), ("TKEY", "key")):
        v = str(tags.get(key) or "").strip()
        if v:
            frames += _text_frame(fid, v)
    c = str(tags.get("comment") or "").strip()
    if c:
        frames += _frame("COMM", b"\x01eng\xff\xfe\x00\x00\xff\xfe" + c.encode("utf-16-le") + b"\x00\x00")
    if cover_jpeg:
        frames += _frame("APIC", b"\x00image/jpeg\x00\x03\x00" + cover_jpeg)
    return b"ID3\x03\x00\x00" + _syncsafe(len(frames)) + frames


def append_id3_to_wav(wav_path: str, tag: bytes, info: bytes = b"", chunk_ids=(b"id3 ", b"ID3 ")) -> None:
    """Añade al final del WAV el trozo LIST/INFO (opcional) y la etiqueta ID3 (carátula incluida) y corrige el tamaño de la
    cabecera RIFF. La etiqueta se escribe con las dos grafías habituales del trozo («id3 » y «ID3 ») porque cada programa
    (Rekordbox, Serato, Traktor, Música, foobar…) busca una u otra."""
    import struct
    chunks = info
    pad = b"\x00" if len(tag) % 2 else b""
    for cid in chunk_ids:
        chunks += cid + struct.pack("<I", len(tag)) + tag + pad
    with open(wav_path, "r+b") as f:
        f.seek(0, os.SEEK_END)
        f.write(chunks)
        f.seek(4)
        riff = struct.unpack("<I", f.read(4))[0]
        f.seek(4)
        f.write(struct.pack("<I", riff + len(chunks)))


def make_cover_jpeg(image_path: str, size: int = COVER_SIZE) -> Optional[str]:
    """Convierte CUALQUIER imagen (JPG, PNG con transparencia, WebP, GIF, CMYK…) en un JPEG cuadrado RGB de `size` px
    (la imagen entera, centrada sobre fondo oscuro) en un archivo temporal propio. Devuelve su ruta o None si no se pudo."""
    try:
        from PIL import Image, ImageOps
        with Image.open(image_path) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                base = Image.new("RGBA", im.size, (14, 14, 17, 255))
                base.alpha_composite(im)
                im = base
            im = im.convert("RGB")
            im.thumbnail((size, size), Image.LANCZOS)
            square = Image.new("RGB", (size, size), (14, 14, 17))
            square.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
            tmp = tempfile.NamedTemporaryFile(prefix="autoprevias_cover_", suffix=".jpg", delete=False)
            tmp.close()
            try:
                square.save(tmp.name, "JPEG", quality=92, optimize=True, subsampling=0)
            except Exception:
                Path(tmp.name).unlink(missing_ok=True)
                raise
            return tmp.name
    except Exception:
        return None


def _id3_unsync(n: bytes) -> int:
    return ((n[0] & 0x7F) << 21) | ((n[1] & 0x7F) << 14) | ((n[2] & 0x7F) << 7) | (n[3] & 0x7F)


def _picture_from_id3(tag: bytes) -> Optional[bytes]:
    """Imagen del primer fotograma APIC de una etiqueta ID3v2.3/2.4 (bytes de la etiqueta completa, con su cabecera)."""
    import struct
    if len(tag) < 10 or tag[:3] != b"ID3":
        return None
    ver = tag[3]
    pos, end = 10, min(len(tag), 10 + _id3_unsync(tag[6:10]))
    while pos + 10 <= end:
        fid = tag[pos:pos + 4]
        if not fid.strip(b"\x00"):
            break
        size = _id3_unsync(tag[pos + 4:pos + 8]) if ver >= 4 else struct.unpack(">I", tag[pos + 4:pos + 8])[0]
        body = tag[pos + 10:pos + 10 + size]
        if fid == b"APIC" and size > 4:
            enc = body[0]
            i = body.index(b"\x00", 1) + 1 if b"\x00" in body[1:] else len(body)      # fin del tipo MIME
            i += 1                                                                    # tipo de imagen
            if enc in (1, 2):                                                         # descripción UTF-16: termina en doble nulo
                while i + 1 < len(body) and body[i:i + 2] != b"\x00\x00":
                    i += 2
                i += 2
            else:
                while i < len(body) and body[i] != 0:
                    i += 1
                i += 1
            return bytes(body[i:]) or None
        pos += 10 + size
    return None


def read_embedded_cover(path: str) -> Optional[bytes]:
    """Lee del archivo YA guardado la carátula incrustada (bytes de la imagen) o None. Entiende FLAC (bloque PICTURE, con o
    sin etiqueta ID3 delante), WAV (trozo «id3 »/«ID3 ») y cualquier archivo con etiqueta ID3 al principio (MP3…)."""
    import struct
    try:
        with open(path, "rb") as f:
            head = f.read(10)
            id3_len = 0
            id3_tag = b""
            if head[:3] == b"ID3":
                id3_len = 10 + _id3_unsync(head[6:10])
                f.seek(0)
                id3_tag = f.read(id3_len)
                head = f.read(4)
                f.seek(id3_len)
            else:
                f.seek(0)
            magic = f.read(4)
            if magic == b"fLaC":
                while True:
                    h = f.read(4)
                    if len(h) < 4:
                        break
                    last, typ, ln = h[0] >> 7, h[0] & 0x7F, int.from_bytes(h[1:4], "big")
                    if typ == 6:
                        body = f.read(ln)
                        o = 4
                        ml = struct.unpack(">I", body[o:o + 4])[0]
                        o += 4 + ml
                        dl = struct.unpack(">I", body[o:o + 4])[0]
                        o += 4 + dl + 16
                        n = struct.unpack(">I", body[o:o + 4])[0]
                        return bytes(body[o + 4:o + 4 + n]) or None
                    f.seek(ln, os.SEEK_CUR)
                    if last:
                        break
                return _picture_from_id3(id3_tag) if id3_tag else None
            if magic == b"RIFF":
                f.seek(id3_len + 12)
                while True:
                    h = f.read(8)
                    if len(h) < 8:
                        break
                    cid, ln = h[:4], struct.unpack("<I", h[4:8])[0]
                    if cid in (b"id3 ", b"ID3 "):
                        return _picture_from_id3(f.read(ln))
                    f.seek(ln + (ln & 1), os.SEEK_CUR)
                return None
            if id3_tag:
                return _picture_from_id3(id3_tag)
    except Exception:
        return None
    return None


def verify_cover(ffmpeg: str, path: str) -> bool:
    """Comprueba en el archivo YA guardado que lleva una carátula incrustada y que es una imagen válida. Primero la lee con
    el lector propio (y la abre con Pillow); si el formato no lo entiende, recurre a FFmpeg (¿hay un flujo de imagen?)."""
    img = read_embedded_cover(path)
    if img:
        try:
            from io import BytesIO
            from PIL import Image
            with Image.open(BytesIO(img)) as im:
                im.verify()
            return True
        except Exception:
            return False
    try:
        res = subprocess.run([ffmpeg, "-hide_banner", "-i", path], capture_output=True, timeout=30)
        txt = (res.stderr or b"").decode("utf-8", "ignore")
        return "Video:" in txt
    except Exception:
        return False


def prepend_id3_to_flac(flac_path: str, tag: bytes) -> None:
    """Pone una etiqueta ID3v2 delante del FLAC. No es lo habitual en FLAC, pero libFLAC, FFmpeg, VLC, foobar2000… la saltan sin
    problema y es lo que hace que el Finder y la Vista rápida de macOS muestren la carátula de un FLAC (con solo el bloque
    PICTURE de FLAC no la enseñan)."""
    tmp = flac_path + ".id3tmp"
    try:
        with open(flac_path, "rb") as src, open(tmp, "wb") as dst:
            dst.write(tag)
            while True:
                chunk = src.read(1 << 20)
                if not chunk:
                    break
                dst.write(chunk)
        os.replace(tmp, flac_path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _info_chunk(tags: dict) -> bytes:
    """Trozo LIST/INFO del WAV (lo leen el Explorador de Windows y muchos programas): título, artista, álbum, etc."""
    import struct
    items = b""
    for fid, key in (("INAM", "title"), ("IART", "artist"), ("IPRD", "album"), ("ICMT", "comment"), ("IGNR", "genre"),
                     ("ICRD", "year"), ("ISFT", "software")):
        v = str(tags.get(key) or "").strip()
        if not v:
            continue
        data = v.encode("utf-8", "replace") + b"\x00"
        if len(data) % 2:
            data += b"\x00"
        items += fid.encode("ascii") + struct.pack("<I", len(data)) + data
    if not items:
        return b""
    body = b"INFO" + items
    return b"LIST" + struct.pack("<I", len(body)) + body


def read_source_tags(ffmpeg: str, src: str) -> dict:
    """Etiquetas que ya trae el original (se conservan si no se cambian): título, BPM, tonalidad…"""
    try:
        res = subprocess.run([ffmpeg, "-v", "error", "-i", src, "-f", "ffmetadata", "-"],
                             capture_output=True, timeout=20)
        out = {}
        for line in res.stdout.decode("utf-8", "ignore").splitlines():
            if "=" in line and not line.startswith(";"):
                k, v = line.split("=", 1)
                out[k.strip().lower()] = v.strip()
        return out
    except Exception:
        return {}


def sign_track(
    src_path: str,
    out_dir: str,
    fmt: str = "flac",
    cover_path: Optional[str] = None,
    metadata: Optional[dict] = None,
    progress_cb: Optional[Callable[[int, str], None]] = None,
    finder_compat: Optional[bool] = None,
) -> dict:
    """Firma el tema entero. Devuelve {path, format, sr, bits, channels, cover, cover_ok, finder, warnings}.

    `finder_compat` (solo FLAC): añade además una etiqueta ID3 delante del archivo para que el Finder y la Vista rápida de
    macOS enseñen la carátula. Por defecto está activo en macOS."""
    from src.config import get_ffmpeg_path
    fmt = fmt.lower()
    if fmt not in SUPPORTED_FORMATS:
        raise ValueError(f"Formato no válido: {fmt}")
    src = str(src_path)
    if not Path(src).is_file():
        raise FileNotFoundError(src)

    def prog(p: int, m: str):
        if progress_cb:
            progress_cb(p, m)

    from src.ffmpeg_fetch import ensure_ffmpeg   # si falta, se descarga solo

    ffmpeg = ensure_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("Falta FFmpeg: sin él no se puede incrustar la carátula.")
    meta = dict(metadata or {})
    warnings = []
    info = probe(src)
    out_dir_p = Path(out_dir)
    out_dir_p.mkdir(parents=True, exist_ok=True)
    target = unique_path(out_dir_p / f"{Path(src).stem}.{fmt}")

    tmp_files = []
    try:
        # 1) audio de trabajo: WAV PCM 16/24 bits con las mismas muestras que el original
        prog(5, "Leyendo el tema…")
        work = tempfile.NamedTemporaryFile(prefix="autoprevias_sign_", suffix=".wav", delete=False)
        work.close()
        tmp_files.append(work.name)
        if info["readable"] and not is_lossy(src):
            bits = _to_pcm_wav(src, work.name, info, lambda pc: prog(5 + int(pc * 0.45), "Copiando el audio sin tocarlo…"))
            if info["bits"] > 24:
                warnings.append("bits_reducidos")
        else:
            prog(10, "Decodificando el tema…")
            _decode_with_ffmpeg(ffmpeg, src, work.name)
            info = {**info, **probe(work.name)}
            bits = 24
            if is_lossy(src):
                warnings.append("origen_con_perdida")

        # 2) carátula cuadrada (si hay): JPEG RGB propio, venga la imagen como venga
        cover = None
        if cover_path:
            if not Path(cover_path).is_file():
                warnings.append("caratula_no_encontrada")
            else:
                cover = make_cover_jpeg(cover_path)
                if cover:
                    tmp_files.append(cover)
                else:
                    from src.engine.export import prepare_cover_art
                    cover = prepare_cover_art(cover_path, output_size=COVER_SIZE)
                    if cover is None:
                        warnings.append("sin_caratula")

        # 3) guardar con carátula y etiquetas (las del original se conservan salvo las que se cambien)
        prog(55, "Incrustando la carátula y las etiquetas…")
        tags = {"title": meta.get("title"), "artist": meta.get("artist"), "album": meta.get("album"),
                "publisher": meta.get("label"), "genre": meta.get("genre"), "comment": meta.get("comment"),
                "date": meta.get("year")}
        if fmt == "flac":
            cmd = [ffmpeg, "-y", "-v", "error", "-i", work.name, "-i", src]
            if cover:
                cmd += ["-i", str(cover)]
            cmd += ["-map", "0:a"]
            if cover:
                cmd += ["-map", "2:v"]
            cmd += ["-map_metadata", "1", "-c:a", "flac", "-compression_level", "8"]
            if cover:
                cmd += ["-c:v", "copy", "-disposition:v:0", "attached_pic",
                        "-metadata:s:v:0", "title=Cover", "-metadata:s:v:0", "comment=Cover (front)"]
            for k, v in tags.items():
                if v is not None and str(v).strip():
                    cmd += ["-metadata", f"{k}={str(v).strip()}"]
            cmd.append(str(target))
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=900)
            if res.returncode != 0 or not target.exists():
                target.unlink(missing_ok=True)
                raise RuntimeError("No se pudo guardar el archivo: " + res.stderr.decode("utf-8", "ignore").strip()[-200:])
            if finder_compat is None:
                finder_compat = sys.platform == "darwin"
            if cover and finder_compat:
                old = read_source_tags(ffmpeg, src)
                jpeg = Path(cover).read_bytes()
                prepend_id3_to_flac(str(target), build_id3v23({
                    "title": tags["title"] or old.get("title") or Path(src).stem, "artist": tags["artist"] or old.get("artist"),
                    "album": tags["album"] or old.get("album"), "publisher": tags["publisher"] or old.get("publisher"),
                    "genre": tags["genre"] or old.get("genre"), "comment": tags["comment"] or old.get("comment"),
                    "year": tags["date"] or (old.get("date") or "")[:4]}, jpeg))
        else:
            import shutil
            shutil.copyfile(work.name, str(target))                    # mismas muestras, sin recodificar
            old_tags = read_source_tags(ffmpeg, src)
            merged = {
                "title": tags["title"] or old_tags.get("title") or Path(src).stem,
                "artist": tags["artist"] or old_tags.get("artist"),
                "album": tags["album"] or old_tags.get("album"),
                "publisher": tags["publisher"] or old_tags.get("publisher") or old_tags.get("label"),
                "genre": tags["genre"] or old_tags.get("genre"),
                "comment": tags["comment"] or old_tags.get("comment"),
                "year": tags["date"] or (old_tags.get("date") or "")[:4],
                "bpm": old_tags.get("tbpm") or old_tags.get("bpm"),
                "key": old_tags.get("tkey") or old_tags.get("initialkey") or old_tags.get("key"),
            }
            jpeg = Path(cover).read_bytes() if cover else None
            append_id3_to_wav(str(target), build_id3v23(merged, jpeg), _info_chunk({
                "title": merged["title"], "artist": merged["artist"], "album": merged["album"], "comment": merged["comment"],
                "genre": merged["genre"], "year": merged["year"], "software": "AutoPrevias · Radical Records"}))
        # 4) comprobar en el archivo guardado que la carátula está de verdad dentro
        cover_ok = verify_cover(ffmpeg, str(target)) if cover else False
        if cover and not cover_ok:
            warnings.append("caratula_no_verificada")
        prog(100, "¡Listo!")
        return {"path": str(target), "format": fmt, "sr": info["sr"], "bits": bits, "channels": info["channels"],
                "cover": bool(cover), "cover_ok": cover_ok, "finder": bool(fmt == "flac" and cover and finder_compat),
                "warnings": warnings}
    finally:
        for f in tmp_files:
            try:
                os.unlink(f)
            except OSError:
                pass
