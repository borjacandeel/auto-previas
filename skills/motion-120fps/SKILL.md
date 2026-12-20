---
name: motion-120fps
description: Crea animaciones profesionales a 120 fps o más (aperturas con motion graphics, transiciones, pulsos, brillos) en apps de escritorio Qt/PySide6 de Radical Records, con el mismo método que la apertura de AutoPrevias v6.9. Úsala cuando el usuario pida una apertura/intro animada, splash, animaciones fluidas, «120 fps», «motion graphics» o animaciones más suaves en una app de escritorio. Para web, aplica las mismas reglas de diseño con requestAnimationFrame.
---

# Motion graphics a ≥120 fps (estilo Radical Records)

Método probado en AutoPrevias v6.9.0: apertura de ~1,1 s con logo que se dibuja con
trazo de pincel, onda que rebota, nombre letra a letra, etiqueta de edición y fundido
con la ventana principal; todas las animaciones de la app a ≥120 fps.

Código de referencia completo (cópialo y adapta nombres/colores/rutas):
- `referencia/frameclock.py` — reloj de animación ≥120 Hz (motor).
- `referencia/intro.py` — apertura completa (`IntroArt` + `OpeningIntro` + `run()`).
  Sus `from src...` son de AutoPrevias: cámbialos por los de la app nueva
  (ruta de assets y el interruptor de «animaciones activadas»).

## 1. El motor: un reloj propio de ≥120 Hz

Qt anima a 60 fps fijos (temporizador unificado de 16 ms) y PySide6 no expone
`QAnimationDriver`. Solución:

- **Un único `QTimer` preciso** (`Qt.PreciseTimer`) con intervalo
  `max(1, int(1000 / max(120, hz_pantalla)))` → 8 ms = 125 fps; en pantallas de 144/240 Hz va más rápido.
  Permite forzar con una variable de entorno (`APP_FPS`).
- **Animaciones de Qt (`QPropertyAnimation`, grupos):** `anim.start(); anim.pause()` y en cada
  tic `anim.setCurrentTime(ahora - t0)`. Mismas curvas y valores, `finished` sigue saltando.
  Envolver en `run(anim)` y usarlo en lugar de `anim.start()` en TODA la app.
- **Dibujos propios:** `subscribe(fn(ms), owner)`; se da de baja solo al destruirse `owner`.
- El reloj **se para solo** cuando no hay nada animando (cero CPU en reposo).
- Si falla una suscripción, se elimina (nunca tumba el reloj).

## 2. Reglas de oro de fluidez

1. **Todo por tiempo, nunca por fotograma.** `fase = (ms - t0) * velocidad`, no `fase += paso`.
   Así la velocidad es igual a 60, 120 o 240 fps.
2. **Nada de temporizadores sueltos** de 16/25/66 ms: todo cuelga del reloj único.
3. **Presupuesto por fotograma: < 8 ms a 120 fps** (medir p50 y p95, no la media).
   - Precalcular TODO lo estático en el constructor: fondos, degradados, viñeta, grano,
     halos desenfocados, glifos del texto (`QPainterPath`), puntos de trazos (no
     `percentAtLength` por fotograma), alturas de barras.
   - Cachear lo que ya terminó de animarse (p. ej. el logo una vez revelado) y versiones
     «en reposo» del fondo.
   - Limitar el repintado a su rectángulo; evitar `clipPath` con antialias por fotograma.
   - Nada de `QGraphicsOpacityEffect` ni `QGraphicsBlurEffect` sobre widgets pesados.
   - Los fundidos de ventana con `setWindowOpacity` (los hace el compositor/GPU, casi gratis).
4. **No repintar ventanas enteras a 2x DPR por fotograma:** la intro va en una **ventana
   pequeña aparte** (640×400 lógicos, sin marco, translúcida) y la principal aparece con
   `setWindowOpacity` de 0 a 1.
