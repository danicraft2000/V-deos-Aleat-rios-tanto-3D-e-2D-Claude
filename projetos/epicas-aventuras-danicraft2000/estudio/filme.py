"""Filmagem: a câmera, as camadas, os atores e as luzes de cada imagem do filme.

Como no anime, os atores ganham um desenho novo a cada duas imagens (15 por segundo). A câmera, os
raios e as luzes se mexem nas 30. Os tempos das cenas são contados em batidas da música.
"""
import math
from collections import OrderedDict
from contextlib import contextmanager

import numpy as np

from .atores import ATORES, MINI, ROBO, cara_viva
from .comum import *  # noqa: F401,F403
from .efeitos import CIANO, _quebrado, riscos, tempestade
from .esqueleto import PARADO, prende
from .modelos import AUMENTO
from .motor import Mascara, Tela, _lib

FPS, LARG, ALT = 30, 1920, 1080
BPM, FASE = 84.02, 0.024
FOLGA = 40
BRANCO = (255, 255, 255)
GELO = (240, 253, 255)


# ------------------------------------------------------------- gaveta de desenhos
class Gaveta:
    """Guarda os últimos desenhos prontos, para não pintar a mesma coisa duas vezes."""

    def __init__(self, limite):
        self.limite, self.usado, self.itens = limite, 0, OrderedDict()

    def pega(self, chave, faz):
        if chave in self.itens:
            self.itens.move_to_end(chave)
            return self.itens[chave]
        v = faz()
        self.itens[chave] = v
        self.usado += v.W * v.H
        while self.usado > self.limite and len(self.itens) > 1:
            _, velho = self.itens.popitem(last=False)
            self.usado -= velho.W * velho.H
        return v


FUNDOS = Gaveta(60e6)  # em pixels: 60 milhões são uns 960 MB
BONECOS = Gaveta(20e6)


def degrau(k, passo=1.12):
    """Arredonda o tamanho para cima, para a câmera poder andar sem repintar o desenho toda hora."""
    return passo ** math.ceil(math.log(max(k, 1e-3), passo) - 1e-6)


def pisca(tempo, semente=0):
    """Quanto o olho está fechado agora (de 0 a 1). Cada um pisca na sua hora."""
    g = np.random.default_rng(semente + 77)
    t = g.uniform(0.3, 1.6)
    while t < tempo + 1:
        if 0 <= tempo - t < 0.27:
            return (0.55, 1.0, 1.0, 0.45)[min(3, int((tempo - t) * 15))]
        t += g.uniform(1.5, 3.4) if g.random() > 0.2 else 0.36
    return 0.0


