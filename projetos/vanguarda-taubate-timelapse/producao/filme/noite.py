"""Luzes da noite que não estão nas placas: cidade ao fundo, rastros de faróis e balizas da torre."""
import json
import math
import os
import numpy as np
import cv2
from cena.terreno import cota
from .motor import ponto, estrela, GIRO

DADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados')
FRAC = {1980: .50, 1988: .60, 1998: .74, 2003: .81, 2011: .90, 2026: 1.0}
MERC, SOD, LED, INC = (.66, 1.0, .86), (1.0, .56, .17), (1.0, .93, .80), (1.0, .70, .36)
# proporção de cada tipo de lâmpada e quantidade de iluminação pública por época
EPOCA = {1980: (.62, .04, 0, .34, .55), 1988: (.52, .28, 0, .20, .70), 1998: (.22, .66, 0, .12, .85), 2003: (.08, .82, 0, .10, .95), 2011: (.03, .86, .02, .09, 1.0), 2026: (0, .20, .72, .08, 1.0)}
ZB, HT = 4.9, 62.0
_hw = np.array([[0, 6.4], [8, 5.62], [38, 2.85], [50, 1.75], [62, 1.15]])


def balizas():
    p = [(.62, 0, ZB + HT + .49)]
    for h in (31.2, 50.5):
        a = np.interp(h, _hw[:, 0], _hw[:, 1]) / 2 + .62
        p += [(a, -a, ZB + h + 1.29), (-a, a, ZB + h + 1.29)]
    return np.array(p)


class Cidade:
    """mapa aditivo com as lâmpadas da cidade real, na ordem em que os bairros surgiram."""

    def __init__(self, cam, P, ano, semente=5):
        b = np.load(os.path.join(DADOS, 'cidade.npz'))['b'].astype(float)
        a = np.degrees(np.pi / 2 - np.arctan2(b[:, 1], b[:, 0])) - GIRO
        rng = np.random.default_rng(3)
        u = rng.random(len(b))                                     # mesma ordem de crescimento usada na cena 3D
        dc = np.hypot(b[:, 0] + 300, b[:, 1] - 1900)
        idade = .55 * u + .45 * np.clip(dc / 4200, 0, 1)
        lim = np.quantile(idade, FRAC[ano])
        rng = np.random.default_rng(semente)
        mer, sod, led, inc, q = EPOCA[ano]
        k = (idade <= lim) & (rng.random(len(b)) < .30 * q + .06) & (np.hypot(b[:, 0], b[:, 1]) > 60)
        b = b[k]
        n = len(b)
        x, y = b[:, 0] + rng.normal(0, 7, n), b[:, 1] + rng.normal(0, 7, n)
        r = np.hypot(x, y)
        pub = rng.random(n) < .74
        z = self._cota(x, y) + np.where(pub, 6.6, rng.uniform(1.6, 5.5, n))
        cx, cy, prof = cam.proj(np.c_[x, y, z])
        v = (prof > 40) & (cx > 1) & (cy > 1) & (cx < cam.W - 2) & (cy < cam.H - 2)
        x, y, z, cx, cy, prof, pub = (q_[v] for q_ in (x, y, z, cx, cy, prof, pub))
        d = np.linalg.norm(np.c_[x, y, z] - cam.pos, axis=1)
        dp = P.dist[cy.astype(int), cx.astype(int)]
        al = P.alfa[cy.astype(int), cx.astype(int)]
        v = (d < dp * 1.10 + 12) | (al < .5)
        cx, cy, d, pub = cx[v], cy[v], d[v], pub[v]
        n = len(cx)
        t = rng.random(n)
        c = np.where(t[:, None] < mer, MERC, np.where(t[:, None] < mer + sod, SOD, np.where(t[:, None] < mer + sod + led, LED, INC)))
        c = np.where(pub[:, None], c, np.array(INC) * rng.uniform(.7, 1.1, (n, 1)))
        f = 1.25 * (1700 / np.maximum(d, 350)) ** 1.25 * rng.lognormal(0, .55, n) * np.where(pub, 1, .42) * np.exp(-d / 14000)
        self.g = np.zeros((3, cam.H, cam.W, 3), np.float32)
        s = np.where(d < 900, .95, .72)
        xi, yi, gr = np.floor(cx).astype(int), np.floor(cy).astype(int), rng.integers(0, 3, n)
        for dy in range(-1, 3):
            for dx in range(-1, 3):
                w = np.exp(-((xi + dx + .5 - cx) ** 2 + (yi + dy + .5 - cy) ** 2) / (2 * s * s)) / (2 * math.pi * s * s)
                np.add.at(self.g, (gr, np.clip(yi + dy, 0, cam.H - 1), np.clip(xi + dx, 0, cam.W - 1)), (c * (f * w)[:, None]).astype(np.float32))
        self.n = n
        # clarão difuso sobre os bairros
        self.halo = cv2.GaussianBlur(self.g.sum(0), (0, 0), 14) * .55 + cv2.GaussianBlur(self.g.sum(0), (0, 0), 46) * .45

    @staticmethod
    def _cota(x, y):
        d = np.load(os.path.join(DADOS, 'fundo_polar.npz'))
        from scipy.interpolate import RegularGridInterpolator
        r = np.hypot(x, y)
        a = np.degrees(np.pi / 2 - np.arctan2(y, x)) - GIRO
        az = np.degrees(d['az'].astype(float))
        it = RegularGridInterpolator((az, np.log(d['r'].astype(float))), d['z'].astype(float), bounds_error=False, fill_value=None)
        aa = np.where(a < az[0], a + 360, a)
        aa = np.where(aa > az[-1], aa - 360, aa)
        z = it(np.c_[aa, np.log(np.maximum(r, 1))])
        return np.where(r < 1450, cota(np.clip(x, -1480, 1480), np.clip(y, -1480, 1480)), z)

    def luz(self, i=0, acesas=1.0):
        """imagem em unidade de tela (dividir pela exposição); cintila de leve."""
        w = 1 + .16 * np.sin(np.array([i * 1.7, i * 2.3 + 2, i * 3.1 + 4]))
        return (self.g[0] * w[0] + self.g[1] * w[1] + self.g[2] * w[2] + self.halo * .10) * acesas


