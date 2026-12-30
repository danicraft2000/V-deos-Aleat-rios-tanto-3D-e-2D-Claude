"""Peças que se repetem em vários personagens: mãos, sapatos, olhos, sorrisos."""
from contextlib import contextmanager

import numpy as np

from .curvas import arco, elipse, estrela, ler, ret  # noqa: F401
from .motor import LINHA, alfa, clarear, escurecer, misturar, tom_sombra  # noqa: F401

PELE = (255, 206, 160)
PELE_LINHA = (150, 82, 62)
PELE_ESCURA = (158, 106, 62)
PELE_ESCURA_LINHA = (84, 46, 24)
CABELO_CASTANHO = (110, 60, 24)
BRANCO_OLHO = (255, 255, 255)


def degrade(cam, c):
    """O mesmo degradê que a peça ganha sozinha. Serve para um remendo não deixar emenda."""
    x0, y0, x1, y1 = ler(cam).limites()
    return ("reto", x0, y0, x1, y1, [(0, clarear(c, 0.07)), (0.55, c), (1, escurecer(c, 0.07))])


def bochecha(t, x, y, rx=11, ry=7, c=(255, 110, 100), opac=0.30):
    t.mancha(elipse(x, y, rx, ry), c, opac, macio=min(rx, ry) * 0.42)


def mexe_pontos(cam, fn):
    """O mesmo desenho com cada ponto mudado de lugar: fn(x, y) devolve o lugar novo."""
    novo = []
    for p in cam.split():
        n = len(p.rstrip("*").split("~")[0])
        x, y = fn(*map(float, p[:n].split(",")))
        novo.append(f"{x:.2f},{y:.2f}{p[n:]}")
    return " ".join(novo)


# ----------------------------------------------------------------------- juntas
SOME = "some"  # numa pose: este pedaço não aparece
BRACO = {-1: "braco_e", 1: "braco_d"}  # o da esquerda e o da direita da tela
PERNA = {-1: "perna_e", 1: "perna_d"}


@contextmanager
def junta(t, nome):
    """Um pedaço do boneco que pode se mexer sozinho.

    Na folha parada (sem t.pose), o desenho sai do jeito de sempre. No filme, t.pose diz o que
    fazer com cada pedaço: uma matriz que move e gira, ou SOME para ele não aparecer."""
    m = t.pose.get(nome) if t.pose else None
    if m is None:
        yield
    elif isinstance(m, str):
        velho, t.mudo = t.mudo, True
        try:
            yield
        finally:
            t.mudo = velho
    else:  # a matriz vale nas medidas da folha do boneco, mesmo se o pedaço já está deslocado
        M, raiz = t.M, t.raiz
        novo = raiz @ m
        t.raiz, t.M = novo, (novo @ np.linalg.inv(raiz) @ np.vstack([M, (0, 0, 1)]))[:2]
        try:
            yield
        finally:
            t.M, t.raiz = M, raiz


# ------------------------------------------------------------------------- mãos
def _mao(t, contorno, dedos, dedao, x, y, lado, pele, esc, rot, linha, dobra):
    dobra = dobra or PELE_LINHA
    with t.em(x, y, rot=rot, esc=esc, espelha=lado < 0):
        with t.peca(contorno, pele, linha=linha, sombra=4.0):
            t.mancha("-22,-8* 28,-8* 28,3 5,5.5 -22,3*", (214, 130, 108), 0.5, macio=0.5, modo="mult")  # sombra da manga
            for d in dedos:
                t.traco(d, 1.9, dobra, afina=(1, 0.25))
            t.traco(dedao, 1.9, dobra, afina=(1, 0.15))


def mao_bloco(t, x, y, lado, pele=PELE, esc=1.0, rot=0.0, linha=2.6, dobra=None):
    """Mão quadradinha (família dos 'cabeça de cubo'), relaxada: 3 dedos e dedão.
    lado=+1: dedão para a direita da tela; lado=-1: para a esquerda."""
    _mao(t, "-13,-6* -15.6,7 -17,22 -17.2,33 -14.6,38.4 -10,38.8 -7,36*"
            " -7.2,41.6 -3.8,45 1,44.4 3.2,40*  4,43.6 8,44 12,40.4 13.2,32 13,26.6*"
            " 16.6,31 21.4,29.6 23,23.6 21.8,14 18.4,6 13,-6*",
         ["-7,36.4 -7.4,31 -6.8,25.4", "3.2,40.6 3,34 3,27.4"], "13,27.4 10.8,22 11,15.6 12.6,11",
         x, y, lado, pele, esc, rot, linha, dobra)


