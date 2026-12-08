"""Terreno do complexo: gramados, jardim rebaixado atrás da mansão, caminhos e muros de arrimo."""
import random

from . import base, materiais as M, vegetacao as V
from .mansao import PE, VITRINE_Y

LOTE = (-220.0, 220.0, -190.0, 150.0)          # x0, x1, y0, y1 (≈ 15 hectares)
JARDIM_REBAIXADO = (-46.0, 46.0, VITRINE_Y, 60.0)
ESPELHO = (-14.0, 14.0, 39.0, 52.0)            # espelho d'água no centro do jardim rebaixado


def _retangulos_com_furo(ext, furo):
    """Divide um retângulo grande em 4 pedaços em volta de um furo retangular."""
    x0, x1, y0, y1 = ext
    a0, a1, b0, b1 = furo
    return [
        (x0, x1, y0, b0),
        (x0, x1, b1, y1),
        (x0, a0, b0, b1),
        (a1, x1, b0, b1),
    ]


def construir(col):
    grama = M.grama()
    trav = M.travertino_parede()
    piso = M.piso_pedra()
    branco = M.reboco_branco()
    mm = base.Malha('Terreno_gramado')
    for (x0, x1, y0, y1) in _retangulos_com_furo(LOTE, JARDIM_REBAIXADO):
        mm.caixa((x0, y0, -0.6), (x1, y1, 0.0), grama)
    jx0, jx1, jy0, jy1 = JARDIM_REBAIXADO
    zb = -PE
    ex0, ex1, ey0, ey1 = ESPELHO
    for (x0, x1, y0, y1) in _retangulos_com_furo((jx0, jx1, jy0, jy1), (ex0 - 1.2, ex1 + 1.2, ey0 - 1.2, ey1 + 1.2)):
        mm.caixa((x0, y0, zb - 0.5), (x1, y1, zb), grama)
    mm.criar(col)

    mu = base.Malha('Terreno_arrimos')
    # muros de arrimo revestidos de travertino, com bordinha branca no topo
    mu.caixa((jx0 - 0.6, jy0, zb), (jx0, jy1 + 0.6, 0.05), trav)
    mu.caixa((jx1, jy0, zb), (jx1 + 0.6, jy1 + 0.6, 0.05), trav)
    mu.caixa((jx0, jy1, zb), (jx1, jy1 + 0.6, 0.05), trav)
    mu.caixa((jx0, jy0, zb), (-32.2, jy0 + 0.6, 0.05), trav)
    mu.caixa((32.2, jy0, zb), (jx1, jy0 + 0.6, 0.05), trav)
    for (a, b) in (((jx0 - 0.7, jy0), (jx0 + 0.1, jy1 + 0.7)), ((jx1 - 0.1, jy0), (jx1 + 0.7, jy1 + 0.7)),
                   ((jx0, jy1 - 0.1), (jx1, jy1 + 0.7))):
        mu.caixa((a[0], a[1], 0.05), (b[0], b[1], 0.12), branco)
    # guarda-corpo de vidro no alto dos muros (segurança) com passeio de pedra
    m_gc = M.vidro('vidro_guarda_corpo', (0.82, 0.9, 0.9), 1.5)
    m_esc = M.metal_escuro()
    for (a, b) in (((jx0 - 0.35, jy0 + 0.6), (jx0 - 0.33, jy1 + 0.35)), ((jx1 + 0.33, jy0 + 0.6), (jx1 + 0.35, jy1 + 0.35)),
                   ((jx0 - 0.35, jy1 + 0.33), (jx1 - 8.6, jy1 + 0.35)), ((-jx1 + 8.6, jy1 + 0.33), (jx1 + 0.35, jy1 + 0.35))):
        mu.caixa((a[0], a[1], 0.12), (b[0], b[1], 1.15), m_gc)
        mu.caixa((min(a[0], b[0]) - 0.02, min(a[1], b[1]) - 0.02, 1.15), (max(a[0], b[0]) + 0.02, max(a[1], b[1]) + 0.02, 1.19), m_esc)
    mu.caixa((jx0 - 3.2, jy0 + 0.6, -0.01), (jx0 - 0.7, jy1 + 3.2, 0.03), piso)
    mu.caixa((jx1 + 0.7, jy0 + 0.6, -0.01), (jx1 + 3.2, jy1 + 3.2, 0.03), piso)
    mu.caixa((jx0 - 3.2, jy1 + 0.7, -0.01), (jx1 + 3.2, jy1 + 3.2, 0.03), piso)
    # passeio de pedra em volta do espelho d'água e até a galeria
    for (a0, a1, b0, b1) in _retangulos_com_furo((ex0 - 1.2, ex1 + 1.2, ey0 - 1.2, ey1 + 1.2),
                                                 (ex0 - 0.25, ex1 + 0.25, ey0 - 0.25, ey1 + 0.25)):
        mu.caixa((a0, b0, zb - 0.1), (a1, b1, zb + 0.03), piso)
    mu.caixa((-2.2, jy0 + 0.6, zb - 0.1), (2.2, ey0 - 1.2, zb + 0.03), piso)
    mu.caixa((-32.0, jy0 + 0.6, zb - 0.1), (32.0, jy0 + 3.0, zb + 0.03), piso)
    # escadarias nos cantos do fundo
    for lado in (-1, 1):
        xc = lado * (jx1 - 6.0)
        n = 25
        for k in range(n):
            y = jy1 - 0.3 * (n - k)
            mu.caixa((xc - 2.5, y - 0.3, zb), (xc + 2.5, jy1, zb + PE * (k + 1) / n), trav)
    mu.criar(col, chanfrar=0.01)

    # espelho d'água com jatos e luzes
    ag = base.Malha('Jardim_espelho_agua')
    pas = M.pastilha_piscina('pastilha_escura', (0.03, 0.06, 0.07), (0.05, 0.08, 0.09), 0.1)
    ag.caixa((ex0, ey0, zb - 0.45), (ex1, ey1, zb - 0.4), pas)
    ag.caixa((ex0 - 0.25, ey0 - 0.25, zb - 0.45), (ex1 + 0.25, ey0, zb + 0.1), trav)
    ag.caixa((ex0 - 0.25, ey1, zb - 0.45), (ex1 + 0.25, ey1 + 0.25, zb + 0.1), trav)
    ag.caixa((ex0 - 0.25, ey0, zb - 0.45), (ex0, ey1, zb + 0.1), trav)
    ag.caixa((ex1, ey0, zb - 0.45), (ex1 + 0.25, ey1, zb + 0.1), trav)
    ag.caixa((ex0, ey0, zb - 0.4), (ex1, ey1, zb + 0.02), M.agua_piscina('agua_espelho', (0.85, 0.93, 0.95), 0.08))
    jato = M.vidro_solido('agua_jato', (0.95, 0.98, 1.0))
    luz_jato = M.emissao('luz_jato', (0.8, 0.9, 1.0), 120.0)
    y = ey0 + 1.2
    while y < ey1 - 1.0:
        for x in (ex0 + 0.8, ex1 - 0.8):
            ag.cilindro((x, y, zb), 0.07, 2.2, jato, lados=12, raio_topo=0.03)
            ag.esfera((x, y, zb + 2.25), 0.09, jato, 8, 5)
            ag.cilindro((x, y, zb - 0.39), 0.09, 0.02, luz_jato, lados=10)
        y += 2.2
    ag.criar(col)

    # balizadores de luz ao longo do passeio
    bl = base.Malha('Jardim_balizadores')
    luz_b = M.emissao('luz_balizador', (1.0, 0.78, 0.5), 60.0)
    m_esc = M.metal_escuro()
    for x in (-8.0, -4.0, 4.0, 8.0):
        for y in (ey0 - 2.2, ey1 + 2.2):
            bl.caixa((x - 0.08, y - 0.08, zb), (x + 0.08, y + 0.08, zb + 0.7), m_esc)
            bl.caixa((x - 0.07, y - 0.09, zb + 0.5), (x + 0.07, y + 0.09, zb + 0.62), luz_b)
    bl.criar(col)

    # caminho da frente (acesso à mansão) em pedra
    fr = base.Malha('Terreno_acesso')
    fr.caixa((-9.0, -60.0, -0.02), (9.0, -21.0, 0.02), piso)
    fr.caixa((-36.0, -40.0, -0.02), (36.0, -33.0, 0.02), piso)
    fr.criar(col)
    return col


