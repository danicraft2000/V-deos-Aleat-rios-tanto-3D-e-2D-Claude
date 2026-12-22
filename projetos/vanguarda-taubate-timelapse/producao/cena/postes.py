"""Postes, transformador, luminárias, caixas e o emaranhado de fios (cresce com os anos)."""
import math
import numpy as np
from .malha import Malha, norm, TAU, perfil_ret, suave
from .terreno import cota
from . import materiais as M

A = [(-88, -13.35), (-52, -13.35), (-17.4, -13.35), (21.6, -13.3), (55, -13.35), (92, -13.35)]
B = [(21.6, -13.3), (8.55, 9.2), (6.9, 37.5), (5.0, 66), (3.5, 96)]


def poste(m, x, y, h=9.6, madeira=False, trafo=False, lamp=None, caixas=False, base_branca=True, ang=0.0):
    """mats: 0 concreto/madeira, 1 ferragem escura, 2 isolador, 3 caixa/trafo, 4 luminária, 5 caiação"""
    z = float(cota(x, y))
    if madeira:
        m.tubo((x, y, z - .3), (x + .06, y + .04, z + h * .86), .13, .09, 10, 0)
        hh = h * .86
    else:
        m.tubo((x, y, z - .3), (x, y, z + h), .17, .105, 14, 0)
        if base_branca:
            m.tubo((x, y, z - .2), (x, y, z + 1.55), .176, .168, 14, 5, caps=False)
        hh = h
    ca, sa = math.cos(ang), math.sin(ang)
    p = np.array([-sa, ca])                       # cruzeta perpendicular à rede
    zc = z + hh - .28
    m.perfil((x - p[0] * 1.05, y - p[1] * 1.05, zc), (x + p[0] * 1.05, y + p[1] * 1.05, zc), perfil_ret(.10, .12), 0 if madeira else 1)
    for s in (-.95, .0, .95):
        q = (x + p[0] * s, y + p[1] * s)
        m.tubo((*q, zc + .06), (*q, zc + .26), .035, .05, 8, 2)
    for k in range(4):
        zz = z + hh - 1.75 - .22 * k
        m.tubo((x - p[0] * .16, y - p[1] * .16, zz), (x - p[0] * .28, y - p[1] * .28, zz), .035, .045, 7, 2)
        m.caixa((x - p[0] * .15, y - p[1] * .15, zz), (.05, .05, .12), 1)
    if trafo:
        c = np.array([x, y]) + p * -.62
        zt = z + hh - 3.4
        m.tubo((*c, zt - .5), (*c, zt + .5), .36, n=18, mat=3)
        for k in range(16):
            a = k * TAU / 16
            m.caixa((c[0] + .42 * math.cos(a), c[1] + .42 * math.sin(a), zt), (.13, .012, .86), 3, rot=a)
        for s in (-.16, 0, .16):
            m.tubo((c[0] + ca * s, c[1] + sa * s, zt + .5), (c[0] + ca * s, c[1] + sa * s, zt + .82), .035, .02, 7, 2)
    if lamp is not None:
        d = np.array([math.cos(lamp), math.sin(lamp)])
        zz = z + hh * .70
        pts = suave([(x, y, zz), (x + d[0] * .9, y + d[1] * .9, zz + 1.0), (x + d[0] * 2.3, y + d[1] * 2.3, zz + 1.45)], 12)
        m.cabo(pts, .028, 7, 1)
        e = pts[-1]
        m.caixa((e[0] + d[0] * .30, e[1] + d[1] * .30, e[2]), (.66, .24, .13), 4, rot=lamp)
        m.caixa((e[0] + d[0] * .32, e[1] + d[1] * .32, e[2] - .08), (.44, .19, .06), 2, rot=lamp)
    if caixas:
        for dz, s in ((-4.9, .30), (-5.3, -.32)):
            m.caixa((x + p[0] * s, y + p[1] * s, z + hh + dz), (.34, .42, .62), 3, rot=ang)
        for i in range(5):
            r = np.random.default_rng(i)
            a = r.uniform(0, TAU)
            q = suave([(x + .2 * math.cos(a), y + .2 * math.sin(a), z + hh - 3.0), (x + .42 * math.cos(a + .4), y + .42 * math.sin(a + .4), z + hh - 4.0), (x + .22 * math.cos(a + .7), y + .22 * math.sin(a + .7), z + hh - 5.0)], 12)
            m.cabo(q, .012, 4, 1)
    return z, hh, p


