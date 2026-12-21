"""
AutoPrevias — Reproductor integrado de alta precisión (Fase C) — v3 pulido.

Características:
- Selector de modo: Pista original vs Previa generada con cambio instantáneo.
- Barra de seek táctil e instantánea (clic directo en cualquier punto para saltar).
- Sincronización bidireccional con el playhead de la forma de onda.
- Detección de estado ultra-robusta (compatible con macOS AVFoundation y Windows Media Foundation).
- Controles completos: Play/Pause (Space), Stop, -10s, +10s, Volumen con control de mute.
- Etiquetas de tiempo y estado con diseño premium dark glassmorphism.
"""

from __future__ import annotations

from src.themes import alpha as _alpha
from pathlib import Path

import numpy as np
import os
from PySide6.QtCore import Qt, Signal, QUrl, QTimer

from src import i18n
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSlider,
)

MEDIA_ERROR = ""
try:
    from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
    HAS_MEDIA = os.environ.get("AUTOPREVIAS_NO_MEDIA") != "1"   # solo si se fuerza a mano (pruebas)
except Exception as _e:                                         # ImportError o fallo al cargar las DLL de Qt Multimedia
    HAS_MEDIA = False
    MEDIA_ERROR = f"{type(_e).__name__}: {_e}"
    try:
        from src.main import _log_startup
        _log_startup(f"Qt Multimedia no disponible: {MEDIA_ERROR}")
    except Exception:
        pass

# ── Paleta estética Rack Synth ────────────────────────────────────────────────
_BG2      = "#121419"
_BG3      = "#181b22"
_BG4      = "#21252f"
_BG5      = "#2a2f3c"
_ACCENT   = "#ff1e38"
_ACCENT2  = "#ff3e55"
_GREEN    = "#27c98a"
_RED      = "#ff1e38"
_WARN     = "#ff7b2b"
_TEXT     = "#e2e5eb"
_TEXT_DIM = "#505563"
_BORDER   = "#272b36"


def _fmt(ms: int) -> str:
    s = ms // 1000
    return f"{s // 60}:{s % 60:02d}"


class StereoVUMeter(QWidget):
    """
    Medidor estéreo de nivel VU / Peak estilo hardware rack synth.
    Muestra dos canales independientes (L y R) con 14 segmentos LED discretos:
    - 8 verdes (-36 dB a -12 dB)
    - 4 ámbar (-12 dB a -3 dB)
    - 2 rojo carmesí (-3 dB a 0 dB / Peak Clip)
    Incluye indicador Peak-Hold ultra-rápido y caída analógica suave.
    """
    NUM_SEGS = 14

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(116, 24)
        self.setToolTip("Medidor de nivel estéreo VU / Peak (L / R en dBFS)")

        self._lvl_l = 0.0
        self._lvl_r = 0.0
        self._peak_l = 0.0
        self._peak_r = 0.0
        self._peak_hold_l = 0
        self._peak_hold_r = 0

        # Precalcular colores lit (encendido) y dim (apagado)
        self._colors_lit = []
        self._colors_dim = []
        for i in range(self.NUM_SEGS):
            if i < 8:
                self._colors_lit.append(QColor("#27c98a"))
                self._colors_dim.append(QColor("#0d2419"))
            elif i < 12:
                self._colors_lit.append(QColor("#ff9020"))
                self._colors_dim.append(QColor("#2a1805"))
            else:
                self._colors_lit.append(QColor("#ff1e38"))
                self._colors_dim.append(QColor("#2b060a"))

    def set_levels(self, l_amp: float, r_amp: float):
        """Actualiza los niveles de audio en tiempo real con ataque instantáneo."""
        self._lvl_l = max(l_amp, self._lvl_l * 0.72)
        self._lvl_r = max(r_amp, self._lvl_r * 0.72)

        seg_l = self._amp_to_seg(self._lvl_l)
        seg_r = self._amp_to_seg(self._lvl_r)

        # Peak hold L
        if seg_l >= self._peak_l:
            self._peak_l = float(seg_l)
            self._peak_hold_l = 15  # ~500ms
        else:
            if self._peak_hold_l > 0:
                self._peak_hold_l -= 1
            else:
                self._peak_l = max(0.0, self._peak_l - 0.5)

        # Peak hold R
        if seg_r >= self._peak_r:
            self._peak_r = float(seg_r)
            self._peak_hold_r = 15
        else:
            if self._peak_hold_r > 0:
                self._peak_hold_r -= 1
            else:
                self._peak_r = max(0.0, self._peak_r - 0.5)

        self.update()

    def decay_step(self) -> bool:
        """Decae suavemente hacia 0 cuando se pausa o detiene. Devuelve True si aún hay actividad."""
        self._lvl_l *= 0.62
        self._lvl_r *= 0.62
        self._peak_l = max(0.0, self._peak_l - 0.8)
        self._peak_r = max(0.0, self._peak_r - 0.8)
        self.update()
        return self._lvl_l > 0.005 or self._lvl_r > 0.005 or self._peak_l > 0.1 or self._peak_r > 0.1

    def reset(self):
        """Restablece los medidores a cero."""
        self._lvl_l = 0.0
        self._lvl_r = 0.0
        self._peak_l = 0.0
        self._peak_r = 0.0
        self._peak_hold_l = 0
        self._peak_hold_r = 0
        self.update()

    def _amp_to_seg(self, amp: float) -> int:
        if amp <= 0.001:
            return 0
        db = 20.0 * np.log10(max(1e-4, amp))
        # Escala: -36 dB (seg 0) a 0 dB (seg 14)
        norm = (db + 36.0) / 36.0
        return int(np.clip(norm * self.NUM_SEGS, 0, self.NUM_SEGS))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)

        w = self.width()
        h = self.height()

        # Marco del chasis del medidor
        painter.fillRect(0, 0, w, h, QColor("#101217"))
        painter.setPen(QColor("#232733"))
        painter.drawRect(0, 0, w - 1, h - 1)

        # Labels "L" y "R"
        font = QFont("Helvetica", 7, QFont.Bold)
        painter.setFont(font)
        painter.setPen(QColor("#8c93a4"))
        painter.drawText(3, 9, "L")
        painter.drawText(3, 20, "R")

        seg_x_start = 14
        seg_w = 6.0
        seg_gap = 1.2
        bar_h = 7

        segs_active_l = self._amp_to_seg(self._lvl_l)
        segs_active_r = self._amp_to_seg(self._lvl_r)
        peak_idx_l = int(self._peak_l)
        peak_idx_r = int(self._peak_r)

        for i in range(self.NUM_SEGS):
            x = int(seg_x_start + i * (seg_w + seg_gap))

            # Canal L (fila superior y=3)
            is_lit_l = (i < segs_active_l) or (i == peak_idx_l and peak_idx_l > 0)
            color_l = self._colors_lit[i] if is_lit_l else self._colors_dim[i]
            painter.fillRect(x, 3, int(seg_w), bar_h, color_l)

            # Canal R (fila inferior y=13)
            is_lit_r = (i < segs_active_r) or (i == peak_idx_r and peak_idx_r > 0)
            color_r = self._colors_lit[i] if is_lit_r else self._colors_dim[i]
            painter.fillRect(x, 13, int(seg_w), bar_h, color_r)

        painter.end()


