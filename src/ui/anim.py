"""
AutoPrevias — Animaciones de interfaz (sutiles y baratas).

Todas respetan el ajuste «Rendimiento»: en modo «Ahorro de recursos» (o con AUTOPREVIAS_NO_ANIM=1)
los cambios se hacen al instante, sin animar. Cada animación se guarda en el propio widget para que
no la recoja el recolector de basura mientras corre.
"""
from __future__ import annotations

import os
import re

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QTimer, QVariantAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

from src.ui import frameclock as _fc     # v6.9.0: todas las animaciones a ≥120 fps (la frecuencia de la pantalla)

_MAX = 16777215          # QWIDGETSIZE_MAX
_NUM = re.compile(r"^\d+(\.\d+)?$")


_REDUCE = None


def os_reduce_motion() -> bool:
    """True si el sistema operativo pide «reducir movimiento» (macOS: Accesibilidad → Pantalla; Windows: efectos de
    animación desactivados). Se consulta una sola vez."""
    global _REDUCE
    if _REDUCE is not None:
        return _REDUCE
    _REDUCE = False
    try:
        import subprocess
        import sys
        if sys.platform == "darwin":
            r = subprocess.run(["defaults", "read", "com.apple.universalaccess", "reduceMotion"],
                               capture_output=True, text=True, timeout=1.5)
            _REDUCE = r.stdout.strip() == "1"
        elif sys.platform == "win32":
            import ctypes
            on = ctypes.c_int(1)
            ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)   # SPI_GETCLIENTAREAANIMATION
            _REDUCE = on.value == 0
    except Exception:
        _REDUCE = False
    return _REDUCE


def enabled() -> bool:
    """False con el modo «Ahorro de recursos», con «reducir movimiento» del sistema o con AUTOPREVIAS_NO_ANIM=1."""
    if os.environ.get("AUTOPREVIAS_NO_ANIM") == "1":
        return False
    force = os.environ.get("AUTOPREVIAS_FORCE_ANIM") == "1"
    if not force and os_reduce_motion():
        return False
    try:
        from src import perf
        return force or perf.get_mode() != "low"
    except Exception:
        return True


def fade_in(widget: QWidget, ms: int = 280, delay: int = 0) -> None:
    """El widget aparece con un fundido (de transparente a opaco)."""
    if widget is None or not enabled():
        return

    def _start():
        try:
            ex = widget.graphicsEffect()
            if ex is not None and ex is not getattr(widget, "_fade_pre", None) and not ex.property("hoverfx"):
                return                                  # ya tiene un efecto propio (sombra de una tarjeta…): no se pisa
            eff = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(eff)
            anim = QPropertyAnimation(eff, b"opacity", widget)
            anim.setDuration(ms)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.finished.connect(lambda: widget.setGraphicsEffect(None))
            widget._fade_anim = anim
            _fc.run(anim)
        except RuntimeError:
            pass                                    # el widget ya no existe

    eff0 = None
    if delay > 0:
        eff0 = QGraphicsOpacityEffect(widget)       # invisible hasta que le toque
        eff0.setOpacity(0.0)
        widget.setGraphicsEffect(eff0)
        widget._fade_pre = eff0
        QTimer.singleShot(delay, _start)
    else:
        _start()


def stagger_fade_in(widgets, step_ms: int = 60, ms: int = 260) -> None:
    """Varios widgets aparecen uno tras otro."""
    for i, w in enumerate(widgets):
        fade_in(w, ms=ms, delay=i * step_ms)


