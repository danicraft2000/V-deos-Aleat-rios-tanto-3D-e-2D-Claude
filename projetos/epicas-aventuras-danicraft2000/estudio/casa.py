"""A casa da família em 1995: a sala com TV de tubo, videogame, calendário e o laboratório lá longe na janela."""
import math

import numpy as np

from . import herois
from .cenarios import TRACO, fundo
from .comum import *  # noqa: F401,F403
from .curvas import Cam
from .efeitos import CIANO, luz, raio

CHAO_SALA = 548
MADEIRA, MADEIRA_L = (170, 104, 62), (98, 52, 32)


def dani_crianca(t, vista="frente", cara="normal"):
    """O DANICRAFT2000 criança: a mesma roupa, sem barba e com a cabeça maior."""
    herois._dani_corpo(t, False)
    with junta(t, "cabeca"), t.em(centro=(357, 424), esc=1.24):
        herois.dani_cabeca(t, cara, barba=False)


def _ceu_da_janela(t, noite_):
    cores = [(18, 26, 84), (40, 92, 200), (130, 224, 255)] if noite_ else [(96, 92, 190), (244, 130, 120), (255, 214, 130)]
    fundo(t, "60,90* 372,90* 372,384* 60,384*", cores, 100, 330)
    if noite_:
        luz(t, 232, 120, 150, CIANO, 0.9)
    nuvens = ((104, 150, 60, 15), (150, 138, 54, 16), (304, 160, 64, 15), (338, 146, 40, 14), (214, 128, 50, 12)) if noite_ else ((120, 168, 46, 9), (158, 162, 34, 9), (300, 146, 50, 9), (332, 152, 30, 7))
    cam = Cam([])
    for x, y, rx, ry in nuvens:
        cam = cam + elipse(x, y, rx, ry)
    t.mancha(cam, (28, 40, 110) if noite_ else (255, 190, 170), 0.95 if noite_ else 0.75)


def _janela(t, tempo, ceu=None, vento=None):
    """A janela mostra o laboratório bem longe. tempo: 'tarde' ou 'tempestade'.
    No filme, ceu(t) pinta o céu se mexendo, e vento diz quanto cada altura da cortina voa."""
    noite_ = tempo == "tempestade"
    t.forma(ret(66, 92, 366, 384, 6), (232, 226, 214), linha=3.2, sombra=5)
    with t.peca(ret(80, 106, 352, 370, 3), (250, 170, 110), linha=2.8, sombra=0, grad=False):
        if ceu:
            ceu(t)
        else:
            _ceu_da_janela(t, noite_)
        # o laboratório, só a silhueta
        lab = (14, 18, 52) if noite_ else (92, 48, 104)
        t.mancha("204,290* 206,226* 212,214 232,206 252,214 258,226* 260,290*", lab)
        t.mancha("182,290* 184,236* 204,234* 204,290*", lab)
        t.mancha("260,290* 260,222* 276,224* 278,290*", lab)
        t.traco("232,208 232,194", 2.6, lab, afina=(1, 1))
        for x, y in ((218, 226), (232, 224), (246, 226), (194, 243), (268, 234), (268, 243)):
            t.mancha(elipse(x, y, 2.4), (150, 246, 255) if noite_ else (255, 224, 120))
        t.mancha(elipse(232, 192, 3), (255, 70, 60))
        serra = "60,300* 100,276 140,292 176,262 232,250 288,262 320,288 352,274 372,284* 372,384* 60,384*"
        t.mancha(serra, (26, 36, 88) if noite_ else (150, 84, 134))
        if noite_ and not ceu:
            m = t.m_forma("230,192* 234,192* 239,90* 225,90*")
            t.pintar(m.engorda(4 * t.k).desfoca(7 * t.k), CIANO, 0.9, "tela")
            t.pintar(m, (240, 254, 255))
            raio(t, 118, 150, 98, 262, 3.4, semente=4, galhos=3)
            raio(t, 318, 150, 340, 268, 3.4, semente=8, galhos=3)
        frente = "60,330* 120,312 190,326 260,310 330,326 372,316* 372,384* 60,384*"
        t.mancha(frente, (18, 28, 70) if noite_ else (92, 74, 126))
        t.mancha("90,106* 150,106* 96,370* 60,370*", (255, 255, 255), 0.10)
        t.mancha("190,106* 214,106* 158,370* 134,370*", (255, 255, 255), 0.10)
    for cam in ("216,106 216,370", "80,238 352,238"):
        t.traco(cam, 9.0, afina=(1, 1))
        t.traco(cam, 4.0, (232, 226, 214), afina=(1, 1))
    t.forma(ret(56, 378, 376, 394, 4), (232, 226, 214), linha=3.0, sombra=4)
    # cortina e varão
    t.traco("34,84 398,84", 9.4, afina=(1, 1))
    t.traco("34,84 398,84", 4.6, (214, 170, 90), afina=(1, 1))
    for s in (1, -1):
        def voa(cam):
            return mexe_pontos(cam, lambda x, y: (x + s * vento(y, s), y)) if vento else cam
        with t.em(216, 0, espelha=s < 0):
            with t.peca(voa("-174,86* -100,86* -104,150 -116,210 -140,262~4 -152,330 -140,420* -186,424* -182,300 -184,180"), (70, 146, 122), linha=3.0, sombra=9):
                for a in ("-156,92 -160,170 -162,256", "-134,92 -138,160 -148,246", "-114,92 -120,150 -134,226", "-172,284 -170,340 -172,412", "-160,284 -158,340 -156,412"):
                    t.traco(voa(a), 2.2, (32, 86, 74), afina=(0.6, 0.2))
            t.forma(voa("-188,254~5 -138,250~5 -136,268~5 -188,272~5"), (255, 206, 92), linha=2.6, sombra=3)
    for x in (30, 402):
        t.forma(elipse(x, 84, 9), (255, 206, 92), linha=2.8, sombra=3)


