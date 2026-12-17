# PROMPT PARA EL AGENTE — Sistema de licencias Payhip + Cloudflare Worker (modelo AutoPrevias)

> Copia todo lo que hay debajo de la línea y pégalo como primer mensaje al agente. Sustituye lo que va entre `<…>`.

---

## Contexto

Soy el desarrollador de **<NOMBRE_DEL_PROGRAMA>** (<qué hace, p. ej. «plugin VST3/AU de audio en C++/JUCE», «app de escritorio en Python/PySide6», «app Electron»…). El programa ya funciona. Quiero **añadirle un sistema de licencias de pago desde cero**, con la misma arquitectura que ya usé con éxito en otro producto mío, **AutoPrevias** (app de escritorio en Python, vendida en Payhip, con licencias validadas por un Cloudflare Worker).

El código de referencia de AutoPrevias es **público** y puedes leerlo para copiar la idea (no el producto):
- Worker: https://github.com/borjacandeel/auto-previas/blob/main/worker/autoprevias-license.js
- Guía de despliegue del Worker: https://github.com/borjacandeel/auto-previas/blob/main/worker/README.md y `worker/LANZAMIENTO.md`
- Tests del Worker: `worker/test_worker.mjs`, `worker/test_worker_expiry.mjs`, `worker/smoke_test.sh`
- Cliente (app): `src/licensing/license.py`, `src/licensing/device.py`, `src/licensing/demo.py`, `src/links.py`, pantalla `src/ui/activate.py`
- Arranque: `src/main.py` (`_check_license_on_startup`, `_start_background_reverify`)

Datos de mi caso nuevo:
- Lenguaje / framework del programa: **<…>**
- Sistemas: **<macOS arm64 / Windows x64 / …>**
- Ediciones: **<p. ej. Basic y Plus, o una sola>**
- Duración: **<permanente / 3 meses / 12 meses / varias>**
- ¿Demo gratuita?: **<sí, N días / no>**
- Tienda: **Payhip** (`payhip.com/<MI_TIENDA>`); productos: **<enlaces si ya existen>**
- Cuenta de Cloudflare: **plan gratuito** (tengo cuenta / la tengo que crear)

## Lo que quiero (misma dinámica que AutoPrevias)

### 1. Arquitectura (3 piezas)
```
Cliente compra en Payhip ──► Payhip genera la CLAVE de licencia y se la manda por email
                                          │
Programa (cliente) ── POST JSON ──► Cloudflare Worker ── GET /api/v2/license/verify ──► Payhip
                                          │
                                    Cloudflare KV (equipo ↔ clave, fechas)
```
- **Payhip** vende y emite las claves (opción «License keys» del producto). Cada producto tiene su **product-secret-key** (en los ajustes de licencias del producto). La API es:
  `GET https://payhip.com/api/v2/license/verify?license_key=<CLAVE>` con cabecera `product-secret-key: <SECRET>` → JSON con `data.enabled` (true/false), `data.date` (fecha de compra)…
- **Cloudflare Worker** = el único que conoce las product-secret-key (guardadas como *Secrets*, nunca en el código). El programa **nunca** habla con Payhip directamente.
- **Cloudflare KV** (namespace con binding `LICENSES`) guarda solo hashes y fechas.

### 2. Reglas del Worker (copiar el comportamiento de AutoPrevias)
- Petición `POST` JSON: `{ action, license_key, device_id, platform, app_edition }`.
- Acciones:
  - `activate`: comprueba la clave con Payhip; si no está ligada a ningún equipo, la liga a este. Si está en **otro** equipo → `in_use`.
  - `verify`: igual y renueva `last_seen` (la app la llama al arrancar y cada 6 h, en segundo plano, sin volver a pedir la clave).
  - `deactivate`: libera el hueco (botón «Desactivar licencia» en la app).
  - `reset`: solo administrador, con cabecera `Authorization: Bearer <ADMIN_TOKEN>` (comparación en tiempo constante).
  - `demo` (si hay demo): guarda `demo:<device>` con la fecha del primer arranque y devuelve `{start, expires_at, expired}`; no se reinicia al reinstalar.