def reveal(widget: QWidget, show: bool, ms: int = 220) -> None:
    """Muestra u oculta el widget desplegándolo/plegándolo en altura (como un cajón)."""
    if widget is None:
        return
    old = getattr(widget, "_reveal_anim", None)
    if old is not None:
        old.stop()
    if not enabled():
        widget.setMaximumHeight(_MAX)
        widget.setVisible(show)
        return
    if show:
        if widget.isVisible() and widget.maximumHeight() == _MAX:
            return
        widget.setMaximumHeight(0)
        widget.setVisible(True)
        target = max(1, widget.sizeHint().height())
        anim = QVariantAnimation(widget)
        anim.setDuration(ms)
        anim.setStartValue(0)
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(lambda v: widget.setMaximumHeight(int(v)))
        anim.finished.connect(lambda: widget.setMaximumHeight(_MAX))
    else:
        if not widget.isVisible():
            widget.setMaximumHeight(_MAX)
            return
        anim = QVariantAnimation(widget)
        anim.setDuration(int(ms * 0.8))
        anim.setStartValue(widget.height())
        anim.setEndValue(0)
        anim.setEasingCurve(QEasingCurve.InCubic)
        anim.valueChanged.connect(lambda v: widget.setMaximumHeight(int(v)))

        def _done():
            widget.setVisible(False)
            widget.setMaximumHeight(_MAX)
        anim.finished.connect(_done)
    widget._reveal_anim = anim
    _fc.run(anim)


def count_up(setter, text: str, ms: int = 650, owner: QWidget | None = None) -> None:
    """Muestra `text`; si es un número, lo cuenta desde 0 hasta el valor (con los mismos decimales).
    `setter(str)` pinta el texto en cada paso."""
    if not enabled() or not _NUM.match(str(text).strip()):
        setter(text)
        return
    target = float(text)
    dec = len(text.split(".")[1]) if "." in text else 0
    if target == 0:
        setter(text)
        return
    anim = QVariantAnimation(owner)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(target)
    anim.setEasingCurve(QEasingCurve.OutCubic)
    anim.valueChanged.connect(lambda v: setter(f"{float(v):.{dec}f}"))
    anim.finished.connect(lambda: setter(text))
    if owner is not None:
        old = getattr(owner, "_count_anim", None)
        if old is not None:
            old.stop()
        owner._count_anim = anim
    _fc.run(anim)


def pulse_border(widget: QWidget, base_qss: str, hot_qss: str, ms: int = 220) -> None:
    """Cambio de estilo con un destello corto (hot) y vuelta al normal (base)."""
    if not enabled():
        widget.setStyleSheet(base_qss)
        return
    widget.setStyleSheet(hot_qss)
    QTimer.singleShot(ms, widget, lambda: widget.setStyleSheet(base_qss))   # no salta si el widget ya no existe


# ═══════════════════════════ 4.1: animaciones por toda la app ═══════════════════════════

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, Qt as _Qt                   # noqa: E402
from PySide6.QtGui import QColor                                                    # noqa: E402
from PySide6.QtWidgets import (QAbstractButton, QApplication, QDialog, QGraphicsDropShadowEffect,  # noqa: E402
                               QProgressBar, QPushButton, QToolButton)

GLOW_COLOR = (255, 30, 56)          # el carmesí de AutoPrevias


def animate_value(owner, start: float, end: float, ms: int, setter, easing=QEasingCurve.OutCubic, finished=None,
                  key: str = "_va"):
    """Anima un número de `start` a `end` llamando a `setter(valor)`. Guarda la animación en `owner` (con `key`) y
    para la anterior con la misma clave. Sin animaciones activadas, aplica el valor final al instante."""
    old = getattr(owner, key, None) if owner is not None else None
    if old is not None:
        try:
            old.stop()
        except RuntimeError:
            pass
    if not enabled() or ms <= 0:
        setter(end)
        if finished:
            finished()
        return None
    a = QVariantAnimation(owner)
    a.setDuration(ms)
    a.setStartValue(float(start))
    a.setEndValue(float(end))
    a.setEasingCurve(easing)

    def _step(v):
        try:
            setter(float(v))
        except RuntimeError:
            a.stop()                                   # el objeto ya no existe
    a.valueChanged.connect(_step)

    def _done():
        try:
            setter(float(end))
            if finished:
                finished()
        except RuntimeError:
            pass
    a.finished.connect(_done)
    if owner is not None:
        setattr(owner, key, a)
    _fc.run(a)
    return a


