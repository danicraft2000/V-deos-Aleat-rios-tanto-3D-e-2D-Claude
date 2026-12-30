"""Heróis mutantes. O corpo é um desenho novo, próprio da série: os originais foram
pintados por cima de um print de outro desenho. Ficaram a pose confiante, as orelhas,
as cores e os cabelos de cada um. Caixa de desenho: mais ou menos 0..270 x 0..410."""
from .comum import *  # noqa: F401,F403

CABECA = ("112,14 147,23 169,50 177,82* 193,79 213,88 222,109 212,133 187,152 150,166 112,170"
          " 82,165 66,157* 50,160 36,155~1 46,148 47,141* 32,138 22,128~1 34,124 37,117* 31,92 38,62 57,33 84,18")


def _pata(t, x, y, lado, c, linha=3.0):
    """Patona de bicho, chão em y+42."""
    cl = escurecer(c, 0.45)
    with t.em(x, y, espelha=lado < 0):
        with t.peca("-6,-4* 6,-4* 17,1 32,-10 52,-10 69,0 80,16 82,31 74,41.6~3 44,42.6 -10,42~4 -21,36 -17,12", c, linha=linha, sombra=8, grad=False):
            t.traco("61,42 57,31 61,21", 2.6, cl, afina=(1, 0.15))
            t.traco("42,42.6 37.6,31 41,21", 2.6, cl, afina=(1, 0.15))
            t.mancha("30,-5 44,-7.4 58,-4.2 66,2.4 56,0.4 42,-2.2", (255, 255, 255), 0.30, macio=0.4)


def _emenda_perna(t, x, lado, c, r=8.4):
    """A perna entra na pata sem linha no meio."""
    with t.em(x, 350, espelha=lado < 0):
        t.mancha(f"{-r},-4* {r},-4* {r + .1},0.4 {r + 5},2.4 {r + 5},13 0,16.4 {-r - 5},14 {-r - 4},6 {-r},3", c)


def _mao_quadril(t, c, linha):
    cl = escurecer(c, 0.45)
    with t.peca("70,228 82,226 95,232 101,244 97,257 85,263 72,260 63,251 62,238", c, linha=linha, sombra=4.5):
        for a in ("99,238 91,239 86,243", "100.6,248 92,248.6 87,251", "93,259.6 88,256.6 84,257"):
            t.traco(a, 2.0, cl, afina=(1, 0.2))


def _joinha(t, x, y, c, linha, rot=0.0, esc=1.0):
    """Mão fazendo joinha."""
    cl = escurecer(c, 0.45)
    with t.em(x, y, rot=rot, esc=esc):
        with t.peca("-8,10 -10,-2 -6,-12 0,-18 1.4,-24 0,-34 4,-41 11,-41 15,-34 14.6,-25 13,-19.6* 22,-21 31,-18.6 33.4,-12.4 31,-8.6*"
                    " 36,-5.6 36.4,0.4 32.4,3* 35,7.4 33,12.6 28,14* 26,19 18,20.4 4,18.6", c, linha=linha, sombra=5):
            for a in ("31,-8.6 22,-8.4 16,-9.4", "32.4,3 23,3.2 16.6,2", "28,14 21,13.2 16,11.6"):
                t.traco(a, 2.0, cl, afina=(1, 0.2))
            t.traco("13,-19.6 10,-15 10.4,-8.6", 2.0, cl, afina=(1, 0.2))


TRONCO = "98,150* 136,150* 143,186 150,220 143,247 119,259 95,252 83,230 86,192"


