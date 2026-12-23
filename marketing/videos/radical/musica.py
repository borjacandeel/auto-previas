"""Pista del vídeo n08: hard techno a 160 BPM hecho por código (sin samples ni derechos de terceros) + efectos.

Uso:  python musica.py <carpeta>   →  mezcla.wav, musica.wav, efectos.wav (stems para meter luego la voz) y golpes.json
A 120 fps un tiempo son exactamente 45 fotogramas (0,375 s) y un compás 180.
"""
import json, sys
from pathlib import Path
import numpy as np
import numba as nb
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from pedalboard import Pedalboard, Reverb, Limiter, Compressor, HighpassFilter, HighShelfFilter, LowShelfFilter

SR = 48000
B = 0.375                      # negra
DUR = 42.0
N = int(DUR * SR)
rng = np.random.default_rng(160)
OUT = Path(sys.argv[1])


def T(d): return np.arange(int(d * SR)) / SR
def filt(x, kind, f, o=2): return sosfilt(butter(o, f, kind, fs=SR, output="sos"), x, axis=0)
def st(x, pan=0.0):
    a = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.414
def lay(bus, x, t, g=1.0):
    i = int(round(t * SR))
    if i >= N: return
    if i < 0: x = x[-i:]; i = 0
    if x.ndim == 1: x = np.stack([x, x], 1)
    x = x[:N - i]; bus[i:i + len(x)] += x * g
def hz(m): return 440 * 2 ** ((m - 69) / 12)


@nb.njit(cache=True)
def ladder(x, fc, res, sr):
    """Filtro de 4 polos con resonancia y saturación (acid)."""
    y = np.zeros_like(x); s = np.zeros(4)
    for n in range(len(x)):
        g = 1 - np.exp(-2 * np.pi * min(fc[n], sr * .22) / sr)
        u = np.tanh(x[n] - res * s[3])
        for k in range(4):
            s[k] += g * (u - s[k]); u = s[k]
        y[n] = s[3]
    return y


@nb.njit(cache=True)
def saw(ph0, f, sr, n):
    """Diente de sierra con PolyBLEP; f puede variar por muestra."""
    y = np.zeros(n); p = ph0
    for i in range(n):
        d = f[i] / sr; v = 2 * p - 1
        if p < d: q = p / d; v -= q + q - q * q - 1
        elif p > 1 - d: q = (p - 1) / d; v -= q * q + q + q + 1
        y[i] = v; p += d
        if p >= 1: p -= 1
    return y


# ── instrumentos ───────────────────────────────────────────────────────────────────────────────
def kick(fuerte=1.0):
    t = T(.36)
    f = 47 + 215 * np.exp(-t * 42) + 60 * np.exp(-t * 9)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = np.tanh(x * (1 + 5.2 * np.exp(-t * 7)) * 1.5 * fuerte)
    env = np.minimum(1, t / .0008) * np.where(t < .20, 1, np.exp(-(t - .20) * 26))
    cl = filt(rng.standard_normal(len(t)), "highpass", 2600) * np.exp(-t * 420) * .5
    mid = filt(np.tanh(6 * x), "bandpass", [180, 1900]) * np.exp(-t * 17) * .42
    return (x * .92 + cl + mid) * env


KICK = kick()
def hat(ab=False):
    t = T(.16 if ab else .05)
    n = filt(rng.standard_normal(len(t)), "highpass", 7600, 4)
    m = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (5300, 6120, 7950, 8830)) * .10
    return (n * .5 + filt(m, "highpass", 7000)) * np.exp(-t * (22 if ab else 95))
def clap():
    t = T(.24); n = filt(rng.standard_normal(len(t)), "bandpass", [900, 5200])
    e = sum(np.where(t >= d, np.exp(-(t - d) * 190), 0) for d in (0, .010, .021)) * .6 + np.where(t > .03, np.exp(-(t - .03) * 21), 0)
    return n * e * .9
