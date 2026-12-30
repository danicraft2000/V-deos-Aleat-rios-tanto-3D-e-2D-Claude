"""Mesa de desenho: liga o Python ao motor C++ (motor/desenho.cpp).

Tudo é desenhado em "unidades do desenho original" e ampliado na hora de pintar,
então dá para gerar a mesma arte em qualquer tamanho sem perder qualidade.

A luz vem sempre de cima, à esquerda. Por isso a sombra cai embaixo, à direita.
"""
import ctypes as C
import math
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .curvas import achatar, ler

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "motor"))
from compilar import compilar  # noqa: E402

LINHA = (30, 20, 34)  # cor do nanquim: quase preto, puxado para o roxo
LUZ = (-0.55, -0.835)  # direção de onde vem a luz

_lib = C.CDLL(str(compilar()))
_P, _D, _I = C.c_void_p, C.c_double, C.c_int
for _nome, _ret, _args in [
    ("masc_livre", None, [_P]),
    ("masc_info", None, [_P, _P]),
    ("masc_dados", None, [_P, _P]),
    ("masc_de_dados", _P, [_P, _I, _I, _I, _I]),
    ("masc_poligono", _P, [_P, _P, _I, _I, _I, _I]),
    ("masc_traco", _P, [_P, _I, _I, _I, _I]),
    ("masc_copia", _P, [_P, _I, _I]),
    ("masc_op", _P, [_P, _P, _I]),
    ("masc_desfoca", _P, [_P, _D, _I, _I]),
    ("masc_dilata", _P, [_P, _D, _I, _I]),
    ("masc_volume", _P, [_P, _D, _D, _D, _D, _D, _I]),
    ("masc_de_tela", _P, [_P]),
    ("tela_nova", _P, [_I, _I]),
    ("tela_livre", None, [_P]),
    ("tela_info", None, [_P, _P]),
    ("tela_pinta", None, [_P, _P, _I, _P, _P, _I, _I, _I, _D]),
    ("tela_compoe", None, [_P, _P, _I, _I, _D, _I]),
    ("tela_reduz", _P, [_P, _I]),
    ("tela_rgba8", None, [_P, _P, _D]),
    ("rotular", _I, [_P, _I, _I, _P]),
    ("motor_nucleos", None, [_I]),
    ("tela_limpa", None, [_P]),
    ("tela_copia", _P, [_P]),
    ("tela_afim", None, [_P, _P, _P, _D, _I, _I, _P]),
    ("tela_cor", None, [_P, _P]),
    ("tela_brilho", None, [_P, _D, _D, _D]),
    ("tela_vinheta", None, [_P, _D]),
    ("tela_onda", None, [_P, _D, _D, _D, _D, _D]),
    ("tela_fita", None, [_P, _I, _D, _D, _D]),
]:
    _f = getattr(_lib, _nome)
    _f.restype, _f.argtypes = _ret, _args

usar_nucleos = _lib.motor_nucleos  # 0 = todos os núcleos do computador
MODOS = {"normal": 0, "mult": 1, "tela": 2, "soma": 3, "sobrepor": 4}
ALVOS = {"normal": 0, "dentro": 1, "atras": 2, "apagar": 3}


# ------------------------------------------------------------------------ cores
def cor(c):
    """Aceita '#rrggbb', '#rrggbbaa' ou (r, g, b[, a]) com r, g, b de 0 a 255."""
    if isinstance(c, str):
        c = c.lstrip("#")
        v = [int(c[i:i + 2], 16) for i in range(0, len(c), 2)]
        return (*v[:3], v[3] / 255 if len(v) > 3 else 1.0)
    return (*c[:3], c[3] if len(c) > 3 else 1.0)


def misturar(a, b, t):
    a, b = cor(a), cor(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def clarear(c, t):
    return misturar(c, (255, 255, 255, cor(c)[3]), t)


def escurecer(c, t):
    return misturar(c, (20, 8, 40, cor(c)[3]), t)


def alfa(c, a):
    return (*cor(c)[:3], a)


def tom_sombra(c):
    """Cor da sombra: pele fica quente, o resto esfria um pouco (puxa para o roxo)."""
    r, g, b, _ = cor(c)
    if r > g > b and r - b > 40 and r > 95 and g > 0.45 * r and b > 0.18 * r:
        return (226, 170, 158)
    return (178, 160, 205)


_VAZIO = np.zeros(1, np.float32)


def matriz(dx=0.0, dy=0.0, rot=0.0, esc=1.0, centro=(0.0, 0.0), espelha=False):
    """Matriz 3x3 que estica e gira em volta do centro e depois move."""
    ex, ey = (esc, esc) if np.isscalar(esc) else esc
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    cx, cy = centro
    sx = -ex if espelha else ex
    A = np.array([[c * sx, -s * ey, 0], [s * sx, c * ey, 0], [0, 0, 1]], float)
    T1 = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], float)
    T2 = np.array([[1, 0, cx + dx], [0, 1, cy + dy], [0, 0, 1]], float)
    return T2 @ A @ T1


