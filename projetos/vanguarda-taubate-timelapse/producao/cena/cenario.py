"""Monta o lugar inteiro em cada época: 1980, 1988, 1998, 2003, 2011 e 2026 (+ fases da obra)."""
import math
import os
import numpy as np
import bpy
from .malha import Malha, colecao, objeto, suave, perfil_ret, norm, TAU
from .nos import No, srgb
from .terreno import cota
from . import materiais as M, torre as T, sede as S, rua as R, marcos as K, postes as P, casas as C, carros as V, vegetacao as G, fundo as F

ID = dict(torre=1, sede=2, letras=3, faixa=4, portao=5, base=6, rua=7, veg=8, postes=9, fios=10, cristo=11, vizinho=12, carros=13, fundo=14, bosque=15, muros=16, obra=17, casas=1000)
_F = {}


def _mat(nome, *a, **k):
    if nome not in _F:
        _F[nome] = G.mat_folha(nome, *a, **k)
    return _F[nome]


def _casca(nome, *a):
    ch = 'c_' + nome
    if ch not in _F:
        _F[ch] = G.mat_casca(nome, *a)
    return _F[ch]


def _marca(objs, i):
    for o in objs:
        if o is None:
            continue
        o.pass_index = i


def _malha(ch, f):
    if ch not in _F:
        _F[ch] = f()
    return _F[ch]


def _planta(nome, col, x, y, rot=0.0, esc=1.0, dz=0.0, z=None):
    zz = float(cota(x, y)) if z is None else z
    o = objeto(nome, _F[nome], col, (x, y, zz + dz), (0, 0, rot), esc)
    o.pass_index = ID['veg']
    return o


def prepara_plantas(ano):
    seco = {1980: .25, 1988: .3, 1998: .3, 2003: .05, 2011: .12, 2026: .35}[ano]
    fv = _mat('butia', '#5f7549', '#83946a', .25, seco=seco * .2)
    rq, tr, se = M.pintura('#8f9a62'), _casca('butia', '#4f4133', '#83745f', 9, 1), _mat('seca', '#94764a', '#74583a', .2)
    for i, (h, nf, c) in enumerate(((1.15, 36, 2.6), (.75, 32, 2.0), (1.7, 40, 3.0))):
        _malha(f'butia{i}', lambda: G.butia(i + 1, h, nf, c, 5).mesh(f'butia{i}', (fv, rq, tr, se)))
    _malha('butia_morto', lambda: G.butia(9, .9, 12, 1.5, 16).mesh('butia_morto', (se, M.pintura('#8d7850'), tr, se)))
    fa = _mat('areca', '#4c6b28', '#708a34', .35, ponta='#8f8a34')
    for i in range(3):
        _malha(f'areca{i}', lambda: G.areca(i + 2, 3.8 + .5 * i).mesh(f'areca{i}', (fa, M.pintura('#8f9240'), _casca('areca', '#6f6d5f', '#9a9583', 20, 3, .3))))
    fe = _mat('strel', '#3a6529', '#578035', .35, brilho=.6, seco=.06 if ano < 2026 else .5)
    me = (fe, M.pintura('#6f8a45'), _casca('strel', '#5a4632', '#7c674a', 9, 1))
    _malha('strel_nova', lambda: G.estrelitzia(3, 2.4, 4, 7, 1.2, .5, .5, .35).mesh('strel_nova', me))
    _malha('strel_media', lambda: G.estrelitzia(5, 3.6, 4, 10, 1.35, .52, .5, .5).mesh('strel_media', me))
    _malha('strel_grande', lambda: G.estrelitzia(5, 5.0, 4, 11, 1.35, .52, .55, .75).mesh('strel_grande', me))
    _malha('strel_baixa', lambda: G.estrelitzia(8, 1.1, 9, 7, 1.0, .30, .35, .1).mesh('strel_baixa', me))
    fr = _mat('arb', '#2c4a1e', '#48692a', .22, brilho=.25)
    ca = _casca('arb', '#4d4335', '#786a55')
    for i in range(3):
        _malha(f'arb{i}', lambda: G.arbusto(i + 1, .8, .55, 2600, .085, .042).mesh(f'arb{i}', (fr, ca)))
    f1, f2 = _mat('arv', '#2c4a1c', '#4a6a28', .3), _mat('arv2', '#3a5722', '#637c30', .32)
    ct = _casca('arv', '#4d4335', '#786a55')
    _malha('arvA', lambda: G.arvore(1, 9, 4.2, tufos=86, por_tufo=760, folha=.19).mesh('arvA', (f1, ct)))
    _malha('arvB', lambda: G.arvore(7, 12, 5.6, .26, 96, 760, .22, .11).mesh('arvB', (f2, ct)))
    _malha('arvC', lambda: G.arvore(12, 6.5, 2.7, .30, 60, 620, .15, .08).mesh('arvC', (f2, ct)))
    for i, s in enumerate((21, 22, 23)):
        _malha(f'longe{i}', lambda: G.arvore(s, 8.5, 3.9, .22, 40, 70, .62, .42, .28).mesh(f'longe{i}', ((f1, f2, f1)[i], ct)))
    _malha('cipreste', lambda: G.cipreste(2, 6.2, 2.5, 42000).mesh('cipreste', (_mat('cip', '#22361f', '#37502a', .15), ct)))
    _malha('euca', lambda: G.arvore(31, 19, 2.7, .38, 74, 420, .24, .055, .26, .9).mesh('euca', (_mat('euca', '#4a5f3a', '#6d7f52', .25), _casca('euca', '#8d8676', '#b8b2a2', 3, .1, .3))))
    _malha('jeriva', lambda: G.jeriva(3, 10).mesh('jeriva', (_mat('jer', '#4a6530', '#6d8340', .3), M.pintura('#87935a'), _casca('jer', '#76736a', '#9d988a', 14, 3, .3))))
    fc = _mat('capim', *{1980: ('#74883a', '#a79c55'), 1988: ('#74883a', '#a79c55'), 1998: ('#64803a', '#97975a'), 2003: ('#50702f', '#74893f'), 2011: ('#53702f', '#80893f'), 2026: ('#61803a', '#a1985a')}[ano], .4, seco=seco)
    hs = M.pintura('#b5a067')
    for i in range(4):
        _malha(f'capim{i}', lambda: G.capim(i, 90, .62, .17, .010, .8, 4).mesh(f'capim{i}', (fc, hs)))
        _malha(f'grama{i}', lambda: G.capim(i + 20, 110, .11, .17, .0055, .9).mesh(f'grama{i}', (fc, hs)))
    for i in range(3):
        _malha(f'mato{i}', lambda: G.mato(i, .45).mesh(f'mato{i}', (_mat('mato', '#4a6c2e', '#6c8a3a', .35), hs)))