def stab(notas, d=.34, corte=2600, det=.11):
    t = T(d); L = np.zeros(len(t)); R = np.zeros(len(t))
    for m in notas:
        for k in range(5):
            f = np.full(len(t), hz(m + (k - 2) * det)); s = saw(rng.random(), f, SR, len(t))
            a = (k - 2) / 2; L += s * (1 - .7 * max(0, a)); R += s * (1 + .7 * min(0, a))
    fc = 220 + corte * np.exp(-t * 11)
    k = 1 / (len(notas) * 2.2)
    e = np.minimum(1, t / .002) * np.exp(-t * 7)
    return np.stack([np.tanh(ladder(c * k, fc, 1.1, SR) * 2.6) * e for c in (L, R)], 1)


def acid(t0, t1, patron, base, corte, dist=3.0):
    n = int((t1 - t0) * SR); f = np.zeros(n); fc = np.zeros(n); amp = np.zeros(n)
    paso = B / 4; cur = hz(base)
    for i in range(int(round((t1 - t0) / paso))):
        nota, ac, slide = patron[i % len(patron)]
        a, b = int(i * paso * SR), min(n, int((i + 1) * paso * SR)); tt = np.arange(b - a) / SR
        if nota is None: f[a:b] = cur; fc[a:b] = 200; continue
        tgt = hz(base + nota)
        f[a:b] = tgt + (cur - tgt) * np.exp(-tt * (55 if slide else 5000)); cur = tgt
        c = corte(t0 + i * paso)
        fc[a:b] = 130 + c * (1.35 if ac else .8) * np.exp(-tt * (13 if ac else 21))
        amp[a:b] = (1.0 if ac else .72) * np.minimum(1, tt / .002) * np.minimum(1, (b - a - np.arange(b - a)) / 180)
    y = ladder(saw(0., f, SR, n) * .8, fc, 3.55, SR)
    return np.tanh(filt(y * amp, "highpass", 90) * dist)


def ruido_barrido(d, f0, f1, q=.35, curva=2.0, sube=True):
    """Ruido filtrado que barre de f0 a f1 (whoosh, risers)."""
    n = int(d * SR); x = rng.standard_normal((n, 2)); u = np.linspace(0, 1, n)
    f = f0 * (f1 / f0) ** (u ** curva)
    y = np.zeros((n, 2)); bl = 1024
    w = np.hanning(2 * bl)
    pad = np.vstack([x, np.zeros((2 * bl, 2))]); acc = np.zeros((n + 4 * bl, 2))
    fr = np.fft.rfftfreq(2 * bl, 1 / SR)
    for i in range(0, n, bl):
        c = f[min(n - 1, i)]
        h = np.exp(-(np.log((fr + 1) / c) / q) ** 2)
        acc[i:i + 2 * bl] += np.fft.irfft(np.fft.rfft(pad[i:i + 2 * bl] * w[:, None], axis=0) * h[:, None], axis=0)
    y = acc[:n]; y /= np.abs(y).max() + 1e-9
    return y


def whoosh(d=.6, f0=250, f1=5200, pico=.6, pan=(-.8, .8)):
    y = ruido_barrido(d, f0, f1, .55, 1.2); u = np.linspace(0, 1, len(y))
    e = np.where(u < pico, (u / pico) ** 2.4, ((1 - u) / (1 - pico)) ** 1.6)
    p = np.linspace(pan[0], pan[1], len(y)); y = y * e[:, None]
    return y * np.stack([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)], 1) * 1.3
def riser(d, f0=300, f1=9000):
    y = ruido_barrido(d, f0, f1, .5, 1.0); u = np.linspace(0, 1, len(y))
    t = T(d)[:len(y)]; f = 90 * 2 ** (u * 3.2)
    s = saw(0., f, SR, len(y)) * .25 + saw(.3, f * 1.008, SR, len(y)) * .25
    trem = .55 + .45 * np.sign(np.sin(2 * np.pi * np.cumsum(1 / (B / (2 ** np.floor(1 + u * 2.99)))) / SR))
    s = filt(s, "highpass", 200) * trem
    return (y * .8 + s[:, None] * .5) * (u ** 1.7)[:, None]
