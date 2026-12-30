"""Cenas 7 a 11 da abertura: o logo, a equipe, os minis, os robôs do mal, os 5 relógios e os olhos dos vilões."""
from dataclasses import replace
from functools import partial

from . import cenarios
from .abertura import AZUL, VERMELHO, VERMELHO_LUZ
from .atores import cara_viva
from .capangas import CORES_MINI
from .caras import brilho4
from .cenarios import fundo
from .cenas_inicio import _lab
from .curvas import Cam
from .efeitos import TUDO, noite
from .elenco import ELENCO
from .escurecer import BATIDAS, _olhos
from .esqueleto import CARREGA, EXPLODE, PARADO, POUSO, VITORIA, corre, entra, entre, onda, passa, respira, sai, suave, trecho
from .filme import *  # noqa: F401,F403
from .logo import chapeu_do_logo, epicas_aventuras, nome_da_serie, plaquinha_de, raio_desenhado
from .relogio import braco_de_perto, giro_do_braco

CORES = tuple(CORES_MINI.values())
VERDE_PORTAO = (120, 255, 170)


def baque(s, dura=0.15, de=2.7):
    """Tamanho de uma coisa que vem da câmera e bate na tela. s: segundos."""
    if s < dura:
        return de + (1 - de) * entra(max(0, s) / dura, 1.5)
    q = s - dura
    return 1 - 0.09 * math.exp(-q * 10) * math.cos(q * 36)


# ------------------------------------------------------------------ cena 7: o logo
CAIXA_LOGO = (110, 20, 1180, 520)


def _brilho_nas_letras(faz, u):
    """Uma faixa de luz que passa só por dentro das letras."""
    def pinta(c):
        m = faz(c)
        c.limpar()
        x = 60 + 1240 * u
        with c.recorte(m):
            c.mancha(f"{x},0* {x + 84},0* {x - 76},540* {x - 160},540*", BRANCO, 0.92, macio=5)
            c.mancha(f"{x + 112},0* {x + 130},0* {x - 30},540* {x - 48},540*", BRANCO, 0.8, macio=2)
    return pinta


def logo_vivo(f, cima=-9.0, nome=-9.0, raios=-9.0, brilhos=()):
    """O logo chegando em pedaços. cada número é a batida em que aquele pedaço bate na tela."""
    t = f.t
    pulsa = 1 + 0.016 * math.exp(-(f.B % 1) * 5)
    com = [(f.desde(b) if b > -9 else 99.0) for b in (cima, nome, raios)]
    f.luz(640, 262, 470, CIANO, 0.55 * min(1, max(0, com[0]) * 6), ry=200)
    f.acende()
    with t.em(centro=(640, 262), esc=pulsa):
        if com[2] > 0:
            for i, (x, y, e, rot) in enumerate(((1128, 206, 1.75, 10), (186, 392, 1.25, 20))):
                s = com[2] - 0.12 * i
                if s > 0:
                    f.peca(("raio do logo", i), partial(raio_desenhado, x=0, y=0, esc=1.0, linha=5.0 / 1.4), (-90, -130, 90, 130), x, y, e * baque(s, 0.10, 0.2), rot + 14 * math.exp(-s * 7) * math.sin(s * 40))
        for s, chave, faz, centro in ((com[0], "épicas aventuras", epicas_aventuras, (640, 170)), (com[1], "nome da série", nome_da_serie, (640, 362)), (com[1] - 0.24, "de", plaquinha_de, (166, 306))):
            if s > 0:
                with t.em(centro=centro, esc=baque(s)):
                    f.peca(chave, faz, CAIXA_LOGO, opac=min(1.0, 0.35 + s * 9))
        s = com[2] - 0.34  # o chapéu cai na última letra e quica
        if s > -0.30:
            y = -430 * (1 - entra((s + 0.30) / 0.30, 1.7)) if s < 0 else -34 * abs(math.sin(s * 11)) * math.exp(-s * 6)
            with t.em(0, y, rot=(26 * -s / 0.30 if s < 0 else 9 * math.exp(-s * 6) * math.sin(s * 20)), centro=(1026, 303)):
                f.peca("chapéu do logo", chapeu_do_logo, (920, 230, 1130, 380))
        for b0 in brilhos:
            u = trecho(f.b, b0, b0 + 1.0)
            if 0 < u < 1:
                u = round(u * 24) / 24
                f.peca(("brilho cima", u), _brilho_nas_letras(epicas_aventuras, u), CAIXA_LOGO)
                f.peca(("brilho nome", u), _brilho_nas_letras(nome_da_serie, u), CAIXA_LOGO)


def morro(f):
    """O morro escuro onde a equipe pousa."""
    t = f.t
    t.mancha("-260,672* 200,628 640,606 1080,628 1540,672* 1540,990* -260,990*", (16, 26, 76), grad=("reto", 0, 606, 0, 720, [(0, (30, 60, 150)), (1, (10, 14, 50))]))
    t.traco("-260,672 200,628 640,606 1080,628 1540,672", 4, CIANO, afina=(1, 1))


def _lugar_do_logo(f):
    return f.t.em(0, -14, esc=0.86, centro=(640, 20))


def logo_bate(f):
    """As letras batem na tela na batida da música, e o raio acende tudo."""
    tempos = [f.desde(b) - 0.15 for b in (0.0, 1.0, 2.0)]
    f.viagem((640, 226, 980), (640, 360, 1280), suave(trecho(f.b, 0.6, 3.8)), treme=0.8 + f.bate(26, tempos[0], 0.7) + f.bate(26, tempos[1], 0.7) + f.bate(18, tempos[2], 0.7), giro=(-2.2, 0))
    with f.plano(0.35):
        impacto(f, AZUL, 5, 1.6, 640, 300)
    with f.plano():
        f.luz(640, 400, 520, CIANO, 0.55)
        f.acende()
        morro(f)
        with _lugar_do_logo(f):
            f.relampago(1.92, 1180, -160, 1128, 206, 16, dura=0.5, clarao=0.5, semente=4, galhos=5)
            f.relampago(2.08, 120, -160, 186, 392, 14, dura=0.5, clarao=0.3, semente=6, galhos=5)
            logo_vivo(f, 0.0, 1.0, 2.0, brilhos=(2.7,))
            for i, (s, x, y) in enumerate(((tempos[0], 640, 170), (tempos[1], 640, 362), (tempos[2], 1128, 206))):
                f.anel(x, y, 120 + 1500 * s, 20 * math.exp(-s * 3), forca=max(0, 1 - s * 2.0) if s > 0 else 0)
                f.faiscas(x, y, 44, 20 + i, s, 1300, tam=7)
        f.poeira(26, 7, CIANO, vy=-70, tam=3.4, opac=0.7)
    for s in tempos:
        f.clareia(0.75 * math.exp(-s * 9) if s > 0 else 0)


