"""Genera los manuales de usuario en PDF de AutoPrevias (Basic y Plus) — Radical Records.

Uso:
    python scripts/manual/build_manual.py            # captura + PDF de las dos ediciones
    python scripts/manual/build_manual.py plus       # solo una edición
    python scripts/manual/build_manual.py --no-capture   # reutiliza las capturas de docs/manual/_work

Lee la versión de src/__version__.py, así que basta con volver a ejecutarlo en cada versión.
Salida: docs/manual/AutoPrevias-Manual-Basic.pdf  y  docs/manual/AutoPrevias-Manual-Plus.pdf
Requisitos de desarrollo: playwright (+ Chromium), pillow, PySide6 (los de la app) y soundfile.
"""
from __future__ import annotations
import html, os, shutil, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.__version__ import __version__ as VERSION   # noqa: E402
from src import links as L   # noqa: E402

MANUAL = ROOT / "docs" / "manual"
WORK = MANUAL / "_work"
SUPPORT = "radicalrecordsvlc@gmail.com"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


def fecha_larga() -> str:
    d = date.today()
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


# ───────────────────────────── imágenes ─────────────────────────────
def prep_images(edition: str, out: Path) -> dict[str, str]:
    """Convierte las capturas PNG a JPEG ligero y devuelve {nombre: ruta file://}."""
    from PIL import Image
    src = WORK / edition
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for p in sorted(src.glob("*.png")):
        im = Image.open(p).convert("RGB")
        maxw = 1700 if im.width > 1200 else im.width
        if im.width > maxw:
            im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
        q = out / (p.stem + ".jpg")
        im.save(q, quality=88, optimize=True)
        res[p.stem] = q.as_uri()
    logo = ROOT / "assets" / "logo_banner.png"
    emblem = ROOT / "assets" / "logo_emblem.png"
    for nm, f in (("logo_banner", logo), ("logo_emblem", emblem)):
        if f.exists():
            shutil.copy(f, out / f.name)
            res[nm] = (out / f.name).as_uri()
    return res


# ───────────────────────────── piezas HTML ─────────────────────────────
def fig(src: str, caption: str, cls: str = "") -> str:
    return f'<figure class="{cls}"><img src="{src}"><figcaption>{caption}</figcaption></figure>'


def legend(items: list[tuple[str, str]], cls: str = '') -> str:
    rows = "".join(f'<li><span class="num">{i}</span><div><b>{html.escape(t)}</b> — {d}</div></li>'
                   for i, (t, d) in enumerate(items, 1))
    return f'<ol class="legend {cls}">{rows}</ol>'


def tip(text: str, kind: str = "tip") -> str:
    label = {"tip": "💡 Consejo", "warn": "⚠️ Importante", "plus": "✦ Solo en Plus"}[kind]
    return f'<div class="callout {kind}"><b>{label}</b><p>{text}</p></div>'


def steps(items: list[str]) -> str:
    return '<ol class="steps">' + "".join(f"<li>{s}</li>" for s in items) + "</ol>"


def kbd(*keys: str) -> str:
    return " ".join(f"<kbd>{k}</kbd>" for k in keys)


CSS = """
@page { size: A4; margin: 20mm 17mm 20mm 17mm; }
* { box-sizing: border-box; }
html { font-family: 'Inter','Helvetica Neue',Arial,sans-serif; color: #1b1d26; font-size: 10.4pt; line-height: 1.55; }
body { margin: 0; }
h1 { font-size: 22pt; margin: 0 0 6mm; color: #0c0d12; letter-spacing: -.3px; border-bottom: 3px solid #e11d2e; padding-bottom: 3mm; }
h1, h2, h3 { break-after: avoid; }
h2 { font-size: 14pt; margin: 8mm 0 3mm; color: #0c0d12; }
h3 { font-size: 11.2pt; margin: 6mm 0 2mm; color: #e11d2e; text-transform: uppercase; letter-spacing: .6px; }
p { margin: 0 0 3mm; }
ul, ol { margin: 0 0 3mm; padding-left: 5.5mm; }
li { margin-bottom: 1.4mm; }
section { break-before: page; }
section.flow { break-before: auto; }
.cover { height: 296.5mm; width: 210mm; background: #0a0b10 radial-gradient(circle at 80% 8%, #3a0a12 0, #0a0b10 55%); color: #fff;
  position: relative; padding: 26mm 20mm; break-after: page; overflow: hidden; }
.cover .banner { width: 120mm; margin-bottom: 30mm; }
.cover .kicker { color: #ff3b4e; letter-spacing: 3px; font-weight: 800; font-size: 10pt; text-transform: uppercase; }
.cover h1 { color: #fff; border: 0; font-size: 46pt; line-height: 1.02; margin: 4mm 0 4mm; letter-spacing: -1.5px; }
.cover .sub { font-size: 16pt; color: #c9ccd8; margin-bottom: 10mm; max-width: 140mm; }
.cover .ed { display: inline-block; padding: 2.4mm 7mm; border-radius: 99px; font-weight: 800; letter-spacing: 2px; font-size: 13pt; }
.cover .ed.plus { background: linear-gradient(90deg,#7c3aed,#a855f7); }
.cover .ed.basic { background: linear-gradient(90deg,#1d4ed8,#3b82f6); }
.cover .meta { position: absolute; left: 20mm; bottom: 24mm; color: #9aa0b4; font-size: 10pt; line-height: 1.7; }
.cover .meta b { color: #fff; }
.cover .emblem { position: absolute; right: -18mm; bottom: -20mm; width: 120mm; opacity: .09; }
.toc { list-style: none; padding: 0; counter-reset: t; }
.toc li { display: flex; padding: 2mm 0; border-bottom: 1px dotted #c4c7d3; font-size: 11pt; counter-increment: t; }
.toc li::before { content: counter(t) "."; width: 9mm; color: #e11d2e; font-weight: 800; }
figure { margin: 4mm 0 5mm; break-inside: avoid; text-align: center; }
figure img { max-width: 100%; border-radius: 9px; border: 1px solid #232733; box-shadow: 0 3px 14px rgba(0,0,0,.28); }
figure.small img { max-width: 54%; }
figure.mid img { max-width: 76%; }
figure.tiny img { max-width: 42%; }
figcaption { font-size: 8.8pt; color: #62677a; margin-top: 2mm; }
.legend { list-style: none; padding: 0; margin: 2mm 0 4mm; columns: 1; }
.legend li { display: flex; gap: 3mm; align-items: flex-start; margin-bottom: 2mm; break-inside: avoid; }
.num { flex: none; width: 6.2mm; height: 6.2mm; border-radius: 50%; background: #e11d2e; color: #fff; font-weight: 800;
  font-size: 8.6pt; display: inline-flex; align-items: center; justify-content: center; margin-top: .4mm; }
.legend.two { columns: 2; column-gap: 8mm; }
.steps { list-style: none; counter-reset: s; padding: 0; }
.steps li { counter-increment: s; position: relative; padding: 1.8mm 3mm 1.8mm 12mm; margin-bottom: 1.6mm; background: #f4f5f9;
  border-radius: 8px; break-inside: avoid; }
.steps li::before { content: counter(s); position: absolute; left: 3mm; top: 2.2mm; width: 6.4mm; height: 6.4mm; border-radius: 50%;
  background: #e11d2e; color: #fff; font-weight: 800; font-size: 9pt; text-align: center; line-height: 6.4mm; }
.callout { border-left: 4px solid #e11d2e; background: #fff4f5; padding: 2.5mm 4mm; border-radius: 0 8px 8px 0; margin: 3mm 0 4mm; break-inside: avoid; }
.callout p { margin: 1mm 0 0; }
.callout.tip { border-color: #16a34a; background: #effaf2; }
.callout.warn { border-color: #d97706; background: #fff8eb; }
.callout.plus { border-color: #7c3aed; background: #f5f0ff; }
table { border-collapse: collapse; width: 100%; margin: 2mm 0 4mm; font-size: 9.6pt; break-inside: avoid; }
th { background: #0c0d12; color: #fff; text-align: left; padding: 2mm 3mm; font-weight: 700; }
td { padding: 2mm 3mm; border-bottom: 1px solid #e3e5ee; vertical-align: top; }
tr:nth-child(even) td { background: #f8f9fc; }
td.c, th.c { text-align: center; }
kbd { background: #eceef5; border: 1px solid #c9cddc; border-bottom-width: 2px; border-radius: 4px; padding: 0 1.6mm; font-family: inherit;
  font-size: 9pt; font-weight: 700; }
code { background: #eceef5; border-radius: 4px; padding: .2mm 1.6mm; font-family: 'JetBrains Mono','Menlo',Consolas,monospace; font-size: 9pt; }
pre { background: #0c0d12; color: #e8eaf2; padding: 3mm 4mm; border-radius: 8px; font-size: 9.4pt; overflow: hidden; }
pre code { background: none; color: inherit; padding: 0; }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; }
.card { border: 1px solid #e3e5ee; border-radius: 10px; padding: 3mm 4mm; break-inside: avoid; }
.card h4 { margin: 0 0 1.5mm; font-size: 10.6pt; }
.badge { display: inline-block; padding: .3mm 2.4mm; border-radius: 99px; font-size: 8pt; font-weight: 800; letter-spacing: .6px; color: #fff; }
.badge.plus { background: #7c3aed; } .badge.basic { background: #2563eb; }
.small { font-size: 9pt; color: #62677a; }
"""

# ───────────────────────────── contenido ─────────────────────────────

def portada(ed: str, im: dict) -> str:
    plus = ed == "plus"
    nombre = "PLUS" if plus else "BASIC"
    return f"""
<div class="cover">
  <img class="banner" src="{im.get('logo_banner','')}">
  <div class="kicker">Manual de usuario</div>
  <h1>AutoPrevias</h1>
  <div class="sub">{'Todas las funciones de estudio: edición avanzada, firma, modo promo, lote y más.' if plus else 'Genera previas profesionales de tus tracks en un solo clic.'}</div>
  <span class="ed {ed}">EDICIÓN {nombre}</span>
  <div class="meta"><b>Radical Records</b><br>Versión {VERSION} · {fecha_larga()}<br>Soporte: {SUPPORT}</div>
  <img class="emblem" src="{im.get('logo_emblem','')}">
</div>"""


