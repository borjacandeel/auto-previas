"""v7.2: onda viva (zoom fluido, latido, minuto del ratón, etiquetas sin pisarse), vinilo, duración real, comparar, cortes
animados, botones que se hunden, autoguardado, cambio de tema con relevo, carátulas en Recientes e icono con progreso."""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QColor, QEnterEvent, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton, QVBoxLayout, QWidget

from src import i18n

_app = QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _aislado(tmp_path, monkeypatch):
    monkeypatch.setattr("src.config.get_user_data_dir", lambda: tmp_path)
    (tmp_path / "cache").mkdir(exist_ok=True)
    monkeypatch.setattr("src.config.get_cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    i18n.set_language("es")
    yield
    i18n.set_language("es")


@pytest.fixture
def con_animaciones(monkeypatch):
    monkeypatch.delenv("AUTOPREVIAS_NO_ANIM", raising=False)
    monkeypatch.setenv("AUTOPREVIAS_FORCE_ANIM", "1")


def _pump(cond=lambda: False, secs=4.0):
    t0 = time.monotonic()
    while not cond() and time.monotonic() - t0 < secs:
        QApplication.processEvents()
        time.sleep(0.001)
    return cond()


def _analisis(dur=300.0, bpm=128.0):
    from src.analysis.structure import Section, SectionType as T, StructureAnalysis
    k = dur / 300.0
    marks = [(T.INTRO, 0, 30), (T.BUILDUP, 30, 45), (T.DROP, 45, 100), (T.BREAKDOWN, 100, 140), (T.BUILDUP, 140, 155),
             (T.DROP, 155, 210), (T.BREAKDOWN, 210, 230), (T.DROP, 230, 280), (T.OUTRO, 280, 300)]
    return StructureAnalysis(sections=[Section(type=t, start_time=a * k, end_time=b * k, energy=.8, fullness=.8)
                                       for t, a, b in marks], duration=dur, bpm=bpm)


def _panel(monkeypatch, edition="plus", dur=300.0):
    import src.ui.app as A
    monkeypatch.setattr(A, "get_edition", lambda: edition)
    p = A.ResultPanel()
    p._analysis = _analisis(dur)
    p._bpm = 128.0
    p._active_preset_sec = 120
    p._plan = p.plan_for_preset()
    wf = p._waveform
    wf._source_rms = np.abs(np.sin(np.linspace(0, 60, 1600))) * .8 + .1
    wf._source_dur, wf._source_sections = dur, p._analysis.sections
    wf._mode = "source"
    p._source_path = "/x/tema.wav"
    wf._draw_source_view()
    p._fill_plan(p._plan, animate=False)
    wf.update_plan_highlights(p._plan.segments)
    return p


# ── etiquetas de los cortes ──────────────────────────────────────────────────────────────────────────────────────────
def test_las_etiquetas_no_se_pisan_nunca():
    from src.ui.wave_live import place_labels
    import random
    rnd = random.Random(3)
    for _ in range(200):
        n = rnd.randint(1, 9)
        items = [(rnd.uniform(0, 900), [130, 74, 34]) for _ in range(n)]
        out = place_labels(items, 900, 3, 6)
        assert len(out) == n
        boxes = []
        for (c, widths), o in zip(items, out):
            if o is None:
                continue
            x, row, v = o
            a, b = x - widths[v] / 2, x + widths[v] / 2
            assert a >= -0.5 and b <= 900.5
            assert all(r != row or b <= u0 or a >= u1 for r, u0, u1 in boxes)
            boxes.append((row, a, b))
    assert place_labels([(450, [130, 74, 34])], 900, 3)[0] == (450, 0, 0)            # uno solo: en su sitio y entero
    assert sum(o is not None for o in place_labels([(450, [130, 74, 34])] * 4, 900, 3)) == 4


def test_etiquetas_en_un_tema_de_40_minutos(monkeypatch):
    p = _panel(monkeypatch, dur=2400.0)
    p.resize(1200, 900); p.show(); QApplication.processEvents()
    p._apply_cut_rows([(1200.0, 1240.0, 1), (1245.0, 1280.0, 2), (1290.0, 1310.0, 3)])          # tres cortes muy juntos
    wf = p._waveform
    wf._layout_cut_labels()
    vis = [b for b in wf._cut_badges if b.isVisible()]
    rects = [b.mapRectToScene(b.boundingRect()) for b in vis]
    assert len(vis) == 3
    for i in range(3):
        for j in range(i):
            assert not rects[i].adjusted(1, 1, -1, -1).intersects(rects[j])
    p.close()


def test_el_minuto_exacto_y_la_parte_al_pasar_el_raton(monkeypatch):
    from src.ui.wave_live import fmt_clock, fmt_len
    assert fmt_clock(222.54) == "3:42.5" and fmt_clock(3661) == "1:01:01.0" and fmt_len(121) == "2:01"
    p = _panel(monkeypatch)
    wf = p._waveform
    assert wf._section_at(60.0)[0] == "Drop"
    wf._hover.show_at(60.0)
    assert wf._hover.visible()
    wf._hover.hide()
    assert not wf._hover.visible()


def test_el_brillo_la_estela_y_el_latido_siguen_en_la_onda_al_cargar_un_tema(monkeypatch):
    """Hasta la 7.1 `clear()` los quitaba y solo volvía la línea: no se veían nunca con un tema cargado."""
    p = _panel(monkeypatch)
    wf = p._waveform
    for it in (wf._playhead_line, wf._playhead_glow, wf._playhead_trail, wf._beat_item, *wf._hover.items()):
        assert it.scene() is not None


# ── zoom ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_zoom_alrededor_del_raton_y_vuelta(monkeypatch):
    p = _panel(monkeypatch)
    wf = p._waveform
    wf._on_zoom_at(0.5, 100.0)
    x0, x1 = wf._plot.getViewBox().viewRange()[0]
    assert (x1 - x0) == pytest.approx(150, abs=1) and (100 - x0) / (x1 - x0) == pytest.approx(100 / 300, abs=0.01)
    assert wf.is_zoomed()
    wf.zoom_fit()
    assert not wf.is_zoomed()


def test_el_zoom_animado_usa_una_foto_y_la_quita(monkeypatch, con_animaciones):
    p = _panel(monkeypatch)
    p.resize(1200, 900); p.show(); QApplication.processEvents()
    wf = p._waveform
    wf._zoom_in_step()
    assert wf._wave_shot is not None and not wf._wave_fill.isVisible()
    assert _pump(lambda: wf._wave_shot is None) and wf._wave_fill.isVisible()
    x0, x1 = wf._plot.getViewBox().viewRange()[0]
    assert x1 - x0 == pytest.approx(180, abs=1)
    wf._zoom_in_step()
    wf.reset_zoom()                                          # a medias: tampoco deja la foto puesta
    assert wf._wave_shot is None and wf._wave_fill.isVisible()
    p.close()


# ── latido y vinilo ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_el_golpe_del_bombo_se_mide_por_trozos_igual_que_antes(tmp_path):
    import soundfile as sf
    from src.ui.player import PlayerWidget, kick_pulse
    sr = 8000
    t = np.arange(sr * 30) / sr
    ph = t % 0.5
    y = (np.sin(2 * np.pi * 55 * ph) * np.exp(-ph * 14) * .8).astype("float32")
    st = np.stack([y, y * .5], axis=1)
    f = tmp_path / "k.wav"
    sf.write(f, st, sr, subtype="FLOAT")
    w = PlayerWidget()
    pl, pr = w._compute_vu_profile(str(f))
    hop = int(sr / 50)
    n = len(y) // hop
    assert np.allclose(pl, np.abs(st[:n * hop, 0].reshape(n, hop)).max(axis=1), atol=1e-6)
    assert np.allclose(pr, np.abs(st[:n * hop, 1].reshape(n, hop)).max(axis=1), atol=1e-6)
    w._source_path = w._current_path = str(f)
    assert w.pulse_at(10.02) > 0.6 and w.pulse_at(10.45) < 0.25                # en el golpe, y justo antes del siguiente
    assert w.pulse_at(-1) == 0 and w.pulse_at(9999) == 0
    assert not kick_pulse(np.full(200, .5)).any()                              # un bajo continuo no late


def test_el_vinilo_coge_velocidad_y_frena(tmp_path, con_animaciones):
    from src.ui.vinyl import DEG_PER_SEC, VinylDisc
    img = QImage(60, 40, QImage.Format_RGB32); img.fill(QColor(20, 200, 90))
    f = tmp_path / "c.png"; img.save(str(f))
    d = VinylDisc(); d.show()
    assert d.set_cover(str(f)) and d.has_cover() and not d.set_cover(str(f))
    c = d.grab().toImage().scaled(78, 78).pixelColor(39, 52)
    assert c.green() > 120 and c.red() < 120                                    # la carátula está en la etiqueta
    d.set_playing(True)
    assert _pump(lambda: d.speed > DEG_PER_SEC * .5) and d.angle > 0
    d.set_playing(False)
    assert _pump(lambda: d.speed == 0.0)
    assert d.set_cover(None) and not d.has_cover()
    d.close()


# ── duración real ────────────────────────────────────────────────────────────────────────────────────────────────────
def test_sin_drops_en_un_tema_largo_tambien_se_respeta_la_duracion():
    from src.analysis.segments import build_preview_plan
    from src.analysis.structure import Section, SectionType as T, StructureAnalysis
    secs = [Section(type=T.BREAKDOWN, start_time=i * 300, end_time=(i + 1) * 300, energy=.5) for i in range(8)]
    for goal in (60.0, 120.0):
        plan = build_preview_plan(StructureAnalysis(sections=secs, duration=2400, bpm=126), target_duration_sec=goal)
        assert plan.estimated_duration_after_stretch <= goal + 0.5


def test_medidor_y_ajustar_en_un_tema_de_40_minutos(monkeypatch):
    p = _panel(monkeypatch, dur=2400.0)
    p.show(); QApplication.processEvents()
    assert p._btn_p120.isChecked() and p._btn_fit_dur.isHidden() and "Tu previa dura" in p._lbl_dur_real.text()
    rows = p._cut_rows()
    largos = [(a, min(2400.0, a + 150.0), c) for a, _b, c in rows]
    p._apply_cut_rows(largos)                                                  # arrastrar un poco en 40 min es muchísimo
    assert p._plan.estimated_duration_after_stretch > 200
    assert not p._btn_p120.isChecked() and not p._btn_fit_dur.isHidden() and "se pasa" in p._lbl_dur_real.text()
    p._btn_fit_dur.click()
    est = p._plan.estimated_duration_after_stretch
    assert 112 <= est <= 120.5
    assert [r[0] for r in p._cut_rows()] == pytest.approx([r[0] for r in largos], abs=0.11)     # nadie se mueve de sitio
    assert [r[2] for r in p._cut_rows()] == [r[2] for r in largos]
    assert p._btn_p120.isChecked() and p._btn_fit_dur.isHidden()
    p.close()


def test_recalcular_respeta_la_duracion_elegida(monkeypatch):
    p = _panel(monkeypatch, dur=600.0)
    p._apply_duration_preset(60)
    p._on_reset_cuts_clicked()                                                 # antes volvía a 2 min con «60 s» marcado
    assert p._plan.estimated_duration_after_stretch <= 61
    p.close()


def test_el_editor_de_cortes_se_ve_al_abrir_retocar(monkeypatch):
    p = _panel(monkeypatch)
    p.show(); QApplication.processEvents()
    p._chk_advanced.setChecked(True)
    QApplication.processEvents()
    assert p._tbl_cuts.isVisible()
    p._chk_advanced.setChecked(False)
    assert not p._tbl_cuts.isVisible()
    p.close()


def test_la_duracion_que_se_ensena_es_la_que_sale(tmp_path):
    """La cuenta rápida tiene que dar lo mismo que generar la previa de verdad (antes: «2 min» salía de 2:10)."""
    import soundfile as sf
    from src.analysis.bpm import BeatGrid
    from src.analysis.segments import PreviewPlan, PreviewSegment
    from src.analysis.structure import Section, SectionType as T
    from src.engine import duration as D
    from src.engine.export import build_preview_audio
    f = tmp_path / "t.wav"
    sf.write(f, np.random.default_rng(1).normal(0, .1, (44100 * 60, 2)).astype("f4"), 44100)
    grid = BeatGrid(bpm=150.0, beat_times=np.arange(0, 60, .4), beat_frames=np.arange(150), sr=22050, hop_length=512)
    ev = [{"time_sec": 5, "bpm_delta": 8, "duration_sec": 10, "transition_sec": 3, "style": "surge"}]
    for cfg, seed, spans in ((dict(tempo_max_pct=3.0), 7, [(5, 20), (30, 45), (45, 50)]),
                             (dict(tempo_max_pct=10.0, start_spin_sec=3.0, end_mode="original"), 99, [(40, 55), (5, 20.5)]),
                             (dict(tempo_max_pct=6.0, speed_mode="keylock"), 4, [(5, 30)]),
                             (dict(tempo_max_pct=3.0, tempo_mode="manual", tempo_events=ev), 0, [(5, 30)])):
        plan = PreviewPlan(segments=[PreviewSegment(section=Section(type=T.DROP, start_time=a, end_time=b),
                                                    trimmed_start=0, trimmed_end=b - a) for a, b in spans])
        y, sr, _ = build_preview_audio(str(f), plan, grid, dict(cfg, studio_mastering=False), seed=seed)
        assert D.plan_seconds(plan, cfg, 150.0, seed) == pytest.approx(y.shape[1] / sr, abs=0.08)
        assert D.output_seconds(D.raw_for(60, cfg, 150.0, seed), cfg, 150.0, seed, 2) == pytest.approx(60, abs=0.05)


def test_dos_minutos_son_dos_minutos_en_compases_enteros(monkeypatch):
    p = _panel(monkeypatch)
    bar = 4 * 60 / 128.0
    for goal in (60, 120):
        p._apply_duration_preset(goal)
        assert goal - 3 <= p._plan.estimated_duration_after_stretch <= goal + 0.1
        assert all(abs(s.duration / bar - round(s.duration / bar)) < 0.06 for s in p._plan.segments)
    antes = p._plan.estimated_duration_after_stretch
    p._set_start_mode("original"); p._set_end_mode("original")                  # sin vinilo la previa es ~5 s más corta
    assert p._plan.estimated_duration_after_stretch == pytest.approx(antes - 5.0, abs=0.3)
    p.set_bpm_var_pct(10.0)
    assert p._plan.estimated_duration_after_stretch < antes - 7
    p.close()


# ── cortes animados ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_cortes_que_crecen_se_deshacen_y_filas_que_se_deslizan(monkeypatch, con_animaciones):
    from src.ui import motion
    p = _panel(monkeypatch)
    p.resize(1200, 1400); p.show()
    p._chk_advanced.setChecked(True)
    _pump(secs=0.4)
    vp, tb = p._waveform._plot.viewport(), p._tbl_cuts.viewport()
    n = len(p._plan.segments)
    p.quick_add_cut()
    assert len(p._plan.segments) == n + 1 and vp.findChildren(motion.CutGrow)
    p._remove_cut(0)
    assert len(p._plan.segments) == n and vp.findChildren(motion.CutDissolve) and tb.findChildren(motion.RowShift)
    ids = [r[2] for r in p._cut_rows()]
    p._move_cut(0, 1)
    assert [r[2] for r in p._cut_rows()][:2] == ids[:2][::-1] and tb.findChildren(motion.RowShift)
    p.close()


# ── comparar ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_mapa_de_tiempos_entre_previa_y_original():
    from src.ui.compare import map_time
    segs = [(100, 140), (10, 30), (200, 260)]                                   # 120 s de tema en 60 s de previa
    assert map_time(segs, 60, 5, False) == pytest.approx(110)
    assert map_time(segs, 60, 25, False) == pytest.approx(20)
    for t in (0.0, 7.0, 19.9, 24.0, 45.0, 59.0):                                # ida y vuelta
        assert map_time(segs, 60, map_time(segs, 60, t, False), True) == pytest.approx(t, abs=1e-6)
    assert map_time(segs, 60, 190, True) == pytest.approx(30)                   # no está en la previa: el corte más cercano
    assert map_time([], 60, 12, True) == 12


def test_comparar_salta_al_mismo_momento_y_no_vale_la_previa_de_otro_tema(monkeypatch, tmp_path):
    import soundfile as sf
    a, b, c = (tmp_path / n for n in ("a.wav", "prev.wav", "otro.wav"))
    for f in (a, b, c):
        sf.write(f, np.zeros(8000), 8000)
    p = _panel(monkeypatch)
    pl = p._player
    pl.set_source_track(str(a))
    assert not pl._btn_compare.isEnabled()
    p.on_export_done([str(b)], 1)
    assert pl._btn_compare.isEnabled() and pl.is_playing_preview()
    p._ab_segs, p._ab_dur = [(100.0, 160.0), (10.0, 70.0)], 60.0
    monkeypatch.setattr(pl, "get_position_seconds", lambda: 40.0)
    p.compare_ab()
    assert not pl.is_playing_preview() and pl._pending_seek == pytest.approx(30.0)
    pl.set_source_track(str(c))
    assert not pl._btn_compare.isEnabled() and pl._preview_path == ""
    p.close()


def test_el_aviso_de_previa_lista_nunca_ensena_el_archivo_temporal(monkeypatch, tmp_path):
    import soundfile as sf
    p = _panel(monkeypatch, "basic")
    mp3, tmp = tmp_path / "PREVIA - Tema.mp3", tmp_path / "autoprevias_temp_77.wav"
    mp3.write_bytes(b"x")
    sf.write(tmp, np.zeros(8000), 8000)
    p.on_export_done([str(tmp), str(mp3)], 1)
    assert "PREVIA - Tema.mp3" in p._lbl_ready.text() and "temp" not in p._lbl_ready.text()
    p.close()


# ── botones ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_los_botones_se_hunden_y_vuelven(con_animaciones):
    from src.ui import anim, theme5
    fx = anim.ButtonFx(_app)
    _app.installEventFilter(fx)
    try:
        w = QWidget(); lay = QVBoxLayout(w)
        b, card = QPushButton("Generar"), theme5.ClickCard()
        b.setFixedSize(180, 40); card.setFixedSize(180, 60)
        b.setStyleSheet("background: #ff0000; border: none;")
        lay.addWidget(b); lay.addWidget(card)
        w.show(); QApplication.processEvents()
        QApplication.sendEvent(b, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5)))
        for x in (b, card):
            QTest.mousePress(x, Qt.LeftButton, Qt.NoModifier, QPoint(20, 20))
            assert _pump(lambda: isinstance(x.graphicsEffect(), anim.PressGlow) and x.graphicsEffect().press() > .99)
        img = w.grab().toImage()
        o = b.mapTo(w, QPoint(0, 0))
        assert img.pixelColor(o.x() + 90, o.y() + 6).red() > 200                                # sigue dibujado…
        assert img.pixelColor(o.x() + 1, o.y() + 20) != QColor(255, 0, 0)                       # …pero más pequeño
        assert img.pixelColor(card.x() + 90, card.y() + 30) != img.pixelColor(2, 2)             # la tarjeta no desaparece
        for x in (b, card):
            QTest.mouseRelease(x, Qt.LeftButton, Qt.NoModifier, QPoint(20, 20))
        assert _pump(lambda: b.graphicsEffect() is None or abs(b.graphicsEffect().press()) < .001)
        assert _pump(lambda: card.graphicsEffect() is None)
        w.close()
    finally:
        _app.removeEventFilter(fx)


