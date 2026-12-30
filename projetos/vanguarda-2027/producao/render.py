#!/usr/bin/env python3
"""Renderiza qualquer vinheta da coleção.

Com o módulo bpy (pip):   python render.py --cena 05_news --perfil previa
Com o Blender instalado:  blender -b -P render.py -- --cena 05_news --perfil final --disp OPTIX

Opções principais
  --cena    número (05), começo do nome do arquivo em cenas/, vários (05 06) ou "todas"
  --perfil  rascunho | quadro | previa | previa_hd | final | final4k
  --disp    CPU | OPTIX | CUDA | HIP | METAL | AUTO
  --quadros 1-150     trecho, ou vários juntos: 5,9,20-30 (com --refaz, renderiza de novo por cima)
  --passo   2         pula quadros
  --tempos  0.5,1.2   quadros soltos (storyboard), em segundos
  --blend   arquivo   grava o .blend editável (com --so-blend não renderiza)
Quadros já existentes são pulados: se a energia cair, é só rodar de novo.
"""
import argparse
import ast
import importlib
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
RAIZ = os.path.dirname(AQUI)


for _s in (sys.stdout, sys.stderr):          # console do Windows sem UTF-8: troca o acento em vez de parar o render
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")


def lista_cenas():
    return sorted(f[:-3] for f in os.listdir(os.path.join(AQUI, "cenas")) if f[0] == "v" and f.endswith(".py"))


def acha(nomes):
    """Aceita "todas", número (5 ou 05), começo do nome (05_ne) ou vários de uma vez."""
    r = []
    for n in ([nomes] if isinstance(nomes, str) else nomes):
        n = n.strip(",").lstrip("v")
        n = n.zfill(2) if n.isdigit() else n
        q = [c for c in lista_cenas() if n == "todas" or c[1:].startswith(n)]
        if not q:
            raise SystemExit(f"Vinheta não encontrada: {n}. Use de 01 a 20 ou todas.")
        r += [c for c in q if c not in r]
    return r


def total_quadros(nome, fps=30):
    """Duração da vinheta lida do arquivo, sem montar a cena."""
    with open(os.path.join(AQUI, "cenas", nome + ".py"), encoding="utf-8") as f:
        for n in ast.parse(f.read()).body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "DUR":
                return int(round(ast.literal_eval(n.value) * fps))
    return 0


def conta_colecao(raiz, ext):
    """(prontos, total) somando as vinte vinhetas."""
    pr = tot = 0
    for nome in lista_cenas():
        tot += total_quadros(nome)
        d = os.path.join(raiz, nome[1:])
        if os.path.isdir(d):
            pr += sum(1 for f in os.listdir(d) if f.endswith(ext) and f[:4].isdigit() and len(f) == 4 + len(ext))
    return pr, tot


def lista_quadros(txt, fim, passo=1):
    """Trecho ("1-150"), quadro solto ("7") ou vários juntos ("5,9,20-30")."""
    r = set()
    for p in txt.split(","):
        i, f = (p.split("-") + [p])[:2]
        r.update(range(int(i), min(int(f), fim) + 1, passo))
    return sorted(r)


def acordado():
    """Windows: não deixa o computador dormir enquanto este processo estiver renderizando (nada muda nas opções de energia)."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)


def titulo_janela(txt):
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetConsoleTitleW(txt)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--cena", required=True, nargs="+")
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
    if bpy.app.version < (5, 3, 0):
        raise SystemExit(f"Este projeto precisa do Blender 5.3 ou mais novo; o que abriu é o {bpy.app.version_string}. https://www.blender.org/download/")
    acordado()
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
            c.salva(os.path.abspath(p), f"{c.titulo}\n\n{(mod.__doc__ or '').strip()}\n\nRenderizar: F12 (quadro) ou Ctrl+F12 (animação). Em Editar > Preferências > Sistema, ligue OptiX.\n"
                    f"Gerado por producao/cenas/{nome}.py; quem quiser mudar o movimento pela raiz mexe lá e gera de novo.\n")
            print(f"[{nome}] blend -> {p}", flush=True)
        if g.so_blend:
            continue
        fps = c.fps
        if g.story or g.tempos:
            ts = mod.STORY if g.story else [float(x) for x in g.tempos.split(",")]
            fr = [max(1, min(s.frame_end, int(round(1 + t * fps)))) for t in ts]
        elif g.quadros:
            fr = lista_quadros(g.quadros, s.frame_end, g.passo)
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
        geral = conta_colecao(os.path.join(RAIZ, "build", g.perfil), ext) if not g.saida and g.passo == 1 else None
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
                  f"{m * (len(fr) - i - 1) / 60:.1f} min" + (f" · COLEÇÃO {100 * (geral[0] + feitos) / geral[1]:.1f}% pronta "
                  f"({geral[0] + feitos} de {geral[1]} quadros)" if geral else ""), flush=True)
            titulo_janela(f"{100 * (i + 1) / len(fr):.0f}% pronto - {nome[1:]}" + (f" - coleção {100 * (geral[0] + feitos) / geral[1]:.0f}%" if geral else ""))


if __name__ == "__main__":
    main()
