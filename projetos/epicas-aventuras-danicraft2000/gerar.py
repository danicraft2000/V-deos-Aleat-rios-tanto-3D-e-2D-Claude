"""Gera todas as imagens da série na pasta imagens/.

    python3 gerar.py                    tudo, em Full HD
    python3 gerar.py --4k               tudo, em 4K
    python3 gerar.py samu_gamer cidade  só o que tiver esse nome
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from PIL import Image, ImageDraw, ImageFont

from estudio import fichas, modelos, plano
from estudio.elenco import ELENCO
from estudio.motor import RAIZ

IMAGENS = RAIZ / "imagens"
TAMANHOS = "tamanhos-do-elenco"


def personagem(nome, grande):
    """PNG com fundo transparente, pronto para usar no vídeo."""
    p = ELENCO[nome]
    alt = 3200 if grande else 1600
    margem = 6.0
    return p.folha(alt / (p.alt + 2 * margem) * 2, margem).imagem(2)


def antes_e_depois(nome):
    """O desenho original e o novo, lado a lado."""
    antes = Image.open(RAIZ / "referencias" / f"{nome}.jpg").convert("RGB")
    depois = Image.open(IMAGENS / "fichas" / f"{nome}.png").convert("RGB")
    larg, alt, vao, topo = 950, 534, 20, 58
    r = Image.new("RGB", (larg * 2 + vao, alt + topo), (34, 24, 56))
    fonte = ImageFont.truetype(str(RAIZ / "estudio" / "fontes" / "LilitaOne.woff2"), 36)
    d = ImageDraw.Draw(r)
    for i, (img, txt, c) in enumerate(((antes, "ANTES", (196, 190, 214)), (depois, "DEPOIS", (120, 240, 160)))):
        x = i * (larg + vao)
        r.paste(img.resize((larg, alt), Image.LANCZOS), (x, topo))
        d.text((x + larg // 2, topo // 2), txt, c, fonte, anchor="mm")
    return r


def fazer(tarefa):
    """Pinta e salva uma imagem. Cada tarefa é (pasta, nome, em 4K?)."""
    pasta, nome, grande = tarefa
    larg = 3840 if grande else 1920
    if pasta == "personagens":
        img = personagem(nome, grande)
    elif pasta == "fichas":
        img = fichas.ficha(nome, larg) if nome in fichas.FICHAS else fichas.cenario(nome, letreiro=True, largura=larg)
    elif pasta == "model-sheets":
        img = modelos.folha_tamanhos(3840 if grande else 2560) if nome == TAMANHOS else modelos.folha_modelo(nome, 3840 if grande else 2560)
    elif pasta == "plano-da-abertura":
        grande_ = 3840 if grande else 2560
        img = plano.folha_plano(nome, grande_) if nome in plano.PAGINAS else {"desenhos-novos": plano.folha_novidades, "relogio-de-poder": plano.folha_relogio}[nome](grande_)
    elif pasta == "logo":
        img = plano.logo_solto(3840 if grande else 2560)
    elif pasta == "cenarios":
        img = fichas.cenario(nome, largura=larg)
    elif pasta == "cenas-de-teste":
        img = fichas.cena(nome, larg)
    else:
        img = antes_e_depois(nome)
    jpg = pasta == "antes-e-depois"
    destino = IMAGENS / pasta / f"{nome}.{'jpg' if jpg else 'png'}"
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, **({"quality": 90} if jpg else {"optimize": True}))
    return f"{pasta}/{destino.name}"


def main():
    pedidos = [a for a in sys.argv[1:] if not a.startswith("--")]
    grande = "--4k" in sys.argv
    lista = [("personagens", n) for n in ELENCO]
    lista += [("model-sheets", n) for n in (*modelos.MODELOS, TAMANHOS)]
    lista += [("plano-da-abertura", n) for n in ("relogio-de-poder", *plano.PAGINAS, "desenhos-novos")] + [("logo", "logo-epicas-aventuras")]
    lista += [("fichas", n) for n in (*fichas.FICHAS, *fichas.LETREIROS)]
    lista += [("cenarios", n) for n in fichas.LETREIROS]
    lista += [("cenas-de-teste", n) for n in fichas.CENAS]
    pares = [("antes-e-depois", f.stem) for f in sorted((RAIZ / "referencias").glob("*.jpg"))]
    if pedidos:
        lista, pares = ([x for x in l if any(p in "/".join(x) for p in pedidos)] for l in (lista, pares))
        if not lista + pares:
            sys.exit("Não achei nada com esse nome. Os personagens são: " + ", ".join(ELENCO))
    t0, feitas, total = time.time(), 0, len(lista) + len(pares)
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as equipe:
        for etapa in (lista, pares):  # o antes e depois usa as fichas, então vem no fim
            for f in as_completed([equipe.submit(fazer, (*x, grande)) for x in etapa]):
                feitas += 1
                print(f"[{100 * feitas // total:3d}% pronto] {f.result()}", flush=True)
    print(f"Pronto! {total} imagens em {time.time() - t0:.0f} s, na pasta {IMAGENS}")


if __name__ == "__main__":
    main()
