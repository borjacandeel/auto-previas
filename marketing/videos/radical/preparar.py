"""Prepara la carpeta de trabajo del vídeo n08: fuentes (Saira, OFL, desde el paquete npm @fontsource-variable/saira), emblema a
alta resolución y envolvente del tema.   Uso: python preparar.py <trabajo> <…/package/files/saira-latin-standard-italic.woff2>"""
import sys
from pathlib import Path
import cv2
import numpy as np
import soundfile as sf
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

S, SAIRA = Path(sys.argv[1]), sys.argv[2]
REPO = Path(__file__).resolve().parents[3]
(S / "fonts").mkdir(parents=True, exist_ok=True); (S / "tema").mkdir(exist_ok=True)
for ejes, nombre in ((dict(wght=900, wdth=112), "T900"), (dict(wght=800, wdth=100), "T800"), (dict(wght=600, wdth=100), "T600"), (dict(wght=900, wdth=76), "T900n")):
    f = TTFont(SAIRA); f.flavor = None; instantiateVariableFont(f, ejes, inplace=True); f.save(S / f"fonts/{nombre}.ttf")
for n in ("SemiBold", "Medium", "Bold"):                      # Inter va en el repositorio (la extensión la espera cierre.py)
    o = REPO / f"assets/fonts/Inter-{n}.ttf"; o = o if o.exists() else o.with_suffix(".otf"); (S / f"fonts/Inter-{n}.otf").write_bytes(o.read_bytes())
a = cv2.imread(str(REPO / "assets/logo_emblem.png"), cv2.IMREAD_UNCHANGED)[..., 3].astype("f4") / 255
b = cv2.GaussianBlur(cv2.resize(a, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC), (0, 0), 1.6)
b = cv2.GaussianBlur(np.clip((b - .5) * 3.2 + .5, 0, 1), (0, 0), .7)
cv2.imwrite(str(S / "marca.png"), np.dstack([np.full_like(b, 255)] * 3 + [b * 255]).astype("u1"))
from tema import crear
crear(S / "tema/tema.wav"); y, _ = sf.read(S / "tema/tema.wav"); y = y.mean(1); k = len(y) // 900; q = y[:900 * k].reshape(900, k)
r, p = np.sqrt((q ** 2).mean(1)), np.abs(q).max(1); np.save(S / "env.npy", .6 * r / r.max() + .4 * p / p.max())
print("listo", S)
