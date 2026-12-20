"""Porcentaje REAL del análisis (v7.0.0).

El análisis no puede contar «cuánto le falta» por dentro sin tocar el motor (y el motor no se toca: los
resultados tienen que salir idénticos). Así que el porcentaje se reparte por TIEMPO: cada paso ocupa en la
barra lo que tarda de verdad en este ordenador. Lo que tarda cada paso se aprende de los análisis anteriores
(segundos por minuto de audio, media móvil) y se guarda en la caché; la primera vez se usan valores medidos.

El trabajador del análisis dice en cada hito «estoy en el X % y espero llegar al Y % en Z segundos», y la
pantalla avanza sola con el reloj real entre hitos, sin pasarse nunca del siguiente hito ni saltar de golpe.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

# Segundos por minuto de audio (o por MB al cargar) en un equipo medio. Se afinan solos con el uso.
DEFAULTS = {
    "load_base": 0.35,      # abrir el archivo (y, la primera vez, preparar el motor)
    "load_per_mb": 0.035,   # decodificar
    "bpm_per_min": 1.25,    # BPM + rejilla de beats (la tonalidad va a la vez)
    "struct_per_min": 0.55, # estructura musical
    "plan_base": 0.05,      # plan de la previa
    "load_cold": 2.0,       # extra del PRIMER análisis tras abrir la app (se cargan librerías y se prepara el motor)
}
ALPHA = 0.35                # peso del último análisis en la media
_FILE = "analysis_timing.json"
_warm = False               # ¿ya hubo un análisis en esta sesión de la app? (el primero tarda más en cargar)


def _path() -> Path | None:
    try:
        from src.config import get_cache_dir
        d = Path(get_cache_dir())
        d.mkdir(parents=True, exist_ok=True)
        return d / _FILE
    except Exception:
        return None


def load_rates() -> dict:
    rates = dict(DEFAULTS)
    p = _path()
    try:
        if p and p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            for k, v in data.items():
                if k in rates and isinstance(v, (int, float)) and 0 < float(v) < 600:
                    rates[k] = float(v)
    except Exception:
        pass
    return rates


def save_rates(rates: dict) -> None:
    p = _path()
    if not p:
        return
    try:
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps({k: round(float(rates[k]), 5) for k in DEFAULTS}), encoding="utf-8")
        os.replace(tmp, p)
    except Exception:
        pass


def guess_minutes(path: str) -> float:
    """Duración aproximada antes de abrir el archivo (solo para repartir la barra al principio)."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return 4.0
    ext = Path(path).suffix.lower()
    if ext in (".wav", ".aif", ".aiff"):
        sec = size / (44100 * 2 * 2)
    elif ext == ".flac":
        sec = size / (44100 * 2 * 2 * 0.6)
    else:
        sec = size / 40000.0          # ~320 kbps
    return max(0.25, min(30.0, sec / 60.0))


class AnalysisEta:
    """Reparte el 0-100 % por el tiempo esperado de cada paso y aprende lo que tardó de verdad."""

    STAGES = ("load", "bpm", "struct", "plan")

    def __init__(self, path: str, rates: dict | None = None):
        self.rates = dict(rates or load_rates())
        try:
            self.mb = os.path.getsize(path) / 1e6
        except OSError:
            self.mb = 40.0
        self.minutes = guess_minutes(path)
        self.marks: dict[str, float] = {}
        self._t = {}
        self.pct = 0.0
        self.cold = not _warm
        self._ranges = self._plan_ranges(0.0, "load")

    # ── tiempos esperados ───────────────────────────────────────────────────
    def expected(self, stage: str) -> float:
        r = self.rates
        if stage == "load":
            return r["load_base"] + r["load_per_mb"] * self.mb + (r["load_cold"] if self.cold else 0.0)
        if stage == "bpm":
            return r["bpm_per_min"] * self.minutes
        if stage == "struct":
            return r["struct_per_min"] * self.minutes
        return r["plan_base"]

    def _plan_ranges(self, start_pct: float, first: str) -> dict:
        """Reparte lo que queda (hasta el 99 %; el último 1 % es «listo») según lo que tarda cada paso."""
        stages = self.STAGES[self.STAGES.index(first):]
        exp = [max(0.01, self.expected(s)) for s in stages]
        total = sum(exp)
        out, acc = {}, start_pct
        span = 99.0 - start_pct
        for s, e in zip(stages, exp):
            end = acc + span * e / total
            out[s] = (acc, end)
            acc = end
        return out

    # ── hitos ───────────────────────────────────────────────────────────────
    def begin(self, stage: str, now: float | None = None) -> tuple[float, float, float]:
        """Empieza un paso: devuelve (desde %, hasta %, segundos esperados)."""
        now = time.perf_counter() if now is None else now
        self._t[stage] = now
        a, b = self._ranges[stage]
        self.pct = a
        return a, b, self.expected(stage)

    def end(self, stage: str, now: float | None = None) -> float:
        now = time.perf_counter() if now is None else now
        t0 = self._t.get(stage)
        if t0 is not None:
            self.marks[stage] = max(0.0, now - t0)
        self.pct = self._ranges[stage][1]
        return self.pct

    def set_minutes(self, minutes: float) -> None:
        """Ya se conoce la duración real: se vuelve a repartir lo que queda desde donde va la barra."""
        self.minutes = max(0.05, float(minutes))
        nxt = [s for s in self.STAGES if s not in self.marks]
        if nxt:
            self._ranges.update(self._plan_ranges(self.pct, nxt[0]))

    def learn(self) -> dict:
        """Mezcla lo que acaba de tardar con lo aprendido y lo guarda."""
        r = self.rates
        m = self.marks

        def mix(key, value):
            if value > 0 and value < 600:
                r[key] = (1 - ALPHA) * r[key] + ALPHA * value

        if "load" in m:
            if self.cold:
                # primer análisis de la sesión: se aprende lo que cuesta «arrancar el motor»
                mix("load_cold", max(0.0, m["load"] - r["load_base"] - r["load_per_mb"] * self.mb))
            else:
                # la parte fija se queda; se aprende el coste por MB (con un mínimo para no dividir por casi cero)
                mix("load_per_mb", max(0.0, m["load"] - r["load_base"]) / max(1.0, self.mb))
        if "bpm" in m and self.minutes > 0.2:
            mix("bpm_per_min", m["bpm"] / self.minutes)
        if "struct" in m and self.minutes > 0.2:
            mix("struct_per_min", m["struct"] / self.minutes)
        if "plan" in m:
            mix("plan_base", m["plan"])
        save_rates(r)
        mark_warm()
        return r


def mark_warm() -> None:
    """El motor ya está cargado en esta sesión: los análisis siguientes no tienen el extra de arranque."""
    global _warm
    _warm = True
