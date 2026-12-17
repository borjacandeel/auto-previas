# AutoPrevias — CONTEXTO COMPLETO PARA CONTINUAR EN OTRO CHAT

> Pega este archivo (o dile al nuevo chat que lo lea: `docs/traspaso/CONTEXTO-COMPLETO.md`) al empezar.
> Fecha del traspaso: **2026-12-17**. Versión publicada: **v6.7.2** (run 107).
> Fuentes de verdad dentro del repo: `CLAUDE.md` (reglas + memoria de decisiones §6), `progreso.md` (detalle técnico de cada sesión 1→87), `CHANGELOG.md`, `README.md`.
> Este documento **no contiene secretos**. Nunca los añadas.

---

## 0. LO PRIMERO QUE DEBE HACER EL NUEVO CHAT
1. Leer `CLAUDE.md` entero y `progreso.md` (al menos «Tareas Pendientes» y las sesiones 66→87 del final).
2. Cargar la skill **`respuestas-ultracortas`** y hablar SIEMPRE así (ver §1).
3. Montar el entorno de pruebas (§5): el contenedor es nuevo, no hay venvs.
4. No hacer nada de la lista «PENDIENTE SOLO SI LO PIDE» (§9) sin que el usuario lo pida.

---

## 1. Quién es el usuario y cómo hablarle
- Dueño: **Radical Records** (sello discográfico, Valencia). Soporte público: `radicalrecordsvlc@gmail.com`. Tienda: `payhip.com/RADICALRECVLC`.
- **Idioma: SIEMPRE castellano.**
- **Estilo: 3-4 palabras, frases simples, «ok» y similares.** Solo trabajar, NO narrar, NO resumir, NO avisos de progreso salvo que lo pida. Ante «¿hubo errores?» solo listar los errores, sin detalle. El detalle va a `progreso.md`/CHANGELOG, nunca al chat.
- En vídeos: sin avisos de progreso, **solo entregar el vídeo al acabar**.
- Le gusta que le pases **capturas** de las partes visuales (generadas offscreen con la app real, enviadas con `SendUserFile`).
- Quiere que vigiles el CI y **arregles los errores solo**.
- No tiene Windows para probar: cuando hay quejas de clientes de Windows, hay que deducir y arreglar a ciegas, con logs.

---

## 2. Qué es AutoPrevias
App de escritorio (Python 3 + **PySide6**, compilada con **Nuitka 4.2.2**) que, a partir de un tema musical, genera automáticamente una **previa** (preview) de 15 s–2 min con cortes, transiciones de vinilo, efectos, master y opcionalmente **vídeo** para redes. Instaladores: **macOS arm64 (DMG)** y **Windows x64 (Inno Setup)**.

### Ediciones (horneadas en el instalador con `src/_edition.py` → `BAKED_EDITION`)
| | Demo (gratis) | Basic | Plus |
|---|---|---|---|
| Precio | 0 € · 7 días por equipo | 3 m 22,45 € · 12 m 74,99 € | 3 m 44,95 € · 12 m 149,99 € |
| Payhip | (descarga directa) | 3 m `payhip.com/b/NVkaK` · 12 m `payhip.com/b/ZCn0b` | 3 m `payhip.com/b/mTjEL` · 12 m `payhip.com/b/kY8ZW` |
| Plantillas duración | 15 s, 30 s, 1 min, 2 min | 1 min, 2 min | 1 min, 2 min |
| Cortes | Bloqueados (los elige la app) | Sí («Corte 1, 2…», ▲▼, «✂ + Corte») | Sí |
| Efectos en la onda (Flanger, Filter Sweep ↗/↘, progresivos, suenan al play) | No | Sí | Sí |
| Export | MP3 128k | MP3 | MP3/WAV/FLAC/AIFF, master LUFS |
| Vídeo | No | Sí, con marca de agua | Sí, sin marca de agua, foto/logo propios |
| Variación de BPM en un clic | — | fija 3 % | Sin/Suave/Media/Marcada = 0/3/6/10 % |
| Arranque/FINAL (vinilo) | vinilo 1 s | vinilo 1 s | elegible |
| Firmar tema, lote, modo Estudio | — | parcial | Sí |
Enlaces y precios en **un único sitio: `src/links.py`** (`PRICES`, `*_URL`, `*_12M_URL`).

