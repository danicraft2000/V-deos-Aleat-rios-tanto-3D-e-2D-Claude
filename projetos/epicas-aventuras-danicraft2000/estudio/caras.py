"""Expressões: olhos, sobrancelhas, bocas e símbolos de anime que servem para todo mundo.

Cada personagem tem um Rosto (onde ficam os olhos, a boca e as sobrancelhas dele) e cada
expressão é uma Cara (quanto a pálpebra fecha, para onde a sobrancelha vai, qual boca usar).
Juntando as duas coisas, qualquer personagem faz qualquer expressão.
"""
import math
from dataclasses import dataclass, field, replace
from typing import Callable, Optional

import numpy as np

from .comum import *  # noqa: F401,F403

CEU_BOCA, LINGUA, DENTE, SOMBRA_DENTE = (96, 14, 34), (240, 86, 98), (255, 255, 255), (190, 190, 222)
VERMELHO, AZUL_GOTA = (238, 34, 40), (120, 206, 255)


@dataclass(frozen=True, eq=False)
class Cara:
    nome: str
    boca: str = "normal"
    cima: tuple = (0.0, 0.0)  # pálpebra de cima: quanto cobre no canto de dentro e no de fora (0 a 1)
    baixo: tuple = (0.0, 0.0)  # pálpebra de baixo, do mesmo jeito
    fecha: str = ""  # olho fechado: "feliz", "forte" ou "tonto"
    pupila: float = 1.0
    olhar: tuple = (0.0, 0.0)  # para onde olha, em frações do olho
    sobr: tuple = (0.0, 0.0, 0.0)  # a sobrancelha sobe: ponta de dentro, ponta de fora, meio
    marcas: tuple = ()  # símbolos de anime em volta
    outro: dict = field(default_factory=dict)  # o que muda no olho da direita da tela


class _Caras(dict):
    """A lista de caras. Também aceita uma Cara montada na hora (é o que os bonecos do filme usam)."""

    def __missing__(self, c):
        if isinstance(c, Cara):
            return c
        raise KeyError(c)


CARAS = _Caras({
    "normal": Cara("NORMAL"),
    "feliz": Cara("FELIZ", "aberta", baixo=(0.10, 0.20), pupila=1.08, sobr=(0.12, 0.10, 0.06), marcas=("brilhos",)),
    "rindo": Cara("RINDO", "rindo", fecha="feliz", sobr=(0.16, 0.12, 0.08), marcas=("choro_de_rir",)),
    "triste": Cara("TRISTE", "triste", cima=(0.04, 0.36), olhar=(0, 0.12), sobr=(0.26, -0.10, -0.04), marcas=("lagrima",)),
    "bravo": Cara("BRAVO", "dentes", cima=(0.44, 0.10), baixo=(0.08, 0.02), pupila=0.80, sobr=(-0.32, 0.12, 0.0), marcas=("veia",)),
    "assustado": Cara("ASSUSTADO", "tremida", pupila=0.40, sobr=(0.32, 0.22, 0.06), marcas=("sombra", "gota")),
    "confuso": Cara("CONFUSO", "torta", cima=(0.30, 0.26), sobr=(-0.12, -0.02, 0.0), olhar=(0.10, -0.10), marcas=("pergunta",),
                    outro=dict(cima=(0.0, 0.0), sobr=(0.26, 0.24, 0.10))),
    "determinado": Cara("DETERMINADO", "confiante", cima=(0.30, 0.06), baixo=(0.10, 0.08), sobr=(-0.24, 0.10, 0.0), marcas=("estrelinha",)),
    "grito": Cara("GRITO DE BATALHA", "grito", cima=(0.36, 0.02), baixo=(0.12, 0.08), pupila=0.72, sobr=(-0.34, 0.16, 0.0), marcas=("raios",)),
    "emocionado": Cara("EMOCIONADO", "sorriso", baixo=(0.06, 0.12), pupila=1.22, sobr=(0.26, 0.02, 0.04), marcas=("lagrima", "brilhos")),
    # só para os vilões
    "tramando": Cara("TRAMANDO", "confiante", cima=(0.44, 0.40), baixo=(0.10, 0.10), olhar=(0.20, 0.06), sobr=(-0.22, 0.04, 0.02),
                     outro=dict(sobr=(-0.02, 0.24, 0.10))),
    "mal": Cara("SORRISO DO MAL", "malvada", cima=(0.36, 0.08), baixo=(0.14, 0.12), pupila=0.84, sobr=(-0.32, 0.14, 0.0), marcas=("sombra_do_mal",)),
    "gargalhada": Cara("GARGALHADA DO MAL", "gargalhada", cima=(0.26, 0.0), pupila=0.52, sobr=(-0.26, 0.26, 0.0), marcas=("raios",)),
    "furioso": Cara("FURIOSO", "dentes", cima=(0.44, 0.08), baixo=(0.08, 0.02), pupila=0.70, sobr=(-0.34, 0.14, 0.0), marcas=("veia", "fumaca")),
    "derrotado": Cara("DERROTADO", "tonta", fecha="tonto", sobr=(0.18, -0.10, 0.0), marcas=("estrelas",)),
})
HEROI = ("normal", "feliz", "rindo", "triste", "bravo", "assustado", "confuso", "determinado", "grito")
ADULTO = ("normal", "feliz", "rindo", "triste", "bravo", "assustado", "confuso", "determinado", "emocionado")
VILAO = ("normal", "tramando", "mal", "gargalhada", "furioso", "assustado", "confuso", "triste", "derrotado")


