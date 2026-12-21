#!/usr/bin/env python3
"""AutoPrevias — Radical Records. Punto de entrada principal."""

import sys
import os
import tempfile
import traceback
from pathlib import Path
import time
import multiprocessing
import logging
import logging.handlers

# Prevenir fork-bombs o spawns descontrolados en Windows en ejecutables standalone
multiprocessing.freeze_support()

# Prevenir escritura de .pyc en runtime (crucial para instalaciones en C:\Program Files)
sys.dont_write_bytecode = True

# Registro ultra-inmediato en TEMP
if sys.platform == "win32":
    try:
        _td = os.environ.get("TEMP") or os.environ.get("TMP") or str(Path.home() / "AppData" / "Local" / "Temp")
        with open(os.path.join(_td, "autoprevias_startup.log"), "a", encoding="utf-8") as _f:
            _f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] AutoPrevias entrypoint alcanzado (pid={os.getpid()})\n")
            _f.flush()
    except Exception:
        pass

def _trim_log(path) -> None:
    """v6.8.3: los registros no crecen sin fin (se queda lo reciente). Nunca falla ni impide escribir el registro."""
    try:
        from src.logutil import trim
        trim(path)
    except Exception:
        pass


def _log_startup(msg: str):
    ts = time.strftime('%Y-%m-%d %H:%M:%S')
    formatted = f"[{ts}] {msg}"
    try:
        print(formatted, flush=True)
    except Exception:
        pass
    if sys.platform == "darwin":
        try:
            _ld = Path.home() / "Library" / "Logs" / "AutoPrevias"
            _ld.mkdir(parents=True, exist_ok=True)
            _trim_log(_ld / "startup.log")
            with open(_ld / "startup.log", "a", encoding="utf-8", errors="replace") as _f:
                _f.write(formatted + "\n")
        except Exception:
            pass
    if sys.platform == "win32":
        # Escribir a dos ubicaciones seguras: TEMP y LOCALAPPDATA
        targets = []
        temp_dir = os.environ.get("TEMP") or os.environ.get("TMP")
        if temp_dir:
            targets.append(Path(temp_dir) / "autoprevias_startup.log")
        local_app = os.environ.get("LOCALAPPDATA")
        if local_app:
            targets.append(Path(local_app) / "AutoPrevias" / "startup.log")
        for target in targets:
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                _trim_log(target)
                with open(target, "a", encoding="utf-8", errors="replace") as f:
                    f.write(formatted + "\n")
                    f.flush()
            except Exception:
                pass

# Cierres nativos (access violation, etc.): faulthandler escribe la pila de Python en un archivo de registro, así un cierre
# «silencioso» deja pistas de dónde ocurrió (Windows: %LOCALAPPDATA%\AutoPrevias\crash.log · Mac: ~/Library/Logs/AutoPrevias).
try:
    import faulthandler
    if sys.platform == "win32":
        _fh_dir = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "AutoPrevias"
    elif sys.platform == "darwin":
        _fh_dir = Path.home() / "Library" / "Logs" / "AutoPrevias"
    else:
        _fh_dir = Path.home() / ".local" / "share" / "autoprevias"
    _fh_dir.mkdir(parents=True, exist_ok=True)
    _trim_log(_fh_dir / "crash.log")
    _fh_file = open(_fh_dir / "crash.log", "a", encoding="utf-8", buffering=1)
    _fh_file.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} arranque pid={os.getpid()} =====\n")
    faulthandler.enable(file=_fh_file, all_threads=True)
except Exception:
    pass

# Configuración defensiva de renderizado en Windows (Software OpenGL garantizado para x64 y ARM64 Parallels)
if sys.platform == "win32":
    os.environ["QT_OPENGL"] = "software"
    os.environ["QT_QUICK_BACKEND"] = "software"
    os.environ["QMLSCENE_DEVICE"] = "softwarecontext"
    os.environ["QSG_RHI_BACKEND"] = "software"
    os.environ["LIBGL_ALWAYS_SOFTWARE"] = "1"
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    os.environ["PYTHONUNBUFFERED"] = "1"
    _log_startup(f"AutoPrevias proceso iniciado (pid={os.getpid()})")
    try:
        from PySide6.QtCore import Qt, QCoreApplication
        QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_UseSoftwareOpenGL, True)
        _log_startup("Qt AA_UseSoftwareOpenGL activado.")
    except Exception as _e:
        _log_startup(f"Aviso al configurar AA_UseSoftwareOpenGL: {_e}")

# Capturador global de excepciones para evitar cierre silencioso sin consola
def _global_exception_handler(exc_type, exc_value, exc_tb):
    err_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    _log_startup(f"FATAL UNHANDLED EXCEPTION:\n{err_text}")
    # Un error repetido (un temporizador, un repintado) no debe abrir una avalancha de ventanas: máx. 2 avisos por sesión
    _global_exception_handler.shown = getattr(_global_exception_handler, "shown", 0) + 1
    # (en las pruebas automáticas nunca: una ventana modal sin nadie delante deja colgado todo)
    if sys.platform == "win32" and _global_exception_handler.shown <= 2 and "pytest" not in sys.modules:
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                0,
                f"Error inesperado al ejecutar AutoPrevias:\n\n{exc_value}\n\nDetalles técnicos guardados en:\n%TEMP%\\autoprevias_startup.log\n%LOCALAPPDATA%\\AutoPrevias\\startup.log",
                "AutoPrevias - Error crítico",
                0x10,
            )
        except Exception:
            pass
    sys.__excepthook__(exc_type, exc_value, exc_tb)