def impacto(grande=1.0):
    t = T(1.9)
    sub = np.sin(2 * np.pi * np.cumsum(34 + 74 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.7)
    n = np.stack([filt(rng.standard_normal(len(t)), "lowpass", 3800) for _ in (0, 1)], 1) * np.exp(-t * 8)[:, None]
    c = np.stack([filt(rng.standard_normal(len(t)), "highpass", 4200) for _ in (0, 1)], 1) * np.exp(-t * 3.6)[:, None] * .22
    return np.tanh((sub[:, None] * 1.25 + n * .8) * 1.6) * .85 * grande + c
def cristal(n=95, d=1.5):
    y = np.zeros((int(d * SR), 2))
    for _ in range(n):
        t0 = rng.exponential(.12); f = rng.uniform(2200, 11500); dd = rng.uniform(.03, .22)
        t = T(dd); x = (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 1.51 * t) + .3 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * rng.uniform(18, 60))
        i = int(t0 * SR); x = st(x, rng.uniform(-1, 1))
        if i + len(x) < len(y): y[i:i + len(x)] += x * rng.uniform(.03, .13)
    t = T(d); y += np.stack([filt(rng.standard_normal(len(t)), "highpass", 3000) for _ in (0, 1)], 1) * np.exp(-t * 15)[:, None] * .5
    return y
def clic():
    t = T(.07)
    return (np.sin(2 * np.pi * 1850 * t) * np.exp(-t * 150) + filt(rng.standard_normal(len(t)), "highpass", 3000) * np.exp(-t * 700) * .9
            + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 60) * .9) * .8
def tic(f): t = T(.03); return np.sin(2 * np.pi * f * t) * np.exp(-t * 190) * .5
def campana(notas, d=1.6):
    y = np.zeros((int(d * SR), 2))
    for i, m in enumerate(notas):
        t = T(d - i * .07); f = hz(m)
        x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, a, k in ((1, 1, 3.2), (2.0, .5, 5), (3.01, .28, 8), (5.4, .14, 14)))
        j = int(i * .07 * SR); y[j:j + len(x)] += st(x, (-1) ** i * .35)
    return y * .22
def pad(notas, d, fc0, fc1):
    n = int(d * SR); u = np.linspace(0, 1, n); o = []
    for ch in (0, 1):
        x = sum(saw(rng.random(), np.full(n, hz(m + dt)), SR, n) for m in notas for dt in (-.09, .02 + ch * .03, .1))
        o.append(ladder(x / (3 * len(notas)), fc0 * (fc1 / fc0) ** u, .9, SR))
    return np.stack(o, 1) * (np.minimum(1, u * 12) * np.minimum(1, (1 - u) * 30))[:, None]


# ── arreglo (compases de 1,5 s; ver GUION en escenas.py) ───────────────────────────────────────
drums, bass, synth, fx = (np.zeros((N, 2)) for _ in range(4))
golpes = []
def kicks(t0, t1, paso=B, g=1.0, salta=()):
    n = int(round((t1 - t0) / paso))
    for i in range(n):
        t = t0 + i * paso
        if any(abs(t - s) < .01 for s in salta): continue
        lay(drums, KICK, t, g); golpes.append(round(t, 5))
def ritmo(t0, t1, claps=True, hats=True, ride=False):
    n = int(round((t1 - t0) / (B / 4)))
    for i in range(n):
        t = t0 + i * B / 4
        if hats and i % 4 == 2: lay(drums, st(hat(True), .12), t, .42)
        if hats: lay(drums, st(hat(), -.25 + .5 * (i % 2)), t, (.17, .10, .14, .12)[i % 4])
        if ride and i % 2 == 0: lay(drums, st(hat(True), -.3), t, .16)
        if claps and i % 8 == 4: lay(drums, clap(), t, .40)

