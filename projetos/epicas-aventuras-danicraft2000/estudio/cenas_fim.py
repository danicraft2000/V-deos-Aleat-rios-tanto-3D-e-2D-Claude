"""Cenas 12 a 15 da abertura: a batalha, o golpe final, o pôr do sol e os créditos."""
from dataclasses import replace
from functools import partial

from . import mutantes
from .abertura import AZUL, VERMELHO, VERMELHO_LUZ, _cidade_longe, estrelas
from .atores import MUTANTES
from .caras import brilho4
from .cenarios import fundo
from .cenas_inicio import FORTE, GARRAS, NINJA
from .cenas_meio import CORES, _lugar_do_logo, logo_vivo, morro
from .curvas import Cam
from .efeitos import TUDO
from .elenco import ELENCO
from .esqueleto import (ARMA_CHUTE, ARMA_SOCO, CAMBALEIA, CARREGA, CHUTE, DISPARA, EM_PE, EXPLODE, GUARDA, PARADO, POUSO, SALTO, SOCO, VITORIA, Pose, anda, caminho, corre, entra,
                        entre, onda, passa, respira, sai, suave, trecho)
from .filme import *  # noqa: F401,F403
from .motor import matriz
from .relogio import PULSO, no_pulso

ALTO = {"amongo": 365, "prefeito_fake": 706, "xerife_mal": 629, "saulo": 597, "saule": 597, "dona_iguilda_robo": 575}
SOCO_DO_RELOGIO = Pose(quadril=(0.42, 0.08), tronco=24, est=1.08, cab=(0.04, 0.02, -14), me=(-0.52, 0.34), md=(1.24, -0.22), ce=1, cd=-1, maoe="punho", maod="punho",
                       pe=(-1.12, 0.80, 44), pd=(0.34, 0.62, 24), le=1, ld=1, orelha=34, frente="d")


def heroi(f, nome, x, chao, e, pose, cara="grito", **kw):
    f.ator(nome + "_mutante", x, chao, e, pose, cara, **{"aura": (CIANO, 1.0), "pisca_": 0, **kw})


def no_ar(f, nome, cx, cy, e, rot=0.0, **kw):
    """Alguém voando: (cx, cy) é o meio do corpo, e ele gira em volta dele."""
    h, a = ALTO.get(nome, 391) * e / 2, math.radians(rot)
    f.ator(nome, cx - h * math.sin(a), cy + h * math.cos(a), e, rot=rot, **kw)


def pista(f, c, semente=1, vel=2200.0, y0=628.0):
    """O chão passando correndo embaixo dos pés."""
    t = f.t
    t.mancha(f"-400,{y0}* 1680,{y0}* 1680,1100* -400,1100*", c, grad=("reto", 0, y0, 0, 760, [(0, clarear(c, 0.28)), (0.3, c), (1, escurecer(c, 0.45))]))
    g, claro, escuro = np.random.default_rng(semente), None, None
    for i in range(34):
        y = y0 + 6 + 150 * g.random() ** 1.6
        fundo_ = (y - y0) / 150
        w, h = g.uniform(120, 420) * (0.5 + fundo_), 1.5 + 6 * fundo_
        x = (g.uniform(0, 2400) - f.s * vel * (0.45 + 0.9 * fundo_)) % 2400 - 600
        k = f.t.m_traco(f"{x},{y} {x + w},{y}", h, afina=(0, 0))
        if i % 3:
            claro = k if claro is None else claro.ou(k)
        else:
            escuro = k if escuro is None else escuro.ou(k)
    t.pintar(claro, clarear(c, 0.6), 0.55)
    t.pintar(escuro, escurecer(c, 0.6), 0.55)
    t.traco(f"-400,{y0} 1680,{y0}", 3, clarear(c, 0.65), afina=(1, 1), opac=0.8)


def pancada(f, b0, x, y, r=90.0, cores=(BRANCO, (170, 240, 255), (60, 170, 255)), semente=1, c=CIANO, clarao=0.35):
    """Tudo o que acontece quando um golpe acerta: estouro, onda, faíscas e clarão."""
    s = f.desde(b0)
    if s < 0:
        return s
    f.estouro(x, y, r, semente, cores, s, 0.42)
    f.anel(x, y, r * 0.6 + 1300 * s, 14 * math.exp(-s * 4), c, forca=max(0, 1 - s * 2.6))
    f.faiscas(x, y, 34, semente, s, 1200, c, tam=7)
    f.clareia(clarao * math.exp(-s * 10), cores[1])
    return s


def risco_do_golpe(f, b0, x, y, cor_, dura=0.13):
    """Por um instante o fundo inteiro vira riscos saindo do golpe."""
    s = f.desde(b0)
    if 0 <= s < dura:
        with f.plano(0.4):
            impacto(f, cor_, int(x), 2.2, x, y, variacoes=3)


def trava(b, *golpes, dura=0.10):
    """O tempo dos atores para um instante em cada golpe, como nos animes."""
    q = b
    for g in golpes:
        if b > g:
            q -= min(dura, b - g)
    return q


def mini_golpeado(f, b0, x0, y0, vx, vy, e, cor_, gira, vem=(360, 60), chega=0.45, trava_=0.07):
    """Um mini que pula para cima do herói, leva o golpe na batida b0 e sai voando."""
    s = f.desde(b0)
    if s < 0:
        q = 1 + s / chega
        if q > 0:
            f.mini(x0 + vem[0] * (1 - q), y0 + vem[1] * (1 - q) - 90 * math.sin(math.pi * q), e, cor_, f.d * 1.6, rot=-14 + 20 * q, espelha=True)
        return
    s2 = max(0.0, s - trava_)
    f.mini(x0 + vx * s2, y0 + vy * s2 + 700 * s2 * s2, e, cor_, None, rot=gira * s2, espelha=True, tinta=(BRANCO, 0.85) if s < trava_ else None)


# -------------------------------------------------------------- cena 12: a batalha
def investida(f):
    """Os 5 correm para cima dos vilões."""
    perto = suave(trecho(f.b, 0.4, 1.5))
    pula = trecho(f.d, 1.35, 2.0)
    f.camera(610 - 60 * perto + 60 * pula, 430 + 24 * perto - 104 * pula, 1240 - 400 * perto + 60 * pula, -3 + 5 * f.u, treme=2.4 + 3 * math.exp(-f.s * 6))
    with f.plano(0.3):
        correria(f, AZUL, clarear(AZUL, 0.35), 7, vel=3000, ang=-3)
    with f.plano():
        pista(f, (24, 52, 150), 1, 2500, 596)
        u = f.d * 1.45
        for nome, x, chao, e, fase in (("rafa_pro_rei", 846, 640, 0.56, 0.62), ("leo", 420, 636, 0.56, 0.15), ("lcjunior2", 150, 662, 0.66, 0.37), ("samu_gamer", 290, 716, 0.90, 0.5), ("danicraft2000", 640, 726, 1.04, 0.0)):
            uu = u + fase
            p = corre(uu, 1.0, 18)
            x += 18 * onda(f.d * 0.5 + fase)
            sobe = 0.0
            if pula and nome in ("danicraft2000", "samu_gamer"):
                q = suave(pula * 3)
                p, sobe, x = entre(p, SALTO, q), 150 * math.sin(math.pi * 0.62 * pula), x + 130 * pula
            passo = (uu * 2 - 0.1) % 1
            if not sobe:
                f.fumaca(x - 70 * e - 260 * passo * e, chao, 46 * e, int(uu * 2) + int(x), passo * 0.34, 0.34, c=(190, 214, 255), sobe=24)
            heroi(f, nome, x, chao - sobe, e, p, "grito" if e > 0.8 else "determinado", rastro=(((-46 * e, 0), 0.30), ((-92 * e, 0), 0.15)))
        f.poeira(24, 3, CIANO, vx=-2200, vy=0, tam=4, brilho=False, opac=0.7)


def _corre_o_amongo(u):
    """O jeito do Amongo correr: pulinhos com os braços para a frente."""
    s = onda(u)
    return replace(PARADO, tronco=12, est=1 + 0.05 * onda(2 * u), cab=(0.02, 0.02 * onda(2 * u), -6), me=(0.30 + 0.35 * s, 0.10 - 0.25 * max(0, s)), md=(0.95 - 0.2 * s, -0.30 - 0.2 * max(0, -s)), ce=-1, cd=1, maoe="punho", maod="punho"), (round(26 * max(0, s)), round(26 * max(0, -s)))


def contra_ataque(f):
    """Os vilões partem para cima também."""
    perto = suave(trecho(f.b, 0.5, 1.6))
    f.camera(680 - 60 * perto, 424 + 10 * perto, 1250 - 520 * perto, 3 - 5 * f.u, treme=2.6 + 4 * math.exp(-f.s * 6))
    with f.plano(0.3):
        correria(f, VERMELHO, clarear(VERMELHO, 0.25), 9, vel=-3000, ang=3)
    with f.plano():
        pista(f, (120, 22, 50), 2, -2500, 596)
        u = f.d * 1.35
        kw = dict(espelha=True, aura=(VERMELHO_LUZ, 1.0), pisca_=0)
        for nome, x, chao, e, fase in (("saulo", 980, 640, 0.44, 0.1), ("saule", 1130, 650, 0.46, 0.55), ("xerife_mal", 290, 666, 0.50, 0.3)):
            p = corre(u + fase, 1.0, 14)
            f.ator(nome, x + 14 * onda(f.d * 0.5 + fase), chao, e, p, "furioso" if nome != "xerife_mal" else "mal", **kw)
        fl = 16 * onda(f.d * 0.75)
        f.ator("dona_iguilda_robo", 800, 610 + fl, 0.56, replace(PARADO, tronco=16, cab=(0.02, 0, -8), me=(-0.5, 0.5), md=(0.7, -0.4), ce=1, cd=1, maoe="aberta", maod="aberta"), "gargalhada", onda=(round(f.d * 2.4, 2), 30), **kw)
        pb = abs(onda(f.d * 0.70 + 0.1))
        f.ator("prefeito_fake", 1010, 716 - 40 * pb, 0.62, replace(PARADO, tronco=8, est=0.96 + 0.07 * pb, cab=(0, 0.01, -4), me=(-0.80, 0.30), md=(0.42, -0.92), ce=-1, cd=1, maoe="punho", maod="punho"), "furioso", rot=-3 + 6 * pb, amassa=0.95 + 0.08 * pb, **kw)
        for i in range(6):
            g = np.random.default_rng(i)
            uu = f.ds * 3.2 + g.random()
            f.mini(200 + 190 * i + 30 * onda(f.d * 0.4 + i), 742 - 26 * abs(onda(uu)), 1.0, CORES[(i * 3) % 8], uu, rot=-9, espelha=True)
        p, pes = _corre_o_amongo(u)
        pa = abs(onda(u))
        f.ator("amongo", 560 - 20 * onda(f.d * 0.5), 722 - 44 * pa, 1.10, p, "furioso", boca="grito" if f.b > 0.8 else None, amassa=0.94 + 0.12 * pa, punho=SOME, pes=pes, rastro=(((50, 0), 0.30), ((100, 0), 0.14)), **kw)
        f.poeira(24, 4, (255, 110, 90), vx=2200, vy=0, tam=4, brilho=False, opac=0.7)


