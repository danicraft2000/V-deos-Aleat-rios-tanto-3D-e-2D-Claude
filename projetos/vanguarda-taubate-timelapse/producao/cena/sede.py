"""A sede por época: base da torre, muros, portões com a faixa, letreiro, prédio, pátio."""
import math
import os
import numpy as np
from .malha import Malha, suave, reamostra, perfil_I, perfil_ret, norm, TAU, objeto
from .nos import No, srgb
from . import materiais as M, letreiro as L
from .terreno import cota

HM = 2.95                      # topo do muro (nível constante)
ESPM = .40
P_FRENTE = [(-9.15, -9.75), (-8.80, -8.6), (-8.05, -7.35), (-6.8, -6.25), (-4.9, -5.45), (-2.4, -5.0), (.5, -4.78),
            (3.1, -4.62), (4.8, -4.25), (5.8, -3.4), (6.25, -2.0), (6.28, .5), (6.2, 3.0), (6.12, 5.0)]
P_55 = [(-18.2, 10.6), (-18.15, 6.0), (-18.05, 1.5), (-18.0, -2.0), (-17.7, -4.6), (-16.9, -6.9), (-15.4, -8.7), (-13.4, -9.7),
        (-11.7, -9.98), (-10.65, -9.85)]
P_LESTE = [(6.05, 7.5), (6.0, 11.0), (5.92, 16.9)]
P_NORTE = [(5.92, 16.95), (-6, 16.5), (-18.2, 16.0)]
P_CANTEIRO = [(1.75, -11.95), (3.6, -11.95), (5.4, -11.3), (6.9, -10.0), (7.85, -8.1), (8.2, -5.6), (8.1, -2.5), (7.8, .5), (7.4, 3.0), (7.05, 4.9)]


def mat_muro(estado):
    """branco 2003 -> encardido 2011 -> abandonado 2026. UV = (metros ao longo, altura do chão)."""
    par = {'novo': ('#f1f0ec', .05, .05, 0, 0), 2011: ('#e9e7e0', .22, .28, .0, .05), 2026: ('#d3cec0', .92, .95, .8, .8),
           'reboco': ('#a39d91', .15, .15, 0, .0)}[estado]
    cor, mofo, barro, descasca, trinca = par
    g = No(f'muro_{estado}')
    uv, p = g.uv(), g.pos()
    s = g.sep(uv)
    z = g.sep(p)[2]
    topo = g.m('SUBTRACT', HM, z)
    n1 = g.ruido(uv, .8, 6, .6)
    n2 = g.ruido(uv, 9, 6, .68)
    fino = g.ruido(p, 120, 3, .7)
    esc1 = g.ruido(g.mapa(uv, (3.6, .16, 1)), 1.0, 6, .66)
    esc2 = g.ruido(g.mapa(uv, (15, .30, 1), (3, 1, 0)), 1.0, 5, .62)
    c = g.mix(g.faixa(n1, .3, .75), srgb(cor), tuple(x * .93 for x in srgb(cor)))
    # escorridos escuros a partir do topo
    quanto = g.m('ADD', g.m('MULTIPLY', esc1, .75), g.m('MULTIPLY', esc2, .45))
    lim = g.m('ADD', .60 if estado != 2026 else .50, g.m('MULTIPLY', topo, .115 if estado != 2026 else .085))
    f = g.faixa(quanto, lim, g.m('ADD', lim, .20))
    c = g.mix(g.m('MULTIPLY', f, mofo), c, (.055, .052, .043))
    c = g.mix(g.m('MULTIPLY', g.faixa(topo, .0, g.m('ADD', .10, g.m('MULTIPLY', n2, .30)), 1, 0), min(.9, mofo * .9)), c, (.045, .043, .036))
    # respingo de terra embaixo
    h = g.m('SUBTRACT', s[1], g.m('MULTIPLY', n1, .55))
    c = g.mix(g.m('MULTIPLY', g.faixa(h, -.30, .32, 1, 0), barro), c, srgb('#a5713f'))
    c = g.mix(g.m('MULTIPLY', g.faixa(h, -.30, .02, 1, 0), barro * .7), c, srgb('#3f3a28'))
    c = g.mix(.06, c, n2, 'OVERLAY')
    alt = g.m('MULTIPLY', fino, .25)
    rug = .72
    if descasca:
        d = g.faixa(g.m('ADD', g.m('MULTIPLY', n2, .5), g.m('MULTIPLY', g.ruido(uv, 1.7, 5, .6, .4), .62)), .665, .675)
        c = g.mix(g.m('MULTIPLY', d, descasca), c, g.mix(n2, srgb('#8d8778'), srgb('#6f6a5e')))
        alt = g.m('SUBTRACT', alt, g.m('MULTIPLY', d, .6))
        # musgo perto do chão
        mu = g.faixa(g.m('SUBTRACT', g.m('MULTIPLY', n2, .9), s[1]), .12, .42)
        c = g.mix(g.m('MULTIPLY', mu, .75), c, srgb('#3e4a22'))
    if trinca:
        w = g.vm('ADD', uv, g.vm('SCALE', g.ruido(uv, 2.2, 5, .6, cor=True)))
        e = g.voronoi(w, .42, 'DISTANCE_TO_EDGE')
        tr = g.m('MULTIPLY', g.faixa(e, .0015, .0055, 1, 0), g.faixa(n1, .42, .58))
        c = g.mix(g.m('MULTIPLY', tr, trinca), c, (.05, .045, .04))
        alt = g.m('SUBTRACT', alt, g.m('MULTIPLY', tr, 1.2))
    return g.saida(g.principled(c, rug, 0, g.bump(alt, .22, .006)))


