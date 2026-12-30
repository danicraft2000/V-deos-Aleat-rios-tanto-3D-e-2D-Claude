"""Os 15 quadros do plano da abertura e do encerramento, montados com os bonecos de verdade.

Os tempos são os da trilha: cada parte começa numa virada da música.
"""
import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from . import cenarios
from .capangas import CORES_MINI, mini, robo
from .casa import dani_crianca, fita_de_video, sala
from .cenarios import fundo
from .comum import *  # noqa: F401,F403
from .curvas import Cam
from .efeitos import CIANO, TUDO, feixe, luz, noite, raio, riscos, tempestade
from .elenco import ELENCO
from .escurecer import _olhos
from .fichas import largura_texto
from .logo import logo
from .modelos import AUMENTO, MODELOS
from .motor import Tela
from .relogio import PULSO, braco_de_perto, giro_do_braco, relogio, usando

FOLGA = 40
AZUL, VERMELHO = (30, 110, 240), (226, 34, 56)
AMIGOS = ("danicraft2000", "samu_gamer", "rafa_pro_rei", "lcjunior2", "leo")
VERMELHO_LUZ = (255, 70, 60)


# ----------------------------------------------------------------- ajudantes
def cola(t, nome, cx, chao, e, vista="frente", cara="normal", rot=0.0, espelha=False, sombra=1.0, tom=None, aura=None, desenho=None, pulso=False):
    """Põe alguém na cena, na escala da série: meio do corpo em cx e pés em chao.
    tom=(cor, força): luz do lugar. aura=cor: brilho em volta.
    pulso=True: com o Relógio de Poder. Devolve onde ele ficou na cena."""
    p = ELENCO[nome]
    desenho = usando(nome) if pulso else desenho or p.desenho
    f = e * AUMENTO.get(nome, 1.0)
    x0, y0, x1, y1 = p.caixa
    larg, alt = x1 - x0, y1 - y0
    r = math.hypot(larg, alt) * 0.62 + 46
    folha = Tela(-r, -r, r, r, escala=t.k * f)
    with folha.em(rot=rot, espelha=espelha):
        with folha.em(-(x0 + x1) / 2, -(y0 + y1) / 2):
            desenho(folha, vista, cara)
    folha.contorno_geral(p.contorno)
    if tom:
        folha.pintar(folha.silhueta(), tom[0], tom[1], "mult")
    if sombra:
        for k, o in ((1.0, 0.24), (0.76, 0.30)):
            t.mancha(elipse(cx, chao - 2, larg * f * 0.46 * k, max(7, larg * f * 0.075) * k), (20, 12, 50), o * sombra, macio=3)
    my = chao - alt * f / 2
    px, py = t._pt(cx - r * f, my - r * f)
    if aura:
        brilho = Tela(-r, -r, r, r, escala=t.k * f)
        m = folha.silhueta()
        brilho.pintar(m.engorda(9 / f * folha.k).desfoca(15 / f * folha.k), aura, 0.95)
        brilho.pintar(m.engorda(3.4 / f * folha.k).desfoca(1.6 / f * folha.k), (240, 253, 255), 0.95)
        t.carimbar(brilho, px, py)
    t.carimbar(folha, px, py)
    if pulso:
        qx, qy = PULSO[nome][vista][0] - (x0 + x1) / 2, PULSO[nome][vista][1] - (y0 + y1) / 2
        c, s, qx = math.cos(math.radians(rot)), math.sin(math.radians(rot)), -qx if espelha else qx
        return cx + f * (c * qx - s * qy), my + f * (s * qx + c * qy)


def lugar(t, nome, ceu, dx=0.0, dy=0.0, esc=1.0, centro=(640, 360), tom=((74, 92, 190), 0.86)):
    """Um cenário com outro céu e outra luz. O céu é pintado à parte, para não escurecer junto."""
    ceu(t)
    c = Tela(*t.caixa, escala=t.esc)
    with c.em(dx, dy, esc=esc, centro=centro):
        getattr(cenarios, nome)(c, ceu=lambda _: None)
    if tom:
        noite(c, *tom)
    t.carimbar(c, 0, 0)
    t.cor_linha = LINHA


def explosao(t, x, y, r, semente=1, cores=((255, 255, 255), (255, 226, 90), (255, 128, 40))):
    """Estouro de gibi, de dentro para fora."""
    g = np.random.default_rng(semente)
    luz(t, x, y, r * 2.3, cores[2], 0.75)
    for k, c in ((1.0, cores[2]), (0.72, cores[1]), (0.42, cores[0])):
        n, pts = 15, []
        for i in range(n * 2):
            a = math.pi * i / n + 0.1
            q = r * k * (g.uniform(0.86, 1.22) if i % 2 == 0 else 0.60)
            pts.append(f"{x + q * math.cos(a):.1f},{y + q * math.sin(a):.1f}*")
        t.forma(" ".join(pts), c, linha=3.2 if k == 1.0 else 0, sombra=0, grad=False)


