#!/bin/bash
# Fila de render final: cada item é plano:largura:amostras (ex.: 3:1920:6 5:1600:8).
# Quadros já renderizados são pulados, então a fila pode ser interrompida e retomada a qualquer momento.
cd "$(dirname "$0")"
LOGS=../../build/logs
mkdir -p "$LOGS"
for item in "$@"; do
  IFS=: read -r P RES SPP <<< "$item"
  echo "$(date '+%F %T') plano $P (${RES}px, ${SPP} spp) começou" >> "$LOGS/geral.log"
  /opt/bvenv/bin/python render.py --plano "$P" --res "$RES" --spp "$SPP" >> "$LOGS/p$P.log" 2>&1
  n=$(ls ../../build/quadros/p$P 2>/dev/null | wc -l)
  echo "$(date '+%F %T') plano $P terminou: $n quadros" >> "$LOGS/geral.log"
done