def espalha(col, nomes, poly, dens, esc=(.7, 1.3), seed=0, evita=None, dz=0.0, limite=None, pesos=None):
    """instâncias aleatórias dentro de um polígono (densidade por m²)."""
    import shapely
    A = shapely.Polygon(poly) if not hasattr(poly, 'geom_type') else poly
    if evita is not None:
        A = A.difference(evita)
    if A.is_empty:
        return []
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = A.bounds
    n = int(dens * (x1 - x0) * (y1 - y0))
    X, Y = rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)
    k = shapely.contains_xy(A, X, Y)
    X, Y = X[k], Y[k]
    if limite and len(X) > limite:
        X, Y = X[:limite], Y[:limite]
    Zs = cota(X, Y)
    q = rng.choice(len(nomes), len(X), p=pesos)
    rr, ss = rng.uniform(0, TAU, len(X)), rng.uniform(*esc, len(X))
    mm = [_F[n_] for n_ in nomes]
    for i in range(len(X)):
        o = bpy.data.objects.new('t', mm[q[i]])
        o.location = (X[i], Y[i], Zs[i] + dz)
        o.rotation_euler = (0, 0, rr[i])
        o.scale = (ss[i],) * 3
        o.pass_index = ID['veg']
        col.objects.link(o)
    return len(X)


LOTE80 = [(-17.6, -9.6), (6.0, -9.6), (6.0, 16.5), (-17.6, 16.5)]