# Fa menor: F Ab C Eb
PAT = [(0, 1, 0), (0, 0, 0), (12, 0, 1), (0, 0, 0), (3, 1, 0), (0, 0, 1), (None, 0, 0), (12, 1, 0),
       (0, 0, 0), (7, 1, 1), (0, 0, 0), (10, 0, 0), (0, 1, 0), (12, 0, 1), (15, 1, 1), (7, 0, 0)]
PAT2 = [(0, 1, 0), (12, 0, 0), (0, 0, 0), (12, 1, 1), (15, 0, 0), (12, 0, 0), (0, 1, 0), (10, 0, 1),
        (12, 1, 0), (0, 0, 0), (7, 0, 1), (8, 1, 0), (7, 0, 0), (0, 0, 0), (3, 1, 1), (12, 1, 0)]
Fm, Db, Ab, Eb = [53, 60, 63, 68], [49, 56, 61, 65], [51, 56, 60, 63], [51, 58, 63, 67]


def rumble(t0, t1, g=.5):
    """Bajo entre bombos: corcheas y semicorcheas en fa, saturado."""
    n = int(round((t1 - t0) / (B / 4)))
    for i in range(n):
        if i % 4 == 0: continue
        t = T(B / 4 * .96); m = 29 + (0, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, -2, 0)[i % 16]
        x = np.sin(2 * np.pi * hz(m) * t) + .5 * saw(0., np.full(len(t), hz(m)), SR, len(t))
        x = np.tanh(filt(x, "lowpass", 420) * 2.4) * np.minimum(1, t / .003) * np.minimum(1, (t[-1] - t) / .008)
        lay(bass, x, t0 + i * B / 4, g * (.75, .9, 1.0)[(i % 4) - 1])
def stabs(t0, t1, acordes, golpes_, g=.5, corte=2600):
    k = 0; t = t0
    while t < t1 - 1e-6:
        for p in golpes_: lay(synth, stab(acordes[k % len(acordes)], corte=corte), t + p * B / 4, g)
        t += 4 * B; k += 1

# 1 · ignición (0–3)
lay(fx, impacto(.55), 0.0, .7); lay(fx, riser(.75, 200, 7000), 0.0, .55)
lay(fx, impacto(1.0), .75, .95); lay(fx, whoosh(.9, 5000, 400, .15), .75, .5)
for k_, t_ in enumerate((1.125, 1.5, 1.875, 2.25)): lay(drums, KICK, t_, .55 + .1 * k_); golpes.append(t_)
lay(synth, pad([41, 53, 60, 63], 1.9, 180, 2600), .75, .55); lay(fx, riser(1.35, 500, 11000), 1.16, .5)
lay(fx, cristal(), 2.50, 1.15); lay(fx, impacto(.8), 2.51, .8)
# 2 · ensamblaje (3–6)
lay(fx, impacto(1.1), 3.0, .9); kicks(3, 6, salta=(5.625,)); ritmo(3, 6, claps=False); rumble(3, 6, .42)
stabs(3, 6, [Fm, Db], (0, 3, 6, 11), .42)
for i, t_ in enumerate((3.75, 4.125, 4.5, 4.875)): lay(fx, whoosh(.34, 500, 6500, .8, (-.8 + .5 * i, .2)), t_ - .27, .28)
lay(fx, impacto(.9), 5.25, .85); lay(fx, whoosh(.55, 300, 7000, .85), 5.45, .5)
# 3 · arrastra (6–10,5)
kicks(6, 10.5, salta=(8.625,)); ritmo(6, 10.5); rumble(6, 10.5, .44)
lay(synth, st(acid(6, 10.5, PAT, 41, lambda t: 500 + 420 * (t - 6)), -.1), 6, .27)
lay(fx, whoosh(1.0, 200, 3800, .8, (.9, -.2)), 8.05, .5); lay(fx, impacto(.75), 9.0, .8); lay(fx, clic(), 9.0, .9)
lay(fx, campana([72, 79]), 9.0, .8)
# 4 · lo escucha entero (10,5–13,5): respira y sube
lay(fx, impacto(.6), 10.5, .6); kicks(10.5, 12.0, B * 2, .8)
lay(synth, pad([41, 53, 56, 60, 63], 3.0, 260, 5200), 10.5, .62)
for i in range(32):
    t_ = 10.5 + i * B / 4; m = [65, 68, 72, 75, 77, 75, 72, 68][i % 8]
    x = saw(0., np.full(int(.11 * SR), hz(m)), SR, int(.11 * SR)); e = np.exp(-T(.11) * 26)
    lay(synth, st(ladder(x, 500 + 5200 * (i / 32) ** 2 * e, 1.6, SR) * e, .5 * (-1) ** i), t_, .30)