GANCHO = Pose(quadril=(0.16, -0.30), tronco=-12, est=1.14, cab=(0.0, -0.02, -18), me=(-0.50, 0.44), md=(0.66, -1.24), ce=1, cd=1, maoe="punho", maod="punho",
              pe=(-0.36, 1.02, 40), pd=(0.36, 0.66, 20), le=1, ld=1, orelha=-34)
ARMA_GANCHO = Pose(quadril=(0.10, 0.42), tronco=20, est=0.90, cab=(0.02, 0.04, 4), me=(-0.46, 0.20), md=(0.44, 0.72), ce=1, cd=-1, maoe="punho", maod="punho",
                   pe=(-0.84, 1.0, 10), pd=(0.70, 1.0, 0), le=1, ld=1, orelha=20)


def samu_luta(f):
    """SAMU_GAMER contra os minis: soco, chute e gancho, um em cada meia batida."""
    a, b_, c = 0.42, 1.00, 1.52
    d = trava(f.d, a, b_, c)
    golpes = sum(f.bate(20, f.desde(g), 0.4) for g in (a, b_, c))
    zoom = sum(math.exp(-f.desde(g) * 7) for g in (a, b_, c) if f.desde(g) > 0)
    f.camera(620 + 40 * f.u, 440 - 40 * trecho(f.b, 1.4, 1.7), 900 - 80 * min(1, zoom), -4 + 6 * f.u, treme=0.8 + golpes)
    with f.plano(0.3):
        correria(f, ELENCO["samu_gamer"].cor, clarear(ELENCO["samu_gamer"].cor, 0.30), 21, vel=1700, ang=-6)
    for g, x, y in ((a, 760, 470), (b_, 770, 520), (c, 660, 280)):
        risco_do_golpe(f, g, x, y, AZUL)
    with f.plano():
        pista(f, (96, 14, 40), 5, 1500, 640)
        p = caminho(d, (0.0, corre(0.1)), (0.10, corre(0.3)), (0.24, ARMA_SOCO), (0.34, ARMA_SOCO), (0.42, SOCO, sai), (0.56, SOCO), (0.70, ARMA_CHUTE), (0.82, ARMA_CHUTE), (0.90, CHUTE, sai), (1.06, CHUTE),
                    (1.18, ARMA_GANCHO), (1.26, ARMA_GANCHO), (1.34, GANCHO, sai), (2.0, replace(GANCHO, quadril=(0.16, -0.62), orelha=-50)))
        x = caminho(d, (0.0, 380.0), (0.24, 520.0), (0.42, 560.0, sai), (0.90, 580.0), (2.0, 600.0))
        sobe = 140 * math.sin(math.pi * 0.7 * trecho(d, 1.28, 2.0))
        mini_golpeado(f, a, 770, 540, 1500, -520, 1.0, CORES[1], 900)
        mini_golpeado(f, b_, 800, 590, 1300, -900, 1.05, CORES[3], 1100, (420, -40))
        mini_golpeado(f, b_ + 0.03, 840, 500, 1700, -350, 0.92, CORES[4], -800, (460, -120))
        mini_golpeado(f, c, 690, 380, 260, -1700, 1.1, CORES[2], 1300, (300, -140))
        rastro = (((-40, 6), 0.35), ((-80, 12), 0.18)) if min(abs(d - g) for g in (0.42, 0.86, 1.34)) < 0.09 else ()
        heroi(f, "samu_gamer", x, 706 - sobe, 1.02, p, "grito", rastro=rastro, sombra=1 if not sobe else 0)
        pancada(f, a, 748, 476, 96, semente=3)
        pancada(f, b_, 790, 520, 110, semente=5)
        pancada(f, c, 668, 300, 110, semente=8)


SEGURA = Pose(quadril=(-0.10, 0.34), tronco=-12, est=0.94, cab=(-0.10, 0.05, -12), me=(0.78, -0.46), md=(1.02, -0.72), ce=-1, cd=1, maoe="aberta", maod="aberta",
              pe=(-0.98, 1.0, 0), pd=(0.80, 1.0, 0), le=1, ld=1, je=-1, jd=1, orelha=10, frente="ed")


def martelada(f):
    """O Prefeito desce o martelo, e o LCJUNIOR2 segura com a força de urso e devolve."""
    cai, solta, soco = 0.46, 1.18, 1.46
    d = trava(f.d, cai, soco)
    f.camera(650 - 30 * f.u, 420, 1010 - 130 * suave(trecho(f.b, 0.4, 1.1)) + 110 * trecho(f.b, 1.4, 1.8), 4 - 6 * f.u, treme=0.6 + f.bate(30, f.desde(cai), 0.6) + f.bate(28, f.desde(soco), 0.6) + 2.4 * (cai < f.b < solta))
    with f.plano(0.3):
        correria(f, ELENCO["lcjunior2"].cor, clarear(ELENCO["lcjunior2"].cor, 0.30), 31, vel=900, ang=4)
    risco_do_golpe(f, cai, 600, 340, AZUL)
    risco_do_golpe(f, soco, 760, 480, AZUL)
    with f.plano() as t:
        pista(f, (14, 70, 60), 8, 0, 640)
        if f.b > cai:  # rachaduras no chão
            q = sai(trecho(f.b, cai, cai + 0.2))
            for i, a in enumerate((200, 172, 230, -20, 10, -48)):
                x1, y1 = 470 + math.cos(math.radians(a)) * 190 * q, 706 + abs(math.sin(math.radians(a))) * 34 * q * (1 if i % 2 else 0.6)
                t.traco(f"470,704* {(470 + x1) / 2 + 9},{(704 + y1) / 2 + 7}* {x1},{y1}*", 7, (8, 30, 34), afina=(1, 0))
        treme_ = f.sorteio(3).uniform(-2.4, 2.4) if cai < f.b < solta else 0.0
        mata = caminho(d, (0.0, (0.44, -0.96)), (0.28, (0.10, -1.06)), (0.40, (0.98, -0.50), entra), (1.00, (1.00, -0.44)), (1.14, (0.30, -1.06), sai), (2.0, (-0.30, -0.96)))
        tronco = caminho(d, (0.0, -4.0), (0.28, -12.0), (0.40, 12.0, entra), (1.0, 14.0), (1.14, -10.0, sai), (1.32, -20.0, sai), (2.0, -28.0))
        voa = trecho(d, 1.32, 2.0)
        prefeito = replace(PARADO, tronco=tronco, est=1.0, cab=(-0.02, 0.02, -tronco * 0.3), me=caminho(d, (0.0, (-0.70, 0.40)), (1.14, (-0.80, 0.30)), (1.32, (-0.95, -0.40), sai)), md=mata, ce=-1, cd=1, gd=caminho(d, (0.0, 0.0), (0.28, -20.0), (0.40, 24.0, entra), (1.0, 24.0), (1.14, 0.0)),
                           maoe="aberta" if d > 1.1 else "punho", maod="punho", frente="d" if 0.33 < d < 1.08 else "")
        f.ator("prefeito_fake", 872 + 560 * voa ** 1.2 + treme_ * 0.5, 712 - 90 * math.sin(math.pi * voa) + (0 if voa else 6 * max(0, onda(f.d))), 0.62, prefeito, "furioso" if d < 1.1 else "assustado", rot=26 * voa, espelha=True,
               aura=(VERMELHO_LUZ, 1.0), sombra=0 if voa else 1, pisca_=0, tinta=(BRANCO, 0.8) if 0 <= f.desde(soco) < 0.07 else None)
        lc = caminho(d, (0.0, GUARDA), (0.26, GUARDA), (0.38, SEGURA, sai), (0.98, SEGURA), (1.12, replace(SEGURA, quadril=(0, -0.04), est=1.10, md=(1.02, -0.98), me=(0.80, -0.80)), sai), (1.24, ARMA_SOCO), (1.32, SOCO, sai), (1.7, SOCO), (2.0, FORTE))
        x = caminho(d, (0.0, 440.0), (1.12, 440.0), (1.32, 560.0, sai))
        heroi(f, "lcjunior2", x + treme_, 706, 1.02, lc, "grito" if d > 0.34 else "determinado", sombra=1, amassa=1 - 0.12 * math.exp(-max(0, d - 0.40) * 12) * (d > 0.40))
        pancada(f, cai, 596, 366, 82, semente=4, c=(170, 255, 190), cores=(BRANCO, (210, 255, 214), (70, 220, 130)))
        pancada(f, soco, 740, 500, 120, semente=9)
        s = f.desde(cai)
        for k in (-1, 1):
            f.fumaca(450 + k * 90, 706, 100, 3 + k, s, 0.8, c=(196, 236, 214))


