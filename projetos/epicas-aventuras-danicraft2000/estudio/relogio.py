"""O Relógio de Poder: o relógio digital de cada amigo, depois que o raio azul acertou.

É um desenho próprio da série. A caixa é a de um relógio digital de 1995 e a tampa tem o raio do
logo. Quando ela abre, o bicho do herói aparece em pixels na tela, com a energia embaixo. O botão
em forma de raio faz a transformação.
"""
import math

from .comum import *  # noqa: F401,F403
from .efeitos import CIANO
from .elenco import ELENCO
from .herois import CINZA, CINZA_L, MAG, MAG_L, ROXO, ROXO_L, VERDE, VERDE_L, BR, BR_L

ACO, ACO_E, PRETO = (112, 118, 150), (46, 48, 76), (20, 16, 38)
AMARELO = (255, 208, 30)
RAIO = "18,-100* -44,14* -8,8* -26,100* 48,-22* 10,-14* 46,-88*"

# Carinhas em pixels: só a metade da esquerda, a outra é o espelho.
# K contorno, C cor do bicho, S focinho, P orelha por dentro, V cabelo, R crista, Y bico
BICHOS = {
    "danicraft2000": ({"C": (255, 255, 255)}, (
        "....KKKK", ".KKKCCCC", "KCCKCCCC", "KCCKCCCC", "KCCKCCKC", "KCCKCCKC", "KCCKCCCC", "KCCKCCCK", ".KKKCCKK", "...KCCCK", "...KCCKC", "....KCCK", ".....KKK")),
    "samu_gamer": ({"C": (255, 58, 58)}, (
        "....KKKK", "..KKCCCC", ".KCKCCCC", "KCCKCCCC", "KCCKCCKC", "KCCKCCKC", "KCCKCCCC", "KCCKCCCK", "KCCKCCKK", "KCCKCCCK", "KCCKCCKC", ".KK.KCCK", ".....KKK")),
    "rafa_pro_rei": ({"C": (255, 196, 84), "P": (255, 130, 150)}, (
        ".K......", "KPK.....", "KPPKKKKK", "KPCCCCCC", "KCCCCCCC", "KCCCCKCC", "KCCCCKCC", "KCCCCCCC", "KCCCCCCP", "KCCCCKCK", "KCCCCCKC", ".KCCCCCC", "..KKKKKK")),
    "lcjunior2": ({"C": (178, 178, 186), "V": (70, 240, 50), "S": (226, 226, 232)}, (
        ".....V.V", ".KK.VVVV", "KCCKKVVV", "KCCCCCCC", ".KCCCCCC", ".KCCCKCC", ".KCCCKCC", ".KCCCCCC", ".KCCCSSK", ".KCCSSSK", ".KCCSSKS", "..KCCSSS", "...KKKKK")),
    "leo": ({"C": (226, 226, 232), "R": (255, 50, 50), "Y": (255, 214, 20)}, (
        ".....R.R", "....RRRR", "....RRRR", "...KKKKK", "..KCCCCC", ".KCCCCCC", ".KCCCKCC", ".KCCCKCC", ".KCCCCYY", ".KCCCYYY", ".KCCCKYY", "..KCCCRR", "...KKKKK")),
}


def _dono(nome):
    return nome.removesuffix("_mutante")


def oito(w, h, corte, r=4.0, x=0.0, y=0.0):
    """Quadrado de cantos cortados."""
    a, b = w / 2, h / 2
    p = ((corte - a, -b), (a - corte, -b), (a, corte - b), (a, b - corte), (a - corte, b), (corte - a, b), (-a, b - corte), (-a, corte - b))
    return " ".join(f"{x + i},{y + j}~{r}" for i, j in p)


def bicho_em_pixels(t, nome, x, y, lado):
    """A carinha do mutante, em quadradinhos de tamanho 'lado'."""
    cores, linhas = BICHOS[_dono(nome)]
    cores = {"K": (8, 14, 48), **cores}
    n = len(linhas)
    for c, tinta in cores.items():
        cam = None
        for j, metade in enumerate(linhas):
            for i, letra in enumerate(metade + metade[::-1]):
                if letra == c:
                    a, b = x + (i - 8) * lado, y + (j - n / 2) * lado
                    q = ler(ret(a - 0.15, b - 0.15, a + lado + 0.15, b + lado + 0.15, 0))
                    cam = q if cam is None else cam + q
        if cam is not None:
            t.mancha(cam, tinta)


