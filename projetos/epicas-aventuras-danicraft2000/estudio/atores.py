"""Atores: os bonecos da série montados em cima do esqueleto, prontos para correr, socar e pular.

Todo ator é desenhado com o chão em y = 0 e o meio do corpo em x = 0, nas medidas da folha dele.
"""
import math
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Callable

import numpy as np

from . import adultos, capangas, herois, mutantes, viloes
from .caras import CARAS
from .comum import *  # noqa: F401,F403
from .esqueleto import EM_PE, MAOS, PARADO, _meio_plano, ao_longo, braco, cotovelo, curva, membro
from .motor import matriz
from .relogio import PULSO, no_pulso


# --------------------------------------------------------------------- caras vivas
@lru_cache(4096)
def cara_viva(cara, pisca=0.0, olhar=None, boca=None, marcas=None, pupila=None):
    """Uma cara com o olho piscando, olhando para outro lado ou com outra boca."""
    c = CARAS[cara] if isinstance(cara, str) else cara
    d = {}
    if pisca > 0 and not c.fecha:
        def fecha(par):
            return tuple(max(v, v + (0.94 - v) * pisca) for v in par)
        d["cima"] = fecha(c.cima)
        if c.outro:
            d["outro"] = {k: (fecha(v) if k == "cima" else v) for k, v in {"cima": c.cima, **c.outro}.items()}
    if olhar is not None:
        d["olhar"] = olhar
    if boca:
        d["boca"] = boca
    if marcas is not None:
        d["marcas"] = marcas
    if pupila is not None:
        d["pupila"] = pupila
    return replace(c, **d) if d else c


def limpa(cara):
    """A mesma cara sem os símbolos em volta (eles atrapalham quando o boneco corre)."""
    return cara_viva(cara, marcas=())


# ------------------------------------------------------------------------ mutantes
# o pé em meia-lua da folha, com o tornozelo em (0, 0) e a ponta para a direita
PE = ("-9,.4* 9.4,.4* 20,-4.6 34,-6.6 50,-3.4 64,6.6 73.6,21.6 76.6,37 74.6,48 71,54.8~3 38,55.6 -2,56 -22,55.6~3 -25,47 -23,35 -17,21 -9.6,8")
GARRAS_PE = ("30,61* 32,42 38,35 44,42 45,61*", "43,61* 45.6,42 51.6,34 57.4,41 58,61*", "56,61* 58,40 65.6,31 71,40 72,61*")
PONTAS_PE = ((76.6, 37), (74.6, 48), (71, 55), (38, 55.6), (-22, 55.6), (-25, 47))


def _gira_orelha(texto, ang):
    """Balança a orelha da esquerda: quanto mais longe da junta, mais ela gira."""
    q = texto.split()
    juntas_ = [i for i, a in enumerate(q) if a.endswith("*")]
    i0, i1 = juntas_[0], juntas_[-1]

    def xy(tok):
        x, y = tok.rstrip("*").split("~")[0].split(",")
        return float(x), float(y)
    jx, jy = xy(q[i1])
    longe = max(math.hypot(xy(a)[0] - jx, xy(a)[1] - jy) for a in q[i0:i1 + 1])
    for i in range(i0 + 1, i1):
        x, y = xy(q[i])
        d = math.hypot(x - jx, y - jy) / longe
        a = math.radians(ang) * d ** 0.8 * min(1.0, (i - i0) / 2.5)
        c, s = math.cos(a), math.sin(a)
        fim = q[i][len(q[i].rstrip("*").split("~")[0]):]
        q[i] = f"{jx + (x - jx) * c - (y - jy) * s:.2f},{jy + (x - jx) * s + (y - jy) * c:.2f}{fim}"
    return " ".join(q)


JUNTA_D = {"_orelha_dani": (148, 42, 0.9), "_orelha_samu": (156, 44, 0.9), "_orelha_rafa": (166, 70, 0.45), "_cabelo_lc": (118, 40, 0.30), "_crista_leo": (118, 44, 0.45)}


