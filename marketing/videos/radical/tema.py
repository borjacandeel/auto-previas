"""«Midnight Groove»: el tema de ejemplo de las capturas (4:45, 128 BPM), hecho por código. Tiene drops largos de verdad:
con un tema de tonos planos la app encuentra drops de 5 s y la plantilla de 2 min no puede llegar a 2:00."""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR, B = 44100, 60 / 128
rng = np.random.default_rng(11)
def F(x, k, f, o=2): return sosfilt(butter(o, f, k, fs=SR, output="sos"), x)
def T(d): return np.arange(int(d * SR)) / SR
def hz(m): return 440 * 2 ** ((m - 69) / 12)

# (compases, bombo, bajo, platos, palmas, acordes, melodía, subida)
PLAN = [(16, .85, 0, .25, 0, 0, 0, 0), (16, .9, .35, .5, .3, .2, 0, 0), (8, 0, 0, .3, 0, .5, .2, 1), (32, 1, 1, 1, 1, .9, .3, 0),
        (12, 0, 0, 0, 0, .8, .5, 0), (8, 0, 0, .3, 0, .9, .6, 1), (32, 1, 1, 1, 1, 1, 1, 0), (16, .9, .4, .5, .3, .15, 0, 0), (12, .8, 0, .25, 0, 0, 0, 0)]


def crear(ruta):
    n = int(sum(p[0] for p in PLAN) * 4 * B * SR); y = np.zeros((n + SR, 2))
    t = T(.34); k = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(48 + 190 * np.exp(-t * 38)) / SR)) * np.where(t < .16, 1, np.exp(-(t - .16) * 24))
    t = T(.05); ch = F(rng.standard_normal(len(t)), "highpass", 8000) * np.exp(-t * 90); t = T(.16); oh = F(rng.standard_normal(len(t)), "highpass", 7000) * np.exp(-t * 24)
    t = T(.22); cl = F(rng.standard_normal(len(t)), "bandpass", [900, 5000]) * np.exp(-t * 22)
    def pon(x, s, g, p=0.):
        i = int(s * SR); x = x[:max(0, len(y) - i)]; y[i:i + len(x), 0] += x * g * (1 - max(0, p)); y[i:i + len(x), 1] += x * g * (1 + min(0, p))
    AC = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]; MEL = [76, 72, 69, 72, 76, 79, 76, 74]; s = 0.
    for nb, kg, bg, hg, cg, ag, mg, sub in PLAN:
        for b in range(nb):
            a = AC[(b // 2) % 4]; u = (b + .5) / nb
            for q in range(16):
                ts = s + q * B / 4
                if kg and q % 4 == 0 and not (b == nb - 1 and q == 12 and nb > 12): pon(k, ts, .82 * kg)
                if bg and q % 4: t = T(B / 4 * .95); f = hz(a[0] - 24); x = np.tanh(2 * np.sin(2 * np.pi * f * t) + .8 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t * 300) * np.exp(-t * 5); pon(x, ts, .34 * bg * (.8, 1, .9)[q % 4 - 1])
                if hg: pon(oh if q % 4 == 2 else ch, ts, hg * (.20 if q % 4 == 2 else .13) * rng.uniform(.8, 1.1), .3 * (-1) ** q)
                if cg and q % 8 == 4: pon(cl, ts, .30 * cg)
                if ag and q in (0, 3, 6, 10, 13):
                    t = T(.30); x = sum(2 * ((hz(m + 12 + d) * t + rng.random()) % 1) - 1 for m in a for d in (-.08, .08)); pon(F(x, "lowpass", 700 + 3200 * (u if sub else .6)) * np.exp(-t * 9) * np.minimum(1, t * 400), ts, .055 * ag, .2 * (-1) ** q)
                if mg and q % 2 == 0: t = T(.4); m = MEL[(q // 2 + b) % 8]; pon((np.sin(2 * np.pi * hz(m) * t) + .4 * np.sin(4 * np.pi * hz(m) * t)) * np.exp(-t * 8), ts, .11 * mg, .4 * (-1) ** (q // 2))
                if sub and (q % (4 if u < .5 else 2 if u < .8 else 1) == 0): pon(cl, ts, .10 + .22 * u)
            if sub: t = T(4 * B); pon(F(rng.standard_normal(len(t)), "bandpass", [400 + 3000 * u, 900 + 8000 * u]), s, .05 + .16 * u)
            s += 4 * B
    y = np.tanh(y[:n] * 1.05); y *= .92 / np.abs(y).max(); sf.write(str(ruta), y, SR, subtype="PCM_16")


if __name__ == "__main__":
    import sys; crear(sys.argv[1])
