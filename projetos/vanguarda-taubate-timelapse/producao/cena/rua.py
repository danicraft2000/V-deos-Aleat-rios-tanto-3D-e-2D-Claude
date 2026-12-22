"""Chão por época: terra batida, asfalto, calçadas, mosaico português, gramado, guias e faixas."""
import math
import numpy as np
from .malha import Malha, suave, reamostra, norm, TAU, triangula
from .nos import No, srgb
from .terreno import cota
from . import materiais as M

YA0, YA1 = -22.0, -14.0                               # Rua Marechal Rondon


def eixoB(y):
    return 13.26 - .0576 * np.asarray(y, float)       # Rua Maria Francisca Marcondes


LB = 3.75


# ---------------------------------------------------------------- materiais
def mat_asfalto(ano):
    g = No(f'asfalto_{ano}')
    p = g.pos()
    vel = {1998: .22, 2003: .30, 2011: .38, 2026: .85}.get(ano, .5)
    s = g.sep(p)
    n = g.ruido(p, .35, 7, .62)
    med = g.ruido(p, 3.2, 6, .66)
    gr = g.voronoi(p, 95, 'F1', 'Color')
    grd = g.voronoi(p, 95, 'F1')
    c = g.mix(g.faixa(n, .28, .75), srgb('#5c5b5a'), srgb('#7b7976'))
    c = g.mix(.30, c, gr, 'OVERLAY')
    c = g.mix(g.m('MULTIPLY', med, .30), c, srgb('#4a4744'))
    # trilha de rodas mais lisa e escura + pingos de óleo no meio da faixa
    f = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('PINGPONG', g.m('ADD', s[1], 22.0), 2.0), .95))
    tr = g.m('MULTIPLY', g.faixa(f, .05, .42, 1, 0), g.faixa(med, .3, .7, .5, 1))
    c = g.mix(g.m('MULTIPLY', tr, .32), c, srgb('#454341'))
    # remendos retangulares
    v = g.voronoi(g.mapa(p, (.11, .19, 1)), 1.0, 'F1', 'Color', metric='CHEBYCHEV')
    rem = g.faixa(g.sep(v)[0], .80, .81)
    c = g.mix(g.m('MULTIPLY', rem, .16 + .50 * vel), c, srgb('#3d3c3b'))
    # valas e remendos das concessionárias (retângulos com emenda), manchas de óleo e marcas de pneu na esquina
    borr = g.m('MULTIPLY', g.m('SUBTRACT', g.ruido(p, 2.2, 4, .6), .5), .16)
    quad = [(-11.0, -20.35, 23.0, .32), (3.2, -16.6, 1.5, .85), (9.4, -19.0, .8, 1.9), (-19.5, -17.6, 2.1, .7), (13.0, 3.0, .30, 9.0)] + ([(-6.0, -16.1, 3.4, .55), (12.2, -8.2, 1.4, 1.1), (20.5, -18.6, 2.6, .8)] if ano >= 2011 else [])
    for i, (qx, qy, hx, hy) in enumerate(quad):
        d = g.m('MAXIMUM', g.m('SUBTRACT', g.m('ABSOLUTE', g.m('SUBTRACT', s[0], qx)), hx), g.m('SUBTRACT', g.m('ABSOLUTE', g.m('SUBTRACT', s[1], qy)), hy))
        d = g.m('ADD', d, g.m('MULTIPLY', borr, .5))
        c = g.mix(g.m('MULTIPLY', g.faixa(d, -.02, .02, 1, 0), .34 + .22 * ((i * 7) % 3) / 2), c, srgb('#37373a' if i % 3 else '#8b8780'))
        c = g.mix(g.m('MULTIPLY', g.faixa(g.m('ABSOLUTE', d), .012, .04, 1, 0), .5), c, srgb('#242322'))
    ol = g.faixa(g.ruido(p, 1.15, 5, .7), .60, .72)
    c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', ol, g.faixa(f, .9, .35, 0, 1)), .30 + .3 * vel), c, srgb('#2a2826'))
    for cx, cy, r0, k in ((19.6, -9.0, 8.1, .34), (19.6, -9.0, 9.55, .30), (4.6, -8.4, 7.9, .26), (4.6, -8.4, 9.3, .24)):
        d = g.m('ABSOLUTE', g.m('SUBTRACT', g.vm_len(g.junta(g.m('SUBTRACT', s[0], cx), g.m('SUBTRACT', s[1], cy), 0.0)), r0))
        c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', g.faixa(d, .06, .17, 1, 0), g.faixa(g.ruido(p, .8, 4, .6), .40, .62)), k), c, srgb('#262524'))
    # trincas
    w = g.vm('ADD', p, g.vm('SCALE', g.ruido(p, 1.2, 6, .65, cor=True)))
    e = g.voronoi(w, .42, 'DISTANCE_TO_EDGE')
    e2 = g.voronoi(w, 3.6, 'DISTANCE_TO_EDGE')
    ks = g.m('ADD', g.m('MULTIPLY', g.faixa(e, .002, .009, .8, 0), g.faixa(n, .50, .60)), g.m('MULTIPLY', g.faixa(e2, .006, .030, .8, 0), g.faixa(n, .60, .64)))
    c = g.mix(g.m('MULTIPLY', ks, vel, clamp=True), c, srgb('#1f1d1b'))
    # terra acumulada
    te = g.faixa(g.m('ADD', g.m('MULTIPLY', med, .6), g.m('MULTIPLY', n, .5)), .60, .80)
    c = g.mix(g.m('MULTIPLY', te, .30 * vel), c, srgb('#8a7458'))
    h = g.m('SUBTRACT', g.m('MULTIPLY', grd, .5), g.m('MULTIPLY', ks, 1.6))
    r = g.m('SUBTRACT', .92, g.m('MULTIPLY', tr, .14))
    return g.saida(g.principled(c, r, 0, g.bump(h, .5, .008), spec=.35))