def _corpo(t, c, barriga=None, pata=None, perna=None, rabo=None, linha=3.0):
    if rabo:
        rabo()
    # pernas e patas
    for x, lado, cam in ((96, -1, "103,246 98,290 96,350"), (136, 1, "128,246 134,290 136,350")):
        (pata or (lambda x, lado: _pata(t, x, 350, lado, c, linha)))(x, lado)
        if perna:
            perna(cam, x)
        else:
            tubo(t, cam, 19, 17, c, linha)
            _emenda_perna(t, x, lado, c)
    # braços (saem de trás do tronco)
    tubo(t, "100,184 68,190 45,212 55,232 80,244", 17, 15, c, linha)
    tubo(t, "130,184 150,208 172,219 193,206 203,188", 17, 14, c, linha)
    # tronco em formato de pera
    with t.peca(TRONCO, c, linha=linha, sombra=8):
        if barriga:
            t.mancha("112,182 128,184 137,206 137,232 124,247 109,243 102,222 103,198", barriga, 1.0, macio=0.3)
        t.sombra_projetada("20,130* 230,130* 214,140 187,156 150,170 112,174 60,166 20,150*", 0, 8, opac=0.55)
    _mao_quadril(t, c, linha)
    _joinha(t, 206, 176, c, linha, rot=8, esc=0.94)


def _rosto(t, iris=None, linha=3.0, canino=False, nariz=True, boca=True, sobr=None, c=(255, 255, 255)):
    sobr = sobr or LINHA
    for cx, cy, rx, ry in ((151, 74, 22.6, 36.6), (110, 79, 28.4, 40)):
        with t.peca(elipse(cx, cy, rx, ry, -8), BRANCO_OLHO, linha=linha * 0.9, sombra=0, vivo=0.12, grad=False):
            t.mancha(ler(elipse(cx, cy, rx * 1.12, ry * 1.12, -8)) + elipse(cx + 1.4, cy + 7, rx * 1.02, ry * 1.02, -8), (196, 200, 226), 0.85, macio=0.6, regra=1)
    if iris:
        pupila(t, 124.6, 84, 10.6, 16, iris, linha=2.0)
        pupila(t, 156, 79, 9.0, 15, iris, linha=2.0)
    else:
        pupila_preta(t, 124.6, 84, 9.6, 15.6, -8)
        pupila_preta(t, 156, 79, 8.4, 15, -8)
    t.traco("82,37 91,27.6 103,24 116,28", 5.4, sobr, afina=(0.25, 0.3))
    t.traco("138,26 148,19 158,20 167,29", 5.0, sobr, afina=(0.3, 0.25))
    if boca:
        with t.peca("85,123* 101,136 126,142.6 154,141 181,133.4 203,119* 197,136 177,150 149,158 121,156 99,145*", (255, 255, 255), linha=2.6, sombra=0, grad=False):
            t.mancha("80,116* 101,132 126,139 154,137.6 181,130 206,114* 206,122* 181,137 154,144.6 126,146 101,140*", (186, 186, 220), 0.7, macio=0.6)
            for a in ("110,136 107,152", "129,140 128,158", "149,140 150,158", "168,135 171,154", "185,129 189,144"):
                t.traco(a, 1.3, (150, 150, 180), afina=(0.8, 0.5), opac=0.9)
        if canino:
            t.forma("102,135.6* 115,139.8* 108,153~1", (255, 255, 255), linha=2.0, sombra=0, grad=False)
        t.traco("77.6,125 82,120 88,120 92.6,124.4", 2.8, LINHA, afina=(0.3, 0.4))
        t.traco("126,163.6 138,165.2 150,162.8", 2.0, escurecer(c, 0.45), afina=(0.2, 0.2))
    if nariz:
        with t.peca(elipse(204, 96, 19, 13, -10), (44, 38, 50), linha=2.4, sombra=0):
            t.mancha(elipse(199, 90.6, 10.6, 4.4, -12), (255, 255, 255), 0.92)
            t.mancha(elipse(214.6, 99.6, 2.6, 1.8, -12), (255, 255, 255), 0.55)
        t.traco("207,110 207.6,117 203,122", 2.6, LINHA, afina=(1, 0.5))


def _cabeca(t, c, linha=3.2, grad=None):
    with t.peca(CABECA, c, linha=linha, sombra=13, grad=grad):
        t.mancha(elipse(66, 60, 13, 8, -48), (255, 255, 255), 0.30, macio=4)


