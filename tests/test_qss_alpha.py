"""v7.0.1: en las hojas de estilo de Qt «#rrggbbaa» no existe (8 cifras = «#aarrggbb»): «{ACCENT}1a» salía de otro
color (la franja «DEMO GRATUITA»/«BÁSICA» se veía verde). Los colores con transparencia se escriben con themes.alpha()."""
import re
from pathlib import Path

from src.themes import alpha

ROOT = Path(__file__).resolve().parents[1]
_BAD = re.compile(r"\{[A-Za-z_0-9]+\}[0-9a-fA-F]{2}(?=[;\"' )])")


def test_alpha_da_rgba():
    assert alpha("#ff1e38", 0x1a) == "rgba(255, 30, 56, 26)"


def test_ningun_color_con_alfa_pegado_al_final():
    malos = [f"{p.relative_to(ROOT)}:{n}" for p in (ROOT / "src").rglob("*.py")
             for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if _BAD.search(line)]
    assert not malos, malos