def mat_terra(ano=1980):
    """terra vermelha batida com trilha de pneu, pedrisco e capim nas bordas (o capim é instanciado)."""
    g = No(f'terra_{ano}')
    p = g.pos()
    n = g.ruido(p, .28, 7, .6)
    m_ = g.ruido(p, 2.6, 7, .68)
    f = g.ruido(p, 34, 5, .7)
    pe = g.voronoi(p, 26, 'F1')
    c = g.mix(g.faixa(n, .3, .72), srgb('#9b6a45'), srgb('#b98a62'))
    c = g.mix(g.faixa(m_, .38, .72, 0, .55), c, srgb('#7a5134'))
    c = g.mix(g.m('MULTIPLY', f, .28), c, srgb('#d0ab84'))
    ped = g.m('MULTIPLY', g.faixa(pe, .10, .17, 1, 0), g.faixa(m_, .45, .7))
    c = g.mix(g.m('MULTIPLY', ped, .7), c, srgb('#a99c8c'))
    al = g.atributo('trilha', 'Fac')
    c = g.mix(g.m('MULTIPLY', al, .42), c, srgb('#c79f78'))
    h = g.m('ADD', g.m('ADD', g.m('MULTIPLY', m_, .8), g.m('MULTIPLY', f, .15)), g.m('MULTIPLY', ped, .35))
    return g.saida(g.principled(c, .96, 0, g.bump(h, .7, .045), spec=.2))


def mat_solo(ano):
    """chão de grama/terra dos canteiros e do terreno (a grama 3D vai por cima)."""
    g = No(f'solo_{ano}')
    p = g.pos()
    n = g.ruido(p, .45, 7, .62)
    m_ = g.ruido(p, 6, 7, .7)
    sec = {1980: .55, 1988: .7, 1998: .5, 2003: .15, 2011: .30, 2026: .5}.get(ano, .4)
    v = g.mix(g.faixa(m_, .3, .7), srgb('#4f5b2a'), srgb('#76803f'))
    v = g.mix(g.m('MULTIPLY', g.faixa(n, .35, .7), sec), v, srgb('#a08f58'))
    t = g.mix(g.faixa(m_, .3, .7), srgb('#7c5438'), srgb('#9c7350'))
    c = g.mix(g.faixa(g.m('ADD', g.m('MULTIPLY', n, .7), g.m('MULTIPLY', m_, .3)), .56 - .1 * sec, .66 - .1 * sec), v, t)
    return g.saida(g.principled(c, .97, 0, g.bump(m_, .8, .04), spec=.15))