### Flujo de la app (rediseño v5)
Inicio → **② Tu previa** (onda, cortes, efectos, duración, cómo empieza/acaba, variación BPM) → **③ Exportar** (formatos, vídeo, firma/carátula). Modo **Estudio** (Ctrl/⌘+E). Cabecera con 🧰 Herramientas, ❓ Ayuda, 📁 Carpeta de previas (`~/Music/Previas`), ⚙ Licencia (temas Original/One Dark/Claro, rendimiento, recorrido). Recorrido de bienvenida solo la 1.ª vez (en Windows no se lanza solo). Al terminar de generar vuelve a ② con la previa cargada y notificación con logo que abre la carpeta.

### Código clave
- `src/main.py` (arranque, `--selftest`, licencia/demo al arrancar, winguard en Windows)
- `src/ui/app.py` (MainWindow, ResultPanel, ~6.000 líneas), `src/ui/v5_layout.py`, `wizard.py`, `studio.py`, `tour.py`, `player.py`, `fx_lane.py`, `fx_monitor.py`, `video_custom.py`, `activate.py`, `demo_dialog.py`, `waveform.py`, `theme5.py`, `anim.py`
- Motor: `src/engine/export.py`, `fx_events.py`, `effects.py`, `audio_io.py`, `video_neon.py`, `sign.py`
- Licencias: `src/licensing/license.py`, `device.py`, `demo.py`; Worker `worker/autoprevias-license.js`
- Otros: `src/config.py` (`VIDEO_ENABLED=True`, `get_edition`, `_get_baked_edition`), `src/updater_core.py`, `src/winguard.py`, `src/compat.py`, `src/ffmpeg_fetch.py`, `src/notifications.py`, `src/themes.py`, `src/i18n_en.py`, `src/perf.py`
- Manual: `scripts/manual/build_manual.py` (+ `capture.py`) → `docs/manual/AutoPrevias-Manual-{Basic,Plus}.pdf`
- CI: `.github/workflows/release.yml`

---

## 3. Reglas de seguridad (inviolables)
- Repo **`borjacandeel/auto-previas` es PÚBLICO** y debe seguir así (auto-update y descargas dependen de ello).
- **NUNCA** escribir tokens/claves/credenciales (GitHub, Cloudflare, Payhip product-secret-key, ADMIN_TOKEN, licencias de prueba) en código, configs, commits, logs, scripts ni en el chat. Nunca repetirlos.
- Si un token aparece expuesto → avisar al usuario para revocarlo.
- El usuario pegó tokens de Cloudflare en chats anteriores (2026-10-22 y 2026-11-26): no se guardaron; **debe revocarlos** (recordárselo solo si pregunta por seguridad).
- Rotación de product-secret-key de Payhip: el usuario decidió **ignorarla**; no insistir. ADMIN_TOKEN: mantener el actual; no insistir.
- Los PDF, vídeos y marketing **nunca mencionan GitHub ni Releases**: compra/descarga siempre en Payhip. Tampoco precios en PDF/vídeos.
- No poner el email personal del usuario en nada externo.

---