def indice(plus: bool) -> str:
    items = ["Qué es AutoPrevias", "Instalación (macOS y Windows)", "Activar tu licencia", "Recorrido por la interfaz",
             "Tu primera previa, paso a paso", "Forma de onda, cortes, reproductor y modo Estudio",
             "Ajustes de exportación"]
    if plus:
        items += ["Editor avanzado: cortes, BPM y estructura", "Efectos, Voice Drop y Modo promo",
                  "Firma, carátula y presets propios", "Lote y Recientes"]
    else:
        items += ["Historial de pistas recientes", "Pasar a la edición Plus"]
    items += ["Actualizaciones, licencia e idioma", "Atajos de teclado", "Solución de problemas", "Soporte y licencias de terceros"]
    lis = "".join(f"<li>{t}</li>" for t in items)
    return f'<section class="flow" style="break-before:auto"><h1>Contenido</h1><ul class="toc">{lis}</ul></section>'


def s_intro(ed: str, plus: bool) -> str:
    inc = ("Exportación en <b>MP3 320 kbps</b> con metadatos, análisis de BPM y tonalidad, previas de 60 s y 2 min, "
           "<b>vídeo animado Radical Neón</b> (con marca de agua), forma de onda con cortes ajustables, <b>efectos Flanger y Filter Sweep</b> que colocas tú sobre la onda, reproductor A/B y actualizaciones automáticas." if not plus else
           "Todo lo de Basic y además: exportación <b>WAV 24 bit / FLAC / MP3</b>, editor avanzado de cortes y BPM, efectos en la onda y Master LUFS, "
           "<b>Voice Drop</b>, <b>Modo promo antifugas</b>, firma y carátula, presets propios, historial, lote y vídeo animado Radical Neón <b>sin marca de agua</b>, con tu propia imagen, onda de sonido y final a tu elección.")
    return f"""
<section><h1>1. Qué es AutoPrevias</h1>
<p><b>AutoPrevias</b> es la herramienta de <b>Radical Records</b> para crear <b>previas profesionales</b> de tus temas. Arrastras un track, la
aplicación analiza su estructura (intro, subidas, <i>drops</i>, descansos), calcula los mejores fragmentos y construye una previa lista para enviar a
promotores, sellos, DJs o redes sociales.</p>
<h3>Qué hace por ti</h3>
<ul>
<li><b>Detecta el BPM y la tonalidad</b> (sistema Camelot) del tema.</li>
<li><b>Encuentra los drops</b> y las secciones clave, y propone los cortes ideales.</li>
<li><b>Une los fragmentos</b> con transiciones cuidadas, sin saltos de ritmo.</li>
<li><b>Exporta</b> la previa con el nombre, los metadatos y la carátula que elijas.</li>
</ul>
<h3>Qué incluye la edición {'Plus' if plus else 'Basic'}</h3>
<p>{inc}</p>
<h3>Formatos de audio que puedes cargar</h3>
<p><code>WAV</code> · <code>MP3</code> · <code>FLAC</code> · <code>AIFF</code> · <code>M4A</code></p>
<h3>Requisitos del sistema</h3>
<table><tr><th>Sistema</th><th>Requisito</th></tr>
<tr><td>macOS</td><td>Mac con chip Apple Silicon (M1, M2, M3, M4) — macOS 12 o superior</td></tr>
<tr><td>Windows</td><td>Windows 10 u 11 de 64 bits</td></tr>
<tr><td>Procesador</td><td>Cuantos más núcleos, más rápido analiza y genera vídeo (4 o más recomendados). El ajuste <b>⚙ → Rendimiento</b> controla cuántos usa.</td></tr>
<tr><td>Memoria y espacio</td><td>8 GB de RAM recomendados · 600 MB de espacio libre</td></tr>
<tr><td>Internet</td><td>Solo para activar la licencia, la verificación automática (al abrir la app y cada pocas horas; puedes trabajar hasta 14 días sin conexión) y buscar actualizaciones</td></tr></table>
</section>"""


def s_install(ed: str) -> str:
    cap = "Plus" if ed == "plus" else "Basic"
    buy = L.short(L.url_for(ed))
    return f"""
<section><h1>2. Instalación</h1>
<p>Tras tu compra en la tienda de Radical Records (<b>{buy}</b>) descarga desde Payhip el instalador de tu edición (<b>{cap}</b>):</p>
<table><tr><th>Sistema</th><th>Archivo</th></tr>
<tr><td>macOS (Apple Silicon)</td><td><code>AutoPrevias-{cap}-macOS-arm64.dmg</code></td></tr>
<tr><td>Windows (64 bits)</td><td><code>AutoPrevias-{cap}-Windows-x64-Setup.exe</code></td></tr></table>
<h3>🍏 En macOS</h3>
{steps(["Haz doble clic en el archivo <code>.dmg</code> para abrirlo.",
        "Arrastra el icono de <b>AutoPrevias</b> a la carpeta <b>Aplicaciones</b>.",
        "Expulsa la imagen de disco desde el Finder.",
        "La primera vez, macOS puede avisar de que no puede verificar al desarrollador (la app no usa el certificado de pago de Apple). Abre la app <b>Terminal</b> y ejecuta:"])}
<pre><code>xattr -cr /Applications/AutoPrevias.app</code></pre>
<p>Después ábrela con doble clic con normalidad. <b>Alternativa sin Terminal:</b> abre la app, pulsa <i>Cancelar</i> en el aviso,
ve a <i>Ajustes del Sistema → Privacidad y seguridad</i>, y pulsa <b>«Abrir de todos modos»</b>.</p>
<h3>🪟 En Windows</h3>
{steps(["Haz doble clic en el instalador <code>.exe</code>.",
        "Si aparece la pantalla azul <b>«Windows protegió su PC»</b> (SmartScreen), pulsa <b>«Más información»</b> y después <b>«Ejecutar de todas formas»</b>. Solo ocurre la primera vez.",
        "Elige el idioma del asistente, la carpeta de instalación y los accesos directos, y pulsa <b>Instalar</b>.",
        "Al terminar, pulsa <b>Completar</b> para abrir AutoPrevias."])}
</section>"""


def s_activ(ed: str, im: dict) -> str:
    cap = "Plus" if ed == "plus" else "Basic"
    buy = L.short(L.url_for(ed))
    return f"""
<section><h1>3. Activar tu licencia</h1>
<p>La primera vez que abras AutoPrevias verás la pantalla de activación. Necesitas la <b>clave de licencia {cap}</b> que recibiste por correo
al comprar en la tienda de Radical Records (<b>{buy}</b>).</p>
{fig(im.get('10_activacion',''), 'Pantalla de activación (se muestra vacía; tu clave es personal)', 'tiny')}
{steps(["Copia la clave del correo de compra.", "Pégala en el campo de la pantalla de activación.",
        "Pulsa <b>Activar licencia</b>. Hace falta conexión a Internet solo en este momento.",
        "Listo: AutoPrevias se abre y ya no volverá a pedirte la clave."])}
<h3>Cada clave es de su edición</h3>
<p>La clave de <b>Basic</b> solo activa AutoPrevias Basic y la de <b>Plus</b> solo activa AutoPrevias Plus. Si usas un instalador que no corresponde a tu compra,
la app te avisa y no se activa nada: descarga el instalador correcto en la tienda de Radical Records.</p>
<h3>Licencias de 3 y de 12 meses</h3>
<p>Cada edición se vende en <b>3 meses</b> y en <b>12 meses</b>. La licencia cuenta desde el día en que <b>activas la clave</b> y no hay cobros automáticos:
cuando caduca decides si compras otra. En <b>⚙</b> ves <b>«Caduca el … · quedan X días»</b> y los botones <b>Renovar</b>; cuando quedan 7 días o menos AutoPrevias te avisa una vez al día.
Al caducar, la clave deja de valer en ese equipo y aparece el menú <b>«Tu licencia ha caducado»</b>: compra una licencia nueva en Payhip ({buy}), pulsa <b>Ya tengo una clave nueva</b> y actívala
en la pantalla de activación. Las licencias compradas antes de la versión 6 son permanentes.</p>
<h3>Una licencia = un equipo</h3>
<p>Tu clave puede estar activa en <b>un solo ordenador a la vez</b>. Si ya la usas en uno, no se podrá activar en otro hasta que la
desactives allí (<b>⚙ → Desactivar licencia en este equipo</b>, que la libera al instante) o pasen 15 días sin que ese equipo
se conecte. Si un ordenador se avería, escríbenos y la liberamos. El equipo se identifica con un código anónimo: no se envía ningún dato personal.</p>
<h3>Cómo funciona después</h3>
<table><tr><th>Situación</th><th>Qué ocurre</th></tr>
<tr><td>Con Internet</td><td>AutoPrevias se verifica sola con el servidor cada vez que la abres y cada 6 horas, en segundo plano. <b>No vuelve a pedirte la clave.</b></td></tr>
<tr><td>Sin Internet</td><td>Puedes seguir trabajando con normalidad hasta <b>14 días</b> desde la última verificación (periodo de gracia).</td></tr>
<tr><td>Más de 14 días sin conexión</td><td>Al abrir, la app se verifica sola. Si sigues sin Internet te pide conectarte (<i>Reintentar</i> / <i>Salir</i>); no necesitas escribir la clave otra vez.</td></tr></table>
{tip(f"Cada instalador lleva su edición incluida: el instalador {cap} solo acepta claves {cap}. Tu clave es personal: no la compartas ni la publiques; si crees que alguien la ha visto, escribe a " + SUPPORT + ".", "warn")}
</section>"""