def _topete(t, c):
    """Uns fiozinhos em pé no alto da cabeça."""
    t.forma("84,27* 74,18 62,12~1 76,10.6 84,14* 78,4 74,-6~1 88,2 96,9* 96,2 99,-5~1 106,3 113,14.4*", c, linha=2.8, sombra=0, grad=False)
    t.mancha("86.6,30* 87,18* 96,12.6 108,12 115,15.6* 115,30*", c)


def dani_cachorro(t):
    BR, BR_L = (250, 250, 253), (150, 146, 178)

    def rabo():
        with t.peca("100,240 84,262 58,272 34,262 24,240~3 40,246 58,250 78,240 92,226", BR, linha=3.0, sombra=5):
            t.traco("34,252 52,260 70,256", 1.8, BR_L, afina=(0.2, 0.2))
    _corpo(t, BR, rabo=rabo)
    # orelha de trás dobrada
    with t.peca("136,24* 148,6 168,-3 190,4 207,24 215,55~7 196,59 178,56~7 172,44*", BR, linha=3.2, sombra=7):
        t.traco("150,16 168,10 186,20 196,38", 2.0, BR_L, afina=(0.2, 0.2))
    _cabeca(t, BR)
    _topete(t, BR)
    # orelha da frente dobrada
    with t.peca("63,36* 44,28 20,32 4,50 -3,78 5,106~8 26,103 44,92~6 54,70", BR, linha=3.2, sombra=8):
        t.traco("16,54 28,44 44,42", 2.0, BR_L, afina=(0.2, 0.2))
        t.traco("12,86 22,90 32,87", 2.0, BR_L, afina=(0.2, 0.2))
    bochecha(t, 72, 112, 12, 8)
    _rosto(t, (36, 72, 250), c=BR)


def samu_cachorro(t):
    V, V_L = (222, 26, 30), (128, 6, 18)

    def rabo():
        t.forma("100,236 88,262 60,274 30,264 12,240 6,212~3 22,234 42,250 64,252 84,240 94,224", V, linha=3.0, sombra=5)
    _corpo(t, V, rabo=rabo)
    # orelhão de trás voando
    with t.peca("134,22* 150,0 176,-8 204,2 226,28 240,62 244,92 232,102 218,94 204,74 190,58 172,48*", V, linha=3.2, sombra=8):
        t.traco("160,10 186,14 208,36 224,68", 2.2, V_L, afina=(0.2, 0.2))
        t.mancha("164,2 184,1 202,12 192,10 176,8", (255, 255, 255), 0.35, macio=0.4)
    _cabeca(t, V)
    _topete(t, V)
    # orelhão da frente caído
    with t.peca("70,32* 48,26 24,36 8,60 0,94 2,128 14,152 28,150 38,128 44,100 54,72", V, linha=3.2, sombra=8):
        t.traco("20,70 14,96 15,126", 2.2, V_L, afina=(0.2, 0.2))
        t.mancha("28,42 42,36 54,38 42,42 30,50", (255, 255, 255), 0.35, macio=0.4)
    _rosto(t, (238, 34, 30), sobr=(70, 4, 14), c=V)