class Mascara:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def __del__(self):
        if self.p and _lib is not None:
            _lib.masc_livre(self.p)
            self.p = None

    @property
    def info(self):
        v = (C.c_int * 4)()
        _lib.masc_info(self.p, v)
        return tuple(v)

    def dados(self):
        x, y, w, h = self.info
        a = np.zeros((h, w), np.float32)
        _lib.masc_dados(self.p, a.ctypes.data)
        return a

    def e(self, o):
        return Mascara(_lib.masc_op(self.p, o.p, 0))

    def menos(self, o):
        return Mascara(_lib.masc_op(self.p, o.p, 1))

    def ou(self, o):
        return Mascara(_lib.masc_op(self.p, o.p, 2))

    def desloca(self, dx, dy):
        return Mascara(_lib.masc_copia(self.p, int(round(dx)), int(round(dy))))

    def desfoca(self, s):
        return Mascara(_lib.masc_desfoca(self.p, s, 0, 0))

    def engorda(self, r):
        return Mascara(_lib.masc_dilata(self.p, r, 0, 0))

    def volume(self, inchaco, corte, macio, sinal):
        return Mascara(_lib.masc_volume(self.p, inchaco, LUZ[0], LUZ[1], corte, macio, sinal))


def ilhas(marcado):
    """Numera os grupinhos de pixels vizinhos de uma matriz de verdadeiro/falso."""
    m = np.ascontiguousarray(marcado, np.uint8)
    r = np.zeros(m.shape, np.int32)
    return r, _lib.rotular(m.ctypes.data, m.shape[1], m.shape[0], r.ctypes.data)


