"""Pista del vídeo n08: hard techno a 160 BPM hecho por código + efectos (instrumentos y mezcla en sonidos.py).

Uso:  python musica.py <carpeta>   →  mezcla.wav, musica.wav, efectos.wav (stems para meter luego la voz) y golpes.json
A 120 fps un tiempo son exactamente 45 fotogramas (0,375 s) y un compás 180.
"""
import sys
from sonidos import *

if "sin_tonos" in sys.argv: campana = lambda n, d=1.6: np.zeros((int(d * SR), 2))   # efectos sin notas, para ponerlos sobre un tema ajeno (con_tema.py)

# ── arreglo (compases de 1,5 s; ver GUION en escenas.py) ───────────────────────────────────────
# Fa menor: F Ab C Eb
PAT = [(0, 1, 0), (0, 0, 0), (12, 0, 1), (0, 0, 0), (3, 1, 0), (0, 0, 1), (None, 0, 0), (12, 1, 0),
       (0, 0, 0), (7, 1, 1), (0, 0, 0), (10, 0, 0), (0, 1, 0), (12, 0, 1), (15, 1, 1), (7, 0, 0)]
PAT2 = [(0, 1, 0), (12, 0, 0), (0, 0, 0), (12, 1, 1), (15, 0, 0), (12, 0, 0), (0, 1, 0), (10, 0, 1),
        (12, 1, 0), (0, 0, 0), (7, 0, 1), (8, 1, 0), (7, 0, 0), (0, 0, 0), (3, 1, 1), (12, 1, 0)]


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

mezcla(sys.argv[1])
