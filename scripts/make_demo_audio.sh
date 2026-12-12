#!/usr/bin/env bash
# Buat audio demo sintetis (beat + nada) untuk uji coba waveform tanpa file lagu asli.
# Pakai: bash scripts/make_demo_audio.sh demo.mp3 [durasi_detik]
set -eu
OUT="${1:-demo_audio.mp3}"
DUR="${2:-22}"
ffmpeg -v error -y -f lavfi \
  -i "aevalsrc='0.6*sin(2*PI*110*t)*lt(mod(t,0.5),0.18)+0.25*sin(2*PI*880*t)*lt(mod(t,0.25),0.05)+0.12*sin(2*PI*330*t)':d=${DUR}:s=44100" \
  -c:a libmp3lame -b:a 128k "$OUT"
echo "audio demo -> $OUT (${DUR}s)"