# ── autoguardado ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _ventana(monkeypatch, tmp_path):
    import soundfile as sf
    import src.ui.app as A
    from src.analysis.bpm import BeatGrid
    from src.analysis.key import KeyResult
    monkeypatch.setattr(A, "get_edition", lambda: "plus")
    f = tmp_path / "Mi Tema.wav"
    sf.write(f, np.random.default_rng(1).normal(0, .1, 8000 * 300).astype("float32"), 8000)
    w = A.MainWindow()
    w._current_file = str(f)
    an = _analisis()
    bt = np.arange(0, 300, 60 / 128.0)
    grid = BeatGrid(bpm=128.0, beat_times=bt, beat_frames=(bt * 43).astype(int), sr=22050, hop_length=512)
    w._on_analysis_done(an, w._results.plan_for_preset(an, 120), grid, 128.0, 300.0, KeyResult("A", "minor", "Am", "8A", .9))
    return w, f


def test_autoguardado_lo_devuelve_todo_sin_analizar(monkeypatch, tmp_path):
    from src import autosave
    w, f = _ventana(monkeypatch, tmp_path)
    r = w._results
    r._apply_cut_rows([(150.0, 190.5, 2), (40.0, 80.0, 1)])
    r._waveform.set_fx_events([{"type": "flanger", "start": 50.0, "duration": 6.0, "intensity": .5}], emit=True)
    fx = r._waveform.fx_events()
    r._spin_seed.setValue(77)
    r._chk_flac.setChecked(True)
    assert w.autosave_now()
    antes = autosave.autosave_file().read_text(encoding="utf-8")
    assert w.autosave_now() and autosave.autosave_file().read_text(encoding="utf-8") == antes         # sin cambios no escribe
    assert "license" not in antes.lower() and "@" not in json.dumps(json.loads(antes).get("settings", {}).get("signature", {}))
    # el análisis vuelve idéntico
    an, grid, bpm, dur, key = autosave.unpack_analysis(json.loads(antes)["analysis"])
    assert an == r._analysis and bpm == 128.0 and dur == 300.0 and key.camelot == "8A"
    assert np.array_equal(grid.beat_times, w._beat_grid.beat_times)

    import src.ui.app as A
    w2 = A.MainWindow()
    monkeypatch.setattr(w2, "_load_file", lambda *_a: pytest.fail("no debe volver a analizar"))
    assert w2.resume_autosave()
    r2 = w2._results
    assert [(round(g.source_start, 1), round(g.source_end, 1), g.cut_id) for g in r2._plan.segments] == [(150.0, 190.5, 2), (40.0, 80.0, 1)]
    assert r2.get_seed() == 77 and r2._chk_flac.isChecked() and w2._current_file == str(f)
    assert r2._waveform.fx_events() == fx
    w.close(); w2.close()