def mat_bloco():
    """bloco de concreto aparente (obra)."""
    g = No('bloco')
    uv = g.uv()
    t = g.tijolo(uv, srgb('#99958b'), srgb('#7e7a72'), srgb('#b0aba0'), 1.0, .40, .20, .008)
    n = g.ruido(g.pos(), 45, 5, .7)
    c = g.mix(.35, t[0], n, 'OVERLAY')
    a = g.m('ADD', g.m('MULTIPLY', t[1], -.7), g.m('MULTIPLY', n, .4))
    return g.saida(g.principled(c, .93, 0, g.bump(a, .5, .01)))


def mat_chapisco():
    """muro chapiscado amarelado de 1998, com umidade."""
    g = No('chapisco')
    uv, p = g.uv(), g.pos()
    s = g.sep(uv)
    n1 = g.ruido(uv, .7, 6, .62)
    gr = g.ruido(p, 26, 7, .78)
    gr2 = g.voronoi(p, 34, 'F1')
    esc = g.ruido(g.mapa(uv, (2.8, .2, 1)), 1.0, 6, .66)
    c = g.mix(g.faixa(n1, .3, .7), srgb('#a89a72'), srgb('#8b8063'))
    c = g.mix(g.m('MULTIPLY', gr, .6), c, srgb('#5d5442'))
    c = g.mix(g.m('MULTIPLY', g.faixa(esc, .46, .74), .75), c, srgb('#3b352b'))
    c = g.mix(g.faixa(g.m('SUBTRACT', s[1], g.m('MULTIPLY', n1, .8)), -.35, .22, .85, 0), c, srgb('#51402b'))
    return g.saida(g.principled(c, .95, 0, g.bump(g.m('SUBTRACT', gr, g.m('MULTIPLY', gr2, .5)), .9, .022)))


CORES_FAIXA = [(0.0, '#d9306f'), (.10, '#e23a3c'), (.24, '#ee6a2c'), (.38, '#f4a52f'), (.50, '#f2d640'), (.62, '#a4cc46'),
               (.73, '#3fae5a'), (.84, '#2fa7b5'), (.93, '#3795dc'), (1.0, '#3f86dd')]


def mat_faixa(estado):
    """arco-íris de 2003; em 2011 sobra só o metal claro."""
    g = No(f'faixa_{estado}')
    v = g.sep(g.uv())[1]
    if estado == 'arcoiris':
        c = g.rampa(v, [(a, srgb(b)) for a, b in CORES_FAIXA])
        return g.saida(g.principled(c, .28, 0, None, coat=.5, coat_rug=.12))
    if estado == 2011:
        n = g.ruido(g.mapa(g.uv(), (40, 2, 1)), 1, 4)
        c = g.mix(g.faixa(n, .3, .7), srgb('#b9bfc6'), srgb('#9aa3ae'))
        return g.saida(g.principled(c, .34, .85))
    n = g.ruido(g.pos(), 9, 6, .65)
    c = g.mix(g.faixa(n, .4, .62), srgb('#8d8e8a'), srgb('#5e5a50'))
    c = g.mix(g.faixa(g.ruido(g.pos(), 21, 5), .60, .66), c, srgb('#7d4a2a'))
    return g.saida(g.principled(c, .7, .3))


def mat_portao(estado):
    g = No(f'portao_{estado}')
    p = g.pos()
    vel = estado == 2026
    n = g.ruido(p, 1.6, 6, .6)
    e = g.ruido(g.mapa(p, (11, 11, .5)), 1, 5, .6)
    c = g.mix(g.faixa(n, .3, .8), srgb('#33363b'), srgb('#3f4349'))
    if vel:
        c = g.mix(g.m('MULTIPLY', g.faixa(e, .45, .75), .55), c, srgb('#6f6a60'))
        fr = g.faixa(g.m('ADD', g.m('MULTIPLY', g.ruido(p, 13, 6, .7), .6), g.m('MULTIPLY', e, .4)), .53, .58)
        c = g.mix(fr, c, g.mix(g.ruido(p, 50, 3), srgb('#4c2412'), srgb('#8a4a22')))
        return g.saida(g.principled(c, .75, 0, g.bump(n, .15, .01)))
    c = g.mix(g.m('MULTIPLY', g.faixa(e, .55, .85), .15), c, srgb('#77756d'))
    return g.saida(g.principled(c, .42, 0, g.bump(n, .05, .01), coat=.15, coat_rug=.3))


def mat_base(ano):
    g = No(f'base_{ano}')
    p = g.pos()
    n = g.ruido(p, .9, 6, .6)
    e = g.ruido(g.mapa(p, (8, 8, .35)), 1, 6, .64)
    vel = {2003: .10, 2011: .32, 2026: .85}[ano]
    c = g.mix(g.faixa(n, .3, .8), srgb('#14191c'), srgb('#1f272a'))
    c = g.mix(g.m('MULTIPLY', g.faixa(e, .42, .78), vel * .75), c, srgb('#59605c'))
    if ano == 2026:
        fr = g.faixa(g.m('ADD', g.m('MULTIPLY', g.ruido(p, 11, 6, .7), .55), g.m('MULTIPLY', e, .45)), .545, .60)
        c = g.mix(g.m('MULTIPLY', fr, .85), c, srgb('#5b2e18'))
    return g.saida(g.principled(c, .45 + vel * .3, 0, g.bump(n, .04, .01)))


