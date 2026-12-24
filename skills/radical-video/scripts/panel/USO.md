# Plano del producto en perspectiva

Elige una captura frontal, rectangular y opaca en PNG o JPEG. El render crea una carcasa 3D con bisel, canto luminoso, reflejo en el suelo y un barrido de luz sobre el cristal. La cámara encuadra el conjunto y se acerca al detalle elegido. La textura frontal es estática. Para mostrar botones que se pulsan o teclas que se hunden, modela esas piezas por separado o captura los estados reales de la interfaz.

Necesitas Python 3.9+, NumPy, Pillow ≥ 9.1, ModernGL, OpenGL 3.3 con EGL en Linux y FFmpeg con libx264. Desde la raíz de la skill ejecuta una prueba y luego el plano de entrega con nombres de salida nuevos.

```sh
python3 scripts/panel/panel.py producto.png prueba.mp4 --size 360x640 --duration 3 --focus 0.079 0.24
python3 scripts/panel/panel.py producto.png panel.mp4 --size 2160x3840 --fps 60 --duration 3 --focus 0.079 0.24 --zoom 3.5 --clock reloj.json --start 3
```

- Calcula el centro del control en la captura y pasa a `--focus` las coordenadas `x/ancho y/alto`, desde la esquina superior izquierda. El ejemplo apunta al mando CUT de la interfaz original. Por defecto se centra el panel.
- Ajusta `--zoom` entre 1 y 10. Con 3,5 se ve al final cerca del 29 % del ancho. Para mantener la nitidez, parte de una interfaz con una anchura en píxeles de al menos el ancho final multiplicado por el aumento, o reduce el aumento. El detalle está limitado por la captura.
- Elige `--start` en segundos respecto al audio de `scripts/ritmo.py`. Si incluyes `--clock`, la intensidad de la luz responde al nivel RMS y los golpes de bombo marcados activan un leve acercamiento. Sin reloj, la cámara y las luces conservan su movimiento continuo.
- Revisa el inicio, el barrido y la lectura del detalle al final. El MP4 sale sin audio, listo para montarlo con la pista maestra.