def raio_do_poder(t, x, y, esc, c=CIANO, rot=8, linha=9.0):
    """O raio da tampa e do botão."""
    with t.em(x, y, rot=rot, esc=esc):
        t.forma(RAIO, c, linha=linha, sombra=0, grad=("reto", 0, -100, 0, 100, [(0, (255, 255, 255)), (0.45, clarear(c, 0.45)), (1, c)]))


# ---------------------------------------------------------------- de perto
def _pulseira(t, c, cima, baixo):
    """Pulseira de borracha com gomos, saindo por cima e por baixo da caixa."""
    for s, comp in ((-1, cima), (1, baixo)):
        if comp <= 0:
            continue
        fim = 112 + comp
        with t.peca(f"-68,{s * 90}* 68,{s * 90}* 62,{s * fim}~12 -62,{s * fim}~12", escurecer(c, 0.16), linha=5.5, sombra=12):
            t.mancha(ret(-17, min(s * 90, s * fim) - 9, 17, max(s * 90, s * fim) + 9), PRETO, 0.30)
            y = 152
            while y < fim - 8:
                t.traco(f"-72,{s * y} 72,{s * y}", 4.6, escurecer(c, 0.55), afina=(1, 1))
                t.traco(f"-72,{s * y + 4.6} 72,{s * y + 4.6}", 2.2, clarear(c, 0.45), afina=(1, 1), opac=0.7)
                y += 27


def _tela(t, nome, energia, giro):
    with t.peca(oito(168, 146, 22, 5), (12, 28, 84), linha=4.5, sombra=0, grad=("redondo", 0, -14, 6, 116, [(0, (74, 176, 246)), (0.6, (26, 84, 176)), (1, (10, 26, 84))])):
        with t.em(rot=giro):
            for i in range(-13, 14):
                t.traco(f"{i * 7.2},-90 {i * 7.2},90", 0.8, (10, 26, 84), afina=(1, 1), opac=0.30)
                t.traco(f"-90,{i * 7.2 - 3} 90,{i * 7.2 - 3}", 0.8, (10, 26, 84), afina=(1, 1), opac=0.30)
            bicho_em_pixels(t, nome, 0, -13, 7.2)
            for i in range(5):
                x = -57 + i * 23.4
                t.mancha(ret(x, 46, x + 20, 59, 2.5), PRETO, 0.75)
                if i < energia:
                    t.mancha(ret(x + 2.4, 48.4, x + 17.6, 56.6, 1.5), AMARELO if energia > 1 else (255, 70, 60))
        t.mancha("-90,-20* -34,-90* 2,-90* -90,28*", (255, 255, 255), 0.16)
        t.mancha("-90,40* 16,-90* 28,-90* -90,56*", (255, 255, 255), 0.12)


def _tampa(t, c, giro):
    with t.peca(oito(190, 168, 28, 6), c, linha=5, sombra=13):
        t.mancha(oito(160, 138, 23, 5), escurecer(c, 0.24), 0.85)
        t.mancha("-100,30* -10,-90* 26,-90* -100,76*", (255, 255, 255), 0.16)
        t.pintar(t.m_forma(elipse(0, 0, 58)).desfoca(13 * t.k), CIANO, 0.85, "tela")
    raio_do_poder(t, 0, 0, 0.62, rot=giro + 8)
    for x in (-46, 46):
        t.forma(ret(x - 21, -96, x + 21, -81, 6), ACO, linha=4, sombra=3)


def _tampa_aberta(t, c):
    """A tampa levantada, vista por dentro."""
    with t.peca("-88,-92* 88,-92* 104,-190~10 78,-220~10 -78,-220~10 -104,-190~10", c, linha=5.5, sombra=8):
        dentro = "-72,-100* 72,-100* 85,-184~6 66,-205~6 -66,-205~6 -85,-184~6"
        t.mancha(dentro, PRETO, grad=("reto", 0, -100, 0, -205, [(0, (60, 170, 240)), (0.55, (26, 50, 130)), (1, (18, 18, 60))]))
        for a in ("-50,-104 -50,-140 -28,-156 -28,-188", "50,-104 50,-140 28,-156 28,-188", "0,-104 0,-150"):
            t.traco(a, 3.2, CIANO, afina=(1, 1), opac=0.75)
        for x, y in ((-28, -190), (28, -190), (0, -154)):
            t.mancha(elipse(x, y, 5.6), (220, 250, 255))