@dataclass(frozen=True)
class Olho:
    forma: object  # contorno do branco do olho
    pupila: tuple  # x, y, rx, ry[, inclinação]
    dentro: int  # lado do nariz: +1 = direita da tela, -1 = esquerda
    sobr: str = ""  # sobrancelha, da ponta de dentro para a de fora
    sobr_w: float = 5.0
    sobr_afina: tuple = (0.35, 0.35)
    linha: float = 3.0
    incl: float = 0.0  # olho oval inclinado: a pálpebra acompanha
    corta: object = None  # o olho só aparece dentro desta forma (focinho na frente)
    sobe: float = 1.0  # quanto a sobrancelha pode subir (menos quando ela já está no alto da cabeça)
    desce: float = 1.0  # quanto pode descer (menos quando ela já nasce franzida)
    mansa: str = ""  # para quem tem sobrancelha franzida: como ela fica nas caras alegres e tristes


@dataclass(frozen=True)
class Rosto:
    olhos: tuple
    boca: tuple  # x, y, escala, inclinação
    cabeca: object  # contorno da cabeça (para sombra e símbolos)
    marca: tuple  # x, y, escala: canto de cima da cabeça, onde ficam veia, gota, "?"
    pele: tuple = PELE
    pele_linha: tuple = PELE_LINHA
    iris: Optional[tuple] = None  # None = pupila preta
    pupila_linha: float = 2.2
    brilho: bool = True  # pontinho de luz na pupila preta
    palpebra: Optional[tuple] = None  # cor da pálpebra, quando não é a da pele
    lagrimas: tuple = ()  # onde as lágrimas escorrem (sem isso, embaixo dos olhos)
    cor_sobr: tuple = LINHA
    normal: Optional[Callable] = None  # a boca de sempre do personagem
    jeito: dict = field(default_factory=dict)  # o que a cara "normal" dele tem de diferente (pálpebra pesada, por exemplo)
    olho: Optional[Callable] = None  # quem não tem olho comum (óculos escuros, visor) desenha o seu
    labio: Optional[tuple] = None  # batom
    labio_preto: bool = False  # batom com contorno preto em volta
    dente: tuple = DENTE
    topo: Optional[float] = None  # altura do cabelo, quando ele passa da cabeça (as estrelinhas ficam acima dele)
    bocas: dict = field(default_factory=dict)  # boca -> desenho próprio
    linha: float = 3.0  # espessura da linha da boca


