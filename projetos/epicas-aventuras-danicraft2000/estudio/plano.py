"""As folhas do plano da abertura: os 12 quadros com os tempos da música, e os desenhos novos para aprovar."""
from PIL import Image

from .abertura import FIM, PARTES, QUADROS, cola, quadro
from .capangas import CORES_MINI, mini, robo
from .casa import dani_crianca
from .comum import *  # noqa: F401,F403
from .efeitos import tempestade
from .fichas import ESCURO, largura_texto
from .logo import logo
from .modelos import CINZA_TXT, PAPEL_FOLHA, _cabecalho, _texto
from .motor import Tela

EFEITO = 84.6  # onde o efeito de escurecer cai na música (1:31 na gravação do BandLab)
W, H, VAO = 400, 225, 18
PAGINAS = {"quadros-1-a-6": (0, "DA FAMÍLIA EM 1995 ATÉ O LOGO"), "quadros-7-a-12": (6, "DOS MINIS ATÉ OS CRÉDITOS FINAIS")}


def relogio(s):
    s = int(s + 0.5)
    return f"{s // 60}:{s % 60:02d}"


def _comeco(parte):
    return next((q.t0 for q in QUADROS if q.parte == parte), FIM)


def _linha_do_tempo(t, y0, y1, acesas):
    """A música inteira numa barra, dividida nas 6 partes."""
    x0, x1 = 22, 1258
    def px(s):
        return x0 + (x1 - x0) * s / FIM
    for i, (nome, c) in enumerate(PARTES, 1):
        a, b = _comeco(i), _comeco(i + 1)
        forte = i in acesas
        xa, xb = px(a) + (0 if i == 1 else 1.5), px(b) - (0 if i == 6 else 1.5)
        t.mancha(ret(xa, y0, xb, y1, 5), c if forte else misturar(c, PAPEL_FOLHA, 0.62))
        w = xb - xa - 12
        tam = min(10.5, w / largura_texto(nome, 1))
        _texto(t, nome, (xa + xb) / 2, y0 + 9.6, tam, (255, 255, 255))
        _texto(t, f"{relogio(a)} – {relogio(b)}", (xa + xb) / 2, y0 + 21, 9.2, (255, 255, 255), opac=0.92)
    if 5 in acesas:
        x = px(EFEITO)
        t.traco(f"{x},{y0 - 2} {x},{y1 + 2}", 2.6, (255, 226, 60), afina=(1, 1))
        t.mancha(f"{x - 6},{y1 + 7}* {x},{y1 - 1}* {x + 6},{y1 + 7}*", (255, 190, 0))