class ClickableSlider(QSlider):
    """QSlider con salto directo al hacer clic en cualquier parte de la barra."""
    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            w = self.width()
            if w > 0:
                pos = ev.position().x()
                pct = max(0.0, min(1.0, pos / w))
                val = self.minimum() + int(pct * (self.maximum() - self.minimum()))
                self.setValue(val)
                self.sliderMoved.emit(val)
        super().mousePressEvent(ev)


def kick_pulse(low: np.ndarray, win: int = 15) -> np.ndarray:
    """Energía de graves (50 por segundo) → golpe del bombo 0..1. Se quita el «suelo» de ±0,3 s (un bajo continuo no
    cuenta como golpe) y cada golpe cae de forma exponencial, para que se vea latir y no parpadear."""
    low = np.asarray(low, dtype=np.float32)
    if len(low) < 3:
        return np.zeros(len(low), dtype=np.float32)
    pad = np.pad(low, win, mode="edge")
    floor = np.lib.stride_tricks.sliding_window_view(pad, 2 * win + 1).min(axis=1)
    hit = low - floor
    top = float(np.percentile(hit, 97))
    if top < 1e-3:
        return np.zeros(len(low), dtype=np.float32)
    hit = np.clip(hit / top, 0.0, 1.0)
    out = np.empty(len(hit), dtype=np.float32)
    v = 0.0
    for i, h in enumerate(hit.tolist()):
        v = h if h > v else v * 0.86
        out[i] = v
    return out