# ------------------------------------------------------------------------ olhos
def _palpebra(caixa, incl, dentro, a, b, de_baixo=False, folga=8.0):
    """Forma e beirada da pálpebra. a: quanto cobre do lado de dentro; b: do lado de fora."""
    x0, y0, x1, y1 = caixa
    alt = y1 - y0
    esq, dir_ = (b, a) if dentro > 0 else (a, b)
    if de_baixo:
        ye, yd = y1 - esq * alt, y1 - dir_ * alt
        curva, fora = -0.10 * alt, y1 + alt
    else:
        ye, yd = y0 + esq * alt, y0 + dir_ * alt
        curva, fora = (0.07 if abs(esq - dir_) < 0.2 else 0.02) * alt, y0 - alt
    xm = (x0 + x1) / 2
    beira = [(x0 - folga, ye), (xm, (ye + yd) / 2 + curva), (x1 + folga, yd)]
    if incl:
        cx, cy = xm, (y0 + y1) / 2
        c, s = math.cos(math.radians(incl)), math.sin(math.radians(incl))
        beira = [(cx + (x - cx) * c - (y - cy) * s * 0.5, cy + (x - cx) * s * 0.5 + (y - cy) * c) for x, y in beira]
    txt = " ".join(f"{x:.2f},{y:.2f}{'*' if i in (0, 2) else ''}" for i, (x, y) in enumerate(beira))
    return f"{txt} {x1 + folga * 4:.2f},{fora:.2f}* {x0 - folga * 4:.2f},{fora:.2f}*", txt


def espiral(x, y, r, voltas=2.4, gira=0.0):
    a = np.linspace(0.6, voltas * 2 * math.pi, 60)
    k = r * a / a[-1]
    return np.stack([x + k * np.cos(a + gira), y + k * np.sin(a + gira)], 1)


def palpebras(t, o, c, cor):
    """As pálpebras de cima e de baixo, na cor pedida. Chamar com o recorte do olho ligado."""
    caixa = ler(o.forma).limites()
    alt = caixa[3] - caixa[1]
    for a, b, embaixo in ((*c.cima, False), (*c.baixo, True)):
        if a > 0 or b > 0:
            lid, beira = _palpebra(caixa, o.incl, o.dentro, a, b, embaixo, folga=o.linha * 2)
            if not embaixo:  # sombra que a pálpebra joga no branco do olho
                t.mancha(ler(lid).mover(0, alt * 0.10), (190, 194, 222), 0.9, macio=0.6)
            t.mancha(lid, cor)
            t.traco(beira, o.linha * (1.35 if not embaixo else 0.95), LINHA, afina=(1, 1))


def olho(t, o, r, c):
    """Desenha um olho na expressão pedida."""
    forma = ler(o.forma)
    x0, y0, x1, y1 = forma.limites()
    larg, alt = x1 - x0, y1 - y0
    px, py, prx, pry, *rot = o.pupila
    rot = rot[0] if rot else 0.0
    palp = r.palpebra or misturar(r.pele, (255, 255, 255), 0.08)
    fechado = c.fecha in ("feliz", "forte")
    m = t.m_forma(forma)
    if o.corta is not None:
        m = m.e(t.m_forma(o.corta))
    with t.recorte(m):
        if fechado:
            palp = misturar(r.pele, (255, 255, 255), 0.08)
            t.mancha(forma, palp)
            t.mancha(ler(forma) + forma.mover(-larg * 0.05, -alt * 0.05), tom_sombra(palp), 0.85, modo="mult", regra=1)
        else:
            t.mancha(forma, BRANCO_OLHO)
            t.mancha(ler(forma) + forma.mover(0.6, alt * 0.13), (196, 200, 226), 0.85, macio=0.6, regra=1)
            if c.fecha == "tonto":
                e = espiral((x0 + x1) / 2, (y0 + y1) / 2, min(larg, alt) * 0.40, gira=0 if o.dentro > 0 else 2.0)
                t.traco(e, o.linha * 1.15, LINHA, afina=(0.5, 0.6))
            else:
                k = c.pupila
                dx, dy = c.olhar[0] * larg, c.olhar[1] * alt
                if r.iris:
                    pupila(t, px + dx, py + dy, prx * k, pry * k, r.iris, linha=r.pupila_linha)
                elif r.brilho:
                    pupila_preta(t, px + dx, py + dy, prx * k, pry * k, rot)
                else:
                    t.mancha(elipse(px + dx, py + dy, prx * k, pry * k, rot), LINHA)
                palpebras(t, o, c, palp)
    # contorno por cima de tudo
    with t.recorte(t.m_forma(o.corta) if o.corta is not None else t.m_forma("-9999,-9999* 9999,-9999* 9999,9999* -9999,9999*")):
        t.traco(forma, o.linha, LINHA, afina=None, fechado=True, vivo=0.12)
    if fechado:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w = min(larg * 0.36, alt * 0.42)
        if c.fecha == "feliz":
            h = min(w * 0.85, alt * 0.24)
            arco_ = f"{cx - w},{cy + h * .62} {cx - w * .62},{cy - h * .22} {cx},{cy - h * .62} {cx + w * .62},{cy - h * .22} {cx + w},{cy + h * .62}"
            t.traco(arco_, o.linha * 1.9, LINHA, afina=(0.45, 0.45))
        else:
            d = o.dentro
            t.traco(f"{cx - d * w},{cy - w * .7} {cx + d * w * .8},{cy}* {cx - d * w},{cy + w * .7}", o.linha * 1.7, LINHA, afina=(0.4, 0.4))