MAO_REDONDA = ("-10,-6* -14.4,4 -16.8,15 -16.6,24.6 -13.4,29.2 -9,28.8 -6.6,26.4*"
               " -6.4,31.8 -3,35 1.4,34 3,30.6* 4.4,33.6 8.6,33.4 12,29.4 12.6,23 12,18.6*"
               " 15.6,22.6 20,21 21.4,15.4 19.8,8 16,1.4 10,-6*")
MAO_REDONDA_DEDOS = ["-6.6,26.8 -7,22 -6.2,17.6", "3,31 2.6,25.6 2.8,20.4", "12,19.4 9.4,14.8 9.8,10 11.2,6.6"]


def mao_redonda(t, x, y, lado, pele=PELE, esc=1.0, rot=0.0, linha=2.6, dobra=None):
    """Mão redondinha de desenho animado (família dos 'cabeça de bola')."""
    _mao(t, MAO_REDONDA, MAO_REDONDA_DEDOS[:2], MAO_REDONDA_DEDOS[2], x, y, lado, pele, esc, rot, linha, dobra)


def braco_com_mao(t, cam, w0, w1, x, y, lado, pele=PELE, esc=1.0, rot=0.0, linha=2.8, dobra=None):
    """Braço de mangueira e mão redonda numa peça só, sem risco no pulso."""
    k = t.k
    braco = t.m_traco(cam, 1, None, perfil=(w0, w1))
    with t.em(x, y, rot=rot, esc=esc, espelha=lado < 0):
        tudo = braco.ou(t.m_forma(MAO_REDONDA).engorda(-0.4 * linha * k))
    t.pintar(tudo.engorda(linha * k), t.cor_linha)
    t.pintar(tudo, pele)
    s = tudo.menos(tudo.desloca(-4.2 * 0.8 * k, -4.2 * 0.62 * k)).desfoca(0.2 * k)
    t.pintar(s, tom_sombra(pele), 0.92, "mult")
    with t.em(x, y, rot=rot, esc=esc, espelha=lado < 0):
        for i, d in enumerate(MAO_REDONDA_DEDOS):
            t.traco(d, 1.9, dobra or PELE_LINHA, afina=(1, 0.25 if i < 2 else 0.15))


def punho(t, x, y, lado, pele=PELE, esc=1.0, rot=0.0, linha=None, dobra=None):
    """Mão fechada, vista de lado, com o dedão por cima."""
    dobra = dobra or PELE_LINHA
    with t.em(x, y, rot=rot, esc=esc, espelha=lado < 0):
        with t.peca("-12,-14* 3,-17 14,-15 18.5,-9.5 17.4,-5 20.4,0 18.6,5 20,9.6 16.6,13.6 14.6,17.4 6,18.4 -8,16.4 -14,8 -15,-4",
                    pele, linha=linha, sombra=4.5):
            for a in ("17.4,-5 10,-5.4 5.4,-4.6", "18.6,5 11.4,4.2 6,4.6", "16.6,13.4 11,12 6.6,12"):
                t.traco(a, 1.7, dobra, afina=(1, 0.2))
            with t.peca("-8,-10 0,-12.6 7.4,-9.6 10.8,-2 9,5 4.6,6 1.4,0.6 -4.6,-1.2", pele, linha=2.0, sombra=2.4):
                pass


# ---------------------------------------------------------------------- sapatos
def tenis(t, x, y, lado, c=(58, 56, 66), sola=(228, 226, 234), esc=1.0, linha=None, cadarco=(236, 236, 242)):
    """Tênis de bico redondo apontando para o lado (+1 direita, -1 esquerda).
    (x, y) é o meio do tornozelo, onde a calça termina. O chão fica em y+31."""
    with t.em(x, y, esc=esc, espelha=lado < 0):
        with t.peca("-21,-8* 19,-8* 24.5,0.5 33,-5.4 47,-11.4 62,-9.4 73.6,0 77,13 75,26* -23,26* -25,10",
                    c, linha=linha, sombra=6.0):
            t.traco("45,-11 38.4,0 40,14 45,25", 1.8, escurecer(c, 0.55), afina=(0.4, 0.8))
            t.mancha("47,-7.6 58,-7 67.6,-0.4 62,-1.6 53.4,-3.6", (255, 255, 255), 0.55, macio=0.3)
            if cadarco:
                for a in ("17,1 24,5.6 31,2.4", "18.6,8 26,12.4 34.4,7.6", "20,15.4 28,19 37,14"):
                    t.traco(a, 4.4, escurecer(c, 0.7), afina=(0.8, 0.8))
                    t.traco(a, 2.6, cadarco, afina=(0.8, 0.8))
        with t.peca("-26,21.6~3 77.6,21.6~3 76,31~5 -23,31~5", sola, linha=linha, sombra=3.0):
            t.traco("-24,26.6 25,27.4 75,26.6", 1.3, escurecer(sola, 0.35), afina=(0.6, 0.6))