def _borrar(f, secs=15.0):
    """Windows no deja borrar un archivo abierto: la onda y el vúmetro aún pueden estar leyéndolo en segundo plano."""
    def _ya():
        try:
            f.unlink(missing_ok=True)
        except PermissionError:
            return False
        return True
    assert _pump(_ya, secs)


def test_si_el_audio_ha_cambiado_se_analiza_otra_vez(monkeypatch, tmp_path):
    from src import autosave
    w, f = _ventana(monkeypatch, tmp_path)
    assert w.autosave_now()
    f.write_bytes(f.read_bytes() + b"1234")
    pedidos = []
    monkeypatch.setattr(w, "_load_file", pedidos.append)
    assert w.resume_autosave() and pedidos == [str(f)] and w._pending_project["settings"]["cuts"]
    _borrar(f)
    assert autosave.load() is None and not w.resume_autosave()
    w._pending_project = None
    w.close()


def test_seguir_con_recupera_el_trabajo(monkeypatch, tmp_path):
    from src.config import add_recent_file, load
    w, f = _ventana(monkeypatch, tmp_path)
    add_recent_file(str(f), load())
    dz = w._drop_zone
    a, b = [], []
    dz.file_dropped.disconnect(); dz.resume_requested.disconnect()
    dz.file_dropped.connect(a.append); dz.resume_requested.connect(lambda: b.append(1))
    dz._continue_last()
    assert len(a) == 1 and not b                                                                # sin autoguardado: como siempre
    assert w.autosave_now()
    dz._continue_last()
    assert len(a) == 1 and b == [1]
    w.close()


