"""Lleva el vídeo ya montado (160 BPM) al tempo de otro tema sin volver a renderizar las escenas.

Uso:  python retempo.py <origen.mp4> <segundos por pulso> <salida.mp4>
Cada fotograma de salida mezcla los dos vecinos del original (a 120 fps el paso es de 8 ms); en los cortes y golpes de luz elige uno.
"""
import subprocess as sp
import sys
import cv2
import numpy as np

src, P, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
W, H, FPS, TOT = 1440, 2560, 120, 5040
k = .375 / P; N = int(round(TOT / k)); n = W * H * 3 // 2
d = sp.Popen(["ffmpeg", "-v", "error", "-i", src, "-an", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=sp.PIPE, bufsize=n)
e = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-i", "-",
              "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-g", "240", "-pix_fmt", "yuv420p", "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out], stdin=sp.PIPE, bufsize=n)
lee = lambda: np.frombuffer(d.stdout.read(n), "u1")
mini = lambda f: f[:W * H].reshape(H, W)[::20, ::20].astype("i2")
i, A = 0, lee(); B = lee(); salto = np.abs(mini(A) - mini(B)).mean(); cortes = 0
for j in range(N):
    p = min(j * k, TOT - 1); a = int(p)
    while i < a:
        i += 1; A = B; B = lee() if i + 1 < TOT else A
        salto = np.abs(mini(A) - mini(B)).mean()
    w = p - a
    if salto > 9: w = float(w > .5); cortes += 1
    else: w = min(1., max(0., (w - .5) * 1.5 + .5))
    e.stdin.write((A if w == 0 else B if w == 1 else cv2.addWeighted(A, 1 - w, B, w, 0)).tobytes())
e.stdin.close(); e.wait(); d.stdout.close(); d.wait(); print(f"{N} fotogramas · {N / FPS:.4f} s · {cortes} en cortes/golpes · código {e.returncode}")