- **Una licencia = un equipo.** Un equipo que lleva más de `STALE_DAYS` (15) sin verificar pierde el hueco automáticamente.
- **Edición:** si la clave es de otra edición que el instalador (`app_edition`), responder `wrong_edition` **sin** ligarla.
- **Payhip caído ≠ clave inválida:** si Payhip responde 5xx/429/401/403 o falla la red → `unavailable` (503). Solo 400/404/422 o `enabled:false` = `invalid`. Nunca revocar una licencia buena por una caída.
- **Licencias temporales:** la duración cuenta desde la **1.ª activación** (`start:<sha256(clave)>` en KV) y **no** se reinicia al desactivar/reactivar. Variables: `PAYHIP_PRODUCTS` = JSON `[{"secret":"…","edition":"plus","days":365}, …]` (un producto de Payhip por edición y duración; `days` admite decimales para pruebas: 1/1440 = 1 minuto), `DAYS_PLUS/DAYS_BASIC`, `LEGACY_BEFORE` (compras anteriores a esa fecha = permanentes), `OWN_KEYS` (claves propias permanentes `CLAVE:edicion,…`). Sin cobros automáticos: al caducar, el cliente compra otra.
- Varias product-secret-key por edición separadas por comas (producto antiguo + nuevo).
- `REQUIRE_DEVICE=1` para rechazar versiones antiguas sin identificador de equipo.
- **Privacidad:** en KV solo SHA-256 de la clave, hash del equipo, plataforma y fechas. Nunca la clave en claro ni el email.
- **Cuotas del plan gratuito** (Workers 100.000 peticiones/día, KV 1.000 escrituras/día): escribir en KV solo al ligar/cambiar de equipo o como mucho cada 12 h por licencia; si falla la escritura y el equipo ya era el dueño, no bloquear.
- Respuestas siempre JSON: `{success:true, edition, expires_at?}` o `{success:false, code, error}` con `code ∈ invalid | unavailable | wrong_edition | expired | in_use | not_owner | update_required | bad_request | unauthorized`.

### 3. Reglas del cliente (el programa)
- **Identificador de equipo** anónimo: SHA-256 de `"<prefijo>:v1:" + id de máquina` (macOS `IOPlatformUUID` vía `ioreg`; Windows `HKLM\SOFTWARE\Microsoft\Cryptography\MachineGuid`; Linux `/etc/machine-id`; último recurso: UUID aleatorio guardado en disco).
- Pantalla de activación: campo de clave + botones «Comprar» (enlaces de Payhip por edición y duración, en un único archivo de enlaces/precios).
- Tras activar, guardar en local (`Application Support/<App>` en Mac, `%APPDATA%\<App>` en Windows) un JSON con: hash de la clave, clave **ofuscada con XOR ligada al equipo** (para poder reverificar sin pedirla; copiar el archivo a otro PC no sirve), `device`, `edition`, `verified_at`, `last_check`, `expires_at`. Escritura atómica (archivo temporal + rename).
- Al arrancar: comprobación **sin red** (instantánea) → si todo bien, abrir; y en un hilo en segundo plano `verify` (al arrancar y cada 6 h).
- **Periodo de gracia sin conexión:** 14 días desde la última verificación correcta.
- Negativa explícita del servidor (`in_use`, `invalid`, `wrong_edition`) → marcar como revocada y bloquear en el siguiente arranque. `expired` → menú «Tu licencia ha caducado» con botones de renovar (3/12 meses y precios). Errores de red → reintentar luego, nunca revocar.
- En ⚙ Licencia: edición, «Caduca el … (quedan X días)», «Renovar», «Desactivar licencia». Aviso diario cuando quedan ≤7 días.
- Mensajes claros y distintos para: sin conexión, DNS/VPN, certificados, servicio no disponible, clave de otra edición, en uso en otro equipo.
- URL del Worker no en texto plano (por ejemplo, en base64) — solo frena curiosos.
- Edición horneada en el instalador (un instalador por edición) y el **auto-actualizador baja siempre el instalador de SU edición**.

