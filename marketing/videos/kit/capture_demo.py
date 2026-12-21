"""Capturas REALES de AutoPrevias Demo (aspecto por defecto) para los vídeos.

Uso:  python marketing/videos/kit/capture_demo.py
Salida: docs/manual/_work/demo/*.png + meta.json (rects para el cursor del vídeo). Sin claves ni datos personales.
"""
from __future__ import annotations
import json, os, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs" / "manual" / "_work" / "demo"
OUT.mkdir(parents=True, exist_ok=True)
HOME = Path(tempfile.mkdtemp(prefix="ap_demo_home_"))
os.environ.update(QT_QPA_PLATFORM="offscreen", HOME=str(HOME), XDG_CONFIG_HOME=str(HOME / ".config"),
                  XDG_CACHE_HOME=str(HOME / ".cache"), APPDATA=str(HOME / ".config"),
                  USERPROFILE=str(HOME), QT_SCALE_FACTOR="1.6", AUTOPREVIAS_NO_ANIM="1")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "manual"))

import numpy as np
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication, QLabel

app = QApplication.instance() or QApplication(sys.argv)
# solo reutilizamos el generador de la pista sintética (sin ejecutar el script entero)
_src = (ROOT / "scripts" / "manual" / "capture.py").read_text()
_ns: dict = {}
exec(compile(_src[_src.index("def make_track"):_src.index("def make_tag")], "capture.py", "exec"),
     {"np": np, "sf": __import__("soundfile"), "Path": Path}, _ns)
TRACK_NAME = "Midnight Groove (Original Mix).wav"
track = HOME / TRACK_NAME
_ns["make_track"](track)
(HOME / "Music" / "Previas").mkdir(parents=True, exist_ok=True)

import src.config as C
C._get_baked_edition = lambda: "demo"
cfg = C.load(); cfg["edition"] = "demo"; cfg["output_dir"] = str(HOME / "Music" / "Previas"); cfg["language"] = "es"
C.save(cfg)
from src import i18n, themes
i18n.set_language("es")
themes.install(themes.DEFAULT_THEME)
import src.ui.app as A
for _m in (A,):
    if hasattr(_m, "get_edition"):
        _m.get_edition = lambda: "demo"
    if hasattr(_m, "_get_baked_edition"):
        _m._get_baked_edition = lambda: "demo"

W, H = 1400, 1010
w = A.MainWindow(); w.resize(W, H); w.show()


def pump(n=20, delay=0.0):
    for _ in range(n):
        app.processEvents()
        if delay:
            time.sleep(delay)


def grab(widget):
    pump(10)
    img = widget.grab().toImage(); img.setDevicePixelRatio(1.0)
    return img


def save(img, name):
    img.save(str(OUT / f"{name}.png")); print("captura:", name)


def rect_of(widget, root=None) -> QRect:
    root = root or w
    return QRect(widget.mapTo(root, QPoint(0, 0)), widget.size())


rects: dict = {}


def rec(stage, **widgets):
    rects[stage] = {k: list(rect_of(v).getRect()) for k, v in widgets.items()}


pump(30)
BADGE = "  DEMO GRATUITA  ·  quedan 7 días  ·  MP3 · 15 s a 2 min  "
w._pending_demo_badge = BADGE

# 1 · bienvenida
w.resize(W, 820); pump(20)
save(grab(w), "01_bienvenida")
rec("welcome", open_btn=w._drop_zone._btn_open, drop=w._drop_zone, badge=w._edition_badge)

# 2 · análisis con % real
w._stack.setCurrentIndex(1)
ap = w._analysis_page
ap.start(TRACK_NAME)
ap.set_stage(3, 30, 2.0, "Cargando audio…")
ap.set_stage(30, 62, 4.0, "Detectando ritmo y tonalidad…")
ap.set_envelope(np.abs(np.sin(np.linspace(0, 9, 140))) * np.linspace(.35, 1, 140) + .15)
ap.set_facts({"bpm": 128.0, "camelot": "8A", "key": "Am"})
ap.set_stage(62, 90, 2.0, "Detectando secciones y drops…")
ap.update_progress(74, "Detectando secciones y drops…")
pump(30, 0.02)
save(grab(w), "02_analisis")

# 3 · pista cargada (cortes elegidos por AutoPrevias) y plantillas
w._stack.setCurrentIndex(0)
w.resize(W, H); pump(10)
w._load_file(str(track))
t0 = time.time()
while time.time() - t0 < 180:
    pump(1, 0.05)
    if getattr(w._results, "_plan", None) is not None:
        break
pump(80, 0.02)
R = w._results
if getattr(w, "_dest_page", None) is not None and w._stack.currentWidget() is not None:
    try:
        w._leave_destination(None)
    except Exception:
        pass
pump(40, 0.02)
try:
    R._badge_basic.setText(BADGE)
except Exception:
    pass
w.resize(W, 1300); pump(30)
for sec, nm in ((60, "03_cargada"), (15, "03_p15"), (30, "03_p30"), (120, "03_p120")):
    R._apply_duration_preset(sec); pump(60, 0.02)
    save(grab(w), nm)
R._apply_duration_preset(60); pump(40, 0.02)
rec("loaded", waveform=R._waveform, player=R._player, p15=R._btn_p15, p30=R._btn_p30, p60=R._btn_p60, p120=R._btn_p120,
    next=R._btn_next, card=R._card_duration)

# 4 · exportar y generar (MP3 128k)
R.go_step(3, animate=False); pump(40, 0.02)
save(grab(w), "03b_exportar")
rec("export", generate=R._btn_generate, mp3=R._card_f_mp3)
w._generate()
t0 = time.time()
while time.time() - t0 < 240:
    pump(1, 0.05)
    if R._card_export_success.isVisible():
        break
pump(40, 0.02)
for _l in R._card_export_success.findChildren(QLabel):
    if str(HOME) in _l.text():
        _l.setText(_l.text().replace(str(HOME) + "/Music/Previas", "~/Música/Previas"))
w._progress_label.setText("✅ Guardado en: ~/Música/Previas · PREVIA - Midnight Groove (Original Mix).mp3")
save(grab(w), "08_generada")
rec("generated", success=R._card_export_success, player=R._player, waveform=R._waveform)

# 5 · fin de la demo (pantalla de compra)
from src.ui.demo_dialog import DemoEndedDialog
dlg = DemoEndedDialog(None, "expired"); dlg.show(); pump(30, 0.01)
im = dlg.grab().toImage(); im.save(str(OUT / "demo_fin.png")); print("captura: demo_fin"); dlg.close()

meta = {"edition": "demo", "window": [W, H], "rects": rects}
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK")
os._exit(0)