def _corte_de_garra(f, b0, x, y, ang, comp=330.0, c=BRANCO):
    """Três riscos de garra."""
    s = f.desde(b0)
    if not 0 <= s < 0.34:
        return
    t, u = f.t, sai(s / 0.09)
    w = 17 * (1 - prende((s - 0.10) / 0.24)) ** 1.3
    a, m = math.radians(ang), None
    for k in (-1, 0, 1):
        ox, oy = -math.sin(a) * 40 * k, math.cos(a) * 40 * k
        cc = comp * (1 - 0.18 * abs(k)) / 2
        x0, y0 = x + ox - math.cos(a) * cc, y + oy - math.sin(a) * cc
        x1, y1 = x0 + math.cos(a) * 2 * cc * u, y0 + math.sin(a) * 2 * cc * u
        q = t.m_traco(f"{x0},{y0} {(x0 + x1) / 2 - math.sin(a) * 16},{(y0 + y1) / 2 + math.cos(a) * 16} {x1},{y1}", max(0.5, w), afina=(0.05, 0.05))
        m = q if m is None else m.ou(q)
    with f.luzes() as q:
        q.pintar(q.m_traco(f"{x - math.cos(a) * comp / 2},{y - math.sin(a) * comp / 2} {x + math.cos(a) * comp / 2},{y + math.sin(a) * comp / 2}", 90, afina=(0.1, 0.1)).desfoca(20 * q.k), (255, 190, 90), 0.7 * w / 17)
    t.pintar(m.engorda(3.2 * t.k), (255, 150, 40), 0.9)
    t.pintar(m, c)


def rafa_corta(f):
    """RAFA_PRO_REI passa como um raio; só depois, na batida, os cortes explodem."""
    vai, hits, estoura = 0.26, (0.34, 0.42), 1.0
    d = f.d
    corre_ = sai(trecho(d, vai, 0.44), 2.2)
    f.camera(580 + 110 * corre_, 420, 1110 - 70 * f.u, -3 + 5 * f.u, treme=0.6 + sum(f.bate(16, f.desde(h), 0.35) for h in hits) + f.bate(34, f.desde(estoura), 0.6))
    cor_ = ELENCO["rafa_pro_rei"].cor
    with f.plano(0.3):
        correria(f, cor_, clarear(cor_, 0.32), 41, vel=2600 if f.b < 0.5 or f.b > estoura else 500, ang=-5)
    risco_do_golpe(f, hits[0], 640, 400, (255, 150, 40), 0.10)
    risco_do_golpe(f, estoura, 660, 400, (255, 150, 40), 0.17)
    with f.plano() as t:
        pista(f, (92, 16, 96), 11, 1200 if f.b < 0.5 or f.b > estoura else 200, 640)
        s = max(0.0, f.desde(estoura + 0.04))
        for nome, x, h, m, lado in (("saulo", 540, hits[0], True, -1), ("saule", 780, hits[1], True, 1)):
            tonto = f.desde(h + 0.10) > 0
            tinta = (BRANCO, 0.85) if 0 <= f.desde(h) < 0.08 or 0 <= f.desde(estoura) < 0.07 else None
            if s:  # os dois saem voando, um para cada lado
                no_ar(f, nome, x + lado * 640 * s, 530 - 1050 * s + 760 * s * s, 0.58 + 0.5 * s, lado * 620 * s, pose=EXPLODE, cara="derrotado", espelha=m, aura=(VERMELHO_LUZ, 1.0), pisca_=0, tinta=tinta)
            else:
                f.ator(nome, x + (3 * onda(f.s * 9) if tonto else 0), 700, 0.58, CAMBALEIA if tonto else GUARDA, "derrotado" if tonto else "furioso", espelha=m, aura=(VERMELHO_LUZ, 1.0), pisca_=0, sombra=1, tinta=tinta)
        x = caminho(d, (0.0, 250.0), (vai, 226.0), (0.44, 985.0, sai), (1.0, 1004.0))
        p = GARRAS if d < vai else (replace(SALTO, me=(-0.9, 0.2), md=(1.12, -0.05), maoe="aberta", maod="aberta", tronco=34, orelha=60) if d < 0.42 else replace(GARRAS, orelha=30 * math.exp(-(d - 0.42) * 8), tronco=16))
        if d > estoura + 0.16:
            p = entre(p, replace(EM_PE, me=(-0.46, 0.44), ce=-1, md=(0.98, -0.86), cd=1, maod="aberta", maoe="punho", ge=30, orelha=8 * onda(f.d)), passa(trecho(d, estoura + 0.16, estoura + 0.5), 1.6))
        rastro = tuple(((-120 * k, 0), 0.42 - 0.09 * k) for k in range(1, 5)) if vai < d < 0.46 else ()
        if vai < d < 0.5:
            t.traco(f"226,560 {x},560", 120 * (1 - trecho(d, 0.36, 0.5)), clarear(cor_, 0.55), afina=(0, 0.6), opac=0.55)
        for i, xx in enumerate((540, 780)):
            _corte_de_garra(f, hits[i], xx + 10, 480, (-24, 28)[i])
            q = f.desde(hits[i])
            if q > 0:
                f.faiscas(xx, 480, 26, int(xx), q, 900, (255, 200, 90), tam=6)
            pancada(f, estoura, xx, 500, 150, (BRANCO, (255, 240, 150), (255, 170, 40)), 5 + i, (255, 226, 120), 0.30)
        heroi(f, "rafa_pro_rei", x, 706, 1.0, p, "determinado" if d < estoura + 0.1 else "feliz", rastro=rastro, sombra=1)
        for h in hits:
            f.clareia(0.35 * math.exp(-f.desde(h) * 10) if f.b > h else 0, (255, 226, 170))


VOADORA = replace(CHUTE, quadril=(0.0, 0.0), tronco=-20, me=(-0.84, -0.16), md=(-0.30, 0.62), pe=(0.10, 0.62, 30), pd=(1.60, 0.22, -52), orelha=40)


def leo_chuta(f):
    """A voadora do LEO na Dona Iguilda Robô: ela some no céu, e ele cai de pé."""
    bate, pousa = 0.36, 1.22
    d = trava(f.d, bate, dura=0.12)
    desce = suave(trecho(f.b, 0.62, 1.30))
    f.camera(650 - 60 * desce, 372 + 66 * desce, 1100 - 110 * trecho(f.b, 0.0, 0.4), 5 - 7 * f.u, treme=0.6 + f.bate(34, f.desde(bate), 0.6) + f.bate(14, f.desde(pousa + 0.12), 0.4))
    cor_ = ELENCO["leo"].cor
    with f.plano(0.3):
        correria(f, cor_, clarear(cor_, 0.35), 51, vel=2300, ang=9)
    risco_do_golpe(f, bate, 760, 380, (255, 200, 40), 0.17)
    with f.plano():
        pista(f, (12, 62, 78), 9, 900, 634)
        chega = trecho(d, 0.0, bate)
        s = max(0.0, d - bate) * 60 / BPM
        ig = replace(PARADO, tronco=-6 if not s else -26, cab=(0, 0, 0 if not s else 14), me=(-0.7, 0.1), md=(0.7, 0.0), ce=-1, cd=1, maoe="aberta", maod="aberta")
        no_ar(f, "dona_iguilda_robo", 900 + 620 * s, 400 - 520 * s + 120 * s * s, max(0.05, 0.74 - 0.62 * s), 420 * s, pose=ig, cara="furioso" if not s else "derrotado", onda=(round(f.d * 3, 2), 34 if not s else 60), aura=(VERMELHO_LUZ, 1.0), pisca_=0, espelha=True,
              tinta=(BRANCO, 0.85) if 0 <= f.desde(bate) < 0.09 else None)
        if d < pousa:
            q = trecho(d, bate + 0.16, pousa)  # mortal para trás
            x, y = 150 + 420 * chega ** 0.8 - 90 * suave(q), 250 + 150 * chega - 250 * math.sin(math.pi * q) * (1 - 0.35 * q) + 112 * q
            p = VOADORA if q == 0 else entre(entre(VOADORA, replace(ARMA_CHUTE, pe=(-0.20, 0.50, 20), pd=(0.40, 0.36, 10)), suave(q * 4)), POUSO, suave(trecho(q, 0.75, 1.0)))
            no_ar(f, "leo_mutante", x, y, 1.0, -34 + 8 * chega - 334 * suave(q), pose=p, cara="grito" if q < 0.3 else "determinado", aura=(CIANO, 1.0), pisca_=0, rastro=(((-70, -30), 0.40), ((-140, -60), 0.24), ((-210, -90), 0.12)) if s == 0 else ())
        else:
            q = trecho(d, pousa, 2.0)
            heroi(f, "leo", 480, 706, 1.0, entre(POUSO, NINJA, suave(trecho(q, 0.35, 0.9))), "determinado", sombra=1, amassa=1 - 0.16 * math.exp(-q * 9))
            for k in (-1, 1):
                f.fumaca(480 + 90 * k, 706, 90, 4 + k, f.desde(pousa + 0.12), 0.6, c=(196, 226, 236))
        pancada(f, bate, 772, 396, 150, (BRANCO, (255, 240, 150), (255, 190, 30)), 7, (255, 226, 120), 0.6)
        for i, (vx, vy, r) in enumerate(((700, -500, 7), (420, -760, 9), (900, -120, 6), (560, 260, 8))):  # parafusos voando
            q = f.desde(bate + 0.06)
            if q > 0:
                f.t.forma(elipse(840 + vx * q, 390 + vy * q + 700 * q * q, r), (170, 176, 196), linha=2.4, sombra=2)