def rafa_raposa(t):
    A, A_L, CL = (255, 184, 66), (190, 106, 14), (255, 226, 160)
    rosa = (255, 140, 138)
    g = ("reto", 0, -22, 0, 170, [(0, clarear(A, 0.10)), (0.5, A), (1, A)])

    def rabo():
        with t.peca("96,244 66,252 30,244 8,216 6,184 20,158~3 32,176 40,196 56,212 76,220 94,222", A, linha=3.0, sombra=7):
            t.mancha("0,140* 44,140* 38,188* 30,180* 26,192* 18,184* 12,197* 0,190*", CL)
            t.traco("34,222 50,232 70,236", 2.0, A_L, afina=(0.2, 0.2))
    _corpo(t, A, barriga=CL, rabo=rabo)
    with t.peca("128,24* 146,-6 170,-28 196,-44~3 202,-16 198,22 184,62*", A, linha=3.2, sombra=7):
        with t.peca("152,14* 168,-8 188,-26~2 190,0 184,26 176,44*", rosa, linha=2.2, sombra=4):
            t.traco("162,20 172,6 180,-6", 1.6, (206, 84, 96), afina=(0.2, 0.2))
    orelha = "92,19* 58,2 22,-14 -14,-22~3 -2,14 14,46 38,88* 80,80*"
    t.forma(orelha, A, linha=3.2, sombra=0, grad=g)
    _cabeca(t, A, grad=g)
    fundir(t, CABECA, orelha, A, 3.2, grad=g)
    with t.peca("66,28* 40,12 10,-2~2 18,22 30,42 42,58*", rosa, linha=2.2, sombra=4):
        t.traco("50,38 36,26 26,16", 1.6, (206, 84, 96), afina=(0.2, 0.2))
    _topete(t, clarear(A, 0.05))
    for a in ("40,112 52,113 62,117", "41,124 53,123 63,125"):
        t.traco(a, 2.0, A_L, afina=(0.3, 0.1))
    _rosto(t, (238, 34, 30), canino=True, sobr=(120, 58, 10), c=A)


def lc_ursinho(t):
    C = (166, 168, 178)
    VERDE, VERDE_L = (66, 224, 52), (16, 124, 34)

    def rabo():
        t.forma("100,232 86,254 68,262 54,254 54,240 68,232 86,226", C, linha=3.0, sombra=5)
    _corpo(t, C, rabo=rabo)
    with t.peca("140,26 150,4 172,-4 194,4 204,24 196,46 176,54", C, linha=3.2, sombra=7):
        t.mancha("156,22 166,10 182,10 190,24 184,38 170,42", (198, 200, 210), 1.0, macio=0.3)
    _cabeca(t, C)
    with t.peca("58,40 38,32 14,40 2,62 6,88 24,100 42,92 50,66", C, linha=3.2, sombra=7):
        t.mancha("36,46 20,52 12,66 16,82 28,87 38,76 42,60", (198, 200, 210), 1.0, macio=0.3)
    # cabelo verde espetado (o mesmo jeitão da versão normal)
    with t.peca("62,38* 58,24 46,14~1.5 64,14 74,18* 70,0 62,-14~1.5 82,-4 92,6* 94,-14 104,-32~1.5 112,-12 114,2*"
                " 124,-12 140,-22~1.5 138,-4 134,8* 146,2 160,4~1.5 150,14 140,24* 122,17 100,17 80,24", VERDE, linha=3.0, sombra=5):
        for a in ("72,28 66,14 62,6", "90,20 84,4 78,-4", "108,16 105,-4 104,-16", "124,18 126,2 131,-8"):
            t.traco(a, 2.4, VERDE_L, afina=(0.8, 0.1))
        t.traco("96,4 100,-8 104,-20", 2.4, (190, 255, 160), afina=(0.1, 0.1), opac=0.8)
    _rosto(t, None, sobr=(58, 58, 74), c=C)