def sapato(t, x, y, lado, c=(58, 56, 66), sola=None, esc=1.0, linha=None):
    """Sapato social/bota de bico redondo (vilões e adultos)."""
    sola = sola or escurecer(c, 0.45)
    with t.em(x, y, esc=esc, espelha=lado < 0):
        with t.peca("-21,-8* 19,-8* 25,1.6 35,-2.4 50,-8 64,-6 74.4,3 77.4,15 75,27* -23,27* -25,10",
                    c, linha=linha, sombra=6.0):
            t.traco("19,0 28,7 30,16 27,26", 1.7, escurecer(c, 0.55), afina=(0.4, 0.6))
            t.mancha("46,-4.4 57,-4 67,2 71,9 63.4,4 55,0.6", (255, 255, 255), 0.6, macio=0.25)
            t.mancha(elipse(38, 4.4, 3.4, 1.5, -18), (255, 255, 255), 0.45, macio=0.2)
        with t.peca("-26,24~2 77.6,24~2 76.4,31~4 -10,31~2 -12,29* -14,31~2 -24.6,31~3", sola, linha=linha, sombra=2.0):
            pass


# ------------------------------------------------------------------------ olhos
def pupila(t, x, y, rx, ry, iris, linha=2.2, brilho=(-0.32, -0.40), olhar=(0, 0), fenda=False):
    """Íris colorida com pupila e dois brilhos. fenda=True faz a pupila em pé, de gato."""
    px, py = (0.27, 0.76) if fenda else (0.52, 0.56)
    with t.peca(elipse(x, y, rx, ry), iris, linha=linha, sombra=0, vivo=0.1,
                grad=("reto", x, y - ry, x, y + ry, [(0, escurecer(iris, 0.35)), (0.55, iris), (1, clarear(iris, 0.35))])):
        t.mancha(elipse(x + olhar[0], y + olhar[1], rx * px, ry * py), LINHA)
    t.mancha(elipse(x + brilho[0] * rx, y + brilho[1] * ry, rx * 0.30, ry * 0.25), (255, 255, 255))
    t.mancha(elipse(x - brilho[0] * rx * 1.1, y - brilho[1] * ry * 1.05, rx * 0.15, ry * 0.12), (255, 255, 255), 0.85)


def pupila_preta(t, x, y, rx, ry, rot=0.0):
    """Pupila preta simples com brilho."""
    t.mancha(elipse(x, y, rx, ry, rot), LINHA)
    t.mancha(elipse(x - rx * 0.28, y - ry * 0.40, rx * 0.34, ry * 0.24, rot), (255, 255, 255))
    t.mancha(elipse(x + rx * 0.34, y + ry * 0.44, rx * 0.15, ry * 0.11, rot), (255, 255, 255), 0.8)


def olho_quadrado(t, x0, y0, x1, y1, linha=3.0, raio=5.0, tam_sombra=6.0):
    """Branco do olho retangular da família 'cabeça de cubo'."""
    with t.peca(ret(x0, y0, x1, y1, raio), BRANCO_OLHO, linha=linha, sombra=0, vivo=0.12, grad=False):
        t.mancha(ret(x0 - 2, y0 - 6, x1 + 2, y0 + tam_sombra), (196, 200, 226), 0.85, macio=0.5)


def dobrinhas(t, lista, c, w=2.4, opac=0.85):
    """Dobras de tecido: nascem grossas na beirada e somem para dentro."""
    for a in lista:
        t.traco(a, w, c, afina=(1, 0.05), opac=opac)


def franja(t, x0, x1, y, comp, c, n=5, w=3.0, abre=0.0):
    """Franjinha de cachecol: fios separados."""
    for passo in (0, 1):
        for i in range(n):
            f = i / (n - 1)
            x = x0 + (x1 - x0) * f
            dx = (f - 0.5) * abre
            fio = f"{x},{y - 3} {x + dx * .5},{y + comp * .55} {x + dx},{y + comp * (1 if i % 2 else .86)}"
            if passo == 0:
                t.traco(fio, w + 3.2, LINHA, afina=(1, 0.8))
            else:
                t.traco(fio, w, c, afina=(1, 0.7))


