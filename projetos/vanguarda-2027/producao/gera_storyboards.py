#!/usr/bin/env python3
"""Monta as pranchas de storyboard (storyboards/NN_nome.jpg) a partir dos quadros já renderizados.

  python render.py --cena 05 --story --perfil quadro --saida ../build/storyboard/05_news
  python gera_storyboards.py --cena 05
  python gera_storyboards.py --colecao --pdf ../build/storyboards.pdf     quadro geral com as 20 e um PDF com tudo

Precisa de Pillow. O título, a frase da ideia e os tempos saem do próprio arquivo da cena.
"""
import argparse
import ast
import glob
import os

from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
FONTES = os.path.join(RAIZ, "material", "fontes")
LARG, COL, MARGEM, VAO = 1920, 3, 36, 12


def fonte(nome, tam):
    achadas = sorted(glob.glob(os.path.join(FONTES, f"*{nome}*.[to]tf")), key=len)
    return ImageFont.truetype(achadas[0], tam) if achadas else ImageFont.load_default(tam)


def prancha(cena, entrada, saida):
    with open(os.path.join(AQUI, "cenas", cena + ".py"), encoding="utf-8") as f:
        doc = ast.get_docstring(ast.parse(f.read()))
    titulo = doc.split("\n")[0]
    num, resto = titulo.split(" · ", 1)
    prog, ideia = (resto.split(" — ", 1) + [""])[:2]
    qs = sorted(glob.glob(os.path.join(entrada, "[0-9]*.png")))
    if not qs:
        return None
    w = (LARG - 2 * MARGEM - (COL - 1) * VAO) // COL
    h = w * 9 // 16
    topo, leg = 118, 30
    lin = -(-len(qs) // COL)
    im = Image.new("RGB", (LARG, topo + lin * (h + leg) + (lin - 1) * VAO + MARGEM), (0, 0, 0))
    d = ImageDraw.Draw(im)
    gr, pq, tp = fonte("Bold", 46), fonte("Demi", 30), fonte("Demi", 19)
    x = MARGEM
    d.text((x, 38), num, font=gr, fill=(120, 124, 132)); x += d.textlength(num, font=gr) + 22
    d.text((x, 38), prog, font=gr, fill=(238, 240, 244))
    ideia = ideia.strip("“”\"")
    d.text((LARG - MARGEM - d.textlength(ideia, font=pq), 52), ideia, font=pq, fill=(190, 194, 202))
    for i, q in enumerate(qs):
        r, c = divmod(i, COL)
        na = min(COL, len(qs) - r * COL)
        x0 = MARGEM + (COL - na) * (w + VAO) // 2 + c * (w + VAO)
        y0 = topo + r * (h + leg + VAO)
        im.paste(Image.open(q).convert("RGB").resize((w, h), Image.LANCZOS), (x0, y0))
        d.rectangle((x0 - 1, y0 - 1, x0 + w, y0 + h), outline=(44, 46, 52))      # fio: preto sobre preto esconderia o enquadramento
        t = (int(os.path.basename(q)[:4]) - 1) / 30
        d.text((x0 + 2, y0 + h + 6), f"{t:.1f} s".replace(".", ","), font=tp, fill=(120, 124, 132))
    os.makedirs(saida, exist_ok=True)
    arq = os.path.join(saida, cena[1:] + ".jpg")
    im.save(arq, quality=90, subsampling=0, optimize=True)
    return arq


def colecao(cenas, entrada, saida, col=4):
    """Quadro geral: a assinatura de cada vinheta (na Contagem, que não assina, o primeiro número)."""
    vao, leg, topo = 12, 34, 118
    w = (LARG - 2 * MARGEM - (col - 1) * vao) // col
    h = w * 9 // 16
    lin = -(-len(cenas) // col)
    im = Image.new("RGB", (LARG, topo + lin * (h + leg + vao) + MARGEM - vao), (0, 0, 0))
    d = ImageDraw.Draw(im)
    gr, pq, tp = fonte("Bold", 46), fonte("Demi", 30), fonte("Demi", 21)
    d.text((MARGEM, 38), "VANGUARDA 2027", font=gr, fill=(238, 240, 244))
    frase = "A luz que vai na frente"
    d.text((LARG - MARGEM - d.textlength(frase, font=pq), 52), frase, font=pq, fill=(190, 194, 202))
    for i, cena in enumerate(cenas):
        qs = sorted(glob.glob(os.path.join(entrada, cena[1:], "[0-9]*.png")))
        if not qs:
            continue
        with open(os.path.join(AQUI, "cenas", cena + ".py"), encoding="utf-8") as f:
            num, resto = ast.get_docstring(ast.parse(f.read())).split("\n")[0].split(" · ", 1)
        r, c = divmod(i, col)
        x0, y0 = MARGEM + c * (w + vao), topo + r * (h + leg + vao)
        im.paste(Image.open(qs[1] if num == "01" else qs[-1]).convert("RGB").resize((w, h), Image.LANCZOS), (x0, y0))
        d.rectangle((x0 - 1, y0 - 1, x0 + w, y0 + h), outline=(44, 46, 52))
        d.text((x0 + 2, y0 + h + 7), num, font=tp, fill=(120, 124, 132))
        d.text((x0 + 2 + d.textlength(num + "  ", font=tp), y0 + h + 7), resto.split(" — ")[0].title().replace("Tv", "TV"), font=tp, fill=(190, 194, 202))
    arq = os.path.join(saida, "00_colecao.jpg")
    im.save(arq, quality=92, subsampling=0, optimize=True)
    return arq


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--cena", default="todas")
    a.add_argument("--entrada", default=os.path.join(RAIZ, "build", "storyboard"))
    a.add_argument("--saida", default=os.path.join(RAIZ, "storyboards"))
    a.add_argument("--colecao", action="store_true", help="só o quadro geral com as 20 assinaturas")
    a.add_argument("--pdf", help="junta o quadro geral e as pranchas num PDF")
    g = a.parse_args()
    todas = [os.path.basename(f)[:-3] for f in sorted(glob.glob(os.path.join(AQUI, "cenas", "v*.py")))]
    if g.colecao:
        print(colecao(todas, g.entrada, g.saida))
    if g.pdf:
        im = [Image.open(f).convert("RGB") for f in sorted(glob.glob(os.path.join(g.saida, "[0-9]*.jpg")))]
        im[0].save(g.pdf, save_all=True, append_images=im[1:], quality=90, resolution=144, title="Vanguarda 2027 - storyboards")
        print(g.pdf)
    for nome in ([] if g.colecao or g.pdf else todas):
        if g.cena == "todas" or nome[1:].startswith(g.cena):
            p = prancha(nome, os.path.join(g.entrada, nome[1:]), g.saida)
            print(p or f"{nome}: sem quadros")