for i in range(100):                                     # un tic por cada tanto por ciento (acelera)
    lay(fx, st(tic(1300 + 14 * i), .4 * (-1) ** i), 10.5 + 2.4 * (i / 100) ** .92, .10 + .001 * i)
for i in range(16): lay(drums, clap(), 12.0 + i * B / 4 if i < 8 else 12.75 + (i - 8) * B / 4, .12 + .022 * i)
lay(fx, riser(1.5, 300, 10000), 12.0, .72); lay(fx, campana([77, 84, 89]), 12.93, .7)
# 5 · túnel (13,5–15)
kicks(13.5, 14.625, g=1.0); lay(fx, impacto(1.0), 13.5, .9); rumble(13.5, 14.625, .5)
lay(synth, st(acid(13.5, 15.0, PAT2, 41, lambda t: 900 + 2600 * (t - 13.5), 4.2)), 13.5, .30)
for t_ in (13.875, 14.25, 14.625): lay(fx, whoosh(.42, 300, 6500, .7), t_ - .22, .45); lay(synth, stab(Fm, .3, 4200), t_, .42)
lay(fx, riser(1.1, 800, 13000), 13.9, .8)
# 6 · la onda en 3D (15–21)
lay(fx, impacto(1.0), 15.0, .95); kicks(15, 21, salta=(17.625, 20.625)); ritmo(15, 21, claps=False, ride=False); rumble(15, 21, .40)
lay(synth, pad([53, 60, 63, 67], 3.0, 700, 1500), 15.0, .34); lay(synth, pad([49, 56, 61, 65], 1.5, 700, 1700), 18.0, .34); lay(synth, pad([51, 58, 63, 67], 1.5, 900, 3200), 19.5, .36)
lay(fx, whoosh(2.9, 180, 1700, .5, (-.9, .9)), 15.05, .30)
for i, t_ in enumerate((18.0, 18.375, 18.75)): lay(fx, impacto(.5), t_, .55); lay(synth, stab([53 + 12, 60 + 12, 63 + 12 + 2 * i], .4, 5200), t_, .40); lay(fx, whoosh(.3, 400, 7000, .85), t_ - .25, .35)
lay(fx, whoosh(.8, 250, 5200, .9, (-.9, .9)), 19.47, .6); lay(fx, impacto(.8), 20.25, .85); lay(fx, campana([72, 77, 84]), 20.25, .6)
# 7 · cuánto dura (21–25,5)
kicks(21, 25.5, salta=(25.125,)); ritmo(21, 25.5, ride=True); rumble(21, 25.5, .46); stabs(21, 25.5, [Fm, Db, Eb], (0, 3, 6, 11, 14), .42, 3000)
lay(synth, st(acid(21, 25.5, PAT, 41, lambda t: 1300 + 260 * (t - 21)), .1), 21, .21)
for i, t_ in enumerate((21.75, 22.5, 23.25, 24.0)): lay(fx, clic(), t_, 1.0); lay(fx, impacto(.35), t_, .5); lay(fx, campana([72 + (0, 3, 7, 12)[i]], .7), t_, .8)
# 8 · un clic y lista (25,5–30)
kicks(25.5, 26.25); ritmo(25.5, 26.25); lay(fx, clic(), 26.25, 1.25); lay(fx, impacto(.6), 26.25, .75)
lay(fx, riser(.75, 300, 12000), 26.25, .95); lay(synth, pad([53, 60, 63, 68], .75, 300, 6000), 26.25, .5)
lay(fx, impacto(1.25), 27.0, 1.0); lay(fx, campana([77, 81 - 1, 84, 89], 2.2), 27.0, .95); lay(fx, cristal(60, 1.0), 27.0, .45)
kicks(27, 30, salta=(29.625,)); ritmo(27, 30, ride=True); rumble(27, 30, .46); stabs(27, 30, [Ab, Eb], (0, 3, 6, 8, 11, 14), .46, 3600)
lay(fx, riser(.75, 600, 12000), 29.25, .7)
# 9 · 7 días gratis (30–33)
for t_, g_ in ((30.0, 1.2), (30.75, 1.25), (31.5, 1.0)): lay(fx, impacto(g_), t_, 1.0)
lay(fx, cristal(70, 1.2), 30.75, .7)
kicks(30, 33); ritmo(30, 33, ride=True); rumble(30, 33, .5); stabs(30, 33, [Fm, Db], (0, 2, 4, 6, 8, 10, 12, 14), .44, 4200)
lay(synth, st(acid(30, 33, PAT2, 41, lambda t: 2400, 4.0)), 30, .22); lay(fx, whoosh(.6, 300, 7000, .9), 32.5, .6)
# 10 · Basic / Plus (33–37,5)
lay(fx, impacto(.8), 33.0, .8); kicks(33, 37.5, salta=(37.125,)); ritmo(33, 37.5, ride=True); rumble(33, 37.5, .46)
LEAD = [(65, 0), (68, 3), (72, 6), (70, 10), (68, 12), (63, 16), (68, 19), (72, 22), (75, 26), (72, 28), (65, 32), (68, 35), (77, 38), (75, 42), (72, 44)]
for m, s in LEAD: lay(synth, stab([m, m + 12], .42, 3800, .13), 33 + s * B / 4, .44)
stabs(33, 37.5, [Fm, Db, Eb], (0, 6, 11), .26)
lay(fx, whoosh(.45, 400, 6000, .8, (-.9, 0)), 33.05, .5); lay(fx, whoosh(.45, 400, 6000, .8, (.9, 0)), 34.55, .5)
for t_ in (33.75, 34.125, 34.5, 35.25, 35.625, 36.0): lay(fx, clic(), t_, .45)
lay(fx, riser(.9, 400, 12000), 36.6, .85)
# 11 · cierre (37,5–42)
lay(fx, impacto(1.3), 37.5, 1.0); lay(fx, cristal(50, 1.0), 37.5, .4); kicks(37.5, 40.5); ritmo(37.5, 40.5, ride=True); rumble(37.5, 40.5, .46)
stabs(37.5, 40.5, [Fm, Db], (0, 3, 6, 8, 11, 14), .44, 3600); lay(synth, st(acid(37.5, 40.5, PAT, 41, lambda t: 1800)), 37.5, .18)
lay(fx, clic(), 39.0, .9); lay(fx, campana([72, 79, 84], 1.6), 39.0, .7)
lay(fx, impacto(1.3), 40.5, 1.0); lay(drums, KICK, 40.5, 1.0); golpes.append(40.5); lay(synth, stab(Fm, 1.4, 5200), 40.5, .55)
lay(synth, pad([41, 53, 60, 63], 1.45, 2400, 160), 40.5, .42)

