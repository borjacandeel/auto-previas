"""Vídeo n08 «Pruébala gratis 7 días» (AutoPrevias Demo) con la skill radical-video. 1440×2560 · 120 fps · 42 s · sin voz.

GUION (160 BPM: 45 fotogramas por tiempo, 180 por compás)
  0     ignición del emblema + gancho            15    vuelo sobre la onda, los 3 mejores momentos
  3     la app se monta por módulos en 3D        21    cuánto dura: 15 s · 30 s · 1 min · 2 min
  6     arrastra tu tema                         25,5  un clic… y lista
  9     lo escucha entero (% real)               30    7 DÍAS GRATIS
  13,5  túnel: intro, subida, drop               33    Basic y Plus      37,5  cierre

Uso:  python escenas.py <trabajo> foto <t> <salida.png> [ancho]
      python escenas.py <trabajo> clip <t0> <t1> <salida.mp4> [ancho] [fps]
<trabajo> contiene cap/ (capturas.py), audio/golpes.json (musica.py), planos/ (ignicion, tunel, cierre), fonts/ y marca.png.
"""
import json, math, subprocess, sys
from bisect import bisect_right
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from motor import *

S = Path(sys.argv[1]); CAP, FU = S / "cap", S / "fonts"
F9, F8, F6, FN = FU / "T900.ttf", FU / "T800.ttf", FU / "T600.ttf", FU / "T900n.ttf"
INT, INM, INB = FU / "Inter-SemiBold.otf", FU / "Inter-Medium.otf", FU / "Inter-Bold.otf"
B = .375
GOLPES = json.loads((S / "audio/golpes.json").read_text())
AZUL, MORADO = (.16, .42, 1.), (.62, .18, 1.)


def pulso(t, k=12.):
    i = bisect_right(GOLPES, t + 1e-6) - 1
    return math.exp(-k * (t - GOLPES[i])) if i >= 0 else 0.
def signo(t): return 1 if bisect_right(GOLPES, t + 1e-6) % 2 else -1