# ------------------------------------------------------------------ a equipe pousa
CAINDO = replace(EXPLODE, quadril=(0.0, 0.0), tronco=8, est=1.08, me=(-0.80, -0.62), md=(0.84, -0.66), pe=(-0.42, 0.70, 30), pd=(0.40, 0.56, 20), le=1, je=1, orelha=-46, cab=(0, 0.02, 6))
EQUIPE = (("rafa_pro_rei", 156, 690, 0.66, 0.40), ("leo", 1120, 690, 0.66, 0.80), ("samu_gamer", 392, 694, 0.70, 1.20), ("lcjunior2", 890, 694, 0.70, 1.60), ("danicraft2000", 640, 712, 0.77, 2.0))


def cai_do_ceu(f, nome, x, chao, e, b0, depois=PARADO, de=900.0, sobe=None, **kw):
    """O herói cai e bate no chão bem na batida b0. depois: a pose em que ele fica.
    sobe: batida em que ele levanta o punho com o relógio."""
    sd = (f.d - b0) * 60 / BPM
    if sd < -0.34:
        return None
    c = ELENCO[nome].cor
    if sd < 0:
        p, y, am = CAINDO, chao - de * (1 - (1 + sd / 0.34) ** 1.5), 1.12
        rastro = (((0, -60), 0.34), ((0, -120), 0.18))
        f.t.traco(f"{x},{y - 170 * e} {x},{y - 900}", 120 * e, clarear(c, 0.3), afina=(0.8, 0), opac=0.45)
    else:
        lev = passa(trecho(sd, 0.20, 0.42), 1.3)
        p, y, am = (POUSO if lev < 0.35 else depois), chao, 1 - 0.24 * math.exp(-sd * 14) * math.cos(sd * 30) + 0.06 * math.exp(-max(0, sd - 0.3) * 9) * (sd > 0.3)
        if p is depois:
            p = respira(p, f.d + x / 300, 1.2)
        rastro = ()
        if sobe is not None and f.d >= sobe:
            p = replace(entre(CARREGA, VITORIA, passa((f.d - sobe) / 0.30, 1.8)), orelha=-14 + 6 * onda(f.d * 2))
    f.ator(nome + "_mutante", x, y, e, p, "determinado", aura=(CIANO, 1.0), amassa=am, rastro=rastro, sombra=1 if sd >= 0 else 0, pisca_=0 if sd < 0.6 else True, **kw)
    s = f.desde(b0)
    if s >= 0:
        f.fumaca(x - 60 * e, chao, 90 * e, 3, s, 0.6, c=(176, 206, 255))
        f.fumaca(x + 60 * e, chao, 90 * e, 4, s, 0.6, c=(176, 206, 255))
        f.anel(x, chao - 6, 40 + 520 * s, 9 * math.exp(-s * 3), forca=max(0, 1 - s * 2.6), achata=0.20)
    return p, y


def equipe(f):
    """Os 5 caem do céu, um em cada batida, e levantam o relógio juntos."""
    bate = sum(f.bate(20 if n == "danicraft2000" else 9, f.desde(b), 0.45) for n, *_, b in EQUIPE)
    junto = f.desde(3.4)
    f.viagem((640, 372, 1290), (640, 368, 1236), suave(trecho(f.b, 2.4, 5)), treme=0.6 + bate + f.bate(24, junto, 0.8))
    with f.plano(0.35):
        impacto(f, AZUL, 5, 1.6, 640, 300)
    with f.plano():
        f.luz(640, 400, 520, CIANO, 0.55)
        f.acende()
        morro(f)
        with _lugar_do_logo(f):
            logo_vivo(f, brilhos=(3.5,))
        pulsos = []
        for nome, x, chao, e, b0 in EQUIPE:
            r = cai_do_ceu(f, nome, x, chao, e, b0, sobe=3.35 if nome != "danicraft2000" else 3.25)
            if r and f.d > 3.2:
                pulsos.append(f.pulso(nome + "_mutante", x, r[1], e, r[0]))
        for i, (px, py) in enumerate(pulsos):
            f.relampago(3.42 + 0.03 * i, px + 60 - 30 * i, -120, px, py, 11, dura=0.62, clarao=0.16, semente=60 + i, galhos=4)
            if junto > 0:
                f.luz(px, py, 70 + 90 * math.exp(-junto * 5), GELO, 0.9)
                f.faiscas(px, py, 20, 40 + i, junto, 620)
        f.poeira(30, 7, CIANO, vy=-110, tam=3.6, opac=0.8)
    f.clareia(0.7 * math.exp(-junto * 7) if junto > 0 else 0)


# ------------------------------------------------------- cena 8: a invasão dos minis
PATIO = dict(dx=-47, dy=-118, esc=2.4, centro=(687, 420))
ROXO_NOITE = ((96, 84, 176), 0.80)


def _no_lab(x, y):
    return 687 + (x - 687) * 2.4 - 47, 420 + (y - 420) * 2.4 - 118


VAO = [_no_lab(*p) for p in ((602, 335), (768, 341), (774, 474), (600, 466))]
VAO_CAM = " ".join(f"{x},{y}*" for x, y in VAO)


def _ceu_roxo(c):
    fundo(c, TUDO, [(20, 14, 60), (70, 40, 140)], 0, 500)


def _patio(c):
    with c.em(**PATIO):
        cenarios.laboratorio(c, ceu=lambda _: None)
    noite(c, *ROXO_NOITE)
    c.cor_linha = LINHA


def _folha_do_portao(lado, c):
    """Metade do portão, para ele poder abrir."""
    cx0, cx1 = (560, 687.4) if lado < 0 else (687.4, 820)
    with c.recorte("602,335* 768,341* 774,474* 600,466*"), c.recorte(ret(cx0, 300, cx1, 500)):
        cenarios._porta_lab(c)


def patio(f, abre=1.0, verde=1.0):
    """O pátio do laboratório. abre: quanto o portão já abriu. verde: força da luz que sai de dentro."""
    t = f.t
    with f.plano(0.6):
        f.fundo("céu roxo", _ceu_roxo, fino=0.6)
    with f.plano():
        f.fundo("pátio do laboratório", _patio, maximo=2.8)
        y0, y1 = VAO[0][1], VAO[3][1]
        t.mancha(VAO_CAM, VERDE_PORTAO, grad=("reto", 0, y0, 0, y1, [(0, (14, 60, 50)), (0.45, (50, 210, 120)), (1, (226, 255, 220))]))
        with t.recorte(VAO_CAM):
            for i, x in enumerate(range(430, 860, 44)):
                q = 14 * onda(f.s * 0.35 + i * 0.21)
                t.mancha(f"{x + q},{y0 - 10}* {x + 14 + q},{y0 - 10}* {x + 40 + (x - 640) * 0.2 + 2 * q},{y1 + 20}* {x - 20 + (x - 640) * 0.2 + 2 * q},{y1 + 20}*", (236, 255, 226), 0.20)


def folhas_do_portao(f, abre):
    """As duas folhas do portão, por cima de quem está lá dentro."""
    t = f.t
    if abre < 1:
        with t.recorte(VAO_CAM), t.em(**PATIO):
            for lado in (-1, 1):
                f.peca(("folha do portão", lado), partial(_folha_do_portao, lado), (595, 325, 780, 485), lado * 90 * abre, lado * 3.0 * abre, tom=(ROXO_NOITE,))
    t.traco(VAO_CAM, 7, (24, 20, 48), afina=None, fechado=True)