def vegetacao(ano, col, perto=1.0):
    import shapely
    prepara_plantas(ano)
    rng = np.random.default_rng(77)
    vias = shapely.union_all([shapely.box(-200, -21.6, 200, -14.4 if ano <= 1988 else -13.8), shapely.LineString([(14.2, -17), (13.4, -2), (12.2, 20), (10.6, 50), (9, 80), (8, 130)]).buffer(2.9 if ano <= 1988 else 4.1)])
    # praça do Cristo e canteiros vizinhos
    cx, cy = K.CRISTO
    for x, y, n, s in ((-31, 14, 'arvB', 1.18), (-38, 25, 'arvA', 1.0), (-43, 6, 'arvC', 1.1), (-69, 12, 'arvA', 1.05), (-74, 30, 'arvB', .9), (-47, 45, 'arvA', .95), (-36, 41, 'arvC', 1.2), (-64, 48, 'arvB', .85),
                       (-79, -4, 'arvC', 1.3), (19.5, 5.8, 'cipreste', 1.0), (24.5, 9, 'jeriva', 1.0), (22.6, 16, 'jeriva', .85), (40, 10, 'arvC', 1.1), (20, 26, 'arvC', .9)):
        id_ = {1980: .62, 1988: .74, 1998: .85, 2003: .92, 2011: 1.0, 2026: 1.12}[ano]
        if ano < 1995 and x > 15 and n in ('cipreste', 'jeriva'):
            continue
        if n == 'arvB' and x == -31 and ano == 1980:
            id_ = .55
        _planta(n, col, x, y, rng.uniform(0, 6), s * id_, -.1)
    # quintais: árvores nas costas das casas
    B = C.dados()
    Pl = shapely.STRtree([shapely.Polygon(b['ret']).buffer(1.6) for b in B])
    import json
    ru = json.load(open(os.path.join(C.DADOS, 'ruas.json')))
    vv = shapely.union_all([shapely.LineString(r['p']).buffer(r['l'] / 2 + 1.2) for r in ru] + [vias, shapely.box(-31, -14, 9.5, 48)])
    k = 0
    alvo = {1980: 420, 1988: 400, 1998: 340, 2003: 330, 2011: 330, 2026: 340}[ano]
    r2 = np.random.default_rng(12)
    for _ in range(9000):
        if k >= alvo:
            break
        x, y = r2.uniform(-190, 190), r2.uniform(-190, 190)
        s, i, ro = r2.uniform(.55, 1.05), r2.integers(0, 10), r2.uniform(0, 6)
        d = math.hypot(x, y)
        if d > 190 or (-30 < x < 14 and -26 < y < 50) or (-88 < x < -30 and -16 < y < 53):
            continue
        p = shapely.Point(x, y)
        if vv.contains(p):
            continue
        if any(B[j]['ano'] <= ano or ano >= 2003 for j in Pl.query(p) if Pl.geometries[j].contains(p)):
            continue
        n = ('arvA', 'arvC', 'arvC', 'arvB', 'arvA', 'arvC', 'jeriva', 'arvC', 'arvA', 'arvC')[i]
        if (n == 'arvB' and s > .9) or d < 60:
            n = 'arvC'
        _planta(n, col, x, y, ro, s * {1980: .85, 1988: .88}.get(ano, .95), -.15)
        k += 1
    # eucaliptos em renque (foram sumindo com o bairro)
    for i in range({1980: 26, 1988: 20, 1998: 9, 2003: 6, 2011: 5, 2026: 4}[ano]):
        x, y = (27 + 3.1 * i + r2.uniform(-.6, .6), 26 + .35 * i + r2.uniform(-.8, .8)) if i < 14 else (-96 + 2.9 * (i - 14), -44 + r2.uniform(-1, 1))
        if not vv.contains(shapely.Point(x, y)) and not len([j for j in Pl.query(shapely.Point(x, y)) if B[j]['ano'] <= ano and Pl.geometries[j].contains(shapely.Point(x, y))]):
            _planta('euca', col, x, y, r2.uniform(0, 6), r2.uniform(.78, 1.1), -.2)
    if ano <= 1988:
        gado(col, ano)
    if ano <= 1988:
        # campo de capim alto com trilhas; mais ralo longe
        campo = shapely.box(-28, -14.3, 11.0, 58).difference(vias)
        if ano == 1988:
            campo = campo.difference(shapely.Polygon(LOTE80).buffer(.3))
        espalha(col, ['capim0', 'capim1', 'capim2', 'capim3', 'mato0', 'mato1'], campo, 9.0 * perto, (.6, 1.5), 1, pesos=[.22, .22, .22, .22, .06, .06])
        espalha(col, ['capim0', 'capim1', 'capim2', 'mato2'], shapely.box(-75, -26.5, 75, -21.2).union(shapely.box(-86, -14.4, -28, 0)).union(shapely.box(16.8, -14.2, 60, 14)).difference(vias), 5.0 * perto, (.5, 1.2), 2)
        espalha(col, ['grama0', 'grama1', 'grama2', 'capim3'], shapely.box(-60, -23, 45, -12.6).difference(vias.buffer(-.55)), 9 * perto, (.6, 1.4), 3)
        espalha(col, ['capim0', 'capim2', 'capim3'], shapely.box(-120, -120, 120, 120).difference(shapely.box(-30, -27, 62, 58)).difference(vv), .55 * perto, (.9, 2.0), 4, limite=9000)
        for i in range(14):
            x, y = rng.uniform(-26, 9), rng.uniform(-12, 40)
            if ano == 1980 or not (-19 < x < 7 and y < 18):
                if not vias.contains(shapely.Point(x, y)):
                    _planta(f'arb{i % 3}', col, x, y, rng.uniform(0, 6), rng.uniform(.9, 2.0))
        if ano == 1988:
            espalha(col, ['grama0', 'grama1', 'mato1', 'capim1'], shapely.Polygon(LOTE80).difference(shapely.box(-13, 1.5, 4, 9.5)), 3.0 * perto, (.5, 1.0), 6, pesos=[.45, .45, .05, .05])
        return
    # canteiros junto à guia, faixa oeste e calçada leste
    gf = [shapely.box(-29, -13.75, -18.3, -12.2), shapely.box(-16.5, -13.75, -12.5, -13.05), shapely.box(3.2, -13.7, 8.8, -12.6)]
    oeste = shapely.box(-22.9, -8.5, -18.7, 15.5)
    leste = shapely.LineString([(9.55, -5), (9.0, 5), (8.4, 17), (7.2, 40)]).buffer(.42)
    dg = {1998: 26, 2003: 70, 2011: 70, 2026: 60}[ano]
    gr = ['grama0', 'grama1', 'grama2', 'grama3']
    if ano >= 2003:
        espalha(col, gr, shapely.union_all(gf + [leste]), dg * perto, (.6, 1.15), 11, dz=.14)
        espalha(col, gr, oeste, dg * .75 * perto, (.6, 1.1), 12, dz=.13)
        cant = shapely.Polygon(suave(S.P_CANTEIRO, 60).tolist() + [(6.3, 4.9), (6.3, -2.2), (5.6, -3.6), (3.2, -4.6), (1.2, -4.8)]).buffer(-.12)
        A = [(x, y) for x, y in cant.exterior.coords]
        n0 = len(col.objects)
        espalha(col, gr, cant, dg * perto, (.6, 1.1), 13)
        zc = lambda x, y: .36 + .06 * math.sin(x)
        for o in list(col.objects)[n0:]:
            o.location.z = .27 + .10 * min(1, max(0, (o.location.y + 11.5) / 5))
        espalha(col, gr, shapely.box(17.2, -12.8, 24, 14), 22 * perto, (.7, 1.3), 14, dz=0)
        espalha(col, gr, shapely.box(-86, -12.5, -30.5, 26), 5 * perto, (1.2, 2.6), 15)
    else:
        espalha(col, ['grama0', 'grama1', 'capim0', 'capim1', 'mato0'], shapely.union_all(gf + [oeste, leste, shapely.box(17.2, -12.8, 24, 14)]), dg * .6 * perto, (.5, 1.1), 11, dz=.10, pesos=[.4, .4, .08, .07, .05])
        espalha(col, gr, shapely.box(-86, -12.5, -30.5, 26), 5 * perto, (1.2, 2.6), 15)
        for x, y, n, s in ((-20.6, 3, 'arvC', .8), (-20.4, -5.2, 'arb1', 1.7), (9.3, 5.5, 'arvC', .7)):
            _planta(n, col, x, y, 1.0, s, .1)
        return
    # butiás da calçada (fotos 1, 2, 3 e 6)
    e = {2003: .55, 2011: .72, 2026: 1.05}[ano]
    pos = [(-20.6, -4.6, 2, 1.0), (-20.7, .8, 0, .95), (-20.8, 5.6, 1, 1.1), (-20.9, 10.5, 1, .9), (9.35, -6.2, 1, 1.05), (9.0, -1.6, 0, .85), (8.35, 13.4, 0, .9), (7.95, 18.6, 1, 1.1)]
    for x, y, i, s in pos:
        _planta(f'butia{i}', col, x, y, rng.uniform(0, 6), s * e, .12)
    if ano == 2026:
        _planta('butia_morto', col, -19.6, -10.6, 1.0, .95, .12)
    else:
        _planta('butia1', col, -19.6, -10.6, 1.0, e * .8, .12)
    for i, (x, y) in enumerate(((6.7, 21.2), (6.4, 23.6), (6.2, 26.4), (5.9, 29.5))):
        _planta(f'areca{i % 3}', col, x, y, i * 1.7, {2003: .55, 2011: .85, 2026: 1.15}[ano], .1)
    # planta-símbolo do canteiro
    if ano == 2003:
        for x, y, r, s in ((2.7, -8.5, .4, .95), (4.1, -7.7, 2.2, 1.05), (5.4, -7.0, 4.2, .88)):
            _planta('strel_media', col, x, y, r, s, z=.34)
    elif ano == 2011:
        for x, y, r, s in ((2.7, -8.5, .4, 1.0), (4.1, -7.7, 2.2, 1.12), (5.4, -7.0, 4.2, .92)):
            _planta('strel_grande', col, x, y, r, s, z=.34)
        _planta('strel_nova', col, -24.5, 1.5, 1.0, 1.7, .1)
    if ano < 2026:
        for x, y in ((3.6, -10.2), (6.3, -8.6), (7.2, -5.4)):
            _planta('strel_baixa', col, x, y, x, {2003: .6, 2011: 1.0}[ano], z=.34)
    # arbustos rentes ao muro
    p = suave(S.P_FRENTE, 200)
    t = norm(np.gradient(p, axis=0))
    nr = np.c_[t[:, 1], -t[:, 0]]
    for i, k in enumerate(np.linspace(34, 108, {2003: 11, 2011: 16, 2026: 13}[ano]).astype(int)):
        q = p[k] + nr[k] * .62
        s = {2003: .45, 2011: .85, 2026: 1.25}[ano] * rng.uniform(.75, 1.2)
        _planta(f'arb{i % 3}', col, *q, rng.uniform(0, 6), s, .12)
    p = suave(S.P_55, 200)
    for i, k in enumerate((150, 160, 170, 180)):
        _planta(f'arb{i % 3}', col, p[k][0] - .3, p[k][1] - .75, i, {2003: .4, 2011: .7, 2026: .9}[ano], .12)
    for i, y in enumerate(np.linspace(-1, 4.4, 6)):
        _planta(f'arb{i % 3}', col, 7.0, y, i, {2003: .4, 2011: .75, 2026: .5}[ano], z=.38)
    if ano == 2026:                                  # mato nas juntas e beiradas
        piso = shapely.Polygon([(-18, -13.6), (8.2, -13.6), (8.8, -9), (5.5, -12.2), (1.6, -12.1), (1.4, -5.6), (-5, -6.2), (-9, -10), (-12, -10.8), (-17, -8), (-18, -9)])
        espalha(col, ['grama0', 'grama2', 'mato0', 'mato1', 'capim1'], piso, 1.5 * perto, (.35, 1.0), 21, dz=.14, pesos=[.42, .33, .10, .08, .07])
        mr = suave(S.P_FRENTE, 100)
        beira = shapely.LineString(mr).buffer(.55).union(shapely.LineString(suave(S.P_55, 100)).buffer(.6)).union(shapely.box(-18, -13.9, 8, -13.5))
        espalha(col, ['capim0', 'capim2', 'mato0', 'mato1', 'mato2', 'grama1'], beira, 7 * perto, (.4, 1.15), 22, dz=.12)
        espalha(col, ['capim0', 'capim1', 'capim3', 'mato2'], cant, 7 * perto, (.6, 1.2), 23, dz=.3)
        espalha(col, ['capim0', 'capim3', 'mato1'], oeste.union(shapely.union_all(gf)).union(leste), 3 * perto, (.5, 1.1), 24, dz=.12)
        folhas_secas(col)


