"""AutoPrevias — «⇄ Comparar»: mismo momento del tema en la previa y en el original (v7.2). Función pura."""
from __future__ import annotations


def map_time(segs, preview_dur: float, t: float, to_preview: bool) -> float:
    """`segs` = [(inicio, fin)] de los cortes en el original, en el orden en que suenan en la previa.

    · to_preview=False: segundo de la previa → segundo del original.
    · to_preview=True:  segundo del original → segundo de la previa (si ese trozo no está en la previa, el principio del
      corte más cercano)."""
    segs = [(float(a), float(b)) for a, b in segs if float(b) > float(a)]
    raw = sum(b - a for a, b in segs)
    if not segs or raw <= 0 or preview_dur <= 0:
        return max(0.0, float(t))
    k = preview_dur / raw                                   # la previa se acelera y se une con transiciones
    if not to_preview:
        x = min(max(0.0, float(t)) / k, raw - 1e-6)
        for a, b in segs:
            if x < b - a:
                return a + x
            x -= b - a
        return segs[-1][1]
    acc, best = 0.0, None
    for a, b in segs:
        if a <= t < b:
            return (acc + (t - a)) * k
        d = min(abs(t - a), abs(t - b))
        if best is None or d < best[0]:
            best = (d, acc * k)
        acc += b - a
    return best[1]
