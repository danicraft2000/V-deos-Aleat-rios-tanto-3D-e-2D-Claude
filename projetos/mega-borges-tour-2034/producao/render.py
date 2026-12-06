"""Renderiza uma tomada (ou quadros soltos) com o Blender em modo módulo (bpy).

Uso:
  python render.py --tomada 06_explosao                 # todos os quadros da tomada
  python render.py --tomada 06_explosao --quadros 980-1000
  python render.py --tomada 06_explosao --still 1010 --saida build/stills/trem.png
Opções: --res 1280x720  --amostras 16
Os quadros vão para build/quadros/NNNN.png (numeração global, 1 a 2160). Quadros que já existem são pulados,
então dá para parar e continuar depois. O andamento fica em build/progresso.log.
"""
import argparse, json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

ap = argparse.ArgumentParser()
ap.add_argument("--tomada", required=True)
ap.add_argument("--quadros")
ap.add_argument("--still", type=int)
ap.add_argument("--saida")
ap.add_argument("--res", default="1280x720")
ap.add_argument("--amostras", type=int, default=16)
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

import bpy
from cena import tomadas, ambiente

W, H = map(int, args.res.split("x"))
t_ini = time.time()
f0, f1 = tomadas.preparar(args.tomada)
borrao = bpy.context.scene.render.use_motion_blur
ambiente.configurar_render(W, H, args.amostras, borrao=borrao)
sc = bpy.context.scene
print(f"[render] tomada {args.tomada} quadros {f0}-{f1} montada em {time.time() - t_ini:.1f}s", flush=True)

if args.still:
    saida = args.saida or os.path.join(AQUI, "build", "stills", f"{args.tomada}_{args.still:04d}.png")
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    sc.frame_set(args.still)
    sc.render.filepath = saida
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[render] still {args.still} -> {saida} em {time.time() - t:.1f}s", flush=True)
    sys.exit(0)

if args.quadros:
    a, b = map(int, args.quadros.split("-"))
    f0, f1 = max(f0, a), min(f1, b)
pasta = args.saida or os.path.join(AQUI, "build", "quadros")
os.makedirs(pasta, exist_ok=True)
log = os.path.join(AQUI, "build", "progresso.log")
pendentes = [f for f in range(f0, f1 + 1) if not os.path.exists(os.path.join(pasta, f"{f:04d}.png"))]
print(f"[render] {len(pendentes)} quadros pendentes", flush=True)
for f in pendentes:
    t = time.time()
    sc.frame_set(f)
    destino = os.path.join(pasta, f"{f:04d}.png")
    sc.render.filepath = destino + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    os.replace(destino + ".tmp.png", destino)
    dt = time.time() - t
    with open(log, "a") as fh:
        fh.write(json.dumps({"quadro": f, "tomada": args.tomada, "seg": round(dt, 2), "hora": time.strftime("%H:%M:%S")}) + "\n")
    print(f"[render] quadro {f} ({args.tomada}) {dt:.1f}s", flush=True)