### 4. Lecciones aprendidas (no repetir errores)
- **Cloudflare bloquea el User-Agent por defecto** de librerías HTTP (403, error 1010): toda petición del programa y del Worker lleva un `User-Agent` propio.
- **Windows sin certificados raíz al día:** si falla el certificado, reintentar con un bundle `cacert.pem` incluido en la app (en AutoPrevias con Python/Nuitka no se importa `certifi` porque crashea compilado; se copia solo su `.pem`). Guardar el motivo del fallo en un log en `%TEMP%`.
- KV es de **consistencia eventual** (~60 s): dos activaciones simultáneas en sitios distintos podrían colarse. Aceptable; si importa, usar Durable Objects.
- El sistema frena el reparto de claves, no el crackeo del binario. No perder tiempo en ofuscación extrema.
- **Nunca** escribir secrets (product-secret-key, ADMIN_TOKEN, tokens de Cloudflare) en el código, el repositorio, logs, commits ni chat. Van como *Secrets* en Cloudflare → Worker → Settings → Variables and Secrets.
- Al pegar código en el panel de Cloudflare: **desactivar la traducción automática del navegador** (rompe el código).
- Probar antes de vender: compra de prueba con cupón 100 % en Payhip, activar, comprobar «1 uso» en Payhip, probar en otro equipo (`in_use`), desactivar, reactivar, y una clave de prueba de 1 minuto (`days: 0.000694`) para ver la caducidad.

### 5. Qué tienes que entregarme (en este orden, paso a paso, esperando mi OK en lo que tenga que hacer yo)
1. Plan corto adaptado a mi lenguaje/plataforma.
2. **Worker** completo (`worker/<app>-license.js`) con las reglas del punto 2, sin ningún secret dentro.
3. **Tests del Worker** con `node --test` (mock de `fetch` a Payhip y KV en memoria) cubriendo: válida, inválida, Payhip caído, otra edición, en uso, equipo inactivo >15 días, desactivar, reset con y sin token, caducidad desde la 1.ª activación, legacy, claves propias, demo.
4. **Guía para mí, para tontos, con clics exactos:**
   - Payhip: crear producto(s), activar «License keys», dónde copiar la product-secret-key, cupón 100 % de prueba.
   - Cloudflare: crear cuenta, Workers & Pages → Create Worker, pegar código, Deploy; KV → crear namespace y binding `LICENSES`; Settings → Variables and Secrets (lista exacta de cada nombre, tipo Secret/Text y valor de ejemplo); URL `https://<worker>.<cuenta>.workers.dev`.
   - Cómo generar `ADMIN_TOKEN` (`openssl rand -hex 32`) y guardarlo en un gestor de contraseñas.
5. **Cliente** en mi lenguaje: módulo de licencia (equipo, petición, guardado local, estados VALID / GRACE / EXPIRED / UNLICENSED / REVOKED / TERM_ENDED, reverificación en segundo plano, desactivar), pantalla de activación, menú de caducada, ajustes de licencia y enganche en el arranque.
6. **Script de prueba en vivo** (`smoke_test.sh` con `curl`) contra el Worker desplegado, que deje la clave libre al terminar.
7. Comando de soporte para liberar la licencia de un cliente:
   `curl -s -X POST https://<worker-url> -H "Content-Type: application/json" -H "Authorization: Bearer $ADMIN_TOKEN" -d '{"action":"reset","license_key":"CLAVE"}'`
8. Checklist del día de lanzamiento (productos públicos, compra de prueba, `REQUIRE_DEVICE=1` cuando todos tengan la versión nueva).

Háblame en castellano, con pasos simples. No me pidas que pegue secrets en el chat: dime dónde ponerlos.
