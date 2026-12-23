"""Capturas REALES y ANIMADAS de AutoPrevias Demo para el vídeo n08 (skill radical-video).

La app corre de verdad (offscreen) con un reloj virtual: cada fotograma se pinta en su instante exacto n/120 s, así
las animaciones propias de la app (haz de luz al arrastrar, % de análisis, onda, vinilo, «previa lista») salen a
120 fps reales. HOME aislado, pista sintética, sin claves ni datos personales.

Uso:  python marketing/videos/radical/capturas.py <carpeta_salida> <estado|arrastre|analisis|duracion|lista>
(cada modo es independiente: se pueden lanzar a la vez)
"""
from __future__ import annotations
import json, os, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(sys.argv[1]).resolve(); OUT.mkdir(parents=True, exist_ok=True)
QUE = sys.argv[2]
SC = 3.0
HOME = Path(tempfile.mkdtemp(prefix="ap_radical_home_"))
os.environ.update(QT_QPA_PLATFORM="offscreen", HOME=str(HOME), XDG_CONFIG_HOME=str(HOME / ".config"),
                  XDG_CACHE_HOME=str(HOME / ".cache"), APPDATA=str(HOME / ".config"), USERPROFILE=str(HOME),
                  QT_SCALE_FACTOR=str(SC), AUTOPREVIAS_FORCE_ANIM="1", QT_MEDIA_BACKEND="ffmpeg")
sys.path.insert(0, str(ROOT))

import numpy as np
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication, QLabel

app = QApplication.instance() or QApplication(sys.argv)
TRACK = "Midnight Groove (Original Mix).wav"
track = HOME / TRACK
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tema import crear
crear(track)
(HOME / "Music" / "Previas").mkdir(parents=True, exist_ok=True)

import src.config as C
C._get_baked_edition = lambda: "demo"
cfg = C.load(); cfg.update(edition="demo", output_dir=str(HOME / "Music" / "Previas"), language="es", onboarding_done=True)
C.save(cfg)
from src import i18n, themes
i18n.set_language("es")
themes.install(themes.DEFAULT_THEME)

# ── reloj virtual ──────────────────────────────────────────────────────────────────────────────
from src.ui import frameclock as FC


class VT:
    ms = 0.0


FC.FrameClock.now = lambda self: int(round(VT.ms))
FC.FrameClock._ensure_running = lambda self: None


def step(ms: float) -> None:
    VT.ms += ms
    c = FC.clock()
    if c is not None:
        c._tick()


def pump(n=20, delay=0.0, ms=60.0):
    for _ in range(n):
        step(ms)
        app.processEvents()
        if delay:
            time.sleep(delay)


import src.ui.app as A
if hasattr(A, "get_edition"):
    A.get_edition = lambda: "demo"
if hasattr(A, "_get_baked_edition"):
    A._get_baked_edition = lambda: "demo"

W = 980
w = A.MainWindow(); w.resize(W, 1000); w.show()
meta: dict = {"escala": SC, "ancho": W, "rects": {}}


def grab(widget, rect=None) -> QImage:
    im = (widget.grab(rect) if rect is not None else widget.grab()).toImage()
    im.setDevicePixelRatio(1.0)
    return im


def save(im, name):
    im.save(str(OUT / f"{name}.png")); print("captura:", name, im.width(), im.height(), flush=True)


def rect_of(x) -> list:
    return [x.mapTo(w, QPoint(0, 0)).x(), x.mapTo(w, QPoint(0, 0)).y(), x.width(), x.height()]


