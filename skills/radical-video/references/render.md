# Receta de render

Usa los scripts por separado o combínalos. Son herramientas locales para Linux. El paquete contiene código y una lámina de referencia. Los archivos de marca, el producto, las fuentes y el audio pertenecen a cada encargo.

## Preparación

Trabaja en una carpeta nueva. Define `S` como la ruta absoluta de la carpeta que contiene este `SKILL.md`. Usa un entorno Python aislado con Python 3.10 o posterior. Comprueba los requisitos de los planos elegidos antes de instalar nada.

| Tarea | Herramientas |
| --- | --- |
| Reloj, montaje y control | Python 3, FFmpeg 5 o superior con libx264 y ffprobe |
| Emblema | NumPy, SciPy, opencv-python-headless, ModernGL y OpenGL 3.3 con EGL |
| Panel | NumPy, Pillow, ModernGL y OpenGL 3.3 con EGL |
| Túnel | g++ compatible con C++17 |
| Cierre | g++ compatible con C++17, NumPy y Pillow 9.1 o superior |

Los planos producen vídeo sin sonido. Reserva un único audio para toda la línea de tiempo. Indica el tiempo de inicio del plano dentro de esa pista cuando se necesite para calcular la luz.

## Ejemplo completo de prueba

Esta prueba usa 7 compases de 4/4 a 160 BPM. Prepara una mezcla de **10,5 s** llamada `tema.m4a` (AAC estéreo a 48 kHz), un emblema transparente `marca.png`, una interfaz rectangular `panel.png` y dos tipografías locales `titular.ttf` y `texto.ttf`. Cambia los rótulos y el punto de enfoque por los del producto. Ejecuta en la carpeta de trabajo, con `S` ya definido. Comprueba las muestras antes de exportar una campaña completa.

```bash
size=360x640
python3 "$S/scripts/ritmo.py" tema.m4a reloj.json --bpm 160 --duration 10.5 --wave
python3 "$S/scripts/ignicion/ignicion.py" marca.png intro.mp4 --size "$size" --bpm 160
python3 "$S/scripts/panel/panel.py" panel.png panel.mp4 --size "$size" --fps 60 \
  --duration 3 --focus 0.079 0.24 --clock reloj.json --start 3
python3 "$S/scripts/tunel/tunel.py" tema.m4a tunel.mp4 --start 6 --duration 1.5 \
  --bpm 160 --size "$size"
python3 "$S/scripts/cierre/cierre.py" marca.png cierre.mp4 --font titular.ttf \
  --body-font texto.ttf --top "NOMBRE" --bottom "MODELO" --duration 3 --size "$size"
python3 "$S/scripts/montar.py" intro.mp4 panel.mp4 tunel.mp4 cierre.mp4 \
  --audio tema.m4a --size "$size" --out prueba.mp4
python3 "$S/scripts/verificar.py" prueba.mp4 --size "$size" --fps 60 \
  --duration 10.5 --audio-ref tema.m4a
```

Deben salir 180 + 180 + 90 + 180 = 630 fotogramas. Repite en una carpeta nueva a 2160 × 3840 usando las fuentes originales. Para una versión Full HD, monta los mismos planos del máster con `--size 1080x1920`. La exportación de 4K a 60 fps exige bastante memoria y CPU. Mide los primeros segundos y comprueba el disco disponible. Si el mismo archivo ocupa demasiado para el destino, usa otro nombre y `--max-mib N` en montaje y verificación. Conserva el máster. No fijes un límite de entrega sin comprobar el del destino.

## Reloj y animación

- A 160 BPM una negra dura 0,375 s y un compás 1,5 s. A 60 fps un golpe cae cada 22,5 fotogramas. Redondea el tiempo absoluto `f = floor(t * fps + 0.5)`. Los cinco primeros límites son 0, 23, 45, 68 y 90. Usa intervalos semiabiertos `[inicio, fin)` y comprueba que la suma de longitudes coincida con el número de fotogramas.
- `ritmo.py` analiza ventanas estéreo a 48 kHz. Admite `--origin 0.125` si la primera entrada ocurre a 125 ms y `--beats 3` si el compás tiene tres negras. `grid` almacena segundos, fotograma, compás y tiempo. Para cambios de tempo divide el análisis por tramos o importa las posiciones exactas del secuenciador.
- Si conoces las posiciones de los bombos, pasa `--kicks golpes.json` con una lista de segundos, por ejemplo `[0.75, 1.125, 1.5, 2.25]`. `frames[n].kick` empieza en 1 en los ataques y decae con el tiempo. En ausencia de marcas vale 0. `frames[n].rms` y los picos `l` y `r` miden la energía real. La opción `--wave` añade una onda de 256 puntos por fotograma. Evita disparar vibraciones solo porque la melodía suena fuerte.
- Si el tema llega en WAV, usa el original intacto para analizar y montar. Se generará AAC una sola vez. Para comparar copias ligeras con el MP4 final, proporciona el MP4 como `--audio` y como `--audio-ref`. El verificador compara los paquetes AAC con sus tiempos. La comparación de AAC no se aplica a un WAV.
- Los módulos de producto y de cierre permiten reemplazar elementos de la campaña. Si el proyecto contiene un modelo 3D real o su interfaz programable, sincroniza la actuación directamente en esa fuente. Mantén en pantalla las funciones que se oyen. Para la placa, construye trazas y componentes en profundidad, avanza la señal a lo largo de cada curva por distancia recorrida y sigue su extremo con la cámara. Usa desenfoque de profundidad solo fuera del foco.
- `montar.py` admite clips verticales SDR de píxel cuadrado a la misma cadencia. Rechaza cambios de fps, audio de duración incompatible y ampliaciones imprevistas. Para reescalar deliberadamente, usa `--allow-upscale` y comunica qué planos se ampliaron. El número de píxeles del archivo final no garantiza el detalle de las fuentes.

## Volver a usar la skill

El ZIP contiene la carpeta `radical-video/`. Para trabajar en un nuevo proyecto, extrae esa carpeta en `.agents/skills/` desde la raíz del proyecto. Conserva toda su estructura. La ruta resultante debe ser `.agents/skills/radical-video/SKILL.md`. Si ya existe una versión modificada, compara ambas antes de reemplazar archivos.

En un chat que admita skills del proyecto, escribe «Usa $radical-video para hacer una promo con este logo y esta canción». Si el chat no la detecta, adjunta el ZIP o indica que recupere `radical-video.zip` de tu Google Drive, lea el archivo `SKILL.md` y use sus recursos. La copia de Drive es privada y requiere acceso a la cuenta adecuada.