# ── mezcla: espacio, bombeo con el bombo y máster ──────────────────────────────────────────────
golpes = sorted(set(golpes))
duck = np.ones(N)
for t_ in golpes:
    i = int(t_ * SR); d = T(.30); c = 1 - .82 * np.exp(-d * 9.5) * np.minimum(1, 1 - d / .30) ** .4
    duck[i:i + len(d)] = np.minimum(duck[i:i + len(d)], c[:max(0, N - i)])
def rev(x, size, wet, hp=250):
    b = Pedalboard([HighpassFilter(hp), Reverb(room_size=size, damping=.45, wet_level=1, dry_level=0, width=1)])
    return x + b(x.astype("f4").T, SR).T * wet
bass = filt(bass, "highpass", 32); drums_ = rev(drums, .35, .05, 900)
synth_ = filt(rev(synth, .72, .26), "highpass", 120)
musica = drums_ * .80 + bass * duck[:, None] * .66 + synth_ * (.25 + .75 * duck)[:, None] * 1.18
efectos = rev(fx, .80, .20, 180) * (.62 + .38 * duck)[:, None] * .62
fin = np.ones(N); k_ = int(.35 * SR); fin[-k_:] = np.cos(np.linspace(0, np.pi / 2, k_)) ** 2; fin[:96] *= np.linspace(0, 1, 96)
def pico(x):                                               # pico verdadero (×4)
    from scipy.signal import resample_poly
    return float(np.abs(resample_poly(x, 4, 1, axis=0)).max())