def fumaca(t, x, y, larg, alt, c, semente=1, opac=0.9):
    """Coluna de fumaça subindo."""
    g = np.random.default_rng(semente)
    cam = Cam([])
    for i in range(9):
        u = i / 8
        q = larg * (0.45 + 0.75 * u)
        cam = cam + elipse(x + larg * 0.8 * u * u + g.uniform(-0.2, 0.2) * larg, y - alt * u, q * g.uniform(0.7, 1.0), q * g.uniform(0.55, 0.8))
    m = t.m_forma(cam)
    t.pintar(m, c, opac)
    t.pintar(m.menos(m.desloca(-9 * t.k, -7 * t.k)).desfoca(2 * t.k), escurecer(c, 0.4), 0.6 * opac)


def estrelas(t, n, semente, y1=460):
    g = np.random.default_rng(semente)
    for _ in range(n):
        x, y, r = g.uniform(-30, 1310), g.uniform(-30, y1), g.uniform(0.7, 2.3)
        t.mancha(elipse(x, y, r), (255, 255, 255), g.uniform(0.4, 1.0))


# ------------------------------------------------------- parte 1: a família em 1995
def familia_1995(t):
    sala(t)
    cola(t, "pai_de_danicraft2000", 432, 664, 0.62, cara="feliz")
    cola(t, "mae_de_danicraft2000", 706, 664, 0.62, cara="feliz")
    cola(t, "danicraft2000", 568, 686, 0.42, cara="feliz", desenho=dani_crianca)
    fita_de_video(t)


def ceu_estranho(t):
    azul = ((96, 120, 214), 0.72)
    with t.em(20, -24, esc=1.20, centro=(560, 380)):
        sala(t, "tempestade")
        noite(t, (48, 62, 158), 0.92)
        t.pintar(t.m_forma("120,566* 400,566* 560,800* 190,800*").desfoca(9 * t.k), CIANO, 0.34, "tela")
        luz(t, 216, 238, 400, CIANO, 0.55)
        luz(t, 1034, 376, 260, (150, 210, 255), 0.62)
        cola(t, "pai_de_danicraft2000", 436, 660, 0.60, cara="assustado", tom=azul, sombra=1.4)
        cola(t, "mae_de_danicraft2000", 712, 660, 0.60, cara="assustado", tom=azul, sombra=1.4)
        cola(t, "danicraft2000", 574, 682, 0.41, cara="assustado", tom=azul, sombra=1.4, desenho=dani_crianca)
        luz(t, 216, 238, 250, CIANO, 0.50)


# ------------------------------------------------------ parte 2: a tempestade azul
def laboratorio_ligado(t):
    lugar(t, "laboratorio", lambda q: tempestade(q, 702, 40), dy=128)
    feixe(t, 702, 236, -60, 15, 58)
    for y, rx in ((196, 46), (140, 66), (84, 88)):
        m = t.m_traco(elipse(702, y, rx, rx * 0.26), 5, fechado=True)
        t.pintar(m.engorda(3 * t.k).desfoca(5 * t.k), CIANO, 0.9, "tela")
        t.pintar(m, (240, 254, 255), 0.95)
    luz(t, 702, 250, 230, CIANO, 0.9)
    for x, y, r in ((604, 372, 40), (656, 356, 40), (708, 354, 40), (758, 358, 40), (798, 372, 40), (690, 440, 120), (1040, 512, 70)):
        luz(t, x, y, r, (255, 214, 110) if r == 40 else (120, 255, 190) if r == 70 else CIANO, 0.62)
    raio(t, 210, -30, 96, 520, 11, semente=5)
    raio(t, 1040, -30, 1180, 470, 12, semente=9)
    raio(t, 430, -30, 520, 330, 7, semente=14)
    raio(t, 646, 262, 520, 432, 4.5, semente=21, galhos=2)
    raio(t, 758, 262, 900, 420, 4.5, semente=23, galhos=2)
    cola(t, "amongo", 250, 706, 0.86, cara="gargalhada", tom=((132, 146, 226), 0.62), aura=CIANO)


def tempestade_na_cidade(t):
    lugar(t, "cidade", lambda q: tempestade(q, 640, 10, semente=8))
    luz(t, 640, 20, 520, CIANO, 0.45)
    onde = (("samu_gamer", 172), ("danicraft2000", 408), ("leo", 652), ("rafa_pro_rei", 868), ("lcjunior2", 1094))
    for i, (nome, x) in enumerate(onde):
        px, py = cola(t, nome, x, 684, 0.60, cara="assustado", tom=((150, 176, 246), 0.55), aura=CIANO, pulso=True)
        raio(t, px + 176 + 14 * i, -40, px, py, 9, semente=31 + i, galhos=3, tremor=0.09)
        luz(t, px, py, 92, (220, 250, 255), 0.95)


def _braco(t, nome, x, y, rot, esc, aura=CIANO, **kw):
    """O braço de perto, com brilho em volta."""
    c = Tela(*t.caixa, escala=t.esc)
    with c.em(x, y, rot=rot, esc=esc):
        braco_de_perto(c, nome, giro=giro_do_braco(rot), **kw)
    c.contorno_geral(2 * esc)
    m = c.silhueta()
    t.pintar(m.engorda(12 * t.k).desfoca(18 * t.k), aura, 0.95)
    t.pintar(m.engorda(4 * t.k).desfoca(2 * t.k), (240, 253, 255), 0.95)
    t.carimbar(c, 0, 0)


