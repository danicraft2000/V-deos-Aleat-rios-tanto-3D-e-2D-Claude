"""Model sheets: cada personagem de frente, de lado e de costas, com as expressões e as cores.

Tudo em 1280 x 720, como as outras fichas. As três vistas ficam no mesmo tamanho e com os pés no
mesmo chão; as linhas pontilhadas mostram que o queixo, a cintura e o resto batem de uma para outra.
"""
from dataclasses import dataclass
from typing import Callable

import numpy as np

from . import adultos, herois, mutantes, viloes
from .caras import ADULTO, CARAS, HEROI, VILAO
from .cenarios import titulo
from .comum import *  # noqa: F401,F403
from .elenco import ELENCO
from .fichas import ESCURO, largura_texto, por
from .motor import Tela

PAPEL_FOLHA, GUIA, CINZA_TXT = (252, 251, 247), (150, 196, 236), (104, 96, 128)
TOPO, CHAO, FIM = 84, 598, 706  # de onde até onde os personagens podem ir
ESQ, DIR = (22, 716), (734, 1260)  # onde ficam as vistas e as expressões
VISTAS = {"frente": "FRENTE", "lado": "DE LADO", "costas": "DE COSTAS"}


@dataclass(frozen=True)
class Modelo:
    desenho: Callable  # desenho(t, vista)
    cabeca: Callable  # cabeca(t, cara)
    caixa_cabeca: tuple  # onde a cabeça cabe, já com os símbolos em volta
    linhas: tuple  # ((nome, altura), ...): a última é o chão
    cores: tuple  # ((nome, cor), ...)
    papel: str
    caras: tuple = HEROI
    folga: tuple = (0.5, 0.12)  # espaço a mais em volta da caixa, para as outras vistas


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in c[:3])


def _pes(folha, ox, esc):
    """De onde até onde vão os pés: é lá que fica a sombra no chão."""
    a = np.asarray(folha.imagem(1))[:, :, 3] > 60
    linhas = np.nonzero(a.any(1))[0]
    xs = np.nonzero(a[linhas[0] + int((linhas[-1] - linhas[0]) * 0.86):].any(0))[0]
    return ox + xs[0] / esc, ox + xs[-1] / esc


def _vista(p, m, vista, esc):
    """Pinta uma vista numa folha só dela. Devolve a folha, onde ela começa e a caixa do desenho."""
    x0, y0, x1, y1 = p.caixa
    fx, fy = (x1 - x0) * m.folga[0], (y1 - y0) * m.folga[1]
    ox, oy = x0 - fx, y0 - fy
    t = Tela(ox, oy, x1 + fx, y1 + fy, escala=esc)
    m.desenho(t, vista)
    t.contorno_geral(p.contorno)
    a, b, w, h = t.silhueta().info
    return t, (ox, oy), (ox + a / esc, oy + b / esc, ox + (a + w) / esc, oy + (b + h) / esc)


def _texto(t, txt, x, y, tam, c, ancora="mm", espaco=0.0, opac=1.0):
    t.pintar(t.m_texto(txt, x, y, tam, ancora=ancora, espaco=espaco), c, opac)


def _cabecalho(t, nome, papel, c, tipo="MODEL SHEET"):
    t.mancha("-5,-5* 1285,-5* 1285,58* -5,66*", escurecer(c, 0.35))
    t.mancha("-5,-5* 1285,-5* 1285,52* -5,60*", c, grad=("reto", 0, 0, 1280, 0, [(0, clarear(c, 0.10)), (1, escurecer(c, 0.10))]))
    with t.recorte("-5,-5* 1285,-5* 1285,52* -5,60*"):
        for j in range(5):
            for i in range(16):
                r = 5.6 - i * 0.32 - j * 0.35
                if r > 0.6:
                    t.mancha(elipse(1276 - i * 17 - (j % 2) * 8.5, 6 + j * 14, r), (255, 255, 255), 0.20)
    titulo(t, nome, 24, 29, 40, ancora="lm")
    x = 24 + largura_texto(nome, 40) + 20
    w = largura_texto(papel, 15) + 22
    t.mancha(ret(x, 16, x + w, 42, 13), ESCURO, 0.85)
    _texto(t, papel, x + w / 2, 29.4, 15, (255, 255, 255))
    _texto(t, tipo, 1258, 21, 21, (255, 255, 255), "rm", 1.0)
    _texto(t, "ÉPICAS AVENTURAS DE DANICRAFT2000", 1258, 41, 10.5, (255, 255, 255), "rm", 0.5, 0.92)


