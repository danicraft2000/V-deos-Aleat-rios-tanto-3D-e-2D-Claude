"""O logo da série: ÉPICAS AVENTURAS DE DANICRAFT2000. Ocupa mais ou menos de (150, 40) até (1130, 480)."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .comum import *  # noqa: F401,F403
from .efeitos import CIANO
from .herois import _dani_chapeu
from .motor import RAIZ, Mascara, _lib

TINTA = (28, 18, 56)


def texto_curvo(t, txt, x0, x1, topo, base, espaco=0.0):
    """Texto que enche o espaço entre duas curvas: topo(u) e base(u), com u indo de 0 a 1 da esquerda para a direita."""
    f = ImageFont.truetype(str(RAIZ / "estudio" / "fontes" / "LilitaOne.woff2"), 420)
    larg = int(sum(f.getlength(c) + espaco for c in txt)) + 80
    img, x = Image.new("L", (larg, 640), 0), 40
    d = ImageDraw.Draw(img)
    for c in txt:
        d.text((x, 520), c, 255, f, anchor="ls")
        x += f.getlength(c) + espaco
    a = np.asarray(img.crop(img.getbbox()), np.float32) / 255
    (px0, _), (px1, _) = t._pt(x0, 0), t._pt(x1, 0)
    u = (np.arange(round(px1 - px0)) + 0.5) / (px1 - px0)
    ys = [np.array([t._pt(0, c(v))[1] for v in u]) for c in (topo, base)]
    y0, y1 = int(ys[0].min()), int(ys[1].max()) + 1
    v = (np.arange(y0, y1)[:, None] + 0.5 - ys[0]) / (ys[1] - ys[0])
    gx, gy = u * a.shape[1] - 0.5, v * a.shape[0] - 0.5
    ix, iy = np.clip(np.floor(gx).astype(int), 0, a.shape[1] - 2), np.clip(np.floor(gy).astype(int), 0, a.shape[0] - 2)
    fx, fy = np.clip(gx - ix, 0, 1), np.clip(gy - iy, 0, 1)
    ixx = np.broadcast_to(ix, iy.shape)
    s = (a[iy, ixx] * (1 - fx) + a[iy, ixx + 1] * fx) * (1 - fy) + (a[iy + 1, ixx] * (1 - fx) + a[iy + 1, ixx + 1] * fx) * fy
    s[(v < 0) | (v > 1)] = 0
    s = np.ascontiguousarray(s, np.float32)
    return Mascara(_lib.masc_de_dados(s.ctypes.data, round(px0), y0, s.shape[1], s.shape[0]))


def _letras(t, m, cores, y0, y1, borda=9.0, fundura=13.0, aro=(255, 255, 255)):
    """Letra gorda de logo: aro, corpo 3D, contorno, tinta em degradê, luz em cima e sombra embaixo."""
    k = t.k
    fora = m.engorda(borda * k)
    corpo = fora
    for i in range(1, 6):
        corpo = corpo.ou(fora.desloca(0, fundura * i / 5 * k))
    t.pintar(corpo.engorda(8 * k), TINTA)
    t.pintar(corpo.engorda(5 * k), aro)
    t.pintar(corpo, (62, 30, 118), grad=("reto", 0, y0, 0, y1 + fundura, [(0, (86, 44, 160)), (1, (36, 16, 84))]))
    t.pintar(fora, TINTA)
    n = len(cores) - 1
    t.pintar(m, cores[0], grad=("reto", 0, y0, 0, y1, [(i / n, c) for i, c in enumerate(cores)]))
    t.pintar(m.menos(m.desloca(0, -6 * k)).desfoca(0.5 * k), escurecer(cores[-1], 0.35), 0.55)
    t.pintar(m.menos(m.desloca(0, 4.5 * k)).desfoca(0.4 * k), (255, 255, 255), 0.85)


def raio_desenhado(t, x, y, esc=1.0, rot=0.0, c=CIANO, linha=5.0):
    """Raio de gibi, com contorno."""
    with t.em(x, y, rot=rot, esc=esc):
        with t.peca("18,-100* -44,14* -8,8* -26,100* 48,-22* 10,-14* 46,-88*", c, linha=linha / esc, sombra=8,
                    grad=("reto", 0, -100, 0, 100, [(0, (236, 253, 255)), (0.4, c), (1, (26, 120, 246))])):
            pass


def _arco(meio, alt):
    return lambda u: meio - alt * math.sin(math.pi * u)


# os pedaços do logo, um por um: no filme cada um chega na sua hora
def raios_do_logo(t):
    raio_desenhado(t, 1128, 206, 1.75, 10)
    raio_desenhado(t, 186, 392, 1.25, 20)


def epicas_aventuras(t):
    """As letras de cima. O acento do É é um raio."""
    epicas = texto_curvo(t, "EPICAS AVENTURAS", 172, 1108, _arco(142, 60), _arco(258, 34), espaco=10)
    with t.em(222, 98, rot=26, esc=0.34):
        acento = t.m_forma("22,-96* -40,16* -4,10* -26,92* 50,-22* 12,-14* 50,-84*")
    m = epicas.ou(acento)
    _letras(t, m, [(255, 250, 170), (255, 214, 40), (255, 126, 20)], 78, 258)
    t.pintar(acento, CIANO, grad=("reto", 200, 60, 236, 132, [(0, (240, 254, 255)), (0.5, CIANO), (1, (40, 140, 250))]))
    return m


def nome_da_serie(t):
    """As letras de baixo: DANICRAFT2000."""
    nome = texto_curvo(t, "DANICRAFT2000", 236, 1044, _arco(300, 22), _arco(432, -14), espaco=8)
    _letras(t, nome, [(255, 255, 255), (150, 232, 255), (30, 128, 246)], 278, 446, borda=10, fundura=16)
    return nome


def plaquinha_de(t):
    with t.em(166, 306, rot=-9):
        t.forma(ret(-47, -27, 47, 27, 13), TINTA, linha=0, sombra=0)
        t.forma(ret(-41, -21, 41, 21, 10), (236, 40, 64), linha=0, sombra=5)
        t.pintar(t.m_texto("DE", 0, 1, 37), (255, 255, 255))


def chapeu_do_logo(t):
    """O chapéu do DANICRAFT2000 pendurado na última letra."""
    with t.em(1026, 303, rot=16, esc=0.56):
        with t.em(-357, -262):
            _dani_chapeu(t)


def logo(t, clarao=True):
    if clarao:
        t.pintar(t.m_forma(elipse(640, 262, 470, 170)).desfoca(60 * t.k), CIANO, 0.55, "tela")
    for pedaco in (raios_do_logo, epicas_aventuras, nome_da_serie, plaquinha_de, chapeu_do_logo):
        pedaco(t)