def relogio(t, nome, aberta=False, energia=5, pulseira=(120, 120), giro=0, tampa=True, abre=None):
    """O relógio de perto, com o meio da tela em (0, 0) e 240 de largura.
    giro: quanto virar o desenho da tampa ou da tela, para ele ficar em pé quando o braço está deitado.
    tampa=False: aberto, mas sem desenhar a tampa levantada (cabe em lugar apertado).
    abre: a tampa no meio do caminho, de 0 (fechada) a 1 (aberta)."""
    c = ELENCO[_dono(nome)].cor
    sobe = None if abre is None else math.cos(math.pi * abre)
    if abre is not None:
        aberta, tampa = abre > 0.02, sobe < -0.03
    _pulseira(t, c, *pulseira)
    for s in (-1, 1):  # garras que prendem a pulseira
        t.forma(f"-84,{s * 96}* 84,{s * 96}* 72,{s * 130}~8 -72,{s * 130}~8", c, linha=5.5, sombra=7)
    if aberta and tampa:
        with t.em(centro=(0, -92), esc=(1, 1 if sobe is None else -sobe)):
            _tampa_aberta(t, c)
    for y in (-36, 36):
        t.forma(ret(-138, y - 17, -110, y + 17, 7), ACO, linha=5, sombra=5)
    t.forma(ret(108, -22, 140, 22, 5), ACO_E, linha=5, sombra=4)
    raio_do_poder(t, 152, 0, 0.46, AMARELO, giro + 8, 12)
    with t.peca(oito(240, 218, 38, 8), ACO, linha=6, sombra=13):
        t.traco("-112,40 -112,-68 -80,-101 60,-101", 4.5, (255, 255, 255), afina=(0.1, 0.1), opac=0.65)
        for x in (-1, 1):
            for y in (-1, 1):
                t.forma(elipse(x * 101, y * 78, 6.4), ACO_E, linha=2.6, sombra=0)
    t.forma(oito(202, 180, 31, 6), ACO_E, linha=4.5, sombra=0)
    anel = t.m_traco(oito(192, 170, 29, 6), 6, afina=None, fechado=True)
    t.pintar(anel.engorda(3 * t.k).desfoca(5 * t.k), CIANO, 0.9, "tela")
    t.pintar(anel, (214, 248, 255))
    if aberta:
        _tela(t, nome, energia, giro)
        if sobe is not None and sobe > 0.03:
            with t.em(centro=(0, -92), esc=(1 + 0.10 * (1 - sobe), sobe)):
                _tampa(t, c, giro)
    else:
        _tampa(t, c, giro)


SEGMENTOS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd"}


def _hora(t, txt, x, y, alt, c):
    """Números de relógio digital."""
    w, e = alt * 0.52, alt * 0.13
    for ch in txt:
        if ch == ":":
            for d in (-0.2, 0.2):
                t.mancha(ret(x - e * 0.6, y + d * alt - e * 0.6, x + e * 0.6, y + d * alt + e * 0.6, 0), c)
            x += e * 2.6
            continue
        h = alt / 2
        for s, cam in (("a", f"{x},{y - h} {x + w},{y - h}"), ("b", f"{x + w},{y - h} {x + w},{y}"), ("c", f"{x + w},{y} {x + w},{y + h}"), ("d", f"{x},{y + h} {x + w},{y + h}"),
                       ("e", f"{x},{y} {x},{y + h}"), ("f", f"{x},{y - h} {x},{y}"), ("g", f"{x},{y} {x + w},{y}")):
            if s in SEGMENTOS[ch]:
                a, b = (tuple(map(float, p.split(","))) for p in cam.split())
                k = e * 0.62 / alt * (alt / (w if a[1] == b[1] else h))
                a, b = [(p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k) for p, q in ((a, b), (b, a))]
                t.traco(f"{a[0]},{a[1]} {b[0]},{b[1]}", e, c, afina=(0.5, 0.5), ponta=e * 0.5)
        x += w + e * 2.3