def gado(col, ano):
    """nelores pastando nos terrenos vazios."""
    from skimage.measure import marching_cubes
    h = .04
    x, y, z = np.arange(-1.5, 1.8, h), np.arange(-.5, .5, h), np.arange(-.05, 1.75, h)
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')

    def eli(c, r):
        return (np.sqrt(sum(((A - a) / b) ** 2 for A, a, b in zip((X, Y, Z), c, r))) - 1) * min(r)

    def cap(p, q, r0, r1):
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1] + (Z - p[2]) * d[2]) / (d @ d), 0, 1)
        return np.sqrt((X - p[0] - d[0] * t) ** 2 + (Y - p[1] - d[1] * t) ** 2 + (Z - p[2] - d[2] * t) ** 2) - (r0 + (r1 - r0) * t)

    def smin(a, b, k):
        q = np.clip(.5 + .5 * (b - a) / k, 0, 1)
        return b * (1 - q) + a * q - k * q * (1 - q)
    pelo = [M.pintura('#d9d3c6', rug=.85, sujo=.2), M.pintura('#8a5a3a', rug=.85, sujo=.2), M.pintura('#c9bda8', rug=.85, sujo=.3)]
    malhas = []
    for pasta in (True, False):
        d = smin(eli((0, 0, .98), (.92, .33, .38)), eli((.55, 0, .98), (.45, .30, .42)), .15)
        d = smin(d, eli((-.6, 0, 1.05), (.42, .29, .36)), .12)
        d = smin(d, eli((.52, 0, 1.40), (.22, .11, .20)), .10)
        n1, n2 = ((1.18, 0, .62), (1.42, 0, .24)) if pasta else ((1.12, 0, 1.36), (1.48, 0, 1.16))
        d = smin(d, cap((.75, 0, 1.12), n1, .24, .13), .12)
        d = smin(d, cap(n1, n2, .125, .075), .05)
        for s in (-1, 1):
            d = np.minimum(d, cap((n1[0] - .02, s * .08, n1[2] + .06), (n1[0] - .08, s * .27, n1[2] + .02), .05, .02))
            for px in (.62, -.72):
                d = smin(d, cap((px, s * .19, .80), (px + .02, s * .17, .02), .105, .045), .07)
        d = smin(d, cap((-.98, 0, 1.15), (-1.05, 0, .45), .03, .025), .04)
        v, f, _, _ = marching_cubes(d, 0, spacing=(h, h, h))
        malhas.append((v + [x[0], y[0], z[0]], f[:, ::-1]))
    rng = np.random.default_rng(14)
    pts = [(-3, 3), (1.5, 7.5), (-10, 9), (-22, 24), (-6, 26), (3, 31), (29, -4), (35, 3), (23, -52), (10, -60), (15, -68), (-2, -58), (30, -61), (-9, -66)] if ano == 1980 else [(-4, 27), (4, 33), (33, -3), (39, 4), (19, -57), (8, -64)]
    for i, (a, b) in enumerate(pts):
        v, f = malhas[int(rng.random() < .3)]
        m = Malha()
        m.add(v, f, 0, smooth=True)
        o = m.obj('boi', (pelo[int(rng.choice([0, 0, 0, 2, 1]))],), col, (a, b, float(cota(a, b))), (0, 0, rng.uniform(0, 6.28)), rng.uniform(.85, 1.08))
        o.pass_index = ID['obra']