def nasce_o_relogio(t):
    """O raio azul entra no relógio digital do DANICRAFT2000."""
    tempestade(t, 700, 20, semente=12)
    riscos_ = Tela(*t.caixa, escala=t.esc)
    riscos(riscos_, (40, 130, 246), 9, 1.7, 560, 420)
    t.carimbar(riscos_, 0, 0, 0.55)
    luz(t, 560, 420, 620, CIANO, 0.75)
    raio(t, 1010, -60, 640, 330, 13, semente=44, galhos=4, tremor=0.12)
    _braco(t, "danicraft2000", 560, 436, 86, 1.56, aberta=True)
    luz(t, 560, 430, 330, CIANO, 0.42)
    raio(t, 470, -60, 540, 214, 24, semente=17, galhos=6, tremor=0.13)
    luz(t, 540, 214, 170, (236, 252, 255), 0.95)
    for i, (x0, y0, x1, y1) in enumerate(((400, 330, 150, 190), (392, 540, 190, 690), (720, 300, 930, 130), (716, 560, 850, 700), (560, 610, 520, 730))):
        raio(t, x0, y0, x1, y1, 7, semente=60 + i, galhos=3, tremor=0.18)


# ------------------------------------------------- parte 3: os 5 amigos formados
def _cabeca(t, nome, cx, cy, larg, alt, cara):
    """Só a cabeça, com borda branca de figurinha."""
    m = MODELOS[nome]
    x0, y0, x1, y1 = m.caixa_cabeca
    f = min(larg / (x1 - x0), alt / (y1 - y0))
    v = 90  # o que passa da caixa (a ponta da faixa do SAMU, por exemplo)
    folha = Tela(x0 - v, y0 - v, x1 + v, y1 + v, escala=t.k * f)
    m.cabeca(folha, cara)
    folha.contorno_geral(1.2)
    folha.contorno_geral(5.5 / f, (255, 255, 255))
    t.carimbar(folha, *t._pt(cx - ((x1 - x0) / 2 + v) * f, cy - ((y1 - y0) / 2 + v) * f))


def transformacao(t):
    g = np.random.default_rng(6)
    for i, nome in enumerate(AMIGOS):
        x0, x1, c = i * 256, (i + 1) * 256, ELENCO[nome].cor
        a, b = (-400 if i == 0 else x0), (1700 if i == 4 else x1)
        tira = f"{a + 62},-60* {b + 62},-60* {b - 62},780* {a - 62},780*"
        with t.recorte(tira):
            t.mancha(TUDO, c, grad=("reto", 0, 0, 0, 720, [(0, escurecer(c, 0.45)), (0.5, clarear(c, 0.42)), (1, escurecer(c, 0.25))]))
            for _ in range(26):
                x, y, h = g.uniform(x0 - 80, x1 + 80), g.uniform(-200, 700), g.uniform(120, 420)
                t.traco(f"{x + h * 0.074},{y} {x - h * 0.074},{y + h}", g.uniform(1.5, 6), (255, 255, 255), afina=(0, 0), opac=g.uniform(0.12, 0.45))
        if i:
            t.traco(f"{x0 + 62},-60 {x0 - 62},780", 11, LINHA, afina=(1, 1))
            t.traco(f"{x0 + 62},-60 {x0 - 62},780", 4.5, (255, 255, 255), afina=(1, 1))
    raio(t, -50, 360, 1330, 336, 20, semente=12, galhos=10, tremor=0.045)
    for i, nome in enumerate(AMIGOS):
        x = i * 256 + 128
        _cabeca(t, nome, x + 28 + (6 if i == 0 else 0), 142, 208, 232, "determinado")
        _cabeca(t, nome + "_mutante", x - 26 + (20 if i == 0 else 0), 552, 226, 250, "determinado")
        luz(t, x, 354, 130, (236, 252, 255), 0.9)
        with t.em(x, 354, esc=0.47):
            c = Tela(-170, -170, 190, 170, escala=t.k)
            relogio(c, nome, aberta=True, tampa=False, pulseira=(0, 0))
            c.contorno_geral(3)
            c.contorno_geral(9, (255, 255, 255))
        t.carimbar(c, *t._pt(x - 170 * 0.47, 354 - 170 * 0.47))
    for i, nome in enumerate(AMIGOS):
        placa(t, ELENCO[nome].nome, i * 256 + 78 + (28 if i == 0 else 0), 688, escurecer(ELENCO[nome].cor, 0.30), 22)


def placa(t, txt, cx, cy, c, tam=22):
    """Plaquinha com o nome."""
    w, h = largura_texto(txt, tam) / 2 + tam * 0.6, tam * 0.80
    t.forma(ret(cx - w, cy - h, cx + w, cy + h, h * 0.7), c, linha=3.0, sombra=0)
    t.pintar(t.m_texto(txt, cx, cy + 0.5, tam), (255, 255, 255))