def luz_do_portao(f, forca):
    if forca > 0.02:
        with f.luzes() as q:
            q.pintar(q.m_forma(f"{VAO[3][0]},{VAO[3][1]}* {VAO[2][0]},{VAO[2][1]}* 1240,790* 60,790*").desfoca(16 * q.k), VERDE_PORTAO, 0.42 * forca)
        f.luz(640, 330, 420, VERDE_PORTAO, 0.50 * forca)


def horda_correndo(f, desde, quantos=46, veloz=1.0, semente=4, longe=0.0, ate=2.6, juntos=0):
    """Os minis saem do portão e correm para a câmera. desde: segundos desde que o primeiro saiu.
    juntos: quantos saem de uma vez só."""
    g = np.random.default_rng(semente)
    lista = []
    for i in range(quantos):
        t0, faixa, cor_, fase, v = (0.012 * i if i < juntos else (i - juntos) * 0.085 + g.uniform(-0.05, 0.05)), g.uniform(-1, 1), CORES[(i * 3 + int(g.integers(3))) % len(CORES)], g.random(), g.uniform(0.85, 1.15)
        s = desde - t0
        if s < 0:
            continue
        s = math.floor(s * 15) / 15 if f.j % 2 == 0 or s < 0.07 else math.floor(s * 15) / 15
        z = 1 - 0.40 * veloz * v * s + longe
        if z < 0.12:
            continue
        e = 0.46 / z
        if e > ate:
            continue
        if i < juntos:
            faixa = -0.9 + 1.8 * ((i * 5) % juntos) / (juntos - 1)
        lista.append((e, 640 + faixa * 330 * e / (0.62 + 0.25 * e), cor_, s, fase, faixa))
    for e, x, cor_, s, fase, faixa in sorted(lista):
        u = s * 3.1 + fase
        pulo = abs(math.sin(math.pi * u * 2)) * 15 * e
        esc = min(1.0, max(0.0, (0.62 - e) / 0.2))
        f.mini(x, 326 + 252 * e - pulo, e, cor_, u, rot=4 * onda(u + 0.2), espelha=faixa < 0, tom=(((24, 60, 60), round(esc * 0.8, 1)),) if esc > 0.08 else None)


def portao_abre(f):
    """O portão do laboratório treme, abre, e os olhos vermelhos aparecem lá dentro."""
    abre = suave(trecho(f.b, 1.0, 2.6))
    bate = f.desde(1.0)
    f.viagem((640, 318, 560), (640, 362, 1010), suave(trecho(f.b, 1.2, 5.0)), treme=0.4 + 1.6 * (0 < abre < 1) + f.bate(16, bate, 0.6) + 2.2 * trecho(f.b, 3.0, 3.4), giro=(-1.5, 0.5))
    patio(f, abre)
    with f.plano() as t:
        with t.recorte(VAO_CAM):
            g = np.random.default_rng(2)
            for i in range(9):  # as sombras deles, paradas na luz
                x, y, e = 480 + 40 * i + g.uniform(-8, 8), 456 + (i % 2) * 14, 0.60 + 0.10 * (i % 3)
                if f.b < 3.35:
                    f.mini(x, y + 3 * onda(f.d + i * 0.37), e, CORES[i % 8], tom=(((10, 26, 34), 1.0),), espelha=i % 2 == 1)
                    if abre > 0.2:
                        m = -1 if i % 2 else 1
                        pisca_ = 0 if (f.b * 1.7 + i * 0.31) % 1 > 0.93 else 1
                        for dx in (2, 27):
                            f.luz(x + m * dx * e, y - 78 * e, 8 * e, (255, 60, 50), 0.95 * trecho(f.b, 1.8 + 0.08 * i, 2.0 + 0.08 * i) * pisca_)
        f.acende()
        folhas_do_portao(f, abre)
        luz_do_portao(f, abre * (0.9 + 0.1 * onda(f.s * 5)))
        for i, x in enumerate((452, 832)):  # luzes de alarme
            liga = 0.5 + 0.5 * onda(f.s * 2.4 + i * 0.5)
            t.forma(elipse(x, 86, 11), (255, 58, 50) if liga > 0.4 else (130, 24, 40), linha=3, sombra=2)
            f.luz(x, 86, 130, (255, 50, 50), 0.75 * liga)
        for lado in (-1, 1):  # vapor saindo quando destrava
            f.fumaca(640 + lado * 60, 300, 90, 5 + lado, bate, 0.9, c=(214, 240, 226), sobe=60, linha=False, opac=0.7)
        f.acende()
        if f.b > 3.25:
            horda_correndo(f, f.desde(3.25), 40, veloz=1.15, juntos=11)


VAI = replace(PARADO, tronco=-3, est=1.05, me=(-1.10, -0.30), md=(0.94, -0.62), ce=-1, cd=1, maoe="aponta", maod="punho", cab=(-0.02, -0.02, -7))


def amongo_manda(f):
    """O Amongo levanta o braço e manda todo mundo atacar."""
    junta_, solta = trecho(f.d, 0.0, 0.9), f.desde(1.0)
    f.viagem((1050, 486, 660), (1000, 470, 620), suave(f.u), treme=0.6 + f.bate(16, solta, 0.6), giro=(-3, 2))
    patio(f)
    grita = 0.5 + 0.5 * onda(f.d * 2.5)
    antes = replace(PARADO, tronco=6, est=0.93, me=(-0.50, 0.42), md=(0.46, 0.30), ce=-1, cd=1, maoe="punho", maod="punho", cab=(0.03, 0.05, 6))
    p = entre(PARADO, antes, suave(junta_ * 1.3)) if solta < 0 else entre(antes, VAI, passa((f.d - 1.0) / 0.34, 2.4))
    if solta > 0.4:
        p = replace(p, est=p.est + 0.03 * onda(f.d * 2.5), cab=(-0.02, -0.02 + 0.02 * onda(f.d * 2.5), -7 + 3 * onda(f.d * 1.25)))
    with f.plano():
        horda_correndo(f, 3.0 + f.s, 90, veloz=1.0, semente=9, ate=1.5)
        luz_do_portao(f, 1.0)
        f.acende()
        f.ator("amongo", 1080, 690, 1.12, p, "gargalhada" if solta < 0 or solta > 1.2 else "mal", boca="malvada" if solta < 0 else ("gargalhada" if grita > 0.35 else "malvada"), aura=(VERDE_PORTAO, 1.0), sombra=1, punho=SOME, marcas=() if solta < 0 else None)
    if solta > 0:
        with f.plano():
            f.anel(700, 470, 40 + 1100 * solta, 14 * math.exp(-solta * 3), VERDE_PORTAO, forca=max(0, 1 - solta * 2))


def _neve_do_patio(c):
    fundo(c, "-60,300* 1760,300* 1760,900* -60,900*", [(118, 112, 206), (176, 186, 240), (120, 118, 200)], 300, 800)
    g = np.random.default_rng(5)
    for _ in range(60):
        x, y = g.uniform(0, 1700), g.uniform(330, 780)
        w = g.uniform(30, 120) * (y / 500)
        c.traco(f"{x},{y} {x + w / 2},{y - 4} {x + w},{y}", 5, (150, 158, 226) if g.random() < 0.6 else (214, 222, 255), afina=(0.05, 0.05), opac=0.8)