def sobrancelha(t, o, r, c):
    if not o.sobr:
        return
    _, y0, _, y1 = ler(o.forma).limites()
    alt = y1 - y0
    a, b, m = c.sobr
    p = np.array([[float(v) for v in q.split(",")] for q in (o.mansa if o.mansa and a > 0 else o.sobr).split()])
    u = np.linspace(0, 1, len(p))
    if a < -0.1:  # brava: a sobrancelha estica
        p = p + (p[0] + (p[-1] - p[0]) * u[:, None] - p) * 0.55
    d = alt * (a * (1 - u) + b * u + m * np.sin(math.pi * u))
    p[:, 1] -= np.where(d > 0, d * o.sobe, d * o.desce)
    p[:, 0] += o.dentro * alt * 0.10 * max(0.0, -a) * (1 - u)  # brava: chega perto do nariz
    t.traco(" ".join(f"{x:.2f},{y:.2f}" for x, y in p), o.sobr_w * (1.12 if a < -0.1 else 1.0), r.cor_sobr, afina=o.sobr_afina)


# ------------------------------------------------------------------------ bocas
# Todas cabem numa caixa de uns 100 x 80, com o meio em (0, 0). w é a espessura da linha.
def _cantos(t, w, r, *lista):
    for a in lista:
        t.traco(a, w * 0.85, r.labio if r.labio and not r.labio_preto else LINHA, afina=(0.4, 0.4))


def _bocona(t, cam, c, w, r):
    """Contorno e fundo de uma boca aberta. Quem usa batom ganha a linha da cor dele, mais grossa."""
    if not r.labio:
        return t.peca(cam, c, linha=w, sombra=0, grad=False)
    if r.labio_preto:
        t.traco(cam, w * 2.5, LINHA, afina=None, fechado=True)
    return t.peca(cam, c, linha=w * 1.45, cor_linha=r.labio, sombra=0, grad=False)


def _risco(t, cam, w, r, afina):
    """Boca fechada: um traço só."""
    if r.labio and r.labio_preto:
        t.traco(cam, w * 2.3, LINHA, afina=afina)
        w *= 1.2
    t.traco(cam, w, r.labio or LINHA, afina=afina)


def _dentes_risco(t, xs, y0, y1, w, abre=0.06):
    for x in xs:
        t.traco(f"{x},{y0} {x * (1 + abre)},{y1}", w * 0.45, (138, 134, 164), afina=(0.8, 0.6))


def _aberta(t, w, r):
    """Sorriso aberto."""
    with _bocona(t, "-46,-14~2 -24,-6 0,-3 24,-6 46,-14~2 42,8 26,28 0,35 -26,28 -42,8", CEU_BOCA, w, r):
        t.mancha("-54,-24* 54,-24* 54,-6* 26,7 0,10 -26,7 -54,-6*", r.dente)
        t.mancha("-54,-20* 54,-20* 46,-10* 24,-2 0,1 -24,-2 -46,-10*", SOMBRA_DENTE, 0.8, macio=0.5)
        t.mancha(elipse(3, 35, 24, 17), LINGUA)
        t.traco("4,23 4,34", w * 0.6, (188, 40, 60), afina=(0.2, 0.8))
    _cantos(t, w, r, "-53,-11 -47,-16 -40,-17", "40,-17 47,-16 53,-11")


