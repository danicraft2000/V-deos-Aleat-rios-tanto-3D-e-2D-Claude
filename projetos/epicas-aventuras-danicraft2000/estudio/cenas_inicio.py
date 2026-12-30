"""Cenas 1 a 6 da abertura: a família em 1995, a tempestade azul, o relógio e a transformação."""
from dataclasses import replace
from functools import partial

from . import cenarios
from .casa import TELA_TV, VIDRO, _batente, _calendario, _chuvisco, _folhinha, _grades_e_cortinas, _joguinho, _la_fora, _vidro_tv, fita_letreiro, fita_linhas, sala
from .efeitos import noite, tempestade
from .elenco import ELENCO
from .esqueleto import CARREGA, CHUTE, EXPLODE, PARADO, POUSO, VITORIA, Pose, entra, entre, onda, passa, sai, suave, trecho
from .fichas import largura_texto
from .filme import *  # noqa: F401,F403
from .logo import _letras
from .modelos import MODELOS
from .relogio import MANGAS, braco_de_perto, dedo, giro_do_braco, relogio, relogio_comum

AZUL_NOITE = ((48, 62, 158), 0.92)
LUZ_FRIA = (((96, 120, 214), 0.72),)


# ------------------------------------------------------------------- a sala de 1995
def _sala_de_dia(c):
    sala(c, "tarde")


def _sala_de_noite(c):
    sala(c, "tempestade")
    noite(c, *AZUL_NOITE)