def mat_piso(ano):
    """ladrilho quadriculado do estacionamento (fotos 2 e 5)."""
    g = No(f'piso_{ano}')
    p = g.pos()
    vel = {2003: .12, 2011: .4, 2026: 1.0}.get(ano, .4)
    s = g.sep(p)
    # placas de 20 cm com 4 quadradinhos
    def junta(esc, esp):
        a = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', s[0], esc)), .5))
        b = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', s[1], esc)), .5))
        return g.faixa(g.m('MAXIMUM', a, b), .5 - esp, .5)
    j1, j2 = junta(5.0, .035), junta(10.0, .07)
    cel = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='2D')
    g.liga(g.vm('FLOOR', g.vm('SCALE', p)) if False else g.junta(g.m('FLOOR', g.m('MULTIPLY', s[0], 5.0)), g.m('FLOOR', g.m('MULTIPLY', s[1], 5.0))), cel.inputs['Vector'])
    n = g.ruido(p, .5, 7, .62)
    m_ = g.ruido(p, 7, 6, .7)
    c = g.mix(g.m('MULTIPLY', cel.outputs[0], .5), srgb('#b9b3a6'), srgb('#a19b8f'))
    c = g.mix(g.m('MULTIPLY', g.faixa(n, .35, .75), .25 + .45 * vel), c, srgb('#6e675b'))
    c = g.mix(g.m('MULTIPLY', m_, .22), c, srgb('#8d8677'))
    jj = g.m('MAXIMUM', j1, g.m('MULTIPLY', j2, .65))
    cj = g.mix(g.m('MULTIPLY', g.faixa(n, .45, .6), vel * .8), srgb('#5d564b'), srgb('#4a5228'))
    c = g.mix(g.m('MULTIPLY', jj, .8), c, cj)
    # óleo e manchas
    ol = g.faixa(g.ruido(p, .9, 5, .55, .3), .66, .74)
    c = g.mix(g.m('MULTIPLY', ol, .2 + .5 * vel), c, srgb('#39342d'))
    h = g.m('SUBTRACT', g.m('MULTIPLY', m_, .2), jj)
    return g.saida(g.principled(c, .86, 0, g.bump(h, .45, .006)))


def mat_mosaico(ano):
    """calçada portuguesa preta e branca em losangos (foto 1)."""
    g = No(f'mosaico_{ano}')
    p = g.pos()
    vel = {1998: .5, 2003: .3, 2011: .45, 2026: .9}.get(ano, .4)
    q = g.mapa(p, (1, 1, 1), rot=(0, 0, math.radians(45)))
    s = g.sep(q)
    e = 1 / .78
    k = g.m('MODULO', g.m('ADD', g.m('FLOOR', g.m('MULTIPLY', s[0], e)), g.m('FLOOR', g.m('MULTIPLY', s[1], e))), 2.0)
    k = g.m('GREATER_THAN', g.m('ABSOLUTE', k), .5)
    vc = g.voronoi(p, 19, 'F1', 'Color', rand=.55)
    ve = g.voronoi(p, 19, 'DISTANCE_TO_EDGE', rand=.55)
    n = g.ruido(p, .6, 6, .62)
    br = g.mix(g.sep(vc)[0], srgb('#c9c4b8'), srgb('#aaa497'))
    pr = g.mix(g.sep(vc)[1], srgb('#4b4a4b'), srgb('#666463'))
    c = g.mix(k, br, pr)
    c = g.mix(g.m('MULTIPLY', g.faixa(n, .35, .75), .25 + .4 * vel), c, srgb('#6d655a'))
    j = g.faixa(ve, .015, .09, 1, 0)
    c = g.mix(g.m('MULTIPLY', j, .75), c, g.mix(g.m('MULTIPLY', g.faixa(n, .42, .6), vel), srgb('#5a5247'), srgb('#4b5529')))
    return g.saida(g.principled(c, .78, 0, g.bump(g.m('SUBTRACT', g.m('MULTIPLY', g.sep(vc)[2], .3), j), .55, .012)))