@lru_cache(512)
def orelhas(b, ang):
    """O mesmo bicho com as orelhas (ou o cabelo, ou a crista) balançando. ang > 0: voam para trás."""
    if not ang:
        return b
    x, y, k = JUNTA_D[b.atras.__name__]

    def atras(t, bb):
        with t.em(rot=-ang * k, centro=(x, y)):
            b.atras(t, bb)
    forca = {"_orelha_rafa": 0.35, "_cabelo_lc": 0.22}.get(b.atras.__name__, 1.0)
    novo = dict(atras=atras)
    if b.orelha:
        novo["orelha"] = _gira_orelha(b.orelha, ang * forca)
        if b.por_cima:
            def por_cima(t, bb):
                with t.em(rot=ang * forca * 0.7, centro=(50, 66)):
                    b.por_cima(t, bb)
            novo["por_cima"] = por_cima
    return replace(b, **novo)


def cabeca_mutante(t, b, cara="normal", orelha=0.0, abre=1.0):
    """A cabeça da folha, com orelhas soltas e a boca abrindo mais ou menos."""
    b2 = orelhas(b, round(orelha))
    if abs(abre - 1) < 0.02:
        return mutantes.cabeca(t, b2, cara)
    r = mutantes.mapa(b2)
    x, y, e, rot = r.boca
    velho = mutantes.mapa
    mutantes.mapa = lambda bb: replace(r, boca=(x, y + 5 * (abre - 1), (e, e * abre), rot))
    try:
        mutantes.cabeca(t, b2, cara)
    finally:
        mutantes.mapa = velho