# --------------------------------------------------------------------- muros
def muro(path, h=HM, esp=ESPM, incl0=0.0, incl1=0.0, n=70, nz=10, zb=None, fundo=.25, mat=0, mat_topo=None, faixa=None):
    """parede curva; incl0/incl1 = recuo do topo (m) no começo/fim (ponta inclinada). faixa: Malha que recebe a tira da ponta."""
    p = suave(path, 400)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    Lt = s[-1]
    t = np.linspace(0, 1, n)
    zt = np.full(n, h)
    m = Malha()
    tz = np.linspace(0, 1, nz)
    tan = norm(np.gradient(p, axis=0))
    nor = np.c_[tan[:, 1], -tan[:, 0]]              # lado de fora = direita do caminho

    def pt(si, lado):
        x = np.interp(si, s, p[:, 0]) + lado * np.interp(si, s, nor[:, 0])
        y = np.interp(si, s, p[:, 1]) + lado * np.interp(si, s, nor[:, 1])
        return x, y
    base = cota(*pt(t * Lt, 0)) if zb is None else np.full(n, zb)
    P = {}
    for nome, lado in (('fora', 0.0), ('dentro', -esp)):
        G = np.zeros((n, nz, 3))
        U = np.zeros((n, nz, 2))
        for k, a in enumerate(tz):
            zz = (base - fundo) * (1 - a) + zt * a
            rel = np.clip((zz - base) / (zt - base), 0, 1)
            s0, s1 = incl0 * rel, Lt - incl1 * rel
            si = s0 + t * (s1 - s0)
            G[:, k, 0], G[:, k, 1] = pt(si, lado)
            G[:, k, 2] = zz
            U[:, k] = np.c_[si, zz - base]
        P[nome] = G
        m.grade(G, mat, U, smooth=True, inv=(nome == 'dentro'))
    F, D = P['fora'], P['dentro']
    m.grade(np.stack([F[:, -1], D[:, -1]], 1), mat, smooth=False)
    for i, inv in ((0, True), (-1, False)):
        m.grade(np.stack([F[i], D[i]], 0), mat, np.stack([np.c_[np.zeros(nz), F[i][:, 2]], np.c_[np.full(nz, esp), F[i][:, 2]]], 0), smooth=False, inv=not inv)
    # rufo escuro
    if mat_topo is not None:
        a, b = F[:, -1].copy(), D[:, -1].copy()
        v = norm(a - b) * .035
        a, b = a + v, b - v
        up = np.array([0, 0, .055])
        m.grade(np.stack([a, a + up, b + up, b, a], 1), mat_topo, smooth=False)
        for i in (0, -1):
            m.add([a[i], b[i], b[i] + up, a[i] + up], [[0, 1, 2, 3]] if i else [[3, 2, 1, 0]], mat_topo)
    if faixa is not None:
        for inc, i in ((incl0, 0), (incl1, -1)):
            if not inc:
                continue
            f, d = F[i], D[i]
            c0, c1 = f + (d - f) * .13, f + (d - f) * .87
            nr = norm(np.cross(c0[-1] - c0[0], c1[0] - c0[0]))
            fora = (F[i] - F[1 if i == 0 else -2]).mean(0)
            nr = nr if nr @ fora > 0 else -nr
            c0, c1 = c0 + nr * .008, c1 + nr * .008
            z = (c0[:, 2] - base[i]) / (h - base[i])
            faixa.grade(np.stack([c0, c1], 0), 0, np.stack([np.c_[np.zeros(nz), z], np.c_[np.ones(nz), z]], 0), smooth=False, inv=(nr @ np.cross(c1[0] - c0[0], c0[-1] - c0[0]) < 0))
    return m


def rolo_farpado(path, z=HM + .16, r=.16, passo=.085):
    """concertina + hastes de cerca elétrica sobre o muro. mats 0 arame, 1 haste, 2 isolador."""
    m = Malha()
    p = suave(path, 600)
    L_ = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
    n = int(L_ / passo * 9)
    q = reamostra(p, n)
    a = np.arange(n) * TAU / 9
    rng = np.random.default_rng(1)
    rr = r * (1 + .12 * np.interp(np.arange(n), np.arange(0, n + 40, 40), rng.normal(size=len(np.arange(0, n + 40, 40)))))
    t = norm(np.gradient(q, axis=0))
    nn = np.c_[-t[:, 1], t[:, 0]]
    c = np.c_[q[:, 0] - nn[:, 0] * -.2 + nn[:, 0] * rr * np.cos(a), q[:, 1] - nn[:, 1] * -.2 + nn[:, 1] * rr * np.cos(a), z + rr * np.sin(a)]
    m.cabo(c, .0035, 3, 0)
    k = max(2, int(L_ / 2.6))
    h = reamostra(p, k)
    th = norm(np.gradient(h, axis=0))
    nh = np.c_[-th[:, 1], th[:, 0]]
    h = h + nh * .2
    for i in range(k):
        m.tubo((*h[i], HM), (*h[i], HM + .85), .014, n=6, mat=1)
        for zz in (.30, .48, .66, .80):
            m.tubo((h[i][0], h[i][1], HM + zz - .02), (h[i][0], h[i][1], HM + zz + .02), .026, n=6, mat=2)
    for zz in (.30, .48, .66, .80):
        m.cabo(np.c_[h, np.full(k, HM + zz)], .003, 3, 0)
    return m


