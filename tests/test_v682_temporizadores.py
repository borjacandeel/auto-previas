"""v6.8.2: las animaciones con retardo no fallan si su ventana ya se cerró (en Windows eso abría «Error crítico»), y el
capturador de errores de la app nunca abre una ventana modal durante las pruebas automáticas."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QTableWidget, QWidget  # noqa: E402

_app = QApplication.instance() or QApplication([])


def _esperar(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def _destruir(w):
    w.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def _errores(monkeypatch):
    vistos = []
    monkeypatch.setattr(sys, "excepthook", lambda t, v, tb: vistos.append(v))
    return vistos


def test_las_filas_de_cortes_no_fallan_si_la_tabla_se_destruye(monkeypatch):
    from types import SimpleNamespace
    import src.ui.app as A
    vistos = _errores(monkeypatch)
    tbl = QTableWidget(4, 2)
    A.ResultPanel._animate_cuts_rows(SimpleNamespace(_tbl_cuts=tbl))
    _destruir(tbl)
    _esperar(220)
    assert vistos == []


def test_el_destello_de_borde_no_falla_si_el_widget_se_destruye(monkeypatch):
    from src.ui import anim
    monkeypatch.setattr(anim, "enabled", lambda: True)
    vistos = _errores(monkeypatch)
    w = QWidget()
    anim.pulse_border(w, "border: 1px solid red;", "border: 2px solid white;", ms=30)
    _destruir(w)
    _esperar(120)
    assert vistos == []


def test_el_capturador_de_errores_no_abre_ventanas_en_las_pruebas(monkeypatch):
    import ctypes
    import src.main as M
    llamadas = []

    class _User32:
        def MessageBoxW(self, *a):
            llamadas.append(a)
            return 1

    monkeypatch.setattr(ctypes, "windll", type("W", (), {"user32": _User32()})(), raising=False)
    monkeypatch.setattr(M.sys, "platform", "win32")
    monkeypatch.setattr(M.sys, "__excepthook__", lambda *a: None)
    monkeypatch.setattr(M._global_exception_handler, "shown", 0, raising=False)
    M._global_exception_handler(ValueError, ValueError("prueba"), None)
    assert llamadas == []