def mat_calcada(ano):
    """cimento desempenado com juntas."""
    g = No(f'calcada_{ano}')
    p = g.pos()
    s = g.sep(p)
    n = g.ruido(p, .7, 7, .64)
    f = g.ruido(p, 30, 5, .7)
    a = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', s[0], .5)), .5))
    j = g.faixa(a, .494, .498)
    c = g.mix(g.faixa(n, .3, .75), srgb('#a7a196'), srgb('#7f796d'))
    c = g.mix(g.m('MULTIPLY', f, .25), c, srgb('#5f5a50'))
    c = g.mix(g.m('MULTIPLY', j, .7), c, srgb('#3f3b34'))
    w = g.vm('ADD', p, g.vm('SCALE', g.ruido(p, 1.5, 5, .6, cor=True)))
    e = g.voronoi(w, .5, 'DISTANCE_TO_EDGE')
    t = g.m('MULTIPLY', g.faixa(e, .002, .009, 1, 0), g.faixa(n, .45, .6))
    c = g.mix(t, c, srgb('#37322b'))
    return g.saida(g.principled(c, .9, 0, g.bump(g.m('SUBTRACT', g.m('MULTIPLY', f, .3), g.m('ADD', t, j)), .4, .008)))


def mat_tinta_rua(cor='#e6e3d8', gasto=.4):
    """tinta de sinalização gasta: falhas com transparência."""
    g = No(f'faixa_rua_{cor}_{gasto}')
    p = g.pos()
    n = g.m('ADD', g.m('MULTIPLY', g.ruido(p, 5, 7, .72), .7), g.m('MULTIPLY', g.ruido(p, 60, 4, .7), .3))
    k = g.faixa(n, .32 + .22 * gasto, .40 + .22 * gasto)
    t = g.n('ShaderNodeBsdfTransparent').outputs[0]
    return g.saida(g.mistura(k, t, g.principled(srgb(cor), .7)))


# ---------------------------------------------------------------- malhas
def faixa_grade(xs, y0f, y1f, ny, dz=0.0, coroa=0.0):
    """malha entre duas curvas y0f(x), y1f(x), seguindo o relevo."""
    t = np.linspace(0, 1, ny)
    X = np.repeat(np.asarray(xs, float)[:, None], ny, 1)
    y0, y1 = (np.broadcast_to(f(np.asarray(xs, float)) if callable(f) else f, (len(xs),)) for f in (y0f, y1f))
    Y = y0[:, None] + (y1 - y0)[:, None] * t
    Z = cota(X, Y) + dz + coroa * (1 - (2 * t - 1) ** 2)
    m = Malha()
    m.grade(np.stack([X, Y, Z], -1), 0, np.stack([X, Y], -1))
    return m


def faixa_B(y0, y1, a, b, n=90, nx=6, dz=0.0, coroa=0.0):
    ys = np.linspace(y0, y1, n)
    t = np.linspace(0, 1, nx)
    X = eixoB(ys)[:, None] + a + (b - a) * t
    Y = np.repeat(ys[:, None], nx, 1)
    Z = cota(X, Y) + dz + coroa * (1 - (2 * t - 1) ** 2)
    m = Malha()
    m.grade(np.stack([X, Y, Z], -1), 0, np.stack([X, Y], -1), inv=True)
    return m


def poligono(poly, dz=0.0, passo=1.2):
    """área qualquer (grade recortada pelo polígono), acompanhando o relevo."""
    import shapely
    P = shapely.Polygon(poly).buffer(0)
    x0, y0, x1, y1 = P.bounds
    m = Malha()
    for x in np.arange(x0, x1, passo):
        for y in np.arange(y0, y1, passo):
            c = P.intersection(shapely.box(x, y, min(x + passo, x1), min(y + passo, y1)))
            for q in getattr(c, 'geoms', [c]):
                if q.geom_type != 'Polygon' or q.area < 1e-5:
                    continue
                a = np.array(q.exterior.coords)[:-1]
                if len(a) < 3:
                    continue
                if ((a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]).sum()) < 0:
                    a = a[::-1]
                f = triangula(a) if len(a) > 4 else ([[0, 1, 2]] if len(a) == 3 else [[0, 1, 2], [0, 2, 3]])
                m.add(np.c_[a, cota(a[:, 0], a[:, 1]) + dz], f, 0, a, True)
    return m


