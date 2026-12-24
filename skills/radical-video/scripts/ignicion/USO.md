# Encendido y fractura del emblema

Elige una marca en PNG con fondo transparente, preferiblemente una silueta compacta de alta resolución. El generador conserva los huecos y las proporciones del canal alfa. Sustituye el color por metal iluminado en rojo y blanco. Si el color es parte de la identidad, conserva el original en el plano de cierre o adapta el material antes de renderizar.

Se necesitan Python 3, FFmpeg con libx264 y OpenGL 3.3. En Linux se usa EGL y funciona también con Mesa por software. En un entorno Python preparado para este proyecto se pueden instalar las bibliotecas que falten con el siguiente comando.

```sh
python3 -m pip install numpy scipy opencv-python-headless moderngl
```

Ejecuta estos ejemplos desde esta carpeta. Usa nombres de archivo nuevos.

```sh
python3 ignicion.py logo.png prueba.png --frame 90 --size 270x480
python3 ignicion.py logo.png borrador.mp4 --size 270x480 --bpm 160
python3 ignicion.py logo.png intro.mp4 --size 2160x3840 --bpm 160
```

- El MP4 es un plano sin sonido para montar sobre el audio original. Mantén el primer instante en el golpe elegido.
- Por defecto dura 3 s a 60 fps y se genera a 1080 × 1920. Elige entre `--duration` en segundos y `--bpm` para ocho pulsos. El tiempo se redondea al fotograma más cercano a la frecuencia de `--fps`.
- El emblema aparece al 25 % del plano. La fractura empieza cerca del 84 % y termina en un destello. En la versión de 3 s, revisa los fotogramas 20, 45, 90, 155 y 165. Se cuentan desde cero.
- Durante la entrada hay un movimiento de cámara muy cercano. Si una punta del emblema queda cortada, reduce `.76` o `1.12` en el cálculo de `scale` y vuelve a comprobarlo.
- Elige dimensiones pares en proporción 9:16. El render 4K se calcula a esa resolución y necesita más memoria y tiempo, especialmente sin GPU.
