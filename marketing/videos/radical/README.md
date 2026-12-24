# Vídeo n08 · «Pruébala gratis 7 días» en 3D (skill `radical-video`)

1440×2560 · 120 fps · 42 s sin voz, o 38,94 s con voz y un tema propio.
160 BPM a 120 fps = **45 fotogramas exactos por tiempo**: todos los cortes, clics y golpes caen en el bombo.

| Archivo | Qué hace |
|---|---|
| `tema.py` | «Midnight Groove», el tema de ejemplo (4:45): drops largos para que «2 min» dé 1:58 de verdad |
| `capturas.py` | La app **real** (Demo), animada con reloj virtual a 1/120 s: arrastre, análisis con %, duraciones, previa sonando |
| `sonidos.py` | Instrumentos y mezcla que usa `musica.py` (bombo, bajo, golpes, barridos…) |
| `musica.py` | Hard techno sintetizado + efectos → `mezcla.wav`, `musica.wav`, `efectos.wav`, `golpes.json` |
| `medir_tema.py` | Mide un tema: segundos por pulso (`P`), primer pulso (`CERO`) y energía de cada pulso, para elegir las frases |
| `con_tema.py` | Versión con voz y un tema propio: monta el tema, coloca la locución y aparta la música al hablar |
| `retempo.py` | Lleva el vídeo ya montado al tempo de ese tema sin volver a renderizar |
| `motor.py` | Motor 3D (ModernGL): placas de cristal, onda de barras, chispas, profundidad de campo, halo, rótulos por letra |
| `escenas.py` | Guion, cámaras y textos (`foto` para revisar, `clip` para renderizar) |
| `preparar.py` / `render.sh` | Fuentes, emblema y envolvente / render en 4 procesos + `montar.py` + `verificar.py` |

## Pasos
1. Entorno: Python con `numpy scipy opencv-python-headless moderngl pillow fonttools brotli soundfile numba pedalboard`; `T=<carpeta de trabajo>`.
2. `python preparar.py $T <saira-latin-standard-italic.woff2>` y `python musica.py $T/audio` (crear antes `$T/audio`).
3. `for m in estado arrastre analisis duracion lista; do python capturas.py $T/cap $m & done; wait` (Python con PySide6).
4. Planos de la skill (`K=skills/radical-video/scripts`), a 120 fps y 1440×2560, desde la raíz del repositorio (crear antes `$T/planos`):
   ```bash
   python $K/ignicion/ignicion.py $T/marca.png $T/planos/ignicion.mp4 --bpm 160 --fps 120 --size 1440x2560
   python $K/tunel/tunel.py $T/audio/mezcla.wav $T/planos/tunel.mp4 --start 13.5 --duration 1.5 --bpm 160 --fps 120 --size 1440x2560 --samples 56
   python $K/cierre/cierre.py $T/marca.png $T/planos/cierre.mp4 --font $T/fonts/T900n.ttf --body-font $T/fonts/Inter-SemiBold.otf --top "AUTOPREVIAS" --bottom "DEMO" --platform "MACOS · WINDOWS" --cta "PRUÉBALA GRATIS 7 DÍAS" --url "payhip.com/RADICALRECVLC" --duration 4.5 --fps 120 --size 1440x2560
   ```
5. `python escenas.py $T foto 4.2,18.9,24.8 prueba.png 540` y mirar SIEMPRE todas las escenas; animática: `clip 0 42 a.mp4 360 30`.
6. `bash render.sh $T <python> <raíz del repositorio>/skills/radical-video/scripts <salida.mp4>` (≈40 min con 4 núcleos sin GPU; si se corta, sigue por donde iba).

## Versión con voz y tema propio (la entregada: 38,94 s)
**Es la receta aprobada por el usuario para todos los vídeos** (`REGLAS-DE-ORO.md` §0). El tema NO se estira: es la imagen la que se adapta a su tempo. Ni el tema ni la voz se suben al repositorio.
0. Tema nuevo: `python medir_tema.py <tema.wav>` y copiar `P` y `CERO` en `con_tema.py`; elegir `MONTAJE` con la tabla (drops en las escenas fuertes, respiro en el análisis) y poner el mismo `P` en `retempo.py`. Con voz nueva, medir sus silencios y ajustar `FRASES`.
1. `python musica.py $T/audio_fx sin_tonos` (efectos sin notas, para que no choquen con el tema).
2. `python con_tema.py $T <tema.wav 48 kHz estéreo> <voz.wav 48 kHz mono>` → `$T/audio/con_voz.wav`. Arriba del archivo están el tempo medido, el montaje por pulsos y los tiempos de cada frase dentro de la toma.
3. `python retempo.py $T/montaje.mp4 .34768 $T/imagen.mp4` (≈2 min).
4. `ffmpeg -i $T/imagen.mp4 -i $T/audio/con_voz.wav -map 0:v -map 1:a -c:v copy -af "volume=-0.8dB,apad" -c:a aac -b:a 320k -t 38.9416667 -movflags +faststart salida.mp4` y `verificar.py`.

El pico real del MP4 final debe quedar por debajo de −1 dBFS.