def base_torre(ano):
    """caixa de aço preta sob a torre, com plataforma, guarda-corpo, escada e refletores industriais.
    mats: 0 preto, 1 claro galvanizado, 2 armário, 3 refletor, 4 piso"""
    m = Malha()
    a, zt = 3.62, 4.9
    zi = .0
    for x in (-a + .18, a - .18):
        for y in (-a + .18, a - .18):
            m.perfil((x, y, zi), (x, y, zt - .22), perfil_I(.36, .34, .03, .02), 0, up=(0, 1, 0))
    for z, h in ((zt - .16, .32), (2.62, .16), (.2, .3)):
        for p0, p1 in (((-a, -a + .06), (a, -a + .06)), ((a - .06, -a), (a - .06, a)), ((a, a - .06), (-a, a - .06)), ((-a + .06, a), (-a + .06, -a))):
            m.perfil((*p0, z), (*p1, z), perfil_I(h, .20, .025, .02), 0)
    # painéis recuados
    r = a - .20
    for c, s in (((0, -r, 2.45), (2 * r, .04, 4.6)), ((0, r, 2.45), (2 * r, .04, 4.6)), ((-r, 0, 2.45), (.04, 2 * r, 4.6)), ((r, 0, 2.45), (.04, 2 * r, 4.6))):
        m.caixa(c, s, 0)
    m.caixa((0, 0, zt - .02), (2 * a, 2 * a, .05), 4)
    for x in np.arange(-a + 1.2, a - .3, 1.2):
        m.caixa((x, -r - .025, 2.45), (.012, .02, 4.5), 0)
    # guarda-corpo
    hs = np.linspace(-a, a, 6)
    for i in range(4):
        c = [(-a, -a), (a, -a), (a, a), (-a, a)]
        p, q = np.array(c[i], float), np.array(c[(i + 1) % 4], float)
        for dz in (.38, .72, 1.08):
            m.tubo((*p, zt + dz), (*q, zt + dz), .021, n=7, mat=0)
        for t in np.linspace(0, 1, 6)[:-1]:
            x = p + (q - p) * t
            m.tubo((*x, zt), (*x, zt + 1.08), .021, n=7, mat=0)
    # escada com gaiola do lado oeste
    ex, ey = -a - .42, -a + 1.0
    m.caixa((ex + .05, ey, zt - .03), (.85, 1.3, .05), 4)
    for dy in (-.22, .22):
        m.tubo((ex - .35, ey + dy, 0), (ex - .35, ey + dy, zt + 1.1), .022, n=6, mat=0)
    for z in np.arange(.3, zt, .3):
        m.tubo((ex - .35, ey - .22, z), (ex - .35, ey + .22, z), .013, n=5, mat=0, caps=False)
    an = np.linspace(math.pi * .5, math.pi * 1.5, 10)
    for z in np.arange(2.2, zt + 1.2, .75):
        m.cabo(np.c_[ex - .35 + .62 * np.cos(an), ey + .36 * np.sin(an), np.full(10, z)], .014, 4, 0)
    for k in (2, 4, 5, 7):
        x, y = ex - .35 + .62 * math.cos(an[k]), ey + .36 * math.sin(an[k])
        m.tubo((x, y, 2.2), (x, y, zt + 1.15), .010, n=4, mat=0)
    # equipamentos no topo
    m.caixa((-2.55, -2.3, zt + .42), (.5, .42, .8), 2)
    m.caixa((-1.5, -1.8, zt + .72), (.45, .3, .62), 2)
    m.caixa((2.2, 2.0, zt + .55), (.9, .6, 1.05), 2)
    # refletores industriais virados para a torre
    refl = [(.55, -a - .10), (-a - .1, 1.6), (a + .1, .8)]
    for x, y in refl:
        n = 20
        q = np.linspace(0, TAU, n, endpoint=False)
        z = np.array([-.62, -.45, -.44, -.20, .0, .10, .13])
        rr = np.array([.018, .02, .055, .12, .23, .28, .285])
        P = np.stack([x + np.cos(q)[:, None] * rr, y + np.sin(q)[:, None] * rr, np.broadcast_to(zt + .52 + z, (n, 7))], -1)
        m.grade(P, 3, fecha_u=True)
        m.grade(P[:, ::-1] * [1, 1, 1] - [0, 0, .004], 3, fecha_u=True)
        m.tubo((x, y, zt + .06), (x * .97, y * .97, zt + .06), .02, n=5, mat=0)
    return m, [(x, y, zt + .55) for x, y in refl]


def base_concreto(estado):
    """1988/1998: pilares e vigas de concreto com sala de equipamentos embaixo. mats 0 concreto, 1 parede, 2 porta, 3 vidro"""
    m = Malha()
    a, zt = 3.5, 4.9
    for x in (-a + .3, a - .3):
        for y in (-a + .3, a - .3):
            m.caixa((x, y, zt / 2 - .2), (.55, .55, zt + .3), 0)
    for z in (zt - .3, 2.7):
        for c, s in (((0, -a + .3, z), (2 * a - .6, .32, .5)), ((0, a - .3, z), (2 * a - .6, .32, .5)), ((-a + .3, 0, z), (.32, 2 * a - .6, .5)), ((a - .3, 0, z), (.32, 2 * a - .6, .5))):
            m.caixa(c, s, 0)
    m.caixa((0, 0, zt - .08), (2 * a + .3, 2 * a + .3, .16), 0)
    if estado != 'estrutura':
        r = a - .36
        for c, s in (((0, -r, 1.25), (2 * r, .15, 2.6)), ((0, r, 1.25), (2 * r, .15, 2.6)), ((-r, 0, 1.25), (.15, 2 * r, 2.6)), ((r, 0, 1.25), (.15, 2 * r, 2.6))):
            m.caixa(c, s, 1)
        m.caixa((1.6, -r - .09, 1.05), (.95, .05, 2.1), 2)
        for x in (-1.6, -.2):
            m.caixa((x, -r - .08, 1.75), (1.0, .05, .6), 3)
    return m


