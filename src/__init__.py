"""AutoPrevias package root."""
from src.compat import apply_early_patches

# v6.7.3: librosa ya no se carga al abrir la app (más de 1 s); se carga y parchea al usarse (src/lazylib.py)
apply_early_patches()