## 4. Ciclo de publicación obligatorio tras CADA cambio (CLAUDE.md §2)
1. Tests (`pytest tests`, ver §5).
2. Versión en `src/__version__.py`. PATCH bug, MINOR función, MAJOR solo con confirmación. **El MINOR no pasa de 9: tras x.9 va (x+1).0.**
3. `CHANGELOG.md` (español claro, Añadido/Cambiado/Corregido).
4. `README.md` (badge versión, historial, características, tabla de ediciones).
5. **Regenerar los 2 PDF** (`python scripts/manual/build_manual.py`, necesita Python ≥3.12) y revisarlos (`pdftoppm -r 55 -png`). `tests/test_manual_pdfs.py` falla si no son de la versión actual. Si hay función nueva: actualizar texto del manual, paso del recorrido (`build_steps`) y traducción EN.
6. `progreso.md` (sesión nueva con detalle) + `CLAUDE.md` §6 (decisiones del usuario).
7. Commit y push a **`main`** y a la rama **`claude/dazzling-tesla-28cppy`** (o la rama que indique la sesión nueva).
8. Lanzar CI con `workflow_dispatch` (no push de tags) — ver §6.
9. Verificar la Release: **15 archivos** (12 instaladores Basic/Plus/Demo × Mac/Windows con versión + alias estables, `SHA256SUMS.txt`, 2 PDF).
10. Avisar al usuario en 3-4 palabras.
- **Un tag publicado nunca se reutiliza.** Si el CI falla antes de publicar, se puede relanzar el mismo `tag_name` (el tag no existe aún).

---

## 5. Entorno de pruebas (contenedor nuevo: hay que montarlo)
- No hay `.venv`. En chats anteriores se usaban:
  - `/tmp/claude-0/pyside_venv` (**Python 3.11**, tests + selftest; creado con `uv` porque librosa/numba con 3.13 daban segfault).
  - `/tmp/claude-0/venv313` (**Python 3.13**, `build_manual.py` y kit de vídeos; `librosa<1`, `edge-tts`).
- Recrear: `uv venv -p 3.11 <ruta> && uv pip install -r requirements.txt -r requirements-dev.txt` (y otro 3.13 para el manual).
- Tests:
  `QT_QPA_PLATFORM=offscreen timeout 900 <venv>/bin/python -m pytest tests --deselect tests/test_structure.py -q -p no:cacheprovider`
  (usar `pytest tests`, no `pytest` a secas; `test_structure.py` falla solo en el contenedor; un «Aborted» al cerrar el intérprete es del entorno, vale la línea de resultados). Última cuenta: **499 passed**.
- Selftest como binario de cada edición (OBLIGATORIO antes del CI):
  `printf 'BAKED_EDITION = "%s"\n' plus > src/_edition.py; HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen python src/main.py --selftest; rm src/_edition.py` (repetir con basic y demo).
- Tests del Worker: `node --test worker/test_worker.mjs worker/test_worker_expiry.mjs`.
- Chromium ya instalado (`/opt/pw-browsers/chromium`), **no** ejecutar `playwright install`.
- No editar archivos mientras corre `build_manual.py`.

---

## 6. GitHub y CI
- El MCP de GitHub está retirado: **solo `gh api` REST** (nada de `gh pr`, `gh run`, `gh release`, GraphQL).
- Lanzar CI: `gh api -X POST repos/borjacandeel/auto-previas/actions/workflows/release.yml/dispatches -f ref=main -f "inputs[tag_name]=vX.Y.Z"`
- Ver runs: `gh api "repos/borjacandeel/auto-previas/actions/runs?per_page=3" --jq '.workflow_runs[]|"\(.id) \(.run_number) \(.status) \(.conclusion) \(.head_sha[0:7])"'`
- Jobs: `gh api repos/borjacandeel/auto-previas/actions/runs/<id>/jobs --jq '.jobs[]|"\(.id) \(.name) \(.conclusion)"'`; log: `gh api repos/borjacandeel/auto-previas/actions/jobs/<job>/logs`
- Reintentar fallidos (una vez): `gh api -X POST repos/borjacandeel/auto-previas/actions/runs/<id>/rerun-failed-jobs`
- Release: `gh api repos/borjacandeel/auto-previas/releases/tags/vX.Y.Z --jq '"\(.tag_name) \(.assets|length)"'` → 15.
- Antes de un run nuevo, cancelar los activos. `concurrency` activa en el workflow.
- Matriz: `edition: [basic, plus, demo]` × macOS (`macos-15`, `MACOSX_DEPLOYMENT_TARGET=12.0`; `macos-14` ya no arranca) y Windows (`windows-latest`), + job «Publicar GitHub Release» (ubuntu).
- **Fallo habitual:** en Windows los tests de UI a veces mueren con un cierre nativo de Qt (sin `FAILED`, solo «exit code 1» en mitad de un test) → es el runner sin audio: **un reintento** de los jobs fallidos. Si se repite, investigar.
- Programar una comprobación con `send_later` (~45 min) tras lanzar el CI.

