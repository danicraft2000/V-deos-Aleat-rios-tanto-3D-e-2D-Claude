"""Curvas: transforma poucos pontos em um traço liso.

Os desenhos são escritos como texto curtinho, um ponto depois do outro:

    "10,20  30,5  50,20"      pontos macios: a curva passa por eles sem quina
    "10,20*"                  quina viva
    "10,20~6"                 quina arredondada com raio 6
    "...  |  ..."             separa dois contornos (serve para fazer furos)

As curvas usam o método de John Hobby (o mesmo do METAFONT), que dá aquela curva
redonda e natural de quem desenha com a mão firme.
"""
import math

import numpy as np


class Cam:
    """Um caminho: lista de contornos. Cada contorno guarda pontos, quinas e raios."""

    def __init__(self, subs):
        self.subs = subs  # lista de (pontos Nx2, canto bool[N], raio[N], denso?)

    def __add__(self, outro):
        return Cam(self.subs + ler(outro).subs)

    def mover(self, dx=0.0, dy=0.0, esc=1.0, rot=0.0, centro=(0.0, 0.0), espelha=False):
        ex, ey = (esc, esc) if np.isscalar(esc) else esc
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        novo = []
        for p, canto, raio, denso in self.subs:
            q = (p - centro) * [(-ex if espelha else ex), ey]
            q = np.stack([q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c], 1) + centro + [dx, dy]
            novo.append((q, canto, raio * math.sqrt(abs(ex * ey)), denso))
        return Cam(novo)

    def limites(self):
        t = np.concatenate([p for p, *_ in self.subs])
        return (*t.min(0), *t.max(0))


_cache = {}


def ler(c):
    """Aceita texto, Cam ou matriz de pontos."""
    if isinstance(c, Cam):
        return c
    if isinstance(c, np.ndarray):
        n = len(c)
        return Cam([(np.asarray(c, float), np.zeros(n, bool), np.zeros(n), True)])
    if c in _cache:
        return _cache[c]
    subs = []
    for parte in c.split("|"):
        pts, canto, raio = [], [], []
        for tok in parte.split():
            r, q = 0.0, False
            if "~" in tok:
                tok, rr = tok.split("~")
                r, q = float(rr), True
            elif tok.endswith("*"):
                tok, q = tok[:-1], True
            x, y = tok.split(",")
            pts.append((float(x), float(y)))
            canto.append(q)
            raio.append(r)
        if pts:
            subs.append((np.array(pts), np.array(canto), np.array(raio), False))
    _cache[c] = Cam(subs)
    return _cache[c]


# --------------------------------------------------------------- formas prontas
def elipse(cx, cy, rx, ry=None, rot=0.0, n=72):
    ry = rx if ry is None else ry
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x, y = rx * np.cos(a), ry * np.sin(a)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return ler(np.stack([cx + x * c - y * s, cy + x * s + y * c], 1))


def arco(cx, cy, rx, ry, a0, a1, rot=0.0, n=40):
    """Arco aberto (graus, sentido horário na tela)."""
    a = np.radians(np.linspace(a0, a1, n))
    x, y = rx * np.cos(a), ry * np.sin(a)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return ler(np.stack([cx + x * c - y * s, cy + x * s + y * c], 1))


def ret(x0, y0, x1, y1, r=0.0):
    return ler(f"{x0},{y0}~{r} {x1},{y0}~{r} {x1},{y1}~{r} {x0},{y1}~{r}")


