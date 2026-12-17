"""v6.7.3: la app no se queda colgada (Windows) y arranca más rápido."""
import ast
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent


def _app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _spin(ms):
    from PySide6.QtCore import QEventLoop, QTimer
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def test_nunca_se_usa_terminate_en_hilos():
    """terminate() en Windows deja cerrojos cogidos → la app se cuelga. No debe usarse en ningún hilo."""
    malos = []
    for p in (ROOT / "src").rglob("*.py"):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "terminate":
                malos.append(f"{p.name}:{node.lineno}")
    assert not malos, malos


def test_retirar_un_hilo_no_bloquea_y_no_entrega_senales():
    _app()
    from PySide6.QtCore import QThread, Signal
    from src.ui import threads

    class Lento(QThread):
        finished = Signal(str)            # como los workers de la app: tapa la señal de Qt
        progress = Signal(int)

        def run(self):
            for _ in range(30):
                if self.isInterruptionRequested():
                    break
                time.sleep(0.02)
            self.finished.emit("hecho")

    got = []
    t = Lento()
    t.finished.connect(got.append)
    t.start()
    assert "finished" in threads._own_signals(t) and "progress" in threads._own_signals(t)
    t0 = time.perf_counter()
    threads.retire(t)
    assert time.perf_counter() - t0 < 0.1                 # no espera al hilo
    del t                                                   # sin referencia propia: no debe destruirse en marcha
    for _ in range(40):
        _spin(50)
        if not threads.running():
            break
    assert not threads.running()
    assert got == []                                        # la señal ya no llega a quien la pidió


def test_wait_all_respeta_el_limite_total():
    _app()
    from PySide6.QtCore import QThread
    from src.ui import threads

    class MuyLento(QThread):
        def run(self):
            time.sleep(1.2)

    a, b = MuyLento(), MuyLento()
    a.start(); b.start()
    threads.retire(a); threads.retire(b)
    t0 = time.perf_counter()
    threads.wait_all(300)
    assert time.perf_counter() - t0 < 0.8                  # 300 ms en total, no 300 ms por hilo
    assert threads.wait_all(3000)


def test_el_monitor_de_efectos_procesa_un_pedido_cada_vez(tmp_path):
    _app()
    import soundfile as sf
    from src.ui.fx_monitor import FxMonitor
    sr = 22050
    src = tmp_path / "tema.wav"
    sf.write(str(src), (np.random.default_rng(1).standard_normal((6 * sr, 2)) * 0.1).astype(np.float32), sr)
    m = FxMonitor(None, delay_ms=1, tmp_dir=tmp_path / "c")
    activos, maximo = [0], [0]
    orig = m._work

    def _work(*a):
        activos[0] += 1
        maximo[0] = max(maximo[0], activos[0])
        try:
            orig(*a)
        finally:
            activos[0] -= 1

    m._work = _work
    got = []
    m.ready.connect(lambda tok, p: got.append((m.is_current(tok), p)))
    m.set_source(str(src))
    for i in range(8):                                     # arrastrar un efecto: muchos cambios seguidos
        m.set_events([{"id": 1, "type": "flanger", "start": 1.0 + i * 0.1, "end": 3.0, "amount": 0.8}])
        m.flush()
    for _ in range(100):
        _spin(50)
        if not m._busy and got:
            break
    assert maximo[0] == 1                                  # nunca dos a la vez
    assert got and got[-1][0] and got[-1][1].endswith(".wav")
    m.cleanup()


def test_abrir_la_app_no_carga_librosa_ni_scipy_signal():
    code = ("import os,sys; os.environ['QT_QPA_PLATFORM']='offscreen'; sys.path.insert(0, r'%s'); "
            "import src.ui.app; print('librosa' in sys.modules, 'scipy.signal' in sys.modules)" % ROOT)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert out.stdout.strip().splitlines()[-1] == "False False", out.stdout + out.stderr


def test_carga_perezosa_da_lo_mismo():
    import scipy.ndimage
    from src.analysis import bpm, fastdsp
    from src.lazylib import LazyModule
    x = np.random.default_rng(2).standard_normal(500)
    assert np.array_equal(bpm.gaussian_filter1d(x, 3.0), scipy.ndimage.gaussian_filter1d(x, 3.0))
    S = np.abs(np.random.default_rng(3).standard_normal((20, 30)))
    assert np.array_equal(fastdsp.median_filter(S, size=(1, 5), mode="reflect"),
                          scipy.ndimage.median_filter(S, size=(1, 5), mode="reflect"))
    import librosa
    assert bpm.librosa.frames_to_time(10, sr=22050) == librosa.frames_to_time(10, sr=22050)
    sig = LazyModule("scipy.signal")
    assert sig.get_window("hann", 8).tolist() == scipy.signal.get_window("hann", 8).tolist()


def test_run_busy_devuelve_resultado_y_errores():
    _app()
    from src.ui.busy import run_busy
    assert run_busy(lambda: 41 + 1, delay_ms=0) == 42
    with pytest.raises(ValueError):
        run_busy(lambda: (_ for _ in ()).throw(ValueError("x")), delay_ms=0)

    def lento():
        time.sleep(0.5)
        return "ok"
    assert run_busy(lento, delay_ms=50) == "ok"            # con el aviso visible


def test_vigilante_de_cuelgues_arranca_y_para(tmp_path):
    _app()
    from src import hangwatch
    assert hangwatch.start(seconds=30, path=tmp_path / "hang.log")
    _spin(100)
    hangwatch.stop()
    assert "vigilante activo" in (tmp_path / "hang.log").read_text(encoding="utf-8")


def test_caratula_incrustada_se_extrae_en_el_hilo_de_analisis():
    import inspect
    from src.ui import app as A
    src_load = inspect.getsource(A.MainWindow._load_file)
    assert "extract_embedded_cover(" not in src_load       # nada de FFmpeg en el hilo de la interfaz
    assert "extract_cover" in inspect.signature(A.AnalysisWorker.__init__).parameters