def test_se_sabe_si_la_app_se_cerro_de_golpe(monkeypatch):
    from src import autosave
    assert autosave.begin_session() is False
    assert autosave.begin_session() is False                                                    # sigue abierta (nuestro propio proceso)
    autosave.end_session()
    assert not autosave.lock_file().exists()
    autosave.lock_file().write_text("999999999")                                                # un proceso que ya no existe
    assert autosave.begin_session() is True
    autosave.lock_file().write_text("1234567")
    autosave.end_session()                                                                      # el apunte de otro no se toca
    assert autosave.lock_file().exists()


def test_reabrir_proyecto_conserva_los_cortes(monkeypatch):
    p = _panel(monkeypatch)
    st = {"state": p.get_state(True, True, events=True), "cuts": [[60.0, 95.0, 3], [10.0, 40.0, 1]]}
    p.restore_project(st, 5)
    assert [(g.source_start, g.source_end, g.cut_id) for g in p._plan.segments] == [(60.0, 95.0, 3), (10.0, 40.0, 1)]
    p.close()


def test_la_caratula_de_un_tema_no_pasa_al_siguiente(monkeypatch, tmp_path):
    w, f = _ventana(monkeypatch, tmp_path)
    cov = tmp_path / "session_embedded_cover_abc.jpg"
    QImage(20, 20, QImage.Format_RGB32).save(str(cov))
    mia = tmp_path / "mi_caratula.jpg"
    QImage(20, 20, QImage.Format_RGB32).save(str(mia))
    import src.ui.app as A

    class _W:
        def __init__(self, *a, **k): raise RuntimeError("no hace falta analizar")
    monkeypatch.setattr(A, "AnalysisWorker", _W)
    for puesta, queda in ((cov, ""), (mia, str(mia))):
        w._cfg["cover_path"], w._cfg["session_cover_path"] = str(puesta), str(cov)
        with pytest.raises(RuntimeError):
            w._load_file(str(f))
        assert w._cfg["cover_path"] == queda and w._cfg["session_cover_path"] == ""
    w.close()