def folhas_secas(col):
    rng = np.random.default_rng(3)
    m = Malha()
    n = 2600
    x, y = rng.uniform(-18, 9, n), rng.uniform(-13.6, -4.8, n)
    p = suave(S.P_FRENTE, 200)
    k = rng.random(n) < .55
    i = rng.integers(20, 150, n)
    d = np.abs(rng.normal(0, .5, n)) + .15
    t = norm(np.gradient(p, axis=0))
    x = np.where(k, p[i, 0] + t[i, 1] * d, x)
    y = np.where(k, p[i, 1] - t[i, 0] * d, y)
    a, s = rng.uniform(0, TAU, n), rng.uniform(.03, .075, n)
    z = cota(x, y) + .152 + rng.uniform(0, .012, n)
    q = []
    for sx, sy in ((-1, 0), (0, -.45), (1, 0), (0, .45)):
        q.append(np.c_[x + s * (sx * np.cos(a) - sy * np.sin(a)), y + s * (sx * np.sin(a) + sy * np.cos(a)), z + rng.uniform(0, .018, n)])
    v = np.stack(q, 1).reshape(-1, 3)
    m.add(v, np.arange(4 * n).reshape(-1, 4), 0)
    o = m.obj('folhas_secas', (_mat('folhaseca', '#7a5a33', '#4f3a24', .2),), col)
    o.pass_index = ID['veg']


def praca(ano, col):
    """Praça do Cristo: caminhos, guarda-corpo branco e muretas."""
    m = Malha()
    x0, y0 = K.CRISTO
    for a, b, w in (((-30.5, 6), (x0 + 5, y0 - 3), 2.2), ((x0, -12.5), (x0, y0 - 9), 3.0), ((-31, 34), (x0 + 6, y0 + 4), 2.0)):
        a, b = np.array(a, float), np.array(b, float)
        t = norm(b - a)
        n = np.array([-t[1], t[0]])
        L = np.linalg.norm(b - a)
        s = np.linspace(0, 1, int(L / 1.2) + 2)
        c = a + (b - a) * s[:, None]
        G_ = np.stack([c - n * w / 2, c, c + n * w / 2], 1)
        m.grade(np.dstack([G_, cota(G_[..., 0], G_[..., 1]) + .06]), 0, G_, inv=False)
    # alambrado branco ao longo da calçada
    pts = [(-30.2, -10.5), (-30.2, 5), (-30.2, 8.0), (-30.2, 33), (-30.2, 36), (-30.2, 52)]
    for a, b in ((0, 1), (2, 3), (4, 5)):
        a, b = np.array(pts[a], float), np.array(pts[b], float)
        L = np.linalg.norm(b - a)
        n = int(L / 1.6) + 1
        q = [a + (b - a) * i / n for i in range(n + 1)]
        for p in q:
            z = float(cota(*p))
            m.caixa((*p, z + .55), (.07, .07, 1.1), 1)
        for i in range(n):
            za, zb = float(cota(*q[i])), float(cota(*q[i + 1]))
            for dz in (.35, .70, 1.05):
                m.perfil((*q[i], za + dz), (*q[i + 1], zb + dz), perfil_ret(.045, .06), 1)
    o = m.obj('praca', (R.mat_calcada(max(1998, ano)), M.pintura('#dfe1dd', sujo={2003: .1}.get(ano, .35))), col)
    o.pass_index = ID['rua']


def ruas_bairro(ano, col):
    """demais ruas do bairro com o traçado real."""
    import json
    ru = json.load(open(os.path.join(C.DADOS, 'ruas.json')))
    m = Malha()
    for k, r in enumerate(ru):
        p = np.array(r['p'], float)
        if len(p) < 2:
            continue
        if r['n'] in ('Rua Marechal Rondon', 'Avenida Marechal Rondon') and abs(p[:, 1] + 18).max() < 8:
            continue
        if r['n'] == 'Rua Maria Francisca Marcondes' and p[:, 1].max() < 140:
            continue
        L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
        n = max(2, int(L / 4))
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        t = np.linspace(0, s[-1], n)
        c = np.stack([np.interp(t, s, p[:, j]) for j in range(2)], 1)
        tg = norm(np.gradient(c, axis=0))
        nn = np.c_[-tg[:, 1], tg[:, 0]]
        for off, w, mt, dz in ((0, r['l'], 0, .03 + .004 * (k % 5)),) + (((r['l'] / 2 + .8, 1.7, 1, .12), (-r['l'] / 2 - .8, 1.7, 1, .12)) if ano >= 1998 else ()):
            u = np.linspace(-w / 2, w / 2, 4)
            G_ = c[:, None] + nn[:, None] * (off + u)[None, :, None]
            m.grade(np.dstack([G_, cota(G_[..., 0], G_[..., 1]) + dz]), mt, G_, inv=False)
    # normais para cima
    o = m.obj('ruas_bairro', (R.mat_terra(ano) if ano <= 1988 else R.mat_asfalto(ano), R.mat_calcada(max(ano, 1998))), col)
    o.pass_index = ID['rua']
    if ano <= 1988:
        o.data.attributes.new('trilha', 'FLOAT', 'POINT')
    return o