def perna_descalca(t, x, y, lado, alt=54, larg=21, pele=PELE, dobra=None, linha=None, esc=1.0):
    """Perna e pé descalço numa peça só, com dedinhos. (x, y) = tornozelo; chão em y+31."""
    dobra = dobra or PELE_LINHA
    w = larg
    with t.em(x, y, esc=esc, espelha=lado < 0):
        with t.peca(f"{-w},{-alt}* {w},{-alt}* {w},{-alt * .5} {w + .8},-10 {w + 8},-1 44,-6 57,-7.6 68.6,-1.4 74.6,6.4 72.6,10.6*"
                    f" 78.6,13.4 78.6,18.6 75.4,20.6* 80,24 78,29.6 70,31.4 30,31.6 0,31.4 -17,31.4 -25,25 -24,10 {-w - .6},-6 {-w},{-alt * .5}",
                    pele, linha=linha, sombra=6):
            t.traco("72.6,10.6 67.6,12.4 65,15.4", 2.0, dobra, afina=(1, 0.2))
            t.traco("75.4,20.6 70,21.8 67.4,24.2", 2.0, dobra, afina=(1, 0.2))
            t.traco("70.4,2 72,4.4 72,7", 1.4, dobra, afina=(0.4, 0.4), opac=0.6)
            t.traco("-14,-6 -10.6,-2.6 -5,-2.4", 1.7, dobra, afina=(0.2, 0.2), opac=0.6)
            t.mancha("44,-2.6 56,-3.6 63,0 55,0 48,1", (255, 255, 255), 0.45, macio=0.4)


def joia(t, x, y, rx, ry, c, linha=2.0):
    """Pedra preciosa lapidada."""
    with t.peca(elipse(x, y, rx, ry), c, linha=linha, sombra=rx * 0.45, vivo=0.15):
        t.mancha(elipse(x, y + ry * 0.05, rx * 0.55, ry * 0.52), clarear(c, 0.30), 0.8)
        for a in range(0, 360, 60):
            import math
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            t.traco(f"{x + rx * .55 * ca},{y + ry * .55 * sa} {x + rx * ca},{y + ry * sa}", 0.9, escurecer(c, 0.35), afina=(1, 1), opac=0.7)
    t.mancha(elipse(x - rx * 0.36, y - ry * 0.42, rx * 0.26, ry * 0.18, -30), (255, 255, 255), 0.95)


def tubo(t, cam, w0, w1, c, linha=2.8, sombra=None, tom=None):
    """Braço ou perna 'de mangueira': um traço grosso com contorno e sombra."""
    k = t.k
    fora = t.m_traco(cam, 1, None, perfil=(w0 + 2 * linha, w1 + 2 * linha))
    dentro = t.m_traco(cam, 1, None, perfil=(w0, w1))
    t.pintar(fora, t.cor_linha)
    t.pintar(dentro, c)
    s = sombra if sombra is not None else min(w0, w1) * 0.30
    m = dentro.menos(dentro.desloca(-s * 0.8 * k, -s * 0.62 * k)).desfoca(0.2 * k)
    t.pintar(m, tom or tom_sombra(c), 0.92, "mult")


def fundir(t, a, b, c, linha=3.0, grad=None):
    """Apaga a linha entre duas peças da mesma cor, para virarem uma só.
    (some com o contorno de 'a' dentro de 'b' e com o de 'b' dentro de 'a')"""
    ma, mb = t.m_forma(a), t.m_forma(b)
    miolo = ma.ou(mb).engorda(-linha * 0.62 * t.k)
    la = t.m_traco(a, linha * 1.5, fechado=True).e(mb)
    lb = t.m_traco(b, linha * 1.5, fechado=True).e(ma)
    t.pintar(la.ou(lb).e(miolo), c, grad=grad)


# ---------------------------------------------------------------------- bonecos
def boneco(corpo, cabeca, lado, eixo):
    """Junta tudo num desenho que sabe ficar de frente, de lado e de costas.
    De costas é a silhueta da frente espelhada, sem o que só existe na frente."""
    def desenha(t, vista="frente", cara="normal"):
        if vista == "lado":
            return lado(t)
        costas = vista == "costas"
        with t.em(centro=(eixo, 0), espelha=costas):
            corpo(t, costas)
            with junta(t, "cabeca"):
                cabeca(t, cara, costas)
    return desenha
