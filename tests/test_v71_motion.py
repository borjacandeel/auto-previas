"""v7.1: motion graphics nuevos (cortes que se dibujan, onda que se estira, onda expansiva de los efectos, estela del
cabezal, barra de exportar con onda, avisos con muelle, menús, celebración de la licencia y Recientes en cascada)."""
import time

import pytest
from PySide6.QtCore import QElapsedTimer, QPoint, QRect
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QWidget

from src.ui import motion

_app = QApplication.instance() or QApplication([])


@pytest.fixture
def con_animaciones(monkeypatch):
    monkeypatch.delenv("AUTOPREVIAS_NO_ANIM", raising=False)
    monkeypatch.setenv("AUTOPREVIAS_FORCE_ANIM", "1")
    yield


def _host(w=600, h=200):
    h_ = QWidget()
    h_.resize(w, h)
    h_.show()
    QApplication.processEvents()
    return h_


def _pump_until(cond, secs=4.0):
    t = QElapsedTimer(); t.start()
    while not cond() and t.elapsed() < secs * 1000:
        QApplication.processEvents()
        time.sleep(0.001)
    return cond()


def test_curvas():
    assert motion.spring(0) == pytest.approx(0, abs=1e-9) and motion.spring(1) == 1.0
    assert max(motion.spring(i / 100) for i in range(100)) > 1.0          # se pasa un poco: rebote
    assert motion.out_cubic(0) == 0 and motion.out_cubic(1) == 1
    assert motion.seg(0.5, 0.0, 1.0) == 0.5 and motion.seg(2, 0, 1) == 1


def test_sin_animaciones_no_hacen_nada():
    h = _host()
    assert motion.cuts_sweep(h, [QRect(10, 0, 100, 200)]) is None
    assert motion.ripple(h, QPoint(50, 50)) is None
    assert motion.stretch_swap(h, h.grab(), 1.2) is None
    assert motion.celebrate(h) is None
    assert motion.cascade_rows(h, [QRect(0, 0, 600, 30)]) is None
    assert not h.findChildren(motion.SnapFx)
    h.close()


@pytest.mark.parametrize("make", [
    lambda h: motion.cuts_sweep(h, [QRect(10, 0, 120, 200), QRect(200, 0, 90, 200)]),
    lambda h: motion.ripple(h, QPoint(300, 100), (190, 90, 255)),
    lambda h: motion.stretch_swap(h, h.grab(), 0.8),
    lambda h: motion.cascade_rows(h, [QRect(0, i * 30, 600, 30) for i in range(5)], QColor(0, 0, 0)),
])
def test_cada_capa_anima_y_se_borra_sola(con_animaciones, make):
    h = _host()
    fx = make(h)
    assert fx is not None and fx.isVisible()
    img_a = None
    for t in (0.05, 0.25):                              # dibujo determinista por tiempo
        fx.t = t
        a = fx.grab().toImage()
        fx.t = t
        assert fx.grab().toImage() == a
        img_a = img_a or a
    assert _pump_until(lambda: fx._done, secs=fx.DURATION + 3)
    h.close()


def test_confeti_y_check_al_activar(con_animaciones):
    h = _host(500, 500)
    conf = motion.celebrate(h)
    assert isinstance(conf, motion.Confetti)
    from src.ui.success_burst import SuccessBurst
    assert h.findChildren(SuccessBurst)
    assert _pump_until(lambda: conf._done, secs=5)
    h.close()


def test_menus_se_despliegan(con_animaciones):
    motion.install_menu_fx(_app)
    m = QMenu()
    m.addAction("Uno")
    m.popup(QPoint(200, 200))
    QApplication.processEvents()
    assert m.windowOpacity() < 1.0
    assert _pump_until(lambda: m.windowOpacity() >= 0.999, secs=3)
    m.close()


def test_barra_de_exportar_con_onda(con_animaciones):
    from src.ui.app import GlowProgressBar
    b = GlowProgressBar()
    b.resize(300, 12)
    b.setValue(50)
    b.set_active(True)
    assert b._subscribed
    b._ms = 400
    b.grab()
    b.set_active(False)
    assert not b._subscribed
    b.deleteLater()


def test_aviso_con_muelle(con_animaciones):
    w = _host(900, 600)
    from src.ui.toast import toast
    t = toast(w, "ok", "Hecho", "detalle")
    assert t is not None
    xs = []
    _pump_until(lambda: (xs.append(t.x()) or False), secs=0.8)
    end = xs[-1]
    assert min(xs) < end                                  # se pasa de su sitio (rebote) …
    assert max(xs) > end                                  # … después de entrar desde la derecha
    w.close()


def test_estela_del_cabezal_solo_al_avanzar(con_animaciones):
    pytest.importorskip("pyqtgraph")
    from src.ui.waveform import WaveformWidget
    w = WaveformWidget()
    w._duration = 120.0
    w.set_playhead(10.0)
    assert not w._playhead_trail.isVisible()            # primera posición: sin estela
    w.set_playhead(10.1)
    assert w._playhead_trail.isVisible()                # avanza como al sonar: estela
    w.set_playhead(60.0)
    assert not w._playhead_trail.isVisible()            # salto: sin estela
    w.set_playhead(59.0)
    assert not w._playhead_trail.isVisible()            # hacia atrás: sin estela
    w.deleteLater()


def test_estela_apagada_sin_animaciones():
    pytest.importorskip("pyqtgraph")
    from src.ui.waveform import WaveformWidget
    w = WaveformWidget()
    w._duration = 120.0
    w.set_playhead(10.0)
    w.set_playhead(10.1)
    assert not w._playhead_trail.isVisible()
    w.deleteLater()