def _muro_do_lab(c):
    """O muro do laboratório passando atrás dos minis."""
    fundo(c, "0,0* 1700,0* 1700,420* 0,420*", [(20, 14, 60), (78, 46, 150)], 0, 420)
    g = np.random.default_rng(8)
    x = 0
    while x < 1700:
        w, h = g.uniform(130, 260), g.uniform(120, 270)
        w = min(w, 1700 - x)
        c.mancha(ret(x, 380 - h, x + w, 430), (52, 44, 112))
        c.mancha(ret(x + 4, 380 - h, x + w - 4, 390 - h), (214, 222, 255), 0.85)
        for j in range(int(h // 60)):
            for i in range(int(w // 52)):
                c.mancha(ret(x + 14 + i * 50, 400 - h + j * 56, x + 44 + i * 50, 430 - h + j * 56, 3), (255, 210, 110) if g.random() < 0.45 else (84, 110, 190), 0.9)
        x += w + g.uniform(0, 26)


def minis_correm(f):
    """A câmera corre junto com os minis."""
    v = 760.0
    f.camera(640, 392 + 5 * onda(f.s * 1.3), 1210 - 90 * suave(f.u), 1.8 * onda(f.s * 0.4), treme=2.4)
    t = f.t
    for prof, faz, larg, y, vel in ((0.5, _muro_do_lab, 1700, 0, 0.35), (1.0, _neve_do_patio, 1700, 0, 1.0)):
        with f.plano(prof):
            passo = larg - 3
            dx = -(f.s * v * vel) % passo - passo
            for k in range(3):
                if dx + k * passo < 1500 and dx + (k + 1) * passo > -200:
                    with t.em(dx + k * passo, y):
                        f.fundo(("minis", faz.__name__), faz, caixa=(0, 0, larg, 900) if faz is _neve_do_patio else (0, 0, larg, 430), preso=False, fino=0.8, maximo=1.6)
    with f.plano():
        t.traco("-60,392 1400,392", 5, (70, 60, 140), afina=(1, 1))
    f.luz(-40, 380, 700, VERDE_PORTAO, 0.55)
    f.acende()
    k = 0
    for fila, (chao, e, passo, vel) in enumerate(((432, 0.62, 116, 40), (506, 0.96, 172, 90), (602, 1.40, 250, 150), (742, 2.05, 380, 230))):
        with f.plano(0.8 + 0.14 * fila):
            n = 1500 // passo + 3
            for i in range(n):
                g = np.random.default_rng(fila * 100 + i)
                x = (i * passo + g.uniform(-0.2, 0.2) * passo + f.ds * vel) % (n * passo) - passo * 1.4
                u = f.ds * (3.4 - 0.35 * fila) + g.random()
                pulo = abs(math.sin(2 * math.pi * u)) * 17 * e
                t.mancha(elipse(x, chao + 2, 46 * e, 8 * e), (30, 20, 80), 0.35, macio=2)
                f.mini(x, chao - pulo, e, CORES[(k * 3 + i * 5) % 8], u, rot=7 + 4 * onda(u * 2), tom=(((120, 120, 220), 0.45),) if fila < 1 else None)
                if fila > 1:
                    f.fumaca(x - 34 * e, chao, 24 * e, i, (u % 0.5) * 0.5, 0.25, c=(226, 232, 255), sobe=14 * e)
            k += 1
    with f.vidro():
        g = np.random.default_rng(3)
        for i in range(14):  # riscos de velocidade
            x, y, w = (g.uniform(0, 2200) - f.s * 2600 * g.uniform(0.7, 1.3)) % 2200 - 500, g.uniform(20, 700), g.uniform(160, 460)
            t.traco(f"{x},{y} {x + w},{y}", g.uniform(1.5, 5), BRANCO, afina=(0, 0), opac=0.42)


def horda(f):
    """Tudo junto: o portão, os minis sem parar e o Amongo rindo."""
    f.viagem((640, 372, 1060), (640, 366, 1280), suave(f.u), treme=2.6)
    patio(f)
    ri = onda(f.d * 3)
    p = replace(PARADO, est=1 + 0.045 * ri, tronco=-5, cab=(0, 0.02 * ri, -6 + 3 * ri), me=(-0.98, -0.66 - 0.06 * ri), md=(0.98, -0.70 + 0.06 * ri), ce=-1, cd=1, maoe="aberta", maod="aberta")
    with f.plano():
        luz_do_portao(f, 1.0)
        f.acende()
        for b0, x0, x1, y1 in ((0.0, 130, 90, 300), (1.0, 1180, 1220, 330), (2.0, 300, 210, 260), (2.9, 1010, 1130, 210)):
            f.relampago(b0, x0, -80, x1, y1, 12, dura=0.45, clarao=0.25, semente=int(x0), galhos=5)
        horda_correndo(f, 3.0 + f.s, 110, veloz=1.05, semente=21, ate=1.3)
        f.ator("amongo", 1080, 690, 1.12, p, "gargalhada", boca="gargalhada" if ri > -0.3 else "malvada", aura=(VERDE_PORTAO, 1.0), sombra=1, punho=SOME, pisca_=0)
        horda_correndo(f, 3.02 + f.s, 110, veloz=1.05, semente=33, ate=2.9)
    f.clareia(0.9 * entra(trecho(f.b, 3.7, 4.0), 2), (255, 120, 90))


# ------------------------------------------------------------ cena 9: os robôs do mal
def _ceu_vermelho(c):
    fundo(c, TUDO, [(52, 14, 66), (176, 40, 74), (255, 150, 84)], -20, 470)


def _nuvens_vermelhas(c):
    for x, y, esc in ((160, 110, 1.5), (560, 60, 1.7), (1080, 130, 1.6)):
        with c.em(x, y, esc=esc):
            cam = Cam([])
            for b in ((-90, 0, 70, 22), (-20, -14, 80, 32), (60, 0, 84, 24), (10, 10, 130, 16)):
                cam = cam + elipse(*b)
            m = c.m_forma(cam)
            c.pintar(m, (60, 18, 62), 0.92)
            c.pintar(m.menos(m.desloca(0, -6 * c.k)), (255, 130, 90), 0.7)


def _cidade_em_chamas(c):
    cenarios.cidade(c, ceu=lambda _: None)
    noite(c, (206, 104, 128), 0.80)
    c.cor_linha = LINHA


def _rua_sem_fim(c):
    """A mesma rua, para repetir uma do lado da outra: a padaria ganha a quina da esquerda, na frente da árvore."""
    _cidade_em_chamas(c)
    c.traco("2.2,266 2.2,652", 4.4, LINHA, afina=(1, 1))


def coluna_de_fumaca(f, x, y, larg, alto, semente, c=(72, 40, 66), n=9, vento=0.8):
    """Fumaça de prédio pegando fogo, subindo sem parar."""
    t, m, g = f.t, None, np.random.default_rng(semente)
    for i in range(n):
        u = (f.dn / FPS * 0.16 + i / n) % 1
        q = larg * (0.40 + 0.85 * u) * g.uniform(0.75, 1.0) * min(1, (1 - u) * 4)
        k = t.m_forma(elipse(x + larg * vento * u * u + g.uniform(-0.2, 0.2) * larg, y - alto * u, q, q * 0.78))
        m = k if m is None else m.ou(k)
    t.pintar(m, c, 0.92)
    t.pintar(m.menos(m.desloca(-8 * t.k, -6 * t.k)).desfoca(2 * t.k), escurecer(c, 0.4), 0.6)
    f.luz(x, y, larg * 2.2, (255, 130, 50), 0.6 + 0.15 * onda(f.s * 6 + semente))


def cidade_em_chamas(f, dx=0.0, repete=False):
    """A Cidade no céu vermelho. dx: quanto o cenário já andou."""
    t = f.t
    with f.plano(0.3):
        f.fundo("céu vermelho", _ceu_vermelho, fino=0.6)
        with t.em(dx * 0.10 + 14 * f.s):
            f.fundo("nuvens vermelhas", _nuvens_vermelhas, caixa=(-140, -40, 1420, 260), preso=False, fino=0.8)
        f.luz(700, 420, 640, (255, 190, 110), 0.45)
    f.acende()
    with f.plano():
        if repete:
            for k in range(-1, 3):
                x = dx % 1278 - 1278 + k * 1278
                a = f._vista(x, 0, x + 1280, 720)
                if a:
                    with t.em(x):
                        f.fundo("rua sem fim", _rua_sem_fim, caixa=(0, -40, 1280, 760), preso=False, maximo=2.4)
        else:
            coluna_de_fumaca(f, 196, 250, 46, 270, 3)
            coluna_de_fumaca(f, 930, 300, 54, 330, 5)
            f.acende()
            f.fundo("cidade em chamas", _cidade_em_chamas)


def robo_anda(f, x, chao, e, u, cabeca=0.0, bracos=1.0, **kw):
    """Robô andando pesado. u: passos já dados."""
    s = math.sin(2 * math.pi * round(u * 14) / 14)
    mexe = {"perna_e": (0, 0, -34 * max(0, s)), "perna_d": (0, 0, -34 * max(0, -s)), "braco_e": (9 * s * bracos, 0, 0), "braco_d": (-9 * s * bracos, 0, 0), "cabeca": (cabeca, 0, 2 * abs(s))}
    f.robo(x, chao - 7 * e * abs(s), e, mexe, rot=2.6 * s, **kw)


def _olhos_do_robo(f, x, chao, e, forca, espelha=False):
    """Só os olhos acesos, para quando o robô ainda está no escuro."""
    if forca <= 0:
        return
    t = f.t
    with t.em(x, chao, esc=e):
        for s in (-1, 1):
            with t.em(espelha=s < 0):
                t.pintar(t.m_forma("10,-300* 46,-315* 47,-298 38,-291 20,-291"), (255, 60, 48), forca)
                t.mancha(elipse(34, -304, 4.6, 3.4), (255, 246, 220), forca)
    for s in (-1, 1):
        f.luz(x + s * 30 * e, chao - 302 * e, 80 * e, (255, 50, 44), forca)


def laser(f, x0, y0, x1, y1, w=7.0, forca=1.0):
    t, cam = f.t, f"{x0},{y0} {x1},{y1}"
    w *= 0.85 + 0.3 * f.sorteio(int(x0)).random()
    with f.luzes() as q:
        q.pintar(q.m_traco(cam, w * 3.2, afina=(0.7, 1)).desfoca(w * 1.5 * q.k), (255, 40, 40), 0.95 * forca)
    t.pintar(t.m_traco(cam, w, afina=(0.7, 1)), (255, 60, 50), forca)
    t.pintar(t.m_traco(cam, w * 0.42, afina=(0.7, 1)), (255, 244, 220), forca)


def robos_acordam(f):
    """Três sombras no céu vermelho. Os olhos acendem, um por um."""
    luzes = [f.desde(b) for b in (0.8, 1.6, 2.0)]
    mostra = suave(trecho(f.b, 2.6, 2.95))
    f.viagem((770, 236, 440), (752, 330, 1010), suave(trecho(f.b, 1.2, 3.9)), treme=0.5 + f.bate(14, luzes[0], 0.5) + f.bate(8, luzes[1], 0.4) + f.bate(8, luzes[2], 0.4) + f.bate(26, f.desde(2.6), 0.9), giro=(2, -0.5))
    cidade_em_chamas(f)
    escuro = round(1 - mostra, 1)
    tom = (((26, 6, 26), 0.96 * escuro),) if escuro else ()
    with f.plano():
        if escuro:
            f.fundo("cidade em chamas, sombra", lambda c: (_cidade_em_chamas(c), c.pintar(c.silhueta(), (20, 6, 26), 0.80)), opac=escuro, fino=0.7, maximo=2.0)
        for (x, chao, e, m), s in zip(((1136, 676, 1.02, True), (446, 670, 0.90, False), (770, 712, 1.62, False)), (luzes[1], luzes[2], luzes[0])):
            pisca_ = 0.0 if s < 0 or (0.10 < s < 0.17) else 1.0
            sobe = passa(trecho(s, 0.0, 0.35), 1.5)
            mexe = {"cabeca": (0, 0, 12 * (1 - sobe)), "braco_e": (-14 * (1 - sobe) + 5 * onda(f.d * 0.5), 0, 0), "braco_d": (16 * (1 - sobe) + 5 * onda(f.d * 0.5 + 0.3), 0, 0)}
            t2 = (((226, 130, 150), 0.55),) if e < 1.5 else ()
            f.t.mancha(elipse(x, chao, 110 * e, 13 * e), (30, 6, 30), 0.5, macio=3)
            f.robo(x, chao, e, mexe, espelha=m, tom=tuple(tom) + t2 or None, aura=(VERMELHO_LUZ, 0.55 * pisca_) if escuro else None)
            if escuro:
                _olhos_do_robo(f, x, chao + 12 * (1 - sobe) * e, e, pisca_)
            else:
                for l in (-1, 1):
                    f.luz(x + l * 30 * e, chao - 302 * e, 74 * e, (255, 60, 50), 0.6)
        s = f.desde(2.6)
        f.estouro(300, 260, 110, 4, idade=s, dura=0.6)
        f.estouro(980, 250, 130, 9, idade=s - 0.10, dura=0.6)
    f.clareia(0.6 * math.exp(-luzes[0] * 9) if luzes[0] > 0 else 0, (255, 90, 80))
    f.clareia(0.9 * math.exp(-s * 7) if s > 0 else 0, (255, 190, 120))


def chalao_com_medo(f):
    """O Chalão na frente da padaria, e a sombra do robô chegando."""
    passos = [f.desde(b) for b in (0.5, 1.5, 2.5)]
    bate = sum(f.bate(13, s, 0.45) for s in passos)
    f.viagem((320, 540, 640), (262, 478, 486), suave(f.u), treme=0.5 + bate, giro=(-1.5, 1.2))
    cidade_em_chamas(f)
    pulo = max([0.0] + [math.sin(math.pi * min(1, s / 0.24)) * 26 for s in passos if s > 0])
    g = f.sorteio(5)
    tr = g.uniform(-1.6, 1.6)
    p = replace(PARADO, est=1 - 0.03 + 0.05 * (pulo > 4), cab=(0.0, 0.01, 2.0 * onda(f.d * 4)), me=(-0.30, -0.42), md=(0.30, -0.42), ce=-1, cd=1, maoe="aberta", maod="aberta", ge=16, gd=-16, frente="")
    with f.plano() as t:
        chega = sum(suave(trecho(f.b, b - 0.45, b)) for b in (0.5, 1.5, 2.5)) / 3
        passo_ = sum(1 for s in passos if s > 0)
        with t.recorte("-60,-60* 1340,-60* 1340,640* -60,640*"):  # a sombra dele na parede, crescendo
            robo_anda(f, 760 - 330 * chega, 800, 1.55 + 0.25 * chega, 0.25 + 0.5 * (passo_ % 2), tom=(((24, 4, 36), 1.0),), opac=0.58)
        f.ator("chalao", 190 + tr, 702 - pulo, 0.58, p, "assustado", olhar=(0.12, -0.10), tom=(((255, 196, 186), 0.45),), sombra=1, pisca_=0)
        for i, s in enumerate(passos):
            f.fumaca(420 + 40 * i, 716, 70, i, s, 0.7, c=(214, 150, 160))
    f.luz(700, 300, 420, (255, 70, 50), 0.34)


ALVOS_LASER = ((250, 330), (440, 236), (330, 470), (170, 590), (330, 690), (440, 560), (540, 700))


def robos_atacam(f):
    """Os robôs andam e varrem a rua com os lasers."""
    explode = [(0.35 + 0.33 * i, x, y) for i, (x, y) in enumerate(ALVOS_LASER)]
    f.viagem((830, 380, 940), (720, 384, 1200), suave(f.u), treme=1.0 + sum(f.bate(12, f.desde(b), 0.35) for b, *_ in explode), giro=(-1.6, 1.2))
    cidade_em_chamas(f)
    u = f.d * 0.5
    with f.plano():
        for x, chao, e, m, fase in ((1136, 676, 1.02, True, 0.3), (446, 670, 0.90, False, 0.6)):
            f.t.mancha(elipse(x, chao, 110 * e, 13 * e), (30, 6, 30), 0.5, macio=3)
            robo_anda(f, x - 30 * f.d * (1 if m else 0.4), chao, e, u + fase, espelha=m, tom=(((226, 130, 150), 0.55),))
        i = max((k for k, (b, *_) in enumerate(explode) if f.b >= b - 0.30), default=0)
        b0, ax, ay = explode[i]
        bx, by = explode[i - 1][1:] if i else (900, 250)
        q = suave(trecho(f.b, b0 - 0.30, b0 - 0.02))
        mx, my = bx + (ax - bx) * q, by + (ay - by) * q
        x, chao, e = 820 - 34 * f.d, 712, 1.62
        f.t.mancha(elipse(x, chao, 190, 20), (30, 6, 30), 0.55, macio=4)
        s = math.sin(2 * math.pi * round(u * 14) / 14)
        robo_anda(f, x, chao, e, u, cabeca=-5 + 6 * trecho(my, 250, 690))
        for l in (-1, 1):
            f.luz(x + l * 30 * e, chao - 300 * e, 120, (255, 60, 50), 0.62)
        for k, (b, ex, ey) in enumerate(explode):
            f.estouro(ex, ey, 84 + 10 * (k % 3), k + 2, idade=f.desde(b), dura=0.55)
            f.faiscas(ex, ey, 20, k, f.desde(b), 640, (255, 190, 80), tam=6, cai=900)
            f.fumaca(ex, ey, 70, k, f.desde(b) - 0.25, 0.9, c=(92, 54, 78), sobe=90, linha=False, opac=0.8)
        for l in (-1, 1):
            a = math.radians(2.6 * s)
            ox, oy = l * 30 * e, -302 * e
            laser(f, x + ox * math.cos(a) - oy * math.sin(a), chao - 7 * e * abs(s) + ox * math.sin(a) + oy * math.cos(a), mx + l * 9, my, 8)
        f.luz(mx, my, 110, (255, 120, 60), 0.9)


def chalao_foge(f):
    """O Chalão corre para salvar o hotel, com os robôs atrás."""
    v = 640.0
    tiros = [(0.6 + 0.62 * i, 470 + 60 * ((i * 7) % 3), 690 + 10 * (i % 2)) for i in range(7)]
    f.viagem((560, 470, 860), (640, 392, 1200), suave(trecho(f.b, 1.4, 4.6)), treme=1.6 + sum(f.bate(12, f.desde(b), 0.35) for b, *_ in tiros), giro=(2, -1))
    dx = f.s * v
    cidade_em_chamas(f, dx, repete=True)
    u = f.d * 2.0
    with f.plano() as t:
        for x, chao, e, fase in ((1270, 640, 0.86, 0.4), (1010, 676, 1.30, 0.0)):
            xx = x - 34 * f.d + 14 * onda(f.d * 0.5 + fase)
            t.mancha(elipse(xx, chao, 110 * e, 13 * e), (30, 6, 30), 0.5, macio=3)
            robo_anda(f, xx, chao, e, f.d * 1.0 + fase, bracos=1.6, espelha=True, tom=(((226, 130, 150), 0.45),) if e < 1 else None)
            for l in (-1, 1):
                f.luz(xx + l * 30 * e, chao - 302 * e, 80 * e, (255, 60, 50), 0.55)
        for k, (b0, x1, y1) in enumerate(tiros):  # o laser passa raspando
            s = f.desde(b0)
            if -0.12 < s < 0.10:
                for l in (-1, 1):
                    laser(f, 1010 - 34 * f.d + l * 40, 676 - 302 * 1.30, x1 + 90 + l * 8, y1, 8)
            xx = x1 + 90 + max(0, s) * v
            f.estouro(xx, y1, 80, k, idade=s, dura=0.5)
            f.faiscas(xx, y1, 18, k, s, 640, (255, 190, 80), tam=6, cai=900)
        pula = max([0.0] + [math.sin(math.pi * min(1, s / 0.36)) * 54 for s in (f.desde(b) + 0.03 for b, *_ in tiros[::2]) if s > 0])
        p = corre(u, 1.0, 14, punhos=False)
        p = replace(p, me=(-0.72, -0.40 + 0.14 * onda(u * 2)), md=(0.78, -0.42 - 0.14 * onda(u * 2)), ce=-1, cd=1, cab=(0.02 * onda(2 * u), 0.03 * math.cos(4 * math.pi * u), -6 + 4 * onda(2 * u)))
        x = 330 + 20 * onda(f.d * 0.4)
        t.mancha(elipse(x, 706, 62, 9), (30, 6, 30), 0.5, macio=3)
        f.ator("chalao", x, 704 - pula, 0.62, p, "assustado", boca="grito" if f.b % 2 < 1.2 else None, espelha=True, tom=(((255, 196, 186), 0.40),), pisca_=0)
        for i in range(3):
            s = (u * 0.25 + i / 3) % 1 * 0.5
            f.fumaca(x + 40 + s * v * 0.9, 704, 34, i + int(u), s, 0.5, c=(226, 170, 178), sobe=30)
    f.clareia(entra(trecho(f.b, 4.65, 5.0), 2), (200, 230, 255))


# ------------------------------------------------------- cena 10: os 5 relógios juntos
PUNHOS = (("danicraft2000", 0), ("samu_gamer", 72), ("lcjunior2", 144), ("leo", 216), ("rafa_pro_rei", 288))
DE_TRAS_PARA_FRENTE = ("lcjunior2", "leo", "samu_gamer", "rafa_pro_rei", "danicraft2000")


def _punho_com_relogio(nome, rot, abre, c):
    braco_de_perto(c, nome, comp=1200, giro=giro_do_braco(rot), abre=abre, energia=5)


def braco_no_meio(f, nome, longe, abre=0.0, aura=0.8):
    """Um dos 5 braços apontando para o meio. longe: quanto falta para chegar. Devolve onde ficou o relógio."""
    rot = dict(PUNHOS)[nome]
    a = math.radians(rot)
    x, y = 640 - (268 + longe) * math.sin(a), 356 + (226 + longe) * math.cos(a)
    abre = round(abre * 5) / 5
    f.peca(("punho", nome, abre), partial(_punho_com_relogio, nome, rot, abre), (-240, -330, 240, 1210), x, y, 0.62, rot, contorno=2.0, aura=(CIANO, aura))
    return x, y


def _fundo_dos_punhos(f, forca=1.0):
    with f.plano(0.4):
        impacto(f, AZUL, 33, 1.6, 640, 356)
    with f.plano():
        f.luz(640, 356, 560, CIANO, 0.6 * forca)
    f.acende()


def um_punho(i, f):
    """Mais um amigo entra com o punho e o relógio acende."""
    nome, rot = PUNHOS[i]
    a = math.radians(rot)
    x, y = 640 - 268 * math.sin(a), 356 + 226 * math.cos(a)
    chega = f.desde(0.32)
    f.camera(x + 30 * math.sin(a) * (1 - f.u), y - 30 * math.cos(a) * (1 - f.u), 500 - 90 * suave(f.u), (-4, 4, 5, -5, -4)[i] * (1 - f.u), treme=0.6 + f.bate(16, chega, 0.5))
    _fundo_dos_punhos(f)
    with f.plano():
        for n in DE_TRAS_PARA_FRENTE:
            k = [p[0] for p in PUNHOS].index(n)
            if k < i:
                braco_no_meio(f, n, 0)
        longe = 760 * (1 - passa(trecho(f.b, 0.0, 0.42), 1.1))
        px, py = braco_no_meio(f, nome, longe, aura=0.7 + 0.3 * (chega > 0))
        if chega > 0:
            forte = math.exp(-chega * 5)
            f.luz(px, py, 120 + 90 * forte, CIANO, 0.45 + 0.5 * forte)
            f.anel(px, py, 60 + 700 * chega, 10 * math.exp(-chega * 3), forca=max(0, 1 - chega * 2.4))
            f.faiscas(px, py, 30, i, chega, 700)
            g = f.sorteio(i)
            for q in range(3):
                ang = g.uniform(0, 6.28)
                f.raio(px, py, px + 120 * math.cos(ang), py + 120 * math.sin(ang), 3.6, semente=q, galhos=1, tremor=0.24, brilho=min(1, 0.4 + forte))
    f.clareia(0.5 * math.exp(-chega * 9) if chega > 0 else 0)


def cinco_punhos(f):
    """Os 5 punhos batem juntos e os 5 relógios ligam ao mesmo tempo."""
    bate, liga = f.desde(0.62), f.desde(2.0)
    fim = entra(trecho(f.b, 3.8, 4.5), 2.2)
    f.camera(640, 356, 860 + 440 * sai(trecho(f.b, 0.5, 2.2), 2) - 760 * fim, -6 + 8 * sai(trecho(f.b, 0.4, 3.0), 2) + 24 * fim, treme=1.0 + f.bate(34, bate, 0.8) + f.bate(22, liga, 0.7) + 8 * fim)
    _fundo_dos_punhos(f, 1.2 if bate > 0 else 0.6)
    longe = caminho_do_punho(f.d)
    abre = passa(trecho(f.d, 2.0, 2.36), 2.0)
    with f.plano():
        pulsos = [braco_no_meio(f, n, longe, min(1.0, abre), 0.75 + 0.25 * (bate > 0)) for n in DE_TRAS_PARA_FRENTE]
        if bate > 0:
            v = 1 + 0.10 * onda(f.s * 7)
            f.estouro(640, 356, 104, 5 + f.n // 2 % 5, (BRANCO, (170, 240, 255), (60, 170, 255)), idade=min(bate, 0.24), dura=0.5)
            f.luz(640, 356, 210 * v, BRANCO, 0.95)
            f.anel(640, 356, 60 + 1500 * bate, 26 * math.exp(-bate * 2.4), forca=max(0, 1 - bate * 1.6))
            f.faiscas(640, 356, 70, 8, bate, 1400, tam=8)
            for i, (x, y) in enumerate(pulsos):
                f.raio(640, 356, x, y, 6.5, semente=70 + i, galhos=2, tremor=0.16)
                f.luz(x, y, 110 + 130 * math.exp(-max(0, liga) * 5) * (liga > 0), CIANO, 0.55 + 0.4 * (liga > 0) * math.exp(-max(0, liga) * 3))
                if liga > 0:
                    f.faiscas(x, y, 18, i + 30, liga, 800)
                    f.anel(x, y, 60 + 500 * liga, 8 * math.exp(-liga * 3), forca=max(0, 1 - liga * 2.2))
    f.clareia(0.95 * math.exp(-bate * 7) if bate > 0 else 0)
    f.clareia(0.6 * math.exp(-liga * 7) if liga > 0 else 0)
    f.acende()
    f.lisa((236, 250, 255), entra(trecho(f.b, 4.15, 4.5), 2))


def caminho_do_punho(d):
    """Os punhos recuam e batem no meio."""
    if d < 0.42:
        return 60 + 90 * suave(d / 0.42)
    return 150 * (1 - passa((d - 0.42) / 0.26, 1.5))


# --------------------------------------------------- cena 11: os olhos dos 7 vilões
VILOES = ("amongo", "dona_iguilda", "prefeito_fake", "xerife_mal", "saulo", "saule", "dona_iguilda_robo")
ALT, TOMBA = 93.0, 44


def _nome_na_faixa(nome, c):
    m = c.m_texto(ELENCO[nome].nome, 0, 0, 46)
    c.pintar(m.engorda(4.4 * c.k), LINHA)
    c.pintar(m, BRANCO)


def faixa_do_vilao(f, i, u=1.0, brilho=0.0, fecha=0.0, luz_=1.0):
    """Uma faixa inclinada com os olhos de um vilão. u: quanto dela já entrou."""
    if u <= 0:
        return
    t, nome = f.t, VILOES[i]
    c, y = ELENCO[nome].cor, -22 + i * (ALT + 7.6)
    lado = -1 if i % 2 else 1
    x, yo, w, h = _olhos(nome)
    e = min(ALT * 0.86 / h, 380 / w) if nome not in ("saulo", "saule") else ALT * 0.92 / h
    cx = (850, 420)[i % 2]
    anda = lado * 1700 * (1 - u)
    with t.em(anda, -anda * TOMBA / 1440):
        cy = y + ALT / 2 + TOMBA * (1 - (cx + 80) / 1440)
        faixa = f"-380,{y + TOMBA * 1.21 + 5}* 1660,{y - TOMBA * 0.21 - 5}* 1660,{y + ALT - TOMBA * 0.21 - 5}* -380,{y + ALT + TOMBA * 1.21 + 5}*"
        with t.recorte(faixa):
            t.mancha(faixa, c, grad=("reto", 0, 0, 1280, 0, [(0, escurecer(c, 0.5)), (cx / 1280, clarear(c, 0.12)), (1, escurecer(c, 0.5))]))
            g, m = np.random.default_rng(i), None
            for _ in range(14):
                comp, v = g.uniform(120, 460), g.uniform(700, 1500)
                x0, yy = (g.uniform(0, 1900) - lado * f.s * v) % 1900 - 400, y + g.uniform(0, ALT + TOMBA)
                k = t.m_traco(f"{x0},{yy} {x0 + comp},{yy - comp * TOMBA / 1440}", g.uniform(1.2, 4.6), afina=(0, 0))
                m = k if m is None else m.ou(k)
            t.pintar(m, BRANCO, 0.30)
            with t.em(cx, cy, esc=e * (1 + 0.05 * brilho), rot=-1.6):
                cara = cara_viva("mal", fecha) if fecha else "mal"
                f.peca(("olhos", nome, cara), lambda q: ELENCO[nome].desenho(q, "frente", cara), (x - w * 1.3, yo - h * 1.6, x + w * 1.3, yo + h * 1.6), -x, -yo)
        nx = 262 if cx > 640 else 1018
        ny = y + ALT / 2 + TOMBA * (1 - (nx + 80) / 1440)
        larg = len(ELENCO[nome].nome) * 14 + 40
        f.peca(("nome na faixa", nome), partial(_nome_na_faixa, nome), (-larg, -40, larg, 40), nx + (larg - 190) * (0.62 if cx > 640 else -0.62) * (larg > 190), ny, rot=-1.7)
        if brilho > 0:  # o brilho do mal passando nos olhos
            for s in (-1, 1):
                with f.luzes():
                    f.luz(cx + s * w * e * 0.26, cy, 90, (255, 70, 60), 0.7 * brilho)
            brilho4(t, cx + w * e * 0.40, cy - h * e * 0.30, 34 * brilho, BRANCO, 2.4)
        if luz_ < 1:
            t.mancha(faixa, (0, 0, 0), 1 - luz_)


HORAS_DAS_FAIXAS = tuple(0.12 + 0.62 * i for i in range(7))


def olhos_dos_viloes(f):
    """As 7 faixas entram uma por uma, e no fim todos encaram a câmera."""
    batidas = [f.desde(b + 0.14) for b in HORAS_DAS_FAIXAS]
    abre = suave(trecho(f.b, 4.25, 5.2))
    desce = trecho(f.b, 0.3, 4.2)
    fim = entra(trecho(f.b, 5.6, 6.41), 2)
    f.camera(640 + 16 * (1 - abre) * math.cos(math.pi * desce * 7), 236 + 236 * desce - 112 * abre, 1060 + 230 * abre - 150 * fim, -1.5 * (1 - abre), treme=0.6 + sum(f.bate(12, s, 0.4) for s in batidas) + 6 * fim)
    f.lisa((8, 5, 18))
    encara = f.desde(5.2)
    with f.plano():
        for i in range(7):
            s = f.desde(HORAS_DAS_FAIXAS[i])
            fecha = 1.0 if 0 < f.desde(4.9 + 0.02 * i) < 0.10 else 0.0
            faixa_do_vilao(f, i, passa(s / 0.24, 0.7) if s > 0 else 0, math.exp(-abs(encara - 0.02 * i) * 5) if encara > 0 else 0, fecha)
            if 0 <= batidas[i] < 0.12:
                f.clareia(0.35 * (1 - batidas[i] / 0.12), (255, 120, 110))
        if encara > 0:
            for i, (x0, y0, x1, y1) in enumerate(((-60, 40, 520, 720), (1340, 0, 800, 720), (300, -60, 1200, 700))):
                f.relampago(5.2 + 0.28 * i, x0, y0, x1, y1, 10, dura=0.4, clarao=0.2, c=(255, 90, 80), miolo=(255, 236, 226), semente=i + 4)


# ----------------------------------------------- o efeito de escurecer (1:31 da gravação)
def _corte_do_lab(f, u):
    f.camera(640, 360, 1240 * (1 - 0.072 * u), -1.0)
    _lab(f, 1.0, 1.5)


GRUPO_DO_MAL = (("saulo", 176, 664, 0.60, False), ("saule", 1112, 664, 0.60, False), ("dona_iguilda_robo", 640, 500, 0.72, False), ("xerife_mal", 366, 700, 0.66, False),
                ("prefeito_fake", 936, 706, 0.66, False), ("amongo", 640, 712, 1.12, False))


def _corte_dos_viloes(f, u):
    f.camera(640, 392, 1270 * (1 - 0.072 * u), 1.4)
    with f.plano(0.5):
        impacto(f, VERMELHO, 22, 1.2, 640, 330)
    with f.plano():
        for nome, x, chao, e, m in GRUPO_DO_MAL:
            f.ator(nome, x, chao, e, PARADO, "mal", espelha=m, aura=(VERMELHO_LUZ, 1.0), sombra=1, pisca_=0, tom=(((226, 150, 170), 0.55),) if e < 1 else None)


def _corte_dos_olhos(f, u):
    f.camera(640, 360, 1290 * (1 - 0.085 * u), 0)
    f.lisa((8, 5, 18))
    with f.plano():
        for i in range(7):
            faixa_do_vilao(f, i, 1.0, 0.7)


def escurecer_tudo(f):
    """Três batidas que caem no preto: o laboratório, os vilões e os olhos deles."""
    j = f.j
    for corte, luzes in zip((_corte_do_lab, _corte_dos_viloes, _corte_dos_olhos), BATIDAS):
        if j < len(luzes):
            if luzes[j]:
                corte(f, j / 6)
                f.acende()
                if luzes[j] < 1:
                    f.t.cores([[luzes[j], 0, 0], [0, luzes[j], 0], [0, 0, luzes[j]]])
                return
            break
        j -= len(luzes)
    f.lisa((0, 0, 0))


UM_PUNHO = tuple(partial(um_punho, i) for i in range(5))