def predio(p0, p1, h, par=.45, mats=(0, 1, 2), janelas=(), telhado=True):
    """volume com platibanda. mats: parede, rufo, telha"""
    m = Malha()
    x0, y0, x1, y1 = *p0, *p1
    e = .2
    zb = -.4
    for (ax, ay, bx, by) in ((x0, y0, x1, y0 + e), (x0, y1 - e, x1, y1), (x0, y0 + e, x0 + e, y1 - e), (x1 - e, y0 + e, x1, y1 - e)):
        m.caixa(((ax + bx) / 2, (ay + by) / 2, (h + zb) / 2), (bx - ax, by - ay, h - zb), mats[0])
        m.caixa(((ax + bx) / 2, (ay + by) / 2, h + .025), (bx - ax + .06, by - ay + .06, .05), mats[1])
    if telhado:
        # telha ondulada com leve queda
        nx = int((x1 - x0 - 2 * e) / .045)
        xs = np.linspace(x0 + e, x1 - e, nx)
        ys = np.linspace(y0 + e, y1 - e, 6)
        X, Y = np.meshgrid(xs, ys, indexing='ij')
        Z = h - par + .045 * np.cos(xs * TAU / .177)[:, None] + .25 * (np.abs(ys - ys.mean()) / (ys[-1] - ys.mean()) * -1 + 1)[None, :] * .5
        m.grade(np.stack([X, Y, Z], -1), mats[2], np.stack([X, Y], -1))
    return m


def condensadora():
    """ar-condicionado externo de dois ventiladores. mats 0 corpo, 1 grade/hélice escura"""
    m = Malha()
    m.caixa((0, 0, .42), (1.55, .42, .84), 0)
    for x in (-.38, .38):
        for r in (.31, .25, .19, .13, .07):
            a = np.linspace(0, TAU, 21)
            m.cabo(np.c_[x + r * np.cos(a), np.full(21, -.225), .42 + r * np.sin(a)], .004, 3, 1)
        m.tubo((x, -.205, .42), (x, -.213, .42), .31, n=20, mat=1)
        for k in range(8):
            a = k * TAU / 8
            m.tubo((x, -.226, .42), (x + .31 * math.cos(a), -.226, .42 + .31 * math.sin(a)), .004, n=3, mat=1, caps=False)
    return m


def _numero55(col, mt):
    import bpy
    from mathutils import Matrix
    p = suave(P_55, 400)
    k = int(np.argmin(np.hypot(p[:, 0] + 16.3, p[:, 1] + 7.7)))
    t = norm(p[k + 1] - p[k - 1])
    nr = np.array([t[1], -t[0]])
    for i in range(2):
        me, w = L.letra_mesh('5', .22, .025, f'n5_{i}', (mt,))
        o = bpy.data.objects.new(f'num_{i}', me)
        col.objects.link(o)
        q = p[k] + t * (i * (w + .035)) + nr * .018
        dx, fr = np.array([*t, 0]), np.array([*nr, 0])
        M_ = Matrix(((dx[0], 0, fr[0], q[0]), (dx[1], 0, fr[1], q[1]), (0, 1, 0, 2.32), (0, 0, 0, 1)))
        o.matrix_world = M_


