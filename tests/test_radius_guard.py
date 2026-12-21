"""v7.1.1: con los radios agrandados de Carbón Neón ningún botón «píldora» debe salir con las esquinas cuadradas.

Qt pinta las esquinas CUADRADAS si un border-radius pasa de la mitad del alto: un botón de 32 px con radio 16
(×1,6 → 25,6) salía cuadrado en el Mac del usuario (pasos, «+ Corte», formatos, barra de progreso…).
"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication, QProgressBar, QPushButton, QWidget

from src import themes

_app = QApplication.instance() or QApplication([])


@pytest.fixture
def carbon():
    themes.install("carbon")
    yield
    themes.uninstall()


def _corner_is_round(btn: QPushButton, parent: QWidget) -> bool:
    parent.show()
    _app.processEvents()
    img = parent.grab().toImage()
    g = btn.geometry()
    c = img.pixelColor(g.x() + 1, g.y() + 1)                 # esquina: fondo azul del padre si es redonda
    return c.blue() > 200 and c.red() < 60


def test_qt_pinta_cuadrado_si_el_radio_pasa_de_la_mitad():
    w = QWidget(); w.setFixedSize(220, 70); w.setStyleSheet("background:#0000ff")
    b = QPushButton("x", w); b.setGeometry(10, 10, 150, 40)
    b.setStyleSheet("QPushButton{background:#ff0000;border:none;border-radius:32px;}")
    assert not _corner_is_round(b, w)                         # por eso hace falta el guardián
    w.close(); w.deleteLater()


def test_limita_el_radio_a_la_mitad_del_lado_en_reglas_y_widgets():
    assert "6px" in themes.clamp_block_radii("QSlider::handle { width: 12px; border-radius: 9.6px; }")
    assert "border-radius: 4px" in themes.clamp_block_radii("QFrame { border-radius: 4px; height: 30px; }")
    b = QPushButton("x")
    out = themes.clamp_for_widget(b, "QPushButton { border-radius: 25.6px; } QLabel { border-radius: 40px; }", 100, 32)
    assert "25.6px" not in out and "border-radius: 16px" in out and "40px" in out      # solo lo que es del propio botón
    bar = QProgressBar()
    out = themes.clamp_for_widget(bar, "QProgressBar { border-radius: 9.6px; } QProgressBar::chunk { border-radius: 9.6px; }", 100, 12)
    assert "border-radius: 6px" in out and "border-radius: 5px" in out                # el trozo va dentro del borde
    b.deleteLater(); bar.deleteLater()


def test_con_carbon_neon_los_botones_pildora_salen_redondos(carbon):
    w = QWidget(); w.setFixedSize(260, 70); w.setStyleSheet("background:#0000ff")
    b = QPushButton("2  Tu previa", w)
    b.setStyleSheet("QPushButton { background: #ff0000; border: none; border-radius: 16px; }")   # ×1,6 = 25,6 > 16
    b.setGeometry(10, 10, 150, 32)
    assert _corner_is_round(b, w)
    b.setGeometry(10, 10, 150, 60)                                                  # al crecer, recupera el radio grande
    _app.processEvents()
    assert "25.6px" in b.styleSheet()
    b.setFixedHeight(20)
    _app.processEvents()
    assert "border-radius: 10px" in b.styleSheet()
    w.close(); w.deleteLater()
