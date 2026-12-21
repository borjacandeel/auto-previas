"""
AutoPrevias — Panel «Recientes»: previas generadas (con reproductor rápido, reabrir
proyecto, mostrar archivo y quitar) y pistas abiertas recientemente.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, QThread, QUrl, Signal
from PySide6.QtGui import QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from src import i18n
from src.i18n import tr
from src.ui.dialog_style import DIALOG_QSS, GREEN, TEXT2, WARN

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
    HAS_MM = __import__("os").environ.get("AUTOPREVIAS_NO_MEDIA") != "1"   # modo seguro de Windows
except Exception:                                   # pragma: no cover - entorno sin QtMultimedia
    HAS_MM = False

THUMB = 44               # lado de la carátula en las listas
_COLS = ["Fecha", "Pista", "Duración", "BPM", "Formatos", "Modo"]
_PLAY_ORDER = (".mp3", ".wav", ".flac", ".aiff", ".aif")


def format_summary(files: list) -> str:
    exts = []
    for f in files:
        e = Path(f).suffix.lstrip(".").upper()
        if e and e not in exts:
            exts.append(e)
    return " · ".join(exts) or "—"


def pick_playable(files: list) -> str:
    """Archivo de audio a reproducir: prioriza MP3 (ligero) y luego WAV."""
    for ext in _PLAY_ORDER:
        for f in files:
            if f.lower().endswith(ext):
                return f
    return ""


def fmt_duration(sec: float) -> str:
    sec = int(round(sec or 0))
    return f"{sec // 60}:{sec % 60:02d}" if sec else "—"


class HistoryDialog(QDialog):
    reopen_requested = Signal(dict)
    reveal_requested = Signal(str)
    open_track_requested = Signal(str)

    def __init__(self, plus: bool = True, entries: list | None = None,
                 recent_tracks: list | None = None, parent=None):
        super().__init__(parent)
        self._plus = plus
        self._player = None
        self._audio = None
        self._playing_id = ""

        self.setWindowTitle("AutoPrevias — Recientes")
        self.setModal(True)
        self.resize(820, 520)
        self.setStyleSheet(DIALOG_QSS)

        if entries is None:
            from src.history import list_entries
            entries = list_entries() if plus else []
        if recent_tracks is None:
            from src.config import get_recent_files
            recent_tracks = get_recent_files()
        self._entries = list(entries)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(10)

        self._tabs = QTabWidget()
        root.addWidget(self._tabs, stretch=1)

        # ── Pestaña 1: previas generadas ────────────────────────────────────
        tab1 = QWidget()
        l1 = QVBoxLayout(tab1)
        l1.setContentsMargins(12, 12, 12, 12)
        self._table = QTableWidget(0, len(_COLS))
        self._table.setHorizontalHeaderLabels(_COLS)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        hh = self._table.horizontalHeader()
        hh.setStretchLastSection(False)
        for c, w in enumerate((132, 0, 78, 56, 118, 86)):           # la columna «Pista» se queda con lo que sobra
            hh.setSectionResizeMode(c, QHeaderView.Stretch if c == 1 else QHeaderView.Fixed)
            if w:
                self._table.setColumnWidth(c, w)
        self._table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._table.setIconSize(QSize(THUMB, THUMB))                  # v7.2: cada previa con su carátula
        self._table.itemSelectionChanged.connect(self._update_buttons)
        self._table.itemDoubleClicked.connect(lambda _i: self._reopen())
        l1.addWidget(self._table)

        self._lbl_empty = QLabel("")
        self._lbl_empty.setAlignment(Qt.AlignCenter)
        self._lbl_empty.setWordWrap(True)
        self._lbl_empty.setStyleSheet(f"color: {TEXT2}; font-size: 12px;")
        l1.addWidget(self._lbl_empty)

        row = QHBoxLayout()
        self._btn_play = QPushButton("▶ Reproducir")
        self._btn_play.clicked.connect(self._toggle_play)
        self._btn_reveal = QPushButton("📂 Mostrar archivo")
        self._btn_reveal.clicked.connect(self._reveal)
        self._btn_reopen = QPushButton("🔄 Reabrir proyecto")
        self._btn_reopen.setObjectName("primary")
        self._btn_reopen.setToolTip("Carga la pista original con los mismos ajustes y la misma seed")
        self._btn_reopen.clicked.connect(self._reopen)
        self._btn_remove = QPushButton("🗑 Quitar de la lista")
        self._btn_remove.setObjectName("danger")
        self._btn_remove.clicked.connect(self._remove)
        for b in (self._btn_play, self._btn_reveal, self._btn_reopen):
            row.addWidget(b)
        row.addStretch()
        row.addWidget(self._btn_remove)
        l1.addLayout(row)
        self._lbl_now = QLabel("")
        self._lbl_now.setStyleSheet(f"color: {GREEN}; font-size: 11px;")
        l1.addWidget(self._lbl_now)

        # ── Pestaña 2: pistas abiertas ──────────────────────────────────────
        tab2 = QWidget()
        l2 = QVBoxLayout(tab2)
        l2.setContentsMargins(12, 12, 12, 12)
        self._list = QListWidget()
        self._list.setIconSize(QSize(THUMB, THUMB))
        self._list.setSpacing(2)
        self._list.itemDoubleClicked.connect(self._open_track)
        l2.addWidget(self._list)
        self._lbl_tracks_empty = QLabel("")
        self._lbl_tracks_empty.setAlignment(Qt.AlignCenter)
        self._lbl_tracks_empty.setStyleSheet(f"color: {TEXT2}; font-size: 12px;")
        l2.addWidget(self._lbl_tracks_empty)
        row2 = QHBoxLayout()
        btn_open = QPushButton("🎵 Abrir pista")
        btn_open.setObjectName("primary")
        btn_open.clicked.connect(lambda: self._open_track(self._list.currentItem()))
        self._btn_clear_tracks = QPushButton("🗑️ Borrar historial")
        self._btn_clear_tracks.setObjectName("danger")
        self._btn_clear_tracks.clicked.connect(self._clear_tracks)
        row2.addWidget(btn_open)
        row2.addStretch()
        row2.addWidget(self._btn_clear_tracks)
        l2.addLayout(row2)

        self._tabs.addTab(tab1, "Previas generadas")
        self._tabs.addTab(tab2, "Pistas abiertas")

        bottom = QHBoxLayout()
        bottom.addStretch()
        btn_close = QPushButton("Cerrar")
        btn_close.clicked.connect(self.accept)
        bottom.addWidget(btn_close)
        root.addLayout(bottom)

        i18n.mark_dynamic(self._lbl_empty, self._lbl_tracks_empty, self._lbl_now)
        self._fill_table()
        self._fill_tracks(recent_tracks)
        self._update_buttons()
        i18n.translate_tree(self)

    # ── Rellenado ─────────────────────────────────────────────────────────────
    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_cascade_done", False):            # v7.1: las filas entran en cascada (solo la 1.ª vez)
            self._cascade_done = True
            from PySide6.QtCore import QTimer
            QTimer.singleShot(90, self, self._cascade)

    def _cascade(self):
        try:
            from PySide6.QtCore import QRect
            from src.ui import motion
            vp = self._table.viewport()
            rects = []
            for r in range(self._table.rowCount()):
                vr = self._table.visualRect(self._table.model().index(r, 0))
                if vr.top() > vp.height():
                    break
                if vr.height() > 0:
                    rects.append(QRect(0, vr.top(), vp.width(), vr.height()))
            motion.cascade_rows(vp, rects)
        except Exception:
            pass

    def _fill_table(self):
        self._table.setRowCount(0)
        if not self._plus:
            self._lbl_empty.setText(tr("🔒 El historial de previas generadas es una función de la edición PLUS."))
            self._lbl_empty.setStyleSheet(f"color: {WARN}; font-size: 12px;")
            return
        if not self._entries:
            self._lbl_empty.setText(tr("Todavía no has generado ninguna previa. Aparecerán aquí."))
        else:
            self._lbl_empty.setText("")
        self._lbl_empty.setVisible(not self._entries or not self._plus)
        for e in self._entries:
            r = self._table.rowCount()
            self._table.insertRow(r)
            ts = (e.get("ts") or "")[:16].replace("T", "  ")               # (antes se comía el último minuto: «10:0»)
            missing = not e.get("exists", True)
            files = e.get("existing_files") if e.get("existing_files") is not None else e.get("files", [])
            title = e.get("title", "—") + (tr("  (archivo no encontrado)") if missing else "")
            cells = [ts, title, fmt_duration(e.get("duration_sec", 0)),
                     f"{e.get('bpm', 0):.0f}" if e.get("bpm") else "—",
                     format_summary(e.get("files", [])), "🛡️ Promo" if e.get("promo") else "—"]
            for c, text in enumerate(cells):
                it = QTableWidgetItem(text)
                if c == 0:
                    it.setData(Qt.UserRole, e.get("id", ""))
                if missing:
                    it.setForeground(Qt.gray)
                self._table.setItem(r, c, it)
            self._table.item(r, 0).setData(Qt.UserRole + 1, files)
            self._table.item(r, 1).setIcon(self._thumb_icon(None))
            self._table.setRowHeight(r, THUMB + 12)
        self._load_thumbs()

    def _fill_tracks(self, tracks: list):
        self._list.clear()
        for t in tracks:
            it = QListWidgetItem(Path(t).name)
            it.setIcon(self._thumb_icon(None))
            it.setData(Qt.UserRole, t)
            it.setToolTip(t)
            self._list.addItem(it)
        self._lbl_tracks_empty.setText("" if tracks else tr("No hay archivos recientes"))
        self._lbl_tracks_empty.setVisible(not tracks)
        self._btn_clear_tracks.setEnabled(bool(tracks))
        self._load_thumbs()

    # ── Carátulas (v7.2) ──────────────────────────────────────────────────────
    def _thumb_icon(self, img) -> QIcon:
        """Miniatura con las esquinas redondeadas; sin carátula, un disco de vinilo."""
        dpr = max(1.0, self.devicePixelRatioF())
        key = "disc" if img is None else img.cacheKey()
        cache = self.__dict__.setdefault("_icons_cache", {})
        if key in cache:
            return cache[key]
        px = int(round(THUMB * dpr))
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        if img is None:
            from src.ui.vinyl import paint_disc
            paint_disc(p, QRectF(dpr, dpr, px - 2 * dpr, px - 2 * dpr), None)
        else:
            path = QPainterPath()
            path.addRoundedRect(QRectF(0, 0, px, px), 9 * dpr, 9 * dpr)
            p.setClipPath(path)
            p.drawImage(QRectF(0, 0, px, px), img)
        p.end()
        pm.setDevicePixelRatio(dpr)
        ic = QIcon()
        ic.addPixmap(pm, QIcon.Normal)
        ic.addPixmap(pm, QIcon.Selected)                # (sin el tinte azulado de la fila elegida)
        cache[key] = ic
        return ic

    def _load_thumbs(self):
        """Pide las carátulas de las dos listas a un hilo aparte; van apareciendo según se leen."""
        from src.ui import threads
        from src.ui.cover_thumbs import ThumbWorker
        if getattr(self, "_thumbs", None) is not None:
            threads.retire(self._thumbs)
            self._thumbs = None
        jobs = []
        if self._plus:
            for e in self._entries:
                files = [f for f in (e.get("existing_files") or []) if not f.lower().endswith((".mp4", ".mov"))]
                jobs.append((("e", e.get("id", "")), files + ([e["source"]] if e.get("source") else [])))
        jobs += [(("t", self._list.item(i).data(Qt.UserRole)), [self._list.item(i).data(Qt.UserRole)])
                 for i in range(self._list.count())]
        if not jobs:
            return
        self._thumbs = ThumbWorker(jobs, self)
        self._thumbs.ready.connect(self._on_thumb)
        self._thumbs.start(QThread.LowPriority)

    def _on_thumb(self, key, img):
        kind, value = key
        if kind == "e":
            for r in range(self._table.rowCount()):
                if self._table.item(r, 0).data(Qt.UserRole) == value:
                    self._table.item(r, 1).setIcon(self._thumb_icon(img))
        else:
            for i in range(self._list.count()):
                if self._list.item(i).data(Qt.UserRole) == value:
                    self._list.item(i).setIcon(self._thumb_icon(img))

    # ── Selección y botones ───────────────────────────────────────────────────
    def _current_entry(self) -> dict | None:
        r = self._table.currentRow()
        if r < 0:
            return None
        eid = self._table.item(r, 0).data(Qt.UserRole)
        return next((e for e in self._entries if e.get("id") == eid), None)

    def _update_buttons(self):
        e = self._current_entry()
        has = e is not None
        files = (e or {}).get("existing_files") or []
        self._btn_play.setEnabled(has and bool(pick_playable(files)) and HAS_MM)
        self._btn_reveal.setEnabled(has and bool(files))
        self._btn_reopen.setEnabled(has and bool(e.get("source_exists")))
        self._btn_remove.setEnabled(has)

    # ── Acciones ──────────────────────────────────────────────────────────────
    def _toggle_play(self):
        e = self._current_entry()
        if not e or not HAS_MM:
            return
        if self._player is not None and self._playing_id == e["id"] and \
                self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.stop()
            return
        path = pick_playable(e.get("existing_files") or [])
        if not path:
            return
        if self._player is None:
            self._player = QMediaPlayer(self)
            self._audio = QAudioOutput(self)
            self._player.setAudioOutput(self._audio)
            self._player.playbackStateChanged.connect(self._on_state)
        self._player.setSource(QUrl.fromLocalFile(path))
        self._playing_id = e["id"]
        self._player.play()
        self._lbl_now.setText(tr("▶ Reproduciendo: {name}", name=Path(path).name))

    def _on_state(self, state):
        playing = state == QMediaPlayer.PlayingState
        self._btn_play.setText(tr("⏹ Detener") if playing else tr("▶ Reproducir"))
        if not playing:
            self._lbl_now.setText("")

    def _reveal(self):
        e = self._current_entry()
        files = (e or {}).get("existing_files") or []
        if files:
            self.reveal_requested.emit(files[0])

    def _reopen(self):
        e = self._current_entry()
        if e and e.get("source_exists"):
            self._stop()
            self.reopen_requested.emit(dict(e))
            self.accept()

    def _remove(self):
        e = self._current_entry()
        if not e:
            return
        from src.history import remove_entry
        remove_entry(e["id"])
        self._entries = [x for x in self._entries if x.get("id") != e["id"]]
        self._fill_table()
        i18n.translate_tree(self)
        self._update_buttons()

    def _open_track(self, item):
        if item is None:
            return
        path = item.data(Qt.UserRole)
        if path and Path(path).exists():
            self._stop()
            self.open_track_requested.emit(path)
            self.accept()

    def _clear_tracks(self):
        from src.config import load, save
        cfg = load()
        cfg["recent_files"] = []
        save(cfg)
        self._fill_tracks([])

    def _stop(self):
        if self._player is not None:
            self._player.stop()

    def done(self, result):
        self._stop()
        if getattr(self, "_thumbs", None) is not None:
            from src.ui import threads
            threads.retire(self._thumbs)
            self._thumbs = None
        super().done(result)