---

## 7. Sistema de licencias (resumen; guía completa en `docs/traspaso/GUIA-MAESTRA-LICENCIAS.md`)
- **Payhip** vende y genera las claves (4 productos: Basic/Plus × 3/12 meses).
- **Cloudflare Worker `autoprevias-license`** (`https://autoprevias-license.radicalrecordsvlc.workers.dev`, URL en base64 en `license.py`), módulo principal `worker.js`, 8 bindings, KV `LICENSES`. Pregunta a `payhip.com/api/v2/license/verify` con la product-secret-key de cada producto.
- Acciones: `activate`, `verify` (al arrancar y cada 6 h), `deactivate`, `reset` (ADMIN_TOKEN), `demo`.
- **1 clave = 1 equipo** (device_id = SHA-256 del id de máquina); se libera a los 15 días sin verificar. Clave de otra edición → `wrong_edition`. Payhip caído → `unavailable` (nunca revoca). 14 días de gracia sin conexión.
- Licencias temporales desde la **1.ª activación** (`start:<hash>`). Producción: `DAYS_PLUS=90`, `DAYS_BASIC=90` (productos de siempre = 3 meses), `PAYHIP_PRODUCTS` con los de 12 meses (`days:365`), `LEGACY_BEFORE=2026-10-22T00:00:00Z` (compras anteriores = permanentes). `OWN_KEYS` existe pero **no se han creado** claves propias. `REQUIRE_DEVICE=1` opcional, no puesto.
- Demo: inicio en varios sitios firmados con HMAC + servidor (`demo:<device>`, desplegado y probado el 2026-11-26).
- Desplegar el Worker: panel de Cloudflare (pegar código, desactivar traducción de Chrome) o API con un token que dé el usuario (`PUT /accounts/<id>/workers/scripts/autoprevias-license/content` con `metadata` conservando bindings); nunca guardar el token.
- Soporte (liberar clave): `curl -s -X POST <worker> -H "Content-Type: application/json" -H "Authorization: Bearer $ADMIN_TOKEN" -d '{"action":"reset","license_key":"CLAVE"}'`.
- Cupones de cortesía de la discografía: Payhip 100 %, 1 uso, solo Plus (`RRDISCO-…`; 7 + 1 extra).

---