def _fita(f, treme=0.5):
    """A imagem inteira vira fita de vídeo de 1995."""
    with f.vidro() as t:
        t.mancha("-10,-10* 1290,-10* 1290,730* -10,730*", (255, 226, 186), 0.50, modo="mult")
        f.fundo(("fita", f.n // 2 % 5), lambda c: fita_linhas(c, 3 + f.n // 2 % 5), caixa=(0, 0, 1280, 720))
        fita_letreiro(t, "PLAY", 78, 62, 38, "lm")
        if f.n // 15 % 2 == 0:
            t.mancha("52,46* 68,62* 52,78*", BRANCO)
        fita_letreiro(t, "1995", 1210, 660, 58, "rm")
    f.acende()
    f.t.fita(f.n // 2, treme, 1.3 + treme * 0.6, 0.05 + 0.05 * treme)


def calendario(f):
    """As folhas voam de 1991 até 1995."""
    f.viagem((462, 192, 344), (462, 184, 292), suave(f.u), giro=(-1.6, 0.6))
    with f.plano() as t:
        f.fundo("sala de dia, calendário", _sala_de_dia, caixa=(240, 40, 690, 345), maximo=7)
        hora = [0.55 + 0.36 * i for i in range(4)]
        ano = 1991 + sum(f.b >= h for h in hora)
        bate = max([0.0] + [math.exp(-f.desde(h) * 16) for h in hora if f.b >= h])
        with t.em(esc=1 + 0.045 * bate, centro=(462, 100)):
            _calendario(t, str(ano))
        for i, h in reversed(list(enumerate(hora))):  # as folhas arrancadas, voando para a câmera
            u = trecho(f.b, h, h + 1.15)
            if 0 < u < 1:
                s, lado = u ** 1.25, 1 if i % 2 else -1
                x, y = 462 + lado * 290 * s, 176 - 90 * math.sin(math.pi * min(1, u * 1.25)) + 210 * s * s
                with t.em(x, y, rot=lado * 95 * s - 2.5, esc=((1 + 1.7 * s) * (0.35 + 0.65 * abs(math.cos(2.4 * math.pi * s))), 1 + 1.7 * s)):
                    _folhinha(t, str(1991 + i))
        f.luz(462, 150, 210, (255, 236, 180), 0.22 + 0.25 * bate)
    f.acende()
    _fita(f, 0.45 + 5.0 * math.exp(-f.s * 7))
    if f.j < 5:  # a fita começando a tocar
        with f.vidro() as t:
            r = np.random.default_rng(f.n)
            t.mancha("-10,-10* 1290,-10* 1290,730* -10,730*", (16, 14, 40), 1 - f.j / 5)
            for y in range(0, 720, 9):
                x = r.uniform(-300, 300)
                t.mancha(ret(x, y, x + r.uniform(200, 1100), y + 6), BRANCO, r.uniform(0.1, 0.8) * (1 - f.j / 5))


def _tv_ligada(f, s, forca=0.30):
    """O videogame rodando na TV da sala."""
    t = f.t
    m = t.m_forma(TELA_TV)
    with t.recorte(m):
        _joguinho(t, s)
    _vidro_tv(t, m)
    f.luz(1034, 378, 190, (150, 210, 255), forca + 0.05 * onda(f.s * 7))


def videogame(f):
    f.viagem((1052, 372, 470), (1040, 378, 372), suave(f.u))
    with f.plano():
        f.fundo("sala de dia, TV", _sala_de_dia, caixa=(760, 120, 1330, 650), maximo=6)
        _tv_ligada(f, f.s + 1.0)
    _fita(f)


def familia(f):
    """Todo mundo torcendo na frente da TV."""
    f.viagem((568, 432, 640), (640, 360, 1280), suave(f.u))
    p = abs(math.sin(math.pi * f.d))  # um pulinho em cada batida
    estranha = trecho(f.b, 4.15, 4.35)
    pula = p * (1 - estranha)
    with f.plano():
        f.fundo("sala de dia", _sala_de_dia, maximo=3.2)
        _tv_ligada(f, f.s + 3.2)
        olha = (0.13 - 0.29 * estranha, 0.0)
        ri = "rindo" if int(f.d * 4) % 2 == 0 else "aberta"
        pai = replace(PARADO, est=1 + 0.018 * onda(2 * f.d), cab=(0.0, 0.02 * onda(2 * f.d - 0.15), 3 * onda(f.d * 0.5)), md=(0.92 + 0.05 * onda(2 * f.d), -0.36 - 0.20 * pula), cd=1, maod="punho")
        mae = replace(PARADO, est=1 + 0.012 * onda(f.d), cab=(0.0, 0.0, 4 * onda(f.d * 0.5 + 0.25)), md=(0.86, -0.30 - 0.10 * pula), cd=1, maod="aberta", gd=16 * onda(2 * f.d))
        if estranha > 0.5:
            pai, mae = replace(pai, md=None, cab=(-0.02, 0.0, -5)), replace(mae, md=None, gd=0.0, cab=(-0.02, 0.0, -5))
        cara = "feliz" if estranha < 0.5 else "confuso"
        kw = dict(olhar=olha, sombra=1)
        f.ator("pai_de_danicraft2000", 420, 664, 0.62, pai, cara, boca=ri if estranha < 0.5 else None, **kw)
        f.ator("mae_de_danicraft2000", 716, 664, 0.62, mae, cara, boca=("aberta" if estranha < 0.5 else None), **kw)
        bracos = (0.62 - 0.30 * pula, -0.30 - 0.62 * pula)
        filho = replace(PARADO, est=1 + 0.05 * (pula - 0.4), cab=(0.0, 0.03 * (0.5 - pula), 4 * onda(f.d * 0.5)), me=(-bracos[0], bracos[1]), md=bracos, ce=-1, cd=1, maoe="aberta", maod="aberta")
        if estranha > 0.5:
            filho = replace(PARADO, cab=(-0.03, 0, -6))
        f.ator("crianca", 568, 686 - 34 * pula ** 0.8, 0.42, filho, cara, boca="aberta" if estranha < 0.5 else None, olhar=olha)
        f.t.mancha(elipse(568, 688, 46 - 10 * pula, 7), (20, 12, 50), 0.34 - 0.12 * pula, macio=3)
        if estranha:  # a luz pisca: alguma coisa vem aí
            f.luz(216, 238, 330, CIANO, 0.55 * estranha * (0.6 + 0.4 * onda(f.s * 9)))
    f.acende()
    if estranha:
        f.lisa((60, 70, 170), 0.34 * estranha * (1 if f.n % 6 < 4 else 0.45), "mult")
    _fita(f, 0.5 + 2.2 * estranha)


# ------------------------------------------------------------- o céu fica estranho
def _janela_viva(f, forca=1.0):
    """A janela com a tempestade girando em cima do laboratório."""
    t, i = f.t, f.n // 3

    def moldura(c):
        with c.recorte(c.m_forma("-60,-60* 700,-60* 700,700* -60,700*").menos(c.m_forma(VIDRO))):
            _batente(c)
        c.traco(VIDRO, 2.8, fechado=True, afina=None)
        s = f.dn / FPS

        def vento(y, lado):
            q = max(0.0, (y - 110) / 310)
            return q * (9 + 15 * forca * (0.5 + 0.5 * onda(s * 1.1 - q * 0.55 + lado * 0.08)) + 5 * forca * onda(s * 2.7 - q * 1.2))
        _grades_e_cortinas(c, vento)
    with t.recorte(VIDRO):
        def ceu():
            c = Tela(70, 96, 362, 380, escala=1.6)
            with c.em(232 - 640 * 0.30, 116 - 60 * 0.30, esc=0.30):
                tempestade(c, 640, 60, 5, gira=i * 3 / FPS * 1.5)
            return c
        t.decalque(BONECOS.pega(("céu da janela", i), ceu), preso=True)
        f.feixe(232, 194, 96, 2.2, 7.5 + onda(f.s * 3))
        _la_fora(t, True, viva=True)
        g = f.sorteio()
        for b0, x, y in ((0.35, 118, 252), (1.25, 330, 262), (2.05, 150, 262), (2.6, 300, 268)):
            f.relampago(b0 + 0.02 * g.random(), x + 14, 104, x, y, 2.6, dura=0.34, clarao=0.10, semente=int(x), galhos=3)
        f.luz(232, 140, 120, CIANO, 0.5)
    f.peca(("moldura", f.dn, forca), moldura, (-20, 60, 440, 440), tom=(AZUL_NOITE,))
    f.luz(216, 238, 300, CIANO, 0.42 + 0.06 * onda(f.s * 5))


def janela(f):
    f.viagem((222, 246, 420), (230, 226, 300), suave(f.u), treme=0.8, giro=(0, -1.5))
    with f.plano():
        f.fundo("sala de noite, janela", _sala_de_noite, caixa=(-60, 20, 560, 480), maximo=6)
        _janela_viva(f, 1.0)
    f.acende()
    f.poeira(16, 5, CIANO, vx=60, vy=-14, tam=2.4, opac=0.5)


def tv_fora_do_ar(f):
    f.viagem((1040, 378, 360), (1034, 380, 300), suave(f.u), treme=1.2)
    with f.plano() as t:
        f.fundo("sala de noite, TV", _sala_de_noite, caixa=(760, 120, 1330, 650), maximo=6)
        m = t.m_forma(TELA_TV)
        with t.recorte(m):
            if f.j < 7 and f.j % 3 != 2:  # o jogo ainda tenta voltar, rasgado
                r = np.random.default_rng(f.n)
                for y in range(296, 460, 18):
                    with t.recorte(ret(930, y, 1140, y + 18)), t.em(r.uniform(-34, 34)):
                        _joguinho(t, 6.0)
            else:
                _chuvisco(t, f.n // 2)
                y = 296 + (f.s * 120) % 190  # a faixa que sobe pela tela
                t.mancha(ret(930, y, 1140, y + 26), BRANCO, 0.35, macio=5)
        _vidro_tv(t, m)
        pulsa = 0.55 + 0.20 * f.sorteio(2).random()
        f.luz(1034, 376, 260, (150, 210, 255), pulsa)
        f.luz(1034, 376, 560, (110, 160, 255), pulsa * 0.4)
    f.acende()


def familia_assustada(f):
    """O trovão estoura e os três se encolhem juntos."""
    f.viagem((610, 383, 1060), (545, 400, 700), suave(f.u), treme=2.4)
    clarao = 0.0
    susto = passa(trecho(f.d, 0.0, 0.30), 2.4)
    with f.plano():
        f.fundo("sala de noite", _sala_de_noite, maximo=3.2)
        t = f.t
        m = t.m_forma(TELA_TV)
        with t.recorte(m):
            _chuvisco(t, f.n // 2)
        _vidro_tv(t, m)
        _janela_viva(f, 1.4)
        t.pintar(t.m_forma("120,566* 400,566* 560,800* 190,800*").desfoca(9 * t.k), CIANO, 0.20, "tela")
        f.luz(1034, 376, 240, (150, 210, 255), 0.42 + 0.16 * f.sorteio(2).random())
        for b0 in (0.05, 2.0, 3.45, 4.3):
            s = f.desde(b0)
            if 0 <= s < 0.5:
                clarao = max(clarao, math.exp(-s * 8) * (0.5 if int(s * FPS) % 5 == 3 else 1))
        g = f.sorteio(7)
        tr = [(g.uniform(-1.3, 1.3), g.uniform(-0.8, 0.8)) for _ in range(3)]
        encolhe = replace(PARADO, est=1 - 0.05 * susto, cab=(0.02, 0.03, 0.0))
        kw = dict(cara="assustado", marcas=("sombra",), olhar=(-0.10, -0.05), tom=LUZ_FRIA if clarao < 0.4 else (((196, 226, 255), 0.6),), sombra=1.4)
        pai = replace(encolhe, tronco=-3, me=(-0.46, 0.30 - 0.05 * susto), md=(0.62, 0.24), ce=-1, cd=-1, maoe="aberta", maod="aberta")
        mae = replace(encolhe, tronco=-4, me=(-0.50, 0.24), md=(-0.24, -0.02), ce=1, cd=1, maoe="aberta", maod="aberta", gd=60)
        filho = replace(encolhe, est=1 - 0.09 * susto, me=(0.26, -0.10), md=(-0.26, -0.10), ce=-1, cd=1, maoe="aberta", maod="aberta", ge=-40, gd=40)
        pulo = 26 * math.sin(math.pi * trecho(f.d, 0.0, 0.42))
        f.ator("pai_de_danicraft2000", 446 + tr[0][0], 660 - pulo * 0.6 + tr[0][1], 0.60, pai, **kw)
        f.ator("mae_de_danicraft2000", 690 + tr[1][0], 660 - pulo * 0.7 + tr[1][1], 0.60, mae, **kw)
        f.ator("crianca", 570 + tr[2][0] * 1.4, 682 - pulo + tr[2][1], 0.41, filho, **kw)
    f.clareia(0.34 * clarao)
    f.acende()


# ------------------------------------------------------------- o laboratório liga
def _lab_de_noite(c):
    with c.em(0, 128):
        cenarios.laboratorio(c, ceu=lambda _: None)
    noite(c, (74, 92, 190), 0.86)
    c.cor_linha = LINHA


LUZES_LAB = ((604, 372, 40), (656, 356, 40), (708, 354, 40), (758, 358, 40), (798, 372, 40), (690, 440, 120), (1040, 512, 70))


def _lab(f, ligado=1.0, veloz=1.0):
    """O laboratório de noite, com a máquina ligada. ligado: de 0 a 1."""
    ceu_vivo(f, 702, 40, 3, escuro=0.45 * (1 - ligado), veloz=veloz, prof=0.55)
    with f.plano():
        f.feixe(702, 240, -80, 15 * ligado, 58 * ligado, brilho=min(1, ligado * 1.4))
        f.fundo("laboratório de noite", _lab_de_noite, maximo=4.0)
        for i, (x, y, r) in enumerate(LUZES_LAB):
            f.luz(x, y, r, (255, 214, 110) if r == 40 else (120, 255, 190) if r == 70 else CIANO, 0.55 + 0.12 * onda(f.s * 3 + i * 0.37))
        if ligado > 0.05:
            for i in range(4):  # os anéis sobem pelo feixe
                u = (f.s * 1.5 + i / 4) % 1
                y = 232 - 250 * u
                f.anel(702, y, 34 + 96 * u, 4.4, forca=ligado * min(1, u * 6) * (1 - u) ** 0.5, achata=0.26)
            f.luz(702, 250, 230, CIANO, 0.85 * ligado)


def maquina_liga(f):
    """A máquina junta energia e solta o feixe, e a câmera sobe com ele."""
    carga, solta = trecho(f.b, 0, 1.0), f.desde(1.0)
    ligado = passa(solta / 0.28, 2.2) if solta > 0 else 0.0
    sobe = suave(trecho(f.b, 1.0, 3.7))
    f.camera(702, 352 - 16 * carga - 44 * sobe, 660 - 60 * suave(carga) + 390 * sobe, 1.6 * (1 - sobe), treme=1.5 * carga + f.bate(26, solta, 0.8) + 2.0 * (solta > 0))
    _lab(f, ligado, veloz=1.0 + 0.6 * (solta > 0))
    with f.plano():
        if solta < 0:  # faíscas entrando na máquina
            for i in range(26):
                g = np.random.default_rng(i)
                q = (f.s * g.uniform(1.4, 2.4) + g.random()) % 1
                a, r = g.uniform(0, 6.28), 210 * (1 - q) ** 1.4 + 6
                x, y = 702 + math.cos(a) * r, 236 + math.sin(a) * r * 0.8
                f.t.mancha(elipse(x, y, 1.0 + 2.6 * q), GELO, min(1, q * 2) * carga)
            f.luz(702, 236, 60 + 130 * carga, CIANO, 0.95 * carga)
            for i in range(3):
                if f.sorteio(i).random() < carga:
                    a = f.sorteio(i + 9).uniform(0, 6.28)
                    f.raio(702, 236, 702 + math.cos(a) * 92, 236 + math.sin(a) * 60, 3.4, semente=i + 3, galhos=1, tremor=0.24)
        else:
            f.anel(702, 236, 60 + 1300 * solta, 16 * math.exp(-solta * 3), forca=max(0, 1 - solta * 1.7), achata=0.42)
            f.faiscas(702, 230, 40, 11, solta, 900, cai=500)
            for b0, x0, x1, y1 in ((1.5, 470, 380, 470), (2.0, 930, 1040, 430), (2.5, 560, 520, 330), (3.0, 860, 930, 400), (3.4, 240, 160, 520)):
                f.relampago(b0, x0, -60, x1, y1, 9, semente=int(x0), clarao=0.20)
    if 0 <= solta < 0.2:
        f.clareia(0.9 * (1 - solta / 0.2))


def laboratorio_inteiro(f):
    f.viagem((640, 372, 1240), (660, 352, 1120), f.u, treme=1.6, giro=(-0.8, 0.8))
    _lab(f, 1.0, veloz=1.5)
    with f.plano():
        for b0, x0, x1, y1, w in ((0.0, 210, 96, 520, 12), (0.5, 1040, 1180, 470, 12), (1.0, 430, 520, 330, 9), (1.35, 300, 330, 560, 9), (1.75, 1180, 1080, 420, 11),
                                  (2.0, 120, 60, 560, 13), (2.35, 900, 930, 380, 9), (2.7, 520, 400, 470, 10)):
            f.relampago(b0, x0, -50, x1, y1, w, semente=int(x0) + 5, clarao=0.26)
        for i, (x, y) in enumerate(((520, 432), (900, 420))):
            if f.sorteio(i).random() < 0.6:
                f.raio(702 + (-56 if i == 0 else 56), 262, x, y, 4.0, semente=21 + i, galhos=2, tremor=0.2)


def gargalhada(f):
    """O Amongo rindo na frente da máquina dele."""
    f.viagem((330, 505, 720), (268, 492, 560), suave(f.u), treme=1.4, giro=(3, -2))
    _lab(f, 1.0, veloz=1.5)
    ri = onda(f.d * 3)
    pose = replace(PARADO, est=1 + 0.045 * ri, tronco=-5 + 2 * onda(f.d * 0.5), cab=(0, 0.02 * ri, -6 + 3 * ri), me=(-0.98, -0.66 - 0.06 * ri), md=(0.98, -0.70 + 0.06 * ri), ce=-1, cd=1, maoe="aberta", maod="aberta")
    with f.plano():
        for b0, x0, x1, y1, w in ((0.0, 60, 20, 560, 11), (0.75, 520, 480, 500, 10), (1.5, 150, 60, 420, 12), (2.0, 640, 560, 470, 10), (2.4, 40, 110, 380, 12)):
            f.relampago(b0, x0, -50, x1, y1, w, semente=int(x0) + 5, clarao=0.24)
        f.acende()
        f.ator("amongo", 262, 706, 0.90, pose, "gargalhada", boca="gargalhada" if ri > -0.3 else "malvada", tom=(((150, 160, 236), 0.50),), aura=(CIANO, 1.0), sombra=1, punho=SOME, pisca_=0)


# ------------------------------------------------------------ a tempestade na cidade
AMIGOS = ("danicraft2000", "samu_gamer", "rafa_pro_rei", "lcjunior2", "leo")
NA_CIDADE = (("samu_gamer", 172), ("danicraft2000", 408), ("leo", 652), ("rafa_pro_rei", 868), ("lcjunior2", 1094))
ATINGIDO = replace(PARADO, est=1.03, cab=(0.0, -0.02, -5), md=(0.98, -0.62), cd=1, maod="aberta")


def _cidade_de_noite(c):
    cenarios.cidade(c, ceu=lambda _: None)
    noite(c, (74, 92, 190), 0.86)
    c.cor_linha = LINHA


def raios_nos_relogios(f):
    """Um raio para cada relógio, um atrás do outro."""
    f.viagem((640, 400, 1130), (640, 352, 1270), suave(f.u), treme=2.0)
    ceu_vivo(f, 640, 10, 8, veloz=1.6)
    with f.plano():
        f.fundo("cidade de noite", _cidade_de_noite)
        f.luz(640, 20, 520, CIANO, 0.40)
        for i, (nome, x) in enumerate(NA_CIDADE):
            b0 = 0.30 + 0.48 * i
            s, sd = f.desde(b0), (f.d - b0) * 60 / BPM
            if sd < 0:  # olhando para o céu, com medo
                p = replace(PARADO, cab=(0.0, 0.01 * onda(f.d + i * 0.3), -4 + onda(f.d * 0.7 + i * 0.2)))
                f.ator(nome, x, 684, 0.60, p, "assustado", olhar=(0.03, -0.12), tom=(((150, 176, 246), 0.62),), sombra=1, comum=True)
                continue
            g = f.sorteio(i)
            puxa = passa(sd / 0.22, 2.2)
            treme = 3.2 * math.exp(-sd * 2.0)
            p = entre(replace(ATINGIDO, md=(0.50, 0.30)), ATINGIDO, puxa)
            xx, chao = x + g.uniform(-treme, treme), 684 - 26 * math.sin(math.pi * min(1, sd / 0.35))
            px, py = f.pulso(nome, xx, chao, 0.60, p)
            branco = math.exp(-s * 9)
            f.ator(nome, xx, chao, 0.60, p, "assustado", boca="grito" if sd < 0.5 else None, tom=(((190, 214, 255), 0.50),), aura=(CIANO, 1.0),
                   tinta=(GELO, round(0.85 * branco, 1)) if branco > 0.05 else None, comum=True)
            f.relampago(b0, x + 150 - 18 * i, -60, px, py, 13, dura=0.55, clarao=0.30, semente=31 + i, galhos=4, tremor=0.10)
            f.luz(px, py, 96 + 50 * branco, (220, 250, 255), 0.95)
            f.faiscas(px, py, 16, 40 + i, s, 520)
            for a in range(2):  # a eletricidade que fica em volta do braço
                if g.random() < 0.75:
                    ang = g.uniform(0, 6.28)
                    f.raio(px, py, px + 62 * math.cos(ang), py + 62 * math.sin(ang), 2.6, semente=i * 7 + a, galhos=1, tremor=0.25)


def olha_o_pulso(f):
    """O DANICRAFT2000 segura o braço e olha o relógio cheio de eletricidade."""
    p = replace(PARADO, est=1.0 + 0.01 * onda(f.d), tronco=2, cab=(0.03, 0.0, 6), md=(0.66, -0.34), cd=-1, maod="punho", me=(1.06, 0.30), ce=-1, maoe="aberta", ge=-30, frente="de")
    g = f.sorteio(3)
    x, chao, e = 408 + g.uniform(-1.6, 1.6), 684, 0.60
    px, py = f.pulso("danicraft2000", x, chao, e, p)
    u = suave(f.u)
    f.camera(430 + (px - 12 - 430) * u, 520 + (py + 4 - 520) * u, 470 - 262 * u, -2 + 4 * u, treme=2.2)
    ceu_vivo(f, 640, 10, 8, veloz=1.6)
    with f.plano():
        f.fundo("cidade de noite, perto", _cidade_de_noite, caixa=(120, 260, 760, 720), maximo=5)
        f.ator("danicraft2000", x, chao, e, p, "assustado", olhar=(0.12, 0.06), marcas=(), tom=(((190, 214, 255), 0.45),), aura=(CIANO, 1.0), comum=True)
        pulsa = 0.75 + 0.25 * onda(f.s * 6)
        f.luz(px, py, 60 + 50 * u, CIANO, 0.9 * pulsa)
        f.luz(px, py, 26, BRANCO, 0.8 * pulsa)
        for a in range(5):
            if g.random() < 0.8:
                ang = g.uniform(0, 6.28)
                r = g.uniform(34, 70)
                f.raio(px, py, px + r * math.cos(ang), py + r * math.sin(ang), 1.9, semente=a, galhos=1, tremor=0.25)
        f.relampago(0.0, 560, 40, px, py, 8, dura=0.4, clarao=0.3, semente=5)
        f.relampago(1.35, 330, 40, px, py, 7, dura=0.4, clarao=0.3, semente=9)
    f.clareia(0.9 * entra(trecho(f.b, 1.6, 2.0), 2))


# ----------------------------------------------------------- nasce o Relógio de Poder
def _braco_sem_relogio(nome, rot):
    def faz(c):
        braco_de_perto(c, nome, giro=giro_do_braco(rot), usa=lambda _: None)
    return faz


def nasce_o_relogio(f):
    """O raio entra no relógio digital e ele vira o Relógio de Poder."""
    b = f.b
    bate, forma, abre = f.desde(0.95), f.desde(1.55), f.desde(2.15)
    aproxima = suave(trecho(b, 0, 0.95)) - 1.0 * sai(trecho(b, 1.55, 1.95)) + 0.55 * suave(trecho(b, 2.2, 3.4)) + 1.6 * entra(trecho(b, 3.55, 4.0), 3)
    f.camera(560 + 24 * aproxima, 408 - 12 * aproxima, 1010 - 190 * aproxima, 3 - 5 * f.u, treme=1.6 + f.bate(34, bate, 0.7) + f.bate(22, forma, 0.5) + 5 * entra(trecho(b, 3.4, 4), 2))
    ceu_vivo(f, 700, 20, 12, veloz=1.8, prof=0.3)
    with f.plano(0.4):
        impacto(f, (40, 130, 246), 9, 1.7, 560, 420, opac=0.55 if bate > 0 else 0.30)
    with f.plano() as t:
        f.luz(560, 420, 620, CIANO, 0.75 if bate > 0 else 0.35)
        f.acende()
        rot, e = 86, 1.56
        soco = 1 + 0.10 * math.exp(-max(0, bate) * 7) * (bate > 0) * math.cos(max(0, bate) * 40)
        with t.em(560, 436 + 9 * onda(f.s * 0.8), rot=rot + 1.2 * onda(f.s * 0.55), esc=e * soco):
            f._carimbo(("braço", "danicraft2000"), _braco_sem_relogio("danicraft2000", rot), (-200, -330, 200, 700), 2.0, None, (CIANO, 1.0 if bate > 0 else 0.5), 1.0, ())
            with t.em(rot=-90, esc=0.78):
                derrete = trecho(b, 0.95, 1.10)
                if forma < 0:  # ainda é o relógio comum, virando luz
                    with t.em(esc=1 + 0.10 * derrete * (1 + onda(f.s * 9))):
                        f._carimbo(("comum",), lambda c: relogio_comum(c, (8, 8)), (-190, -190, 200, 190), 2.0, None, None, 1.0, (), tinta=(GELO, round(derrete, 1)) if derrete else None)
                else:
                    u = passa(forma / 0.30, 3.0)
                    q = prende(passa(abre / 0.34, 1.6), 0, 1.12) if abre > 0 else 0.0
                    energia = int(prende((f.d - 2.75) * 9, 0, 5))
                    tinta = round(1 - trecho(forma, 0.02, 0.26), 1)
                    with t.em(esc=0.72 + 0.28 * u):
                        f._carimbo(("poder", round(q, 2), energia), lambda c: relogio(c, "danicraft2000", energia=energia, pulseira=(8, 8), abre=min(1.0, q)), (-190, -260, 230, 190), 2.0, None, None, 1.0, (),
                                   tinta=(GELO, tinta) if tinta else None)
                    if abre > 0:  # a luz que sai de dentro
                        f.luz(0, 0, 300, CIANO, 0.35 + 0.65 * math.exp(-abre * 4))
        brilho = min(1.0, 0.35 + 0.65 * derrete) if forma < 0 else 0.42 + 0.58 * math.exp(-forma * 4)
        f.luz(560, 430, 330, CIANO, brilho)
        if bate < 0:  # a eletricidade corre pelo braço até o relógio
            g = f.sorteio(1)
            for i in range(3):
                x = 200 + 300 * trecho(b, 0, 0.95) + g.uniform(-40, 40)
                f.raio(x - 150, 440 + g.uniform(-70, 70), x + 30, 430 + g.uniform(-50, 50), 4.0, semente=i, galhos=2, tremor=0.24)
        f.relampago(0.95, 420, -80, 552, 380, 30, dura=0.62, clarao=0.0, semente=17, galhos=7, tremor=0.12)
        f.relampago(1.02, 980, -80, 600, 380, 18, dura=0.50, clarao=0.0, semente=44, galhos=5, tremor=0.12)
        for i, (x0, y0, x1, y1) in enumerate(((400, 330, 150, 190), (392, 540, 190, 690), (720, 300, 930, 130), (716, 560, 850, 700), (560, 610, 520, 730))):
            f.relampago(1.55 + 0.04 * i, x0, y0, x1, y1, 8, dura=0.45, clarao=0.0, semente=60 + i, galhos=3, tremor=0.18)
            f.relampago(3.05 + 0.10 * i, x0, y0, x1, y1, 6, dura=0.36, clarao=0.0, semente=70 + i, galhos=3, tremor=0.18)
        for s, w in ((forma, 26), (abre, 18)):
            if s > 0:
                f.anel(560, 430, 90 + 1500 * s, w * math.exp(-s * 2.4), forca=max(0, 1 - s * 1.5))
                f.faiscas(560, 430, 46, int(w), s, 1100, tam=7)
    f.clareia(1.0 * (bate > 0) * math.exp(-max(0, bate) * 6) + 0.55 * (forma > 0) * math.exp(-max(0, forma) * 8))
    f.acende()
    if 0 <= bate < 0.07:  # o quadro do impacto, com as cores trocadas
        f.t.cores([[-1, 0, 0], [0, -1, 0], [0, 0, -1]], (1, 1, 1))
    f.lisa((236, 250, 255), entra(trecho(b, 3.72, 4.0), 2))


# ---------------------------------------------------------------- a transformação
def _mao_no_relogio(chega):
    """O braço do relógio na frente do rosto e a outra mão indo apertar o botão."""
    a = Pose(me=(-0.10, 0.80), md=(0.50, 0.55), ce=-1, cd=-1, maoe="solta", maod="punho", pe=None, pd=None, frente="de")
    b = replace(a, me=(0.98, 0.14), md=(0.62, -0.30), maoe="aponta", ge=-34, cab=(0.0, 0.0, 3))
    return entre(a, b, chega)


JEITOS = ((0.0, -3.0, 1), (24.0, 3.0, -1), (-20.0, -2.0, 1), (16.0, 4.0, -1), (0.0, -4.0, 1))  # desvio e giro da câmera de cada um


def rosto(i, f):
    """A cara de quem não vai fugir, com o relógio na frente."""
    nome, (dx, giro, lado) = AMIGOS[i], JEITOS[i]
    c = ELENCO[nome].cor
    u = sai(f.u, 2)
    f.camera(650 + dx + lado * (34 - 40 * u), 318 - 6 * u, 900 - 90 * u, giro * (1 - 0.5 * u), treme=1.0)
    with f.plano(0.3):
        correria(f, escurecer(c, 0.25), clarear(c, 0.30), 11 + i, vel=2300.0 * lado, ang=-8 * lado, risco=BRANCO)
    p = _mao_no_relogio(passa(trecho(f.d, 0.08, 0.62), 1.4))
    e = {"danicraft2000": 1.62, "samu_gamer": 1.66, "rafa_pro_rei": 1.60, "lcjunior2": 1.86, "leo": 1.86}[nome]
    with f.plano():
        chao = 372 + e * ELENCO_ALTO[nome]
        f.ator(nome, 610, chao, e, p, "determinado", aura=(CIANO, 0.75), olhar=(0.07, 0.05) if 0.30 < f.b < 0.72 else (0.0, 0.0), pisca_=0)
        px, py = f.pulso(nome, 610, chao, e, p)
        f.luz(px, py, 130, CIANO, 0.35 + 0.65 * trecho(f.b, 0.55, 1.0))
        if f.b > 0.62:
            f.faiscas(px, py, 18, i, f.desde(0.62), 620)
    f.clareia(0.8 * entra(trecho(f.b, 0.72, 1.0), 2))


ELENCO_ALTO = {"danicraft2000": 296, "samu_gamer": 262, "rafa_pro_rei": 300, "lcjunior2": 196, "leo": 196}  # do chão até o queixo


def aperta(i, f):
    """O dedo aperta o botão de raio e o bicho pula da tela."""
    nome = AMIGOS[i]
    c, (manga, manga_l, _, pele, pele_l) = ELENCO[nome].cor, MANGAS[nome]
    toca = f.desde(0.24)
    f.camera(640 - 60 * suave(f.u), 366, 800 - 330 * entra(trecho(f.b, 0.24, 0.75), 2.4), JEITOS[i][1] * 1.5, treme=1.0 + f.bate(16, toca, 0.6))
    with f.plano(0.3):
        impacto(f, c, 60 + i, 1.8, 600, 366)
    with f.plano() as t:
        f.luz(590, 366, 520, CIANO, 0.30 + 0.5 * (toca > 0) * math.exp(-max(0, toca) * 3))
        f.acende()
        aperto = 7 * (toca > 0) * math.exp(-max(0, toca) * 14)
        q = passa(trecho(f.d, 0.0, 0.16), 1.6)
        with t.em(584 - aperto, 372, rot=-5 + 2 * JEITOS[i][1] * 0.3, esc=1.62):
            f._carimbo(("aperta", nome, round(q, 2)), lambda c_: relogio(c_, nome, energia=5, pulseira=(300, 300), abre=min(1.0, q)), (-200, -420, 260, 420), 2.6, None, (CIANO, 0.9), 1.0, ())
            if toca > 0:
                f.luz(0, -13, 150 + 200 * toca, BRANCO, 0.9 * trecho(toca, 0.02, 0.30))
                f.luz(152, 0, 90, (255, 230, 120), math.exp(-toca * 6))
        volta = 260 * (1 - sai(trecho(f.b, 0.0, 0.24), 2.4)) + 330 * entra(trecho(f.b, 0.40, 0.75), 2)
        with t.em(584 + 172 * 1.62 - aperto + volta, 372 - 16 + volta * 0.22, rot=-5 + volta * 0.03, esc=1.34):
            f._carimbo(("dedo", nome), lambda c_: dedo(c_, (manga, manga_l), pele, pele_l), (-20, -70, 250, 90), 2.4, None, None, 1.0, ())
        if toca > 0:
            f.anel(584 + 246, 372, 30 + 1300 * toca, 20 * math.exp(-toca * 3), forca=max(0, 1 - toca * 2.2))
            f.faiscas(584 + 246, 360, 34, 80 + i, toca, 1000, c=(255, 226, 110), tam=6)
            for a in range(4):
                g = f.sorteio(a)
                ang = g.uniform(0, 6.28)
                f.raio(584, 350, 584 + 420 * math.cos(ang), 350 + 330 * math.sin(ang), 6, semente=a + 5, galhos=2, tremor=0.2, brilho=min(1, toca * 6))
    f.acende()
    f.lisa((236, 250, 255), entra(trecho(f.b, 0.52, 0.75), 2))


# a pose de cada mutante depois da explosão
GARRAS = replace(POUSO, quadril=(0.0, 0.40), tronco=10, est=0.92, cab=(0.0, 0.02, -6), me=(-0.78, -0.18), md=(0.88, -0.28), ce=-1, cd=1, maoe="aberta", maod="aberta", pe=(-0.98, 1.0, 0), pd=(0.86, 1.0, 0), le=-1, je=-1, orelha=-12)
FORTE = replace(CARREGA, quadril=(0.0, 0.16), tronco=3, est=1.02, cab=(0.0, 0.0, -4), me=(-0.70, 0.34), md=(0.78, 0.30), maoe="punho", maod="punho", ge=10, gd=-10, orelha=-6)
NINJA = Pose(quadril=(0.05, 0.36), tronco=12, est=0.95, cab=(0.02, 0.02, -8), me=(-0.78, 0.10), md=(0.98, -0.24), ce=-1, cd=1, maoe="punho", maod="aberta", gd=-20, pe=(-1.10, 0.96, 24), pd=(0.80, 1.0, 0), le=1, ld=1, orelha=24)
POSES = {"danicraft2000": VITORIA, "samu_gamer": NINJA, "rafa_pro_rei": GARRAS, "lcjunior2": FORTE, "leo": CHUTE}
TAMANHO = {"danicraft2000": 1.10, "samu_gamer": 1.20, "rafa_pro_rei": 1.24, "lcjunior2": 1.20, "leo": 1.06}


def _nome_grande(nome, tam=150):
    """O nome do herói em letra de logo, com o meio em (0, 0)."""
    cor_ = ELENCO[nome].cor

    def faz(c):
        m = c.m_texto(ELENCO[nome].nome, 0, 0, tam, espaco=4)
        _letras(c, m, [(255, 255, 255), clarear(cor_, 0.55), cor_], -tam * 0.36, tam * 0.36, borda=9, fundura=14)
    return faz


def vira_mutante(i, f):
    """A luz estoura e o mutante aparece, com o nome dele batendo na tela."""
    nome = AMIGOS[i]
    c, lado = ELENCO[nome].cor, JEITOS[i][2]
    s, sd = f.s, f.ds
    cresce = passa(sd / 0.24, 2.4)
    f.camera(640 - lado * 26 * f.u, 360, 1300 - 112 * sai(f.u, 1.6), -JEITOS[i][1] * 0.7 * (1 - f.u), treme=1.2 + f.bate(30, s, 0.7) + f.bate(16, f.desde(0.52), 0.6))
    with f.plano(0.35):
        impacto(f, c, 90 + i, 1.9, 640, 380)
    f.luz(640, 380, 640, CIANO, 0.35 + 0.65 * math.exp(-s * 4))
    f.acende()
    dx = 74 if nome == "leo" else 0  # o LÉO fica mais para o lado, senão o pé dele tampa o acento do nome
    pousa = suave(trecho(f.d, 0.34, 0.62))
    pose = entre(EXPLODE, POSES[nome], passa(pousa, 1.2) if pousa < 1 else 1.0)
    if pousa >= 1:
        pose = replace(pose, est=pose.est * (1 + 0.012 * onda(f.d)), orelha=pose.orelha + 9 * onda(f.d * 1.6))
    with f.plano():
        # o nome atravessa a tela por trás e para embaixo
        n = passa(trecho(f.b, 0.42, 0.66), 1.4)
        if n > 0:
            larg = largura_texto(ELENCO[nome].nome, 150) + 4 * len(ELENCO[nome].nome) + 40
            f.peca(("nome", nome), _nome_grande(nome), (-larg / 2 - 10, -110, larg / 2 + 10, 130), 640 - dx - lado * (1 - n) * 1200 - lado * 14 * f.u, 590, e=min(0.98, 1060 / larg), rot=-3.4 * lado, contorno=0)
        for a in range(9):
            ang = a * 0.698 + 0.3
            f.relampago(0.02 * a, 640 + dx, 360, 640 + dx + 760 * math.cos(ang), 360 + 520 * math.sin(ang), 9, dura=0.42, clarao=0.0, semente=90 + a + 10 * i, galhos=3, tremor=0.15)
        luz_ = round(1 - trecho(sd, 0.13, 0.36), 1)
        quem = nome if sd < 0.066 else nome + "_mutante"
        if quem == nome:
            f.ator(nome, 640 + dx, 640, 1.10, PARADO, "determinado", tinta=(GELO, 1.0), aura=(CIANO, 1.0), amassa=1.25, contorno=False)
        else:
            f.ator(quem, 640 + dx, 556 - 40 * math.sin(math.pi * trecho(f.d, 0.0, 0.5)) - 20 * n, TAMANHO[nome] * (0.55 + 0.45 * cresce), pose, "grito" if pousa < 0.5 else "determinado", tinta=(GELO, luz_) if luz_ else None,
                   aura=(CIANO, 1.0), amassa=1 + 0.16 * math.exp(-sd * 9) * math.cos(sd * 34), pisca_=0, abre=1.1 if pousa < 0.5 else 1.0)
        f.anel(640 + dx, 372, 80 + 1700 * s, 30 * math.exp(-s * 2.6), forca=max(0, 1 - s * 1.7))
        f.faiscas(640 + dx, 380, 60, 30 + i, s, 1500, tam=8)
        f.poeira(26, i, clarear(c, 0.3), vy=-260, tam=4, opac=0.8)
    f.clareia(0.7 * math.exp(-s * 8))


def _cabeca_figurinha(nome, cara):
    """Só a cabeça, com borda branca de figurinha, com o meio em (0, 0)."""
    m = MODELOS[nome]
    x0, y0, x1, y1 = m.caixa_cabeca

    def faz(c):
        with c.em(-(x0 + x1) / 2, -(y0 + y1) / 2):
            m.cabeca(c, cara)
        c.contorno_geral(1.2)
        c.contorno_geral(6.5 * (y1 - y0) / 230, BRANCO)
    return faz, x1 - x0, y1 - y0


def cinco_transformados(f):
    """As cinco faixas batem na tela, uma por vez: o amigo, o relógio e o mutante."""
    fim = entra(trecho(f.b, 3.25, 4.0), 2.6)
    f.camera(640, 360 + 6 * onda(f.s * 0.4), 1280 - 60 * suave(trecho(f.b, 1.6, 3.4)) - 420 * fim, 1.2 * onda(f.s * 0.25) + 5 * fim, treme=0.8 + sum(f.bate(13, f.desde(0.30 * i + 0.16), 0.35) for i in range(5)) + 10 * fim)
    f.lisa((12, 10, 34))
    with f.plano() as t:
        for i, nome in enumerate(AMIGOS):
            x0, x1, c, lado = i * 256, (i + 1) * 256, ELENCO[nome].cor, 1 if i % 2 else -1
            u = sai(trecho(f.b, 0.30 * i, 0.30 * i + 0.34), 3)
            if u <= 0:
                continue
            a, b = (-400 if i == 0 else x0), (1700 if i == 4 else x1)
            with t.em((1 - u) * 80 * lado, (1 - u) * 900 * lado):
                tira = f"{a + 62},-60* {b + 62},-60* {b - 62},780* {a - 62},780*"
                with t.recorte(tira):
                    t.mancha(tira, c, grad=("reto", 0, 0, 0, 720, [(0, escurecer(c, 0.45)), (0.5, clarear(c, 0.42)), (1, escurecer(c, 0.25))]))
                    r = np.random.default_rng(6 + i)
                    m = None
                    for _ in range(20):
                        x, y, h, w = r.uniform(x0 - 80, x1 + 80), r.uniform(0, 1100), r.uniform(160, 460), r.uniform(1.5, 6)
                        y = (y + f.s * 1500 * -lado * r.uniform(0.8, 1.3)) % 1240 - 460
                        k = t.m_traco(f"{x + h * 0.074},{y} {x - h * 0.074},{y + h}", w, afina=(0, 0))
                        m = k if m is None else m.ou(k)
                    t.pintar(m, BRANCO, 0.34)
                if i:
                    t.traco(f"{x0 + 62},-60 {x0 - 62},780", 11, LINHA, afina=(1, 1))
                    t.traco(f"{x0 + 62},-60 {x0 - 62},780", 4.5, BRANCO, afina=(1, 1))
                x = x0 + 128
                cai = f.desde(0.30 * i + 0.16)
                bal = 0.10 * math.exp(-max(0, cai) * 5) * math.cos(max(0, cai) * 26)
                for quem, cara, cx, cy, l, al, g in ((nome, "determinado", x + 28, 142, 208, 232, 1), (nome + "_mutante", "determinado" if f.b < 2.6 else "grito", x - 26 + (20 if i == 0 else 0), 556, 230, 254, -1)):
                    faz, w, h = _cabeca_figurinha(quem, cara)
                    e = min(l / w, al / h) * (1 + bal) * (1 + 0.025 * onda(f.b + i * 0.2))
                    f.peca(("figurinha", quem, cara), faz, (-w * 0.95, -h * 0.85, w * 0.95, h * 0.85), cx, cy, e, rot=g * 2.4 * onda(f.b * 0.5 + i * 0.17))
                with t.em(x, 354, esc=0.47 * (1 + bal)):
                    f.luz(0, 0, 260, GELO, 0.55 + 0.2 * onda(f.b * 2 + i * 0.2))
        f.acende()
        for i, nome in enumerate(AMIGOS):
            u = sai(trecho(f.b, 0.30 * i, 0.30 * i + 0.34), 3)
            if u > 0:
                lado = 1 if i % 2 else -1

                def rel(c, nome=nome):
                    relogio(c, nome, aberta=True, tampa=False, pulseira=(0, 0))
                    c.contorno_geral(3)
                    c.contorno_geral(9, BRANCO)
                f.peca(("relógio solto", nome), rel, (-170, -170, 200, 170), i * 256 + 128 + (1 - u) * 80 * lado, 354 + (1 - u) * 900 * lado, 0.47)
        liga = trecho(f.b, 1.85, 2.1)
        if liga:
            f.raio(-60, 366, -60 + 1420 * liga, 344, 15 + 14 * fim, semente=12, galhos=9, tremor=0.05, brilho=0.92 + 0.08 * onda(f.s * 8))
            f.clareia(0.45 * math.exp(-f.desde(1.95) * 6) if f.b > 1.95 else 0)
    f.acende()
    f.lisa((236, 250, 255), entra(trecho(f.b, 3.70, 4.0), 2))


ROSTOS = tuple(partial(rosto, i) for i in range(5))
APERTOS = tuple(partial(aperta, i) for i in range(5))
MUTANTES_ = tuple(partial(vira_mutante, i) for i in range(5))