def _rindo(t, w, r):
    """Gargalhada boa."""
    with _bocona(t, "-52,-22~2 -26,-14 0,-11 26,-14 52,-22~2 52,6 36,32 0,43 -36,32 -52,6", CEU_BOCA, w, r):
        t.mancha("-60,-32* 60,-32* 60,-12* 28,2 0,5 -28,2 -60,-12*", r.dente)
        t.mancha("-60,-28* 60,-28* 52,-18* 26,-10 0,-7 -26,-10 -52,-18*", SOMBRA_DENTE, 0.8, macio=0.5)
        t.mancha(elipse(-14, 42, 26, 21) + elipse(16, 42, 26, 21), LINGUA)
        t.traco("1,26 1,42", w * 0.6, (188, 40, 60), afina=(0.2, 0.8))
    _cantos(t, w, r, "-60,-19 -53,-24 -45,-25", "45,-25 53,-24 60,-19")


def _sorriso(t, w, r):
    """Sorriso fechado."""
    _risco(t, "-42,-10 -28,8 0,16 28,8 42,-10", w * 1.05, r, (0.5, 0.5))
    _cantos(t, w, r, "-49,-8 -43,-13 -36,-13", "36,-13 43,-13 49,-8")
    t.traco("-9,26 0,28 9,26", w * 0.55, r.pele_linha, afina=(0.2, 0.2))


def _triste(t, w, r):
    _risco(t, "-34,14 -22,-2 0,-9 22,-2 34,14", w * 1.05, r, (0.5, 0.5))
    _cantos(t, w, r, "-39,12 -34,17 -28,18", "28,18 34,17 39,12")
    t.traco("-12,8 0,5 12,8", w * 0.6, r.pele_linha, afina=(0.2, 0.2))


def _dentes(t, w, r):
    """Dentes cerrados."""
    with _bocona(t, "-44,-2~6 -26,-15 0,-18 26,-15 44,-2~6 50,20~7 28,13 0,11 -28,13 -50,20~7", r.dente, w, r):
        t.mancha("-60,-30* 60,-30* 52,2* 28,-10 0,-13 -28,-10 -52,2*", SOMBRA_DENTE, 0.8, macio=0.5)
        t.traco("-50,10 -26,-1 0,-3 26,-1 50,10", w * 0.62, LINHA, afina=(0.9, 0.9))
        _dentes_risco(t, (-31, -16, 0, 16, 31), -18, 18, w, 0.10)
    _cantos(t, w, r, "-55,17 -51,24 -44,26", "44,26 51,24 55,17")


def _tremida(t, w, r):
    """Boca de susto, tremendo."""
    with _bocona(t, "-36,-6 -26,-17 -12,-12 2,-17 16,-12 28,-17 38,-4 36,14 24,22 12,16 0,22 -13,16 -26,22 -37,12", CEU_BOCA, w, r):
        t.mancha("-50,-26* 50,-26* 50,-6* 28,-8 14,-3 0,-8 -14,-3 -28,-7 -50,-4*", r.dente)
        t.mancha(elipse(0, 24, 22, 9), LINGUA)


def _torta(t, w, r):
    """Boquinha torta de quem não entendeu."""
    _risco(t, "-34,6 -22,-4 -10,5 2,-5 14,4 26,-6 36,-2", w * 1.05, r, (0.5, 0.4))
    t.traco("-6,16 4,17.6 14,15", w * 0.55, r.pele_linha, afina=(0.2, 0.2))


def _confiante(t, w, r):
    """Sorrisinho de lado, mostrando os dentes."""
    with _bocona(t, "-36,6* -14,8 12,1 44,-18* 43,4 28,19 6,23 -16,18", r.dente, w, r):
        t.mancha("-40,2* -14,13 12,6 48,-14* 48,-24* -40,-10*", SOMBRA_DENTE, 0.8, macio=0.5)
        t.traco("-30,11 -6,15 16,11 42,-2", w * 0.45, (138, 134, 164), afina=(0.6, 0.8))
        _dentes_risco(t, (-14, 3, 19, 33), -4, 24, w, 0.05)
    _cantos(t, w, r, "37,-22 45,-22 51,-15", "-41,2 -37,7 -35,12")


