"""Marcos vizinhos: Cristo Redentor de Taubaté, prédio azul e branco e mastro estaiado."""
import math
import numpy as np
from .malha import Malha, norm, TAU, perfil_ret, suave
from .nos import No, srgb
from .terreno import cota
from . import materiais as M

CRISTO = (-55.3, 29.1)


def _sdf_cristo():
    """figura de braços abertos (~14 m) por campo de distância; frente = +Y (cidade)."""
    from skimage.measure import marching_cubes
    h = .11
    x = np.arange(-5.4, 5.41, h)
    y = np.arange(-1.9, 1.91, h)
    z = np.arange(-.2, 14.6, h)
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')

    def smin(a, b, k):
        q = np.clip(.5 + .5 * (b - a) / k, 0, 1)
        return b * (1 - q) + a * q - k * q * (1 - q)

    def elip(cx, cy, cz, rx, ry, rz):
        k0 = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 + ((Z - cz) / rz) ** 2)
        return (k0 - 1) * min(rx, ry, rz)

    def caps(p, q, r0, r1, ach=1.0):
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1] + (Z - p[2]) * d[2]) / (d @ d), 0, 1)
        r = r0 + (r1 - r0) * t
        return np.sqrt((X - p[0] - d[0] * t) ** 2 + ((Y - p[1] - d[1] * t) * ach) ** 2 + (Z - p[2] - d[2] * t) ** 2) - r
    # túnica: coluna elíptica com pregas
    th = np.arctan2(Y, X)
    f = np.clip(Z / 11.0, 0, 1)
    rx = 1.75 - .38 * np.sin(f * math.pi * .62) + .10 * (f > .93)
    ry = 1.30 - .35 * np.sin(f * math.pi * .6)
    pre = (.055 * np.cos(9 * th + 1.2 * np.sin(Z * .5)) + .04 * np.cos(17 * th + .7 * Z)) * (1 - .55 * f)
    corpo = (np.sqrt((X / rx) ** 2 + (Y / ry) ** 2) - 1 - pre) * 1.05
    corpo = np.maximum(corpo, np.maximum(-Z, Z - 11.0))
    d = smin(corpo, elip(0, .0, 11.0, 1.45, .95, 1.15), .5)
    for s in (-1, 1):
        d = smin(d, caps((s * .9, 0, 11.35), (s * 3.9, .12, 11.55), .60, .43, 1.15), .35)
        # manga caída
        man = np.maximum(np.maximum(np.abs(Y - .05) - (.33 + .05 * np.sin(6 * X)), np.abs(X - s * 2.55) - 1.25), np.maximum(Z - 11.3, 9.75 + .55 * np.abs(X - s * 2.0) ** 1.3 * .6 - Z))
        d = smin(d, man, .28)
        d = smin(d, elip(s * 4.55, .22, 11.62, .66, .30, .16), .16)
        d = smin(d, elip(s * 4.35, .42, 11.75, .26, .10, .09), .08)
    d = smin(d, caps((0, 0, 11.7), (0, .05, 12.5), .42, .38), .2)
    cab = smin(elip(0, .10, 13.1, .60, .66, .84), elip(0, -.12, 13.05, .74, .66, .92), .15)
    cab = smin(cab, elip(0, .48, 12.55, .32, .24, .40), .14)
    d = smin(d, cab, .10)
    d = smin(d, elip(0, .80, 13.12, .09, .13, .17), .08)
    # manto cruzado
    d = d - .05 * np.exp(-((X * .75 + (Z - 8.4) * .55) / .22) ** 2) * (Y > -.2) * (Z > 5) * (Z < 11)
    v, f_, _, _ = marching_cubes(d, 0.0, spacing=(h, h, h))
    v += [x[0], y[0], z[0]]
    return v, f_[:, ::-1]


def cristo(ano, col):
    x0, y0 = CRISTO
    z0 = float(cota(x0, y0))
    suj = {1980: .25, 1988: .35, 1998: .45, 2003: .2, 2011: .35, 2026: .55}[ano]
    mt = M.pintura('#e2dfd5', rug=.8, sujo=suj, relevo=.15)
    m = Malha()
    v, f = _sdf_cristo()
    hp = 8.6
    # gira a figura: olha para a cidade (norte geográfico ~ +Y girado)
    a = math.radians(-20)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    m.add(v @ R.T + [x0, y0, z0 + hp - .1], f, 0, smooth=True)
    for s, h0, h1 in ((9.5, -1, 1.3), (7.6, 1.3, 2.7), (4.6, 2.7, 3.2), (3.9, 3.2, 8.0), (4.4, 8.0, 8.35), (3.7, 8.35, 8.6)):
        m.caixa((x0, y0, z0 + (h0 + h1) / 2), (s, s, h1 - h0), 0, rot=a)
    # escadaria para o sul e guarda-corpo
    d = np.array([math.sin(-a), -math.cos(a)]) * [1, 1]
    d = np.array([math.sin(a), -math.cos(a)])
    for i in range(9):
        p = np.array([x0, y0]) + d * (4.9 + i * .34)
        m.caixa((*p, z0 + .65 - i * .145 - .4), (3.6, .36, 1.3), 0, rot=a)
    for zt, s in ((1.3, 9.3), (2.7, 7.4)):
        c = np.array([(-s / 2, -s / 2), (s / 2, -s / 2), (s / 2, s / 2), (-s / 2, s / 2)])
        c = c @ R[:2, :2].T + [x0, y0]
        for i in range(4):
            p, q = c[i], c[(i + 1) % 4]
            for dz in (.45, .95):
                m.tubo((*p, z0 + zt + dz), (*q, z0 + zt + dz), .025, n=5, mat=0)
            for t in np.linspace(0, 1, 10)[:-1]:
                r = p + (q - p) * t
                m.tubo((*r, z0 + zt), (*r, z0 + zt + .95), .022, n=5, mat=0)
    return m.obj('cristo', (mt,), col)