# ── cambio de tema ───────────────────────────────────────────────────────────────────────────────────────────────────
def test_relevo_al_cambiar_de_tema(monkeypatch, tmp_path, con_animaciones):
    from src import themes
    from src.ui import theme_switch as ts
    w, f = _ventana(monkeypatch, tmp_path)
    w.resize(1000, 700); w.show(); QApplication.processEvents()
    w._results._apply_cut_rows([(150.0, 190.0, 2)])
    lanzado, cerrado = [], []
    monkeypatch.setattr(themes, "restart_application", lambda extra=None: lanzado.append(extra) or True)
    monkeypatch.setattr(QApplication, "quit", staticmethod(lambda: cerrado.append(1)))
    ts.start(w, "light", QPoint(300, 200))
    assert _pump(lambda: bool(lanzado)) and lanzado == [[ts.ARG]]
    d = ts.read_handoff()
    assert d["project"] and d["theme"] == "light" and d["geometry"][2:] == [1000, 700]
    c = w.grab().toImage().pixelColor(5, 5)
    assert c.lightness() > 200                                                                  # tapada con el color del tema nuevo
    import src.ui.app as A
    w2 = A.MainWindow()
    listo = []
    ts.finish(w2, d, on_done=lambda: listo.append(1))
    assert _pump(lambda: bool(listo), 8) and _pump(lambda: bool(cerrado))
    assert not ts.handoff_file().exists() and w2._stack.currentIndex() == 2
    assert [(g.source_start, g.source_end) for g in w2._results._plan.segments] == [(150.0, 190.0)]
    w._theme_poll.stop(); w.close(); w2.close()