class Mutante:
    """Um dos 5 heróis mutantes: corpo fino, braços e pernas de mangueira e pés em meia-lua."""
    P, B, C = 60.0, 86.0, 150.0  # tamanho da perna, do braço e da cabeça
    QUADRIL, PESCOCO, OMBRO_E, OMBRO_D = (118, 262), (128, 185), (118, 193), (140, 191)
    ALTURA = 340

    def __init__(self, nome, bicho):
        self.nome, self.b = nome, bicho

    # ---- contas
    def _corpo(self, p):
        """Onde ficam o quadril, o pescoço e os ombros nesta pose."""
        (hx, hy), a = self.QUADRIL, math.radians(p.tronco)
        qx, qy = hx + p.quadril[0] * self.P, hy + p.quadril[1] * self.P
        c, s, ex, ey = math.cos(a), math.sin(a), 1 / math.sqrt(p.est), p.est

        def leva(x, y):
            x, y = (x - hx) * ex, (y - hy) * ey
            return qx + x * c - y * s, qy + x * s + y * c
        return (qx, qy), leva(*self.PESCOCO), leva(*self.OMBRO_E), leva(*self.OMBRO_D), (ex, ey)

    def _tornozelo(self, pe, lado):
        """O tornozelo, sem deixar o pé entrar no chão."""
        x, y, rot = pe
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        fundo = max(px * s * (1 if lado > 0 else -1) + py * c for px, py in PONTAS_PE)
        ty = min(self.QUADRIL[1] + y * self.P, 378 - fundo)
        return self.QUADRIL[0] + x * self.P, ty, rot

    # ---- pedaços
    def _perna(self, t, quadril, pe, lado, dobra, escuro):
        b, L = self.b, mutantes.L
        x, y, rot = self._tornozelo(pe, lado)
        p = curva((quadril, cotovelo(quadril, (x, y), 34, 34, -dobra), (x, y)))
        c = escurecer(b.pe or b.cor, escuro)
        ex = lado if abs(lado) > 0.15 else 0.15
        m = membro(t, p, 16.5, 18, c, L, [(PE, x, y, rot, (abs(ex), 1.0), ex < 0)], sombra=7)
        if b.pe:  # LÉO: canela amarela só embaixo
            qx, qy, ang = ao_longo(p, max(0.0, 1 - 15 / 62))
            cima = t.m_forma(_meio_plano(qx, qy, ang + 180))
            with t.recorte(t.m_traco(p, 1, None, perfil=(16.5, 18))):
                t.pintar(cima, escurecer(b.cor, escuro))
                with t.em(qx, qy, rot=ang):
                    t.traco("0,-14 1.6,0 0,14", L, afina=(1, 1))
        if b.garras:
            with t.recorte(m):
                with t.em(x, y, rot=rot, esc=(abs(ex), 1.0), espelha=ex < 0):
                    for g in GARRAS_PE:
                        mutantes._garra(t, g)
        if abs(ex) > 0.5:  # o risquinho do peito do pé
            with t.em(x, y, rot=rot, espelha=ex < 0):
                t.traco("9.4,.4 7,3.4 5.4,7.4", L, afina=(1, 0.1))

    def _braco(self, t, ombro, alvo, dobra, forma, giro, solda=None, escuro=0.0, relogio=False):
        mao = (ombro[0] + alvo[0] * self.B, ombro[1] + alvo[1] * self.B)

        def fn(tt, x, y, ang):
            no_pulso(tt, self.nome, x, y, rot=ang - 90, esc=0.80, giro=90 - ang)
        esc = 1.30 if forma == "punho" else 1.04 if forma == "aberta" else 1.18 if forma == "aponta" else 1.05
        return braco(t, ombro, mao, self.B * 0.52, self.B * 0.50, 16.4, 15, escurecer(self.b.cor, escuro), dobra, forma, giro, esc, mutantes.L, LINHA, solda, relogio=fn if relogio else None)

    # ---- tudo junto
    def _na_folha(self, p):
        """Quanto a pose da folha estica e gira, em volta do chão."""
        return matriz(rot=p.rot, esc=(1 / math.sqrt(p.est), p.est), centro=(self.QUADRIL[0], 378))

    def _pose_da_folha(self, t, p, cara, relogio, abre):
        """A pose do desenho original: mão na cintura e o rolo de papel na outra mão."""
        with t.em(-self.QUADRIL[0], -378):
            t.M = t.M @ self._na_folha(p)
            mutantes._corpo(t, self.b)
            with t.em(p.cab[0] * self.C, p.cab[1] * self.C, rot=p.cab[2], centro=self.PESCOCO):
                cabeca_mutante(t, self.b, cara, p.orelha, abre)
            if relogio:
                no_pulso(t, self.nome, *PULSO[self.nome]["frente"])

    def pinta(self, t, p=EM_PE, cara="determinado", relogio=True, abre=1.0):
        """Desenha na pose pedida. cara: nome ou Cara. abre: quanto a boca abre."""
        if p.md is None:
            return self._pose_da_folha(t, p, cara, relogio, abre)
        b, L = self.b, mutantes.L
        q, n, oe, od, (ex, ey) = self._corpo(p)
        with t.em(-self.QUADRIL[0], -378), t.em(rot=p.rot, centro=q):
            if "d" not in p.frente:
                self._braco(t, od, p.md, -p.cd, p.maod, p.gd, escuro=0.05, relogio=relogio)
            self._perna(t, (q[0] + 5, q[1] - 2), p.pd, p.ld, p.jd, 0.07)
            self._perna(t, (q[0] - 5, q[1] - 2), p.pe, p.le, p.je, 0.0)
            giro_cab = p.tronco * 0.35 + p.cab[2]
            cx, cy = n[0] + p.cab[0] * self.C, n[1] + p.cab[1] * self.C
            contorno = mutantes.SEM_ORELHA + mutantes.TESTA + mutantes.QUEIXO
            with t.em(q[0] - self.QUADRIL[0], q[1] - self.QUADRIL[1], rot=p.tronco, esc=(ex, ey), centro=self.QUADRIL):
                corpo = t.m_forma(mutantes.TRONCO)
                with t.peca(mutantes.TRONCO, b.cor, linha=L, sombra=7):
                    if b.barriga:
                        t.mancha(mutantes.BARRIGA, b.barriga)
                        t.traco(mutantes.BARRIGA.replace("152,196* ", "").replace(" 152,262*", ""), 1.5, afina=(0.6, 0.8), opac=0.9)
            with t.recorte(corpo):  # sombra da cabeça no peito
                with t.em(cx - self.PESCOCO[0], cy - self.PESCOCO[1] + 9, rot=giro_cab, centro=self.PESCOCO):
                    sombra = t.m_forma(contorno).desfoca(0.4 * t.k)
                t.pintar(sombra, (150, 128, 180), 0.55, "mult")
            solda = (corpo.engorda(-0.9 * L * t.k), oe[0], oe[1], 15)
            if "e" not in p.frente:
                m = self._braco(t, oe, p.me, -p.ce, p.maoe, p.ge, solda)
                with t.recorte(m):
                    t.pintar(sombra, (150, 128, 180), 0.55, "mult")
            with t.em(cx - self.PESCOCO[0], cy - self.PESCOCO[1], rot=giro_cab, esc=p.cesc, centro=self.PESCOCO):
                cabeca_mutante(t, b, cara, p.orelha, abre)
            if "d" in p.frente:
                self._braco(t, od, p.md, -p.cd, p.maod, p.gd, relogio=relogio)
            if "e" in p.frente:
                self._braco(t, oe, p.me, -p.ce, p.maoe, p.ge, solda)

    def pulso(self, p):
        """Onde fica o relógio nesta pose, com o chão em (0, 0)."""
        if p.md is None:
            x, y, _ = self._na_folha(p) @ (*PULSO[self.nome]["frente"][:2], 1)
            return float(x) - self.QUADRIL[0], float(y) - 378
        q, _, _, od, _ = self._corpo(p)
        mao = (od[0] + p.md[0] * self.B, od[1] + p.md[1] * self.B)
        c, s = math.cos(math.radians(p.rot)), math.sin(math.radians(p.rot))
        x, y = mao[0] - q[0], mao[1] - q[1]
        return q[0] + x * c - y * s - self.QUADRIL[0], q[1] + x * s + y * c - 378


