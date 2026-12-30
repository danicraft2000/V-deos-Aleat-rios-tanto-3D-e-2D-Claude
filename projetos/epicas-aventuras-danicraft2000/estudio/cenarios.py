"""Cenários da série: Laboratório e Cidade.

As coordenadas são as mesmas dos desenhos originais (1280 x 720). Cada prédio está
no mesmo lugar, com o mesmo formato torto; o que entrou de novo foi acabamento:
janelas, portas, neve com espessura, sombra de um prédio no outro, céu e chão.
"""
import random

import numpy as np

from .comum import *  # noqa: F401,F403
from .curvas import Cam
from .motor import tom_sombra

TRACO = (36, 28, 58)  # linha dos cenários: azul-escuro, para o personagem (linha quase preta) saltar na frente
LUZ_JANELA = (255, 214, 92)
VIDRO = (126, 208, 246)


# ------------------------------------------------------------- ajudantes gerais
class Parede:
    """Parede torta. Recebe os 4 cantos e deixa trabalhar em medidas retas:
    p(x, y) devolve onde cai o ponto que está x para a direita e y para baixo."""

    def __init__(self, a, b, c, d):  # cima-esq, cima-dir, baixo-dir, baixo-esq
        self.q = [np.array(v, float) for v in (a, b, c, d)]
        a, b, c, d = self.q
        self.larg = (np.hypot(*(b - a)) + np.hypot(*(c - d))) / 2
        self.alt = (np.hypot(*(d - a)) + np.hypot(*(c - b))) / 2

    def p(self, x, y):
        u, v = x / self.larg, y / self.alt
        a, b, c, d = self.q
        return (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v

    def via(self, *pts, fim=""):
        """Caminho por pontos da parede. Cada ponto pode levar '*' ou '~raio' no 3º valor."""
        out = []
        for pt in pts:
            x, y = self.p(pt[0], pt[1])
            out.append(f"{x:.2f},{y:.2f}{pt[2] if len(pt) > 2 else fim}")
        return " ".join(out)

    def ret(self, x, y, w, h, r=0.0):
        return self.via((x, y), (x + w, y), (x + w, y + h), (x, y + h), fim=f"~{r}" if r else "*")


def fundo(t, cam, cores, y0, y1, **kw):
    """Área pintada com degradê de cima para baixo."""
    n = len(cores) - 1
    t.mancha(cam, cores[0], grad=("reto", 0, y0, 0, y1, [(i / n, c) for i, c in enumerate(cores)]), **kw)


def fofo(t, bolas, c, linha=0.0, sombra=7.0, corte=None, tom=None, luz=0.0, opac=1.0, grad=None):
    """Forma fofinha feita de bolas: nuvem, copa de árvore, moita, fumaça."""
    cam = Cam([])
    for b in bolas:
        cam = cam + elipse(*b)
    k = t.k
    m = t.m_forma(cam)
    if corte is not None:
        m = m.e(t.m_forma(corte))
    if linha:
        t.pintar(m.engorda(linha * k), t.cor_linha)
    t.pintar(m, c, opac, grad=grad)
    if sombra:
        s = m.menos(m.desloca(-sombra * 0.55 * k, -sombra * k)).desfoca(0.3 * k)
        t.pintar(s, tom or tom_sombra(c), 0.9 * opac, "mult")
    if luz:
        d = m.engorda(-luz * 0.7 * k)
        t.pintar(d.menos(d.desloca(luz * 0.6 * k, luz * 0.8 * k)).desfoca(0.3 * k), (255, 255, 255), 0.45 * opac)
    return m


def nuvem(t, x, y, esc=1.0, opac=1.0, tipo=0):
    formas = [
        [(-62, -12, 34, 22), (-28, -32, 36, 34), (18, -44, 44, 42), (58, -22, 36, 30), (92, -8, 28, 16), (0, -10, 80, 18)],
        [(-50, -10, 34, 18), (-14, -28, 34, 32), (28, -20, 36, 26), (62, -8, 26, 14), (6, -8, 60, 14)],
        [(-80, -8, 30, 14), (-44, -24, 36, 28), (4, -36, 40, 38), (46, -28, 34, 32), (84, -14, 34, 20), (116, -6, 24, 10), (14, -8, 100, 14)],
    ]
    with t.em(x, y, esc=esc):
        fofo(t, formas[tipo], (255, 255, 255), sombra=9, corte="-200,-120* 200,-120* 200,2* -200,2*",
             tom=(196, 226, 250), opac=opac)


def sol(t, x, y, r):
    for raio, o in ((r * 5.2, 0.35), (r * 2.4, 0.45)):
        t.pintar(t.m_forma(elipse(x, y, raio)), (255, 255, 255), o, "tela",
                 grad=("redondo", x, y, r * 0.6, raio, [(0, (255, 246, 190, 1)), (0.5, (255, 246, 190, 0.35)), (1, (255, 246, 190, 0))]))
    t.mancha(elipse(x, y, r), (255, 236, 130),
             grad=("redondo", x - r * 0.25, y - r * 0.3, 0, r * 1.25, [(0, (255, 255, 226)), (0.7, (255, 232, 116)), (1, (255, 206, 72))]))


def clarao(t, x, y, r, c, opac=0.6):
    """Luz que vaza de uma lâmpada ou janela."""
    t.pintar(t.m_forma(elipse(x, y, r)), c, opac, "tela",
             grad=("redondo", x, y, 0, r, [(0, alfa(c, 1)), (0.35, alfa(c, 0.5)), (1, alfa(c, 0))]))


def janela(t, f, x, y, w, h, acesa=False, vidro=VIDRO, linha=2.0, grade=(1, 1), moldura=None, peitoril=None, cortina=None, r=1.5):
    """Janela com vidro, reflexo, divisórias, moldura e peitoril, seguindo a parede torta."""
    if moldura:
        t.forma(f.ret(x - 4, y - 4, w + 8, h + 8, r + 1), moldura, linha=linha, sombra=2, vivo=0.1)
    c = LUZ_JANELA if acesa else vidro
    a, b = f.p(x, y), f.p(x + w * 0.4, y + h)
    cores = [(0, clarear(c, 0.45)), (0.55, c), (1, (255, 164, 58) if acesa else escurecer(c, 0.22))]
    with t.peca(f.ret(x, y, w, h, r), c, linha=linha, sombra=0, vivo=0.1, grad=("reto", *a, *b, cores)):
        if cortina:
            t.mancha(f.via((x - 1, y - 1, "*"), (x + w * 0.42, y - 1, "*"), (x + w * 0.30, y + h * 0.5), (x + w * 0.10, y + h * 0.86), (x - 1, y + h * 0.9, "*")), cortina)
            t.mancha(f.via((x + w + 1, y - 1, "*"), (x + w * 0.58, y - 1, "*"), (x + w * 0.70, y + h * 0.5), (x + w * 0.90, y + h * 0.86), (x + w + 1, y + h * 0.9, "*")), cortina)
        t.mancha(f.via((x + w * .50, y - 2), (x + w * .78, y - 2), (x + w * .30, y + h + 2), (x + w * .02, y + h + 2), fim="*"), (255, 255, 255), 0.30 if acesa else 0.42)
        t.mancha(f.via((x + w * .90, y - 2), (x + w * 1.0, y - 2), (x + w * .52, y + h + 2), (x + w * .42, y + h + 2), fim="*"), (255, 255, 255), 0.26 if acesa else 0.36)
        t.mancha(ler(f.ret(x - 9, y - 9, w + 18, h + 18)) + f.ret(x + 3.4, y + 4.0, w + 20, h + 20), (70, 60, 130), 0.42, regra=1, macio=0.2)
        nx, ny = grade
        for i in range(1, nx):
            t.traco(f.via((x + w * i / nx, y - 1), (x + w * i / nx, y + h + 1)), linha, afina=(1, 1))
        for i in range(1, ny):
            t.traco(f.via((x - 1, y + h * i / ny), (x + w + 1, y + h * i / ny)), linha, afina=(1, 1))
    if peitoril:
        t.forma(f.ret(x - 6, y + h + (4 if moldura else 1), w + 12, 6, 1.5), peitoril, linha=linha, sombra=1.6, vivo=0.1)


def rebites(t, pts, r=2.0, c=(44, 42, 66)):
    for x, y in pts:
        t.mancha(elipse(x, y, r), c)
        t.mancha(elipse(x - r * 0.3, y - r * 0.35, r * 0.42), (236, 240, 255), 0.9)


def neve_no_teto(t, x0, y0, x1, y1, esp=8.0, n=5, semente=1, linha=2.4):
    """Almofada de neve em cima de um telhado, com pinguinhos na beirada."""
    rd = random.Random(semente)
    pts = [f"{x0 - 4},{y0 + 2}~3"]
    for i in range(n + 1):
        f = i / n
        inch = 0.55 + 0.45 * np.sin(np.pi * min(1, max(0, 0.06 + 0.88 * f)))
        pts.append(f"{x0 + (x1 - x0) * (0.02 + 0.96 * f):.1f},{y0 + (y1 - y0) * f - esp * inch * rd.uniform(0.85, 1.15):.1f}")
    pts.append(f"{x1 + 4},{y1 + 2}~3")
    for i in range(2 * n, -1, -1):
        f = i / (2 * n)
        fundo_ = rd.uniform(0.75, 1.35) * esp if i % 2 else esp * 0.35
        pts.append(f"{x0 + (x1 - x0) * f:.1f},{y0 + (y1 - y0) * f + fundo_:.1f}")
    with t.peca(" ".join(pts), (250, 253, 255), linha=linha, sombra=esp * 0.42, tom=(186, 206, 240), grad=False):
        pass


def pinheiro(t, x, y, esc=1.0, c=(38, 148, 98), neve=True, linha=2.4):
    """Pinheiro em três andares. (x, y) é o pé do tronco."""
    with t.em(x, y, esc=esc):
        lw = linha / esc
        t.forma("-7,-20* 7,-20* 9,2* -9,2*", (126, 78, 46), linha=lw, sombra=4)
        for cy, w, h in ((-12, 42, 50), (-44, 34, 46), (-76, 25, 46)):
            cam = (f"0,{cy - h}~3 {w * .40},{cy - h * .44} {w},{cy}~5 {w * .55},{cy + 6} 0,{cy + 8} {-w * .55},{cy + 6} {-w},{cy}~5 {-w * .40},{cy - h * .44}")
            with t.peca(cam, c, linha=lw, sombra=w * 0.26):
                if neve:
                    t.mancha(f"0,{cy - h - 8}* {w * .62},{cy - h * .30}* {w * .44},{cy - h * .26} {w * .30},{cy - h * .46} {w * .12},{cy - h * .24}"
                             f" {-w * .06},{cy - h * .44} {-w * .26},{cy - h * .22} {-w * .40},{cy - h * .42} {-w * .66},{cy - h * .20}*", (250, 253, 255))


def moita(t, x, y, esc=1.0, c=(64, 176, 84), linha=2.4):
    with t.em(x, y, esc=esc):
        fofo(t, [(-24, -10, 18, 16), (0, -18, 22, 22), (24, -10, 18, 15)], c, linha=linha / esc, sombra=7, luz=4,
             corte="-60,-60* 60,-60* 60,2* -60,2*")


def tufos(t, pts, c, w=2.2, esc=1.0):
    """Tufinhos de grama."""
    for x, y in pts:
        for dx, a in ((-5, -4), (0, 0), (5, 4)):
            t.traco(f"{x + dx * esc},{y} {x + (dx + a * .4) * esc},{y - 5 * esc} {x + (dx + a) * esc},{y - (11 if a == 0 else 8) * esc}", w, c, afina=(1, 0.15))


def pedra(t, x, y, esc=1.0, c=(150, 158, 178), linha=2.2):
    with t.em(x, y, esc=esc):
        with t.peca("-22,0~3 -18,-12 -6,-19 8,-17 19,-9 24,0~3 0,4", c, linha=linha / esc, sombra=6):
            t.traco("-12,-12 -4,-16 5,-14.6", 2.6, (255, 255, 255), afina=(0.2, 0.2), opac=0.7)


def titulo(t, txt, x, y, tam, c=(255, 255, 255), borda=(30, 24, 52), ancora="mm", largura=None):
    """Letreiro com borda grossa e sombra."""
    if largura:
        from PIL import ImageFont

        from .motor import RAIZ
        f = ImageFont.truetype(str(RAIZ / "estudio" / "fontes" / "LilitaOne.woff2"), 200)
        tam = min(tam, largura / f.getlength(txt) * 200)
    m = t.m_texto(txt, x, y, tam, ancora=ancora)
    k = t.k
    fora = m.engorda(tam * 0.085 * k)
    t.pintar(fora.desloca(0, tam * 0.075 * k), borda, 0.55)
    t.pintar(fora, borda)
    t.pintar(m, c)


# =================================================================== LABORATÓRIO
MONTE = "104,752* 146,674 194,606 256,552 320,521 400,504 560,501 760,507 950,510 1040,523 1102,545 1142,578 1182,644 1238,752*"
ONDA = ("232,524* 252,564 284,618 313,638 350,604 390,567 428,603 465,634 508,611 550,590 590,621 630,647 686,616 740,590 790,630 842,660"
        " 888,617 928,588 956,637 992,671 1040,648 1090,621 1134,612 1190,602*")
NEVE = ONDA + " 1240,470* 190,470*"
TOM_NEVE = ("reto", 0, 505, 0, 670, [(0, (255, 255, 255)), (0.55, (244, 250, 255)), (1, (206, 226, 250))])


def _montanhas(t):
    longe = ("-20,640* -20,470* 40,420~5 84,446~3 156,352~7 214,418~3 246,398~5 300,452* 420,470* 860,470* 930,410~5 972,436~3 1052,346~7"
             " 1118,424~3 1150,404~5 1216,362~7 1300,440* 1300,640*")
    fundo(t, longe, [(126, 196, 238), (178, 226, 248)], 350, 560)
    with t.recorte(longe):
        some = [(0, (88, 162, 220, 0.75)), (1, (88, 162, 220, 0.0))]
        for lado in ("156,340* 214,418* 262,560* 176,560* 146,470* 168,420*", "1052,330* 1118,424* 1150,560* 1072,560* 1040,470* 1064,410*", "1216,350* 1300,440* 1300,560* 1236,560* 1208,480* 1228,430*"):
            t.mancha(lado, some[0][1], grad=("reto", 0, 360, 0, 540, some))
        for cx, cy, w in ((156, 352, 46), (1052, 346, 48), (1216, 362, 40), (40, 420, 28)):
            t.mancha(f"{cx},{cy - 14}* {cx + w},{cy + w * 1.10}* {cx + w * .52},{cy + w * .74}* {cx + w * .30},{cy + w * 1.02}* {cx + w * .02},{cy + w * .70}*"
                     f" {cx - w * .28},{cy + w * 1.06}* {cx - w * .50},{cy + w * .80}* {cx - w * .95},{cy + w * 1.12}*", (246, 252, 255), 0.95)
    # colinas mais perto, com floresta
    for morro, cs in (("-20,752* -20,560 60,532 150,545 250,600 330,700 350,752*", [(112, 204, 196), (70, 172, 160)]),
                      ("980,752* 1010,680 1090,590 1180,546 1300,530* 1300,752*", [(112, 204, 196), (70, 172, 160)])):
        fundo(t, morro, cs, 530, 720)
    rd = random.Random(4)
    for x0, x1, base in ((-10, 210, lambda x: 548 + 0.0011 * (x - 70) ** 2), (1110, 1290, lambda x: 553 + 0.002 * (x - 1235) ** 2)):
        x = x0
        while x < x1:
            h, y = rd.uniform(34, 54), base(x) + 12
            t.mancha(f"{x},{y - h}* {x + h * .30},{y}* {x - h * .30},{y}*", (72, 166, 164) if rd.random() < 0.5 else (84, 180, 174))
            x += rd.uniform(13, 21)
    fundo(t, "-20,752* -20,560 60,552 150,570 236,622 320,752*", [(92, 192, 176, 0.0), (74, 178, 156)], 545, 610)
    fundo(t, "1000,752* 1100,600 1180,566 1300,556* 1300,752*", [(92, 192, 176, 0.0), (74, 178, 156)], 545, 610)


def _porta_lab(t):
    """O painel claro do meio virou o portão do laboratório."""
    f = Parede((603, 336), (767, 342), (773, 473), (601, 465))
    t.forma(f.ret(-9, -9, f.larg + 18, f.alt + 13, 6), (54, 56, 78), linha=3.0, sombra=4)
    with t.peca(f.ret(0, 0, f.larg, f.alt, 4), (164, 170, 190), linha=2.6, sombra=0):
        # listras de perigo
        for y in (0, f.alt - 17):
            t.mancha(f.ret(0, y, f.larg, 17), (255, 206, 40))
            x = -14
            while x < f.larg + 14:
                t.mancha(f.via((x + 12, y), (x + 23, y), (x + 11, y + 17), (x, y + 17), fim="*"), (46, 42, 62))
                x += 22
            t.traco(f.via((0, y + (17 if y == 0 else 0)), (f.larg, y + (17 if y == 0 else 0))), 2.2, afina=(1, 1))
        for x in (28, f.larg - 28):
            t.traco(f.via((x, 18), (x, f.alt - 18)), 1.8, (104, 108, 134), afina=(1, 1))
        for y in (44, 88):
            t.traco(f.via((0, y), (f.larg, y)), 1.8, (104, 108, 134), afina=(1, 1))
        t.traco(f.via((f.larg / 2, 16), (f.larg / 2, f.alt - 16)), 3.0, afina=(1, 1))
        t.mancha(ler(f.ret(-9, -9, 400, 300)) + f.ret(6, 7, 400, 300), (70, 60, 120), 0.35, regra=1)
        rebites(t, [f.p(x, y) for x in (9, 18, f.larg - 18, f.larg - 9) for y in (31, 66, 101)], 2.0)
    # emblema: frasco de laboratório
    cx, cy = f.p(f.larg / 2, f.alt / 2 + 1)
    clarao(t, cx, cy, 62, (120, 255, 170), 0.5)
    t.forma(elipse(cx, cy, 34), (56, 58, 82), linha=3.0, sombra=5)
    t.forma(elipse(cx, cy, 27), (30, 34, 58), linha=2.0, sombra=0)
    with t.em(cx, cy + 1):
        frasco = "-5,-18* 5,-18* 5,-6* 16,13~4 13,18~4 -13,18~4 -16,13~4 -5,-6*"
        with t.peca(frasco, (214, 240, 250), linha=2.2, sombra=0, grad=False):
            t.mancha("-20,4* -8,2 0,5 8,3 20,5* 20,24* -20,24*", (70, 236, 130), grad=("reto", 0, 2, 0, 18, [(0, (150, 255, 180)), (1, (30, 206, 110))]))
            for x, y, r in ((-5, 10, 2.4), (4, 8, 1.7), (7, 13, 2.2), (-1, 14, 1.4)):
                t.mancha(elipse(x, y, r), (222, 255, 232), 0.95)
            t.mancha("-3.4,-16* -1,-16* -1,-5* -8,8* -10.6,8* -3.4,-6*", (255, 255, 255), 0.8)
        t.forma("-8,-21~1 8,-21~1 8,-17~1 -8,-17~1", (214, 240, 250), linha=2.0, sombra=0)


def _placa_lab(t):
    f = Parede((600, 295), (773, 304), (771, 331), (598, 324))
    with t.peca(f.ret(0, 0, f.larg, f.alt, 5), (32, 34, 60), linha=2.8, sombra=0):
        pass
    with t.em(685.5, 313.4, rot=2.6):
        m = t.m_texto("LABORATÓRIO", 0, 0, 20.5, espaco=1.0)
        t.pintar(m.engorda(1.0 * t.k).desfoca(3.4 * t.k), (60, 220, 255), 1.0, "soma")
        t.pintar(m, (206, 250, 255))


def _escada(t):
    for i, (w, y) in enumerate(((64, 471), (78, 483), (92, 495))):
        t.forma(f"{688 - w},{y}~2 {688 + w},{y + 2}~2 {690 + w},{y + 14}~2 {686 - w},{y + 12}~2", (176, 182, 202) if i % 2 == 0 else (160, 166, 188), linha=2.4, sombra=3)


def laboratorio(t, ceu=None):
    """Laboratório De Among-Us (cenário limpo, sem título). ceu: função que pinta outro céu no lugar do normal."""
    t.cor_linha = TRACO
    W = 3.2
    ACO_E, ACO_C = (80, 84, 106), (156, 162, 184)  # aço escuro e aço claro
    RISCO_E, RISCO_C = (48, 48, 72), (104, 108, 136)

    if ceu:
        ceu(t)
    else:
        fundo(t, "-5,-5* 1290,-5* 1290,730* -5,730*", [(16, 160, 244), (60, 208, 255), (196, 244, 255)], 0, 560)
        sol(t, 150, 128, 40)
        nuvem(t, 330, 176, 0.95, 0.96, 0)
        nuvem(t, 74, 262, 0.74, 0.85, 1)
        nuvem(t, 1130, 200, 1.02, 0.96, 2)
        nuvem(t, 930, 92, 0.60, 0.80, 1)
        nuvem(t, 520, 84, 0.50, 0.75, 1)
    _montanhas(t)

    # ---- morro e neve
    VERDE = (62, 204, 70)
    with t.peca(MONTE, VERDE, linha=W, sombra=0, grad=("reto", 420, 520, 620, 740, [(0, (112, 232, 84)), (0.5, VERDE), (1, (32, 160, 76))])):
        t.mancha("1010,480* 1300,480* 1300,760* 900,760* 1010,690 1060,600", (20, 120, 84), 0.42, macio=10)
        t.mancha("180,760* 260,650 420,690 620,700 760,760*", (20, 130, 80), 0.26, macio=8)
        for a in ("214,664 262,676 312,672", "372,664 424,676 470,672", "538,690 600,700 660,694", "700,650 742,640 790,664", "880,700 930,694 968,704", "1080,690 1120,680 1160,684"):
            t.traco(a, 3.0, (34, 158, 76), afina=(0.1, 0.1), opac=0.8)
        t.sombra_projetada(NEVE, 5, 20, opac=0.62, tom=(96, 150, 150), macio=0.6)
        t.mancha(ler(NEVE).mover(1.5, 8.5), (134, 178, 232))
        t.traco(ler(ONDA).mover(1.5, 8.5), 2.4, (74, 104, 176), afina=(1, 1))
        t.mancha(NEVE, (252, 254, 255), grad=TOM_NEVE)
        # ondinhas de sombra na neve
        for a in ("300,560 344,548 398,552", "430,574 476,582 520,574", "806,602 846,616 884,596", "952,560 1000,572 1052,566", "1016,622 1056,618 1094,600", "560,566 590,574 616,570"):
            t.traco(a, 4.6, (186, 208, 242), afina=(0.05, 0.05), opac=0.85)
        # caminho até o portão
        with t.recorte(NEVE):
            t.mancha("586,500* 794,500* 790,520 764,540 738,562 727,588 716,612 690,660* 610,680* 640,628 648,596 638,566 612,540 592,520", (190, 210, 242), 0.95, macio=0.8)
            for x, y in ((680, 520), (704, 529), (676, 541), (700, 551), (672, 564), (695, 574), (668, 587), (690, 597), (660, 609), (680, 619)):
                t.mancha(elipse(x, y, 5.6, 3.7, -14), (138, 164, 216), 0.95)
        t.traco(ONDA, 2.8, afina=(1, 1))

    # ---- bloquinho da direita
    f = Parede((1054, 463), (1111, 467), (1099, 552), (1046, 545))
    with t.peca("1040,463* 1111,467~5 1100,548* 1040,541*", ACO_E, linha=W, sombra=7):
        for y in (30, 58):
            t.traco(f.via((-10, y), (70, y)), 2.0, RISCO_E, afina=(1, 1))
    t.forma(f.ret(22, 24, 24, 34, 2), (255, 206, 40), linha=2.2, sombra=3)
    t.mancha(f.via((37, 28), (28, 43), (33, 43), (31, 54), (41, 38), (35, 38), fim="*"), TRACO)
    neve_no_teto(t, 1062, 464, 1109, 467, 7, 3, 3)

    # ---- torre redonda da direita (o reator)
    TORRE = "938,520* 939,400 950,330 990,302 1034,311 1061,350 1068,404 1061,480 1048,542*"
    with t.peca(TORRE, ACO_E, linha=W, sombra=16):
        t.traco("952,372 962,332 984,314", 5.5, (196, 204, 232), afina=(0.1, 0.1), opac=0.8)
        for a in ("936,376 1000,366 1072,384", "936,384 1000,374 1072,392"):
            t.traco(a, 2.2, RISCO_E, afina=(1, 1))
        t.traco("1002,300 1010,336 1012,370", 2.0, RISCO_E, afina=(1, 1))
        rebites(t, [(1022, 397), (1046, 401), (1060, 405), (1006, 396)], 2.0)
    clarao(t, 1034, 432, 44, (120, 255, 170), 0.55)
    t.forma(elipse(1034, 432, 19, 21), (140, 146, 170), linha=2.6, sombra=3)
    with t.peca(elipse(1034, 432, 13, 15), (70, 236, 130), linha=2.2, sombra=0, vivo=0.1,
                grad=("redondo", 1031, 427, 0, 18, [(0, (226, 255, 236)), (0.5, (80, 240, 140)), (1, (16, 160, 92))])):
        t.mancha("1024,436* 1038,416* 1043,418* 1028,442*", (255, 255, 255), 0.6)
    t.traco("1008,303 1008,274", 3.4, afina=(1, 1))
    t.traco("1000,284 1016,284", 2.6, afina=(1, 1))
    clarao(t, 1008, 270, 26, (255, 90, 80), 0.6)
    t.forma(elipse(1008, 270, 6), (255, 70, 64), linha=2.2, sombra=1.5)
    t.mancha(elipse(1006, 268, 1.8), (255, 255, 255))

    # ---- bloco claro da direita
    f = Parede((886, 369), (1000, 378), (995, 522), (882, 514))
    with t.peca("880,369* 990,376~2 1001,382~6 995,526* 878,518*", ACO_C, linha=W, sombra=12):
        for y in (40, 84, 122):
            t.traco(f.via((-10, y), (130, y)), 2.0, RISCO_C, afina=(1, 1))
        rebites(t, [f.p(x, y) for x in (26, 104) for y in (31, 48)], 1.9)
    for i in range(3):
        janela(t, f, 30 + i * 25, 54, 17, 22, acesa=i != 1, linha=2.0)
    t.forma(f.ret(32, 94, 60, 20, 3), (98, 102, 128), linha=2.0, sombra=0)
    for i in range(6):
        t.traco(f.via((40 + i * 9, 98), (40 + i * 9, 110)), 2.6, TRACO, afina=(1, 1))
    neve_no_teto(t, 902, 371, 998, 379, 9, 5, 9)

    # ---- chaminés e bloco claro da esquerda
    for x, y, lg in ((444, 296, 26), (486, 312, 22)):
        fofo(t, [(x + lg / 2 + 4, y - 16, 13), (x + lg / 2 + 18, y - 34, 18), (x + lg / 2 + 42, y - 52, 24, 20), (x + lg / 2 + 72, y - 62, 20, 15)],
             (255, 255, 255), sombra=6, tom=(204, 214, 238), opac=0.82)
        with t.peca(f"{x},{y}* {x + lg},{y}* {x + lg + 1},360* {x - 1},360*", (128, 134, 158), linha=2.8, sombra=6):
            t.mancha(f"{x - 3},{y + 12}* {x + lg + 3},{y + 12}* {x + lg + 3},{y + 23}* {x - 3},{y + 23}*", (236, 72, 66))
        t.forma(f"{x - 4},{y - 5}~2 {x + lg + 4},{y - 5}~2 {x + lg + 4},{y + 4}~2 {x - 4},{y + 4}~2", (100, 104, 130), linha=2.6, sombra=2)
    f = Parede((400, 346), (569, 346), (539, 506), (410, 509))
    with t.peca("409,512* 396,404 400,360 408,345~4 575,345* 575,512*", ACO_C, linha=W, sombra=0):
        for y in (58, 116):
            t.traco(f.via((-10, y), (180, y)), 2.0, RISCO_C, afina=(1, 1))
        for x in (62, 118):
            t.traco(f.via((x, 58), (x, 116)), 2.0, RISCO_C, afina=(1, 1))
        rebites(t, [f.p(x, y) for x in (54, 70, 110, 126) for y in (66, 108)], 1.9)
        t.sombra_projetada("571,284* 807,299* 801,512* 533,506*", -14, 4, opac=0.7)
    for i in range(3):
        janela(t, f, 16 + i * 38, 19, 28, 27, acesa=i != 0, linha=2.0, grade=(2, 1))
    for i, (x, c) in enumerate(((78, (240, 70, 66)), (92, (255, 206, 40)), (106, (70, 226, 120)))):
        px, py = f.p(x - 2, 88)
        clarao(t, px, py, 13, c, 0.5)
        t.forma(elipse(px, py, 4.6), c, linha=1.8, sombra=1)
    neve_no_teto(t, 408, 346, 562, 346, 9, 7, 5)

    # ---- cúpula e prédio do meio
    CUPULA = "572,292* 575,244 602,197 648,165 700,155 752,166 790,203 810,256 813,306*"
    t.traco("700,156 700,116", 5.2, afina=(1, 1))
    t.traco("700,156 700,118", 1.8, (170, 176, 200), afina=(1, 1))
    for y, w in ((142, 15), (132, 10)):
        t.traco(f"{700 - w},{y} {700 + w},{y}", 3.0, afina=(1, 1))
    clarao(t, 700, 110, 34, (255, 90, 80), 0.6)
    t.forma(elipse(700, 110, 8), (255, 70, 64), linha=2.6, sombra=2)
    t.mancha(elipse(697.4, 107.2, 2.4), (255, 255, 255))
    with t.peca(CUPULA, ACO_E, linha=W, sombra=26):
        t.traco("590,250 610,210 652,178", 9.0, (196, 204, 232), afina=(0.1, 0.1), opac=0.75)
        t.traco("668,172 684,168", 6.0, (196, 204, 232), afina=(0.4, 0.2), opac=0.75)
        for a in ("586,224 640,212 700,212 760,220 802,236", "700,150 652,190 630,290", "700,150 706,200 706,290", "700,150 758,196 782,296"):
            t.traco(a, 2.2, RISCO_E, afina=(1, 1))
    for x, y in ((604, 251), (654, 245), (706, 246), (757, 252), (794, 263)):
        rx = 11.5 if 620 < x < 780 else 8.6
        clarao(t, x, y, 26, LUZ_JANELA, 0.35)
        t.forma(elipse(x, y, rx + 3.6, 15), (132, 138, 162), linha=2.2, sombra=2)
        with t.peca(elipse(x, y, rx, 11.4), LUZ_JANELA, linha=1.8, sombra=0, vivo=0.1, grad=("reto", x, y - 11, x, y + 11, [(0, (255, 244, 180)), (0.5, LUZ_JANELA), (1, (255, 160, 56))])):
            t.mancha(f"{x - 7},{y + 4}* {x + 3},{y - 12}* {x + 7},{y - 10}* {x - 4},{y + 8}*", (255, 255, 255), 0.45)
    BASE = "571,284* 640,277 720,284 807,299* 801,514* 533,508*"
    with t.peca(BASE, ACO_E, linha=W, sombra=0):
        t.sombra_projetada("813,263* 903,270* 883,512* 797,512*", -10, 6, opac=0.6)
        for a in ("560,360 602,361", "552,420 600,421", "770,372 804,374", "772,430 802,431"):
            t.traco(a, 2.2, RISCO_E, afina=(1, 1))
        t.traco("574,290 640,284 720,291 804,306", 3.0, (150, 156, 184), afina=(0.6, 0.6), opac=0.8)
        rebites(t, [(580, 304), (578, 340), (572, 376), (566, 408), (560, 440), (555, 476), (790, 320), (789, 356), (788, 392), (787, 412), (786, 448), (785, 482)], 2.1)
    # neve no topo da cúpula
    with t.peca("640,170~3 664,150 700,145 738,151 764,172~3 752,184 740,174 728,186 716,176 700,190 688,176 672,184 660,172 650,180", (252, 254, 255), linha=2.4, sombra=4, tom=(186, 206, 240), grad=False):
        pass
    _placa_lab(t)
    _porta_lab(t)
    _escada(t)

    # ---- bloco alto da direita, com antena parabólica
    t.traco("858,268 858,232", 6.4, afina=(1, 1))
    t.traco("858,266 858,234", 2.6, (170, 176, 200), afina=(1, 1))
    with t.em(862, 218, rot=-38):
        with t.peca(elipse(0, 0, 34, 15), (206, 212, 230), linha=2.8, sombra=0, grad=("reto", -30, 0, 30, 0, [(0, (150, 156, 184)), (1, (236, 240, 250))])):
            t.mancha(ler(elipse(0, 0, 36, 17)) + elipse(3, -4, 32, 13), (120, 124, 160), 0.6, regra=1)
        t.traco("-16,-2 0,-28 16,-2", 2.4, afina=(1, 1))
        t.forma(elipse(0, -28, 4.4), (255, 206, 40), linha=2.0, sombra=1)
    f = Parede((813, 263), (903, 271), (883, 514), (796, 512))
    with t.peca("813,262~5 903,270~6 882,518* 794,515*", ACO_C, linha=W, sombra=12):
        for y in (30, 92, 154, 206):
            t.traco(f.via((-5, y), (100, y)), 2.0, RISCO_C, afina=(1, 1))
        rebites(t, [f.p(x, y) for x in (8, 80) for y in (22, 38, 84, 100, 146, 162)], 1.9)
    for j in range(3):
        for i in range(2):
            janela(t, f, 14 + i * 34, 42 + j * 62, 26, 38, acesa=(i + j * 2) % 3 != 1, linha=2.0, grade=(1, 2))
    t.forma(f.ret(16, 214, 56, 20, 3), (98, 102, 128), linha=2.0, sombra=0)
    for i in range(5):
        t.traco(f.via((24 + i * 10, 218), (24 + i * 10, 230)), 2.6, TRACO, afina=(1, 1))
    neve_no_teto(t, 816, 264, 900, 271, 9, 5, 12)

    # ---- bloquinho da frente, à esquerda
    f = Parede((338, 406), (421, 396), (411, 514), (331, 522))
    with t.peca("338,405~7 421,395~5 411,516* 330,525*", clarear(ACO_C, 0.10), linha=W, sombra=10):
        t.traco(f.via((-4, 26), (90, 26)), 2.0, RISCO_C, afina=(1, 1))
    clarao(t, *f.p(28, 40), 26, LUZ_JANELA, 0.45)
    t.forma(f.ret(14, 48, 30, 66, 3), (92, 96, 122), linha=2.4, sombra=3)
    janela(t, f, 20, 56, 18, 16, acesa=True, linha=1.8)
    t.forma(elipse(*f.p(39, 86), 2.4), (255, 206, 40), linha=1.4, sombra=0)
    t.forma(f.ret(20, 36, 18, 7, 3), LUZ_JANELA, linha=1.8, sombra=0)
    janela(t, f, 53, 48, 21, 26, acesa=False, linha=2.0, grade=(1, 2))
    neve_no_teto(t, 341, 406, 417, 397, 9, 4, 21)

    # ---- montinhos de neve encostados nos prédios (escondem o pé das paredes)
    for topo, base in (("318,530* 336,517 356,513 380,518 404,511 430,508 456,512 486,507 512,511 540,506 566,510 588,521 598,534*", "560,548 480,552 390,550 330,544"),
                       ("782,532* 794,517 814,510 836,511 854,516 880,510 906,514 936,511 962,519 990,518 1014,525 1040,532 1066,534 1088,541 1108,546 1130,566*", "1090,588 1020,574 940,558 850,550 796,544")):
        with t.recorte(MONTE + " | 200,440* 1240,440* 1240,560* 200,560*"):
            t.mancha(topo + " " + base, (255, 255, 255), grad=TOM_NEVE)
        t.traco(topo, 2.6, (84, 104, 172), afina=(0.05, 0.05), opac=0.85)

    # ---- frente: pinheiros, pedras, grama e placa
    tufos(t, [(250, 640), (300, 690), (392, 640), (420, 706), (548, 660), (590, 708), (716, 676), (742, 640), (800, 700), (910, 660), (936, 700), (1040, 700), (1118, 668), (208, 700), (1150, 712)], (24, 142, 66), 2.6, 1.15)
    for x, y, c in ((338, 700, (255, 236, 90)), (500, 684, (255, 255, 255)), (642, 700, (255, 150, 190)), (858, 704, (255, 236, 90)), (1000, 712, (255, 255, 255)), (742, 704, (255, 236, 90)), (446, 662, (255, 150, 190))):
        for a in range(0, 360, 72):
            t.mancha(elipse(x + 4.0 * np.cos(np.radians(a)), y + 4.0 * np.sin(np.radians(a)), 3.0), c)
        t.mancha(elipse(x, y, 2.4), (255, 176, 40))
    pedra(t, 470, 716, 1.2)
    pedra(t, 978, 690, 0.95)
    pedra(t, 1002, 694, 0.6)
    for x, y, e in ((214, 640, 0.72), (176, 690, 0.95), (1150, 640, 0.74), (1192, 696, 1.0)):
        pinheiro(t, x, y, e)
    pinheiro(t, 62, 742, 1.62)
    pinheiro(t, 126, 752, 1.1, c=(48, 164, 104))
    pinheiro(t, 1254, 748, 1.5)
    # placa de perigo no caminho
    with t.em(590, 566, rot=-4):
        t.traco("0,34 0,0", 8.0, afina=(1, 1))
        t.traco("0,33 0,0", 3.6, (150, 100, 62), afina=(1, 1))
        t.forma("0,-40~5 25,4~5 -25,4~5", (255, 210, 44), linha=2.8, sombra=4)
        t.traco("0,-23 0,-10", 5.4, afina=(1, 0.6))
        t.mancha(elipse(0, -2.6, 2.9), TRACO)


# ============================================================================ CIDADE
MARROM = "-20,278* 130,272 251,276~9 260,284~4 257,345 249,480 236,652* -20,652*"
AZULADO = "232,300* 167,284 156,250 168,205 190,150 206,108 222,85~7 300,107 400,127 500,148 548,163~8 566,180~8 567,215 556,300 530,470 509,652* 180,652*"
CINZA = "470,652* 484,174~3 500,144 550,107 617,61~7 690,102 760,142 838,178~7 851,192~6 853,222 840,330 812,494 789,652*"
VERDAO = "760,652* 760,303* 835,301 930,297 1060,300 1200,311~8 1212,322~5 1206,390 1190,540 1179,652*"
ESCURINHO = "740,652* 740,408* 900,408 1014,408~8 1025,420~6 1019,480 1008,580 1004,652*"
CALCADA = 640  # onde os prédios encostam no chão


def _tijolos(t, f, grupos, c):
    """Uns tijolinhos soltos aqui e ali (menos é mais)."""
    for x, y in grupos:
        for dx, dy, w in ((0, 0, 15), (18, 0, 12), (-7, 8, 14), (10, 8, 16)):
            t.mancha(f.ret(x + dx, y + dy, w, 5.4, 1.2), c, 0.85)


def _toldo(t, f, x, y, w, h, c1, c2=(255, 255, 255), n=7, linha=2.4):
    """Toldo listrado com barra de ondinhas."""
    passo = w / n
    abre = 6
    for i in range(n):
        a, b = x + i * passo, x + (i + 1) * passo
        a2, b2 = x - abre + i * (w + 2 * abre) / n, x - abre + (i + 1) * (w + 2 * abre) / n
        pts = [(a, y, "*"), (b, y, "*"), (b2, y + h, "*"), ((a2 + b2) / 2, y + h + passo * .42), (a2, y + h, "*")]
        t.forma(f.via(*pts), c1 if i % 2 == 0 else c2, linha=linha, sombra=0, vivo=0.1)
    t.mancha(f.via((x - abre, y + h * .72, "*"), (x + w + abre, y + h * .72, "*"), (x + w + abre, y + h, "*"), (x - abre, y + h, "*")), (120, 96, 160), 0.28, modo="mult")
    t.traco(f.via((x + 3, y + 3), (x + w - 3, y + 3)), 2.2, (255, 255, 255), afina=(0.4, 0.4), opac=0.6)


def _porta(t, f, x, y, w, h, c, linha=2.4, vidro=True, dupla=False, arco_=False):
    cam = f.ret(x, y, w, h, 2) if not arco_ else f.via((x, y + h, "*"), (x, y + w * .5), (x + w * .5, y), (x + w, y + w * .5), (x + w, y + h, "*"))
    with t.peca(cam, c, linha=linha, sombra=0):
        folhas = 2 if dupla else 1
        lw = w / folhas
        for i in range(folhas):
            if vidro:
                janela(t, f, x + i * lw + lw * .20, y + (h * .16 if not arco_ else w * .52), lw * .60, h * .40, linha=linha * 0.75)
            t.forma(f.ret(x + i * lw + lw * .20, y + h * (.64 if not arco_ else .72), lw * .60, h * (.24 if not arco_ else .18), 1.5), escurecer(c, 0.18), linha=linha * 0.6, sombra=0)
        if dupla:
            t.traco(f.via((x + w / 2, y), (x + w / 2, y + h)), linha * 0.8, afina=(1, 1))
        t.mancha(ler(f.ret(x - 9, y - 9, w + 18, h + 18)) + f.ret(x + 4, y + 5, w + 20, h + 20), (70, 60, 120), 0.4, regra=1)
    for mx in ((x + w / 2 - 5, x + w / 2 + 5) if dupla else (x + w * .86,)):
        t.forma(elipse(*f.p(mx, y + h * .58), 2.2), (255, 214, 70), linha=1.3, sombra=0)


def _sacada(t, f, x, y, w, h, c, linha=2.2, planta=False):
    """Porta de vidro com sacadinha."""
    janela(t, f, x + 5, y, w - 10, h, linha=linha * .9, grade=(2, 1), moldura=(236, 246, 226))
    if planta:
        px, py = f.p(x + w * .24, y + h * .80)
        fofo(t, [(px - 6, py - 8, 7), (px + 2, py - 13, 8), (px + 8, py - 6, 7)], (66, 170, 74), linha=1.8, sombra=4)
    t.forma(f.ret(x - 3, y + h * .56, w + 6, 4.4, 1.5), c, linha=linha * .8, sombra=0)
    for i in range(1, 7):
        t.traco(f.via((x - 3 + i * (w + 6) / 7, y + h * .60), (x - 3 + i * (w + 6) / 7, y + h + 2)), 2.0, afina=(1, 1))
    t.forma(f.ret(x - 6, y + h, w + 12, 7, 2), c, linha=linha, sombra=2)


def _poste(t, x, y, alt=190):
    haste = f"{x},{y - 3}* {x},{y - alt - 18}~16 {x + 34},{y - alt - 18}*"
    t.traco(haste, 9.0, afina=(1, 1))
    t.traco(haste, 4.4, (92, 102, 130), afina=(1, 1))
    t.traco(f"{x - 1.2},{y - 20} {x - 1.2},{y - alt + 6}", 1.4, (190, 200, 222), afina=(0.6, 0.6))
    t.forma(f"{x - 9},{y - 14}~3 {x + 9},{y - 14}~3 {x + 12},{y + 2}* {x - 12},{y + 2}*", (92, 102, 130), linha=2.4, sombra=4)
    t.forma(f"{x + 29},{y - alt - 13}* {x + 57},{y - alt - 13}* {x + 51},{y - alt - 4} {x + 35},{y - alt - 4}", (255, 250, 226), linha=2.0, sombra=0)
    t.forma(f"{x + 26},{y - alt - 25}~4 {x + 54},{y - alt - 25}~6 {x + 62},{y - alt - 12}~2 {x + 24},{y - alt - 12}~2", (92, 102, 130), linha=2.4, sombra=3)


def arvore(t, x, y, esc=1.0, c=(74, 188, 84), linha=2.6):
    with t.em(x, y, esc=esc):
        lw = linha / esc
        with t.peca("-9,2* -7,-30 -9,-62 9,-62 7,-30 10,2*", (140, 90, 54), linha=lw, sombra=5):
            t.traco("-2,-8 -1,-28 -2,-48", 2.0, (92, 54, 32), afina=(0.3, 0.3))
        fofo(t, [(-34, -72, 26, 24), (0, -66, 34, 24), (34, -74, 26, 24), (-22, -102, 28, 27), (20, -104, 30, 28), (0, -126, 26, 24)], c, linha=lw, sombra=13, luz=6)
        for a in ("-26,-90 -18,-84 -10,-88", "10,-104 18,-98 26,-103", "18,-76 26,-71 33,-76", "-8,-122 0,-117 7,-121"):
            t.traco(a, 2.6, escurecer(c, 0.28), afina=(0.15, 0.15))


def cidade(t, ceu=None):
    """Cidade (cenário limpo, sem título). ceu: função que pinta outro céu no lugar do normal."""
    t.cor_linha = TRACO
    W = 3.2
    if ceu:
        ceu(t)
    else:
        fundo(t, "-5,-5* 1290,-5* 1290,730* -5,730*", [(20, 168, 246), (74, 214, 255), (206, 246, 255)], 0, 560)
        sol(t, 92, 112, 42)
        nuvem(t, 1010, 128, 1.05, 0.96, 0)
        nuvem(t, 1212, 226, 0.70, 0.88, 1)
        nuvem(t, 352, 66, 0.62, 0.85, 1)
        nuvem(t, 756, 74, 0.52, 0.80, 1)
        nuvem(t, 36, 236, 0.62, 0.85, 2)

    # ---- prédios bem longe, só silhueta
    rd = random.Random(11)
    for base, c, c2, h0, h1, passo in ((430, (160, 220, 246), (186, 232, 250), 110, 210, 44), (520, (120, 200, 232), (150, 216, 240), 120, 220, 58)):
        x = 820
        while x < 1290:
            lg, h = rd.uniform(passo * .7, passo * 1.1), rd.uniform(h0, h1)
            y = base - h
            fundo(t, f"{x},{y}* {x + lg},{y}* {x + lg},660* {x},660*", [c, clarear(c, 0.4)], y, 560)
            for j in range(int(h // 24)):
                for i in range(int(lg // 13)):
                    if rd.random() < 0.62:
                        t.mancha(ret(x + 5 + i * 12.5, y + 10 + j * 22, x + 11 + i * 12.5, y + 20 + j * 22, 1), c2 if rd.random() < .7 else (255, 246, 196), 0.9)
            x += lg + rd.uniform(-4, 6)

    # ---- prédio verde (fundo, direita)
    VD, VD_L = (112, 186, 98), (58, 118, 62)
    # caixa-d'água no telhado
    for x in (1086, 1146):
        t.traco(f"{x},304 {x},276", 5.0, afina=(1, 1))
    with t.peca("1074,282~4 1070,236~3 1162,236~3 1158,282~4", (58, 140, 226), linha=2.8, sombra=10):
        for y in (250, 264):
            t.traco(f"1070,{y} 1116,{y + 3} 1162,{y}", 2.0, (24, 84, 170), afina=(1, 1))
        t.traco("1080,242 1081,258 1083,274", 3.4, (190, 226, 255), afina=(0.3, 0.3))
    t.forma("1064,238~3 1072,226 1116,220 1160,226 1168,238~3", (82, 164, 240), linha=2.8, sombra=4)
    f = Parede((800, 303), (1211, 318), (1180, 652), (776, 652))
    with t.peca(VERDAO, VD, linha=W, sombra=0):
        t.mancha("1186,300* 1230,300* 1230,660* 1156,660*", (40, 104, 84), 0.40)
        for y in (82, 150, 218):
            t.traco(f.via((0, y), (410, y)), 2.4, VD_L, afina=(1, 1), opac=0.8)
        t.sombra_projetada(ESCURINHO, 14, 8, opac=0.55)
        t.sombra_projetada(CINZA, 22, 10, opac=0.6)
    t.forma("824,296~3 930,290 1060,293 1212,305~3 1213,322~3 1060,311 930,308 824,314~3", clarear(VD, 0.25), linha=2.6, sombra=3)
    for j in range(4):
        _sacada(t, f, 332 - j * 1.5, 40 + j * 68, 44, 34, (228, 244, 214), planta=j in (0, 2))
        if j != 3:
            _sacada(t, f, 256 - j * 1.5, 40 + j * 68, 44, 34, (228, 244, 214), planta=j == 1)
    for x in (62, 118, 174):
        janela(t, f, x, 38, 34, 40, acesa=x == 118, linha=2.0, grade=(2, 1), moldura=(236, 246, 226), peitoril=(236, 246, 226), cortina=(255, 190, 120, 0.9) if x == 174 else None)
    _porta(t, f, 252, 282, 52, 58, (150, 90, 54), dupla=True)
    t.forma(f.ret(242, 270, 72, 10, 3), (236, 246, 226), linha=2.4, sombra=3)

    # ---- prédio verde-escuro (sorveteria)
    VE, VE_L = (86, 118, 88), (40, 62, 52)
    f = Parede((790, 408), (1024, 410), (1005, 652), (770, 652))
    with t.peca(ESCURINHO, VE, linha=W, sombra=0):
        t.mancha("1000,400* 1040,400* 1040,660* 982,660*", (36, 54, 78), 0.45)
        t.sombra_projetada(CINZA, 24, 10, opac=0.6)
        for y in (64,):
            t.traco(f.via((0, y), (240, y)), 2.2, VE_L, afina=(1, 1))
    t.forma("800,402~3 910,400 1020,401~3 1031,403~3 1030,420~3 910,418 800,420~3", clarear(VE, 0.28), linha=2.6, sombra=3)
    for x in (62, 112, 162):
        janela(t, f, x, 24, 30, 32, acesa=x == 112, linha=2.0, grade=(1, 2), moldura=(226, 234, 214))
    _porta(t, f, 160, 150, 42, 92, (238, 120, 150))
    janela(t, f, 58, 152, 88, 58, vidro=(150, 222, 250), linha=2.4, moldura=(255, 246, 232))
    t.forma(f.ret(59, 199, 86, 10, 1), (255, 240, 222), linha=2.0, sombra=2)  # balcão da vitrine
    for i, c in enumerate(((255, 150, 190), (255, 236, 150), (150, 100, 66), (150, 230, 190))):
        px, py = f.p(74 + i * 19, 199)
        t.forma(f"{px - 5},{py - 12}* {px + 5},{py - 12}* {px},{py + 2}*", (236, 176, 96), linha=1.6, sombra=0)
        t.forma(elipse(px, py - 16, 6.4, 6), c, linha=1.6, sombra=2)
    _toldo(t, f, 52, 112, 156, 28, (255, 110, 150), n=9)
    with t.peca(f.ret(62, 78, 134, 28, 6), (255, 250, 236), linha=2.6, sombra=3):
        pass
    cx, cy = f.p(129, 92)
    t.pintar(t.m_texto("SORVETES", cx, cy, 22, espaco=1.0), (226, 60, 110))

    # ---- prédio cinza de telhado em ponta (torre do relógio)
    CZ, CZ_L = (134, 146, 156), (72, 80, 98)
    t.traco("617,64 617,26", 4.4, afina=(1, 1))
    t.forma(elipse(617, 24, 5), (255, 206, 60), linha=2.2, sombra=1.5)
    f = Parede((520, 186), (853, 196), (789, 652), (456, 652))
    with t.peca(CINZA, CZ, linha=W, sombra=0):
        t.mancha("820,180* 870,180* 870,400* 790,660* 756,660* 808,400*", (60, 56, 104), 0.38)
        for a in ("500,190 660,190 860,206", "480,470 640,474 830,480"):
            t.traco(a, 2.4, CZ_L, afina=(1, 1))
        for x, y in ((590, 214), (760, 226), (800, 260), (600, 330), (770, 350), (776, 420), (566, 440), (716, 540), (742, 262)):
            t.traco(f"{x},{y} {x + 16},{y}", 2.4, CZ_L, afina=(0.4, 0.4), opac=0.7)
            t.traco(f"{x + 8},{y + 9} {x + 26},{y + 9}", 2.4, CZ_L, afina=(0.4, 0.4), opac=0.7)
        t.sombra_projetada(AZULADO, 24, 12, opac=0.6)
    # beiral do telhado
    beiral = "478,182~3 494,140 548,101 617,53~7 692,96 764,137 844,172~7 862,186~4 858,202~3 836,194 756,156 688,118 618,77~4 556,122 508,156 496,180~3"
    with t.peca(beiral, (206, 98, 84), linha=2.8, sombra=5):
        t.traco("500,144 552,106 612,64", 3.0, (255, 196, 176), afina=(0.3, 0.3), opac=0.8)
    # relógio
    t.forma(elipse(640, 142, 35), (228, 206, 150), linha=3.0, sombra=5)
    with t.peca(elipse(640, 142, 27), (255, 253, 244), linha=2.4, sombra=3, grad=False):
        for i in range(12):
            a = np.radians(i * 30)
            t.traco(f"{640 + 20 * np.cos(a)},{142 + 20 * np.sin(a)} {640 + 24 * np.cos(a)},{142 + 24 * np.sin(a)}", 2.6 if i % 3 == 0 else 1.5, afina=(1, 1))
    t.traco("640,142 630,130", 4.0, afina=(1, 0.7))
    t.traco("640,142 650,122", 3.0, afina=(1, 0.6))
    t.mancha(elipse(640, 142, 3.4), (226, 60, 60))
    for j in range(3):
        for i in range(3):
            x, y = 104 + i * 72 - j * 1.0, 34 + j * 86
            arc = f.via((x, y + 56, "*"), (x, y + 17), (x + 18, y), (x + 36, y + 17), (x + 36, y + 56, "*"))
            t.forma(f.via((x - 5, y + 61, "*"), (x - 5, y + 16), (x + 18, y - 6), (x + 41, y + 16), (x + 41, y + 61, "*")), (206, 214, 222), linha=2.0, sombra=2)
            acesa = (i + j) % 3 == 1
            c = LUZ_JANELA if acesa else VIDRO
            with t.peca(arc, c, linha=2.0, sombra=0, vivo=0.1, grad=("reto", *f.p(x, y), *f.p(x + 12, y + 56), [(0, clarear(c, 0.4)), (0.6, c), (1, (255, 164, 58) if acesa else escurecer(c, 0.22))])):
                t.mancha(f.via((x + 20, y - 2), (x + 31, y - 2), (x + 11, y + 58), (x, y + 58), fim="*"), (255, 255, 255), 0.36)
                t.traco(f.via((x + 18, y), (x + 18, y + 58)), 2.0, afina=(1, 1))
                t.traco(f.via((x, y + 24), (x + 36, y + 24)), 2.0, afina=(1, 1))
            t.forma(f.ret(x - 9, y + 57, 54, 7, 2), (226, 232, 238), linha=2.0, sombra=2)
    # entrada com colunas
    t.forma(f.ret(96, 316, 188, 14, 3), (226, 232, 238), linha=2.6, sombra=4)
    _porta(t, f, 158, 348, 64, 118, (150, 92, 58), dupla=True, arco_=True, vidro=False)
    for x in (112, 248):
        t.forma(f.ret(x, 338, 20, 128), (216, 222, 230), linha=2.4, sombra=6)
        t.forma(f.ret(x - 5, 330, 30, 9, 2), (232, 236, 242), linha=2.4, sombra=2)
    for i, (x, w) in enumerate(((140, 100), (128, 124))):
        t.forma(f.ret(x, 446 + i * 10, w, 12, 2), (206, 212, 222), linha=2.4, sombra=3)

    # ---- prédio azulado de telhado inclinado
    AZ, AZ_L = (92, 172, 182), (40, 98, 118)
    t.traco("300,104 300,60", 4.0, afina=(1, 1))
    for y, w in ((66, 14), (76, 20), (86, 14)):
        t.traco(f"{300 - w},{y + 3} {300 + w},{y - 3}", 2.6, afina=(1, 1))
    f = Parede((200, 130), (567, 190), (509, 652), (150, 652))
    with t.peca(AZULADO, AZ, linha=W, sombra=0):
        t.mancha("536,150* 590,170* 590,400* 520,660* 478,660* 526,400*", (32, 60, 116), 0.36)
        for y in (108, 176, 244, 312, 380):
            t.traco(f.via((-30, y), (380, y)), 2.2, AZ_L, afina=(1, 1), opac=0.7)
        t.sombra_projetada(MARROM, 24, 12, opac=0.6)
    with t.peca("207,68~5 300,91 400,112 504,133 581,152~5 579,176~4 504,155 400,134 300,113 203,91~4", (232, 246, 246), linha=2.8, sombra=5):
        pass
    for j in range(5):
        for i in range(4):
            if i == 0 and j > 1:
                continue  # escondida atrás do prédio marrom
            x, y = 34 + i * 82 - j * 1.0, 56 + j * 68 - (3 - i) * 5
            janela(t, f, x, y, 52, 38, acesa=(i * 3 + j * 2) % 5 == 1, linha=2.1, grade=(2, 1), moldura=(222, 242, 242),
                   cortina=(255, 170, 150, 0.95) if (i + j) % 4 == 3 else None)
    _porta(t, f, 196, 424, 74, 62, (60, 110, 160), dupla=True)
    t.forma(f.ret(182, 404, 102, 14, 4), (232, 246, 246), linha=2.6, sombra=4)
    janela(t, f, 292, 412, 42, 48, linha=2.2, moldura=(222, 242, 242))

    # ---- prédio marrom de tijolinho (padaria), na frente
    MA = (150, 98, 78)
    t.forma("30,280* 30,226~2 70,226~2 70,280*", (128, 80, 66), linha=2.8, sombra=9)
    t.forma("24,216~2 76,216~2 76,230~2 24,230~2", (186, 132, 106), linha=2.6, sombra=3)
    f = Parede((-20, 278), (260, 276), (236, 652), (-20, 652))
    with t.peca(MARROM, MA, linha=W, sombra=0):
        t.mancha("236,268* 280,268* 280,660* 212,660*", (60, 30, 76), 0.36)
        _tijolos(t, f, ((40, 40), (134, 34), (226, 60), (34, 130), (130, 132), (224, 150), (228, 236), (28, 206)), (122, 74, 62))
    t.forma("-20,268* 130,263 256,267~3 270,270~3 269,290~3 252,287 130,284 -20,288*", (206, 156, 126), linha=2.8, sombra=4)
    for j in range(2):
        for i in range(2):
            janela(t, f, 62 + i * 88, 48 + j * 82, 44, 46, acesa=(i, j) in ((1, 0), (0, 1)), linha=2.2, grade=(2, 2), moldura=(255, 244, 226), peitoril=(255, 244, 226),
                   cortina=(250, 120, 110, 0.95) if i == j else None)
    for i in (0, 1):  # floreiras
        px, py = f.p(84 + i * 88, 188)
        t.forma(f.ret(60 + i * 88, 187, 48, 13, 2), (196, 98, 62), linha=2.2, sombra=3)
        fofo(t, [(px - 18, py - 3, 7, 6), (px - 6, py - 5, 8, 7), (px + 7, py - 4, 8, 7), (px + 18, py - 3, 7, 6)], (86, 184, 82), linha=1.8, sombra=3)
        for k, c in enumerate(((255, 90, 110), (255, 220, 80), (255, 90, 110), (255, 255, 255))):
            t.forma(elipse(px - 17 + k * 11.4, py - 6 - (k % 2) * 3, 3.4), c, linha=1.3, sombra=0)
    # padaria
    janela(t, f, 44, 292, 108, 58, vidro=(255, 226, 160), linha=2.4, moldura=(255, 244, 226))
    for i in range(4):  # pãezinhos na vitrine
        px, py = f.p(60 + i * 25, 341)
        with t.peca(elipse(px, py, 11, 6.6, -6), (232, 158, 78), linha=1.8, sombra=3):
            for d in (-4, 1, 6):
                t.traco(f"{px + d - 1},{py - 5} {px + d - 3.4},{py - 0.6}", 1.5, (166, 92, 40), afina=(0.6, 0.4))
    _porta(t, f, 176, 282, 50, 92, (196, 74, 62))
    _toldo(t, f, 34, 250, 202, 26, (232, 66, 62), n=11)
    with t.peca(f.ret(56, 214, 158, 30, 6), (255, 248, 228), linha=2.6, sombra=3):
        pass
    cx, cy = f.p(135, 229)
    t.pintar(t.m_texto("PADARIA", cx, cy, 25, espaco=2.0), (176, 52, 44))

    # ---- calçada e rua (não existiam: dão chão para os personagens)
    fundo(t, f"-20,{CALCADA}* 1300,{CALCADA}* 1300,694* -20,694*", [(226, 226, 238), (204, 206, 224)], CALCADA, 690)
    t.mancha(f"-20,{CALCADA}* 1190,{CALCADA}* 1210,{CALCADA + 9}* -20,{CALCADA + 9}*", (110, 104, 160), 0.38, macio=1.2)
    for x in range(-40, 1330, 74):
        t.traco(f"{x + 16},{CALCADA + 1} {x},684", 1.8, (160, 162, 190), afina=(1, 1))
    t.traco(f"-20,{CALCADA + 20} 1300,{CALCADA + 20}", 1.6, (160, 162, 190), afina=(1, 1))
    t.traco(f"-20,{CALCADA} 1300,{CALCADA}", 3.0, afina=(1, 1))
    t.mancha("-20,684* 1300,684* 1300,696* -20,696*", (176, 178, 202))
    fundo(t, "-20,696* 1300,696* 1300,740* -20,740*", [(82, 84, 108), (98, 100, 124)], 696, 722)
    t.traco("-20,684 1300,684", 2.4, afina=(1, 1))
    t.traco("-20,696 1300,696", 2.6, afina=(1, 1))
    for x in range(-10, 1300, 128):
        t.mancha(f"{x + 6},708* {x + 74},708* {x + 68},716* {x},716*", (255, 214, 84))

    # ---- árvores, postes e enfeites
    arvore(t, 1236, CALCADA + 10, 1.34)
    moita(t, 1186, CALCADA + 12, 0.92, c=(88, 192, 92))
    moita(t, 1284, CALCADA + 14, 0.95, c=(60, 168, 84))
    _poste(t, 536, CALCADA + 24, 196)
    _poste(t, 1016, CALCADA + 24, 196)
    # hidrante
    with t.em(806, CALCADA + 26):
        t.forma("-17,-22~3 17,-22~3 17,-12~3 -17,-12~3", (226, 58, 54), linha=2.4, sombra=2)
        t.forma("-10,-34* 10,-34* 10,0* -10,0*", (240, 72, 64), linha=2.6, sombra=5)
        t.forma("-12,-32* -9,-41 0,-46 9,-41 12,-32*", (240, 72, 64), linha=2.6, sombra=3)
        t.forma("-14,-3~2 14,-3~2 14,4~2 -14,4~2", (226, 58, 54), linha=2.4, sombra=2)
        t.forma(elipse(0, -17, 4.4), (255, 214, 84), linha=2.0, sombra=1)
    # vasos na porta do prédio azulado
    for x in (342, 440):
        fofo(t, [(x - 8, CALCADA - 22, 10), (x + 8, CALCADA - 22, 10), (x, CALCADA - 34, 12)], (74, 180, 84), linha=2.2, sombra=5, luz=2.5)
        t.forma(f"{x - 12},{CALCADA - 16}~2 {x + 12},{CALCADA - 16}~2 {x + 9},{CALCADA + 8}~2 {x - 9},{CALCADA + 8}~2", (206, 104, 64), linha=2.4, sombra=5)

