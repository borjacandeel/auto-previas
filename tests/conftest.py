"""Configuración común de los tests: sin animaciones (los cambios de visibilidad son instantáneos)."""
import os

os.environ.setdefault("AUTOPREVIAS_NO_ANIM", "1")


import pytest


@pytest.fixture(autouse=True)
def _sin_reducir_movimiento_del_sistema(monkeypatch):
    """Los runners de CI pueden tener activado «reducir movimiento»: las pruebas de animación no deben depender del SO."""
    try:
        from src.ui import anim
        monkeypatch.setattr(anim, "_REDUCE", False)
    except Exception:
        pass


class _FakeMediaPlayer:
    """Sustituto sin audio de QMediaPlayer para los tests de interfaz.

    En el runner de Windows (sin tarjeta de sonido) crear decenas de QMediaPlayer/QAudioOutput reales acaba en un
    «access violation» nativo que tumba toda la suite. Los tests de interfaz no necesitan sonido de verdad."""

    def __init__(self, parent=None):
        from PySide6.QtCore import QObject, Signal

        class _Sig(QObject):
            positionChanged = Signal("qlonglong")
            durationChanged = Signal("qlonglong")
            playbackStateChanged = Signal(object)
            mediaStatusChanged = Signal(object)
            errorOccurred = Signal(object, str)
        self._sig = _Sig(parent)
        self.positionChanged = self._sig.positionChanged
        self.durationChanged = self._sig.durationChanged
        self.playbackStateChanged = self._sig.playbackStateChanged
        self.mediaStatusChanged = self._sig.mediaStatusChanged
        self.errorOccurred = self._sig.errorOccurred
        self._pos, self._state, self._source = 0, None, None

    def setAudioOutput(self, _o):
        pass

    def setSource(self, url):
        self._source, self._pos = url, 0

    def source(self):
        return self._source

    def position(self):
        return self._pos

    def setPosition(self, ms):
        self._pos = int(ms)

    def duration(self):
        return 0

    def playbackState(self):
        from PySide6.QtMultimedia import QMediaPlayer
        return self._state or QMediaPlayer.PlaybackState.StoppedState

    def play(self):
        from PySide6.QtMultimedia import QMediaPlayer
        self._state = QMediaPlayer.PlaybackState.PlayingState

    def pause(self):
        from PySide6.QtMultimedia import QMediaPlayer
        self._state = QMediaPlayer.PlaybackState.PausedState

    def stop(self):
        from PySide6.QtMultimedia import QMediaPlayer
        self._state, self._pos = QMediaPlayer.PlaybackState.StoppedState, 0


class _FakeAudioOutput:
    def __init__(self, parent=None):
        self._v = 1.0

    def setVolume(self, v):
        self._v = v

    def volume(self):
        return self._v


@pytest.fixture(autouse=True)
def _reproductor_sin_audio_real(request, monkeypatch):
    """Los tests de interfaz usan un reproductor falso (marca `audio_real` para pedir el de verdad)."""
    if request.node.get_closest_marker("audio_real"):
        return
    try:
        from src.ui import player
        if getattr(player, "HAS_MEDIA", False):
            monkeypatch.setattr(player, "QMediaPlayer", type("QMediaPlayer", (_FakeMediaPlayer,), {
                "PlaybackState": player.QMediaPlayer.PlaybackState, "MediaStatus": player.QMediaPlayer.MediaStatus,
                "Error": player.QMediaPlayer.Error}))
            monkeypatch.setattr(player, "QAudioOutput", _FakeAudioOutput)
    except Exception:
        pass


@pytest.fixture(autouse=True)
def _excepciones_en_slots(monkeypatch):
    """Una excepción dentro de un slot de Qt llega a `sys.excepthook`. El de la app (lo instala `src/main.py` al
    importarse) abre en Windows una ventana modal (MessageBoxW) que en el CI dejaba colgada la suite. Aquí se anota y
    sale como aviso en el resumen de pytest (se ve en el log del CI sin bloquear nada)."""
    import sys
    import traceback
    vistas = []

    def hook(t, v, tb):
        vistas.append("".join(traceback.format_exception(t, v, tb)))

    monkeypatch.setattr(sys, "excepthook", hook)
    yield
    import warnings
    for txt in vistas:
        warnings.warn("Excepción en un slot de Qt:\n" + txt, RuntimeWarning)


