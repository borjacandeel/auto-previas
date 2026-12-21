"""v6.8.3 — auditoría: métodos duplicados, hilos que sobreviven a su ventana y ventanas modales que se liberan."""
import ast
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QCoreApplication, QEvent, QThread, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

_app = QApplication.instance() or QApplication([])
SRC = Path(__file__).resolve().parents[1] / "src"


def test_ninguna_clase_define_dos_veces_el_mismo_metodo():
    """En ⚙ Licencia había dos `done`: el segundo anulaba al primero y un hilo seguía vivo al cerrar."""
    dup = []
    for f in SRC.rglob("*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
            seen = {}
            for n in cls.body:
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    decos = {getattr(d, "attr", getattr(d, "id", "")) for d in n.decorator_list}
                    if decos & {"setter", "getter", "deleter", "overload"}:
                        continue
                    if n.name in seen:
                        dup.append(f"{f.relative_to(SRC.parent)}:{n.lineno} {cls.name}.{n.name}")
                    seen[n.name] = n.lineno
    assert dup == []


class _Lento(QThread):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._stop = False

    def run(self):
        for _ in range(200):
            if self._stop or self.isInterruptionRequested():
                self.msleep(250)                                # como una consulta de red: tarda en hacer caso
                return
            self.msleep(5)

    def cancel(self):
        self._stop = True


def test_cerrar_licencia_retira_la_consulta_de_caducidad(monkeypatch):
    from src.ui import about
    from src.ui import threads as T
    dlg = about.LicenseDialog.__new__(about.LicenseDialog)
    QDialog.__init__(dlg)
    t = _Lento(dlg)
    dlg._term_thread, dlg._checker = t, None
    t.start()
    about.LicenseDialog.done(dlg, 0)
    assert t.parent() is None and t in T.running()             # ya no muere con la ventana
    dlg.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert t.wait(3000) and t not in T.running()               # solo el suyo: puede haber otros de tests anteriores


def test_la_comprobacion_de_actualizaciones_se_retira_al_cerrar_la_app():
    import inspect
    from src.ui.app import MainWindow
    assert "_update_checker" in inspect.getsource(MainWindow._cleanup_threads)


def test_las_ventanas_modales_se_liberan_al_cerrarse():
    from src.ui import modal
    dlg = QDialog()
    vivo = []
    dlg.destroyed.connect(lambda *_: vivo.append("destruida"))
    QTimer.singleShot(0, dlg.accept)
    assert modal.run(dlg) == QDialog.Accepted
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert vivo == ["destruida"]


def test_firmar_retira_el_trabajo_tambien_al_cerrar_con_esc():
    from src.ui.sign_track import SignTrackDialog
    assert "done" in SignTrackDialog.__dict__


def test_los_registros_no_crecen_sin_fin(tmp_path):
    from src import logutil
    log = tmp_path / "startup.log"
    log.write_bytes(b"".join(b"linea %07d\n" % i for i in range(200_000)))     # ~2,4 MB
    assert logutil.trim(log)
    data = log.read_bytes()
    assert len(data) <= logutil.KEEP_BYTES + 100
    assert data.startswith(b"[... registro antiguo recortado ...]\n")
    assert data.endswith(b"linea 0199999\n")                                  # lo más reciente se conserva
    assert data.splitlines()[1].startswith(b"linea ")                          # empieza en una línea entera
    assert not logutil.trim(log)                                               # una vez por arranque
    pequeno = tmp_path / "otro.log"
    pequeno.write_text("hola\n")
    assert not logutil.trim(pequeno) and pequeno.read_text() == "hola\n"
    assert not logutil.trim(tmp_path / "no_existe.log")


# ── v6.8.3: la onda reutiliza el audio que ya decodificó el análisis ─────────────────────────────────────────────

def _wav(path, seconds=3.0, sr=44100, freq=330.0):
    import soundfile as sf
    t = np.arange(int(sr * seconds)) / sr
    sf.write(str(path), (0.3 * np.sin(2 * np.pi * freq * t)).astype(np.float32), sr)


def test_cache_de_audio_da_lo_mismo_y_copias_independientes(tmp_path, monkeypatch):
    from src.engine import audio_io as A
    A.clear_audio_cache()
    f = tmp_path / "tema.wav"
    _wav(f)
    llamadas = []
    real = A._load_audio_file_uncached
    monkeypatch.setattr(A, "_load_audio_file_uncached", lambda *a, **k: (llamadas.append(1), real(*a, **k))[1])
    y1, sr1 = A.load_audio_file(str(f), sr=22050, mono=True)
    y2, sr2 = A.load_audio_file(str(f), sr=22050, mono=True)
    ref, sr_ref = real(str(f), sr=22050, mono=True)
    assert len(llamadas) == 1 and sr1 == sr2 == sr_ref == 22050
    assert np.array_equal(y1, ref) and np.array_equal(y2, ref)
    y1[:] = 0                                         # modificar una copia no estropea la siguiente
    y3, _ = A.load_audio_file(str(f), sr=22050, mono=True)
    assert np.array_equal(y3, ref)
    A.load_audio_file(str(f), sr=44100, mono=False)   # estéreo: nunca se guarda ni se reutiliza
    A.load_audio_file(str(f), sr=44100, mono=False)
    assert len(llamadas) == 3
    A.clear_audio_cache()


def test_cache_de_audio_detecta_archivo_cambiado(tmp_path):
    import os
    from src.engine import audio_io as A
    A.clear_audio_cache()
    f = tmp_path / "tema.wav"
    _wav(f, freq=330.0)
    a, _ = A.load_audio_file(str(f), sr=22050, mono=True)
    _wav(f, seconds=4.0, freq=550.0)
    st = os.stat(f)
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
    b, _ = A.load_audio_file(str(f), sr=22050, mono=True)
    assert len(b) != len(a)
    A.clear_audio_cache()


def test_cache_de_audio_dos_hilos_decodifican_una_vez(tmp_path, monkeypatch):
    import threading, time
    from src.engine import audio_io as A
    A.clear_audio_cache()
    f = tmp_path / "tema.wav"
    _wav(f)
    llamadas = []
    real = A._load_audio_file_uncached

    def lento(*a, **k):
        llamadas.append(1)
        time.sleep(0.3)
        return real(*a, **k)

    monkeypatch.setattr(A, "_load_audio_file_uncached", lento)
    res = []
    hs = [threading.Thread(target=lambda: res.append(A.load_audio_file(str(f), sr=22050, mono=True)[0])) for _ in range(2)]
    for h in hs:
        h.start()
    for h in hs:
        h.join(10)
    assert len(llamadas) == 1 and len(res) == 2 and np.array_equal(res[0], res[1])
    assert res[0] is not res[1]
    A.clear_audio_cache()
