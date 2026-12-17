"""v6.8.1: el motor se «calienta» en segundo plano al abrir la app (el primer análisis va más rápido) sin cambiar nada."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def _sig(sec, seed):
    from src.analysis.bpm import SR_ANALYSIS
    sr = SR_ANALYSIS
    t = np.arange(int(sr * sec)) / sr
    rng = np.random.default_rng(seed)
    return (0.6 * np.sin(2 * np.pi * 55 * t) * np.exp(-((t * 2.1) % 1) * 12)
            + 0.05 * rng.standard_normal(len(t))).astype(np.float32), sr


def test_calentar_no_cambia_los_resultados():
    from src import lazylib
    from src.analysis.bpm import detect_beat_grid
    from src.analysis.structure import analyze_structure
    y, sr = _sig(40, 3)
    g1 = detect_beat_grid(y, sr)
    s1 = analyze_structure(y, sr, g1)
    assert lazylib.warm_engine(seconds=8.0, stop=lambda: False)
    g2 = detect_beat_grid(y, sr)
    s2 = analyze_structure(y, sr, g2)
    assert g1.bpm == g2.bpm and np.array_equal(g1.beat_times, g2.beat_times)
    assert [(x.type, x.start_time, x.end_time) for x in s1.sections] == \
           [(x.type, x.start_time, x.end_time) for x in s2.sections]


def test_calentar_no_borra_la_cache_de_un_analisis_de_verdad():
    from src import lazylib
    from src.analysis import fastdsp
    y, _sr = _sig(10, 4)
    fastdsp.clear_hpss_cache()
    fastdsp.hpss_cached(y, margin=3.0, which="perc")
    key = fastdsp._CACHE.get("key")
    assert key is not None
    assert lazylib.warm_engine(seconds=6.0, stop=lambda: True) is False   # cortado nada más empezar
    assert fastdsp._CACHE.get("key") == key
    fastdsp.clear_hpss_cache_if(np.zeros(5000, dtype=np.float32))         # otra señal: no toca la caché
    assert fastdsp._CACHE.get("key") == key
    fastdsp.clear_hpss_cache_if(y)
    assert fastdsp._CACHE.get("key") is None


def test_un_analisis_de_verdad_corta_el_calentamiento():
    from src import lazylib
    calls = []
    assert lazylib.warm_engine(seconds=6.0, stop=lambda: calls.append(1) or len(calls) > 1) is False


def test_cache_de_numba_en_carpeta_del_usuario(tmp_path):
    env = dict(os.environ, HOME=str(tmp_path), LOCALAPPDATA=str(tmp_path), XDG_CACHE_HOME=str(tmp_path / "c"))
    env.pop("NUMBA_CACHE_DIR", None)
    code = ("import os,sys; sys.path.insert(0, r'%s'); import src; print(os.environ.get('NUMBA_CACHE_DIR',''))" % ROOT)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=120)
    d = out.stdout.strip().splitlines()[-1]
    assert d and Path(d).is_dir() and str(tmp_path) in d, out.stdout + out.stderr