def s_interfaz(ed: str, plus: bool, im: dict) -> str:
    tools = ("«Recientes», «Modo Lote» y «Firmar tema entero»." if plus else
             "«Recientes»; Lote y Firmar tema aparecen con candado (🔒): son de Plus.")
    l1 = [("Elegir archivo", "elige un track desde tu ordenador (también puedes arrastrarlo a cualquier parte de la ventana)."),
          ("🧰 Herramientas", "menú con " + tools),
          ("❓ Ayuda", "guía de 2 minutos, atajos de teclado y escribir a soporte."),
          ("⚙", "versión, licencia, idioma, tema de la app, rendimiento, actualizaciones y «Abrir siempre en modo Estudio»."),
          ("ES / EN", "cambia el idioma de la interfaz (castellano por defecto)."),
          ("Distintivo de edición", f"te indica que trabajas con la edición {'PLUS' if plus else 'BÁSICA'}."),
          ("Guía de 2 minutos", "repite el recorrido guiado por toda la app cuando quieras.")]
    ldest = [("Redes sociales", "15 s, MP3 y vídeo vertical 9:16."),
             ("Sellos y A&R (recomendado)", "60 s" + (", WAV de alta calidad" if plus else ", MP3 320k") + " con carátula y etiquetas."),
             ("Saltar este paso", "va directo a la previa sin aplicar ningún destino."),
             ("Otro tema", "vuelve a elegir un archivo.")]
    if plus:
        l2 = [("Forma de onda", "tu track con las secciones coloreadas, los cortes y los efectos que arrastres."),
              ("Reproductor", "escucha la pista original o la previa generada (A/B)."),
              ("Datos del tema", "duración, BPM (doble clic para corregirlo), tonalidad y drops."),
              ("¿Cuánto debe durar?", "60 s o 2 min, con la duración real de tu previa y el botón «Ajustar»."),
              ("Cómo suena el principio y el final", "interruptores para el arranque y el frenazo de vinilo, y la <b>Variación de BPM</b> en un clic."),
              ("Retocar con más detalle", "cortes exactos, orden, variación de BPM, estructura, presets y los segundos del vinilo."),
              ("Siguiente: elegir formatos", "pasa al paso ③ Exportar.")]
        l3 = [("MP3 320k", "formato ligero para correo y redes."), ("WAV · FLAC", "máxima calidad para sellos y masters."),
              ("Vídeo para redes", "vídeo animado: elige formato, fondo (animado o tu foto) y «Ver cómo queda»."),
              ("Modo promo", "tu firma de voz repetida y MP3 128 kbps."),
              ("Nombre y carpeta", "cómo se llama la previa y dónde se guarda."),
              ("Firma y carátula", "artista, sello y portada incrustados; «Editar» abre todos los datos."),
              ("GENERAR PREVIA", "resumen de lo que se creará y botón para exportar."),
              ("Volver a la previa", "regresa al paso ②.")]
    else:
        l2 = [("Forma de onda", "tu track con las secciones coloreadas, los cortes y los efectos que arrastres."),
              ("Reproductor", "escucha la pista original o la previa generada (A/B)."),
              ("Datos del tema", "duración, BPM (doble clic para corregirlo), tonalidad y drops."),
              ("¿Cuánto debe durar?", "60 s o 2 min, con la duración real de tu previa y el botón «Ajustar»."),
              ("Retocar con más detalle", "ordena y mueve los cortes y elige dónde empieza la previa."),
              ("Siguiente: elegir formatos", "pasa al paso ③ Exportar.")]
        l3 = [("MP3 320k", "formato ligero con metadatos."),
              ("Vídeo para redes", "vídeo animado con marca de agua: elige formato y «Ver cómo queda»."),
              ("Nombre y carpeta", "cómo se llama la previa y dónde se guarda."),
              ("GENERAR PREVIA", "resumen de lo que se creará y botón para exportar."),
              ("Volver a la previa", "regresa al paso ②.")]
    return f"""
<section><h1>4. Recorrido por la interfaz</h1>
<p>AutoPrevias te guía en <b>tres pasos</b>: <b>① Tu tema</b> (cargarlo y analizarlo), <b>② Tu previa</b> (duración, cortes, efectos) y
<b>③ Exportar</b> (formatos, vídeo y GENERAR). Arriba ves siempre una cinta con los pasos; puedes pulsar cualquiera para ir y volver sin perder nada.</p>
<h3>Pantalla de inicio</h3>
{fig(im.get('01_bienvenida_anot',''), 'Pantalla de inicio de AutoPrevias')}
{legend(l1)}
<section class="flow" style="break-before:page">
<h3>Paso ② · Tu previa</h3>
{fig(im.get('03_cargada_anot',''), 'Paso ②: la previa lista para revisar')}
{legend(l2, 'two')}
</section>
<section class="flow" style="break-before:page">
<h3>Paso ③ · Exportar</h3>
{fig(im.get('03b_exportar_anot',''), 'Paso ③: qué quieres crear')}
{legend(l3, 'two')}
</section></section>"""


def s_primera(ed: str, plus: bool, im: dict) -> str:
    extra = (" Si quieres retocar algo, abre <b>Retocar con más detalle</b> (ver capítulo 8)." if plus else "")
    return f"""
<section><h1>5. Tu primera previa, paso a paso</h1>
{steps(["<b>Carga el track.</b> Arrástralo a la ventana o pulsa <b>Elegir archivo…</b> y elígelo.",
        "<b>Espera al análisis.</b> AutoPrevias detecta BPM, tonalidad, drops y secciones. Verás una barra de progreso; suele tardar unos segundos.",
        "<b>Revisa tu previa (paso ②).</b> En la forma de onda aparecen coloreados los fragmentos que formarán la previa; arriba ves BPM, tonalidad, drops y la duración estimada. Si quieres otra duración, pulsa <b>60 s</b> o <b>2 min</b>; los cortes se recalculan al instante." + extra,
        "<b>Escúchala (opcional).</b> Con el reproductor puedes oír la pista original y, tras generarla, la previa.",
        "<b>Pulsa «Siguiente: elegir formatos».</b> En el paso ③ marca lo que quieres crear (MP3, vídeo para redes…), revisa el nombre y la carpeta.",
        "<b>Pulsa GENERAR PREVIA.</b> AutoPrevias construye la previa y la exporta; al terminar te avisa con una tarjeta y una notificación.",
        "<b>Listo.</b> Pulsa <b>Abrir carpeta</b> para ver los archivos o <b>Generar otra previa</b> para continuar."])}
{fig(im.get('02_analisis',''), 'Pantalla de análisis: porcentaje real, onda del tema, pasos y BPM/tonalidad en cuanto se conocen', 'mid')}
<p>Mientras se analiza el tema verás un anillo de progreso alrededor del logo, la onda de tu tema que se va «encendiendo», los cuatro pasos (<b>Audio → BPM y tono → Estructura → Previa</b>) y, en cuanto se conocen, el <b>BPM</b> y la <b>tonalidad</b>. El porcentaje es <b>real y avanza suave</b>: AutoPrevias aprende lo que tarda cada paso en tu ordenador. Al llegar al 100 % pasa sola a tu previa. Al terminar de <b>exportar</b>, una pequeña animación de «¡previa lista!» (un círculo con su ✓) te confirma que ya está.</p>
</section>
<section class="flow">
{fig(im.get('08_generada_anot',''), 'Previa generada: la ves y la oyes en la propia app')}
{legend([("Aviso de previa lista", "indica el archivo que estás viendo y oyendo."),
         ("Abrir carpeta", "abre la carpeta de destino en el Finder / Explorador de archivos."),
         ("Volver a Exportar", "regresa al paso ③ por si quieres más formatos.")])}
{tip("Al terminar, AutoPrevias te lleva solo al paso ② con un aviso verde: el reproductor cambia a la pestaña <b>Previa Generada</b> y la onda muestra la previa ya montada, para que la <b>veas y la oigas</b> sin buscarla (con «Volver a Exportar» regresas al paso ③). Con la pestaña <b>Pista Original</b> puedes volver a comparar (A/B).")}
{tip("Al terminar, el sistema te muestra una <b>notificación con el logo de AutoPrevias</b>. Si la pulsas, se abre la carpeta donde se ha guardado la previa.")}
</section>"""


