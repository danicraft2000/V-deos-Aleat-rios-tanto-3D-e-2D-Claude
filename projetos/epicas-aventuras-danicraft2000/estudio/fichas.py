"""Fichas dos personagens (como os cartazes originais) e cenas de teste. Tudo em 1280 x 720."""
import math

import numpy as np

from . import cenarios
from .comum import *  # noqa: F401,F403
from .elenco import ELENCO
from .motor import RAIZ, Tela

ESCURO = (34, 24, 56)

# arquivo: (título, quem aparece, cor do meio, cor da beirada)
FICHAS = {
    "herois-normais": ("HERÓIS NORMAIS", ["samu_gamer", "danicraft2000", "rafa_pro_rei", "lcjunior2", "leo"], (255, 253, 232), (112, 206, 255)),
    "herois-mutantes": ("HERÓIS MUTANTES", ["danicraft2000_mutante", "samu_gamer_mutante", "rafa_pro_rei_mutante", "lcjunior2_mutante", "leo_mutante"], (250, 255, 226), (122, 214, 118)),
    "pais-de-danicraft2000": ("PAIS DE DANICRAFT2000", ["pai_de_danicraft2000", "mae_de_danicraft2000"], (255, 252, 232), (255, 196, 116)),
    "prefeito-fake-e-xerife-mal": ("PREFEITO FAKE E XERIFE MAL", ["prefeito_fake", "xerife_mal"], (250, 244, 255), (172, 146, 244)),
    "saulo-e-saule": ("SAULO E SAULE", ["saulo", "saule"], (255, 250, 224), (255, 200, 74)),
    "amongo-e-dona-iguilda": ("AMONGO E DONA IGUILDA", ["amongo", "dona_iguilda"], (236, 255, 250), (92, 210, 204)),
    "dona-iguilda-robo": ("DONA IGUILDA ROBÔ", ["dona_iguilda_robo"], (255, 240, 232), (244, 122, 112)),
    "chalao": ("CHALÃO", ["chalao"], (255, 252, 234), (236, 200, 132)),
}
# quem está sozinho na ficha pode ganhar uma plaquinha dizendo o que ele é
PAPEL = {"chalao": "EMPRESÁRIO E DONO DO HOTEL"}
# espaço entre um e outro (o normal é 150 quando são dois)
VAO = {"herois-normais": 8, "herois-mutantes": -14}


def largura_texto(txt, tam):
    from PIL import ImageFont
    f = ImageFont.truetype(str(RAIZ / "estudio" / "fontes" / "LilitaOne.woff2"), 200)
    return f.getlength(txt) * tam / 200


def _fundo(t, meio, beira):
    """Raios de sol, bolinhas de gibi e chão."""
    tudo = "-5,-5* 1285,-5* 1285,725* -5,725*"
    t.mancha(tudo, beira, grad=("redondo", 640, 400, 40, 800, [(0, meio), (1, beira)]))
    for i in range(18):
        a0, a1 = math.radians(i * 20 + 3), math.radians(i * 20 + 13)
        t.mancha(f"640,400* {640 + 1100 * math.cos(a0)},{400 + 1100 * math.sin(a0)}* {640 + 1100 * math.cos(a1)},{400 + 1100 * math.sin(a1)}*",
                 (255, 255, 255), grad=("redondo", 640, 400, 160, 800, [(0, (255, 255, 255, 0)), (1, (255, 255, 255, 0.34))]))
    for lado in (-1, 1):
        for j in range(9):
            for i in range(9):
                x, y = 640 + lado * (640 - i * 22 - (j % 2) * 11), 12 + j * 19
                r = 6.6 - (i + j * 0.9) * 0.62
                if r > 0.8:
                    t.mancha(elipse(x, y, r), (255, 255, 255), 0.42)
    chao = "-20,574* 320,556 640,551 960,556 1300,574* 1300,740* -20,740*"
    t.mancha(chao, beira, grad=("reto", 0, 550, 0, 720, [(0, escurecer(beira, 0.10)), (1, escurecer(beira, 0.30))]))
    t.traco("-20,574* 320,556 640,551 960,556 1300,574*", 3.0, (255, 255, 255), afina=(1, 1), opac=0.55)


def etiqueta(t, txt, cx, cy, c, tam=22):
    """Plaquinha colorida com o nome."""
    w, h = largura_texto(txt, tam) / 2 + tam * 0.62, tam * 0.80
    caixa = ret(cx - w, cy - h, cx + w, cy + h, h * 0.92)
    with t.em(0, 4):
        t.mancha(caixa, ESCURO, 0.35)
    t.forma(caixa, c, linha=3.0, sombra=0, vivo=0, cor_linha=ESCURO)
    t.pintar(t.m_texto(txt, cx, cy + tam * 0.02, tam), (255, 255, 255))


