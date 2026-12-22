#!/usr/bin/env bash
# Junta o vídeo renderizado com a mixagem e acerta o volume no padrão do YouTube (-14 LUFS).
# Uso: ./finalizar.sh
#   -> build/Fall_Guys_Semponia_Trailer.mp4       (1080p, 60 quadros, para o YouTube)
#   -> build/Fall_Guys_Semponia_Trailer_leve.mp4  (720p, para mandar no WhatsApp)
set -euo pipefail
cd "$(dirname "$0")"
NOME=build/Fall_Guys_Semponia_Trailer
ALVO="I=-14:TP=-1.5:LRA=11"
# 1a passada: mede. 2a passada: aplica um ganho só, sem mexer na dinâmica
M=$(ffmpeg -hide_banner -nostats -i build/mix.wav -af "loudnorm=$ALVO:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')
v() { echo "$M" | sed -n "s/.*\"$1\" : \"\([^\"]*\)\".*/\1/p"; }
AF="loudnorm=$ALVO:measured_I=$(v input_i):measured_TP=$(v input_tp):measured_LRA=$(v input_lra):measured_thresh=$(v input_thresh):offset=$(v target_offset):linear=true"
ffmpeg -v error -y -i build/video.mp4 -i build/mix.wav -map 0:v -map 1:a -c:v copy \
  -af "$AF" -c:a aac -b:a 256k -ar 48000 -movflags +faststart -shortest \
  -metadata title="Fall Guys: A Semponia da Temporada, o Filme (trailer de fã)" "$NOME.mp4"
ffmpeg -v error -y -i "$NOME.mp4" -vf "scale=1280:720:flags=lanczos" -c:v libx264 -preset medium -crf 25 -pix_fmt yuv420p \
  -c:a aac -b:a 160k -movflags +faststart "${NOME}_leve.mp4"
ls -lh "$NOME.mp4" "${NOME}_leve.mp4" | awk '{print $5, $9}'