def emissora_vizinha(ano, col):
    """prédio bege da esquina oposta, gradil e gramado (foto 2, à direita)."""
    m = Malha()
    x0, x1, y0, y1 = 24.5, 41.2, -12.6, .8
    m.caixa(((x0 + x1) / 2, (y0 + y1) / 2, 1.75), (x1 - x0, y1 - y0, 3.9), 0)
    m.caixa(((x0 + x1) / 2, (y0 + y1) / 2, 3.78), (x1 - x0 + .5, y1 - y0 + .5, .26), 1)
    for y in np.arange(y0 + 1.5, y1 - 1, 2.6):
        m.caixa((x0 - .01, y, 1.9), (.06, 1.7, 1.1), 2)
        m.caixa((x0 - .03, y, 1.9), (.05, .05, 1.1), 3)
    for x in np.arange(x0 + 1.6, x1 - 1, 2.8):
        m.caixa((x, y0 - .01, 1.9), (1.8, .06, 1.1), 2)
        m.caixa((x, y0 - .03, 1.9), (.05, .05, 1.1), 3)
    o = m.obj('emissora_vizinha', (M.pintura('#c9bfa4', sujo=.35, relevo=.25), M.pintura('#8d7f68', sujo=.4), M.vidro('#10171a'), M.pintura('#d8d6cc')), col)
    c = S.cerca_tela([(17.0, 14), (17.3, -9.5), (20.5, -12.9), (60, -12.9)], 1.9, 2.6, 0.0)
    o2 = c.obj('gradil', (M.concreto('#a39e92', sujo=.5), M.metal('#7e8283'), S.mat_tela(9, .09)), col)
    b = Malha()
    pts = np.array([(17.0, 14), (17.3, -9.5), (20.5, -12.9), (60, -12.9)], float)
    for a, e in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(e - a)
        n = int(L / 2) + 1
        for i in range(n):
            q = a + (e - a) * (i + .5) / n
            b.caixa((*q, float(cota(*q)) + .15), (L / n + .02, .16, .8), 0, rot=math.atan2(*(e - a)[::-1]))
    o3 = b.obj('mureta', (M.concreto('#a49d8c', sujo=.6),), col)
    _marca((o, o2, o3), ID['vizinho'])


def carros(ano, col):
    r = math.radians
    zc = lambda x, y, dz=.15: (x, y, float(cota(x, y)) + dz)
    out = []
    add = lambda *a, **k: out.extend(V.carro(*a, **k))
    if ano == 1980:
        add('fusca', '#4f7597', col, zc(-23.5, -16.2, .05), r(4), .45, 0, 'ferro')
    elif ano == 1988:
        add('kombi', '#e3e0d3', col, zc(-1.0, -12.0, .05), r(178), .35, 0, 'ferro')
        add('gol', '#7e2a22', col, zc(27, -20.3, .05), r(181), .35, 0, 'ferro')
    elif ano == 1998:
        add('parati', '#aeb2b5', col, zc(-12.5, -12.9, .02), r(181), .12, .65)
        add('gol', '#d7d8d6', col, zc(-2.6, -12.9, .02), r(180), .2, 0)
        add('kombi', '#e6e5df', col, zc(31, -15.3, .02), r(180), .2, 0, 'ferro')
        add('fusca', '#b9a26b', col, zc(-44, -20.7, .02), r(0), .3, 0, 'ferro')
    elif ano == 2003:
        for i, x in enumerate((-7.45, -4.95, -2.45)):
            add('parati', '#a9adb1', col, zc(x, -8.6 + .12 * i), r(97 + i), .03, .75, faixa=True)
        add('picape', '#4c4d4d', col, zc(.35, -8.75), r(86), .08, .6, 'liga')
    elif ano == 2011:
        add('206', '#a9acae', col, zc(-3.95, -8.4), r(93), .08, .7, 'liga')
        add('fiesta', '#b1b4b5', col, zc(-.75, -8.7), r(91), .08, .7)
        add('fit', '#202327', col, zc(8.35, -15.3, .02), r(12), .05, .5, 'liga')
        add('kombi', '#e2e1db', col, zc(16.2, 12.0, .02), r(94), .2, 0, 'ferro')
    elif ano == 2026:
        add('uno', '#8b8676', col, zc(-5.0, -8.3), r(96), .55, .15, 'ferro')
    _marca(out, ID['carros'])
    return out


def lixo(col):
    """saco de lixo, entulho e letras caídas (2026)."""
    from skimage.measure import marching_cubes
    h = .02
    g = np.arange(-.4, .4, h)
    X, Y, Z = np.meshgrid(g, g, g, indexing='ij')
    a = np.arctan2(Y, X)
    r = np.sqrt((X / .27) ** 2 + (Y / .25) ** 2 + (Z / .20) ** 2)
    d = r - 1 - .09 * np.sin(7 * a + 4 * Z * 9) - .07 * np.sin(13 * a - 30 * Z) * (Z > -.1)
    d = np.minimum(d, np.maximum(np.hypot(X, Y) / .05 - 1 - 1.2 * np.maximum(0, Z - .22) / .1, np.abs(Z - .22) / .08 - 1))
    v, f, _, _ = marching_cubes(d, 0, spacing=(h, h, h))
    v += g[0]
    m = Malha()
    for x, y, s, ro in ((-17.0, -12.75, 1.15, 0), (-16.55, -12.9, .8, 1.2), (-17.35, -12.6, .7, 2.2)):
        c, q = math.cos(ro), math.sin(ro)
        m.add(v @ np.array([[c, q, 0], [-q, c, 0], [0, 0, 1]]) * s + [x, y, float(cota(x, y)) + .15 + .19 * s], f[:, ::-1], 0, smooth=True)
    rng = np.random.default_rng(5)
    for _ in range(46):
        x, y = rng.uniform(-3.5, .8), rng.uniform(-5.9, -5.3)
        s = rng.uniform(.03, .14)
        m.caixa((x, y, .15 + s * .4), (s * 1.6, s, s * .8), 1, rot=rng.uniform(0, 6))
    o = m.obj('lixo', (M.borracha('#0d0d0e', .32), M.concreto('#a9a397', sujo=.4)), col)
    o.pass_index = ID['obra']


def cones(col, pts):
    m = Malha()
    for x, y in pts:
        z = float(cota(x, y)) + .15
        m.caixa((x, y, z + .02), (.36, .36, .04), 1)
        for a, b, mt in ((0, .22, 0), (.22, .36, 2), (.36, .48, 0), (.48, .60, 2), (.60, .70, 0)):
            f = lambda q: .13 - .10 * q / .7
            m.tubo((x, y, z + .04 + a), (x, y, z + .04 + b), f(a), f(b), 16, mt)
    o = m.obj('cones', (M.pintura('#e2571b', rug=.45, sujo=.1), M.borracha('#1b1b1b'), M.pintura('#eeeeea', rug=.35, sujo=.1)), col)
    o.pass_index = ID['obra']