def canto_sede(n=14):
    """guia arredondada na esquina do lote."""
    r = 5.2
    cx, cy = float(eixoB(YA1 + r)) - LB - r, YA1 + r
    a = np.linspace(-math.pi / 2, 0, n)
    return np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]


def linha_guia():
    """borda da calçada do lado do lote: frente -> esquina -> rua lateral."""
    c = canto_sede()
    ys = np.linspace(c[-1, 1] + 1, 58, 40)
    return np.vstack([np.c_[np.linspace(-85, c[0, 0] - .5, 60), np.full(60, YA1)], c, np.c_[eixoB(ys) - LB, ys]])


def guia(caminho, alt=.15, larg=.14, lado=1):
    """guia de concreto pintada de branco. lado=+1: calçada à esquerda do caminho."""
    p = np.asarray(caminho, float)
    p = reamostra(p, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / .5))
    t = norm(np.gradient(p, axis=0))
    nr = np.c_[-t[:, 1], t[:, 0]] * lado
    z = cota(p[:, 0], p[:, 1])
    a, b = p, p + nr * larg
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    sec = [np.c_[a, z - .15], np.c_[a + nr * .012, z + alt - .015], np.c_[a + nr * .03, z + alt], np.c_[b, z + alt], np.c_[b, z - .1]]
    uv = np.stack([np.c_[s, np.full(len(s), k * .1)] for k in range(5)], 1)
    m = Malha()
    m.grade(np.stack(sec, 1), 0, uv, smooth=False, inv=lado > 0)
    return m