def estrela(cx, cy, r1, r2, pontas=5, rot=-90.0, raio=0.0):
    t = []
    for i in range(pontas * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.radians(rot + i * 180.0 / pontas)
        t.append(f"{cx + r * math.cos(a):.3f},{cy + r * math.sin(a):.3f}~{raio if i % 2 == 0 else 0}")
    return ler(" ".join(t))


# ------------------------------------------------------------------- matemática
def _f(t, p):
    a = math.sqrt(2) * (math.sin(t) - math.sin(p) / 16) * (math.sin(p) - math.sin(t) / 16) * (math.cos(t) - math.cos(p))
    b = 3 * (1 + 0.5 * (math.sqrt(5) - 1) * math.cos(t) + 0.5 * (3 - math.sqrt(5)) * math.cos(p))
    return (2 + a) / b


def _hobby(z, ciclico):
    """Devolve as curvas de Bézier (p0, c0, c1, p1) que passam pelos pontos z."""
    keep = [0]
    for i in range(1, len(z)):
        if np.hypot(*(z[i] - z[keep[-1]])) > 1e-9:
            keep.append(i)
    z = z[keep]
    if ciclico and len(z) > 2 and np.hypot(*(z[0] - z[-1])) < 1e-9:
        z = z[:-1]
    n = len(z)
    if n < 2:
        return []
    if n == 2:
        a, b = z
        return [(a, a + (b - a) / 3, a + (b - a) * 2 / 3, b)]
    zc = z[:, 0] + 1j * z[:, 1]
    if ciclico:
        d = np.roll(zc, -1) - zc
        ds = np.abs(d)
        psi = np.angle(d / np.roll(d, 1))
        A = np.zeros((n, n))
        b = np.zeros(n)
        for k in range(n):
            km, kp = (k - 1) % n, (k + 1) % n
            a, c = 1 / ds[km], 1 / ds[k]
            A[k, km] += a
            A[k, k] += 2 * a + 2 * c
            A[k, kp] += c
            b[k] = -2 * a * psi[k] - c * psi[kp]
        th = np.linalg.solve(A, b)
        segs = n
        phi = -psi - th
        pares = [(k, (k + 1) % n) for k in range(segs)]
    else:
        d = zc[1:] - zc[:-1]
        ds = np.abs(d)
        psi = np.zeros(n)
        psi[1:-1] = np.angle(d[1:] / d[:-1])
        A = np.zeros((n, n))
        b = np.zeros(n)
        A[0, 0] = A[0, 1] = 1
        b[0] = -psi[1]
        for k in range(1, n - 1):
            a, c = 1 / ds[k - 1], 1 / ds[k]
            A[k, k - 1] = a
            A[k, k] = 2 * a + 2 * c
            A[k, k + 1] = c
            b[k] = -2 * a * psi[k] - c * psi[k + 1]
        A[n - 1, n - 2] = A[n - 1, n - 1] = 1
        th = np.linalg.solve(A, b)
        phi = -psi - th
        pares = [(k, k + 1) for k in range(n - 1)]
    out = []
    for k, j in pares:
        dd = zc[j] - zc[k]
        t, p = th[k], phi[j]
        c0 = zc[k] + np.exp(1j * t) * dd * _f(t, p)
        c1 = zc[j] - np.exp(-1j * p) * dd * _f(p, t)
        out.append(tuple(np.array([v.real, v.imag]) for v in (zc[k], c0, c1, zc[j])))
    return out


def _achata_bez(b, passo):
    p0, c0, c1, p1 = b
    comp = np.hypot(*(c0 - p0)) + np.hypot(*(c1 - c0)) + np.hypot(*(p1 - c1))
    n = max(1, int(math.ceil(comp / passo)))
    t = np.linspace(0, 1, n + 1)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c0 + 3 * (1 - t) * t**2 * c1 + t**3 * p1


def _corre(z, passo):
    ps = [_achata_bez(b, passo) for b in _hobby(z, False)]
    if not ps:
        return z
    return np.concatenate([ps[0]] + [p[1:] for p in ps[1:]])


def _apara(l, r, do_fim):
    """Corta o comprimento r de uma das pontas da linha."""
    if do_fim:
        return _apara(l[::-1], r, False)[::-1]
    d = np.hypot(*np.diff(l, axis=0).T)
    ac = np.concatenate([[0], np.cumsum(d)])
    r = min(r, ac[-1] * 0.499)
    i = int(np.searchsorted(ac, r, side="right")) - 1
    i = min(i, len(d) - 1)
    f = (r - ac[i]) / max(d[i], 1e-9)
    return np.concatenate([[l[i] + (l[i + 1] - l[i]) * f], l[i + 1:]])


def achatar(sub, fechado, passo=2.5):
    """Vira uma linha com muitos pontinhos, pronta para o motor pintar."""
    z, canto, raio, denso = sub
    if denso:
        return z
    n = len(z)
    if n == 1:
        return z
    if fechado and not canto.any():
        ps = [_achata_bez(b, passo)[:-1] for b in _hobby(z, True)]
        return np.concatenate(ps)
    if fechado:
        k = int(np.argmax(canto))
        z = np.concatenate([np.roll(z, -k, 0), z[k:k + 1]])
        canto = np.append(np.roll(canto, -k), True)
        raio = np.append(np.roll(raio, -k), raio[k])
    else:
        canto = canto.copy()
        canto[0] = canto[-1] = True
        raio = raio.copy()
        raio[0] = raio[-1] = 0
    ids = np.flatnonzero(canto)
    trechos = [_corre(z[a:b + 1], passo) for a, b in zip(ids[:-1], ids[1:])]
    raios = raio[ids]
    m = len(trechos)
    for i in range(m):  # abre espaço para as quinas redondas
        if raios[i] > 0:
            trechos[i] = _apara(trechos[i], raios[i], False)
        if raios[i + 1] > 0:
            trechos[i] = _apara(trechos[i], raios[i + 1], True)
    out = []
    for i in range(m):
        out.append(trechos[i] if i == 0 or raios[i] > 0 else trechos[i][1:])
        prox = (i + 1) % m
        if (i + 1 < m or fechado) and raios[i + 1] > 0:
            a, q, b = trechos[i][-1], z[ids[i + 1]], trechos[prox][0]
            k = max(2, int(math.ceil((np.hypot(*(q - a)) + np.hypot(*(b - q))) / passo)))
            t = np.linspace(0, 1, k + 1)[1:-1, None]
            out.append((1 - t) ** 2 * a + 2 * (1 - t) * t * q + t**2 * b)
    r = np.concatenate(out)
    if fechado and len(r) > 1 and np.hypot(*(r[0] - r[-1])) < 1e-6:
        r = r[:-1]
    return r