def relogio_comum(t, pulseira=(120, 120)):
    """O relógio digital de antes do raio."""
    cinza = (84, 86, 98)
    _pulseira(t, cinza, *pulseira)
    for y in (-36, 36):
        for x in (-122, 122):
            t.forma(ret(x - 13, y - 13, x + 13, y + 13, 5), (150, 152, 164), linha=5, sombra=4)
    with t.peca(oito(228, 206, 34, 12), cinza, linha=6, sombra=12):
        t.traco("-106,38 -106,-64 -76,-95 56,-95", 4, (255, 255, 255), afina=(0.1, 0.1), opac=0.5)
        t.pintar(t.m_texto("DIGITAL", 0, -80, 18, espaco=3), (220, 222, 230))
    with t.peca(ret(-88, -62, 88, 62, 9), (176, 192, 156), linha=4.5, sombra=0):
        t.mancha(ret(-92, -66, 92, -50), (96, 112, 86), 0.5, macio=2)
        _hora(t, "19:95", -79, 7, 46, (36, 44, 36))
        t.mancha("-90,6* -30,-66* -4,-66* -90,40*", (255, 255, 255), 0.20)


# ---------------------------------------------------------------- no pulso
# meio do pulso, inclinação, tamanho e quanto virar o raio da tampa (é sempre o braço esquerdo deles)
PULSO = {
    "danicraft2000": {"frente": (421, 529, -5, 1.0, 0), "costas": (278, 529, 5, 1.0, 0)},
    "samu_gamer": {"frente": (216, 546, -5, 0.96, 0), "costas": (86, 546, 5, 0.96, 0)},
    "rafa_pro_rei": {"frente": (641, 521, -5, 1.0, 0), "costas": (498, 521, 5, 1.0, 0)},
    "lcjunior2": {"frente": (876, 594, -5, 0.90, 0), "costas": (760, 594, 5, 0.90, 0)},
    "leo": {"frente": (1182, 596, -5, 0.90, 0), "costas": (1066, 596, 5, 0.90, 0)},
}
PULSO |= {f"{k}_mutante": {"frente": (177, 226.4, 78, 0.80, -78), "costas": (89, 239, 8, 0.62, 0)} for k in tuple(PULSO)}


def no_pulso(t, nome, x, y, rot=0.0, esc=1.0, giro=0.0, comum=False):
    """O relógio pequeno, com a tampa fechada, em volta do pulso. comum: o digital de antes do raio."""
    c = (84, 86, 98) if comum else ELENCO[nome].cor
    with t.em(x, y, rot=rot, esc=esc):
        if comum:
            t.forma("-21,-7~2 21,-7~2 21.6,0 21,7.6~2 -21,7.6~2 -21.6,0", escurecer(c, 0.25), linha=2.4, sombra=3)
            t.forma(oito(31, 28, 6, 1.5), c, linha=2.8, sombra=3)
            t.mancha(ret(-10.5, -8, 10.5, 8, 1.5), (176, 192, 156))
            with t.em(rot=giro):
                for x0 in (-7.6, 2.0):
                    for dx in (0, 3.6):
                        t.traco(f"{x0 + dx},-3.4 {x0 + dx},3.4", 1.3, (36, 44, 36), afina=(1, 1))
            return
        t.forma("-21,-7~2 21,-7~2 21.6,0 21,7.6~2 -21,7.6~2 -21.6,0", escurecer(c, 0.25), linha=2.4, sombra=3)
        t.forma(oito(33, 31, 7.5, 1.5), ACO_E, linha=2.8, sombra=0)
        with t.peca(oito(27, 25, 6, 1.2), c, linha=0, sombra=3):
            t.pintar(t.m_forma(elipse(0, 0, 8.5)).desfoca(2.4 * t.k), CIANO, 0.9, "tela")
        t.traco(oito(27, 25, 6, 1.2), 1.5, (170, 238, 255), afina=None, fechado=True)
        with t.em(rot=giro + 8, esc=0.108):
            t.forma(RAIO, (240, 253, 255), linha=17, sombra=0, grad=False)


def usando(nome):
    """O mesmo boneco, com o Relógio de Poder no pulso."""
    def desenha(t, vista="frente", cara="normal"):
        ELENCO[nome].desenho(t, vista, cara)
        if vista in PULSO[nome]:
            no_pulso(t, nome, *PULSO[nome][vista])
    return desenha