def _vao(m, a, b, sag, r, mat, n=22, rng=None, bagunca=0.0):
    t = np.linspace(0, 1, n)
    a, b = np.asarray(a, float), np.asarray(b, float)
    q = a + (b - a) * t[:, None]
    q[:, 2] -= sag * 4 * t * (1 - t)
    if bagunca and rng is not None:
        k = np.interp(t, np.linspace(0, 1, 7), rng.normal(0, bagunca, 7))
        q[:, 2] += k * np.sin(np.pi * t)
    m.cabo(q, r, 4, mat)


def ancora(ano, poste_, perto, alcance=9.0):
    """ponto da parede (logo abaixo do beiral) da casa mais próxima de `perto`, no lado voltado para o poste."""
    from .casas import dados, FORA
    p, melhor = np.array(poste_, float), None
    for b in dados():
        if b['ano'] > ano or b['i'] in FORA:
            continue
        R = np.array(b['ret'], float)
        c, d0 = R.mean(0), 1e9
        for i in range(4):
            u, v = R[i], R[(i + 1) % 4]
            q = lambda z: u + (v - u) * np.clip((z - u) @ (v - u) / ((v - u) @ (v - u)), .06, .94)
            d0 = min(d0, float(np.linalg.norm(q(np.array(perto, float)) - perto)))
        if d0 < alcance and (melhor is None or d0 < melhor[0]):
            lados = [(float(np.linalg.norm(q_ - p)), q_) for i in range(4) for q_ in [(lambda u, v: u + (v - u) * np.clip((p - u) @ (v - u) / ((v - u) @ (v - u)), .06, .94))(R[i], R[(i + 1) % 4])]]
            q_ = min(lados, key=lambda w: w[0])[1]
            zb = float(np.mean([float(cota(*w)) for w in R])) + .25
            melhor = (d0, (*(q_ + (c - q_) / np.linalg.norm(c - q_) * .06), zb + 2.6), b['i'])
    return melhor and melhor[1]


def rede(ano, col):
    """postes + fiação da época."""
    m, f = Malha(), Malha()
    rng = np.random.default_rng(11)
    n_tel = {1980: 0, 1988: 1, 1998: 4, 2003: 6, 2011: 10, 2026: 17}[ano]
    n_bt = {1980: 0, 1988: 3, 1998: 4, 2003: 4, 2011: 4, 2026: 4}[ano]
    n_mt = {1980: 2, 1988: 3}.get(ano, 3)
    mad = ano <= 1988
    linhas = [A, B] if ano >= 1988 else [A]
    feito = {}
    for li, L_ in enumerate(linhas):
        for i, (x, y) in enumerate(L_):
            if (x, y) in feito:
                continue
            ang = 0.0 if li == 0 else math.radians(95)
            lamp = None
            if ano >= 1988:
                lamp = -math.pi / 2 + (.25 if x < 0 else -.2) if li == 0 else 0.0
            feito[(x, y)] = poste(m, x, y, 9.8, mad, trafo=(ano >= 1988 and li == 0 and i == 2), lamp=lamp, caixas=(ano >= 2011 and li == 1 and i == 1), ang=ang)
        for i in range(len(L_) - 1):
            a, b = L_[i], L_[i + 1]
            (za, ha, pa), (zb, hb, pb) = feito[a], feito[b]
            for s in (-.95, 0, .95)[:n_mt]:
                _vao(f, (a[0] + pa[0] * s, a[1] + pa[1] * s, za + ha), (b[0] + pb[0] * s, b[1] + pb[1] * s, zb + hb), .55, .007, 0)
            for k in range(n_bt):
                _vao(f, (a[0] - pa[0] * .28, a[1] - pa[1] * .28, za + ha - 1.75 - .22 * k), (b[0] - pb[0] * .28, b[1] - pb[1] * .28, zb + hb - 1.75 - .22 * k), .5, .008, 0)
            for k in range(n_tel):
                r = float(rng.choice([.008, .010, .012, .016, .026] if ano >= 2003 else [.010, .02]))
                h0 = -3.0 - rng.uniform(0, .75 if ano < 2011 else 1.15)
                _vao(f, (a[0] - pa[0] * .2, a[1] - pa[1] * .2, za + ha + h0), (b[0] - pb[0] * .2, b[1] - pb[1] * .2, zb + hb + h0 + rng.normal(0, .12)), rng.uniform(.45, 1.15), r, 0, rng=rng, bagunca=.10 if ano >= 2011 else .03)
            if ano >= 2011:                 # sobras de cabo enroladas
                for _ in range(1 if ano == 2011 else 3):
                    t = rng.uniform(.06, .3) if rng.random() < .5 else rng.uniform(.7, .94)
                    c = np.array([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t + 9.8 - 3.6 - 2.2 * t * (1 - t) - .25])
                    an = np.linspace(0, TAU * 3, 40)
                    dx = norm(np.array([b[0] - a[0], b[1] - a[1], 0]))
                    rr = .15 + .015 * np.sin(an * 2.3)
                    f.cabo(c + dx * (rr * np.cos(an))[:, None] + np.array([0, 0, 1]) * (rr * np.sin(an))[:, None] + rng.normal(0, .004, (40, 3)), .009, 4, 0)
    if ano >= 1998:                         # ramais: do poste até a parede de uma construção que existe naquele ano
        for k0, dest in ((2, [((-6, -3.6, 4.6) if ano < 2003 else (-3.66, -3.1, 4.75), 1), ((3.0, -3.6, 5.4), 2), ((-10, -25.5), 1), ((-24, -26), 1)]),
                         (3, [((12, -26), 1)])):
            z1, h1, _ = feito[A[k0]]
            for d, k in dest:
                d = d if len(d) == 3 else ancora(ano, A[k0], d)
                if d is None:
                    continue
                for j in range(k if ano < 2011 else k + 1):
                    _vao(f, (A[k0][0], A[k0][1], z1 + h1 - 2.4 - .2 * j), (d[0], d[1], d[2] - .1 * j), .5, .008, 0)
    from .vegetacao import mat_casca
    c0 = mat_casca('poste_mad', '#5b4a39', '#7d6a55', 7, .12, .6) if mad else M.concreto('#9d978b', sujo={1998: .35, 2003: .4, 2011: .55, 2026: .8}.get(ano, .4), relevo=.2)
    o1 = m.obj('postes', (c0, M.metal('#4b4a48', rug=.7, sujo=.5, m=.6), M.pintura('#cfcdc4', rug=.3), M.pintura('#8b908f', sujo=.4), M.pintura('#b2b5b3', sujo=.3),
                          M.pintura('#dbd8cd', sujo={2026: .75}.get(ano, .35), relevo=.3)), col)
    o2 = f.obj('fios', (M.borracha('#131313', .6),), col)
    return o1, o2, feito


