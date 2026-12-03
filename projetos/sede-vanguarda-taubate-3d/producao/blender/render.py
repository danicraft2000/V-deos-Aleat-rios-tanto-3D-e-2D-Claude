"""Renderiza um plano (todos os quadros, um passo ou quadros escolhidos).
Uso: /opt/bvenv/bin/python render.py --plano 3 [--res 1280 --spp 12] [--quadros 1,84,168 | --passo 4] [--saida DIR]
Quadros já existentes são pulados (dá para retomar ou dividir entre processos)."""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cena  # noqa: E402
import planos  # noqa: E402
import bpy  # noqa: E402
try:
    import planos_int  # noqa: E402,F401  (registra os planos internos 5 a 8)
except Exception as e:  # um erro nos planos internos não pode derrubar os externos
    print(f"[render] aviso: planos internos indisponíveis ({e!r})")
from base import PROJ  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--plano", type=int, required=True)
ap.add_argument("--res", type=int, default=1280)
ap.add_argument("--spp", type=int, default=12)
ap.add_argument("--quadros", default="")
ap.add_argument("--passo", type=int, default=1)
ap.add_argument("--inicio", type=int, default=0)
ap.add_argument("--fim", type=int, default=0)
ap.add_argument("--saida", default="")
ap.add_argument("--forcar", action="store_true")
ap.add_argument("--fastgi", type=int, default=-1, help="-1: padrão do plano; 0/1 força")
args = ap.parse_args()

t0 = time.time()
pl = planos.PLANOS[args.plano]
sc, ctx = cena.montar(pl["partes"])
if pl.get("prep"):
    pl["prep"](sc, ctx)
cam = planos.preparar(sc, args.plano)
cfg = dict(pl.get("render", {}))
if args.fastgi >= 0:
    cfg["fastgi"] = bool(args.fastgi)
cena.config_render(sc, res=args.res, spp=args.spp, **cfg)
saida = args.saida or os.path.join(PROJ, "build", "quadros", f"p{args.plano}")
os.makedirs(saida, exist_ok=True)
print(f"[render] plano {args.plano} ({pl['nome']}): cena em {time.time() - t0:.1f} s, {pl['dur']} quadros -> {saida}")

if args.quadros:
    lista = [int(q) for q in args.quadros.split(",")]
else:
    ini = args.inicio or 1
    fim = args.fim or pl["dur"]
    lista = list(range(ini, fim + 1, args.passo))
for f in lista:
    arq = os.path.join(saida, f"{f:04d}.png")
    if os.path.exists(arq) and not args.forcar:
        continue
    tq = time.time()
    sc.frame_set(f)
    sc.render.filepath = arq
    bpy.ops.render.render(write_still=True)
    print(f"[render] p{args.plano} quadro {f}/{pl['dur']} em {time.time() - tq:.1f} s", flush=True)
print(f"[render] plano {args.plano} concluído em {time.time() - t0:.1f} s")