class Pelicula:
    def __init__(self, W, H):
        self.m = Motor(W, H, 4); self.r = {}; self.vid = {}
        self.cursor = self._cursor(); self.ficha = self._ficha(); self.f_basic = self._ficha_ed("BASIC", "Edita tu previa a mano", (70, 130, 255)); self.f_plus = self._ficha_ed("PLUS", "La edición completa", (178, 78, 255))
        self.marca = cv2.cvtColor(cv2.imread(str(S / "marca.png"), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
        self.datos_onda()

    # ── recursos dibujados ─────────────────────────────────────────────────────────────────────
    def rot(self, tx, px=200, f=F9, tr=0.):
        k = (tx, px, str(f), tr)
        if k not in self.r: self.r[k] = Rotulo(self.m, f, tx, px, tr)
        return self.r[k]

    def _cursor(self):
        s = 8; im = Image.new("RGBA", (48 * s, 60 * s)); P = [(6, 4), (6, 44), (15.5, 35.5), (22, 51), (29.5, 47.8), (23, 32.8), (36, 32)]
        P = [(x * s, y * s) for x, y in P]; so = Image.new("L", im.size); ImageDraw.Draw(so).polygon([(x + 2 * s, y + 3 * s) for x, y in P], fill=190)
        im.putalpha(so.filter(ImageFilter.GaussianBlur(2.4 * s))); im = Image.merge("RGBA", (*[Image.new("L", im.size)] * 3, im.getchannel("A")))
        d = ImageDraw.Draw(im); d.line(P + P[:2], fill=(18, 6, 9, 255), width=int(4.2 * s), joint="curve"); d.polygon(P, fill=(255, 255, 255, 255))
        return self.m.textura("cursor", np.asarray(im.resize((48 * 4, 60 * 4), Image.LANCZOS)))

    def _ficha(self):
        """La tarjeta del archivo que se arrastra (su onda es la del tema de las capturas)."""
        W, H = 1240, 470; y = np.linspace(0, 1, H)[:, None, None]
        im = Image.fromarray(np.broadcast_to(np.array([52, 14, 24]) * (1 - y) + np.array([20, 8, 13]) * y, (H, W, 3)).astype("u1").copy()); d = ImageDraw.Draw(im)
        d.rounded_rectangle((44, 60, 244, 290), 34, fill=(236, 24, 52)); d.polygon([(178, 60), (244, 60), (244, 126)], fill=(52, 14, 24)); d.polygon([(178, 60), (178, 126), (244, 126)], fill=(255, 120, 135))
        for i, h in enumerate((34, 70, 110, 58, 92, 40)): d.rounded_rectangle((76 + i * 24, 205 - h / 2, 88 + i * 24, 205 + h / 2), 6, fill=(255, 255, 255))
        d.text((284, 66), "Midnight Groove", font=ImageFont.truetype(str(INB), 88), fill=(255, 255, 255)); d.text((286, 182), "Original Mix.wav", font=ImageFont.truetype(str(INM), 60), fill=(222, 178, 188))
        e = self.env(150); 
        for i, v in enumerate(e): x = 44 + i * 7.7; d.rounded_rectangle((x, 372 - 64 * v, x + 4.6, 372 + 64 * v), 2, fill=(255, 62, 88) if i % 9 else (255, 150, 160))
        return self.m.textura("ficha", np.asarray(im))

    def _ficha_ed(self, nom, sub, col):
        W, H = 1500, 960; y = np.linspace(0, 1, H)[:, None, None]; c = np.array(col)
        im = Image.fromarray((np.array([13, 12, 20]) * (1 - y) + np.array([7, 6, 11]) * y + c * .20 * np.exp(-y * 4.2) * np.linspace(1.2, .35, W)[None, :, None]).clip(0, 255).astype("u1")); d = ImageDraw.Draw(im)
        d.text((80, 50), nom, font=ImageFont.truetype(str(F9), 230), fill=(236, 236, 244)); d.text((88, 336), sub, font=ImageFont.truetype(str(INM), 66), fill=(190, 188, 208))
        d.rounded_rectangle((80, 446, W - 80, 452), 3, fill=tuple(int(q * .8) for q in col))
        return self.m.textura("ed" + nom, np.asarray(im))

    def punto_ed(self, tx, col):
        k = f"it:{tx}"
        if k in self.m._tex: return self.m._tex[k]
        im = Image.new("RGBA", (1340, 130), (255, 255, 255, 0)); d = ImageDraw.Draw(im); s = tuple(col)
        d.ellipse((4, 17, 100, 113), fill=(*s, 255)); d.line([(29, 66), (46, 83), (76, 47)], fill=(255, 255, 255, 255), width=13, joint="curve")
        d.text((140, 18), tx, font=ImageFont.truetype(str(INB), 80), fill=(255, 255, 255, 255)); return self.m.textura(k, np.asarray(im))

    def base_an(self):
        """La ventana de análisis sin el lienzo central: el anillo animado se suma encima y no se ve ningún recuadro."""
        if "base_an" in self.m._tex: return self.m._tex["base_an"]
        im = cv2.cvtColor(cv2.imread(str(CAP / "02_analisis_base.png")), cv2.COLOR_BGR2RGB); im[700:2440, 540:2400] = np.median(im[700:2440, 500:530], axis=(0, 1)); return self.m.textura("base_an", im)

    def env(self, n):
        import soundfile as sf
        f = S / "env.npy"
        if not hasattr(self, "_e"):
            self._e = np.load(f).astype("f8").ravel(); self._e /= self._e.max()
        x = np.linspace(0, len(self._e) - 1, n); return np.interp(x, np.arange(len(self._e)), self._e)

    # ── textos ─────────────────────────────────────────────────────────────────────────────────
    def linea_txt(self, t, tx, cy, t0, t1, px=230, rojo=0., f=F9, lado=-1, ancho=1270, cx=720, modo="lat", paso=.018, d=.36, tr=0., som=.62, bri=True, tin=(1, 1, 1), pul=.012, esc=1.):
        """Una línea: entra letra a letra con desenfoque de movimiento, aguanta y sale."""
        if t < t0 or t > t1 + .30: return
        r = self.rot(tx, px, f, tr); e0 = min(1., ancho / r.ancho) * esc * (1 + pul * pulso(t))
        def L(i, n):
            j = i if lado < 0 else n - 1 - i; j = j if modo != "centro" else abs(i - (n - 1) / 2)
            u = cl((t - t0 - j * paso) / d); v = out5(u); ve = 5 * (1 - u) ** 4 if u < 1 else 0.
            if u <= 0: return dict(alfa=0.)
            o = dict(alfa=min(1., u * 5))
            if modo == "lat": o.update(dx=lado * 560 * (1 - v), bx=min(330., 105 * ve))
            elif modo == "sube": o.update(dy=230 * (1 - v), by=min(190., 52 * ve), giro=-1.1 * (1 - v))
            elif modo == "centro": q = expo(u); o.update(esc=1 + 1.5 * (1 - q), alfa=min(1., u * 3.2), bx=90 * (1 - q), by=90 * (1 - q))
            elif modo == "giro": q = back(u, 1.3); o.update(giro=-1.6 * (1 - q), dy=120 * (1 - q))
            if t > t1:
                w = cl((t - t1 - (n - 1 - j) * min(.006, .11 / n)) / .20); o["dx"] = o.get("dx", 0) - lado * 900 * w ** 3; o["bx"] = o.get("bx", 0) + 330 * w * w; o["alfa"] = o["alfa"] * (1 - w ** 2)
            return o
        b = -9999.
        if bri: x = (t - t0 - .42) / .55; b = cx + (x * 2.6 - 1.3) * 720 if 0 < x < 1 else -9999.
        r.pinta(cx, cy, L, e0, rojo, b, som, 1., tin)

    def titulo(self, t, a, b, t0, t1, y=330, px=230, sub=None, t2=None, sep=218, ysub=None):
        self.linea_txt(t, a, y, t0, t1, px, 0., lado=-1); self.linea_txt(t, b, y + sep, t0 + B / 2 if t2 is None else t2, t1, px, 1., lado=1)
        if sub: self.linea_txt(t, sub, ysub or y + sep + 172, t0 + B * 1.5, t1, 64, 0., F6, -1, 1220, modo="sube", paso=.007, d=.40, tr=.05, bri=False, som=.8, tin=(1, 1, 1), pul=0.)

    # ── cámara y plano ─────────────────────────────────────────────────────────────────────────
    def cam(self, t, obj, ancho_v, yaw=0., pit=0., giro=0., fov=.62, fuerza=1.):
        """ancho_v = ancho visible en el punto de interés. Incluye el golpe del bombo (−1,6 %) y una vibración < 0,3 %."""
        p = pulso(t) * fuerza; d = ancho_v / fov * (1 - .016 * p); y, q = math.radians(yaw), math.radians(pit)
        vib = .0025 * ancho_v * p * math.exp(-0) * math.sin(t * 190); o = (obj[0] + vib + .003 * ancho_v * math.sin(t * 1.3), obj[1] + .003 * ancho_v * math.sin(t * 1.7 + 1), obj[2])
        e = (o[0] + d * math.sin(y) * math.cos(q), o[1] + d * math.sin(q), o[2] + d * math.cos(y) * math.cos(q))
        self.m.camara(e, o, giro + .16 * p * signo(t), fov)

    @staticmethod
    def loc(px, py, H, y0=0., w=1.): return ((px / 980 - .5) * w, (.5 - (py - y0) / H) * H / 980 * w)

    def raton(self, M, x, y, e=.052, z=.004, clicks=(), t=0.):
        a = min([abs(t - c) for c in clicks] or [9]); k = 1 - .16 * math.exp(-(a * 14) ** 2); e *= k
        self.m.calca(M, (x + e * .40, y - e * .56, e * .5, e * .625), 0, self.cursor, z=z, suma=False)

    def clic(self, M, t, tc, x, y, r=.12, z=.003, col=(1., .30, .34)):
        d = t - tc
        if not 0 <= d < .55: return
        k = math.exp(-9 * d); R = r * out3(cl(d / .28))
        self.m.calca(M, (x, y, r * 1.5, r * 1.5), 1, col=(*col, 1.9 * k), par=(R / (r * 1.5), .0045 / (r * 1.5) + .006, 0, 0), z=z); self.m.calca(M, (x, y, min(r, .2) * 1.2, min(r, .2) * 1.2), 2, col=(*col, .9 * k * k), z=z)

    def marco(self, M, x, y, w, h, a, r=.02, z=.002, col=(1., .13, .19), g=.0028, sobre=False):
        """Marco de luz alrededor de un control de medidas w×h."""
        if a <= .01: return
        mx = .05; W, H_ = w / 2 + mx, h / 2 + mx; self.m.calca(M, (x, y, W, H_), 3, col=(*col, a), par=(r / H_, g / H_, mx / H_, 0), asp=W / H_, z=z, sobre=sobre)

    # ── 0–3 y 13,5–15 y 37,5–42: planos de la skill con rótulos propios encima ─────────────────
    def fondo_video(self, nombre, i, ms=0):
        m = self.m; v = self.vid.get(nombre)
        if v is None or i < v[1]:
            v = self.vid[nombre] = [cv2.VideoCapture(str(S / f"planos/{nombre}.mp4")), 0, None]
            if i > 0: v[0].set(cv2.CAP_PROP_POS_FRAMES, i); v[1] = i
        while v[1] <= i:
            ok, f = v[0].read()
            if not ok: break
            v[1] += 1; v[2] = f
        tx = m.textura(f"vid:{nombre}", cv2.cvtColor(v[2], cv2.COLOR_BGR2RGB), mip=m.W < 1200); tx.extra = "vol"; return tx

    def plano(self, t, nombre, t0, fps=120):
        m = self.m; m.t = t; m.ruido.use(1); m.camara((0, 0, 1.6), (0, 0, 0)); tx = self.fondo_video(nombre, int(round((t - t0) * fps)))
        c = m.ctx; c.disable(mg.DEPTH_TEST | mg.BLEND); m.f_esc.use(); m._copia(tx); m.f_dof.use(); m._copia(m.t_esc); m.act = (m.t_dof, m.f_dof); c.enable(mg.BLEND); c.blend_func = mg.ONE, mg.ONE_MINUS_SRC_ALPHA

    def e_ignicion(self, t):
        self.plano(t, "ignicion", 0.); f = 0.
        self.linea_txt(t, "¿TU TEMA", 372, .10, 2.44, 250, 0., lado=-1); self.linea_txt(t, "SIN PREVIA?", 600, .75, 2.44, 250, 1., lado=1, modo="centro", paso=.012)
        self.linea_txt(t, "Hazla en 30 segundos. Gratis.", 2010, 1.125, 2.44, 80, 0., INB, -1, 1240, modo="sube", paso=.008, d=.34, bri=False, som=.9, pul=0.)
        return self.m.termina(halo=.10, vin=0., umb=.9)

    def e_tunel(self, t):
        self.plano(t, "tunel", 13.5 if t < 14.988 else 13.5 + 1 / 120)              # el último fotograma del plano pierde el destello: se sostiene el anterior
        PAL = (("INTRO", 13.5, 13.875, 0.), ("SUBIDA", 13.875, 14.25, 0.), ("DROP", 14.25, 14.82, 0.))
        for tx, a, b, ro in PAL:
            if not a <= t < b + .10: continue
            u = (t - a) / (b - a); e = .16 + .84 * expo(cl((t - a) / .16)) + .10 * u + (3.2 * in3(cl((t - b + .10) / .20))); al = cl((t - a) / .04) * (1 - cl((t - b + .02) / .10)); r = self.rot(tx, 330 if tx != "DROP" else 430)
            bl = 150 * (1 - expo(cl((t - a) / .16))) + 260 * cl((t - b + .10) / .2)
            r.pinta(720, 1280, lambda i, n: dict(bx=bl * .55, by=bl), min(1, 1240 / r.ancho) * e, ro, -9999, .95, 1., alfa=al)
        return self.m.termina(halo=.22, vin=.25, umb=.75, ab=.006 * pulso(t))

    def e_cierre(self, t):
        self.plano(t, "cierre", 37.5); fl = math.exp(-(t - 37.5) * 9)
        self.linea_txt(t, "Tu previa en 30 segundos", 1478, 38.55, 60, 78, 0., INB, -1, 1180, modo="sube", paso=.008, bri=False, som=.5, pul=0.)
        p = pulso(t) if t < 41.2 else 0.
        return self.m.termina(halo=.16 + .10 * p, vin=.1, umb=.7, flash=1.1 * fl, zoomb=.05 * math.exp(-(t - 37.5) * 11), cen=(.5, .55))

    # ── 3–6 · la app se monta ──────────────────────────────────────────────────────────────────
    MOD = [((14, 10, 952, 66), 3.75, (.03, .80, .50), (30, -28, 9)), ((14, 84, 952, 104), 4.125, (.20, .50, .30), (-24, 32, -7)),
           ((22, 195, 936, 425), 4.5, (-.20, .02, .58), (16, 38, 7)), ((22, 632, 936, 259), 4.875, (.22, -.44, .40), (-24, -34, -9)), ((22, 900, 936, 100), 5.25, (-.08, -.80, .62), (42, 18, 6))]

    def e_montaje(self, t):
        m, q = self.m, pulso(t); H = 1062; h = H / 980
        an = camino(t, [(3.0, (1.75,)), (3.75, (1.62,)), (5.25, (1.36,)), (5.62, (1.30,)), (6.0, (1.02,))])[0]
        yaw = camino(t, [(3.0, (-34.,)), (4.5, (14.,)), (5.25, (-9.,)), (5.7, (-2.,)), (6.0, (16.,))])[0]; pit = camino(t, [(3.0, (20.,)), (4.5, (-9.,)), (5.25, (5.,)), (6.0, (0.,))])[0]
        self.cam(t, (0, .27, 0), an, yaw, pit, giro=2.4 * math.sin((t - 3) * 1.1) * (1 - seg(t, 4.9, 5.25)))
        m.empieza(t, pot=1.05 + .35 * q, hor=-.24); tx = m.textura(str(CAP / "03_p60.png")); cie = suave(seg(t, 5.05, 5.25)); gol = math.exp(-(t - 5.25) * 6) if t >= 5.25 else 0.
        e = back(seg(t, 3.0, 3.7), 1.1); M0 = tras(0, -1.4 * (1 - e), -.10 - .10 * (1 - cie)) @ rot("x", -50 * (1 - e))
        m.placa(tx, M0, 1.03, h * 1.03, pot=.8 + .5 * q + gol, luz=.10 + .30 * cie, barr=-1.2 + (t - 3) * 1.1, suelo=-.72, g=.045)
        for i, ((x, y, w, hh), ts, p0, r0) in enumerate(self.MOD):
            u = seg(t, ts - .75, ts); v = inout(u); lx, ly = self.loc(x + w / 2, y + hh / 2, H); fl = .05 * math.sin(t * 2.1 + i * 1.7) * (1 - v)
            z1 = (.075 + .035 * (i % 2)) * (1 - cie) + .006; ap = expo(seg(t, 3.0 + .06 * i, 3.55 + .06 * i)); arco = math.sin(math.pi * v) * .26
            P = [p0[0] * (1.8 - .8 * ap), p0[1] + fl, p0[2] * (2.2 - 1.2 * ap)]; P = [mez(P[0], lx, v), mez(P[1], ly, v), mez(P[2], z1, v) + arco]
            R = [r0[k] * (1 - v) + (t - 3) * (12, 16, 7)[k] * (1 - v) * (-1) ** i for k in range(3)]; ch = math.exp(-(t - ts) * 9) if t >= ts else 0.
            if u < 1 and t > 3.2: m.linea((P[0], P[1], P[2]), (lx, ly, -.08), (1., .10, .18, .8 * ap * (1 - v) * (.7 + .3 * math.sin(t * 40 + i))), .018)
            M = tras(*P) @ rot("z", R[2]) @ rot("y", R[1]) @ rot("x", R[0])
            m.placa(tx, M, w / 980, hh / 980, (x / 980, y / H, (x + w) / 980, (y + hh) / H), pot=1.0 + 1.6 * ch + .4 * q, luz=1 + .9 * ch, barr=(t - ts) * 2.6, g=.022, r=.014, suelo=-.72)
            if ch > .02: self.marco(M, 0, 0, w / 980, hh / 980, 1.8 * ch, .016)
            m.chispas(t - ts, (lx + (w / 1960) * (-1) ** i, ly, .08), .9, .4, 1.5, .6, 130)
        if t >= 5.25: self.marco(M0, 0, 0, 1.03, h * 1.03, 2.4 * gol, .018, z=.02); m.chispas(t - 5.25, (0, 0, .12), 2.1, .5, 2.2, .75, 700, (1, 1, .5), .3)
        m.polvo((0, .2, .3), (2.6, 3.6, 2.4), (.02, .05, .05), 800, .55 + .3 * q, .035); m.resuelve(1.5); m.velo(1000, .55)
        self.titulo(t, "AUTOPREVIAS", "DEMO", 3.0, 5.72, 350, 250, "ELIGE LOS MEJORES MOMENTOS DE TU TEMA", 3.375, 226)
        fl = 1.2 * math.exp(-(t - 3) * 8) + .22 * gol; s = seg(t, 5.80, 6.0)
        return m.termina(flash=fl + .9 * in3(s), ab=.004 * gol + .010 * s, zoomb=.10 * math.exp(-(t - 3) * 9) + .20 * in3(s), cen=(.5, .42))

    # ── 6–13,5 · arrastra y lo escucha entero ──────────────────────────────────────────────────
    def e_arrastra(self, t):
        m, q = self.m, pulso(t); H = 1000; h = H / 980; tc = 9.0; cx, cy = self.loc(490, 468, H); ax, ay = self.loc(490, 381, H)
        # cámara: general → sigue la ficha → golpe → macro del anillo → entra por él
        C = [(6.0, (0., .20, 1.45, 24., 9., 3.)), (7.5, (.02, .16, 1.24, 9., 4., -1.)), (8.6, (0., .20, 1.06, -8., -3., 0.)), (9.0, (0., .22, .98, -4., -1., 0.)), (9.5, (0., .22, 1.04, 0., 0., 0.)),
             (10.5, (0., .105, .74, 9., 3., 0.)), (12.75, (0., .085, .635, -9., -2., 0.)), (13.0, (ax, .085, .60, -3., 0., 0.)), (13.5, (ax, ay, .070, 0., 0., 26.))]
        x, y, an, yaw, pit, gi = camino(t, C)
        if t > 13.0: u = seg(t, 13.0, 13.5); w = u ** 2.6; y = mez(.085, ay, suave(cl(u * 1.6))); an = .60 * (.075 / .60) ** w; gi = 26 * w
        self.cam(t, (x, y, 0), an, yaw, pit, gi, fuerza=1. if t < 12.9 else .3)
        m.empieza(t, pot=.95 + .3 * q, hor=-.27, des=(0, .02 * math.sin(t))); I = I4()
        caida = math.exp(-(t - tc) * 7) if t >= tc else 0.; luz = 1.; sube = back(seg(t, 6.0, 6.45), 1.2)
        P = tras(0, -.9 * (1 - sube), -.25 * (1 - sube)) @ rot("x", -28 * (1 - sube))
        cer = seg(t, 7.6, 8.8) * (t < tc)
        if t < tc + .02:
            m.placa(m.textura(str(CAP / "01_bienvenida.png")), P, 1., h, pot=1 + .4 * q, barr=-1.0 + (t - 6.) * .75, suelo=-.74, foco=(cx, cy, .28, .05 * cer), g=.045)
            if t > 7.8: m.calca(P, (cx, self.loc(0, 339 + 129, H)[1], 808 / 1960, 258 / 1960), 0, m.secuencia(CAP / "arrastre", (t - 7.8) * 120, 144), z=.001, col=(1, 1, 1, suave(seg(t, 7.8, 7.95))))
            self.marco(P, cx, cy, 780 / 980, 230 / 980, (.55 + .25 * math.sin(t * 12)) * cer, .022)
        else:
            m.placa(self.base_an(), I, 1., h, pot=1 + .5 * q + caida, barr=9., suelo=-.74, luz=1 - .90 * suave(seg(t, 9.8, 10.5)), foco=(ax, ay, .30, .9 * caida), g=.045)
            m.calca(I, (cx, self.loc(0, 520, H)[1], 600 / 1960, 560 / 1960), 0, m.secuencia(CAP / "analisis", (t - tc) * 120, 540), z=.001, par=(.045, 0, 0, 0), col=(1.05, 1.05, 1.05, 1), suma=True)
            pc = seg(t, 9.2, 12.93)
            for k in range(3): r_ = .083 + .055 * k; m.calca(I, (ax, ay, .24, .24), 4, col=(1., .10, .17, (.75, .34, .16)[k] * min(1, (t - 9.1) * 2)), par=(r_ / .24, .008, -(t * (2.2 - .9 * k) + k * 2) * (-1) ** k, 1.1), z=.004 + .035 * k)
            if t > 12.92: d = t - 12.93; self.clic(I, t, 12.93, ax, ay, .34, .006); m.chispas(d, (ax, ay, .03), 1.5, .3, 1.8, .55, 500, (1, 1, .7), .07)
        if t < tc + .06:                                                         # la ficha en vuelo
            K = [(6.15, (.95, -1.05, .62, -46., 18., 26.)), (7.0, (.36, -.42, .36, -24., 12., 9.)), (7.8, (.20, -.16, .20, -15., 8., -5.)), (8.5, (.02, .06, .17, 6., -5., 3.)), (8.86, (0., cy + .015, .15, 0., 0., 0.)), (9.0, (0., cy, .012, 0., 0., 0.))]
            a, b, c, ry, rx, rz = camino(t, K); s_ = 1 - .30 * in3(seg(t, 8.86, 9.0)); al = 1 - seg(t, 9.0, 9.05)
            F = tras(a, b, c) @ rot("z", rz) @ rot("y", ry) @ rot("x", rx) @ esc(s_)
            m.calca(tras(a + .02, b - .03, .002), (0, 0, .34, .17), 2, col=(1., .05, .10, .55 * cl(1 - c * 1.3)), z=0.)
            m.placa(self.ficha, F, .56, .56 * 470 / 1240, pot=1.25 + .5 * q, barr=-1. + (t - 6.2) * 1.0, g=.030, r=.022, alfa=al, luz=1.12); self.raton(F, .19, -.055, .085, .012, (9.0,), t)
            for k in range(1, 5):
                a2, b2, c2, *_ = camino(t - .05 * k, K); m.cartel((a2, b2, c2 - .02), .20, 2, (1., .06, .12, .16 / k * (1 - seg(t, 8.6, 9.))))
        if t >= tc: self.clic(I, t, tc, cx, cy, .34, .006); m.chispas(t - tc, (cx, cy, .05), 2.0, .6, 2.4, .85, 900, (1.2, .8, .7), .10)
        m.polvo((0, .1, .3), (2.2, 3.2, 1.8), (.015, .05, .03), 800, .45 + .3 * q, .035); m.resuelve(1.5 if t < 12.95 else .5); m.velo(1020, .86 * (1 - seg(t, 12.95, 13.1)))
        self.titulo(t, "ARRASTRA", "TU TEMA", 6.0, 8.82, 350, 262, "MP3 · WAV · FLAC · AIFF · M4A", None, 236); self.titulo(t, "LO ESCUCHA", "ENTERO", 9.375, 12.9, 350, 262, "DE PRINCIPIO A FIN, EN SEGUNDOS", 9.75, 236)
        s = seg(t, 13.12, 13.5); en = math.exp(-(t - 6) * 9)
        return m.termina(flash=.9 * en + .60 * caida ** 2 + 1.2 * s ** 5, ab=.008 * en + .004 * caida + .02 * s ** 3, zoomb=.18 * en + .06 * caida + .30 * s ** 3, cen=(.5, .5))

    # ── 15–21 · los mejores momentos ───────────────────────────────────────────────────────────
    # lo que la app detecta y elige de verdad en «Midnight Groove» (tema.py) con la plantilla de 2 min; 0 intro · 1 descanso · 2 drop · 3 subida · 4 final
    TEMA = 285.; CORTES = tuple((a / 285, b / 285) for a, b in ((54.4, 97.2), (125.7, 157.3), (172.5, 213.5))); LARGO = 2.3
    SECC = ((0, 46.9, 0), (46.9, 54.4, 1), (54.4, 80.6, 3), (80.6, 116.3, 2), (116.3, 125.7, 0), (125.7, 153.6, 1), (153.6, 172.5, 3), (172.5, 232.5, 2), (232.5, 245.6, 1), (245.6, 285.1, 4))

    def datos_onda(self):
        n = 230; e = self.env(n); rg = np.random.default_rng(3); v = []; L = self.LARGO; an = L / n * .62
        det = np.clip(e * (.80 + .20 * np.sin(np.arange(n) * 2.1) * np.cos(np.arange(n) * .73)) + .05 * rg.standard_normal(n), .06, 1)
        for f in range(-5, 6):
            k = math.exp(-(f / 2.5) ** 2)
            for i in range(n):
                u = (i + .5) / n; s = next(c for a, b, c in self.SECC if a <= u * self.TEMA <= b); co = next((j + 1 for j, (a, b) in enumerate(self.CORTES) if a <= u <= b), 0)
                a_ = det[i] * k * (1 if f == 0 else .62 * (.55 + .7 * rg.random())); v.append((u * L - L / 2, f * .030, .30 * a_ + .006, s, co, det[i], rg.random(), an))
        self.onda = np.array(v)

    def e_onda(self, t):
        m, q = self.m, pulso(t); L = self.LARGO; X = lambda u: u * L - L / 2; cen = [X((a + b) / 2) for a, b in self.CORTES]; anc = [(b - a) * L for a, b in self.CORTES]; tot = sum(anc)
        TS = (18.0, 18.375, 18.75); scan = X(suave(seg(t, 15.0, 17.85)) * 1.08 - .03); ju = inout(seg(t, 19.5, 20.25)); fuera = suave(seg(t, 18.0, 18.75))
        # cada corte vuela a su renglón (la pantalla es vertical) y luego los tres se unen en una sola tira
        K1, KF = 2.25, 1.04 / tot; dx, dy, kx, ky, sv = [], [], [], [], []; x0 = -.52
        for j, (c, w, a) in enumerate(zip(cen, anc, TS)):
            u = back(seg(t, a - .10, a + .24), 1.25) if t > a - .10 else 0.; cxs, cys = -.30 + w * K1 / 2, (.215, -.175, -.565)[j]; cxf = x0 + w * KF / 2; x0 += w * KF
            cx = mez(mez(c, cxs, u), cxf, ju); dx.append(cx - c); dy.append(mez(mez(0., cys, u), -.20, ju)); kx.append(mez(mez(1., K1, u), KF, ju)); ky.append(mez(mez(1., .62, u), 1.04, ju)); sv.append(cl(u))
        C = [(15.0, (-1.00, .07, .42, 62., 12., -6.)), (16.5, (-.26, .11, .62, 50., 20., 3.)), (17.75, (.34, .17, .90, 38., 24., 2.)), (18.45, (.0, .0, 1.20, 15., 8., 0.)), (19.5, (0., .0, 1.15, -9., 4., 0.)), (20.25, (0., .0, 1.16, 4., 5., 0.)), (21.0, (0., -.02, 1.08, -7., 2., 0.))]
        x, y, an, yaw, pit, gi = camino(t, C); self.cam(t, (x, y, 0), an, yaw, pit, gi)
        m.empieza(t, pot=.95 + .35 * q, hor=-.22, haz=.8); f4 = lambda v: (*v, 0.)
        gol = max([math.exp(-(t - a) * 8) if t >= a else 0. for a in (*TS, 20.25)])
        m.barras(self.onda, scan=scan, pul=q, viva=1. + .5 * gol + 1.4 * math.exp(-(t - 15) * 7), fuera=fuera, sube=f4(sv), cen=f4(cen), dx=f4(dx), dy=f4(dy), kx=f4(kx), ky=f4(ky))
        if t < 17.95:                                                               # el haz que escucha
            G = tras(scan, 0, 0) @ rot("y", 90); a = seg(t, 15.0, 15.2) * (1 - seg(t, 17.8, 17.95)); m.calca(G, (0, 0, .34, .34), 2, col=(1., .12, .18, .55 * a), z=0.); m.linea((scan, -.27, 0), (scan, .27, 0), (1., .40, .42, 1.7 * a), .012); m.cartel((scan, 0, 0), .34, 5, (1., .20, .24, .32 * a), (60, 0, 0, 0))
        for j, a in enumerate(TS):
            if t >= a - .05:
                w, cx = anc[j] * kx[j], cen[j] + dx[j]; f = min(1, (t - a + .05) * 9) * (1 - ju); lu = .50 + 1.6 * math.exp(-(t - a) * 6) if t > a else .4
                self.marco(tras(cx, dy[j], .02), 0, 0, w + .035, .335, 1.0 * f * lu, .016, 0., g=.0024, sobre=True); m.calca(tras(cx, dy[j], -.18), (0, 0, w * .75, .24), 2, col=(1., .06, .12, .30 * f), z=0.)
                m.chispas(t - a, (cx, dy[j], .05), 1.1, .5, 1.8, .65, 300, (1.5, .8, .6), .12)
        if t >= 20.0: g2 = math.exp(-(t - 20.25) * 5) if t >= 20.25 else 0.; ap = seg(t, 20.0, 20.25); self.marco(tras(0, -.20, .02), 0, 0, 1.09, .70, (.9 + 1.6 * g2) * ap, .024, 0., g=.0028, sobre=True); m.chispas(t - 20.25, (0, -.20, .1), 1.9, .5, 2.4, .75, 900, (1.6, .8, .6), .25)
        m.polvo((0, .15, .2), (3.0, 3.2, 2.2), (.05, .04, .02), 900, .5 + .3 * q, .035); an_ = [m.proyecta((-.435, dy[j], .02)) for j in range(3)]; m.resuelve(1.1); m.velo(960, .6)
        self.titulo(t, "ELIGE LOS MEJORES", "MOMENTOS", 15.12, 19.3, 340, 262, None, 15.375, 230); self.linea_txt(t, "AUTOPREVIAS ESCUCHA, COMPARA Y CORTA", 742, 15.75, 17.75, 64, 0., F6, -1, 1220, modo="sube", paso=.007, d=.40, tr=.05, bri=False, som=.8, pul=0.); self.titulo(t, "Y LOS UNE EN", "TU PREVIA", 19.5, 20.86, 340, 262, None, 19.95, 236)
        for j, a in enumerate(TS):
            if t >= a - .02 and t < 19.95:
                k = 1440 / m.W; self.linea_txt(t, f"{j+1}", an_[j][1] * k, a - .02, 19.5, 270, 0., F9, 1, 900, an_[j][0] * k, "centro", .008, .22, som=.9, bri=False)
        s = seg(t, 20.80, 21.0); en = math.exp(-(t - 15) * 8)
        return m.termina(flash=1.5 * en * (t < 16) + .22 * gol + .8 * in3(s), cflash=(1., .55, .52) if t < 16 else (1., .3, .28), ab=.005 * gol + .012 * s, zoomb=.16 * en + .20 * in3(s))

    # ── 21–25,5 · cuánto dura ──────────────────────────────────────────────────────────────────
    def e_duracion(self, t):
        m, q = self.m, pulso(t); y0, HH = 96, 850; h = HH / 980; TC = (21.75, 22.5, 23.25, 24.0); PR = ((262, 705), (718, 705), (262, 785), (718, 785)); L = lambda x, y: self.loc(x, y, HH, y0); k = bisect_right(TC, t + 1e-6)
        C = [(21.0, (0., .37, 1.36, -26., 14., -2.)), (21.75, (-.02, .335, 1.18, -13., 7., 0.)), (22.5, (.03, .335, 1.15, 8., 5., 0.)), (23.25, (-.02, .33, 1.14, -8., 4., 0.)), (24.0, (.03, .33, 1.13, 9., 4., 0.)), (25.1, (0., .335, 1.15, -3., 2., 0.)), (25.5, (.2, .33, 1.05, -26., 2., 0.))]
        x, y, an, yaw, pit, gi = camino(t, C); self.cam(t, (x, y, 0), an, yaw, pit, gi); m.empieza(t, pot=.95 + .35 * q, hor=-.27)
        e = back(seg(t, 21.0, 21.4), 1.2); M = tras(0, -.8 * (1 - e), 0) @ rot("x", -40 * (1 - e)); ch = math.exp(-(t - TC[k - 1]) * 6) if k else 0.
        i = 0 if not k else (k - 1) * 90 + min(89, int(round((t - TC[k - 1]) * 120))); px, py = L(*PR[max(0, k - 1)])
        m.placa(m.secuencia(CAP / "duracion", i, 360), M, 1., h, pot=1 + .4 * q + .5 * ch, barr=-1.1 + (t - 21) * .7, foco=(px, py, .20, .55 * ch), suelo=-.62, g=.045)
        if t > 24.62:                                                               # ya asentada: la captura final de «2 min»
            if "p120" not in m._tex: m.textura("p120", cv2.cvtColor(cv2.imread(str(CAP / "03_p120.png"))[y0 * 3:(y0 + HH) * 3], cv2.COLOR_BGR2RGB))
            m.calca(M, (0, 0, .4995, h / 2 - .0005), 0, m._tex["p120"], z=.0006, col=(1, 1, 1, suave(seg(t, 24.62, 24.78))))
        if k: self.marco(M, px, py, 446 / 980, 70 / 980, .75 + 1.9 * ch, .014)
        K = [(21.0, (.36, -.38)), *[(a - .06, L(*p)) for a, p in zip(TC, PR)], (24.6, L(*PR[3])), (25.4, (.36, -.36))]
        KK = []
        for a, p in K: KK += [(a, p)] + ([(a + .22, p)] if a in [c - .06 for c in TC] else [])
        cx, cy = camino(t, KK)
        for a, p in zip(TC, PR): self.clic(M, t, a, *L(*p), .15); m.chispas(t - a, (*L(*p), .03), .9, .6, 1.6, .55, 260, (1.4, .7, .6), .06)
        self.raton(M, cx, cy, .070, .010, TC, t); m.polvo((0, .1, .3), (2.2, 3.2, 1.8), (.02, .05, .03), 800, .45 + .3 * q, .035); m.resuelve(1.3); m.velo(1240, .70)
        self.linea_txt(t, "TÚ ELIGES", 318, 21.0, 25.24, 205, 0., lado=-1); self.linea_txt(t, "CUÁNTO DURA", 498, 21.19, 25.24, 205, 1., lado=1)
        N = (("15 S", "Para historias y reels"), ("30 S", "Para anunciar el tema"), ("1 MIN", "Para sellos y promos"), ("2 MIN", "Para escucharlo bien"))
        for j, (a, (n, s)) in enumerate(zip(TC, N)):
            b = TC[j + 1] - .075 if j < 3 else 25.24
            if a - .02 <= t < b + .10:
                u = cl((t - a + .02) / .20); v = back(u, 1.9); o = in3(cl((t - b) / .09)) if j < 3 else in3(cl((t - b) / .16)); r = self.rot(n, 430); w = min(1.1, 1180 / r.ancho)
                r.pinta(720, 850, lambda i, nn: dict(giro=-1.5 * (1 - v) + 1.5 * o, dy=210 * (1 - v) - 190 * o, by=170 * (1 - u) ** 2 + 120 * o, alfa=min(1, u * 4) * (1 - o)), w * (1 + .10 * math.exp(-(t - a) * 10) + .012 * q), 0., 720 + ((t - a) / .5 * 2.6 - 1.3) * 720, .85)
                self.linea_txt(t, s, 1078, a + .05, b - .12, 72, 0., INB, -1, 1200, modo="sube", paso=.006, d=.26, bri=False, som=.9, pul=0.)
        s = seg(t, 25.30, 25.5); en = math.exp(-(t - 21) * 9)
        return m.termina(flash=.9 * en + .10 * ch + .8 * in3(s), ab=.012 * en + .007 * ch + .014 * s, zoomb=.17 * en + .20 * in3(s))

    # ── 25,5–30 · un clic y lista ──────────────────────────────────────────────────────────────
    def e_lista(self, t):
        m, q = self.m, pulso(t); tc, tf = 26.25, 27.0
        if t < tf:
            H = 760; h = H / 980; bx, by = self.loc(794, 628, H); u = seg(t, tc, tf)
            C = [(25.5, (0., .24, 1.34, 26., 8., 2.)), (26.1, (.06, .13, 1.06, 10., 4., 0.)), (26.35, (.10, .09, .96, 5., 2., 0.)), (27.0, (bx, by + .005, .26, 0., 0., -5.))]
            x, y, an, yaw, pit, gi = camino(t, C); self.cam(t, (x, y, 0), an, yaw, pit, gi); m.empieza(t, pot=.95 + .35 * q + 1.2 * u, hor=-.25)
            e = back(seg(t, 25.5, 25.85), 1.2); M = tras(0, -.7 * (1 - e), 0) @ rot("x", -36 * (1 - e)); gen = t >= tc
            m.placa(m.textura(str(CAP / ("04b_generando.png" if gen else "04_exportar.png"))), M, 1., h, pot=1 + .4 * q + u, barr=-.9 + (t - 25.5) * 1.1, foco=(bx, by, .16, .22 * seg(t, 25.9, 26.2) + .6 * in3(u)), suelo=-.56, g=.045)
            self.marco(M, bx, by, 280 / 980, 54 / 980, (.9 + .4 * math.sin(t * 16)) * seg(t, 25.8, 26.1) + 1.1 * u, .020)
            if gen:
                for k in range(3): m.calca(M, (bx, by, .30, .30), 4, col=(1., .16, .20, .9 * u), par=((.07 + .05 * k) / .30 * (1 + .6 * u), .010, -(t * (9 + 3 * k) + k * 2) * (-1) ** k, 1.0), z=.006 + .02 * k)
                m.chispas(.5 * (1 - u), (bx, by, .03), 1.3, 0., 1.6, .9, 420, (1, 1, .5), .05)             # la energía entra en el botón
            self.clic(M, t, tc, bx, by, .20); K = [(25.5, (.33, -.33)), (26.15, (bx + .03, by - .004)), (26.6, (bx + .03, by - .004))]; self.raton(M, *camino(t, K), .070, .010, (tc,), t)
        else:
            H = 1130; h = H / 980; X, Y = self.loc(490, 491, H); d = t - tf; gol = math.exp(-d * 5)
            C = [(27.0, (0., .12, .66, -10., 5., 4.)), (27.7, (0., .36, 1.22, -8., 5., 0.)), (28.5, (0., .335, 1.09, 7., 2., 0.)), (29.4, (0., .325, 1.05, -4., 1., 0.)), (29.7, (0., .315, 1.04, -3., 0., 0.)), (30.0, (0., .15, .60, 0., 0., 0.))]
            x, y, an, yaw, pit, gi = camino(t, C); self.cam(t, (x, y, 0), an, yaw, pit, gi); m.empieza(t, pot=1.05 + .4 * q + gol, hor=-.29); M = I4()
            m.placa(m.secuencia(CAP / "lista", d * 120, 360), M, 1., h, pot=1.1 + .4 * q + gol, barr=-1.2 + d * 1.0, foco=(X, Y, .34, .30 * gol + .05 * q), suelo=-.80, g=.045)
            self.marco(M, *self.loc(490, 491, H), 902 / 980, 188 / 980, .40 + .35 * q + .8 * gol, .010); self.clic(M, t, tf, X, Y, .50, .006)
            m.chispas(d, (X, Y, .06), 2.3, .55, 2.6, 1.3, 1500, (1.1, 1.1, .8), .06); m.chispas(d - .75, (X - .4, Y - .1, .06), 1.3, .5, 1.6, .8, 300); m.chispas(d - 1.5, (X + .4, Y - .1, .06), 1.3, .5, 1.6, .8, 300)
        m.polvo((0, .1, .3), (2.2, 3.2, 1.8), (.02, .06, .03), 900, .5 + .3 * q, .035); m.resuelve(1.3); m.velo(1000, .80)
        self.linea_txt(t, "UN CLIC…", 420, 25.5, 26.72, 330, 0., lado=-1); self.titulo(t, "Y TU PREVIA,", "LISTA", tf, 29.68, 340, 262, "ESCÚCHALA Y COMPÁRTELA AL MOMENTO", 27.375, 240)
        en = math.exp(-(t - 25.5) * 9) if t < tc else 0.; s = seg(t, 26.78, 27.0) if t < tf else 0.; s2 = seg(t, 29.78, 30.); f = math.exp(-(t - tf) * 5.5) if t >= tf else 0.; c = math.exp(-(t - tc) * 9) if tc <= t < tf else 0.
        return m.termina(flash=.9 * en + .35 * c + 1.3 * s ** 3 + 1.4 * math.exp(-(t - tf) * 11) * (t >= tf) + .9 * in3(s2), ab=.012 * en + .02 * s ** 2 + .012 * f + .014 * s2, zoomb=.17 * en + .28 * s ** 2 + .12 * f + .2 * in3(s2))

    # ── 30–33 · 7 días gratis ──────────────────────────────────────────────────────────────────
    def e_gratis(self, t):
        m, q = self.m, pulso(t); C = [(30.0, (0., .16, .98, -30., 5., -3.)), (30.7, (0., .12, 1.10, -15., 3., -1.)), (31.5, (0., .02, 1.12, 14., -4., 1.)), (32.4, (0., .02, 1.08, 6., -2., 0.)), (33.0, (0., 0., .80, -16., 0., 0.))]
        x, y, an, yaw, pit, gi = camino(t, C); self.cam(t, (x, y, 0), an, yaw, pit, gi, fuerza=1.5); m.empieza(t, pot=1.35 + .5 * q, hor=-.36, haz=1.5)
        m.cartel((0, .15, -.6), 1.3, 5, (1., .10, .16, .30 + .25 * q), (40, 0, 0, 0)); m.cartel((0, .1, -.5), .9, 2, (1., .05, .10, .22 + .15 * q))
        LIN = (("7 DÍAS", 30.0, .36, .92, 0.), ("GRATIS", 30.75, .02, .96, 1.), ("CON TUS TEMAS", 31.5, -.24, .96, 0.))
        for tx, a, yy, an_, ro in LIN:
            if t < a - .10: continue
            r = self.rot(tx, 400 if ro or a < 30.5 else 230); u = cl((t - a + .10) / .14); s = an_ / r.ancho; k = 1 + 2.6 * (1 - u) ** 2 + .05 * math.exp(-(t - a) * 9) * (t >= a) + .014 * q; z = .9 * (1 - u) ** 2; n = 14 if a < 31 else 9; g = .0085 if a < 31 else .0060
            for j in range(n, -1, -1):
                M = m.VP @ tras(0, yy, z - j * g) @ esc(s * k)
                if j: f = 1 - j / n; r.pinta(0, 0, None, 1., 2., -9999, 0., 1., (.16 + .55 * f * f, .008 + .03 * f, .02 + .05 * f), M, min(1, u * 3))
                else:
                    b = (t - a - .15) / .7; r.pinta(0, 0, None, 1., ro, (b * 2.4 - 1.2) * r.ancho / 2 if 0 < b < 1 else -9999, 0., .92, M=M, alfa=min(1, u * 3))
            m.chispas(t - a, (0, yy, .06), 2.1, .5, 2.6, .9, 900, (1.7, .7, .7), .25)
            d = t - a
            if 0 <= d < .5: m.cartel((0, yy, -.05), 1.1, 1, (1., .20, .24, 1.6 * math.exp(-8 * d)), (.15 + 1.6 * out3(cl(d / .4)) * .5, .05, 0, 0))
        m.polvo((0, .1, .2), (2.4, 3.4, 2.2), (.02, .10, .06), 1300, .75 + .5 * q, .035); m.resuelve(0.)
        e = max(math.exp(-(t - a) * 8) if t >= a else 0. for a in (30., 30.75, 31.5)); s = seg(t, 32.8, 33.)
        return m.termina(flash=.95 * e + .9 * in3(s), ab=.016 * e + .014 * s, zoomb=.12 * e + .2 * in3(s), halo=.24, umb=.85)

    # ── 33–37,5 · Basic y Plus ─────────────────────────────────────────────────────────────────
    def e_ediciones(self, t):
        m, q = self.m, pulso(t); C = [(33.0, (0., .14, 1.30, 24., 6., 2.)), (34.4, (0., .17, 1.16, 7., 3., 0.)), (35.0, (0., .13, 1.15, -7., -2., 0.)), (36.6, (0., .13, 1.11, 5., 0., 0.)), (37.2, (0., .13, 1.09, 2., 0., 0.)), (37.5, (0., .06, .74, 0., 0., 0.))]
        x, y, an, yaw, pit, gi = camino(t, C); self.cam(t, (x, y, 0), an, yaw, pit, gi); az = seg(t, 33.0, 33.6); m.empieza(t, pot=.8 + .3 * q, hor=-.34, tinte=(.75, .06, .32))
        for tex, a, yy, lado, col, ci, its, ta in ((self.f_basic, 33.0, .235, -1, AZUL, (70, 130, 255), ("Cortes y efectos a mano", "MP3 a 320 kbps", "Vídeo para redes"), (33.75, 34.125, 34.5)), (self.f_plus, 34.5, -.42, 1, MORADO, (178, 78, 255), ("Todo lo de Basic", "WAV 24 bit y FLAC", "Vídeo sin marca de agua"), (35.25, 35.625, 36.0))):
            u = seg(t, a, a + .55); v = back(u, 1.25); g = math.exp(-(t - a - .18) * 6) if t > a + .18 else 0.; W, H = .96, .96 * 960 / 1500; ac = max([math.exp(-(t - z) * 8) if t >= z else 0. for z in ta]); foc = 1 if a > 34 else 1 - .45 * suave(seg(t, 34.5, 34.8)) + .45 * suave(seg(t, 36.375, 36.7))
            if u <= 0: continue
            M = tras(lado * 1.5 * (1 - v), yy + .012 * math.sin(t * 1.9 + a), .10 * (1 - v)) @ rot("y", lado * -70 * (1 - v) + 2.5 * math.sin(t * 1.4 + a)) @ rot("x", 1.6 * math.sin(t * 1.7 + a)) @ esc(1 + .012 * ac)
            m.placa(tex, M, W, H, pot=(1.5 + .6 * q + 1.5 * g + .8 * ac) * foc, canto=col, barr=-1.1 + (t - a) * .9, luz=(1. + .4 * g) * foc, g=.05, r=.030, suelo=-.86, cris=1.2)
            self.marco(M, 0, 0, W, H, (.35 + .25 * q + 1.5 * g + .5 * ac) * foc, .030, .002, col, .0036)
            for j, (tx, z) in enumerate(zip(its, ta)):
                w = cl((t - z) / .26)
                if w > 0: e = back(w, 1.6); k = W / 1500; m.calca(M, (-W / 2 + (80 + 670) * k - .10 * (1 - e), H / 2 - (545 + j * 150) * k, 670 * k, 65 * k), 0, self.punto_ed(tx, ci), z=.004 + .05 * (1 - out3(w)), col=(foc, foc, foc, min(1, w * 3)), suma=False); m.calca(M, (-W / 2 + 132 * k, H / 2 - (545 + j * 150) * k, .07, .07), 2, col=(*col, 1.8 * math.exp(-(t - z) * 7)), z=.006)
            m.chispas(t - a - .2, (0, yy, .05), 1.2, .4, 1.3, .6, 260, (1.5, .8, .6), .3)
        m.polvo((0, .1, .3), (2.2, 3.2, 1.8), (.02, .05, .03), 800, .45 + .3 * q, .035); m.resuelve(1.0)
        self.titulo(t, "¿TE CONVENCE?", "ELIGE LA TUYA", 33.0, 37.18, 330, 215, None, 33.375, 196)
        en = math.exp(-(t - 33) * 9); s = seg(t, 37.25, 37.5)
        return m.termina(flash=.9 * en + 1.2 * in3(s), ab=.012 * en + .016 * s, zoomb=.17 * en + .28 * in3(s))

    PLAN = ((0, "e_ignicion"), (3, "e_montaje"), (6, "e_arrastra"), (13.5, "e_tunel"), (15, "e_onda"), (21, "e_duracion"), (25.5, "e_lista"), (30, "e_gratis"), (33, "e_ediciones"), (37.5, "e_cierre"))
    def cuadro(self, t):
        f = [n for a, n in self.PLAN if t >= a - 1e-6][-1]; b = getattr(self, f)(t)
        return np.frombuffer(b, "u1").reshape(self.m.H, self.m.W, 3)[::-1]


if __name__ == "__main__":
    q = sys.argv[2]; import time
    if q == "foto":
        ts = [float(x) for x in sys.argv[3].split(",")]; W = int(sys.argv[5]) if len(sys.argv) > 5 else 1440; P = Pelicula(W, W * 16 // 9); o = []
        for t in ts: a = time.time(); o.append(P.cuadro(t)); print(f"{t:.3f} s · {time.time()-a:.2f} s", flush=True)
        cv2.imwrite(sys.argv[4], cv2.cvtColor(np.hstack(o), cv2.COLOR_RGB2BGR))
    else:
        t0, t1, sal = float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]; W = int(sys.argv[6]) if len(sys.argv) > 6 else 1440; fps = int(sys.argv[7]) if len(sys.argv) > 7 else 120; H = W * 16 // 9
        P = Pelicula(W, H); n0, n1 = int(round(t0 * fps)), int(round(t1 * fps)); a = time.time()
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-framerate", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "11", "-threads", "2", "-pix_fmt", "yuv420p",
                               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", sal], stdin=subprocess.PIPE)
        for n in range(n0, n1):
            ff.stdin.write(P.cuadro(n / fps).tobytes())
            if n % 60 == 0: print(f"{n - n0}/{n1 - n0} · {(time.time() - a) / (n - n0 + 1):.2f} s/fot", flush=True)
        ff.stdin.close(); ff.wait(); print("hecho", sal, f"{time.time()-a:.0f} s", ff.returncode, flush=True)