def placa_proibido(col, ano):
    """placa 'proibido estacionar' no poste (foto 2)."""
    from .nos import No, srgb
    x, y = -17.4, -13.35
    z = float(cota(x, y)) + 2.95
    g = No('placaE')
    u = g.sep(g.uv())
    dx, dy = g.m('SUBTRACT', u[0], .5), g.m('SUBTRACT', u[1], .5)
    r = g.m('SQRT', g.m('ADD', g.m('MULTIPLY', dx, dx), g.m('MULTIPLY', dy, dy)))
    c = g.mix(g.faixa(r, .385, .395), srgb('#ecebe6'), srgb('#c3181f'))
    # letra E
    def cx(a, b, c_, d):
        return g.m('MULTIPLY', g.m('MULTIPLY', g.m('GREATER_THAN', u[0], a), g.m('LESS_THAN', u[0], b)), g.m('MULTIPLY', g.m('GREATER_THAN', u[1], c_), g.m('LESS_THAN', u[1], d)))
    E = g.m('MAXIMUM', cx(.36, .45, .26, .74), g.m('MAXIMUM', cx(.36, .66, .26, .345), g.m('MAXIMUM', cx(.36, .62, .46, .54), cx(.36, .66, .655, .74))))
    c = g.mix(E, c, srgb('#151515'))
    diag = g.m('MULTIPLY', g.m('LESS_THAN', g.m('ABSOLUTE', g.m('ADD', dx, dy)), .055), g.m('LESS_THAN', r, .39))
    c = g.mix(diag, c, srgb('#c3181f'))
    mt = g.saida(g.principled(c, .4))
    m = Malha()
    a = np.linspace(0, TAU, 33)[:-1]
    R = .27
    c0 = np.array([x + .02, y - .21, z])
    v = c0 + np.c_[R * np.cos(a), np.zeros(32), R * np.sin(a)]
    vv = np.vstack([v, c0])
    uv = np.vstack([np.c_[.5 + .5 * np.cos(a), .5 + .5 * np.sin(a)], [.5, .5]])
    i = np.arange(32)
    m.add(vv, np.c_[i, (i + 1) % 32, np.full(32, 32)], 0, uv)
    m.add(vv + [0, .006, 0], np.c_[(i + 1) % 32, i, np.full(32, 32)], 1, uv)
    return m.obj('placaE', (mt, M.metal('#888b8d')), col)
