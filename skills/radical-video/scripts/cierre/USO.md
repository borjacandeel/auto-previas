# Tarjeta de cierre

Genera un MP4 vertical sin sonido para montar sobre la música. El emblema aparece con un destello, los dos títulos entran por lados opuestos y la oferta se eleva sobre un bloque rojo biselado. El fondo sigue en movimiento hasta el último fotograma. Queda libre más de un cuarto de la altura bajo los textos.

Usa Python 3.9 o posterior con NumPy y Pillow ≥ 9.1, g++ con C++17 y FFmpeg con libx264. Conserva `escena.cpp` junto a `cierre.py`. El script compila y limpia su propio ejecutable temporal.

Desde la raíz de la skill, sustituye los nombres, los textos y la dirección por los que hayas comprobado con el usuario.

```bash
python3 scripts/cierre/cierre.py logo.png prueba-cierre.mp4 \
  --font titular-italica.ttf --body-font texto.ttf \
  --top "NOMBRE" --bottom "MODELO" \
  --platform "PLATAFORMAS" --cta "LLAMADA A LA ACCIÓN" --url "URL" \
  --duration 2.5 --fps 60 --size 360x640
```

- El PNG necesita transparencia. Se conserva la silueta y se le aplica el degradado rojo. Si el manual de marca exige colores propios, adapta esa capa.
- Usa una fuente gruesa en cursiva para el título. La referencia combina Saira Italic variable e Inter. Las fuentes y el logo los aporta cada proyecto.
- Elige dos líneas cortas para el título, con una sola línea de texto por opción. Omite los argumentos opcionales `--platform`, `--cta` o `--url` si faltan datos confirmados. Al omitir `--body-font`, se usa la fuente del título.
- Prueba la composición a tamaño móvil y comprueba tildes, enlaces y contraste. Para el plano final usa otro archivo de salida y cambia el tamaño a `1080x1920` o `2160x3840`. La duración controla la velocidad de la secuencia completa. El original dura 2,5 s y mantiene la oferta legible unos 2 s.