def paisagismo_jardim(col, palmeiras, topiaria, buganvilia, ipe=None, semente=8, sebe=None):
    """Palmeiras em fila nas laterais, topiarias no passeio e buganvílias nos muros."""
    rnd = random.Random(semente)
    jx0, jx1, jy0, jy1 = JARDIM_REBAIXADO
    ex0, ex1, ey0, ey1 = ESPELHO
    zb = -PE
    pts = []
    y = jy0 + 6.0
    while y < jy1 - 2:
        pts.append((jx0 + 4.0, y, zb))
        pts.append((jx1 - 4.0, y, zb))
        y += 6.5
    for i, p in enumerate(pts):
        V.plantar(palmeiras[i % len(palmeiras)], col, [p], semente + i, (0.85, 1.05))
    topi = []
    for x in (ex0 - 3.5, ex1 + 3.5):
        for y in (ey0, (ey0 + ey1) / 2, ey1):
            topi.append((x, y, zb))
    for x in (-20.0, -16.0, 16.0, 20.0):
        topi.append((x, jy0 + 4.2, zb))
    V.plantar(topiaria, col, topi, semente + 50, (0.95, 1.05), girar=True)
    bug = []
    x = jx0 + 2
    while x < jx1 - 2:
        if abs(x) > 9:
            bug.append((x, jy1 - 0.9, zb))
        x += 2.4
    y = jy0 + 3
    while y < jy1 - 8:
        bug.append((jx0 + 0.9, y, zb))
        bug.append((jx1 - 0.9, y, zb))
        y += 2.6
    V.plantar(buganvilia, col, bug, semente + 99, (0.8, 1.2))
    if ipe:
        V.plantar(ipe, col, [(-30.0, 72.0, 0.0), (30.0, 74.0, 0.0), (-58.0, 40.0, 0.0), (60.0, 42.0, 0.0)],
                  semente + 7, (0.9, 1.1))
    # palmeiras e cerca viva no gramado de cima, em volta do jardim rebaixado
    alto = []
    y = jy0 + 4.0
    while y < jy1 + 2:
        alto.append((jx0 - 6.5, y, 0.0))
        if y < 50:
            alto.append((jx1 + 6.5, y, 0.0))
        y += 8.0
    x = jx0 + 4.0
    while x < -12:
        alto.append((x, jy1 + 6.5, 0.0))
        x += 9.0
    for i, p in enumerate(alto):
        V.plantar(palmeiras[(i + 1) % len(palmeiras)], col, [p], semente + 300 + i, (0.85, 1.1))
    if sebe is not None:
        V.sebe_linha(sebe, col, (jx0 - 3.8, jy0 + 1.0), (jx0 - 3.8, jy1 + 3.8))
        V.sebe_linha(sebe, col, (jx1 + 3.8, jy0 + 1.0), (jx1 + 3.8, jy1 + 3.8))