def folha_plano(nome, largura=2560, reforco=2):
    ini, resumo = PAGINAS[nome]
    esc = largura / 1280
    lista = QUADROS[ini:ini + 6]
    t = Tela(0, 0, 1280, 720, escala=esc * reforco)
    t.mancha("-5,-5* 1285,-5* 1285,725* -5,725*", PAPEL_FOLHA)
    _cabecalho(t, "PLANO DA ABERTURA", resumo, (30, 92, 206), "STORYBOARD")
    _linha_do_tempo(t, 67, 94, {q.parte for q in lista})
    cantos = []
    for i, q in enumerate(lista):
        x, y = 22 + (i % 3) * (W + VAO), 106 + (i // 3) * 306
        cantos.append((x, y))
        c = PARTES[q.parte - 1][1]
        t.mancha(ret(x - 3, y - 1, x + W + 3, y + H + 7, 8), (30, 20, 70), 0.30, macio=3)
        fim = QUADROS[ini + i + 1].t0 if ini + i + 1 < len(QUADROS) else FIM
        yy = y + H + 22
        t.forma(elipse(x + 15, yy + 3, 14), c, linha=2.6, sombra=0)
        _texto(t, str(ini + i + 1), x + 15, yy + 3.4, 17, (255, 255, 255))
        _texto(t, q.titulo, x + 38, yy - 3.4, min(15.5, (W - 122) / largura_texto(q.titulo, 1)), ESCURO, "lm")
        tempo = f"{relogio(q.t0)} – {relogio(fim)}"
        w = largura_texto(tempo, 12) + 16
        t.mancha(ret(x + W - w, yy - 13, x + W, yy + 6, 9), c)
        _texto(t, tempo, x + W - w / 2, yy - 3.2, 12, (255, 255, 255))
        for j, linha in enumerate(q.texto):
            _texto(t, linha, x + 38, yy + 14.4 + j * 14.6, 11.6, CINZA_TXT, "lm")
    img = t.imagem(reforco).convert("RGB")
    for i, (x, y) in enumerate(cantos):
        img.paste(quadro(ini + i, round(W * esc), reforco).resize((round(W * esc), round(H * esc)), Image.LANCZOS), (round(x * esc), round(y * esc)))
    m = Tela(0, 0, 1280, 720, escala=esc * reforco)
    for x, y in cantos:
        m.traco(ret(x, y, x + W, y + H, 0.5), 3.4, ESCURO, afina=None, fechado=True)
    capa = m.imagem(reforco)
    img.paste(capa, (0, 0), capa)
    return img


def _cela(t, x0, y0, x1, y1, titulo_, c):
    t.mancha(ret(x0, y0, x1, y1, 12), (255, 255, 255))
    t.traco(ret(x0, y0, x1, y1, 12), 2.6, c, afina=None, fechado=True)
    w = largura_texto(titulo_, 14) + 24
    t.mancha(ret(x0 + 14, y0 - 11, x0 + 14 + w, y0 + 11, 11), c)
    _texto(t, titulo_, x0 + 14 + w / 2, y0 + 0.4, 14, (255, 255, 255))


def folha_novidades(largura=2560, reforco=2):
    """Tudo o que ainda não existia na série: logo, minis, robô do mal e o DANICRAFT2000 criança."""
    t = Tela(0, 0, 1280, 720, escala=largura / 1280 * reforco)
    t.mancha("-5,-5* 1285,-5* 1285,725* -5,725*", PAPEL_FOLHA)
    _cabecalho(t, "DESENHOS NOVOS", "PARA VOCÊ APROVAR OU MUDAR", (30, 92, 206), "PROPOSTA")
    # logo
    _cela(t, 22, 84, 716, 416, "O LOGO", (30, 92, 206))
    with t.recorte(ret(30, 98, 708, 408, 8)):
        with t.em(369 - 640, 0, esc=1.0):
            tempestade(t, 640, 118, semente=5)
        with t.em(369 - 640, 254 - 262, esc=0.655, centro=(640, 262)):
            logo(t)
    # minis
    _cela(t, 22, 438, 716, 708, "OS MINIS (OS PEQUENOS DO AMONGO)", (20, 140, 84))
    cola(t, "amongo", 108, 690, 0.62, cara="gargalhada")
    for i, c in enumerate(CORES_MINI.values()):
        x, y = 264 + (i % 4) * 114 + (i // 4) * 36, 566 + (i // 4) * 122
        t.mancha(elipse(x, y - 1, 38, 6), (30, 18, 60), 0.35, macio=2)
        with t.em(x, y, esc=0.80):
            mini(t, c)
    # robô
    _cela(t, 734, 84, 1258, 460, "O ROBÔ DO MAL", (206, 30, 56))
    t.mancha(elipse(994, 442, 92, 9), (30, 18, 60), 0.35, macio=3)
    with t.em(994, 442, esc=0.82):
        robo(t)
    for txt, x, y, anc in (("CÚPULA DO", 746, 132, "lm"), ("LABORATÓRIO", 746, 148, "lm"), ("LASER", 1246, 214, "rm"), ("NOS OLHOS", 1246, 230, "rm"),
                           ("O LÍQUIDO VERDE", 1246, 300, "rm"), ("DO LABORATÓRIO", 1246, 316, "rm"), ("GARRAS DA", 746, 236, "lm"), ("DONA IGUILDA", 746, 252, "lm"), ("ROBÔ", 746, 268, "lm")):
        _texto(t, txt, x, y, 13, CINZA_TXT, anc)
    # criança
    _cela(t, 734, 482, 1258, 708, "DANICRAFT2000 EM 1995", (122, 44, 224))
    cola(t, "danicraft2000", 822, 694, 0.27, desenho=dani_crianca)
    cola(t, "danicraft2000", 948, 694, 0.38)
    for txt, y, tam, c in (("CRIANÇA E HOJE", 548, 19, ESCURO), ("MESMA ROUPA E CHAPÉU,", 578, 13, CINZA_TXT), ("SEM BARBA E COM A", 596, 13, CINZA_TXT), ("CABEÇA MAIOR.", 614, 13, CINZA_TXT),
                           ("SE EM 1995 FOREM SÓ", 646, 13, CINZA_TXT), ("OS PAIS, É SÓ FALAR.", 664, 13, CINZA_TXT)):
        _texto(t, txt, 1146, y, tam, c)
    return t.imagem(reforco).convert("RGB")


def logo_solto(largura=2560, reforco=2):
    """O logo com fundo transparente, para usar em qualquer lugar."""
    t = Tela(90, 20, 1190, 520, escala=largura / 1100 * reforco)
    logo(t, clarao=False)
    return t.imagem(reforco)