def vizinho(ano, col):
    """prédio branco com barrado azul, janelas gradeadas e telha tipo calhetão (foto 4)."""
    m = Malha()
    x0, x1, y0, y1 = -15.8, 2.2, 19.6, 44.0
    zt = 2.35
    e = .2
    cor2 = 1 if ano >= 2003 else 5
    for (ax, ay, bx, by) in ((x0, y0, x1, y0 + e), (x0, y1 - e, x1, y1), (x0, y0, x0 + e, y1), (x1 - e, y0, x1, y1)):
        zb = float(min(cota(ax, ay), cota(bx, by))) - .4
        ps = np.linspace(0, 1, 9)
        for k in range(8):
            cx0, cx1 = ax + (bx - ax) * (ps[k] if bx - ax > 1 else 0), ax + (bx - ax) * (ps[k + 1] if bx - ax > 1 else 1)
            cy0, cy1 = ay + (by - ay) * (ps[k] if by - ay > 1 else 0), ay + (by - ay) * (ps[k + 1] if by - ay > 1 else 1)
            zc = float(cota((cx0 + cx1) / 2, (cy0 + cy1) / 2)) + 1.15
            m.caixa(((cx0 + cx1) / 2, (cy0 + cy1) / 2, (zb + zc) / 2), (cx1 - cx0, cy1 - cy0, zc - zb), cor2)
            m.caixa(((cx0 + cx1) / 2, (cy0 + cy1) / 2, (zc + zt) / 2), (cx1 - cx0, cy1 - cy0, zt - zc), 0)
    # janelas na fachada leste e sul
    for y in np.arange(y0 + 2.4, y1 - 2, 3.7):
        z = float(cota(x1, y)) + 2.1
        zz = min(z, zt - .85)
        m.caixa((x1 + .01, y, zz), (.06, 2.7, 1.25), 3)
        for dy in np.linspace(-1.35, 1.35, 11):
            m.caixa((x1 + .05, y + dy, zz), (.03, .035, 1.27), 4)
        for dz in np.linspace(-.62, .62, 6):
            m.caixa((x1 + .05, y, zz + dz), (.03, 2.72, .035), 4)
    for x in np.arange(x0 + 2.2, x1 - 1.5, 3.6):
        m.caixa((x, y0 - .01, zt - .75), (2.2, .06, .7), 3)
        for dx in np.linspace(-1.1, 1.1, 8):
            m.caixa((x + dx, y0 - .05, zt - .75), (.03, .03, .72), 4)
    # telhado trapezoidal
    per = .88
    ys = np.arange(y0 - .7, y1 + .7, per / 4)
    pz = np.tile([0, .27, .27, 0], len(ys) // 4 + 1)[:len(ys)]
    xs = np.linspace(x0 - .8, x1 + .8, 9)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    cum = .75 * (1 - np.abs((xs - (x0 + x1) / 2) / ((x1 - x0) / 2 + .8)))
    Z = zt + .08 + pz[None, :] + cum[:, None]
    m.grade(np.stack([X, Y, Z], -1), 2, np.stack([X, Y], -1), smooth=False)
    m.grade(np.stack([X, Y, Z - .03], -1), 2, np.stack([X, Y], -1), smooth=False, inv=True)
    vel = {1998: .5, 2003: .4, 2011: .45, 2026: .65}.get(ano, .5)
    return m.obj('vizinho', (M.pintura('#e3e0d6', sujo=vel, relevo=.25), M.pintura('#2456a4', sujo=vel * .6, relevo=.2), M.concreto('#97948c', sujo=.75, relevo=.25),
                             M.vidro('#10171a'), M.pintura('#d9d8d0', sujo=vel), M.pintura('#a9a48f', sujo=vel, relevo=.25)), col)


def mastro(pos, h=42.0, col=None, cor=('#c9502a', '#dcd9d0')):
    """mastro fino estaiado ao fundo (foto 1, à esquerda)."""
    m = Malha()
    x0, y0 = pos
    z0 = float(cota(x0, y0))
    a = .19
    c = np.array([(a * math.cos(k * TAU / 3), a * math.sin(k * TAU / 3)) for k in range(3)])
    ns = int(h / 3)
    for i in range(ns):
        za, zb = z0 + i * h / ns, z0 + (i + 1) * h / ns
        mt = (i // 2) % 2
        for k in range(3):
            p, q = c[k] + [x0, y0], c[(k + 1) % 3] + [x0, y0]
            m.tubo((*p, za), (*p, zb), .022, n=5, mat=mt, caps=False)
            zz = np.linspace(za, zb, 7)
            for j in range(6):
                m.tubo((*(p if j % 2 else q), zz[j]), (*(q if j % 2 else p), zz[j + 1]), .009, n=3, mat=mt, caps=False)
    for hh in (.35, .65, .95):
        for k in range(3):
            an = k * TAU / 3 + .4
            m.tubo((x0, y0, z0 + h * hh), (x0 + math.cos(an) * h * .42 * hh, y0 + math.sin(an) * h * .42 * hh, z0), .006, n=3, mat=2, caps=False)
    m.tubo((x0, y0, z0 + h), (x0, y0, z0 + h + 3.5), .03, .01, 5, 2)
    return m.obj('mastro', (M.aco(cor[0]), M.aco(cor[1]), M.metal('#7d8082')), col)
