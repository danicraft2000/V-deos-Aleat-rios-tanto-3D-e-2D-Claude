#!/usr/bin/env python3
"""Renderiza qualquer vinheta da coleção.

Com o módulo bpy (pip):   python render.py --cena 05_news --perfil previa
Com o Blender instalado:  blender -b -P render.py -- --cena 05_news --perfil final --disp OPTIX

Opções principais
  --cena    nome (ou começo do nome) do arquivo em cenas/, ou "todas"
  --perfil  rascunho | quadro | previa | final | final4k
  --disp    CPU | OPTIX | CUDA | HIP | METAL | AUTO
  --quadros 1-150     intervalo            --passo 2   pula quadros
  --tempos  0.5,1.2   quadros soltos (storyboard), em segundos
  --blend   arquivo   grava o .blend editável (com --so-blend não renderiza)
Quadros já existentes são pulados: se a energia cair, é só rodar de novo.
"""
import argparse
import importlib
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
RAIZ = os.path.dirname(AQUI)


def lista_cenas():
    return sorted(f[:-3] for f in os.listdir(os.path.join(AQUI, "cenas")) if f[0] == "v" and f.endswith(".py"))


def acha(nome):
    nome = nome.lstrip("v")
    return [c for c in lista_cenas() if nome == "todas" or c[1:].startswith(nome)]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--cena", required=True)
    a.add_argument("--perfil", default="previa")
    a.add_argument("--disp", default="CPU")
    a.add_argument("--quadros")
    a.add_argument("--passo", type=int, default=1)
    a.add_argument("--tempos")
    a.add_argument("--story", action="store_true", help="usa a lista STORY da cena")
    a.add_argument("--saida")
    a.add_argument("--blend")
    a.add_argument("--so-blend", action="store_true")
    a.add_argument("--largura", type=int)
    a.add_argument("--spp", type=int)
    a.add_argument("--refaz", action="store_true")
    a.add_argument("--sem-mb", action="store_true")
    a.add_argument("--exr", action="store_true", help="OpenEXR 16 bits (para gradar depois)")
    a.add_argument("--threads", type=int, default=0)
    g = a.parse_args(argv)
    import bpy
    for nome in acha(g.cena):
        t0 = time.time()
        mod = importlib.import_module("cenas." + nome)
        c = mod.monta()
        c.render_config(g.perfil, g.disp, mb=not g.sem_mb, obt=getattr(mod, "OBTURADOR", .5))
        s = c.sc
        if g.largura:
            s.render.resolution_x, s.render.resolution_y = g.largura, int(round(g.largura * 9 / 16 / 2) * 2)
            c.ajusta_pos()
        if g.spp:
            s.cycles.samples = g.spp
        if g.threads:
            s.render.threads_mode, s.render.threads = "FIXED", g.threads
        print(f"[{nome}] montada em {time.time() - t0:.1f}s · {s.frame_end} quadros · {s.render.resolution_x}x"
              f"{s.render.resolution_y} · {s.cycles.samples} amostras · {s.cycles.device}", flush=True)
        if g.blend:
            p = g.blend if g.blend.endswith(".blend") else os.path.join(g.blend, nome[1:] + ".blend")
            os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
            c.salva(os.path.abspath(p))
            print(f"[{nome}] blend -> {p}", flush=True)
        if g.so_blend:
            continue
        fps = c.fps
        if g.story or g.tempos:
            ts = mod.STORY if g.story else [float(x) for x in g.tempos.split(",")]
            fr = [max(1, min(s.frame_end, int(round(1 + t * fps)))) for t in ts]
        elif g.quadros:
            i, f = (g.quadros.split("-") + [g.quadros])[:2]
            fr = list(range(int(i), min(int(f), s.frame_end) + 1, g.passo))
        else:
            fr = list(range(1, s.frame_end + 1, g.passo))
        base = g.saida or os.path.join(RAIZ, "build", g.perfil, nome[1:])
        os.makedirs(base, exist_ok=True)
        im = s.render.image_settings
        ext = ".exr" if g.exr else ".png"
        im.file_format = "OPEN_EXR" if g.exr else "PNG"
        im.color_mode = "RGB"
        im.color_depth = "16"
        if not g.exr:
            im.color_depth = "8"
            im.compression = 30
        feitos, ini = 0, time.time()
        for i, f in enumerate(fr):
            arq = os.path.join(base, f"{f:04d}{ext}")
            if os.path.exists(arq) and os.path.getsize(arq) > 0 and not g.refaz:
                continue
            s.frame_set(f)
            if hasattr(mod, "antes"):
                mod.antes(c, f, (f - 1) / fps)
            s.render.filepath = arq + ".tmp" + ext
            bpy.ops.render.render(write_still=True)
            os.replace(arq + ".tmp" + ext, arq)
            feitos += 1
            m = (time.time() - ini) / feitos
            print(f"[{nome}] {100 * (i + 1) / len(fr):5.1f}% quadro {f} ({i + 1}/{len(fr)}) · {m:.1f}s/quadro · faltam "
                  f"{m * (len(fr) - i - 1) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
