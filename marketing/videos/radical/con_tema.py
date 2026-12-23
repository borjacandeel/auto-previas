"""Pone un tema propio y la voz al vídeo n08, respetando el tempo ORIGINAL del tema: es la imagen la que se adapta (retempo.py).

Uso:  python con_tema.py <trabajo> <tema.wav> <voz.wav>  →  <trabajo>/audio/con_voz.wav, musica_tema.wav y voz.wav (pistas)
El tema, la voz y sus medidas (tempo, primer pulso, montaje) son de este vídeo; ni el tema ni la voz se suben al repositorio.
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample, resample_poly, sosfilt, sosfiltfilt
from pedalboard import Compressor, HighpassFilter, HighShelfFilter, PeakFilter, Pedalboard, Reverb, time_stretch

SR = 48000
P = .34768                     # un pulso del tema (172,57 BPM; medido entre el 1.er y el 2.º drop, que son idénticos)
CERO = .0277                   # primer pulso del tema
PULSOS = 112                   # el vídeo entero
DUR = PULSOS * P
# (pulso del vídeo, pulso del tema, cuántos): siempre en principio de frase, justo antes del bombo
MONTAJE = [(0, 16, 24), (24, 72, 64), (88, 40, 12), (100, 64, 8), (108, 148, 4)]
# (inicio y fin en la toma, pulso del vídeo donde entra, velocidad)
FRASES = [(.07, 1.47, .30, 1.08), (1.70, 3.24, 4.25, 1.08), (3.26, 4.02, 8.35, 1.04), (4.56, 5.87, 10.6, 1.05), (8.22, 9.36, 17.0, 1.04), (9.63, 12.14, 26.0, 1.04),
          (12.59, 14.32, 41.0, 1.04), (14.49, 16.02, 52.0, 1.02), (16.27, 17.73, 56.35, 1.05), (17.74, 18.93, 60.55, 1.05), (18.95, 20.0, 64.05, 1.02),
          (20.24, 21.05, 68.3, 1.0), (21.13, 22.82, 72.1, 1.03), (23.03, 24.30, 80.1, 1.03), (24.29, 25.32, 84.0, 1.03), (25.54, 26.36, 88.2, 1.03),
          (26.52, 27.47, 90.9, 1.02), (27.49, 28.15, 94.0, 1.0), (28.31, 29.06, 96.0, 1.0), (29.29, 30.52, 100.15, 1.08), (30.64, 32.46, 103.6, 1.14), (32.54, 33.5, 108.35, 1.0)]


def filt(x, tipo, f, o=2, cero=False): return (sosfiltfilt if cero else sosfilt)(butter(o, f, tipo, fs=SR, output="sos"), x, axis=0)
def pico(x): return float(np.abs(resample_poly(x, 4, 1, axis=0)).max())
def lufs(x):
    """Sonoridad integrada (BS.1770 con puertas), sin dependencias."""
    from scipy.signal import lfilter
    k = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    k = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], k, axis=0)
    n, s = int(.4 * SR), int(.1 * SR); z = np.array([(k[i:i + n] ** 2).mean(0).sum() for i in range(0, len(k) - n, s)]); L = -.691 + 10 * np.log10(z + 1e-12)
    g = L > -70; r = -.691 + 10 * np.log10(z[g].mean()) - 10; g &= L > r; return -.691 + 10 * np.log10(z[g].mean())


def limita(x, techo, suelta=.07):
    p = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[:len(x) * 4].reshape(-1, 4).max(1); w = int(.002 * SR) | 1
    g = -maximum_filter1d(-np.minimum(1, techo / np.maximum(p, 1e-9)), 2 * w + 1); o = np.empty_like(g); c = 1.; r = 1 - np.exp(-1 / (suelta * SR))
    for i in range(len(g)): c = min(g[i], c + (1 - c) * r); o[i] = c
    return x * uniform_filter1d(o, w)[:, None]


T, tema, voz = Path(sys.argv[1]), sf.read(sys.argv[2])[0], sf.read(sys.argv[3])[0]
N = int(round(DUR * SR)); music = np.zeros((N + SR, 2)); f = int(.004 * SR); antes = int(.006 * SR)
for v, t, n in MONTAJE:                                    # empalmes de 4 ms justo antes del ataque
    a = int(round((CERO + t * P) * SR)) - antes; b = int(round((CERO + (t + n) * P) * SR)) - antes + f; x = tema[max(0, a):b].copy()
    if v: x[:f] *= np.sin(np.linspace(0, np.pi / 2, f))[:, None]
    if v + n < PULSOS: x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None]
    i = int(round(v * P * SR)) - antes; x = x[max(0, -i):]; i = max(0, i); music[i:i + len(x)] += x
music = music[:N]
fx = sf.read(T / "audio_fx/efectos.wav")[0]; fx = resample(fx, int(round(len(fx) * P / .375)), axis=0); fx = np.vstack([fx, np.zeros((N, 2))])[:N]; fx = filt(fx, "highpass", 110)

v = np.zeros(N + 2 * SR); act = np.zeros(N + 2 * SR)
for a, b, pul, vel in FRASES:
    x = voz[int(a * SR):int(b * SR)].copy(); h = int(.008 * SR); x[:h] *= np.linspace(0, 1, h); x[-h * 3:] *= np.linspace(1, 0, h * 3)
    if abs(vel - 1) > .005: x = time_stretch(x.astype("f4")[None], SR, stretch_factor=vel, high_quality=True, preserve_formants=True)[0].astype("f8")
    x *= .1 / np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean())     # todas las frases igual de fuertes
    i = int(pul * P * SR); v[i:i + len(x)] += x; act[i:i + len(x)] = 1; print(f"  frase {pul * P:6.2f}–{pul * P + len(x) / SR:5.2f} s")
v, act = v[:N], act[:N]
cad = Pedalboard([HighpassFilter(95), Compressor(-22, 3.2, 4, 90), PeakFilter(260, -2.5, .9), PeakFilter(3400, 3.5, .8), HighShelfFilter(9000, 2.5), Compressor(-14, 2.2, 2, 60)])
v = cad(v.astype("f4")[None], SR)[0].astype("f8"); s = filt(v, "bandpass", [5500, 11000]); es = uniform_filter1d(np.abs(s), int(.006 * SR)); v = v - s * np.clip((es - np.percentile(es[act > 0], 90)) / (es + 1e-9), 0, .6)   # sibilantes
sala = Pedalboard([HighpassFilter(350), Reverb(room_size=.28, damping=.6, wet_level=1, dry_level=0, width=1)])(np.stack([v, v]).astype("f4"), SR).T
V = np.stack([v, v], 1) + .075 * sala
V *= 10 ** ((-14.5 - lufs(V)) / 20)

# la música se aparta al hablar: mucho en los medios (donde vive la voz), casi nada en el bombo
music *= 10 ** ((-12.2 - lufs(music)) / 20); fx *= 10 ** ((-23.5 - lufs(fx)) / 20)
e = maximum_filter1d(act, int(.22 * SR)); g = np.empty_like(e); c = 0.; at, sl = 1 - np.exp(-1 / (.035 * SR)), 1 - np.exp(-1 / (.16 * SR))
for i in range(N): c += (e[i] - c) * (at if e[i] > c else sl); g[i] = c
gr = filt(music, "lowpass", 160, 2, True); ag = filt(music, "highpass", 6000, 2, True); me = music - gr - ag
db = lambda d: 10 ** (-d * g / 20)[:, None]
M = gr * db(2.5) + me * db(7.5) + ag * db(4.5); X = fx * db(4)
fin = np.ones(N); k = int(.12 * SR); fin[-k:] = np.cos(np.linspace(0, np.pi / 2, k)) ** 2; fin[:240] = np.linspace(0, 1, 240)
mez = (M + X + V) * fin[:, None]
mez *= 10 ** ((-11.3 - lufs(mez)) / 20); mez = limita(mez, .80)
sf.write(T / "audio/con_voz.wav", mez, SR, "PCM_24"); sf.write(T / "audio/musica_tema.wav", limita((music + fx) * fin[:, None], .8), SR, "PCM_24"); sf.write(T / "audio/voz.wav", V * .8 / max(.8, pico(V)), SR, "PCM_24")
h = act > 0; r = lambda x: 20 * np.log10(np.sqrt((filt(x, "bandpass", [300, 5000])[h] ** 2).mean()))
print(f"{N / SR:.3f} s · {lufs(mez):.1f} LUFS · pico {20 * np.log10(pico(mez)):.2f} dBFS · voz sobre música (300–5000 Hz): {r(V) - r(M + X):+.1f} dB")