def _folhinha(t, ano):
    """Uma folha do calendário."""
    t.forma(ret(-54, -70, 54, 72, 4), (255, 252, 242), linha=2.8, sombra=5)
    t.forma(ret(-54, -70, 54, -8, 4), (226, 44, 52), linha=2.8, sombra=4)
    t.pintar(t.m_texto(ano, 0, -38, 45), (255, 255, 255))
    for j in range(4):
        for i in range(7):
            t.mancha(ret(-45 + i * 13.4, 2 + j * 16, -36 + i * 13.4, 12 + j * 16, 1.5), (226, 44, 52) if i == 0 else (120, 112, 140), 0.85)


def _calendario(t, ano="1995", virando=()):
    """virando: folhas que estão subindo, (ano, quanto já virou de 0 a 1), da mais nova para a mais velha."""
    with t.em(462, 176, rot=-2.5):
        t.traco("-22,-70 0,-88 22,-70", 2.4, afina=(1, 1))
        t.forma(elipse(0, -88, 3.6), (255, 206, 92), linha=2.0, sombra=0)
        _folhinha(t, ano)
        for velho, u in virando:
            alto = math.cos(math.pi * u)
            with t.em(rot=-7 * math.sin(math.pi * u), esc=(1 + 0.10 * math.sin(math.pi * u), alto), centro=(0, -70)):
                if alto > 0.04:
                    _folhinha(t, velho)
                elif alto < -0.04:  # o verso da folha, já do lado de lá
                    t.forma(ret(-54, -70, 54, 72, 4), (232, 226, 222), linha=2.8, sombra=5)


def _sofa(t):
    c, l_ = (232, 122, 72), (140, 54, 34)
    t.mancha(elipse(556, 612, 330, 24), (60, 20, 40), 0.32, macio=5)
    with t.peca("292,378~26 390,356 556,350 722,356 820,378~26 828,470 820,560* 292,560* 284,470", c, linha=3.4, sombra=12):
        t.traco("556,352 556,470", 2.6, l_, afina=(0.6, 0.6))
        t.traco("312,390 400,370 520,364", 4.6, (255, 190, 150), afina=(0.2, 0.2), opac=0.8)
    for x0, x1 in ((330, 554), (558, 782)):
        t.forma(f"{x0},474~14 {(x0 + x1) / 2},466 {x1},474~14 {x1 + 2},516~10 {x0 - 2},516~10", clarear(c, 0.10), linha=3.0, sombra=6)
    t.forma("318,512* 794,512* 798,588~5 314,588~5", escurecer(c, 0.10), linha=3.2, sombra=8)
    for s in (1, -1):
        with t.em(556, 0, espelha=s < 0):
            t.forma("-288,446 -276,428 -250,424 -232,440 -228,470 -230,590~6 -282,590~6 -286,500", c, linha=3.4, sombra=9)
            t.traco("-272,450 -262,440 -248,440", 4.0, (255, 190, 150), afina=(0.2, 0.2), opac=0.8)
            t.forma(ret(-274, 588, -250, 604, 3), MADEIRA, linha=2.8, sombra=3)


