# Revisión y entrega

## Comprobar el MP4

```bash
python3 "$S/scripts/verificar.py" master.mp4 --size 2160x3840 --fps 60 --duration 42
python3 "$S/scripts/verificar.py" movil.mp4 --size 1080x1920 --fps 60 --duration 42 --audio-ref master.mp4
```

Sustituye los valores por los del pedido. Si recibes una mezcla AAC que debe mantenerse intacta, usa también `--audio-ref` contra la fuente. En una copia con límite explícito añade `--max-mib` y el número de MiB acordado.

El programa revisa las pistas, la duración, todos los tiempos de presentación y la decodificación completa. La comparación de imágenes a escala reducida detecta muchos duplicados y alternancias. Comprobar la procedencia de los fotogramas requiere además examinar el render. Revisa las coincidencias que informe el programa. Usa `--allow-holds` solo para una pausa o cartela estática intencionada y ya inspeccionada.

Comprueba a velocidad normal y a cámara lenta la entrada, los movimientos de cámara, el último destello y el empalme de cada plano. Acerca un fotograma al 100 % para localizar dientes de sierra, artefactos de compresión o un brillo que borre detalles. En una pantalla pequeña comprueba los rótulos y lee la oferta completa antes de que acabe el vídeo. Comprueba la sincronía al principio, en el centro y al final.

## Conseguir que se pueda guardar

- Entrega archivos MP4 reales. Distingue calidad y versión en el nombre, por ejemplo `Producto-4K-60fps.mp4` y `Producto-FullHD-60fps.mp4`. Indica cuánto ocupa cada uno y si alguno lleva compresión adicional.
- Si se usa una página, coloca el botón de descarga antes del reproductor y repítelo bajo el vídeo con la resolución seleccionada. No dependas del menú del reproductor. Ofrece otra vía, como abrir el MP4 original para guardar una copia.
- Separa reproducción y descarga. Para reproducir, sirve `video/mp4` con rangos de bytes y respuesta 206 válida. Para descargar, envía `Content-Disposition: attachment` con un nombre de archivo adecuado. Usa rutas permitidas explícitamente y acceso privado. Prueba los botones en escritorio y en una ventana móvil. Compara los bytes o el SHA-256 del archivo descargado con el local.
- Si se solicita Drive, guarda el archivo donde se haya autorizado, comprueba los permisos y verifica peso y hash antes de dar el enlace. Si el conector impone un límite, identifica la copia comprimida y conserva accesible el original. Distingue un enlace temporal de un archivo guardado en la cuenta.
- Resume en pocas palabras qué se entregó, qué se pudo verificar y cualquier diferencia respecto a lo pedido. No declares una descarga probada en un dispositivo real si solo hiciste una simulación.
