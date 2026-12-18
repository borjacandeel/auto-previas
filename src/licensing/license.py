"""
AutoPrevias — Sistema de verificación de licencias.

Flujo:
1. Al arrancar, se lee la licencia guardada localmente.
2. Si no hay licencia válida, se muestra la pantalla de activación.
3. La clave se envía al Cloudflare Worker, que la verifica con Payhip.
4. Si es válida, se guarda localmente y se establece la edición (basic/plus).
5. Se reverifica sola con el servidor en cada arranque y cada 6 h mientras la app está abierta
   (en segundo plano, sin pedir nunca la clave otra vez: la clave se guarda cifrada en el equipo).
6. Una licencia = un equipo: el Worker ata la clave al identificador anónimo del equipo
   (src/licensing/device.py). Si ya está activa en otro equipo, no se puede activar en uno nuevo
   hasta que se desactive allí (o pasen 15 días sin que ese equipo la verifique).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

# ── Configuración ─────────────────────────────────────────────────────────────

# Worker URL en base64 para no exponerla en texto plano
_W_B64 = b"aHR0cHM6Ly9hdXRvcHJldmlhcy1saWNlbnNlLnJhZGljYWxyZWNvcmRzdmxjLndvcmtlcnMuZGV2"


# Tiempo entre verificaciones en línea mientras la app está abierta (6 h en segundos)
REVERIFY_INTERVAL = 6 * 3600

# Días de gracia si no hay conexión
GRACE_DAYS = 14


def _worker_url() -> str:
    return base64.b64decode(_W_B64).decode()


def _license_file() -> Path:
    """Ruta del archivo de licencia local."""
    import sys
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "AutoPrevias"
    elif sys.platform == "win32":
        import os
        base = Path(os.environ.get("APPDATA", Path.home())) / "AutoPrevias"
    else:
        base = Path.home() / ".autoprevias"
    base.mkdir(parents=True, exist_ok=True)
    return base / "license.json"


def _obfuscate(key: str) -> str:
    """Hash simple para no guardar la clave en texto plano."""
    return hashlib.sha256(key.encode()).hexdigest()


# ── Verificación online ────────────────────────────────────────────────────────

_CA_BUNDLE = Path(__file__).resolve().parent.parent.parent / "assets" / "cacert.pem"


def _make_ssl_context(bundled: bool = False):
    """Contexto SSL por defecto; en macOS añade el bundle del sistema si existe.

    Con `bundled=True` verifica contra los certificados raíz que lleva la propia app (`assets/cacert.pem`): es el
    plan B para equipos Windows sin los certificados raíz al día, donde el almacén del sistema rechaza el servidor.
    No importar certifi: su módulo compilado con Nuitka provoca un segfault.
    """
    import ssl, os
    if bundled:
        if not (_CA_BUNDLE.exists() and _CA_BUNDLE.stat().st_size > 0):
            raise FileNotFoundError(str(_CA_BUNDLE))
        return ssl.create_default_context(cafile=str(_CA_BUNDLE))
    ctx = ssl.create_default_context()
    for path in ("/etc/ssl/cert.pem", "/usr/local/etc/openssl@3/cert.pem",
                 "/usr/local/etc/openssl/cert.pem"):
        if os.path.exists(path) and os.path.getsize(path) > 0:
            try:
                ctx.load_verify_locations(cafile=path)
            except Exception:
                pass
            break
    return ctx


def _ssl_log(msg: str) -> None:
    """Log de errores de conexión de la licencia (carpeta temporal del sistema: %TEMP% en Windows)."""
    try:
        import os, tempfile, time as _t
        log = os.path.join(tempfile.gettempdir(), "autoprevias_ssl.log")
        from src.logutil import trim
        trim(log)
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"[{_t.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


# Mensajes para el usuario (se traducen con tr() al mostrarlos)
MSG_INVALID = "Clave no válida"
MSG_NETWORK = "No se pudo conectar con el servidor de licencias. Comprueba tu conexión a Internet."
MSG_IN_USE = ("Esta licencia ya está activada en otro equipo. Desactívala allí (⚙ Licencia → Desactivar "
              "licencia en este equipo) o escribe a radicalrecordsvlc@gmail.com.")
MSG_UPDATE = "Hay una versión nueva de AutoPrevias: actualiza para poder activar tu licencia."
MSG_KEY_BASIC_IN_PLUS = ("Esta clave es de AutoPrevias Basic y estás usando AutoPrevias Plus. "
                         "Descarga la edición Basic desde payhip.com/RADICALRECVLC o compra la licencia Plus.")
MSG_KEY_PLUS_IN_BASIC = ("Esta clave es de AutoPrevias Plus y estás usando AutoPrevias Basic. "
                         "Descarga la edición Plus desde payhip.com/RADICALRECVLC.")
MSG_TERM_EXPIRED = ("Tu licencia ha caducado. Para seguir usando AutoPrevias compra una licencia nueva en "
                    "payhip.com/RADICALRECVLC e introduce la clave.")
MSG_NET_CERT = ("No se pudo verificar la conexión segura con el servidor de licencias (certificados del equipo). "
                "Actualiza Windows o escribe a radicalrecordsvlc@gmail.com.")
MSG_NET_DNS = ("No se encontró el servidor de licencias. Comprueba tu conexión a Internet, la VPN o el DNS "
               "(prueba con otra red).")
MSG_UNAVAILABLE = "El servicio de licencias no está disponible ahora mismo. Inténtalo de nuevo en unos minutos."
_MESSAGES = {"invalid": MSG_INVALID, "network": MSG_NETWORK, "in_use": MSG_IN_USE,
             "update_required": MSG_UPDATE, "not_owner": MSG_IN_USE, "unavailable": MSG_UNAVAILABLE,
             "expired": MSG_TERM_EXPIRED}


def _expiry_seconds(value) -> int | None:
    """Caducidad que manda el Worker (milisegundos desde 1970) → segundos; None = licencia permanente."""
    try:
        ms = float(value)
        return int(ms // 1000) if ms > 0 else None
    except (TypeError, ValueError):
        return None


def _app_edition() -> str:
    """Edición grabada en el instalador ('basic' | 'plus'), o '' al ejecutar desde el código fuente."""
    try:
        from src.config import _get_baked_edition
        return _get_baked_edition() or ""
    except Exception:
        return ""


def _wrong_edition_msg(key_edition: str) -> str:
    return MSG_KEY_PLUS_IN_BASIC if key_edition == "plus" else MSG_KEY_BASIC_IN_PLUS


# Motivo del último fallo de conexión (para enseñarlo al usuario y dejarlo en el log): "" si no hubo fallo
_LAST_NET_ERROR = ""


def _is_cert_error(exc: BaseException) -> bool:
    """¿El fallo es de certificados (el equipo no se fía del servidor)? Distingue «sin conexión» de «certificados»."""
    import ssl
    cur: BaseException | None = exc
    for _ in range(4):
        if isinstance(cur, ssl.SSLCertVerificationError):
            return True
        if isinstance(cur, ssl.SSLError) and "CERTIFICATE" in str(cur).upper():
            return True
        cur = getattr(cur, "reason", None) or getattr(cur, "__cause__", None)
        if not isinstance(cur, BaseException):
            break
    return False


def _describe_net_error(exc: BaseException) -> str:
    """Motivo corto del fallo, sin datos personales."""
    if _is_cert_error(exc):
        return "certificado"
    import socket
    cur: BaseException | None = exc
    for _ in range(4):
        if isinstance(cur, socket.gaierror):
            return "dns"
        if isinstance(cur, (socket.timeout, TimeoutError)):
            return "tiempo"
        if isinstance(cur, ConnectionRefusedError):
            return "rechazada"
        cur = getattr(cur, "reason", None) or getattr(cur, "__cause__", None)
        if not isinstance(cur, BaseException):
            break
    return "red"


def _post(payload: dict, context) -> dict:
    req = urllib.request.Request(
        _worker_url(),
        data=json.dumps(payload).encode(),
        # Cloudflare bloquea (403, error 1010) el User-Agent por defecto de urllib
        headers={"Content-Type": "application/json",
                 "User-Agent": "AutoPrevias-License/1.0",
                 "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8, context=context) as resp:
        return json.loads(resp.read().decode())


def _request(payload: dict) -> tuple[dict | None, bool]:
    """POST al Worker. Devuelve (datos | None, error_de_red).

    Si el equipo no se fía del certificado del servidor (Windows sin los certificados raíz al día), reintenta una vez
    con los certificados que lleva la app. El motivo del último fallo queda en `_LAST_NET_ERROR` y en el log.
    """
    global _LAST_NET_ERROR
    _LAST_NET_ERROR = ""
    try:
        return _post(payload, _make_ssl_context()), False
    except urllib.error.HTTPError as exc:
        try:
            return json.loads(exc.read().decode()), False       # el Worker responde JSON también en errores
        except Exception:
            _LAST_NET_ERROR = f"http {exc.code}"
            _ssl_log(f"license HTTP {exc.code}")
            return None, True
    except Exception as exc:
        kind = _describe_net_error(exc)
        _ssl_log(f"license request error [{kind}] [{type(exc).__name__}]: {exc}")
        if kind == "certificado":
            try:
                data = _post(payload, _make_ssl_context(bundled=True))
                _ssl_log("license: conexión correcta con los certificados incluidos en la app")
                return data, False
            except urllib.error.HTTPError as exc2:
                try:
                    return json.loads(exc2.read().decode()), False
                except Exception:
                    _LAST_NET_ERROR = f"http {exc2.code}"
                    return None, True
            except Exception as exc2:
                _ssl_log(f"license request error con certificados incluidos [{_describe_net_error(exc2)}] "
                         f"[{type(exc2).__name__}]: {exc2}")
        _LAST_NET_ERROR = kind
    return None, True


def verify_online(license_key: str, action: str = "activate", device_id: str | None = None) -> dict:
    """
    Envía la clave y el identificador del equipo al Worker.
    action: 'activate' (primera vez), 'verify' (reverificación periódica) o 'deactivate'.
    Retorna {'success': True, 'edition': ...} o {'success': False, 'code': ..., 'error': ...}
    con code ∈ network | unavailable | invalid | in_use | update_required | not_owner.
    El Worker prueba Plus y Basic internamente usando las product-secret-keys.
    """
    from src.licensing.device import get_device_id
    payload = {"action": action, "license_key": license_key.strip().upper(),
               "device_id": device_id or get_device_id(), "platform": sys.platform}
    app_ed = _app_edition()
    if app_ed:
        payload["app_edition"] = app_ed
    data, net_error = _request(payload)
    if net_error or not isinstance(data, dict):
        msg = {"certificado": MSG_NET_CERT, "dns": MSG_NET_DNS}.get(_LAST_NET_ERROR, MSG_NETWORK)
        return {"success": False, "code": "network", "error": msg}
    if data.get("success"):
        return {"success": True, "edition": data.get("edition", "basic"), "raw": data,
                "expires_at": _expiry_seconds(data.get("expires_at"))}
    code = str(data.get("code") or "invalid")
    if code == "expired":
        return {"success": False, "code": code, "edition": data.get("edition", ""),
                "expires_at": _expiry_seconds(data.get("expires_at")), "error": MSG_TERM_EXPIRED}
    if code == "wrong_edition":
        return {"success": False, "code": code, "edition": data.get("edition", ""),
                "error": _wrong_edition_msg(str(data.get("edition", "")))}
    return {"success": False, "code": code, "error": _MESSAGES.get(code, MSG_INVALID)}


# ── Licencia local ─────────────────────────────────────────────────────────────

def load_local() -> dict | None:
    """Carga la licencia guardada. Devuelve None si no existe o está corrupta."""
    try:
        data = json.loads(_license_file().read_text(encoding="utf-8"))
        if "key_hash" in data and "edition" in data:
            return data
    except Exception:
        pass
    return None


def _xor(data: bytes, device_id: str) -> bytes:
    pad = hashlib.sha256(("autoprevias:key:" + device_id).encode()).digest()
    return bytes(b ^ pad[i % len(pad)] for i, b in enumerate(data))


def _encode_key(license_key: str, device_id: str) -> str:
    """Ofusca la clave ligándola al equipo: copiar license.json a otro PC no sirve de nada."""
    return base64.b64encode(_xor(license_key.strip().upper().encode(), device_id)).decode()


def _decode_key(blob: str, device_id: str) -> str:
    try:
        return _xor(base64.b64decode(blob.encode()), device_id).decode()
    except Exception:
        return ""


_WRITE_LOCK = threading.RLock()


def _write_local(data: dict) -> None:
    """Escritura atómica: un cierre o corte de luz a mitad no deja el JSON roto (y la licencia perdida).
    v6.7.3: con cerrojo (la verificación en segundo plano y la ventana podían escribir a la vez el mismo .tmp)."""
    with _WRITE_LOCK:
        _write_local_unlocked(data)


def _write_local_unlocked(data: dict) -> None:
    f = _license_file()
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.replace(tmp, f)
    except OSError:
        f.write_text(json.dumps(data, indent=2), encoding="utf-8")      # p. ej. antivirus con el archivo abierto
        try:
            tmp.unlink()
        except OSError:
            pass


def save_local(license_key: str, edition: str, expires_at: int | None = None) -> None:
    """Guarda la licencia verificada en disco, atada a este equipo."""
    from src.licensing.device import get_device_id
    dev = get_device_id()
    now = int(time.time())
    data = {
        "key_hash":    _obfuscate(license_key),
        "key_enc":     _encode_key(license_key, dev),
        "device":      dev,
        "edition":     edition,
        "verified_at": now,
        "last_check":  now,
    }
    if expires_at:
        data["expires_at"] = int(expires_at)      # licencia temporal (3 / 12 meses…); ausente = permanente
    _write_local(data)


def clear_local() -> None:
    """Elimina la licencia guardada (para desactivar)."""
    try:
        _license_file().unlink(missing_ok=True)
    except Exception:
        pass


# ── Estado de la licencia ──────────────────────────────────────────────────────

class LicenseStatus:
    VALID      = "valid"       # licencia en regla
    GRACE      = "grace"       # sin conexión, dentro del período de gracia
    EXPIRED    = "expired"     # período de gracia agotado
    UNLICENSED = "unlicensed"  # sin licencia
    REVOKED    = "revoked"     # el servidor indicó que ya no es válida en este equipo
    TERM_ENDED = "term_ended"  # licencia temporal (3 / 12 meses…) que ya llegó a su fecha de caducidad


def check_license() -> tuple[LicenseStatus, str]:
    """
    Comprueba el estado de la licencia al arrancar (sin red; la reverificación va en segundo plano).
    Devuelve (estado, edition) donde edition es 'basic', 'plus' o ''.
    """
    local = load_local()
    if local is None:
        return LicenseStatus.UNLICENSED, ""

    edition = local.get("edition", "basic")
    if local.get("revoked"):
        return LicenseStatus.REVOKED, edition
    exp = int(local.get("expires_at") or 0)
    if local.get("term_ended") or (exp and time.time() >= exp):
        return LicenseStatus.TERM_ENDED, edition

    # licencia copiada desde otro equipo → no vale
    dev = local.get("device")
    if dev:
        from src.licensing.device import get_device_id
        if dev != get_device_id():
            return LicenseStatus.UNLICENSED, ""

    # Período de gracia: la última verificación correcta fue hace < GRACE_DAYS días
    days_since = (int(time.time()) - local.get("verified_at", 0)) / 86400
    if days_since > GRACE_DAYS:
        return LicenseStatus.EXPIRED, edition
    return LicenseStatus.VALID, edition


def activate(license_key: str) -> tuple[bool, str, str]:
    """
    Intenta activar una clave de licencia en este equipo.
    Devuelve (éxito, edition, mensaje_error).
    """
    result = verify_online(license_key, action="activate")
    if result["success"]:
        edition = result["edition"]
        app_ed = _app_edition()
        if app_ed and edition != app_ed:
            # Worker antiguo (sin comprobación de edición): se libera la clave y se rechaza
            verify_online(license_key, action="deactivate")
            return False, "", _wrong_edition_msg(edition)
        save_local(license_key, edition, result.get("expires_at"))
        return True, edition, ""
    return False, "", result.get("error", MSG_INVALID)


def days_left() -> int | None:
    """Días que le quedan a una licencia temporal (0 si ya caducó); None si es permanente o no hay licencia."""
    local = load_local()
    exp = int(local.get("expires_at") or 0) if local else 0
    if not exp:
        return None
    return max(0, int((exp - time.time()) // 86400 + (1 if (exp - time.time()) % 86400 else 0)))


def expires_on() -> str:
    """Fecha de caducidad (AAAA-MM-DD) de una licencia temporal; '' si es permanente o no hay licencia."""
    import datetime as _dt
    local = load_local()
    exp = int(local.get("expires_at") or 0) if local else 0
    return _dt.datetime.fromtimestamp(exp).strftime("%Y-%m-%d") if exp else ""


def reverify_if_due(force: bool = False) -> str:
    """
    Reverificación automática con el servidor (usa la clave guardada: el usuario no la vuelve a escribir).
    Sin force solo actúa si pasaron REVERIFY_INTERVAL desde la última correcta; con force=True siempre
    (arranque). Reintenta mientras no lo logre.
    Pensada para un hilo en segundo plano: no toca la interfaz.
    Devuelve 'skipped' | 'ok' | 'network' | 'revoked' | 'expired' | 'legacy'.
    Una negativa explícita del servidor (clave desactivada/reembolsada o licencia en otro equipo)
    deja la licencia marcada como revocada: surte efecto en el siguiente arranque.
    """
    local = load_local()
    if local is None:
        return "skipped"
    now = int(time.time())
    if not force and now - int(local.get("last_check", 0)) < REVERIFY_INTERVAL:
        return "skipped"
    from src.licensing.device import get_device_id
    dev = get_device_id()
    blob = local.get("key_enc")
    if not blob or local.get("device") not in (None, dev):
        return "legacy"            # licencia guardada por una versión antigua (sin clave): se renueva al reactivar
    key = _decode_key(blob, dev)
    if not key:
        return "legacy"
    res = verify_online(key, action="verify", device_id=dev)
    # La red tarda segundos: si mientras tanto el usuario desactivó la licencia (o cambió de clave), no se «resucita» el archivo
    fresh = load_local()
    if fresh is None or fresh.get("key_enc") != blob:
        return "skipped"
    local = fresh
    if res["success"] and _app_edition() and res["edition"] != _app_edition():
        res = {"success": False, "code": "wrong_edition"}
    if res["success"]:
        local.update({"verified_at": now, "last_check": now, "edition": res["edition"]})
        local.pop("revoked", None)
        local.pop("term_ended", None)
        if res.get("expires_at"):
            local["expires_at"] = int(res["expires_at"])
        else:
            local.pop("expires_at", None)
        _write_local(local)
        return "ok"
    code = res.get("code")
    if code == "expired":
        local["term_ended"] = True
        if res.get("expires_at"):
            local["expires_at"] = int(res["expires_at"])
        _write_local(local)
        return "expired"
    if code in ("in_use", "invalid", "wrong_edition"):
        local["revoked"] = code
        _write_local(local)
        return "revoked"
    return "network"               # sin conexión o servidor no disponible: se reintenta en el próximo arranque


def deactivate_online() -> tuple[bool, str]:
    """
    Libera la licencia en el servidor para poder activarla en otro equipo.
    Devuelve (liberada, código): código 'network' si no hubo conexión, 'legacy' si no hay clave guardada.
    """
    local = load_local()
    if local is None:
        return True, "skipped"
    from src.licensing.device import get_device_id
    dev = get_device_id()
    blob = local.get("key_enc")
    key = _decode_key(blob, dev) if blob else ""
    if not key:
        return True, "legacy"
    res = verify_online(key, action="deactivate", device_id=dev)
    if res["success"] or res.get("code") in ("not_owner", "invalid"):
        return True, "ok"          # ya estaba libre / ya no es válida: nada que liberar
    return False, res.get("code", "network")


def revoked_reason() -> str:
    """'' si la licencia local sigue vigente; si el servidor la revocó, el motivo ('in_use' | 'invalid')."""
    local = load_local()
    return str(local.get("revoked") or "") if local else ""
