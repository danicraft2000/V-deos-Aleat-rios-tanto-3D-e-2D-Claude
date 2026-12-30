"""Efeitos de luz da série: raio, feixe, tempestade azul, noite, riscos de velocidade e fita de vídeo."""
import math

import numpy as np

from .comum import *  # noqa: F401,F403
from .curvas import Cam

TUDO = "-400,-400* 1680,-400* 1680,1120* -400,1120*"
CIANO = (92, 220, 255)


def luz(t, x, y, r, c=CIANO, opac=0.8, ry=None):
    """Clarão redondo, que vai sumindo para fora."""
    m = t.m_forma(elipse(x, y, r, ry or r))
    if ry and ry != r:
        t.pintar(t.m_forma(elipse(x, y, r * 0.55, ry * 0.55)).desfoca(min(r, ry) * 0.36 * t.k), c, opac, "tela")
        return
    t.pintar(m, c, opac, "tela", grad=("redondo", x, y, 0, r, [(0, alfa(c, 1)), (0.35, alfa(c, 0.5)), (1, alfa(c, 0))]))


def _quebrado(a, b, tremor, r, n=5):
    """Vai de a até b em zigue-zague, quebrando cada pedaço no meio."""
    p = np.array([a, b], float)
    for _ in range(n):
        d = p[1:] - p[:-1]
        meio = (p[1:] + p[:-1]) / 2 + np.stack([-d[:, 1], d[:, 0]], 1) * r.uniform(-tremor, tremor, (len(d), 1))
        q = np.empty((len(p) + len(meio), 2))
        q[0::2], q[1::2] = p, meio
        p = q
    return p


def raio(t, x0, y0, x1, y1, w=9.0, c=CIANO, semente=1, galhos=4, tremor=0.20, brilho=1.0):
    """Relâmpago com galhos, miolo branco e clarão em volta."""
    r = np.random.default_rng(semente)
    p = _quebrado((x0, y0), (x1, y1), tremor, r)
    ang, comp = math.atan2(y1 - y0, x1 - x0), math.hypot(x1 - x0, y1 - y0)
    linhas = [(p, w)]
    for g in range(galhos):
        i = int(r.uniform(0.12, 0.82) * len(p))
        a, k = ang + (1 if g % 2 else -1) * r.uniform(0.40, 0.95), comp * r.uniform(0.14, 0.32)
        linhas.append((_quebrado(p[i], (p[i][0] + math.cos(a) * k, p[i][1] + math.sin(a) * k), tremor, r, 4), w * 0.52))
    m = None
    for q, ww in linhas:
        n = t.m_traco(" ".join(f"{x:.1f},{y:.1f}*" for x, y in q), ww, afina=(0.9, 0.05))
        m = n if m is None else m.ou(n)
    k = t.k
    t.pintar(m.engorda(w * 1.7 * k).desfoca(w * 2.4 * k), c, 0.55 * brilho, "tela")
    t.pintar(m.engorda(w * 0.45 * k).desfoca(w * 0.6 * k), c, 0.95 * brilho, "tela")
    t.pintar(m, (244, 254, 255))


def feixe(t, x, y0, y1, w0, w1, c=CIANO):
    """Coluna de energia: y0 é a base (largura w0) e y1 é o topo (largura w1)."""
    def cam(k):
        return f"{x - w0 * k},{y0}* {x + w0 * k},{y0}* {x + w1 * k},{y1}* {x - w1 * k},{y1}*"
    k, larg = t.k, (w0 + w1) / 2
    m = t.m_forma(cam(1))
    t.pintar(m.engorda(larg * 0.8 * k).desfoca(larg * 1.3 * k), c, 0.60, "tela")
    t.pintar(m.desfoca(larg * 0.16 * k), c, 0.90, "tela")
    t.pintar(t.m_forma(cam(0.52)).desfoca(larg * 0.13 * k), (255, 255, 255), 0.96)


def tempestade(t, cx=640, cy=60, semente=3, escuro=0.0, cores=((14, 18, 66), (30, 66, 168), (112, 214, 255)), gira=0.0):
    """O céu da tempestade azul: nuvens girando em volta de um buraco de luz em (cx, cy).
    gira: quantos segundos as nuvens já rodaram (as de dentro vão mais depressa)."""
    noite_, meio, claro = (misturar(c, (8, 8, 30), escuro) for c in cores)
    t.mancha(TUDO, noite_, grad=("reto", 0, 0, 0, 600, [(0, noite_), (0.5, meio), (1, claro)]))
    luz(t, cx, cy, 420, claro, 0.9)
    r, k, n = np.random.default_rng(semente), t.k, 6
    for i in range(n):  # do miolo claro para as nuvens escuras de fora
        u = i / (n - 1)
        rx, ry = 150 + 850 * u ** 1.15, 52 + 268 * u ** 1.15
        c = misturar(misturar(claro, meio, min(1, 0.35 + u * 1.3)), noite_, max(0, u * 1.25 - 0.35))
        voltas = round(13 + 15 * u)
        bolas, miolo = Cam([]), Cam([])
        for j in range(voltas):
            a = 2 * math.pi * (j + r.uniform(-0.25, 0.25)) / voltas + gira * (0.95 - 0.70 * u)
            tam = (54 + 74 * u) * r.uniform(0.80, 1.25)
            q = r.uniform(0.97, 1.06)
            x, y = cx + rx * q * math.cos(a), cy + ry * q * math.sin(a)
            bolas = bolas + elipse(x, y, tam * 1.18, tam * 0.66)
            miolo = miolo + elipse(x + tam * r.uniform(-0.3, 0.3), y + tam * 0.24, tam * 0.80, tam * 0.40)
        m = t.m_forma(bolas)
        t.pintar(m, c)
        borda = 5 + 5 * u
        t.pintar(m.menos(m.desloca(0, borda * k)).desfoca(0.6 * k), claro, 0.75 - 0.42 * u)  # beirada acesa pela luz do meio
        t.pintar(t.m_forma(miolo).e(m).desfoca(1.2 * k), escurecer(c, 0.20), 0.60)


def noite(t, c=(70, 88, 186), opac=0.86):
    """Escurece só o que já foi pintado nesta folha, com a cor da noite."""
    t.pintar(t.silhueta(), c, opac, "mult")


def riscos(t, cor, semente, brilho=1.0, cx=640, cy=370):
    """Fundo de impacto: raios de velocidade saindo do meio."""
    escura = misturar(escurecer(cor, 0.80), (14, 8, 30), 0.45)
    t.mancha(TUDO, escura, grad=("redondo", cx, cy + 10, 60, 800, [(0, clarear(cor, 0.30 * brilho)), (0.38, cor), (1, escura)]))
    r, a = np.random.default_rng(semente), 0.0
    while a < 2 * math.pi:
        larg, d = r.uniform(0.012, 0.055), r.uniform(230, 420)
        x, y = cx + d * 1.25 * math.cos(a), cy + d * math.sin(a)
        (x0, x1), (y0, y1) = ((cx + 1300 * math.cos(a + s * larg) for s in (-1, 1)), (cy + 1300 * math.sin(a + s * larg) for s in (-1, 1)))
        c, o = ((255, 255, 255), r.uniform(0.10, 0.34)) if r.random() < 0.6 else (escura, r.uniform(0.35, 0.75))
        t.mancha(f"{x},{y}* {x0},{y0}* {x1},{y1}*", c, o)
        a += larg * 2 + r.uniform(0.01, 0.10)
