"""As folhas do plano da abertura: os quadros com os tempos da música, o Relógio de Poder e os desenhos novos."""
from PIL import Image

from .abertura import AMIGOS, FIM, PARTES, QUADROS, _cabeca, cola, quadro
from .capangas import CORES_MINI, mini, robo
from .casa import dani_crianca
from .comum import *  # noqa: F401,F403
from .elenco import ELENCO
from .efeitos import CIANO, luz, raio, riscos, tempestade
from .fichas import ESCURO, largura_texto
from .logo import logo
from .modelos import CINZA_TXT, PAPEL_FOLHA, _cabecalho, _texto
from .motor import Tela
from .relogio import dedo, relogio, relogio_comum

EFEITO = 84.6  # onde o efeito de escurecer cai na música (1:31 na gravação do BandLab)
W, H, VAO = 400, 225, 18
PAGINAS = {"quadros-1-a-6": (0, "DA FAMÍLIA EM 1995 ATÉ A TRANSFORMAÇÃO"), "quadros-7-a-12": (6, "DO LOGO ATÉ A BATALHA"),
           "quadros-13-a-15": (12, "DO GOLPE FINAL ATÉ OS CRÉDITOS")}
PERGUNTAS = (
    ("O RELÓGIO DE PODER", "Gostou dele? E o mutante continua com ele", "no pulso, ou o relógio some na transformação?"),
    ("O PODER DE CADA UM", "O que cada mutante faz de especial?", "Assim cada um luta do seu jeito na batalha."),
    ("A FAMÍLIA EM 1995", "O DANICRAFT2000 aparece criança com os pais,", "ou aparecem só os pais?"),
    ("OS DESENHOS NOVOS", "Os minis, o robô do mal e o logo", "estão aprovados ou quer mudar alguma coisa?"),
    ("A NARRAÇÃO", "O que a voz fala no começo? Com o texto,", "eu encaixo cada cena na fala certa."),
    ("OS CRÉDITOS FINAIS", "Quais nomes entram em história, narração,", "vozes, música e agradecimentos?"),
)


def minuto(s):
    s = int(s + 0.5)
    return f"{s // 60}:{s % 60:02d}"


