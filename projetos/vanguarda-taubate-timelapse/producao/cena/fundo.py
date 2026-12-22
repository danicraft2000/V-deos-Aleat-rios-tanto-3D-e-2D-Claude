"""Fundo real: relevo até a Mantiqueira com cor de satélite, a cidade de Taubaté e árvores distantes."""
import math
import os
import numpy as np
import bpy
from .malha import Malha, norm, objeto
from .nos import No, srgb
from .terreno import cota, DADOS
from .estudio import ang_local


def mat_relevo():
    g = No('relevo')
    p = g.pos()
    c = g.atributo('cor')
    n = g.ruido(p, .035, 8, .68)
    f = g.ruido(p, .35, 6, .7)
    c = g.mix(.55, c, g.junta(n, n, n), 'OVERLAY')
    c = g.mix(.35, c, g.junta(f, f, f), 'OVERLAY')
    return g.saida(g.principled(c, .95, 0, None, spec=.1))


def relevo(col, ang0=None, ang1=None, passo=1):
    """setor do fundo polar. ang0/ang1: azimutes (graus, pode passar de 360)."""
    d = np.load(os.path.join(DADOS, 'fundo_polar.npz'))
    az, r, z, c = d['az'], d['r'].astype(float), d['z'].astype(float), d['cor'].astype(np.float32) / 65535
    k = np.ones(len(az), bool)
    if ang0 is not None:
        a = np.degrees(az)
        k = (a >= ang0) & (a <= ang1)
    az, z, c = az[k][::passo], z[k][::passo], c[k][::passo]
    an = np.pi / 2 - az - math.radians(20.2)
    X, Y = np.cos(an)[:, None] * r, np.sin(an)[:, None] * r
    perto = r < 300
    z[:, perto] = cota(X[:, perto], Y[:, perto])
    z = z - .12
    m = Malha()
    m.grade(np.stack([X, Y, z], -1), 0, np.stack([X, Y], -1), inv=True)
    o = m.obj('relevo', (mat_relevo(),), col)
    at = o.data.attributes.new('cor', 'FLOAT_COLOR', 'POINT')
    cc = np.concatenate([np.clip(c * 1.12, 0, 1), np.ones((*c.shape[:2], 1), np.float32)], -1)
    at.data.foreach_set('color', cc.astype(np.float32).ravel())
    return o


def mat_cidade():
    g = No('cidade')
    c = g.atributo('cor')
    n = g.ruido(g.pos(), .8, 4)
    c = g.mix(.3, c, g.junta(n, n, n), 'OVERLAY')
    return g.saida(g.principled(c, .9, 0, None, spec=.15))


FRAC = {1980: .50, 1988: .60, 1998: .74, 2003: .81, 2011: .90, 2026: 1.0}


