"""AutoPrevias — ventanas modales que se liberan al cerrarse (v6.8.3).

Antes cada ventana abierta con `exec()` (⚙ Licencia, Historial, Lote, Atajos, Actualización…) se quedaba en memoria
hasta cerrar la app, con todos sus widgets e imágenes: en una sesión larga la memoria crecía sin parar.
`run(dlg)` la abre igual y, al cerrarse, la libera en cuanto vuelve el bucle de eventos (el código que sigue a `run`
puede leer todavía sus datos).
"""
from __future__ import annotations


def run(dlg) -> int:
    """`dlg.exec()` y después `dlg.deleteLater()`. Devuelve el resultado de `exec()`."""
    try:
        return dlg.exec()
    finally:
        free = getattr(dlg, "deleteLater", None)
        if free is not None:
            try:
                free()
            except RuntimeError:      # ya destruida
                pass