def leo_galo(t):
    C = (208, 210, 220)
    AM, AM_L = (255, 206, 24), (184, 112, 0)
    VM, VM_L = (232, 30, 34), (130, 6, 20)

    def rabo():
        for p in ("96,240 60,250 26,244 4,226~2 32,224 62,222 94,226", "94,234 58,232 24,214 8,188~2 36,198 66,208 94,216",
                  "94,226 64,212 40,186 32,156~2 56,174 78,194 96,206"):
            with t.peca(p, C, linha=3.0, sombra=5):
                pass
        for a in ("26,234 50,237 76,236", "26,204 48,218 74,224", "42,172 56,192 76,208"):
            t.traco(a, 2.0, (140, 140, 160), afina=(0.2, 0.2))

    def perna(cam, x):
        tubo(t, cam, 17, 13, AM, 3.0)
        lado = -1 if x < 115 else 1
        _emenda_perna(t, x, lado, AM, 6.4)
        xx = 100 if lado < 0 else 131
        t.forma(f"{xx - 14},240* {xx + 14},240* {xx + 13},276 {xx + 9 - lado},292~1 {xx + 4},281* {xx - lado},296~1 {xx - 5},282* {xx - 10 - lado},292~1 {xx - 14},274",
                C, linha=3.0, sombra=5)

    def pata(x, lado):
        with t.em(x, 350, espelha=lado < 0):
            with t.peca("-5,-4* 5,-4* 15,1 32,-7 52,-5 69,5 79,20 80,33 70,41.6~3 44,42.6 -10,42~4 -20,35 -16,12", AM, linha=3.0, sombra=8, grad=False):
                t.traco("58,42 53,30 57,19", 2.8, AM_L, afina=(1, 0.15))
                t.traco("37,42.6 32,30 36,19", 2.8, AM_L, afina=(1, 0.15))
                for a in ("18,5 26,8 32,5", "20,11.4 28,15 34,13"):
                    t.traco(a, 1.8, AM_L, afina=(0.2, 0.2))
                t.mancha("30,-2 44,-3.4 58,1 64,6 54,4 42,1.6", (255, 255, 255), 0.40, macio=0.4)
            for gx, gy, r in ((78, 33, -8), (55, 37, 4), (33.6, 38, 6)):
                with t.em(gx, gy, rot=r):
                    t.forma("-7,3.6* -7.4,-3 -1,-7 5,-3.4 9,6.6~1 1,5.6", (252, 252, 255), linha=2.2, sombra=2)

    _corpo(t, C, rabo=rabo, perna=perna, pata=pata)
    # crista (atrás e por cima da cabeça)
    with t.peca("66,44 60,22 66,4 80,-4 89,6* 88,-14 100,-30 114,-24 117,-6* 126,-20 142,-24 152,-12 146,4* 158,2 168,12 164,28 150,38 110,30", VM, linha=3.2, sombra=6):
        for a in ("74,22 72,10 76,4", "102,14 99,-4 104,-16", "136,16 136,0 141,-10"):
            t.traco(a, 2.4, VM_L, afina=(0.6, 0.1))
        t.mancha("93,-6 97,-18 105,-23 101,-12 98,-2", (255, 255, 255), 0.45, macio=0.3)
    with t.peca("112,14 147,23 169,50 178,84 184,112 172,142 146,163 112,170 82,165 66,157* 50,160 36,155~1 46,148 47,141* 32,138 22,128~1 34,124 37,117* 31,92 38,62 57,33 84,18",
                C, linha=3.2, sombra=13):
        t.mancha(elipse(64, 62, 15, 10, -48), (255, 255, 255), 0.45, macio=4)
        for a in ("56,122 64,128 73,126", "62,136 70,142 79,140", "92,154 100,159 109,156"):
            t.traco(a, 2.0, (140, 140, 160), afina=(0.2, 0.2))
    # barbela
    with t.peca("150,146 162,150 166,166 158,182 146,178 142,162", VM, linha=2.8, sombra=5):
        t.mancha("148,155 153,154 153,166 149,167", (255, 255, 255), 0.4, macio=0.3)
    _rosto(t, None, nariz=False, boca=False, sobr=(58, 58, 74), c=C)
    # bico sorrindo
    with t.peca("128,128* 142,134 166,136 190,130 176,148 156,158 138,152", (255, 178, 10), linha=2.8, sombra=5):
        t.mancha("130,130* 150,138 188,131* 176,142 152,146 136,142", (120, 16, 30), 1.0)
        t.mancha("146,142 158,141 168,143 160,148 150,148", (240, 90, 100), 1.0)
    with t.peca("121,124* 132,112 150,104 170,104 192,112 214,126~3 196,134 170,139 144,137 128,130", AM, linha=3.0, sombra=5):
        t.mancha("138,114 152,108.6 168,108.6 160,112.6 146,116", (255, 255, 255), 0.6, macio=0.4)
        t.traco("176,113 182,113.6 185,116", 2.2, AM_L, afina=(0.5, 0.5))
    t.traco("113,121 118.6,119 123,124 124,130", 2.6, LINHA, afina=(0.3, 0.6))
