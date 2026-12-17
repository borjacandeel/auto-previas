# Guía maestra: sistema de licencias con Payhip y Cloudflare

**Basada en AutoPrevias (Radical Records). Explica cómo hacerlo desde cero con cualquier programa: app de escritorio, plugin de audio, Electron u otro.**

> Esta guía no contiene ninguna clave real. Donde ponga `<...>` va tu propio valor. Los secretos (product-secret-key de Payhip, ADMIN_TOKEN, tokens de Cloudflare) **nunca** se escriben en el código, el repositorio, los logs ni el chat.

---

## Índice
1. [Qué se quiere conseguir](#1-qué-se-quiere-conseguir)
2. [Cómo está montado (visión general)](#2-cómo-está-montado-visión-general)
3. [Conceptos básicos](#3-conceptos-básicos)
4. [Paso 1 — Payhip: productos y claves](#4-paso-1--payhip-productos-y-claves)
5. [Paso 2 — Cloudflare: cuenta, Worker y KV](#5-paso-2--cloudflare-cuenta-worker-y-kv)
6. [Paso 3 — El código del Worker, explicado](#6-paso-3--el-código-del-worker-explicado)
7. [Paso 4 — Variables y secretos del Worker](#7-paso-4--variables-y-secretos-del-worker)
8. [Paso 5 — El programa (cliente)](#8-paso-5--el-programa-cliente)
9. [Paso 6 — Licencias temporales (3 y 12 meses)](#9-paso-6--licencias-temporales-3-y-12-meses)
10. [Paso 7 — Demo gratuita](#10-paso-7--demo-gratuita)
11. [Paso 8 — Ediciones (Basic / Plus / Demo) y actualizaciones](#11-paso-8--ediciones-basic--plus--demo-y-actualizaciones)
12. [Paso 9 — Pruebas](#12-paso-9--pruebas)
13. [Paso 10 — Día del lanzamiento](#13-paso-10--día-del-lanzamiento)
14. [Soporte al cliente](#14-soporte-al-cliente)
15. [Errores que ya cometimos (no repetir)](#15-errores-que-ya-cometimos-no-repetir)
16. [Costes y límites](#16-costes-y-límites)
17. [Prompt para darle a otra IA](#17-prompt-para-darle-a-otra-ia)
18. [Enlaces](#18-enlaces)

---

## 1. Qué se quiere conseguir

Tienes un programa ya hecho y quieres venderlo:

- El cliente **compra en Payhip** y recibe por email una **clave de licencia**.
- Abre el programa, pega la clave y queda **activado**.
- **Una clave = un equipo.** Si la pasa a un amigo, en el otro equipo sale «Esta licencia ya está activada en otro equipo».
- Puede **desactivar** la licencia para usarla en un equipo nuevo.
- La licencia puede ser **permanente o temporal** (3 o 12 meses).
- Si Payhip o Internet fallan, **nunca** se bloquea a un cliente que pagó (14 días de margen sin conexión).
- Todo **gratis** (plan gratuito de Cloudflare) y **sin servidor propio**.

---

## 2. Cómo está montado (visión general)

```
┌────────────┐   compra    ┌──────────┐   email con CLAVE
│  Cliente   │ ──────────► │  Payhip  │ ─────────────────► cliente
└────────────┘             └──────────┘
                                 ▲
                                 │ GET /api/v2/license/verify
                                 │ cabecera product-secret-key (secreto)
┌────────────┐  POST JSON  ┌─────┴──────────────┐      ┌──────────────────┐
│ Programa   │ ──────────► │ Cloudflare Worker  │ ◄──► │ Cloudflare KV    │
│ (tu app)   │ ◄────────── │ (el «portero»)     │      │ clave ↔ equipo   │
└────────────┘  respuesta  └────────────────────┘      └──────────────────┘
```

**Las tres piezas:**

| Pieza | Qué hace | Qué sabe |
|---|---|---|
| **Payhip** | Vende, cobra y genera las claves. | Quién compró y si la clave está activa o reembolsada. |
| **Cloudflare Worker** | Recibe la clave desde el programa, pregunta a Payhip y decide. | Las product-secret-key (como secretos). |
| **Cloudflare KV** | Base de datos clave → equipo. | Solo hashes y fechas. Nunca la clave ni el email. |
| **Tu programa** | Pide la clave, la manda al Worker y guarda el resultado. | La URL del Worker. **Nunca** los secretos de Payhip. |

**¿Por qué no habla el programa con Payhip directamente?** Porque para preguntar a Payhip hace falta la product-secret-key. Si va dentro del programa, cualquiera la saca. El Worker es el intermediario que la guarda.

---

## 3. Conceptos básicos

- **Clave de licencia:** el código que Payhip manda al comprador (por ejemplo `ABCDE-12345-FGHIJ-67890`).
- **product-secret-key:** contraseña de cada producto de Payhip para preguntar por sus claves. **Secreta.**
- **Worker:** un trozo de JavaScript que Cloudflare ejecuta en su red cuando alguien llama a una URL (`https://<nombre>.<tu-cuenta>.workers.dev`).
- **KV:** almacén clave-valor de Cloudflare. Es como un diccionario en la nube.
- **Binding:** el «cable» que conecta el Worker con el KV (el Worker lo ve como `env.LICENSES`).
- **Secret / Variable:** valores que el Worker lee como `env.NOMBRE`. Los *Secret* no se pueden volver a ver tras guardarlos.
- **device_id:** huella anónima del equipo (un hash SHA-256), para la regla «una clave = un equipo».
- **Edición:** variante del producto (Basic, Plus, Demo). Cada una tiene su producto en Payhip y su instalador.

---

## 4. Paso 1 — Payhip: productos y claves

### 4.1 Crear la cuenta y la tienda
1. Entra en https://payhip.com y crea una cuenta.
2. Configura el cobro (Stripe y/o PayPal) en **Settings → Payment**.
3. Tu tienda queda en `https://payhip.com/<TU_TIENDA>` (AutoPrevias: `payhip.com/RADICALRECVLC`).

### 4.2 Crear un producto por edición y duración
En AutoPrevias hay **4 productos**:

| Producto | Duración | Enlace (ejemplo real) |
|---|---|---|
| AutoPrevias Plus | 3 meses | `payhip.com/b/mTjEL` |
| AutoPrevias Plus | 12 meses | `payhip.com/b/kY8ZW` |
| AutoPrevias Basic | 3 meses | `payhip.com/b/NVkaK` |
| AutoPrevias Basic | 12 meses | `payhip.com/b/ZCn0b` |

Para cada uno: **Products → Add new product → Digital product** → título, precio, portada (1600×1600), descripción y el archivo o enlace de descarga.

> **Truco:** el «archivo» del producto puede ser un PDF con los enlaces de descarga de los instaladores. Así actualizas la app sin tocar Payhip.

### 4.3 Activar las claves de licencia
En la edición del producto: **License keys → Enable software license keys**. Payhip generará una clave única en cada venta y la incluirá en el email de compra.

### 4.4 Copiar la product-secret-key
En el mismo apartado de licencias del producto aparece la **product secret key**. Cópiala **directamente a Cloudflare** (paso 7). No la pegues en ningún chat, documento ni repositorio.

> Si alguna vez se filtra, la solución es **rotarla** (crear otra en Payhip y cambiarla en Cloudflare).

### 4.5 La API de Payhip que usamos
```
GET https://payhip.com/api/v2/license/verify?license_key=<CLAVE>
Cabecera: product-secret-key: <SECRET_DEL_PRODUCTO>
```
Respuesta si es buena:
```json
{ "data": { "enabled": true, "date": "2026-10-25T12:00:00Z", "license_key": "...", ... } }
```
- `enabled: true` → clave válida y no reembolsada.
- Si la clave no es de ese producto: error 400/404/422.
- Una clave se pregunta a **cada** producto hasta encontrar el suyo; así se sabe la edición y la duración.

### 4.6 Cupones para pruebas y regalos
**Coupons → Create coupon** → 100 % de descuento, 1 uso, limitado a un producto. Sirve para:
- Hacer una **compra de prueba** real sin pagar.
- Regalar licencias (en AutoPrevias: cupones `RRDISCO-…` para la discográfica).

---

## 5. Paso 2 — Cloudflare: cuenta, Worker y KV

### 5.1 Cuenta
1. https://dash.cloudflare.com/sign-up → crea la cuenta (plan **Free**).
2. En el panel, menú izquierdo: **Workers & Pages**. La primera vez te pide elegir un subdominio: `<tu-cuenta>.workers.dev`.

### 5.2 Crear el Worker
1. **Workers & Pages → Create → Create Worker**.
2. Nombre: `<app>-license` (AutoPrevias: `autoprevias-license`).
3. **Deploy** (con el código de ejemplo; luego se cambia).
4. URL resultante: `https://<app>-license.<tu-cuenta>.workers.dev`. **Esta URL va dentro de tu programa y no debe cambiar nunca.**

### 5.3 Crear el KV
1. **Workers & Pages → KV (Storage & Databases → KV) → Create a namespace** → nombre `<app>-licenses`.
2. Vuelve al Worker → **Settings → Bindings → Add → KV namespace**:
   - Variable name: `LICENSES`
   - KV namespace: `<app>-licenses`
3. **Deploy**.

### 5.4 Pegar el código
1. Worker → **Edit code**.
2. Borra todo y pega el código del Worker (sección 6).
3. **Deploy**.

> ⚠️ **Desactiva la traducción automática del navegador** antes de pegar código. Chrome «traduce» el código y lo rompe.

### 5.5 Alternativa por terminal (wrangler)
```bash
npm install -g wrangler
wrangler login
wrangler kv namespace create LICENSES          # apunta el id
wrangler secret put PAYHIP_SECRET_PLUS          # te lo pide sin mostrarlo
wrangler deploy
```
`wrangler.toml` mínimo:
```toml
name = "<app>-license"
main = "worker/<app>-license.js"
compatibility_date = "2026-01-01"

[[kv_namespaces]]
binding = "LICENSES"
id = "<ID_DEL_NAMESPACE>"
```

---

## 6. Paso 3 — El código del Worker, explicado

Código real de AutoPrevias (público): https://github.com/borjacandeel/auto-previas/blob/main/worker/autoprevias-license.js

### 6.1 Contrato
**Petición** (POST JSON):
```json
{ "action": "activate", "license_key": "ABCDE-12345", "device_id": "<64 hex>", "platform": "darwin", "app_edition": "plus" }
```
**Acciones:**

| Acción | La llama… | Qué hace |
|---|---|---|
| `activate` | la app al pegar la clave | Pregunta a Payhip; si la clave está libre, la liga a este equipo. Si es de otro → `in_use`. |
| `verify` | la app al arrancar y cada 6 h | Igual y actualiza «última vez visto». |
| `deactivate` | botón «Desactivar licencia» | Libera la clave de este equipo. |
| `reset` | solo tú (soporte) | Libera una clave a la fuerza. Necesita `Authorization: Bearer <ADMIN_TOKEN>`. |
| `demo` | la edición Demo | Guarda el primer arranque del equipo y devuelve cuándo caduca. |

**Respuestas** (siempre JSON):
```json
{ "success": true, "edition": "plus", "expires_at": 1798761600000 }
{ "success": false, "code": "in_use", "error": "Esta licencia ya está activada en otro equipo" }
```
Códigos: `invalid`, `unavailable`, `wrong_edition`, `expired`, `in_use`, `not_owner`, `update_required`, `bad_request`, `unauthorized`.

### 6.2 Flujo interno de `activate` / `verify`
```
1. ¿Formato de clave válido?            no → invalid
2. ¿Es una clave propia (OWN_KEYS)?     sí → edición, permanente
3. Preguntar a Payhip producto a producto
      encontrada y enabled → edición + días + fecha de compra
      Payhip caído (5xx, 429, 401, 403, red) → unavailable (503)   ← NUNCA "invalid"
      nadie la reconoce → invalid
4. ¿La edición coincide con el instalador (app_edition)?  no → wrong_edition (sin ligarla)
5. ¿Trae device_id?   no → si REQUIRE_DEVICE=1 → update_required
6. Licencia temporal: start:<hash> en KV (1.ª activación)
      ya pasó la fecha → expired
7. Mirar lic:<hash> en KV
      libre, mía, o del otro equipo pero >15 días sin verse → ligar/renovar → success
      de otro equipo activo → in_use
```

### 6.3 Lo que se guarda en KV
```
lic:<sha256(clave)>   → {"device":"<hash equipo>","edition":"plus","platform":"darwin","activated_at":..., "last_seen":...}
start:<sha256(clave)> → {"at": <ms 1.ª activación>, "days": 90}
demo:<device_id>      → {"start": <ms 1.er arranque>}
```
Nunca la clave en claro, nunca el email.

### 6.4 Esqueleto mínimo del Worker (para empezar)
```js
const json = (o, s = 200) => new Response(JSON.stringify(o), {
  status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
const fail = (code, error, s = 200) => json({ success: false, code, error }, s);

async function sha256(t) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
}

async function payhip(key, env) {
  const products = [["plus", env.PAYHIP_SECRET_PLUS], ["basic", env.PAYHIP_SECRET_BASIC]];
  let unavailable = false;
  for (const [edition, secret] of products) {
    if (!secret) continue;
    try {
      const r = await fetch("https://payhip.com/api/v2/license/verify?license_key=" + encodeURIComponent(key),
        { headers: { "product-secret-key": secret, "User-Agent": "MiApp-License-Worker/1.0" } });
      if (!r.ok) { if (![400, 404, 422].includes(r.status)) unavailable = true; continue; }
      const b = await r.json();
      if (b?.data?.enabled === true) return { edition };
    } catch { unavailable = true; }
  }
  return { edition: null, unavailable };
}

export default {
  async fetch(req, env) {
    if (req.method !== "POST") return fail("bad_request", "Método no permitido", 405);
    const body = await req.json().catch(() => ({}));
    const action = body.action || "activate";
    const key = String(body.license_key || "").trim().toUpperCase();
    const device = String(body.device_id || "").toLowerCase();
    const kvKey = "lic:" + await sha256(key);

    if (action === "reset") {
      if (req.headers.get("Authorization") !== "Bearer " + env.ADMIN_TOKEN) return fail("unauthorized", "No autorizado", 401);
      await env.LICENSES.delete(kvKey); return json({ success: true });
    }
    const { edition, unavailable } = await payhip(key, env);
    if (!edition) return unavailable ? fail("unavailable", "Inténtalo más tarde", 503) : fail("invalid", "Clave no válida");

    const bound = await env.LICENSES.get(kvKey, "json");
    const mine = bound && bound.device === device;
    if (action === "deactivate") {
      if (!bound || mine) { if (bound) await env.LICENSES.delete(kvKey); return json({ success: true }); }
      return fail("not_owner", "Activa en otro equipo");
    }
    const stale = bound && !mine && Date.now() - bound.last_seen > 15 * 86400000;
    if (!bound || mine || stale) {
      await env.LICENSES.put(kvKey, JSON.stringify({ device, edition, last_seen: Date.now() }));
      return json({ success: true, edition });
    }
    return fail("in_use", "Esta licencia ya está activada en otro equipo");
  },
};
```
> El esqueleto sirve para entenderlo. **Para producción usa el Worker completo de AutoPrevias** (comparación en tiempo constante del token, cuotas de KV, caducidad, legacy, demo, edición…).

---

## 7. Paso 4 — Variables y secretos del Worker

Worker → **Settings → Variables and Secrets → Add**.

| Nombre | Tipo | Obligatorio | Ejemplo / valor | Para qué |
|---|---|---|---|---|
| `LICENSES` | Binding KV | Sí | namespace `<app>-licenses` | Guardar clave ↔ equipo |
| `PAYHIP_SECRET_PLUS` | Secret | Sí | product-secret-key del Plus (varias separadas por comas) | Preguntar a Payhip |
| `PAYHIP_SECRET_BASIC` | Secret | Si hay Basic | product-secret-key del Basic | Igual |
| `ADMIN_TOKEN` | Secret | Sí | `openssl rand -hex 32` | Acción `reset` de soporte |
| `PAYHIP_PRODUCTS` | Secret | Si hay duraciones distintas | `[{"secret":"…","edition":"plus","days":365},{"secret":"…","edition":"basic","days":365}]` | Productos de 12 meses, etc. |
| `DAYS_PLUS` / `DAYS_BASIC` | Text | Opcional | `90` | Duración de los productos de los secrets anteriores |
| `LEGACY_BEFORE` | Text | Opcional | `2026-10-22T00:00:00Z` | Compras anteriores = permanentes |
| `OWN_KEYS` | Secret | Opcional | `MIAPP-PLUS-XXXX-YYYY:plus` | Claves propias permanentes (creador, regalos) |
| `REQUIRE_DEVICE` | Text | Opcional | `1` | Rechazar versiones viejas sin device_id |
| `STALE_DAYS` | Text | Opcional | `15` | Días sin verse tras los que se libera |
| `DEMO_DAYS` | Text | Opcional | `7` | Días de la demo |

**Configuración real de AutoPrevias (sin valores secretos):**
- `PAYHIP_SECRET_PLUS` / `PAYHIP_SECRET_BASIC` → productos de 3 meses.
- `DAYS_PLUS=90`, `DAYS_BASIC=90`.
- `PAYHIP_PRODUCTS` → los dos productos de 12 meses (`days: 365`).
- `LEGACY_BEFORE=2026-10-22T00:00:00Z` → quien compró antes tiene licencia para siempre.
- `ADMIN_TOKEN` → guardado en el gestor de contraseñas del dueño.

> Al guardar, pulsa **Deploy** para que el Worker los use.

---

## 8. Paso 5 — El programa (cliente)

Código real (Python): `src/licensing/license.py`, `src/licensing/device.py`, `src/ui/activate.py`, `src/main.py`.

### 8.1 Huella del equipo (`device_id`)
```
device_id = SHA-256("<miapp>:v1:" + id_de_la_máquina)
```
| Sistema | De dónde sale el id |
|---|---|
| macOS | `ioreg -rd1 -c IOPlatformExpertDevice` → `IOPlatformUUID` |
| Windows | Registro `HKLM\SOFTWARE\Microsoft\Cryptography\MachineGuid` |
| Linux | `/etc/machine-id` |
| Último recurso | UUID aleatorio guardado en la carpeta de la app |

Nunca se manda el id real, el nombre del equipo ni el usuario: solo el hash.

### 8.2 Petición al Worker
```python
payload = {"action": "activate", "license_key": key.upper(), "device_id": dev,
           "platform": sys.platform, "app_edition": "plus"}
req = urllib.request.Request(WORKER_URL, data=json.dumps(payload).encode(), method="POST",
      headers={"Content-Type": "application/json", "User-Agent": "MiApp-License/1.0"})
```
- **User-Agent propio obligatorio** (Cloudflare bloquea el de serie con error 1010).
- Tiempo de espera corto (8 s).
- Si el certificado falla (Windows viejo), reintentar con un `cacert.pem` incluido en la app.
- La URL del Worker puede ir en base64 en el código (solo frena a curiosos).

### 8.3 Archivo de licencia local
Ruta: `~/Library/Application Support/<App>/license.json` (Mac) o `%APPDATA%\<App>\license.json` (Windows).
```json
{
  "key_hash": "<sha256 de la clave>",
  "key_enc": "<clave cifrada con XOR ligado al equipo>",
  "device": "<device_id>",
  "edition": "plus",
  "verified_at": 1765000000,
  "last_check": 1765000000,
  "expires_at": 1772776000
}
```
- La clave va **cifrada con el device_id**: copiar el archivo a otro PC no sirve.
- Se guarda para reverificar sin volver a pedirla.
- **Escritura atómica** (archivo `.tmp` + renombrar): un corte de luz no deja el JSON roto.

### 8.4 Estados de la licencia
| Estado | Cuándo | Qué hace la app |
|---|---|---|
| `VALID` | Todo bien | Abre normal |
| `GRACE` | Sin conexión, <14 días | Abre normal |
| `EXPIRED` | >14 días sin verificar | Pide conexión |
| `UNLICENSED` | Sin licencia o copiada de otro PC | Pantalla de activación |
| `REVOKED` | El servidor dijo `in_use` / `invalid` / `wrong_edition` | Bloquea y explica |
| `TERM_ENDED` | Licencia temporal caducada | Menú «Tu licencia ha caducado» con Renovar |

### 8.5 Arranque
```
1. Leer license.json SIN red (instantáneo)
2. Según estado: abrir / activar / caducada
3. En segundo plano: verify al arrancar y cada 6 h
     ok        → actualizar fechas
     in_use/invalid/wrong_edition → marcar revocada (efecto al próximo arranque)
     expired   → marcar caducada
     red/unavailable → no tocar nada, reintentar luego
```
**Regla de oro:** un fallo de red o de Payhip **nunca** quita la licencia.

### 8.6 Pantallas
- **Activación:** campo de clave, botón «Activar», botones «Comprar Basic / Plus» con 3 y 12 meses y precios.
- **⚙ Licencia:** edición, «Caduca el … (quedan X días)», «Renovar», «Desactivar licencia».
- **Caducada:** compra otra licencia (3 / 12 meses) o pega una clave nueva.
- **Aviso diario** cuando quedan 7 días o menos.
- Mensajes distintos para: sin conexión, DNS/VPN, certificados, servicio caído, clave de otra edición, en otro equipo.

Enlaces y precios en **un único archivo** (`src/links.py`):
```python
PLUS_URL = "https://payhip.com/b/<id>";  PLUS_12M_URL = "https://payhip.com/b/<id>"
BASIC_URL = "https://payhip.com/b/<id>"; BASIC_12M_URL = "https://payhip.com/b/<id>"
PRICES = {("plus", 3): 44.95, ("plus", 12): 149.99, ("basic", 3): 22.45, ("basic", 12): 74.99}
```

### 8.7 Si tu programa es un plugin (VST3/AU, JUCE)
Misma idea, otra herramienta:
- HTTP: `juce::URL(...).withPOSTData(json).createInputStream(...)` con User-Agent propio.
- Id de equipo: `juce::SystemStats::getUniqueDeviceID()` → SHA-256.
- Archivo local: `juce::File::getSpecialLocation(userApplicationDataDirectory)`.
- **Nunca** hagas la petición en el hilo de audio: en un hilo aparte al cargar el plugin.
- Mientras no esté activado: plugin en silencio o con ruido cada X segundos.

---

## 9. Paso 6 — Licencias temporales (3 y 12 meses)

- Un producto de Payhip **por duración** (no suscripción: Payhip no garantiza apagar la clave al cancelar).
- El tiempo cuenta desde la **primera activación** (`start:<hash>` en KV), no desde la compra. Desactivar y reactivar **no** reinicia el contador.
- El Worker devuelve `expires_at`; la app lo guarda y avisa.
- Al caducar: `expired` → la app enseña el menú de renovar.
- `LEGACY_BEFORE`: los que compraron antes de pasar a licencias temporales siguen siendo permanentes (se usa la fecha de compra de Payhip).
- **Prueba rápida:** en `PAYHIP_PRODUCTS` pon `"days": 0.000694` (1 minuto) a un producto de prueba.

---

## 10. Paso 7 — Demo gratuita

AutoPrevias Demo: gratis 7 días por equipo, limitada (MP3 de 60 s, sin vídeo ni edición).

- El primer arranque se guarda **en varios sitios** del equipo (carpeta de la app, otra carpeta del sistema y, en Windows, el registro), firmados con HMAC ligado al device_id. Se usa siempre el más antiguo.
- Si una copia está manipulada o el reloj va hacia atrás → bloqueada.
- Con conexión, además pregunta al Worker (`action: "demo"`) que recuerda el primer arranque **aunque se reinstale todo**.
- Al acabar: se bloquea y manda a comprar.

---

## 11. Paso 8 — Ediciones (Basic / Plus / Demo) y actualizaciones

- Un **instalador por edición**, con la edición «horneada» dentro al compilar (`BAKED_EDITION = "plus"`).
- La app manda `app_edition` al Worker: una clave de Basic **no** activa Plus ni al revés (`wrong_edition`).
- El **actualizador automático** descarga siempre el instalador de **su** edición (`AutoPrevias-Plus-…`, `AutoPrevias-Basic-…`, `AutoPrevias-Demo-…`). (Bug real arreglado en v6.7.2: la Demo se actualizaba con el de Basic.)
- Nombres estables en la Release para enlaces fijos: `releases/latest/download/AutoPrevias-Plus-macOS-arm64.dmg`, etc.

---

## 12. Paso 9 — Pruebas

### 12.1 Tests automáticos del Worker
`node --test worker/test_worker.mjs worker/test_worker_expiry.mjs` — simulan Payhip (`fetch` falso) y KV en memoria. Casos mínimos:
- clave válida / inválida / Payhip caído (`unavailable`)
- otra edición (`wrong_edition`)
- en uso en otro equipo / equipo inactivo >15 días
- desactivar / reset con y sin token
- caducidad desde la 1.ª activación, legacy, claves propias, demo

### 12.2 Prueba en vivo (`worker/smoke_test.sh`)
```bash
LICENSE_KEY="<clave de prueba>" ADMIN_TOKEN="<tu token>" bash worker/smoke_test.sh
# → 11 correctas, 0 fallidas
```
Prueba a mano con curl:
```bash
curl -s -X POST https://<app>-license.<cuenta>.workers.dev \
  -H "Content-Type: application/json" -H "User-Agent: prueba/1.0" \
  -d '{"action":"activate","license_key":"<CLAVE>","device_id":"'"$(printf a%.0s {1..64})"'","app_edition":"plus"}'
```

### 12.3 Prueba real completa (antes de vender)
1. Cupón del 100 % → compra de prueba en Payhip.
2. Activar la clave en el programa → OK.
3. En Payhip → License keys: la clave sale usada.
4. Activar la misma clave en otro equipo → «en otro equipo».
5. Desactivar en el primero → activar en el segundo → OK.
6. Clave Basic en instalador Plus → «es de otra edición».
7. Sin Internet → la app abre igual.
8. Producto de prueba de 1 minuto → ver el menú de caducada.

---

## 13. Paso 10 — Día del lanzamiento

1. Pasar los productos de Payhip de privado/oculto a **público**. Abrir la tienda en **ventana de incógnito** y comprobar que se ven.
2. Si el enlace cambia, actualizarlo en la app (`src/links.py`), manuales y web, y sacar versión nueva.
3. **Mismos productos → no tocar Cloudflare.** Productos nuevos → añadir su product-secret-key (separada por coma de la antigua) y Deploy.
4. Compra de prueba por edición.
5. Cuando todos tengan la versión nueva: `REQUIRE_DEVICE=1`.
6. Vigilar el uso en Cloudflare (Workers → Metrics).

---

## 14. Soporte al cliente

**«Se me rompió el ordenador y no puedo activar»** → liberar la clave:
```bash
curl -s -X POST https://<app>-license.<cuenta>.workers.dev \
  -H "Content-Type: application/json" -H "Authorization: Bearer $ADMIN_TOKEN" \
  -d '{"action":"reset","license_key":"CLAVE-DEL-CLIENTE"}'
```
(o borrar `lic:<sha256 de la clave>` en el KV desde el panel). Si no, se libera sola a los 15 días.

**«No conecta en Windows»** → pedir el log `%TEMP%\<app>_ssl.log` (certificados, DNS, VPN).

**Reembolso** → en Payhip la clave pasa a `enabled:false`; en la siguiente verificación la app queda revocada.

---

## 15. Errores que ya cometimos (no repetir)

| Error | Solución |
|---|---|
| Cloudflare devolvía 403 (error 1010) | User-Agent propio en todas las peticiones |
| Windows sin certificados raíz | Reintento con `cacert.pem` incluido en la app |
| `certifi` crasheaba la app compilada con Nuitka | No importarlo; copiar solo su `.pem` |
| Payhip caído revocaba licencias buenas | Distinguir `unavailable` de `invalid` |
| Chrome traducía el código al pegarlo en Cloudflare | Desactivar la traducción |
| Agotar las 1.000 escrituras/día de KV | Escribir solo al ligar o cada 12 h |
| Copiar `license.json` a otro PC | Clave cifrada con el device_id y comprobación del equipo |
| La Demo se actualizaba con el instalador de Basic | Actualizador por edición horneada |
| Secretos pegados en chats/commits (repo público) | Solo como *Secret* en Cloudflare; si se filtran, rotarlos |
| Token de Cloudflare compartido para desplegar | Revocarlo después de usarlo |

**Límites conocidos:**
- KV tarda hasta ~60 s en propagarse: dos activaciones a la vez en sitios distintos podrían colarse (caso extremo; solución: Durable Objects).
- Esto frena el reparto de claves, no el crackeo del programa. No vale la pena obsesionarse.

---

## 16. Costes y límites

| Servicio | Plan | Límite | Coste |
|---|---|---|---|
| Cloudflare Workers | Free | 100.000 peticiones/día, 10 ms CPU | 0 € |
| Cloudflare KV | Free | 100.000 lecturas/día, **1.000 escrituras/día**, 1 GB | 0 € |
| Workers Paid | Opcional | Mucho más | ~5 USD/mes |
| Payhip | Free | 5 % por venta (o planes de pago con menos comisión) | por venta |

Con verificación al arrancar y cada 6 h, el plan gratuito aguanta **varios cientos de licencias activas al día**. Si se agota la cuota, los clientes ya activados siguen funcionando.

---

## 17. Prompt para darle a otra IA

Copia esto en otra IA junto con tu programa:

> Tengo un programa ya hecho, **<NOMBRE>** (<lenguaje/framework>, para <macOS/Windows>), y quiero añadirle licencias de pago con la misma arquitectura que AutoPrevias: **Payhip** vende y genera las claves; un **Cloudflare Worker** (plan gratuito) guarda las product-secret-key como *Secrets*, pregunta a `https://payhip.com/api/v2/license/verify` y liga cada clave a **un solo equipo** en **Cloudflare KV** (binding `LICENSES`, solo hashes). Acciones `activate`, `verify`, `deactivate`, `reset` (con `ADMIN_TOKEN`) y `demo`. Ediciones <Basic/Plus> con `wrong_edition`; licencias de <3/12 meses> contadas desde la 1.ª activación (`PAYHIP_PRODUCTS`, `LEGACY_BEFORE`, `OWN_KEYS`); Payhip caído = `unavailable`, nunca `invalid`; liberar equipos inactivos >15 días. Cliente: device_id = SHA-256 del id de máquina, licencia local cifrada con el device_id, escritura atómica, verificación al arrancar y cada 6 h en segundo plano, 14 días de gracia sin conexión, User-Agent propio, plan B de certificados. Referencia pública: https://github.com/borjacandeel/auto-previas (`worker/autoprevias-license.js`, `worker/README.md`, `src/licensing/`). Entrégame: Worker + tests con `node --test`, guía con clics exactos para Payhip y Cloudflare, el cliente en mi lenguaje con pantallas de activación/caducada/ajustes, un `smoke_test.sh` y el checklist de lanzamiento. Nunca me pidas pegar secretos en el chat. Háblame en castellano y paso a paso.

---

## 18. Enlaces

- Payhip: https://payhip.com · Ayuda licencias: https://help.payhip.com (buscar «software license keys»)
- Cloudflare panel: https://dash.cloudflare.com
- Docs Workers: https://developers.cloudflare.com/workers/
- Docs KV: https://developers.cloudflare.com/kv/
- Secrets: https://developers.cloudflare.com/workers/configuration/secrets/
- Límites: https://developers.cloudflare.com/workers/platform/limits/
- Wrangler: https://developers.cloudflare.com/workers/wrangler/
- Código de referencia: https://github.com/borjacandeel/auto-previas
  - `worker/autoprevias-license.js`, `worker/README.md`, `worker/LANZAMIENTO.md`, `worker/smoke_test.sh`
  - `src/licensing/license.py`, `src/licensing/device.py`, `src/licensing/demo.py`, `src/links.py`, `src/ui/activate.py`