TELA_TV = "950,306~22 1034,298 1118,303~22 1124,376 1120,448~22 1034,455 948,450~22 943,378"


def _chuvisco(t, semente=5):
    """A TV fora do ar."""
    t.mancha("920,280* 1150,280* 1150,480* 920,480*", (150, 226, 255))
    r = np.random.default_rng(semente)
    for y in range(296, 460, 5):
        x = 940.0
        while x < 1128:
            w = r.uniform(3, 13)
            t.mancha(ret(x, y, x + w, y + 4), ((236, 252, 255), (40, 70, 130), (96, 170, 230))[r.integers(3)], 0.85)
            x += w


def _joguinho(t, s=0.0):
    """Um joguinho de pular plataforma. s: segundos de jogo. Tudo anda de pixel em pixel, como nos videogames antigos."""
    andou = 4.0 * int(s * 17)
    a = andou % 240
    fundo(t, "920,280* 1150,280* 1150,480* 920,480*", [(36, 70, 190), (96, 190, 255)], 296, 440)
    for x, y in ((962, 326), (1066, 318)):
        x = 930 + (x - 930 - 2.0 * int(andou / 8)) % 230
        for dx, dy, w in ((0, 0, 30), (8, -7, 16)):
            t.mancha(ret(x + dx, y + dy, x + dx + w, y + dy + 8), (255, 255, 255))
    for x in range(940, 1130 + (16 if s else 0), 16):
        x -= andou % 16
        t.mancha(ret(x, 428, x + 15, 443), (196, 98, 50))
        t.mancha(ret(x, 428, x + 15, 433), (76, 206, 82))
        t.mancha(ret(x, 444, x + 15, 460), (150, 68, 40))
    for v in (0, 240) if s else (0,):  # a plataforma vem vindo, e as moedas somem quando ele passa
        for x in (1056, 1072, 1088):
            t.mancha(ret(x - a + v, 380, x - a + v + 15, 393), (255, 190, 50))
        for x in (1060, 1076, 1092):
            if x - a + v > 1016:
                t.mancha(elipse(x - a + v + 3, 368, 4.6 * (1 if int(s * 8) % 2 == 0 else 0.45), 6), (255, 236, 90))
    # o herói do joguinho: um bonequinho de chapéu, em quadradinhos
    if 8 <= a < 44:
        u = (a - 8) / 36
        y = -46 * u - 130 * u * (1 - u)
    else:
        y = -46.0 if 44 <= a < 104 else -46 * (1 - ((a - 104) / 28) ** 2) if 104 <= a < 132 else 0.0
    y = 388 + 4 * round(y / 4)
    passo = 0 if s == 0 or y != 388 and not 44 <= a < 104 else (0, 3)[int(s * 9) % 2]
    for dx, dy, w, h, c in ((4, 0, 16, 5, (110, 110, 124)), (0, 5, 24, 4, (110, 110, 124)), (4, 9, 16, 11, (255, 206, 160)), (2, 20, 20, 12, (122, 44, 224)),
                            (3 + passo, 32, 7, 6 - passo, (40, 80, 220)), (14 - passo, 32, 7, 6, (40, 80, 220))):
        t.mancha(ret(1000 + dx, y + dy, 1000 + dx + w, y + dy + h), c)


def _vidro_tv(t, m):
    """O reflexo e a beirada do vidro da TV."""
    with t.recorte(m):
        t.mancha("948,306* 1010,298* 966,452* 940,452*", (255, 255, 255), 0.20)
        t.mancha("1026,298* 1044,298* 1000,456* 982,456*", (255, 255, 255), 0.16)
    t.traco(TELA_TV, 3.0, afina=None, fechado=True)