def s_onda(ed: str, plus: bool, im: dict) -> str:
    return f"""
<section><h1>6. Forma de onda, cortes y reproductor</h1>
<h3>La forma de onda</h3>
{fig(im.get('z_waveform',''), 'Forma de onda con tres cortes activos')}
<p>La onda muestra todo el tema. Las <b>zonas coloreadas</b> son los fragmentos que formarán la previa; las oscuras están descartadas.</p>
<ul>
<li>Las <b>líneas verdes</b> marcan el inicio de cada corte y las <b>rojas</b>, el final. <b>Arrástralas</b> para ajustar qué parte entra en la previa.</li>
<li>La leyenda inferior indica el tipo de sección detectada: <b>Intro</b>, <b>Descanso</b>, <b>Subida</b>, <b>Drop</b> y <b>Outro</b>.</li>
<li><b>Zoom:</b> con los botones <b>−</b> / <b>+</b>, con {kbd('Ctrl/⌘')} y la rueda del ratón o pellizcando el trackpad; la onda se acerca justo donde tienes el ratón. El indicador <b>100%</b> vuelve a la vista completa.</li>
<li>Al <b>pasar el ratón</b> por la onda ves el <b>minuto exacto</b> y la parte del tema (Intro, Subida, Drop…).</li>
<li>Mientras suena el tema, la onda <b>late</b> con cada golpe de bombo.</li>
<li>Haz clic en la onda para saltar a cualquier punto de la reproducción.</li>
</ul>
<h3>Nombres, orden y punto de inicio de los cortes</h3>
{fig(im.get('z_cortes_basic' if not plus else 'z_04_editor_cortes',''), 'Editor de cortes: nombres, orden y punto de inicio')}
<p>Cada corte se crea con su nombre: <b>Corte 1</b>, <b>Corte 2</b>, <b>Corte 3</b>… Ese nombre es fijo, aunque cambies el orden. Abre
<b>«Retocar con más detalle»</b> (paso ②) para verlos en una tabla:</p>
<ul>
<li><b>▲ ▼</b> cambian el <b>orden</b> en que suenan en la previa (por ejemplo, que el drop suene primero). La primera columna indica el orden («1º · Corte 2»).</li>
<li><b>«La previa empieza»</b>: <b>⏮ Al inicio del tema</b> lleva el primer corte al principio de la canción y <b>⏺ A mitad del tema</b> lo coloca a la mitad (siempre ajustado a un compás). Para cualquier otro punto, <b>arrastra el primer corte</b> sobre la forma de onda o cambia sus segundos en la tabla.</li>
<li>El botón <b>✂ + Corte</b>, justo debajo de la onda, añade un corte nuevo de 16 s <b>con un clic</b>: lo pone donde está el cursor de reproducción (o en el primer hueco libre) y luego lo arrastras y estiras sobre la onda. También puedes <b>añadir</b> cortes desde el editor, <b>quitarlos</b> con ✕ y escuchar cada uno con ▶ (suena desde su inicio hasta su final). Los mismos botones <b>▶ ✕</b> están sobre cada corte en la propia onda. Siempre queda al menos un corte. Los presets rápidos (<i>Estándar AI</i>, <i>Solo Drops</i>, <i>Intro corta 15 s</i>) recolocan los cortes de golpe.</li>
<li>Cada corte lleva su <b>etiqueta</b> con el orden, el nombre y lo que dura. En temas largos, si hay varios cortes juntos, las etiquetas se reparten en filas o se acortan para no pisarse.</li>
</ul>
{f"""<h3>Cómo empieza y cómo acaba la previa</h3>
{fig(im.get('z_startend',''), 'Tarjeta «Cómo empieza y cómo acaba la previa»: arranque y final a tu elección')}
<p>En el paso ② tienes estos dos interruptores, siempre a la vista. Cada extremo se elige por separado:</p>
<table><tr><th>Interruptor</th><th>Qué hace</th></tr>
<tr><td><b>Arrancar como un disco de vinilo</b> (activado)</td><td>La previa arranca como un disco que coge velocidad: de 0 BPM al tempo del tema en 1 segundo.</td></tr>
<tr><td><b>Arrancar como un disco de vinilo</b> (apagado)</td><td>La previa empieza ya a los BPM originales, sin efecto.</td></tr>
<tr><td><b>Acabar frenando</b> (activado)</td><td>La previa acaba como un disco que se para: del tempo a 0 BPM en 1 segundo.</td></tr>
<tr><td><b>Acabar frenando</b> (apagado)</td><td>La previa acaba a los BPM originales, sin frenazo (queda solo el fundido final).</td></tr></table>
<p>Para cambiar los <b>segundos</b> del arranque y del frenazo (de 0,5 a 6 s), abre <b>«Retocar con más detalle»</b>.</p>
<p>Tu elección se guarda en los presets y en «Reabrir proyecto». En Basic la previa siempre arranca y acaba con el efecto de vinilo de 1 s.</p>""" if plus else ""}
<h3>Efectos en la onda (Flanger y Filter Sweep)</h3>
{fig(im.get('z_efectos',''), 'Efectos colocados sobre la onda: tarjetas para arrastrar, bloques en la onda y ajustes del efecto elegido')}
<p>Debajo de la onda están las <b>tarjetas de efecto</b>. Tú decides <b>qué efecto</b>, <b>dónde empieza</b> y <b>cuánto dura</b>; AutoPrevias no coloca nada por su cuenta.</p>
<table><tr><th>Efecto</th><th>Qué hace</th></tr>
<tr><td><b>🌀 Flanger</b></td><td>Flanger analógico estéreo con modulación LFO.</td></tr>
<tr><td><b>🌊 Filter Sweep ↗</b></td><td>Barrido de filtro hacia arriba: va quitando graves y sube la tensión (ideal antes de un drop).</td></tr>
<tr><td><b>🌊 Filter Sweep ↘</b></td><td>Barrido hacia abajo: el filtro se abre y los graves vuelven poco a poco.</td></tr></table>
{steps(["<b>Arrastra</b> una tarjeta hasta la onda y suéltala donde quieras que empiece (o <b>púlsala</b> para ponerla donde está el cursor de reproducción). Mientras arrastras ves el hueco que ocupará y se ajusta solo al pulso más cercano.",
        "<b>Muévelo</b> arrastrando el bloque y <b>estira sus bordes</b> para elegir la duración, igual que haces con los cortes. Si hay dos efectos a la vez, se colocan en dos filas.",
        "Con el bloque seleccionado, la fila de abajo te deja afinar el <b>inicio</b>, la <b>duración</b> y la <b>intensidad</b>. El efecto <b>se oye al darle al play</b> en el reproductor (o al ▶ de un corte), sin generar la previa, y <b>entra y sale poco a poco</b> para que no suene de golpe. <b>Quitar</b> (o la tecla " + kbd('Supr') + ", o clic derecho sobre el bloque) lo borra; <b>Quitar todos</b> limpia la onda."])}
{tip("El efecto se queda pegado a su trozo del tema: si cambias el orden de los cortes, sigue sonando en ese mismo trozo. Si lo dejas <b>fuera de los cortes</b> verás el bloque apagado y no sonará. Los efectos pertenecen a este tema: no se guardan en los presets, pero sí en «Reabrir proyecto».", "tip")}
<h3>El reproductor</h3>
{fig(im.get('z_player',''), 'Reproductor con pestañas Pista Original / Previa Generada')}
<ul>
<li>El <b>vinilo</b> de la izquierda lleva la carátula del tema y <b>gira</b> mientras suena (púlsalo para reproducir o pausar).</li>
<li>Pestañas <b>Pista Original</b> y <b>Previa Generada</b>: elige qué quieres escuchar.</li>
<li><b>⇄ Comparar</b> (tecla {kbd('C')}): cuando ya has generado la previa, salta entre la previa y el original en el <b>mismo momento del tema</b> y sin parar la música, para oír la diferencia.</li>
<li>Botones de retroceso, parada, reproducir/pausa, avance y repetición; vúmetro estéreo (L/R) y volumen.</li>
<li>Barra de progreso: arrástrala o haz clic para moverte por el tema.</li>
</ul>
<h3>Los datos del tema</h3>
{fig(im.get('z_stats',''), 'Datos del tema: duración, BPM, clave Camelot y drops')}
<p><b>BPM</b> y <b>Clave / Camelot</b> te sirven para mezclar y catalogar. Si el BPM detectado no es el correcto (por ejemplo, el doble o la mitad),
<b>haz doble clic en la etiqueta BPM</b> e introduce el valor real: la previa se recalcula con el nuevo tempo.</p>
<h3>La duración de la previa</h3>
{fig(im.get('z_presets',''), 'Dos duraciones para elegir con un clic')}
<table><tr><th>Opción</th><th>Para qué sirve</th></tr>
<tr><td><b>60 s · Para sellos y A&amp;R</b></td><td>Más recorrido del tema, ideal para sellos y A&amp;R.</td></tr>
<tr><td><b>2 min · Club</b></td><td>Previa de dos minutos con intro, subida y drops.</td></tr></table>
<p>Debajo de los botones, una <b>barra</b> te dice cuánto dura <b>de verdad</b> tu previa con los cortes que tienes ahora. La cuenta incluye la variación de BPM y el vinilo del principio y del final. Si te pasas (es fácil en temas
muy largos: mover un poco un borde son muchos segundos), la barra se pone naranja y aparece el botón <b>Ajustar a 2 min</b> (o a 60 s), que acorta tus
cortes hasta esa duración <b>sin cambiarlos de sitio ni de orden</b>.</p>
<h3>Modo Estudio (para quien ya domina la app)</h3>
<p>El asistente es lo más fácil para empezar. Si prefieres verlo todo a la vez, pulsa <b>Ctrl/⌘ + E</b> (o activa <b>⚙ → Abrir siempre en modo Estudio</b>): el asistente se
sustituye por <b>una sola vista</b> con el reproductor arriba, la forma de onda con sus cortes y efectos en el centro y, abajo, los formatos, el nombre y <b>GENERAR</b>.</p>
{fig(im.get('18_estudio_anot',''), 'Modo Estudio')}
{legend([("Reproductor", "con los datos del tema."), ("Deshacer", "deshace el último cambio de cortes o efectos (también Ctrl/⌘ + Z)."),
         ("Rehacer", "lo vuelve a poner (Ctrl/⌘ + Mayús + Z o Ctrl/⌘ + Y)."), ("Menú de herramientas", "Cortes, Efectos, Tempo, Firma, Vídeo y Presets" if plus else "Cortes y Vídeo"),
         ("Forma de onda", "con los carriles de cortes y efectos."), ("GENERAR PREVIA", "siempre a mano en la barra de abajo.")])}
<p>Cada herramienta del menú lateral abre su panel debajo de la onda. Para volver al asistente, pulsa <b>Salir del Estudio</b> o <b>Ctrl/⌘ + E</b>.</p>
</section>"""