class Filmagem:
    """Tudo o que uma cena precisa para se desenhar numa imagem do filme.

    b, s: batidas e segundos desde o começo da tomada. u: quanto da tomada já passou (0 a 1).
    d, ds: os mesmos tempos, só que parados de duas em duas imagens (o tempo dos atores)."""

    def __init__(self, t, n, j, total, t0):
        self.t, self.n, self.j, self.total = t, n, j, total
        self.s = n / FPS - t0
        self.b = self.s * BPM / 60
        self.u = j / max(1, total - 1)
        self.ds = max(0.0, self.s - (j % 2) / FPS)
        self.d = self.ds * BPM / 60
        self.dn = n - j % 2
        self.B = (n / FPS - FASE) * BPM / 60  # a batida contada desde o começo da música
        self.dura = total / FPS * BPM / 60  # quantas batidas a tomada tem
        self.base = t.M.copy()
        self.cam = (640.0, 360.0, 1280.0, 0.0)
        self._luz = None
        self._acesa = False

    # ------------------------------------------------------------------- câmera
    def camera(self, x=640.0, y=360.0, larg=1280.0, giro=0.0, treme=0.0):
        """Aponta a câmera: o meio da imagem fica em (x, y) e aparecem 'larg' unidades de largura."""
        if treme:
            g = np.random.default_rng(self.n * 7 + 1)
            q = treme * larg / 1280
            x, y, giro = x + g.uniform(-q, q), y + g.uniform(-q, q), giro + g.uniform(-1, 1) * treme * 0.035
        self.cam = (x, y, larg, giro)

    def viagem(self, de, ate, u, treme=0.0, giro=(0.0, 0.0)):
        """Leva a câmera de um enquadramento até outro."""
        x, y, w = (a + (b - a) * u for a, b in zip(de, ate))
        self.camera(x, y, w, giro[0] + (giro[1] - giro[0]) * u, treme)

    def desde(self, b0):
        """Segundos desde a batida b0 desta tomada (negativo: ainda não chegou)."""
        return (self.b - b0) * 60 / BPM

    @contextmanager
    def vidro(self):
        """Desenha direto na imagem, sem a câmera (letreiros, clarões)."""
        velho, self.t.M = self.t.M, self.base
        try:
            yield self.t
        finally:
            self.t.M = velho

    @contextmanager
    def plano(self, prof=1.0, dx=0.0, dy=0.0):
        """Desenha numa camada. prof menor que 1 fica longe e mexe pouco; maior que 1 fica perto e mexe muito."""
        x, y, larg, giro = self.cam
        z = 1 + (1280 / larg - 1) * prof
        cx, cy = 640 + (x - 640) * prof - dx, 360 + (y - 360) * prof - dy
        c, s = math.cos(math.radians(giro)) * z, math.sin(math.radians(giro)) * z
        velho = self.t.M
        self.t.M = self.base @ np.array([[c, -s, 640 - c * cx + s * cy], [s, c, 360 - s * cx - c * cy], [0, 0, 1]])
        try:
            yield self.t
        finally:
            self.t.M = velho

    # -------------------------------------------------------------------- fundos
    def fundo(self, chave, faz, caixa=(-FOLGA, -FOLGA, 1280 + FOLGA, 720 + FOLGA), opac=1.0, modo="normal", preso=True, fino=1.0, maximo=3.4):
        """Cola um cenário pronto. Ele é pintado uma vez só, no tamanho que a câmera precisa.
        fino menor que 1 economiza tempo no que já é borrado."""
        k = min(maximo, degrau(self.t.k * fino, 1.25))

        def pinta():
            c = Tela(*caixa, escala=k)
            faz(c)
            return c
        f = FUNDOS.pega((chave, round(k, 4), caixa), pinta)
        self.t.decalque(f, opac, modo, preso, rapido=fino < 0.8)
        return f

    def lisa(self, c, opac=1.0, modo="normal"):
        """Pinta a imagem inteira de uma cor (ou mistura com o que já tem)."""
        if opac > 0.004:
            with self.vidro() as t:
                t.mancha("-10,-10* 1290,-10* 1290,730* -10,730*", c, opac, modo=modo)

    # -------------------------------------------------------------------- atores
    def visto(self):
        """O pedaço do mundo que aparece na câmera, nas medidas de agora: (esquerda, cima, direita, baixo)."""
        inv = np.linalg.inv(np.vstack([self.t.M, (0, 0, 1)]))
        cantos = np.array([inv @ (px, py, 1) for px in (0, self.t.W) for py in (0, self.t.H)])[:, :2]
        return (*cantos.min(0), *cantos.max(0))

    def _vista(self, x0, y0, x1, y1, passo=40):
        """O pedaço da caixa que aparece na câmera, nas medidas de agora."""
        a, b, c, d = self.visto()
        a, b, c, d = a - 14, b - 14, c + 14, d + 14
        a, b = math.floor(max(x0, a) / passo) * passo, math.floor(max(y0, b) / passo) * passo
        c, d = math.ceil(min(x1, c) / passo) * passo, math.ceil(min(y1, d) / passo) * passo
        return (a, b, c, d) if c > a and d > b else None

    def _carimbo(self, chave, faz, caixa, contorno, tom, aura, opac, rastro, tinta=None):
        """Pinta um boneco numa folha só dele (ou pega da gaveta) e cola na cena, com brilho em volta."""
        t = self.t
        vista = self._vista(*caixa)
        if not vista:
            return
        k = degrau(t.k)
        passo = 40 if vista[2] - vista[0] < 700 else 80

        def pinta():
            c = Tela(*vista, escala=k)
            faz(c)
            if contorno:
                c.contorno_geral(contorno)
            return c
        chave = (chave, round(k, 4), vista, contorno)
        folha = BONECOS.pega(chave, pinta)
        if tom or tinta:
            def ilumina():
                c = folha.copia()
                m = c.silhueta()
                for cor_, forca in tom or ():
                    c.pintar(m, cor_, forca, "mult")
                if tinta:
                    c.pintar(m, tinta[0], tinta[1])
                return c
            chapa = BONECOS.pega((chave, tom, tinta), ilumina)
        else:
            chapa = folha
        if aura:
            def brilho():
                f = 4
                peq = Tela(*vista, escala=k / f)
                red = Tela.__new__(Tela)
                red.t = _lib.tela_reduz(folha.t, f)
                m = Mascara(_lib.masc_de_tela(red.t))
                q = peq.k * max(1.0, passo / 40)
                e = 1 / (t.k / self.base[0, 0]) ** 0.75  # o brilho não cresce tanto quanto o boneco
                peq.pintar(m.engorda(11 * e * q).desfoca(13 * e * q), aura[0], 0.95)
                peq.pintar(m.engorda(4.0 * e * q).desfoca(1.6 * e * q), GELO if len(aura) < 3 else aura[2], 0.95)
                return peq
            b = BONECOS.pega((chave, "aura", aura[0]), brilho)
            t.decalque(b, aura[1] * opac, rapido=True)
        for (dx, dy), o in rastro:
            with t.em(dx, dy):
                t.decalque(chapa, o * opac, rapido=True)
        t.decalque(chapa, opac)

    def ator(self, nome, x, chao, e, pose=PARADO, cara="determinado", rot=0.0, espelha=False, tom=None, aura=None, sombra=0.0, opac=1.0, rastro=(), marcas=(),
             pisca_=True, olhar=None, boca=None, pupila=None, abre=1.0, amassa=1.0, contorno=True, tinta=None, **extra):
        """Põe alguém na cena, na escala da série: o meio do corpo em x e o chão em 'chao'.
        tom: ((cor, força), ...) da luz do lugar. tinta: (cor, força) por cima de tudo (vira uma sombra de luz).
        aura: (cor, força). rastro: (((dx, dy), força), ...).
        amassa: menor que 1 achata e alarga; maior que 1 estica."""
        t = self.t
        f = e * AUMENTO.get(nome, 1.0)
        a = ATORES[nome]
        fecha = pisca(self.dn / FPS % 40, hash_(nome)) if pisca_ is True else float(pisca_)
        c = cara_viva(cara, fecha, olhar, boca, marcas, pupila)
        if sombra:
            t.mancha(elipse(x, chao - 1, a.ALTURA * f * 0.27, a.ALTURA * f * 0.04), (20, 12, 50), 0.42 * sombra, macio=3)
        r = a.ALTURA * 0.72 + getattr(a, "B", 60) * 1.25
        caixa = (-r, -a.ALTURA - r * 0.45, r, r * 0.30)
        if nome.endswith("_mutante"):
            extra["abre"] = abre
        chave = (nome, pose, c, tuple(sorted(extra.items())))
        with t.em(x, chao, rot=rot, esc=(f / math.sqrt(amassa), f * math.sqrt(amassa)), espelha=espelha):
            self._carimbo(chave, lambda q: a.pinta(q, pose, c, **extra), caixa, 1.6 / max(0.5, f) if contorno is True else contorno, tom, aura, opac,
                          tuple((((-dx if espelha else dx) / f, dy / f), o) for (dx, dy), o in rastro), tinta)

    def pulso(self, nome, x, chao, e, pose, rot=0.0, espelha=False, amassa=1.0):
        """Onde está o relógio de alguém que foi posto na cena com estas mesmas medidas."""
        f = e * AUMENTO.get(nome, 1.0)
        px, py = ATORES[nome].pulso(pose)
        px, py = (-px if espelha else px) * f / math.sqrt(amassa), py * f * math.sqrt(amassa)
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        return x + px * c - py * s, chao + px * s + py * c

    def mini(self, x, chao, e, cor_, u=None, rot=0.0, espelha=False, tom=None, aura=None, opac=1.0, bracos=1.0, tinta=None):
        """Um mini. u: passadas que já deu (None = parado)."""
        g = 0.0 if u is None else math.sin(2 * math.pi * u)
        g = round(g * 6) / 6
        pes = (0, 0) if u is None else (round(17 * max(0, g), 1), round(17 * max(0, -g), 1))
        mexe = {"braco_e": (round(24 * g * bracos), 0, 0), "braco_d": (round(-34 * g * bracos), 0, 0)}
        chave = ("mini", cor_, pes, g * bracos)
        with self.t.em(x, chao, rot=rot + g * 5, esc=e, espelha=espelha):
            self._carimbo(chave, lambda q: MINI.pinta(q, mexe, pes, cor=cor_), (-80, -160, 90, 20), 1.0, tom, aura, opac, (), tinta)

    def robo(self, x, chao, e, mexe=None, rot=0.0, espelha=False, tom=None, aura=None, opac=1.0, tinta=None):
        """Um robô do mal. mexe: {junta: (giro, x, y)}."""
        mexe = {k: tuple(round(v, 1) for v in g) for k, g in (mexe or {}).items()}
        chave = ("robo", tuple(sorted(mexe.items())))
        with self.t.em(x, chao, rot=rot, esc=e, espelha=espelha):
            self._carimbo(chave, lambda q: ROBO.pinta(q, mexe), (-300, -520, 300, 40), 1.2, tom, aura, opac, (), tinta)

    def peca(self, chave, faz, caixa, x=0.0, y=0.0, e=1.0, rot=0.0, contorno=0, tom=None, aura=None, opac=1.0, espelha=False, tinta=None):
        """Qualquer outro desenho guardado na gaveta."""
        with self.t.em(x, y, rot=rot, esc=e, espelha=espelha):
            self._carimbo(chave, faz, caixa, contorno, tom, aura, opac, (), tinta)

    # --------------------------------------------------------------------- luzes
    @contextmanager
    def luzes(self):
        """Folha das luzes: metade do tamanho, somada na imagem quando a camada é acesa."""
        if self._luz is None:
            self._luz = Tela(0, 0, 1280, 720, escala=self.t.esc / 3)
        q = self._luz
        q.M = self.t.M / 3
        self._acesa = True
        yield q

    def acende(self, opac=1.0):
        """Joga as luzes na imagem. O que for desenhado depois fica na frente delas."""
        if self._acesa:
            velho, self.t.M = self.t.M, self.base
            self.t.decalque(self._luz, opac, "tela", preso=True, rapido=True)
            self.t.M = velho
            self._luz.limpar()
            self._acesa = False

    def luz(self, x, y, r, c=CIANO, forca=0.8, ry=None):
        """Clarão redondo, que some para fora."""
        with self.luzes() as q:
            if ry and ry != r:
                with q.em(x, y, esc=(1, ry / r)):
                    q.pintar(q.m_forma(elipse(0, 0, r)), c, forca, grad=("redondo", 0, 0, 0, r, [(0, alfa(c, 1)), (0.35, alfa(c, 0.5)), (1, alfa(c, 0))]))
            else:
                q.pintar(q.m_forma(elipse(x, y, r)), c, forca, grad=("redondo", x, y, 0, r, [(0, alfa(c, 1)), (0.35, alfa(c, 0.5)), (1, alfa(c, 0))]))

    def clareia(self, forca, c=(170, 226, 255)):
        """Clarão na imagem inteira, como o de um relâmpago."""
        if forca > 0.01:
            with self.vidro(), self.luzes() as q:
                q.mancha("-10,-10* 1290,-10* 1290,730* -10,730*", c, min(1.0, forca))

    def relampago(self, b0, x0, y0, x1, y1, w=9.0, dura=0.42, clarao=0.22, **kw):
        """Um relâmpago que cai na batida b0: desce num instante, pisca e some. Devolve a força dele agora."""
        s = self.desde(b0)
        if not 0 <= s < dura:
            return 0.0
        q = 1.0 if s < 0.10 else (1 - (s - 0.10) / (dura - 0.10)) * (0.45 if int(s * FPS) % 4 == 3 else 1.0)
        self.raio(x0, y0, x1, y1, w, brilho=q, ate=min(1.0, 0.45 + s / 0.06), **kw)
        self.clareia(clarao * q)
        return q

    def feixe(self, x, y0, y1, w0, w1, c=CIANO, brilho=1.0):
        """Coluna de energia tremendo: y0 é a base (largura w0) e y1 é o topo (largura w1)."""
        if brilho <= 0.02:
            return
        r = np.random.default_rng(self.n // 2 * 17 + 3)
        w0, w1 = w0 * r.uniform(0.90, 1.12), w1 * r.uniform(0.92, 1.10)

        def cam(k):
            return f"{x - w0 * k},{y0}* {x + w0 * k},{y0}* {x + w1 * k},{y1}* {x - w1 * k},{y1}*"
        larg, t = (w0 + w1) / 2, self.t
        with self.luzes() as q:
            q.pintar(q.m_forma(cam(2.2)).desfoca(larg * 1.1 * q.k), c, 0.75 * brilho)
            q.pintar(q.m_forma(cam(1.1)).desfoca(larg * 0.25 * q.k), c, 0.9 * brilho)
        t.pintar(t.m_forma(cam(1)).desfoca(larg * 0.12 * t.k), c, 0.85 * brilho)
        t.pintar(t.m_forma(cam(0.55)).desfoca(larg * 0.10 * t.k), BRANCO, 0.96 * brilho)

    def raio(self, x0, y0, x1, y1, w=9.0, c=CIANO, semente=1, galhos=4, tremor=0.16, brilho=1.0, vivo=True, ate=1.0, miolo=GELO):
        """Relâmpago que muda de forma a cada dois quadros. ate: quanto dele já desceu (0 a 1)."""
        if brilho <= 0.02 or ate <= 0.02:
            return
        r = np.random.default_rng(semente * 1000 + (self.n // 2 if vivo else 0))
        p = _quebrado((x0, y0), (x1, y1), tremor, r)
        ang, comp = math.atan2(y1 - y0, x1 - x0), math.hypot(x1 - x0, y1 - y0)
        linhas = [(p, w)]
        for g in range(galhos):
            i = int(r.uniform(0.12, 0.82) * len(p))
            a, k = ang + (1 if g % 2 else -1) * r.uniform(0.40, 0.95), comp * r.uniform(0.12, 0.30)
            if i / len(p) < ate:
                linhas.append((_quebrado(p[i], (p[i][0] + math.cos(a) * k, p[i][1] + math.sin(a) * k), tremor, r, 4), w * 0.5))
        if ate < 1:
            linhas[0] = (p[:max(2, int(len(p) * ate))], w)
        textos = [(" ".join(f"{x:.1f},{y:.1f}*" for x, y in q), ww) for q, ww in linhas]
        with self.luzes() as q:
            largo = fino = None
            for cam, ww in textos:
                a, b = q.m_traco(cam, ww * 4.6, afina=(0.9, 0.2)), q.m_traco(cam, ww * 1.9, afina=(0.9, 0.1))
                largo, fino = (a, b) if largo is None else (largo.ou(a), fino.ou(b))
            q.pintar(largo.desfoca(w * 2.2 * q.k), c, 0.62 * brilho)
            q.pintar(fino.desfoca(w * 0.55 * q.k), c, 0.95 * brilho)
        for cam, ww in textos:
            self.t.pintar(self.t.m_traco(cam, ww * (0.55 + 0.45 * brilho), afina=(0.9, 0.05)), miolo, min(1.0, brilho * 1.2))

    def jato(self, x0, y0, x1, y1, w0, w1, c=CIANO, brilho=1.0):
        """Feixe grosso de energia, abrindo de w0 até w1, com a beirada tremendo."""
        r = np.random.default_rng(self.n // 2 * 31 + 5)
        w0, w1 = w0 * r.uniform(0.88, 1.12), w1 * r.uniform(0.90, 1.10)
        cam, g = f"{x0},{y0} {x1},{y1}", (w0 + w1) / 2
        with self.luzes() as q:
            q.pintar(q.m_traco(cam, 1, None, perfil=(w0 * 1.9, w1 * 1.9)).desfoca(0.34 * g * q.k), c, 0.85 * brilho)
        t = self.t
        t.pintar(t.m_traco(cam, 1, None, perfil=(w0, w1)), c, 0.95 * brilho)
        t.pintar(t.m_traco(cam, 1, None, perfil=(w0 * 0.70, w1 * 0.70)), clarear(c, 0.55), 0.95 * brilho)
        t.pintar(t.m_traco(cam, 1, None, perfil=(w0 * 0.42, w1 * 0.42)), BRANCO, brilho)

    def anel(self, x, y, r, w, c=CIANO, forca=1.0, achata=1.0):
        """Anel de luz (onda de energia)."""
        if forca <= 0.02:
            return
        with self.luzes() as q, q.em(x, y, esc=(1, achata)):
            q.pintar(q.m_traco(elipse(0, 0, r), w * 2.4, fechado=True).desfoca(w * 0.8 * q.k), c, 0.9 * forca)
        with self.t.em(x, y, esc=(1, achata)):
            self.t.pintar(self.t.m_traco(elipse(0, 0, r), w * 0.8, fechado=True), GELO, forca)

    # -------------------------------------------------------------------- efeitos
    def faiscas(self, x, y, n, semente, idade, vel=420.0, c=CIANO, tam=5.0, cai=300.0, abre=(0, 360), risco=0.045):
        """Faíscas voando para fora de (x, y). idade: segundos desde o estouro."""
        g, m, t = np.random.default_rng(semente), None, self.t
        for _ in range(n):
            a, v, vida, w = math.radians(g.uniform(*abre)), vel * g.uniform(0.3, 1.0), g.uniform(0.25, 0.8), tam * g.uniform(0.4, 1.0)
            if idade > vida or idade < 0:
                continue
            q = 1 - idade / vida

            def onde(s):
                s2 = (1 - math.exp(-3 * s)) / 3
                return x + math.cos(a) * v * s2, y + math.sin(a) * v * s2 + cai * s * s / 2
            (x1, y1), (x0, y0) = onde(idade), onde(max(0, idade - risco))
            k = t.m_traco(f"{x0:.1f},{y0:.1f} {x1 + 0.1:.1f},{y1:.1f}", w * q, afina=(0.2, 1))
            m = k if m is None else m.ou(k)
        if m is not None:
            with self.luzes() as q:
                q.pintar(q.m_forma(elipse(x, y, vel * 0.16)).desfoca(vel * 0.05 * q.k), c, 0.4 * max(0, 1 - idade * 2.4))
            t.pintar(m, c)
            t.pintar(m, BRANCO, 0.55)

    def poeira(self, n, semente, c, vx=0.0, vy=-30.0, tam=3.0, brilho=True, caixa=(-40, -40, 1320, 760), opac=0.8, tempo=None):
        """Pontinhos de luz flutuando na imagem inteira."""
        g, s = np.random.default_rng(semente), self.s if tempo is None else tempo
        x0, y0, x1, y1 = caixa
        m = None
        alvo = self.t
        for _ in range(n):
            px, py, r, f, q = g.uniform(x0, x1), g.uniform(y0, y1), tam * g.uniform(0.4, 1.0), g.uniform(0, 6.28), g.uniform(0.5, 1.4)
            x = x0 + (px + vx * q * s + 16 * math.sin(s * 1.3 + f) - x0) % (x1 - x0)
            y = y0 + (py + vy * q * s - y0) % (y1 - y0)
            k = alvo.m_forma(elipse(x, y, r * (0.75 + 0.25 * math.sin(s * 5 + f))))
            m = k if m is None else m.ou(k)
        if brilho:
            with self.luzes() as q:
                g = np.random.default_rng(semente)
                for _ in range(n):
                    px, py, r, f, v = g.uniform(x0, x1), g.uniform(y0, y1), tam * g.uniform(0.4, 1.0), g.uniform(0, 6.28), g.uniform(0.5, 1.4)
                    x = x0 + (px + vx * v * s + 16 * math.sin(s * 1.3 + f) - x0) % (x1 - x0)
                    y = y0 + (py + vy * v * s - y0) % (y1 - y0)
                    q.pintar(q.m_forma(elipse(x, y, r * 4)), c, 0.5 * opac, grad=("redondo", x, y, 0, r * 4, [(0, alfa(c, 1)), (1, alfa(c, 0))]))
        alvo.pintar(m, clarear(c, 0.5), opac)

    def estouro(self, x, y, r, semente=1, cores=(BRANCO, (255, 226, 90), (255, 128, 40)), idade=0.0, dura=0.5, linha=3.2):
        """Estouro de gibi que cresce num pulo e depois se abre e some. idade em segundos."""
        if idade < 0 or idade > dura:
            return
        u = idade / dura
        g = np.random.default_rng(semente + int(idade * 15))
        q = r * (1 - math.exp(-9 * u)) * (1 + 0.25 * u)
        some = prende((u - 0.55) / 0.45)
        self.luz(x, y, r * 2.4, cores[2], 0.8 * (1 - u) ** 1.2)
        n, t = 15, self.t
        for k, c in ((1.0, cores[2]), (0.74, cores[1]), (0.45, cores[0])):
            pts, buraco = [], []
            for i in range(n * 2):
                a = math.pi * i / n + 0.1 + u * 0.5
                h = q * k * (g.uniform(0.86, 1.24) if i % 2 == 0 else 0.60)
                pts.append(f"{x + h * math.cos(a):.1f},{y + h * math.sin(a):.1f}*")
                hb = q * k * 0.98 * some * (1.0 if i % 2 else 0.8)
                buraco.append(f"{x + hb * math.cos(a):.1f},{y + hb * math.sin(a):.1f}*")
            m = t.m_forma(" ".join(pts))
            if some > 0:
                m = m.menos(t.m_forma(" ".join(buraco)))
            if k == 1.0 and linha:
                t.pintar(m.engorda(linha * t.k), t.cor_linha, 1 - some * 0.6)
            t.pintar(m, c)

    def fumaca(self, x, y, r, semente, idade, dura=1.0, c=(236, 238, 250), sobe=40.0, opac=0.95, linha=True):
        """Bolo de poeira que se abre e desaparece (corrida, queda, estouro)."""
        if idade < 0 or idade > dura:
            return
        g, u, t = np.random.default_rng(semente), idade / dura, self.t
        m, opac = None, opac * min(1.0, (1 - u) / 0.35)
        for i in range(8):
            a = g.uniform(0, 6.28)
            d = r * (0.25 + 0.85 * (1 - (1 - u) ** 2.4)) * g.uniform(0.5, 1.0)
            q = r * 0.46 * g.uniform(0.7, 1.1) * (1 - prende((u - 0.35) / 0.65)) * (0.5 + 0.5 * min(1, u * 6))
            if q > 1:
                k = t.m_forma(elipse(x + math.cos(a) * d, y + math.sin(a) * d * 0.5 - sobe * u, q))
                m = k if m is None else m.ou(k)
        if m is not None:
            if linha:
                t.pintar(m.engorda(2.4 * t.k), t.cor_linha, opac * 0.8)
            t.pintar(m, c, opac)
            t.pintar(m.menos(m.desloca(-r * 0.10 * t.k, -r * 0.09 * t.k)), tom_sombra(c), 0.8 * opac, "mult")

    # ---------------------------------------------------------- impacto e revelação
    def bate(self, forca, desde, dura=0.35):
        """Tremor de pancada que vai morrendo. desde: segundos depois da pancada."""
        return forca * math.exp(-desde / dura * 3) if desde >= 0 else 0.0

    def sorteio(self, extra=0):
        """Números sorteados que mudam a cada dois quadros."""
        return np.random.default_rng(self.n // 2 * 1009 + extra)


def hash_(s):
    """Número fixo tirado de um texto (o do Python muda a cada vez que o programa abre)."""
    h = 7
    for c in s:
        h = (h * 131 + ord(c)) % 1000003
    return h


# ---------------------------------------------------------------- fundos animados
def ceu_vivo(f, cx=640, cy=60, semente=3, escuro=0.0, cores=None, veloz=1.0, prof=0.5, passo=3):
    """O céu da tempestade azul girando em volta do buraco de luz."""
    i = f.n // passo

    def pinta():
        c = Tela(-FOLGA, -FOLGA, 1280 + FOLGA, 720 + FOLGA, escala=0.70)
        tempestade(c, cx, cy, semente, escuro, gira=i * passo / FPS * veloz, **({"cores": cores} if cores else {}))
        return c
    with f.plano(prof):
        f.t.decalque(BONECOS.pega(("ceu", cores, cx, cy, semente, escuro, veloz, i), pinta), preso=True, rapido=True)


def impacto(f, cor_, semente, brilho=1.0, cx=640, cy=370, opac=1.0, variacoes=6, a_cada=2):
    """Riscos de velocidade saindo do meio, trocando de desenho sem parar."""
    i = f.n // a_cada % variacoes
    a, b, c, d = f.visto()
    cresce = max(1.0, (cx - a) / (cx + FOLGA), (c - cx) / (1280 + FOLGA - cx), (cy - b) / (cy + FOLGA), (d - cy) / (720 + FOLGA - cy))
    with f.t.em(esc=cresce, centro=(cx, cy)):  # se a câmera andou para longe, os riscos crescem até cobrir a tela
        f.fundo(("riscos", cor_, semente, i, cx, cy, brilho), lambda q: riscos(q, cor_, semente * 50 + i, brilho, cx, cy), opac=opac, fino=0.62, maximo=1.2)


def correria(f, c0, c1, semente, vel=2600.0, ang=0.0, n=46, opac=1.0, risco=BRANCO):
    """Fundo de velocidade: faixas passando na horizontal (ou inclinadas)."""
    larg = 1700

    def pinta(q):
        q.mancha(f"-20,-20* {larg + 20},-20* {larg + 20},900* -20,900*", c0, grad=("reto", 0, 0, 0, 880, [(0, escurecer(c0, 0.35)), (0.5, c1), (1, escurecer(c0, 0.35))]))
        g = np.random.default_rng(semente)
        for _ in range(n):
            y, x, w, h = g.uniform(0, 880), g.uniform(0, larg), g.uniform(200, 900), g.uniform(1.5, 11) * (0.5 + abs(g.normal()) * 0.5)
            cc, o = (risco, g.uniform(0.12, 0.50)) if g.random() < 0.7 else (escurecer(c0, 0.6), g.uniform(0.3, 0.6))
            for d in (0, -larg):
                q.traco(f"{x + d},{y} {x + d + w},{y}", h, cc, afina=(0, 0), opac=o)
    dx = -(f.s * vel) % larg
    t = f.t
    with t.em(rot=ang, centro=(640, 360)):
        for d in (dx - larg * 2, dx - larg, dx, dx + larg):
            if d < 1280 + 400 and d + larg > -400:
                with t.em(d, -80):
                    f.fundo(("correria", c0, c1, semente, n), pinta, caixa=(0, 0, larg, 880), opac=opac, fino=0.62, maximo=1.2)
