#!/usr/bin/env python3
"""Control local de una promo vertical H.264/AAC. Requiere ffmpeg y ffprobe."""
import argparse
import hashlib
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def probe(path, *args):
    require(path.is_file(), f"No existe el archivo {path}")
    cmd = ["ffprobe", "-v", "error", "-of", "json", *args, str(path.resolve())]
    return json.loads(subprocess.check_output(cmd, text=True))


def audio_signature(path):
    # Cada paquete lleva su propio SHA-256, tiempos, tamaño y datos de recorte.
    info = probe(path, "-select_streams", "a:0", "-show_data_hash", "sha256",
                 "-show_entries", "stream=codec_name,time_base,extradata_hash,sample_rate,channels:"
                 "packet=pts,dts,duration,size,flags,data_hash:packet_side_data=skip_samples,discard_padding")
    require(info.get("streams") and info["streams"][0]["codec_name"] == "aac",
            f"Se necesita una pista AAC de referencia en {path.name}")
    packets = info.get("packets", [])
    require(packets and all("data_hash" in p for p in packets), "No se pudo verificar el audio")
    data = json.dumps([info["streams"][0], packets], sort_keys=True).encode()
    return hashlib.sha256(data).hexdigest()


def decode(path, count, allow_holds):
    # Cada fotograma reducido genera una huella. YDIF mide el cambio medio de
    # luminancia entre vecinos y ayuda a detectar pares recodificados con pérdidas.
    vf = (r"scale=216:-2:flags=area,format=yuv420p,signalstats,"
          r"metadata=mode=print:key=lavfi.signalstats.YDIF:file='pipe\:2'")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "3",
           "-filter_threads", "1", "-i", str(path.resolve()), "-map", "0:v:0",
           "-vf", vf, "-vsync", "0", "-f", "framemd5", "-",
           "-map", "0:a:0", "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    require(result.returncode == 0, "Fallo de decodificación. " + result.stderr[-350:])
    frames = [r.split(",")[-1].strip() for r in result.stdout.splitlines() if r and r[0] != "#"]
    delta = [float(r.split("=")[-1]) for r in result.stderr.splitlines()
             if r.startswith("lavfi.signalstats.YDIF=")]
    require(len(frames) == count == len(delta), "El número de fotogramas decodificados no coincide")
    repeats = [i for i in range(1, count) if frames[i] == frames[i-1]]
    print(f"Decodificación completa · {len(set(frames))}/{count} imágenes distintas a escala reducida"
          f" · repeticiones contiguas {len(repeats)}")
    if repeats:
        print("Primeros índices repetidos desde cero ·", *repeats[:10])
    # Un flash o un rótulo quieto pueden repetir varios fotogramas. Buscar una
    # alternancia persistente, sin confundir un destello aislado con vídeo a 30 fps.
    pairs = [0, 0]
    for i in range(2, count - 1):
        if delta[i] < 0.25 and delta[i] < 0.20 * min(delta[i-1], delta[i+1]):
            pairs[i % 2] += 1
    if count >= 12 and (len(repeats) >= 0.4 * count or max(pairs) > 0.3 * count):
        print(f"Pares casi estáticos en una misma fase de la cadencia · {max(pairs)}")
        issue = "Hay muchas repeticiones o pares casi idénticos. Revisa si se duplicaron fotogramas."
        require(allow_holds, issue)
        print("AVISO ·", issue)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="MP4 vertical 9:16 con audio estéreo a 48 kHz")
    parser.add_argument("--fps", type=Fraction, default=Fraction(60), help="FPS exactos, por defecto 60")
    parser.add_argument("--size", help="Resolución esperada, p. ej. 2160x3840")
    parser.add_argument("--duration", type=Fraction, help="Duración en segundos, al fotograma más cercano")
    parser.add_argument("--audio-ref", type=Path, help="MP4 o M4A cuyo AAC debe conservarse sin cambios")
    parser.add_argument("--max-mib", type=Fraction, help="Límite de peso en MiB")
    parser.add_argument("--allow-holds", action="store_true", help="Admitir pausas visuales intencionales")
    args = parser.parse_args()
    path, fps = args.video, args.fps
    require(fps > 0, "Los fps deben ser positivos")
    meta = probe(path, "-show_streams", "-show_format")
    fmt = meta["format"]
    require("mp4" in fmt["format_name"].split(",") and path.suffix.lower() == ".mp4",
            "El contenedor debe ser MP4")
    size = path.stat().st_size
    print(f"{path.name} · {size:,} bytes · {size / 2**20:.2f} MiB")
    if args.max_mib is not None:
        require(size <= args.max_mib * 2**20, "Se supera el límite de tamaño")
    video = [s for s in meta["streams"] if s["codec_type"] == "video"]
    audio = [s for s in meta["streams"] if s["codec_type"] == "audio"]
    require(len(video) == len(audio) == 1, "Se espera una pista de vídeo y una de audio")
    v, a = video[0], audio[0]
    w, h = v["width"], v["height"]
    dimensions = f"{w}x{h}"
    require(v["codec_name"] == "h264" and v["pix_fmt"] in ("yuv420p", "yuvj420p"),
            "Usa H.264 4:2:0 de 8 bits")
    require(w * 16 == h * 9 and v.get("sample_aspect_ratio", "1:1") == "1:1",
            "El vídeo debe ser vertical 9:16 con píxeles cuadrados")
    require(not any(s.get("rotation", 0) % 360 for s in v.get("side_data_list", [])),
            "La pista contiene rotación. Exporta los fotogramas con la orientación final")
    if args.size:
        require(dimensions == args.size.lower().replace("×", "x"), f"Resolución inesperada de {dimensions}")
    require(a["codec_name"] == "aac" and a["channels"] == 2 and a["sample_rate"] == "48000",
            "Usa audio AAC estéreo a 48 kHz")
    require(v["start_pts"] == a["start_pts"] == 0, "Las pistas de audio y vídeo deben empezar en cero")
    require(Fraction(v["avg_frame_rate"]) == fps, f"Se esperaban {fps} fps y hay {v['avg_frame_rate']}")
    vt, at = Fraction(v["time_base"]), Fraction(a["time_base"])
    duration = v["duration_ts"] * vt
    audio_duration = a["duration_ts"] * at
    count = int(v["nb_frames"])
    require(duration * fps == count, "Duración de vídeo incompatible con el número de fotogramas")
    if args.duration is not None:
        require(count == int(args.duration * fps + Fraction(1, 2)), f"Duración inesperada de {float(duration):.6f} s")
    require(abs(audio_duration - duration) <= Fraction(1024, 48000),
            "El desfase de duración entre audio y vídeo supera un paquete AAC")
    require(abs(Fraction(fmt["duration"]) - max(duration, audio_duration)) <= Fraction(1, 1000),
            "La duración del contenedor no coincide con las pistas")
    # El orden de presentación difiere del de decodificación cuando hay fotogramas B.
    info = probe(path, "-select_streams", "v:0", "-show_entries", "packet=pts")
    pts = sorted(p["pts"] for p in info["packets"])
    require(len(pts) == count, "Número de paquetes de vídeo incorrecto")
    for i, t in enumerate(pts):
        require(t * vt * fps == i, f"Cadencia irregular en el fotograma {i}")
    print(f"H.264 {v['pix_fmt']} · {dimensions} · {fps} fps constantes · {count} fotogramas · {float(duration):.6f} s")
    print(f"AAC · 48 kHz estéreo · {float(audio_duration):.6f} s · ambas pistas empiezan en cero")
    if args.audio_ref:
        sig = audio_signature(path)
        require(sig == audio_signature(args.audio_ref), "Los paquetes AAC o sus tiempos han cambiado")
        print("AAC idéntico · SHA-256 del registro de paquetes y tiempos ·", sig)
    decode(path, count, args.allow_holds)
    print("OK · Comprobaciones técnicas superadas")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, ZeroDivisionError, subprocess.CalledProcessError) as error:
        print("ERROR ·", error, file=sys.stderr)
        sys.exit(1)