def _tv(t, tempo):
    noite_ = tempo == "tempestade"
    # estante
    t.mancha(elipse(1062, 640, 190, 20), (60, 20, 40), 0.35, macio=4)
    with t.peca(ret(900, 486, 1226, 634, 6), MADEIRA, linha=3.4, sombra=10):
        t.traco("904,502 1222,502", 2.4, MADEIRA_L, afina=(1, 1))
        for a in ("920,512 1010,510 1110,514", "1130,626 1180,624 1214,627"):
            t.traco(a, 1.8, MADEIRA_L, afina=(0.2, 0.2), opac=0.7)
    with t.peca(ret(916, 516, 1068, 618, 4), (92, 50, 34), linha=2.8, sombra=0):
        t.sombra_projetada(ret(900, 500, 1226, 516), 0, 10, opac=0.7)
        # videogame de cartucho, com os controles
        t.forma("928,592~5 1056,592~5 1052,614~4 932,614~4", (196, 198, 214), linha=2.6, sombra=5)
        t.forma("962,580~3 1022,580~3 1024,594* 960,594*", (108, 84, 190), linha=2.4, sombra=3)
        t.mancha(ret(940, 602, 958, 607, 2), (226, 44, 52))
        t.mancha(ret(1030, 602, 1046, 607, 2), (120, 122, 146))
    with t.peca(ret(1080, 516, 1212, 618, 4), (92, 50, 34), linha=2.8, sombra=0):
        t.sombra_projetada(ret(900, 500, 1226, 516), 0, 10, opac=0.7)
        for i, (c, h) in enumerate((((226, 44, 52), 74), ((36, 110, 220), 78), ((255, 206, 60), 70), ((46, 178, 74), 76), ((236, 236, 246), 72), ((138, 66, 226), 78))):
            x = 1088 + i * 18
            t.forma(ret(x, 616 - h, x + 16, 616, 2), c, linha=2.2, sombra=3)
            t.mancha(ret(x + 3, 616 - h + 12, x + 13, 616 - h + 34, 1), (255, 252, 242), 0.9)
    # TV de tubo
    for a in ("1062,262 1010,164", "1066,262 1130,158"):
        t.traco(a, 5.4, afina=(1, 1))
        t.traco(a, 2.0, (214, 218, 232), afina=(1, 1))
    for x, y in ((1010, 164), (1130, 158)):
        t.forma(elipse(x, y, 5), (214, 218, 232), linha=2.2, sombra=0)
    t.forma("1030,270* 1036,254~4 1092,254~4 1098,270*", (60, 48, 60), linha=2.8, sombra=3)
    for x in (944, 1160):
        t.forma(ret(x, 474, x + 26, 488, 2), (60, 48, 60), linha=2.6, sombra=0)
    with t.peca("922,274~10 1204,268~10 1210,478~10 918,480~10", MADEIRA, linha=3.6, sombra=10):
        t.traco("930,284 1040,281 1190,278", 3.0, (232, 176, 126), afina=(0.2, 0.2), opac=0.8)
    t.forma("936,290~14 1132,286~14 1136,464~14 934,466~14", (54, 46, 60), linha=3.0, sombra=5)
    m = t.m_forma(TELA_TV)
    with t.recorte(m):
        if noite_:
            _chuvisco(t)
        else:
            _joguinho(t)
    _vidro_tv(t, m)
    for y in (312, 352):
        with t.em(1170, y):
            t.forma(elipse(0, 0, 14), (232, 226, 214), linha=2.6, sombra=4)
            t.traco("0,0 6,-9", 3.0, afina=(1, 1))
    for i in range(6):
        t.traco(f"1152,{386 + i * 12} 1190,{385 + i * 12}", 3.6, MADEIRA_L, afina=(0.8, 0.8))