def limita(x, techo):
    """Limitador con sobremuestreo ×4 y anticipación de 2 ms: sin picos entre muestras y sin aplastar el bombo."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly
    p = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[:len(x) * 4].reshape(-1, 4).max(1)
    g_ = np.minimum(1, techo / np.maximum(p, 1e-9)); w_ = int(.002 * SR) | 1
    g_ = -maximum_filter1d(-g_, w_ * 2 + 1); o = np.empty_like(g_); cur = 1.0; r = 1 - np.exp(-1 / (.09 * SR))
    for i in range(len(g_)):
        cur = min(g_[i], cur + (1 - cur) * r); o[i] = cur
    return x * uniform_filter1d(o, w_)[:, None]
mez = (musica + efectos) * fin[:, None]
cad = Pedalboard([LowShelfFilter(80, -1.5), HighShelfFilter(6500, 2.0), Compressor(-10, 1.7, 18, 140)])
mez = cad(mez.astype("f4").T, SR).T.astype("f8")
mez *= .78 / np.percentile(np.abs(mez), 99.8)
mez = np.where(np.abs(mez) < .6, mez, np.sign(mez) * (.6 + .4 * np.tanh((np.abs(mez) - .6) / .4)))
mez = limita(mez, .80)                                      # ≈ −1,9 dBTP: el AAC no pasa de −1 dBTP
g2 = .80 / pico(musica + efectos)
sf.write(OUT / "mezcla.wav", mez, SR, "PCM_24")
sf.write(OUT / "musica.wav", musica * fin[:, None] * g2, SR, "PCM_24"); sf.write(OUT / "efectos.wav", efectos * fin[:, None] * g2, SR, "PCM_24")
(OUT / "golpes.json").write_text(json.dumps(golpes))
rms = 20 * np.log10(np.sqrt((mez ** 2).mean())); print(f"{len(golpes)} bombos · {len(mez)/SR:.3f} s · RMS {rms:.1f} dB · pico {20*np.log10(pico(mez)):.2f} dBFS")
for a_, b_ in ((0, 3), (3, 6), (6, 10.5), (10.5, 13.5), (13.5, 15), (15, 21), (21, 25.5), (25.5, 30), (30, 33), (33, 37.5), (37.5, 42)):
    print(f"  {a_:5.1f}–{b_:4.1f} s  {20*np.log10(np.sqrt((mez[int(a_*SR):int(b_*SR)]**2).mean())):6.1f} dB")
