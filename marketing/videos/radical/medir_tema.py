"""Mide un tema para montarlo con con_tema.py: segundos por pulso (P), primer pulso (CERO) y energía de cada frase.

Uso:  python medir_tema.py <tema.wav> [bpm mínimo] [bpm máximo]
El tema no se toca nunca: con P y CERO se elige el montaje y es la imagen la que se adapta (retempo.py).
"""
import sys
import numpy as np
import soundfile as sf
from scipy.signal import butter, correlate, sosfiltfilt

y, sr = sf.read(sys.argv[1], always_2d=True); m = y.mean(1); lo_, hi_ = (float(a) for a in (sys.argv[2:4] or (120, 200)))
H = sr // 1000; k = len(m) // H; f = sr / H
env = lambda x: np.sqrt((x[:k * H].reshape(k, H) ** 2).mean(1))
banda = lambda tipo, c: env(sosfiltfilt(butter(3, c, tipo, fs=sr, output="sos"), m))
gra, agu, tot = banda("lowpass", 150), banda("highpass", 1500), env(m)
sube = sum(np.maximum(0, np.diff(np.log(e + 1e-3), prepend=0)) for e in (agu, tot)); s = np.convolve(sube, np.hanning(9), "same")

# 1) tempo aproximado por los ataques; 2) exacto con dos partes iguales del tema separadas 16-96 pulsos
F = np.abs(np.fft.rfft(s, 1 << 22)); hz = np.arange(len(F)) * f / (1 << 22); F[(hz < lo_ / 60) | (hz > hi_ / 60)] = 0; P = 1 / hz[int(np.argmax(F))]
L = int(3 * sr); a = int(np.argmax(np.convolve(gra, np.ones(3000), "valid")[:max(1, k // 2)]) / f * sr); ref = m[a:a + L]; ac = np.concatenate([[0], np.cumsum(m ** 2)]); mejor = (0, P, 0)
for n in range(16, 97, 8):
    c0 = a + int(n * P * sr); w = int(min(.004 * n * P, .3 * P) * sr)
    if c0 + w + L > len(m): break
    seg = m[c0 - w:c0 + w + L]; c = correlate(seg, ref, "valid", method="fft") / (np.sqrt((ac[c0 - w + L:c0 + w + L + 1] - ac[c0 - w:c0 + w + 1]) * (ref ** 2).sum()) + 1e-9)
    j = int(np.argmax(c)); mejor = max(mejor, (float(c[j]), (n * P * sr - w + j) / sr / n, n))
if mejor[0] > .5: P = mejor[1]
# 3) primer pulso: el grave cae justo antes de cada bombo y sube a la vez que el ataque (así no se confunde con la melodía ni con el bajo a contratiempo); ahí se busca el ataque exacto
n = int(round(P * f)); fuerte = np.convolve(gra, np.ones(n) / n, "same") > .5 * np.percentile(gra, 95); G, A = np.zeros(n), np.zeros(n); lg = np.log(gra + 1e-3)
for i in range(1, int(k / f / P) - 1):
    q = int(round(i * P * f))
    if fuerte[q + n // 2]: G += lg[q:q + n]; A += np.minimum(sube[q:q + n], 2)
g3 = np.tile(G, 3); salto = [g3[n + i:n + i + 50].mean() - g3[n + i - 25:n + i].mean() for i in range(n)]; a3 = np.tile(A, 3)
c = int(np.argmax([max(0, salto[i]) * a3[n + i - 15:n + i + 16].max() for i in range(n)]))
CERO = (c - 35 + int(np.argmax(a3[n + c - 35:n + c + 36]))) % n / f
print(f"P = {P:.5f}   # {60 / P:.2f} BPM (repetición exacta a {mejor[2]} pulsos, parecido {mejor[0]:.2f})\nCERO = {CERO:.4f}\nDuración {len(m) / sr:.2f} s · {int((len(m) / sr - CERO) / P)} pulsos")
db = lambda e, q: 20 * np.log10(np.sqrt((e[int(q * f):int((q + P) * f)] ** 2).mean()) + 1e-6)
print("pulso  segundo  grave/agudo (dB) de cada pulso; el bombo se ve en el grave")
for i in range(0, int((len(m) / sr - CERO) / P), 8):
    print(f"{i:5d} {CERO + i * P:7.2f}   " + "  ".join(f"{db(gra, CERO + q * P):4.0f}/{db(agu, CERO + q * P):4.0f}" for q in range(i, i + 8) if CERO + (q + 1) * P < k / f))