class PlayerWidget(QWidget):
    """
    Reproductor de audio integrado con PySide6.QtMultimedia.

    Señales:
        position_changed(float)  — posición actual en segundos (para el playhead)
        track_switched(str)      — path del track activo ("original" vs "preview")
    """
    position_changed = Signal(float)
    track_switched   = Signal(str)
    playing_changed  = Signal(bool)        # v7.2: suena / se para (cabezal fluido, latido de la onda y vinilo)
    compare_requested = Signal()           # v7.2: ⇄ original / previa en el mismo momento del tema

    def __init__(self, parent=None):
        super().__init__(parent)
        self._source_path  = ""
        self._preview_path = ""
        self._current_path = ""
        self._seeking      = False
        self._ready        = False
        self._dur_ms       = 0
        self._autoplay     = False
        self._loop_enabled = False
        self._player = None                # se crea en _setup_player (None si Qt Multimedia no arranca)
        self._audio_out = None

        # Datos para el medidor VU estéreo
        self._vu_cache: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self._vu_peaks_L: np.ndarray | None = None
        self._vu_peaks_R: np.ndarray | None = None
        self._vu_fps: float = 50.0
        self._pulse_cache: dict[str, np.ndarray] = {}      # v7.2: golpe del bombo (0..1), 50 valores por segundo

        self._build_ui()
        self._setup_player()

    # ── Construcción UI ───────────────────────────────────────────────────────

    def _build_ui(self):
        # v7.2: a la izquierda, la carátula del tema girando como un vinilo; a la derecha, los controles de siempre
        from src.ui.vinyl import VinylDisc
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)
        self._vinyl = VinylDisc()
        self._vinyl.clicked.connect(lambda: self.toggle_play())
        outer.addWidget(self._vinyl, 0, Qt.AlignVCenter)
        root = QVBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)
        outer.addLayout(root, 1)

        # ── Fila superior: Selector de pista (Original / Previa) + Estado ───
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)

        # Pills de selección de pista
        self._btn_mode_source = QPushButton("🎵 Pista Original")
        self._btn_mode_source.setFixedHeight(24)
        self._btn_mode_source.setCursor(Qt.PointingHandCursor)
        self._btn_mode_source.setToolTip("Escuchar la canción completa original")
        self._btn_mode_source.clicked.connect(lambda _=False: self._switch_to_source())

        self._btn_mode_preview = QPushButton("✨ Previa Generada")
        self._btn_mode_preview.setFixedHeight(24)
        self._btn_mode_preview.setCursor(Qt.PointingHandCursor)
        self._btn_mode_preview.setEnabled(False)
        self._btn_mode_preview.setToolTip("Escuchar la previa recortada con sus transiciones y cambios de BPM")
        self._btn_mode_preview.clicked.connect(lambda _=False: self._switch_to_preview())

        # v7.2: comparar la previa con el original sin perder el sitio
        self._btn_compare = QPushButton("⇄ Comparar")
        self._btn_compare.setFixedHeight(24)
        self._btn_compare.setCursor(Qt.PointingHandCursor)
        self._btn_compare.setEnabled(False)
        self._btn_compare.setToolTip("Salta entre la previa y el original en el MISMO momento del tema, sin parar la música (tecla C)")
        self._btn_compare.clicked.connect(lambda _=False: self.compare_requested.emit())
        self._btn_compare.setStyleSheet(f"""
            QPushButton {{ background: {_BG3}; color: {_TEXT}; border: 1px solid {_BORDER}; border-radius: 5px;
                font-size: 10px; font-weight: 700; padding: 0 10px; }}
            QPushButton:hover {{ background: {_BG5}; border-color: {_alpha(_ACCENT, 0x88)}; }}
            QPushButton:disabled {{ color: {_TEXT_DIM}; background: transparent; border-color: transparent; }}
        """)

        self._update_mode_buttons_style(is_source=True)

        top_row.addWidget(self._btn_mode_source)
        top_row.addWidget(self._btn_mode_preview)
        top_row.addWidget(self._btn_compare)
        top_row.addStretch()

        self._lbl_status = QLabel("Sin archivo cargado")
        self._lbl_status.setStyleSheet(
            f"color: {_TEXT_DIM}; font-size: 10px; font-weight: 500; background: transparent; border: none;"
        )
        top_row.addWidget(self._lbl_status)
        root.addLayout(top_row)

        # ── Barra de seek táctil ───────────────────────────────────────────
        self._slider = ClickableSlider(Qt.Horizontal)
        self._slider.setRange(0, 1000)
        self._slider.setValue(0)
        self._slider.setEnabled(False)
        self._slider.setFixedHeight(16)
        self._slider.setCursor(Qt.PointingHandCursor)
        self._slider.setToolTip("Haz clic en cualquier punto para saltar a ese segundo")
        self._slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                background: {_BG3};
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {_ACCENT}, stop:1 {_ACCENT2});
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: white;
                width: 10px;
                height: 10px;
                border-radius: 5px;
                margin: -3px 0;
                border: 2px solid {_ACCENT};
            }}
            QSlider::handle:horizontal:hover {{
                background: {_ACCENT};
                border-color: white;
            }}
            QSlider::handle:horizontal:disabled {{
                background: {_BG4};
                border-color: {_BG4};
            }}
        """)
        self._slider.sliderPressed.connect(self._on_slider_pressed)
        self._slider.sliderReleased.connect(self._on_slider_released)
        self._slider.sliderMoved.connect(self._on_slider_moved)
        root.addWidget(self._slider)

        # ── Fila de controles principales ─────────────────────────────────
        ctrl_row = QHBoxLayout()
        ctrl_row.setContentsMargins(0, 0, 0, 0)
        ctrl_row.setSpacing(6)

        # Tiempo actual / total — LED digital rojo estilo sintetizador
        self._lbl_time = QLabel("0:00 / 0:00")
        self._lbl_time.setAlignment(Qt.AlignCenter)
        self._lbl_time.setStyleSheet(
            "color: #ff203a; font-size: 11px; font-weight: 800; font-family: 'Menlo', 'Consolas', monospace;"
            "background: #190507; border: 1px solid rgba(255, 32, 58, 68); border-radius: 8px; padding: 2px 8px;"
        )
        # v7.1.1: ancho medido con la fuente real (en Mac «40:18» se cortaba con el ancho fijo de antes)
        self._lbl_time.ensurePolished()
        self._lbl_time.setFixedWidth(self._lbl_time.fontMetrics().horizontalAdvance("00:00 / 00:00") + 24)
        ctrl_row.addWidget(self._lbl_time)

        # Medidor estéreo VU estilo hardware rack
        self._vu_meter = StereoVUMeter(self)
        ctrl_row.addWidget(self._vu_meter)

        ctrl_row.addStretch()

        # Botón ◀◀ (-10s / Flecha Izquierda: -5s)
        self._btn_rew = self._mk_btn("◀◀", _BG3, _TEXT, w=30)
        self._btn_rew.setToolTip("Retroceder 10s (Flecha Izquierda: -5s)")
        self._btn_rew.clicked.connect(self._rewind)
        ctrl_row.addWidget(self._btn_rew)

        # Botón STOP ⏹ (Escape)
        self._btn_stop = self._mk_btn("⏹", _BG3, _TEXT, w=30)
        self._btn_stop.setToolTip("Detener (Escape)")
        self._btn_stop.clicked.connect(self.stop)
        ctrl_row.addWidget(self._btn_stop)

        # Botón PLAY/PAUSE ▶ (Barra espaciadora) — destacado
        self._btn_play = QPushButton("▶")
        self._btn_play.setFixedSize(46, 28)
        self._btn_play.setCursor(Qt.PointingHandCursor)
        self._btn_play.setToolTip("Reproducir / Pausar (Barra espaciadora)")
        self._btn_play.setEnabled(False)
        self._btn_play.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {_ACCENT}, stop:1 #b30018);
                color: white;
                border: 1px solid #ff5268;
                border-radius: 7px;
                font-size: 13px;
                font-weight: 800;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #ff3b52, stop:1 #cc001c);
                border-color: white;
            }}
            QPushButton:pressed {{
                background: #8f0013;
            }}
            QPushButton:disabled {{
                background: {_BG4};
                color: {_TEXT_DIM};
                border-color: transparent;
            }}
        """)
        self._btn_play.clicked.connect(self.toggle_play)
        ctrl_row.addWidget(self._btn_play)

        # Botón ▶▶ (+10s / Flecha Derecha: +5s)
        self._btn_fwd = self._mk_btn("▶▶", _BG3, _TEXT, w=30)
        self._btn_fwd.setToolTip("Avanzar 10s (Flecha Derecha: +5s)")
        self._btn_fwd.clicked.connect(self._forward)
        ctrl_row.addWidget(self._btn_fwd)

        # Botón LOOP 🔁
        self._btn_loop = self._mk_btn("🔁", _BG3, _TEXT_DIM, w=30)
        self._btn_loop.setToolTip("Modo Bucle continuo (Loop infinito)")
        self._btn_loop.clicked.connect(self._toggle_loop)
        ctrl_row.addWidget(self._btn_loop)

        ctrl_row.addStretch()

        # Volumen
        vol_box = QHBoxLayout()
        vol_box.setSpacing(5)
        self._btn_mute = QPushButton("🔊")
        self._btn_mute.setFixedSize(22, 22)
        self._btn_mute.setStyleSheet("background: transparent; border: none; font-size: 11px;")
        self._btn_mute.setCursor(Qt.PointingHandCursor)
        self._btn_mute.clicked.connect(self._toggle_mute)
        vol_box.addWidget(self._btn_mute)

        self._vol_slider = QSlider(Qt.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setValue(90)
        self._vol_slider.setFixedWidth(60)
        self._vol_slider.setFixedHeight(12)
        self._vol_slider.setToolTip("Volumen")
        self._vol_slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                background: {_BG3};
                height: 3px;
                border-radius: 1.5px;
            }}
            QSlider::sub-page:horizontal {{
                background: {_TEXT};
                height: 3px;
                border-radius: 1.5px;
            }}
            QSlider::handle:horizontal {{
                background: white;
                width: 9px; height: 9px;
                border-radius: 4.5px;
                margin: -3px 0;
            }}
        """)
        self._vol_slider.valueChanged.connect(self._on_volume_changed)
        vol_box.addWidget(self._vol_slider)
        ctrl_row.addLayout(vol_box)

        root.addLayout(ctrl_row)

        if not HAS_MEDIA:
            warn = QLabel("⚠ No se puede reproducir audio en este equipo. Reinstala AutoPrevias; si sigue, escribe a radicalrecordsvlc@gmail.com.")
            warn.setWordWrap(True)
            warn.setAlignment(Qt.AlignCenter)
            warn.setStyleSheet(f"color: {_WARN}; font-size: 10px; background: transparent; border: none;")
            root.addWidget(warn)

    def _mk_btn(self, text: str, bg: str, fg: str, w: int = 30) -> QPushButton:
        btn = QPushButton(text)
        btn.setFixedSize(w, 26)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: {bg};
                color: {fg};
                border: 1px solid {_BORDER};
                border-radius: 5px;
                font-size: 10px;
                font-weight: 700;
            }}
            QPushButton:hover {{
                background: {_BG5};
                border-color: {_alpha(_ACCENT, 0x44)};
            }}
            QPushButton:disabled {{
                background: {_BG3};
                color: {_TEXT_DIM};
                border-color: transparent;
            }}
        """)
        return btn

    def _update_mode_buttons_style(self, is_source: bool):
        if is_source:
            self._btn_mode_source.setStyleSheet(f"""
                QPushButton {{
                    background: {_alpha(_ACCENT, 0x25)};
                    color: {_ACCENT};
                    border: 1px solid {_alpha(_ACCENT, 0x66)};
                    border-radius: 5px;
                    font-size: 10px;
                    font-weight: 700;
                    padding: 0 8px;
                }}
            """)
            self._btn_mode_preview.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {_TEXT_DIM};
                    border: 1px solid transparent;
                    border-radius: 5px;
                    font-size: 10px;
                    font-weight: 600;
                    padding: 0 8px;
                }}
                QPushButton:hover {{
                    color: {_TEXT};
                    border-color: {_BORDER};
                }}
            """)
        else:
            self._btn_mode_source.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {_TEXT_DIM};
                    border: 1px solid transparent;
                    border-radius: 5px;
                    font-size: 10px;
                    font-weight: 600;
                    padding: 0 8px;
                }}
                QPushButton:hover {{
                    color: {_TEXT};
                    border-color: {_BORDER};
                }}
            """)
            self._btn_mode_preview.setStyleSheet(f"""
                QPushButton {{
                    background: {_alpha(_GREEN, 0x25)};
                    color: {_GREEN};
                    border: 1px solid {_alpha(_GREEN, 0x66)};
                    border-radius: 5px;
                    font-size: 10px;
                    font-weight: 700;
                    padding: 0 8px;
                }}
            """)

    # ── Setup QMediaPlayer ────────────────────────────────────────────────────

    def _setup_player(self):
        if not HAS_MEDIA:
            return

        # Asegurar que Qt descubra los plugins multimedia en bundles standalone
        try:
            from PySide6.QtCore import QCoreApplication
            import sys
            base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent.parent
            for p_dir in [
                base / "PySide6" / "qt-plugins",
                base / "PySide6" / "plugins",
                base / "qt-plugins",
                base / "plugins",
            ]:
                if p_dir.is_dir() and str(p_dir) not in QCoreApplication.libraryPaths():
                    QCoreApplication.addLibraryPath(str(p_dir))
        except Exception:
            pass

        try:
            self._audio_out = QAudioOutput(self)
            self._audio_out.setVolume(self._vol_slider.value() / 100.0)

            self._player = QMediaPlayer(self)
            self._player.setAudioOutput(self._audio_out)

            self._player.positionChanged.connect(self._on_position)
            self._player.durationChanged.connect(self._on_duration)
            self._player.playbackStateChanged.connect(self._on_state)
            self._player.mediaStatusChanged.connect(self._on_media_status)
            self._player.errorOccurred.connect(self._on_error)
        except Exception as e:
            self._audio_out = None
            self._player = None
            try:
                from src.main import _log_startup
                _log_startup(f"No se pudo crear el reproductor de audio: {type(e).__name__}: {e}")
            except Exception:
                pass

        # Timer de refresco para el medidor VU (30 FPS)
        self._vu_timer = QTimer(self)
        self._vu_timer.setInterval(33)
        self._vu_timer.timeout.connect(self._on_vu_tick)

    # ── Gestión de pistas ─────────────────────────────────────────────────────

    def set_source_track(self, path: str, autoplay: bool = False):
        """Asigna y carga el track original subido por el usuario."""
        self._source_path = path
        self._source_play_path = None
        self._preview_path = ""                    # v7.2: la previa de otro tema ya no vale (antes se quedaba y sonaba)
        self._btn_mode_preview.setEnabled(False)
        self._btn_compare.setEnabled(False)
        self._btn_mode_source.setEnabled(True)
        self._switch_to_source(autoplay=autoplay)

    def set_preview_track(self, path: str, autoplay: bool = True):
        """Asigna la previa generada y cambia la reproducción a ella."""
        self._preview_path = path
        self._btn_mode_preview.setEnabled(True)
        self._btn_compare.setEnabled(bool(self._source_path))
        self._switch_to_preview(autoplay=autoplay)

    def is_playing_preview(self) -> bool:
        return bool(self._preview_path) and bool(self._current_path) and \
            str(Path(self._preview_path).resolve()) == self._current_path

    def jump_to(self, preview: bool, time_sec: float):
        """Cambia de pista (previa u original) y se coloca en `time_sec`; si estaba sonando, sigue sonando."""
        if not HAS_MEDIA or self._player is None:
            return
        playing = self.is_playing()
        (self._switch_to_preview if preview else self._switch_to_source)(autoplay=playing)
        self._pending_seek = max(0.0, float(time_sec))
        if not playing:
            self._keep_pending = True
        self.position_changed.emit(self._pending_seek)

    def set_cover(self, path: str | None):
        """Carátula del vinilo."""
        self._vinyl.set_cover(path)

    def pulse_at(self, sec: float) -> float:
        """Golpe del bombo (0..1) en ese segundo de la pista que está cargada (0 si aún no se ha medido)."""
        pk = self._pulse_cache.get(self._pulse_key())
        if pk is None or len(pk) < 2:
            return 0.0
        x = float(sec) * self._vu_fps
        i = int(x)
        if i < 0 or i + 1 >= len(pk):
            return 0.0
        f = x - i
        return float(pk[i]) * (1.0 - f) + float(pk[i + 1]) * f

    def _pulse_key(self) -> str:
        p = self._current_path
        src = self._source_path
        if p and src and Path(p).name.startswith("fx_monitor_"):
            return str(Path(src).resolve())
        return p

    def _switch_to_source(self, autoplay: bool = False):
        if not self._source_path:
            return
        self._update_mode_buttons_style(is_source=True)
        self.load_file(getattr(self, "_source_play_path", None) or self._source_path, autoplay=autoplay)
        self.track_switched.emit("source")

    def _switch_to_preview(self, autoplay: bool = False):
        if not self._preview_path:
            return
        self._update_mode_buttons_style(is_source=False)
        self.load_file(self._preview_path, autoplay=autoplay)
        self.track_switched.emit("preview")

    def load_file(self, path: str, autoplay: bool = False):
        """Carga un archivo en QMediaPlayer."""
        if not HAS_MEDIA or getattr(self, "_player", None) is None:
            return
        resolved = Path(path).resolve()
        if not resolved.exists():
            self._set_status(f"❌ Archivo no encontrado: {resolved.name}", _RED)
            return

        from src.engine.audio_io import repair_wav_header_if_needed
        repair_wav_header_if_needed(str(resolved))

        self._current_path = str(resolved)
        self._ready        = False
        self._dur_ms       = 0
        self._autoplay     = autoplay

        # Obtener duración inmediata mediante SoundFile para no depender únicamente del buffer de Qt
        try:
            import soundfile as sf
            info = sf.info(str(resolved))
            if info.duration > 0:
                self._dur_ms = int(info.duration * 1000)
                self._lbl_time.setText(f"0:00 / {_fmt(self._dur_ms)}")
                self._ready = True
        except Exception:
            self._lbl_time.setText("0:00 / 0:00")

        self._btn_play.setEnabled(True)
        self._slider.setEnabled(True)
        self._slider.setValue(0)
        self._set_status("Cargando…", _TEXT_DIM)

        self._get_or_load_vu(str(resolved))

        self._player.stop()
        self._player.setSource(QUrl.fromLocalFile(str(resolved)))

    # ── Controles de reproducción ─────────────────────────────────────────────

    def toggle_play(self):
        """Alterna play/pause. Si estaba al final, recomienza desde 0."""
        if not HAS_MEDIA or self._player is None or not self._current_path:
            return

        # Si llegó al final, volver al inicio
        if self._dur_ms > 0 and self._player.position() >= self._dur_ms:
            self._player.setPosition(0)

        state = self._player.playbackState()
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
        else:
            self._player.play()

    def release(self):
        """Suelta el archivo cargado (en Windows un archivo abierto por el reproductor no se puede borrar)."""
        if not HAS_MEDIA or getattr(self, "_player", None) is None:
            return
        try:
            self._player.stop()
            self._player.setSource(QUrl())
        except Exception:
            pass
        self._current_path = ""
        self._source_path = ""
        self._ready = False
        self._dur_ms = 0
        self._btn_play.setEnabled(False)
        self._slider.setValue(0)
        self._lbl_time.setText("0:00 / 0:00")
        self._vu_meter.reset()

    def stop(self):
        """Detiene y vuelve al inicio."""
        if not HAS_MEDIA or getattr(self, "_player", None) is None:
            return
        self._player.stop()
        self._slider.setValue(0)
        self._lbl_time.setText(f"0:00 / {_fmt(self._dur_ms)}")
        self._vu_meter.reset()
        self.position_changed.emit(0.0)

    def seek(self, time_sec: float):
        """Seek solicitado externamente (por ejemplo al hacer clic en la waveform)."""
        if not HAS_MEDIA or getattr(self, "_player", None) is None:
            return
        ms = int(time_sec * 1000)
        if self._dur_ms > 0:
            ms = max(0, min(ms, self._dur_ms))
        self._player.setPosition(ms)
        if self._dur_ms > 0:
            self._slider.blockSignals(True)
            self._slider.setValue(int(ms * 1000 / self._dur_ms))
            self._slider.blockSignals(False)
            self._lbl_time.setText(f"{_fmt(ms)} / {_fmt(self._dur_ms)}")
        self.position_changed.emit(ms / 1000.0)

    def play_from(self, time_sec: float):
        """Reproduce desde `time_sec`. Si el archivo aún se está cargando (Windows ignora el salto mientras carga),
        el salto y el «play» se aplican en cuanto el medio está listo."""
        if not HAS_MEDIA or self._player is None or not self._current_path:
            return
        MS = QMediaPlayer.MediaStatus
        st = self._player.mediaStatus()
        if st in (MS.LoadedMedia, MS.BufferedMedia, MS.EndOfMedia):
            self._pending_seek = None
            self.seek(time_sec)
            self._player.play()
            ms = int(time_sec * 1000)
            # Windows (WMF): un salto justo antes de «play» a veces se pierde; se repite si no ha llegado
            QTimer.singleShot(120, self, lambda ms=ms: (abs(self._player.position() - ms) > 400 and self._player.position() < ms)
                              and self._player.setPosition(ms))
        else:
            self._pending_seek = float(time_sec)
            self._autoplay = True

    def is_playing(self) -> bool:
        if not HAS_MEDIA or getattr(self, "_player", None) is None:
            return False
        return self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def is_playing_source(self) -> bool:
        cur = self._current_path
        if not cur:
            return False
        for p in (self._source_path, getattr(self, "_source_play_path", None)):
            if p and (cur == p or str(Path(p).resolve()) == cur):
                return True
        return False

    def set_source_play_file(self, path: str | None):
        """v6.5.3: cambia el archivo que suena como «pista original» (el tema con los efectos ya aplicados) sin perder
        la posición ni el play. `None` vuelve al archivo original."""
        self._source_play_path = path or None
        if not HAS_MEDIA or not self._source_path or not self.is_playing_source():
            return
        new = str(Path(path or self._source_path).resolve())
        if new == self._current_path:
            return
        pos = self.get_position_seconds()
        playing = self.is_playing()
        self.load_file(new, autoplay=playing)
        self._pending_seek = pos
        if not playing:
            self._keep_pending = True

    # ── Callbacks de eventos ──────────────────────────────────────────────────

    def _on_position(self, ms: int):
        if self._seeking or (ms == 0 and getattr(self, "_pending_seek", None) is not None):
            return                                  # (al cambiar de pista: el salto pendiente llega enseguida)
        if self._dur_ms <= 0 and self._player.duration() > 0:
            self._dur_ms = self._player.duration()
            self._ready  = True
            self._btn_play.setEnabled(True)
            self._slider.setEnabled(True)

        if self._dur_ms > 0:
            pct = max(0, min(1000, int(ms * 1000 / self._dur_ms)))
            self._slider.blockSignals(True)
            self._slider.setValue(pct)
            self._slider.blockSignals(False)
            t_str = f"{_fmt(ms)} / {_fmt(self._dur_ms)}"
            if getattr(self, "_last_time_str", None) != t_str:
                self._last_time_str = t_str
                self._lbl_time.setText(t_str)

        # Emitir siempre para que la waveform sincronice el playhead en ambos modos
        self.position_changed.emit(ms / 1000.0)

    def _on_duration(self, ms: int):
        if ms > 0:
            self._dur_ms = ms
            self._ready  = True
            self._btn_play.setEnabled(True)
            self._slider.setEnabled(True)
            self._lbl_time.setText(f"0:00 / {_fmt(ms)}")
            if getattr(self, "_status_src", "") == "Cargando…":
                tag = "🎵 Pista original lista" if self.is_playing_source() else "✨ Previa lista"
                self._set_status(f"✅ {tag}", _GREEN)

    def _on_state(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self._btn_play.setText("⏸")
            self._vinyl.set_playing(True)
            self.playing_changed.emit(True)
            tag = "Pista original" if self.is_playing_source() else "Previa"
            self._set_status(f"▶ Reproduciendo ({tag})", _GREEN)
            self._vu_timer.start()
        else:
            self._btn_play.setText("▶")
            self._vinyl.set_playing(False)
            self.playing_changed.emit(False)
            if state == QMediaPlayer.PlaybackState.PausedState:
                self._set_status("⏸ Pausado", _TEXT_DIM)
            elif self._ready:
                self._set_status("⏹ Detenido", _TEXT_DIM)

    def _on_vu_tick(self):
        if not HAS_MEDIA or getattr(self, "_player", None) is None:
            return
        is_playing = (self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState)
        if is_playing:
            pos_s = self._player.position() / 1000.0
            idx = int(pos_s * self._vu_fps)
            if self._vu_peaks_L is not None and 0 <= idx < len(self._vu_peaks_L):
                vl = float(self._vu_peaks_L[idx])
                vr = float(self._vu_peaks_R[idx])
            else:
                vl, vr = 0.0, 0.0
            self._vu_meter.set_levels(vl, vr)
        else:
            still = self._vu_meter.decay_step()
            if not still:
                self._vu_timer.stop()

    def _get_or_load_vu(self, path: str):
        """Perfil del vúmetro. v6.4: se calcula en segundo plano (antes decodificaba el tema entero en el hilo de la
        interfaz y la ventana se quedaba congelada unos segundos al cargar, sobre todo en Windows)."""
        if path in self._vu_cache:
            self._vu_peaks_L, self._vu_peaks_R = self._vu_cache[path]
            return
        # v6.7.3: la copia del tema con efectos (fx_monitor_*.wav) dura lo mismo que el original: se reutiliza su
        # vúmetro en vez de decodificar el tema entero otra vez en cada cambio de efecto
        src = getattr(self, "_source_path", "")
        if Path(path).name.startswith("fx_monitor_") and src:
            cached = self._vu_cache.get(str(Path(src).resolve())) or self._vu_cache.get(src)
            if cached is not None:
                self._vu_peaks_L, self._vu_peaks_R = cached
                return
        self._vu_peaks_L = self._vu_peaks_R = None
        self._vu_target = path
        import threading

        def _work(p=path):
            peaks = self._compute_vu_profile(p)
            if peaks is None:
                return
            self._vu_cache[p] = peaks
            while len(self._vu_cache) > 6:                       # v6.7.3: sin acumular memoria tema tras tema
                try:
                    self._vu_cache.pop(next(iter(self._vu_cache)))
                except (StopIteration, KeyError, RuntimeError):
                    break
            if getattr(self, "_vu_target", None) == p:            # sigue siendo la pista cargada
                self._vu_peaks_L, self._vu_peaks_R = peaks
        threading.Thread(target=_work, name="vu-profile", daemon=True).start()

    def _build_vu_profile(self, path: str):
        """Versión síncrona (se mantiene para pruebas y usos puntuales)."""
        peaks = self._compute_vu_profile(path)
        self._vu_peaks_L, self._vu_peaks_R = peaks if peaks else (None, None)

    def _compute_vu_profile(self, path: str):
        """(picos izquierda, picos derecha), 50 por segundo. v7.2: se lee a trozos (un tema de 40 minutos ocupaba casi
        1 GB de memoria de golpe) y de paso se mide el golpe del bombo para el latido de la onda."""
        try:
            import soundfile as sf
            try:
                pl, pr, low = [], [], []
                with sf.SoundFile(path) as f:
                    hop = max(1, int(f.samplerate / self._vu_fps))
                    sub = max(1, hop // 8)                              # medias cortas ≈ solo graves (~200 Hz)
                    for block in f.blocks(blocksize=hop * 1000, dtype="float32", always_2d=True):
                        n = len(block) // hop
                        if n <= 0:
                            break
                        b = block[:n * hop]
                        right = b[:, 1] if b.shape[1] > 1 else b[:, 0]
                        pl.append(np.max(np.abs(b[:, 0].reshape(n, hop)), axis=1))
                        pr.append(np.max(np.abs(right.reshape(n, hop)), axis=1))
                        mono = (b[:, 0] + right).reshape(n, hop)[:, :sub * (hop // sub)]
                        low.append(np.abs(mono.reshape(n, hop // sub, sub).mean(axis=2)).max(axis=1))
                if not pl:
                    return None
                self._store_pulse(path, np.concatenate(low))
                return np.concatenate(pl), np.concatenate(pr)
            except Exception:
                from src.engine.audio_io import load_audio_file
                y, sr = load_audio_file(path, sr=22050, mono=False, dtype=np.float32)
            if y.ndim == 1:
                y = np.stack([y, y])
            elif y.shape[0] == 1:
                y = np.repeat(y, 2, axis=0)
            hop = int(sr / self._vu_fps)
            n_frames = y.shape[1] // max(1, hop)
            if n_frames <= 0:
                return None
            y_l = y[0, :n_frames * hop].reshape(n_frames, hop)
            y_r = y[1, :n_frames * hop].reshape(n_frames, hop)
            sub = max(1, hop // 8)
            mono = (y_l + y_r)[:, :sub * (hop // sub)]
            self._store_pulse(path, np.abs(mono.reshape(n_frames, hop // sub, sub).mean(axis=2)).max(axis=1))
            return np.max(np.abs(y_l), axis=1), np.max(np.abs(y_r), axis=1)
        except Exception:
            return None

    def _store_pulse(self, path: str, low: np.ndarray) -> None:
        """Convierte la energía de graves en golpes 0..1: lo que sobresale de su alrededor, con subida seca y caída suave."""
        try:
            pulse = kick_pulse(low)
            self._pulse_cache[path] = pulse
            while len(self._pulse_cache) > 6:
                self._pulse_cache.pop(next(iter(self._pulse_cache)))
        except Exception:
            pass

    def _on_media_status(self, status):
        MS = QMediaPlayer.MediaStatus
        if status in (MS.LoadedMedia, MS.BufferedMedia):
            self._ready = True
            self._btn_play.setEnabled(True)
            self._slider.setEnabled(True)
            if self._autoplay:
                self._autoplay = False
                ps = getattr(self, "_pending_seek", None)
                self._pending_seek = None
                if ps is not None:
                    self.seek(ps)
                self._player.play()
            else:
                ps = getattr(self, "_pending_seek", None)
                if ps is not None and getattr(self, "_keep_pending", False):
                    self._pending_seek = None
                    self._keep_pending = False
                    self.seek(ps)
                tag = "Pista original lista" if self.is_playing_source() else "Previa lista"
                self._set_status(f"✅ {tag}", _GREEN)
        elif status == MS.LoadingMedia:
            self._set_status("Cargando…", _TEXT_DIM)
        elif status == MS.InvalidMedia:
            self._ready = False
            self._set_status("❌ Formato no compatible", _RED)
        elif status == MS.EndOfMedia:
            if self._loop_enabled and self._ready and HAS_MEDIA:
                self._player.setPosition(0)
                self._player.play()
                return
            self._set_status("⏹ Fin", _TEXT_DIM)
            self._slider.setValue(1000)

    def _toggle_loop(self):
        self._loop_enabled = not self._loop_enabled
        if self._loop_enabled:
            self._btn_loop.setStyleSheet(f"""
                QPushButton {{
                    background: {_alpha(_GREEN, 0x28)};
                    color: {_GREEN};
                    border: 1px solid {_alpha(_GREEN, 0x88)};
                    border-radius: 5px;
                    font-size: 11px;
                    font-weight: 800;
                }}
            """)
            self._btn_loop.setToolTip("Bucle activo: se reproducirá continuamente (Click para desactivar)")
        else:
            self._btn_loop.setStyleSheet(f"""
                QPushButton {{
                    background: {_BG3};
                    color: {_TEXT_DIM};
                    border: 1px solid {_BORDER};
                    border-radius: 5px;
                    font-size: 11px;
                }}
                QPushButton:hover {{
                    background: {_BG5};
                    border-color: {_alpha(_ACCENT, 0x44)};
                }}
            """)
            self._btn_loop.setToolTip("Modo Bucle continuo (Loop infinito)")

    def _on_error(self, error, error_string: str):
        if error_string:
            self._set_status(f"❌ {error_string}", _RED)

    def _on_slider_pressed(self):
        self._seeking = True

    def _on_slider_released(self):
        self._seeking = False
        if not HAS_MEDIA or self._dur_ms <= 0:
            return
        ms = int(self._slider.value() * self._dur_ms / 1000)
        self._player.setPosition(ms)
        self.position_changed.emit(ms / 1000.0)

    def _on_slider_moved(self, value: int):
        if self._dur_ms > 0:
            ms = int(value * self._dur_ms / 1000)
            self._lbl_time.setText(f"{_fmt(ms)} / {_fmt(self._dur_ms)}")

    def _on_volume_changed(self, value: int):
        if HAS_MEDIA:
            self._audio_out.setVolume(value / 100.0)
            if value == 0:
                self._btn_mute.setText("🔇")
            else:
                self._btn_mute.setText("🔊")

    def toggle_mute(self):
        if not HAS_MEDIA or getattr(self, "_player", None) is None:
            return
        is_muted = self._audio_out.isMuted()
        self._audio_out.setMuted(not is_muted)
        self._btn_mute.setText("🔇" if not is_muted else "🔊")

    def _toggle_mute(self):
        self.toggle_mute()

    def rewind(self, sec: float = 10.0):
        """Retrocede un número de segundos en la reproducción."""
        if HAS_MEDIA and self._ready:
            pos = max(0, self._player.position() - int(sec * 1000))
            self._player.setPosition(pos)
            self.position_changed.emit(pos / 1000.0)

    def forward(self, sec: float = 10.0):
        """Avanza un número de segundos en la reproducción."""
        if HAS_MEDIA and self._ready:
            pos = min(self._dur_ms, self._player.position() + int(sec * 1000))
            self._player.setPosition(pos)
            self.position_changed.emit(pos / 1000.0)

    def _rewind(self):
        self.rewind(10.0)

    def _forward(self):
        self.forward(10.0)

    def get_position_seconds(self) -> float:
        """Devuelve la posición actual de reproducción en segundos."""
        if HAS_MEDIA and self._ready:
            return self._player.position() / 1000.0
        return 0.0

    def _set_status(self, msg: str, color: str = _TEXT_DIM):
        self._status_src = msg
        i18n.set_text(self._lbl_status, msg)
        self._lbl_status.setStyleSheet(
            f"color: {color}; font-size: 11px; font-weight: 600; background: transparent; border: none;"
        )
