"""AutoPrevias v7.2 — Lo que dura de verdad la previa, sin generarla.

La duración final no es la suma de los cortes: la variación de BPM la acorta un poco y el arranque y el frenazo de vinilo
la alargan (un segundo del tema a velocidad de disco parándose suena durante ~3,5 s). Aquí se hace la MISMA cuenta que
`engine/export.build_preview_audio` (misma curva de tempo, misma semilla), a baja resolución: menos de 1 ms.

Hasta la 7.1 se dividía entre un 1,075 fijo, de cuando la variación era del 15 %: una previa de «2 min» salía de 2:10."""
from __future__ import annotations

import math

SR = 50                              # puntos por segundo: de sobra para una curva que cambia en varios segundos
SPIN_MIN = 0.08                      # igual que en export.py
_SPIN_K = 1.0 / math.sqrt(SPIN_MIN)  # media de 1/velocidad en la rampa de coseno 0,08 → 1 (integral exacta)
JOIN = 0.040                         # fundido entre cortes que no son seguidos


def _spin(cfg: dict, which: str) -> float:
    if str(cfg.get(f"{which}_mode", "vinyl")).lower() == "original":
        return 0.0
    return max(0.2, min(float(cfg.get(f"{which}_spin_sec", 1.0)), 6.0))


def joins(spans) -> int:
    """Cuántos empalmes con fundido hay (los trozos seguidos en el tema se unen sin fundido)."""
    spans = list(spans)
    return sum(1 for (_a, e0), (s1, _b) in zip(spans, spans[1:]) if abs(s1 - e0) > 0.08)


def output_seconds(raw: float, cfg: dict, bpm: float = 128.0, seed: int | None = 0, n_joins: int = 0) -> float:
    """Segundos que durará la previa hecha con `raw` segundos de tema y estos ajustes."""
    import numpy as np
    raw = float(raw) - JOIN * max(0, int(n_joins))
    if raw <= 0.1:
        return max(0.0, raw)
    from src.engine.variations import make_custom_rate_envelope, make_rate_envelope
    n = max(8, int(raw * SR))
    events = cfg.get("tempo_events") or []
    if cfg.get("tempo_mode") == "manual" and events:
        env, _ = make_custom_rate_envelope(n, SR, base_bpm=float(bpm or 128.0), events=events)
    else:
        env, _ = make_rate_envelope(n, SR, 1.0 + float(cfg.get("tempo_min_pct", 0.0)) / 100,
                                    1.0 + float(cfg.get("tempo_max_pct", 15.0)) / 100, seed=int(seed or 0))
    env = env.astype(np.float64)
    k_in, k_out = min(_spin(cfg, "start"), raw / 4), min(_spin(cfg, "end"), raw / 4)
    i, j = int(round(k_in * SR)), n - int(round(k_out * SR))
    body_env = env[i:j] if j > i else env
    body_raw = max(0.0, raw - k_in - k_out)
    if str(cfg.get("speed_mode", "vinyl")).lower() == "keylock":
        body = body_raw / max(0.85, min(1.35, float(body_env.mean())))
    else:
        body = body_raw * float((1.0 / np.clip(body_env, 0.05, 3.0)).mean())
    out = body
    if k_in:
        out += k_in * _SPIN_K / float(env[:max(1, i)].mean())
    if k_out:
        out += k_out * _SPIN_K / float(env[min(j, n - 1):].mean())
    return out


def plan_seconds(plan, cfg: dict, bpm: float = 128.0, seed: int | None = 0) -> float:
    spans = [(float(s.source_start), float(s.source_end)) for s in plan.segments]
    return output_seconds(sum(b - a for a, b in spans), cfg, bpm, seed, joins(spans))


def build_plan(analysis, seconds: float, cfg: dict, bpm: float | None = None, seed: int | None = 0):
    """Plan de cortes automáticos para que la previa dure `seconds` de verdad con estos ajustes."""
    from src.analysis.segments import build_preview_plan
    bpm = float(bpm or getattr(analysis, "bpm", 0) or 128.0)
    if seconds <= 45:                                     # 15 s y 30 s: el planificador trabaja en segundos de tema
        plan = build_preview_plan(analysis, target_duration_sec=raw_for(seconds, cfg, bpm, seed, 1), cfg=cfg)
    else:
        raw = raw_for(seconds, cfg, bpm, seed, 2)
        plan = build_preview_plan(analysis, stretch_factor=raw / seconds, target_duration_sec=float(seconds), cfg=cfg)
    plan.estimated_duration_after_stretch = plan_seconds(plan, cfg, bpm, seed)
    return plan


def raw_for(goal: float, cfg: dict, bpm: float = 128.0, seed: int | None = 0, n_joins: int = 2) -> float:
    """Cuántos segundos de tema hacen falta para que la previa dure `goal` segundos."""
    lo, hi = 0.5, max(4.0, float(goal) * 1.6)
    for _ in range(14):
        mid = (lo + hi) / 2
        if output_seconds(mid, cfg, bpm, seed, n_joins) > goal:
            hi = mid
        else:
            lo = mid
    return lo