def equipe(t):
    riscos(t, AZUL, 5, 1.6, 640, 400)
    luz(t, 640, 400, 520, CIANO, 0.55)
    morro = "-60,660* 200,628 640,606 1080,628 1340,660* 1340,790* -60,790*"
    t.mancha(morro, (16, 26, 76), grad=("reto", 0, 606, 0, 720, [(0, (30, 60, 150)), (1, (10, 14, 50))]))
    t.traco("-60,660 200,628 640,606 1080,628 1340,660", 4, CIANO, afina=(1, 1))
    for nome, x, y, e in (("rafa_pro_rei", 156, 690, 0.66), ("samu_gamer", 392, 694, 0.70), ("lcjunior2", 890, 694, 0.70), ("leo", 1120, 690, 0.66), ("danicraft2000", 640, 712, 0.77)):
        cola(t, nome + "_mutante", x, y, e, cara="determinado", aura=CIANO, pulso=True)
    with t.em(0, -14, esc=0.86, centro=(640, 20)):
        logo(t)


# --------------------------------------------------- parte 4: minis e robôs do mal
def invasao_dos_minis(t):
    roxo = ((96, 84, 176), 0.80)
    lugar(t, "laboratorio", lambda q: fundo(q, TUDO, [(20, 14, 60), (70, 40, 140)], 0, 500), dx=-47, dy=-118, esc=2.4, centro=(687, 420), tom=roxo)
    # portão aberto, com a luz verde saindo
    def lab(x, y):
        return 687 + (x - 687) * 2.4 - 47, 420 + (y - 420) * 2.4 - 118
    q = [lab(*p) for p in ((602, 335), (768, 341), (774, 474), (600, 466))]
    porta = " ".join(f"{x},{y}*" for x, y in q)
    t.mancha(porta, (120, 255, 170), grad=("reto", 0, q[0][1], 0, q[3][1], [(0, (14, 60, 50)), (0.45, (50, 210, 120)), (1, (226, 255, 220))]))
    with t.recorte(porta):
        for x in range(430, 860, 44):
            t.mancha(f"{x},{q[0][1]}* {x + 14},{q[0][1]}* {x + 40 + (x - 640) * 0.2},{q[3][1] + 20}* {x - 20 + (x - 640) * 0.2},{q[3][1] + 20}*", (236, 255, 226), 0.20)
    t.traco(porta, 7, (24, 20, 48), afina=None, fechado=True)
    t.pintar(t.m_forma(f"{q[3][0]},{q[3][1]}* {q[2][0]},{q[2][1]}* 1240,790* 60,790*").desfoca(16 * t.k), (120, 255, 170), 0.55, "tela")
    luz(t, 640, 330, 420, (120, 255, 170), 0.55)
    g, cores = np.random.default_rng(4), list(CORES_MINI.values())
    k = 0
    for y, esc, xs in ((452, 0.50, (512, 574, 640, 706, 768)), (528, 0.80, (400, 500, 602, 704, 806, 900)), (618, 1.16, (238, 396, 534, 684, 834))):
        for x in xs:
            with t.em(x + g.uniform(-8, 8), y + g.uniform(-16, 8), rot=g.uniform(-9, 9), esc=esc, espelha=g.random() < 0.4):
                mini(t, cores[k % len(cores)])
            k += 3
    cola(t, "amongo", 1080, 690, 1.12, cara="gargalhada", aura=(120, 255, 170))
    for x, rot, m in ((60, -8, False), (300, 6, True), (560, -5, False), (800, 7, True)):
        with t.em(x + 40, 772 + g.uniform(-14, 10), rot=rot, esc=1.72, espelha=m):
            mini(t, cores[k % len(cores)])
        k += 3


def _laser(t, x0, y0, x1, y1, w=7.0):
    m = t.m_traco(f"{x0},{y0} {x1},{y1}", w, afina=(0.7, 1))
    t.pintar(m.engorda(w * 1.2 * t.k).desfoca(w * 1.6 * t.k), (255, 40, 40), 0.9, "tela")
    t.pintar(m, (255, 60, 50))
    t.pintar(t.m_traco(f"{x0},{y0} {x1},{y1}", w * 0.4, afina=(0.7, 1)), (255, 244, 220))


def robos_na_cidade(t):
    def ceu(q):
        fundo(q, TUDO, [(52, 14, 66), (176, 40, 74), (255, 150, 84)], -20, 470)
        luz(q, 700, 420, 640, (255, 190, 110), 0.55)
        for x, y, esc in ((160, 110, 1.5), (560, 60, 1.7), (1080, 130, 1.6)):
            with q.em(x, y, esc=esc):
                cam = Cam([])
                for b in ((-90, 0, 70, 22), (-20, -14, 80, 32), (60, 0, 84, 24), (10, 10, 130, 16)):
                    cam = cam + elipse(*b)
                m = q.m_forma(cam)
                q.pintar(m, (60, 18, 62), 0.92)
                q.pintar(m.menos(m.desloca(0, -6 * q.k)), (255, 130, 90), 0.7)
    lugar(t, "cidade", ceu, tom=((206, 104, 128), 0.80))
    fumaca(t, 196, 250, 46, 270, (72, 40, 66), 3)
    fumaca(t, 930, 300, 54, 330, (72, 40, 66), 5)
    explosao(t, 206, 262, 58, 4)
    explosao(t, 936, 318, 66, 9)
    for x, y, esc, tom in ((1136, 676, 1.02, 0.55), (446, 670, 0.90, 0.55)):
        c = Tela(*t.caixa, escala=t.esc)
        with c.em(x, y, esc=esc, espelha=x > 640):
            robo(c)
        c.contorno_geral(1.2)
        noite(c, (226, 130, 150), tom)
        t.mancha(elipse(x, y, 110 * esc, 13 * esc), (30, 6, 30), 0.5, macio=3)
        t.carimbar(c, 0, 0)
        luz(t, x, y - 305 * esc, 90 * esc, (255, 60, 50), 0.6)
    t.mancha(elipse(770, 712, 190, 20), (30, 6, 30), 0.55, macio=4)
    c = Tela(*t.caixa, escala=t.esc)
    with c.em(770, 712, esc=1.62):
        robo(c)
    c.contorno_geral(1.4)
    t.carimbar(c, 0, 0)
    for x in (722, 818):
        luz(t, x, 222, 120, (255, 60, 50), 0.62)
    for x in (724, 816):
        _laser(t, x, 224, 392 + (x - 724) * 0.35, 676)
    explosao(t, 408, 680, 62, 2)
    cola(t, "chalao", 176, 702, 0.56, cara="assustado")