def _por(t, p, cx, chao, f, sombra=1.0):
    """Coloca a pessoa de pé: meio da caixa em cx, sola do pé em chao, tamanho f.
    Devolve onde ficou o meio dos pés (para a etiqueta com o nome)."""
    margem = 6.0
    folha = p.folha(t.esc * f, margem)
    esq = cx - (p.larg / 2 + margem) * f
    topo = chao - (p.alt + margem) * f
    # acha os pés: o pedacinho mais baixo do desenho
    m = folha.silhueta()
    dados, x0 = m.dados(), m.info[0]
    colunas = np.flatnonzero(dados[-round(12 * t.esc * f):].max(0) > 0.5) + x0
    a, b = esq + colunas[0] / t.esc, esq + colunas[-1] / t.esc
    pes, rx = (a + b) / 2, (b - a) / 2 + 10
    for k, o in ((1.0, 0.18), (0.80, 0.26)):
        t.mancha(elipse(pes, chao - 1, rx * k, max(8.0, rx * 0.11) * k), (30, 18, 60), sombra * o, macio=2.4)
    t.carimbar(folha, *t._pt(esq, topo))
    return pes


def ficha(chave, largura=1920, reforco=2):
    titulo, gente, meio, beira = FICHAS[chave]
    t = Tela(0, 0, 1280, 720, escala=largura / 1280 * reforco)
    _fundo(t, meio, beira)
    pessoas = [ELENCO[g] for g in gente]
    n = len(pessoas)
    vao = VAO.get(chave, 0 if n == 1 else 150)
    f = min((1232 - vao * (n - 1)) / sum(p.larg for p in pessoas), 478 / max(p.alt for p in pessoas))
    x = 640 - (sum(p.larg for p in pessoas) * f + vao * (n - 1)) / 2
    chao = 622
    for p in pessoas:
        cx = x + p.larg * f / 2
        pes = _por(t, p, cx, chao, f)
        if n > 1:
            etiqueta(t, p.nome, pes, 667, p.cor, 22 if n > 2 else 25)
        elif chave in PAPEL:
            etiqueta(t, PAPEL[chave], pes, 667, p.cor, 25)
        x += p.larg * f + vao
    cenarios.titulo(t, titulo, 640, 70, 78, largura=1150)
    t.pintar(t.m_texto("ÉPICAS AVENTURAS DE DANICRAFT2000", 640, 704 if n > 1 or chave in PAPEL else 676, 15, espaco=1.2), (255, 255, 255), 0.92)
    return t.imagem(reforco).convert("RGB")


# ---------------------------------------------------------- cenários e cenas de teste
# quem aparece em cada cena: (arquivo, meio, chão, tamanho)
CENAS = {
    "herois-na-cidade": ("cidade", [("samu_gamer", 190, 676, 0.60), ("danicraft2000", 420, 678, 0.60), ("leo", 672, 678, 0.60),
                                    ("rafa_pro_rei", 868, 676, 0.60), ("lcjunior2", 1076, 678, 0.60)]),
    "viloes-no-laboratorio": ("laboratorio", [("saulo", 372, 672, 0.43), ("saule", 856, 672, 0.43),
                                              ("prefeito_fake", 1146, 700, 0.44), ("xerife_mal", 984, 704, 0.42),
                                              ("dona_iguilda_robo", 618, 702, 0.46), ("amongo", 190, 706, 0.62)]),
}
# letreiro de cada cenário: (texto, meio, altura, tamanho)
LETREIROS = {"laboratorio": ("LABORATÓRIO DE AMONG-US", 640, 52, 62), "cidade": ("CIDADE", 1010, 92, 84)}


def cenario(nome, gente=(), letreiro=False, largura=1920, reforco=2):
    """Pinta um cenário inteiro, com ou sem personagens e letreiro. Tem uma folga em volta,
    para as sombras não errarem na beirada, e essa folga é cortada no final."""
    folga, esc = 40, largura / 1280
    t = Tela(-folga, -folga, 1280 + folga, 720 + folga, escala=esc * reforco)
    getattr(cenarios, nome)(t)
    t.cor_linha = LINHA
    for arquivo, cx, chao, f in gente:
        _por(t, ELENCO[arquivo], cx, chao, f, sombra=1.3)
    if letreiro:
        cenarios.titulo(t, *LETREIROS[nome])
    m = round(folga * esc)
    return t.imagem(reforco).crop((m, m, m + largura, m + round(720 * esc))).convert("RGB")


def cena(chave, largura=1920, reforco=2):
    nome, gente = CENAS[chave]
    return cenario(nome, gente, largura=largura, reforco=reforco)