def monta_moderna(ano, col, fase='pronto', letras=True):
    """2003 (novo), 2011 (sem cores) e 2026 (abandonado). fase: 'bloco' | 'reboco' | 'pronto'"""
    est = {2003: 'novo'}.get(ano, ano)
    mm = {'bloco': mat_bloco, 'reboco': lambda: mat_muro('reboco')}.get(fase, lambda: mat_muro(est))()
    rufo = M.pintura('#2a2623' if ano < 2026 else '#3a342e', rug=.6, sujo=.2)
    obra = fase != 'pronto'
    fx = None if obra else Malha()
    topo = None if obra else 1
    out = {}
    m = Malha()
    for path, i0, i1, n in ((P_FRENTE, 1.02, 0, 120), (P_55, .92, 0, 110), (P_LESTE, 1.75, 0, 24), (P_NORTE, 0, 0, 24)):
        zb = None
        m.junta(muro(path, incl0=0 if obra else i0, incl1=i1, n=n, mat_topo=topo, faixa=fx if i0 else None, fundo=.6))
    out['muro'] = m.obj('muro', (mm, rufo), col)
    if fx is not None:
        out['faixa'] = fx.obj('faixa', (mat_faixa('arcoiris' if ano == 2003 else ano),), col)
        # portões
        g = Malha()
        z = .02
        rg = math.atan2(.70, 1.66)
        g.caixa((-9.87, -9.12, 1.42), (1.78, .07, 2.80), 0, rot=rg)
        for x in (-.45, 0, .45):
            g.caixa((-9.87 + x * math.cos(rg) + .045 * math.sin(rg), -9.12 + x * math.sin(rg) - .045 * math.cos(rg), 1.42), (.02, .02, 2.75), 0, rot=rg)
        g.caixa((5.98, 7.35, 1.05), (.08, 4.6, 3.7), 0)
        for y in np.arange(5.4, 9.6, .82):
            g.caixa((6.03, y, 1.05), (.03, .03, 3.6), 0)
        g.caixa((-18.0, 13.2, .85), (.08, 5.2, 4.0), 0)
        for y in np.arange(11, 16, .82):
            g.caixa((-18.05, y, .85), (.03, .03, 3.9), 0)
        out['portao'] = g.obj('portao', (mat_portao(ano),), col)
        _numero55(col, M.pintura('#6b5a41', rug=.4))
    # base preta
    if fase in ('pronto', 'reboco'):
        b, refl = base_torre(ano)
        out['base'] = b.obj('base', (mat_base(ano), M.metal('#9a9c9a'), M.pintura('#b9bbb6', sujo=.35 if ano > 2003 else .1), M.metal('#c3c6c8', rug=.28, sujo=.1 if ano < 2026 else .6),
                                     M.metal('#30353a', rug=.6)), col)
        out['refletores'] = refl
    else:
        out['base'] = base_concreto('sala').obj('base', (M.concreto('#8f8a7e', sujo=.6), M.pintura('#b3aa8d', sujo=.4), M.aco('#5b6468', ferrugem=.3), M.vidro()), col)
    # letreiro
    if letras and fase == 'pronto':
        alt = .60
        cor = {2003: ('#d6cfb8', .26, .02), 2011: ('#c9bd98', .33, .12), 2026: ('#7f817d', .58, .55)}[ano]
        ml = M.metal(cor[0], rug=cor[1], sujo=cor[2])
        ls, w = L.vanguarda(alt, .07, (ml,), col, (-2.45, -3.47, 3.32), (1, 0, 0))
        out['letras'] = ls
        for o in ls:
            o.location.y -= .05
    # prédio dos fundos
    mp = {'bloco': mat_bloco, 'reboco': lambda: M.concreto('#a39d91', sujo=.1)}.get(fase, lambda: M.pintura({2003: '#efeee9', 2011: '#e4e1d8', 2026: '#cbc6b8'}[ano], sujo={2003: .06, 2011: .25, 2026: .8}[ano]))()
    mt = M.metal('#8f9492', rug=.55, sujo=.5 if ano > 2003 else .2, m=.6)
    q = Malha()
    q.junta(predio((-17.2, 1.2), (-4.6, 15.6), 3.75))
    q.junta(predio((-4.6, 4.6), (5.4, 16.2), 4.05))
    out['predio'] = q.obj('predio', (mp, rufo, mt), col)
    if not obra:
        cd = condensadora()
        k = Malha()
        for x, y in ((-5.9, 1.9), (-8.4, 1.9)):
            k.junta(cd, desloc=(x, y, 3.75))
        k.junta(cd, np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]]), (4.6, 9, 4.05))
        out['ac'] = k.obj('ac', (M.pintura('#e2e1da', sujo=.15 if ano < 2026 else .7), M.borracha('#1d1f20')), col)
        # antena parabólica grande na plataforma
        from . import torre as T
        d = Malha()
        r = 1.28
        ori, cen = T._orienta(math.radians(112), math.radians(38)), (1.35, 1.0, 4.9 + 1.62)
        d.junta(T.parabola(r), ori, cen)
        nv = Malha()                                       # estrutura traseira: nervuras e anéis
        fo = .42 * r * 4
        for k in range(16):
            t = k * TAU / 16
            q = np.linspace(.2, r * .97, 7)
            nv.cabo(np.c_[q ** 2 / fo - .055 - .05 * (1 - q / r), q * math.cos(t), q * math.sin(t)], .022, 4, 1)
        for q in (.42, .8, 1.16):
            t = np.linspace(0, TAU, 33)
            nv.cabo(np.c_[np.full(33, q ** 2 / fo - .06), q * np.cos(t), q * np.sin(t)], .02, 4, 1)
        d.junta(nv, ori, cen)
        d.tubo((1.35, .75, 4.9), (1.35, .85, 4.9 + 1.55), .11, n=10, mat=1)
        out['prato'] = d.obj('prato', (M.pintura('#a29f94' if ano > 2003 else '#bdbbb2', sujo=.4 if ano > 2003 else .15), M.pintura('#8b8a82', sujo=.3)), col)
    if ano == 2026:
        c = Malha()
        c.junta(rolo_farpado(P_FRENTE[1:]))
        c.junta(rolo_farpado(P_55[1:]))
        c.junta(rolo_farpado([(6.0, 9.4), (5.98, 12), (5.92, 16.9)]))
        out['cerca'] = c.obj('cerca', (M.metal('#a2a4a3', rug=.5, sujo=.5), M.metal('#b8babb'), M.borracha('#141414')), col)
    # canteiro
    if not obra:
        c = Malha()
        p = suave(P_CANTEIRO, 80)
        zt = np.interp(np.linspace(0, 1, 80), [0, .12, .5, 1], [.20, .36, .52, .40])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        t = norm(np.gradient(p, axis=0))
        nr = np.c_[t[:, 1], -t[:, 0]]
        zb = cota(p[:, 0], p[:, 1])
        a, b = p, p - nr * .16
        sec = [np.c_[a, zb - .3], np.c_[a, zt], np.c_[b, zt], np.c_[b, zb - .3]]
        uv = np.stack([np.c_[s, sec[k][:, 2] - zb] for k in range(4)], 1)
        c.grade(np.stack(sec, 1), 0, uv, smooth=False, inv=False)
        out['canteiro'] = c.obj('canteiro', (mm,), col)
        poly = np.vstack([p - nr * .08, [(6.3, 4.9), (6.3, -2.2), (5.6, -3.6), (3.2, -4.6), (1.2, -4.8)]])
        so = Malha()
        zz = np.concatenate([zt - .07, [.33, .40, .40, .33, .15]])
        from .malha import triangula
        so.add(np.c_[poly, zz], triangula(poly), 0, poly)
        out['canteiro_solo'] = so.obj('canteiro_solo', (), col)
    return out


