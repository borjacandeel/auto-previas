"""
AutoPrevias — Widget de forma de onda interactiva y profesional (Fase C+).

Novedades:
- Doble modo sincronizado:
  * "source"  → Visualiza la pista completa original con regiones coloreadas,
                cajas de corte discontinuas de la previa y límites arrastrables.
  * "preview" → Visualiza la forma de onda de la previa generada con sus
                transiciones, drops estirados y regiones de segmento en orden.
- Indicador en tiempo real de sección actual (badge dinámico con color y nombre:
  INTRO, SUBIDA, DROP 1, DESCANSO, DROP 2).
- Loader ultrarrápido con soundfile + numpy (<20ms para WAV) con fallback a librosa.
- Sincronización instantánea de playhead y seek por clic directo en cualquier punto.
- Líneas divisorias arrastrables con feedback visual continuo.
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from PySide6.QtCore import Qt, Signal, QThread, QTimer
from PySide6.QtGui import QColor

from src import i18n
from src.i18n import tr
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QPushButton

try:
    import pyqtgraph as pg
    pg.setConfigOptions(antialias=False, useOpenGL=False)
    HAS_PYQTGRAPH = True
except ImportError:
    HAS_PYQTGRAPH = False

if HAS_PYQTGRAPH:
    from src.ui.fx_lane import CutActionItem, FxBandItem, FxPalette, FxInspector, FxPlotWidget, assign_lanes, fx_label
    from src.engine.fx_events import DEFAULT_AMOUNT, DEFAULT_DURATION, MAX_EVENTS, MIN_DURATION, normalize_events
    from src.ui.wave_live import BeatItem, HoverTime, WaveShot, fmt_clock, fmt_len, place_labels

# ── Paleta estética ───────────────────────────────────────────────────────────
SECTION_COLORS: dict[str, tuple] = {
    "intro":     (220,  30,  50, 55),
    "buildup":   (255, 110,  20, 75),
    "drop":      (255,  25,  55, 95),
    "breakdown": (140,  20, 160, 60),
    "outro":     (200,  25,  60, 60),
    "unknown":   (100,  20,  35, 45),
}
SECTION_LABELS: dict[str, str] = {
    "intro": "Intro", "buildup": "Subida", "drop": "Drop",
    "breakdown": "Descanso", "outro": "Outro", "unknown": "Sección",
}
SECTION_ICONS: dict[str, str] = {
    "intro": "🎧", "buildup": "⚡", "drop": "🔥",
    "breakdown": "🌙", "outro": "🏁", "unknown": "🎵",
}

WAVEFORM_COLOR     = (255, 30, 56)         # neon crimson red
PREVIEW_WAVE_COLOR = (255, 75, 45)         # fiery flame orange-red
PLAYHEAD_COLOR     = "#ffffff"             # láser blanco puro
BOUNDARY_COLOR     = (255, 70, 95, 230)    # línea de corte carmesí brillante
START_LINE_COLOR   = (46, 213, 115, 255)   # verde esmeralda neón (inicio de corte)
END_LINE_COLOR     = (255, 71, 87, 255)    # rojo carmesí neón (fin de corte)
CUT_BORDER_COLOR   = (255, 45, 85, 200)    # borde luminoso caja de corte
MASK_BG_COLOR      = (6, 7, 10, 195)       # máscara oscura zonas fuera de previa
BG_COLOR           = (12, 13, 16)          # rack synth deep black

MAX_POINTS = 1600
CUT_ACT_Y = 0.64           # altura (en la onda) de los botones ▶ ✕ de cada corte, justo bajo su etiqueta
SNAP_SEC = 0.12            # los efectos «imantan» a los pulsos si están a menos de esto


# ── Loader ultrarrápido en background ──────────────────────────────────────────

class WaveformLoader(QThread):
    """Carga audio y calcula RMS en background con soundfile + numpy para máxima velocidad."""
    finished = Signal(object, float)   # (rms_array float32, duration_sec)
    error    = Signal(str)

    def __init__(self, path: str):
        super().__init__()
        self.path = path

    def run(self):
        try:
            if self.isInterruptionRequested():
                return
            from src.engine.audio_io import load_audio_file
            y, sr = load_audio_file(self.path, sr=22050, mono=True, dtype=np.float32)
            if self.isInterruptionRequested():
                return
            dur = len(y) / max(sr, 1)

            N = len(y)
            if N == 0:
                if not self.isInterruptionRequested():
                    self.finished.emit(np.zeros(100, dtype=np.float32), 0.0)
                return

            step = max(1, N // MAX_POINTS)
            trimmed = y[: (N // step) * step].reshape(-1, step)
            rms = np.sqrt(np.mean(trimmed**2, axis=1)).astype(np.float32)
            mx = float(rms.max())
            if mx > 1e-9:
                rms /= mx

            if not self.isInterruptionRequested():
                self.finished.emit(rms, float(dur))
        except Exception as e:
            if not self.isInterruptionRequested():
                self.error.emit(str(e))


# ── Widget principal ──────────────────────────────────────────────────────────

class WaveformWidget(QWidget):
    """
    Widget de forma de onda interactivo y profesional.
    Soporta visualización del track original y de la previa generada.
    """
    seek_requested     = Signal(float)  # clic en forma de onda → segundos
    boundaries_changed = Signal(list)   # límites arrastrados → [t0, t1, …]
    cuts_changed       = Signal(list)   # cortes ajustados → [(start, end), …]
    voice_drop_moved   = Signal(float)  # marcador voice drop arrastrado → segundos
    cut_play_requested   = Signal(int)  # ▶ de un corte en la onda → posición del corte
    cut_remove_requested = Signal(int)  # ✕ de un corte en la onda → posición del corte
    fx_audition_requested = Signal(dict)  # ▶ Oír: el efecto seleccionado (para escucharlo solo)
    fx_changed         = Signal(list)   # efectos manuales cambiados → [{id, type, start, end, amount}, …]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mode             = "source"   # "source" o "preview"
        self._duration         = 0.0
        self._rms: Optional[np.ndarray] = None

        # Datos pista original
        self._source_rms: Optional[np.ndarray] = None
        self._source_dur       = 0.0
        self._source_sections  = []
        self._plan_segs        = []

        # Datos previa generada
        self._preview_rms: Optional[np.ndarray] = None
        self._preview_dur      = 0.0
        self._preview_segs     = []

        # Elementos gráficos de pyqtgraph
        self._regions          = []   # LinearRegionItem fondo de secciones
        self._section_lines    = []   # InfiniteLine divisores sutiles de secciones
        self._plan_highlights  = []   # LinearRegionItem cajas de corte interactivas
        self._cut_badges       = []   # TextItem títulos flotantes de los cortes
        self._cut_actions      = []   # botoncitos ▶ ✕ de cada corte
        self._omitted_masks    = []   # LinearRegionItem máscaras oscuras para zonas fuera de previa
        self._omitted_labels   = []   # TextItem etiquetas 'FUERA DE PREVIA'
        self._boundaries       = []   # InfiniteLine transiciones en vista preview
        self._boundary_times: list[float] = []
        self._voice_drop_line   = None  # InfiniteLine marcador de inicio Voice Drop (arrastrable)
        self._voice_drop_region = None  # LinearRegionItem región sombreada [t, t+dur]
        self._voice_drop_dur    = 0.0   # duración del archivo de voice drop en segundos

        # Efectos manuales (carril de efectos): tiempos del tema original
        self._fx_enabled       = False
        self._fx_events: list[dict] = []
        self._fx_bands         = []
        self._fx_selected      = None
        self._fx_ghost         = None
        self._beat_times       = np.zeros(0)

        self._loader           = None
        self._preview_loader   = None
        self._dragging         = False

        # v7.2: cabezal fluido (se mueve en cada fotograma, no solo cuando avisa el reproductor) y onda que late
        self._playing          = False
        self._live_on          = False      # suscrito al reloj de fotogramas
        self._ph_t             = 0.0        # última posición que dio el reproductor…
        self._ph_ms            = None       # …y en qué milisegundo la dio
        self._vis_t            = 0.0        # posición que se ve
        self._live_ms          = None
        self._pulse_fn         = None       # fn(segundos) → 0..1: fuerza del bombo en la pista que suena
        self._zoom_target      = None       # (x0, x1) hacia donde va el zoom animado
        self._edge_labels      = []         # [(INICIO, FIN)] de cada corte
        self._badge_txt        = []         # textos (largo, corto) de cada etiqueta de corte
        self._laying           = False

        self._build_ui()

    # ── Construcción ──────────────────────────────────────────────────────────

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        if not HAS_PYQTGRAPH:
            lbl = QLabel("⚠ Instala pyqtgraph para ver la forma de onda\n    pip install pyqtgraph")
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("color: #636d83; font-size: 13px; background: #21252b; border-radius: 8px;")
            layout.addWidget(lbl)
            return

        pg.setConfigOptions(antialias=False, useOpenGL=False, background=BG_COLOR)

        # ── Barra superior de estado / badge de sección ───────────────────
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(6, 4, 6, 2)
        top_bar.setSpacing(8)

        self._badge_mode = QLabel("🎵 Pista Original")
        self._badge_mode.setStyleSheet("""
            color: #ff2542; font-size: 10px; font-weight: 800;
            background: #2a070c; border: 1px solid rgba(255, 32, 58, 102);
            border-radius: 9px; padding: 3px 10px; letter-spacing: 0.5px;
        """)
        top_bar.addWidget(self._badge_mode)

        self._lbl_sec_live = QLabel("Inicio")
        self._lbl_sec_live.setStyleSheet("""
            color: #abb2bf; font-size: 10px; font-weight: 700;
            background: transparent; border: none;
        """)
        top_bar.addWidget(self._lbl_sec_live)
        top_bar.addSpacing(6)

        self._hint_lbl = QLabel("Arrastra las líneas 🟩 verdes (inicio) y 🟥 rojas (fin) para ajustar los cortes")
        self._hint_lbl.setStyleSheet("color: #7d8799; font-size: 10px; font-weight: 600; background: transparent; border: none;")
        top_bar.addWidget(self._hint_lbl)
        top_bar.addStretch()

        btn_zoom_out = QPushButton("➖")
        btn_zoom_out.setFixedSize(22, 20)
        btn_zoom_out.setCursor(Qt.PointingHandCursor)
        btn_zoom_out.setToolTip("Alejar zoom")
        btn_zoom_out.setStyleSheet("""
            QPushButton {
                background: #181b22; color: #8c93a4; border: 1px solid #232733;
                border-radius: 4px; font-size: 10px; font-weight: 700;
            }
            QPushButton:hover { background: #2a2f3c; color: #eceef2; border-color: #ff1e38; }
        """)
        btn_zoom_out.clicked.connect(lambda _=False: self._zoom_out_step())
        top_bar.addWidget(btn_zoom_out)

        btn_zoom_in = QPushButton("➕")
        btn_zoom_in.setFixedSize(22, 20)
        btn_zoom_in.setCursor(Qt.PointingHandCursor)
        btn_zoom_in.setToolTip("Acercar zoom")
        btn_zoom_in.setStyleSheet("""
            QPushButton {
                background: #181b22; color: #8c93a4; border: 1px solid #232733;
                border-radius: 4px; font-size: 10px; font-weight: 700;
            }
            QPushButton:hover { background: #2a2f3c; color: #eceef2; border-color: #ff1e38; }
        """)
        btn_zoom_in.clicked.connect(lambda _=False: self._zoom_in_step())
        top_bar.addWidget(btn_zoom_in)

        self._btn_fit = QPushButton("🔍 100%")
        self._btn_fit.setFixedHeight(20)
        self._btn_fit.setCursor(Qt.PointingHandCursor)
        self._btn_fit.setToolTip("Restablecer vista a la pista completa (100%)")
        self._btn_fit.setStyleSheet("""
            QPushButton {
                background: #181b22;
                color: #8c93a4;
                border: 1px solid #232733;
                border-radius: 4px;
                font-size: 9.5px;
                font-weight: 700;
                padding: 0 6px;
            }
            QPushButton:hover {
                background: #2a2f3c;
                color: #eceef2;
                border-color: #ff1e38;
            }
        """)
        self._btn_fit.clicked.connect(lambda _=False: self.zoom_fit())
        top_bar.addWidget(self._btn_fit)

        layout.addLayout(top_bar)

        # ── Área gráfica de waveform ───────────────────────────────────────
        self._plot = FxPlotWidget()
        self._plot.setMinimumHeight(135)
        self._plot.showGrid(x=False, y=False)
        self._plot.hideAxis("left")
        self._plot.hideAxis("bottom")
        self._plot.setMouseEnabled(x=False, y=False)  # Forma de onda siempre fija y estable
        self._plot.setMenuEnabled(False)
        self._plot.setBackground(pg.mkBrush(color=BG_COLOR))
        self._plot.getPlotItem().setContentsMargins(0, 0, 0, 0)
        self._plot.getViewBox().setDefaultPadding(0)

        # Línea de reproducción (playhead) — capa de brillo pulsante
        self._playhead_glow_alpha = 80
        self._playhead_glow_dir   = 1
        self._playhead_glow = pg.InfiniteLine(
            pos=0, angle=90,
            pen=pg.mkPen(color=(255, 30, 56, 80), width=8, style=Qt.SolidLine),
            movable=False,
        )
        self._playhead_glow.setZValue(19)
        self._plot.addItem(self._playhead_glow)

        self._playhead_line = pg.InfiniteLine(
            pos=0, angle=90,
            pen=pg.mkPen(color=PLAYHEAD_COLOR, width=2, style=Qt.SolidLine),
            movable=False,
        )
        self._playhead_line.setZValue(20)
        self._plot.addItem(self._playhead_line)

        # v7.1: estela del cabezal (degradado carmesí detrás de la línea mientras suena)
        from PySide6.QtWidgets import QGraphicsRectItem
        self._playhead_trail = QGraphicsRectItem()
        self._playhead_trail.setPen(pg.mkPen(None))
        self._playhead_trail.setZValue(18)
        self._playhead_trail.setVisible(False)
        self._plot.addItem(self._playhead_trail)
        self._trail_last_t = None

        # v7.2: la onda late con el bombo junto al cabezal, y minuto exacto bajo el ratón
        self._beat_item = BeatItem()
        self._plot.addItem(self._beat_item, ignoreBounds=True)
        self._hover = HoverTime(self._plot, self._section_at)
        for it in self._hover.items():
            self._plot.addItem(it, ignoreBounds=True)
        self._plot.scene().sigMouseMoved.connect(self._on_hover)
        self._plot.mouse_left.connect(self._hover.hide)
        self._plot.zoom_at.connect(self._on_zoom_at)
        self._plot.pan_by.connect(self._on_pan_by)

        # Timer para el pulso del glow
        self._glow_timer = QTimer(self)
        self._glow_timer.setInterval(45)
        self._glow_timer.timeout.connect(self._tick_playhead_glow)
        self._glow_last_move = 0.0        # el pulso del cursor solo corre mientras se mueve (reproducción / búsqueda), no en reposo

        # Clic para seek instantáneo
        self._plot.scene().sigMouseClicked.connect(self._on_click)
        self._plot.setFocusPolicy(Qt.StrongFocus)
        self._plot.getViewBox().sigTransformChanged.connect(self._refresh_cut_action_geometry)
        self._plot.fx_over.connect(self._on_fx_over)
        self._plot.fx_left.connect(self._clear_fx_ghost)
        self._plot.fx_dropped.connect(self._on_fx_dropped)
        self._plot.fx_delete_key.connect(self._delete_selected_fx)
        layout.addWidget(self._plot)

        # ── Carril de efectos: paleta arrastrable + ajustes del efecto elegido ──
        self._fx_palette = FxPalette()
        self._fx_palette.add_at_cursor.connect(self._fx_add_at_cursor)
        self._fx_palette.clear_all.connect(self.clear_fx)
        self._fx_palette.setVisible(False)
        layout.addWidget(self._fx_palette)
        self._fx_inspector = FxInspector()
        self._fx_inspector.changed.connect(self._on_inspector_changed)
        self._fx_inspector.removed.connect(self._delete_selected_fx)
        self._fx_inspector.audition.connect(self._on_fx_audition)
        layout.addWidget(self._fx_inspector)

        # ── Leyenda de colores inline ──────────────────────────────────────
        self._legend_row = QHBoxLayout()
        self._legend_row.setContentsMargins(8, 2, 8, 2)
        self._legend_row.setSpacing(14)
        layout.addLayout(self._legend_row)

    # ── API pública ───────────────────────────────────────────────────────────

    def load_track(self, path: str):
        """Carga el audio original en background."""
        if not HAS_PYQTGRAPH:
            return
        self._fx_events = []
        self._fx_selected = None
        self._clear_all()
        self._mode = "source"
        self._update_badges()
        if self._loader and self._loader.isRunning():
            from src.ui import threads as _threads       # v6.7.3: sin congelar la ventana esperando al hilo anterior
            _threads.retire(self._loader)
        self._loader = WaveformLoader(path)
        self._loader.finished.connect(self._on_source_loaded)
        self._loader.start()

    def load_preview(self, path: str, plan_segments=None):
        """Carga la previa generada en background y la muestra automáticamente."""
        if not HAS_PYQTGRAPH:
            return
        self._preview_segs = list(plan_segments or [])
        if self._preview_loader and self._preview_loader.isRunning():
            from src.ui import threads as _threads       # v6.7.3: sin congelar la ventana esperando al hilo anterior
            _threads.retire(self._preview_loader)
        self._preview_loader = WaveformLoader(path)
        self._preview_loader.finished.connect(self._on_preview_loaded)
        self._preview_loader.start()

    def cleanup_threads(self):
        """Detiene de forma limpia e inmediata cualquier hilo de carga de onda activo."""
        if hasattr(self, "_glow_timer") and self._glow_timer.isActive():
            self._glow_timer.stop()
        for loader_attr in ["_loader", "_preview_loader"]:
            ldr = getattr(self, loader_attr, None)
            if ldr and ldr.isRunning():
                try:
                    ldr.finished.disconnect()
                except Exception:
                    pass
                # v6.7.3: nunca terminate() (en Windows deja cerrojos cogidos y la app se cuelga)
                from src.ui import threads as _threads
                _threads.retire(ldr)

    def set_sections(self, sections, plan_segments=None):
        """Asigna secciones del análisis original y los segmentos del plan."""
        self._source_sections = list(sections)
        self._plan_segs       = list(plan_segments or [])
        if self._mode == "source" and self._source_rms is not None:
            # RMS ya cargado: redibujar para mostrar las regiones
            self._draw_source_view()

    def _cut_n(self, i: int) -> int:
        """Número fijo del corte (el nombre «Corte N» no cambia al reordenarlos)."""
        try:
            n = int(getattr(self._plan_segs[i], "cut_id", 0))
        except Exception:
            n = 0
        return n if n > 0 else i + 1

    def update_plan_highlights(self, plan_segments):
        """Actualiza el resaltado visual de los cortes de la previa sin mover las líneas si no es necesario."""
        self._plan_segs = list(plan_segments or [])
        if self._mode == "source":
            if len(self._plan_highlights) == len(self._plan_segs) and self._duration > 0:
                for i, (hl, seg) in enumerate(zip(self._plan_highlights, self._plan_segs)):
                    s_start = max(0.0, float(seg.source_start))
                    s_end   = min(self._duration, float(seg.source_end))
                    hl.blockSignals(True)
                    hl.setRegion((s_start, s_end))
                    hl.blockSignals(False)
                    if i < len(self._badge_txt):
                        self._badge_txt[i] = self._cut_label_texts(i, s_end - s_start)
                self._layout_cut_labels()
                self._update_omitted_masks_positions()
            else:
                self._draw_plan_highlights()
            self._refresh_fx_dim()

    def refresh_language(self):
        """Vuelve a escribir en el idioma nuevo lo que va dibujado en la onda (cortes, INICIO/FIN) y la leyenda."""
        if self._mode == "source" and self._source_rms is not None:
            if self._plan_highlights:
                self._draw_plan_highlights()
                self._refresh_fx_dim()
            self._draw_legend()
        elif self._mode == "preview" and self._preview_rms is not None:
            self._draw_preview_view()
        self._update_badges()

    def set_mode(self, mode: str):
        """Alterna entre la vista de 'source' (original) y 'preview' (previa generada)."""
        self._mode = mode
        self._update_badges()
        if mode == "source":
            self._draw_source_view()
        else:
            if self._preview_rms is not None:
                self._draw_preview_view()
            else:
                i18n.set_text(self._lbl_sec_live, "⏳ Cargando onda de la previa…")


    def _tick_playhead_glow(self):
        if not HAS_PYQTGRAPH:
            return
        import time as _t
        if _t.monotonic() - self._glow_last_move > 1.2 or not self.isVisible():
            self._glow_timer.stop()          # sin movimiento del cursor no se repinta la onda a 22 fps para nada
            if getattr(self, "_playhead_trail", None) is not None:
                self._playhead_trail.setVisible(False)    # parado: sin estela
                self._trail_last_t = None
            return
        self._playhead_glow_alpha += self._playhead_glow_dir * 6
        if self._playhead_glow_alpha >= 160:
            self._playhead_glow_alpha = 160
            self._playhead_glow_dir = -1
        elif self._playhead_glow_alpha <= 30:
            self._playhead_glow_alpha = 30
            self._playhead_glow_dir = 1
        self._playhead_glow.setPen(
            pg.mkPen(color=(255, 30, 56, self._playhead_glow_alpha),
                     width=8, style=Qt.SolidLine)
        )

    def set_playhead(self, time_sec: float):
        """Mueve el cursor de reproducción y actualiza el indicador de sección."""
        if not HAS_PYQTGRAPH or self._duration <= 0:
            return
        t = max(0.0, min(float(time_sec), self._duration))
        import time as _t
        self._glow_last_move = _t.monotonic()
        if not self._glow_timer.isActive():
            self._glow_timer.start()
        self._ph_t = t
        self._ph_ms = None
        if not self._live_on or abs(t - self._vis_t) > 0.35:       # parado, o un salto: va directo
            self._place_playhead(t)
        self._update_current_section_badge(t)

    def _place_playhead(self, t: float):
        self._vis_t = t
        self._playhead_line.setValue(t)
        self._playhead_glow.setValue(t)
        self._update_trail(t)

    # ── cabezal fluido y latido (v7.2) ────────────────────────────────────────
    def set_pulse_source(self, fn):
        """`fn(segundos)` → 0..1: fuerza del bombo en ese instante de la pista que está sonando."""
        self._pulse_fn = fn

    def set_playing(self, on: bool):
        """El reproductor suena o se para: mientras suena, el cabezal avanza en cada fotograma y la onda late."""
        self._playing = bool(on)
        try:
            from src.ui import anim as _a
            want = self._playing and HAS_PYQTGRAPH and _a.enabled()
            clk = _a._fc.clock()
        except Exception:
            return
        if clk is None:
            return
        if want and not self._live_on:
            self._live_on = True
            self._live_ms = None
            self._ph_ms = None
            clk.subscribe(self._live_tick, self)
        elif not want and self._live_on:
            self._live_on = False
            clk.unsubscribe(self._live_tick)
            if HAS_PYQTGRAPH and self._duration > 0:
                self._place_playhead(min(self._ph_t, self._duration))
                self._beat_item.set_beat(self._ph_t, 0.0, 1.0)

    def _live_tick(self, ms: int):
        if self._duration <= 0 or not self.isVisible():
            self._live_ms = ms
            return
        dt = 0.0 if self._live_ms is None else min(0.1, (ms - self._live_ms) / 1000.0)
        self._live_ms = ms
        if self._ph_ms is None:                                     # posición recién llegada del reproductor
            self._ph_ms = ms
        target = self._ph_t + min(0.35, (ms - self._ph_ms) / 1000.0)
        err = target - (self._vis_t + dt)
        t = target if abs(err) > 0.35 else max(self._vis_t, self._vis_t + dt + err * min(1.0, dt * 7.0))
        t = min(t, self._duration)
        vb = self._plot.getViewBox()
        (x0, x1), _yr = vb.viewRange()
        per_px = (x1 - x0) / max(1.0, vb.width())
        if abs(t - float(self._playhead_line.value())) >= per_px * 0.2:      # menos de un quinto de píxel no se ve
            self._place_playhead(t)
        else:
            self._vis_t = t
        k = 0.0
        if self._pulse_fn is not None and x0 <= t <= x1:
            try:
                k = float(self._pulse_fn(t))
            except Exception:
                k = 0.0
        self._beat_item.set_beat(t, k, (x1 - x0) * 0.055)

    # ── minuto bajo el ratón (v7.2) ───────────────────────────────────────────
    def _section_at(self, t: float) -> tuple:
        """(nombre, color) de la parte del tema que suena en `t`, en la vista que se está viendo."""
        t_val = None
        if self._mode == "source":
            for sec in self._source_sections:
                if sec.start_time <= t <= sec.end_time:
                    t_val = sec.type.value.lower()
                    break
        elif self._preview_segs and self._duration > 0:
            raw = sum(s.duration for s in self._preview_segs)
            scale = (self._duration / raw) if raw > 0 else 1.0
            acc = 0.0
            for seg in self._preview_segs:
                acc += seg.duration * scale
                if t <= acc + 0.1:
                    t_val = seg.section.type.value.lower()
                    break
        if t_val is None:
            return "", "#8c93a4"
        rgba = SECTION_COLORS.get(t_val, (171, 178, 191))
        return tr(SECTION_LABELS.get(t_val, t_val.capitalize())), "#{:02x}{:02x}{:02x}".format(*rgba[:3])

    def _on_hover(self, pos):
        """Línea y burbuja con el minuto exacto donde está el ratón."""
        if self._duration <= 0 or self._dragging:
            self._hover.hide()
            return
        vb = self._plot.getViewBox()
        if not vb.sceneBoundingRect().contains(pos):
            self._hover.hide()
            return
        t = float(vb.mapSceneToView(pos).x())
        if 0.0 <= t <= self._duration:
            self._hover.show_at(t)
        else:
            self._hover.hide()

    def _update_trail(self, t: float):
        """Estela: solo cuando el cabezal avanza como al sonar (no en saltos ni hacia atrás)."""
        tr_item = getattr(self, "_playhead_trail", None)
        if tr_item is None:
            return
        last, self._trail_last_t = self._trail_last_t, t
        try:
            from src.ui import anim as _a
            on = _a.enabled()
        except Exception:
            on = False
        if not on or last is None or not (0.0 < t - last < 1.0):
            tr_item.setVisible(False)
            return
        vb = self._plot.getViewBox()
        (x0, x1), (y0, y1) = vb.viewRange()
        length = max(0.05, (x1 - x0) * 0.045)
        a = max(0.0, t - length)
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QBrush, QLinearGradient
        tr_item.setRect(QRectF(a, y0, t - a, y1 - y0))
        g = QLinearGradient(a, 0, t, 0)
        g.setColorAt(0.0, QColor(255, 30, 56, 0))
        g.setColorAt(0.75, QColor(255, 30, 56, 34))
        g.setColorAt(1.0, QColor(255, 84, 106, 90))
        tr_item.setBrush(QBrush(g))
        tr_item.setVisible(True)

    def get_boundary_times(self) -> list[float]:
        return list(self._boundary_times)

    def reset_zoom(self):
        """Restablece el zoom al 100% de la pista [0, duration] con tope estricto de alejamiento."""
        if not HAS_PYQTGRAPH or self._duration <= 0 or self._plot is None:
            return
        old = getattr(self, "_zoom_anim", None)
        if old is not None:
            try:
                old.stop()
            except RuntimeError:
                pass
        self._zoom_target = None
        self._shot_off()
        p_item = self._plot.getPlotItem()
        if p_item is not None:
            vb = p_item.getViewBox()
            if vb is not None:
                # Límites estrictos: No se puede alejar más allá de la pista ni salir de 0 o duration
                vb.setLimits(
                    xMin=0.0,
                    xMax=self._duration,
                    minXRange=min(3.0, self._duration),
                    maxXRange=self._duration,
                    yMin=-1.15,
                    yMax=1.15,
                    minYRange=2.3,
                    maxYRange=2.3,
                )
                vb.setXRange(0.0, self._duration, padding=0)
                vb.setYRange(-1.15, 1.15, padding=0)

    # — zoom suave (v7.2): botones, doble clic, Ctrl/⌘ + rueda y pellizco del trackpad —
    def _view_x(self) -> tuple:
        """Tramo que se ve (o hacia el que va el zoom que aún se está moviendo)."""
        if self._zoom_target is not None:
            return self._zoom_target
        vr = self._plot.getViewBox().viewRange()[0]
        return float(vr[0]), float(vr[1])

    def _zoom_to(self, x0: float, x1: float, ms: int = 260):
        """Lleva la vista a [x0, x1] deslizándose (al instante sin animaciones)."""
        if not HAS_PYQTGRAPH or self._duration <= 0 or self._plot is None:
            return
        w = max(min(3.0, self._duration), min(self._duration, x1 - x0))
        x0 = max(0.0, min(x0, self._duration - w))
        x1 = x0 + w
        vb = self._plot.getViewBox()
        a0, a1 = (float(v) for v in vb.viewRange()[0])
        self._zoom_target = (x0, x1)
        self._shot_on(min(a0, x0), max(a1, x1), min(a1 - a0, x1 - x0))

        def _set(k):
            vb.setXRange(a0 + (x0 - a0) * k, a1 + (x1 - a1) * k, padding=0)

        def _end():
            self._zoom_target = None
            self._shot_off()
        from src.ui import anim as _a
        _a.animate_value(self, 0.0, 1.0, ms, _set, finished=_end, key="_zoom_anim")

    def _shot_on(self, x0: float, x1: float, narrow: float):
        """Mientras dura el zoom se enseña una foto de la onda (`WaveShot`) en vez de volver a dibujarla cada fotograma."""
        from src.ui import anim as _a
        fill = getattr(self, "_wave_fill", None)
        if fill is None or not _a.enabled() or not self.isVisible():
            return
        try:
            vp = self._plot.viewport()
            dpr = max(1.0, vp.devicePixelRatioF())
            w = vp.width() * dpr * (x1 - x0) / max(1e-6, narrow)             # nítida incluso en lo más cerca del viaje
            self._shot_off()
            shot = WaveShot()
            shot.shoot(self._rms, self._duration, fill.brush(), x0, x1, int(vp.height() * dpr), int(min(4096, w)))
            self._plot.addItem(shot, ignoreBounds=True)
            fill.setVisible(False)
            self._wave_shot = shot
        except Exception:
            self._shot_off()

    def _shot_off(self):
        shot, self._wave_shot = getattr(self, "_wave_shot", None), None
        fill = getattr(self, "_wave_fill", None)
        for fn in ((lambda: self._plot.removeItem(shot)) if shot is not None else None,
                   (lambda: fill.setVisible(True)) if fill is not None else None):
            if fn is not None:
                try:
                    fn()
                except (RuntimeError, ValueError):
                    pass

    def _zoom_step(self, factor: float, around: float | None = None, ms: int = 260):
        """Multiplica el ancho visible por `factor`. `around` (segundos) se queda quieto en pantalla; por defecto, el
        cabezal si se ve y, si no, el centro."""
        if not HAS_PYQTGRAPH or self._duration <= 0 or self._plot is None:
            return
        x0, x1 = self._view_x()
        cur = max(1e-6, x1 - x0)
        new = max(min(5.0, self._duration), min(self._duration, cur * factor))
        if around is None:
            ph = float(self._playhead_line.value())
            around = ph if (ph > 0.05 and x0 <= ph <= x1) else (x0 + x1) / 2.0
        rel = (around - x0) / cur
        self._zoom_to(around - rel * new, around + (1.0 - rel) * new, ms)

    def _zoom_in_step(self):
        """Acerca un paso."""
        self._zoom_step(0.6)

    def _zoom_out_step(self):
        """Aleja un paso, hasta ver el tema entero."""
        self._zoom_step(1.0 / 0.6)

    def zoom_fit(self):
        """Vuelve a ver el tema entero (100 %)."""
        self._zoom_to(0.0, self._duration, 320)

    def _on_zoom_at(self, factor: float, t: float):
        """Ctrl/⌘ + rueda o pellizco: acerca o aleja justo donde está el ratón."""
        self._zoom_step(factor, around=t, ms=140)

    def _on_pan_by(self, frac: float):
        """Desplazamiento horizontal del trackpad (solo con zoom): mueve la vista esa fracción del ancho visible."""
        if self._duration <= 0:
            return
        x0, x1 = self._view_x()
        w = x1 - x0
        if w >= self._duration - 0.5:
            return
        nx = max(0.0, min(self._duration - w, x0 + frac * w))
        self._zoom_target = None
        self._plot.getViewBox().setXRange(nx, nx + w, padding=0)

    def is_zoomed(self) -> bool:
        x0, x1 = self._view_x()
        return self._duration > 0 and (x1 - x0) < self._duration - 0.5

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if HAS_PYQTGRAPH and self._duration > 0 and self._plot is not None:
            p_item = self._plot.getPlotItem()
            if p_item is not None:
                vb = p_item.getViewBox()
                if vb is not None:
                    # Si el usuario estaba viendo la vista global, mantener encuadrado exacto a los bordes
                    vr = vb.viewRange()[0]
                    if vr[0] <= 0.5 and vr[1] >= self._duration - 0.5:
                        vb.setXRange(0.0, self._duration, padding=0)
                    else:
                        # Asegurar que se respeten los límites de alejamiento
                        vb.setLimits(
                            xMin=0.0,
                            xMax=self._duration,
                            minXRange=min(3.0, self._duration),
                            maxXRange=self._duration,
                            yMin=-1.15,
                            yMax=1.15,
                            minYRange=2.3,
                            maxYRange=2.3,
                        )

    def reset(self):
        self._clear_all()

    # ── Renderizado por modo ──────────────────────────────────────────────────

    def _update_badges(self):
        if self._mode == "source":
            n_cuts = len(self._plan_segs)
            i18n.set_text(self._badge_mode, "🎵 Pista Original · {n} Cortes Activos", n=n_cuts)
            self._badge_mode.setStyleSheet("""
                color: #eceef2; font-size: 10px; font-weight: 700;
                background: #181b22; border: 1px solid #2a2f3c;
                border-left: 3px solid #ff1e38;
                border-radius: 9px; padding: 3px 10px; letter-spacing: 0.5px;
            """)
            if getattr(self, "_locked", False):          # AutoPrevias Demo: los cortes no se pueden mover
                i18n.set_text(self._hint_lbl, "Los cortes los elige AutoPrevias")
            else:
                i18n.set_text(self._hint_lbl, "Arrastra las líneas 🟩 verdes (inicio) o 🟥 rojas (fin) para ajustar qué va a la previa")
        else:
            i18n.set_text(self._badge_mode, "✨ Previa Generada · Escucha Final")
            self._badge_mode.setStyleSheet("""
                color: #ff3e55; font-size: 10px; font-weight: 700;
                background: #25070a; border: 1px solid rgba(255, 30, 56, 136);
                border-left: 3px solid #ff1e38;
                border-radius: 9px; padding: 3px 10px; letter-spacing: 0.5px;
            """)
            i18n.set_text(self._hint_lbl, "Previa lista · Haz clic en la onda para saltar a cualquier punto")

    def _draw_source_view(self):
        """Dibuja la onda completa original con cortes interactivos y zonas fuera de previa."""
        self._clear_all()
        if self._source_rms is None:
            return
        self._rms      = self._source_rms
        self._duration = self._source_dur

        self._draw_waveform(color=WAVEFORM_COLOR)
        self._draw_regions()
        self._draw_plan_highlights()
        self._draw_fx_bands()
        self._draw_legend()
        self._playhead_line.setValue(0.0)
        self._playhead_glow.setValue(0.0)
        self._update_fx_visibility()

    def _draw_preview_view(self):
        """Dibuja la onda de la previa generada con sus secciones consecutivas."""
        self._clear_all()
        if self._preview_rms is None:
            return
        self._rms      = self._preview_rms
        self._duration = self._preview_dur

        self._draw_waveform(color=PREVIEW_WAVE_COLOR)
        self._draw_preview_regions()
        self._draw_legend_preview()
        self._playhead_line.setValue(0.0)
        self._playhead_glow.setValue(0.0)
        self._update_fx_visibility()

    def _draw_waveform(self, color: tuple):
        if self._rms is None or not HAS_PYQTGRAPH or self._duration <= 0:
            return
        n  = len(self._rms)
        x  = np.linspace(0, self._duration, n)
        y_pos = self._rms
        y_neg = -self._rms

        pen_w = pg.mkPen(color=(*color, 240), width=1.5)
        brush = self._wave_gradient_brush(color)            # v7: degradado carmesí (brillante en los picos, tenue al centro)

        fill = pg.FillBetweenItem(
            pg.PlotDataItem(x, y_pos, pen=pen_w),
            pg.PlotDataItem(x, y_neg, pen=pen_w),
            brush=brush,
        )
        self._plot.addItem(fill)
        self._wave_fill = fill
        self._beat_item.set_wave(self._rms, self._duration,
                                 (255, 84, 106) if self._mode == "source" else (255, 140, 90))
        self.reset_zoom()

    @staticmethod
    def _wave_gradient_brush(color: tuple):
        """Pincel con degradado vertical, relativo a la propia onda (vale para cualquier zoom y altura)."""
        from PySide6.QtGui import QBrush, QColor, QGradient, QLinearGradient
        g = QLinearGradient(0.0, 0.0, 0.0, 1.0)
        g.setCoordinateMode(QGradient.ObjectMode)
        r, gg, b = color
        hot = (min(255, r + 20), min(255, gg + 60), min(255, b + 55))
        g.setColorAt(0.00, QColor(*hot, 205))
        g.setColorAt(0.28, QColor(r, gg, b, 120))
        g.setColorAt(0.50, QColor(r, gg, b, 34))
        g.setColorAt(0.72, QColor(r, gg, b, 120))
        g.setColorAt(1.00, QColor(*hot, 205))
        return QBrush(g)

    def _draw_regions(self):
        """Dibuja las regiones coloreadas de fondo y divisores tenues no arrastrables."""
        for r in self._regions:
            try: self._plot.removeItem(r)
            except Exception: pass
        for l in self._section_lines:
            try: self._plot.removeItem(l)
            except Exception: pass
        self._regions = []
        self._section_lines = []

        if not self._source_sections:
            return

        for sec in self._source_sections:
            type_name = sec.type.value.lower()
            rgba  = SECTION_COLORS.get(type_name, SECTION_COLORS["unknown"])
            brush = pg.mkBrush(color=rgba)
            pen   = pg.mkPen(color=(*rgba[:3], 0), width=0)

            region = pg.LinearRegionItem(
                values=(sec.start_time, sec.end_time),
                brush=brush, pen=pen, movable=False,
            )
            region.setZValue(1)
            for ln in region.lines:                         # bordes transparentes: no hace falta ni calcularlos
                ln.setVisible(False)
            self._plot.addItem(region)
            self._regions.append(region)

        # Divisores de sección sutiles y estáticos (no arrastrables para no confundir con cortes)
        for i in range(len(self._source_sections) - 1):
            sec = self._source_sections[i]
            t = sec.end_time
            line = pg.InfiniteLine(
                pos=t, angle=90,
                pen=pg.mkPen(color=(255, 255, 255, 20), width=1, style=Qt.DashLine),
                movable=False,
            )
            line.setZValue(2)
            self._plot.addItem(line)
            self._section_lines.append(line)

    def _draw_preview_regions(self):
        """Dibuja las regiones consecutivas de la previa ya ensamblada."""
        self._clear_regions_and_boundaries()
        if not self._preview_segs or self._duration <= 0:
            return

        # Calcular tiempo relativo acumulado de cada segmento
        t_accum = 0.0
        # Escalar duración acumulada para ajustarla a la duración real post time-stretch
        raw_total = sum(s.duration for s in self._preview_segs)
        scale = (self._duration / raw_total) if raw_total > 0 else 1.0

        prev_src_end = None
        for i, seg in enumerate(self._preview_segs):
            dur_seg = seg.duration * scale
            t_start = t_accum
            t_end   = min(self._duration, t_accum + dur_seg)
            t_accum = t_end

            # Indicador visual en la onda si hay un corte DJ con transición entre partes lejanas
            if prev_src_end is not None and abs(seg.source_start - prev_src_end) > 0.08 and t_start > 0.5:
                cut_pen = pg.mkPen(color=(255, 255, 255, 160), width=1.5, style=Qt.DashLine)
                cut_line = pg.InfiniteLine(pos=t_start, angle=90, pen=cut_pen, movable=False)
                cut_line.setZValue(8)
                lbl = pg.InfLineLabel(                      # tumbado y dentro de la onda (de pie se salía por arriba)
                    cut_line, text=tr("  ✂ CORTE 1s").strip(), position=0.93, anchor=(0.0, 0.5),
                )
                lbl.setColor((255, 255, 255, 200))
                self._plot.addItem(cut_line)
                self._boundaries.append(cut_line)

            prev_src_end = seg.source_end

            type_name = seg.section.type.value.lower()
            rgba  = SECTION_COLORS.get(type_name, SECTION_COLORS["unknown"])
            brush = pg.mkBrush(color=(*rgba[:3], 65))
            pen   = pg.mkPen(color=(*rgba[:3], 180), width=1)

            region = pg.LinearRegionItem(
                values=(t_start, t_end),
                brush=brush, pen=pen, movable=False,
            )
            region.setZValue(1)
            for ln in region.lines:                         # bordes transparentes: no hace falta ni calcularlos
                ln.setVisible(False)
            self._plot.addItem(region)
            self._regions.append(region)

    def _draw_plan_highlights(self):
        """Dibuja los cortes interactivos resaltados y las zonas oscurecidas fuera de previa."""
        if not HAS_PYQTGRAPH:
            return

        # Limpiar cortes, badges y máscaras anteriores
        for item_list in [self._plan_highlights, self._cut_badges, self._cut_actions, self._omitted_masks, self._omitted_labels]:
            for item in item_list:
                try: self._plot.removeItem(item)
                except Exception: pass
            item_list.clear()
        for it in [t for pair in self._edge_labels for t in pair]:
            try: self._plot.removeItem(it)
            except Exception: pass
        self._edge_labels = []
        self._badge_txt = []

        if not self._plan_segs or self._duration <= 0:
            return

        # 1. ZONAS DE CORTE ACTIVAS (INCLUIDAS EN LA PREVIA)
        for i, seg in enumerate(self._plan_segs):
            s_start = max(0.0, float(seg.source_start))
            s_end   = min(self._duration, float(seg.source_end))
            dur     = s_end - s_start

            type_name = seg.section.type.value.lower()
            rgba = SECTION_COLORS.get(type_name, (255, 30, 56))

            # Región interactiva del corte (cuerpo luminoso)
            pen_border = pg.mkPen(color=CUT_BORDER_COLOR, width=1.5, style=Qt.SolidLine)
            hl = pg.LinearRegionItem(
                values=(s_start, s_end),
                brush=pg.mkBrush(color=(*rgba[:3], 45)),
                pen=pen_border,
                movable=not getattr(self, "_locked", False),     # AutoPrevias Demo: los cortes los elige el programa
                hoverBrush=pg.mkBrush(color=(*rgba[:3], 70)),
            )
            hl.setZValue(6)
            hl.setCursor(Qt.OpenHandCursor)
            hl.setToolTip(tr("✂ Corte {n} ({dur}s) — Arrastra el bloque para desplazarlo", n=self._cut_n(i), dur=f"{dur:.1f}"))

            # Línea de INICIO (Verde esmeralda neón arrastrable)
            line_s = hl.lines[0]
            line_s.setPen(pg.mkPen(color=START_LINE_COLOR, width=2.5))
            line_s.setHoverPen(pg.mkPen(color=(255, 255, 255, 255), width=3.5))
            line_s.setCursor(Qt.SizeHorCursor)
            line_s.setToolTip(tr("Inicio Corte {n} ({t}s) — Arrastra horizontalmente", n=self._cut_n(i), t=f"{s_start:.1f}"))

            # Línea de FIN (Rojo carmesí neón arrastrable)
            line_e = hl.lines[1]
            line_e.setPen(pg.mkPen(color=END_LINE_COLOR, width=2.5))
            line_e.setHoverPen(pg.mkPen(color=(255, 255, 255, 255), width=3.5))
            line_e.setCursor(Qt.SizeHorCursor)
            line_e.setToolTip(tr("Fin Corte {n} ({t}s) — Arrastra horizontalmente", n=self._cut_n(i), t=f"{s_end:.1f}"))

            # Etiqueta del corte: el texto y el sitio los decide `_layout_cut_labels` (para que no se pisen)
            badge = pg.TextItem(html="", anchor=(0.5, 0))
            badge.setZValue(7)
            self._badge_txt.append(self._cut_label_texts(i, dur))
            # INICIO a la izquierda de la línea verde y FIN a la derecha de la roja (los coloca `_layout_cut_labels`)
            pair = []
            for txt, col, anc in ((tr("INICIO"), START_LINE_COLOR, (1.0, 0.0)), (tr("FIN"), END_LINE_COLOR, (0.0, 0.0))):
                t_it = pg.TextItem(html=f"<span style='color:rgb({col[0]},{col[1]},{col[2]}); font-weight:800;"
                                        f" font-size:7.5pt; letter-spacing:0.4px;'>{txt}</span>", anchor=anc)
                t_it.setZValue(7)
                t_it.setVisible(False)
                self._plot.addItem(t_it, ignoreBounds=True)
                pair.append(t_it)
            self._edge_labels.append(tuple(pair))

            # Conectar señales interactivas de arrastre
            hl.sigRegionChanged.connect(lambda it=hl, idx=i: self._on_cut_region_changing(it, idx))
            hl.sigRegionChangeFinished.connect(self._on_cut_region_changed)

            self._plot.addItem(hl)
            self._plot.addItem(badge, ignoreBounds=True)
            self._plan_highlights.append(hl)
            self._cut_badges.append(badge)
            act = CutActionItem(self, i)
            act.setPos((s_start + s_end) / 2.0, CUT_ACT_Y)
            self._plot.addItem(act, ignoreBounds=True)
            self._cut_actions.append(act)
            if getattr(self, "_locked", False):
                for ln in hl.lines:
                    ln.setMovable(False)
                    ln.setCursor(Qt.ArrowCursor)
                act.setVisible(False)

        # 2. ZONAS FUERA DE PREVIA (OMITIDAS / NO INCLUIDAS)
        self._draw_omitted_masks()
        self._layout_cut_labels()

    # — etiquetas de los cortes sin pisarse (v7.2) —
    def _cut_label_texts(self, i: int, dur: float) -> tuple:
        n = self._cut_n(i)
        return (tr("{o}º · ✂ Corte {n} · {dur}", o=i + 1, n=n, dur=fmt_len(dur)), tr("{o}º · {dur}", o=i + 1, dur=fmt_len(dur)), tr("{o}º", o=i + 1))

    @staticmethod
    def _badge_html(txt: str) -> str:
        return (f"<div style='color:#ffffff; font-weight:700; font-size:8.5pt; background:rgba(18, 20, 26, 0.94);"
                f" border:1px solid #ff2542; padding:1px 8px; letter-spacing:0.2px;'>&nbsp;{txt}&nbsp;</div>")

    def _badge_width(self, txt: str) -> float:
        """Ancho en píxeles de una etiqueta con ese texto (se mide una vez)."""
        cache = self.__dict__.setdefault("_badge_w", {})
        if txt not in cache:
            if len(cache) > 400:
                cache.clear()
            probe = self.__dict__.get("_badge_probe")
            if probe is None:
                probe = self._badge_probe = pg.TextItem(html="", anchor=(0.5, 0))
            probe.setHtml(self._badge_html(txt))
            cache[txt] = float(probe.textItem.boundingRect().width())
        return cache[txt]

    def _layout_cut_labels(self):
        """Coloca las etiquetas (y los botones ▶ ✕) de todos los cortes sin que se pisen, a cualquier zoom y tamaño.
        Cada etiqueta se queda sobre su corte; si no cabe baja a otra altura o usa un texto más corto."""
        n = len(self._cut_badges)
        if not n or self._duration <= 0 or self._laying or len(self._badge_txt) != n or len(self._plan_highlights) != n:
            return
        vb = self._plot.getViewBox()
        W, H = float(vb.width()), float(vb.height())
        if W < 40 or H < 40:
            return
        self._laying = True
        try:
            (x0, x1), (y0, y1) = vb.viewRange()
            kx, ky = (x1 - x0) / W, (y1 - y0) / H
            locked = bool(getattr(self, "_locked", False))
            spans, items, idx = [], [], []
            for i, hl in enumerate(self._plan_highlights):
                a, b = sorted(hl.getRegion())
                pa, pb = (a - x0) / kx, (b - x0) / kx
                spans.append((pa, pb))
                va, ve = max(0.0, pa), min(W, pb)
                if ve - va < 1.0 and (pb < 0 or pa > W):              # fuera de lo que se ve
                    self._cut_badges[i].setVisible(False)
                    self._cut_actions[i].setVisible(False)
                    continue
                idx.append(i)
                items.append(((va + ve) / 2.0, [max(self._badge_width(t), 0 if locked else CutActionItem.W * 2 + 8)
                                                for t in self._badge_txt[i]]))
            bh = 20.0                                                 # alto de la etiqueta; debajo, los botones ▶ ✕
            row_h = bh + (6.0 if locked else CutActionItem.H + 8.0)
            top = 19.0                                                # sitio para INICIO / FIN
            rows = max(1, min(3, int((H * 0.86 - top) // row_h)))
            for i, pos in zip(idx, place_labels(items, W, rows)):
                badge, act = self._cut_badges[i], self._cut_actions[i]
                if pos is None:
                    badge.setVisible(False)
                    act.setVisible(False)
                    continue
                px, row, var = pos
                txt = self._badge_txt[i][var]
                if getattr(badge, "_txt", None) != txt:
                    badge._txt = txt
                    badge.setHtml(self._badge_html(txt))
                x, y = x0 + px * kx, y1 - (top + row * row_h) * ky
                badge.setPos(x, y)
                badge.setVisible(True)
                act.setPos(x, y - (bh + 2.0) * ky)
                act.setVisible(not locked)
            # INICIO / FIN: solo donde hay sitio de verdad (si no, el color de la línea ya lo dice)
            order = sorted(range(n), key=lambda k: spans[k][0])
            for o, i in enumerate(order):
                if i >= len(self._edge_labels):
                    continue
                lbl_s, lbl_e = self._edge_labels[i]
                prev_end = max((spans[k][1] for k in order[:o]), default=0.0) if o else 0.0
                next_start = min((spans[k][0] for k in order[o + 1:]), default=W)
                ws, we = lbl_s.boundingRect().width() + 4.0, lbl_e.boundingRect().width() + 4.0
                y_top = y1 - 2.0 * ky
                lbl_s.setPos(x0 + (spans[i][0] - 2.0) * kx, y_top)
                lbl_e.setPos(x0 + (spans[i][1] + 2.0) * kx, y_top)
                # el hueco entre dos cortes lo comparten el FIN de uno y el INICIO del siguiente
                lbl_s.setVisible(spans[i][0] <= W + 1 and spans[i][0] - prev_end >= ws + (we if o else 0.0))
                lbl_e.setVisible(spans[i][1] >= -1 and next_start - spans[i][1] >= we + (ws if o + 1 < n else 0.0))
        except RuntimeError:
            pass
        finally:
            self._laying = False

    def _draw_omitted_masks(self):
        """Crea las máscaras oscuras para las zonas fuera de la previa (sin textos molestos)."""
        for item in self._omitted_masks:
            try: self._plot.removeItem(item)
            except Exception: pass
        for item in self._omitted_labels:
            try: self._plot.removeItem(item)
            except Exception: pass
        self._omitted_masks.clear()
        self._omitted_labels.clear()

        if not self._plan_highlights or self._duration <= 0:
            return

        intervals = []
        for hl in self._plan_highlights:
            r0, r1 = hl.getRegion()
            intervals.append((max(0.0, min(r0, r1)), min(self._duration, max(r0, r1))))
        intervals.sort(key=lambda x: x[0])

        omitted = []
        cur = 0.0
        for s, e in intervals:
            if s > cur + 0.3:
                omitted.append((cur, s))
            cur = max(cur, e)
        if cur < self._duration - 0.3:
            omitted.append((cur, self._duration))

        mask_brush = pg.mkBrush(color=MASK_BG_COLOR)
        mask_pen   = pg.mkPen(color=(0, 0, 0, 0), width=0)

        for t0, t1 in omitted:
            mask = pg.LinearRegionItem(values=(t0, t1), brush=mask_brush, pen=mask_pen, movable=False)
            mask.setZValue(3)
            for ln in mask.lines:
                ln.setVisible(False)
            self._plot.addItem(mask)
            self._omitted_masks.append(mask)

    def _update_omitted_masks_positions(self):
        """Actualiza en caliente las posiciones de las máscaras oscuras durante el arrastre."""
        if not self._plan_highlights or self._duration <= 0:
            return

        intervals = []
        for hl in self._plan_highlights:
            r0, r1 = hl.getRegion()
            intervals.append((max(0.0, min(r0, r1)), min(self._duration, max(r0, r1))))
        intervals.sort(key=lambda x: x[0])

        omitted = []
        cur = 0.0
        for s, e in intervals:
            if s > cur + 0.3:
                omitted.append((cur, s))
            cur = max(cur, e)
        if cur < self._duration - 0.3:
            omitted.append((cur, self._duration))

        # Si el número de intervalos coincide con las máscaras existentes, actualizar regiones en vivo
        if len(omitted) == len(self._omitted_masks):
            for mask, (t0, t1) in zip(self._omitted_masks, omitted):
                mask.setRegion((t0, t1))
        else:
            self._draw_omitted_masks()

    def _on_cut_region_changing(self, item: pg.LinearRegionItem, idx: int):
        self._dragging = True
        r0, r1 = item.getRegion()
        start = max(0.0, min(r0, r1))
        end   = min(self._duration, max(r0, r1))
        dur   = end - start

        # Etiqueta, duración y sitio de todas las etiquetas mientras se arrastra
        self._hover.hide()
        if idx < len(self._badge_txt):
            self._badge_txt[idx] = self._cut_label_texts(idx, dur)
            self._layout_cut_labels()

        # Actualizar texto explicativo en la barra superior
        i18n.set_text(self._hint_lbl, "✂️ Corte {n}: {a} – {b} ({d}) · la previa quedaría en {t}",
                      n=self._cut_n(idx), a=fmt_clock(start), b=fmt_clock(end), d=fmt_len(dur), t=fmt_len(self._live_total()))

        # Actualizar máscaras de zonas omitidas en vivo
        self._update_omitted_masks_positions()

    def _live_total(self) -> float:
        """Lo que duraría la previa con los cortes tal y como están ahora en la onda (también a medio arrastrar)."""
        spans = [tuple(sorted(hl.getRegion())) for hl in self._plan_highlights]
        fn = getattr(self, "seconds_fn", None)             # la cuenta exacta la da el panel (tempo, vinilo…)
        return float(fn(spans)) if fn else sum(b - a for a, b in spans)

    def _on_cut_region_changed(self):
        if not self._plan_highlights or self._duration <= 0:
            QTimer.singleShot(80, lambda: setattr(self, "_dragging", False))
            return
        cuts = []
        for hl in self._plan_highlights:
            r0, r1 = hl.getRegion()
            start = max(0.0, min(r0, r1))
            end   = min(self._duration, max(r0, r1))
            # Ajustar límites si es necesario
            if abs(start - r0) > 0.05 or abs(end - r1) > 0.05:
                hl.blockSignals(True)
                hl.setRegion((start, end))
                hl.blockSignals(False)
            cuts.append((start, end))

        i18n.set_text(self._hint_lbl, "Arrastra las líneas 🟩 verdes (inicio) y 🟥 rojas (fin) para ajustar los cortes")
        self.cuts_changed.emit(cuts)
        QTimer.singleShot(80, lambda: setattr(self, "_dragging", False))

    # ── Carril de efectos (manual: el usuario elige qué efecto y dónde) ──────────

    def set_fx_enabled(self, on: bool):
        self._fx_enabled = bool(on)
        self._update_fx_visibility()

    def set_beat_times(self, beat_times):
        try:
            self._beat_times = np.asarray(sorted(float(x) for x in beat_times), dtype=float)
        except Exception:
            self._beat_times = np.zeros(0)

    def fx_events(self) -> list[dict]:
        return [dict(e) for e in self._fx_events]

    def set_fx_events(self, events, emit: bool = False):
        self._fx_events = normalize_events(events, self._duration or self._source_dur or None)
        self._fx_selected = None
        self._draw_fx_bands()
        self._update_fx_visibility()
        if emit:
            self.fx_changed.emit(self.fx_events())

    def clear_fx(self):
        if self._fx_events:
            self.set_fx_events([], emit=True)

    def _update_fx_visibility(self):
        if not HAS_PYQTGRAPH or not hasattr(self, "_fx_palette"):
            return
        show = self._fx_enabled and self._mode == "source"
        self._fx_palette.setVisible(show)
        self._fx_palette.btn_clear.setVisible(show and bool(self._fx_events))
        self._fx_inspector.setVisible(show)                  # siempre ahí con la paleta: así la onda no cambia de alto al pinchar un efecto
        sel = self._fx_event(self._fx_selected)
        if show:
            if sel is not None:
                self._fx_inspector.show_event(sel, self._duration)
            else:
                self._fx_inspector.set_idle()
        self._plot.setAcceptDrops(show)

    def _on_fx_audition(self):
        ev = self._fx_event(self._fx_selected)
        if ev is not None:
            self.fx_audition_requested.emit(dict(ev))

    def set_fx_playing(self, on: bool):
        self._fx_inspector.set_playing(bool(on))

    def _fx_event(self, fid):
        for e in self._fx_events:
            if e["id"] == fid:
                return e
        return None

    def _draw_fx_bands(self):
        """(Re)dibuja los bloques de efecto en la parte baja de la onda."""
        if not HAS_PYQTGRAPH or not hasattr(self, "_plot"):
            return
        for b in self._fx_bands:
            try:
                self._plot.removeItem(b)
            except Exception:
                pass
        self._fx_bands = []
        if self._mode != "source" or self._duration <= 0 or not self._fx_enabled:
            return
        lanes = assign_lanes(self._fx_events)
        new_id = getattr(self, "_fx_new_id", None)
        for ev in self._fx_events:
            it = FxBandItem(self, ev, lane=lanes.get(ev["id"], 0))
            it.selected = ev["id"] == self._fx_selected
            self._plot.addItem(it, ignoreBounds=True)
            self._fx_bands.append(it)
            if new_id is not None and ev["id"] == new_id:
                self._fx_new_id = None
                it.pop_in()
        self._refresh_fx_dim()

    def _refresh_fx_dim(self):
        """Un efecto fuera de todos los cortes no sonará: se ve apagado."""
        for it in self._fx_bands:
            s, e = it.ev["start"], it.ev["end"]
            it.dim = bool(self._plan_segs) and not any(
                min(e, float(g.source_end)) - max(s, float(g.source_start)) > 0.05 for g in self._plan_segs)
            it.setToolTip(tr("{name} · {a}s – {b}s · arrástralo para moverlo, estira los bordes para cambiar la duración", name=fx_label(it.ev["type"]),
                             a=f"{s:.1f}", b=f"{e:.1f}") + (tr(" · fuera de los cortes: no sonará") if it.dim else ""))
            it.update()

    def _snap(self, t: float) -> float:
        bt = self._beat_times
        if len(bt) == 0:
            return t
        i = int(np.searchsorted(bt, t))
        cands = [bt[j] for j in (i - 1, i) if 0 <= j < len(bt)]
        best = min(cands, key=lambda x: abs(x - t))
        return float(best) if abs(best - t) <= SNAP_SEC else t

    def _fx_move(self, fid, mode, s0, e0, dx):
        """Nuevo (inicio, fin) al arrastrar el bloque (mode 'm') o uno de sus bordes ('l'/'r')."""
        dur = self._duration
        if mode == "m":
            ln = e0 - s0
            s = s0 + dx
            s2 = self._snap(s)
            if s2 == s:                                   # si el inicio no encaja, prueba con el final
                e2 = self._snap(s + ln)
                s2 = e2 - ln if e2 != s + ln else s
            s = max(0.0, min(s2, dur - ln))
            return s, s + ln
        if mode == "l":
            s = self._snap(s0 + dx)
            s = max(0.0, min(s, e0 - MIN_DURATION))
            s = max(s, e0 - 60.0)
            return s, e0
        e = self._snap(e0 + dx)
        e = min(dur, max(e, s0 + MIN_DURATION))
        e = min(e, s0 + 60.0)
        return s0, e

    def _fx_live(self, fid, s, e):
        ev = self._fx_event(fid)
        if ev is not None:
            ev["start"], ev["end"] = round(s, 3), round(e, 3)
            self._fx_inspector.update_range(s, e)
            i18n.set_text(self._hint_lbl, "🎛 Efecto: {a}s – {b}s (duración: {d}s)", a=f"{s:.1f}", b=f"{e:.1f}", d=f"{e - s:.1f}")

    def _fx_commit(self, fid, s, e):
        self._fx_live(fid, s, e)
        QTimer.singleShot(0, self._draw_fx_bands)            # fuera del evento de arrastre del propio bloque
        self.fx_changed.emit(self.fx_events())
        i18n.set_text(self._hint_lbl, "Arrastra las líneas 🟩 verdes (inicio) y 🟥 rojas (fin) para ajustar los cortes")
        QTimer.singleShot(80, lambda: setattr(self, "_dragging", False))

    def _select_fx(self, fid):
        self._fx_selected = fid
        for it in self._fx_bands:
            it.selected = it.ev["id"] == fid
            it.update()
        self._update_fx_visibility()
        try:
            self._plot.setFocus()
        except Exception:
            pass

    def _remove_fx(self, fid):
        self._fx_events = [e for e in self._fx_events if e["id"] != fid]
        if self._fx_selected == fid:
            self._fx_selected = None
        self._draw_fx_bands()
        self._update_fx_visibility()
        self.fx_changed.emit(self.fx_events())

    def _delete_selected_fx(self):
        if self._fx_selected is not None:
            self._remove_fx(self._fx_selected)

    def set_locked(self, locked: bool = True):
        """AutoPrevias Demo: los cortes quedan fijos (no se pueden mover, estirar, ni añadir efectos) y se ocultan los botones ▶ ✕."""
        self._locked = bool(locked)
        if self._locked and getattr(self, "_hint_lbl", None) is not None:
            i18n.set_text(self._hint_lbl, "Los cortes los elige AutoPrevias")
        for hl in getattr(self, "_plan_highlights", []):
            try:
                hl.setMovable(not self._locked)
                for ln in hl.lines:
                    ln.setMovable(not self._locked)
                    ln.setCursor(Qt.ArrowCursor if self._locked else Qt.SizeHorCursor)
            except RuntimeError:
                pass
        for a in getattr(self, "_cut_actions", []):
            try:
                a.setVisible(not self._locked)
            except RuntimeError:
                pass
        self._layout_cut_labels()

    def _add_fx(self, kind: str, t: float):
        """Pone un efecto nuevo con su duración habitual a partir de `t` (se ajusta al pulso más cercano)."""
        if getattr(self, "_locked", False):
            return None
        if self._duration <= 0 or len(self._fx_events) >= MAX_EVENTS:
            return None
        d = min(DEFAULT_DURATION.get(kind, 6.0), self._duration)
        s = max(0.0, min(self._snap(float(t)), self._duration - d))
        fid = max([e["id"] for e in self._fx_events] + [0]) + 1
        self._fx_events.append({"id": fid, "type": kind, "start": round(s, 3), "end": round(s + d, 3),
                                "amount": DEFAULT_AMOUNT})
        self._fx_events.sort(key=lambda e: (e["start"], e["id"]))
        self._fx_selected = fid
        self._fx_new_id = fid                       # el bloque nuevo aparece con un destello
        self._draw_fx_bands()
        self._update_fx_visibility()
        self.fx_changed.emit(self.fx_events())
        self._fx_drop_ripple(kind, s + d / 2.0)
        return fid

    def _fx_drop_ripple(self, kind: str, t: float):
        """v7.1: onda expansiva con chispas del color del efecto donde cae."""
        try:
            from src.ui import motion
            from src.ui.fx_lane import FX_COLORS
            pt = self.time_to_viewport(t)
            if pt is None:
                return
            motion.ripple(self._plot.viewport(), pt, tuple(FX_COLORS.get(kind, (255, 30, 56))), radius=64)
        except Exception:
            pass

    # ── coordenadas y animaciones de la onda (v7.1) ─────────────────────────────────────────────────
    def time_to_viewport(self, t: float, y_frac: float = 0.5):
        """Punto (en píxeles del lienzo de la onda) del instante `t`, a la altura `y_frac` (0 arriba, 1 abajo)."""
        if not HAS_PYQTGRAPH or not hasattr(self, "_plot"):
            return None
        from PySide6.QtCore import QPoint, QPointF
        vb = self._plot.getViewBox()
        sp = vb.mapViewToScene(QPointF(float(t), 0.0))
        x = self._plot.mapFromScene(sp).x()
        vr = self._plot.mapFromScene(vb.sceneBoundingRect()).boundingRect()
        return QPoint(int(x), int(vr.top() + vr.height() * y_frac))

    def cut_rects(self) -> list:
        """Rectángulos (en píxeles del lienzo) de los cortes que se ven ahora."""
        if not HAS_PYQTGRAPH or not hasattr(self, "_plot") or self._mode != "source" or self._duration <= 0:
            return []
        from PySide6.QtCore import QRect
        vb = self._plot.getViewBox()
        vr = self._plot.mapFromScene(vb.sceneBoundingRect()).boundingRect()
        out = []
        for seg in self._plan_segs:
            a = self.time_to_viewport(max(0.0, float(seg.source_start)))
            b = self.time_to_viewport(min(self._duration, float(seg.source_end)))
            if a is None or b is None:
                continue
            r = QRect(min(a.x(), b.x()), vr.top(), abs(b.x() - a.x()), vr.height()).intersected(self._plot.viewport().rect())
            if r.width() >= 3:
                out.append(r)
        return out

    def play_cuts_sweep(self, delay: float = 0.0):
        """Los cortes «se dibujan»: borde trazado + barrido de luz, uno tras otro."""
        try:
            from src.ui import motion
            return motion.cuts_sweep(self._plot.viewport(), self.cut_rects(), delay)
        except Exception:
            return None

    def grab_canvas(self):
        """Foto del lienzo de la onda tal y como se ve (para las transiciones)."""
        try:
            if HAS_PYQTGRAPH and hasattr(self, "_plot") and self._plot.isVisible():
                return self._plot.viewport().grab()
        except Exception:
            pass
        return None

    def play_stretch(self, old_pix, ratio: float):
        """Al cambiar la duración: la onda vieja se estira/encoge y se funde en la nueva; después los cortes se dibujan."""
        try:
            from src.ui import motion
            vp = self._plot.viewport()
            motion.cuts_sweep(vp, self.cut_rects(), delay=0.30)
            motion.stretch_swap(vp, old_pix, ratio)
        except Exception:
            pass

    def cut_rect(self, i: int):
        """Rectángulo (en píxeles del lienzo) del corte `i`, o None si no se ve."""
        if not HAS_PYQTGRAPH or self._mode != "source" or self._duration <= 0 or not (0 <= i < len(self._plan_segs)):
            return None
        from PySide6.QtCore import QRect
        seg = self._plan_segs[i]
        a = self.time_to_viewport(max(0.0, float(seg.source_start)), 0.0)
        b = self.time_to_viewport(min(self._duration, float(seg.source_end)), 1.0)
        if a is None or b is None:
            return None
        r = QRect(a, b).normalized().intersected(self._plot.viewport().rect())
        return r if r.width() >= 2 else None

    def play_cut_grow(self, old_pix, i: int):
        """v7.2: el corte nuevo crece desde su centro hasta su tamaño."""
        try:
            from src.ui import motion
            return motion.cut_grow(self._plot.viewport(), old_pix, self.cut_rect(i))
        except Exception:
            return None

    def play_cut_dissolve(self, old_pix, rect):
        """v7.2: el corte quitado se deshace (`old_pix` y `rect` se toman ANTES de quitarlo)."""
        try:
            from src.ui import motion
            return motion.cut_dissolve(self._plot.viewport(), old_pix, rect)
        except Exception:
            return None

    def play_cuts_flash(self, idxs):
        """v7.2: destello en los cortes que acaban de cambiar de orden."""
        try:
            from src.ui import motion
            return motion.cuts_sweep(self._plot.viewport(), [r for r in (self.cut_rect(i) for i in idxs) if r is not None])
        except Exception:
            return None

    def _fx_add_at_cursor(self, kind: str):
        t = float(self._playhead_line.value()) if hasattr(self, "_playhead_line") else 0.0
        if t <= 0.05 and self._plan_segs:
            t = min(float(g.source_start) for g in self._plan_segs)
        self._add_fx(kind, t)

    def _on_fx_over(self, kind: str, t: float):
        """Vista previa del hueco mientras se arrastra una tarjeta por encima de la onda."""
        if self._duration <= 0:
            return
        d = min(DEFAULT_DURATION.get(kind, 6.0), self._duration)
        s = max(0.0, min(self._snap(t), self._duration - d))
        ev = {"id": 0, "type": kind, "start": s, "end": s + d, "amount": DEFAULT_AMOUNT}
        if self._fx_ghost is None:
            self._fx_ghost = FxBandItem(self, ev, lane=0, ghost=True)
            self._plot.addItem(self._fx_ghost, ignoreBounds=True)
        else:
            self._fx_ghost.ev["type"] = kind
            self._fx_ghost.set_range(s, s + d)
        i18n.set_text(self._hint_lbl, "🎛 Suelta aquí: {a}s – {b}s", a=f"{s:.1f}", b=f"{s + d:.1f}")

    def _clear_fx_ghost(self):
        if self._fx_ghost is not None:
            try:
                self._plot.removeItem(self._fx_ghost)
            except Exception:
                pass
            self._fx_ghost = None
        self._update_badges() if self._mode != "source" else i18n.set_text(
            self._hint_lbl, "Arrastra las líneas 🟩 verdes (inicio) y 🟥 rojas (fin) para ajustar los cortes")

    def _on_fx_dropped(self, kind: str, t: float):
        self._clear_fx_ghost()
        self._add_fx(kind, t)

    def _on_inspector_changed(self, s: float, e: float, amt: float):
        ev = self._fx_event(self._fx_selected)
        if ev is None:
            return
        s = max(0.0, min(s, self._duration - MIN_DURATION))
        e = min(self._duration, max(e, s + MIN_DURATION))
        ev["start"], ev["end"], ev["amount"] = round(s, 3), round(e, 3), round(amt, 2)
        for it in self._fx_bands:
            if it.ev["id"] == ev["id"]:
                it.ev["amount"] = ev["amount"]
                it.set_range(s, e)
        self._draw_fx_bands()
        self.fx_changed.emit(self.fx_events())

    def _refresh_cut_action_geometry(self, *_):
        """Con el zoom o al redimensionar, los botones ▶ ✕ (tamaño fijo en píxeles) recalculan su rectángulo y las
        etiquetas de los cortes se vuelven a repartir."""
        self._layout_cut_labels()
        for it in self._cut_actions:
            try:
                it.prepareGeometryChange()
                it.update()
            except RuntimeError:
                pass

    def _draw_boundaries(self):
        """Líneas divisorias mantenidas para compatibilidad."""
        pass

    def _draw_legend(self):
        """Leyenda gráfica limpia y compacta."""
        self._clear_legend()

        lbl_cut_start = QLabel("🟩 Inicio")
        lbl_cut_start.setStyleSheet("color: #2ed573; font-size: 10px; font-weight: 700; background: transparent;")
        lbl_cut_start.setToolTip("Línea verde: inicio del corte (arrastra para ajustar)")
        self._legend_row.addWidget(lbl_cut_start)

        lbl_cut_end = QLabel("🟥 Fin")
        lbl_cut_end.setStyleSheet("color: #ff4757; font-size: 10px; font-weight: 700; background: transparent;")
        lbl_cut_end.setToolTip("Línea roja: fin del corte (arrastra para ajustar)")
        self._legend_row.addWidget(lbl_cut_end)

        lbl_in = QLabel("✨ En previa")
        lbl_in.setStyleSheet("color: #abb2bf; font-size: 10px; font-weight: 600; background: transparent;")
        lbl_in.setToolTip("Zonas iluminadas: se incluirán en el archivo de previa")
        self._legend_row.addWidget(lbl_in)

        lbl_out = QLabel("⬛ Descartado")
        lbl_out.setStyleSheet("color: #5c6370; font-size: 10px; font-weight: 600; background: transparent;")
        lbl_out.setToolTip("Zonas oscurecidas: quedan fuera de la previa")
        self._legend_row.addWidget(lbl_out)

        sep = QLabel("│")
        sep.setStyleSheet("color: #2b303c; font-size: 10px;")
        self._legend_row.addWidget(sep)

        # Chips de secciones musicales
        seen = set()
        for sec in self._source_sections:
            t = sec.type.value.lower()
            if t not in seen:
                seen.add(t)
                self._add_legend_item(t)
        self._legend_row.addStretch()

    def _draw_legend_preview(self):
        """Leyenda de colores para la vista de previa."""
        self._clear_legend()
        seen = set()
        for seg in self._preview_segs:
            t = seg.section.type.value.lower()
            if t not in seen:
                seen.add(t)
                self._add_legend_item(t)
        self._legend_row.addStretch()

    def _clear_legend(self):
        while self._legend_row.count():
            item = self._legend_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _add_legend_item(self, t: str):
        rgba  = SECTION_COLORS.get(t, SECTION_COLORS["unknown"])
        hex_c = "#{:02x}{:02x}{:02x}".format(*rgba[:3])
        text  = tr(SECTION_LABELS.get(t, t.capitalize()))
        icon  = SECTION_ICONS.get(t, "•")
        lbl   = QLabel(f"{icon} {text}")
        lbl.setStyleSheet(f"""
            color: {hex_c}; font-size: 11px; font-weight: 700;
            background: transparent; border: none; letter-spacing: 0.3px;
        """)
        self._legend_row.addWidget(lbl)

    # ── Actualización de badge en tiempo real ─────────────────────────────────

    def _update_current_section_badge(self, t: float):
        sec_name = tr("Reproduciendo")
        sec_icon = "▶"
        sec_color = "#abb2bf"

        if self._mode == "source" and self._source_sections:
            for i, sec in enumerate(self._source_sections):
                if sec.start_time <= t <= sec.end_time:
                    t_val = sec.type.value.lower()
                    sec_name = tr(SECTION_LABELS.get(t_val, t_val.capitalize()))
                    sec_icon = SECTION_ICONS.get(t_val, "📍")
                    rgba = SECTION_COLORS.get(t_val, (171, 178, 191))
                    sec_color = "#{:02x}{:02x}{:02x}".format(*rgba[:3])
                    break
        elif self._mode == "preview" and self._preview_segs and self._duration > 0:
            raw_total = sum(s.duration for s in self._preview_segs)
            scale = (self._duration / raw_total) if raw_total > 0 else 1.0
            accum = 0.0
            for seg in self._preview_segs:
                d = seg.duration * scale
                if accum <= t <= accum + d + 0.1:
                    t_val = seg.section.type.value.lower()
                    sec_name = tr(SECTION_LABELS.get(t_val, t_val.capitalize()))
                    sec_icon = SECTION_ICONS.get(t_val, "🔥")
                    rgba = SECTION_COLORS.get(t_val, (152, 195, 121))
                    sec_color = "#{:02x}{:02x}{:02x}".format(*rgba[:3])
                    break
                accum += d

        self._lbl_sec_live.setText(f"{sec_icon} {(sec_name or '').upper()} · {t:.1f}s")
        if sec_color != getattr(self, "_last_sec_color", None):
            self._lbl_sec_live.setStyleSheet(f"""
                color: {sec_color}; font-size: 10px; font-weight: 800;
                background: transparent; border: none; letter-spacing: 0.5px;
            """)
            self._last_sec_color = sec_color

    # ── Callbacks de eventos y carga ──────────────────────────────────────────

    def _on_source_loaded(self, rms: np.ndarray, duration: float):
        self._source_rms = rms
        self._source_dur = duration
        if self._mode == "source":
            # Diferir el dibujado un tick para garantizar que el widget
            # ya está visible y tiene geometría real antes de llamar a reset_zoom()
            QTimer.singleShot(80, self._draw_source_view)
            QTimer.singleShot(110, self._reveal_wave)

    def _reveal_wave(self):
        """La forma de onda se «descubre» de izquierda a derecha al cargar el tema (animación barata: solo una cortina)."""
        try:
            from src.ui import anim as _a
            if HAS_PYQTGRAPH and hasattr(self, "_plot") and self._plot.isVisible():
                _a.wipe_reveal(self._plot.viewport(), self._plot.backgroundBrush().color(), ms=560)
                if _a.enabled():
                    QTimer.singleShot(600, self, lambda: self.play_cuts_sweep())     # v7.1: después, los cortes se dibujan
        except Exception:
            pass

    def _on_preview_loaded(self, rms: np.ndarray, duration: float):
        self._preview_rms = rms
        self._preview_dur = duration
        self._mode = "preview"
        self._update_badges()
        self._draw_preview_view()
        # Redibujar en el siguiente ciclo de eventos para garantizar geometría perfecta del viewport
        QTimer.singleShot(60, self._draw_preview_view)


    def _on_click(self, event):
        """Seek al hacer clic directo en cualquier punto de la onda, o restablecer zoom al 100% con doble clic."""
        if self._duration <= 0 or self._dragging:
            return
        if hasattr(event, "double") and event.double():
            self.zoom_fit()
            return
        pos = event.scenePos()
        for it in list(self._fx_bands) + list(self._cut_actions):      # pinchar un efecto o un botón de corte no mueve la reproducción
            try:
                if it.sceneBoundingRect().contains(pos):
                    return
            except RuntimeError:
                pass
        p_item = self._plot.getPlotItem() if self._plot is not None else None
        if p_item is not None:
            vb = p_item.getViewBox()
            if vb is not None:
                mp = vb.mapSceneToView(pos)
                t = float(mp.x())
                t = max(0.0, min(t, self._duration))
                self.seek_requested.emit(t)

    def _on_boundary_drag_started(self):
        self._dragging = True

    def _on_boundary_moved(self, line: pg.InfiniteLine, idx: int):
        val = line.value()
        t = float(val[0]) if isinstance(val, (list, tuple)) else float(val)
        min_t = self._boundary_times[idx - 1] + 0.5 if idx > 0 else 0.5
        max_t = self._boundary_times[idx + 1] - 0.5 if idx < len(self._boundary_times) - 1 else (self._duration - 0.5)
        t = max(min_t, min(max_t, t))
        line.setValue(t)
        self._boundary_times[idx] = t

        if idx < len(self._regions):
            self._regions[idx].setRegion((
                self._boundary_times[idx - 1] if idx > 0 else 0.0,
                t
            ))
        if idx + 1 < len(self._regions):
            self._regions[idx + 1].setRegion((
                t,
                self._boundary_times[idx + 1] if idx + 1 < len(self._boundary_times) else self._duration
            ))

    def _on_boundary_released(self):
        self._dragging = False
        self.boundaries_changed.emit(list(self._boundary_times))

    def set_voice_drop_marker(self, t: float | None, dur: float = 0.0):
        """
        Muestra/actualiza el marcador de posición Voice Drop en la waveform.
        - Línea dorada discontinua arrastrable en el punto de inicio.
        - Región sombreada [t, t+dur] si se conoce la duración del archivo.
        t=None/t<0 lo oculta. Emite voice_drop_moved(t) al soltar el arrastre.
        """
        if not HAS_PYQTGRAPH:
            return

        # Limpiar marcadores anteriores
        for _item in (self._voice_drop_region, self._voice_drop_line):
            if _item is not None:
                try:
                    self._plot.removeItem(_item)
                except Exception:
                    pass
        self._voice_drop_line   = None
        self._voice_drop_region = None

        if t is None or t < 0:
            return

        self._voice_drop_dur = max(0.0, float(dur))

        from PySide6.QtCore import Qt as _Qt

        # Región sombreada dorada [t, t+dur] (solo visual, no arrastrable)
        if self._voice_drop_dur > 0.05:
            self._voice_drop_region = pg.LinearRegionItem(
                values=(t, t + self._voice_drop_dur),
                brush=pg.mkBrush(255, 215, 0, 40),
                pen=pg.mkPen(color="#FFD700", width=1),
                movable=False,
            )
            self._plot.addItem(self._voice_drop_region)

        # Línea arrastrable en el inicio
        pen = pg.mkPen(color="#FFD700", width=2, style=_Qt.DashLine)
        label_text = "🎙 Voice Drop" + (f"  ({self._voice_drop_dur:.1f}s)" if self._voice_drop_dur > 0.05 else "")
        self._voice_drop_line = pg.InfiniteLine(
            pos=t, angle=90, pen=pen, movable=True,
            label=label_text,
            labelOpts={"position": 0.92, "color": "#FFD700",
                       "fill": pg.mkBrush(0, 0, 0, 150), "movable": True},
        )

        # Al arrastrar: mover también la región sombreada
        def _on_drag_finished(ln):
            new_t = float(ln.value())
            if self._voice_drop_region is not None:
                self._voice_drop_region.setRegion((new_t, new_t + self._voice_drop_dur))
            self.voice_drop_moved.emit(new_t)

        self._voice_drop_line.sigPositionChangeFinished.connect(_on_drag_finished)
        self._plot.addItem(self._voice_drop_line)

    def _clear_all(self):
        if not HAS_PYQTGRAPH:
            return
        # Guardar posición y duración del marcador voice drop antes de limpiar
        _vd_t:   float | None = None
        _vd_dur: float        = self._voice_drop_dur
        if self._voice_drop_line is not None:
            try:
                _vd_t = float(self._voice_drop_line.value())
            except Exception:
                pass

        self._plot.clear()
        self._regions         = []
        self._plan_highlights = []
        self._boundaries      = []
        self._boundary_times  = []
        self._section_lines   = []
        self._cut_badges      = []
        self._cut_actions     = []
        self._edge_labels     = []
        self._badge_txt       = []
        self._omitted_masks   = []
        self._omitted_labels  = []
        self._fx_bands        = []
        self._fx_ghost        = None
        self._voice_drop_line   = None
        self._voice_drop_region = None
        self._wave_fill = self._wave_shot = None
        # `clear()` quita TODO de la onda: vuelven el cabezal, su brillo, su estela, el latido y el minuto del ratón
        # (hasta la 7.1 solo volvía la línea, y el brillo y la estela no se veían nunca con un tema cargado)
        for it in (self._playhead_glow, self._playhead_line, self._playhead_trail, self._beat_item) + tuple(self._hover.items()):
            self._plot.addItem(it, ignoreBounds=True)
        self._playhead_trail.setVisible(False)
        self._hover.hide()

        # Restaurar marcador voice drop si había uno
        if _vd_t is not None:
            self.set_voice_drop_marker(_vd_t, dur=_vd_dur)

    def _clear_regions_and_boundaries(self):
        for r in self._regions:
            try:
                self._plot.removeItem(r)
            except Exception:
                pass
        for h in self._plan_highlights:
            try:
                self._plot.removeItem(h)
            except Exception:
                pass
        for b in self._boundaries:
            try:
                self._plot.removeItem(b)
            except Exception:
                pass
        for sl in self._section_lines:
            try:
                self._plot.removeItem(sl)
            except Exception:
                pass
        for cb in self._cut_badges + self._cut_actions + [t for pair in self._edge_labels for t in pair]:
            try:
                self._plot.removeItem(cb)
            except Exception:
                pass
        for om in self._omitted_masks:
            try:
                self._plot.removeItem(om)
            except Exception:
                pass
        for ol in self._omitted_labels:
            try:
                self._plot.removeItem(ol)
            except Exception:
                pass
        self._regions         = []
        self._plan_highlights = []
        self._boundaries      = []
        self._section_lines   = []
        self._cut_badges      = []
        self._cut_actions     = []
        self._edge_labels     = []
        self._badge_txt       = []
        self._omitted_masks   = []
        self._omitted_labels  = []