def obra(col, fase):
    """canteiro de obras de 2003: andaimes, montes de areia e brita, tapume, betoneira."""
    m = Malha()
    rng = np.random.default_rng(6)
    xs = np.arange(-6.4, 6.0, 1.75)
    for k in range(len(xs)):
        for y in (-6.6, -7.7):
            m.tubo((xs[k], y, 0), (xs[k], y, 4.4), .024, n=6, mat=0)
    for z in (2.0, 3.9):
        for k in range(len(xs) - 1):
            for y in (-6.6, -7.7):
                m.tubo((xs[k], y, z), (xs[k + 1], y, z), .022, n=6, mat=0)
            m.caixa(((xs[k] + xs[k + 1]) / 2, -7.15, z + .04), (1.72, .9, .04), 1)
            if k % 2 == 0:
                m.tubo((xs[k], -7.7, z - 1.9), (xs[k + 1], -7.7, z), .018, n=5, mat=0)
    for (x, y, r, h, mt) in ((-14.0, -11.6, 1.9, 1.05, 2), (-10.2, -11.9, 1.6, .85, 3), (4.8, -11.4, 1.5, .8, 2)):
        rr, a = np.linspace(0, 1, 26), np.linspace(0, TAU, 60, endpoint=False)
        n1 = rng.normal(0, .02, (60, 26))
        P = np.stack([x + np.cos(a)[:, None] * rr * r * (1 + .10 * np.sin(3 * a + x))[:, None], y + np.sin(a)[:, None] * rr * r * .8 * (1 + .08 * np.sin(5 * a))[:, None], .12 + h * np.exp(-(rr * 1.7) ** 2)[None] + n1 * (1 - rr)], -1)
        m.grade(P, mt, P[..., :2], fecha_u=True)
    for i in range(9):                                 # pilha de blocos
        for j in range(4):
            for l in range(5):
                if rng.random() < .94:
                    m.caixa((8.0 - .42 * (j % 4), -10.5 + .16 * i * 1.0, .25 + .2 * l), (.39, .14, .19), 4)
    # betoneira
    bx, by = -16.8, -11.9
    a = np.linspace(0, TAU, 24, endpoint=False)
    zz, rr = np.array([-.5, -.42, -.1, .25, .5]), np.array([.15, .36, .42, .34, .20])
    P = np.stack([np.cos(a)[:, None] * rr, np.sin(a)[:, None] * rr, np.broadcast_to(zz, (24, 5))], -1)
    c, s = math.cos(.9), math.sin(.9)
    P = P @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + [bx, by, 1.15]
    m.grade(P, 5, fecha_u=True)
    for sx in (-.45, .45):
        m.tubo((bx + sx, by, .15), (bx, by, 1.15), .03, n=6, mat=5)
        m.tubo((bx + sx, by - .3, .36), (bx + sx, by - .36, .36), .2, n=16, mat=6)
    def solto(nome, c1, c2, esc):
        g = No(nome)
        p = g.pos()
        v = g.voronoi(p, esc, 'F1', 'Color')
        n = g.ruido(p, 3, 5)
        co = g.mix(g.sep(v)[0], srgb(c1), srgb(c2))
        co = g.mix(g.m('MULTIPLY', n, .5), co, tuple(x * .5 for x in srgb(c1)))
        return g.saida(g.principled(co, .95, 0, g.bump(g.voronoi(p, esc), .8, .02)))
    o = m.obj('obra', (M.metal('#8f9294', rug=.5, sujo=.4), M.pintura('#9a7a50', sujo=.4), solto('areia', '#c9a878', '#b8925f', 160), solto('brita', '#8f8f8d', '#5f6062', 34), M.concreto('#98948a'), M.aco('#c98a1e', ferrugem=.2), M.borracha()), col)
    o.pass_index = ID['obra']