def monta_1998(col, tex, fase='pronto'):
    """TV Vanguarda Paulista (Unidade Taubaté): prédio bege com placa, muro chapiscado e arame farpado."""
    out = {}
    bege = M.pintura('#b9b08d', rug=.75, sujo=.55, relevo=.3)
    conc = M.concreto('#8c8778', sujo=.75)
    b = base_concreto('sala')
    out['base'] = b.obj('base', (conc, bege, M.aco('#5b6468', ferrugem=.35), M.vidro()), col)
    q = Malha()
    q.junta(predio((-16.6, -3.2), (-5.4, 12.5), 4.1))
    q.junta(predio((-5.4, 5.2), (3.8, 15.6), 3.3))
    fib = M.concreto('#8d8b84', sujo=.8, relevo=.2)
    out['predio'] = q.obj('predio', (bege, M.pintura('#4a4238'), fib), col)
    j = Malha()
    for x in np.arange(-15.4, -6.4, 1.9):
        j.caixa((x, -3.22, 1.75), (1.5, .06, 1.0), 0)
        j.caixa((x, -3.26, 1.75), (1.5, .03, .05), 1)
        for dx in (-.75, -.25, .25, .75):
            j.caixa((x + dx, -3.26, 1.75), (.045, .04, 1.0), 1)
        j.caixa((x, -3.3, 1.22), (1.66, .16, .06), 1)
    j.caixa((-6.4, -3.23, 1.05), (.95, .06, 2.15), 2)
    j.caixa((-11, -3.95, 2.50), (11.2, 1.5, .12), 3)
    out['janelas'] = j.obj('janelas', (M.vidro('#141b1e'), M.pintura('#8f9184', sujo=.4), M.aco('#4d5a5e', ferrugem=.2), conc), col)
    # placa curva da fachada
    img = L.placa_paulista(os.path.join(tex, 'placa_paulista.png'))
    g = No('placa')
    c = g.imagem(img, g.uv())[0]
    n = g.ruido(g.pos(), 2.2, 5)
    mp = g.saida(g.principled(g.mix(g.m('MULTIPLY', g.faixa(n, .4, .8), .25), c, (.10, .09, .07)), .5, 0, g.bump(n, .06, .02)))
    pl = Malha()
    xs = np.linspace(-16.4, -6.0, 24)
    zs = np.linspace(2.62, 5.16, 6)
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    u = (xs - xs[0]) / (xs[-1] - xs[0])
    Y = -4.05 - .16 * np.sin(u * math.pi)[:, None] + .0 * Z
    pl.grade(np.stack([X, Y, Z], -1), 0, np.stack(np.meshgrid(u, np.linspace(0, 1, 6), indexing='ij'), -1))
    pl.grade(np.stack([X, Y + .10, Z], -1), 1, inv=True)
    for k in (0, -1):
        a = np.stack([np.c_[X[k], Y[k], Z[k]], np.c_[X[k], Y[k] + .1, Z[k]]], 0)
        pl.grade(a, 1, smooth=False, inv=k == 0)
    pl.grade(np.stack([np.c_[X[:, -1], Y[:, -1], Z[:, -1]], np.c_[X[:, -1], Y[:, -1] + .1, Z[:, -1]]], 1), 1, smooth=False)
    for x in (-15.5, -12.6, -9.7, -6.9):
        pl.perfil((x, -3.95, 3.2), (x, -3.1, 3.6), perfil_ret(.07, .07), 1)
        pl.perfil((x, -3.95, 4.8), (x, -3.1, 3.9), perfil_ret(.07, .07), 1)
    out['placa'] = pl.obj('placa', (mp, M.pintura('#6f7364', sujo=.4)), col)
    # muro de chapisco no alinhamento + arame farpado em Y
    w = Malha()
    arame = Malha()
    lados = [((-17.9, 15.8), (-17.7, -9.3)), ((-17.7, -9.3), (-9.2, -9.4)), ((-4.6, -9.4), (6.1, -9.4)), ((6.1, -9.4), (6.0, 16.8))]
    for a, b in lados:
        a, b = np.array(a, float), np.array(b, float)
        w.junta(muro([a, (a + b) / 2, b], h=2.25, esp=.18, n=30, fundo=.5))
        Lc = np.linalg.norm(b - a)
        t = (b - a) / Lc
        nr = np.array([t[1], -t[0]])
        k = int(Lc / 2.0) + 1
        pts = [a + (b - a) * (i / (k - 1)) for i in range(k)]
        for q_ in pts:
            for sg in (-1, 1):
                arame.perfil((*q_, 2.2), (*(q_ + nr * sg * .32), 2.72), perfil_ret(.035, .035), 1)
        rng = np.random.default_rng(4)
        for sg in (-1, 1):
            for f in (.35, .7, 1.0):
                cs = []
                for i in range(k - 1):
                    for u_ in np.linspace(0, 1, 6)[:-1]:
                        cs.append([*(pts[i] + (pts[i + 1] - pts[i]) * u_ + nr * sg * .32 * f), 2.2 + .52 * f - .05 * math.sin(math.pi * u_)])
                cs.append([*(pts[-1] + nr * sg * .32 * f), 2.2 + .52 * f])
                arame.cabo(np.array(cs), .0035, 3, 0)
    for x in (-9.2, -4.6):
        w.caixa((x, -9.35, 1.2), (.34, .34, 2.7), 0)
    out['muro'] = w.obj('muro', (mat_chapisco(),), col)
    out['arame'] = arame.obj('arame', (M.metal('#6d5a48', rug=.8, sujo=.6, m=.4), M.pintura('#d8d6cc', sujo=.3)), col)
    # portão de grade/chapa
    g = Malha()
    for x0, x1 in ((-9.0, -6.95), (-6.85, -4.8)):
        g.caixa(((x0 + x1) / 2, -9.4, .75), (x1 - x0, .04, 1.2), 0)
        for z in (.12, 1.38, 2.18):
            g.caixa(((x0 + x1) / 2, -9.4, z), (x1 - x0, .06, .06), 0)
        for x in np.arange(x0, x1 + .01, .137):
            g.tubo((x, -9.4, 1.38), (x, -9.4, 2.3), .010, n=5, mat=0)
    out['portao'] = g.obj('portao', (M.aco('#586066', ferrugem=.42, desbote=.4),), col)
    return out