MUTANTES = {n: Mutante(n + "_mutante", b) for n, b in (("danicraft2000", mutantes.DANI), ("samu_gamer", mutantes.SAMU), ("rafa_pro_rei", mutantes.RAFA),
                                                       ("lcjunior2", mutantes.LC), ("leo", mutantes.LEO))}


# ------------------------------------------------------------------ todos os outros
@dataclass(frozen=True)
class Roupa:
    """A manga e a calça de mangueira, para quando o braço ou a perna precisa dobrar."""
    manga: tuple
    linha_manga: tuple
    w: tuple = (36, 35)  # largura da manga no ombro e no pulso
    barra: str = "lisa"  # "lisa", "la" (canelada), "camisa" (punho branco), "ouro" (camisa e galões) ou "" (sem manga)
    pele: tuple = PELE
    dobra: tuple = PELE_LINHA
    mao: float = 1.05  # tamanho da mão
    calca: tuple = (60, 60, 80)
    linha_calca: tuple = (40, 40, 60)
    wp: tuple = (50, 50)
    pe: Callable = None  # desenha o sapato com o tornozelo em (0, 0)
    tom: tuple = None
    ombreira: Callable = None  # enfeite do ombro da esquerda, nas medidas da folha
    solda: str = ""  # corpo da mesma cor do braço: some com a linha da junta
    objeto: Callable = None  # o que a mão da direita segura, com o pulso em (0, 0)


