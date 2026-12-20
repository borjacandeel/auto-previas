"""
AutoPrevias — Tipografía Inter en toda la app (v7.0.0).

Se cargan una sola vez los pesos de Inter incluidos en `assets/fonts` (Regular, Medium, SemiBold, Bold, ExtraBold,
Black y Black Italic; licencia SIL OFL 1.1) y la app entera la usa: así se ve igual en Windows y en macOS.
Coste: ~12 ms una vez al arrancar.
"""
from __future__ import annotations

FAMILY = "Inter"
FILES = ("Inter-Regular.ttf", "Inter-Medium.ttf", "Inter-SemiBold.ttf", "Inter-Bold.otf", "Inter-ExtraBold.ttf",
         "Inter-Black.ttf", "Inter-BlackItalic.otf")
_loaded: "bool | None" = None


def ensure() -> bool:
    """Registra las fuentes Inter en Qt (idempotente). Devuelve True si Inter está disponible."""
    global _loaded
    if _loaded is not None:
        return _loaded
    ok = False
    try:
        from PySide6.QtGui import QFontDatabase
        from src.config import get_assets_dir
        base = get_assets_dir() / "fonts"
        for name in FILES:
            f = base / name
            if f.exists() and QFontDatabase.addApplicationFont(str(f)) >= 0:
                ok = True
    except Exception:
        ok = False
    _loaded = ok
    return ok


def family() -> "str | None":
    return FAMILY if ensure() else None


def css_stack() -> str:
    """Lista de familias para las hojas de estilo: Inter y, si faltara, la del sistema."""
    import sys
    fallback = "'.AppleSystemUIFont', 'Helvetica Neue', Arial" if sys.platform == "darwin" else "'Segoe UI', Arial"
    return f"'{FAMILY}', {fallback}" if ensure() else fallback


def apply_to_app(app) -> None:
    """Fuente por defecto de la aplicación (también para los diálogos, que no heredan la hoja de estilo de la ventana)."""
    if app is None or not ensure():
        return
    from PySide6.QtGui import QFont
    f = QFont(app.font())
    f.setFamily(FAMILY)
    f.setHintingPreference(QFont.PreferNoHinting)
    app.setFont(f)
