# Dirección visual de RADICAL KRICKER

Abre [los doce fotogramas de referencia](estilo.jpg). Son del vídeo de AutoPrevias Demo aprobado por el usuario, hecho con esta dirección. El guion de abajo describe el montaje original vertical de 42 s, a 60 fps y 160 BPM. Cada fila cuenta una parte de la historia. Para otro producto, cambia el emblema, las funciones, las cifras y la oferta por material confirmado. Ajusta la duración a las frases musicales y conserva la relación entre el gesto, el sonido y el efecto.

## Guion de referencia

| Tiempo | Acción y puesta en escena |
| --- | --- |
| 0–3 s | Enciende un punto rojo sobre negro. Abre un destello horizontal entre humo y partículas radiales. Revela el emblema a 0,75 s y deja que un reflejo blanco recorra sus biseles. A 2,17 s, calienta las grietas. A 2,51 s, separa el emblema en fragmentos triangulares con giro propio, inercia radial y avance hacia cámara. |
| 3–6 s | Presenta el instrumento en perspectiva. Separa sus módulos a distintas alturas y enlaza las esquinas con arcos de luz. Haz que encajen al golpe de 5,63 s. Conserva una vista del conjunto antes del salto al teclado. |
| 6–13,5 s | Sigue las notas con el puntero. Hunde la tecla, desplaza su sombra y enciende un anillo en el punto de contacto. Pasa al filtro. Mantén en foco el indicador del mando y actualiza la lectura con la misma función que controla su giro. Entra por la pantalla del osciloscopio. |
| 13,5–15 s | Atraviesa el túnel de ondas durante un compás. Acelera hasta que el núcleo blanco llene el encuadre y revela la placa bajo ese mismo eje de luz. |
| 15–21 s | Sobrevuela el circuito a ras de las pistas. Sigue una señal entre OSC, FILTER, AMP y DIST, un chip por compás. Alterna la inclinación y cambia el foco al aproximarte a cada chip. En otro producto, sigue el recorrido interno de su función principal. |
| 21–33 s | Vuelve al panel de modulación, activa un control y abre el encuadre a 25,5 s. A 27 s, entra en un macro del mando de saturación. A medida que sube el nivel, añade calor, chispas y un reflejo que siga al indicador. |
| 33–39,5 s | Alterna notas y vistas de conjunto. En el último plano, endereza la cámara, deja reconocer el producto completo sobre suelo reflectante y aléjate con la caída de tono. |
| 39,5–42 s | Coloca el emblema arriba. Haz entrar las dos líneas del nombre por lados opuestos, una en blanco y otra en rojo. Fija el mensaje y el enlace en medio segundo. Reserva unos dos segundos de lectura con movimiento tenue de fondo. |

## Cómo conseguir el acabado

- **Cámara.** Interpola entre posiciones, objetivo, giro y ancho visible. Para un tramo con progreso `u` de 0 a 1, usa `0.71 * (1 - cos(πu)) / 2 + 0.29 * u`. El componente lineal evita una parada completa en cada punto. Proyecta el puntero, los destellos y las sombras con la misma cámara que el producto.
- **Golpe.** En el panel, calcula `p = exp(-12 * Δt)` desde el último bombo real, con Δt en segundos. Reduce el ancho visible un 1,6 % multiplicado por `p`. Limita la vibración a cerca del 0,5 % del ancho y el balanceo a 0,16° en el pulso normal. Deja decaer el efecto en los silencios. Para un clic, expande un anillo durante 0,28 s con intensidad `exp(-9 * Δt)`.
- **Túnel.** Distribuye 72 aros a lo largo de un eje curvo con separación de 0,52 radios. Combina ondulaciones de 6 y 16 ciclos por vuelta con detalles de 53 y 110. Desfasa cada anillo por profundidad. Propaga el pulso con 32 ms de retardo por unidad de profundidad. Mezcla un 30 % de trazo nítido con un 70 % de muestras de movimiento en 13 ms. Reparte el halo en tres escalas y conserva un hilo luminoso bien definido.
- **Luz y legibilidad.** Usa cristal negro, metal estriado, contraluces rojos y reflejos blancos breves. Enfoca el elemento activo. Separa el polvo en profundidad y atenúalo delante de rótulos. Termina con viñeta, grano fino y separación cromática solo en desplazamientos rápidos. En un lienzo de 1080 × 1920 deja libres los 250 px inferiores para la interfaz móvil. Duplica este margen en 4K.
- **Prueba.** Revisa en tamaño de móvil el emblema antes de romperse, el valor de un mando durante el gesto, el paso del túnel al circuito y el último fotograma. Reproduce también esos cortes a velocidad normal. Si un reflejo tapa una letra, atenúalo localmente.

La referencia combina apertura, túnel y cierre a 2160 × 3840 con planos del instrumento y la placa a 1440 × 2560 ampliados a 4K. En nuevos renders, calcula cada escena a resolución de entrega cuando sea viable y señala cualquier reescalado.