def s_export(ed: str, plus: bool, im: dict) -> str:
    if plus:
        fmts = ("<li><b>WAV 24 bit</b> — máxima calidad, con firma y carátula incrustadas.</li>"
                "<li><b>MP3 320 kbps</b> — ligero y compatible con todo (128 kbps en Modo promo).</li>"
                "<li><b>FLAC</b> — sin pérdidas y más pequeño que el WAV.</li>"
                "<li><b>Vídeo animado Radical Neón</b> — MP4 con tu carátula (o tu foto), onda de sonido y destellos al ritmo del bombo, en formato vertical 9:16 (TikTok / Reels), cuadrado 1:1 o horizontal 16:9 (YouTube).</li>")
    else:
        fmts = ("<li><b>MP3 320 kbps</b> — máxima calidad MP3, con metadatos, compatible con cualquier reproductor.</li>"
                "<li><b>Vídeo animado Radical Neón</b> — MP4 hecho a partir de tu previa en MP3, en 9:16, 1:1 o 16:9. En la edición Basic lleva una marca de agua pequeña y termina con «Generado por AutoPrevias · Radical Records» o con un fundido a negro, como prefieras.</li>")
    banner_txt = " y un <b>texto de banner</b> (por ejemplo, <i>RADICAL RECORDS · PROMO EXCLUSIVA</i>)" if plus else ""
    video_section = (
        "<h3>Vídeo animado Radical Neón</h3>"
        "<p>Marca la tarjeta <b>🎬 Vídeo para redes</b> y se exportará, junto al audio, un MP4 animado al estilo Radical Records: tu <b>carátula</b> con resplandor neón, "
        "el título, artista, BPM y tonalidad, un <b>analizador de espectro</b> que baila con la música y destellos que golpean con el bombo, con un golpe "
        "especial cuando entra el drop. Elige el formato —<b>9:16</b> (TikTok / Reels), <b>1:1</b> (Instagram) o <b>16:9</b> (YouTube)—, la <b>paleta de color</b>"
        + banner_txt + ".</p>"
        "<p>La tarjeta del vídeo es muy sencilla: elige el <b>formato</b> con las tres pastillas (<b>9:16</b>, <b>1:1</b> o <b>16:9</b>; puedes marcar <b>uno, dos o los tres a la vez</b> y se genera "
        "<b>un vídeo por cada formato</b>, por ejemplo «… 9x16.mp4»), elige el <b>FONDO</b> —<b>🎨 Animado</b> (tu carátula late con la música, no tienes que hacer nada más)"
        + (" o <b>🖼 Mi foto…</b> (te pide una sola foto para todos los formatos; si no tiene la forma del vídeo, se ve entera sobre un fondo desenfocado)" if plus else "; usar tu propia foto es de Plus") +
        "— y pulsa <b>👁 Ver cómo queda</b>. Todo lo demás (<b>color</b>, <b>título</b> y <b>final</b>) está plegado en <b>Más opciones ▾</b>, solo si quieres afinar.</p>"
        + fig(im.get('z_video', ''), 'Ajustes del vídeo' + (' (edición Plus)' if plus else ' (edición Basic, con las opciones de Plus bloqueadas)')) +
        "<p>En <b>Más opciones</b>, en el campo <b>Título</b> escribes el nombre que sale en el centro del vídeo; si lo dejas vacío se usa el nombre de la pista. Pulsa "
        "<b>👁 Ver cómo queda</b> para ver unos segundos del vídeo (con sonido y a baja resolución) con tus ajustes antes de generarlo. Como el vídeo se hace "
        "a partir de la previa, al marcarlo el <b>MP3 se exporta siempre</b>.</p>"
    )
    if plus:
        video_section += (
            "<h3>El final del vídeo</h3>"
            "<p>La edición <b>Plus</b> no lleva marca de agua y te deja elegir cómo termina el vídeo con el selector <b>Final</b>:</p>"
            "<ul><li><b>Firma AutoPrevias + enlace</b> — cierre con el logo de Radical Records, «Generado por AutoPrevias · Radical Records» y el enlace de compra.</li>"
            "<li><b>Fundido a negro</b> — la imagen se oscurece suavemente al terminar.</li>"
            "<li><b>Sin cierre</b> — el vídeo acaba cortado a la vez que el audio.</li>"
            "<li><b>Mi imagen</b> — el vídeo termina con la imagen que elijas (tu logo, el cartel del sello…) y un texto opcional debajo.</li></ul>"
            "<h3>Estilo del vídeo: tu propia imagen</h3>"
            "<p>En <b>Más opciones</b>, con el selector <b>Look</b> eliges un aspecto listo con un clic: <b>Neón clásico</b>, <b>Foto + barras abajo</b>, <b>Foto + círculo en el centro</b>, "
            "<b>Foto y título</b> o <b>Solo la foto</b>. Con los looks de foto, AutoPrevias te pide tu imagen, o puedes <b>arrastrar una imagen sobre la tarjeta</b> del vídeo "
            "y se usa de fondo al instante en todos los formatos.</p>"
            "<p>Pulsa <b>⚙ Personalizar…</b> para ajustarlo todo, con una <b>vista previa en vivo</b> que cambia al tocar cada opción y que puedes ver en los tres formatos. Es una función exclusiva de Plus:</p>"
            "<ul><li><b>Fondo:</b> la plantilla Neón de siempre o <b>Mi imagen</b>, tu foto de fondo con un zoom lento. Basta con <b>una sola foto</b> para todo; si quieres, marca «Usar una foto distinta para cada formato» "
            "(9:16, 1:1 y 16:9). Puedes elegir si se <b>recorta</b> para rellenar la pantalla o se muestra <b>entera sobre un fondo desenfocado</b>.</li>"
            "<li><b>Onda de sonido:</b> mostrarla o no; en <b>barras</b>, <b>línea</b> o <b>círculo</b>; abajo, en el centro o arriba; con los colores de la paleta Neón o en blanco.</li>"
            "<li><b>Textos:</b> elige cuáles se ven (título, artista, BPM y tonalidad, etiqueta «Previa exclusiva»), arriba, en el centro o abajo. Con <b>Solo la foto</b> se muestra únicamente tu imagen, sin textos, onda ni banner.</li>"
            "<li><b>Tu marca de agua (logo):</b> pulsa <b>Elegir logo…</b> y escoge un <b>PNG</b> (mejor con fondo transparente) o un <b>JPG</b>. Se ve <b>de principio a fin</b> del vídeo. "
            "Arrástralo con el ratón sobre la <b>vista previa</b> para colocarlo donde quieras y usa la <b>rueda del ratón</b> para cambiar su tamaño. "
            "También puedes ajustar el <b>tamaño</b>, la <b>opacidad</b> y el <b>giro</b>, <b>voltearlo</b> en horizontal o en vertical, girarlo 90° o usar la <b>posición rápida</b> (esquinas y centro). "
            "Se aplica a los tres formatos y se guarda en tus presets.</li>"
            "<li><b>Cualquier foto vale:</b> si no tiene la forma del vídeo (9:16, 1:1 o 16:9), se ve <b>entera sobre un fondo desenfocado</b>, sin cortes ni avisos. Si prefieres que llene la pantalla, elige «Recortar para llenar la pantalla».</li>"
            "<li><b>Final con tu imagen:</b> elige la imagen y un texto opcional; después selecciona «Final: mi imagen» en el selector de final.</li></ul>"
            "<p>El botón <b>👁 Ver cómo queda</b> muestra el resultado con tus ajustes. Los ajustes se recuerdan y se guardan también en tus presets de estilo.</p>"
            + fig(im.get('z_video_imagen', ''), 'Tras arrastrar una imagen: el vídeo cambia a su formato (aquí 16:9) y aplica el look «Foto + barras abajo»')
            + fig(im.get('16_estilo_video', ''), 'Ventana «Estilo del vídeo» (solo Plus)', 'tiny')
        )
    else:
        video_section += (
            "<h3>Marca de agua y final (edición Basic)</h3>"
            "<p>En la edición <b>Basic</b> el vídeo lleva siempre una <b>marca de agua pequeña y translúcida</b> en la esquina inferior derecha "
            "(«Generado por Radical Records · AutoPrevias Basic»), que no se puede quitar. Con el selector <b>Final</b> eliges cómo termina: "
            "con el cierre «Generado por AutoPrevias · Radical Records» y el enlace de compra, o con un <b>fundido a negro</b>. "
            "La edición <b>Plus</b> elimina la marca de agua y te deja personalizar el vídeo con tu propia imagen, tu propio logo, la onda de sonido y el final.</p>"
            "<p>En la tarjeta del vídeo verás esas opciones de Plus <b>bloqueadas con un candado</b> (🔒) para que sepas qué ganas al pasar a Plus; al pulsarlo se abre la página de compra.</p>"
        )
    return f"""
<section><h1>7. Ajustes de exportación (paso ③)</h1>
{fig(im.get('z_export',''), 'Tarjetas de formato' + (' de la edición Plus' if plus else ' de la edición Basic'))}
<h3>Nombre del archivo</h3>
<p>Por defecto, <code>PREVIA - nombre del track</code>. Escribe el que prefieras; AutoPrevias añade la extensión según el formato.</p>
<h3>Formatos de salida</h3>
<ul>{fmts}</ul>
{video_section}
<h3>Lo que verás en el paso ③</h3>
<p>El paso ③ se llama <b>¿Qué quieres crear?</b> y muestra los formatos como tarjetas grandes: pulsa una tarjeta (o su casilla) para marcarla. Lo más habitual ya viene marcado.
Debajo están <b>Nombre y carpeta</b>{' y <b>Firma y carátula</b>' if plus else ''}, y las <b>Opciones avanzadas</b>{' (Master LUFS y Voice Drop)' if plus else ''} plegadas.
Al final, una barra con el <b>resumen</b> de lo que se va a crear (formatos, vídeo, duración de la previa y carpeta) y el botón <b>GENERAR PREVIA</b>, para que no haya sorpresas.</p>

{'' if plus else tip('La edición Plus añade WAV 24 bit, FLAC, vídeo animado sin marca de agua, con tu propia imagen y el final a tu elección, firma y carátula personalizadas, efectos de estudio y mucho más. Mira el capítulo «Pasar a la edición Plus».')}
<h3>Carpeta de destino</h3>
<p>En <b>Nombre y carpeta</b>, pulsa <b>Cambiar</b> para elegir dónde se guardan las previas y <b>Abrir</b> para ver esa carpeta en el Finder / Explorador. La carpeta se recuerda para la próxima vez.</p>
<h3>Variante (seed) y «Regenerar con seed»</h3>
<p>Bajo la barra de GENERAR está la <b>variante (seed)</b>. La <b>seed</b> (semilla) controla las pequeñas decisiones aleatorias del motor. Con la <b>misma seed</b> obtienes <b>la misma previa</b>; cambia la seed
(botón 🎲 para una al azar) y pulsa <b>⟳ Regenerar con seed</b> para obtener otra variación. Así puedes repetir exactamente una previa que te gustó.</p>
<h3>Qué se guarda dentro del archivo</h3>
<p>Las previas MP3{' y WAV' if plus else ''} incluyen <b>etiquetas de metadatos</b> (título{', artista, sello, álbum, género, comentario' if plus else ''}) y la <b>carátula</b> de Radical Records.</p>
</section>"""


def s_plus_editor(im: dict) -> str:
    return f"""
<section><h1>8. Editor avanzado: cortes, BPM y estructura</h1>
<p><span class="badge plus">PLUS</span> En el paso ②, abre <b>«Retocar con más detalle»</b> (o usa el Estudio, herramienta <b>Cortes</b>) para ver el editor, con tres pestañas.</p>
<h3>Pestaña «Editor de Cortes»</h3>
{fig(im.get('z_04_editor_cortes_anot',''), 'Editor de cortes')}
{legend([("Añadir corte", "crea un fragmento nuevo en la previa."),
         ("Tabla de cortes", "ajusta los segundos exactos de cada corte; ▶ lo escucha en la pista original y 🗑 lo elimina."),
         ("Resumen", "número de cortes, duración total y duración estimada de la previa; se actualiza mientras editas.")])}
<p>Además, puedes <b>arrastrar los marcadores</b> verdes (inicio) y rojos (fin) directamente sobre la forma de onda para mover o recortar los fragmentos.</p>
<ul>
<li><b>Presets rápidos:</b> <i>Estándar AI</i> (la previa recomendada), <i>Solo Drops</i> (va directa a los drops con máxima energía) e <i>Intro corta 15 s</i>.</li>
<li>Los botones <b>📍</b> toman la posición actual del reproductor como inicio o fin del corte.</li>
<li><b>Nombres y orden:</b> cada corte tiene un nombre fijo («Corte 1», «Corte 2»…) y los botones <b>▲ ▼</b> cambian el orden en que suenan. <b>⏮ Al inicio del tema</b> y <b>⏺ A mitad del tema</b> colocan el primer corte donde quieras que empiece la previa (ajustado a un compás); también puedes arrastrarlo sobre la onda. Esta parte también la tiene la edición Basic.</li>
</ul>
</section>
<section>
<h3>Pestaña «Variación de BPM»</h3>
{fig(im.get('z_05_editor_bpm_anot',''), 'Variación de tempo: modo automático y manual')}
{legend([("Automático", "micro-variaciones orgánicas de tempo según la seed. Suena natural pero impide mezclar la previa sin permiso."),
         ("Manual (Presets DJ)", "tú decides las subidas de BPM."),
         ("Curva de tempo", "muestra cómo cambia la velocidad a lo largo de la previa.")])}
<p><b>La forma más fácil:</b> en el paso ②, en la tarjeta «Cómo suena el principio y el final», la fila <b>Variación de BPM</b> tiene cuatro botones —<b>Sin variación</b>, <b>Suave</b> (por defecto), <b>Media</b> y <b>Marcada</b>— para elegir con un clic cuánto cambia el tempo. Esta pestaña es para quien quiera controlarlo al detalle.</p>
<p>Es la <b>protección anti-retoque por tempo</b>: al variar ligeramente la velocidad, nadie puede pinchar ni sincronizar la previa con otro tema sin pasar por ti.
En modo manual dispones de presets: <b>+5 BPM en Drops</b>, <b>+8 % Rampa</b>, <b>±4 BPM Vaivén</b>, <b>+3 BPM Fijo</b> y <b>0 BPM</b>, además de <b>➕ Momento</b> para añadir cambios exactos.</p>
<h3>Pestaña «Estructura Musical»</h3>
{fig(im.get('z_06_estructura',''), 'Estructura detectada: tipo, inicio, fin, duración, LUFS y pico', 'mid')}
<p>Tabla informativa con todas las secciones detectadas, su duración, el nivel <b>LUFS</b> y el pico en dBFS de cada una.</p>
</section>"""


