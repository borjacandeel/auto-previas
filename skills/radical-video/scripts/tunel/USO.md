# Túnel de ondas

Desde la raíz de la skill, apunta a una pista local WAV, M4A o MP4 y un MP4 de salida nuevo. En Linux necesitas Python 3.9 o posterior, g++ con C++17 y FFmpeg con libx264. El script compila `campo.cpp` en una carpeta temporal junto a la salida. No requiere GPU ni paquetes de Python.

```bash
python3 scripts/tunel/tunel.py audio.m4a prueba.mp4 --start 13.5 --duration 1.5 --bpm 160 --size 270x480
python3 scripts/tunel/tunel.py audio.m4a plano.mp4 --start 13.5 --duration 1.5 --bpm 160 --fps 60 --size 2160x3840
```

- Elige un inicio en segundos sobre el golpe de entrada. Para un compás en 4/4 usa una duración de `240 / BPM` segundos. El ejemplo cubre de 13,5 a 15 s, con 90 fotogramas. El recorrido completo se adapta a la duración redondeada al fotograma más cercano.
- El audio del intervalo modula la luz, la cámara y la amplitud de las ondas. Se mide la energía con énfasis en los graves y caída de 76 ms. Los BPM gobiernan la oscilación de la cámara. Las formas de los anillos son armónicos sintéticos.
- El plano termina en un destello blanco. Comprueba el empalme con el siguiente plano a velocidad real. Para evitar el destello, cambia `e0` a cero en la función `color` de una copia de `campo.cpp`.
- El MP4 resultante es **solo vídeo**. Insértalo en el intervalo elegido del montaje, conservando el audio continuo del máster. No concatenes una segunda copia de la canción.
- Sin opciones se generan 1080 × 1920 a 60 fps. Para bocetos rápidos acepta `--samples 4`. Omite esa opción al exportar para usar 48 submuestras de movimiento en Full HD o 98 en 4K. También admite 120 fps y 1440 × 2560 (así se usó en AutoPrevias, con `--samples 56`). `--help` enumera las resoluciones verticales.
