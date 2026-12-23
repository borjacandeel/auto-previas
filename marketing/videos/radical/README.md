# Vídeo n08 · «Pruébala gratis 7 días» en 3D (skill `radical-video`)

1440×2560 · 120 fps · 42 s · sin voz (música y efectos en pistas separadas para añadirla después con ElevenLabs).
160 BPM a 120 fps = **45 fotogramas exactos por tiempo**: todos los cortes, clics y golpes caen en el bombo.

| Archivo | Qué hace |
|---|---|
| `tema.py` | «Midnight Groove», el tema de ejemplo (4:45): drops largos para que «2 min» dé 1:58 de verdad |
| `capturas.py` | La app **real** (Demo), animada con reloj virtual a 1/120 s: arrastre, análisis con %, duraciones, previa sonando |
| `musica.py` | Hard techno sintetizado + efectos → `mezcla.wav`, `musica.wav`, `efectos.wav`, `golpes.json` |
| `motor.py` | Motor 3D (ModernGL): placas de cristal, onda de barras, chispas, profundidad de campo, halo, rótulos por letra |
| `escenas.py` | Guion, cámaras y textos (`foto` para revisar, `clip` para renderizar) |
| `preparar.py` / `render.sh` | Fuentes, emblema y envolvente / render en 4 procesos + `montar.py` + `verificar.py` |

## Pasos
1. Entorno: Python con `numpy scipy opencv-python-headless moderngl pillow fonttools brotli soundfile numba pedalboard`; `T=<carpeta de trabajo>`.
2. `python preparar.py $T <saira-latin-standard-italic.woff2>` y `python musica.py $T/audio` (crear antes `$T/audio`).
3. `for m in estado arrastre analisis duracion lista; do python capturas.py $T/cap $m & done; wait` (Python con PySide6).
4. Planos de la skill en `$T/planos/`: `ignicion.mp4` (3 s), `tunel.mp4` (`--start 13.5 --duration 1.5`) y `cierre.mp4` (4,5 s), a 120 fps y 1440×2560.
   `tunel.py` solo admite 30/60 fps y no lista 1440×2560: usar una copia con `choices=[30, 60, 120]` y el tamaño añadido (el motor ya lo soporta).
5. `python escenas.py $T foto 4.2,18.9,24.8 prueba.png 540` y mirar SIEMPRE todas las escenas; animática: `clip 0 42 a.mp4 360 30`.
6. `bash render.sh $T <python> <skill>/scripts <salida.mp4>` (≈40 min con 4 núcleos sin GPU; si se corta, sigue por donde iba).

**Con voz:** mezclar `musica.wav` + `efectos.wav` bajando la música bajo la locución y repetir `render.sh` con esa mezcla como `audio/mezcla.wav` (los trozos ya hechos se saltan y la imagen no cambia; `montaje.mp4` se reaprovecha si dura lo mismo).
El pico real que enseña al final debe quedar por debajo de −1 dBFS.