def cinco_relogios(t):
    """Os 5 punhos juntos, vistos de cima, com os relógios ligados."""
    riscos(t, AZUL, 33, 1.6, 640, 356)
    luz(t, 640, 356, 560, CIANO, 0.7)
    lista = [(72 * i, nome) for i, nome in enumerate(("danicraft2000", "samu_gamer", "lcjunior2", "leo", "rafa_pro_rei"))]
    onde = {}
    for rot, nome in sorted(lista, key=lambda a: -abs(180 - a[0]) if a[0] else 1):
        a = math.radians(rot)
        onde[rot] = 640 - 268 * math.sin(a), 356 + 226 * math.cos(a)
    for rot, nome in sorted(lista, key=lambda a: abs(a[0] - 180), reverse=False):
        _braco(t, nome, *onde[rot], rot, 0.62, comp=1200)
    explosao(t, 640, 356, 74, 5, ((255, 255, 255), (170, 240, 255), (60, 170, 255)))
    for i, (x, y) in enumerate(onde.values()):
        raio(t, 640, 356, x, y, 6.5, semente=70 + i, galhos=2, tremor=0.16)
        luz(t, x, y, 100, CIANO, 0.55)
    luz(t, 640, 356, 200, (255, 255, 255), 0.9)


# ----------------------------------------------- parte 5: os vilões e a batalha
def olhos_dos_viloes(t):
    """O efeito de escurecer: os olhos dos 7 vilões, com a luz caindo de cima para baixo."""
    t.mancha(TUDO, (8, 5, 18))
    nomes = ("amongo", "dona_iguilda", "prefeito_fake", "xerife_mal", "saulo", "saule", "dona_iguilda_robo")
    luzes = (1, 1, 1, 0.88, 0.72, 0.56, 0.40)
    alt, tomba = 93.0, 44
    g = np.random.default_rng(2)
    for i, (nome, forte) in enumerate(zip(nomes, luzes)):
        c = ELENCO[nome].cor
        y = -22 + i * (alt + 7.6)
        faixa = f"-80,{y + tomba + 5}* 1360,{y - 5}* 1360,{y + alt - 5}* -80,{y + alt + tomba + 5}*"
        x, yo, w, h = _olhos(nome)
        e = min(alt * 0.86 / h, 380 / w) if nome not in ("saulo", "saule") else alt * 0.92 / h
        cx = (850, 420)[i % 2]
        cy = y + alt / 2 + tomba * (1 - (cx + 80) / 1440)
        with t.recorte(faixa):
            t.mancha(faixa, c, grad=("reto", 0, 0, 1280, 0, [(0, escurecer(c, 0.5)), (cx / 1280, clarear(c, 0.12)), (1, escurecer(c, 0.5))]))
            for _ in range(16):
                x0, yy, comp = g.uniform(-200, 1200), y + g.uniform(0, alt + tomba), g.uniform(120, 460)
                t.traco(f"{x0},{yy} {x0 + comp},{yy - comp * tomba / 1440}", g.uniform(1.2, 4.6), (255, 255, 255), afina=(0, 0), opac=g.uniform(0.12, 0.42))
            with t.em(cx - x, cy - yo, esc=e, centro=(x, yo), rot=-1.6):
                ELENCO[nome].desenho(t, "frente", "mal")
            nx, anc = (90, "l") if cx > 640 else (1190, "r")
            ny = y + alt / 2 + tomba * (1 - (nx + 80) / 1440)
            m = t.m_texto(ELENCO[nome].nome, nx, ny, 46, ancora=anc + "m")
            t.pintar(m.engorda(4.4 * t.k), LINHA)
            t.pintar(m, (255, 255, 255))
            if forte < 1:
                t.mancha(faixa, (0, 0, 0), 1 - forte)