# F9 — Crash log con rotación (máx 3 archivos de 512 KB)
def _setup_crash_logger() -> logging.Logger:
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", str(Path.home()))
        log_dir = Path(local) / "AutoPrevias" / "logs"
    else:
        log_dir = Path.home() / "Library" / "Logs" / "AutoPrevias" if sys.platform == "darwin" \
                  else Path.home() / ".local" / "share" / "autoprevias" / "logs"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(
            log_dir / "crashes.log",
            maxBytes=512 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger = logging.getLogger("autoprevias.crash")
        logger.setLevel(logging.ERROR)
        logger.addHandler(handler)
        return logger
    except Exception:
        return logging.getLogger("autoprevias.crash")

_crash_logger = _setup_crash_logger()

_orig_excepthook = sys.excepthook

def _global_exception_handler_with_log(exc_type, exc_value, exc_tb):
    try:
        _crash_logger.error("UNHANDLED EXCEPTION", exc_info=(exc_type, exc_value, exc_tb))
    except Exception:
        pass
    _global_exception_handler(exc_type, exc_value, exc_tb)

sys.excepthook = _global_exception_handler_with_log

# Asegurar raíz en sys.path
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

if not hasattr(sys, "frozen"):
    setattr(sys, "frozen", True)

_log_startup("Aplicando parches de compatibilidad...")
from src.compat import apply_early_patches
apply_early_patches()                     # v6.7.3: librosa se carga y parchea al usarse (src/lazylib.py)

from src.__version__ import __version__


def run_selftest() -> int:
    """
    Ejecuta el auto-test de diagnóstico del motor completo de AutoPrevias.
    Valida importación de dependencias, backend de audio, detección musical,
    procesamiento de señal y exportación a WAV y MP3.
    Retorna 0 si todo es correcto, o 1 en caso de fallo.
    """
    print("=" * 60)
    print(f"AutoPrevias v{__version__} — MODO SELFTEST DE DIAGNÓSTICO")
    print(f"Plataforma: {sys.platform} | Python: {sys.version.split()[0]}")
    print("=" * 60)

    try:
        # 1. Comprobar imports clave
        print("[1/6] Verificando dependencias críticas...")
        import numpy as np
        import scipy
        import soundfile as sf
        import pedalboard
        from src.compat import apply_librosa_patches
        apply_librosa_patches()               # v6.7.3: en la app normal se hace al cargar librosa (src/lazylib.py)
        import librosa
        from PySide6 import QtCore, QtWidgets, QtGui
        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
        from src.config import get_ffmpeg_path, get_assets_dir, get_cache_dir, load as load_cfg
        from src.analysis.bpm import detect_beat_grid
        from src.analysis.structure import analyze_structure
        from src.analysis.segments import build_preview_plan
        from src.engine.export import build_preview_audio, export_files

        ffmpeg_bin = get_ffmpeg_path()
        assets_dir = get_assets_dir()
        cache_dir = get_cache_dir()

        print(f"  ✓ NumPy: {np.__version__}")
        print(f"  ✓ SciPy: {scipy.__version__}")
        print(f"  ✓ SoundFile: {sf.__version__}")
        print(f"  ✓ Pedalboard: {pedalboard.__version__}")
        librosa_ver = getattr(librosa, "__version__", None)
        if not librosa_ver:
            try:
                import librosa.version
                librosa_ver = librosa.version.version
            except Exception:
                librosa_ver = "0.11.0"
        print(f"  ✓ Librosa: {librosa_ver}")
        print(f"  ✓ Qt: {QtCore.qVersion()} (PySide6)")
        print(f"  ✓ FFmpeg binario: {ffmpeg_bin or 'No detectado (se usará fallback interno)'}")
        try:                                   # en el binario compilado FFmpeg es obligatorio (vídeo, MP3, carátulas)
            from src.config import _get_baked_edition
            _baked = _get_baked_edition()
        except Exception:
            _baked = None
        if _baked and not ffmpeg_bin:
            raise RuntimeError("FFmpeg no está dentro del binario compilado")
        print(f"  ✓ Directorio assets: {assets_dir}")
        print(f"  ✓ Directorio caché: {cache_dir}")

        # Actualizador y activación: deben quedar empaquetados en el binario
        from src import update as _upd, updater_core as _upc
        from src.ui import update_dialog as _upd_dlg, activate as _act
        assert _upc.is_newer("2.10.0", "2.9.9") and not _upc.is_newer("2.9.7", "2.9.7")
        assert _upc.installer_asset_name("plus", "darwin", "arm64") == "AutoPrevias-Plus-macOS-arm64.dmg"
        assert _upc.installer_asset_name("demo", "win32", "AMD64") == "AutoPrevias-Demo-Windows-x64-Setup.exe"
        assert _upc.installer_asset_name("demo", "darwin", "arm64") == "AutoPrevias-Demo-macOS-arm64.dmg"
        print("  ✓ Actualizador y diálogo de activación empaquetados")

        # Construir widgets reales: detecta crashes del binario compilado (p. ej. pyqtgraph)
        from src.ui.waveform import WaveformWidget
        _wf = WaveformWidget()
        _dlg = _act.ActivationDialog()
        _wf.deleteLater()
        _dlg.deleteLater()
        print("  ✓ Widgets de forma de onda y activación construidos sin crash")

        # Recorrido de bienvenida: debe empaquetarse y construir su capa y su diálogo sin crash
        from src.ui import tour as _tour
        _wd = _tour.WelcomeDialog()
        _host = QtWidgets.QWidget()
        _host.resize(400, 300)
        _ov = _tour.TourOverlay(_host)
        assert _tour.should_offer_onboarding({}) and not _tour.should_offer_onboarding({"onboarding_done": True})
        _wd.deleteLater()
        _ov.deleteLater()
        _host.deleteLater()
        print("  ✓ Recorrido de bienvenida empaquetado y construido sin crash")

        # Firmar tema entero, animaciones y notificaciones con logo: deben empaquetarse y construirse sin crash
        from src.ui import sign_track as _sg, anim as _anim
        from src.engine import sign as _sign
        from src import notifications as _notif
        _sd = _sg.SignTrackDialog({})
        assert _sign.build_id3v23({"title": "x"}, None)[:3] == b"ID3"
        assert _notif.notify_icon_path() is not None, "falta assets/notify_icon.png"
        _sd.deleteLater()
        print("  ✓ Firmar tema entero, animaciones y notificaciones (con logo) empaquetados y construidos sin crash")

        # Vídeo animado Radical Neón: debe renderizar fotogramas reales en el binario compilado
        from src.engine import video_neon as _vn
        import numpy as _np
        _an = _vn.AudioAnalysis(duration=1.0, n_frames=30, bars=_np.full((30, 44), 0.5, dtype=_np.float32),
                                kick=_np.zeros(30, dtype=_np.float32), energy=_np.full(30, 0.5, dtype=_np.float32), drops=[])
        for _asp in _vn.ASPECTS:
            _r = _vn._Renderer(_an, None, "TEST", "Radical Records", 128.0, "8A · Am", _asp, "crimson", "", "PREVIA EXCLUSIVA", 0.25)
            assert _r.frame(3, 0.1).size
        print("  ✓ Generador de vídeo Radical Neón construye fotogramas en los 3 formatos")

        # Vídeo propio (Plus): imagen de fondo, onda de sonido (barras/línea/círculo) y final con imagen
        from src.config import get_assets_dir as _gad
        _img = next((str(_p) for _p in (Path(_gad()) / "logo.png", Path(_gad()) / "logo_emblem.png") if _p.exists()), "")
        if _img:
            for _asp, _ws in zip(_vn.ASPECTS, ("bars", "line", "circle")):
                _r = _vn._Renderer(_an, None, "TEST", "Radical Records", 128.0, "8A · Am", _asp, "crimson", "", "PREVIA EXCLUSIVA", 0.25,
                                   end_mode="image", custom={"style": "image", "bg": {"default": _img}, "wave_style": _ws,
                                                             "end_image": _img, "end_text": "TEST"})
                assert _r.img_mode and _r.frame(3, 0.1).size and _r.outro.size
            print("  ✓ Vídeo con imagen propia, onda y final con imagen construyen fotogramas")
        from src.ui import video_custom as _vc
        _vc.VideoCustomDialog({"style": "image"}).deleteLater()
        _lk = _vn.apply_look(None, "circle")
        assert _vn.detect_look(_lk) == "circle" and _vn.match_aspect(1080, 1920) == "9:16"
        print("  ✓ Ventana de ajustes del vídeo construida")

        # Rendimiento: el HPSS compartido y los hilos deben funcionar en el binario compilado (y dar lo mismo que librosa)
        import librosa as _lb
        from src import perf as _perf
        from src.analysis import fastdsp as _fd
        _ys = _np.sin(2 * _np.pi * 220 * _np.arange(22050) / 22050).astype(_np.float32)
        _fd.clear_hpss_cache()
        _h, _p = _fd.hpss_cached(_ys, margin=3.0)
        _rh, _rp = _lb.effects.hpss(_ys, margin=3.0)
        assert _np.array_equal(_h, _rh) and _np.array_equal(_p, _rp)
        _fd.clear_hpss_cache()
        assert _fd.pmap([lambda: 1, lambda: 2]) == [1, 2] and _perf.threads("analysis") >= 1
        print("  ✓ Análisis acelerado (HPSS compartido + hilos) idéntico a librosa · " + _perf.describe())

        # v6.8.1: calentamiento del motor (lo que se hace en segundo plano al abrir la app) y caché de numba
        import time as _t_w
        from src import lazylib as _lz
        _tw = _t_w.perf_counter()
        assert _lz.warm_engine(seconds=12.0, stop=lambda: False), "el calentamiento del motor no terminó"
        print(f"  ✓ Calentamiento del motor en {_t_w.perf_counter() - _tw:.1f} s · caché de numba: "
              f"{os.environ.get('NUMBA_CACHE_DIR') or 'por defecto'}")

        from src.ui import video_preview as _vp
        assert hasattr(_vp, "VideoPreviewDialog")
        print("  ✓ Vista previa del vídeo empaquetada")

        # Licencia «un equipo por clave»: el identificador de equipo debe poder calcularse en el binario compilado
        from src.licensing.device import get_device_id as _gdi
        from src.licensing import license as _lic
        _did = _gdi()
        assert len(_did) == 64 and _did == _gdi()
        assert _lic._decode_key(_lic._encode_key("TEST-KEY-1234", _did), _did) == "TEST-KEY-1234"
        _act.ActivationDialog(reason="in_use").deleteLater()
        print("  ✓ Identificador de equipo y cifrado local de clave operativos")

        # Plan B de conexión con el servidor de licencias: los certificados que lleva la app deben empaquetarse y cargar
        assert _lic._CA_BUNDLE.exists(), "falta assets/cacert.pem en el binario"
        assert len(_lic._make_ssl_context(bundled=True).get_ca_certs()) > 100
        print("  ✓ Certificados de la app para la conexión de licencias empaquetados y cargados")

        # Licencias temporales (3 / 12 meses): menú de caducada, panel de activación tras caducar y resumen sin licencia
        from src.ui.about import describe_license as _dl
        _info = _dl(None)
        assert _info["expires"] == "" and _info["term_days"] is None
        _act.ExpiredDialog(edition="plus", expired_on="2026-01-01").deleteLater()
        _act.ActivationDialog(reason="term_ended").deleteLater()
        assert _lic.LicenseStatus.TERM_ENDED == "term_ended" and _lic.days_left() is None
        print("  ✓ Licencias de 3 y 12 meses: menú de caducada y panel de activación construidos sin crash")

        # AutoPrevias Demo: pantalla de fin de demo y estado local (con HOME aislado en el autotest no deja rastro)
        from src.ui.demo_dialog import DemoEndedDialog as _DED
        for _st in ("expired", "clock", "tampered"):
            _DED(status=_st).deleteLater()
        from src.licensing import demo as _demo
        assert _demo.DEMO_DAYS == 7 and _demo._valid(_demo._record(1, 2, "ab" * 32), "ab" * 32)
        print("  ✓ AutoPrevias Demo: pantalla de fin de demo y sellos del almacén construidos sin crash")

        # Funciones 3.1: idioma, presets, historial, licencia y modo promo (panel de resultados real)
        from src import i18n as _i18n, presets as _pre
        from src.engine.effects import promo_tag_times
        from src.ui.about import LicenseDialog
        from src.ui.app import ResultPanel
        from src.ui.history_dialog import HistoryDialog
        from src.ui.presets_bar import PresetBar, SavePresetDialog
        _i18n.set_language("en")
        assert _i18n.translate("▶   GENERAR PREVIA") == "▶   GENERATE PREVIEW"
        _i18n.set_language("es")
        assert _i18n.get_language() == "es" and _i18n.DEFAULT_LANGUAGE == "es"
        assert _pre.slugify("Radical Main") == "Radical Main" and len(promo_tag_times(90.0, 1.5)) >= 3
        _panel = ResultPanel()
        assert "style" in _panel.get_state() and _panel.get_export_options()["promo_mode"] is False
        for _x in (PresetBar(), SavePresetDialog([]), HistoryDialog(plus=True, entries=[], recent_tracks=[]),
                   LicenseDialog(__version__, "plus"), _panel):
            _x.deleteLater()
        print("  ✓ Presets, historial, licencia, idioma y modo promo construidos sin crash")

        # Efectos manuales en la onda (3.11): motor por bloque + carril arrastrable con widgets reales
        from src.engine.fx_events import FX_TYPES, apply_events_to_blocks, normalize_events
        _fxa = [np.random.RandomState(3).randn(2, 44100 * 3).astype("float32") * 0.1]
        for _k in FX_TYPES:
            _o = apply_events_to_blocks(_fxa, [[0.0, 3.0]], 44100,
                                        [{"id": 1, "type": _k, "start": 0.5, "end": 2.5, "amount": 0.75}])
            assert _o[0].shape == _fxa[0].shape and np.isfinite(_o[0]).all() and not np.array_equal(_o[0], _fxa[0])
        assert normalize_events([{"type": "flanger", "start": 1, "end": 5}], 10.0)[0]["end"] == 5.0
        from src.ui.waveform import HAS_PYQTGRAPH as _HPG, WaveformWidget as _WW
        if _HPG:
            _ww = _WW()
            _ww._source_dur = _ww._duration = 30.0
            _ww._source_rms = np.abs(np.sin(np.linspace(0, 50, 300))) * 0.5
            _ww.set_fx_enabled(True)
            _ww._draw_source_view()
            _ww._add_fx("filter_up", 5.0)
            assert len(_ww.fx_events()) == 1 and len(_ww._fx_bands) == 1
            _ww.grab()
            _ww.deleteLater()
        print("  ✓ Efectos manuales (Flanger / Filter Sweep) y carril de la onda operativos")

        # 5.1: «▶ Oír efecto» — render del trozo con el efecto + reproductor propio
        from src.engine.fx_events import render_effect_preview as _rep
        from src.ui.fx_audition import FxAuditioner as _FA
        _tmpw = Path(tempfile.mkdtemp()) / "oir.wav"
        sf.write(str(_tmpw), np.random.RandomState(5).randn(44100 * 10, 2).astype("float32") * 0.1, 44100, subtype="PCM_16")
        _o, _sr = _rep(str(_tmpw), {"id": 1, "type": "filter_up", "start": 3.0, "end": 6.0, "amount": 0.75})
        assert _o.shape[0] == 2 and np.isfinite(_o).all() and abs(_o.shape[1] / _sr - 7.0) < 0.1
        _fa = _FA()
        _fa.release()
        _fa.deleteLater()
        print("  ✓ «Oír efecto» (render + reproductor propio) operativo")

        # 6.9: apertura con motion graphics (render real de fotogramas) y reloj de animación ≥120 Hz
        from src.ui import intro as _intro69, frameclock as _fc69
        for _ed69 in ("plus", "basic", "demo"):
            _art69 = _intro69.IntroArt(_ed69, dpr=2.0)
            for _t69 in (0, 300, 600, _intro69.OUTRO_START, _intro69.TOTAL_MS):
                assert not _art69.render(_t69).isNull()
        _oi69 = _intro69.OpeningIntro("plus")
        _oi69.grab()
        _oi69.deleteLater()
        assert _fc69.interval_ms() <= 8 and _fc69.clock() is not None
        print("  ✓ Apertura animada y reloj de animación ≥120 fps operativos")

        # 7.0: pantalla de análisis con % real, iconos propios, Inter, sombras, onda degradada y «¡lista!»
        from src.ui.analysis_stage import AnalysisStage as _AS7, ProgressModel as _PM7
        from src.ui import icons as _ic7, fonts as _fo7, success_burst as _sb7, shadows as _sh7
        from src.analysis import eta as _eta7
        _st7 = _AS7()
        _st7.start("selftest.wav", live=False)
        _st7.set_stage(3, 40, 1.0, "Cargando audio…")
        _st7.set_envelope([0.3, 0.9, 0.6] * 47)
        _st7.set_facts({"bpm": 128.0, "camelot": "8A", "key": "Am"})
        for _t7 in (0.0, 0.6, 2.0):
            assert not _st7.render(_t7).isNull()
        _st7.deleteLater()
        _pm7 = _PM7(0.0)
        _pm7.on_stage(0, 50, 1.0, 0.0)
        assert 0 < _pm7.step(0.5) < 50
        assert _eta7.AnalysisEta("/no/existe.wav").expected("load") > 0
        from PySide6.QtWidgets import QPushButton as _QPB7
        _bt7 = _QPB7("🧰 Herramientas")
        assert _ic7.iconize(_bt7) and not _bt7.icon().isNull()
        _bt7.deleteLater()
        assert _fo7.ensure() and _fo7.family() == "Inter"
        assert not _sb7.render(0.4, size=120, dpr=1.0).isNull() and callable(_sh7.attach)
        from src import themes as _th7
        assert _th7.get(None).key == "carbon" and "16px" in _th7.transform_css("QFrame { border-radius: 10px; }", "carbon")
        print("  ✓ v7: análisis con % real, Carbón Neón, iconos, Inter, sombras y animación de «lista» operativos")

        # 7.1: motion graphics (capas con foto: cortes, onda, efectos, confeti, filas) — se dibujan sin errores
        from src.ui import motion as _mo71
        from PySide6.QtWidgets import QWidget as _QW71
        from PySide6.QtCore import QRect as _QR71, QPoint as _QP71
        _h71 = _QW71()
        _h71.resize(320, 140)
        for _fx71 in (_mo71.CutsSweep(_h71, [_QR71(10, 0, 90, 140)]), _mo71.Ripple(_h71, _QP71(160, 70)),
                      _mo71.StretchSwap(_h71, _h71.grab(), 0.8), _mo71.Confetti(_h71),
                      _mo71.RowCascade(_h71, [_QR71(0, 0, 320, 30)], _QW71().palette().window().color())):
            for _t71 in (0.0, 0.2, 0.5):
                _fx71.t = _t71
                assert not _fx71.grab().isNull()
            _fx71.finish()
        assert _mo71.spring(1.0) == 1.0
        _h71.deleteLater()
        print("  ✓ v7.1: motion graphics (cortes, onda, efectos, cabezal, menús, licencia, Recientes) operativos")

        # 7.2: vinilo, cortes que crecen/se deshacen, botones que se hunden, autoguardado, relevo de tema, icono, miniaturas
        import json
        from PySide6.QtWidgets import QPushButton as _QPB72
        from src import autosave as _as72
        from src.analysis.bpm import BeatGrid as _BG72
        from src.analysis.structure import Section as _S72, SectionType as _ST72, StructureAnalysis as _SA72
        from src.ui import anim as _an72, cover_thumbs as _ct72, taskbar as _tb72, theme_switch as _ts72, vinyl as _vi72
        from src.ui.compare import map_time as _mt72
        assert not _vi72.disc_image(78, None, 2.0).isNull() and not _vi72.VinylDisc().grab().isNull()
        _h72 = _QW71()
        _h72.resize(320, 140)
        for _fx72 in (_mo71.CutGrow(_h72, _h72.grab(), _QR71(40, 0, 90, 140)), _mo71.CutDissolve(_h72, _h72.grab(), _QR71(40, 0, 90, 140)),
                      _mo71.RowShift(_h72, _h72.grab(), [(_QR71(0, 0, 320, 28), _QR71(0, 28, 320, 28))], 0, [_QR71(0, 56, 320, 28)])):
            for _t72 in (0.0, 0.15, 0.4):
                _fx72.t = _t72
                assert not _fx72.grab().isNull()
            _fx72.finish()
        _b72 = _QPB72("OK", _h72)
        _e72 = _an72.PressGlow(_b72)
        _e72.setBlurRadius(8)
        _b72.setGraphicsEffect(_e72)
        _e72.set_press(1.0)
        assert not _h72.grab().isNull()
        _c72 = _ts72.ThemeCover(_h72, "onedark")
        for _k72 in (0.0, 0.5, 1.0):
            _c72.set_k(_k72)
            assert not _c72.grab().isNull()
        _an0 = _SA72(sections=[_S72(type=_ST72.DROP, start_time=0.0, end_time=30.0)], duration=30.0, bpm=128.0)
        _g0 = _BG72(bpm=128.0, beat_times=np.arange(0, 30, 0.5), beat_frames=np.arange(60), sr=22050, hop_length=512)
        _r72 = _as72.unpack_analysis(json.loads(json.dumps(_as72.pack_analysis(_an0, _g0, 128.0, 30.0))))
        assert _r72[0] == _an0 and _r72[2] == 128.0
        assert abs(_mt72([(10, 20), (40, 50)], 10.0, 6.0, False) - 42.0) < 1e-6
        assert _ct72.thumb("/no/existe.mp3") is None
        _tb72.set_progress(_h72, 40)                       # Dock / barra de tareas: que el sistema lo admita o no, sin cerrarse
        _tb72.set_progress(_h72, None)
        _h72.deleteLater()
        print("  ✓ v7.2: vinilo, cortes y botones animados, comparar, autoguardado, cambio de tema, carátulas e icono con progreso")

        # Diseño 5.0: interruptor animado (QPropertyAnimation + Property), pantalla de destino, paso ② / ③, Estudio y avisos
        from PySide6.QtWidgets import QMainWindow as _QMW
        from src.ui import anim as _anim5
        from src.ui.theme5 import Toggle as _Tg, Tile as _Tl
        from src.ui.wizard import DESTINATIONS as _DEST, DestinationPage as _DP, WizardStepper as _WS, destination_settings as _ds
        _tg = _Tg()
        _tg.show()
        _tg.setChecked(True)
        _tg.grab()
        assert _tg.get_pos() in (0.0, 1.0) or 0.0 <= _tg.get_pos() <= 1.0
        _tg.deleteLater()
        _tl = _Tl("Título", "Descripción", icon="🎧", tagtext="Tag", big_icon=True)
        _tl.grab()
        _tl.deleteLater()
        _ws = _WS()
        _ws.set_step(3)
        _ws.deleteLater()
        _dp = _DP(plus=True)
        _dp.set_track("Tema", "2:30 · 128 BPM", [0.1, 0.4, 0.9, 0.2])
        _dp.grab()
        _dp.deleteLater()
        assert len(_DEST) == 6 and _ds("club", True)["flac"] and not _ds("club", False)["flac"]
        from src.ui.undo import History as _Hist
        _h = _Hist()
        _h.reset("a")
        _h.record("b")
        assert _h.undo() == "a" and _h.redo() == "b"
        from src.ui.toast import toast as _toast
        _mw = _QMW()
        _mw.resize(700, 500)
        _mw.show()
        _toast(_mw, "success", "Prueba", "detalle", action=("Abrir carpeta", lambda: None)).grab()
        _mw.deleteLater()
        from src.ui.app import ResultPanel as _RP
        _rp = _RP()
        _rp.show()
        _rp.go_step(3, animate=False)
        _rp.go_step(2, animate=False)
        _rp.set_studio(True)
        _rp.grab()
        _rp.set_studio(False)
        # 5.2: botón «+ Corte», varios formatos de vídeo a la vez y aviso de «previa generada»
        assert _rp._btn_quick_cut is not None and _rp._banner_ready is not None
        from src.config import get_assets_dir as _gad5
        assert (Path(_gad5()) / "app_icon_1024.png").exists(), "falta assets/app_icon_1024.png (icono de la ventana)"
        _rp._aspect_btns["1:1"].click()
        _rp._aspect_btns["16:9"].click()
        assert _rp.selected_aspects() == ["9:16", "1:1", "16:9"]
        assert _rp.get_export_options()["aspect_ratios"] == ["9:16", "1:1", "16:9"]
        _rp._banner_ready.setVisible(True)
        _rp.grab()
        _rp.deleteLater()
        print("  ✓ Diseño 5.0 (pasos, destinos, Estudio, interruptores y avisos) construido sin crash")
        print("  ✓ 5.2: «+ Corte», 3 formatos de vídeo a la vez y aviso de previa generada operativos")
        # 5.3: temas, transiciones con fotos, revelado de la onda y carátula legible del archivo firmado
        from src import themes as _th
        assert set(_th.theme_keys()) == {"carbon", "original", "onedark", "light"}
        assert _th.transform_hex("#ff1e38", "onedark") != "#ff1e38" and _th.transform_hex("#10131a", "light") != "#10131a"
        from src.ui import anim as _an53
        assert callable(_an53.snapshot_transition) and callable(_an53.wipe_reveal)
        from src.engine.sign import read_embedded_cover as _rec, prepend_id3_to_flac as _pid
        assert _rec("/no/existe.flac") is None and callable(_pid)
        from src.ui.about import ThemeTile as _TT
        _tt = _TT(_th.get("onedark"))
        _tt.grab()
        _tt.deleteLater()
        print("  ✓ 5.3: temas, transiciones, revelado de la onda y lectura de carátulas operativos")

        try:
            tmp_ctx = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        except TypeError:
            tmp_ctx = tempfile.TemporaryDirectory()

        with tmp_ctx as tmpdir:
            tmp_path = Path(tmpdir)

            # 2. Generar audio sintético
            print("\n[2/6] Generando señal sintética de prueba (15s @ 44.1kHz, 128 BPM)...")
            sr = 44100
            duration = 15.0
            n_samples = int(sr * duration)
            t = np.linspace(0, duration, n_samples, endpoint=False)

            y = 0.3 * np.sin(2 * np.pi * 440 * t)
            beat_interval = int(sr * (60.0 / 128.0))
            for b in range(0, n_samples, beat_interval):
                end_b = min(b + int(sr * 0.08), n_samples)
                t_k = np.linspace(0, 0.08, end_b - b)
                y[b:end_b] += 0.5 * np.sin(2 * np.pi * 80 * t_k) * np.exp(-t_k * 40)

            y = np.clip(y, -1.0, 1.0).astype(np.float32)
            stereo = np.stack([y, y])
            synth_src_wav = tmp_path / "selftest_source.wav"
            sf.write(str(synth_src_wav), stereo.T, sr, subtype="PCM_16")
            print(f"  ✓ Archivo fuente sintético: {synth_src_wav.name} ({duration:.1f}s)")

            # 3. Análisis rítmico y estructural
            print("\n[3/6] Analizando BPM, beat grid y estructura musical...")
            grid = detect_beat_grid(y, sr)
            print(f"  ✓ BPM detectado: {grid.bpm:.1f}")
            structure = analyze_structure(y, sr, grid)
            print(f"  ✓ Secciones detectadas: {len(structure.sections)}")

            # 4. Plan de previa y síntesis de audio
            print("\n[4/6] Generando plan de previa y procesando cortes...")
            plan = build_preview_plan(structure)
            print(f"  ✓ Segmentos en plan: {len(plan.segments)}")

            cfg = load_cfg()
            cfg["preview_min_sec"] = 5.0
            cfg["preview_max_sec"] = 15.0

            preview_audio, preview_sr, seed = build_preview_audio(
                source_path=str(synth_src_wav),
                plan=plan,
                beat_grid=grid,
                cfg=cfg,
            )
            dur_out = preview_audio.shape[1] / preview_sr
            print(f"  ✓ Audio de previa procesado: {dur_out:.2f}s ({preview_audio.shape[0]} canales @ {preview_sr} Hz)")

            # 5. Exportación a WAV y MP3
            print("\n[5/6] Verificando exportación a WAV y MP3...")
            out_stem = tmp_path / "PREVIA - Selftest_Track"
            paths = {
                "wav": out_stem.with_suffix(".wav"),
                "mp3": out_stem.with_suffix(".mp3"),
            }
            exported = export_files(preview_audio, preview_sr, paths)
            assert len(exported) >= 1, "No se generó ningún archivo en exportación"

            for fmt, p in paths.items():
                if not p.exists() or p.stat().st_size == 0:
                    raise RuntimeError(f"Fallo al exportar formato {fmt.upper()}: archivo vacío o no existe")
                print(f"  ✓ {fmt.upper()} generado: {p.name} ({p.stat().st_size} bytes)")

            # 6. Motor de reproducción integrado (QMediaPlayer / QAudioOutput)
            print("\n[6/6] Verificando motor de reproducción de audio (QMediaPlayer / QAudioOutput)...")
            from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
            from PySide6.QtCore import QUrl
            player = QMediaPlayer()
            audio_out = QAudioOutput()
            player.setAudioOutput(audio_out)
            player.setSource(QUrl.fromLocalFile(str(paths["wav"])))

            import time
            for _ in range(50):
                app.processEvents()
                if player.mediaStatus() in (QMediaPlayer.MediaStatus.LoadedMedia, QMediaPlayer.MediaStatus.BufferedMedia, QMediaPlayer.MediaStatus.InvalidMedia):
                    break
                time.sleep(0.02)

            status = player.mediaStatus()
            dev_name = audio_out.device().description() or "Predeterminado"
            print(f"  ✓ Estado backend QMediaPlayer: {status.name} (dispositivo: {dev_name})")
            if status == QMediaPlayer.MediaStatus.InvalidMedia:
                raise RuntimeError("Backend de QtMultimedia reporta InvalidMedia: plugins multimedia no disponibles")

            # Liberar explícitamente el archivo para evitar bloqueos en Windows
            try:
                player.stop()
                player.setSource(QUrl())
                del player
                del audio_out
                import gc
                gc.collect()
                app.processEvents()
            except Exception:
                pass

        print("\n" + "=" * 60)
        print("✓ SELFTEST EXITOSO: Todos los componentes funcionan correctamente.")
        print("=" * 60)
        return 0

    except Exception as e:
        print("\n" + "!" * 60)
        print(f"✗ ERROR EN SELFTEST: {e}")
        traceback.print_exc()
        print("!" * 60)
        return 1


def _start_background_reverify() -> None:
    """Verifica la licencia con el servidor en cada arranque y luego cada 6 h, en un hilo aparte."""
    try:
        import threading
        import time as _time
        from src.licensing.license import reverify_if_due, REVERIFY_INTERVAL

        def _run():
            first = True
            while True:
                try:
                    _log_startup(f"Verificación automática de licencia: {reverify_if_due(force=first)}")
                except Exception as ex:      # nunca debe afectar a la app
                    _log_startup(f"Verificación de licencia falló: {ex}")
                first = False
                _time.sleep(REVERIFY_INTERVAL)

        threading.Thread(target=_run, name="license-reverify", daemon=True).start()
    except Exception as ex:
        _log_startup(f"No se pudo lanzar la verificación de licencia: {ex}")


def _reverify_expired_blocking(app) -> str:
    """
    La última verificación correcta fue hace más de 14 días: se verifica ahora mismo con la clave guardada,
    sin pedírsela al usuario. Si no hay conexión, ofrece reintentar o salir. Devuelve el estado resultante.
    """
    from PySide6.QtWidgets import QMessageBox
    from src import i18n
    from src.licensing.license import check_license, reverify_if_due, LicenseStatus
    while True:
        from src.ui.busy import run_busy           # v6.7.3: con aviso, sin ventana «No responde»
        outcome = run_busy(lambda: reverify_if_due(force=True), "Verificando tu licencia…")
        if outcome == "network":
            box = QMessageBox()
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("AutoPrevias")
            box.setText(i18n.tr("AutoPrevias necesita conectarse a Internet para verificar tu licencia "
                                "(lleva más de 14 días sin hacerlo).\nComprueba tu conexión y reintenta."))
            retry = box.addButton(i18n.tr("Reintentar"), QMessageBox.AcceptRole)
            box.addButton(i18n.tr("Salir"), QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is retry:
                continue
            return "quit"
        break
    return check_license()[0]


def _check_demo_on_startup() -> bool:
    """AutoPrevias Demo: 7 días gratis por equipo. Pasados (o si se manipula), pantalla de compra y la app no arranca."""
    try:
        from src import i18n
        i18n.init_from_config()
        i18n.install_auto_translate()
        from src.licensing.demo import check_demo
        st = check_demo(online=False)
        _log_startup(f"Demo: {st.status} (quedan {st.days_left} días)")
        if st.ok:
            _start_demo_sync()
            return True
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication(sys.argv)
        from src.ui.demo_dialog import DemoEndedDialog
        DemoEndedDialog(status=st.status).exec()
        return False
    except Exception as ex:
        _log_startup(f"Error en la comprobación de la demo: {ex}")
        return False        # la demo nunca falla en abierto


def _start_demo_sync() -> None:
    """Hilo en segundo plano: consulta al servidor (el primer arranque de este equipo no se puede reiniciar) cada 6 h."""
    try:
        import threading
        import time as _t

        def _run():
            while True:
                try:
                    from src.licensing.demo import check_demo
                    check_demo(online=True)
                except Exception as ex:
                    _log_startup(f"Sincronización de la demo falló: {ex}")
                _t.sleep(6 * 3600)
        threading.Thread(target=_run, name="demo-sync", daemon=True).start()
    except Exception:
        pass


def _check_license_on_startup() -> bool:
    """
    Comprueba la licencia al arrancar. Muestra la pantalla de activación
    si no hay licencia válida. Devuelve True si puede continuar.
    En modo desarrollo (sin BAKED_EDITION) siempre devuelve True.
    """
    try:
        from src.config import _get_baked_edition
        # En desarrollo (sin binario compilado) no bloquear
        if _get_baked_edition() is None:
            return True
    except Exception:
        return True

    try:
        from src.config import _get_baked_edition as _gbe
        if _gbe() == "demo":
            return _check_demo_on_startup()
    except Exception:
        pass

    try:
        from src import i18n
        i18n.init_from_config()          # el diálogo de activación también respeta el idioma
        i18n.install_auto_translate()
        from src.licensing.license import check_license, LicenseStatus
        from src.config import set_edition

        status, edition = check_license()

        if status == LicenseStatus.EXPIRED:
            # Verificación automática con la clave guardada (solo las licencias de versiones ≤3.1.0, que no
            # guardaban la clave, tendrán que escribirla una vez más)
            from PySide6.QtWidgets import QApplication
            _app0 = QApplication.instance() or QApplication(sys.argv)
            status = _reverify_expired_blocking(_app0)
            if status == "quit":
                return False
            from src.licensing.license import load_local as _ll
            edition = (_ll() or {}).get("edition", edition)

        if status == LicenseStatus.REVOKED:
            # Antes de pedir la clave, se confirma con el servidor: si la marca de revocada fue un error
            # puntual (p. ej. una versión anterior con el servicio caído), se limpia sola y el usuario no escribe nada.
            from src.licensing.license import reverify_if_due
            if reverify_if_due(force=True) == "ok":
                status, edition = check_license()

        if status == LicenseStatus.TERM_ENDED:
            # Licencia temporal (3 / 12 meses) caducada. Antes de bloquear se pregunta al servidor: el reloj del equipo
            # puede ir adelantado y la fecha de caducidad la manda siempre el servidor.
            from src.licensing.license import reverify_if_due, expires_on
            if reverify_if_due(force=True) == "ok":
                status, edition = check_license()
            if status == LicenseStatus.TERM_ENDED:
                from PySide6.QtWidgets import QApplication
                _app1 = QApplication.instance() or QApplication(sys.argv)
                from src.ui.activate import run_expired_flow
                got = run_expired_flow(None, edition=edition, expired_on=expires_on())
                if got:
                    set_edition(got)
                    _start_background_reverify()
                    return True
                return False

        if status in (LicenseStatus.VALID, LicenseStatus.GRACE):
            set_edition(edition)
            _start_background_reverify()
            return True

        # Sin licencia o expirada — mostrar pantalla de activación
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication(sys.argv)

        from src.ui.activate import ActivationDialog
        expired = (status == LicenseStatus.EXPIRED)
        reason = ""
        if status == LicenseStatus.REVOKED:
            from src.licensing.license import load_local
            reason = str((load_local() or {}).get("revoked") or "invalid")
        dlg = ActivationDialog(expired=expired, reason=reason)

        activated_edition = []

        def _on_activated(ed):
            activated_edition.append(ed)

        dlg.activated.connect(_on_activated)
        result = dlg.exec()

        if activated_edition:
            set_edition(activated_edition[0])
            _start_background_reverify()
            return True

        return False

    except Exception as ex:
        _log_startup(f"Error en verificación de licencia: {ex}")
        # En caso de error inesperado, dejar pasar para no bloquear
        return True


def main():
    _log_startup(f"Iniciando AutoPrevias v{__version__} (argv={sys.argv})")
    _log_startup(f"Plataforma: {sys.platform} | Python: {sys.version.split()[0]}")

    if "--version" in sys.argv or "-v" in sys.argv:
        print(f"AutoPrevias {__version__}")
        sys.exit(0)

    if "--selftest" in sys.argv:
        sys.exit(run_selftest())

    # Windows: arranque seguro. Si la vez anterior la app se cerró de golpe (cierre nativo), se cambia el motor de audio
    # de Qt y, si vuelve a pasar, se arranca en modo seguro. Se marca como correcto al salir con normalidad (atexit).
    if sys.platform == "win32":
        try:
            import atexit
            from src import winguard
            winguard.prepare(log=_log_startup)
            atexit.register(winguard.mark_ok, None, _log_startup)
        except Exception as _e:
            _log_startup(f"Arranque seguro no aplicado: {_e}")

    # Tema elegido en ⚙ Licencia y ajustes (Original / One Dark / Claro): debe instalarse ANTES de importar la interfaz
    try:
        from src import themes as _themes
        _log_startup(f"Tema: {_themes.install_from_config()}")
    except Exception as _e:
        _log_startup(f"Tema no aplicado: {_e}")

    # Forzar edición vía argumento (útil para launchers y pruebas)
    for _arg in sys.argv[1:]:
        if _arg.startswith("--edition="):
            _ed = _arg.split("=", 1)[1].strip().lower()
            if _ed in ("basic", "plus", "demo"):
                from src.config import set_edition
                set_edition(_ed)
                _log_startup(f"Edición forzada por argumento: {_ed}")
            break

    target = ""
    for arg in sys.argv[1:]:
        if not arg.startswith("-") and Path(arg).is_file():
            target = arg
            break

    try:
        _log_startup("Importando módulo de interfaz gráfica src.ui.app...")
        from src.ui.app import launch

        # ── Comprobación de licencia ──────────────────────────────────────
        # Solo en builds compilados (BAKED_EDITION presente) o si la config
        # tiene licencia guardada. En modo desarrollo se salta.
        _log_startup("Verificando licencia...")
        _license_ok = _check_license_on_startup()
        if not _license_ok:
            _log_startup("Licencia no válida — cerrando.")
            sys.exit(0)

        _log_startup("Módulo UI cargado. Invocando launch()...")
        launch(target)
    except Exception as e:
        err_msg = f"Error fatal al iniciar AutoPrevias:\n{e}\n\n{traceback.format_exc()}"
        _log_startup(err_msg)
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(
                    0,
                    f"Error al iniciar AutoPrevias:\n\n{e}\n\nDetalles técnicos guardados en:\n%TEMP%\\autoprevias_startup.log\n%LOCALAPPDATA%\\AutoPrevias\\startup.log",
                    "AutoPrevias - Error de arranque",
                    0x10,
                )
            except Exception:
                pass
        raise


if __name__ == "__main__":
    main()