ENCONTRO = (640, 352)
AO_REDOR = (("leo_mutante", 470, 268, 0.54, 14, CHUTE), ("rafa_pro_rei_mutante", 250, 330, 0.62, 12, GARRAS), ("lcjunior2_mutante", 92, 520, 0.66, 8, SOCO))
NA_FRENTE = (("samu_gamer_mutante", 176, 748, 0.98, 6, NINJA, "grito", 0), ("xerife_mal", 930, 742, 0.46, -8, GUARDA, "furioso", 1),
             ("prefeito_fake", 1130, 738, 0.58, -6, replace(PARADO, me=(-0.8, 0.2), md=(0.42, -0.92), ce=-1, cd=1, maoe="punho", maod="punho"), "furioso", 1))
AO_REDOR_MAL = (("dona_iguilda_robo", 1000, 318, 0.46, -6, "gargalhada"), ("saulo", 794, 250, 0.36, -14, "furioso"), ("saule", 1196, 372, 0.42, -8, "mal"))
SOCO_AMONGO = replace(PARADO, tronco=-14, est=1.05, cab=(-0.03, 0.02, 4), me=(-1.12, -0.20), md=(0.86, 0.20), ce=1, cd=1, maoe="punho", maod="punho")


def dois_lados(f, x, y, semente=21, separa=1.0):
    """O fundo da batalha: azul dos heróis contra o vermelho dos vilões."""
    impacto(f, AZUL, semente, 1.4, x, y)
    with f.t.recorte(f"{x + 76},-260* 1640,-260* 1640,980* {x - 88},980*"):
        impacto(f, VERMELHO, semente + 1, 1.4, x, y)