def _plaquinha(t, txt, cx, cy, c, tam=13):
    w, h = largura_texto(txt, tam) / 2 + tam * 0.75, tam * 0.82
    t.mancha(ret(cx - w, cy - h, cx + w, cy + h, h), c)
    _texto(t, txt, cx, cy + tam * 0.02, tam, (255, 255, 255))


def _fila(t, p, m, medidas, x0, x1, solo, f):
    """Uma fileira de vistas, com as linhas de altura atrás delas."""
    chao = m.linhas[-1][1]
    larg = [(b[2] - b[0]) * f for _, b, _ in medidas]
    vao = 0 if len(larg) < 2 else min((x1 - x0 - sum(larg)) / (len(larg) - 1), 58)
    x = x0 + (x1 - x0 - sum(larg) - vao * (len(larg) - 1)) / 2
    for nome, y in m.linhas:
        yy = solo - (chao - y) * f
        if nome != "CHÃO":
            a = x0 - 2
            while a < x1:
                t.traco(f"{a},{yy} {min(a + 9, x1)},{yy}", 1.3, GUIA, afina=(1, 1), opac=0.9)
                a += 15
        _texto(t, nome, x0 - 6, yy, 9.5, CINZA_TXT, "rm")
    t.traco(f"{x0 - 2},{solo} {x1},{solo}", 2.4, CINZA_TXT, afina=(1, 1), opac=0.55)
    for (v, b, (p0, p1)), w in zip(medidas, larg):
        folha, (ox, oy), _ = _vista(p, m, v, t.esc * f)
        sx, sw = x + ((p0 + p1) / 2 - b[0]) * f, (p1 - p0) / 2 * f + 9
        for k, o in ((1.0, 0.16), (0.86, 0.22)):
            t.mancha(elipse(sx, solo, sw * k, 8.5 * k), (40, 30, 80), o, macio=1.6)
        t.carimbar(folha, *t._pt(x - (b[0] - ox) * f, solo - (chao - oy) * f))
        _plaquinha(t, VISTAS[v], x + w / 2, solo + 22, escurecer(p.cor, 0.12))
        x += w + vao


def _vistas(t, p, m):
    # primeiro num tamanho pequeno, só para medir
    medidas = []
    for v in VISTAS:
        folha, onde, caixa = _vista(p, m, v, 1.0)
        medidas.append((v, caixa, _pes(folha, onde[0], 1.0)))
    alt = m.linhas[-1][1] - min(b[1] for _, b, _ in medidas)
    frente, lado, costas = larg = [b[2] - b[0] for _, b, _ in medidas]
    x0, x1 = ESQ[0] + 52, ESQ[1]
    f = min((x1 - x0 - 32) / sum(larg), (CHAO - TOPO) / alt)
    f2 = min((x1 - x0 - 14) / (frente + costas), (FIM - TOPO - 64) / 2 / alt)
    if f2 > f * 1.2:  # muito largo: frente e costas em cima; de lado e as cores embaixo
        solo = TOPO + (FIM - TOPO) / 2 - 32
        _fila(t, p, m, [medidas[0], medidas[2]], x0, x1, solo, f2)
        solo += (FIM - TOPO) / 2
        x = x0 + lado * f2 + 24
        _fila(t, p, m, [medidas[1]], x0, x, solo, f2)
        _cores(t, m, x + 30, x1, solo - alt * f2 * 0.80, solo - alt * f2 * 0.05, 2)
        return
    solo = CHAO - (CHAO - TOPO - alt * f) * 0.58  # quem é largo fica mais no meio da folha
    _fila(t, p, m, medidas, x0, x1, solo, f)
    _cores(t, m, *ESQ, solo + 40, 708)


