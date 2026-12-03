#!/bin/bash
# Renderiza planos em sequência: ./renderizar.sh "1 3 4 2 9" [res] [spp]
cd "$(dirname "$0")"
LOG=../../build/logs
mkdir -p "$LOG"
for P in $1; do
  /opt/bvenv/bin/python render.py --plano "$P" --res "${2:-1920}" --spp "${3:-6}" >> "$LOG/p$P.log" 2>&1
  echo "plano $P terminou: $(ls ../../build/quadros/p$P 2>/dev/null | wc -l) quadros" >> "$LOG/geral.log"
done