5. **Nada pesado en el hilo de la interfaz mientras anima** (ni imports grandes: un import
   en otro hilo también da tirones de 25-55 ms por el GIL). Precargar DESPUÉS de la apertura.
6. Durante la apertura: `gc.disable()`; al acabar `gc.enable(); gc.freeze()`.
7. **Arrancar antes = construir menos:** paneles pesados perezosos (se crean la primera vez
   que se usan, con una propiedad que los construye bajo demanda).

## 3. Diseño del motion (lo que hace que parezca profesional)

- **Duración total ~1-1,5 s** y **saltable** con clic o tecla. Nunca bloquea.
- **Coreografía escalonada** (solapada, no en serie):
  0-560 ms borde que se traza desde arriba en ambos sentidos · 110-560 logo con barrido de
  pincel diagonal + escala 1,18→1 (`out_expo`) · 300+ barras con muelle desde el centro ·
  400+ título letra a letra (26 ms de desfase) · 560-900 subtítulo con tracking y líneas
  laterales · 620-900 etiqueta de edición con `out_back` · 640-960 destello de luz sobre el
  logo (`SourceAtop`) · 700-1000 destello sobre el título · 820-1080 salida: zoom 1→1,035,
  la tarjeta se funde (`in_cubic`) y la ventana entra (`out_cubic`).
- **Curvas:** `out_expo`/`out_quint` para entradas, `out_back` para «pops», muelle
  amortiguado (`spring`) para barras, `in_cubic` para salidas. Nunca lineal.
- **Capas:** fondo con degradado + viñeta + grano + líneas sutiles (alfa ~5) → halo de color
  que respira → anillos con punta brillante → logo + resplandor desenfocado → onda → chispas
  → textos → borde. Profundidad = varias capas sutiles, no una fuerte.
- **Marca Radical:** fondo casi negro, carmesí `#FF1E38` / `#FF546A`, blanco `#F4F5F8`,
  gris `#8C93A4`, fuente Inter Bold. Color de etiqueta por edición.
- Respetar «reducir movimiento» del sistema y el modo de ahorro: sin animación, la ventana
  aparece al instante y se llama igual a `on_done()`.

## 4. Pasos para una app nueva

1. Copia `referencia/frameclock.py` al proyecto y sustituye cada `anim.start()` por
   `frameclock.run(anim)`; convierte cada `QTimer` de animación a `clock().subscribe(...)`
   con fase por tiempo.
2. Copia `referencia/intro.py`, cambia logo, textos, colores y rutas; deja la
   estructura `IntroArt` (render puro y determinista: `render(t) -> QImage`) +
   `OpeningIntro` (ventana) + `run(ventana, on_done)`.
3. En el arranque: construye la ventana principal (ligera), llama a
   `intro.run(win, on_done=despues)` y en `despues` lanza onboarding, precargas, etc.
4. **Mide**: fotogramas reales (`intro.frames` / duración ≥ 120 fps) y coste de
   `render(t)` a DPR 2 (p95 < 8 ms en un portátil normal).
5. **Tests**: render determinista (mismo `t` → misma imagen), coste razonable, se salta con
   clic, sin animaciones muestra la ventana al instante, el reloj se para solo y libera
   suscriptores; añade la intro al `--selftest` del binario.
6. **Vídeo de muestra para el usuario:** renderiza `IntroArt.render(n*1000/120)` a PNG y
   `ffmpeg -framerate 120 -i f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 apertura.mp4`;
   saca 3-4 fotogramas clave en PNG y enséñaselos antes de publicar.

## 5. Web (si la app nueva es web)

Mismas reglas con `requestAnimationFrame` (ya va a la frecuencia de la pantalla):
todo por tiempo (`performance.now()`), solo `transform`/`opacity` en CSS,
`will-change` en lo que se mueve, lienzo precalculado en `OffscreenCanvas`,
`prefers-reduced-motion` respetado y apertura saltable.
