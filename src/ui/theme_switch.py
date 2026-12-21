"""
AutoPrevias — cambiar de tema sin que se note el reinicio (v7.2).

El tema se aplica al arrancar (toda la interfaz se construye con él), así que hay que volver a abrir la app. Para que
parezca un fundido y no un reinicio:

  1. Un círculo con los colores del tema nuevo crece desde donde se pulsó hasta tapar la ventana.
  2. Con la ventana tapada se guarda el trabajo (`autosave`) y la posición de la ventana, y se abre la app nueva.
  3. La app nueva aparece en el mismo sitio, con la misma pantalla de color, sin apertura y con el trabajo como estaba;
     avisa a la vieja (borrando el archivo de relevo), que se cierra detrás, y descubre la ventana con otro círculo.

Si algo falla o tarda demasiado, la app vieja se cierra igualmente a los 9 s. Sin animaciones se hace lo mismo sin fundido.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

ARG = "--theme-switch"
FRESH_SEC = 60.0


def handoff_file() -> Path:
    from src.config import get_user_data_dir
    return get_user_data_dir() / "theme_switch.json"


def read_handoff() -> dict | None:
    """Datos del relevo si los acaba de dejar la ventana anterior (si son viejos, no valen)."""
    try:
        d = json.loads(handoff_file().read_text(encoding="utf-8"))
        return d if time.time() - float(d.get("ts", 0)) < FRESH_SEC else None
    except Exception:
        return None


def clear_handoff() -> None:
    try:
        handoff_file().unlink(missing_ok=True)
    except OSError:
        pass


class ThemeCover(QWidget):
    """Pantalla del color del tema con su nombre. `reveal` 0→1: el círculo tapa la ventana; `hole` 0→1: la descubre."""

    def __init__(self, host: QWidget, key: str, center: QPoint | None = None):
        super().__init__(host)
        from src import themes
        t = themes.get(key)
        self._c = {k: themes.raw_qcolor(v) for k, v in zip(("bg", "card", "accent", "text"), t.swatch)}
        self._label = _tr(t.label)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setGeometry(host.rect())
        self._center = QPointF(center) if center is not None else QPointF(host.rect().center())
        self.k = 0.0
        self.opening = False
        self.show()
        self.raise_()

    def _far(self) -> float:
        c, w, h = self._center, self.width(), self.height()
        return max(math.hypot(c.x() - x, c.y() - y) for x in (0, w) for y in (0, h)) + 4

    def set_k(self, k: float):
        self.k = float(k)
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self._far() * self.k
        full = QRectF(self.rect())
        if self.opening:                                        # la pantalla se abre: se pinta lo de fuera del círculo
            path = QPainterPath()
            path.addRect(full)
            if r > 0:
                hole = QPainterPath()
                hole.addEllipse(self._center, r, r)
                path = path.subtracted(hole)
            p.fillPath(path, self._c["bg"])
        elif self.k >= 0.999:
            p.fillRect(full, self._c["bg"])
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(self._c["bg"])
            p.drawEllipse(self._center, r, r)
        if 0.0 < self.k < 0.999:                                # borde luminoso con el acento del tema
            for w, a in ((16.0, 0.10), (8.0, 0.22), (2.5, 0.95)):
                col = QColor(self._c["accent"])
                col.setAlphaF(a * (1.0 - self.k * 0.35))
                pen = p.pen()
                pen.setStyle(Qt.SolidLine)
                pen.setColor(col)
                pen.setWidthF(w)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(self._center, r, r)
        a = max(0.0, 1.0 - self.k * 3.0) if self.opening else max(0.0, (self.k - 0.55) / 0.45)
        if a > 0:
            p.setOpacity(min(1.0, a))
            f = QFont(self.font())
            f.setPixelSize(26)
            f.setWeight(QFont.Black)
            p.setFont(f)
            p.setPen(self._c["text"])
            p.drawText(full, Qt.AlignCenter, self._label)
            y = full.center().y() + 30
            p.setPen(Qt.NoPen)
            for i, name in enumerate(("card", "accent", "text")):
                p.setBrush(self._c[name])
                p.drawEllipse(QPointF(full.center().x() + (i - 1) * 20, y), 5, 5)
        p.end()


def _tr(s: str) -> str:
    from src.i18n import tr
    return tr(s)


# ── ventana vieja ────────────────────────────────────────────────────────────────────────────────────────────────────

def start(window, key: str, center: QPoint | None = None) -> None:
    """Tapa `window` con el tema `key`, guarda el trabajo, abre la app nueva y se cierra cuando la nueva ya se ve."""
    from src.ui import anim
    try:
        pl = getattr(window.results_built(), "_player", None)
        if pl is not None and pl.is_playing():
            pl.toggle_play()
    except Exception:
        pass
    cover = ThemeCover(window, key, center)
    window._theme_cover = cover
    anim.animate_value(cover, 0.0, 1.0, 460, cover.set_k, finished=lambda: QTimer.singleShot(
        20, window, lambda: _handoff(window, key)), key="_cover_anim")


def _handoff(window, key: str) -> None:
    from PySide6.QtWidgets import QApplication

    from src import autosave, themes
    has_project = False
    try:
        has_project = bool(window.autosave_now())
    except Exception:
        pass
    g = window.geometry()
    data = {"ts": time.time(), "geometry": [g.x(), g.y(), g.width(), g.height()], "maximized": bool(window.isMaximized()),
            "fullscreen": bool(window.isFullScreen()), "project": has_project, "theme": key}
    f = handoff_file()
    try:
        f.write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass
    autosave.end_session()                          # (no es un cierre inesperado)
    try:
        import sys
        if sys.platform == "win32":
            from src import winguard
            winguard.mark_ok(None)
    except Exception:
        pass
    if not themes.restart_application([ARG]):
        clear_handoff()
        cover = getattr(window, "_theme_cover", None)
        if cover is not None:
            cover.deleteLater()
            window._theme_cover = None
        try:
            window._set_progress(0, "⚠ No se pudo reiniciar: cierra AutoPrevias y vuelve a abrirla para ver el tema nuevo")
        except Exception:
            pass
        return
    t0 = time.monotonic()
    timer = QTimer(window)
    timer.setInterval(60)

    def _poll():
        if f.exists() and time.monotonic() - t0 < 9.0:
            return
        timer.stop()
        QTimer.singleShot(120, window, QApplication.quit)
    timer.timeout.connect(_poll)
    timer.start()
    window._theme_poll = timer


# ── ventana nueva ────────────────────────────────────────────────────────────────────────────────────────────────────

def finish(window, data: dict, on_done=None) -> None:
    """Enseña `window` donde estaba la anterior, tapada con el mismo color; recupera el trabajo y la descubre."""
    from src.ui import anim
    try:
        x, y, w, h = (int(v) for v in data.get("geometry") or [])
        window.setGeometry(x, y, w, h)
    except Exception:
        pass
    window.setWindowOpacity(1.0)
    (window.showFullScreen if data.get("fullscreen") else
     window.showMaximized if data.get("maximized") else window.show)()
    cover = ThemeCover(window, str(data.get("theme") or "")) if anim.enabled() else None
    if cover is not None:
        cover.set_k(1.0)
        cover.repaint()

    def _open():
        clear_handoff()                             # la vieja ya se puede cerrar: esta está delante, con el mismo color
        if data.get("project"):
            try:
                window.resume_autosave(silent=True)
            except Exception:
                pass
        if cover is None:
            if on_done:
                on_done()
            return
        cover.setGeometry(window.rect())
        cover.raise_()

        def _uncover():
            cover.opening = True
            cover.raise_()
            anim.animate_value(cover, 0.0, 1.0, 560, cover.set_k, finished=_end, key="_cover_anim")

        def _end():
            cover.hide()
            cover.deleteLater()
            if on_done:
                on_done()
        QTimer.singleShot(420 if data.get("project") else 160, cover, _uncover)
    QTimer.singleShot(60, window, _open)