class Fantoche:
    """Um boneco da folha com juntas: a cabeça, os braços e as pernas se mexem em volta do corpo.
    Se a pose pede a mão ou o pé num lugar certo, o braço ou a perna vira mangueira e dobra."""

    def __init__(self, corpo, cabeca, eixo, chao, quadril, pescoco, ombro, l_braco, l_perna, tam_cabeca, roupa, linha=3.0, relogio=None, espelha=False):
        self.corpo, self.cabeca, self.eixo, self.chao = corpo, cabeca, eixo, chao
        self.quadril, self.pescoco = quadril, pescoco
        self.ombros = (ombro, (2 * eixo - ombro[0], ombro[1]))
        self.B, self.P, self.C, self.r, self.linha = l_braco, l_perna, tam_cabeca, roupa, linha
        self.relogio, self.espelha = relogio, espelha
        self.ALTURA = chao - (pescoco[1] - tam_cabeca)

    def _braco(self, t, ombro, alvo, dobra, forma, giro, lado, G):
        r, L, tras = self.r, self.linha, -1 if lado == "d" and forma != "punho" else 1
        pulso = (ombro[0] + alvo[0] * self.B, ombro[1] + alvo[1] * self.B)
        p = curva((ombro, cotovelo(ombro, pulso, self.B * 0.52, self.B * 0.52, -dobra), pulso))
        x, y, ang = ao_longo(p, 1.0)
        desenho, dobras, dedao = MAOS[forma]
        if r.objeto and lado == "d":
            with t.em(x, y, rot=ang + giro):
                r.objeto(t)
        solda = None
        if r.solda:
            with t.em():
                t.M = t.M @ G
                solda = (t.m_forma(r.solda).engorda(-0.9 * L * t.k), *ombro, r.w[0] * 0.95)
        with t.em(x, y, rot=ang + giro, esc=(r.mao, r.mao * tras)):
            with t.em(2.0 if r.barra else 0.0, 0):
                with t.peca(desenho, r.pele, linha=L / r.mao, sombra=4.0):
                    for d in dobras:
                        t.traco(d, 1.9, r.dobra, afina=(1, 0.25))
                if dedao:
                    t.forma(dedao, r.pele, linha=L * 0.8 / r.mao, sombra=2.4)
        if not r.barra:
            membro(t, p, *r.w, r.manga, L, corta=True, solda=solda)
            with t.em(x, y, rot=ang):  # some com a emenda do pulso
                w = r.w[1] / 2
                t.mancha(ret(-7, -w + 1.2, 7, w - 1.2), r.manga)
                t.mancha(ret(-7, w * 0.62, 7, w - 1.2), tom_sombra(r.manga), 0.92, modo="mult")
            return
        if r.barra in ("camisa", "ouro"):
            with t.em(x, y, rot=ang):
                w = r.w[1]
                t.forma(f"-8,{-w / 2 + 2}~2 7,{-w / 2 + 2}~2 7,{w / 2 - 2}~2 -8,{w / 2 - 2}~2", (250, 248, 246), linha=2.4, sombra=3)
            p = p[:max(3, int(len(p) * 0.97))]
        m = membro(t, p, *r.w, r.manga, L, corta=True, sombra=7, tom=r.tom)
        with t.recorte(m):
            for u in ((0.93, 0.86) if r.barra == "ouro" else (0.90,)):
                xb, yb, a = ao_longo(p, u)
                with t.em(xb, yb, rot=a):
                    w = r.w[1]
                    if r.barra == "ouro":
                        t.traco(f"0,{-w / 2 - 3} 2,0 0,{w / 2 + 3}", 5.4, LINHA, afina=(1, 1))
                        t.traco(f"0,{-w / 2 - 3} 2,0 0,{w / 2 + 3}", 3.4, viloes.OURO, afina=(1, 1))
                    else:
                        t.traco(f"0,{-w / 2 - 3} 2,0 0,{w / 2 + 3}", 2.0, r.linha_manga, afina=(1, 1))
                    if r.barra == "la":
                        for i in range(6):
                            v = -w / 2 + (i + 0.5) * w / 6
                            t.traco(f"3,{v} 14,{v}", 1.5, r.linha_manga, afina=(0.6, 0.6), opac=0.8)
        if r.ombreira:
            o = self.ombros[lado == "d"]
            with t.em():
                t.M = t.M @ G
                with t.em(rot=6 * (1 if lado == "d" else -1), centro=o), t.em(centro=(self.eixo, 0), espelha=lado == "d"):
                    r.ombreira(t)
        if self.relogio and lado == "d":
            no_pulso(t, self.relogio, x, y, rot=ang - 90, esc=PULSO[self.relogio]["frente"][3], giro=90 - ang, comum=(t.pose or {}).get("comum", False))

    def _perna(self, t, quadril, pe, dobra, lado, escuro):
        r, L = self.r, self.linha
        rot = pe[2]
        fundo = max(px * math.sin(math.radians(rot)) + 31 * math.cos(math.radians(rot)) for px in (-24, 75))
        x, y = self.quadril[0] + pe[0] * self.P, min(self.quadril[1] + pe[1] * self.P, self.chao + 1 - fundo)
        with t.em(x, y, rot=rot * (1 if lado > 0 else -1), espelha=lado < 0):
            r.pe(t)
        p = curva((quadril, cotovelo(quadril, (x, y), self.P * 0.52, self.P * 0.52, -dobra), (x, y)))
        c = escurecer(r.calca, escuro)
        m = membro(t, p, *r.wp, c, L, corta=True, sombra=8)
        with t.recorte(m):
            xb, yb, a = ao_longo(p, 0.92)
            with t.em(xb, yb, rot=a):
                t.traco(f"0,{-r.wp[1] / 2 - 3} 2,0 0,{r.wp[1] / 2 + 3}", 2.2, r.linha_calca, afina=(1, 1))

    def _corpo_em(self, p):
        """Onde fica o quadril e a matriz que inclina e estica o corpo nesta pose."""
        hx, hy = self.quadril
        q = hx + p.quadril[0] * self.P, hy + p.quadril[1] * self.P
        return q, matriz(q[0] - hx, q[1] - hy, p.tronco, (1 / math.sqrt(p.est), p.est), (hx, hy))

    def pulso(self, p):
        """Onde fica o relógio nesta pose, com o chão em (0, 0)."""
        q, G = self._corpo_em(p)
        o = G @ (*self.ombros[1], 1)
        if p.md is not None:
            x, y = o[0] + p.md[0] * self.B, o[1] + p.md[1] * self.B
        else:
            a, (x0, y0) = math.radians(p.tronco * 0.6 + p.gd), PULSO[self.relogio]["frente"][:2]
            dx, dy = x0 - self.ombros[1][0], y0 - self.ombros[1][1]
            x, y = o[0] + dx * math.cos(a) - dy * math.sin(a), o[1] + dx * math.sin(a) + dy * math.cos(a)
        v = matriz(rot=p.rot, centro=q) @ (x, y, 1)
        return float(v[0]) - self.eixo, float(v[1]) - self.chao

    def pinta(self, t, p=PARADO, cara="feliz", **extra):
        """Desenha na pose pedida, com o chão em y = 0. extra: outros pedaços da pose (pes, onda, pontas...)."""
        hx, hy = self.quadril
        q, G = self._corpo_em(p)
        inv = np.linalg.inv(G)

        def leva(x, y):
            v = G @ (x, y, 1)
            return float(v[0]), float(v[1])
        # as pernas da folha ficam no chão e acompanham o quadril
        kx, ky = (q[0] - hx) / (self.chao - hy), (self.chao - q[1]) / (self.chao - hy)
        pose = {**extra, "pernas": SOME if p.pe is not None else inv @ np.array([[1, -kx, kx * self.chao], [0, ky, self.chao * (1 - ky)], [0, 0, 1]])}
        n = leva(*self.pescoco)
        nx, ny = n[0] + p.cab[0] * self.C, n[1] + p.cab[1] * self.C
        pose["cabeca"] = inv @ matriz(nx - self.pescoco[0], ny - self.pescoco[1], p.tronco * 0.35 + p.cab[2], p.cesc, self.pescoco)
        ombros = [leva(*o) for o in self.ombros]
        for nome, o, o2, alvo, giro in (("braco_e", self.ombros[0], ombros[0], p.me, p.ge), ("braco_d", self.ombros[1], ombros[1], p.md, p.gd)):
            pose[nome] = SOME if alvo is not None else inv @ matriz(o2[0] - o[0], o2[1] - o[1], p.tronco * 0.6 + giro, 1.0, o)

        def bracos(quais):
            for letra, o, alvo, dobra, forma, giro in (("d", ombros[1], p.md, p.cd, p.maod, p.gd), ("e", ombros[0], p.me, p.ce, p.maoe, p.ge)):
                if alvo is None:
                    continue
                onde = letra if letra in p.frente else letra.upper() if letra.upper() in p.frente else ""
                if onde == quais or (quais == "meio" and not onde):
                    with t.posando(extra):
                        self._braco(t, o, alvo, dobra, forma, giro, letra, G)
        with t.em(-self.eixo, -self.chao), t.em(rot=p.rot, centro=q), t.em(centro=(self.eixo, 0), espelha=self.espelha):
            for a in "DE":
                bracos(a)
            if p.pe is not None:
                self._perna(t, (q[0] + self.r.wp[0] * 0.42, q[1] - 6), p.pd, p.jd, p.ld, 0.10)
                self._perna(t, (q[0] - self.r.wp[0] * 0.42, q[1] - 6), p.pe, p.je, p.le, 0.0)
            M = t.M
            t.M = M @ G
            with t.posando(pose):
                self.corpo(t)
                if self.relogio and p.md is None:
                    with junta(t, "braco_d"):
                        no_pulso(t, self.relogio, *PULSO[self.relogio]["frente"], comum=extra.get("comum", False))
            t.M = M
            bracos("meio")
            t.M = M @ G
            with t.posando(pose), junta(t, "cabeca"):
                self.cabeca(t, cara)
            t.M = M
            for a in "de":
                bracos(a)


