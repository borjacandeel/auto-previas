"""v7.0.0: pantalla de análisis con % real, Carbón Neón, iconos propios, Inter, sombras, onda degradada y «¡lista!»."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication, QPushButton, QWidget

from src import themes

_app = QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _aislado(tmp_path, monkeypatch):
    monkeypatch.setattr("src.config.get_user_data_dir", lambda: tmp_path)
    (tmp_path / "cache").mkdir(exist_ok=True)
    monkeypatch.setattr("src.config.get_cache_dir", lambda: tmp_path / "cache")
    yield
    themes.uninstall()


# ── porcentaje real ──────────────────────────────────────────────────────────────────────────────────
def test_el_porcentaje_avanza_por_tiempo_sin_saltos_ni_pasarse_del_hito():
    from src.ui.analysis_stage import ProgressModel
    m = ProgressModel(0.0)
    m.on_stage(0, 20, 2.0, 0.0)
    vals, t = [], 0.0
    while t < 6.0:                                    # el paso tarda el triple de lo esperado
        t += 1 / 120
        vals.append(m.step(t))
    assert all(b >= a for a, b in zip(vals, vals[1:]))                 # nunca va hacia atrás
    assert max(vals) < 20.0                                               # nunca se pasa del siguiente hito
    assert max(b - a for a, b in zip(vals, vals[1:])) < 1.0              # sin saltos de golpe a 120 fps
    m.on_stage(20, 60, 3.0, t)
    m.on_stage(10, 30, 1.0, t)                         # un hito «viejo» no hace retroceder
    assert m.seg[0] >= 20
    m.on_stage(100, 100, 0, t)
    while m.full_at is None and t < 20:
        t += 1 / 120
        m.step(t)
    assert m.shown == 100.0 and m.full_at is not None


def test_eta_reparte_por_tiempo_aprende_y_el_primer_analisis_cuenta_el_arranque(tmp_path):
    from src.analysis import eta as E
    wav = tmp_path / "x.wav"
    wav.write_bytes(b"\0" * (44100 * 4 * 60))          # ~1 min de WAV
    E._warm = False
    e = E.AnalysisEta(str(wav))
    assert e.cold and e.expected("load") > E.DEFAULTS["load_base"] + E.DEFAULTS["load_cold"] * 0.99
    a, b, exp = e.begin("load", now=0.0)
    assert a == 0.0 and 0 < b < 99 and exp > 0
    e.end("load", now=3.0)
    e.set_minutes(2.0)
    rng = [e.begin(s, now=3.0) for s in ("bpm",)]
    assert rng[0][0] == pytest.approx(b) and rng[0][1] < 99.0
    e.end("bpm", now=6.0)
    for s in ("struct", "plan"):
        e.begin(s, now=6.0)
        e.end(s, now=7.0)
    assert e.pct == pytest.approx(99.0)
    rates = e.learn()
    assert E.load_rates()["bpm_per_min"] == pytest.approx(rates["bpm_per_min"], rel=1e-3)
    assert E._warm is True and not E.AnalysisEta(str(wav)).cold
    E._warm = False


def test_la_pantalla_de_analisis_se_pinta_y_termina(monkeypatch):
    from src.ui.analysis_stage import AnalysisStage
    st = AnalysisStage()
    st.start("Tema.wav", live=False)
    st.set_stage(3, 40, 2.0, "Cargando audio…")
    st.set_envelope([0.2, 0.8, 0.5] * 40)
    st.set_facts({"bpm": 128.0, "camelot": "8A", "key": "Am"})
    st.set_progress(55, "Detectando secciones y drops…")
    for t in (0.0, 0.5, 2.0):
        img = st.render(t, dpr=1.0)
        assert not img.isNull() and img.width() > 100
    llamado = []
    st.finish(lambda: llamado.append(1))                 # sin animaciones: al momento
    assert llamado == [1] and st.percent == 100
    st.deleteLater()


# ── Carbón Neón ──────────────────────────────────────────────────────────────────────────────────────
def test_carbon_neon_es_el_aspecto_por_defecto_negro_con_bordes_rojo_oscuro_y_esquinas_redondas():
    assert themes.DEFAULT_THEME == "carbon" and themes.theme_keys()[0] == "carbon"
    assert themes.get(None).key == "carbon" and themes.current() == themes.BASE_THEME
    assert themes.transform_hex("#0a0b0e", "carbon") == "#000000"                    # fondo: negro puro
    r, g, b = themes._hex_to_rgb(themes.transform_hex("#232733", "carbon"))        # borde → rojo muy oscuro
    assert r > g + 15 and r > b and r < 110
    assert themes.transform_hex("#ff1e38", "carbon") == "#ff1e38"                   # el carmesí de la marca no cambia
    css = themes.transform_css("QFrame { border-radius: 10px; border-top-left-radius: 4px; border: 1px solid #232733; }", "carbon")
    assert "border-radius: 16px" in css and "border-top-left-radius: 6.4px" in css
    assert themes.transform_css("QFrame { border-radius: 999px; }", "carbon").count("999px") == 1
    assert themes.radius(10, "carbon") == pytest.approx(16) and themes.radius(10, "original") == 10
    # «seleccionado» (fondo rojo oscuro con borde carmesí) se sigue distinguiendo de un borde normal
    sel = themes._hex_to_rgb(themes.transform_hex("#ff1e38", "carbon"))
    normal = themes._hex_to_rgb(themes.transform_hex("#232733", "carbon"))
    assert sum(sel) - sum(normal) > 150


# ── iconos propios ───────────────────────────────────────────────────────────────────────────────────
def test_los_emojis_de_los_botones_pasan_a_iconos_propios_y_las_traducciones_siguen():
    from src.ui import icons
    root = QWidget()
    b = QPushButton("🧰 Herramientas  ▾", root)
    solo = QPushButton("▶", root)
    normal = QPushButton("Generar", root)
    assert icons.iconize_tree(root) == 2
    assert b.text() == "🧰 Herramientas  ▾" and not b.icon().isNull()            # text() sigue dando el completo
    assert QPushButton.text(b) == "Herramientas  ▾"                              # lo que se VE, sin emoji
    solo.setText("⏸")
    assert solo.text() == "⏸" and QPushButton.text(solo) == "" and solo.__dict__["_ap_icon"] == "pause"
    solo.setText("Sin icono")
    assert solo.icon().isNull() and QPushButton.text(solo) == "Sin icono"
    assert normal.icon().isNull()
    for name in set(icons.EMOJI_ICONS.values()):
        pm = icons.pixmap(name, QPushButton().palette().buttonText().color(), 16, 1.0)
        img = pm.toImage()
        assert any(img.pixelColor(x, y).alpha() > 0 for x in range(16) for y in range(16)), name
    root.deleteLater()


def test_inter_esta_incluida_con_todos_los_pesos():
    from PySide6.QtGui import QFontDatabase
    from src.ui import fonts
    assert fonts.ensure() and fonts.family() == "Inter"
    estilos = set(QFontDatabase.styles("Inter"))
    assert {"Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"} <= estilos
    assert fonts.css_stack().startswith("'Inter'")


def test_sombra_suave_bajo_las_tarjetas_sin_efectos_graficos():
    from src.ui import theme5
    host = QWidget()
    host.resize(400, 300)
    c = theme5.card()
    c.setParent(host)
    c.setGeometry(40, 40, 200, 120)
    host.show()
    QApplication.processEvents()
    assert c.graphicsEffect() is None
    painter = host.__dict__.get("_ap_shadow_painter")
    assert painter is not None and any(ref() is c for ref, _r in painter.cards)
    img = host.grab().toImage()
    assert not img.isNull()
    host.close()
    host.deleteLater()


def test_onda_con_degradado_carmesi():
    from PySide6.QtCore import Qt
    from src.ui.waveform import WaveformWidget
    br = WaveformWidget._wave_gradient_brush((255, 30, 56))
    assert br.style() == Qt.LinearGradientPattern
    stops = br.gradient().stops()
    assert stops[0][1].alpha() > stops[2][1].alpha()          # brillante en los picos, tenue en el centro


def test_animacion_de_previa_lista():
    from src.ui import success_burst as sb
    imgs = [sb.render(t, size=160, dpr=1.0) for t in (0.05, 0.3, 0.6, sb.DURATION)]
    centro = [im.pixelColor(80, 80) for im in imgs]
    assert centro[2].red() > 150                                # disco carmesí con el ✓
    assert centro[3].red() < 20                                 # al final ya no queda nada
    host = QWidget()
    host.resize(500, 400)
    assert sb.play(host) is None                                # sin animaciones (pruebas) o ventana oculta: no hace nada
    host.deleteLater()


def test_las_tarjetas_de_tema_no_se_montan_unas_encima_de_otras(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    from src.ui.about import LicenseDialog
    d = LicenseDialog("7.0.0", "plus")
    d.show()
    QApplication.processEvents()
    rects = [t.geometry() for t in d._theme_tiles.values()]
    assert len(rects) == 4
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert not a.intersects(b)
    d.close()
    d.deleteLater()
