<div align="center">
  <img src="assets/logo_banner.png" alt="AutoPrevias — Radical Records" width="600"/>

  # AutoPrevias
  ### Sistema Automatizado e Inteligente de Generación de Previas Musicales de Estudio

  [![Release](https://img.shields.io/badge/Release-v7.2.0-crimson.svg?style=for-the-badge&logo=github)](https://github.com/borjacandeel/auto-previas/releases/latest)
  [![Platform](https://img.shields.io/badge/Plataformas-macOS%20%7C%20Windows%20(x64%20%2B%20ARM64)-blue.svg?style=for-the-badge&logo=apple)](https://github.com/borjacandeel/auto-previas/releases)
  [![Python](https://img.shields.io/badge/Python-3.11-3776AB.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
  [![Qt](https://img.shields.io/badge/GUI-PySide6%20%2F%20Qt%206-41CD52.svg?style=for-the-badge&logo=qt)](https://www.qt.io/)
  [![CI/CD](https://img.shields.io/badge/Build-GitHub%20Actions-2088FF.svg?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/borjacandeel/auto-previas/actions)
  [![Licencia](https://img.shields.io/badge/Licencia-Privada%20%2F%20Radical%20Records-black.svg?style=for-the-badge)](THIRD_PARTY_LICENSES.txt)

  <p align="center">
    <strong>Software exclusivo para Radical Records.</strong><br>
    Automatiza la selección quirúrgica de segmentos, drops, subidas y descansos musicales para generar previas promocionales de máxima energía acústica, transiciones naturales y perfecta alineación de compases.
  </p>
</div>

---

## 📑 Tabla de Contenidos
1. [📥 Descargas y GitHub Releases](#-descargas-y-github-releases)
   - [Enlaces de Descarga Directa (Última Versión)](#-enlaces-de-descarga-directa-última-versión)
   - [Manuales de Usuario (PDF)](#-manuales-de-usuario-pdf)
   - [Historial de Releases por Versión en GitHub](#-historial-de-releases-por-versión-en-github)
   - [Comprobación de Integridad Criptográfica (SHA-256)](#-comprobación-de-integridad-criptográfica-sha-256)
2. [🚀 Guía de Instalación Paso a Paso](#-guía-de-instalación-paso-a-paso)
   - [Instalación en macOS (Apple Silicon arm64)](#-instalación-en-macos)
   - [Instalación en Windows (10 y 11 de 64 bits)](#-instalación-en-windows)
3. [✨ Características Principales](#-características-principales)
4. [🔐 Sistema de Activación y Licencias](#-sistema-de-activación-y-licencias)
5. [🎧 Funcionamiento del Motor Acústico](#-funcionamiento-del-motor-acústico)
6. [🏷️ Política de Versionado (SemVer) e Historial](#-política-de-versionado-semver-e-historial)
7. [🛠️ Guía de Desarrollo y Compilación Local](#️-guía-de-desarrollo-y-compilación-local)
8. [💻 Requisitos del Sistema](#-requisitos-del-sistema)
9. [⚖️ Licencias y Componentes de Terceros](#️-licencias-y-componentes-de-terceros)
10. [✉️ Soporte Técnico y Contacto](#️-soporte-técnico-y-contacto)

---

## 📥 Descargas y GitHub Releases

AutoPrevias se distribuye mediante instaladores precompilados y optimizados para cada sistema operativo, sin necesidad de tener Python ni herramientas de desarrollo instaladas en tu equipo.

### 📦 Enlaces de Descarga Directa (Última Versión)

Los siguientes enlaces apuntan **siempre y de forma automática a los instaladores de la última versión estable (Release Latest)** disponible en GitHub:

| Plataforma | Edición | Tipo de Paquete | Enlace de Descarga Directa | Notas de Versión |
| :--- | :--- | :--- | :--- | :--- |
| 🍏 **macOS** (Apple Silicon M1–M4) | **Basic** | `.dmg` | [⬇️ **AutoPrevias Basic · macOS**](https://github.com/borjacandeel/auto-previas/releases/latest/download/AutoPrevias-Basic-macOS-arm64.dmg) | [Ver Release Oficial](https://github.com/borjacandeel/auto-previas/releases/latest) |
| 🍏 **macOS** (Apple Silicon M1–M4) | **Plus** | `.dmg` | [⬇️ **AutoPrevias Plus · macOS**](https://github.com/borjacandeel/auto-previas/releases/latest/download/AutoPrevias-Plus-macOS-arm64.dmg) | [Ver Release Oficial](https://github.com/borjacandeel/auto-previas/releases/latest) |
| 🪟 **Windows** (64-bit x64 y ARM64) | **Basic** | Instalador `.exe` (Inno Setup) | [⬇️ **AutoPrevias Basic · Windows**](https://github.com/borjacandeel/auto-previas/releases/latest/download/AutoPrevias-Basic-Windows-x64-Setup.exe) | [Ver Release Oficial](https://github.com/borjacandeel/auto-previas/releases/latest) |
| 🪟 **Windows** (64-bit x64 y ARM64) | **Plus** | Instalador `.exe` (Inno Setup) | [⬇️ **AutoPrevias Plus · Windows**](https://github.com/borjacandeel/auto-previas/releases/latest/download/AutoPrevias-Plus-Windows-x64-Setup.exe) | [Ver Release Oficial](https://github.com/borjacandeel/auto-previas/releases/latest) |
| 🍏 **macOS** (Apple Silicon M1–M4) | **Demo (gratis, 7 días)** | `.dmg` | [⬇️ **AutoPrevias Demo · macOS**](https://github.com/borjacandeel/auto-previas/releases/latest/download/AutoPrevias-Demo-macOS-arm64.dmg) | [Ver Release Oficial](https://github.com/borjacandeel/auto-previas/releases/latest) |
| 🪟 **Windows** (64-bit x64 y ARM64) | **Demo (gratis, 7 días)** | Instalador `.exe` (Inno Setup) | [⬇️ **AutoPrevias Demo · Windows**](https://github.com/borjacandeel/auto-previas/releases/latest/download/AutoPrevias-Demo-Windows-x64-Setup.exe) | [Ver Release Oficial](https://github.com/borjacandeel/auto-previas/releases/latest) |

---

### 📖 Manuales de Usuario (PDF)

Manual profesional de **Radical Records** con capturas de pantalla reales y la explicación paso a paso de todas las funciones. Hay uno por edición y se actualiza **en cada versión** (el PDF indica la versión a la que corresponde):

| Edición | Manual | Contenido |
| :--- | :--- | :--- |
| **Basic** | [⬇️ **AutoPrevias-Manual-Basic.pdf**](https://github.com/borjacandeel/auto-previas/raw/main/docs/manual/AutoPrevias-Manual-Basic.pdf) | Instalación, activación, interfaz, primera previa, exportación MP3 320k, actualizaciones, atajos y solución de problemas |
| **Plus** | [⬇️ **AutoPrevias-Manual-Plus.pdf**](https://github.com/borjacandeel/auto-previas/raw/main/docs/manual/AutoPrevias-Manual-Plus.pdf) | Todo lo anterior + editor de cortes y BPM, Master LUFS, Voice Drop, modo promo, firma y carátula, presets, historial y lote |

Además, cada Release publica ambos PDF junto a los instaladores.

---

### 🏷️ Historial de Releases por Versión en GitHub

Para acceder a versiones anteriores, binarios específicos o al histórico de etiquetas (tags), puedes visitar el apartado oficial en el repositorio de GitHub:

👉 **[Ir al Apartado Oficial de Releases en GitHub](https://github.com/borjacandeel/auto-previas/releases)**

En dicha sección de GitHub encontrarás:
1. **Etiquetas por versión (Tags):** Cada publicación está catalogada siguiendo el estándar *Semantic Versioning* (`v1.0.1`, `v1.1.0`, etc.).
2. **Desplegable de Assets (Archivos adjuntos):**
   - `AutoPrevias-macOS-arm64.dmg`: Instalador para Mac con procesadores Apple Silicon (M1/M2/M3/M4).
   - `AutoPrevias-Windows-x64-Setup.exe`: Instalador ejecutable asistido para Windows 10/11 (64 bits).
   - `SHA256SUMS.txt`: Archivo de texto con las sumas de verificación criptográficas oficiales de cada instalador.
3. **Registro de cambios (Release Notes):** Resumen detallado con las correcciones, mejoras y novedades incluidas en cada compilación.

---

### 🔒 Comprobación de Integridad Criptográfica (SHA-256)

Cada release incluye un archivo `SHA256SUMS.txt` generado automáticamente durante la compilación en GitHub Actions. Puedes comprobar que el archivo que has descargado es auténtico y no se ha corrompido durante la descarga:

- **En macOS (Terminal):**
  ```bash
  shasum -a 256 ~/Downloads/AutoPrevias-macOS-arm64.dmg
  ```
- **En Windows (PowerShell):**
  ```powershell
  Get-FileHash -Algorithm SHA256 "$HOME\Downloads\AutoPrevias-Windows-x64-Setup.exe"
  ```
El valor hexadecimal devuelto debe coincidir exactamente con el hash publicado en el archivo `SHA256SUMS.txt` de la release.

---

## 🚀 Guía de Instalación Paso a Paso

### 🍏 Instalación en macOS

1. Descarga el archivo de imagen de disco `.dmg` para Apple Silicon (`AutoPrevias-macOS-arm64.dmg`).
2. Haz doble clic en el archivo `.dmg` descargado para montar la imagen de disco.
3. En la ventana emergente, arrastra el icono de **AutoPrevias** a la carpeta de **Aplicaciones**.
4. Expulsa la imagen de disco desde el Finder o el Escritorio.

#### 🛡️ Primera Apertura en macOS (Aviso de Desarrollador No Identificado / Gatekeeper)
Dado que AutoPrevias es un software de uso privado interno del sello y no cuenta por el momento con el certificado comercial anual de Apple Developer Program ($99/año), macOS activará la protección de cuarentena Gatekeeper en el primer arranque.

Existen dos métodos sencillos para autorizar la aplicación:

- **Método Rápido por Terminal (Recomendado):**
  Abre la aplicación **Terminal** (cmd + espacio, escribe *Terminal*) y ejecuta el siguiente comando:
  ```bash
  xattr -cr /Applications/AutoPrevias.app
  ```
  *(Este comando retira la marca de cuarentena de descarga, permitiendo a macOS cargar los plugins multimedia nativos de audio y abrir la aplicación con un simple doble clic).*

- **Método desde Ajustes del Sistema:**
  1. Abre `/Applications/AutoPrevias.app`.
  2. Aparecerá el mensaje indicando que el desarrollador no ha podido ser verificado. Pulsa **Cancelar**.
  3. Dirígete a **Ajustes del Sistema > Privacidad y seguridad**.
  4. Baja hasta la sección **Seguridad**. Verás un aviso que indica: *"Se bloqueó el uso de AutoPrevias..."*.
  5. Haz clic en **Abrir de todos modos** e introduce tu contraseña o Touch ID.

---

### 🪟 Instalación en Windows

1. Descarga el instalador asistido **`AutoPrevias-Windows-x64-Setup.exe`**.
2. Haz doble clic sobre el archivo ejecutable.
3. Selecciona el idioma del asistente (Español o Inglés).
4. Elige el directorio de instalación (por defecto `C:\Program Files\AutoPrevias`).
5. Marca las casillas para crear accesos directos en el **Escritorio** y en el **Menú Inicio**.
6. Pulsa en **Instalar** y, al finalizar, haz clic en **Completar** para abrir AutoPrevias.

#### 🛡️ Primera Apertura en Windows (Microsoft Defender SmartScreen)
Si Windows muestra la pantalla azul con el mensaje *"Windows protegió su PC"* debido a que el instalador no tiene un certificado de firma digital comercial:
1. Haz clic sobre el enlace **"Más información"** (en texto pequeño bajo el mensaje principal).
2. Aparecerá el botón **"Ejecutar de todas formas"**. Haz clic en él.
3. La aplicación se iniciará de inmediato y Windows recordará tu elección en los siguientes arranques.

> 💡 **Desinstalación limpia:** Si deseas desinstalar el programa en cualquier momento, puedes hacerlo desde *Configuración de Windows > Aplicaciones > Aplicaciones instaladas > AutoPrevias > Desinstalar*.

---

## ✨ Características Principales

- 💿 **Onda viva y vinilo con tu carátula (v7.2):**
  La onda late con cada golpe de bombo, el zoom es fluido (botones, Ctrl/⌘ + rueda o pellizco) y al pasar el ratón ves el minuto exacto y la parte del tema. En el reproductor, un vinilo con la carátula gira mientras suena.
- ⇄ **Comparar previa y original (v7.2):**
  Con un botón (o la tecla C) saltas de la previa al original en el mismo momento del tema, sin parar la música.
- ⏱ **Duración real de la previa (v7.2):**
  Una barra enseña lo que dura de verdad tu previa con los cortes que tienes; si te pasas, «Ajustar» los acorta sin cambiarlos de sitio. Pensado para temas muy largos.
- 💾 **Tu trabajo se guarda solo (v7.2):**
  Cortes, efectos, firma y ajustes se guardan mientras trabajas: «Seguir con…» lo devuelve todo sin analizar otra vez, incluso si la app se cerró de golpe o cambias el tema de la app.
- 📈 **Progreso en el icono y Recientes con carátula (v7.2):**
  El Dock de Mac y la barra de tareas de Windows enseñan el porcentaje, y cada fila de Recientes lleva su portada.
- ✨ **Animaciones por toda la app (v7.1):**
  Haz de luz al arrastrar un tema, cortes que se dibujan en la onda, onda que se estira al cambiar la duración, destello al soltar un efecto, cabezal con estela, barra de generar con onda, avisos con rebote, menús que se despliegan suaves, confeti al activar la licencia y Recientes en cascada. Todo a 120 fps y se apaga con «Ahorro de recursos».
- 🖤 **Nuevo aspecto «Carbón Neón» (v7.0):**
  Negro puro, bordes en rojo oscuro, esquinas más redondeadas, sombras suaves bajo las tarjetas, tipografía **Inter** en toda la app, **iconos propios** en lugar de emojis, cabecera más limpia, barra inferior más fina y onda con **degradado carmesí**. Los pasos ② y ③ cambian deslizándose y, al terminar de exportar, una animación de **«¡previa lista!»**. Los temas Original, One Dark y Claro siguen en ⚙.
- 📊 **Pantalla de análisis con porcentaje real (v7.0):**
  Mientras se analiza el tema: anillo de progreso con el logo, la onda del tema que se va «encendiendo», los pasos (Audio → BPM y tono → Estructura → Previa) y el BPM y la tonalidad en cuanto se conocen. El **porcentaje es real y avanza suave**, sin quedarse parado y saltar de golpe: la app aprende lo que tarda cada paso en tu ordenador.
- 🎬 **Apertura animada y animaciones a 120 fps (v6.9):**
  Al abrir, una apertura con motion graphics (logo que se dibuja, onda que rebota, nombre letra a letra y etiqueta de la edición) que se funde con la ventana; un clic la salta. Todas las animaciones de la app van a **120 fps como mínimo** (más si la pantalla lo permite) y la ventana abre ~0,5 s antes.
- ⚡ **Rápida y fluida (v6.8):**
  La app abre el doble de rápido (el motor de análisis se prepara en segundo plano con la ventana ya abierta; desde la v6.8.1 también se «calienta», así que el primer tema se analiza ~3 s antes) y la ventana nunca se queda esperando: las tareas lentas (análisis, carátula, efectos, descargas, consultas de licencia) van siempre aparte.
- 🧭 **Asistente de 3 pasos (v5.0):**
  **① Tu tema → ② Tu previa → ③ Exportar**, con una cinta de pasos siempre visible. Tras analizar el tema vas directo a tu previa. El paso ② tiene duración en tarjetas, interruptores de vinilo y «Retocar con más detalle»; el paso ③, tarjetas de formato (MP3, WAV·FLAC, Vídeo para redes, Modo promo), nombre y carpeta, firma y GENERAR.
- 🖥 **Modo Estudio, deshacer y atajos (v5.0):**
  Para expertos (**Ctrl/⌘ + E** o «⚙ → Abrir siempre en modo Estudio»): una sola vista con la onda, los carriles de cortes y efectos y un menú lateral de herramientas. **Deshacer/rehacer** de cortes y efectos (Ctrl/⌘ + Z / Mayús + Z / Y), atajos (Ctrl/⌘ + O, G, 2, 3, E; F1 = ayuda), arrastrar y soltar audio o imagen en toda la ventana, avisos con diseño y más animaciones.
- 🎨 **Temas y transiciones fluidas (v5.3):**
  Elige el tema en ⚙ (Carbón Neón —por defecto desde la v7—, Original, One Dark, Claro). Los cambios de paso, el Estudio y los resultados se animan con transiciones hechas con «fotos» de la interfaz, estables a 60 fps, y la forma de onda se descubre al cargar.
- ✂️ **Botón «+ Corte» y los 3 formatos de vídeo a la vez (v5.2):**
  Un botón bajo la onda añade un corte nuevo con un clic (Basic y Plus). En el paso ③ puedes marcar 9:16, 1:1 y 16:9 a la vez y se genera un vídeo por cada formato. Al terminar de generar, AutoPrevias te lleva a la onda y al reproductor con la previa cargada.
- 🎚 **Arranque y final de la previa a tu elección (Plus):**
  Una tarjeta siempre visible: empezar y acabar con el efecto de vinilo (en los segundos que elijas) o a los BPM originales.
- 🎛 **Efectos en la onda (Basic y Plus):**
  Arrastras **Flanger** o **Filter Sweep ↗/↘** desde las tarjetas bajo la forma de onda hasta donde quieras que suenen; el bloque se mueve y se estira como un corte (inicio, duración e intensidad a tu gusto) y se oye al darle al play, sin generar la previa. Ya no hay efectos automáticos.
- ✂️ **Cortes con nombre, orden y punto de inicio:**
  Cada corte tiene su nombre fijo («Corte 1», «Corte 2»…); con ▲ ▼ eliges en qué orden suenan y con «⏮ Al inicio / ⏺ A mitad del tema» (o arrastrando el primer corte) decides dónde empieza la previa. Disponible en Basic y Plus.
- 🖋 **Firmar temas enteros (Plus):**
  Una ventana aparte para canciones completas: arrastras el tema, eliges carátula y etiquetas y se guarda en FLAC o WAV a máxima calidad, con el audio idéntico al original (sin masterización ni efectos).
- 🔔 **Notificaciones con logo que abren la carpeta:**
  Al terminar una previa, un lote o una firma, el sistema muestra una notificación con el logo de AutoPrevias; al pulsarla se abre la carpeta del archivo.
- 🎓 **Recorrido de bienvenida (primera vez):**
  Al abrir la app por primera vez, un tutorial guiado y omitible resalta cada parte de la interfaz real con una explicación y un ejemplo (con una pista de ejemplo que no deja rastro). Atajos: → ← Intro Espacio, Esc para salir; se puede repetir desde ⚙ Licencia.
- 🧠 **Diferenciación Inteligente de Drops vs Descansos (HPSS + Fullness):**
  Utiliza separación de fuentes armónicas y percusivas (Harmonic-Percussive Source Separation) para distinguir con precisión descansos (con bombos, vocales o percusiones secas) de auténticos drops melódicos (sintetizadores densos, leads y acordes de clímax).
- ⏱️ **Alineación Rítmica Quirúrgica (Beat Grid):**
  Detección automática de BPM con proyección de compases enteros. Los cortes y empalmes ocurren de forma estricta sobre el downbeat (inicio de compás), garantizando una transición musical totalmente fluida e imperceptible.
- 🌊 **Waveform Interactivo en Tiempo Real:**
  Visualización por GPU en alta resolución (PyQtGraph). Permite arrastrar libremente las marcas de inicio (verdes) y fin (rojas) de cada segmento con actualización de compás, y muestra máscaras sombreadas en las regiones que no formarán parte de la previa.
- 🎚️ **Reproductor Integrado con Vúmetro Estéreo:**
  Motor de preescucha en tiempo real sin latencia, control de volumen fluido y vúmetro profesional con medición dBFS estéreo y balística de decaimiento realista.
- ⚡ **Curvas de Tempo Personalizables (Time-Stretch):**
  - Modo **Tempo Fijo:** Previa con el BPM 100% original de la pista.
  - Modo **Aceleración Progresiva:** Incremento de tempo dinámico para intensificar la energía promocional, procesado mediante time-stretching con conservación exacta de pitch y transientes.
- 💽 **Exportación Simultánea Dual:**
  - **WAV de Estudio:** 24-bit PCM a máxima fidelidad sonora.
  - **MP3 de Difusión:** 320 kbps codificado mediante FFmpeg integrado de alto rendimiento, con carátula oficial incrustada de Radical Records y metadatos ID3v2.3 (título, artista, álbum, año y comentarios de estudio).
- 🛡️ **Modo Promo Antifugas (Plus):**
  Repite tu firma de voz cada pocos segundos sobre toda la previa y la exporta solo en MP3 128 kbps con la marca «PROMO — NO DISTRIBUIR», para que el audio no se pueda reutilizar sin tu firma.
- 🎬 **Vídeo Animado «Radical Neón» para Redes (Basic y Plus):**
  MP4 en **9:16, 1:1 y 16:9** con una **tarjeta sencillísima** (formato · fondo «Animado» o «Mi foto» · «Ver cómo queda»; lo demás plegado en «Más opciones»), con tu carátula, analizador de espectro y destellos al ritmo del bombo, con **vista previa** antes de generar y título propio. **Basic** lleva una marca de agua pequeña y elige el final (firma con enlace o fundido a negro). **Plus** no lleva marca de agua y personaliza todo: **tu propia imagen de fondo** (una por formato, que puedes arrastrar sobre la tarjeta), **looks de un clic** (Neón clásico, foto + barras, foto + círculo, foto y título, solo la foto), **onda de sonido** en barras, línea o círculo con su posición, qué textos se ven, **tu propia marca de agua (logo)** colocada donde quieras (se arrastra, se redimensiona, se gira y se voltea) y un **final con tu imagen**. Avisa si la imagen no tiene el formato del vídeo y enseña ejemplos; la ventana «Personalizar…» tiene vista previa en vivo.
- 🧭 **Panel de Exportación Ordenado en Pasos:**
  ① Nombre y formatos, ② Vídeo animado (tarjeta única con botones de formato) y ③ Opciones avanzadas plegables (efectos, Voice Drop, Modo promo y firma, que se abren solas al activarlas), con una línea de **resumen** sobre «Generar previa» que dice qué se va a crear.
- 🚀 **Rendimiento Adaptado a tu Equipo:**
  El análisis de la canción y la generación de vídeo usan varios núcleos y son **mucho más rápidos con resultados idénticos** (BPM, secciones, audio y fotogramas exactamente iguales). El ajuste **«⚙ → Rendimiento»** (Automático / Ahorro de recursos / Máximo rendimiento) se adapta a los núcleos y la memoria del equipo, y la app consume menos en reposo.
- 💾 **Presets de Firma y de Estilo (Plus):**
  Guarda con nombre tu firma (artista, sello, carátula…) y/o tu estilo (duración, formatos, efectos, voice drop, promo, vídeo) como archivos portables y aplícalos con un clic.
- 🕒 **Panel de Recientes (Plus):**
  Historial de previas generadas con reproductor rápido, «Mostrar archivo» y «Reabrir proyecto» (misma pista, mismos ajustes, misma seed).
- 🌐 **Interfaz Español / English:**
  Arranca siempre en castellano; cambia a inglés al instante con el botón ES/EN o desde «⚙ Licencia».
- 🔄 **Actualizaciones Automáticas:**
  Al arrancar avisa de versiones nuevas y, si aceptas, descarga el instalador en tu carpeta de Descargas, verifica su SHA-256 y lo abre.
- 🩺 **Diagnóstico Automatizado Headless (`--selftest`):**
  Comprobación interna integral en menos de 2 segundos que valida la síntesis acústica, separación espectral, limitador y exportadores WAV/MP3 sin levantar interfaz gráfica.

---

## 🔐 Sistema de Activación y Licencias

AutoPrevias se distribuye en dos ediciones (**Basic** y **Plus**), protegidas por un sistema de activación por clave. Cada instalador lleva la edición horneada en el binario desde la compilación — no hay forma de cambiar de una a otra sin el instalador correcto.

### ¿Cómo activar tu licencia?

1. Compra tu licencia en **[payhip.com/RADICALRECVLC](https://payhip.com/RADICALRECVLC)** (Basic o Plus).
2. Recibirás tu **clave única** al instante por correo electrónico.
3. Al abrir AutoPrevias por primera vez, aparecerá la **pantalla de activación**.
4. Introduce la clave y pulsa **Activar licencia** — la app se conecta a los servidores de verificación de forma segura y desbloquea la edición correspondiente en segundos.
5. A partir de ese momento la app arranca directamente y se verifica sola, sin pedir la clave de nuevo.

### Licencias de 3 y de 12 meses (v6.0)

La tienda ofrece cada edición (Basic y Plus) en **3 meses** y en **12 meses**. La licencia cuenta desde el día en que activas la clave (no desde la compra) y **no hay cobros automáticos**: al caducar, la clave deja de valer en ese equipo, la app muestra el menú **«Tu licencia ha caducado»** con los enlaces para comprar otra (3 o 12 meses) y vuelve a la pantalla de activación para introducir la clave nueva. En **⚙ Licencia y ajustes** ves «Caduca el … · quedan X días» (consultado al servidor) y los botones **Renovar**; con 7 días o menos la app avisa una vez al día. **Las licencias compradas antes de la v6.0 son permanentes.**

### Cada clave es de su edición

La clave de **Basic** solo activa AutoPrevias Basic y la de **Plus** solo activa AutoPrevias Plus: si usas el instalador que no corresponde, la app lo indica con claridad y la clave no queda ligada a ningún equipo. Además, una caída puntual del servicio de licencias nunca invalida una licencia buena: la app reintenta sola más tarde.

### Una licencia = un equipo

Cada clave se puede usar en **un solo equipo a la vez**. Si ya está activa en un ordenador, no se puede activar en otro hasta que la desactives allí (**⚙ Licencia → Desactivar licencia en este equipo**, que la libera en el servidor) o pasen 15 días sin que ese equipo se conecte (se libera sola). Si un equipo se avería, escribe a `radicalrecordsvlc@gmail.com` y la liberamos al momento. El equipo se identifica con un código anónimo (un hash): no se envía ningún dato personal.

### Funcionamiento tras la activación

| Situación | Comportamiento |
| :--- | :--- |
| **Con conexión a Internet** | La app se verifica **sola** con el servidor en cada arranque y cada 6 horas, en segundo plano. **Nunca vuelve a pedirte la clave.** |
| **Sin conexión a Internet** | La app sigue funcionando con normalidad hasta **14 días** desde la última verificación correcta (período de gracia). |
| **Gracia expirada** | Al abrir, AutoPrevias se verifica sola; si no hay conexión te pide conectarte (Reintentar / Salir), no la clave. |
| **Licencia revocada o en otro equipo** | Te avisa y se cierra (sin cortar una exportación en curso). |
| **Licencia de 3 / 12 meses caducada** | Menú de compra de una licencia nueva y vuelta al panel de activación (sin cortar una exportación en curso). |

### Diferencias entre ediciones

| Función | Basic | Plus |
| :--- | :---: | :---: |
| Exportación MP3 320k con metadatos | ✅ | ✅ |
| Análisis automático de BPM y clave | ✅ | ✅ |
| Pistas abiertas recientemente | ✅ | ✅ |
| Interfaz Español / English y actualizaciones automáticas | ✅ | ✅ |
| Procesamiento por lote (Batch) | ❌ | ✅ |
| Historial de previas generadas y «Reabrir proyecto» | ❌ | ✅ |
| Presets de firma y de estilo | ❌ | ✅ |
| Modo promo antifugas | ❌ | ✅ |
| Exportación WAV 24-bit | ❌ | ✅ |
| Exportación FLAC y AIFF | ❌ | ✅ |
| Vídeo animado MP4 (TikTok / Reels / YouTube), con vista previa | ✅ con marca de agua | ✅ sin marca de agua |
| Final del vídeo a elegir | ✅ firma con enlace o fundido a negro | ✅ firma, fundido a negro, sin cierre o **tu imagen** |
| Vídeo con tu propia imagen de fondo (una por formato), looks de un clic y vista previa en vivo | 🔒 | ✅ |
| Onda de sonido del vídeo (barras, línea, círculo), posición y textos a elegir, «solo la foto» | 🔒 | ✅ |
| Tu propia marca de agua (logo PNG/JPG) en el vídeo: posición libre, tamaño, giro, volteo y opacidad | 🔒 | ✅ |
| Aviso de formato de imagen (9:16, 1:1, 16:9) con ejemplos | — | ✅ |
| Ajuste de Rendimiento (Automático / Ahorro / Máximo) | ✅ | ✅ |
| Recorrido de bienvenida interactivo (primera vez, omitible) | ✅ | ✅ (con las funciones de Plus) |
| Apertura animada y animaciones a 120 fps (cortes que se dibujan, estela del cabezal, confeti…) | ✅ | ✅ |
| Onda viva (latido, zoom fluido, minuto exacto), vinilo con carátula y «⇄ Comparar» | ✅ | ✅ |
| Duración real de la previa y botón «Ajustar» | ✅ | ✅ |
| Autoguardado, «Seguir con…» y progreso en el icono de la app | ✅ | ✅ |
| Cortes con nombre («Corte 1…»), orden con ▲ ▼ y punto de inicio (inicio / mitad / arrastrando) | ✅ | ✅ |
| Arranque y FINAL de la previa a elegir: vinilo (de 0 al tempo / frenazo hasta parar) en N s o BPM originales | ❌ | ✅ |
| 🖋 Firmar temas enteros (carátula + etiquetas, FLAC/WAV a máxima calidad, sin tocar el audio) | ❌ | ✅ |
| Notificaciones con logo que abren la carpeta al pulsarlas | ✅ | ✅ |
| Asistente de 3 pasos, pantalla de destinos, atajos de teclado y deshacer/rehacer | ✅ | ✅ |
| Modo Estudio con menú lateral (Basic: Cortes y Vídeo · Plus: Cortes, Efectos, Tempo, Firma, Vídeo y Presets) | ✅ | ✅ |
| Destino «Envío seguro» (modo promo en un clic) | 🔒 | ✅ |
| Firma vocal / Voice Drop | ❌ | ✅ |
| Sección de Firma y Carátula (Branding) | ❌ | ✅ |
| Temas de la app (Original, One Dark, Claro) y transiciones fluidas | ✅ | ✅ |
| Aspecto «Carbón Neón» (por defecto), iconos propios, Inter, sombras suaves y animación de «previa lista» | ✅ | ✅ |
| Pantalla de análisis con porcentaje real, onda, pasos, BPM y tonalidad en directo | ✅ | ✅ |
| Botón «✂ + Corte» (corte nuevo con un clic) y los tres formatos de vídeo a la vez (un vídeo por formato) | ✅ | ✅ |
| Efectos Flanger y Filter Sweep arrastrables a la onda (tú eliges dónde y cuánto dura), que se oyen al darle al play y entran y salen poco a poco | ✅ | ✅ |
| Master LUFS (−9 LUFS, nivel de club) | ❌ | ✅ |
| Variación de BPM en un clic (sin variación, suave, media o marcada) | ❌ (suave) | ✅ |
| Corrección manual de BPM | ❌ | ✅ |

---

## 🎧 Funcionamiento del Motor Acústico

El pipeline de procesamiento de AutoPrevias consta de 5 fases estructuradas:

```mermaid
graph TD
    A[Pista de Entrada WAV/MP3/FLAC] --> B[Detección de Tempo & Beat Grid]
    B --> C[Análisis Espectral & Separación HPSS]
    C --> D[Construcción del Plan en 3 Bloques]
    D --> E[Procesamiento DSP: Time-Stretch & Limitador Soft]
    E --> F[Exportación Dual: WAV 24-bit + MP3 320k con Carátula]
```

1. **Lectura y Saneamiento:** Carga de audio multiformato con comprobación y saneamiento automático de cabeceras corruptas.
2. **Cuadrícula Rítmica (Beat Grid):** Proyección de downbeats a partir de la estimación de tempo para asegurar sincronía de compás (frases de 4, 8, 16 o 32 compases).
3. **Análisis HPSS y Densidad Tímbrica:**
   - Separación de la señal armónica $H$ y percusiva $P$.
   - Cálculo de *Spectral Fullness*, ancho de banda y planaridad espectral para descartar descansos rítmicos que carezcan de contenido melódico.
4. **Plan Estructural de 3 Cortes:**
   - **Bloque 1 (Entrada/Subida 1):** Introducción de la pista que conduce con energía hacia el Drop 1.
   - **Bloque 2 (Puente/Subida Central):** Transición hacia el Drop más potente de la canción.
   - **Bloque 3 (Clímax Final):** Último drop y remate de salida.
5. **Masterización de Salida:** DC Blocker para eliminar tensiones residuales, limitador suave transparente a -0.5 dBFS y normalización integrada.

---

## 🏷️ Política de Versionado (SemVer) e Historial

### 📌 Política Oficial de Versionado
AutoPrevias implementa rigurosamente el estándar internacional [Semantic Versioning (SemVer 2.0.0)](https://semver.org/lang/es/):

- **Versiones de Parche (`1.0.x`)**:
  - Incrementan el tercer dígito (`1.0.0` ➔ `1.0.1` ➔ `1.0.2`...).
  - Reservadas exclusivamente para **correcciones técnicas de bugs, hotfixes, optimización de empaquetado autónomo (Nuitka), compatibilidad de dependencias de tiempo de ejecución (runtime), codecs de consola y soporte de instaladores**.
  - Garantizan total retrocompatibilidad y estabilidad sin alterar los flujos de trabajo de usuario.
- **Actualizaciones Mayores (`1.x` o `1.x.0`)**:
  - Incrementan el segundo dígito (`1.0.x` ➔ `1.1.0` ➔ `1.2.0`...).
  - Reservadas para **nuevas funcionalidades del motor acústico (mejoras en detección de drops vs descansos, algoritmos armónicos avanzados), expansiones de la interfaz de usuario, nuevas opciones de exportación y soporte de hardware o DAWs**.

---

### 📈 Registro Oficial de Versiones y Parches

---

#### 🟢 [v7.2.0] — 2026-12-21 (15 novedades: onda viva, comparar y autoguardado)
- Vinilo con la carátula, onda que late con el bombo, zoom fluido, minuto exacto al pasar el ratón, cortes y botones animados.
- «⇄ Comparar» previa y original en el mismo momento, duración real con «Ajustar», autoguardado con «Seguir con…», Recientes con carátula y progreso en el icono de la app.
- Los temas largos respetan la duración elegida y las etiquetas de los cortes ya no se pisan.

#### [v7.1.1] — 2026-12-21 (Esquinas redondeadas en todos los botones)
- Pasos, «+ Corte», formatos de vídeo, tirador de intensidad y barra de progreso ya no salen con esquinas cuadradas.
- El reloj del reproductor ya no corta la duración en Mac.

#### [v7.1.0] — 2026-12-21 (10 animaciones nuevas)
- Zona de soltar con haz de luz, cortes que se dibujan en la onda, onda que se estira al cambiar la duración y destello al soltar efectos.
- Cabezal con estela, barra de generar con onda, avisos con rebote, menús suaves, confeti al activar la licencia y Recientes en cascada.

#### [v7.0.1] — 2026-12-21 (Arreglos de la Demo y de colores)
- AutoPrevias Demo sin paleta de efectos ni tarjeta de vídeo (no se podían usar) y con textos y calidad (MP3 128k) correctos.
- Colores con transparencia corregidos (franja «DEMO GRATUITA»/«BÁSICA», reproductor, presets y listas).

#### [v7.0.0] — 2026-12-20 (Gran actualización: aspecto «Carbón Neón» y análisis con % real)
- Nuevo aspecto por defecto «Carbón Neón»: negro puro, bordes rojo oscuro, esquinas más redondeadas y sombras suaves.
- Tipografía Inter en toda la app, iconos propios en vez de emojis, cabecera más limpia y barra inferior más fina.
- Onda con degradado carmesí, pasos que se deslizan y animación de «¡previa lista!» al exportar.
- Pantalla de análisis nueva con motion graphics y porcentaje real que avanza suave hasta el 100 %.

#### [v6.9.0] — 2026-12-20 (Apertura animada y 120 fps)
- Nueva apertura animada (logo, onda y nombre) al abrir la app; se salta con un clic.
- Todas las animaciones a 120 fps como mínimo (o la frecuencia de tu pantalla si es mayor).
- La ventana abre ~0,5 s antes: el panel de resultados se prepara al cargar el primer tema.

#### [v6.8.3] — 2026-12-18 (Análisis más rápido)
- Análisis ~20 % más rápido con el mismo resultado; la onda aparece al instante.
- Corregidos cierres bruscos al cerrar ⚙ Licencia, «Firmar tema» con Esc o la app buscando actualizaciones.
- Menos memoria con la app abierta mucho rato y registros internos con tamaño limitado.

#### [v6.8.2] — 2026-12-18 (Más fiable en Windows)
- Corregido que en Windows pudiera salir «Error crítico» al cerrar una ventana mientras se animaba.
- Pruebas automáticas previas a cada versión más fiables en Windows.

#### [v6.8.1] — 2026-12-17 (Primer análisis más rápido)
- El motor se prepara en segundo plano al abrir la app y lo guarda: el primer tema de cada sesión se analiza ~3 s antes.

#### [v6.8.0] — 2026-12-17 (Más rápida y sin cuelgues)
- Arranque el doble de rápido (el motor se prepara en segundo plano) y ventana siempre fluida.
- Corregido que en Windows la app se quedara a veces colgada al cambiar de tema, cerrar ventanas o cerrar la app.

#### [v6.7.2] — 2026-11-30 (Actualización de la Demo)
- Corregido que AutoPrevias Demo se actualizara con el instalador de Basic: cada edición usa el suyo.

#### [v6.7.1] — 2026-11-30 (Sonido en Windows)
- Corregido que en Windows el reproductor se quedara sin sonido («QtMultimedia no está disponible»).

#### [v6.7.0] — 2026-11-26 (Demo con 4 plantillas)
- AutoPrevias Demo: elige la duración de la previa entre 15 s, 30 s, 1 min y 2 min (los cortes los elige AutoPrevias).

#### [v6.6.0] — 2026-11-16 (Efectos al darle al play y progresivos)
- Sin botón «▶ Oír»: los efectos suenan al reproducir el tema; entran y salen poco a poco.

#### [v6.5.2] — 2026-11-10 (Vista previa en Windows y foto más fácil)
- Corregido «[WinError 6]» en la vista previa del vídeo en Windows; «Mi foto» pide una sola foto y nunca la corta.

#### [v6.5.1] — 2026-11-10 (FFmpeg incluido en Windows)
- Corregido «no se encuentra FFmpeg» al crear vídeos en Windows: viene en el instalador y, si faltara, se descarga solo.

#### [v6.5.0] — 2026-11-09 (Vuelven los vídeos, más fáciles)
- Vuelven los vídeos con una tarjeta mucho más sencilla (formato, fondo animado o tu foto y «Ver cómo queda»); variación de BPM en un clic (Plus); arranque seguro en Windows que se recupera solo si la app se cierra al abrir.

#### [v6.4.0] — 2026-11-06 (Más sencilla y estable)
- Se retiran los vídeos en todas las ediciones; Flanger nativo (≈40× más rápido) y Filter Sweep continuo; sin congelaciones al cargar; corregido el cierre en la primera apertura en Windows.

#### [v6.3.1] — 2026-11-05 (La Demo, separada de la app normal)
- AutoPrevias Demo se instala en su propia carpeta (AutoPreviasDEMO), guarda sus ajustes aparte y se rotula como DEMO.

#### [v6.3.0] — 2026-11-04 (AutoPrevias Demo gratuita)
- Nueva app aparte **AutoPrevias Demo** (macOS y Windows): 7 días gratis, AutoPrevias elige los cortes, previa de 60 s en MP3 128k, sin vídeo ni edición; pasados los 7 días se bloquea y ofrece comprar. La cuenta atrás va ligada al equipo y no se reinicia borrando carpetas.

#### [v6.2.0] — 2026-11-03 (Más directo y más simple)
- Sin pantalla de destinos (directo a crear la previa), sin plantillas de 15/30 s, botón «✂ + Corte» muy visible, carpeta de previas fija (Música/Previas) con botón arriba, selector de imagen por formato para el vídeo, efectos más marcados, ▶ del corte arreglado en Windows y registro de cierres nativos.

#### [v6.1.0] — 2026-10-28 (Tu marca de agua en el vídeo y sin movimiento lateral)
- **Plus:** marca de agua propia (PNG/JPG) de principio a fin: se arrastra sobre la vista previa, se redimensiona (rueda del ratón), se gira, se voltea y se le baja la opacidad. La imagen del vídeo ya no se mueve de lado a lado: la carátula solo hace el empuje del kick.

#### [v6.0.4] — 2026-10-26 (Revisión de errores de Windows y macOS)
- Sin ventana negra de FFmpeg en Windows; «Abrir carpeta» selecciona el archivo; nombres de previa con caracteres no permitidos se adaptan solos; audio mono compatible; WAV con carátula grande ya no se «repara» por error; cerrar Lote/activación en marcha ya no cierra la app; FLAC/AIFF siempre a 24 bits; actualizador y licencia más robustos.

#### [v6.0.3] — 2026-10-22 (Activación de licencia en Windows con certificados antiguos)
- Corrige «No se pudo conectar con el servidor de licencias» en Windows sin los certificados de seguridad al día: la app lleva sus propios certificados como plan B. El aviso ahora indica el motivo (sin conexión, DNS/VPN o certificados).

#### [v6.0.2] — 2026-10-22 (Se retira «Vigilar carpeta»)
- Se elimina **Vigilar carpeta** (Plus): al abrir la app cargaba un tema de la carpeta sin que se pidiera y en algún equipo Windows la app se cerraba. Quien la tuviera activada queda sin ella; **Lote** sigue disponible.

#### [v6.0.1] — 2026-10-22 (Arreglo de la 6.0.0: ventana de licencia sin licencia activada)
- Corrige un fallo de la v6.0.0 en Mac que impedía publicarla. Incluye las licencias de 3 y 12 meses.

#### [v6.0.0] — 2026-10-22 (Licencias de 3 y 12 meses: días restantes, renovar y menú de licencia caducada)
- Licencias de **3 y 12 meses** (Basic y Plus), sin cobros automáticos; cuentan desde la activación. Las compras anteriores siguen siendo permanentes.
- ⚙ Licencia: «Caduca el … · quedan X días», botones **Renovar** y aviso diario con 7 días o menos.
- Al caducar: menú **«Tu licencia ha caducado»** con enlaces de compra (3 / 12 meses) y vuelta al panel de activación.

#### [v5.3.1] — 2026-10-20 (Firma y carátula sin duplicar, con «Editar» en ventana; notificación de previa terminada en Mac)
- **Firma y carátula** ya no aparece dos veces en el paso ③: queda la tarjeta de la derecha y «✎ Editar» abre una ventana con todos los datos.
- **Notificación al terminar la previa en Mac:** con la app en primer plano se usa el aviso del sistema (macOS no enseña los de la propia app); en segundo plano sale con el logo y abre la carpeta al pulsarla.

#### 🟢 [v5.3.0] — 2026-10-20 (Temas de la app, transiciones a 60 fps, carátula visible en el Finder y recorrido arreglado)
- **Temas (⚙ → Tema de la app):** Original, One Dark y Claro (se aplican al reiniciar); preparado para más temas.
- **Transiciones fluidas** (pasos, Estudio, resultados), cascada de tarjetas, onda que se descubre, destello al poner un efecto y logo de análisis con anillo de luz.
- **Firmar temas:** miniatura de la carátula leída del archivo guardado y casilla para que el Finder/Vista rápida de macOS enseñen la carátula del FLAC.
- **Recorrido:** textos bien medidos, un hueco de foco por elemento, apartado + «Paso x de y»; la versión ya no sale en la cabecera.

#### [v5.2.0] — 2026-10-20 (Botón «✂ + Corte», los 3 formatos de vídeo a la vez, icono nuevo y arreglos)
- **✂ + Corte (Basic y Plus):** un botón bajo la onda añade un corte nuevo con un clic (donde está el cursor o en el primer hueco libre).
- **Los tres formatos de vídeo a la vez (Basic y Plus):** marca 9:16, 1:1 y/o 16:9 y se genera un vídeo por formato («… 9x16.mp4», «… 1x1.mp4», «… 16x9.mp4»).
- **Icono nuevo** (cuadrado granate con el emblema «RR») en instaladores, ventana y notificaciones.
- **Arreglos:** al arrastrar un efecto sobre un corte se movía el corte (ahora manda el efecto); y al terminar de generar, la previa ya se ve y se oye en AutoPrevias (te lleva al paso ② con un aviso).

#### [v5.1.0] — 2026-10-20 (Botón «▶ Oír» para escuchar un efecto suelto)
- **▶ Oír efecto (Basic y Plus):** al seleccionar un efecto de la onda, un botón escucha solo ese efecto sobre el tema original con 2 s antes y 2 s después (⏹ Parar para detenerlo), sin generar la previa.

#### [v5.0.0] — 2026-10-19 (Versión 5: rediseño completo, más fácil — asistente de 3 pasos, destinos, modo Estudio)
- **Asistente de 3 pasos** (Tu tema · Tu previa · Exportar) con cinta de pasos; pantalla **«¿Para qué es esta previa?»** con seis destinos; paso ② y ③ con diseño nuevo (tarjetas, interruptores, «Retocar con más detalle», tarjetas de formato).
- **Modo Estudio** (Ctrl/⌘ + E), **deshacer/rehacer**, **atajos de teclado** (F1 = ayuda), arrastrar y soltar en toda la ventana, **inicio nuevo**, cabecera con menús **Herramientas** y **Ayuda**, **avisos con diseño** y más animaciones. Recorrido y manuales PDF actualizados.

#### [v4.1.0] — 2026-10-19 (Arranque y final de la previa a tu elección; cortes y efectos corregidos)
- **Plus: arranque y final de la previa a tu elección**, siempre a la vista: efecto de vinilo (de 0 al tempo al empezar, frenazo hasta parar al acabar, en los segundos que elijas) o a los BPM originales. **Botones ▶ ✕ sobre cada corte en la onda**, y arreglados ▶ ✕ 📍 de la tabla de cortes. Pinchar un efecto ya no mueve la onda ni la reproducción.
- **Firmar tema:** la carátula ahora se incrusta siempre (JPG, PNG, WebP, GIF…), se comprueba en el archivo guardado y la ventana avisa si no hay ninguna; usa la carátula y las etiquetas de «Firma y carátula». En WAV, etiquetas compatibles con Rekordbox, Serato, Música y el Explorador de Windows.

#### [v4.0.0] — 2026-10-19 (Versión 4: efectos en la onda, cortes con nombre y orden, firmar temas enteros)
- **Efectos en la onda (Basic y Plus):** tarjetas **Flanger**, **Filter Sweep ↗** y **Filter Sweep ↘** que se arrastran hasta la forma de onda; el bloque se mueve y se estira como un corte, con inicio, duración e intensidad ajustables, ajuste al pulso, Supr para borrar y vista apagada si cae fuera de los cortes. Desaparecen los efectos automáticos antes del drop.
- **Cortes con nombre y orden (Basic y Plus):** «Corte 1», «Corte 2»… con **▲ ▼** para ordenarlos y botones para que la previa **empiece al inicio o a mitad del tema** (o donde arrastres el primer corte). **Plus:** arranque de la previa a elegir (**vinilo de 0 al tempo en N segundos** o **BPM originales**) y **🖋 Firmar tema**: ventana para firmar **canciones enteras** con carátula y etiquetas en **FLAC/WAV a máxima calidad**, sin tocar el audio. **Notificaciones con el logo de AutoPrevias** que abren la carpeta al pulsarlas, **más animaciones** y las **previas en WAV ahora llevan carátula y etiquetas**. Paso nuevo en el recorrido de bienvenida y capítulos nuevos en los manuales. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.9.0] — 2026-10-14 (Recorrido de bienvenida)
- **Tutorial interactivo de primer uso:** al instalar y abrir AutoPrevias por primera vez ofrece **«Hacer el recorrido»** u **«Omitir»** (solo esa vez). El recorrido oscurece la ventana y resalta, paso a paso y con ejemplos, toda la app (con una pista de ejemplo, sin guardar nada); se maneja con Siguiente/Atrás o con el teclado y se sale con Esc. En castellano e inglés; se puede repetir desde ⚙ Licencia. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.8.0] — 2026-10-14 (Más rápida y más fluida)
- **Análisis de la canción hasta ~2 veces más rápido** y **vídeo hasta ~2,4 veces más rápido**, con resultados idénticos; ajuste **Rendimiento** (Automático / Ahorro / Máximo) y menos consumo en reposo. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.7.0] — 2026-10-14 (Panel de vídeo más fácil)
- Tarjeta única de vídeo con **botones de formato**, **looks de un clic**, **arrastrar una imagen** como fondo, **vista previa en vivo** al personalizar, **resumen antes de generar** y **opciones avanzadas plegables**. **Basic** ve las opciones de Plus bloqueadas. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.6.0] — 2026-10-14 (Vídeo con tu propia imagen)
- **Plus:** fondo con tu foto (una por formato), onda de sonido en barras, línea o círculo con posición a elegir, final con tu imagen, aviso si la imagen no tiene el formato del vídeo y opción de «solo la foto». **Basic:** elige el final entre la firma o un fundido a negro. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.5.1] — 2026-10-13 (Licencias por edición y más robustas)
- **Una clave Basic solo activa Basic y una Plus solo activa Plus.** Una caída puntual del servicio de licencias ya no te pide la clave de nuevo. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.5.0] — 2026-10-13 (Vídeo también en Basic)
- **Basic genera vídeo animado** (plantillas Neón, desde el MP3) con una **marca de agua pequeña** «Generado por Radical Records · AutoPrevias Basic» y cierre con firma. **Plus** lo exporta **sin marca de agua** y deja **elegir el final**: firma AutoPrevias, fundido a negro o sin cierre. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.4.0] — 2026-10-13 (Vista previa del vídeo)
- Botón **«👁 Vista previa»**: ves unos segundos del vídeo con sonido antes de generarlo. Al marcar el vídeo, el **MP3 se exporta siempre** (sin previa no hay vídeo). Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.3.1] — 2026-10-13 (Título del vídeo elegible)
- Nuevo campo **«Título»** para elegir el nombre que sale en el vídeo animado; si se deja vacío usa el nombre de la pista (antes salía «Previa»). El vídeo cierra con «Generado por AutoPrevias · Radical Records» y el enlace de compra. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.3.0] — 2026-10-13 (Vídeo animado Radical Neón)
- **Vídeo animado «Radical Neón»** con tu carátula, analizador de espectro y destellos al ritmo del bombo, en **9:16, 1:1 y 16:9** (nuevo formato YouTube). Manuales PDF actualizados. Detalle en el [CHANGELOG](CHANGELOG.md).

#### [v3.2.0] — 2026-10-13 (Una licencia = un equipo, verificación automática)
- **Una licencia = un equipo**: si tu clave ya está activa en un ordenador no se puede activar en otro hasta que la desactives allí (la desactivación ahora libera la clave en el servidor) o pasen 15 días sin conexión de ese equipo.
- **Verificación automática**: la app se comprueba sola con el servidor en cada arranque y cada 6 horas; ya no vuelve a pedir la clave tras 14 días (era un fallo: la reverificación no existía).
- Clave guardada cifrada y ligada al equipo; mensajes claros en español e inglés. Detalle en el [CHANGELOG](CHANGELOG.md).

#### 🟢 [v3.1.0] — 2026-10-12 (Modo promo antifugas, presets, Recientes, Licencia y ajustes, inglés)
- **Modo promo antifugas**, **presets de firma y de estilo**, **panel de Recientes con «Reabrir proyecto»**, pantalla **«⚙ Licencia»** e **interfaz en inglés** (siempre arranca en castellano). Novedades de actualización con formato limpio.

#### [v3.0.1] — 2026-10-12 (Actualización directa, sin páginas web)
- El auto-update descarga el instalador directamente en la carpeta Descargas, lo verifica y lo abre. Si falla, ofrece *Reintentar* dentro de la propia ventana; no abre el navegador.

#### [v3.0.0] — 2026-10-12 (Licencias operativas + actualizaciones automáticas con ventana propia)
- **Auto-update completo**: al arrancar, AutoPrevias avisa de versiones nuevas en una ventana con las novedades, descarga el instalador de tu sistema y edición con barra de progreso, verifica su integridad (SHA-256) y lo abre. Puedes elegir *Más tarde* u *Omitir esta versión*.
- Incluye la corrección de activación de licencia de v2.9.7.

#### [v2.9.7] — 2026-10-12 (Hotfix: la clave de licencia ya se acepta)
- **Activación corregida**: el servidor de licencias bloqueaba la identificación que enviaba la app. Ahora la clave se verifica correctamente.
- **Sin cierres al activar**: se elimina el componente de certificados de v2.9.6 que provocaba un cierre inesperado.

#### [v2.9.6] — 2026-10-12 (Intento con certifi — provocaba cierre inesperado)
- **Corrección definitiva del SSL en macOS**: se incluye `certifi` en el instalador, con su propio bundle de certificados de confianza. La verificación de licencia ya no depende de los certificados del sistema operativo y funciona correctamente en cualquier macOS.

#### [v2.9.5] — 2026-10-12 (Hotfix: clave de licencia no se aceptaba en macOS)
- **Corrección crítica de licencias en macOS**: los instaladores compilados no encontraban los certificados SSL del sistema, haciendo que la verificación de clave fallara siempre aunque la clave fuera correcta. Ahora el verificador carga explícitamente los certificados raíz de macOS y la activación funciona correctamente.

#### [v2.9.4] — 2026-10-12 (Hotfix: la app se cerraba sin mostrar pantalla de activación)
- **Corrección crítica de arranque**: un import obsoleto causaba que la pantalla de activación no apareciera y la app se cerrara de inmediato al arrancar. Ahora la pantalla de activación se muestra correctamente.

#### [v2.9.3] — 2026-10-12 (Hotfix: activación de licencia fallaba en instaladores compilados)
- **Corrección crítica del sistema de licencias**: los instaladores v2.9.1–v2.9.2 enviaban un campo `product_id` que el Worker ya no acepta tras la reescritura. Ahora solo se envía `license_key` y el Worker gestiona internamente la verificación. Las claves compradas ya funcionan.

---

#### 🟢 [v2.9.2] — 2026-10-08 (Hotfix: verificación de licencia siempre fallaba por URL de producto incorrecta)
- **Corrección crítica del sistema de licencias**: la verificación enviaba solo el código corto del producto (`NVkaK`) cuando la API de Payhip requiere la URL completa (`https://payhip.com/b/NVkaK`). Todas las claves válidas eran rechazadas como "no válidas". Corregido.

---

#### 🔒 [v2.9.1] — 2026-10-08 (Pantalla de activación con identidad visual oficial y enlace directo de compra)
- **Diálogo de activación rediseñado**: colores rojos corporativos, logo oficial de AutoPrevias (72×72 px) y campo de clave con fuente monoespaciada para mayor legibilidad.
- **Enlace de compra contextual**: el botón "Obtener licencia" abre directamente la tienda `payhip.com/RADICALRECVLC`.
- **Reverificación cada 7 días** con período de gracia de 14 días sin conexión.

---

#### 🆕 [v2.9.0] — 2026-10-08 (Sistema completo de licencias Basic/Plus con verificación segura y activación por clave)
- **Sistema de licencias completo**: al arrancar la app en versión compilada se verifica la licencia contra los servidores de Payhip a través de un proxy seguro. Si no hay licencia activa aparece la pantalla de activación donde el usuario introduce su clave de compra. Las claves de Basic y Plus desbloquean cada edición automáticamente.
- **Período de gracia de 14 días**: la app funciona sin conexión hasta 14 días desde la última verificación exitosa.
- **Verificación en segundo plano cada 7 días**: completamente silenciosa, sin interrumpir el trabajo.

---

#### 🟢 [v2.8.2] — 2026-10-08 (WAV con firma y carátula completa; secciones exclusivas ocultas en Basic)
- **WAV exportado con metadatos y carátula completos**: igual que el MP3, el archivo WAV ahora incluye artista, sello, álbum, BPM, clave y carátula incrustada. Antes salía completamente sin etiquetas.
- **Edición Básica sin sección de Firma**: los campos de artista, sello, álbum y carátula quedan ocultos en Basic — exclusivos de Plus.
- **Edición Básica sin efectos de estudio**: Flanger, Filter Sweep y Master LUFS ocultos en Basic — exclusivos de Plus.

---

#### 🟢 [v2.8.1] — 2026-10-08 (Auto-update simplificado: consulta directa a la API pública de GitHub)
- **Comprobador de versiones simplificado**: consulta directamente la API pública de GitHub, eliminando la necesidad del proxy Cloudflare. Requiere repositorio público (ya lo es).

---

#### 🚀 [v2.8.0] — 2026-10-08 (Corrección manual de BPM, notificaciones nativas, informe de lote, auto-update y log de fallos)
- **Corrección manual de BPM**: doble clic sobre la tarjeta de BPM para introducir el valor real. El motor usa el BPM corregido sin necesidad de reanalizar.
- **Notificaciones nativas del sistema operativo**: al terminar una exportación (individual o lote), el SO muestra una notificación emergente con el nombre del archivo. Funciona en macOS y Windows.
- **Informe de lote exportado automáticamente**: al completar el modo Lote, se genera `autoprevias_lote_YYYYMMDD_HHMMSS.txt` con el resumen de archivos producidos.
- **Sistema de actualizaciones automáticas**: al arrancar, la app comprueba si hay versión nueva. Si hay actualización, aparece un banner discreto con enlace directo a la descarga.
- **Registro de fallos con rotación**: los errores no capturados se guardan en `~/Library/Logs/AutoPrevias/crashes.log` (macOS) o `%LOCALAPPDATA%\AutoPrevias\logs\crashes.log` (Windows), máx. 3 ficheros de 512 KB.

---

#### 🚀 [v2.7.0] — 2026-10-08 (FLAC/AIFF con firma completa, batch con firma, FX recordados, 8 correcciones de bugs)
- **FLAC y AIFF con firma y carátula completas**: todos los metadatos y portada incrustados, igual que el MP3. Antes salían completamente sin etiquetas.
- **Procesamiento por lote con firma**: los temas del modo Lote usan el artista, sello, álbum y género guardados en la sección de Firma.
- **FX recordados entre sesiones**: Flanger, Filter Sweep y Master LUFS se guardan y restauran automáticamente.
- **Firma y carátula no se recordaban entre sesiones**: corregido — artista, sello, álbum y género ahora persisten al cerrar la app.
- **Carpeta de destino incorrecta en Basic**: la tarjeta de éxito mostraba una ruta de caché interna en vez de la carpeta real del usuario.
- **Archivo temporal aparecía en el listado de exportación**: `autoprevias_temp_XXX.wav` ya no aparece junto a los archivos reales.
- **Basic exportaba WAV oculto sin metadatos**: el checkbox WAV estaba oculto pero activo; ahora Basic solo exporta MP3.
- **Año del copyright hardcodeado a 2026**: ahora se usa el año real del sistema, evitando metadatos incorrectos en 2027+.
- **Carpeta vigilada detectaba el mismo archivo dos veces en macOS**: corregido el filtrado de extensiones en sistemas de archivos sin distinción de mayúsculas.
- **Timer del playhead no se detenía al cerrar**: el timer de 45 ms ya se detiene correctamente al destruir el widget.
- **Guardado de configuración atómico**: escribe primero a un archivo temporal y luego reemplaza, evitando JSON corrupto si la app se cierra a mitad de escritura.

---

#### 🟢 [v2.6.2] — 2026-10-07 (Fix definitivo ventana fantasma "Vinilo" en macOS y correcciones de arranque en Basic)
- **Ventana fantasma de "Vinilo" eliminada definitivamente**: la causa raíz era `QSplashScreen.finish()` inicializando handles nativos antes de que la ventana principal fuera visible. Ahora la ventana se muestra primero (`win.show()`) y el splash se cierra 80 ms después mediante timer, evitando cualquier inicialización prematura de controles nativos.
- **Email de soporte tapado por el badge de edición**: header ampliado de 58 px a 72 px para que todos los elementos (logo, estado, badge, email) quepan sin solaparse.
- **Edición Básica no arrancaba correctamente**: el splash no se cerraba debido al orden previo de `win.show()` + `splash.finish()`. Resuelto con el nuevo patrón con timer.

---

#### 🟢 [v2.6.1] — 2026-10-07 (Animaciones de UI: tarjetas de estadísticas, filas de tabla y brillo pulsante en playhead)
- **Animación de tarjetas de estadísticas**: las 6 tarjetas (BPM, clave, drops, etc.) aparecen con fundido escalonado al cargar un tema.
- **Filas de tabla de cortes animadas**: cada fila aparece de forma escalonada de arriba abajo al regenerar los cortes.
- **Brillo pulsante en el playhead**: la línea roja del reproductor pulsa sutilmente mientras hay audio cargado.
- **Ventana fantasma de "Vinilo" en macOS (primer fix)**: eliminado el `processEvents()` que inicializaba controles nativos prematuramente.

---

#### 🚀 [v2.6.0] — 2026-10-07 (Splash Screen animado, pantalla de análisis animada, botón "← Nuevo track" siempre visible, cache de hardware)
- **Splash Screen animado al arranque**: logo de Radical Records con barra de progreso y mensajes de estado mientras carga el motor de audio.
- **Pantalla de análisis animada**: al cargar un archivo se muestra el logo RR pulsando con barra de progreso en tiempo real.
- **Botón "← Nuevo track" siempre visible** en la barra de presets del panel de resultados, sin necesidad de desplazarse.
- **Cache de hardware**: los specs del PC (CPU, cores, RAM, plataforma) se guardan en `hw_cache.json` en el primer inicio.
- **Badge de edición Plus/Básica mejorado**: gradiente de color, tipografía más grande y padding ampliado.
- **Badge "PRO STUDIO" con versión real**: muestra la versión instalada actual en lugar de un número fijo.

---

#### 🟢 [v2.5.1] — 2026-10-07 (Cortes más musicales: buildups detectados correctamente en todos los géneros)
- **Cortes de previa más musicales**: el algoritmo ya no descartaba buildups de temas donde el bombo continúa durante la subida (dance, house, hardstyle). Los cortes ahora aterrizan correctamente en el inicio de la subida o breakdown más cercano.
- **Detección de buildup mejorada**: eliminada la restricción errónea que exigía ausencia de bombo para detectar una subida. Los 1-2 compases antes del drop (redoble / corte vocal) siempre se incluyen como buildup.
- **Inicio de INTRO ajustado**: los primeros 8 compases se clasifican como INTRO (antes 12), evitando solapamiento con buildups cortos al inicio.

---

#### 🚀 [v2.5.0] — 2026-10-07 (Voice Drop con región visual dorada y ducking profesional 1s/20%; Keylock eliminado)
- **Voice Drop con región visual**: la waveform muestra una región sombreada dorada que indica exactamente cuánto dura el voice drop (no solo una línea). El label muestra también la duración del archivo.
- **Ducking profesional de 1 segundo a 20%**: el master baja progresivamente al 20% antes del voice drop, se mantiene durante él y sube de vuelta al 100% con rampa suave. Sin cortes bruscos.
- **Keylock eliminado**: la app usa siempre modo Vinilo (+Pitch Armónico). La opción se ha retirado de la interfaz.

---

#### 🚀 [v2.4.0] — 2026-10-07 (4 instaladores por release: Basic/Plus × macOS/Windows; edición horneada en compilación)
- **4 instaladores compilados por release**: Basic macOS, Basic Windows, Plus macOS, Plus Windows. La edición queda horneada en el binario en tiempo de compilación mediante `src/_edition.py` generado por el CI — el usuario no puede cambiar de edición editando archivos.
- **`BAKED_EDITION` autoritativo**: si el módulo `src._edition` existe (build compilado), su valor no puede ser sobreescrito por el JSON de configuración.
- **Inno Setup actualizado**: acepta `/DEdition=basic|plus`, genera `AppId`, `DefaultDirName` y nombre del instalador distintos por edición, permitiendo que Basic y Plus coexistan instalados en el mismo PC sin conflicto.

---

#### 🚀 [v2.3.0] — 2026-10-07 (Sistema de ediciones Basic/Plus con badge de color, launchers dedicados y argumento --edition)
- **Edición PLUS**: acceso completo — exportación WAV/FLAC/AIFF/Vídeo, Voice Drop, editor avanzado de cortes/BPM, modo lote y vigilar carpeta.
- **Edición BÁSICA**: solo MP3, modo Vinyl fijo, sin vídeo, sin Voice Drop, sin editor avanzado ni lote. Pensada para precio de entrada.
- **Badge de edición en el header**: etiqueta de color diferenciada ("✦ PLUS" o "◈ BÁSICA") siempre visible.
- **4 launchers dedicados**: `AutoPrevias_Plus.command`, `AutoPrevias_Basic.command`, `AutoPrevias_Plus.bat`, `AutoPrevias_Basic.bat`.
- **Argumento `--edition=`** en `main.py` para forzar la edición desde línea de comandos.

---

#### 🟢 [v2.2.0] — 2026-10-07 (Botón "Generar otra previa" en la tarjeta de éxito)
- **Botón "Generar otra previa"**: tras exportar, un botón rojo abre directamente un selector de archivos para cargar un nuevo track y generar su previa sin reiniciar la app. El análisis se lanza automáticamente.

---

#### 🟢 [v2.1.0] — 2026-10-06 (7 correcciones de bugs críticos: Keylock, vídeo, carátula, tempo, voice drop y persistencia)
- **Keylock corregido**: el factor de time-stretch estaba invertido (`1/rate`), haciendo la previa más lenta. Corregido para que el tempo aumente correctamente.
- **Keylock incluye spin-up/spin-down**: los primeros y últimos segundos usan varispeed vinilo mientras el cuerpo central mantiene el tono bloqueado.
- **Vídeo en 1:1 corregido**: el `aspect_ratio` no se incluía en el diccionario de metadatos — vídeo siempre exportaba en 9:16 aunque se seleccionara 1:1.
- **Tempo máximo reducido a 3%**: el valor por defecto era 15%, causando variaciones de hasta ~19 BPM. Ahora el rango es sutil y profesional.
- **Carátula guardada no se cargaba**: corregido el orden de prioridad (carátula guardada → carátula embebida → logo oficial).
- **Preferencias de exportación no persistían**: modo de velocidad, paleta de vídeo y ratio de aspecto ahora se guardan junto a la firma/carátula.
- **Voice Drop con marcador visual arrastrable**: línea dorada discontinua en la waveform que el usuario puede arrastrar para elegir la posición exacta (modo "Manual") o usar Pre-Drop/Intro automáticos.

---

#### 🌟 [v2.0.0] — 2026-10-06 (BIG UPDATE: Modo DJ Vinyl vs Keylock, Voice Drop con Auto-Ducking, Plantilla de Vídeo Hiper-Pro con Paletas Neón y Barra TikTok, Extracción Automática de Carátulas, Historial Recientes y Carpeta Vigilada)
- **Modo DJ Vinyl Speedup vs Keylock Digital (Apartado 1: 1):**
  - *Vinyl Clásico*: Aceleración con pitch armónico continuo (estilo Technics 1200 / CDJ vinyl), subiendo BPM y tono musical en perfecta sincronía analógica.
  - *Keylock Digital*: Time-stretching de estudio que preserva la afinación musical y escala original de la pista mientras acelera el tempo.
- **Firma Vocal / Voice Drop Personalizable con Auto-Ducking (Apartado 1: 3):**
  - Inserción de sello de voz / id de DJ con atenuación dinámica inteligente (-4 dB auto-ducking) y selección de ubicación: *Pre-Drop* (3.8 segundos antes del impacto del drop) o *Intro* (al inicio de la previa).
- **Extracción Automática de Carátulas Incrustadas (Apartado 2: 2):**
  - Detección y extracción nativa ultrarrápida vía FFmpeg de imágenes incrustadas en archivos ID3v2, FLAC PICTURE, Vorbis, AIFF y M4A sin dependencias externas pesadas.
- **Plantilla de Vídeo Hiper-Profesional para Redes (Apartado 2: 3 & 4):**
  - Rediseño estético total con fondo cinemático ultranítido desenfocado, biseles neón multicapa y tarjeta de cristal esmerilado (*glassmorphism*).
  - Selector de 5 paletas neón de estudio: *Cian & Magenta Radical*, *Verde Neón Rave*, *Rojo Carmesí Studio*, *Ámbar Gold & Solar* y *Cyber Violet*.
  - Barra de progreso TikTok / Reels animada fotograma a fotograma en el borde inferior a juego con la paleta de color.
  - Píldora promocional dinámica y personalizable en la zona superior (ej. "¡YA DISPONIBLE EN TODAS LAS PLATAFORMAS!").
- **Historial de Temas Recientes con 1 Clic (Apartado 3: 3):**
  - Acceso inmediato en el header a través del botón `🕒 Recientes` para recargar pistas previas con un solo clic y gestión de vaciado.
- **Carpeta Vigilada / Watch Folder en Segundo Plano (Apartado 4: 1):**
  - Escáner centinela en segundo plano (`👁️ Vigilar Carpeta`) que monitoriza cualquier directorio seleccionado cada 4 segundos y genera la previa en cuanto detecta un nuevo archivo de audio.

---

#### 🚀 [v1.2.4] — 2026-10-06 (Arranque Universal en Windows sin Permisos de Administrador y Permisos NTFS users-modify)
- **Ejecución como Usuario Estándar (Non-Admin Fix):**
  - Asignación explícita de permisos NTFS `users-modify` en Inno Setup (`installer/windows/setup.iss`) sobre el directorio de instalación `{app}` y todos sus archivos, permitiendo que cualquier usuario estándar de Windows ejecute la aplicación sin requerir elevación "Ejecutar como administrador".
  - Habilitación de la directiva `PrivilegesRequiredOverridesAllowed=dialog commandline` en Inno Setup para permitir la instalación tanto por usuario actual (sin UAC en `%LOCALAPPDATA%\Programs\AutoPrevias`) como para todos los usuarios.
  - Endurecimiento de rutas en `src/config.py` con comprobación estricta de ejecutables standalone (`__compiled__` / `frozen`) y fallbacks defensivos a directorios `%TEMP%`.
- **Validación en Campo:**
  - Confirmado por el usuario: arranque instantáneo en Windows 64-bit y Windows ARM64 en Parallels sin privilegios administrativos.

---

#### 🟢 [v1.2.3] — 2026-10-06 (Prevención de Fork-Bombs, Bytecode Read-Only y Plugins Qt Completos en Windows)
- **Prevención de Procesos Colgados (`multiprocessing.freeze_support`):**
  - Inclusión de `multiprocessing.freeze_support()` en la cabecera de `src/main.py` para evitar que librerías científicas re-ejecuten el `.exe` en bucle infinito en Windows.
- **Desactivación de Bytecode en Runtime:**
  - Forzado incondicional de `sys.dont_write_bytecode = True` para impedir que Python intente escribir archivos `.pyc` dentro de carpetas protegidas de Windows.
- **Precompilación AOT en el Bundle:**
  - Ejecución de `compileall.compile_dir` durante `scripts/bundle_runtime_deps.py` garantizando que todo el código esté precompilado antes de crear el instalador.
- **Plugins Qt Nativos Completos:**
  - Empaquetado explícito de plugins Qt (`sensible,multimedia,platforms,styles,imageformats`) asegurando la presencia de `qwindows.dll` y estilos nativos Fusion.
- **Logging Ultrarrápido y Diálogo de Error Nativo:**
  - Registro inmediato de arranque en `%TEMP%\autoprevias_startup.log` y captura visual con `MessageBoxW` ante cualquier excepción crítica.

---

#### 🚀 [v1.2.2] — 2026-10-06 (Calibración Musical con Referencias Reales PREVIA 2 y Preset por Defecto de 120s / 2 Min)
- **Ingeniería Inversa y Aprendizaje de Estructura Musical (`ORIGINAL 2.flac` vs `PREVIA 2.wav`):**
  - Análisis con Chroma CENS y Beat Grid denso que reveló el patrón comercial de Radical Records:
    * **Corte 1 (Apertura)**: Inicio exacto desde `0.0s` (compás 1) cuando la intro es de $\le 16$ compases, empalmando con subida 1 y Drop 1.
    * **Corte 2 (Núcleo Melódico Central)**: Inclusión de hasta 12-16 compases del breakdown melódico central (sintetizadores y vocales principales) antes de la subida central y Drop 2 clímax.
    * **Corte 3 (Clímax Final)**: Subida final + Drop final cerrado en límite de frase musical.
- **Nuevo Preset por Defecto de 120 Segundos / 2 Minutos (Club):**
  - Cuarto preset rápido en interfaz y motor configurado como valor por defecto (`default_preset_sec: 120`).
- **Modo Consola `attach`:**
  - Configurado `--windows-console-mode=attach` en Nuitka para permitir ejecución limpia desde escritorio y trazas inmediatas si se ejecuta desde consola.

---

#### 🟢 [v1.2.1] — 2026-10-05 (Parche de Directorio de Trabajo y Renderizado Seguro Software OpenGL)
- **Configuración de WorkingDir en Inno Setup:**
  - Asignación explícita de `WorkingDir: "{app}"` en los accesos directos de Inno Setup para garantizar la resolución correcta de rutas relativas y assets.
- **Renderizado por Software Seguro:**
  - Activación forzada de `QT_OPENGL=software`, `QT_QUICK_BACKEND=software` y `AA_UseSoftwareOpenGL` para evitar cierres en máquinas virtuales o controladores GPU incompatibles.

---

#### 🚀 [v1.2.0] — 2026-10-05 (Subcarpeta Automática 'Previas', Plantilla de Vídeo Viral, Flanger Pre-Drop Agresivo y Acceso Inmediato en Finder/Explorador)
- **Organización Automática en Subcarpeta `Previas/`:**
  - Todas las previas generadas se guardan de forma limpia dentro de una subcarpeta dedicada llamada `Previas` en el directorio de la canción original (o en la carpeta personalizada configurada), evitando mezclar archivos con proyectos o grabaciones originales.
- **Rediseño Total de la Plantilla de Vídeo para Redes (TikTok, Reels, Shorts):**
  - Fondo cinemático con color grading profundo (`eq=brightness=-0.35:contrast=1.35:saturation=2.2,boxblur=40:5`).
  - Carátula de estudio con esquinas redondeadas (`radius=28`), máscara alfa y doble bisel neón iluminado.
  - Analizador de espectro FFT tricolor (Cian/Magenta/Ámbar) + osciloscopio analógico central sólido (`draw=full`) sobre tarjeta glassmórfica con marcadores de frecuencia y niveles de mezcla.
  - Iconos vectoriales nítidos dibujados en Pillow (rayo BPM, vinilo Tonalidad, faders Master, estrella Exclusivo) sustituyendo caracteres emoji rotos.
  - Tipografía broadcast en gran formato con sombras profundas e indicador `REC` en vivo.
- **Efectos Pre-Drop Agresivos y Automáticos:**
  - Flanger de estudio con feedback (0.74), profundidad (3.8ms), LFO (0.65 Hz), mezcla wet (75%), rampa suave de 0.6s y parada en seco micro-atenuada (3ms) en el beat 1 del drop.
  - Activación automática 5 segundos antes de cada drop real.
- **Claridad de Destino y Botones Directos de Apertura:**
  - Tarjeta verde de confirmación `_card_export_success` en la pantalla principal con desglose de archivos y botón directo `📂 Abrir Carpeta en Finder / Explorador`.
  - Selector visual explícito de carpeta en el Procesador por Lote (Batch), columna de acciones con botón `📂 Abrir` por fila, soporte para apertura por doble clic y diálogo emergente de resumen con botón directo a la carpeta.
- **Correcciones Críticas de Estabilidad y Compatibilidad:**
  - Corrección de la firma digital `codesign` en macOS ejecutando selftest con `PYTHONDONTWRITEBYTECODE=1` y limpiando `.pyc` antes de firmar para eliminar el aviso falso de Gatekeeper *"está dañado"*.
  - Cierre cooperativo seguro de hilos en `MainWindow` (`closeEvent`) eliminando el error `Abort trap: 6`.

---

#### 🚀 [v1.1.0] — 2026-10-05 (Lanzamiento Mayor de Estudio: Efectos Flanger/Sweep/Limiter, Windows ARM64, Clave Camelot, Vídeo Social 9:16 y Modo Lote)
- **Compatibilidad Universal con Windows ARM64 (Snapdragon X Elite / Parallels en Apple Silicon):**
  - Detección precisa de máquinas ARM mediante `GetNativeSystemInfo` y `IsWow64Process2` vía `ctypes` de Windows.
  - Activación automática de renderizado por software seguro (`QT_OPENGL=software`, `QT_QUICK_BACKEND=software`, `AA_UseSoftwareOpenGL`) eliminando cuelgues del controlador GPU emulado en `qwindows.dll`.
  - Instalador Inno Setup universal (`ArchitecturesInstallIn64BitMode=x64compatible arm64`).
- **Suite de Efectos de Estudio y Masterización (`src/engine/effects.py`):**
  - **Flanger Analógico Estéreo:** LFO sinusoidal continuo con desfase estéreo de 90°, modulación de delay, feedback y mezcla dry/wet.
  - **Filter Sweep Dinámico:** Barrido de filtro bicuadrático progresivo para tensión acústica en subidas.
  - **Voice Drop / Audio Tag:** Inserción de firma de voz con auto-ducking inteligente (-4 dB en pista base).
  - **Masterizador LUFS & Limitador Soft:** Normalización a -9 LUFS (Club/Beatport) con soft-clipping tangencial hiperbólico a -0.3 dB True Peak.
- **Detección Tonal Armónica y Rueda Camelot (`src/analysis/key.py`):**
  - Algoritmo Krumhansl-Schmuckler sobre perfiles cromáticos con correlación de Pearson y cálculo de confianza.
  - Visualización en panel de estadísticas (`CLAVE / CAMELOT`, ej. `8A · Am`).
  - Inyección en metadatos ID3v2 (`TKEY`, `TBPM`).
- **Generador de Vídeos Sociales para TikTok, Reels y Shorts (`src/engine/video.py`):**
  - Renderizado automático en formato vertical 9:16 (1080x1920) y cuadrado 1:1 con fondo desenfocado, carátula central nítida, visualizador interactivo de onda de audio reactivo y cartelería tipográfica.
- **Procesamiento por Lote (Batch Engine) (`src/ui/batch.py`):**
  - Encolado de carpetas o múltiples archivos para generación de previas en segundo plano.
  - Detección automática al arrastrar múltiples archivos al programa.
- **Modo Bucle Continuo (Loop Infinito) en Reproductor (`src/ui/player.py`):**
  - Botón `🔁` para reproducción ininterrumpida sin cortes.
- **Presets Rápidos de Duración:**
  - ⚡ 15s (Teaser / Stories) · 📻 30s (Promo Estándar) · 🚀 60s (Extended Showcase).
- **Formatos Profesionales de Exportación:**
  - WAV 24b, MP3 320k, FLAC Lossless, AIFF 24b y Vídeo Social MP4.

#### 🟢 [v1.0.8] — 2026-10-05 (Corrección de Bloqueo de Archivos en Windows y Sanitización Total de Repositorio Público)
- **Liberación explícita de descriptores de archivo en Windows:** Cierre inmediato de `QMediaPlayer` (`player.stop()`, desvinculación de URL y recolección de basura) para evitar bloqueos `PermissionError [WinError 32]` en Windows al procesar archivos temporales.
- **Empaquetado de plugins de QtMultimedia en bundles:** Inclusión de `libffmpegmediaplugin.dylib` y `windowsmediaplugin.dll` con resolución de rutas en `src/compat.py`.
- **Sanitización exhaustiva de privacidad:** Eliminación absoluta de nombres personales, rutas locales privadas y títulos privados en todo el repositorio público, documentación y commits para garantizar la privacidad institucional de Radical Records.
- **Diagnóstico y Selftest:** Superación al 100% de la suite de auto-diagnóstico en macOS y Windows.

#### 🟢 [v1.0.7] — 2026-10-05 (Estudio de Firma & Carátula y Carga Directa llvmlite en Windows)
- **Firma de Temas & Carátula Personalizada (Branding Studio):** Selector con Drag & Drop directo para imágenes (`.jpg`, `.jpeg`, `.png`, `.webp`) y panel de metadatos completos (Artista, Sello, Álbum, Género, Comentarios de promo y BPM automático `TBPM`). Normalizador `prepare_cover_art` que transforma cualquier arte a 1000x1000 JPEG cuadrado optimizado para Pioneer CDJ, Rekordbox, Serato, Apple Music y smartphones.
- **Resolución definitiva de `llvmlite.dll` en Windows:** Carga directa con `ctypes.CDLL` en `src/compat.py` interceptando `_load_lib`, evitando fallos de `importlib.resources` en Nuitka.
- **Migración a Repositorio Público:** GitHub Actions 100% gratuito e ilimitado para compilaciones de Windows y macOS.

#### 🟢 [v1.0.6] — 2026-10-05 (Parche de Backend Multimedia en Bundles y Carga de DLLs en Windows)
- **Activación del motor de reproducción nativo de PySide6 (`multimedia`):** Inclusión de los plugins de QtMultimedia (`libdarwinmediaplugin.dylib` en macOS y `windowsmediaplugin.dll` en Windows) mediante `--include-qt-plugins=sensible,multimedia` y sincronización con re-enlazado dinámico en `scripts/bundle_runtime_deps.py`, solucionando el fallo del reproductor integrado en las apps compiladas.
- **Resolución de carga de `llvmlite.dll` en Windows 64-bit:** Registro de directorios DLL mediante `os.add_dll_directory` en `src/compat.py` y copia redundante en la raíz del bundle para satisfacer la carga dinámica de `ctypes.CDLL`.
- **Selftest ampliado a 6 fases:** Verificación estricta de arranque y enlace de `QMediaPlayer` con el sistema de audio del SO anfitrión previo a la generación de instaladores.

#### 🟢 [v1.0.5] — 2026-10-05 (Parche de Inclusión de Módulos Estándar Críticos en Bundles Standalone)
- **Resolución de dependencias dinámicas de Numba y Librosa (`uuid`, `dis`, `inspect`, `opcode`):** Corrección del fallo `x ERROR EN SELFTEST: No module named 'uuid'` al ejecutar el binario compilado en macOS y Windows.
- **Inclusión directa en `src/compat.py` y workflow:** Los módulos estándar requeridos por los compiladores JIT y despachadores de Numba se declaran estáticamente y se empaquetan en los instaladores de ambos sistemas operativos.

#### 🟢 [v1.0.4] — 2026-10-05 (Parche de Extracción de FFmpeg en Windows)
- **Extracción de binarios en Windows con motor nativo de Python:** Sustitución de `tar` por `python -m zipfile` para garantizar una descompresión robusta del zip de FFmpeg en Windows.

#### 🟢 [v1.0.3] — 2026-10-05 (Parche de Rendimiento de Compilación CI/CD y Empaquetado de FFmpeg)
- **Aceleración radical de compilación (reducción de 82 min a ~12 min en Windows):** Supresión de Link-Time Optimization (`--lto=no`) en MSVC y Clang, eliminando el bloqueo monohilo de `/LTCG`.
- **Eliminación de bloatware de pruebas unitarias:** Bloqueo de importaciones recursivas de frameworks de tests (`--nofollow-import-to=librosa,pytest,unittest,lazy_loader.tests`) y uso de `--include-module=lazy_loader`.
- **Compilación paralela multiproceso:** Habilitación de `--jobs=2` en Windows y `--jobs=3` en macOS.
- **Inclusión verificada de FFmpeg en Windows:** Extracción directa con herramientas nativas de Windows (`curl` y `tar`), garantizando la presencia de `ffmpeg.exe` en el bundle distribuido.

#### 🟢 [v1.0.2] — 2026-10-05 (Parche Oficial de Compatibilidad de llvmlite en Windows)
- **Empaquetado y resolución de dependencias C de LLVM en Windows:** Inclusión de `llvmlite.dll` en `llvmlite/binding/` dentro del bundle distribuido, solucionando el fallo `OSError: Could not find/load shared object file 'llvmlite.dll'` al cargar `librosa` en ejecutables compilados de Windows x64.
- **Configuración de datos de paquete en Nuitka:** Activación explícita de `--include-package-data=llvmlite` en el runner de compilación de Windows.
- **Validación automatizada:** Superación íntegra de la suite de auto-diagnóstico `--selftest` en ambas plataformas (macOS ARM64 y Windows x64).

#### 🟢 [v1.0.1] — 2026-10-04 (Parche Oficial de Empaquetado y Compatibilidad)
- **Sincronizador de dependencias en tiempo de ejecución:** Creación de `scripts/bundle_runtime_deps.py` que asegura la inclusión de todas las dependencias científicas y de audio en paquetes autónomos Nuitka (`librosa`, `numba`, `llvmlite`, `decorator`, `joblib`, `msgpack`, `cloudpickle`, `pooch`, `platformdirs`, `requests`, `urllib3`, `certifi`, `idna`, `charset_normalizer`, `packaging`, `sklearn`, `threadpoolctl`, `narwhals`).
- **Corrección de firma ad-hoc en macOS:** Reubicación de carpetas `.dylibs` y reescritura de dependencias dinámicas con `install_name_tool` para firma ad-hoc sin errores de bundle en Apple codesign.
- **Soporte UTF-8 en consolas Windows:** Blindaje ante el codec CP1252 (`UnicodeEncodeError`) con `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8` y eliminación de caracteres no ASCII en scripts de empaquetado.
- **Resolución dinámica de versión:** Corrección de carga perezosa de `__version__` en `librosa` para el diagnóstico autónomo `--selftest`.
- **Especialización de matriz CI/CD:** Optimización de compilación automatizada enfocada exclusivamente en **macOS Apple Silicon (ARM64)** y **Windows 64-bit (x64)**.

#### 🟢 [v1.0.0] — 2026-10-04 (Lanzamiento Inicial Oficial)
- **Instaladores oficiales multi-plataforma:**
  - Build nativa macOS arm64 (Apple Silicon) en DMG con ventana drag-and-drop a Aplicaciones.
  - Asistente de instalación profesional para Windows x64 con Inno Setup, accesos directos y desinstalador limpio.
- **Motor HPSS avanzado:** Clasificación precisa entre descansos con bombos/vocales y drops melódicos densos.
- **FFmpeg integrado:** Binario autónomo para exportación MP3 a 320 kbps con carátula oficial de Radical Records y tags ID3 sin dependencias externas.
- **Rutas estándar del sistema:** Configuración y caché ubicadas en carpetas nativas de usuario (`Application Support` en Mac, `%APPDATA%` en Windows).
- **Modo `--selftest`:** Verificación completa de integridad del software en un único comando.
- **CI/CD con GitHub Actions:** Pipeline de compilación paralela, tests unitarios automatizados y releases con sumas SHA-256.

> Para revisar el historial técnico detallado de cada commit y parche, consulta el archivo [CHANGELOG.md](CHANGELOG.md).

---

## 🛠️ Guía de Desarrollo y Compilación Local

Para desarrolladores o ingenieros de audio que deseen trabajar en el código fuente o compilar localmente:

### Requisitos Previos
- **Python 3.11** instalado en el sistema.
- **Git**.
- **macOS:** Xcode Command Line Tools (`xcode-select --install`).
- **Windows:** Microsoft Visual C++ Build Tools o MinGW64.

### 1. Clonar el Repositorio
```bash
git clone https://github.com/borjacandeel/auto-previas.git
cd auto-previas
```

### 2. Configurar Entorno Virtual
```bash
python3.11 -m venv .venv
source .venv/bin/activate    # En macOS/Linux
# .venv\Scripts\activate     # En Windows
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt
```

### 3. Ejecutar la Aplicación en Modo Desarrollo
```bash
python src/main.py
```

### 4. Ejecutar la Suite de Pruebas y Diagnóstico
```bash
# Ejecutar tests unitarios
pytest tests/ -v

# Ejecutar el auto-diagnóstico interno
python src/main.py --selftest
```

### 4 bis. Regenerar los Manuales PDF

```bash
pip install playwright pillow pypdf   # y un Chromium disponible (CHROMIUM_PATH opcional)
python scripts/manual/build_manual.py          # captura la app real y genera los dos PDF en docs/manual/
python scripts/manual/build_manual.py plus --no-capture   # solo una edición, reutilizando capturas
```
Se ejecuta en cada cambio de versión; el test `tests/test_manual_pdfs.py` falla si los PDF no son de la versión actual.

### 5. Compilar los Instaladores Localmente con Nuitka
- **En macOS:**
  ```bash
  bash scripts/build_macos.sh
  ```
  *(Genera `dist/AutoPrevias.app` y la imagen `dist/AutoPrevias-1.0.0-macOS-<arch>.dmg`).*

- **En Windows:**
  ```bat
  scripts\build_windows.bat
  ```
  *(Compila el binario autónomo y genera `dist\AutoPrevias-Windows-x64-Setup.exe` mediante Inno Setup).*

---

## 💻 Requisitos del Sistema

| Componente | Requisito Mínimo | Requisito Recomendado |
| :--- | :--- | :--- |
| **Sistema Operativo (Mac)** | macOS 12 Monterey o superior | macOS 14 Sonoma o macOS 15 Sequoia |
| **Sistema Operativo (Windows)**| Windows 10 (64-bit) versión 1909+ | Windows 11 (64-bit) |
| **Procesador** | Intel Core i3 / Apple M1 | Intel Core i5 / AMD Ryzen 5 / Apple M2 o superior |
| **Memoria RAM** | 4 GB | 8 GB o más |
| **Espacio en Disco** | 500 MB libres | 1 GB libre (para archivos de caché y previsualización) |
| **Resolución de Pantalla** | 1280 x 720 px | 1920 x 1080 px o superior |

---

## ⚖️ Licencias y Componentes de Terceros

AutoPrevias integra librerías y componentes de código abierto de alto rendimiento para el tratamiento acústico y visual:
- **PySide6 / Qt 6:** Licenciado bajo LGPLv3.
- **FFmpeg:** Licenciado bajo LGPLv2.1 / GPLv3.
- **Pedalboard & Rubber Band Library:** Algoritmos de time-stretching licenciados bajo GNU GPLv3.
- **SoundFile & Librosa:** Licenciados bajo BSD / ISC.

Para una relación completa de autores y textos legales de licencias, consulta el documento [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).

---

## ✉️ Soporte Técnico y Contacto

- **Sello:** Radical Records
- **Correo electrónico de soporte:** [radicalrecordsvlc@gmail.com](mailto:radicalrecordsvlc@gmail.com)
- **Repositorio:** [github.com/borjacandeel/auto-previas](https://github.com/borjacandeel/auto-previas) *(Repositorio Oficial en GitHub)*

---

<div align="center">
  <sub>AutoPrevias © 2026 Radical Records. Todos los derechos reservados.</sub>
</div>