def batalha(t):
    riscos(t, AZUL, 21, 1.4, 640, 330)
    with t.recorte("716,-60* 1340,-60* 1340,780* 552,780*"):
        riscos(t, VERMELHO, 22, 1.4, 640, 330)
    luz(t, 640, 330, 560, (255, 255, 255), 0.55)
    # quem está mais longe entra primeiro
    for nome, x, y, e, rot in (("leo", 470, 268, 0.54, 14), ("rafa_pro_rei", 250, 330, 0.62, 12), ("lcjunior2", 92, 520, 0.66, 8)):
        cola(t, nome + "_mutante", x, y, e, cara="grito", rot=rot, sombra=0, aura=CIANO, pulso=True)
    for nome, x, y, e, rot, m, cara in (("dona_iguilda_robo", 1010, 318, 0.46, -6, False, "gargalhada"), ("saulo", 806, 262, 0.36, -14, True, "bravo"), ("saule", 1210, 470, 0.42, -8, False, "mal"),
                                        ("prefeito_fake", 1130, 690, 0.52, -6, False, "bravo"), ("xerife_mal", 962, 560, 0.42, -10, False, "bravo")):
        cola(t, nome, x, y, e, cara=cara, rot=rot, espelha=m, sombra=0, aura=VERMELHO_LUZ)
    explosao(t, 640, 352, 150, 7, ((255, 255, 255), (170, 240, 255), (255, 214, 70)))
    for s in range(7):
        a = s * 0.9 + 0.3
        raio(t, 640, 352, 640 + 330 * math.cos(a), 352 + 250 * math.sin(a), 5.5, CIANO if math.cos(a) < 0 else (255, 120, 110), semente=50 + s, galhos=2)
    cola(t, "samu_gamer_mutante", 236, 716, 0.92, cara="grito", rot=9, sombra=0, aura=CIANO, pulso=True)
    cola(t, "danicraft2000_mutante", 462, 668, 1.06, cara="grito", rot=15, sombra=0, aura=CIANO, pulso=True)
    cola(t, "amongo", 838, 700, 1.06, cara="bravo", rot=-12, espelha=True, sombra=0, aura=VERMELHO_LUZ)


def _jato(t, x0, y0, x1, y1, w0, w1, c):
    """Raio grosso de energia, abrindo de w0 até w1."""
    def m(k):
        return t.m_traco(f"{x0},{y0} {x1},{y1}", 1, None, perfil=(w0 * k, w1 * k))
    g = (w0 + w1) / 2 * t.k
    t.pintar(m(1).engorda(0.25 * g).desfoca(0.35 * g), c, 0.75, "tela")
    t.pintar(m(1).desfoca(0.05 * g), c, 0.95)
    t.pintar(m(0.62).desfoca(0.05 * g), clarear(c, 0.62), 0.95)
    t.pintar(m(0.34).desfoca(0.04 * g), (255, 255, 255))


def golpe_final(t):
    """A energia dos 5 relógios vira um raio só."""
    encontro, alvo = (630, 356), (1000, 262)
    riscos(t, AZUL, 41, 1.5, *alvo)
    with t.recorte("900,-60* 1340,-60* 1340,780* 1050,780*"):
        riscos(t, VERMELHO, 42, 1.4, *alvo)
    luz(t, *alvo, 560, (255, 255, 255), 0.7)
    c = Tela(*t.caixa, escala=t.esc)
    with c.em(1146, 480, esc=0.80, rot=20):
        robo(c)
    c.contorno_geral(1.4)
    t.carimbar(c, 0, 0)
    explosao(t, *alvo, 220, 11, ((255, 255, 255), (170, 240, 255), (255, 214, 70)))
    for nome, x, y, e, rot in (("saulo", 790, 186, 0.36, -48), ("dona_iguilda_robo", 1128, 196, 0.42, 22), ("saule", 880, 690, 0.40, -64), ("xerife_mal", 742, 600, 0.42, -30), ("prefeito_fake", 1100, 724, 0.50, 40)):
        cola(t, nome, x, y, e, cara="derrotado", rot=rot, sombra=0, aura=VERMELHO_LUZ)
    g, cores = np.random.default_rng(3), list(CORES_MINI.values())
    for i, (x, y) in enumerate(((880, 60), (1010, 52), (1240, 96), (1246, 640), (986, 580))):
        with t.em(x, y, rot=g.uniform(-160, 160), esc=0.46):
            mini(t, cores[i])
    _jato(t, *encontro, *alvo, 84, 170, CIANO)
    cola(t, "amongo", 1014, 416, 0.88, cara="derrotado", rot=24, sombra=0, aura=(255, 255, 255))
    for i in range(4):
        raio(t, *encontro, alvo[0] - 60 + 50 * i, alvo[1] - 130 + 80 * i, 6, semente=80 + i, galhos=3, tremor=0.2)
    # cada herói entra com o raio do seu relógio: os de trás primeiro
    for nome, x, y, e in (("lcjunior2", 74, 500, 0.62), ("leo", 246, 456, 0.62), ("rafa_pro_rei", 420, 474, 0.62), ("samu_gamer", 146, 722, 0.84), ("danicraft2000", 396, 730, 0.94)):
        x, y = cola(t, nome + "_mutante", x, y, e, cara="grito", rot=6, sombra=0, aura=CIANO, pulso=True)
        _jato(t, x, y, *encontro, 9, 26, clarear(ELENCO[nome].cor, 0.25))
        luz(t, x, y, 64, (236, 252, 255), 0.95)
    luz(t, *encontro, 200, (236, 252, 255), 0.95)