def placa_lote(col):
    """placa pintada à mão no terreno de 1980."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    im = Image.new('RGB', (900, 560), '#e6dfc9')
    d = ImageDraw.Draw(im)
    f = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
    try:
        d.text((450, 150), 'VENDE-SE', font=f(150), fill='#a3271c', anchor='mm')
        d.text((450, 320), 'ESTE TERRENO', font=f(94), fill='#22303c', anchor='mm')
        d.text((450, 450), 'ALTO DE SÃO PEDRO', font=f(66), fill='#22303c', anchor='mm')
    except OSError:
        pass
    im = im.filter(ImageFilter.GaussianBlur(1.6))
    I = bpy.data.images.new('placa_lote', 900, 560)
    a = np.ones((560, 900, 4), np.float32)
    a[..., :3] = np.asarray(im, np.float32)[::-1] / 255
    I.pixels.foreach_set(a.ravel())
    I.pack()
    g = No('placa_lote')
    c = g.imagem(I, g.uv())[0]
    n = g.ruido(g.pos(), 6, 6, .7)
    c = g.mix(g.faixa(n, .52, .72), c, srgb('#8a7350'))
    mt = g.saida(g.principled(c, .8))
    m = Malha()
    x, y = -6.5, -11.4
    z = float(cota(x, y))
    m.add([[x - .9, y, z + 1.0], [x + .9, y, z + 1.0], [x + .9, y + .05, z + 2.12], [x - .9, y + .05, z + 2.12]], [[0, 1, 2, 3]], 0, [[0, 0], [1, 0], [1, 1], [0, 1]])
    m.caixa((x, y + .06, z + 1.56), (1.8, .03, 1.1), 1)
    for s in (-.7, .7):
        m.caixa((x + s, y + .11, z + .9), (.09, .09, 2.2), 1)
    o = m.obj('placa_lote', (mt, M.pintura('#7d6547', sujo=.4)), col)
    o.pass_index = ID['obra']


def monta(ano, fase='pronto', torre=True, com_carros=True, longe=True, setor=(232, 402), perto=1.0, det=60, tex='/tmp', det_centros=None):
    """ano: 1980|1988|1998|2003|2011|2026; fase (2003): 'bloco'|'reboco'|'pronto'."""
    _F.clear()
    V.limpa()
    raiz = bpy.context.scene.collection
    c = {k: colecao(k, raiz) for k in ('sede', 'torre', 'rua', 'veg', 'casas', 'fundo', 'carros', 'marcos')}
    out = {}
    r = R.monta(ano, c['rua'])
    _marca(r.values(), ID['rua'])
    ruas_bairro(ano, c['rua'])
    praca(ano, c['rua'])
    vegetacao(ano, c['veg'], perto)
    objs, mu = C.monta(ano, c['casas'], max_det=det, **({'det_centros': det_centros} if det_centros else {}))
    for i, o in enumerate(objs):
        o.pass_index = ID['casas'] + int(o['ano']) - 1950
    mu.pass_index = ID['muros']
    _marca([K.cristo(ano, c['marcos'])], ID['cristo'])
    if ano >= 1988:
        _marca([K.vizinho(ano, c['marcos'])], ID['vizinho'])
    if ano >= 1998:
        emissora_vizinha(ano, c['marcos'])
    _marca([K.mastro((-92, 66), 46, c['marcos'])] + ([K.mastro((34, 9), 38, c['marcos'])] if ano >= 1998 else []), ID['vizinho'])
    a, b, _ = P.rede(ano, c['marcos'])
    a.pass_index, b.pass_index = ID['postes'], ID['fios']
    if ano >= 2011:
        P.placa_proibido(c['marcos'], ano).pass_index = ID['postes']
    # torre
    if torre and ano >= 1988:
        tj, ex, bal, pts = T.monta(ano, c['torre'])
        _marca([o for _, _, o in tj] + ex, ID['torre'])
        bo = bal.obj('balizas', (M.metal('#6b6d6c'), M.vidro('#5a0808', .1)), c['torre'])
        bo.pass_index = ID['torre']
        out['balizas'] = pts
    # sede
    n0 = set(c['sede'].objects)
    if ano == 1980:
        cr = S.cerca_tela([(-18, -11.2), (6.8, -11.4), (7.4, 17), (-18.5, 17.5), (-18, -11.2)], 1.35, 2.6, .05, tela=False, fios=4, mourao='madeira')
        o = cr.obj('cerca', (_casca('mourao', '#5b4a39', '#85735c', 8, .3), M.metal('#7a6a58', m=.4, sujo=.5)), c['sede'])
        placa_lote(c['sede'])
    elif ano == 1988:
        S.monta_1988(c['sede'])
        cr = S.cerca_tela([(-17.6, -9.6), (-9.6, -9.6)], 2.1, 2.6)
        cr.junta(S.cerca_tela([(-5.6, -9.6), (6.0, -9.6), (6.0, 16.5), (-17.6, 16.5), (-17.6, -9.6)], 2.1, 2.6))
        cr.obj('cerca', (M.concreto('#b0aa9d', sujo=.2), M.metal('#8d9192'), S.mat_tela(9, .09)), c['sede'])
        g = Malha()
        for x0, x1 in ((-9.5, -7.65), (-7.55, -5.7)):
            for p, q in (((x0, .15), (x1, .15)), ((x0, 2.0), (x1, 2.0)), ((x0, .15), (x0, 2.0)), ((x1, .15), (x1, 2.0)), ((x0, .15), (x1, 2.0))):
                g.tubo((p[0], -9.6, p[1]), (q[0], -9.6, q[1]), .025, n=7, mat=0)
            g.add([[x0, -9.6, .15], [x1, -9.6, .15], [x1, -9.6, 2.0], [x0, -9.6, 2.0]], [[0, 1, 2, 3]], 1, [[0, 0], [1.85, 0], [1.85, 1.85], [0, 1.85]])
        g.obj('portao88', (M.aco('#7f8a8c', ferrugem=.1), S.mat_tela(9, .09)), c['sede'])
        # acesso de cascalho
        ga = R.poligono([(-9.6, -13.9), (-5.6, -13.9), (-5.2, 1.6), (-12.8, 1.6), (-12.8, -2), (-9.8, -6)], .05)
        ga.obj('acesso', (R.mat_terra(1989),), c['sede']).data.attributes.new('trilha', 'FLOAT', 'POINT')
    elif ano == 1998:
        out['sede'] = S.monta_1998(c['sede'], tex)
        pt = R.poligono([(-17.5, -9.2), (6.0, -9.2), (5.9, 16.7), (-17.6, 15.7)], .03)
        pt.obj('patio', (M.concreto('#8b867a', sujo=.7),), c['sede'])
    else:
        out['sede'] = S.monta_moderna(ano, c['sede'], fase)
        pt = R.poligono([(-17.5, -5.5), (-14, -9), (-9.0, -9.2), (-7, -5.8), (6.0, -4.4), (5.9, 16.7), (-17.6, 15.7)], .03)
        pt.obj('patio', (M.concreto('#8b867a', sujo=.4 if ano < 2026 else .9),), c['sede'])
        cs = out['sede'].get('canteiro_solo')
        if cs is not None:
            cs.data.materials.append(R.mat_solo(ano))
    for o in c['sede'].objects:
        n = o.name
        o.pass_index = (ID['letras'] if n.startswith(('letra', 'van', 'num')) else ID['faixa'] if n.startswith('faixa') else ID['portao'] if n.startswith('portao') else ID['base'] if n.startswith(('base', 'prato')) else ID['sede'])
    for i, o in enumerate(out.get('sede', {}).get('letras', []) or []):
        o.pass_index = 30 + i
    if com_carros:
        carros(ano, c['carros'])
    if ano == 2026:
        lixo(c['carros'])
    if ano == 2003:
        if fase == 'pronto':
            cones(c['carros'], ((-8.6, -10.6), (-8.35, -10.2)))
        else:
            obra(c['carros'], fase)
    if longe:
        F.relevo(c['fundo'], *setor).pass_index = ID['fundo']
        F.cidade(c['fundo'], ano, *setor).pass_index = ID['fundo']
        for o in F.bosque(c['fundo'], [_F['longe0'], _F['longe1'], _F['longe2']], *setor, ano=ano):
            o.pass_index = ID['bosque']
    out['col'] = c
    return out