def monta_1988(col, torre_so=False):
    """estação retransmissora: base de concreto, casinha de equipamentos e cerca de tela."""
    out = {}
    conc = M.concreto('#a7a295', sujo=.15)
    out['base'] = base_concreto('sala').obj('base', (conc, M.pintura('#d3cbb0', sujo=.12, relevo=.3), M.aco('#6b7a80'), M.vidro()), col)
    q = Malha()
    q.junta(predio((-12.5, 2.0), (-6.0, 9.0), 3.0))
    out['predio'] = q.obj('predio', (M.pintura('#d6cdb2', sujo=.12, relevo=.3), M.pintura('#6a5d4d'), M.concreto('#9c9a92', sujo=.35, relevo=.2)), col)
    j = Malha()
    j.caixa((-10.9, 1.97, 1.7), (1.4, .06, .9), 0)
    j.caixa((-8.9, 1.97, 1.7), (1.4, .06, .9), 0)
    j.caixa((-7.0, 1.97, 1.05), (.9, .06, 2.1), 1)
    out['janelas'] = j.obj('janelas', (M.vidro('#141b1e'), M.aco('#5b6a6e')), col)
    return out


def cerca_tela(caminho, h=2.0, passo=2.8, torta=0.0, tela=True, fios=0, mourao='concreto', seed=0):
    """cerca de mourões com tela de arame ou fios farpados. mats 0 mourão, 1 fio, 2 tela"""
    m = Malha()
    rng = np.random.default_rng(seed)
    for k in range(len(caminho) - 1):
        a, b = np.array(caminho[k], float), np.array(caminho[k + 1], float)
        Lc = np.linalg.norm(b - a)
        n = max(2, int(Lc / passo) + 1)
        P = [a + (b - a) * i / (n - 1) for i in range(n)]
        ultimo = k == len(caminho) - 2
        topos = []
        for p in P:
            z = float(cota(*p))
            inc = rng.normal(0, torta, 2)
            hh = h * (1 + rng.normal(0, .04 if torta else 0))
            q = np.array([p[0] + inc[0], p[1] + inc[1], z + hh])
            if p is P[-1] and not ultimo:
                pass                                      # o canto pertence ao trecho seguinte
            elif mourao == 'concreto':
                m.perfil((*p, z - .2), q, perfil_ret(.10, .10), 0)
            else:
                m.tubo((*p, z - .2), q, .065, .055, 7, 0)
            topos.append((np.array([*p, z]), q))
        niveis_ = np.linspace(.18, .96, fios) if fios else [.04, .5, .98]
        for f in niveis_:
            cs = []
            for i in range(n - 1):
                p0, p1 = topos[i][0] + (topos[i][1] - topos[i][0]) * f, topos[i + 1][0] + (topos[i + 1][1] - topos[i + 1][0]) * f
                sag = .03 + .05 * rng.random() * (1 if fios else .2)
                for u in np.linspace(0, 1, 7)[:-1]:
                    q = p0 + (p1 - p0) * u
                    q[2] -= sag * 4 * u * (1 - u)
                    cs.append(q)
            cs.append(topos[-1][0] + (topos[-1][1] - topos[-1][0]) * f)
            m.cabo(np.array(cs), .0032, 3, 1)
        if tela:
            v = np.array([topos[0][0], topos[-1][0], topos[-1][1], topos[0][1]])
            for i in range(n - 1):
                q = [topos[i][0], topos[i + 1][0], topos[i + 1][1], topos[i][1]]
                m.add(q, [[0, 1, 2, 3]], 2, [[i * passo, 0], [(i + 1) * passo, 0], [(i + 1) * passo, h], [i * passo, h]])
    return m


def mat_tela(esc=17.0, esp=.10):
    """tela de alambrado (losangos) com transparência."""
    g = No('tela')
    g.alvo.surface_render_method = 'DITHERED'
    s = g.sep(g.uv())
    a = g.m('FRACT', g.m('MULTIPLY', g.m('ADD', s[0], s[1]), esc))
    b = g.m('FRACT', g.m('MULTIPLY', g.m('SUBTRACT', s[0], s[1]), esc))
    fio = g.m('MAXIMUM', g.m('LESS_THAN', a, esp), g.m('LESS_THAN', b, esp))
    t = g.n('ShaderNodeBsdfTransparent').outputs[0]
    return g.saida(g.mistura(fio, t, g.principled(srgb('#8e9291'), .5, .6)))