def rec(stage, **ws):
    meta["rects"].setdefault(stage, {}).update({k: rect_of(v) for k, v in ws.items()})
    (OUT / f"meta_{QUE}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


def frames(name, n, fn, fps=120.0):
    """n fotogramas en instantes exactos; fn(i) devuelve un QImage. JPEG 97 (4:4:4 no hace falta: UI oscura)."""
    d = OUT / name; d.mkdir(exist_ok=True)
    t = time.time()
    for i in range(n):
        im = fn(i)
        im.convertToFormat(QImage.Format_RGB888).save(str(d / f"{i:04d}.jpg"), "JPG", 97)
    print(f"secuencia: {name} {n} fotogramas {im.width()}x{im.height()} en {time.time()-t:.0f} s", flush=True)


# ── 1 · bienvenida ─────────────────────────────────────────────────────────────────────────────
pump(30, .01)
w.resize(W, 1000); pump(20)
dz = w._drop_zone
save(grab(w), "01_bienvenida")
rec("bienvenida", zona=dz, tarjeta=dz._card, abrir=dz._btn_open)
if QUE == "arrastre":
    r = QRect(*rect_of(dz._card)).adjusted(-14, -14, 14, 14)
    meta["rects"]["bienvenida"]["sec_arrastre"] = list(r.getRect())
    dz._card.set_glow(200, True)

    def _drag(i):
        dz._card.set_drag_phase(int(round(i * 1000 / 120)))
        return grab(w, r)
    frames("arrastre", 144, _drag)
    dz._card.set_glow(40, False)
    rec("bienvenida"); os._exit(0)

# ── 2 · análisis con % real ────────────────────────────────────────────────────────────────────
w._stack.setCurrentIndex(1); pump(10)
ap = w._analysis_page
st = getattr(ap, "stage", None) or getattr(ap, "_stage", None)
print("stage:", type(st).__name__)
save(grab(w), "02_analisis_base")
rec("analisis", lienzo=st)
if QUE == "analisis":
    import src.ui.analysis_stage as AS
    base = 1000.0

    class T:
        now = base
    AS.time = type("t", (), {"perf_counter": staticmethod(lambda: T.now)})
    st.start(TRACK, True)
    import soundfile as sf
    y, sr = sf.read(str(track)); y = y.mean(axis=1) if y.ndim > 1 else y
    k = len(y) // 150
    env = np.sqrt((y[:k * 150].reshape(150, k) ** 2).mean(axis=1)); env = env / env.max()
    hitos = [(0.00, 2, 30, .55, "Cargando audio…"), (.55, 30, 62, .70, "Detectando ritmo y tonalidad…"),
             (1.25, 62, 90, .60, "Detectando secciones y drops…"), (1.85, 90, 99, .35, "Preparando la previa…")]
    N, LENTO = 540, .624                      # 4,5 s de vídeo; el 100 % cae en el fotograma ≈ 471 (la campana de la música)
    hechos = set()

    def una(k, cuando, fn):
        if cuando and k not in hechos: hechos.add(k); fn()

    def _an(i):
        t = i / 120 * LENTO
        while hitos and t >= hitos[0][0] - 1e-9:
            _, a, b, e, m = hitos.pop(0); st.set_stage(a, b, e, m)
        una("onda", t >= .5, lambda: st.set_envelope(env))
        una("datos", t >= 1.25, lambda: st.set_facts({"bpm": 129.0, "camelot": "8B", "key": "C"}))
        una("fin", t >= 2.15, lambda: st.finish(lambda: None))
        T.now = base + t
        st._now = T.now; st.model.step(T.now)
        im = QImage(int(AS.W * SC), int(AS.H * SC), QImage.Format_ARGB32_Premultiplied)
        im.setDevicePixelRatio(SC); im.fill(0xff0a0b0e)
        p = QPainter(im); p.setRenderHint(QPainter.Antialiasing); st.paint_frame(p); p.end()
        im.setDevicePixelRatio(1.0)
        if i % 30 == 0 or st.percent > 98: print(f"  {i} t={t:.2f} {st.percent}%", flush=True)
        return im
    st._ensure_assets(SC)
    frames("analisis", N, _an)
    os._exit(0)

# ── 3 · tema cargado: AutoPrevias ha elegido los cortes ────────────────────────────────────────
w._stack.setCurrentIndex(0)
w.resize(W, 1062); pump(10)
w._load_file(str(track))
t0 = time.time()
while time.time() - t0 < 180:
    pump(1, .03)
    if w._results is not None and getattr(w._results, "_plan", None) is not None and w._stack.currentWidget() is not ap:
        break
pump(120, .02)
R = w._results
if hasattr(w, "_leave_destination"):
    try: w._leave_destination(None)
    except Exception: pass
pump(60, .02)
print("stack:", type(w._stack.currentWidget()).__name__, "plan:", len(R._plan.segments) if hasattr(R._plan, "segments") else R._plan)
if QUE == "duracion":
    CUT = QRect(0, 96, W, 850)                      # título → «Tu previa dura…»
    meta["rects"]["duracion"] = {"region": list(CUT.getRect())}
    orden = [15, 30, 60, 120]
    R._apply_duration_preset(60); pump(80, .012)

    def _dur(i):
        if i % 90 == 0:
            R._apply_duration_preset(orden[i // 90])
        step(1000 / 120); app.processEvents(); app.processEvents()
        return grab(w, CUT)
    frames("duracion", 360, _dur)
    rec("cargado", onda=R._waveform, p15=R._btn_p15, p30=R._btn_p30, p60=R._btn_p60, p120=R._btn_p120, tarjeta=R._card_duration)
    os._exit(0)
if QUE == "estado":
    for sec, nm in ((60, "03_p60"), (15, "03_p15"), (30, "03_p30"), (120, "03_p120")):
        R._apply_duration_preset(sec); pump(70, .012)
        save(grab(w), nm)
        pk = w.grab(QRect(*rect_of(R._waveform)))
    rec("cargado", onda=R._waveform, repro=R._player, p15=R._btn_p15, p30=R._btn_p30, p60=R._btn_p60, p120=R._btn_p120,
        sig=R._btn_next, tarjeta=R._card_duration)
    R._apply_duration_preset(60); pump(40, .012)
    an = R._analysis if hasattr(R, "_analysis") else None
    st_ = getattr(R, "_structure", None) or an
    meta["duracion"] = float(st_.duration)
    meta["secciones"] = [[float(x.start_time), float(x.end_time), str(x.type.value)] for x in st_.sections]
    meta["cortes"] = [[float(getattr(c, "start_sec", getattr(c, "start", 0))), float(getattr(c, "end_sec", getattr(c, "end", 0)))]
                      for c in R._plan.segments]

# ── 4 · exportar ───────────────────────────────────────────────────────────────────────────────
w.resize(W, 760)
R._apply_duration_preset(60); pump(60, .012)
R.go_step(3, animate=False); pump(60, .012)
save(grab(w), "04_exportar")
rec("exportar", generar=R._btn_generate, mp3=R._card_f_mp3)
bar = w._progress_bar
rec("exportar", barra=bar)
w._generate()
t0 = time.time(); k = 0
while time.time() - t0 < 240:
    pump(1, .03)
    if k == 0 and bar.isVisible() and bar.value() > 20:
        save(grab(w), "04b_generando"); k = 1
    if R._banner_ready.isVisible():
        break
w.resize(W, 1130)
pump(120, .02)
for _l in w.findChildren(QLabel):
    if str(HOME) in _l.text():
        _l.setText(_l.text().replace(str(HOME) + "/Music/Previas", "~/Música/Previas"))
from src.ui import toast as _toast
for t_ in w.findChildren(getattr(_toast, "Toast", QLabel)):
    if type(t_).__name__ == "Toast": t_.hide()
pump(10)
save(grab(w), "05_lista")
rec("lista", aviso=R._banner_ready, repro=R._player, onda=R._waveform, vinilo=R._player._vinyl)
if QUE == "lista":
    P_ = R._player; mp = P_._player
    print("sonando:", P_.is_playing(), P_._lbl_time.text())
    P_._on_state(type(mp.playbackState()).PlayingState)
    mp.blockSignals(True); P_._vu_timer.stop()
    import soundfile as sf
    tmp = sorted((HOME / ".cache" / "autopreviasdemo").glob("autoprevias_temp_*.wav"))[-1]
    y, sr = sf.read(str(tmp)); y = y if y.ndim > 1 else np.stack([y, y], 1)
    from src.ui import success_burst as _burst
    T0 = 6.0
    P_._on_position(int(T0 * 1000)); pump(40)
    _burst.play(w)

    def _li(i):
        t = T0 + i / 120
        P_._on_position(int(t * 1000))
        if i % 3 == 0:
            k = y[int(t * sr):int((t + .025) * sr)]
            P_._vu_meter.set_levels(float(np.abs(k[:, 0]).max()), float(np.abs(k[:, 1]).max()))
        step(1000 / 120); app.processEvents()
        return grab(w)
    frames("lista", 360, _li)
print("OK", flush=True)
os._exit(0)