def test_un_relevo_viejo_no_vale():
    from src.ui import theme_switch as ts
    ts.handoff_file().write_text(json.dumps({"ts": time.time() - 300, "project": True}))
    assert ts.read_handoff() is None
    ts.clear_handoff()
    assert ts.read_handoff() is None


def test_reiniciar_pasa_el_argumento(monkeypatch):
    from src import themes
    lanzados = []
    monkeypatch.setattr("subprocess.Popen", lambda args, **kw: lanzados.append(args))
    monkeypatch.setattr(sys, "platform", "linux")
    assert themes.restart_application(["--theme-switch"]) and lanzados[0][-1] == "--theme-switch"
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(sys, "executable", "/Applications/AutoPrevias Plus.app/Contents/MacOS/AutoPrevias")
    assert themes.restart_application(["--theme-switch"])
    assert lanzados[1] == ["open", "-n", "/Applications/AutoPrevias Plus.app", "--args", "--theme-switch"]


# ── Recientes con carátula ───────────────────────────────────────────────────────────────────────────────────────────
def test_miniaturas_de_recientes(tmp_path):
    import subprocess
    import soundfile as sf
    from src.config import get_ffmpeg_path
    from src.ui import cover_thumbs as ct
    from src.ui.history_dialog import HistoryDialog
    ff = get_ffmpeg_path()
    if not ff:
        pytest.skip("sin ffmpeg")
    wav, mp3, png = tmp_path / "t.wav", tmp_path / "p.mp3", tmp_path / "c.png"
    sf.write(wav, np.zeros(16000), 16000)
    img = QImage(300, 200, QImage.Format_RGB32); img.fill(QColor(20, 90, 220)); img.save(str(png))
    subprocess.run([ff, "-v", "error", "-y", "-i", str(wav), "-i", str(png), "-map", "0:a", "-map", "1:v", "-c:v", "mjpeg",
                    "-id3v2_version", "3", "-disposition:v", "attached_pic", str(mp3)], check=True, stdin=subprocess.DEVNULL)
    t = ct.thumb(str(mp3))
    assert t.width() == t.height() == ct.SIZE and t.pixelColor(40, 40).blue() > 180
    assert ct.thumb(str(wav)) is None and ct.cache_path(str(wav)).stat().st_size == 0           # se recuerda que no tiene
    assert ct.thumb(str(tmp_path / "nada.mp3")) is None
    d = HistoryDialog(plus=True, entries=[{"id": "a", "ts": "2026-12-21T10:07:30", "title": "t", "files": [str(mp3)],
                                           "existing_files": [str(mp3)], "exists": True}], recent_tracks=[str(mp3), str(wav)])
    assert d._table.item(0, 0).text() == "2026-12-21  10:07"
    disco = d._thumb_icon(None).pixmap(44, 44).toImage()
    assert _pump(lambda: d._table.item(0, 1).icon().pixmap(44, 44).toImage() != disco
                 and d._list.item(0).icon().pixmap(44, 44).toImage() != disco)
    assert d._list.item(1).icon().pixmap(44, 44).toImage() == disco
    d.done(0)
    assert d._thumbs is None