## 8. Historial de versiones (resumen; detalle en CHANGELOG y progreso)
- v3.2.0 licencia 1 equipo · v3.3 vídeo Neón · v3.5 vídeo en Basic con marca · v3.5.1 licencias por edición · v3.6–3.7 vídeo personalizable y panel fácil · v3.8 rendimiento · v3.9 recorrido de bienvenida
- v4.0.0 cortes ordenables, efectos arrastrables en la onda, firmar tema, notificaciones (la 3.10/3.11 nunca existieron) · v4.1.0 arranque/FINAL visibles
- v5.0.0 rediseño (asistente, Estudio, deshacer, atajos) · v5.1 «▶ Oír» · v5.2 «✂ + Corte», 3 formatos de vídeo, icono RR · v5.3 temas, animaciones 60 fps, Finder · v5.3.1 firma en ventana, notificación Mac · v5.3.2 **lanzamiento público** en Payhip
- v6.0.1 **licencias 3/12 meses** (la 6.0.0 no existe) · v6.0.2 se quita «Vigilar carpeta» · v6.0.3 certificados Windows (`assets/cacert.pem`) · v6.0.4 revisión Windows/macOS
- v6.1.0 logo propio en vídeo, nada de movimiento lateral · v6.2.0 sin pantalla de destinos, sin 15/30 s en Basic/Plus, carpeta `~/Music/Previas`
- v6.3.0 **AutoPrevias Demo** · v6.3.1 Demo separada (`AutoPreviasDEMO`)
- v6.4.0 vídeos retirados (quejas), flanger nativo, sin recorrido automático en Windows
- v6.5.0 **vídeos de vuelta** con tarjeta sencilla, variación BPM en un clic, arranque seguro Windows (`winguard`), CI en `macos-15` · v6.5.1 FFmpeg en Windows (copia en CI + descarga de respaldo) · v6.5.2 WinError 6 (DEVNULL), una sola foto con fondo desenfocado
- v6.6.0 efectos se oyen al play (sin «▶ Oír»), efectos progresivos
- v6.7.0 Demo con 4 plantillas (15/30/60/120 s) · v6.7.1 sonido en Windows (modo seguro ya no apaga audio; reinicio por versión; arranque bueno a los 15 s)
- **v6.7.2 (actual, run 107)**: cada edición se actualiza con SU instalador (la Demo bajaba Basic) + reparación de WAV robusta.

---

## 9. PENDIENTES
### Del usuario (recordar solo si viene al caso)
- ~~Probar en Windows real el audio y la actualización de la Demo~~ **HECHO (2026-12-17, OK).**
- Usuarios de la Demo que instalaron Basic por error: reinstalar la Demo.
- Revocar tokens de Cloudflare compartidos.
- Hacer públicos los productos de 12 meses si aún no lo están; compra de prueba por edición.
- Quitar «Vigilar carpeta» de la ficha de Payhip del Plus.
- Clientes de Windows con cierres: pedir `%LOCALAPPDATA%\AutoPrevias\crash.log`, `startup.log`, `startup_state.json` y `%TEMP%\autoprevias_ssl.log`.
- Nota de voz de WhatsApp (2026-11-13) con más peticiones de clientes: nunca transcrita; pedírsela en texto.

### PENDIENTE SOLO SI LO PIDE (no hacer por iniciativa propia)
- **Estética «Carbón Neón»** (elegida 2026-11-30): negro puro, bordes rojo oscuro, **bordes más redondeados (×1,6) en botones y tarjetas**, mismos colores Radical, sin mover nada. Detalle de anclas en `progreso.md`.
- **Vídeo propio en bucle** (meter un vídeo hecho y repetirlo con cortes variados hasta la duración de la previa).
- **Arranque más rápido con importaciones perezosas** (se estimó ~40-50 % menos; se le preguntó y no respondió).
- `REQUIRE_DEVICE=1` en el Worker, claves propias `OWN_KEYS`, licencias Basic+Plus en un mismo equipo, firma de macOS con entitlements.
- Opcionales: miniaturas en Recientes, carril de tempo en Estudio.
- PDF de la guía de licencias con capturas (se le ofreció; pidió la versión en .md, ya entregada).

### Preguntas que hizo y respuestas dadas (para no repetir)
- «¿Migrar a Rust?» → No merece la pena: el trabajo pesado ya va en C/C++ (numpy, librosa, pedalboard, Rubber Band, FFmpeg, Qt); reescribir costaría meses y la mejora real sería sobre todo el arranque. Mejor optimizar el arranque con importaciones perezosas.
- «¿Arranque más rápido en cuánto %?» → ~40-50 % con importaciones perezosas (sin hacer).

---