def _cores(t, m, x0, x1, y0, y1, filas=1):
    """As cores do personagem. Quando sobra espaço, as bolinhas ficam maiores."""
    n = -(-len(m.cores) // filas)
    e = max(1.0, min(1.75, (y1 - y0) / 52 / filas, (x1 - x0) / n / 92))
    passo = min(98 * e, (x1 - x0) / n)
    esq = (x0 + x1 - passo * n) / 2 + 4
    for i, (nome, c) in enumerate(m.cores):
        x, y = esq + passo * (i % n), y0 + (y1 - y0) * (i // n + 0.5) / filas
        t.forma(elipse(x + 15 * e, y, 14.5 * e), c, linha=2.4, sombra=5 * e, vivo=0)
        tam = min(10.5 * e, (passo - 41 * e) / largura_texto(nome, 1))
        _texto(t, nome, x + 34 * e, y - 6 * e, tam, ESCURO, "lm")
        _texto(t, hexa(c), x + 34 * e, y + 7 * e, 9 * e, CINZA_TXT, "lm")


def _expressoes(t, p, m):
    x0, x1 = DIR
    col, vao = 3, 10
    lin = -(-len(m.caras) // col)
    topo, fim = 76, 704
    w, h = (x1 - x0 - vao * (col - 1)) / col, (fim - topo - vao * (lin - 1)) / lin
    a0, b0, a1, b1 = m.caixa_cabeca
    faixa = 25  # tarja com o nome da expressão
    f = min((w - 8) / (a1 - a0), (h - faixa - 8) / (b1 - b0))
    for i, nome in enumerate(m.caras):
        x, y = x0 + (i % col) * (w + vao), topo + (i // col) * (h + vao)
        cela = ret(x, y, x + w, y + h, 12)
        t.mancha(cela, clarear(p.cor, 0.84), grad=("reto", x, y, x, y + h, [(0, clarear(p.cor, 0.93)), (1, clarear(p.cor, 0.76))]))
        # a folha da cabeça é do tamanho da cela: o que passar da beirada (cabelo, faixa voando) sai cortado nela
        lx, ly = w / f, (h - faixa) / f
        ox, oy = (a0 + a1 - lx) / 2, (b0 + b1 - ly) / 2
        folha = Tela(ox, oy, ox + lx, oy + ly, escala=t.esc * f)
        m.cabeca(folha, nome)
        folha.contorno_geral(p.contorno)
        with t.recorte(cela):
            t.carimbar(folha, *t._pt(x, y))
            t.mancha(ret(x - 2, y + h - faixa, x + w + 2, y + h + 2), p.cor)
        t.traco(cela, 2.0, escurecer(p.cor, 0.15), afina=None, fechado=True)
        txt = CARAS[nome].nome
        _texto(t, txt, x + w / 2, y + h - 12.4, min(14, (w - 16) / largura_texto(txt, 1)), (255, 255, 255))


def folha_modelo(chave, largura=2560, reforco=2):
    p, m = ELENCO[chave], MODELOS[chave]
    t = Tela(0, 0, 1280, 720, escala=largura / 1280 * reforco)
    t.mancha("-5,-5* 1285,-5* 1285,725* -5,725*", PAPEL_FOLHA)
    _cabecalho(t, p.nome, m.papel, p.cor)
    _vistas(t, p, m)
    _expressoes(t, p, m)
    return t.imagem(reforco).convert("RGB")


# quem aparece em cada fileira da folha de tamanhos
FILEIRAS = (("pai_de_danicraft2000", "mae_de_danicraft2000", "chalao", "samu_gamer", "danicraft2000", "rafa_pro_rei", "lcjunior2", "leo",
             "danicraft2000_mutante", "samu_gamer_mutante", "rafa_pro_rei_mutante", "lcjunior2_mutante", "leo_mutante"),
            ("prefeito_fake", "xerife_mal", "saulo", "saule", "amongo", "dona_iguilda", "dona_iguilda_robo"))
# quase todo mundo fica do tamanho que tem nos desenhos originais; estes vieram de imagens com outra escala
AUMENTO = {"chalao": 1.30, **{k: 1.15 for k in FILEIRAS[0] if k.endswith("_mutante")}}


def altura(chave):
    """Altura de verdade da pessoa, com chapéu e tudo, na escala da série."""
    return ELENCO[chave].alt * AUMENTO.get(chave, 1.0)


def folha_tamanhos(largura=2560, reforco=2):
    """O elenco inteiro junto, na mesma escala. O DANICRAFT2000 vale 100%."""
    t = Tela(0, 0, 1280, 720, escala=largura / 1280 * reforco)
    t.mancha("-5,-5* 1285,-5* 1285,725* -5,725*", PAPEL_FOLHA)
    _cabecalho(t, "TAMANHOS", "O ELENCO INTEIRO NA MESMA ESCALA", (70, 60, 190))
    dani = altura("danicraft2000")
    larg = [[ELENCO[k].larg * AUMENTO.get(k, 1.0) for k in fila] for fila in FILEIRAS]
    x0, x1 = 58, 1262
    f = min((x1 - x0 - 6 * (len(q) - 1)) / sum(q) for q in larg)
    for fila, q, solo in zip(FILEIRAS, larg, (346, 660)):
        for pct in (0, 50, 100, 150):
            y = solo - dani * f * pct / 100
            t.traco(f"{x0 - 8},{y} {x1},{y}", 1.4 if pct else 2.4, GUIA if pct else CINZA_TXT, afina=(1, 1), opac=0.9 if pct else 0.55)
            _texto(t, f"{pct}%" if pct else "CHÃO", x0 - 13, y, 9.5, CINZA_TXT, "rm")
        vao = min(44, (x1 - x0 - sum(q) * f) / (len(q) - 1))
        x = (x0 + x1 - sum(q) * f - vao * (len(q) - 1)) / 2
        for k, w in zip(fila, q):
            p = ELENCO[k]
            meio = por(t, p, x + w * f / 2, solo, f * AUMENTO.get(k, 1.0))
            _plaquinha(t, p.nome, meio, solo + 15, escurecer(p.cor, 0.12), 8.2)
            _texto(t, f"{100 * altura(k) / dani:.0f}%", meio, solo + 32, 11, CINZA_TXT)
            x += w * f + vao
    return t.imagem(reforco).convert("RGB")


# --------------------------------------------------------------------- elenco
def _mutante(b, desenho, bicho, cores, esq=2):
    return Modelo(desenho, lambda t, cara: mutantes.cabeca(t, b, cara), (esq, -14, 244, 194),
                  (("TOPO", 31), ("OLHOS", 100), ("QUEIXO", 187), ("CINTURA", 268), ("CHÃO", 377)), cores, f"HERÓI MUTANTE: {bicho}")


PRETO, BRANCO = ("NARIZ", (18, 14, 20)), ("OLHOS", (255, 255, 255))
MODELOS = {
    "samu_gamer": Modelo(
        herois.samu, herois.samu_cabeca, (70, 292, 290, 462), (("TOPO", 310), ("OLHOS", 380), ("QUEIXO", 449), ("CINTURA", 583), ("CHÃO", 705)),
        (("PELE", PELE), ("OLHOS", herois.VERMELHO_OLHO), ("PANO NINJA", herois.PANO), ("BLUSA", herois.BR), ("FAIXAS", herois.VERM)), "HERÓI"),
    "danicraft2000": Modelo(
        herois.danicraft, herois.dani_cabeca, (244, 188, 506, 428), (("TOPO", 256), ("OLHOS", 342), ("QUEIXO", 418), ("CINTURA", 571), ("CHÃO", 705)),
        (("PELE", PELE), ("CABELO", CABELO_CASTANHO), ("OLHOS", herois.AZUL_DANI), ("CHAPÉU", herois.CHAPEU), ("BLUSA", herois.ROXO), ("CALÇA", herois.JEANS)), "HERÓI"),
    "rafa_pro_rei": Modelo(
        herois.rafa, herois.rafa_cabeca, (470, 184, 706, 414), (("TOPO", 246), ("OLHOS", 328), ("QUEIXO", 405), ("CINTURA", 558), ("CHÃO", 689)),
        (("PELE", PELE), ("CABELO", CABELO_CASTANHO), ("COROA", herois.OURO), ("JAQUETA", herois.MAG), ("BLUSA", herois.CIANO), ("CALÇA", herois.MARINHO)), "HERÓI"),
    "lcjunior2": Modelo(
        herois.lcjunior, herois.lc_cabeca, (628, 210, 1040, 524), (("TOPO", 289), ("OLHOS", 394), ("QUEIXO", 518), ("CINTURA", 579), ("CHÃO", 690.8)),
        (("PELE", PELE), ("CABELO", herois.CAB_LC), ("BLUSA", herois.VERDE), ("CALÇA", herois.TEAL), ("TÊNIS", herois.CINZA_TENIS)), "HERÓI"),
    "leo": Modelo(
        herois.leo, herois.leo_cabeca, (992, 284, 1284, 524), (("TOPO", 289), ("OLHOS", 423), ("QUEIXO", 519), ("CINTURA", 581), ("CHÃO", 688.8)),
        (("PELE", PELE_ESCURA), ("CABELO", herois.CAB_LEO), ("BLUSA", herois.CINZA), ("CALÇA", herois.TEAL), ("TÊNIS", herois.CINZA_TENIS)), "HERÓI"),
    "danicraft2000_mutante": _mutante(mutantes.DANI, mutantes.dani, "CACHORRO", (("PELO", mutantes.DANI.cor), PRETO, ("PUPILA", LINHA), ("PAPEL", (226, 226, 246)))),
    "samu_gamer_mutante": _mutante(mutantes.SAMU, mutantes.samu, "CACHORRO", (("PELO", mutantes.SAMU.cor), BRANCO, PRETO, ("PAPEL", (226, 226, 246)))),
    "rafa_pro_rei_mutante": _mutante(mutantes.RAFA, mutantes.rafa, "GATO", (("PELO", mutantes.RAFA.cor), ("BARRIGA", mutantes.RAFA.barriga), ("ORELHA", mutantes.ROSA), BRANCO, PRETO), -12),
    "lcjunior2_mutante": _mutante(mutantes.LC, mutantes.lc, "URSO", (("PELO", mutantes.LC.cor), ("CABELO", (62, 251, 32)), BRANCO, PRETO), 14),
    "leo_mutante": _mutante(mutantes.LEO, mutantes.leo, "GALO", (("PENAS", mutantes.LEO.cor), ("CRISTA", (255, 0, 0)), ("BICO E PÉS", (255, 225, 3)), ("GARRAS", (255, 255, 255)), ("PUPILA", LINHA)), 38),
    "pai_de_danicraft2000": Modelo(
        adultos.pai, adultos.pai_cabeca, (218, 38, 652, 366), (("TOPO", 53), ("OLHOS", 190), ("QUEIXO", 355), ("CINTURA", 549), ("CHÃO", 707)),
        (("PELE", PELE), ("CABELO", CABELO_CASTANHO), ("OLHOS", adultos.VERDE_PAI), ("BLUSA", adultos.LIMA), ("CALÇA", adultos.MUSGO), ("SAPATO", adultos.SAPATO)),
        "PAI DE DANICRAFT2000", ADULTO),
    "mae_de_danicraft2000": Modelo(
        adultos.mae, adultos.mae_cabeca, (716, 24, 1190, 376), (("TOPO", 42), ("OLHOS", 212), ("QUEIXO", 343), ("CINTURA", 530), ("CHÃO", 716)),
        (("PELE", PELE), ("CABELO", adultos.CAB_MAE), ("OLHOS", adultos.ROXO_MAE), ("BLUSA", adultos.ROSA), ("CALÇA", adultos.LILAS), ("SAPATO", adultos.SAPATO)),
        "MÃE DE DANICRAFT2000", ADULTO),
    "chalao": Modelo(
        adultos.chalao, adultos.chalao_cabeca, (70, -16, 318, 194), (("TOPO", 0), ("OLHOS", 102), ("QUEIXO", 185), ("CINTURA", 330), ("CHÃO", 441)),
        (("PELE", adultos.PE), ("CABELO", adultos.BR), ("PALETÓ", adultos.VD), ("DOURADO", adultos.OURO), ("GRAVATA", adultos.BORDO), ("CALÇA", adultos.AZ)),
        "EMPRESÁRIO E DONO DO HOTEL", ADULTO),
    "prefeito_fake": Modelo(
        viloes.prefeito, viloes.prefeito_cabeca, (200, -34, 540, 278), (("TOPO", 12), ("OLHOS", 137), ("QUEIXO", 268), ("CINTURA", 512), ("CHÃO", 712)),
        (("PELE", PELE), ("CABELO", viloes.CAB_PREF), ("BLUSA", viloes.CIANO), ("CALÇA", viloes.NOITE), ("SAPATO", viloes.COURO), ("MARTELO", viloes.MAD)),
        "VILÃO: PREFEITO DA CIDADE", VILAO),
    "xerife_mal": Modelo(
        viloes.xerife, viloes.xerife_cabeca, (606, 78, 948, 428), (("TOPO", 92), ("OLHOS", 298), ("QUEIXO", 421), ("CINTURA", 583), ("CHÃO", 719)),
        (("PELE", PELE), ("CABELO", viloes.CAB_XER), ("TERNO", viloes.MAR), ("CHAPÉU", viloes.CHAPEU), ("GRAVATA", viloes.VM), ("ESTRELA", viloes.OURO)),
        "VILÃO: XERIFE DA CIDADE", VILAO),
    "saulo": Modelo(
        viloes.saulo, viloes.saulo_cabeca, (222, -18, 556, 292), (("TOPO", 14), ("OLHOS", 157), ("QUEIXO", 280), ("CINTURA", 466), ("CHÃO", 608)),
        (("PELE", PELE), ("CABELO", viloes.CAB_AG), ("TERNO", viloes.PRETO), ("GRAVATA", viloes.GRAV_SAULO), ("LENTE", viloes.LENTE), ("CAMISA", viloes.BR)),
        "VILÃO: O AGENTE BRAVO", VILAO),
    "saule": Modelo(
        viloes.saule, viloes.saule_cabeca, (148, -18, 482, 292), (("TOPO", 14), ("OLHOS", 157), ("QUEIXO", 280), ("CINTURA", 466), ("CHÃO", 608)),
        (("PELE", PELE), ("CABELO", viloes.CAB_AG), ("TERNO", viloes.PRETO), ("GRAVATA", viloes.GRAV_SAULE), ("LENTE", viloes.LENTE), ("CAMISA", viloes.BR)),
        "VILÃO: O AGENTE RISONHO", VILAO),
    "amongo": Modelo(
        viloes.amongo, viloes.amongo_busto, (254, 262, 540, 488), (("TOPO", 293), ("OLHOS", 386), ("QUEIXO", 462), ("PERNAS", 548), ("CHÃO", 622)),
        (("MACACÃO", viloes.LARANJA), ("VISOR", viloes.AZUL_VISOR), ("CHAPÉU", viloes.AMARELO), ("DENTES", (255, 255, 255))),
        "VILÃO DO LABORATÓRIO", VILAO),
    "dona_iguilda": Modelo(
        viloes.iguilda, viloes.iguilda_cabeca, (606, 32, 866, 300), (("TOPO", 72), ("OLHOS", 177), ("QUEIXO", 285), ("CINTURA", 378), ("CHÃO", 621)),
        (("PELO", viloes.GENTE.pelo), ("CABELO", viloes.CAB_IG), ("BLUSA", viloes.GENTE.blusa), ("SAIA", viloes.GENTE.saia), ("BATOM", viloes.BATOM_IG), ("SAPATO", viloes.SAPATILHA)),
        "VILÃ", VILAO),
    "dona_iguilda_robo": Modelo(
        viloes.iguilda_robo, viloes.iguilda_robo_cabeca, (606, 32, 866, 300), (("TOPO", 72), ("OLHOS", 177), ("QUEIXO", 285), ("CINTURA", 378), ("CHÃO", 625)),
        (("PELO", viloes.GENTE.pelo), ("CABELO", viloes.CAB_IG), ("BLUSA", viloes.GENTE.blusa), ("AÇO", viloes.ACO), ("LUZ", viloes.IRIS_LATA), ("LATA", viloes.LATA.pelo)),
        "VILÃ: METADE ROBÔ", VILAO),
}