# ------------------------------------------------------- parte 6: o encerramento
def _cidade_longe(t, base, c, semente, luzes=True, x0=-40, x1=1320, alto=1.0):
    g = np.random.default_rng(semente)
    x = x0
    while x < x1:
        w, h = g.uniform(34, 78), g.uniform(46, 150) * alto
        t.mancha(ret(x, base - h, x + w, base + 80), c)
        if g.random() < 0.3:
            t.mancha(f"{x},{base - h}* {x + w / 2},{base - h - w * 0.5}* {x + w},{base - h}*", c)
        if luzes:
            for j in range(int(h // 17)):
                for i in range(int(w // 13)):
                    if g.random() < 0.45:
                        t.mancha(ret(x + 5 + i * 12.6, base - h + 8 + j * 16, x + 11 + i * 12.6, base - h + 16 + j * 16, 1), (255, 226, 130), 0.9)
        x += w + g.uniform(-6, 8)


def por_do_sol(t):
    fundo(t, TUDO, [(66, 58, 160), (214, 96, 146), (255, 170, 108), (255, 232, 160)], -20, 500)
    luz(t, 640, 330, 620, (255, 226, 150), 0.75)
    t.mancha(elipse(640, 312, 116), (255, 250, 214), grad=("redondo", 640, 300, 10, 118, [(0, (255, 255, 244)), (0.7, (255, 246, 190)), (1, (255, 226, 130))]))
    for x, y, esc in ((190, 150, 1.5), (1070, 110, 1.7), (470, 86, 1.0), (930, 246, 0.9), (330, 280, 0.8)):  # o resto da tempestade indo embora
        with t.em(x, y, esc=esc):
            cam = Cam([])
            for b in ((-90, 0, 66, 15), (-20, -11, 80, 22), (60, 0, 84, 16), (10, 8, 130, 11)):
                cam = cam + elipse(*b)
            m = t.m_forma(cam)
            t.pintar(m, (130, 84, 176), 0.72)
            t.pintar(m.menos(m.desloca(0, -4.4 * t.k)).desfoca(0.5 * t.k), (255, 214, 160), 0.9)
    _cidade_longe(t, 486, (196, 92, 122), 5, False, alto=1.1)
    _cidade_longe(t, 512, (128, 54, 112), 9, True, alto=0.9)
    morro = "-60,560* 160,528 420,508 640,502 860,508 1120,528 1340,560* 1340,790* -60,790*"
    t.mancha(morro, (60, 34, 90), grad=("reto", 0, 502, 0, 720, [(0, (110, 58, 112)), (1, (40, 22, 74))]))
    t.traco("-60,560 160,528 420,508 640,502 860,508 1120,528 1340,560", 4.5, (255, 220, 150), afina=(1, 1))
    g = np.random.default_rng(8)
    for _ in range(90):
        x, y = g.uniform(-40, 1320), g.uniform(560, 720)
        t.traco(f"{x},{y} {x + g.uniform(-5, 5)},{y - g.uniform(10, 24)}", 3, (150, 84, 130), afina=(1, 0.1), opac=0.7)
    for nome, x, y in (("rafa_pro_rei", 196, 678), ("samu_gamer", 412, 686), ("danicraft2000", 640, 690), ("lcjunior2", 866, 686), ("leo", 1084, 678)):
        cola(t, nome + "_mutante", x, y, 0.74, "costas", tom=((206, 140, 170), 0.62), sombra=1.6, aura=(255, 206, 130), pulso=True)


PAPEIS = (("CRIADO POR", "DANICRAFT2000"), ("HISTÓRIA E PERSONAGENS", "(NOME AQUI)"), ("NARRAÇÃO E VOZES", "(NOMES AQUI)"), ("MÚSICA", "(NOME AQUI)"), ("AGRADECIMENTOS", "(NOMES AQUI)"))


def creditos(t):
    fundo(t, TUDO, [(10, 12, 48), (30, 44, 124), (76, 120, 214)], 0, 640)
    estrelas(t, 150, 5)
    for i, (y, o) in enumerate(((150, 0.30), (210, 0.24), (268, 0.16))):  # restinho da tempestade, virando aurora
        t.pintar(t.m_traco(f"-80,{y + 60} 240,{y - 20} 620,{y + 40} 980,{y - 40} 1380,{y + 30}", 56 - i * 10).desfoca(24 * t.k), CIANO, o, "tela")
    _cidade_longe(t, 610, (26, 34, 96), 12, True, alto=1.0)
    t.mancha("-60,604* 1340,604* 1340,790* -60,790*", (18, 22, 66), grad=("reto", 0, 604, 0, 720, [(0, (34, 44, 116)), (1, (12, 14, 46))]))
    t.traco("-60,604 1340,604", 4, CIANO, afina=(1, 1))
    for i, nome in enumerate(("leo", "lcjunior2", "rafa_pro_rei", "samu_gamer", "danicraft2000")):
        cola(t, nome + "_mutante", 92 + i * 136, 672 - (10 if i % 2 else 0), 0.50, "lado", sombra=1.4, espelha=nome in VIRADOS)
    for (x, y), cena in zip(((52, 52), (372, 176)), (familia_1995, batalha)):  # cenas da série passando
        t.mancha(ret(x - 6, y, x + 314, y + 192, 10), (4, 6, 26), 0.6, macio=8)
        foto = Tela(0, 0, 1280, 720, escala=t.k * 0.24)
        cena(foto)
        t.carimbar(foto, *t._pt(x, y))
        for w, c in ((13, LINHA), (8, (255, 255, 255))):
            t.traco(ret(x, y, x + 307.2, y + 172.8, 4), w, c, afina=None, fechado=True)
    t.mancha(ret(742, 30, 1246, 580, 22), (8, 10, 40), 0.55)
    titulo_ = t.m_texto("CRÉDITOS FINAIS", 994, 76, 48)
    t.pintar(titulo_.engorda(5 * t.k), LINHA)
    t.pintar(titulo_, (255, 214, 60), grad=("reto", 0, 54, 0, 98, [(0, (255, 246, 170)), (1, (255, 160, 40))]))
    for i, (papel, nome) in enumerate(PAPEIS):
        y = 140 + i * 88
        t.pintar(t.m_texto(papel, 994, y, 21, espaco=1.5), (130, 226, 255))
        t.pintar(t.m_texto(nome, 994, y + 32, 35), (255, 255, 255), 1.0 if i == 0 else 0.62)


VIRADOS = ("rafa_pro_rei_mutante",)


# ---------------------------------------------------------------- a lista inteira
@dataclass(frozen=True)
class Quadro:
    pinta: Callable
    t0: float  # segundo da música em que começa
    parte: int
    titulo: str
    texto: tuple  # duas linhas


PARTES = (("A FAMÍLIA EM 1995", (232, 122, 40)), ("A TEMPESTADE AZUL", (24, 112, 226)), ("OS 5 AMIGOS FORMADOS", (122, 44, 224)),
          ("MINIS E ROBÔS DO MAL", (20, 140, 84)), ("BATALHA CONTRA OS VILÕES", (206, 30, 56)), ("ENCERRAMENTO", (62, 72, 170)))
FIM = 139.0
QUADROS = (
    Quadro(familia_1995, 0.0, 1, "A FAMÍLIA EM 1995", ("Cara de fita de vídeo antiga. A narração começa.", "O laboratório já aparece bem longe, na janela.")),
    Quadro(ceu_estranho, 7.1, 1, "O CÉU FICA ESTRANHO", ("A TV sai do ar e a janela fica azul.", "A família se assusta.")),
    Quadro(laboratorio_ligado, 14.3, 2, "O LABORATÓRIO LIGA A MÁQUINA", ("O feixe sobe e abre um buraco no céu.", "O Amongo dá a gargalhada do mal.")),
    Quadro(tempestade_na_cidade, 21.4, 2, "A TEMPESTADE AZUL", ("Os raios caem na Cidade e acertam", "o relógio digital de cada amigo.")),
    Quadro(nasce_o_relogio, 25.0, 2, "NASCE O RELÓGIO DE PODER", ("O raio azul entra no relógio e ele muda.", "A tampa abre e mostra o bicho do herói.")),
    Quadro(transformacao, 27.8, 3, "A TRANSFORMAÇÃO", ("Um de cada vez, na batida: aperta o relógio,", "o raio brilha e ele vira o mutante.")),
    Quadro(equipe, 41.4, 3, "OS 5 AMIGOS + O LOGO", ("Pose de equipe com tudo.", "O logo entra com um estouro de luz.")),
    Quadro(invasao_dos_minis, 47.8, 4, "INVASÃO DOS MINIS", ("O portão abre e os minis saem correndo.", "O Amongo dá as ordens.")),
    Quadro(robos_na_cidade, 60.7, 4, "ROBÔS DO MAL NA CIDADE", ("Os robôs atacam com laser.", "O Chalão corre para salvar o hotel.")),
    Quadro(cinco_relogios, 71.5, 4, "OS 5 RELÓGIOS JUNTOS", ("Os amigos juntam os punhos", "e ligam os 5 relógios ao mesmo tempo.")),
    Quadro(olhos_dos_viloes, 80.0, 5, "OS VILÕES + ESCURECER", ("Os 7 vilões aparecem. Em 1:24 entra o efeito", "de escurecer (1:31 na sua gravação).")),
    Quadro(batalha, 85.7, 5, "A BATALHA", ("Heróis contra vilões,", "com raios e explosões.")),
    Quadro(golpe_final, 97.2, 5, "O GOLPE FINAL", ("A energia dos 5 relógios vira um raio só", "e os vilões voam longe. O logo volta.")),
    Quadro(por_do_sol, 109.2, 6, "O CÉU ABRE", ("A música acalma. Os 5 amigos olham", "a Cidade salva, no pôr do sol.")),
    Quadro(creditos, 120.6, 6, "CRÉDITOS FINAIS", ("Os amigos caminham e os nomes sobem,", "até a música acabar.")),
)


def quadro(i, largura=1920, reforco=2):
    """Pinta o quadro i (de 0 a 14), já cortado em 16:9."""
    esc = largura / 1280
    t = Tela(-FOLGA, -FOLGA, 1280 + FOLGA, 720 + FOLGA, escala=esc * reforco)
    QUADROS[i].pinta(t)
    m = round(FOLGA * esc)
    return t.imagem(reforco).convert("RGB").crop((m, m, m + largura, m + round(720 * esc)))