def _grito(t, w, r):
    """Boca escancarada."""
    with _bocona(t, "-36,-34~8 -16,-31 0,-34 16,-31 36,-34~8 44,-6 42,24 30,41~6 0,45 -30,41~6 -42,24 -44,-6", CEU_BOCA, w, r):
        t.mancha("-50,-46* 50,-46* 48,-22* 26,-15 0,-18 -26,-15 -48,-22*", r.dente)
        t.mancha("-50,-46* 50,-46* 48,-30* 26,-25 0,-28 -26,-25 -48,-30*", SOMBRA_DENTE, 0.8, macio=0.5)
        t.mancha("-50,56* 50,56* 44,34* 22,32 0,35 -22,32 -44,34*", r.dente)
        t.mancha("-27,40* -30,22 -16,8 0,12 16,8 30,22 27,40* 14,34 0,36 -14,34", LINGUA)
        t.traco("0,14 0,30", w * 0.6, (188, 40, 60), afina=(0.2, 0.8))
        _dentes_risco(t, (-24, -8, 8, 24), -36, -17, w)


def _malvada(t, w, r):
    """Sorrisão de dentes apertados, de uma ponta à outra."""
    with _bocona(t, "-54,-20~2 -30,-3 0,2 30,-3 54,-20~2 50,8 30,27 0,33 -30,27 -50,8", r.dente, w, r):
        t.mancha("-60,-28* -30,3 0,8 30,3 60,-28* 60,-40* -60,-40*", SOMBRA_DENTE, 0.8, macio=0.5)
        t.traco("-52,-6 -29,12 0,17 29,12 52,-6", w * 0.62, LINHA, afina=(0.9, 0.9))
        _dentes_risco(t, (-42, -28, -14, 0, 14, 28, 42), -14, 32, w, -0.10)
    _cantos(t, w, r, "-61,-16 -55,-22 -47,-23", "47,-23 55,-22 61,-16")


def _gargalhada(t, w, r):
    """Gargalhada do mal, com dentes pontudos."""
    boca = "-54,-26~2 -28,-12 0,-8 28,-12 54,-26~2 54,6 38,34 0,46 -38,34 -54,6"
    with _bocona(t, boca, CEU_BOCA, w, r):
        t.forma("-62,-44* 62,-44* 60,-16* 50,4* 42,-8* 32,10* 22,-4* 11,13* 0,-2* -11,13* -22,-4* -32,10* -42,-8* -50,4* -60,-16*", r.dente, linha=w * 0.6, sombra=0, grad=False)
        t.mancha(elipse(-13, 46, 24, 20) + elipse(15, 46, 24, 20), LINGUA)
        t.traco("1,32 1,46", w * 0.6, (188, 40, 60), afina=(0.2, 0.8))
        t.forma("-50,56* -44,22* -36,32* -28,24* -20,40* -14,60*", r.dente, linha=w * 0.6, sombra=0, grad=False)
        t.forma("50,56* 44,22* 36,32* 28,24* 20,40* 14,60*", r.dente, linha=w * 0.6, sombra=0, grad=False)
    t.traco(boca, w * 1.45 if r.labio else w, r.labio or LINHA, afina=None, fechado=True)
    _cantos(t, w, r, "-62,-22 -55,-28 -47,-29", "47,-29 55,-28 62,-22")


def _tonta(t, w, r):
    """Nocauteado, com a língua de fora."""
    with _bocona(t, "-32,-4 -18,-12 0,-8 18,-12 32,-4 30,10 16,15 0,12 -16,15 -30,10", CEU_BOCA, w, r):
        t.mancha("-44,-22* 44,-22* 44,-4* 18,-4 0,0 -18,-4 -44,-4*", r.dente)
    with t.peca("2,6* 24,4* 28,16 25,30 14,35 4,29 0,17", LINGUA, linha=w * 0.9, sombra=3):
        t.traco("14,8 15,18 14,26", w * 0.6, (188, 40, 60), afina=(0.8, 0.2))


BOCAS = {"aberta": _aberta, "rindo": _rindo, "sorriso": _sorriso, "triste": _triste, "dentes": _dentes, "tremida": _tremida, "torta": _torta,
         "confiante": _confiante, "grito": _grito, "malvada": _malvada, "gargalhada": _gargalhada, "tonta": _tonta}


def menor(nome, k, dy=0.0):
    """A mesma boca, um pouco menor: para quem tem o queixo perto dela."""
    def fn(t, w, r):
        with t.em(0, dy, esc=k):
            BOCAS[nome](t, w / k, r)
    return fn