def _tenis(**kw):
    return lambda t: tenis(t, 0, 0, 1, **kw)


def _sapato(c, **kw):
    return lambda t: sapato(t, 0, 0, 1, c, **kw)


def _segura_martelo(t):
    """O martelo do prefeito, em pé dentro do punho fechado."""
    with t.em(28, 26, rot=90, esc=1.75):
        viloes._martelo(t)


BARRIGA_PREF = "343,214 424,226 494,280 538,352 548,420 532,494 486,560 420,602 343,614 266,602 196,556 152,492 138,420 148,346 194,274 262,226"


def _cabeca_crianca(t, cara):
    with t.em(centro=(357, 424), esc=1.24):
        herois.dani_cabeca(t, cara, barba=False)


H, A, V = herois, adultos, viloes
ATORES = {
    "crianca": Fantoche(H._dani_corpo, _cabeca_crianca, 349.5, 705, (349.5, 580), (353, 424), (294, 430), 112, 94, 230,
                        Roupa(H.ROXO, H.ROXO_L, (36, 35), "la", mao=1.06, calca=H.JEANS, linha_calca=H.JEANS_L, wp=(50, 48), pe=_tenis())),
    "danicraft2000": Fantoche(H._dani_corpo, H.dani_cabeca, 349.5, 705, (349.5, 580), (353, 424), (294, 430), 112, 94, 200,
                              Roupa(H.ROXO, H.ROXO_L, (36, 35), "la", mao=1.06, calca=H.JEANS, linha_calca=H.JEANS_L, wp=(50, 48), pe=_tenis()), relogio="danicraft2000"),
    "samu_gamer": Fantoche(H._samu_corpo, lambda t, c: H.samu_cabeca(t, c, pontas=False), 151, 705, (151, 588), (151, 446), (96, 456), 100, 116, 210,
                           Roupa(H.BR, H.BR_L, (34, 33), "lisa", mao=1.0), relogio="samu_gamer"),
    "rafa_pro_rei": Fantoche(H._rafa_corpo, H.rafa_cabeca, 569.5, 689, (569.5, 566), (569.5, 404), (508, 418), 112, 118, 210,
                             Roupa(H.MAG, H.MAG_L, (36, 34), "lisa", mao=1.05), relogio="rafa_pro_rei"),
    "lcjunior2": Fantoche(H._lc_corpo, lambda t, c: H.lc_cabeca(t, c, cabelo=False), 818, 691, (818, 586), (818, 512), (774, 512), 90, 100, 200,
                          Roupa(H.VERDE, H.VERDE_L, (32, 30), "la", mao=0.92), relogio="lcjunior2"),
    "leo": Fantoche(H._leo_corpo, H.leo_cabeca, 1124, 689, (1124, 586), (1124, 512), (1080, 514), 90, 100, 200,
                    Roupa(H.CINZA, H.CINZA_L, (32, 30), "la", H.PELE_ESCURA, H.PELE_ESCURA_LINHA, mao=0.92), relogio="leo"),
    "pai_de_danicraft2000": Fantoche(A._pai_corpo, A.pai_cabeca, 371.6, 707, (371.6, 556), (371.6, 352), (299, 366), 150, 146, 300,
                                     Roupa(A.LIMA, A.LIMA_L, (46, 45), "la", mao=1.36, tom=A.TOM_LIMA)),
    "mae_de_danicraft2000": Fantoche(A._mae_corpo, lambda t, c: A.mae_cabeca(t, c, cabelo=False), 931, 713, (931, 540), (931, 338), (858, 352), 146, 150, 300,
                                     Roupa(A.ROSA, A.ROSA_L, (43, 43), "lisa", mao=1.24)),
    "chalao": Fantoche(A._chalao_corpo, A.chalao_cabeca, 173, 441, (173, 318), (173, 178), (92, 200), 116, 92, 180,
                       Roupa(A.VD, A.VD_L, (44, 46), "ouro", A.PE, mao=1.16, calca=A.AZ, linha_calca=A.AZ_L, wp=(66, 58), pe=_sapato(A.COURO, linha=3.0), ombreira=A._dragona)),
    "xerife_mal": Fantoche(V._xerife_corpo, V.xerife_cabeca, 769, 715, (764, 578), (769, 404), (714, 426), 128, 104, 240,
                           Roupa(V.MAR, V.MAR_L, (42, 45), "lisa", mao=1.16, calca=V.MAR, linha_calca=V.MAR_L, wp=(48, 48), pe=_sapato(V.CINZA_SAPATO, esc=1.08, linha=3.0))),
    "prefeito_fake": Fantoche(V._prefeito_corpo, V.prefeito_cabeca, 343, 712, (343, 590), (350, 250), (222, 262), 190, 70, 260,
                              Roupa(PELE, PELE_LINHA, (62, 46), "", mao=1.75, solda=BARRIGA_PREF, objeto=_segura_martelo), linha=3.6),
    "saulo": Fantoche(lambda t: V._agente_corpo(t, V.GRAV_SAULO), lambda t, c: V._agente_cabeca(t, V.ROSTO_SAULO, c), 352, 605, (352, 462), (352, 270), (301, 290), 126, 112, 240,
                      Roupa(V.PRETO, V.PRETO_L, (38, 44), "camisa", mao=1.10, calca=V.PRETO, linha_calca=V.PRETO_L, wp=(46, 48), pe=_sapato(V.SAPATO_AG, esc=0.98, linha=3.0))),
    "saule": Fantoche(lambda t: V._agente_corpo(t, V.GRAV_SAULE), lambda t, c: V._agente_cabeca(t, V.ROSTO_SAULE, c), 352, 605, (352, 462), (352, 270), (301, 290), 126, 112, 240,
                      Roupa(V.PRETO, V.PRETO_L, (38, 44), "camisa", mao=1.10, calca=V.PRETO, linha_calca=V.PRETO_L, wp=(46, 48), pe=_sapato(V.SAPATO_AG, esc=0.98, linha=3.0)), espelha=True),
    "amongo": Fantoche(V._amongo_corpo, V.amongo_cabeca, 388, 623, (388, 560), (395, 460), (312, 474), 118, 60, 130,
                       Roupa(V.LARANJA, V.LARANJA_L, (36, 32), "", V.LARANJA, V.LARANJA_L, mao=1.55, solda=V.CORPO_AMONGO), linha=3.4),
    "dona_iguilda_robo": Fantoche(V._robo_corpo, V.iguilda_robo_cabeca, 708, 613, (708, 470), (708, 290), (660, 316), 96, 110, 260, Roupa(V.GENTE.pelo, V.GENTE.pelo_l, (18, 15), "", V.GENTE.pelo, V.GENTE.pelo_l)),
}
ATORES |= {f"{n}_mutante": m for n, m in MUTANTES.items()}


class Peca:
    """Os capangas: minis e robôs do mal. As juntas deles vêm prontas em graus e distâncias."""

    def __init__(self, desenho, juntas, altura):
        self.desenho, self.juntas, self.ALTURA = desenho, juntas, altura

    def pinta(self, t, mexe=None, pes=(0, 0), **kw):
        """mexe: {junta: (giro, x, y)}. pes: quanto cada pezinho sobe."""
        with t.posando({"pes": pes, **{n: matriz(x, y, g, centro=self.juntas[n]) for n, (g, x, y) in (mexe or {}).items()}}):
            self.desenho(t, **kw)


MINI = Peca(capangas.mini, {"braco_e": (-20, -44), "braco_d": (44, -58)}, 140)
ROBO = Peca(capangas.robo, {"braco_e": (-96, -224), "braco_d": (96, -224), "perna_e": (-40, -104), "perna_d": (40, -104), "cabeca": (0, -250)}, 386)