def choque(f):
    """DANICRAFT2000 contra o Amongo: os punhos se encontram no ar."""
    bate = 0.82
    s = f.desde(bate)
    chega = entra(trecho(f.d, 0.0, bate), 1.7)
    abre = sai(trecho(f.b, bate + 0.05, 2.1), 2.6)
    fim = entra(trecho(f.b, 3.3, 4.0), 2.4)
    g = f.sorteio(1)
    if s < 0:
        f.camera(640, 366, 1160 - 320 * chega, -7 * (1 - chega), treme=1.4)
    else:
        f.camera(640, 352 + 8 * abre, 640 + 650 * abre - 520 * fim, 3 * (1 - abre) - 2 * onda(f.s * 0.2), treme=2.2 + f.bate(44, s, 0.9) + 9 * fim)
    with f.plano(0.35):
        dois_lados(f, 640, 340)
    x, y = ENCONTRO
    with f.plano():
        f.luz(x, y, 560, BRANCO, 0.45 * (s > 0))
        f.acende()
        if s > 0:
            for i, (nome, ax, chao, e, rot, p) in enumerate(AO_REDOR):
                q = passa(trecho(f.d, bate + 0.10 + 0.05 * i, bate + 0.55 + 0.05 * i), 1.2)
                f.ator(nome, ax - 420 * (1 - q), chao + 120 * (1 - q) + 5 * onda(f.d + i * 0.3), e, respira(p, f.d + i, 2.0, 1.0), "grito", rot=rot, aura=(CIANO, 1.0), pisca_=0)
            for i, (nome, ax, chao, e, rot, cara) in enumerate(AO_REDOR_MAL):
                q = passa(trecho(f.d, bate + 0.12 + 0.05 * i, bate + 0.57 + 0.05 * i), 1.2)
                extra = {"onda": (round(f.d * 2.2, 2), 24)} if nome == "dona_iguilda_robo" else {}
                p = {"saulo": ARMA_SOCO, "saule": GUARDA}.get(nome, PARADO)
                f.ator(nome, ax + 420 * (1 - q), chao + 120 * (1 - q) + 5 * onda(f.d + i * 0.23), e, respira(p, f.d + i * 1.3, 1.5, 1.0), cara, rot=rot, espelha=nome != "dona_iguilda_robo", aura=(VERMELHO_LUZ, 1.0), pisca_=0, **extra)
        forca = 3.0 if s > 0 else 0.0
        dani = replace(SOCO_DO_RELOGIO, orelha=34 + 10 * onda(f.d * 3), est=1.08 + 0.02 * onda(f.d * 4) * (s > 0))
        ax, achao = 468 - 520 * (1 - chega) + g.uniform(-forca, forca), 590 - 60 * (1 - chega)
        px, py = f.pulso("danicraft2000_mutante", ax, achao, 1.04, dani, rot=6)
        dx, dy = (x - 46 - px, y + 4 - py) if s > 0 else ((x - 46 - f.pulso("danicraft2000_mutante", 468, 590, 1.04, dani, rot=6)[0]), y + 4 - f.pulso("danicraft2000_mutante", 468, 590, 1.04, dani, rot=6)[1])
        f.ator("amongo", 872 + 560 * (1 - chega) + g.uniform(-forca, forca), 560 - 70 * (1 - chega), 1.06, SOCO_AMONGO, "furioso", boca="grito", rot=-8, aura=(VERMELHO_LUZ, 1.0), punho=SOME, pisca_=0,
               rastro=(((60, 8), 0.34), ((120, 16), 0.18)) if s < 0 else ())
        heroi(f, "danicraft2000", ax + dx, achao + dy, 1.04, dani, "grito", rot=6, rastro=(((-60, -8), 0.34), ((-120, -16), 0.18)) if s < 0 else ())
        if s > 0:
            pulsa = 1 + 0.12 * onda(f.s * 7)
            f.estouro(x, y, 118 * pulsa, 7 + f.n // 2 % 6, (BRANCO, (170, 240, 255), (255, 214, 70)), 0.20, 0.5)
            f.luz(x, y, 240 * pulsa, BRANCO, 0.95)
            for k in range(8):
                a = k * 0.785 + 0.3 + g.uniform(-0.2, 0.2)
                f.raio(x, y, x + 360 * math.cos(a), y + 270 * math.sin(a), 6.0, CIANO if math.cos(a) < 0 else (255, 120, 110), semente=50 + k, galhos=2, miolo=GELO if math.cos(a) < 0 else (255, 240, 232), brilho=0.55 + 0.45 * g.random())
            for b0 in (bate, bate + 1.0, bate + 2.0):
                q = f.desde(b0)
                f.anel(x, y, 70 + 1500 * q, 26 * math.exp(-q * 2.6), forca=max(0, 1 - q * 1.8) if q > 0 else 0)
                f.clareia(0.35 * math.exp(-q * 8) if q > 0 else 0)
            f.faiscas(x, y, 80, 6, s, 1700, tam=9)
            f.faiscas(x, y, 40, f.n // 8, (f.s * FPS % 8) / FPS, 900, tam=6)
            for i, (nome, ax, chao, e, rot, p, cara, mal) in enumerate(NA_FRENTE):  # quem está mais perto da câmera
                q, lado = passa(trecho(f.d, bate + 0.16 + 0.05 * i, bate + 0.62 + 0.05 * i), 1.2), 1 if mal else -1
                f.ator(nome, ax + lado * 460 * (1 - q), chao + 140 * (1 - q) + 5 * onda(f.d + i * 0.37), e, respira(p, f.d + i * 0.7, 1.8, 1.0), cara, rot=rot, espelha=bool(mal), aura=(VERMELHO_LUZ if mal else CIANO, 1.0), pisca_=0)
    f.acende()
    if 0 <= s < 0.075:  # o quadro de impacto: tudo vira preto e branco, ao contrário
        f.t.cores([[-0.54, -1.06, -0.20]] * 3, (1.42, 1.42, 1.42))
    f.clareia(1.0 * math.exp(-(s - 0.075) * 6) if s > 0.075 else 0)
    f.acende()
    f.lisa((236, 250, 255), entra(trecho(f.b, 3.7, 4.0), 2))


# --------------------------------------------------------- cena 13: o golpe final
LINHA_DE_TIRO = (("lcjunior2", 74, 500, 0.62, 0.45), ("leo", 246, 456, 0.62, 0.80), ("rafa_pro_rei", 420, 474, 0.62, 1.15), ("samu_gamer", 146, 722, 0.84, 1.50), ("danicraft2000", 396, 730, 0.94, 1.95))
JUNTA, ALVO = (640, 356), (1000, 262)


def _fundo_do_golpe(f, x=1000, y=262):
    with f.plano(0.5):
        impacto(f, AZUL, 41, 1.5, x, y)
        with f.t.recorte("900,-60* 1640,-60* 1640,980* 1080,980*"):
            impacto(f, VERMELHO, 42, 1.4, x, y)


def _heroi_mirando(f, i, treme_=0.0, cara="grito", carga=None):
    """Um dos 5 com o relógio apontado. Devolve onde ficou o relógio."""
    nome, x, chao, e, b0 = LINHA_DE_TIRO[i]
    u = 1.0 if carga is None else passa(trecho(carga, b0, b0 + 0.26), 2.0)
    p = entre(CARREGA, DISPARA, u)
    g = f.sorteio(i + 20)
    p = replace(p, orelha=p.orelha + 9 * onda(f.d * 3 + i * 0.2) * u, est=p.est * (1 + 0.012 * onda(f.d * 2 + i)))
    x, chao = x + g.uniform(-treme_, treme_) - 10 * treme_ * 0.3, chao + g.uniform(-treme_, treme_) * 0.5
    heroi(f, nome, x, chao, e, p, cara if u > 0.4 else "determinado", rot=4 * u)
    return f.pulso(nome + "_mutante", x, chao, e, p, rot=4 * u)


def mira(f):
    """Um por um eles apontam o relógio, e a energia vai crescendo."""
    f.viagem((262, 446, 790), (350, 428, 880), suave(f.u), treme=0.6 + sum(f.bate(9, f.desde(h[4] + 0.1), 0.35) for h in LINHA_DE_TIRO) + 4 * entra(trecho(f.b, 2.2, 3.0), 2), giro=(3, -2))
    _fundo_do_golpe(f)
    with f.plano():
        f.luz(300, 480, 620, CIANO, 0.25 + 0.35 * f.u)
        f.acende()
        pulsos = [_heroi_mirando(f, i, 2.0 * trecho(f.b, 2.2, 3.0), carga=f.d) for i in range(5)]
        for i, (px, py) in enumerate(pulsos):
            nome, *_, b0 = LINHA_DE_TIRO[i]
            s, c, e = f.desde(b0 + 0.1), clarear(ELENCO[nome].cor, 0.30), LINHA_DE_TIRO[i][3]
            if s < 0:
                continue
            cresce = 0.5 + 0.5 * trecho(f.b, 2.0, 3.0)
            f.luz(px, py, (90 + 60 * cresce) * e * (1 + 0.1 * onda(f.s * 8 + i)), c, 0.95)
            f.luz(px, py, 46 * e * (0.8 + cresce), BRANCO, 0.95)
            f.anel(px, py, 24 + 640 * s, 9 * math.exp(-s * 4), c, forca=max(0, 1 - s * 2.6))
            f.faiscas(px, py, 22, i, s, 700, c)
            for k in range(9):  # energia sendo puxada para o relógio
                g = np.random.default_rng(i * 50 + k)
                q = (f.s * g.uniform(1.6, 2.6) + g.random()) % 1
                a, r = g.uniform(0, 6.28), 150 * e * (1 - q) ** 1.3
                f.t.mancha(elipse(px + r * math.cos(a), py + r * math.sin(a), (1 + 2.6 * q) * e), GELO, q)
    f.clareia(0.8 * entra(trecho(f.b, 2.6, 3.0), 2))


def _bola(f, x, y, r, forca=1.0):
    """A bola de energia onde os 5 raios se juntam."""
    g = f.sorteio(77)
    f.luz(x, y, r * 3.0, CIANO, 0.9 * forca)
    f.t.mancha(elipse(x, y, r * 1.05), CIANO, 0.9, macio=r * 0.10)
    f.t.mancha(elipse(x, y, r * 0.82), BRANCO, 1.0, macio=r * 0.08)
    for k in range(5):
        a = g.uniform(0, 6.28)
        f.raio(x, y, x + r * 2.4 * math.cos(a), y + r * 2.4 * math.sin(a), max(2.0, r * 0.07), semente=k + 3, galhos=1, tremor=0.24)


def _amongo_no_raio(f, treme_, cara, **kw):
    g = f.sorteio(8)
    p = replace(PARADO, tronco=8, est=0.98, cab=(0.03, 0.02, 6), me=(-1.06, -0.30), md=(-0.62, 0.52), ce=1, cd=-1, maoe="aberta", maod="aberta", frente="d")
    f.ator("amongo", 1040 + g.uniform(-treme_, treme_), 424 + g.uniform(-treme_, treme_), 0.92, p, cara, rot=10, punho=SOME, pisca_=0, **{"aura": (VERMELHO_LUZ, 1.0), **kw})


def raio_dos_cinco(f):
    """Os 5 raios viram um só e a câmera corre com ele até o Amongo."""
    junta_, sai_, bate = f.desde(0.10), f.desde(0.85), f.desde(1.30)
    corre_ = entra(trecho(f.b, 0.85, 1.30), 1.5)
    segue = suave(trecho(f.b, 0.80, 1.45))
    empurra = trecho(f.b, 1.30, 3.0)
    f.camera(430 + 480 * segue - 130 * suave(trecho(f.b, 1.9, 3.0)), 420 - 110 * segue + 30 * suave(trecho(f.b, 1.9, 3.0)), 960 - 200 * segue + 330 * suave(trecho(f.b, 1.9, 3.0)), -4 + 6 * segue, treme=1.4 + f.bate(20, junta_, 0.5) + f.bate(24, sai_, 0.5) + f.bate(36, bate, 0.8) + 5 * empurra)
    _fundo_do_golpe(f)
    jx, jy = JUNTA
    with f.plano():
        f.luz(*ALVO, 420, BRANCO, 0.30)
        f.acende()
        _amongo_no_raio(f, 1.0 if bate < 0 else 4.0, "assustado" if bate < 0.12 or empurra > 0.62 else "furioso", boca="grito" if bate > 0.12 else None)
        hx, hy = jx + (ALVO[0] - 96 - jx) * corre_, jy + (ALVO[1] + 16 - jy) * corre_
        if sai_ > 0:
            grosso = 1 + 0.6 * suave(empurra)
            f.jato(jx, jy, hx, hy, 70 * grosso, 120 * grosso)
            for i in range(3):
                f.raio(jx, jy, hx, hy + 46 * (i - 1) * grosso, 7, semente=80 + i, galhos=4, tremor=0.12)
            f.luz(hx, hy, 230 * grosso, BRANCO, 0.95)
            f.t.mancha(elipse(hx, hy, 66 * grosso, 74 * grosso), BRANCO, 1, macio=10)
            if bate > 0:
                g = f.sorteio(5)
                for i in range(22):  # a energia se abrindo em volta dele
                    a, r = math.radians(-118 + 236 * i / 21 + g.uniform(-6, 6)), g.uniform(150, 420) * grosso
                    ex, ey = hx + r * math.cos(a) + 150, hy + r * math.sin(a) - 0.12 * r
                    f.t.traco(f"{hx + 40 * math.cos(a)},{hy + 60 * math.sin(a)} {hx + 0.42 * r * math.cos(a) + 14},{hy + 0.66 * r * math.sin(a)} {ex},{ey}", g.uniform(5, 13) * grosso, BRANCO if i % 3 else clarear(CIANO, 0.4), afina=(0.8, 0), opac=0.95)
                f.anel(hx, hy, 60 + 1300 * bate, 22 * math.exp(-bate * 3), forca=max(0, 1 - bate * 2))
        pulsos = [_heroi_mirando(f, i, 1.6 + 1.6 * empurra) for i in range(4)]
        for i in range(5):  # o DANICRAFT2000 fica na frente dos raios dos amigos
            px, py = pulsos[i] if i < 4 else _heroi_mirando(f, 4, 1.6 + 1.6 * empurra)
            c, q = clarear(ELENCO[LINHA_DE_TIRO[i][0]].cor, 0.25), sai(trecho(f.b, 0.03 * i, 0.10 + 0.03 * i), 1.5)
            if q > 0:
                e = LINHA_DE_TIRO[i][3]
                f.jato(px + 26 * e, py - 4 * e, px + (jx - px) * q, py + (jy - py) * q, 11, 26, c)
            f.luz(px, py, 70, GELO, 0.95)
        if junta_ > 0:
            _bola(f, jx, jy, (30 + 40 * passa(trecho(f.b, 0.10, 0.70), 1.4)) * (1 + 0.08 * onda(f.s * 9)))
            f.anel(jx, jy, 60 + 900 * junta_, 14 * math.exp(-junta_ * 3), forca=max(0, 1 - junta_ * 2))
            f.anel(jx, jy, 60 + 900 * max(0, sai_), 16 * math.exp(-max(0, sai_) * 3), forca=max(0, 1 - sai_ * 2) if sai_ > 0 else 0)
    f.clareia(0.55 * math.exp(-junta_ * 9) if junta_ > 0 else 0)
    f.clareia(0.75 * math.exp(-bate * 7) if bate > 0 else 0)
    f.acende()
    f.lisa((236, 250, 255), entra(trecho(f.b, 2.55, 3.0), 2))


VOAM = (("saulo", -0.80, -0.38, 0.40, 0.95, -420), ("dona_iguilda_robo", 0.62, -0.42, 0.42, 0.70, 260), ("saule", -0.44, 0.90, 0.42, 1.15, -520), ("xerife_mal", -0.95, 0.34, 0.42, 0.95, -380), ("prefeito_fake", 0.42, 0.72, 0.44, 0.95, 300))


def _herois_olhando(f):
    """Os 5 no vento da explosão; depois abaixam o braço, veem a estrelinha e pulam."""
    vento = math.exp(-f.s * 1.1)
    for i, (nome, x, chao, e, _) in enumerate(LINHA_DE_TIRO):
        j = 0.07 * i
        firme = replace(DISPARA, orelha=-34 + 12 * onda(f.d * 3.5 + i * 0.2), est=1 + 0.012 * onda(f.d * 3 + i))
        olha = replace(EM_PE, cab=(0.0, 0.0, -9), orelha=6 * onda(f.d * 0.5 + i * 0.2) - 16 * vento, me=(-0.44, 0.52), ce=-1, md=(0.52, 0.62), cd=1)
        agacha = replace(EM_PE, quadril=(0.0, 0.30), est=0.90, me=(-0.56, 0.52), ce=-1, md=(0.60, 0.48), cd=1, orelha=22)
        pulo = replace(VITORIA, quadril=(0.0, -0.16), pe=(-0.50, 0.84, 26), pd=(0.44, 0.66, 16), orelha=-28)
        p = caminho(f.d - j, (0.0, firme), (2.25, firme), (2.65, olha), (3.72, olha), (3.98, agacha), (4.22, pulo, sai), (9.0, pulo))
        sobe = 120 * math.sin(math.pi * 0.80 * trecho(f.d - j, 4.0, 4.95)) * e
        g, treme_ = f.sorteio(i + 30), 2.6 * vento
        cara = "grito" if f.b < 2.2 else "feliz" if f.b < 3.42 + j else "rindo"
        heroi(f, nome, x + g.uniform(-treme_, treme_), chao - sobe, e, p, cara, olhar=(0.05, -0.12) if 2.5 < f.b < 3.8 else None)


def viloes_voam(f):
    """O estouro final: os vilões saem voando para todo lado e o Amongo vira uma estrelinha no céu."""
    s = f.desde(0.10)
    q = 0.0 if s < 0 else (0.42 * s if s < 0.9 else 0.378 + 1.7 * (s - 0.9))  # primeiro bem devagar, depois rápido
    volta, perto = suave(trecho(f.b, 1.7, 3.2)), suave(trecho(f.b, 3.75, 4.9))
    f.camera(840 - 270 * volta - 230 * perto, 330 + 24 * volta + 70 * perto, 860 + 330 * sai(trecho(f.b, 0.1, 1.5)) + 90 * volta - 330 * perto, 4 * math.exp(-f.s * 2), treme=1.0 + f.bate(50, s, 1.1) + 8 * (1 - trecho(f.b, 0, 0.1)))
    t, (cx, cy) = f.t, ALVO
    onda_ = 90 + 1500 * sai(trecho(s, 0.0, 1.5), 1.8)
    with f.plano(0.6):
        impacto(f, VERMELHO, 42, 1.4, cx, cy)
        with t.recorte(elipse(cx, cy, onda_)):
            impacto(f, AZUL, 41, 1.9, cx, cy)
    with f.plano():
        f.luz(cx, cy, 700, BRANCO, 0.9 * math.exp(-max(0, s) * 1.1))
        f.acende()
        f.anel(cx, cy, onda_, 40 * math.exp(-max(0, s) * 1.2), forca=max(0, 1 - s * 0.62))
        for i in range(5):
            f.fumaca(cx + 130 * math.cos(i * 1.26), cy + 100 * math.sin(i * 1.26), 120, i, max(0, s) * 0.6, 0.9, c=(206, 232, 255), sobe=60)
        for i in range(3):
            f.estouro(cx, cy, 330 - 70 * i, 11 + i, (BRANCO, (170, 240, 255), (255, 214, 70)), max(0, s) * 0.62 + 0.03 * i, 0.9)
        f.acende()
        _herois_olhando(f)
        for i in range(12):  # os minis também
            g = np.random.default_rng(i + 40)
            a, v = i * 0.5236 + g.uniform(-0.2, 0.2), g.uniform(560, 900)
            d = 130 * min(1, s * 6 if s > 0 else 0) + v * q
            e = 0.44 + 0.55 * q * g.uniform(0, 1.4)
            f.mini(cx + d * math.cos(a), cy + d * math.sin(a) + 60 * e, e, CORES[i % 8], None, rot=g.uniform(-700, 700) * q + 40 * i)
        for nome, dx, dy, e0, e1, gira in VOAM:
            d = 210 * min(1, max(0, s) * 6) + 640 * q
            e = e0 + (e1 - e0) * min(1.4, q * 1.1)
            p = replace(EXPLODE, pe=None, pd=None) if nome in ("prefeito_fake", "dona_iguilda_robo") else EXPLODE
            extra = {"onda": (round(f.d * 3, 2), 60)} if nome == "dona_iguilda_robo" else {}
            if d < 1500:
                no_ar(f, nome, cx + dx * d, cy + dy * d, e, gira * q + (-30 if dx < 0 else 24), pose=p, cara="derrotado", aura=(VERMELHO_LUZ, 0.9), pisca_=0, tinta=(BRANCO, 0.7) if 0 <= s < 0.12 else None, **extra)
        # o Amongo vai embora pelo céu até virar uma estrelinha
        vai = trecho(f.d, 0.9, 3.35)
        ax, ay = cx + 30 - 6 * vai, cy + 10 - 206 * sai(vai, 1.6)
        e = 0.95 * (1 - vai) ** 1.25
        if vai < 0.985:
            pa = replace(PARADO, me=(-0.98, -0.62), md=(0.98, -0.62), ce=-1, cd=1, maoe="aberta", maod="aberta")
            no_ar(f, "amongo", ax, ay, max(0.03, e), 22 + 900 * vai ** 1.4, pose=pa, cara="derrotado", punho=SOME, aura=(GELO, 0.9), pisca_=0, tinta=(BRANCO, 0.9) if s < 0.10 else None)
        brilha = f.desde(3.36)
        if brilha > 0:
            r = 92 * math.sin(math.pi * min(1, brilha / 0.6))
            if r > 1:
                f.luz(cx + 24, cy - 196, r * 2.6, (255, 246, 200), 0.9)
                with t.em(cx + 24, cy - 196, rot=70 * brilha):
                    brilho4(t, 0, 0, r, BRANCO, 0)
                    brilho4(t, 0, 0, r * 0.45, BRANCO, 0)
        f.faiscas(cx, cy, 110, 5, max(0, s) * 0.5, 1900, tam=11, cai=120)
    f.clareia(1.0 * math.exp(-s * 4) if s > 0 else 1.0, (236, 250, 255))
    f.acende()
    f.lisa((236, 250, 255), 1 - trecho(f.b, 0.0, 0.16) if f.b < 0.16 else entra(trecho(f.b, 4.62, 5.0), 2))


FOGOS = ((0.0, 210, 190, 0), (0.5, 1080, 150, 1), (1.0, 90, 420, 2), (1.5, 1210, 380, 3), (2.0, 330, 110, 4), (2.5, 960, 90, 5), (3.0, 160, 260, 6), (3.5, 1150, 240, 7), (4.0, 420, 70, 1), (4.5, 860, 100, 2), (5.0, 80, 330, 3), (5.25, 1230, 200, 4))


def logo_volta(f):
    """O logo de novo, com os 5 comemorando na batida."""
    tempos = [f.desde(b) - 0.15 for b in (0.0, 0.5, 1.0)]
    f.viagem((640, 330, 1120), (640, 366, 1300), suave(trecho(f.b, 0.6, 5.4)), treme=0.6 + sum(f.bate(18, s, 0.6) for s in tempos))
    with f.plano(0.35):
        impacto(f, AZUL, 5, 1.6, 640, 300, a_cada=3)
    with f.plano():
        for b0, x, y, c in FOGOS:
            s = f.desde(b0)
            if 0 <= s < 1.0:
                cc = clarear(CORES[c], 0.2)
                f.luz(x, y, 150, cc, 0.8 * max(0, 1 - s * 1.6))
                f.faiscas(x, y, 46, c + int(x), s, 620, cc, tam=8, cai=220, risco=0.09)
        f.luz(640, 400, 520, CIANO, 0.5)
        f.acende()
        morro(f)
        with _lugar_do_logo(f):
            logo_vivo(f, 0.0, 0.5, 1.0, brilhos=(1.6, 3.6))
            for i, (s, x, y) in enumerate(((tempos[0], 640, 170), (tempos[1], 640, 362), (tempos[2], 1128, 206))):
                f.anel(x, y, 120 + 1500 * s, 18 * math.exp(-s * 3), forca=max(0, 1 - s * 2.0) if s > 0 else 0)
        for i, (nome, x, chao, e) in enumerate((("rafa_pro_rei", 156, 694, 0.60), ("samu_gamer", 396, 700, 0.63), ("lcjunior2", 886, 700, 0.63), ("leo", 1120, 694, 0.60), ("danicraft2000", 640, 716, 0.70))):
            b = f.d + (0.5 if i % 2 else 0.0)
            pulo = abs(math.sin(math.pi * b))
            alto = replace(VITORIA, quadril=(0.0, -0.10), pe=(-0.46, 0.86, 26), pd=(0.40, 0.70, 16), orelha=-24 * math.cos(2 * math.pi * b), me=(-0.90, -0.72) if int(b) % 2 else (-0.42, 0.44), maoe="punho")
            baixo = replace(VITORIA, quadril=(0.0, 0.20), est=0.95, orelha=20)
            f.t.mancha(elipse(x, chao - 1, 100 * e * (1 - 0.35 * pulo), 13 * e), (4, 8, 40), 0.5, macio=3)
            heroi(f, nome, x, chao - 74 * e * pulo ** 0.9, e, entre(baixo, alto, suave(pulo * 1.6)), "rindo" if int(b * 2 + i) % 4 else "feliz", amassa=0.94 + 0.10 * pulo)
        g = np.random.default_rng(12)
        for i in range(60):  # papel picado
            x, v, fase, c = g.uniform(-60, 1340), g.uniform(120, 230), g.uniform(0, 6.28), CORES[int(g.integers(8))]
            y = (g.uniform(0, 860) + v * f.s) % 860 - 70
            with f.t.em(x + 26 * math.sin(f.s * 2.2 + fase), y, rot=math.degrees(fase) + 160 * f.s, esc=(1, 0.25 + 0.75 * abs(math.cos(f.s * 5 + fase)))):
                f.t.mancha("-6,-4* 6,-4* 6,4* -6,4*", c)
    for s, forca in zip(tempos, (0.20, 0.62, 0.20)):  # só um clarão forte, porque a cena anterior já acaba em outro
        f.clareia(forca * math.exp(-s * 9) if s > 0 else 0)


# ------------------------------------------------------- cena 14: o pôr do sol
SOL_ = (640, 312)
NUVENS = ((190, 150, 1.5), (1070, 110, 1.7), (470, 86, 1.0), (930, 246, 0.9), (330, 280, 0.8), (1390, 190, 1.2), (-60, 230, 1.0))
NO_MORRO = (("rafa_pro_rei", 196, 678), ("samu_gamer", 412, 686), ("danicraft2000", 640, 690), ("lcjunior2", 866, 686), ("leo", 1084, 678))
LUZ_DO_SOL = (((206, 140, 170), 0.62),)


def _ceu_da_tarde(c):
    fundo(c, TUDO, [(66, 58, 160), (214, 96, 146), (255, 170, 108), (255, 232, 160)], -20, 500)


def _nuvem_lilas(c):
    cam = Cam([])
    for b in ((-90, 0, 66, 15), (-20, -11, 80, 22), (60, 0, 84, 16), (10, 8, 130, 11)):
        cam = cam + elipse(*b)
    m = c.m_forma(cam)
    c.pintar(m, (130, 84, 176), 0.72)
    c.pintar(m.menos(m.desloca(0, -4.4 * c.k)).desfoca(0.5 * c.k), (255, 214, 160), 0.9)


def _morro_da_tarde(c):
    c.mancha("-260,574* 160,528 420,508 640,502 860,508 1120,528 1540,574* 1540,1000* -260,1000*", (60, 34, 90), grad=("reto", 0, 502, 0, 720, [(0, (110, 58, 112)), (1, (40, 22, 74))]))
    c.traco("-260,574 160,528 420,508 640,502 860,508 1120,528 1540,574", 4.5, (255, 220, 150), afina=(1, 1))


def tarde(f, vento=1.0, larga=False):
    """O céu depois da tempestade, com as nuvens indo embora e o sol piscando."""
    t = f.t
    with f.plano(0.25):
        f.fundo("céu da tarde", _ceu_da_tarde, fino=0.6)
        f.luz(640, 330, 620, (255, 226, 150), 0.62)
        f.acende()
        g = f.s * 0.05
        with f.luzes() as q:  # raios de sol girando devagar
            m = None
            for i in range(14):
                a = i * math.pi / 7 + g
                k = q.m_forma(f"{SOL_[0]},{SOL_[1]}* {SOL_[0] + 1200 * math.cos(a - 0.09)},{SOL_[1] + 1200 * math.sin(a - 0.09)}* {SOL_[0] + 1200 * math.cos(a + 0.09)},{SOL_[1] + 1200 * math.sin(a + 0.09)}*")
                m = k if m is None else m.ou(k)
            q.pintar(m.desfoca(9 * q.k), (255, 214, 140), 0.16)
        f.acende()
        r = 116 * (1 + 0.012 * onda(f.s * 0.5))
        t.mancha(elipse(*SOL_, r), (255, 250, 214), grad=("redondo", 640, 300, 10, 118, [(0, (255, 255, 244)), (0.7, (255, 246, 190)), (1, (255, 226, 130))]))
    with f.plano(0.35):
        for i, (x, y, e) in enumerate(NUVENS):
            f.peca("nuvem lilás", _nuvem_lilas, (-240, -60, 240, 50), (x + 200 + 11 * e * f.s * vento * (1 if x > 500 else -1)) % 1700 - 200, y + 3 * onda(f.s * 0.2 + i * 0.3), e)
    with f.plano(0.5):
        f.fundo("cidade da tarde, longe", lambda c: _cidade_longe(c, 486, (196, 92, 122), 5, False, alto=1.1, x0=-200, x1=1480), caixa=(-200, 250, 1480, 580), preso=False)
    with f.plano(0.62):
        f.fundo("cidade da tarde, perto", lambda c: _cidade_longe(c, 512, (128, 54, 112), 9, True, alto=0.9, x0=-200, x1=1480), caixa=(-200, 300, 1480, 610), preso=False)


def grama(f, y0, y1, n, semente, c=(150, 84, 130), alt=(10, 24), opac=0.7, w=3.0):
    """Capim balançando com o vento."""
    g, m = np.random.default_rng(semente), None
    for _ in range(n):
        x, y, h = g.uniform(-160, 1440), g.uniform(y0, y1), g.uniform(*alt)
        v = h * (0.30 + 0.26 * math.sin(f.s * 2.6 - x * 0.008 + g.random()))
        k = f.t.m_traco(f"{x},{y} {x + v * 0.35},{y - h * 0.6} {x + v},{y - h}", w, afina=(1, 0.1))
        m = k if m is None else m.ou(k)
    f.t.pintar(m, c, opac)


def _de_costas(nome, cab, braco, c):
    b = MUTANTES[nome].b
    n = nome + "_mutante"
    with c.em(-128, -378), c.posando({"cabeca": matriz(0, cab[1], cab[0], centro=(128, 186)), "braco_e": matriz(rot=braco, centro=(116, 204)), "braco_d": matriz(rot=-braco, centro=(140, 204))}):
        mutantes.costas(c, b)
        with junta(c, "braco_e"):
            no_pulso(c, n, *PULSO[n]["costas"])


def de_costas(f, nome, x, chao, e, i, passo=None):
    """Um dos 5 visto por trás. passo: se ainda está andando para o lugar."""
    r = f.d * 0.42 + i * 0.21
    cab, braco = (round(2.2 * onda(r * 0.5 + 0.1), 1), round(1.2 * onda(r), 1)), round(2.0 * onda(r + 0.2), 1)
    y, rot = 0.0, 0.0
    if passo is not None:
        y, rot = -9 * abs(math.sin(math.pi * passo)), 3.4 * math.sin(math.pi * passo)
        braco = round(9 * math.sin(math.pi * passo), 0)
    f.t.mancha(elipse(x, chao, 98 * e, 12 * e), (30, 12, 60), 0.5, macio=4)
    q = f.t.em(x, chao + y, rot=rot, esc=(e * 1.15 * (1 - 0.006 * onda(r)), e * 1.15 * (1 + 0.012 * onda(r))))
    with q:
        f._carimbo(("costas", nome, cab, braco), partial(_de_costas, nome, cab, braco), (-150, -420, 150, 30), 1.6, LUZ_DO_SOL, ((255, 206, 130), 1.0), 1.0, ())


def por_do_sol(f):
    """Os 5 sobem o morro e param para olhar a Cidade salva."""
    f.viagem((640, 512, 860), (640, 366, 1270), suave(trecho(f.b, 0.2, 7.6)))
    tarde(f)
    with f.plano():
        f.fundo("morro da tarde", _morro_da_tarde, caixa=(-260, 480, 1540, 1000), preso=False, fino=0.8)
        grama(f, 560, 690, 80, 8)
        for i, (nome, x, chao) in enumerate(NO_MORRO):
            chega = 1.9 + 0.35 * abs(i - 2)
            u = trecho(f.d, 0.0, chega)
            de_costas(f, nome, x + (x - 640) * 0.10 * (1 - u), chao + 190 * (1 - sai(u, 1.5)), 0.74 * (1 + 0.34 * (1 - sai(u, 1.5))), i, passo=f.d * 2 + i * 0.4 if u < 1 else None)
        grama(f, 700, 740, 60, 9, (52, 26, 74), (26, 60), 1.0, 5.0)
        for i in range(6):  # passarinhos
            x, y = 260 + 60 * f.s + 34 * i + 14 * (i % 2), 196 - 7 * f.s + 12 * abs(i - 2)
            asa = 7 * onda(f.s * 2.6 + i * 0.17)
            f.t.traco(f"{x - 11},{y - asa}* {x},{y}* {x + 11},{y - asa}*", 2.6, (84, 40, 104), afina=(0.2, 0.2))
        f.poeira(22, 5, (255, 226, 160), vx=16, vy=-12, tam=3.0, opac=0.6)


ROSTOS_AO_SOL = (("rafa_pro_rei", 120), ("samu_gamer", 390), ("danicraft2000", 660), ("lcjunior2", 930), ("leo", 1200))


def rostos_ao_sol(f):
    """A luz do sol no rosto de cada um, com o vento nas orelhas."""
    f.viagem((330, 300, 760), (990, 300, 760), suave(f.u))
    with f.plano(0.3):
        f.fundo("céu do outro lado", lambda c: fundo(c, TUDO, [(58, 52, 150), (120, 80, 176), (226, 130, 160)], -20, 620), fino=0.6)
        for i, (x, y, e) in enumerate(NUVENS):
            f.peca("nuvem lilás", _nuvem_lilas, (-240, -60, 240, 50), (x + 200 - 9 * e * f.s) % 1700 - 200, y + 60, e * 1.2)
    f.luz(-40, 420, 900, (255, 190, 110), 0.40)
    f.acende()
    with f.plano():
        for i, (nome, x) in enumerate(ROSTOS_AO_SOL):
            v = onda(f.d * 0.55 + i * 0.23)
            p = replace(EM_PE, me=(-0.30, 0.90), md=(0.34, 0.90), est=1 + 0.012 * onda(f.d * 0.42 + i * 0.2), cab=(0.0, 0.006 * onda(f.d * 0.42 + i * 0.2), -4 + 2 * onda(f.d * 0.25 + i * 0.3)), orelha=16 + 9 * v)
            f.ator(nome + "_mutante", x, 640 + 10 * (i % 2), 1.02, p, "feliz" if i != 2 or f.b < 2.6 else "determinado", tom=(((255, 214, 190), 0.55),), aura=((255, 206, 130), 0.85), olhar=(0.05, -0.05))
        grama(f, 690, 760, 40, 9, (52, 26, 74), (26, 60), 1.0, 5.0)
        f.poeira(26, 5, (255, 226, 160), vx=40, vy=-14, tam=3.4, opac=0.7)


def punhos_no_sol(f):
    """Os 5 levantam o Relógio de Poder contra o sol."""
    sobe = f.desde(0.95)
    f.viagem((640, 470, 1130), (640, 372, 1290), suave(trecho(f.b, 0.6, 4.0)), treme=f.bate(6, sobe, 0.5))
    tarde(f)
    with f.plano():
        f.fundo("morro da tarde", _morro_da_tarde, caixa=(-260, 480, 1540, 1000), preso=False, fino=0.8)
        grama(f, 560, 690, 80, 8)
        pulsos = []
        for i, (nome, x, chao) in enumerate(NO_MORRO):
            u = passa((f.d - 0.7 - 0.06 * abs(i - 2)) / 0.42, 1.9) if f.d > 0.7 + 0.06 * abs(i - 2) else 0.0
            antes = replace(EM_PE, orelha=8 + 6 * onda(f.d * 0.6 + i * 0.2))
            p = entre(antes, replace(respira(VITORIA, f.d + i, 1.0), orelha=6 + 7 * onda(f.d * 0.6 + i * 0.2)), u)
            f.t.mancha(elipse(x, chao, 74, 9), (30, 12, 60), 0.5, macio=4)
            f.ator(nome + "_mutante", x, chao, 0.74, p, "feliz" if f.b < 0.8 else "rindo" if i % 2 else "determinado", tom=LUZ_DO_SOL, aura=((255, 206, 130), 1.0))
            pulsos.append(f.pulso(nome + "_mutante", x, chao, 0.74, p))
        if sobe > 0:
            for i, (px, py) in enumerate(pulsos):
                f.luz(px, py, 46 + 70 * math.exp(-sobe * 3), (226, 246, 255), 0.85)
                r = 30 * math.sin(math.pi * prende((sobe - 0.1 * i) / 0.6))
                if r > 1:
                    brilho4(f.t, px, py, r, BRANCO, 0)
        grama(f, 700, 740, 60, 9, (52, 26, 74), (26, 60), 1.0, 5.0)
        f.poeira(22, 5, (255, 226, 160), vx=16, vy=-12, tam=3.0, opac=0.6)
    f.clareia(0.30 * math.exp(-max(0, sobe) * 5) if sobe > 0 else 0, (255, 236, 190))
    f.acende()
    f.lisa(NOITE, suave(trecho(f.b, 3.25, 4.0)))


# ------------------------------------------------------- cena 15: os créditos finais
NOITE = (12, 14, 52)


def _ceu_da_noite(c):
    fundo(c, TUDO, [(10, 12, 48), (30, 44, 124), (76, 120, 214)], 0, 640)


def _estrelinhas(c):
    estrelas(c, 170, 5)


def _foto(f, chave, cena, batida, dura):
    """Uma cena do filme virando foto."""
    from .filme import Filmagem

    def faz():
        c = Tela(0, 0, 1280, 720, escala=f.t.esc * 0.36)
        n = round(batida * 60 / BPM * FPS)
        g = Filmagem(c, 1200 + n, n, round(dura * 60 / BPM * FPS), 1200 / FPS)
        cena(g)
        g.acende()
        return c
    return FUNDOS.pega(("foto", chave, round(f.t.esc, 3)), faz)


def foto(f, i, chave, cena, batida, dura, b0, x, y, rot, ate):
    """A foto entra voando, pousa torta e depois sai."""
    s, vai = f.desde(b0), f.desde(ate)
    if s < 0 or vai > 0.5:
        return
    t, q = f.t, passa(s / 0.42, 1.3)
    fora = entra(vai / 0.5, 2) if vai > 0 else 0.0
    with t.em(x - 640 * (1 - q) - 760 * fora, y + 40 * (1 - q) + 2.5 * onda(f.s * 0.3 + i * 0.3), rot=rot - 16 * (1 - q) + 0.7 * onda(f.s * 0.25 + i * 0.4), esc=0.36):
        t.mancha(ret(-660, -350, 690, 420, 20), (4, 6, 26), 0.55, macio=20)
        t.mancha(ret(-672, -392, 672, 392, 14), LINHA)
        t.mancha(ret(-664, -384, 664, 384, 10), BRANCO)
        with t.em(-640, -360):
            t.decalque(_foto(f, chave, cena, batida, dura))
        t.traco(ret(-640, -360, 640, 360, 0), 4, (60, 60, 90), afina=None, fechado=True)


def _texto_dos_creditos(txt, tam, cores, espaco, c):
    m = c.m_texto(txt, 0, 0, tam, espaco=espaco)
    c.pintar(m.engorda(tam * 0.105 * c.k), LINHA)
    c.pintar(m, cores[0], grad=("reto", 0, -tam * 0.42, 0, tam * 0.42, [(0, cores[0]), (1, cores[-1])]))


def texto(f, txt, x, y, tam, cores, b0, espaco=0.0, sobe=36.0):
    """Um nome dos créditos subindo e aparecendo."""
    u = sai(trecho(f.b, b0, b0 + 0.9), 2.4)
    if u > 0:
        larg = tam * 0.42 * len(txt) + 60
        f.peca(("crédito", txt), partial(_texto_dos_creditos, txt, tam, cores, espaco), (-larg, -tam, larg, tam), x, y + sobe * (1 - u), opac=u)


def creditos(f):
    """Os amigos caminham na Cidade de noite, e as cenas passam como fotos."""
    from . import cenas_inicio as ci
    from . import cenas_meio as cm
    t, anda_ = f.t, f.s * 118
    fecha = suave(trecho(f.b, 17.4, 19.0))  # o final, só com o logo
    f.camera(640, 360, 1280)
    with f.plano(0.2):
        f.fundo("céu da noite", _ceu_da_noite, fino=0.6)
        f.fundo("estrelinhas", _estrelinhas)
        g = np.random.default_rng(3)
        for _ in range(26):  # algumas piscam
            x, y, k = g.uniform(0, 1280), g.uniform(0, 420), g.uniform(0, 1)
            b = max(0.0, onda(f.s * 0.35 + k)) ** 6
            if b > 0.05:
                t.mancha(elipse(x, y, 3.4 * b), BRANCO, b)
        for i, (y, o) in enumerate(((150, 0.30), (210, 0.24), (268, 0.16))):  # a tempestade virou aurora
            with f.luzes() as q:
                v = [26 * onda(f.s * 0.07 + i * 0.31 + k * 0.23) for k in range(5)]
                q.pintar(q.m_traco(f"-80,{y + 60 + v[0]} 240,{y - 20 + v[1]} 620,{y + 40 + v[2]} 980,{y - 40 + v[3]} 1380,{y + 30 + v[4]}", 56 - i * 10).desfoca(24 * q.k), CIANO, o)
        f.acende()
        c = f.desde(9.4)  # uma estrela cadente
        if 0 < c < 0.8:
            x, y = 1180 - 760 * c, 60 + 220 * c
            t.traco(f"{x + 150},{y - 44} {x},{y}", 5, BRANCO, afina=(0, 0.8), opac=1 - c / 0.8)
    for vel, base, cor_, semente, luzes, alto in ((0.18, 596, (40, 52, 128), 4, False, 1.25), (0.42, 610, (26, 34, 96), 12, True, 1.0)):
        dx = -(anda_ * vel) % 1360
        for k in (dx - 1360, dx, dx + 1360):
            if k < 1280 and k + 1360 > 0:
                with t.em(k):
                    f.fundo(("cidade da noite", semente), partial(_cidade_longe, base=base, c=cor_, semente=semente, luzes=luzes, x0=0, x1=1300, alto=alto), caixa=(-10, 380, 1380, 700), preso=False)
    t.mancha("-60,604* 1340,604* 1340,790* -60,790*", (18, 22, 66), grad=("reto", 0, 604, 0, 720, [(0, (34, 44, 116)), (1, (12, 14, 46))]))
    t.traco("-60,604 1340,604", 4, CIANO, afina=(1, 1))
    for i in range(9):  # postes e riscos do chão passando
        x = (i * 176 - anda_) % 1584 - 150
        t.mancha(f"{x},690* {x + 92},690* {x + 84},700* {x - 8},700*", (52, 66, 150))
    for i in range(4):
        x = (i * 430 - anda_ * 0.8) % 1720 - 200
        t.traco(f"{x},604 {x},470", 7, (10, 12, 44), afina=(1, 1))
        t.traco(f"{x},472 {x + 14},462 {x + 40},462", 6, (10, 12, 44), afina=(1, 1))
        t.mancha(elipse(x + 44, 467, 11, 7), (255, 236, 170))
        f.luz(x + 44, 480, 110, (255, 220, 140), 0.55)
    f.acende()
    # as cenas passando
    if fecha < 1:
        FOTOS = (("família", ci.familia, 2.0, 5), ("gargalhada", ci.gargalhada, 1.6, 3), ("relógio", ci.nasce_o_relogio, 3.3, 4), ("transformação", ci.cinco_transformados, 2.9, 4), ("equipe", cm.equipe, 4.6, 5), ("minis", cm.horda, 1.6, 4),
                 ("robôs", cm.robos_atacam, 1.1, 3), ("punhos", cm.cinco_punhos, 2.7, 4.5), ("choque", choque, 2.6, 4), ("raio", raio_dos_cinco, 2.0, 3), ("sol", por_do_sol, 7.4, 8))
        lugares = ((214, 166, -5), (472, 300, 4), (226, 380, 3), (486, 150, -4))
        for i, (chave, cena, batida, dura) in enumerate(FOTOS):
            b0 = 0.8 + 1.45 * i
            x, y, rot = lugares[i % 4]
            foto(f, i, chave, cena, batida, dura, b0, x, y, rot, min(b0 + 5.0, 17.0 + 0.05 * (i % 4)))
    for i, nome in enumerate(("leo", "lcjunior2", "rafa_pro_rei", "samu_gamer", "danicraft2000")):
        x = 92 + i * 136 + (274 + 0 * i) * fecha
        u = f.s * 0.92 + i * 0.17
        t.mancha(elipse(x, 676, 48, 6), (4, 6, 26), 0.5, macio=3)
        cara = ("feliz", "normal", "feliz", "determinado", "feliz")[i] if int(f.b / 3 + i) % 3 else "rindo"
        f.ator(nome + "_mutante", x, 676 - (8 if i % 2 else 0), 0.50, anda(u, 3.0), cara, tom=(((150, 170, 236), 0.30),), aura=(CIANO, 0.45))
    if fecha < 1:  # o painel com o nome
        sai_ = 620 * entra(trecho(f.b, 17.0, 18.0), 2)
        with t.em(sai_):
            u = suave(trecho(f.b, 0.6, 1.6))
            t.mancha(ret(724, 60, 1240, 470, 26), (8, 10, 40), 0.62 * u)
            t.traco(ret(724, 60, 1240, 470, 26), 3, (92, 160, 255), afina=None, fechado=True, opac=0.55 * u)
            texto(f, "CRÉDITOS FINAIS", 982, 138, 62, ((255, 246, 170), (255, 160, 40)), 1.0)
            t.traco(f"{982 - 190 * u},192 {982 + 190 * u},192", 4, (92, 220, 255), afina=(0.1, 0.1))
            texto(f, "CRIADO POR", 982, 264, 38, ((190, 240, 255), (110, 210, 255)), 2.2, 3.0)
            texto(f, "DANICRAFT2000", 982, 346, 62, (BRANCO, (190, 214, 255)), 2.8)
    if fecha > 0:
        with t.em(0, -38 - 60 * (1 - fecha), esc=0.74, centro=(640, 262)):
            logo_vivo(f, 17.6, 18.1, 18.6, brilhos=(19.6, 22.0))
    f.lisa(NOITE, 1 - suave(trecho(f.b, 0.0, 0.8)))