def boca(t, r, c):
    if c.boca == "normal" and r.normal:
        return r.normal(t)
    fn = r.bocas.get(c.boca) or BOCAS["sorriso" if c.boca == "normal" else c.boca]
    x, y, esc, rot = r.boca
    with t.em(x, y, rot=rot, esc=esc):
        media = esc if np.isscalar(esc) else math.sqrt(abs(esc[0] * esc[1]))
        fn(t, r.linha / media, r)


# ------------------------------------------------------------ símbolos de anime
def veia(t, x, y, e=1.0):
    """Aquela veia saltada de quem está com raiva."""
    with t.em(x, y, rot=8, esc=e):
        for i in range(4):
            with t.em(rot=90 * i):
                t.traco("3.4,-15 4.6,-6 6.4,-4.6 15,-3.4", 7.2, (255, 255, 255), afina=(0.7, 0.7))
        for i in range(4):
            with t.em(rot=90 * i):
                t.traco("3.4,-15 4.6,-6 6.4,-4.6 15,-3.4", 3.8, VERMELHO, afina=(0.5, 0.5))


def gota(t, x, y, e=1.0, rot=0.0):
    """Gota de suor."""
    with t.em(x, y, rot=rot, esc=e):
        with t.peca("0,-17* 4,-7 9,2 8,11 0,15.4 -8,11 -9,2 -4,-7", AZUL_GOTA, linha=2.2, sombra=3.4):
            t.mancha("-4.6,3 -1.6,-3 -1,4 -3,9 -5.4,8", (255, 255, 255), 0.95, macio=0.2)


def lagrima(t, x, y, e=1.0):
    """Lágrima escorrendo."""
    with t.em(x, y, esc=e):
        t.forma("-3,-14* 3,-14* 3.6,-3 7.4,5 6.4,12.6 0,16 -6.4,12.6 -7.4,5 -3.6,-3", AZUL_GOTA, linha=2.0, sombra=3)
        t.mancha(elipse(-2.6, 7, 1.7, 3.2), (255, 255, 255), 0.95)


def brilho4(t, x, y, r, c=(255, 226, 90), linha=2.0):
    """Estrelinha de quatro pontas."""
    k = r * 0.20
    t.forma(f"{x},{y - r}* {x + k},{y - k} {x + r * .72},{y}* {x + k},{y + k} {x},{y + r}* {x - k},{y + k} {x - r * .72},{y}* {x - k},{y - k}", c, linha=linha, sombra=0)