def sala(t, tempo="tarde"):
    """A sala. tempo: 'tarde' (tudo bem) ou 'tempestade' (a noite em que tudo mudou)."""
    t.cor_linha = TRACO
    fundo(t, "-60,-60* 1340,-60* 1340,600* -60,600*", [(255, 222, 158), (248, 200, 134)], 0, 540)
    for x in range(-60, 1340, 64):
        t.mancha(ret(x, -60, x + 30, 560), (255, 238, 196), 0.55)
    for x in range(-60, 1340, 64):  # florzinhas do papel de parede
        for y in range(20, 540, 74):
            for a in range(0, 360, 90):
                with t.em(x + 47, y + (x // 64 % 2) * 37, rot=a):
                    t.mancha(elipse(0, -5, 2.6, 4), (236, 150, 96), 0.55)
    fundo(t, f"-60,{CHAO_SALA}* 1340,{CHAO_SALA}* 1340,780* -60,780*", [(196, 122, 74), (150, 84, 52)], CHAO_SALA, 720)
    for i, y in enumerate((574, 606, 646, 694)):
        t.traco(f"-60,{y} 1340,{y}", 2.0, (110, 58, 40), afina=(1, 1), opac=0.7)
        for x in range(-40 + i * 90, 1340, 260):
            t.traco(f"{x},{(CHAO_SALA, 574, 606, 646)[i]} {x - 14},{y}", 2.0, (110, 58, 40), afina=(1, 1), opac=0.7)
    t.forma(ret(-60, CHAO_SALA - 20, 1340, CHAO_SALA, 0), (255, 246, 226), linha=2.8, sombra=5)
    # quadro com um desenho de criança
    with t.em(620, 172, rot=2):
        t.forma(ret(-70, -52, 70, 52, 4), (214, 150, 74), linha=3.0, sombra=5)
        with t.peca(ret(-58, -40, 58, 40, 1), (255, 253, 244), linha=2.2, sombra=0, grad=False):
            t.mancha("-60,18 -20,12 20,20 60,14* 60,44* -60,44*", (96, 200, 96))
            t.mancha(elipse(38, -20, 11), (255, 206, 50))
            t.forma("-34,20* -34,-8* 2,-8* 2,20*", (250, 120, 110), linha=1.8, sombra=0)
            t.forma("-40,-7* -16,-28* 8,-7*", (90, 130, 230), linha=1.8, sombra=0)
            for x, h, c in ((16, 24, (34, 160, 90)), (28, 22, (226, 60, 150)), (39, 15, (122, 44, 224))):
                t.forma(elipse(x, 22 - h, 4.6), (255, 206, 160), linha=1.4, sombra=0)
                t.forma(ret(x - 4, 26 - h, x + 4, 26, 1.5), c, linha=1.4, sombra=0)
    _janela(t, tempo)
    _calendario(t)
    # tapete
    t.forma(elipse(566, 660, 440, 54), (196, 52, 66), linha=3.0, sombra=0)
    t.traco(elipse(566, 660, 414, 47), 4.0, (255, 214, 120), afina=None, fechado=True)
    t.mancha(elipse(566, 660, 330, 34), (222, 82, 84))
    # abajur de pé
    t.traco("842,318 842,604", 8.4, afina=(1, 1))
    t.traco("842,318 842,604", 3.6, (214, 170, 90), afina=(1, 1))
    t.forma(elipse(842, 608, 34, 9), (214, 170, 90), linha=3.0, sombra=3)
    t.forma("812,238~4 872,238~4 894,324~4 790,324~4", (255, 236, 160) if tempo == "tarde" else (206, 176, 130), linha=3.0, sombra=7)
    _sofa(t)
    _tv(t, tempo)
    if tempo == "tarde":
        luz(t, 842, 300, 250, (255, 226, 140), 0.62)
        luz(t, 1034, 378, 190, (150, 210, 255), 0.30)
    t.cor_linha = LINHA


TUDO_FITA = "-60,-60* 1340,-60* 1340,780* -60,780*"


def fita_de_video(t, texto="1995", tinta=(255, 226, 186)):
    """Cara de fita de vídeo antiga: tom quente, linhas da TV, cantos escuros e os letreiros."""
    t.mancha(TUDO_FITA, tinta, 0.55, modo="mult")
    fita_linhas(t)
    fita_letreiro(t, "PLAY", 78, 62, 38, "lm")
    fita_letreiro(t, texto, 1210, 660, 58, "rm")
    t.mancha("52,46* 68,62* 52,78*", (255, 255, 255))


def fita_linhas(t, semente=3):
    """As linhas da TV, os cantos escuros e os riscos da fita gasta."""
    k = t.k
    for y in range(-2, 724, 6):
        t.mancha(ret(-60, y, 1340, y + 2), (40, 20, 50), 0.10)
    fora = t.m_forma(TUDO_FITA).menos(t.m_forma(elipse(640, 360, 800, 480)).desfoca(110 * k))
    t.pintar(fora, (30, 12, 34), 0.75)
    r = np.random.default_rng(semente)
    for y in (96, 100, 655, 660, 664):
        x = r.uniform(-20, 200)
        while x < 1290:
            w = r.uniform(20, 170)
            t.mancha(ret(x, y, x + w, y + 1.8), (255, 255, 255), r.uniform(0.12, 0.42))
            x += w + r.uniform(10, 190)


def fita_letreiro(t, txt, x, y, tam, ancora):
    """Letra de videocassete, com as cores um pouco fora do lugar."""
    k = t.k
    m = t.m_texto(txt, x, y, tam, ancora=ancora, espaco=3)
    t.pintar(m.desloca(3 * k, 3 * k), (30, 10, 40), 0.8)
    t.pintar(m.desloca(-1.6 * k, 0), (255, 60, 90), 0.7)
    t.pintar(m.desloca(1.6 * k, 0), (60, 220, 255), 0.7)
    t.pintar(m, (255, 255, 255))
