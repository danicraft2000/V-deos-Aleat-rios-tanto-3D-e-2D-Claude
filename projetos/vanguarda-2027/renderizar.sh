#!/usr/bin/env bash
# Linux/macOS: ./renderizar.sh 05 final      (uma vinheta, várias entre aspas "05 06" ou todas; previa_hd, final ou final4k)
set -euo pipefail
cd "$(dirname "$0")"
BL="${BLENDER:-$(command -v blender || true)}"
[ -x "$BL" ] || { echo "Blender 5.3 não encontrado. Use: BLENDER=/caminho/blender ./renderizar.sh"; exit 1; }
CENA="${1:-todas}"; PERFIL="${2:-final}"
LISTA="$CENA"; [ "$CENA" = todas ] && LISTA="$(seq -w 1 20)"
for n in $LISTA; do                      # um Blender novo por vinheta: a memória da placa volta a zero
  "$BL" -b --python-exit-code 1 -P producao/render.py -- --cena "$n" --perfil "$PERFIL" --disp "${DISP:-AUTO}"
done
"$BL" -b --python-exit-code 1 -P producao/montar.py -- --cena $CENA --perfil "$PERFIL"
echo "Vídeos em $PWD/build/videos/$PERFIL"
