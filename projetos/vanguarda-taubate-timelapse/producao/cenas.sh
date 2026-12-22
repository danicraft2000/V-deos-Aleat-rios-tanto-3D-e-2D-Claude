#!/bin/bash
# gera as 8 cenas 3D (6 épocas + 2 fases da obra) em ../build/cenas. uso: PY=python ./cenas.sh [processos]
cd "$(dirname "$0")"
export PY=${PY:-python}
gera() { $PY gera_cena.py $1 $2 $3 ../build/cenas/$4.blend 2>&1 | grep -E "CENA|Error|Traceback" ; }
export -f gera
printf '%s\n' "1980 pronto 0 c1980" "1988 pronto 1 c1988" "1998 pronto 1 c1998" "2003 pronto 1 c2003" "2011 pronto 1 c2011" "2026 pronto 1 c2026" "2003 bloco 1 c2003bloco" "2003 reboco 1 c2003reboco" | xargs -P ${1:-4} -L 1 bash -c 'gera $0 $1 $2 $3'
