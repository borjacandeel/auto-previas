"""
AutoPrevias — Iconos propios (v7.0.0): dibujos vectoriales finos en lugar de emojis en los botones.

Los emojis se ven distintos en cada sistema (Windows, macOS) y desentonan con el diseño. Aquí cada icono es un trazo
vectorial de 24×24 dibujado con QPainter en el color del texto del botón, a la resolución de la pantalla.

Uso: `iconize_tree(widget)` recorre los botones de `widget` y, si el texto empieza por un emoji conocido, le pone el
icono propio y lo quita del texto que se VE. `text()` sigue devolviendo el texto completo (con el emoji): así las
traducciones (que van por el texto en castellano con su emoji) y el código que compara textos siguen funcionando.
Los cambios de texto posteriores (▶ → ⏸, 🔊 → 🔇, cambio de idioma…) actualizan el icono solos.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QApplication


# emoji (o símbolo) del principio del texto → icono
EMOJI_ICONS = {
    "🧰": "tools", "📁": "folder", "📂": "folder", "❓": "help", "⚙": "gear", "✂": "scissors",
    "▶": "play", "⏸": "pause", "⏹": "stop", "⏪": "rewind", "⏩": "forward", "⏮": "skip_start", "⏺": "dot_target",
    "🔁": "loop", "🔊": "volume", "🔇": "mute", "🕒": "clock", "🖋": "pen", "✎": "pen", "🔒": "lock",
    "🎓": "guide", "✕": "close", "🎵": "music", "✨": "sparkle", "🎯": "target", "🗑": "trash", "📍": "pin",
    "➕": "plus", "➖": "minus", "🔍": "search", "🎲": "dice", "⟳": "refresh", "🎨": "palette", "🖼": "image",
    "👁": "eye", "🎙": "mic", "🎛": "sliders", "✉": "mail", "⌨": "keyboard", "🔥": "flame", "⚡": "bolt",
}
_SKIP_CHARS = "\ufe0f\u200d "                   # selector de variante, unión de emojis, espacios


def split_emoji(text: str):
    """«🧰 Herramientas ▾» → ("tools", "Herramientas ▾"). Si no empieza por un emoji conocido → (None, text)."""
    if not text:
        return None, text
    for emo, name in EMOJI_ICONS.items():
        if text.startswith(emo):
            rest = text[len(emo):].lstrip(_SKIP_CHARS)
            return name, rest
    return None, text


# ── dibujo ────────────────────────────────────────────────────────────────────────────────────────────
def _circle(path: QPainterPath, cx, cy, r):
    path.addEllipse(QPointF(cx, cy), r, r)


def _draw(p: QPainter, name: str) -> None:
    """Dibuja el icono `name` en una caja de 24×24 (trazo ya configurado)."""
    path = QPainterPath()
    fill = False
    if name == "tools":
        path.addRoundedRect(QRectF(3, 8, 18, 12), 2.5, 2.5)
        path.moveTo(9, 8); path.lineTo(9, 5.5); path.lineTo(15, 5.5); path.lineTo(15, 8)
        path.moveTo(3, 13.5); path.lineTo(21, 13.5)
        path.moveTo(12, 12); path.lineTo(12, 15)
    elif name == "folder":
        path.moveTo(3, 7); path.lineTo(3, 18); path.quadTo(3, 19.5, 4.5, 19.5); path.lineTo(19.5, 19.5)
        path.quadTo(21, 19.5, 21, 18); path.lineTo(21, 9.5); path.quadTo(21, 8, 19.5, 8); path.lineTo(12, 8)
        path.lineTo(10, 5); path.lineTo(4.5, 5); path.quadTo(3, 5, 3, 6.5); path.closeSubpath()
    elif name == "help":
        _circle(path, 12, 12, 9)
        path.moveTo(9.4, 9.6); path.cubicTo(9.6, 6.6, 14.6, 6.6, 14.6, 9.6); path.cubicTo(14.6, 11.6, 12, 11.6, 12, 13.6)
        p.drawPath(path)
        p.save(); p.setBrush(p.pen().color()); p.setPen(Qt.NoPen); p.drawEllipse(QPointF(12, 17), 1.15, 1.15); p.restore()
        return
    elif name == "gear":
        _circle(path, 12, 12, 3)
        teeth = 8
        outer, inner = 9.6, 7.2
        for i in range(teeth * 2):
            a0 = (i / (teeth * 2)) * 2 * math.pi
            a1 = ((i + 1) / (teeth * 2)) * 2 * math.pi
            r = outer if i % 2 == 0 else inner
            x0, y0 = 12 + r * math.cos(a0), 12 + r * math.sin(a0)
            x1, y1 = 12 + r * math.cos(a1), 12 + r * math.sin(a1)
            if i == 0:
                path.moveTo(x0, y0)
            else:
                path.lineTo(x0, y0)
            path.lineTo(x1, y1)
        path.closeSubpath()
    elif name == "scissors":
        _circle(path, 6, 6, 2.6); _circle(path, 6, 18, 2.6)
        path.moveTo(8.2, 7.6); path.lineTo(20, 17)
        path.moveTo(8.2, 16.4); path.lineTo(20, 7)
    elif name == "play":
        path.moveTo(8, 5.5); path.lineTo(19, 12); path.lineTo(8, 18.5); path.closeSubpath(); fill = True
    elif name == "pause":
        path.addRoundedRect(QRectF(6.5, 5.5, 3.8, 13), 1, 1); path.addRoundedRect(QRectF(13.7, 5.5, 3.8, 13), 1, 1); fill = True
    elif name == "stop":
        path.addRoundedRect(QRectF(6.5, 6.5, 11, 11), 2, 2); fill = True
    elif name in ("rewind", "forward"):
        if name == "rewind":
            path.moveTo(12, 6); path.lineTo(4, 12); path.lineTo(12, 18); path.closeSubpath()
            path.moveTo(20, 6); path.lineTo(12, 12); path.lineTo(20, 18); path.closeSubpath()
        else:
            path.moveTo(12, 6); path.lineTo(20, 12); path.lineTo(12, 18); path.closeSubpath()
            path.moveTo(4, 6); path.lineTo(12, 12); path.lineTo(4, 18); path.closeSubpath()
        fill = True
    elif name == "skip_start":
        path.moveTo(18, 6); path.lineTo(9, 12); path.lineTo(18, 18); path.closeSubpath()
        path.addRect(QRectF(6, 6, 2, 12)); fill = True
    elif name == "dot_target":
        _circle(path, 12, 12, 8)
        p.drawPath(path)
        p.save(); p.setBrush(p.pen().color()); p.setPen(Qt.NoPen); p.drawEllipse(QPointF(12, 12), 3.4, 3.4); p.restore()
        return
    elif name == "loop":
        path.moveTo(4, 11); path.lineTo(4, 10); path.quadTo(4, 7, 7, 7); path.lineTo(18, 7)
        path.moveTo(15, 4); path.lineTo(18, 7); path.lineTo(15, 10)
        path.moveTo(20, 13); path.lineTo(20, 14); path.quadTo(20, 17, 17, 17); path.lineTo(6, 17)
        path.moveTo(9, 14); path.lineTo(6, 17); path.lineTo(9, 20)
    elif name in ("volume", "mute"):
        path.moveTo(4, 9.5); path.lineTo(7.5, 9.5); path.lineTo(12, 5.5); path.lineTo(12, 18.5); path.lineTo(7.5, 14.5)
        path.lineTo(4, 14.5); path.closeSubpath()
        if name == "volume":
            path.moveTo(15.5, 9); path.quadTo(17.3, 12, 15.5, 15)
            path.moveTo(18.2, 6.5); path.quadTo(21.8, 12, 18.2, 17.5)
        else:
            path.moveTo(15.5, 9.5); path.lineTo(20.5, 14.5); path.moveTo(20.5, 9.5); path.lineTo(15.5, 14.5)
    elif name == "clock":
        _circle(path, 12, 12, 9)
        path.moveTo(12, 7); path.lineTo(12, 12); path.lineTo(15.5, 14)
    elif name == "pen":
        path.moveTo(15.5, 4.5); path.lineTo(19.5, 8.5); path.lineTo(8.5, 19.5); path.lineTo(4, 20); path.lineTo(4.5, 15.5)
        path.closeSubpath()
        path.moveTo(13.5, 6.5); path.lineTo(17.5, 10.5)
    elif name == "lock":
        path.addRoundedRect(QRectF(5, 10.5, 14, 10), 2, 2)
        path.moveTo(8, 10.5); path.lineTo(8, 7.5); path.cubicTo(8, 2.6, 16, 2.6, 16, 7.5); path.lineTo(16, 10.5)
    elif name == "guide":
        path.moveTo(2.5, 9); path.lineTo(12, 4.5); path.lineTo(21.5, 9); path.lineTo(12, 13.5); path.closeSubpath()
        path.moveTo(6.5, 11); path.lineTo(6.5, 16); path.cubicTo(9, 19, 15, 19, 17.5, 16); path.lineTo(17.5, 11)
        path.moveTo(21.5, 9); path.lineTo(21.5, 14)
    elif name == "close":
        path.moveTo(6.5, 6.5); path.lineTo(17.5, 17.5); path.moveTo(17.5, 6.5); path.lineTo(6.5, 17.5)
    elif name == "music":
        path.moveTo(9, 17.5); path.lineTo(9, 5.5); path.lineTo(19, 3.8); path.lineTo(19, 15.5)
        _circle(path, 6.6, 17.5, 2.4); _circle(path, 16.6, 15.5, 2.4)
    elif name == "sparkle":
        path.moveTo(11, 3); path.quadTo(12, 10, 19, 11); path.quadTo(12, 12, 11, 19); path.quadTo(10, 12, 3, 11)
        path.quadTo(10, 10, 11, 3); path.closeSubpath()
        path.moveTo(18.5, 15.5); path.lineTo(18.5, 20.5); path.moveTo(16, 18); path.lineTo(21, 18)
    elif name == "target":
        _circle(path, 12, 12, 9); _circle(path, 12, 12, 5); _circle(path, 12, 12, 1.2)
    elif name == "trash":
        path.moveTo(4, 7); path.lineTo(20, 7)
        path.moveTo(9, 7); path.lineTo(9, 4.5); path.lineTo(15, 4.5); path.lineTo(15, 7)
        path.moveTo(6, 7); path.lineTo(7, 20); path.lineTo(17, 20); path.lineTo(18, 7)
        path.moveTo(10, 11); path.lineTo(10, 16.5); path.moveTo(14, 11); path.lineTo(14, 16.5)
    elif name == "pin":
        path.moveTo(12, 21); path.cubicTo(12, 21, 5, 14.5, 5, 9.5); path.cubicTo(5, 5.4, 8.2, 3, 12, 3)
        path.cubicTo(15.8, 3, 19, 5.4, 19, 9.5); path.cubicTo(19, 14.5, 12, 21, 12, 21); path.closeSubpath()
        _circle(path, 12, 9.5, 2.5)
    elif name == "plus":
        path.moveTo(12, 5); path.lineTo(12, 19); path.moveTo(5, 12); path.lineTo(19, 12)
    elif name == "minus":
        path.moveTo(5, 12); path.lineTo(19, 12)
    elif name == "search":
        _circle(path, 10.5, 10.5, 6.5)
        path.moveTo(15.3, 15.3); path.lineTo(20.5, 20.5)
    elif name == "dice":
        path.addRoundedRect(QRectF(4, 4, 16, 16), 3.5, 3.5)
        p.drawPath(path)
        p.save(); p.setBrush(p.pen().color()); p.setPen(Qt.NoPen)
        for x, y in ((8.5, 8.5), (15.5, 15.5), (12, 12), (15.5, 8.5), (8.5, 15.5)):
            p.drawEllipse(QPointF(x, y), 1.25, 1.25)
        p.restore()
        return
    elif name == "refresh":
        path.arcMoveTo(QRectF(4, 4, 16, 16), 60)
        path.arcTo(QRectF(4, 4, 16, 16), 60, 290)
        path.moveTo(19.5, 3.5); path.lineTo(16, 5.2); path.lineTo(19.2, 8.4)
    elif name == "palette":
        path.moveTo(12, 3); path.cubicTo(6.5, 3, 3, 7, 3, 12); path.cubicTo(3, 17, 7, 21, 11.5, 21)
        path.cubicTo(13.5, 21, 13.5, 18.5, 12.5, 17.5); path.cubicTo(11.5, 16, 12.5, 14.5, 14.5, 14.5); path.lineTo(17, 14.5)
        path.cubicTo(19.5, 14.5, 21, 13, 21, 10.5); path.cubicTo(21, 6.5, 17, 3, 12, 3); path.closeSubpath()
        p.drawPath(path)
        p.save(); p.setBrush(p.pen().color()); p.setPen(Qt.NoPen)
        for x, y in ((7.5, 11), (10, 7), (14.5, 7)):
            p.drawEllipse(QPointF(x, y), 1.3, 1.3)
        p.restore()
        return
    elif name == "image":
        path.addRoundedRect(QRectF(3, 5, 18, 14), 2.5, 2.5)
        _circle(path, 8.5, 10, 1.7)
        path.moveTo(3.5, 17.5); path.lineTo(9.5, 12.5); path.lineTo(13, 15.5); path.lineTo(16, 12.8); path.lineTo(20.5, 17)
    elif name == "eye":
        path.moveTo(2.5, 12); path.quadTo(12, 2.5, 21.5, 12); path.quadTo(12, 21.5, 2.5, 12); path.closeSubpath()
        _circle(path, 12, 12, 3)
    elif name == "mic":
        path.addRoundedRect(QRectF(9, 3, 6, 11), 3, 3)
        path.moveTo(5.5, 11); path.cubicTo(5.5, 19, 18.5, 19, 18.5, 11)
        path.moveTo(12, 17.5); path.lineTo(12, 21); path.moveTo(8.5, 21); path.lineTo(15.5, 21)
    elif name == "sliders":
        for x, k in ((6, 15), (12, 8), (18, 13)):
            path.moveTo(x, 4); path.lineTo(x, 20)
            path.moveTo(x - 2.6, k); path.lineTo(x + 2.6, k)
    elif name == "mail":
        path.addRoundedRect(QRectF(3, 5.5, 18, 13), 2.5, 2.5)
        path.moveTo(3.8, 7); path.lineTo(12, 13); path.lineTo(20.2, 7)
    elif name == "keyboard":
        path.addRoundedRect(QRectF(2.5, 6, 19, 12), 2.5, 2.5)
        p.drawPath(path)
        p.save(); p.setBrush(p.pen().color()); p.setPen(Qt.NoPen)
        for row, y in enumerate((9.5, 12.5)):
            for i in range(5):
                p.drawEllipse(QPointF(6.2 + i * 2.9, y), 0.95, 0.95)
        p.drawRoundedRect(QRectF(8, 14.6, 8, 1.6), 0.8, 0.8)
        p.restore()
        return
    elif name == "flame":
        path.moveTo(12, 21); path.cubicTo(7, 21, 5, 17.5, 5, 14.5); path.cubicTo(5, 10.5, 9, 8.5, 9.5, 3.5)
        path.cubicTo(13, 6, 13.5, 9, 13, 11); path.cubicTo(14.5, 10.5, 15.5, 9, 15.5, 7.5)
        path.cubicTo(17.5, 9.5, 19, 12, 19, 14.5); path.cubicTo(19, 17.5, 17, 21, 12, 21); path.closeSubpath()
    elif name == "bolt":
        path.moveTo(13.5, 2.5); path.lineTo(5, 13.5); path.lineTo(11.5, 13.5); path.lineTo(10.5, 21.5)
        path.lineTo(19, 10.5); path.lineTo(12.5, 10.5); path.closeSubpath()
    else:
        return
    if fill:
        p.save(); p.setBrush(p.pen().color()); p.setPen(Qt.NoPen); p.drawPath(path); p.restore()
    else:
        p.drawPath(path)


def pixmap(name: str, color, size: int = 16, dpr: float = 2.0, stroke: float = 2.0) -> QPixmap:
    """Icono `name` en `color` (QColor), de `size` px lógicos."""
    px = max(1, int(round(size * dpr)))
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(dpr)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.scale(size / 24.0, size / 24.0)
    pen = QPen(color, stroke * 0.8 * 24.0 / max(10, size))       # ~1,6 px reales sea cual sea el tamaño
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    _draw(p, name)
    p.end()
    return pm


def icon(name: str, color, size: int = 16) -> QIcon:
    app = QApplication.instance()
    dpr = 2.0
    try:
        if app is not None and app.primaryScreen() is not None:
            dpr = max(1.0, float(app.primaryScreen().devicePixelRatio()))
            dpr = max(dpr, 2.0)
    except Exception:
        pass
    return QIcon(pixmap(name, color, size, dpr))


# ── botones ───────────────────────────────────────────────────────────────────────────────────────────
class _Refresher(QObject):
    """Vuelve a pintar el icono si cambia el estilo (otro color de texto) del botón."""

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.StyleChange, QEvent.PaletteChange, QEvent.EnabledChange):
            try:
                _refresh(obj)
            except Exception:
                pass
        return False


_refresher = None


def _icon_px(btn) -> int:
    h = btn.height() if btn.height() > 0 else btn.sizeHint().height()
    fh = btn.fontMetrics().height()
    size = int(round(min(max(fh * 1.02, 11), 18)))
    if btn.__dict__.get("_ap_icon_only"):
        size = int(round(min(max(fh * 1.15, 12), max(12, h - 10), 18)))
    return size


def _refresh(btn) -> None:
    name = btn.__dict__.get("_ap_icon")
    if not name:
        return
    col = btn.palette().color(QPalette.Disabled if not btn.isEnabled() else QPalette.Normal, QPalette.ButtonText)
    key = (name, col.rgba(), _icon_px(btn))
    if btn.__dict__.get("_ap_icon_key") == key:
        return
    btn.__dict__["_ap_icon_key"] = key
    size = key[2]
    btn.setIcon(icon(name, col, size))
    btn.setIconSize(QSize(size, size))


def iconize(btn) -> bool:
    """Cambia el emoji del principio del texto de `btn` por su icono propio. Devuelve True si lo hizo."""
    if btn.__dict__.get("_ap_iconized"):
        return True
    full = btn.text()
    name, rest = split_emoji(full)
    if name is None:
        return False
    cls_set, cls_text = type(btn).setText, type(btn).text
    btn.__dict__["_ap_iconized"] = True
    btn.__dict__["_ap_full"] = full

    def set_text(text, _b=btn):
        _b.__dict__["_ap_full"] = text
        nm, rs = split_emoji(text or "")
        _b.__dict__["_ap_icon"] = nm
        _b.__dict__["_ap_icon_only"] = nm is not None and not rs.strip()
        if nm is None:
            _b.setIcon(QIcon())
            _b.__dict__["_ap_icon_key"] = None
            cls_set(_b, text)
            return
        cls_set(_b, rs)
        _refresh(_b)

    def get_text(_b=btn):
        return _b.__dict__.get("_ap_full", cls_text(_b))

    btn.setText = set_text
    btn.text = get_text
    global _refresher
    if _refresher is None:
        _refresher = _Refresher(QApplication.instance())
    btn.installEventFilter(_refresher)
    btn.ensurePolished()
    set_text(full)
    return True


def iconize_tree(root) -> int:
    """Pone iconos propios en todos los botones de `root` (y el propio `root` si es un botón). Devuelve cuántos."""
    n = 0
    try:
        widgets = [root] + root.findChildren(QAbstractButton)
    except Exception:
        return 0
    for w in widgets:
        if isinstance(w, QAbstractButton):
            try:
                if iconize(w):
                    n += 1
            except Exception:
                pass
    return n


def action_text(text: str) -> str:
    """Texto de una acción de menú sin el emoji del principio (el icono se pone aparte con `action_icon`)."""
    return split_emoji(text)[1]


def set_action(action, text: str, color) -> None:
    """Pone en una QAction del menú su icono propio y el texto sin emoji."""
    name, rest = split_emoji(text)
    action.setText(rest)
    if name:
        action.setIcon(icon(name, color, 16))

