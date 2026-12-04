#!/usr/bin/env bash
# Junta o vídeo renderizado com a trilha e normaliza o volume para o padrão do YouTube/Instagram
# (-14 LUFS, pico real abaixo de -1,5 dBTP depois do AAC), em duas passadas: mede a trilha e depois aplica.
# Uso: ./finalizar.sh   -> build/Plano_dos_Sonhos_2027.mp4
set -euo pipefail
cd "$(dirname "$0")"
ALVO="I=-14:TP=-2.5:LRA=11"  # o AAC sobe o pico ~0,8 dB: mirando -2,5 o arquivo final fica abaixo de -1,5 dBTP
MEDIDAS=$(ffmpeg -hide_banner -nostats -i build/audio/mix.wav -af "loudnorm=$ALVO:print_format=json" -f null - 2>&1 |
  python3 -c "import sys, json; t = sys.stdin.read(); d = json.loads(t[t.rindex('{'):]); print(
    f\"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")")
ffmpeg -v error -y -i build/video_sem_audio.mp4 -i build/audio/mix.wav \
  -map 0:v -map 1:a -c:v copy \
  -af "loudnorm=$ALVO:$MEDIDAS:linear=true,aresample=48000" -c:a aac -b:a 192k \
  -movflags +faststart -shortest build/Plano_dos_Sonhos_2027.mp4
echo "pronto: build/Plano_dos_Sonhos_2027.mp4"