def marca(t, nome, r, c):
    """Desenha um símbolo no lugar certo para este rosto."""
    x, y, e = r.marca
    caixas = [ler(o.forma).limites() for o in r.olhos]
    x0, y0, x1, y1 = ler(r.cabeca).limites()
    meio = (x0 + x1) / 2
    lado = 1 if x > meio else -1
    if nome == "veia":
        veia(t, x, y, e)
    elif nome == "gota":
        gota(t, x, y, e * 1.05, rot=16 * lado)
        gota(t, x + lado * 13 * e, y + 27 * e, e * 0.70, rot=22 * lado)
    elif nome == "pergunta":
        (ax, ay), (bx, by), (cx, cy) = t._pt(0, 0), t._pt(1, 0), t._pt(0, 1)
        virado = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) < 0  # desenho espelhado: o "?" não pode virar junto
        with t.em(x, y - 6 * e, rot=12 * lado, espelha=virado):
            m = t.m_texto("?", 0, 0, 46 * e)
            t.pintar(m.engorda(3.4 * e * t.k), LINHA)
            t.pintar(m, (255, 214, 40))
    elif nome == "brilhos":
        for dx, dy, s in ((4, -4, 15), (24, 15, 9), (-14, -18, 7)):
            brilho4(t, x + lado * dx * e, y + dy * e, s * e)
    elif nome == "estrelinha":
        a = max(caixas, key=lambda q: q[2]) if lado > 0 else min(caixas, key=lambda q: q[0])
        brilho4(t, a[2] - 3 * e if lado > 0 else a[0] + 3 * e, a[1] + 5 * e, 15 * e, (255, 255, 255), 1.8)
    elif nome == "lagrima":
        a, b = min(caixas), max(caixas)
        onde = r.lagrimas or ((a[0] + (a[2] - a[0]) * 0.26, a[3] + 9 * e), (b[2] - (b[2] - b[0]) * 0.24, b[3] + 13 * e))
        for (lx, ly), k in zip(onde, (0.86, 0.72)):
            lagrima(t, lx, ly, e * k)
    elif nome == "choro_de_rir":
        a, b = min(caixas), max(caixas)
        for (qx, qy, s, g) in ((a[0], (a[1] + a[3]) / 2 + 9 * e, -1, 52), (b[2], (b[1] + b[3]) / 2 + 9 * e, 1, -52)):
            gota(t, qx + s * 6 * e, qy, e * 0.74, rot=g)
    elif nome in ("sombra", "sombra_do_mal"):
        tom = (112, 132, 220) if nome == "sombra" else (96, 60, 130)
        alt = (y1 - y0) * (0.50 if nome == "sombra" else 0.58)
        with t.recorte(r.cabeca):
            t.pintar(t.m_forma(f"{x0 - 20},{y0 - 20}* {x1 + 20},{y0 - 20}* {x1 + 20},{y0 + alt}* {x0 - 20},{y0 + alt}*"), tom, 0.62, "mult",
                     grad=("reto", 0, y0, 0, y0 + alt, [(0, (*tom, 1.0)), (0.45, (*tom, 0.75)), (1, (*tom, 0.0))]))
    elif nome == "raios":
        for g, d0, d1 in ((-64, 20, 40), (-34, 22, 48), (-4, 20, 40)):
            a = math.radians(g if lado > 0 else 180 - g)
            ca, sa = math.cos(a), math.sin(a)
            bx, by = x - lado * 14 * e, y + 14 * e
            p = f"{bx + ca * d0 * e},{by + sa * d0 * e} {bx + ca * d1 * e},{by + sa * d1 * e}"
            t.traco(p, 9 * e, LINHA, afina=(0.35, 1))
            t.traco(p, 4.6 * e, (255, 214, 40), afina=(0.3, 1))
    elif nome == "fumaca":
        for s in (-1, 1):
            with t.em(meio + s * ((x1 - x0) / 2 + 8 * e), y0 + (y1 - y0) * 0.30, esc=e * 0.8, espelha=s < 0):
                t.forma("-12,6 -10,-6 0,-11 9,-7 20,-9 25,0 19,9 8,8 -2,12", (255, 255, 255), linha=2.2, sombra=4)
    elif nome == "estrelas":
        for i, (dx, dy, s) in enumerate(((-0.36, 0.02, 12), (-0.04, -0.10, 15), (0.30, -0.02, 11))):
            t.forma(estrela(meio + dx * (x1 - x0), (y0 if r.topo is None else r.topo) - 9 * e + dy * 60 * e, s * e, s * e * 0.48, rot=-90 + 14 * i, raio=1.2), (255, 214, 40), linha=2.2, sombra=2)


ATRAS = ("sombra", "sombra_do_mal")


def cara_de(r, cara):
    """A expressão pedida, com o jeito do personagem quando ela é a de sempre."""
    c = CARAS[cara] if isinstance(cara, str) else cara
    return replace(c, **r.jeito) if r.jeito and c is CARAS["normal"] else c


def simbolos(t, r, cara="normal", atras=False):
    """Os símbolos de anime da expressão. atras=True: só as sombras, que ficam por baixo dos olhos."""
    c = cara_de(r, cara)
    for n in c.marcas:
        if (n in ATRAS) == atras:
            marca(t, n, r, c)


def rosto(t, r, cara="normal", soltos=True, sombra=True, com_boca=True):
    """Pinta o rosto inteiro na expressão pedida. soltos=False deixa os símbolos para depois
    (quem usa chapéu ou coroa chama simbolos() no final, para eles ficarem por cima).
    sombra=False: a sombra de susto já foi pintada antes, por baixo da franja.
    com_boca=False: a boca também (é o caso do bigode do Chalão, que fica por cima dela)."""
    c = cara_de(r, cara)
    dois = (c, replace(c, **c.outro)) if c.outro else (c, c)
    if sombra:
        simbolos(t, r, c, atras=True)
    for o, cc in zip(r.olhos, dois):
        (r.olho or olho)(t, o, r, cc)
    for o, cc in zip(r.olhos, dois):
        sobrancelha(t, o, r, cc)
    if com_boca:
        boca(t, r, c)
    if soltos:
        simbolos(t, r, c)