# ---------------------------------------------------------------- o braço de perto
MANGAS = {  # cor da manga, linha da manga, tem barra canelada?, pele, linha da pele
    "danicraft2000": (ROXO, ROXO_L, True, PELE, PELE_LINHA), "samu_gamer": (BR, BR_L, False, PELE, PELE_LINHA), "rafa_pro_rei": (MAG, MAG_L, False, PELE, PELE_LINHA),
    "lcjunior2": (VERDE, VERDE_L, True, PELE, PELE_LINHA), "leo": (CINZA, CINZA_L, True, PELE_ESCURA, PELE_ESCURA_LINHA),
}


def braco_de_perto(t, nome, comp=900, giro=0, usa=None, **kw):
    """Braço esquerdo de punho fechado, apontando para cima, com o relógio. (0, 0) é o meio do pulso.
    O raio da tampa fica em pé quando giro desconta a posição do braço.
    usa: outra coisa no lugar do Relógio de Poder, desenhada no pulso."""
    manga, manga_l, canelada, pele, pele_l = MANGAS[nome]
    dedao = "104,-86* 136,-98 166,-126 180,-164 174,-198 152,-212 130,-204 118,-176 112,-140*"
    t.forma(dedao, pele, linha=6, sombra=8)
    with t.peca("-96,140* -96,30 -98,-46 -120,-98 -138,-152 -138,-214 -124,-252 -100,-268 -76,-262 -67,-246* -58,-272 -34,-286 -10,-280 0,-256* 10,-280 36,-287 58,-274 66,-249*"
                " 77,-266 101,-268 124,-250 138,-212 137,-152 120,-98 98,-46 96,30 96,140*", pele, linha=6.5, sombra=20):
        for a in ("-67,-246 -62,-222 -65,-200", "0,-256 3,-230 0,-206", "66,-249 63,-224 66,-202"):
            t.traco(a, 5, pele_l, afina=(1, 0.1))
        for a in ("-104,-60 -92,-50 -76,-50", "104,-64 94,-54 82,-54"):
            t.traco(a, 4, pele_l, afina=(0.6, 0.1), opac=0.8)
        t.sombra_projetada("-120,60* 120,60* 120,140* -120,140*", 0, -8, opac=0.5)
    with t.peca(f"-114,96~12 114,96~12 122,190 136,{comp}* -136,{comp}* -122,190", manga, linha=6.5, sombra=20):
        t.traco("-124,168 0,176 124,168", 4.4, manga_l, afina=(1, 1))
        if canelada:
            for x in range(-108, 116, 18):
                t.traco(f"{x},106 {x * 1.03},162", 3.4, manga_l, afina=(0.6, 0.6), opac=0.75)
        dobrinhas(t, ["-128,300 -90,322 -48,322", "132,392 92,412 54,410", "-132,520 -92,540 -54,538"], manga_l, 5.5)
    with t.em(rot=-90, esc=0.78):
        if usa:
            usa(t)
        else:
            relogio(t, nome, pulseira=(8, 8), giro=giro + 90, **kw)


def giro_do_braco(rot):
    """O giro que deixa o desenho do relógio o mais em pé possível num braço inclinado em 'rot' graus."""
    return -90 * round((rot - 90) / 90) - 90


def dedo(t, manga=(ROXO, ROXO_L), pele=PELE, dobra=PELE_LINHA):
    """Mão apontando para a esquerda. A ponta do dedo fica em (0, 0)."""
    t.forma("128,-30* 230,-40* 230,60* 128,46*", manga[0], linha=5, sombra=9)
    with t.peca("0,0 4,-11 17,-15.6 60,-16 78,-28 108,-34 134,-24 142,6 134,38 108,48 80,42 66,28* 58,15.6 17,14.6 4,10", pele, linha=5, sombra=9):
        for a in ("66,28 76,24 90,25", "74,41 82,36 94,37"):
            t.traco(a, 3.4, dobra, afina=(1, 0.1))
        t.traco("62,-2 74,-16 90,-14 92,0 80,8 66,8", 3.6, dobra, afina=(0.5, 0.5))
        t.mancha("5,-3 9,-9.6 18,-11 20,-5 10,0", (255, 236, 226), 0.9)
    with t.peca("124,-34~6 146,-38~6 146,58~6 124,50~6", manga[0], linha=5, sombra=5):
        t.traco("137,-30 137,48", 2.6, manga[1], afina=(1, 1))