class Trafego:
    """rastros de faróis e lanternas nas ruas, com oclusão."""

    def __init__(self, cam, P, dens=.25, semente=1, amarelo=.8, passo=26.0, rastro=27.0):
        self.cam, self.P, self.rng = cam, P, np.random.default_rng(semente)
        self.dens, self.passo, self.rastro = dens, passo, rastro
        self.cor = (1.0, .80 if amarelo > .5 else .92, .52 if amarelo > .5 else .86)
        self.vivos, self.semente, self.ult = [], semente, None
        self.m = ((np.abs(P.pos[..., 1] + 18) < 5) | (np.abs(P.pos[..., 0] - 13.26 + .0576 * P.pos[..., 1]) < 4.2)).astype(np.float32) * (P.dist < 250)

    def quadro(self, i, f=1.0):
        """o mesmo quadro dá sempre o mesmo trânsito, mesmo renderizando o filme em pedaços."""
        if self.ult != i - 1:
            self.rng, self.vivos = np.random.default_rng(self.semente), []
            for _ in range(9 + i):
                self._anda(f)
        self._anda(f)
        self.ult = i
        return self._desenha()

    def _anda(self, f):
        r = self.rng
        for c in self.vivos:
            c[2] += c[1] * self.passo * c[3]
        self.vivos = [c for c in self.vivos if abs(c[2]) < 160]
        if r.random() < self.dens * f:
            rua = 'A' if r.random() < .75 else 'B'
            s = 1 if r.random() < .5 else -1
            self.vivos.append([rua, s, -s * r.uniform(120, 145), r.uniform(.8, 1.25), r.uniform(.8, 1.2)])

    def _desenha(self):
        W, H = self.cam.W, self.cam.H
        im = np.zeros((H, W, 3), np.float32)
        for rua, s, p, v, b in self.vivos:
            n = 90
            t = p + s * np.linspace(0, self.rastro * v, n)
            for lado in (-.58, .58):
                if rua == 'A':
                    x, y, dirv = t, np.full(n, -18 - s * 1.75 + lado), np.array([s, 0, 0.])
                else:
                    y, x, dirv = t - 14, 13.26 - .0576 * (t - 14) + s * 1.4 + lado, np.array([-.0576 * s, s, 0.])
                for frente in (True, False):
                    L = (2.0 if frente else -2.0) * s
                    q = np.c_[x + (L if rua == 'A' else 0), y + (L if rua == 'B' else 0), cota(x, y) + .06 + (.64 if frente else .78)]
                    dist = np.linalg.norm(q - self.cam.pos, axis=1)
                    cosv = np.clip((self.cam.pos - q) @ dirv * (1 if frente else -1) / dist, 0, 1)
                    cx, cy, pr = self.cam.proj(q)
                    k = (pr > 1) & (cx > 2) & (cy > 2) & (cx < W - 3) & (cy < H - 3) & (cosv > .02)
                    if k.sum() < 2:
                        continue
                    k[k] = dist[k] < self.P.dist[cy[k].astype(int), cx[k].astype(int)] + .8      # atrás de poste ou muro some
                    I = (5.2 if frente else 1.9) * b * (.16 + cosv ** 1.4) * np.clip(26 / dist, .22, 1.5) * np.linspace(.35, 1, n) ** 1.3
                    cor = np.array(self.cor if frente else (1.0, .05, .025))
                    esp = np.clip(self.cam.f * .055 / dist, 1, 5)
                    pt = np.round(np.c_[cx, cy] * 16).astype(np.int64)
                    for j in range(n - 1):
                        if k[j] and k[j + 1]:
                            c = np.maximum(cor * I[j], im[int(cy[j]), int(cx[j])])
                            cv2.line(im, tuple(int(v_) for v_ in pt[j]), tuple(int(v_) for v_ in pt[j + 1]), tuple(float(v_) for v_ in c), max(1, int(round(esp[j]))), cv2.LINE_8, 4)
        if im.max() > 0:                                           # borda macia e clarão no asfalto
            im = cv2.GaussianBlur(im, (0, 0), 1.0)
            g = cv2.resize(cv2.GaussianBlur(cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H), interpolation=cv2.INTER_LINEAR)
            im += g * self.P.albedo * self.m[..., None] * 2.2
        return im


