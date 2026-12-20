"""Animaciones a ≥120 fps (reloj propio), apertura con motion graphics y panel de resultados perezoso."""
import time

import pytest
from PySide6.QtCore import QPropertyAnimation, QObject, Property, QElapsedTimer
from PySide6.QtWidgets import QApplication, QWidget

from src import i18n
from src.ui import frameclock as fc
from src.ui import intro

_app = QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _aislado(tmp_path, monkeypatch):
    monkeypatch.setattr("src.config.get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr("src.config.get_cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    i18n.set_language("es")
    yield


def _pump_until(cond, secs=5.0):
    t = QElapsedTimer(); t.start()
    while not cond() and t.elapsed() < secs * 1000:
        QApplication.processEvents()
        time.sleep(0.0005)
    return cond()


class _Box(QObject):
    def __init__(self):
        super().__init__()
        self._v = 0.0
        self.values = []

    def _get(self):
        return self._v

    def _set(self, v):
        self._v = v
        self.values.append(v)

    v = Property(float, _get, _set)


def test_intervalo_del_reloj_es_de_al_menos_120_hz(monkeypatch):
    monkeypatch.delenv("AUTOPREVIAS_FPS", raising=False)
    assert fc.target_hz() >= 120
    assert fc.interval_ms() <= 8
    assert fc.interval_ms(240) <= 4


def test_animacion_qt_avanza_a_120_fps_y_termina_igual():
    box = _Box()
    an = QPropertyAnimation(box, b"v")
    an.setDuration(400); an.setStartValue(0.0); an.setEndValue(1.0)
    done = []
    an.finished.connect(lambda: done.append(1))
    fc.run(an)
    assert _pump_until(lambda: bool(done), 5)
    assert box._v == pytest.approx(1.0)
    # 400 ms a 60 fps darían ~24 pasos; con el reloj propio debe haber muchos más (margen para un CI lento).
    assert len(box.values) >= 30
    assert _pump_until(lambda: not fc.clock().active(), 2)


def test_suscripcion_se_libera_con_su_dueno():
    owner = QWidget()
    ticks = []
    fc.clock().subscribe(lambda ms: ticks.append(ms), owner)
    assert _pump_until(lambda: len(ticks) >= 3, 3)
    import shiboken6
    shiboken6.delete(owner)                         # deleteLater no destruye fuera de un bucle de eventos
    QApplication.processEvents()
    n = len(ticks)
    _pump_until(lambda: False, 0.1)
    assert len(ticks) == n
    assert _pump_until(lambda: not fc.clock().active(), 2)


@pytest.mark.parametrize("edition", ["plus", "basic", "demo"])
def test_apertura_se_pinta_igual_y_termina_limpia(edition):
    art = intro.IntroArt(edition, dpr=1.0)
    a, b = art.render(500), art.render(500)
    assert a == b                                   # determinista: el mismo instante da el mismo fotograma
    end = art.render(intro.OUTRO_START - 1, outro=False)
    start = art.render(0, outro=False)
    assert end != start
    c = end.pixelColor(end.width() // 2, end.height() // 2)
    assert c.alpha() == 255                         # la tarjeta es opaca en el centro


def test_apertura_coste_por_fotograma_razonable():
    art = intro.IntroArt("plus", dpr=2.0)
    for t in range(0, 200, 8):
        art.render(t)
    t0 = time.perf_counter()
    n = 0
    for t in range(0, intro.TOTAL_MS, 8):
        art.render(t)
        n += 1
    per = (time.perf_counter() - t0) / n * 1000
    assert per < 60                                 # holgado para CI; en un equipo normal ~5 ms


def test_run_sin_animaciones_muestra_ventana_al_instante(monkeypatch):
    monkeypatch.setenv("AUTOPREVIAS_NO_ANIM", "1")
    w = QWidget()
    w.setWindowOpacity(0.0)
    done = []
    assert intro.run(w, "plus", on_done=lambda: done.append(1)) is None
    assert w.isVisible() and done == [1]
    w.close(); w.deleteLater()


def test_apertura_completa_y_saltable(monkeypatch):
    monkeypatch.delenv("AUTOPREVIAS_NO_ANIM", raising=False)
    monkeypatch.setenv("AUTOPREVIAS_FORCE_ANIM", "1")
    w = QWidget(); w.resize(900, 600)
    done = []
    it = intro.run(w, "plus", on_done=lambda: done.append(1))
    assert it is not None
    assert _pump_until(lambda: it.frames >= 5, 3)
    it.skip()
    assert _pump_until(lambda: bool(done), 3)
    assert w.isVisible()
    w.close(); w.deleteLater()
    QApplication.sendPostedEvents(None, 0)
    QApplication.processEvents()


def test_panel_de_resultados_se_construye_solo_cuando_hace_falta(monkeypatch):
    import src.config as C
    import src.ui.app as A
    monkeypatch.setattr(C, "get_edition", lambda: "plus")
    monkeypatch.setattr(A, "get_edition", lambda: "plus")
    w = A.MainWindow()
    try:
        assert w.results_built() is None            # arranque: no se paga el panel pesado
        rp = w._results
        assert rp is w.results_built() is w._results
        assert w._results_scroll.widget() is rp
    finally:
        w.close(); w.deleteLater()
        QApplication.sendPostedEvents(None, 0)
        QApplication.processEvents()
