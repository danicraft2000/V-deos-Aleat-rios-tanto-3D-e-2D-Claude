"""Carros por interseção de três silhuetas (lado, planta e frente) em campo de distância.
Vidros, faróis, lanternas e vincos entram como distâncias gravadas nos vértices (bordas lisas em qualquer resolução).
Modelos genéricos inspirados na frota de cada época."""
import math
import numpy as np
import bpy
from .malha import Malha, TAU, norm
from .nos import No, srgb
from . import materiais as M

_malhas = {}


def _poly(px, py, poly):
    """distância com sinal (negativa dentro) a um polígono."""
    v = np.asarray(poly, float)
    d = np.full(px.shape, 1e9)
    s = np.ones(px.shape)
    n = len(v)
    for i in range(n):
        a, b = v[i], v[i - 1]
        e = b - a
        wx, wy = px - a[0], py - a[1]
        t = np.clip((wx * e[0] + wy * e[1]) / (e @ e + 1e-12), 0, 1)
        d = np.minimum(d, (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2)
        c1, c2, c3 = py >= a[1], py < b[1], e[0] * wy > e[1] * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)


def _linha(px, py, pts):
    v = np.asarray(pts, float)
    d = np.full(px.shape, 1e9)
    for a, b in zip(v[:-1], v[1:]):
        e = b - a
        t = np.clip(((px - a[0]) * e[0] + (py - a[1]) * e[1]) / (e @ e + 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(px - a[0] - e[0] * t, py - a[1] - e[1] * t))
    return d


def _smax(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.maximum(a, b) + h * h * k * .25


def _smin(a, b, k):
    return -_smax(-a, -b, k)


def _suav(poly, r=2):
    p = np.asarray(poly, float)
    for _ in range(r):
        q = np.roll(p, -1, axis=0)
        p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return p


def _arred(poly, r=.07):
    """arredonda só os cantos (raio r), mantendo os lados retos: vidros com desenho de carro de verdade."""
    p = np.asarray(poly, float)
    q = []
    for a, b, c in zip(np.roll(p, 1, 0), p, np.roll(p, -1, 0)):
        u, v = a - b, c - b
        lu, lv = np.hypot(*u), np.hypot(*v)
        k = min(r, lu * .45, lv * .45)
        i, f = b + u / max(lu, 1e-9) * k, b + v / max(lv, 1e-9) * k
        for t in (0, .25, .5, .75, 1):
            q.append((1 - t) ** 2 * i + 2 * t * (1 - t) * b + t * t * f)
    return np.array(q)


def _inteiro(meio):
    """meio contorno (|y|, z) -> contorno completo simétrico."""
    a = [q for q in meio if q[0] > .05]
    return a + [(-y, z) for y, z in a[::-1]]


# x: 0 = para-choque dianteiro -> comprimento; z: altura do chão. Vidros laterais em (x,z); dianteiro/traseiro em (|y|,z)
MODELOS = {
    'parati': dict(L=4.19, W=1.66, eixo=(.80, 3.27), rr=.30, lado=[(.03, .24), (0, .42), (.03, .60), (.12, .70), (.55, .82), (1.06, .93), (1.42, 1.17), (1.78, 1.36), (2.1, 1.42), (3.1, 1.435), (3.62, 1.39), (3.80, 1.33), (4.03, .97), (4.10, .86), (4.17, .60), (4.18, .42), (4.12, .24), (3.7, .19), (.4, .19)],
                   ombro=.92, teto=.56, jan=[(1.30, .93), (1.82, 1.31), (2.2, 1.355), (3.3, 1.355), (3.60, 1.27), (3.74, .97), (2.4, .925)], montantes=[2.30, 3.02], tras=[(0, .965), (.67, .965), (.585, 1.30), (0, 1.335)], diant=[(0, .95), (.66, .95), (.54, 1.33), (0, 1.36)],
                   lant=[(.60, .66), (.80, .66), (.80, .97), (.66, .97), (.62, .80)], farol=[(.42, .60), (.78, .62), (.80, .76), (.46, .72)], portas=[1.22, 2.30, 3.02], rack=True),
    'picape': dict(L=5.20, W=1.76, eixo=(.92, 4.05), rr=.37, chao=.30, lado=[(.03, .36), (0, .60), (.02, .86), (.10, .96), (.70, 1.04), (1.38, 1.12), (1.74, 1.42), (2.08, 1.66), (2.4, 1.72), (3.10, 1.72), (3.36, 1.66), (3.50, 1.20), (3.56, 1.14), (5.08, 1.12), (5.18, 1.10), (5.20, .60), (5.16, .52), (4.7, .42), (.4, .32)],
                   ombro=1.12, teto=.60, jan=[(1.62, 1.14), (2.14, 1.60), (2.4, 1.64), (3.08, 1.64), (3.24, 1.58), (3.30, 1.15)], montantes=[2.52], tras=[(0, 1.21), (.68, 1.21), (.585, 1.58), (0, 1.605)], diant=[(0, 1.15), (.70, 1.15), (.58, 1.62), (0, 1.65)],
                   lant=[(.735, .70), (.90, .70), (.90, 1.06), (.735, 1.06)], farol=[(.44, .76), (.82, .78), (.84, .94), (.46, .92)], portas=[1.52, 2.52, 3.36], cacamba=(3.62, 5.08, .62), quadrado=True),
    '206': dict(L=3.83, W=1.66, eixo=(.76, 3.20), rr=.30, lado=[(.04, .24), (0, .42), (.03, .58), (.22, .72), (.62, .86), (.98, .96), (1.36, 1.20), (1.74, 1.38), (2.1, 1.44), (2.7, 1.43), (3.22, 1.36), (3.42, 1.28), (3.66, .98), (3.72, .88), (3.80, .62), (3.83, .44), (3.77, .24), (3.4, .19), (.4, .19)],
                ombro=.93, teto=.54, jan=[(1.22, .95), (1.80, 1.32), (2.2, 1.365), (2.8, 1.34), (3.20, 1.22), (3.30, 1.05), (2.3, .945)], montantes=[2.42], tras=[(0, 1.0), (.58, 1.0), (.50, 1.28), (0, 1.33)], diant=[(0, .98), (.66, .98), (.52, 1.34), (0, 1.38)],
                lant=[(.58, .74), (.80, .72), (.80, .98), (.66, 1.04)], farol=[(.36, .60), (.72, .66), (.80, .84), (.62, .82)], portas=[1.15, 2.42, 3.02]),
    'fiesta': dict(L=3.92, W=1.70, eixo=(.79, 3.28), rr=.31, lado=[(.04, .25), (0, .46), (.03, .66), (.18, .80), (.60, .93), (1.0, 1.02), (1.36, 1.24), (1.76, 1.43), (2.1, 1.485), (2.8, 1.48), (3.36, 1.42), (3.56, 1.34), (3.76, 1.0), (3.80, .90), (3.89, .64), (3.91, .46), (3.86, .25), (3.4, .2), (.4, .2)],
                   ombro=.98, teto=.57, jan=[(1.24, 1.0), (1.80, 1.36), (2.2, 1.41), (2.9, 1.40), (3.34, 1.31), (3.46, 1.06), (2.4, .985)], montantes=[2.44], tras=[(0, 1.05), (.60, 1.05), (.54, 1.34), (0, 1.38)], diant=[(0, 1.02), (.66, 1.02), (.54, 1.40), (0, 1.43)],
                   lant=[(.68, .92), (.80, .90), (.72, 1.32), (.62, 1.34)], farol=[(.38, .68), (.74, .72), (.82, .92), (.60, .88)], portas=[1.16, 2.44, 3.06]),
    'fit': dict(L=3.90, W=1.70, eixo=(.76, 3.26), rr=.30, lado=[(.04, .24), (0, .44), (.03, .66), (.20, .82), (.55, .96), (.85, 1.06), (1.30, 1.32), (1.72, 1.49), (2.1, 1.535), (2.8, 1.52), (3.40, 1.44), (3.58, 1.36), (3.74, 1.02), (3.78, .90), (3.87, .64), (3.90, .46), (3.84, .24), (3.4, .19), (.4, .19)],
                ombro=1.0, teto=.56, jan=[(1.0, 1.03), (1.66, 1.41), (2.1, 1.46), (2.9, 1.44), (3.36, 1.34), (3.50, 1.12), (2.4, 1.01)], montantes=[1.36, 2.42], tras=[(0, 1.06), (.60, 1.06), (.54, 1.36), (0, 1.40)], diant=[(0, 1.06), (.68, 1.06), (.54, 1.45), (0, 1.48)],
                lant=[(.66, .80), (.80, .80), (.72, 1.12), (.64, 1.14)], farol=[(.34, .70), (.72, .72), (.82, .96), (.58, .90)], portas=[1.12, 2.42, 3.02]),
    'uno': dict(L=3.69, W=1.55, eixo=(.76, 3.12), rr=.275, lado=[(.02, .25), (0, .42), (.02, .62), (.08, .72), (.55, .82), (.98, .91), (1.32, 1.16), (1.62, 1.36), (1.9, 1.42), (2.7, 1.44), (3.30, 1.40), (3.40, 1.36), (3.60, .90), (3.63, .82), (3.68, .60), (3.69, .42), (3.66, .25), (3.3, .2), (.4, .2)],
                ombro=.90, teto=.58, jan=[(1.12, .92), (1.60, 1.30), (1.9, 1.345), (2.9, 1.35), (3.20, 1.32), (3.34, .95), (2.3, .91)], montantes=[2.16, 2.86], tras=[(0, .93), (.62, .93), (.56, 1.31), (0, 1.33)], diant=[(0, .93), (.62, .93), (.56, 1.33), (0, 1.36)],
                lant=[(.60, .58), (.74, .58), (.74, .86), (.60, .86)], farol=[(.42, .56), (.72, .56), (.74, .70), (.44, .70)], portas=[1.06, 2.16, 2.86], quadrado=True),
    'argo': dict(L=4.0, W=1.73, eixo=(.82, 3.34), rr=.32, lado=[(.04, .25), (0, .46), (.03, .68), (.16, .82), (.60, .95), (1.06, 1.04), (1.44, 1.27), (1.84, 1.45), (2.2, 1.50), (2.9, 1.48), (3.46, 1.41), (3.64, 1.33), (3.86, 1.02), (3.90, .92), (3.98, .66), (4.0, .46), (3.94, .25), (3.4, .2), (.4, .2)],
                 ombro=1.0, teto=.57, jan=[(1.30, 1.03), (1.90, 1.38), (2.3, 1.425), (2.95, 1.40), (3.36, 1.30), (3.44, 1.12), (2.5, 1.02)], montantes=[2.50], tras=[(0, 1.05), (.58, 1.05), (.52, 1.34), (0, 1.38)], diant=[(0, 1.05), (.68, 1.05), (.55, 1.42), (0, 1.45)],
                 lant=[(.44, .82), (.82, .80), (.84, 1.0), (.68, 1.02), (.46, .94)], farol=[(.40, .72), (.80, .78), (.84, .92), (.44, .84)], portas=[1.22, 2.50, 3.12]),
    'gol': dict(L=3.81, W=1.60, eixo=(.78, 3.14), rr=.285, lado=[(.02, .26), (0, .42), (.02, .62), (.06, .74), (.60, .82), (1.10, .90), (1.44, 1.12), (1.76, 1.32), (2.0, 1.36), (2.7, 1.37), (3.0, 1.34), (3.60, .92), (3.72, .84), (3.78, .60), (3.81, .42), (3.78, .26), (3.4, .2), (.4, .2)],
                ombro=.88, teto=.56, jan=[(1.26, .90), (1.72, 1.24), (2.0, 1.29), (2.7, 1.29), (2.92, 1.22), (3.28, .95), (2.3, .89)], montantes=[2.40], tras=[(0, .95), (.58, .95), (.52, 1.27), (0, 1.29)], diant=[(0, .92), (.62, .92), (.54, 1.27), (0, 1.30)],
                lant=[(.46, .60), (.76, .60), (.76, .80), (.46, .80)], farol=[(.40, .56), (.74, .56), (.76, .72), (.42, .72)], portas=[1.18, 2.40], quadrado=True),
    'kombi': dict(L=4.50, W=1.72, eixo=(1.05, 3.45), rr=.32, lado=[(.10, .26), (.02, .40), (0, .62), (.04, 1.05), (.12, 1.16), (.40, 1.72), (.62, 1.90), (1.0, 1.97), (3.9, 1.97), (4.22, 1.90), (4.38, 1.66), (4.46, 1.10), (4.48, .60), (4.44, .36), (4.2, .26)],
                  ombro=1.20, teto=.66, jan=[(.34, 1.16), (.56, 1.62), (.8, 1.68), (3.95, 1.68), (4.14, 1.62), (4.20, 1.18)], montantes=[1.12, 1.95, 2.72, 3.48], tras=[(0, 1.22), (.52, 1.22), (.48, 1.62), (0, 1.64)], diant=[(0.03, 1.20), (.70, 1.20), (.60, 1.66), (0.03, 1.70)],
                  lant=[(.66, .72), (.78, .72), (.78, 1.0), (.66, 1.0)], farol=[(.42, .66), (.52, .60), (.64, .66), (.68, .76), (.62, .86), (.52, .90), (.43, .85), (.39, .76)], portas=[.98, 1.95, 2.72], saia=True),
}


def _fusca(X, Y, Z):
    Ya = np.abs(Y)
    lado = _suav([(.42, .30), (.36, .55), (.52, .78), (.95, .90), (1.36, .98), (1.62, 1.30), (1.95, 1.47), (2.3, 1.50), (2.75, 1.42), (3.2, 1.16), (3.55, .82), (3.78, .52), (3.80, .34), (3.5, .26), (.8, .26)], 2)
    s = _poly(X, Z, lado)
    larg = np.interp(Z, [.2, .6, .95, 1.0, 1.35, 1.5], [.60, .66, .66, .64, .50, .40])
    larg = larg * (1 - .42 * np.clip((1.35 - X) / 1.0, 0, 1) ** 1.7 - .45 * np.clip((X - 2.6) / 1.2, 0, 1) ** 2)
    c = _smax(s, Ya - larg, .16)
    for ex, sx in ((.78, .60), (3.18, .62)):
        e = (np.sqrt(((X - ex) / sx) ** 2 + ((Ya - .60) / .17) ** 2 + ((Z - .36) / .43) ** 2) - 1) * .17
        e = np.maximum(e, .16 - Z)
        c = _smin(c, e, .06)
        c = np.maximum(c, -np.maximum(np.hypot(X - ex, Z - .31) - .345, .42 - Ya))
    c = np.minimum(c, np.maximum(np.maximum(np.abs(X - 1.98) - .78, np.abs(Ya - .69) - .085), np.abs(Z - .30) - .028))
    return c


def _constroi(nome, h=.018):
    from skimage.measure import marching_cubes
    from scipy.ndimage import map_coordinates
    fus = nome == 'fusca'
    if fus:
        e = dict(L=4.03, W=1.54, eixo=(.78, 3.18), rr=.315, jan=[(1.52, 1.0), (1.72, 1.29), (1.98, 1.38), (2.3, 1.40), (2.66, 1.34), (2.98, 1.14), (3.02, 1.0)], montantes=[2.28],
                 tras=[(0, 1.12), (.38, 1.12), (.33, 1.33), (0, 1.36)], diant=[(0, 1.02), (.50, 1.02), (.42, 1.34), (0, 1.38)], lant=[(.60, .62), (.66, .60), (.70, .66), (.70, .80), (.65, .86), (.60, .82)],
                 farol=[(.50, .58), (.58, .54), (.66, .57), (.70, .66), (.67, .75), (.59, .79), (.51, .75), (.48, .66)], portas=[1.46, 2.28], ombro=.98, teto=.45)
    else:
        e = MODELOS[nome]
    L_, W = e['L'], e['W']
    x = np.arange(-.12, L_ + .13, h)
    y = np.arange(-W / 2 - .12, W / 2 + .13, h)
    zt = max(p[1] for p in e['lado']) + .1 if not fus else 1.6
    z = np.arange(.1, zt, h)
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')
    Ya = np.abs(Y)
    if fus:
        D = _fusca(X, Y, Z)
    else:
        lado = _suav(e['lado'], 1 if e.get('quadrado') else 2)
        Sx, Sz = np.meshgrid(x, z, indexing='ij')
        s = _poly(Sx, Sz, lado)[:, None, :]
        # planta: cantos arredondados e leve abaulado
        r0 = .20 if e.get('quadrado') else .42
        plan = []
        for t in np.linspace(0, 1, 40):
            xx = t * L_
            de, dt = xx, L_ - xx
            w = W / 2 * (1 - .035 * (2 * t - 1) ** 2)
            for d, r in ((de, r0 * 1.3), (dt, r0)):
                if d < r:
                    w -= r * .52 * (1 - math.sqrt(max(0, 1 - (1 - d / r) ** 2)))
            plan.append((xx, w))
        px, pw = np.array(plan).T
        wx = np.interp(x, px, pw)
        om, te = e['ombro'], e['teto']
        hz = np.interp(z, [.15, .30, om * .62, om, om + .04, zt - .1, zt], [.965, .985, 1.0, .985, .955, te / (W / 2) + .02, te / (W / 2) - .05])
        larg = wx[:, None] * hz[None, :]
        d2 = (Ya - larg[:, None, :]) * .97
        D = _smax(np.broadcast_to(s, X.shape), d2, .05 if e.get('quadrado') else .11)
        for ex in e['eixo']:
            R = e['rr'] + .065
            D = _smin(D, np.maximum(np.maximum(np.hypot(X - ex, Z - e['rr']) - R - .035, np.abs(Ya - W / 2 + .06) - .07), e['rr'] - .12 - Z), .03)
            D = np.maximum(D, -np.maximum(np.hypot(X - ex, Z - e['rr']) - R, W / 2 - .30 - Ya))
        if 'cacamba' in e:
            a, b, zf = e['cacamba']
            D = np.maximum(D, -np.maximum(np.maximum(np.abs(X - (a + b) / 2) - (b - a) / 2, Ya - W / 2 + .09), zf - Z))
        # para-choques salientes, com quina marcada
        sal, zb, zt_ = (.034, .30, .555) if e.get('quadrado') else (.026, .27, .545)
        if 'cacamba' not in e and nome != 'kombi':
            D = _smin(D, np.maximum(np.maximum(D - sal, np.maximum(zb - Z, Z - zt_)), (L_ - .46) - X), .012)
            D = _smin(D, np.maximum(np.maximum(D - sal * .8, np.maximum(zb - Z, Z - zt_ + .02)), X - .40), .012)
    v, f, n, _ = marching_cubes(D, 0.0, spacing=(h, h, h))
    v += [x[0], y[0], z[0]]
    G = [np.gradient(D, h, axis=k) for k in range(3)]
    ci = [(v[:, 0] - x[0]) / h, (v[:, 1] - y[0]) / h, (v[:, 2] - z[0]) / h]
    n = norm(np.stack([map_coordinates(g, ci, order=1) for g in G], 1))
    # orientação das faces para fora
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (fn * n[f[:, 0]]).sum() < 0:
        f = f[:, ::-1]
    vx, vy, vz = v.T
    ya = np.abs(vy)
    lat = np.abs(n[:, 1]) > .62
    tr = (vx > L_ * .52) & ~lat
    di = (vx < L_ * .52) & ~lat
    lng = 9.0
    dv = np.full(len(v), lng)
    jl = _poly(vx, vz, _arred(e['jan'], .11))
    for mx in e['montantes']:
        jl = np.maximum(jl, .035 - np.abs(vx - mx))
    dv = np.where(np.abs(n[:, 1]) > .45, jl, dv)
    dv = np.where(~(np.abs(n[:, 1]) > .45) & (vx > L_ * .52), _poly(vy, vz, _arred(_inteiro(e['tras']), .085)), dv)
    dv = np.where(~(np.abs(n[:, 1]) > .45) & (vx < L_ * .52), _poly(vy, vz, _arred(_inteiro(e['diant']), .10)), dv)
    dl = np.where(vx > L_ * .84, _poly(ya, vz, e['lant']), lng)
    df = np.where(vx < L_ * .20, _poly(ya, vz, e['farol']), lng)
    zs = .30
    dp = np.full(len(v), lng)
    om = e['ombro']
    dc = np.where(vz < (.30 if not e.get('saia') else .34), vz - .27, lng)       # plásticos/saias
    if not fus and not e.get('quadrado') and 'cacamba' not in e and nome != 'kombi':
        dc = np.minimum(dc, np.where((vx < .10) & (ya < .46), np.abs(vz - .40) - .055, lng))
    if e.get('quadrado'):
        dc = np.minimum(dc, np.where((vx > L_ - .47) | (vx < .41), np.maximum(np.abs(vz - .4275) - .128, lng * 0 - 1), lng))
    return dict(v=v, f=f, dv=dv, dl=dl, df=df, dp=dp, dc=dc, e=e)


def mat_carro(cor, metal=.35, vel=.1, faixa=None, vincos=(), ombro=.95, e=None):
    """pintura metálica com verniz, frisos, recortes de portas e tampa, vidros com borracha e lanternas em faixas."""
    g = No('carro_' + cor)
    p = g.obj()
    a = {k: g.atributo(k, 'Fac') for k in ('dv', 'dl', 'df', 'dc')}
    x, y, z = g.sep(p)
    ya = g.m('ABSOLUTE', y)
    nx, ny, _ = g.sep(g.n('ShaderNodeTexCoord').outputs['Normal'])
    lateral = g.m('GREATER_THAN', g.m('ABSOLUTE', ny), .55)
    tras = g.m('LESS_THAN', nx, -.45)
    entre = lambda v, lo, hi: g.m('MULTIPLY', g.m('GREATER_THAN', v, lo), g.m('LESS_THAN', v, hi))
    linha = lambda v, em, esp=.0045: g.faixa(g.m('ABSOLUTE', g.m('SUBTRACT', v, em)), esp * .45, esp * 1.5, 1, 0)
    n = g.ruido(p, 3, 5, .6)
    base = srgb(cor)
    c = g.mix(g.m('MULTIPLY', g.faixa(n, .4, .8), vel), base, srgb('#8d8371'))
    c = g.mix(g.m('MULTIPLY', g.faixa(z, .18, .80, 1, 0), min(.8, .10 + vel * 1.3)), c, srgb('#75675a'))              # poeira da rua embaixo
    if faixa:                                                  # grafismo colorido na lateral (frota 2003)
        k = g.m('MULTIPLY', entre(z, .60, .70), entre(x, -.95, .75))
        cc = g.rampa(g.faixa(x, -.95, .75, 0, 1, 'LINEAR'), [(0, srgb('#d9306f')), (.2, srgb('#ee6a2c')), (.45, srgb('#f2d640')), (.7, srgb('#3fae5a')), (1, srgb('#2f86dc'))])
        c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', k, lateral), .9), c, cc)
    L_, W = e['L'], e['W']
    por = 0.0
    alt = entre(z, .30, ombro + .01)
    for x_ in vincos:
        por = g.m('MAXIMUM', por, g.m('MULTIPLY', linha(x, x_), g.m('MULTIPLY', lateral, alt)))
    if 'lant' in e and 'eixo' in e:
        yl = min(q[0] for q in e['lant']) - .012
        zt = e['tras'][0][1] - .015
        por = g.m('MAXIMUM', por, g.m('MULTIPLY', linha(ya, yl), g.m('MULTIPLY', tras, entre(z, .56, zt))))
        por = g.m('MAXIMUM', por, g.m('MULTIPLY', linha(z, .562 if 'cacamba' not in e else .66, .006), g.m('MULTIPLY', tras, g.m('LESS_THAN', ya, yl))))
    c = g.mix(por, c, (.006, .006, .007))
    pla = g.faixa(a['dc'], -.003, .003, 1, 0)
    xe = [L_ / 2 - q for q in e['eixo']]
    fr_ = g.m('MULTIPLY', g.m('MULTIPLY', lateral, g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', z, .52)), .024)), entre(x, xe[1] + e['rr'] + .12, xe[0] - e['rr'] - .12))
    pla = g.m('MAXIMUM', pla, g.m('MULTIPLY', fr_, .92))
    c = g.mix(pla, c, (.020, .020, .022))
    r = g.m('ADD', .30 + vel * .3, g.m('MULTIPLY', pla, .32))
    floc = g.bump(g.voronoi(p, 900, 'F1', 'Color'), .05, .0006) if metal > .2 else None
    pint = g.principled(c, r, g.m('MULTIPLY', metal, g.m('SUBTRACT', 1.0, pla)), floc, coat=g.m('MULTIPLY', max(0, 1.0 - vel * 1.2), g.m('SUBTRACT', 1.0, g.m('MULTIPLY', pla, .8))), coat_rug=.025 + vel * .2)
    # vidro: escuro, espelhado, com desembaçador atrás e poeira nas bordas
    des = g.m('MULTIPLY', g.m('MULTIPLY', tras, g.faixa(g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', z, 30)), .5)), .04, .10, 1, 0)), .55)
    cv = g.mix(des, (.012, .015, .017), (.060, .040, .026))
    cv = g.mix(g.m('MULTIPLY', g.faixa(a['dv'], -.10, -.0, 0, 1), min(.6, .05 + vel * .5)), cv, (.16, .14, .11))
    vid = g.principled(cv, g.m('ADD', .025, g.m('MULTIPLY', g.faixa(n, .45, .8), vel * .5)), 0, None, spec=.85)
    bor = g.principled((.012, .012, .013), .45)
    s = g.mistura(g.faixa(a['dv'], .014, .018, 1, 0), pint, bor)
    s = g.mistura(g.faixa(a['dv'], -.002, .002, 1, 0), s, vid)
    # lanterna: ré clara embaixo, pisca âmbar, vermelho; relevo de refletor e moldura escura
    zl = [q[1] for q in e['lant']]
    t = g.faixa(z, min(zl), max(zl), 0, 1, 'LINEAR')
    cl = g.rampa(t, [(0, srgb('#8f0d10')), (.16, srgb('#c9c9c4')), (.34, srgb('#c96a1c') if e.get('quadrado') else srgb('#a3090d')), (.48, srgb('#a3090d'))], 'CONSTANT')
    ref = g.faixa(g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', z, 46)), .5)), .1, .5)
    cl = g.mix(g.m('MULTIPLY', ref, .45), cl, (.10, .004, .005))
    cl = g.mix(g.faixa(a['dl'], -.016, -.010, 0, 1), cl, (.015, .012, .012))
    lan = g.principled(cl, .10, 0, g.bump(g.m('ADD', ref, g.voronoi(p, 60)), .25, .006), coat=1.0, coat_rug=.02)
    s = g.mistura(g.faixa(a['dl'], -.002, .002, 1, 0), s, lan)
    far = g.principled(g.mix(g.faixa(a['df'], -.018, -.010, 0, 1), (.62, .64, .66), (.03, .03, .032)), .12, .6, g.bump(g.voronoi(p, 38), .25, .01), coat=1.0, coat_rug=.02)
    s = g.mistura(g.faixa(a['df'], -.002, .002, 1, 0), s, far)
    return g.saida(s)


def _roda(m, x, y, z, r, larg, lado, estilo):
    n = 40
    a = np.linspace(0, TAU, n, endpoint=False)
    prof = np.array([(.62, .5), (.70, .52), (.92, .52), (.985, .42), (1.0, .25), (1.0, -.25), (.985, -.42), (.9, -.5), (.4, -.5)])
    P = np.stack([x + r * prof[:, 0][None] * np.cos(a)[:, None], np.broadcast_to(y + lado * larg * prof[:, 1] , (n, 9)), z + r * prof[:, 0][None] * np.sin(a)[:, None]], -1)
    m.grade(P, 1, fecha_u=True, inv=lado > 0)
    # calota
    q = np.array([(.63, .50), (.60, .40), (.56, .37), (.34, .40), (.16, .46), (.0, .47)])
    P = np.stack([x + r * q[:, 0][None] * np.cos(a)[:, None], np.broadcast_to(y + lado * larg * q[:, 1], (n, 6)), z + r * q[:, 0][None] * np.sin(a)[:, None]], -1)
    m.grade(P, 2, fecha_u=True, inv=lado < 0)
    k = {'liga': 5, 'calota': 9, 'ferro': 0}[estilo]
    for i in range(k * 2 if estilo == 'liga' else k):
        t = i * TAU / (k * 2 if estilo == 'liga' else k) + .2
        c, s = math.cos(t), math.sin(t)
        if estilo == 'liga' and i % 2:
            for rr in (.30, .40, .50):
                m.tubo((x + r * rr * c, y + lado * larg * .385, z + r * rr * s), (x + r * rr * c, y + lado * larg * .42, z + r * rr * s), r * rr * .30, n=12, mat=3)
        elif estilo == 'calota':
            m.tubo((x + r * .47 * c, y + lado * larg * .37, z + r * .47 * s), (x + r * .47 * c, y + lado * larg * .405, z + r * .47 * s), r * .055, n=8, mat=3)


_n = [0]


def _mat_placa(texto, merco=False):
    """placa cinza (anos 90/2000) ou Mercosul, com letras."""
    from PIL import Image, ImageDraw, ImageFont
    import os
    nome = 'placa_' + texto
    if nome in bpy.data.materials:
        return bpy.data.materials[nome]
    im = Image.new('RGB', (400, 130), '#e9ebec' if merco else '#b9bcbd')
    d = ImageDraw.Draw(im)
    fts = [f for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if os.path.exists(f)]
    F = (lambda t: ImageFont.truetype(fts[0], t)) if fts else (lambda t: ImageFont.load_default(t))
    if merco:
        d.rectangle((0, 0, 400, 26), fill='#1b3f8f')
    else:
        d.text((200, 15), 'SP - TAUBATE', font=F(19), fill='#17191a', anchor='mm')
    d.text((200, 79), texto, font=F(69 if not merco else 73), fill='#141516', anchor='mm')
    d.rectangle((2, 2, 397, 127), outline='#2a2c2d', width=3)
    a = np.asarray(im).astype(np.float32)[::-1] / 255
    bi = bpy.data.images.new(nome, 400, 130)
    bi.pixels.foreach_set(np.dstack([a, np.ones((130, 400), np.float32)]).ravel())
    bi.pack()
    g = No(nome)
    q = g.sep(g.obj())
    x = g.m('ADD', g.m('MULTIPLY', q[1], g.m('MULTIPLY', g.m('SIGN', q[0]), 2.5)), .5)
    t = g.imagem(bi, g.junta(x, g.m('ADD', g.m('MULTIPLY', q[2], 1 / .13), .5), 0.0))[0]
    return g.saida(g.principled(t, .35))


def carro(nome, cor, col, loc, rot, vel=.1, metal=.35, roda='calota', placa=True, faixa=None, oname=None):
    """instancia o carro com a frente apontando para +X local girado por rot (rad)."""
    if nome not in _malhas:
        _malhas[nome] = _constroi(nome)
    d = _malhas[nome]
    e = d['e']
    L_, W = e['L'], e['W']
    # referencial: frente em +X, centro na origem
    ch = f'{nome}_{cor}_{vel}'
    me = bpy.data.meshes.get('car_' + ch)
    if me is None:
        m = Malha()
        v = d['v'].copy()
        v[:, 0] = L_ / 2 - v[:, 0]
        m.add(v, d['f'][:, ::-1], 0, smooth=True)
        me = m.mesh('car_' + ch, (mat_carro(cor, metal, vel, faixa, [L_ / 2 - q for q in e['portas']], e['ombro'], e),))
        for k in ('dv', 'dl', 'df', 'dc'):
            at = me.attributes.new(k, 'FLOAT', 'POINT')
            if len(me.vertices) == len(d[k]):
                at.data.foreach_set('value', d[k].astype(np.float32))
        m2 = Malha()
        X = lambda x: L_ / 2 - x
        r = e['rr']
        for ex in e['eixo']:
            for s in (-1, 1):
                _roda(m2, X(ex), s * (W / 2 - .125), r, r, .185, s, roda)
        m2.caixa((0, 0, .27), (L_ * .80, W * .72, .12), 1)
        for ex in e['eixo']:
            m2.caixa((X(ex), 0, r + .12), (.85, W * .80, .36), 1)
        zp = {'kombi': .62, 'fusca': .74, 'picape': .66}.get(nome, .62 if e.get('quadrado') else .72)
        for q in e['portas'][1:]:
            for s_ in (-1, 1):
                m2.caixa((X(q - .13), s_ * (W / 2 - .008), e['ombro'] - .10), (.15, .035, .032), 5)
        # retrovisores
        xr, zr = X(e['jan'][0][0] + .16), e['jan'][0][1] + .06
        a = np.linspace(0, TAU, 14, endpoint=False)
        b = np.linspace(-math.pi / 2, math.pi / 2, 8)
        for s in (-1, 1):
            P = np.stack([xr + .055 * np.cos(b)[None] * np.cos(a)[:, None], np.broadcast_to(s * (W / 2 + .06) + .10 * np.sin(b), (14, 8)), zr + .065 * np.cos(b)[None] * np.sin(a)[:, None]], -1)
            m2.grade(P, 5 if e.get('quadrado') or nome in ('kombi', 'fusca') else 6, fecha_u=True, inv=True)
        if e.get('rack'):
            zt = 1.44
            for s in (-1, 1):
                p = np.array([(X(1.95), s * .54, zt - .02), (X(2.05), s * .545, zt + .055), (X(3.4), s * .545, zt + .055), (X(3.55), s * .54, zt - .05)])
                m2.cabo(p, .016, 6, 5)
        if nome in ('fusca', 'kombi'):               # para-choques cromados / de ferro
            for x_ in (L_ / 2 + (-.02 if nome == 'fusca' else .02), -L_ / 2 + (.10 if nome == 'fusca' else -.02)):
                q = np.linspace(-1, 1, 16)
                sg = 1 if x_ > 0 else -1
                m2.cabo(np.c_[x_ - sg * .16 * np.abs(q) ** 3, q * W * .46, np.full(16, .47)], .055, 8, 7)
        if nome == 'picape':
            m2.caixa((-L_ / 2 - .04, 0, .52), (.14, W * .96, .16), 7)
            for t in np.linspace(-.6, .6, 5):
                m2.tubo((X(3.62), t, 1.12), (X(3.62), t, 1.66), .017, n=6, mat=5)
            m2.tubo((X(3.62), -.66, 1.66), (X(3.62), .66, 1.66), .024, n=6, mat=5)
        # peças: emblema, limpador, régua da placa, escapamento, para-barros, brake light, antena
        vx, vy, vz = d['v'].T
        def tz(y, z):                                # superfície traseira na altura z (x do referencial do carro)
            k = (np.abs(vy - y) < .03) & (np.abs(vz - z) < .03) & (vx > L_ * .5)
            return X(vx[k].max()) if k.any() else -L_ / 2
        zv = e['tras'][0][1]
        yv = e['tras'][1][0]
        if nome not in ('fusca', 'kombi', 'picape'):
            zt_ = max(q[1] for q in e['tras'])
            zp_ = .62 if e.get('quadrado') else .725
            m2.caixa((tz(0, zp_ + .095) - .008, 0, zp_ + .095), (.030, .50, .040), 5)                               # régua com luz da placa
            ze = (zv + zp_ + .115) / 2
            xe_ = tz(0, ze)
            if ze + .045 < zv:
                q = np.linspace(0, TAU, 25)
                m2.cabo(np.c_[np.full(25, xe_ - .006), .040 * np.cos(q), ze + .040 * np.sin(q)], .006, 6, 7)          # emblema redondo cromado
                m2.tubo((xe_ + .01, 0, ze), (xe_ - .003, 0, ze), .037, n=20, mat=5)
            if nome != 'gol':
                q = np.linspace(.0, .62, 9)
                ys = q * yv
                zs_ = zv + .035 + .055 * q
                m2.cabo(np.array([(tz(a_, b_) - .014, a_, b_) for a_, b_ in zip(ys, zs_)]), .0075, 6, 5)              # limpador traseiro
                m2.tubo((tz(0, zv + .02) + .01, 0, zv + .02), (tz(0, zv + .02) - .022, 0, zv + .02), .018, n=12, mat=5)
            m2.caixa((tz(0, zt_ + .022) - .002, 0, zt_ + .022), (.03, .24, .020), 8)                                 # brake light
            m2.tubo((-L_ / 2 + .20, -.42, .235), (-L_ / 2 + .015, -.42, .225), .024, n=14, mat=7)                    # escapamento
            m2.tubo((-L_ / 2 + .018, -.42, .2252), (-L_ / 2 + .012, -.42, .2249), .019, n=14, mat=5)
            m2.tubo((X(e['jan'][1][0] + .10), 0, max(q_[1] for q_ in e['lado']) - .01), (X(e['jan'][1][0] + .55), 0, max(q_[1] for q_ in e['lado']) + .30), .004, .002, n=5, mat=5)
            if not e.get('quadrado'):
                for s_ in (-1, 1):
                    m2.caixa((tz(s_ * .60, .36) - .001, s_ * .60, .36), (.014, .16, .030), 8)                          # refletores no para-choque
        for ex in e['eixo'][1:]:
            for s_ in (-1, 1):
                m2.caixa((X(ex + e['rr'] + .075), s_ * (W / 2 - .13), .24), (.012, .20, .20), 5)                       # para-barros
        if nome == 'picape':
            m2.caixa((-L_ / 2 - .115, 0, .52), (.006, .50, .15), 5)
            m2.caixa((-L_ / 2 - .04, 0, .604), (.13, W * .90, .012), 5)
            m2.caixa((tz(0, .98) - .004, 0, .98), (.02, .22, .055), 5)
            for z_ in (.76, .90):
                m2.caixa((tz(0, z_) - .001, 0, z_), (.012, 1.24, .012), 6)
        # limpador e maçanetas
        me2 = m2.mesh('car2_' + ch, (me.materials[0], M.borracha('#141414'), M.metal('#a9adb0', rug=.35, sujo=vel), M.borracha('#101112'), M.pintura('#b8bcbe', rug=.4), M.borracha('#1a1b1c', .5),
                                     M.pintura(cor, rug=.3, sujo=vel * .5), M.metal('#c4c7c9', rug=.18, sujo=vel), M.borracha('#8c0c10', .18)))
        me['par'] = me2.name
    me2 = bpy.data.meshes[me['par']]
    o = bpy.data.objects.new(oname or f'carro_{nome}', me)
    o2 = bpy.data.objects.new((oname or f'carro_{nome}') + '_r', me2)
    pecas = [o, o2]
    if placa:
        _n[0] += 1
        merco = nome == 'argo'
        txt = f'TBT{(_n[0] * 3) % 10}A{(_n[0] * 37) % 90 + 10}' if merco else f'TBT-{(_n[0] * 1373 + 2003) % 9000 + 1000}'
        zp = {'kombi': .62, 'fusca': .74, 'picape': .52}.get(nome, .62 if e.get('quadrado') else .725)
        c, s_ = math.cos(rot), math.sin(rot)
        for x_, z_ in ((-L_ / 2 - .014 + (.17 if nome == 'fusca' else -.108 if nome == 'picape' else 0), zp), (L_ / 2 + .03, .42)):
            mp = Malha()
            mp.caixa((math.copysign(.0001, x_), 0, 0), (.016, .40, .13), 0)
            op = bpy.data.objects.new((oname or f'carro_{nome}') + '_p', mp.mesh('placa_c', (_mat_placa(txt, merco),)))
            col.objects.link(op)
            op.location = (loc[0] + c * x_, loc[1] + s_ * x_, loc[2] + z_)
            op.rotation_euler = (0, 0, rot)
            pecas.append(op)
    for q in (o, o2):
        col.objects.link(q)
        q.location = loc
        q.rotation_euler = (0, 0, rot)
    return tuple(pecas)


def limpa():
    _malhas.clear()