def pisca(i, periodo=16, duro=.35, fase=0):
    """ciclo da lâmpada da baliza (0..1), com aquecimento e apagamento suaves."""
    t = ((i + fase) % periodo) / periodo
    return float(np.clip(min(t / .12, (duro + .16 - t) / .16), 0, 1))


def luz_balizas(cam, P, amp, topo=1.0, meio=1.0, nev=0.0):
    """globos vermelhos com brilho de lente (unidade de tela)."""
    im = np.zeros((cam.H, cam.W, 3), np.float32)
    B = balizas()
    x, y, z = cam.proj(B)
    k = cam.f / np.maximum(np.linalg.norm(B - cam.pos, axis=1), 1)
    for j in range(len(B)):
        a = amp * (topo if j == 0 else meio * .55)
        if a <= 0 or z[j] < 1 or not (0 < x[j] < cam.W and 0 < y[j] < cam.H):
            continue
        s = float(np.clip(k[j] * .11, 1.1, 7))
        ponto(im, x[j], y[j], np.array([1.0, .10, .055]) * 150 * a * s, s)
        ponto(im, x[j], y[j], np.array([1.0, .75, .6]) * 60 * a * s, s * .5)
        ponto(im, x[j], y[j], np.array([1.0, .05, .03]) * 1500 * a * (1 + 5 * nev), 26 + 30 * nev)
        estrela(im, x[j], y[j], np.array([1.0, .08, .05]) * 2.2 * a, comp=26 + 10 * s, pontas=6, esp=.7)
    return im