def mat_guia(ano):
    g = No(f'guia_{ano}')
    p = g.pos()
    gasto = {1998: .5, 2003: .15, 2011: .4, 2026: .7}.get(ano, .5)
    n = g.ruido(p, 7, 7, .7)
    s = g.sep(g.uv())
    j = g.faixa(g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', s[0]), .5)), .485, .495)
    c = g.mix(g.faixa(n, .30 + .25 * gasto, .42 + .25 * gasto, 1, 0), srgb('#dedace'), srgb('#8d877b'))
    c = g.mix(g.faixa(g.ruido(p, 1.1, 6), .45, .75, 0, .6), c, srgb('#5d5546'))
    c = g.mix(g.m('MULTIPLY', j, .8), c, srgb('#3a352d'))
    return g.saida(g.principled(c, .88, 0, g.bump(g.m('SUBTRACT', g.m('MULTIPLY', n, .5), j), .5, .01)))


def zebra(ano):
    """faixa de pedestres na rua lateral + retenção (foto 2, à direita)."""
    m = Malha()
    y0 = -10.8
    for i in range(8):
        x = float(eixoB(y0)) - LB + .45 + i * .95
        a = np.array([[x, y0], [x + .42, y0], [x + .42, y0 + 3.0], [x, y0 + 3.0]])
        G = np.stack([np.stack([a[0] + (a[3] - a[0]) * t, a[1] + (a[2] - a[1]) * t]) for t in np.linspace(0, 1, 5)], 1)
        u = (G[..., 0] - eixoB(G[..., 1])) / LB
        Z = cota(G[..., 0], G[..., 1]) + .022 + .05 * (1 - u * u)
        m.grade(np.dstack([G, Z]), 0, G)
    return m


def monta(ano, col):
    """ruas e calçadas da época. devolve dict com nomes -> objetos."""
    out = {}
    xs = np.linspace(-130, 150, 200)
    so = mat_solo(ano)
    # base geral do terreno (um lençol por baixo de tudo)
    g = np.concatenate([np.linspace(-170, -45, 40), np.linspace(-42, 42, 113), np.linspace(45, 170, 40)])
    X, Y = np.meshgrid(g, g, indexing='ij')
    b = Malha()
    b.grade(np.stack([X, Y, cota(X, Y) - .05], -1), 0, np.stack([X, Y], -1))
    out['chao'] = b.obj('chao', (so,), col)
    if ano <= 1988:
        mt = mat_terra(ano)
        rng = np.random.default_rng(2)

        def estrada(P0, lar, nome):
            p = suave(P0, 260)
            t = norm(np.gradient(p, axis=0))
            nr = np.c_[-t[:, 1], t[:, 0]]
            nx = 41
            u = np.linspace(-1, 1, nx)
            on = np.interp(np.arange(260), np.arange(0, 270, 9), rng.normal(0, .35, 30))
            hw = lar / 2 * (1 + .10 * np.interp(np.arange(260), np.arange(0, 270, 7), rng.normal(size=39)[:39]))
            XY = p[:, None] + nr[:, None] * (u[None, :, None] * hw[:, None, None]) + nr[:, None] * (on * .15)[:, None, None]
            d1 = np.abs(np.abs(u * lar / 2) - .78 - .0)
            tr = np.exp(-(d1 / .24) ** 2)
            Z = cota(XY[..., 0], XY[..., 1]) + .06 - .055 * tr[None] - .075 * np.clip(np.abs(u) - .82, 0, 1)[None] / .18
            m = Malha()
            m.grade(np.dstack([XY, Z]), 0, XY)
            o = m.obj(nome, (mt,), col)
            at = o.data.attributes.new('trilha', 'FLOAT', 'POINT')
            at.data.foreach_set('value', np.broadcast_to(tr, (260, nx)).astype(np.float32).ravel())
            return o
        out['ruaA'] = estrada([(-130, -18.4), (-60, -17.6), (-20, -18.3), (14, -17.8), (60, -18.2), (150, -18)], 6.4, 'ruaA')
        out['ruaB'] = estrada([(14.2, -17), (13.4, -2), (12.2, 20), (10.6, 50), (9, 80), (8, 130)], 5.0, 'ruaB')
        return out
    asf = mat_asfalto(ano)
    out['ruaA'] = faixa_grade(xs, YA0 - .05, YA1 + .05, 9, .02, .06).obj('ruaA', (asf,), col)
    out['ruaB'] = faixa_B(YA1 - .1, 130, -LB - .05, LB + .05, dz=.015, coroa=.05).obj('ruaB', (asf,), col)
    # esquinas (triângulos curvos de asfalto)
    c = canto_sede()
    e = Malha()
    pol = np.vstack([c, [[c[-1, 0] + .3, YA1 - .1], [c[0, 0], YA1 - .1]]])
    e.junta(poligono(pol, .018))
    xe = float(eixoB(YA1 + 4)) + LB
    a = np.linspace(-math.pi / 2, -math.pi, 12)
    e.junta(poligono(np.vstack([np.c_[xe + 4 + 4 * np.cos(a), YA1 + 4 + 4 * np.sin(a)], [[xe - .3, YA1 - .1], [xe + 4, YA1 - .1]]]), .018))
    out['esquinas'] = e.obj('esquinas', (asf,), col)
    # tampas de poço de visita e bocas de lobo
    tp = Malha()
    for x, y, r in ((-13.5, -17.4, .33), (9.6, -17.9, .33), (12.9, -1.5, .31), (31.0, -18.4, .33), (-37.0, -17.8, .33), (4.4, -21.1, .19), (-5.2, -21.2, .17)):
        z = float(cota(x, y)) + .072 - .05 * abs((y + 18) / 4) ** 2
        tp.tubo((x, y, z - .05), (x, y, z), r + .085, n=28, mat=1)
        tp.tubo((x, y, z - .05), (x, y, z + .004), r, n=28, mat=0)
        for t in np.linspace(-.62, .62, 5):
            tp.caixa((x, y + t * r, z + .006), (1.5 * r * math.sqrt(1 - t * t), .022, .008), 0)
    for x, y in ((2.6, YA1 + .06), (-24.0, YA1 + .06), (-9.0, YA0 - .06), (24.0, YA0 - .06)):
        tp.caixa((x, y, float(cota(x, y)) + .075), (1.05, .20, .085), 2)
        tp.caixa((x, y, float(cota(x, y)) + .150), (1.30, .42, .05), 1)
    out['tampas'] = tp.obj('tampas', (M.metal('#4b4744', rug=.55, sujo=.6), M.concreto('#8b877f'), M.borracha('#050505')), col)
    mg = mat_guia(ano)
    gu = Malha()
    gu.junta(guia(linha_guia(), lado=1))
    gu.junta(guia(np.c_[np.linspace(150, -130, 200), np.full(200, YA0)], lado=1))
    ys = np.linspace(YA1 + 4, 58, 40)
    ar = np.c_[xe + 4 + 4 * np.cos(a), YA1 + 4 + 4 * np.sin(a)]
    gu.junta(guia(np.vstack([np.c_[eixoB(ys[::-1]) + LB, ys[::-1]], ar[::-1], [[150, YA1]]]), lado=1))
    out['guia'] = gu.obj('guia', (mg,), col)
    cim = mat_calcada(ano)
    ca = Malha()
    ca.junta(faixa_grade(xs, YA0 - 2.3, YA0 - .12, 4, .145))
    ca.junta(faixa_B(YA1 + 3.6, 58, LB + .12, LB + 2.5, dz=.145))
    # calçada da rua lateral, junto ao lote e ao vizinho
    lg = linha_guia()
    lat = lg[lg[:, 1] > 4.4]
    ca.junta(poligono(np.vstack([[[6.1, 5.0]], lat[:1] - [.12, 0], np.c_[lat[:, 0] - .12, lat[:, 1]], [[4.4, 58], [5.0, 20], [5.9, 17]]]), .145))
    out['calcada'] = ca.obj('calcada', (cim,), col)
    # frente do lote
    fr = lg[(lg[:, 0] > -29.6) & (lg[:, 1] < 4.6)]
    frente = np.vstack([[[-29.6, YA1 + .12]], np.c_[fr[:, 0], fr[:, 1]] + np.c_[-np.where(fr[:, 1] > YA1 + .01, .11, 0), np.where(fr[:, 1] < YA1 + 4, .12, 0)], [[6.3, 4.6], [6.2, -8.5]]])
    if ano >= 2003:
        pf = np.vstack([frente, [[-8.7, -4.2], [-19.4, -4.2], [-19.4, 17], [-21.0, 17], [-21.0, -9.6], [-29.6, -9.6]]])
        out['piso'] = poligono(pf, .145).obj('piso', (mat_piso(ano),), col)
        # tira de ladrilho escuro junto à guia
        out['mosaico'] = poligono([(-29.6, -9.6), (-21.0, -9.6), (-21.0, 58), (-29.6, 58)], .14).obj('mosaico', (mat_mosaico(ano),), col)
        am = Malha()
        for x0, y0, x1, y1 in ((1.05, -11.6, 1.17, -5.0), (-2.6, -11.6, -2.48, -5.1), (-6.2, -11.6, -6.08, -6.2)):
            G = np.stack(np.meshgrid([x0, x1], np.linspace(y0, y1, 14), indexing='ij'), -1)
            am.grade(np.dstack([G, cota(G[..., 0], G[..., 1]) + .152]), 0, G)
        out['vagas'] = am.obj('vagas', (mat_tinta_rua('#d9a321', {2003: .1, 2011: .35, 2026: .85}.get(ano, .4)),), col)
    else:
        pf = np.vstack([frente, [[6.2, -9.3], [-19.4, -9.3], [-19.4, 17], [-22, 17], [-22, -9.6], [-29.6, -9.6]]])
        out['piso'] = poligono(pf, .145).obj('piso', (cim,), col)
        out['mosaico'] = poligono([(-29.6, -9.6), (-22, -9.6), (-22, 58), (-29.6, 58)], .14).obj('mosaico', (cim if ano < 1998 else mat_mosaico(ano),), col)
    out['zebra'] = zebra(ano).obj('zebra', (mat_tinta_rua(gasto={1998: .7, 2003: .35, 2011: .55, 2026: .95}.get(ano, .5)),), col)
    return out