def s_plus_fx(im: dict) -> str:
    return f"""
<section><h1>9. Efectos, Voice Drop y Modo promo</h1>
<p><span class="badge plus">PLUS</span></p>
<h3>Master LUFS</h3>
<table><tr><th>Opción</th><th>Qué hace</th></tr>
<tr><td><b>🔊 Master LUFS</b></td><td>Normalización y limitador transparente a <b>−9 LUFS</b> (nivel de club / Beatport).</td></tr></table>
{tip("Flanger y Filter Sweep ya no son casillas automáticas: se arrastran sobre la forma de onda y eliges tú dónde suenan (capítulo 6, «Efectos en la onda»). Están disponibles en Basic y en Plus.", "tip")}
<p>El <b>Master LUFS</b> y el <b>Voice Drop</b> están en <b>«Opciones avanzadas»</b> del paso ③ (se abren pulsando el título). El <b>Modo promo</b> es una de las cuatro tarjetas de formato.</p>
<h3>Voice Drop (tu firma de voz)</h3>
<p>Superpone tu firma de voz o <i>jingle</i> de DJ sobre la previa.</p>
{steps(["Pulsa <b>🎙 Voice Drop…</b> y elige tu audio de firma (WAV, MP3…).", "Elige el momento: <b>📍 Pre-Drop</b> (justo antes del primer drop), <b>📍 Intro</b> o <b>🎯 Manual</b>.",
        "En modo manual arrastra el <b>marcador dorado</b> por la forma de onda hasta el punto exacto.", "Verás «✓ Firma … 1.6 s» cuando esté cargada. Puedes cambiarla con <b>Cambiar Drop</b>."])}
<h3>Modo promo antifugas</h3>
{fig(im.get('z_export_promo',''), 'Modo promo activado: la firma se repite cada 20 s y la salida es MP3 128 kbps')}
<p>Pensado para enviar previas a promotores sin que el audio pueda reutilizarse sin tu firma:</p>
<ul>
<li>Repite tu firma de voz <b>cada pocos segundos</b> (por defecto, cada 20 s) a lo largo de toda la previa.</li>
<li>Exporta <b>solo en MP3 de 128 kbps</b>.</li>
<li>Añade al comentario del archivo el texto <i>«PROMO — NO DISTRIBUIR / NOT FOR DISTRIBUTION»</i>.</li>
</ul>
{tip("El Modo promo necesita una firma cargada con <b>Voice Drop…</b>. Si falta, AutoPrevias te avisará antes de generar.", "warn")}
</section>"""


def s_plus_firma(im: dict) -> str:
    return f"""
<section><h1>10. Firma, carátula y presets propios</h1>
<p><span class="badge plus">PLUS</span></p>
<h3>Firma y carátula personalizadas</h3>
{fig(im.get('z_firma_tarjeta',''), 'Tarjeta de firma y carátula')}
<p>En el paso ③, la tarjeta <b>Firma y carátula</b> resume tu artista y tu portada; pulsa <b>✎ Editar</b> y se abre una ventana con todos los datos (la firma ya no se repite en el paso ③). Rellena <b>Artista / DJ</b>, <b>Sello</b>, <b>Álbum</b>, <b>Género</b> y <b>Comentario</b>: se incrustan como metadatos en tus previas. Pulsa o arrastra una
imagen sobre la <b>carátula</b> para personalizarla (con <b>Restablecer portada</b> vuelves a la de Radical Records). Marca
<b>«Guardar firma y carátula como predeterminada»</b> para que se carguen solas en la próxima sesión.</p>
<h3>🖋 Firmar un tema entero</h3>
{fig(im.get('17_firmar_tema',''), 'Ventana «Firmar tema entero»', 'tiny')}
<p>La opción <b>🖋 Firmar tema entero</b> del menú <b>🧰 Herramientas</b> abre una ventana aparte pensada para <b>canciones completas, no previas</b>. Solo le mete la <b>carátula y las etiquetas</b>:
sin masterización, sin efectos y sin tocar el volumen ni la duración. El audio queda <b>exactamente igual</b>.</p>
{steps(["<b>Arrastra el tema</b> (o varios) a la ventana, o pulsa la zona para elegirlos.", "Elige la <b>carátula</b> (la que tengas puesta en «Firma y carátula» aparece sola; vale JPG, PNG, WebP o GIF) y rellena artista, sello, álbum, género y comentario. Si no hay ninguna, la ventana te avisa en rojo antes de firmar.",
        "Elige el formato: <b>FLAC</b> (sin pérdidas, recomendado) o <b>WAV</b> (sin comprimir).", "Pulsa <b>🖋 Firmar</b>. Los temas firmados se guardan en la carpeta <b>Firmados</b> (puedes cambiarla) y se muestra una notificación; púlsala para abrir la carpeta."])}
<ul>
<li>Al terminar, AutoPrevias <b>lee la carátula del propio archivo guardado</b>, comprueba que es una imagen válida y te enseña una <b>miniatura</b> junto al aviso («🖼 Carátula incrustada y comprobada»).</li>
<li><b>Carátula en el Finder de macOS:</b> el FLAC lleva la carátula dentro, pero el Finder y la Vista rápida de macOS solo la enseñan si el archivo lleva además una etiqueta ID3. La casilla <b>«Que el Finder y la Vista rápida de macOS también enseñen la carátula del FLAC»</b> (activa por defecto en Mac) la añade; FFmpeg, VLC, foobar2000 y los lectores basados en libFLAC la saltan sin problema. Si algún programa no abriera el FLAC, desmárcala.</li>
<li>Se conservan la <b>frecuencia de muestreo</b> y los <b>bits</b> del original (hasta 24 bits).</li>
<li>Si el original es un MP3 o M4A, se guarda sin perder nada más, pero <b>no gana calidad</b>.</li>
<li>Nunca se pisa tu archivo original: si ya existe uno con ese nombre, se añade «(2)».</li>
</ul>
<h3>Mis presets</h3>
{fig(im.get('z_presets_guardados',''), 'Barra de presets con un preset guardado', 'mid')}
<p>Guarda toda tu configuración como un <b>preset con nombre</b> y aplícala con un clic. La barra de presets está dentro de <b>«Retocar con más detalle»</b> (paso ②):</p>
{steps(["Deja todo como te gusta (formatos, efectos, firma, estilo…).", "Pulsa <b>💾 Guardar…</b>, escribe un nombre (por ejemplo «Radical Main») y elige si el preset incluye la <b>firma</b> y el <b>estilo</b>.",
        "Para usarlo, elígelo en el desplegable <b>Mis presets</b> y pulsa <b>✓ Aplicar</b>.", "Para borrarlo, selecciónalo y pulsa 🗑."])}
{fig(im.get('15_guardar_preset',''), 'Diálogo para guardar un preset', 'tiny')}
<p class="small">Los presets se guardan como archivos en tu carpeta de usuario, así que puedes copiarlos a otro ordenador.</p>
</section>"""


def s_plus_lote(im: dict) -> str:
    return f"""
<section><h1>11. Lote y Recientes</h1>
<p><span class="badge plus">PLUS</span></p>
<p>Están en el menú <b>🧰 Herramientas</b> de la cabecera.</p>
<h3>📁 Modo Lote</h3>
{fig(im.get('14_lote',''), 'Procesamiento por lote', 'mid')}
<p>Procesa muchas pistas de una vez con los mismos ajustes: añade archivos, revisa la lista y lanza el proceso. AutoPrevias genera una previa por cada track y te muestra el progreso de cada uno.</p>
<h3>🕒 Recientes</h3>
{fig(im.get('13_recientes',''), 'Historial: previas generadas y pistas abiertas', 'mid')}
<p>Dos pestañas:</p>
<ul>
<li><b>Previas generadas</b>: cada previa que has creado, con fecha, duración y si era modo promo. Con <b>Reabrir proyecto</b> se vuelve a cargar el track con <b>los mismos ajustes, los mismos cortes y la misma seed</b>, para repetir o retocar la previa.</li>
<li><b>Pistas abiertas</b>: los últimos tracks que has cargado, para abrirlos otra vez con un clic.</li>
</ul>
<p>Cada fila lleva la <b>carátula</b> del archivo, para encontrar el tema de un vistazo.</p>
</section>"""


def s_basic_recientes(im: dict) -> str:
    return f"""
<section><h1>8. Historial de pistas recientes</h1>
<p>La opción <b>🕒 Recientes</b> del menú <b>🧰 Herramientas</b> abre la lista de los últimos tracks que has cargado, para volver a abrirlos con un clic sin buscarlos en el disco. Cada fila lleva la <b>carátula</b> del archivo.</p>
{fig(im.get('13_recientes',''), 'Pistas abiertas recientemente', 'mid')}
</section>"""