## 10. Reglas técnicas aprendidas (no repetir errores)
- Nuitka fijado en **4.2.2** (la 4.3 crashea en Mac). No importar `certifi` (segfault compilado; usar `assets/cacert.pem`).
- Toda petición HTTP lleva **User-Agent propio** (Cloudflare error 1010).
- Nuitka no copia `.exe` de `--include-data-dir`: FFmpeg se copia a mano en el CI y se comprueba; el selftest falla si falta; `ffmpeg_fetch` lo descarga si aun así falta.
- Windows: app sin consola → todo `subprocess` con `stdin/stdout/stderr` (DEVNULL en `compat.py`) y sin ventana negra; `explorer /select,` como cadena; Windows no borra archivos abiertos (`setSource(QUrl())` antes de borrar); un `QThread` en marcha nunca se destruye.
- `winguard`: el modo seguro nunca apaga el audio; se reinicia por versión; arranque bueno a los 15 s.
- Nada pesado en el hilo de la interfaz.
- PySide6: `clicked.connect(f)` pasa `checked` → usar `_checked=False` o `lambda _=False: …` (test AST lo vigila).
- pyqtgraph: un ítem sobre una región movible debe aceptar drags en su `hoverEvent`.
- Iconos: se generan en CI con `generate_icons.py`.
- UI nueva: usar colores de la paleta original (los temas la transforman); probar a tamaño mínimo de ventana.
- Tests de UI usan reproductor falso (`tests/conftest.py`); tests de arrastre en proceso aparte.
- Vídeo: la imagen nunca se mueve en horizontal (solo empuje/zoom centrado). Una sola foto, fondo desenfocado si no encaja.
- Cada edición se actualiza solo con su instalador (`updater_core.installer_asset_name`).
- Tests con audio aleatorio: **siempre con semilla fija** (el fallo de v6.7.2 fue un test aleatorio).
- Si el hook de Stop pide commit+push y el usuario dijo «no subir», commit en rama local `pendiente/...` sin push.

---

## 11. Marketing y vídeos
- Reglas de oro: `marketing/videos/REGLAS-DE-ORO.md` (gancho 2-3 s, ≤50 s, sin hablar de BPM, visor grande, puntero que provoca cambios reales, revisar fotogramas, solo Payhip, un vídeo cada vez).
- Kit: `marketing/videos/kit` (`build.py <id>`, ~4 min c/u). Specs en `marketing/videos/specs/` (n01–n06, p01–p03, t01, v01–v11). Voces de España: **Álvaro** (`edge:es-ES-AlvaroNeural`) y **Ximena** (`edge:es-ES-XimenaNeural`) vía edge-tts (licencia: lo decidirá el usuario).
- Último vídeo: `n06_demo_gratis.py` (Demo gratis → Basic → Plus → cierre, con voz de Ximena, ~43 s, incluye las 4 plantillas). Los MP4 no se suben al repo.
- Otros entregables previos: ficha de producto (`marketing/FICHA-PRODUCTO.md`), textos de Payhip, portadas 1600×1600, 8 capturas 1920×1080, `AutoPrevias-Motor-Explicado.txt`.

---

## 12. Lo último que se hizo en este chat (2026-11-30 → 2026-12-17)
1. v6.7.2 (bug Demo→Basic al actualizar): arreglado, CI falló en Demo por un test aleatorio de WAV → arreglado (`audio_io.py` comprueba que el chunk siguiente quepa; test con semilla + test nuevo) → relanzado → Windows Basic/Plus reintentados por cierre nativo de Qt → **publicada (run 107, 15 archivos)**.
2. Entregado **prompt para agente** sobre el sistema de licencias: `docs/traspaso/PROMPT-sistema-licencias.md`.
3. Entregada **guía maestra de licencias en .md**: `docs/traspaso/GUIA-MAESTRA-LICENCIAS.md` (sin capturas reales de Cloudflare/Payhip, solo esquemas).
4. Este documento de traspaso: `docs/traspaso/CONTEXTO-COMPLETO.md`.

No hay ningún trabajo a medio hacer ni comprobaciones programadas pendientes.