def cidade(col, ano, ang0=232, ang1=402, rmax=5200):
    """caixas com telhado de quatro águas a partir das construções reais."""
    b = np.load(os.path.join(DADOS, 'cidade.npz'))['b'].astype(float)
    r = np.hypot(b[:, 0], b[:, 1])
    a = np.degrees(np.pi / 2 - np.arctan2(b[:, 1], b[:, 0])) - 20.2
    a = np.where(a < 180, a + 360, a) % 360
    a = np.where(a < 60, a + 360, a)
    rng = np.random.default_rng(3)
    u = rng.random(len(b))
    # crescimento: o centro (norte) já existia; periferia aparece depois
    dc = np.hypot(b[:, 0] + 300, b[:, 1] - 1900)
    idade = .55 * u + .45 * np.clip(dc / 4200, 0, 1)
    lim = np.quantile(idade, FRAC[ano])
    k = (r < rmax) & (r > 325) & (a > ang0) & (a < ang1) & (idade <= lim)
    b, r = b[k], r[k]
    n = len(b)
    cx, cy, w, l, an, h, ar = b.T
    h = np.where(h > 0, h, np.where(ar > 500, 7.0, np.where(rng.random(n) < .2, 6.2, 3.3)))
    if ano < 2003:
        h = np.minimum(h, np.where(rng.random(n) < .5, 9, 40))
    z = cota(cx, cy) if False else np.empty(n)
    from .terreno import dem
    z = dem(np.clip(cx, -1490, 1490), np.clip(cy, -1490, 1490))
    longe = r > 1450
    if longe.any():
        d = np.load(os.path.join(DADOS, 'fundo_polar.npz'))
        from scipy.interpolate import RegularGridInterpolator
        it = RegularGridInterpolator((np.degrees(d['az'].astype(float)), np.log(d['r'].astype(float))), d['z'].astype(float), bounds_error=False, fill_value=None)
        aa = a[k]
        z[longe] = it(np.c_[aa[longe], np.log(r[longe])])
    ca, sa = np.cos(an), np.sin(an)
    hx, hy = w / 2, l / 2
    sg = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    P = np.stack([np.stack([cx + sx * hx * ca - sy * hy * sa, cy + sx * hx * sa + sy * hy * ca], -1) for sx, sy in sg], 1)
    V = np.zeros((n, 14, 3))
    V[:, 0:4, :2] = V[:, 4:8, :2] = P
    V[:, 0:4, 2] = (z - 2)[:, None]
    V[:, 4:8, 2] = (z + h)[:, None]
    V[:, 8:12] = V[:, 4:8]
    s = np.minimum(hx, hy)
    plano = (ar > 420) | (h > 10) | (rng.random(n) < .13)
    cum = np.where(plano, .15, s * .36)
    ex, ey = np.where(plano, hx * .98, np.maximum(0, hx - s)), np.where(plano, hy * .98, np.maximum(0, hy - s))
    lx = hx >= hy
    e0 = np.where(lx, ex, 0), np.where(lx, 0, ey)
    V[:, 12] = np.c_[cx - e0[0] * ca + e0[1] * sa, cy - e0[0] * sa - e0[1] * ca, z + h + cum]
    V[:, 13] = np.c_[cx + e0[0] * ca - e0[1] * sa, cy + e0[0] * sa + e0[1] * ca, z + h + cum]
    base = (np.arange(n) * 14)[:, None]
    par = np.concatenate([base + q for q in ([0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7])])
    # duas orientações de cumeeira
    qa = [([8, 9, 13, 12], 4), ([10, 11, 12, 13], 4), ([9, 10, 13], 3), ([11, 8, 12], 3)]      # cumeeira em x
    qb = [([9, 10, 13, 12], 4), ([11, 8, 12, 13], 4), ([8, 9, 12], 3), ([10, 11, 13], 3)]      # cumeeira em y
    m = Malha()
    q4 = [par] + [base[lx] + np.array(q) for q, c in qa if c == 4] + [base[~lx] + np.array(q) for q, c in qb if c == 4]
    q3 = [base[lx] + np.array(q) for q, c in qa if c == 3] + [base[~lx] + np.array(q) for q, c in qb if c == 3]
    VV = V.reshape(-1, 3)
    m.v.append((VV, np.zeros((len(VV), 2))))
    m.n = len(VV)
    for lst, dst in ((q4, m.f4), (q3, m.f3)):
        F = np.concatenate(lst)
        dst.append((F, np.zeros(len(F), int), np.zeros(len(F), bool)))
    o = m.obj('cidade', (mat_cidade(),), col)
    pal = np.array([srgb(c) for c in ('#c9c0ac', '#bfb294', '#d3cec2', '#b89d78', '#a9b1b2', '#c4a588', '#98938a')])
    tel = np.array([srgb(c) for c in ('#a85a38', '#8f4a30', '#b96f48', '#9c6248', '#7f4632')])
    cin = np.array([srgb(c) for c in ('#86857f', '#a3a39e', '#6d6d69', '#8f9294')])
    cp = pal[rng.integers(0, 7, n)]
    ct = np.where(plano[:, None], cin[rng.integers(0, 4, n)], tel[rng.integers(0, 5, n)])
    C = np.ones((n, 14, 4), np.float32)
    C[:, :8, :3] = cp[:, None]
    C[:, 8:, :3] = ct[:, None]
    at = o.data.attributes.new('cor', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', C.ravel())
    return o


def bosque(col, malhas, ang0, ang1, n=7500, rmin=150, rmax=3000, ano=2011, seed=5):
    """espalha árvores onde a imagem de satélite é verde-escura."""
    d = np.load(os.path.join(DADOS, 'fundo_polar.npz'))
    az, r, c = np.degrees(d['az'].astype(float)), d['r'].astype(float), d['cor'].astype(float) / 65535
    rng = np.random.default_rng(seed)
    N = 90000
    a = rng.uniform(ang0, ang1, N)
    q = rmin * (rmax / rmin) ** rng.random(N)
    i = np.clip(np.searchsorted(az, a), 0, len(az) - 1)
    j = np.clip(np.searchsorted(r, q), 0, len(r) - 1)
    v = c[i, j]
    verde = (v[:, 1] - v[:, 0]) / (v[:, 1] + v[:, 0] + 1e-6)
    esc = v.sum(1)
    p = np.clip((verde + .02) / .16, 0, 1) * np.clip((.42 - esc) / .25, .05, 1) + .075
    p *= np.clip(q / 900, .22, 1)
    if ano <= 1988:
        p = np.clip(p * 1.35 + .03, 0, 1)
    k = np.where(rng.random(N) < p)[0][:n]
    an = np.radians(90 - a[k] - 20.2)
    x, y = q[k] * np.cos(an), q[k] * np.sin(an)
    from .casas import dados
    import shapely
    P = shapely.STRtree([shapely.Polygon(b['ret']).buffer(2.0) for b in dados()])
    out = []
    z = cota(x, y)
    for t in range(len(k)):
        if q[k[t]] < 330 and len(P.query(shapely.Point(x[t], y[t]))):
            continue
        s = rng.uniform(.55, 1.25)
        o = objeto('bosque', malhas[rng.integers(0, len(malhas))], col, (x[t], y[t], z[t] - .3), (0, 0, rng.uniform(0, 6.28)), (s, s, s * rng.uniform(.85, 1.15)))
        out.append(o)
    return out