def s_basic_upsell() -> str:
    return f"""
<section><h1>9. Pasar a la edición Plus</h1>
<p>Si necesitas más control, la <b>edición Plus</b> de AutoPrevias añade:</p>
<div class="cols">
<div class="card"><h4>🎚 Más formatos</h4><p>Exportación <b>WAV 24 bit</b> y <b>FLAC</b>, y <b>vídeo animado sin marca de agua</b> (MP4 9:16, 1:1 o 16:9) con tu propia imagen de fondo (una por formato), tu <b>marca de agua (logo)</b> colocada donde quieras, onda de sonido en barras, línea o círculo y el final a tu elección: firma AutoPrevias, fundido a negro, tu imagen o sin cierre.</p></div>
<div class="card"><h4>✂ Editor avanzado</h4><p>Controla la variación de BPM, elige si la previa arranca con el efecto de vinilo o a los BPM originales y consulta la estructura musical detallada.</p></div>
<div class="card"><h4>🖋 Firmar temas enteros</h4><p>Mete carátula y etiquetas a canciones completas y guárdalas en FLAC o WAV a máxima calidad, sin tocar el audio.</p></div>
<div class="card"><h4>🔊 Master LUFS</h4><p>Nivel de club (−9 LUFS) con limitador transparente. Los efectos Flanger y Filter Sweep ya los tienes también en Basic.</p></div>
<div class="card"><h4>🎙 Voice Drop</h4><p>Superpón tu firma de voz o jingle en el momento exacto.</p></div>
<div class="card"><h4>🛡 Modo promo antifugas</h4><p>Firma repetida y MP3 128 kbps para enviar previas sin riesgo de reutilización.</p></div>
<div class="card"><h4>🏷 Firma y carátula</h4><p>Artista, sello, álbum, género, comentario y portada propia en los metadatos.</p></div>
<div class="card"><h4>💾 Presets y historial</h4><p>Guarda tus ajustes con nombre y reabre cualquier previa con los mismos parámetros.</p></div>
<div class="card"><h4>📁 Lote</h4><p>Procesa decenas de tracks seguidos con los mismos ajustes.</p></div>
</div>
{tip("Para pasar a Plus, compra la licencia Plus en la tienda de Radical Records ({L.short(L.PLUS_URL)}), descarga el instalador <b>Plus</b> y actívalo con la nueva clave. Puedes tener Basic y Plus instalados a la vez.", "tip")}
</section>"""


def s_updates(ed: str, plus: bool, im: dict, n: int) -> str:
    return f"""
<section><h1>{n}. Actualizaciones, licencia e idioma</h1>
<h3>Actualizaciones automáticas</h3>
<p>AutoPrevias comprueba al arrancar si hay una versión nueva. Si la hay, aparece un aviso en la parte inferior de la ventana: púlsalo para abrir el asistente de actualización.</p>
{fig(im.get('12_actualizacion',''), 'Asistente de actualización (los datos del ejemplo son ficticios)', 'tiny')}
{steps(["Lee las novedades de la versión.", "Pulsa <b>Descargar e instalar</b>: AutoPrevias descarga el instalador directamente en tu carpeta de <b>Descargas</b>, comprueba su integridad (SHA-256) y lo abre.",
        "Sigue el instalador como la primera vez; tus ajustes y tu licencia se conservan.",
        "Si prefieres esperar, pulsa <b>Omitir esta versión</b> y no te volverá a avisar de esa."])}
<h3>Apertura animada</h3>
<p>Cada vez que abres AutoPrevias aparece durante poco más de un segundo una apertura animada (el logo de Radical Records, una onda de sonido, el nombre de la app y la etiqueta de tu edición) que se funde con la ventana principal. Si tienes prisa, <b>haz clic o pulsa cualquier tecla</b> para saltarla. Con el modo de rendimiento «Ahorro de recursos» o con «reducir movimiento» activado en tu sistema no se muestra. Todas las animaciones de la app van a 120 fotogramas por segundo como mínimo: el borde de la zona de soltar brilla al arrastrar un tema, los cortes se dibujan en la onda al cargarlo, la onda se estira al cambiar la duración, los efectos sueltan un destello al dejarlos en la onda, el cabezal deja una estela al sonar, la barra de generar lleva una onda dentro, los avisos entran con un pequeño rebote, los menús se despliegan suaves, la activación de la licencia se celebra con confeti, las filas de Recientes aparecen en cascada, los cortes crecen al añadirlos, se deshacen al quitarlos y se deslizan al cambiarlos de orden, y los botones se hunden un poco al pulsarlos.</p>
<h3>Tu trabajo se guarda solo</h3>
<p>Mientras trabajas, AutoPrevias guarda solo tus cortes, efectos, firma y ajustes. Si cierras la app, pulsa <b>Seguir con…</b> en la pantalla de inicio y todo vuelve como estaba, <b>sin analizar el tema otra vez</b>. Si la app o el ordenador se cierran de golpe, al volver a abrirla sale un aviso con el botón <b>Recuperar</b>. Todo se guarda en tu equipo; nada se envía a internet.</p>
<h3>Progreso en el icono de la app</h3>
<p>Mientras se analiza un tema o se genera una previa, el icono de AutoPrevias (en el Dock de Mac o en la barra de tareas de Windows) enseña el <b>porcentaje</b>, para que puedas seguir con otra cosa.</p>
<h3>Aspecto de la app</h3>
<p>Desde la versión 7, AutoPrevias usa la tipografía <b>Inter</b> en todos los textos e <b>iconos propios</b> en los botones (herramientas, carpeta, ayuda, reproductor, «+ Corte»…), que se ven igual en Windows y en Mac. Los pasos ② y ③ cambian <b>deslizándose</b> y la onda del tema lleva un <b>degradado carmesí</b>.</p>
<h3>Recorrido de bienvenida (solo la primera vez)</h3>
<p>La primera vez que abres AutoPrevias en un equipo nuevo, tras activar la licencia, aparece un aviso de bienvenida con dos botones: <b>Hacer el recorrido</b> u <b>Omitir</b>. No se vuelve a preguntar nunca más.</p>
{fig(im.get('01c_recorrido',''), 'El recorrido oscurece la ventana y resalta cada parte de la app real con una explicación', 'mid')}
<ul>
<li>Son unos 5 minutos: te enseña la pantalla de inicio, carga una <b>pista de ejemplo</b> sintética y recorre todo el panel de resultados (forma de onda, efectos arrastrables, reproductor, duración, formatos, vídeo animado, carpeta y botón Generar).</li>
<li>Cada tarjeta indica el <b>apartado</b> (Primeros pasos, Cómo funciona, ② Tu previa, ③ Exportar) y «<b>Paso x de y</b>», y una barra por apartados enseña cuánto llevas.</li>
<li>Avanza con <b>Siguiente</b> (o las teclas <b>→</b>, <b>Intro</b> o <b>Espacio</b>), vuelve con <b>Atrás</b> (<b>←</b>) y sal cuando quieras con <b>Omitir recorrido</b> o <b>Esc</b>.</li>
<li>No guarda nada: la pista de ejemplo no aparece en Recientes y tus ajustes quedan como estaban.</li>
<li>Si quieres repetirlo, usa <b>❓ Ayuda → Guía de 2 minutos</b> (o el botón de la pantalla de inicio).</li>
</ul>
<h3>Ventana «⚙» (licencia y ajustes)</h3>
{fig(im.get('11_licencia',''), 'Versión, licencia e idioma', 'tiny')}
<ul>
<li>Muestra la <b>versión</b>, la <b>edición</b> y el <b>estado de la licencia</b>: fecha de última verificación y hasta cuándo es válida sin conexión.</li>
<li><b>Buscar actualizaciones</b> lanza la comprobación al momento.</li>
<li><b>Tema de la app</b>: elige entre <b>Carbón Neón</b> (el aspecto por defecto desde la versión 7: negro puro, bordes en rojo oscuro, esquinas redondeadas y sombras suaves), <b>Original</b> (el oscuro de antes, con acento carmesí), <b>One Dark</b> (gris pizarra con acento azul) y <b>Claro</b> (fondo blanco roto para trabajar con mucha luz). Al elegir uno y pulsar <b>Aplicar ahora</b>, la app se vuelve a abrir en un momento con un fundido y tu trabajo sigue donde estaba; vendrán más temas.</li>
<li><b>Abrir siempre en modo Estudio</b> sustituye el asistente por la vista única del Estudio cada vez que cargas un tema.</li>
<li><b>Rendimiento</b> elige cuántos recursos del equipo usa AutoPrevias al analizar y generar vídeo: <b>Automático</b> (recomendado; se adapta a tu equipo y deja un núcleo libre para que la app siga fluida), <b>Ahorro de recursos</b> (portátil con batería, equipo antiguo u otros programas abiertos) o <b>Máximo rendimiento</b> (todos los núcleos, para terminar antes). Debajo ves cuántos núcleos y cuánta memoria detecta la app.</li>
<li>Si tu licencia es de 3 o 12 meses, ves <b>cuándo caduca y cuántos días quedan</b> y los botones <b>Renovar</b>.</li>
<li><b>Desactivar licencia en este equipo</b> libera la clave en el servidor para poder usarla en otro ordenador (necesita conexión).</li>
<li><b>Idioma</b>: Español (por defecto) o English. También puedes alternarlo con el botón <b>ES / EN</b> de la cabecera; todo se traduce al instante.</li>
</ul>
</section>"""


def s_atajos(n: int) -> str:
    return f"""
<section class="flow"><h2>{n}. Atajos de teclado</h2>
<p>Funcionan cuando no estás escribiendo en un campo de texto.</p>
<table><tr><th>Tecla</th><th>Acción</th></tr>
<tr><td>{kbd('Espacio')}</td><td>Reproducir / pausa</td></tr>
<tr><td>{kbd('←')} {kbd('→')}</td><td>Retroceder / avanzar 5 segundos</td></tr>
<tr><td>{kbd('Inicio')} · {kbd('0')}</td><td>Volver al principio</td></tr>
<tr><td>{kbd('Esc')}</td><td>Detener</td></tr>
<tr><td>{kbd('M')}</td><td>Silenciar / activar sonido</td></tr>
<tr><td>{kbd('C')}</td><td>Comparar la previa con el original en el mismo momento</td></tr>
<tr><td>{kbd('Ctrl/⌘')} + rueda del ratón</td><td>Acercar o alejar la onda donde está el ratón</td></tr>
<tr><td>{kbd('Supr')}</td><td>Borrar el efecto seleccionado en la onda</td></tr>
<tr><td>{kbd('Ctrl/⌘')} + {kbd('O')}</td><td>Abrir un tema</td></tr>
<tr><td>{kbd('Ctrl/⌘')} + {kbd('G')}</td><td>Generar la previa</td></tr>
<tr><td>{kbd('Ctrl/⌘')} + {kbd('2')} · {kbd('Ctrl/⌘')} + {kbd('3')}</td><td>Ir al paso ② Tu previa · ③ Exportar</td></tr>
<tr><td>{kbd('Ctrl/⌘')} + {kbd('E')}</td><td>Cambiar entre el asistente y el modo Estudio</td></tr>
<tr><td>{kbd('Ctrl/⌘')} + {kbd('Z')}</td><td>Deshacer (cortes y efectos)</td></tr>
<tr><td>{kbd('Ctrl/⌘')} + {kbd('Mayús')} + {kbd('Z')} · {kbd('Ctrl/⌘')} + {kbd('Y')}</td><td>Rehacer</td></tr>
<tr><td>{kbd('F1')} · {kbd('?')}</td><td>Ver la ayuda de atajos</td></tr></table>
<p>También puedes <b>arrastrar un archivo de audio a cualquier parte de la ventana</b> para cargarlo y, en Plus, <b>una imagen</b> para usarla de carátula.</p>
</section>"""