def _perguntas(t, y0, y1):
    """O que falta o autor decidir, no espaço que sobra na última página."""
    _cela(t, 22, y0, 1258, y1, "AGORA É COM VOCÊ", (30, 92, 206))
    for i, (nome, *linhas) in enumerate(PERGUNTAS):
        x, y = 58 + (i % 3) * 408, y0 + 62 + (i // 3) * 118
        t.forma(elipse(x, y, 17), (255, 196, 30), linha=2.8, sombra=0)
        _texto(t, "ABCDEF"[i], x, y + 0.4, 20, ESCURO)
        _texto(t, nome, x + 28, y, 18, ESCURO, "lm")
        for j, linha in enumerate(linhas):
            _texto(t, linha, x - 14, y + 32 + j * 18, 13.6, CINZA_TXT, "lm")


def _comeco(parte):
    return next((q.t0 for q in QUADROS if q.parte == parte), FIM)


def _linha_do_tempo(t, y0, y1, acesas, efeito):
    """A música inteira numa barra, dividida nas 6 partes. efeito=True: marca onde entra o escurecer."""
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
        _texto(t, f"{minuto(a)} – {minuto(b)}", (xa + xb) / 2, y0 + 21, 9.2, (255, 255, 255), opac=0.92)
    if efeito:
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
    depois = QUADROS[ini + 6].t0 if ini + 6 < len(QUADROS) else FIM
    _linha_do_tempo(t, 67, 94, {q.parte for q in lista}, lista[0].t0 <= EFEITO < depois)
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
        tempo = f"{minuto(q.t0)} – {minuto(fim)}"
        w = largura_texto(tempo, 12) + 16
        t.mancha(ret(x + W - w, yy - 13, x + W, yy + 6, 9), c)
        _texto(t, tempo, x + W - w / 2, yy - 3.2, 12, (255, 255, 255))
        for j, linha in enumerate(q.texto):
            _texto(t, linha, x + 38, yy + 14.4 + j * 14.6, 11.6, CINZA_TXT, "lm")
    if len(lista) <= 3:
        _perguntas(t, 440, 704)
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


def _legenda(t, x, y, linhas, px, py, ancora="lm"):
    """Texto branco com uma linha até a peça que ele explica."""
    larg = max(largura_texto(linha, 13.4) for linha in linhas) + 8
    t.traco(f"{x + (larg if ancora[0] == 'l' else -larg)},{y} {px},{py}", 2.2, (255, 255, 255), afina=(1, 1), opac=0.9)
    t.mancha(elipse(px, py, 4.2), (255, 255, 255))
    for i, linha in enumerate(linhas):
        m = t.m_texto(linha, x, y + (i - (len(linhas) - 1) / 2) * 15.5, 13.4, ancora=ancora)
        t.pintar(m.engorda(2.4 * t.k), (16, 22, 70))
        t.pintar(m, (255, 255, 255))


def _passo(t, i, x, y0, w, h, linhas, pinta):
    """Um passo do relógio: a cena numa folha só dela (para nada vazar), o número e o texto."""
    c = Tela(x, y0, x + w, y0 + h, escala=t.esc)
    tudo = ret(x - 5, y0 - 5, x + w + 5, y0 + h + 5, 0)
    c.mancha(tudo, (24, 60, 160), grad=("redondo", x + w / 2, y0 + h / 2, 6, w * 0.75, [(0, (90, 176, 255)), (1, (20, 40, 128))]))
    pinta(c, x + w / 2, y0 + h / 2)
    c.forma(elipse(x + 17, y0 + 17, 12), (255, 196, 30), linha=2.4, sombra=0)
    _texto(c, str(i), x + 17, y0 + 17.4, 15, ESCURO)
    c.pintar(c.m_forma(tudo).menos(c.m_forma(ret(x, y0, x + w, y0 + h, 10))), (0, 0, 0), alvo="apagar")
    t.carimbar(c, *t._pt(x, y0))
    for j, linha in enumerate(linhas):
        _texto(t, linha, x + w / 2, y0 + h + 16 + j * 16.5, 13.4, ESCURO if j == 0 else CINZA_TXT)


def _raio_acerta(t, x, y):
    with t.em(x - 6, y + 14, esc=0.46):
        relogio_comum(t)
    raio(t, x + 80, y - 100, x + 6, y - 12, 7, semente=6, galhos=3)
    luz(t, x + 6, y - 12, 46, (236, 252, 255), 0.95)


def _relogio_liga(t, x, y):
    luz(t, x, y + 14, 124, CIANO, 0.8)
    with t.em(x - 4, y + 24, esc=0.42):
        relogio(t, "danicraft2000", aberta=True)
    for i, (a, b, c, d) in enumerate(((-54, -34, -98, -58), (60, -30, 100, -48), (-60, 40, -100, 62), (70, 48, 102, 70))):
        raio(t, x + a, y + b, x + c, y + d, 4, semente=20 + i, galhos=2)


def _aperta_o_raio(t, x, y):
    with t.em(x - 30, y, esc=0.54):
        relogio(t, "danicraft2000", aberta=True, tampa=False)
    luz(t, x + 53, y, 46, (255, 236, 150), 0.9)
    with t.em(x + 58, y + 3, esc=0.52, rot=-8):
        dedo(t)


def _virou_mutante(t, x, y):
    luz(t, x, y, 130, (255, 255, 255), 0.9)
    cola(t, "danicraft2000_mutante", x, y + 78, 0.355, cara="determinado", aura=CIANO, pulso=True)


def _sem_energia(t, x, y):
    cola(t, "danicraft2000", x - 60, y + 78, 0.275, cara="normal", pulso=True)
    with t.em(x + 34, y, esc=0.42):
        relogio(t, "danicraft2000", aberta=True, tampa=False, energia=1)


PASSOS = (
    (_raio_acerta, "O RAIO AZUL ACERTA", "o relógio digital comum"),
    (_relogio_liga, "ELE VIRA O RELÓGIO DE PODER", "e mostra o bicho na tela"),
    (_aperta_o_raio, "É SÓ APERTAR O RAIO", "e gritar bem alto!"),
    (_virou_mutante, "TRANSFORMAÇÃO!", "o relógio continua no pulso"),
    (_sem_energia, "ACABOU A ENERGIA?", "ele volta ao normal e recarrega"),
)


def folha_relogio(largura=2560, reforco=2):
    """O Relógio de Poder: como ele é, o de cada herói e como funciona."""
    t = Tela(0, 0, 1280, 720, escala=largura / 1280 * reforco)
    t.mancha("-5,-5* 1285,-5* 1285,725* -5,725*", PAPEL_FOLHA)
    _cabecalho(t, "RELÓGIO DE PODER", "A TRANSFORMAÇÃO DOS HERÓIS", (24, 104, 220), "PROPOSTA")
    # como ele é
    _cela(t, 22, 84, 642, 446, "COMO ELE É", (24, 104, 220))
    with t.recorte(ret(30, 100, 634, 438, 8)):
        riscos(t, (30, 104, 226), 13, 1.5, 332, 276)
        luz(t, 332, 276, 330, CIANO, 0.55)
        with t.em(196, 280, esc=0.72):
            relogio(t, "danicraft2000", pulseira=(140, 150))
        with t.em(438, 290, esc=0.72):
            relogio(t, "danicraft2000", aberta=True, pulseira=(126, 150))
        _legenda(t, 42, 130, ("TAMPA", "COM O RAIO", "DO LOGO"), 168, 238)
        _legenda(t, 42, 410, ("PULSEIRA", "NA COR", "DO HERÓI"), 164, 404)
        _legenda(t, 624, 158, ("O BICHO", "EM PIXELS,", "COMO NOS", "JOGOS DE 1995"), 474, 262, "rm")
        _legenda(t, 624, 362, ("APERTOU", "O RAIO,", "TRANSFORMOU!"), 549, 302, "rm")
        _legenda(t, 624, 418, ("BARRAS", "DE ENERGIA"), 468, 332, "rm")
    # um para cada
    _cela(t, 660, 84, 1258, 446, "UM PARA CADA HERÓI", (122, 44, 224))
    for i, nome in enumerate(AMIGOS):
        x, c = 726 + i * 116.5, ELENCO[nome].cor
        t.mancha(ret(x - 53, 102, x + 53, 436, 9), misturar(c, (255, 255, 255), 0.72))
        t.mancha(f"{x - 9},182* {x + 9},182* {x},194*", c)
        t.mancha(f"{x - 9},312* {x + 9},312* {x},324*", c)
        _cabeca(t, nome, x + (6 if nome == "samu_gamer" else 0), 142, 84, 74, "normal")
        with t.em(x - 5, 253, esc=0.34):
            relogio(t, nome, aberta=True, tampa=False, pulseira=(0, 0))
        _cabeca(t, nome + "_mutante", x, 368, 88, 80, "normal")
        nome_ = ELENCO[nome].nome
        _texto(t, nome_, x, 425, min(13, 98 / largura_texto(nome_, 1)), escurecer(c, 0.35))
    # como funciona
    _cela(t, 22, 468, 1258, 708, "COMO FUNCIONA", (20, 140, 84))
    for i, (pinta, *linhas) in enumerate(PASSOS):
        _passo(t, i + 1, 40 + i * 242, 486, 232, 170, linhas, pinta)
    return t.imagem(reforco).convert("RGB")


def logo_solto(largura=2560, reforco=2):
    """O logo com fundo transparente, para usar em qualquer lugar."""
    t = Tela(90, 20, 1190, 520, escala=largura / 1100 * reforco)
    logo(t, clarao=False)
    return t.imagem(reforco)
