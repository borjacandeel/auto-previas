---
name: radical-video
description: Crea, mejora y entrega vídeos promocionales musicales como RADICAL KRICKER para Reels, TikTok y Shorts. Úsala cuando pidan el estilo Radical, una intro de logo que se enciende y se rompe, un túnel rojo de ondas, un anuncio de plugin con cámara 3D o una promo vertical 4K a 60 fps sincronizada con el tema. Incluye renderizadores y control de cadencia y audio.
---

# Radical Video

Produce el vídeo cuando se pida un vídeo. Si se pide solo un guion, una intro, un efecto o una revisión, limita el trabajo a esa parte. Usa la lengua del solicitante. Las indicaciones del proyecto actual tienen prioridad sobre los valores de referencia.

## AutoPrevias: receta aprobada

Para cualquier vídeo de AutoPrevias manda `marketing/videos/REGLAS-DE-ORO.md` §0: 1440 × 2560 a **120 fps**, tema newstyle del usuario a su tempo original, voz en castellano y capturas reales animadas. El montaje completo ya está hecho en `marketing/videos/radical/` (README con los pasos y las órdenes); de esta skill se usan los planos de ignición, túnel y cierre, `montar.py` y `verificar.py`. Las rutas son desde la raíz del repositorio.

## Antes del primer plano

1. Abre [la guía de dirección](references/direccion.md) y mira [los 12 fotogramas](references/estilo.jpg). Recupera del proyecto la mezcla, la marca, el producto, los controles y los textos vigentes. Usa el archivo original del logo siempre que exista. Si falta un dato indispensable, pide solo ese dato y adelanta las pruebas independientes.
2. Distingue la referencia visual de la identidad del nuevo producto. Conserva las proporciones, las etiquetas y la geometría originales. Verifica cualquier precio, plataforma, oferta y enlace. Omite lo que no esté confirmado. Los fotogramas de ejemplo son para consulta interna.
3. En ausencia de otra indicación, trabaja en vertical 9:16 a **60 fps reales**, con máster de 2160 × 3840 y copia de 1080 × 1920. Ajusta la duración a la canción y el encargo. Los 42 s y 160 BPM pertenecen a RADICAL KRICKER. En otro tema mide o confirma el tempo, el primer tiempo y los cambios de sección.
4. Si existe un generador del producto, examina sus fuentes antes de cambiarlo. En RR-KRIKER busca el montaje en `marketing/promo-video/`. Revisa `choreo.cjs`, `capture.cjs`, `overlay.js`, `render-audio.cpp` y `build.sh`. Conserva versiones y audios originales. El montaje clásico de la lámina y el montaje V2 tienen tiempos diferentes.

## Montaje al ritmo

- Usa [la receta de render](references/render.md) y los scripts desde su carpeta real. Trabaja en otra carpeta, con archivos de salida nuevos. Conserva un mapa de intervalos de fotogramas, resolución nativa y asunto de cada plano.
- Extrae los golpes del secuenciador, MIDI o análisis contrastado con el oído. Usa `scripts/ritmo.py` para separar el pulso del compás de los golpes reales. En un redoble sin bombo, suprime el impulso de cámara. Para ritmos variables usa las marcas reales de cada sección.
- Sitúa los cortes grandes en cambios de frase. Redondea cada límite absoluto una vez. Anima cámara, controles, luces, texto y partículas en el instante `n / fps`. Para pasar de 30 a 60 vuelve a evaluar los instantes intermedios en el motor original. Si solo existe un vídeo plano, explica las limitaciones de interpolar y distingue ese resultado del render original.
- Haz pruebas pequeñas al inicio, pico y final de cada efecto. Mira también un tramo continuo y el empalme al siguiente. Corrige el foco, las formas y la legibilidad antes de lanzar el máster. Mantén las semillas estables para poder repetir un plano.

## Dirección de los planos

| Momento | Decisión visual | Recurso |
| --- | --- | --- |
| Apertura | Punto rojo, partículas con profundidad, reflejo blanco sobre la silueta, fragmentos que salen hacia cámara. Deja tiempo para reconocer la marca. | [Ignición](scripts/ignicion/USO.md) |
| Producto | Presenta el conjunto, sigue la interacción y termina en un macro enfocado. Muestra una función real por frase. Usa la geometría y los estados de la interfaz cuando estén disponibles. | [Panel](scripts/panel/USO.md) |
| Transición | Entra por el osciloscopio o una fuente de luz y enlaza el centro del túnel con el siguiente plano. Reserva los destellos fuertes para cambios importantes. | [Túnel](scripts/tunel/USO.md) |
| Interior y regreso | Sigue la señal por las pistas y vuelve al mismo control. Conecta el giro, la lectura y la respuesta sonora a un único parámetro. Coordina la última retirada con la caída de tono. | [Cámara y materiales](references/direccion.md) |
| Cierre | Emblema, título en dos líneas y llamada a la acción verificada. Reserva unos dos segundos estables para leer. Deja el 13 % inferior libre de texto esencial y revisa el borde derecho con la interfaz de la red social. | [Cierre](scripts/cierre/USO.md) |

Adapta la selección de planos al producto. Para una intro breve suele bastar una sola aparición de la marca. Mantén los negros profundos, los bordes rojos, el brillo controlado y los blancos legibles. Si la marca exige otros colores, modifica los materiales conservando el contraste.

## Antes de entregar

1. Monta la imagen con una única pista continua. Si el audio debe quedar intacto, compara el hash del original y usa copia directa de AAC cuando sea compatible. Al partir de WAV comprueba el máster PCM sin cambios y declara cualquier codificación de distribución.
2. Ejecuta `scripts/verificar.py` en cada MP4 final. Inspecciona la imagen y escucha los cortes. Comprueba en pantalla pequeña el emblema, cada cifra y el texto del cierre. Ante fallos repara el plano, vuelve a montar y verifica.
3. Ofrece el máster y la copia ligera con nombres, pesos y enlaces claros. [Sigue las comprobaciones de entrega](references/entrega.md). Señala qué planos se ampliaron y si alguna prueba quedó pendiente. Sube archivos a servicios externos solo cuando el usuario haya autorizado ese destino para el material actual.