def s_faq(ed: str, plus: bool, n: int) -> str:
    cap = "Plus" if plus else "Basic"
    return f"""
<section class="flow"><h2>{n}. Solución de problemas</h2>
<table><tr><th>Problema</th><th>Solución</th></tr>
<tr><td>macOS dice que la app «no se puede abrir» o «está dañada»</td><td>Ejecuta en Terminal <code>xattr -cr /Applications/AutoPrevias.app</code> y vuelve a abrirla.</td></tr>
<tr><td>Windows muestra «Windows protegió su PC»</td><td>Pulsa <b>Más información → Ejecutar de todas formas</b>.</td></tr>
<tr><td>«Clave no válida» al activar</td><td>Comprueba que has copiado la clave completa, sin espacios, y que es de la edición {cap}. Necesitas Internet. Si persiste, escríbenos.</td></tr>
<tr><td>«Esta clave es de AutoPrevias Basic/Plus y estás usando…»</td><td>Tu clave corresponde a la otra edición. Descarga e instala la edición que compraste; la clave no se queda ligada a ningún equipo.</td></tr>
<tr><td>El análisis o el vídeo tardan mucho, o el equipo va justo</td><td>Abre <b>⚙ → Rendimiento</b>. <b>Automático</b> se adapta a tu equipo; <b>Máximo rendimiento</b> usa todos los núcleos para terminar antes; <b>Ahorro de recursos</b> usa pocos si trabajas con otros programas o con batería. Cierra otros programas pesados mientras generas el vídeo.</td></tr>
{"<tr><td>«El formato de la imagen no es correcto»</td><td>Los vídeos son 9:16, 1:1 o 16:9. Cambia la imagen por una con esa proporción (pulsa <b>📐 Ver formatos válidos</b> para ver ejemplos) o elige «Imagen entera con fondo desenfocado».</td></tr>" if plus else ""}
<tr><td>«Esta licencia ya está activada en otro equipo»</td><td>Tu clave solo puede estar en un ordenador. Desactívala en el otro (<b>⚙ → Desactivar licencia en este equipo</b>) o escribe a soporte si ese equipo ya no está disponible.</td></tr>
<tr><td>«Tu licencia ha caducado»</td><td>Tu licencia de 3 o 12 meses llegó a su fecha. Compra otra en Payhip desde el propio menú, pulsa <b>Ya tengo una clave nueva</b> e introdúcela.</td></tr>
<tr><td>«No se pudo conectar con el servidor de licencias»</td><td>Comprueba tu conexión a Internet, desactiva la VPN y prueba con otra red; revisa que la fecha y la hora del equipo sean correctas. Si el aviso habla de <b>certificados</b>, actualiza Windows (Windows Update). Si sigue igual, escribe a soporte indicando el aviso.</td></tr>
<tr><td>Me dice que necesita conexión para verificar la licencia</td><td>Han pasado más de 14 días sin verificarla: conéctate a Internet y pulsa <b>Reintentar</b>. No hace falta volver a escribir la clave.</td></tr>
<tr><td>El BPM detectado es el doble o la mitad</td><td>Haz doble clic en la tarjeta <b>BPM</b> y escribe el valor real.</td></tr>
<tr><td>Un efecto que puse en la onda no suena</td><td>Solo suena dentro de los cortes de la previa. Si el bloque se ve apagado está fuera de ellos: muévelo sobre un corte o amplía el corte.</td></tr>
<tr><td>La previa no empieza donde quiero</td><td>Arrastra los marcadores verdes/rojos en la forma de onda{' o usa el Editor de Cortes' if plus else ' o elige otro preset de duración'}.</td></tr>
<tr><td>No oigo nada al reproducir</td><td>Revisa el volumen del reproductor y que no esté silenciado (tecla {kbd('M')}) y el dispositivo de salida de tu sistema.</td></tr>
<tr><td>No encuentro mis previas</td><td>Pulsa <b>Abrir</b> junto a «Carpeta» para ver la carpeta de destino; puedes cambiarla con <b>Cambiar</b>.</td></tr>
<tr><td>La actualización automática falla</td><td>Pulsa <b>Reintentar</b> o descarga de nuevo el instalador desde tu compra en Payhip ({L.short(L.url_for(ed))}).</td></tr></table>
</section>"""


def s_soporte(n: int, ed: str) -> str:
    return f"""
<section class="flow"><h2>{n}. Soporte y licencias de terceros</h2>
<div class="card"><h4>📧 Soporte técnico</h4><p>Escríbenos a <b>{SUPPORT}</b> indicando tu sistema operativo, la versión de AutoPrevias ({VERSION}) y qué ocurre. Si es posible, adjunta una captura de pantalla.</p></div>
<p></p>
<p class="small">AutoPrevias utiliza componentes de código abierto, entre ellos <b>pedalboard</b> (GPL-3) y <b>Rubber Band</b> (GPL), además de PySide6, librosa, NumPy y otras bibliotecas.
Si necesitas los textos completos de sus licencias, solicítalos a soporte y te los enviamos.</p>
<p class="small">© Radical Records. AutoPrevias {VERSION}. Todos los derechos reservados. Este manual corresponde a la versión {VERSION}
de la edición {ed.capitalize()}.</p>
</section>"""


def build_html(ed: str, im: dict) -> str:
    plus = ed == "plus"
    parts = [indice(plus), s_intro(ed, plus), s_install(ed), s_activ(ed, im),
             s_interfaz(ed, plus, im), s_primera(ed, plus, im), s_onda(ed, plus, im), s_export(ed, plus, im)]
    if plus:
        parts += [s_plus_editor(im), s_plus_fx(im), s_plus_firma(im), s_plus_lote(im)]
        n = 12
    else:
        parts += [s_basic_recientes(im), s_basic_upsell()]
        n = 10
    parts += [s_updates(ed, plus, im, n), s_atajos(n + 1), s_faq(ed, plus, n + 2), s_soporte(n + 3, ed)]
    body = "\n".join(parts)
    return _wrap(body, ed)


def _wrap(body: str, ed: str, cover: bool = False) -> str:
    extra = '@page { margin: 0; }' if cover else ''
    return f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>AutoPrevias {ed.capitalize()} — Manual</title><style>{CSS}{extra}</style></head><body>{body}</body></html>"


def render_pdf(html_path: Path, pdf_path: Path, ed: str, cover: bool = False):
    from playwright.sync_api import sync_playwright
    exe = os.environ.get("CHROMIUM_PATH") or next(
        (p for p in ("/opt/pw-browsers/chromium", "/usr/bin/chromium", "/usr/bin/google-chrome") if Path(p).exists()), None)
    cap = ed.capitalize()
    header = "<div style='font-size:7.5pt;width:100%;padding:0 17mm;color:#8a8fa3;font-family:Inter,Arial'>RADICAL RECORDS · AutoPrevias — Manual de usuario</div>"
    footer = (f"<div style='font-size:7.5pt;width:100%;padding:0 17mm;color:#8a8fa3;font-family:Inter,Arial;display:flex;justify-content:space-between'>"
              f"<span>Edición {cap} · v{VERSION}</span><span>Página <span class='pageNumber'></span> de <span class='totalPages'></span></span></div>")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        pg = b.new_page()
        pg.goto(html_path.as_uri())
        pg.wait_for_load_state("networkidle")
        if cover:
            pg.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=True)
        else:
            pg.pdf(path=str(pdf_path), format="A4", print_background=True, display_header_footer=True,
                   header_template=header, footer_template=footer, prefer_css_page_size=True)
        b.close()


def merge(cover_pdf: Path, body_pdf: Path, out: Path):
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter()
    for f in (cover_pdf, body_pdf):
        for page in PdfReader(str(f)).pages:
            w.add_page(page)
    with open(out, "wb") as fh:
        w.write(fh)


def set_metadata(pdf: Path, ed: str):
    from pypdf import PdfReader, PdfWriter
    r = PdfReader(str(pdf)); w = PdfWriter(clone_from=r)
    w.add_metadata({"/Title": f"AutoPrevias {ed.capitalize()} {VERSION} — Manual de usuario",
                    "/Author": "Radical Records", "/Subject": f"Manual de usuario de AutoPrevias {VERSION} (edición {ed.capitalize()})",
                    "/Keywords": f"AutoPrevias {VERSION}; manual; {ed}", "/Creator": "Radical Records", "/Producer": "Radical Records"})
    with open(pdf, "wb") as f:
        w.write(f)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    editions = args or ["basic", "plus"]
    do_capture = "--no-capture" not in sys.argv
    MANUAL.mkdir(parents=True, exist_ok=True)
    for ed in editions:
        if do_capture:
            print(f"== Capturando {ed} ==")
            subprocess.run([sys.executable, str(ROOT / "scripts" / "manual" / "capture.py"), ed], check=True)
        tmp = Path(tempfile.mkdtemp(prefix="ap_manual_"))
        im = prep_images(ed, tmp / "img")
        h = tmp / "manual.html"
        h.write_text(build_html(ed, im), encoding="utf-8")
        pdf = MANUAL / f"AutoPrevias-Manual-{ed.capitalize()}.pdf"
        hc = tmp / "cover.html"
        hc.write_text(_wrap(portada(ed, im), ed, cover=True), encoding="utf-8")
        render_pdf(hc, tmp / "cover.pdf", ed, cover=True)
        render_pdf(h, tmp / "body.pdf", ed)
        merge(tmp / "cover.pdf", tmp / "body.pdf", pdf)
        set_metadata(pdf, ed)
        print(f"✔ {pdf.relative_to(ROOT)}  ({pdf.stat().st_size/1e6:.1f} MB)")
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