# ── botones con vida: brillo al pasar el ratón y «hundido» al pulsar ──────────────────────────────

class PressGlow(QGraphicsDropShadowEffect):
    """Brillo del botón que además sabe HUNDIRSE (v7.2): `press` va de 0 (suelto) a 1 (pulsado) y el botón entero, con su
    texto y su icono, se encoge unos píxeles hacia dentro. Suelto cuesta lo mismo que el brillo de siempre."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._press = 0.0

    def press(self) -> float:
        return self._press

    def set_press(self, v: float):
        if abs(v - self._press) > 1e-4:
            self._press = float(v)
            self.update()

    def draw(self, painter):
        k = self._press
        if abs(k) < 0.004 or self.blurRadius() <= 0:             # (sin brillo, Qt pinta directo y no se puede encoger)
            super().draw(painter)
            return
        try:
            src = self.sourceBoundingRect(Qt.DeviceCoordinates)
            box = self.boundingRectFor(src).toAlignedRect()
            dpr = painter.device().devicePixelRatioF()
            pix = QPixmap(max(1, int(round(box.width() * dpr))), max(1, int(round(box.height() * dpr))))
            pix.setDevicePixelRatio(dpr)
            pix.fill(Qt.transparent)
            q = QPainter(pix)
            q.setWindow(box)                                     # (la sombra de Qt ignora las transformaciones, no la ventana)
            q.setViewport(0, 0, box.width(), box.height())
            super().draw(q)
            q.end()
            dx = min(3.2, src.width() * 0.035) * k
            dy = min(2.0, src.height() * 0.05) * k
            sx, sy = 1.0 - 2.0 * dx / max(1.0, src.width()), 1.0 - 2.0 * dy / max(1.0, src.height())
            c = src.center()
            painter.save()
            painter.setWorldTransform(QTransform())
            painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
            painter.translate(c)
            painter.scale(sx, sy)
            painter.translate(-c)
            painter.drawPixmap(box.topLeft(), pix)
            painter.restore()
        except Exception:
            super().draw(painter)


class ButtonFx(QObject):
    """Filtro de eventos de TODA la aplicación: los botones reales (no los iconos diminutos de las tablas) brillan
    al pasar el ratón y se «hunden» un instante al pulsarlos. El efecto se crea al primer paso del ratón y se quita
    al salir, así que no cuesta nada en reposo."""

    def __init__(self, app):
        super().__init__(app)

    @staticmethod
    def _eligible(w) -> bool:
        if not isinstance(w, (QPushButton, QToolButton)) and not w.property("pressfx"):
            return False
        if not w.isEnabled():
            return False
        if w.property("nofx") or w.height() < 22 or w.width() < 28:
            return False
        ex = w.graphicsEffect()
        return ex is None or bool(ex.property("hoverfx"))

    @staticmethod
    def _effect(w, create: bool):
        ex = w.graphicsEffect()
        if isinstance(ex, QGraphicsDropShadowEffect) and ex.property("hoverfx"):
            return ex
        if not create or w.graphicsEffect() is not None:
            return None
        ex = PressGlow(w)
        ex.setOffset(0, 0)
        ex.setBlurRadius(0)
        ex.setColor(QColor(*GLOW_COLOR, 0))
        ex.setProperty("hoverfx", True)
        w.setGraphicsEffect(ex)
        return ex

    @staticmethod
    def _glow_to(w, blur: float, alpha: int, ms: int, offset_y: float = 0.0, remove_at_end: bool = False):
        ex = ButtonFx._effect(w, True)
        if ex is None:
            return
        start_b, start_a = ex.blurRadius(), ex.color().alpha()

        def _set(t):
            try:
                ex.setBlurRadius(start_b + (blur - start_b) * t)
                ex.setColor(QColor(*GLOW_COLOR, int(start_a + (alpha - start_a) * t)))
                ex.setOffset(0, offset_y * t)
            except RuntimeError:
                pass

        def _fin():
            if remove_at_end:
                try:
                    if w.graphicsEffect() is ex:
                        w.setGraphicsEffect(None)
                except RuntimeError:
                    pass
        animate_value(w, 0.0, 1.0, ms, _set, QEasingCurve.OutCubic, _fin, key="_glow_anim")

    @staticmethod
    def _press_to(w, target: float, ms: int, easing, remove_at_end: bool = False):
        """Hunde (1) o suelta (0) el botón. Con `remove_at_end` quita el efecto al terminar (tarjetas sin brillo)."""
        ex = w.graphicsEffect()
        if not isinstance(ex, PressGlow):
            return
        if target > 0 and ex.blurRadius() < 1:
            ex.setBlurRadius(1)

        def _fin():
            if remove_at_end and w.graphicsEffect() is ex:
                w.setGraphicsEffect(None)
        animate_value(w, ex.press(), target, ms, ex.set_press, easing, _fin, key="_press_anim")

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t not in (QEvent.Enter, QEvent.Leave, QEvent.MouseButtonPress, QEvent.MouseButtonRelease,
                     QEvent.EnabledChange):
            return False
        is_btn = isinstance(obj, (QPushButton, QToolButton))
        if not (is_btn or (isinstance(obj, QWidget) and obj.property("pressfx"))) or not enabled():
            return False
        try:
            if t == QEvent.EnabledChange:
                if not obj.isEnabled() and self._effect(obj, False) is not None:
                    obj.setGraphicsEffect(None)
            elif t == QEvent.MouseButtonPress:
                if self._effect(obj, self._eligible(obj)) is not None and is_btn:
                    self._glow_to(obj, 7, 190, 70)                        # el brillo se recoge…
                self._press_to(obj, 1.0, 70, QEasingCurve.OutQuad)        # …y el botón se hunde
            elif t == QEvent.MouseButtonRelease:
                if is_btn and self._effect(obj, False) is not None:
                    self._glow_to(obj, 16, 120, 140)
                self._press_to(obj, 0.0, 260, QEasingCurve.OutBack, remove_at_end=not is_btn)       # vuelve con rebote
            elif not is_btn:
                pass
            elif t == QEvent.Enter and self._eligible(obj):
                self._glow_to(obj, 16, 120, 140)
            elif t == QEvent.Leave and self._effect(obj, False) is not None:
                self._press_to(obj, 0.0, 160, QEasingCurve.OutQuad)
                self._glow_to(obj, 0, 0, 160, remove_at_end=True)
        except RuntimeError:
            pass
        return False


def install_button_fx(app) -> None:
    """Instala el brillo de botones en toda la aplicación (una sola vez)."""
    if app is None or getattr(app, "_button_fx", None) is not None:
        return
    app._button_fx = ButtonFx(app)
    app.installEventFilter(app._button_fx)


def pulse_glow(btn: QWidget, on: bool, lo: float = 8, hi: float = 26, ms: int = 1500) -> None:
    """El botón «respira»: un brillo que sube y baja mientras `on` (p. ej. ▶ GENERAR cuando está listo)."""
    anim = getattr(btn, "_pulse_anim", None)
    if anim is not None:
        try:
            anim.stop()
        except RuntimeError:
            pass
        btn._pulse_anim = None
    if not on or not enabled():
        ex = btn.graphicsEffect()
        if ex is not None and ex.property("pulsefx"):
            btn.setGraphicsEffect(None)
        btn.setProperty("nofx", False)
        return
    ex = btn.graphicsEffect()
    if ex is None or not ex.property("pulsefx"):
        ex = PressGlow(btn)
        ex.setOffset(0, 0)
        ex.setProperty("pulsefx", True)
        btn.setGraphicsEffect(ex)
    btn.setProperty("nofx", True)                    # el brillo de pasar el ratón no pisa este
    a = QVariantAnimation(btn)
    a.setStartValue(0.0)
    a.setKeyValueAt(0.5, 1.0)
    a.setEndValue(0.0)
    a.setDuration(ms)
    a.setLoopCount(-1)
    a.setEasingCurve(QEasingCurve.InOutSine)

    def _step(v):
        try:
            v = float(v)
            ex.setBlurRadius(lo + (hi - lo) * v)
            ex.setColor(QColor(*GLOW_COLOR, int(70 + 110 * v)))
        except RuntimeError:
            a.stop()
    a.valueChanged.connect(_step)
    btn._pulse_anim = a
    _fc.run(a)


# ── pantallas y ventanas ────────────────────────────────────────────────────────────────────────

def slide_fade_in(widget: QWidget, dx: int = 36, dy: int = 0, ms: int = 380) -> None:
    """La pantalla entra deslizándose unos píxeles y apareciendo (más elegante que solo el fundido)."""
    if widget is None or not enabled():
        return
    try:
        base = widget.pos()
        eff = QGraphicsOpacityEffect(widget)
        eff.setOpacity(0.0)
        widget.setGraphicsEffect(eff)
        grp = getattr(widget, "_slide_anim", None)
        if grp is not None:
            grp.stop()

        def _frame(t):
            try:
                eff.setOpacity(min(1.0, t * 1.35))
                widget.move(base.x() + int(dx * (1 - t)), base.y() + int(dy * (1 - t)))
            except RuntimeError:
                pass

        def _end():
            try:
                widget.move(base)
                widget.setGraphicsEffect(None)
                lay = widget.parentWidget().layout() if widget.parentWidget() else None
                if lay is not None:
                    lay.activate()
            except RuntimeError:
                pass
        widget._slide_anim = animate_value(widget, 0.0, 1.0, ms, _frame, QEasingCurve.OutCubic, _end, key="_slide_anim")
    except RuntimeError:
        pass


def fade_window_in(win: QWidget, ms: int = 170) -> None:
    """Una ventana (diálogo) aparece con un fundido corto."""
    if win is None or not enabled() or not win.isWindow():
        return
    try:
        win.setWindowOpacity(0.0)
        animate_value(win, 0.0, 1.0, ms, lambda v: win.setWindowOpacity(v), QEasingCurve.OutCubic,
                      lambda: win.setWindowOpacity(1.0), key="_win_fade")
    except RuntimeError:
        pass


class DialogFx(QObject):
    """Todas las ventanas de AutoPrevias (Licencia, Historial, Firmar, Lote, Actualización…) aparecen con fundido y su
    contenido entra en cascada."""

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Show and isinstance(obj, QDialog) and enabled() \
                and type(obj).__module__.startswith("src.ui") and not getattr(obj, "_dlg_fx_done", False):
            obj._dlg_fx_done = True
            fade_window_in(obj)
            try:
                lay = obj.layout()
                kids = []
                if lay is not None:
                    for i in range(min(lay.count(), 12)):
                        it = lay.itemAt(i)
                        w = it.widget() if it is not None else None
                        if w is not None and w.graphicsEffect() is None:
                            kids.append(w)
                if kids:
                    QTimer.singleShot(60, obj, lambda ks=kids: stagger_fade_in([k for k in ks if k.isVisible()], step_ms=45, ms=240))
            except RuntimeError:
                pass
        return False


def install_dialog_fx(app) -> None:
    if app is None or getattr(app, "_dialog_fx", None) is not None:
        return
    app._dialog_fx = DialogFx(app)
    app.installEventFilter(app._dialog_fx)


# ── barras de progreso y textos ─────────────────────────────────────────────────────────────────

def smooth_progress(bar: QProgressBar, target: int, ms: int = 260) -> None:
    """La barra avanza deslizándose hasta el valor (no a saltos); si retrocede o reinicia, salta."""
    target = int(target)
    if not enabled() or target <= bar.value() or target >= 100 and bar.value() == 0:
        old = getattr(bar, "_prog_anim", None)
        if old is not None:
            try:
                old.stop()
            except RuntimeError:
                pass
        if not enabled() or target < bar.value() or target == 0:
            bar.setValue(target)
            return
    animate_value(bar, bar.value(), target, ms, lambda v: bar.setValue(int(round(v))), QEasingCurve.OutCubic,
                  key="_prog_anim")


def swap_text(label: QWidget, text: str, ms: int = 200) -> None:
    """Cambia el texto de una etiqueta con un fundido corto (en vez de a golpe)."""
    label.setText(text)
    if not enabled() or label.graphicsEffect() is not None or not label.isVisible():
        return
    try:
        eff = QGraphicsOpacityEffect(label)
        label.setGraphicsEffect(eff)

        def _end():
            try:
                if label.graphicsEffect() is eff:
                    label.setGraphicsEffect(None)
            except RuntimeError:
                pass
        animate_value(label, 0.35, 1.0, ms, lambda v: eff.setOpacity(v), QEasingCurve.OutCubic, _end, key="_swap_anim")
    except RuntimeError:
        pass


def crossfade_transition(widget: QWidget, change_fn, ms: int = 260) -> None:
    """Hace `change_fn()` (p. ej. cambiar de idioma) y funde desde una «foto» de cómo estaba la pantalla, sin parpadeo."""
    if widget is None or not enabled() or not widget.isVisible():
        change_fn()
        return
    from PySide6.QtWidgets import QLabel
    try:
        snap = widget.grab()
        change_fn()
        ov = QLabel(widget)
        ov.setPixmap(snap)
        ov.setGeometry(widget.rect())
        ov.setAttribute(_Qt.WA_TransparentForMouseEvents, True)
        ov.show()
        ov.raise_()
        eff = QGraphicsOpacityEffect(ov)
        ov.setGraphicsEffect(eff)

        def _end():
            try:
                ov.hide()
                ov.deleteLater()
            except RuntimeError:
                pass
        animate_value(ov, 1.0, 0.0, ms, lambda v: eff.setOpacity(v), QEasingCurve.OutCubic, _end, key="_xf_anim")
    except RuntimeError:
        change_fn()


# ── transiciones con «fotos» (estables a ≥120 fps) ────────────────────────────────────────────────

from PySide6.QtCore import QRectF, QEvent as _QEvent                                 # noqa: E402
from PySide6.QtGui import QPainter, QPixmap, QTransform                               # noqa: E402


class _SnapOverlay(QWidget):
    """Capa OPACA que solo dibuja dos fotos (la pantalla de antes y la de después). Cada fotograma es un par de blits de
    píxeles: no se vuelve a pintar ningún widget de debajo (la onda, los reproductores…), por eso no da tirones."""

    def __init__(self, parent: QWidget, old, new, dx: int, dy: int = 0, push: bool = False):
        super().__init__(parent)
        self.setAttribute(_Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(_Qt.WA_OpaquePaintEvent, True)
        self.setAttribute(_Qt.WA_NoSystemBackground, True)
        self._old, self._new, self._dx, self._dy, self._t = old, new, dx, dy, 0.0
        self._push = push                       # v7: la pantalla vieja sale por un lado mientras la nueva entra por el otro
        self._bg = parent.palette().window().color()
        self._size = parent.size()
        self.setGeometry(parent.rect())
        self.show()
        self.raise_()

    def set_t(self, t: float):
        self._t = max(0.0, min(1.0, float(t)))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        t = self._t
        if self._push:
            p.fillRect(self.rect(), self._bg)
            out = max(0.0, 1.0 - t * 1.6)                  # la vieja se apaga en el primer 60 % del recorrido
            if out > 0:
                p.setOpacity(out)
                p.drawPixmap(int(round(-self._dx * 0.45 * t)), 0, self._old)
            p.setOpacity(min(1.0, t * 1.25))
            p.drawPixmap(int(round(self._dx * (1 - t))), 0, self._new)
        else:
            p.drawPixmap(0, 0, self._old)
            p.setOpacity(t)
            p.drawPixmap(int(self._dx * (1 - t)), int(self._dy * (1 - t)), self._new)
        p.end()


def snapshot_transition(container: QWidget, switch_fn, direction: int = 1, ms: int = 300, slide: int = 30,
                        push: bool = False) -> None:
    """Hace `switch_fn()` (cambiar de paso, de pantalla, entrar al Estudio…) y lo cubre con un fundido + deslizamiento
    suave hecho con dos fotos del contenedor. Sin animaciones activadas (o con la ventana oculta/diminuta), cambia al instante.

    Cuesta dos capturas al empezar (unos pocos ms) y luego cada fotograma es barato: así se mantienen los 60 fps aunque la
    pantalla lleve la forma de onda u otros widgets pesados."""
    if container is None or not enabled() or not container.isVisible() or container.width() < 120 or container.height() < 80 \
            or container.width() * container.height() > 9_000_000:
        switch_fn()
        return
    prev = getattr(container, "_snap_overlay", None)
    if prev is not None:                                   # una transición a medias se da por terminada
        try:
            prev.hide()
            prev.deleteLater()
        except RuntimeError:
            pass
        container._snap_overlay = None
    try:
        old = container.grab()
        switch_fn()
        lay = container.layout()
        if lay is not None:
            lay.activate()
        QApplication.sendPostedEvents(None, _QEvent.LayoutRequest)
        new = container.grab()
        if old.isNull() or new.isNull():
            return
        if push and slide <= 0:
            slide = int(min(180, max(60, container.width() * 0.14)))
        ov = _SnapOverlay(container, old, new, dx=int(slide * (1 if direction >= 0 else -1)), push=push)
        container._snap_overlay = ov

        def _end():
            try:
                if getattr(container, "_snap_overlay", None) is ov:
                    container._snap_overlay = None
                ov.hide()
                ov.deleteLater()
            except RuntimeError:
                pass

        def _frame(t):
            try:
                if container.size() != ov._size:               # la ventana cambió de tamaño a mitad: se corta limpio
                    a = getattr(container, "_snap_anim", None)
                    if a is not None:
                        a.stop()
                    _end()
                    return
                ov.set_t(t)
            except RuntimeError:
                pass
        container._snap_anim = animate_value(container, 0.0, 1.0, ms, _frame,
                                             QEasingCurve.OutQuint if push else QEasingCurve.OutCubic, _end, key="_snap_anim")
    except RuntimeError:
        pass


def wipe_reveal(widget: QWidget, color, ms: int = 520) -> None:
    """La onda (u otro dibujo) se «descubre» de izquierda a derecha: una cortina del color del fondo se encoge. Solo la franja
    que se descubre se vuelve a pintar en cada fotograma."""
    if widget is None or not enabled() or not widget.isVisible() or widget.width() < 80:
        return
    old = getattr(widget, "_wipe_cover", None)
    if old is not None:
        try:
            old.hide()
            old.deleteLater()
        except RuntimeError:
            pass
    try:
        cover = QWidget(widget)
        cover.setAttribute(_Qt.WA_TransparentForMouseEvents, True)
        cover.setAutoFillBackground(True)
        pal = cover.palette()
        pal.setColor(cover.backgroundRole(), QColor(color))
        cover.setPalette(pal)
        cover.setGeometry(widget.rect())
        cover.show()
        cover.raise_()
        widget._wipe_cover = cover
        w = widget.width()

        def _frame(t):
            try:
                x = int(w * t)
                cover.setGeometry(x, 0, max(0, w - x), widget.height())
            except RuntimeError:
                pass

        def _end():
            try:
                cover.hide()
                cover.deleteLater()
                if getattr(widget, "_wipe_cover", None) is cover:
                    widget._wipe_cover = None
            except RuntimeError:
                pass
        widget._wipe_anim = animate_value(widget, 0.0, 1.0, ms, _frame, QEasingCurve.InOutCubic, _end, key="_wipe_anim")
    except RuntimeError:
        pass