class Tela:
    """Uma folha em branco (transparente) onde os desenhos são pintados."""

    def __init__(self, x0, y0, x1, y1, escala=2.0, linha=2.4):
        self.caixa = (x0, y0, x1, y1)
        self.esc = escala
        self.W, self.H = int(math.ceil((x1 - x0) * escala)), int(math.ceil((y1 - y0) * escala))
        self.M = np.array([[escala, 0, -x0 * escala], [0, escala, -y0 * escala]], float)
        self.t = _lib.tela_nova(self.W, self.H)
        self.recortes = []
        self.linha = linha
        self.cor_linha = LINHA
        self.pose = self.raiz = None  # a pose do boneco que está sendo desenhado e onde ele está (veja junta, em comum.py)
        self.mudo = False  # True: o que for desenhado não aparece

    def __del__(self):
        if getattr(self, "t", None) and _lib is not None:
            _lib.tela_livre(self.t)
            self.t = None

    # ------------------------------------------------------- posição e tamanho
    @property
    def k(self):
        """Quantos pixels vale 1 unidade agora."""
        return math.sqrt(abs(self.M[0, 0] * self.M[1, 1] - self.M[0, 1] * self.M[1, 0]))

    @contextmanager
    def em(self, dx=0.0, dy=0.0, rot=0.0, esc=1.0, centro=(0.0, 0.0), espelha=False):
        """Desenha o que vier dentro movido, girado, ampliado ou espelhado."""
        velho = self.M
        self.M = velho @ matriz(dx, dy, rot, esc, centro, espelha)
        try:
            yield self
        finally:
            self.M = velho

    def _px(self, cam):
        k = self.k
        return [
            (p @ self.M[:, :2].T + self.M[:, 2], canto, raio * k, denso)
            for p, canto, raio, denso in ler(cam).subs
        ]

    def _pt(self, x, y):
        return self.M[:, :2] @ (x, y) + self.M[:, 2]

    # --------------------------------------------------------------- máscaras
    def m_forma(self, cam, regra=0):
        if self.mudo:
            return Mascara(_lib.masc_de_dados(_VAZIO.ctypes.data, 0, 0, 0, 0))
        ls = [achatar(s, True) for s in self._px(cam)]
        tam = (C.c_int * len(ls))(*[len(p) for p in ls])
        xy = np.ascontiguousarray(np.concatenate(ls), np.float64)
        return Mascara(_lib.masc_poligono(xy.ctypes.data, tam, len(ls), regra, self.W, self.H))

    def m_traco(self, cam, w, afina=None, fechado=False, vivo=0.0, perfil=None, ponta=None):
        """Linha de pincel. afina=(a, b): espessura relativa no começo e no fim.
        ponta: comprimento da parte afinada (sem isso, é um terço da linha de cada lado).
        vivo > 0 engrossa o lado da sombra e afina o lado da luz.
        perfil=(w0, w1): espessura que vai mudando de uma ponta até a outra."""
        if self.mudo:
            return self.m_forma(None)
        k = self.k
        tot = None
        for s in self._px(cam):
            p = achatar(s, fechado)
            n = len(p)
            r = np.full(n, w * k / 2)
            if perfil and n > 1:
                ac = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                r = np.interp(ac / max(ac[-1], 1e-9), np.linspace(0, 1, len(perfil)), np.array(perfil) * k / 2)
            if n > 2 and (vivo or afina):
                if fechado:
                    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
                    ac = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                else:
                    d = np.gradient(p, axis=0)
                    ac = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                if vivo:
                    nn = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(1e-9, np.hypot(*d.T))[:, None]
                    if fechado:
                        x, y = p.T
                        if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
                            nn = -nn
                        peso = -(nn[:, 0] * LUZ[0] + nn[:, 1] * LUZ[1])
                        j = max(1, int(6 * k / 2.5))
                        nuc = np.ones(2 * j + 1) / (2 * j + 1)
                        if n > 2 * j + 2:
                            peso = np.convolve(np.concatenate([peso[-j:], peso, peso[:j]]), nuc, "valid")
                        r = r * (1 + vivo * peso)
                if afina:
                    u = ac / max(ac[-1], 1e-9)
                    lim = 0.34 if ponta is None else min(0.5, ponta * k / max(ac[-1], 1e-9))
                    a, b = afina
                    ini = np.clip(u / lim, 0, 1)
                    fim = np.clip((1 - u) / lim, 0, 1)
                    f = (a + (1 - a) * np.sin(ini * math.pi / 2)) * (b + (1 - b) * np.sin(fim * math.pi / 2))
                    r = r * f
            xyr = np.ascontiguousarray(np.column_stack([p, r]), np.float64)
            m = Mascara(_lib.masc_traco(xyr.ctypes.data, n, int(fechado), self.W, self.H))
            tot = m if tot is None else tot.ou(m)
        return tot

    # ----------------------------------------------------------------- pintura
    def pintar(self, m, c, opac=1.0, modo="normal", alvo="normal", grad=None):
        """Pinta uma máscara. grad: ('reto', x0,y0,x1,y1, [(pos, cor), ...]) ou
        ('redondo', cx,cy,r0,r1, [(pos, cor), ...]) em unidades do desenho."""
        if self.recortes:
            m = m.e(self.recortes[-1])
        if grad:
            tipo, a, b, c1, d, par = grad
            if tipo == "reto":
                g = (*self._pt(a, b), *self._pt(c1, d))
            else:
                g = (*self._pt(a, b), c1 * self.k, d * self.k)
            cs = []
            for pos, cc in par:
                r, gg, bb, al = cor(cc)
                cs += [pos, r / 255, gg / 255, bb / 255, al]
            ti = 1 if tipo == "reto" else 2
        else:
            r, gg, bb, al = cor(c)
            cs, g, ti = [0, r / 255, gg / 255, bb / 255, al], (0, 0, 1, 1), 0
        ga = (C.c_double * 4)(*g)
        ca = (C.c_double * len(cs))(*cs)
        _lib.tela_pinta(self.t, m.p, ti, ga, ca, len(cs) // 5, MODOS[modo], ALVOS[alvo], opac)

    @contextmanager
    def posando(self, pose):
        """O boneco desenhado aqui dentro usa esta pose: {junta: matriz}. O lugar dele é a posição de agora."""
        velho = self.pose, self.raiz
        self.pose, self.raiz = pose, np.vstack([self.M, (0, 0, 1)])
        try:
            yield
        finally:
            self.pose, self.raiz = velho

    @contextmanager
    def recorte(self, cam_ou_masc, regra=0):
        """O que for pintado aqui dentro só aparece dentro da forma."""
        m = cam_ou_masc if isinstance(cam_ou_masc, Mascara) else self.m_forma(cam_ou_masc, regra)
        self.recortes.append(m.e(self.recortes[-1]) if self.recortes else m)
        try:
            yield m
        finally:
            self.recortes.pop()

    @contextmanager
    def peca(self, cam, c, linha=None, sombra=None, luz=0.0, grad=None, cor_linha=None, volume=0.0,
             tom=None, regra=0, vivo=0.28, forca=1.0, brilho=0.30):
        """Peça completa: tinta + detalhes (o que vier dentro do with) + sombra + contorno.

        sombra: largura da sombra em lua (None = automática, 0 = sem)
        luz:    largura do filete de luz do lado iluminado
        volume: 0..1, sombra redonda de "balão" para dar corpo
        """
        cam = ler(cam)
        m = self.m_forma(cam, regra)
        x0, y0, x1, y1 = cam.limites()
        if grad is None:
            grad = ("reto", x0, y0, x1, y1 * 0.999 + 0.001,
                    [(0, clarear(c, 0.07)), (0.55, c), (1, escurecer(c, 0.07))]) if grad is not False else None
        self.pintar(m, c, grad=grad or None)
        self.recortes.append(m.e(self.recortes[-1]) if self.recortes else m)
        try:
            yield m
            k = self.k
            tam = min(x1 - x0, y1 - y0)
            if sombra is None:
                sombra = min(15.0, max(2.0, tam * 0.15))
            tm = tom or tom_sombra(c)
            if volume:
                v = m.volume(tam * k * 0.5, 0.30, 0.10, 1)
                self.pintar(v, tm, opac=volume, modo="mult")
            if sombra:
                s = m.menos(m.desloca(-sombra * 0.80 * k, -sombra * 0.62 * k))
                s = s.desfoca(max(0.4, 0.35 * k / 2))
                self.pintar(s, tm, opac=0.92 * forca, modo="mult")
            if luz:
                q = (linha if linha is not None else self.linha) * 0.95
                dentro = m.engorda(-q * k)
                li = dentro.menos(dentro.desloca(luz * 0.62 * k, luz * 0.80 * k)).desfoca(0.25 * k)
                self.pintar(li, (255, 255, 255), opac=brilho, modo="normal")
        finally:
            self.recortes.pop()
        lw = self.linha if linha is None else linha
        if lw:
            self.pintar(self.m_traco(cam, lw, fechado=True, vivo=vivo), cor_linha or self.cor_linha)

    def forma(self, cam, c, **kw):
        with self.peca(cam, c, **kw):
            pass

    def traco(self, cam, w=None, c=None, afina=(0.35, 0.35), opac=1.0, modo="normal", fechado=False, vivo=0.0, ponta=None):
        """Linha solta de pincel, com as pontas afinadas."""
        m = self.m_traco(cam, w or self.linha, afina, fechado, vivo, ponta=ponta)
        self.pintar(m, c or self.cor_linha, opac, modo)

    def mancha(self, cam, c, opac=1.0, macio=0.0, modo="normal", grad=None, regra=0):
        """Mancha de cor sem contorno (sombra, brilho, bochecha...)."""
        m = self.m_forma(cam, regra)
        if macio:
            m = m.desfoca(macio * self.k)
        self.pintar(m, c, opac, modo, grad=grad)

    def sombra_projetada(self, cam, dx=0.0, dy=5.0, opac=0.55, tom=(150, 128, 180), macio=0.4):
        """Sombra que uma peça joga em cima de outra (usar dentro de peca/recorte)."""
        with self.em(dx, dy):
            m = self.m_forma(cam)
        if macio:
            m = m.desfoca(macio * self.k)
        self.pintar(m, tom, opac, "mult")

    # ----------------------------------------------------------------- camadas
    def silhueta(self):
        """Máscara de tudo o que já foi pintado."""
        return Mascara(_lib.masc_de_tela(self.t))

    def contorno_geral(self, w, c=None, opac=1.0):
        """Reforça a silhueta inteira por fora (deixa o personagem destacado do fundo)."""
        m = self.silhueta().engorda(w * self.k)
        self.pintar(m, c or self.cor_linha, opac, alvo="atras")

    def carimbar(self, outra, px, py, opac=1.0):
        """Cola outra Tela (na mesma escala) com o canto no pixel (px, py)."""
        _lib.tela_compoe(self.t, outra.t, round(px), round(py), opac, 0)

    def decalque(self, outra, opac=1.0, modo="normal", preso=False, rapido=False):
        """Cola outra Tela no lugar onde ela foi desenhada, seguindo a posição, o giro e o tamanho de agora.
        preso: a beirada da imagem continua para fora (para fundos). rapido: para o que já é borrado."""
        x0, y0 = outra.caixa[:2]
        q = np.array([[1 / outra.esc, 0, x0], [0, 1 / outra.esc, y0], [0, 0, 1]], float)
        m = np.ascontiguousarray(self.M @ q, np.float64)
        rec = self.recortes[-1].p if self.recortes else None
        _lib.tela_afim(self.t, outra.t, m.ctypes.data, opac, MODOS[modo], int(preso) + 2 * int(rapido), rec)

    def copia(self):
        """Outra folha igual a esta."""
        c = Tela(*self.caixa, escala=self.esc, linha=self.linha)
        c.carimbar(self, 0, 0)
        return c

    # ------------------------------------------------------- efeitos na tela toda
    def limpar(self):
        _lib.tela_limpa(self.t)

    def cores(self, m, soma=(0, 0, 0)):
        """Muda todas as cores: m é uma matriz 3x3 e soma é o quanto juntar em cada cor (de 0 a 1)."""
        v = np.ascontiguousarray(np.column_stack([np.array(m, float), soma]), np.float64)
        _lib.tela_cor(self.t, v.ctypes.data)

    def bloom(self, limiar=0.8, raio=26.0, forca=0.5):
        """Brilho de cinema em volta do que está muito claro. raio em unidades do desenho."""
        _lib.tela_brilho(self.t, limiar, raio * self.esc, forca)

    def vinheta(self, forca=0.35):
        """Escurece os cantos."""
        _lib.tela_vinheta(self.t, forca)

    def onda(self, x, y, r, larg, forca):
        """Onda de choque passando pela imagem (tudo em unidades do desenho)."""
        k = self.k
        _lib.tela_onda(self.t, *self._pt(x, y), r * k, larg * k, forca * k)

    def fita(self, semente, treme=1.0, cores=1.5, listras=0.06):
        """Cara de fita de vídeo dos anos 90."""
        _lib.tela_fita(self.t, semente, treme * self.esc, cores * self.esc, listras)

    # ------------------------------------------------------------------- texto
    def m_texto(self, txt, x, y, tam, fonte=None, ancora="mm", espaco=0.0):
        """Máscara de um texto (tam = altura da letra em unidades do desenho)."""
        k = self.k
        f = ImageFont.truetype(str(fonte or RAIZ / "estudio" / "fontes" / "LilitaOne.woff2"), max(1, round(tam * k)))
        img = Image.new("L", (self.W, self.H), 0)
        px, py = self._pt(x, y)
        d = ImageDraw.Draw(img)
        if espaco:
            larg = sum(f.getlength(ch) for ch in txt) + espaco * k * (len(txt) - 1)
            cx = px - (larg / 2 if ancora[0] == "m" else larg if ancora[0] == "r" else 0)
            for ch in txt:
                d.text((cx, py), ch, 255, f, anchor="l" + ancora[1])
                cx += f.getlength(ch) + espaco * k
        else:
            d.text((px, py), txt, 255, f, anchor=ancora)
        bb = img.getbbox() or (0, 0, 1, 1)
        a = np.ascontiguousarray(np.asarray(img.crop(bb), np.float32) / 255)
        return Mascara(_lib.masc_de_dados(a.ctypes.data, bb[0], bb[1], a.shape[1], a.shape[0]))

    # ------------------------------------------------------------------- saída
    def imagem(self, reduz=1, ruido=0.0):
        t = self.t if reduz == 1 else _lib.tela_reduz(self.t, reduz)
        v = (C.c_int * 2)()
        _lib.tela_info(t, v)
        a = np.zeros((v[1], v[0], 4), np.uint8)
        _lib.tela_rgba8(t, a.ctypes.data, ruido)
        if reduz != 1:
            _lib.tela_livre(t)
        return Image.fromarray(a)