# ── progreso en el icono de la app ───────────────────────────────────────────────────────────────────────────────────
def test_progreso_en_el_icono(monkeypatch):
    from src.ui import taskbar
    vistos = []
    monkeypatch.setattr(taskbar, "_last", None)
    monkeypatch.setattr(taskbar, "_failed", False)
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(taskbar, "_mac_badge", lambda t: vistos.append(t) or True)
    for p in (0, None, 12, 12, 45, 100, 100, 0):
        taskbar.set_progress(None, p)
    assert vistos == ["12%", "45%", ""]

    def _falla(_t):
        vistos.append("x")
        raise OSError
    monkeypatch.setattr(taskbar, "_mac_badge", _falla)
    assert not taskbar.set_progress(None, 5) and not taskbar.set_progress(None, 6)
    assert vistos.count("x") == 1                                                               # no insiste si el sistema no puede


@pytest.mark.skipif(sys.platform not in ("darwin", "win32"), reason="solo Mac y Windows")
def test_progreso_en_el_icono_de_verdad(monkeypatch):
    from src.ui import taskbar
    monkeypatch.setattr(taskbar, "_last", None)
    monkeypatch.setattr(taskbar, "_failed", False)
    w = QWidget(); w.show()
    taskbar.set_progress(w, 40)                                                                 # no debe cerrar la app
    taskbar.set_progress(w, None)
    w.close()


# ── idioma en caliente ───────────────────────────────────────────────────────────────────────────────────────────────
def test_al_cambiar_de_idioma_tambien_cambia_lo_dibujado_en_la_onda(monkeypatch):
    p = _panel(monkeypatch)
    p.show(); QApplication.processEvents()
    i18n.set_language("en")
    p.refresh_language()
    wf = p._waveform
    assert "Cut 1" in wf._badge_txt[0][0] and "START" in wf._edge_labels[0][0].toHtml()
    legend = " ".join(wf._legend_row.itemAt(i).widget().text() for i in range(wf._legend_row.count())
                      if hasattr(wf._legend_row.itemAt(i).widget(), "text"))
    i18n.translate_tree(p)
    assert "Build-up" in legend and "Subida" not in legend
    assert p._lbl_dur_real.text().startswith("Your preview lasts") and "keeping" not in p._btn_fit_dur.text()
    assert p._btn_fit_dur.toolTip().startswith("Shortens")
    assert p._btn_adv.text().startswith("▸ Advanced")
    p.close()
