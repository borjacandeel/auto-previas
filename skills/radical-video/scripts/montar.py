#!/usr/bin/env python3
"""Une planos verticales sin alterar su cadencia y añade una sola pista maestra."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def probe(path, selector):
    require(path.is_file(), f"Falta {path}")
    query = ["ffprobe", "-v", "error", "-select_streams", selector, "-show_streams"]
    if selector == "v:0":
        query += ["-show_entries", "packet=pts:stream"]
    info = json.loads(sp.check_output(query + ["-of", "json", str(path.resolve())]))
    require(info.get("streams"), f"Falta la pista {selector} de {path}")
    return info["streams"][0], info.get("packets", [])


def parse_size(s):
    w, h = map(int, s.lower().replace("×", "x").split("x"))
    require(w > 0 and w * 16 == h * 9 and w % 2 == 0, "Usa un tamaño 9:16 con dimensiones pares.")
    return w, h


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clips", nargs="+", type=Path, help="Planos MP4 en el orden de montaje")
    p.add_argument("--out", type=Path, required=True, help="MP4 de salida nuevo")
    p.add_argument("--audio", type=Path, required=True, help="Pista final con la misma duración del montaje")
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--size", default="2160x3840")
    p.add_argument("--allow-upscale", action="store_true", help="Permite ampliar y enumera los planos ampliados")
    p.add_argument("--max-mib", type=float, help="Presupuesto para una copia ligera, en MiB")
    a = p.parse_args()
    require(1 <= a.fps <= 240 and a.out.suffix.lower() == ".mp4" and not a.out.exists(),
            "Revisa los fps y usa un nombre de salida MP4 nuevo.")
    w, h = parse_size(a.size)
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-n",
           "-filter_complex_threads", "2"]
    streams, filters, count = [], [], 0
    for i, path in enumerate(a.clips):
        v, packets = probe(path, "v:0")
        pts = sorted(x["pts"] for x in packets)
        base = Fraction(v["time_base"])
        require(pts and Fraction(v["avg_frame_rate"]) == a.fps and
                all((x-pts[0]) * base * a.fps == j for j, x in enumerate(pts)),
                f"Vuelve a renderizar {path.name} a {a.fps} fps constantes.")
        sw, sh = v["width"], v["height"]
        require(sw*16 == sh*9 and v.get("sample_aspect_ratio", "1:1") == "1:1" and
                not any(s.get("rotation", 0) % 360 for s in v.get("side_data_list", [])),
                f"Prepara {path.name} en vertical 9:16 sin metadatos de rotación.")
        require(v.get("color_transfer") not in {"smpte2084", "arib-std-b67"},
                "Convierte el HDR a SDR antes del montaje.")
        if sw < w:
            require(a.allow_upscale, f"{path.name} requeriría ampliación desde {sw}x{sh}.")
            print(f"REESCALADO · {path.name} · {sw}x{sh} a {w}x{h}")
        print(f"{count}–{count+len(pts)-1} · {path.name}")
        count += len(pts)
        cmd.extend(["-threads", "2", "-i", str(path.resolve())])
        filters.append(f"[{i}:v:0]scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,"
                       f"setsar=1,format=yuv420p,settb=1/{a.fps},setpts=N[v{i}]")
        streams.append(f"[v{i}]")
    n = len(streams)
    filters.append("".join(streams) + f"concat=n={n}:v=1:a=0,settb=1/{a.fps},setpts=N[out]")
    duration = Fraction(count, a.fps)
    audio, _ = probe(a.audio, "a:0")
    length = Fraction(audio["duration_ts"]) * Fraction(audio["time_base"])
    require(abs(length - duration) <= Fraction(1, a.fps),
            f"La pista dura {float(length):.5f} s y los planos suman {float(duration):.5f} s. Ajusta el montaje.")
    require(abs(Fraction(audio.get("start_time", 0))) < Fraction(1, a.fps),
            "La pista de audio debe empezar en cero.")
    cmd += ["-i", str(a.audio.resolve()), "-filter_complex", ";".join(filters),
            "-map", "[out]", "-map", f"{n}:a:0", "-map_metadata", "-1", "-map_chapters", "-1",
            "-r", str(a.fps), "-fps_mode", "cfr", "-c:v", "libx264", "-threads", "4",
            "-crf", "17", "-preset", "veryfast", "-g", str(2*a.fps), "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    if audio["codec_name"] == "aac" and audio["sample_rate"] == "48000" and audio["channels"] == 2:
        print("Copiando la pista AAC original.")
        cmd += ["-c:a", "copy"]
        audio_rate = int(audio.get("bit_rate", 384000))
    else:
        print("Codificando audio a AAC, 48 kHz estéreo, 256 kb/s. Sin normalización.")
        cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]
        audio_rate = 256000
    maxrate = 56000 if w > 1080 else 16000
    if a.max_mib is not None:
        # Reservar espacio para la pista de audio, el contenedor y dos segundos de búfer.
        budget = .96 * a.max_mib * 2**23 - audio_rate * float(duration)
        maxrate = min(maxrate, int(budget / (float(duration) + 2) / 1000))
        require(maxrate >= 200, "El límite de tamaño es demasiado bajo.")
    cmd += ["-maxrate", f"{maxrate}k", "-bufsize", f"{2*maxrate}k", "-movflags", "+faststart"]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        result = Path(tmp)/"final.mp4"
        sp.run(cmd + [str(result.resolve())], check=True)
        video, packets = probe(result, "v:0")
        require(len(packets) == count and Fraction(video["avg_frame_rate"]) == a.fps,
                "El montaje no conserva el número de fotogramas.")
        require(a.max_mib is None or result.stat().st_size <= a.max_mib * 2**20,
                "Se superó el límite. Ajusta el presupuesto y repite la copia.")
        result.rename(a.out)
    print(f"{a.out} · {count} fotogramas · {float(duration):.5f} s · {a.out.stat().st_size/1e6:.2f} MB")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ZeroDivisionError, KeyError, sp.CalledProcessError) as error:
        sys.exit(f"Error de montaje. {error}")
