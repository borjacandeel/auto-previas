#!/bin/bash
# Render final por trozos (4 procesos a la vez) y montaje. Uso: render.sh <trabajo> <python> <skill/scripts> <salida.mp4>
set -e; S=$1; PY=$2; K=$3; OUT=$4; D="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$S/trozos"; cd "$S"; export LP_NUM_THREADS=1 OMP_NUM_THREADS=1
T="0 3 6 9 11.25 13.5 15 18 21 23.25 25.5 27 28 29 30 33 35.25 37.5 42"; set -- $T; L=""
while [ $# -gt 1 ]; do L="$L$1 $2\n"; shift; done
printf "$L" | xargs -P 4 -L 1 bash -c '[ -f "trozos/$3.ok" ] || { "$0" "$1/escenas.py" . clip $3 $4 "trozos/$3.mp4" 1440 120 > "trozos/$3.log" 2>&1 && touch "trozos/$3.ok"; }' "$PY" "$D" x
set -- $T; C=""; while [ $# -gt 1 ]; do [ -f "trozos/$1.ok" ]; C="$C trozos/$1.mp4"; shift; done
[ -f montaje.mp4 ] || "$PY" "$K/montar.py" $C --audio audio/mezcla.wav --fps 120 --size 1440x2560 --out montaje.mp4
# montar.py codifica el audio a 256 kb/s y los golpes pasan de 0 dBFS (+3 dB de pico real): se vuelve a poner a 320 kb/s (la imagen se copia)
ffmpeg -v error -n -i montaje.mp4 -i audio/mezcla.wav -map 0:v -map 1:a -c:v copy -af volume=-1dB -c:a aac -b:a 320k -ar 48000 -movflags +faststart "$OUT"
ffmpeg -hide_banner -nostats -i "$OUT" -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I|Peak):"      # pico: debe quedar por debajo de -1 dBFS
"$PY" "$K/verificar.py" "$OUT" --size 1440x2560 --fps 120 --duration 42
