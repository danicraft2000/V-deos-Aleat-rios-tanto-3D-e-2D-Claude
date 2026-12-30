"""Mede os desenhos originais (pasta referencias/) e mostra uma tabela.

    python3 analisar.py

O que ele mede em cada personagem:
  furinhos   risquinhos claros que sobraram entre a linha preta e a tinta
             (o programa também erra um pouco: marca umas quinas que estão certas)
  linha      grossura média do contorno, em pixels, com a folha em 1280 x 720
  neon       quanto da área colorida está com a cor "no talo" (saturação máxima)

Também salva imagens/analise/furinhos.jpg: as duas folhas com mais furinhos, com eles
pintados de vermelho.
"""
import numpy as np
from PIL import Image, ImageFilter

from estudio.elenco import ELENCO
from estudio.motor import RAIZ, ilhas

REF = RAIZ / "referencias"
MEIA = 2 * 1280 / 2211  # as folhas de 2211 px foram redesenhadas usando metade do tamanho

# folha: (quanto multiplicar as caixas, quem aparece, letreiros para ignorar)
# A caixa de cada um vem do elenco, a não ser que esteja escrita aqui.
FOLHAS = {
    "herois-normais": (1, ["samu_gamer", "danicraft2000", "rafa_pro_rei", "lcjunior2", "leo"],
                       [(0, 0, 1280, 160), (55, 236, 250, 270), (255, 160, 446, 190), (460, 166, 650, 197), (712, 220, 868, 250), (1058, 250, 1146, 290)]),
    "pais-de-danicraft2000": (1, ["pai_de_danicraft2000", "mae_de_danicraft2000"], [(436, 590, 882, 645)]),
    "prefeito-fake-e-xerife-mal": (1, ["prefeito_fake", "xerife_mal"], [(0, 95, 222, 142), (738, 55, 1000, 108)]),
    "saulo-e-saule": (MEIA, ["saulo", ("saule", (548, 8, 820, 608))], []),  # no desenho novo, Saule usa outras coordenadas
    "amongo-e-dona-iguilda": (MEIA, ["amongo", "dona_iguilda"], [(300, 230, 600, 300)]),
}


def achar_furinhos(img):
    """Risquinho fino (até 4 px) e bem mais claro do que a tinta em volta dele."""
    a = np.asarray(img).astype(np.int32)
    luz = img.convert("L")
    v = np.asarray(luz).astype(np.int32)
    tinta = np.asarray(luz.filter(ImageFilter.MedianFilter(9))).astype(np.int32)
    sem_fino = np.asarray(luz.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))).astype(np.int32)
    # olho, camisa e papel são brancos de propósito
    branco = (a.min(2) > 175) & (np.ptp(a, axis=2) < 46)
    rot, _ = ilhas(branco)
    grande = branco & (np.bincount(rot.ravel())[rot] > 90)
    perto = np.asarray(Image.fromarray(grande).convert("L").filter(ImageFilter.MaxFilter(5))) > 0
    furo = (v - tinta > 24) & (v - sem_fino > 24) & (tinta < 215) & ~perto
    rot, _ = ilhas(furo)
    return furo & (np.bincount(rot.ravel())[rot] >= 3)


def grossura(escuro):
    """Grossura típica do traço: em cada pixel escuro, o menor tamanho entre a corrida
    horizontal e a vertical. Áreas pretas grandes (cabelo, terno) ficam de fora."""
    def corridas(m):
        r = np.zeros(m.shape, np.int32)
        for y, linha in enumerate(m):
            d = np.flatnonzero(np.diff(np.concatenate([[0], linha.astype(np.int8), [0]])))
            for a, b in zip(d[::2], d[1::2]):
                r[y, a:b] = b - a
        return r
    menor = np.minimum(corridas(escuro), corridas(escuro.T).T)
    v = menor[(menor > 0) & (menor <= 9)]
    return float(v.mean()) if len(v) else 0.0


def main():
    print(f"{'personagem':26}{'furinhos':>9}{'linha':>9}{'neon':>8}")
    paineis = []
    for folha, (fator, gente, letreiros) in FOLHAS.items():
        img = Image.open(REF / f"{folha}.jpg").convert("RGB")
        a = np.asarray(img).astype(np.int32)
        mx, mn = a.max(2), a.min(2)
        furo = achar_furinhos(img)
        livre = np.ones(mx.shape, bool)
        for x0, y0, x1, y1 in letreiros:
            livre[y0:y1, x0:x1] = False
        todos = np.zeros(mx.shape, bool)
        for quem in gente:
            quem, caixa = quem if isinstance(quem, tuple) else (quem, ELENCO[quem].caixa)
            x0, y0, x1, y1 = (max(0, round(v * fator)) for v in caixa)
            area = np.zeros(mx.shape, bool)
            area[y0:y1, x0:x1] = livre[y0:y1, x0:x1]
            todos |= area
            rot, n = ilhas(furo & area)
            cor = area & (mx - mn > 40) & (mx > 60)
            neon = cor & (mn < 14) & (mx > 215)
            print(f"{quem:26}{n:9d}{grossura(area & (mx < 95)):7.1f}px{100 * neon.sum() / max(1, cor.sum()):7.0f}%")
        paineis.append(((furo & todos).sum(), pintar_furinhos(img, furo & todos)))
    destino = RAIZ / "imagens" / "analise"
    destino.mkdir(parents=True, exist_ok=True)
    junto = Image.new("RGB", (1920, 540), "white")
    for i, (_, p) in enumerate(sorted(paineis, key=lambda v: -v[0])[:2]):
        junto.paste(p.resize((960, 540), Image.LANCZOS), (960 * i, 0))
    junto.save(destino / "furinhos.jpg", quality=90)


def pintar_furinhos(img, furo):
    a = np.asarray(img).astype(float) * 0.35 + 255 * 0.65
    a[np.asarray(Image.fromarray(furo).convert("L").filter(ImageFilter.MaxFilter(3))) > 0] = (230, 0, 30)
    return Image.fromarray(a.astype(np.uint8))


if __name__ == "__main__":
    main()