_HILOS: list = []


def _registrar_hilos() -> None:
    """Anota cada QThread que se arranca: al acabar el test, los que siguen en marcha se retiran (si su ventana se
    destruye y el objeto Python del hilo con ella, Qt aborta: «QThread: Destroyed while thread is still running»)."""
    try:
        from PySide6.QtCore import QThread
    except Exception:
        return
    if getattr(QThread.start, "_autoprevias_registro", False):
        return
    original = QThread.start

    def start(self, *a, **k):
        _HILOS.append(self)
        return original(self, *a, **k)

    start._autoprevias_registro = True
    QThread.start = start


_registrar_hilos()


@pytest.fixture(autouse=True)
def _liberar_ventanas_al_acabar(monkeypatch):
    """Al acabar cada test se destruyen las ventanas que dejó vivas.

    `deleteLater()` + `processEvents()` NO destruye nada fuera de un bucle de eventos: la suite acumulaba ~20 000 widgets
    y ~1 500 ventanas. En el runner de Windows eso agota los recursos del sistema (ventanas nativas) y Qt cerraba de golpe
    el proceso hacia el final de la suite (siempre en tests de interfaz cualquiera). Depende de `monkeypatch` para
    limpiar ANTES de que se deshagan los parches del test."""
    yield
    try:
        from PySide6.QtCore import QCoreApplication, QEvent, QThread
        from PySide6.QtWidgets import QApplication
    except Exception:
        return
    app = QApplication.instance()
    if app is None:
        return
    try:
        from src.ui import threads as _threads
    except Exception:
        _threads = None
    for t in list(_HILOS):                              # hilos arrancados en el test que aún no han terminado
        try:
            if t.isRunning():
                if _threads is not None:
                    _threads.retire(t)
                else:
                    t.setParent(None)
        except RuntimeError:
            pass
    _HILOS.clear()
    try:
        from pyqtgraph import GraphicsView as _GV
    except Exception:
        _GV = None
    for w in list(app.topLevelWidgets()):
        try:
            for t in w.findChildren(QThread):           # destruir un QThread en marcha cierra el proceso
                if t.isRunning():
                    if _threads is not None:
                        _threads.retire(t)
                    else:
                        t.setParent(None)
            if _GV is not None:                          # pyqtgraph: vaciar la escena antes de destruir la vista
                for gv in w.findChildren(_GV):
                    try:
                        gv.close()
                    except Exception:
                        pass
            w.hide()
            w.deleteLater()
        except RuntimeError:                            # ya destruida
            pass
    try:
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()
    except Exception:
        pass


_SALIDA: dict = {}


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    """Los hilos retirados (p. ej. la comprobación de actualizaciones) deben acabar antes de cerrar Python: destruir un
    QThread en marcha aborta el proceso («QThread: Destroyed while thread is still running»)."""
    try:
        from src.ui import threads as _threads
        if not _threads.wait_all(30000):
            _SALIDA["rc"] = int(exitstatus)
    except Exception:
        pass


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    if "rc" in _SALIDA:                                  # aún quedan hilos: salir sin destruirlos (como la app)
        import sys
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(_SALIDA["rc"])


def pytest_configure(config):
    config.addinivalue_line("markers", "audio_real: usa el reproductor de audio real en lugar del falso")


@pytest.fixture(autouse=True)
def _audio_decodificado_limpio():
    """v6.8.3: `load_audio_file` recuerda la última pista mono decodificada; cada test empieza sin ella."""
    try:
        from src.engine.audio_io import clear_audio_cache
    except Exception:
        yield
        return
    clear_audio_cache()
    yield
    clear_audio_cache()
