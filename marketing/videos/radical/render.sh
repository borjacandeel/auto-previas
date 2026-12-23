#!/bin/bash
# Render final por trozos (4 procesos a la vez) y montaje. Uso: render.sh <trabajo> <python> <skill/scripts> <salida.mp4>
set -e; S=$1; PY=$2; K=$3; OUT=$4; D="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$S/trozos"; cd "$S"; export LP_NUM_THREADS=1 OMP_NUM_THREADS=1
T="0 3 6 9 11.25 13.5 15 18 21 23.25 25.5 27 30 33 35.25 37.5 42"; set -- $T; L=""
while [ $# -gt 1 ]; do L="$L$1 $2\n"; shift; done
printf "$L" | xargs -P 4 -L 1 bash -c '[ -f "trozos/$3.ok" ] || { "$0" "$1/escenas.py" . clip $3 $4 "trozos/$3.mp4" 1440 120 > "trozos/$3.log" 2>&1 && touch "trozos/$3.ok"; }' "$PY" "$D" x
set -- $T; C=""; while [ $# -gt 1 ]; do [ -f "trozos/$1.ok" ]; C="$C trozos/$1.mp4"; shift; done
"$PY" "$K/montar.py" $C --audio audio/mezcla.wav --fps 120 --size 1440x2560 --out "$OUT"
"$PY" "$K/verificar.py" "$OUT" --size 1440x2560 --fps 120 --duration 42
