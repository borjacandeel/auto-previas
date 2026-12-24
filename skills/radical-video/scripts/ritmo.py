#!/usr/bin/env python3
"""Genera un reloj de animación con la rejilla y los golpes en pistas separadas."""
import argparse
import array
import json
import math
from fractions import Fraction
from pathlib import Path
import subprocess
import sys

HZ = 48000


def nearest(x):
    return math.floor(x + Fraction(1, 2))


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio", type=Path, help="Audio o vídeo local con la mezcla definitiva")
    p.add_argument("out", type=Path, help="JSON nuevo")
    p.add_argument("--bpm", type=Fraction, required=True, help="Tempo en negras por minuto")
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--origin", type=Fraction, default=Fraction(0),
                   help="Segundo de inicio del primer compás")
    p.add_argument("--beats", type=int, default=4, help="Negras por compás")
    p.add_argument("--duration", type=Fraction, help="Duración exacta del montaje en segundos")
    p.add_argument("--kicks", type=Path, help="Archivo JSON con una lista de tiempos de bombo en segundos")
    p.add_argument("--wave", action="store_true", help="Añadir 256 puntos de osciloscopio por fotograma")
    a = p.parse_args()
    if not (0 < a.bpm <= 600 and 0 < a.fps <= 240 and a.beats >= 1):
        p.error("Comprueba --bpm, --fps y --beats.")
    if a.duration is not None and a.duration <= 0:
        p.error("--duration debe ser positiva.")
    if a.out.exists():
        p.error("Elige otro nombre de salida. El archivo ya existe.")
    if not a.audio.is_file():
        p.error("Falta la pista de audio.")
    return a


def timeline(a):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(a.audio.resolve()),
           "-map", "0:a:0", "-ac", "2", "-ar", str(HZ)]
    if a.duration:
        cmd.extend(["-t", str(float(a.duration))])
    data = subprocess.check_output(cmd + ["-f", "s16le", "-"])
    samples = array.array("h", data)
    if sys.byteorder != "little":
        samples.byteswap()
    length = len(samples) // 2
    duration = a.duration or Fraction(length, HZ)
    n = nearest(duration * a.fps)
    if not n or length + HZ / a.fps < n * HZ / a.fps:
        raise ValueError("La pista es demasiado corta para el montaje.")
    beat = Fraction(60, 1) / a.bpm
    i = max(0, math.ceil(-a.origin / beat))
    grid = []
    while True:
        t = a.origin + i * beat
        frame = nearest(t * a.fps)
        if frame >= n:
            break
        grid.append({"s": round(float(t), 8), "f": frame, "bar": i // a.beats + 1,
                     "beat": i % a.beats + 1})
        i += 1
    kicks = []
    if a.kicks:
        times = json.loads(a.kicks.read_text(encoding="utf-8"), parse_float=Fraction)
        if not isinstance(times, list) or not all(type(t) in (Fraction, int) and t >= 0 for t in times):
            raise ValueError("--kicks requiere una lista de segundos positivos o cero.")
        kicks = sorted({nearest(t * a.fps) for t in times if nearest(t * a.fps) < n})
    frames = []
    hits = set(kicks)
    last = -math.inf
    for f in range(n):
        if f in hits:
            last = f
        lo = nearest(Fraction(f * HZ, a.fps))
        hi = nearest(Fraction((f + 1) * HZ, a.fps))
        part = samples[lo*2:hi*2]
        rms = math.sqrt(sum(x*x for x in part) / max(1, len(part))) / 32768
        peaks = [max(map(abs, part[ch::2]), default=0) / 32768 for ch in range(2)]
        row = {"rms": round(rms, 5), "l": round(peaks[0], 5), "r": round(peaks[1], 5),
               "kick": round(math.exp(-12 * (f-last) / a.fps), 5)}
        if a.wave:
            # 512 muestras, 256 pares estéreo promediados. Centrar en la ventana de imagen.
            start = (lo + hi) // 2 - 256
            row["wave"] = [round(sum(samples[k*2:k*2+4]) / 131072, 4)
                           if 0 <= k < length else 0 for k in range(start, start+512, 2)]
        frames.append(row)
    return dict(fps=a.fps, bpm=float(a.bpm), beats_per_bar=a.beats, origin=float(a.origin),
                total=n, duration=n/a.fps, grid=grid, kicks=kicks, frames=frames)


if __name__ == "__main__":
    args = parse_args()
    try:
        table = timeline(args)
        with args.out.open("x", encoding="utf-8") as out:
            json.dump(table, out, separators=(",", ":"), allow_nan=False)
        print(f"{table['total']} fotogramas · {len(table['grid'])} tiempos · "
              f"{len(table['kicks'])} bombos marcados · {args.out}")
        if args.kicks is None:
            print("Sin marcadores de bombo, kick queda a cero. La rejilla marca el tempo.")
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit(f"Error al generar el reloj musical. {e}")
