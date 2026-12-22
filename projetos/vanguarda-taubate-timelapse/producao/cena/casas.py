"""Casas do bairro (posição e tamanho reais, aparência inventada) + telhados, caixas d'água e antenas de TV por época."""
import json
import math
import os
import numpy as np
from .malha import Malha, norm, TAU, suave, perfil_ret
from .nos import No, srgb
from .terreno import cota, DADOS
from . import materiais as M

FORA = {377, 378}              # sede e vizinho têm modelo próprio
PALETA = ['#e8e2d2', '#ded3b6', '#e9e4da', '#d8c49a', '#e0b98f', '#cfd6cf', '#b9cbd6', '#d9b7a0', '#e6dcc0', '#c9cfae', '#efe9df', '#d9a87c',
          '#e3cf9c', '#bfb8ab', '#d6d2c8', '#c7a58a', '#e2d7c9', '#aec0b2', '#dfe3e4', '#cc8f6c']
_B = None


def dados():
    """lista de construções com ano de surgimento sorteado (mais perto da torre = mais recente)."""
    global _B
    if _B is None:
        _B = json.load(open(os.path.join(DADOS, 'entorno.json')))
        rng = np.random.default_rng(55)
        for i, b in enumerate(_B):
            p = np.array(b['ret'])
            c = p.mean(0)
            d = float(np.hypot(*(c - [-4, -5])))
            u = rng.random() * .75 + .25 * rng.random()
            u = np.clip(u + .34 * max(0, 1 - d / 150) - .06, 0, 1)
            b['ano'] = float(np.interp(u, [0, .34, .50, .76, .84, .94, 1.0], [1950, 1979, 1987, 1997, 2002, 2010, 2024]))
            if -108 < c[1] < -24 and abs(c[0] - 4) < 64:      # primeiro plano da vista aérea: loteamento bem vazio em 1980
                b['ano'] = float(np.interp(rng.random(), [0, .10, .34, .62, .76, .92, 1.0], [1960, 1979, 1987, 1997, 2002, 2010, 2024]))
            b['c'], b['d'], b['i'] = c, d, i
        _B[376]['ano'] = 1995                    # prédio da emissora vizinha
        for k in (269, 270, 271, 272, 265, 267, 283):
            _B[k]['ano'] = [1996, 1984, 2001, 1978.0, 1986, 1974, 1992][(269, 270, 271, 272, 265, 267, 283).index(k)]
    return _B


# ------------------------------------------------------------------ materiais
def mat_parede():
    """reboco pintado: a cor vem do objeto; sujeira e desbote variam por casa."""
    g = No('parede')
    p = g.pos()
    r = g.aleat()
    s = g.sep(g.uv())
    n = g.ruido(p, .9, 6, .62)
    f = g.ruido(p, 40, 4, .7)
    e = g.ruido(g.mapa(p, (4, 4, .35)), 1, 6, .64)
    k = g.m('ADD', .25, g.m('MULTIPLY', r, .7))
    c = g.mix(g.m('MULTIPLY', g.faixa(n, .35, .8), .22), g.cor_obj(), srgb('#8d8573'))
    c = g.mix(g.m('MULTIPLY', g.faixa(e, .46, .78), g.m('MULTIPLY', k, .75)), c, srgb('#4b4437'))
    h = g.m('SUBTRACT', s[1], g.m('MULTIPLY', n, .5))
    c = g.mix(g.m('MULTIPLY', g.faixa(h, -.3, .35, 1, 0), g.m('MULTIPLY', k, .8)), c, srgb('#7d5d3f'))
    return g.saida(g.principled(c, .85, 0, g.bump(f, .2, .006)))


def mat_telha():
    """telha de barro: UV em metros (x = beiral, y = subida). cor por peça + limo por idade."""
    g = No('telha')
    p, uv = g.pos(), g.sep(g.uv())
    r = g.aleat()
    cx, cy = g.m('FLOOR', g.m('DIVIDE', uv[0], .205)), g.m('FLOOR', g.m('DIVIDE', uv[1], .36))
    wn = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D')
    g.liga(g.junta(cx, cy, r), wn.inputs['Vector'])
    fx = g.m('FRACT', g.m('DIVIDE', uv[0], .205))
    fy = g.m('FRACT', g.m('DIVIDE', uv[1], .36))
    n = g.ruido(p, .55, 6, .62)
    m_ = g.ruido(p, 9, 5, .7)
    c = g.mix(r, srgb('#b5623a'), srgb('#93492c'))
    c = g.mix(g.m('MULTIPLY', wn.outputs[0], .75), c, srgb('#cc8558'))
    c = g.mix(g.m('MULTIPLY', g.faixa(wn.outputs[0], .86, .95), .5), c, srgb('#6e3a26'))
    idade = g.m('FRACT', g.m('MULTIPLY', r, 7.31))
    c = g.mix(g.m('MULTIPLY', g.faixa(n, .35, .75), g.m('MULTIPLY', idade, .85)), c, srgb('#4a4038'))
    c = g.mix(g.m('MULTIPLY', g.faixa(m_, .55, .72), g.m('MULTIPLY', idade, .5)), c, srgb('#7b7a5c'))
    onda = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('MULTIPLY', fx, 2.0), 1.0))
    c = g.mix(g.m('MULTIPLY', g.faixa(onda, .72, 1.0), .55), c, srgb('#33241c'))
    c = g.mix(g.m('MULTIPLY', g.faixa(fy, .0, .10, 1, 0), .5), c, srgb('#38271e'))
    h = g.m('ADD', g.m('MULTIPLY', g.m('SQRT', g.m('SUBTRACT', 1.0, g.m('MULTIPLY', onda, onda), clamp=True)), 1.0), g.m('MULTIPLY', g.m('SUBTRACT', 1.0, fy), .35))
    lisa = g.atributo('relevo', 'Fac')           # 1 = já tem relevo de malha
    return g.saida(g.principled(c, .88, 0, g.bump(g.m('MULTIPLY', h, g.m('SUBTRACT', 1.0, lisa)), .9, .05), spec=.3))


def mat_fibro():
    g = No('fibro')
    p, uv = g.pos(), g.sep(g.uv())
    n = g.ruido(p, .7, 6, .64)
    e = g.ruido(g.mapa(g.uv(), (5, .4, 1)), 1, 5, .62)
    c = g.mix(g.faixa(n, .3, .75), srgb('#a3a19a'), srgb('#77756e'))
    c = g.mix(g.m('MULTIPLY', g.faixa(e, .42, .75), .75), c, srgb('#35332e'))
    o = g.m('SINE', g.m('MULTIPLY', uv[0], TAU / .177))
    # de longe a onda fica menor que 3 pixels e viraria moiré: o relevo some aos poucos com a distância
    perto = g.faixa(g.n('ShaderNodeCameraData').outputs['View Distance'], 22, 48, 1, 0)
    return g.saida(g.principled(c, .92, 0, g.bump(g.m('MULTIPLY', o, perto), .8, .04)))


def mats():
    return (mat_parede(), mat_telha(), mat_fibro(), M.concreto('#8f8b82', sujo=.8, relevo=.3), M.vidro('#12181b', .08), M.pintura('#d9d7ce', sujo=.25),
            M.aco('#6d6a62', ferrugem=.25, desbote=.3), M.pintura('#8f9ba3', sujo=.45, rug=.6), M.metal('#9ea2a4', rug=.5, sujo=.3), M.pintura('#2f6aa8', sujo=.2, rug=.45),
            M.pintura('#5b4030', sujo=.2, rug=.5))


# ------------------------------------------------------------------ peças
def _agua(m, base, u, v, larg, sub, incl, x0f, x1f, det, mat, esp=.10):
    """uma água do telhado. base: canto do beiral; u: eixo do beiral; v: subida (horizontal); incl: tan."""
    base, u, v = np.asarray(base, float), np.asarray(u, float), np.asarray(v, float)
    up = np.array([0, 0, 1.0])
    cs = math.sqrt(1 + incl * incl)
    if det and mat in (1, 2):
        pas = .205 / 6 if mat == 1 else .177 / 6
        xs = np.arange(0, larg + pas / 2, pas)
        if mat == 1:
            nl = max(1, int(round(sub * cs / .36)))
            ts, st = [], []
            for k in range(nl):
                ts += [k / nl, (k + .93) / nl]
                st += [.028, .0]
            ts.append(1.0)
            st.append(.0)
            ts, st = np.array(ts), np.array(st)
            a = (xs / .205) % 1
            onda = np.where(a < .5, np.sin(a * TAU) * .055, np.sin(a * TAU) * .030)
        else:
            ts, st = np.linspace(0, 1, 7), np.zeros(7)
            onda = .024 * np.sin(xs / .177 * TAU)
    else:
        xs, ts = np.linspace(0, larg, 2 if not (callable(x0f)) else 24), np.array([0, 1.0])
        st, onda = np.zeros(2), np.zeros(len(xs))
    T, Xg = np.meshgrid(ts, xs)
    if det and mat in (1, 2):
        x0, x1 = x0f(T), x1f(T)
        dentro = (Xg >= x0 - .05) & (Xg <= x1 + .05)
        X = Xg
    else:                                       # faces lisas: encolhe a malha para o trapézio
        x0, x1 = x0f(T), x1f(T)
        X = x0 + (x1 - x0) * Xg / larg
        dentro = np.ones_like(X, bool)
    Z = onda[:, None] + st[None, :]
    P = base + X[..., None] * u + (T * sub)[..., None] * v + (T * sub * incl + Z * cs)[..., None] * up
    UV = np.stack([X, T * sub * cs], -1)
    nu, nv = P.shape[:2]
    a, b = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij')
    q = np.stack([a * nv + b, (a + 1) * nv + b, (a + 1) * nv + b + 1, a * nv + b + 1], -1).reshape(-1, 4)
    ok = dentro.reshape(-1)[q].all(1)
    m.add(P.reshape(-1, 3), q[ok], mat, UV.reshape(-1, 2), det)
    # testeira do beiral
    p0, p1 = base, base + u * larg
    m.add([p0 - up * esp, p1 - up * esp, p1 + up * .02, p0 + up * .02], [[0, 1, 2, 3]], 10)
    m.add([p0 - up * esp, p1 - up * esp, base + u * x1f(1.0) + v * sub + up * (sub * incl - esp), base + u * x0f(1.0) + v * sub + up * (sub * incl - esp)], [[3, 2, 1, 0]], 5)


def _cumeeira(m, p, q, mat=1, r=.11):
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.linalg.norm(q - p)
    n = max(2, int(L / .38))
    t = np.linspace(0, 1, 2 * n)
    rr = np.where(np.arange(2 * n) % 2 == 0, r * 1.12, r * .92)
    m.cabo(p + (q - p) * t[:, None], rr, 8, mat)


def caixa_dagua(m, x, y, z, cor, r=.62, h=.75):
    m.tubo((x, y, z), (x, y, z + h), r * .86, r, 18, cor)
    m.tubo((x, y, z + h), (x, y, z + h + .10), r * 1.05, r * .55, 18, cor)


def antena_vhf(m, x, y, z, az, h=2.6):
    """antena 'espinha de peixe' de TV no telhado."""
    m.tubo((x, y, z - .3), (x, y, z + h), .018, n=5, mat=8)
    d, s = np.array([math.cos(az), math.sin(az), 0]), np.array([-math.sin(az), math.cos(az), 0])
    c = np.array([x, y, z + h - .1])
    m.tubo(c - d * .75, c + d * .75, .011, n=4, mat=8)
    for k, t in enumerate(np.linspace(-.7, .7, 6)):
        L = .62 - .07 * k
        m.tubo(c + d * t - s * L, c + d * t + s * L, .0065, n=4, mat=8, caps=False)


def parabolica(m, x, y, z, az, el, r=.85):
    """parabólica de tela dos anos 90 (banda C)."""
    from . import torre as T
    from .malha import Malha as _M
    d = _M()
    rr = np.linspace(.06, r, 6)
    a = np.linspace(0, TAU, 25)
    f = .42
    for q in rr:
        d.cabo(np.c_[np.full(25, q * q / (4 * f * r)), q * np.cos(a), q * np.sin(a)], .010, 4, 8)
    for k in range(16):
        t = k * TAU / 16
        d.cabo(np.c_[rr ** 2 / (4 * f * r), rr * math.cos(t), rr * math.sin(t)], .010, 4, 8)
    for k in range(3):
        t = k * TAU / 3
        d.tubo((r * r * .9 / (4 * f * r), .9 * r * math.cos(t), .9 * r * math.sin(t)), (f * r * 2, 0, 0), .009, n=4, mat=8)
    d.tubo((f * r * 1.8, 0, 0), (f * r * 2.15, 0, 0), .05, n=8, mat=5)
    m.junta(d, T._orienta(az, el), (x, y, z + .85))
    m.tubo((x, y, z - .2), (x, y, z + .8), .035, n=7, mat=8)


def disco_ku(m, x, y, z, az, el=.9, r=.32):
    from . import torre as T
    d = Malha()
    rr = np.linspace(.02, r, 5)
    a = np.linspace(0, TAU, 20, endpoint=False)
    P = np.stack([np.broadcast_to(rr ** 2 / (1.8 * r), (20, 5)), np.cos(a)[:, None] * rr, np.sin(a)[:, None] * rr * 1.1], -1)
    d.grade(P, 7, fecha_u=True)
    d.grade(P - [.012, 0, 0], 7, fecha_u=True, inv=True)
    d.tubo((0, 0, -r), (r * 1.3, 0, -.05), .012, n=4, mat=8)
    m.junta(d, T._orienta(az, el * .6), (x, y, z + .35))
    m.tubo((x, y, z - .1), (x - .05 * math.cos(az), y - .05 * math.sin(az), z + .35), .02, n=5, mat=8)


def _parede(m, p, q, z0, z1, rng, abre=True, dens=1.0, porta=False, dois=False):
    """parede com janelas e portas aplicadas (moldura, vidro, peitoril)."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.linalg.norm(q - p)
    t = (q - p) / L
    n = np.array([t[1], -t[0]])
    g0 = z0
    m.add([[*p, g0 - 1.2], [*q, g0 - 1.2], [*q, z1], [*p, z1]], [[0, 1, 2, 3]], 0, [[0, -1.2], [L, -1.2], [L, z1 - g0], [0, z1 - g0]])
    if not abre or L < 2.2:
        return
    ang = math.atan2(t[1], t[0])
    k = max(1, int(L / rng.uniform(2.7, 4.2)))
    for andar in ((0, 1) if dois else (0,)):
        zb = g0 + andar * 2.85
        for i in range(k):
            if rng.random() > .82 * dens:
                continue
            s = L * (i + .5) / k + rng.uniform(-.25, .25)
            c = p + t * s + n * .015
            if porta and andar == 0 and i == k // 2:
                m.caixa((*c, zb + 1.05), (.92, .07, 2.12), 10, rot=ang)
                m.caixa((*(c + n * .012), zb + 1.05), (.78, .07, 1.98), 6, rot=ang)
                continue
            w, h = (rng.choice([1.2, 1.5, 1.8, 1.0]), 1.05) if rng.random() < .85 else (.6, .6)
            zc = zb + (1.55 if h > 1 else 1.8)
            m.caixa((*c, zc), (w + .12, .07, h + .12), 5, rot=ang)
            m.caixa((*(c + n * .010), zc), (w, .07, h), 4, rot=ang)
            for f in (np.linspace(-.5, .5, 5)[1:-1] if w > 1 else [0]):
                m.caixa((*(c + n * .030 + t * f * w), zc), (.035, .06, h), 5, rot=ang)
            m.caixa((*(c + n * .06), zc - h / 2 - .08), (w + .2, .16, .05), 3, rot=ang)


def casa(b, ano, det=False):
    """gera a malha de uma casa. usa mats()."""
    i = b['i']
    rng = np.random.default_rng(1000 + i)
    R = np.array(b['ret'], float)
    e0, e1 = R[1] - R[0], R[2] - R[1]
    if np.linalg.norm(e0) < np.linalg.norm(e1):
        R = np.roll(R, -1, axis=0)
        e0, e1 = R[1] - R[0], R[2] - R[1]
    La, Lb = np.linalg.norm(e0), np.linalg.norm(e1)
    if e0[0] * e1[1] - e0[1] * e1[0] < 0:        # garante anti-horário
        R = R[::-1]
        R = np.roll(R, 1, axis=0) if abs(np.linalg.norm(R[1] - R[0]) - La) > .01 else R
        e0, e1 = R[1] - R[0], R[2] - R[1]
    u, v = e0 / La, e1 / Lb
    m = Malha()
    q0 = R[0]
    zs = [float(cota(*c)) for c in R]
    zb = float(np.mean(zs)) + .25
    dois = La * Lb > 70 and rng.random() < (.10 if b['ano'] < 1985 else .26)
    grande = La * Lb > 330
    h = (5.9 if dois and not grande else rng.uniform(2.75, 3.25)) + (1.2 if grande else 0)
    dois = dois and not grande
    tipo = rng.choice(['duas', 'quatro', 'fibro', 'laje'], p=[.44, .24, .16, .16] if not grande else [.15, .1, .55, .2])
    if i == 376:
        tipo, h, dois = 'laje', 3.4, False
    ins = .0 if tipo == 'laje' else .10
    W = [R[0] + (u + v) * ins, R[1] + (-u + v) * ins, R[2] + (-u - v) * ins, R[3] + (u - v) * ins]
    zt = zb + h
    lado = int(rng.integers(0, 4))
    for k in range(4):
        _parede(m, W[k], W[(k + 1) % 4], zb, zt, rng, True, .95 if k % 2 == 0 else .7, porta=(k == lado), dois=dois)
    up = np.array([0, 0, 1.0])
    U, V = np.array([*u, 0]), np.array([*v, 0])
    topo = zt
    az0 = math.radians(90 - 90 - 20.2)
    if tipo in ('duas', 'fibro', 'quatro'):
        mt = 2 if tipo == 'fibro' else 1
        inc = {'duas': .34, 'quatro': .34, 'fibro': .15}[tipo] * rng.uniform(.9, 1.12)
        bei = rng.uniform(.45, .75)
        nb = 1 if Lb < 11.5 else 2                # casas largas: dois telhados paralelos
        wb = Lb / nb
        for j in range(nb):
            o = np.array([*(q0 + v * wb * j), zt - bei * inc + .06])
            be = o - U * bei - V * (bei if j == 0 else 0)
            be2 = o + V * (wb + (bei if j == nb - 1 else 0)) + U * (La + bei)
            s1 = wb / 2 + (bei if j == 0 else 0)
            s2 = wb / 2 + (bei if j == nb - 1 else 0)
            Lg = La + 2 * bei
            zc = zt + .06 + wb / 2 * inc
            if tipo == 'quatro' and Lg > 2 * max(s1, s2) + .5:
                f0, f1 = (lambda T, s=s1: T * s), (lambda T, s=s1: Lg - T * s)
                g0, g1 = (lambda T, s=s2: T * s), (lambda T, s=s2: Lg - T * s)
                _agua(m, be, U, V, Lg, s1, inc, f0, f1, det, mt)
                _agua(m, be2, -U, -V, Lg, s2, inc, g0, g1, det, mt)
                Lw = s1 + s2
                sm = (s1 + s2) / 2
                _agua(m, be + U * Lg, V, -U, Lw, sm, inc, lambda T: T * sm, lambda T: Lw - T * sm, det, mt)
                _agua(m, be + V * Lw, -V, U, Lw, sm, inc, lambda T: T * sm, lambda T: Lw - T * sm, det, mt)
                c0 = be + V * s1 + U * s1 + up * s1 * inc
                c1 = be + V * s1 + U * (Lg - s1) + up * s1 * inc
                _cumeeira(m, c0, c1)
                for a, c in ((be, c0), (be + V * Lw, c0), (be + U * Lg, c1), (be + U * Lg + V * Lw, c1)):
                    _cumeeira(m, a + up * .03, c)
            else:
                z_, c_ = (lambda T: 0 * T), (lambda T: 0 * T + Lg)
                _agua(m, be, U, V, Lg, s1, inc, z_, c_, det, mt)
                _agua(m, be2, -U, -V, Lg, s2, inc, z_, c_, det, mt)
                c0 = be + V * s1 + up * s1 * inc
                _cumeeira(m, c0, c0 + U * Lg, mt, .11 if mt == 1 else .07)
                for x in (.10, La - .10):         # oitões
                    a = np.array([*(q0 + v * wb * j + u * x), zt - .02])
                    fc = [[0, 1, 2]] if x < 1 else [[2, 1, 0]]
                    m.add([a + V * wb, a, a + V * wb / 2 + up * (wb / 2 * inc + .02)], fc, 0, [[wb, h], [0, h], [wb / 2, h + wb / 2 * inc]])
            topo = zc
    else:
        c = R.mean(0)
        ang = math.atan2(u[1], u[0])
        m.caixa((*c, zt + .06), (La, Lb, .14), 3, rot=ang)
        par = .55
        for k in range(4):
            a, e = R[k], R[(k + 1) % 4]
            tt = norm(e - a)
            nn = np.array([-tt[1], tt[0]])
            md = (a + e) / 2 + nn * .07
            m.caixa((*md, zt + par / 2), (np.linalg.norm(e - a), .14, par + .1), 0, rot=math.atan2(tt[1], tt[0]))
            m.caixa((*md, zt + par + .07), (np.linalg.norm(e - a) + .05, .19, .05), 3, rot=math.atan2(tt[1], tt[0]))
        topo = zt + .13
    # caixa d'água e antenas
    pc = q0 + u * La * rng.uniform(.25, .75) + v * Lb * rng.uniform(.3, .7)
    if ano >= 1988 and rng.random() < .55:
        azul = ano >= 2003 and rng.random() < (.35 if ano < 2011 else .65)
        zz = topo + (.0 if tipo == 'laje' else -.55)
        m.caixa((*pc, zz + .15), (1.5, 1.5, .3), 3, rot=math.atan2(u[1], u[0]))
        caixa_dagua(m, *pc, zz + .3, 9 if azul else 7)
    pa = q0 + u * La * rng.uniform(.1, .9) + v * Lb * .5
    r = rng.random()
    if ano <= 2003 and r < {1980: .55, 1988: .85, 1998: .75, 2003: .55}[ano]:
        antena_vhf(m, *pa, topo, rng.uniform(0, TAU) * .15 + math.atan2(-pa[1], -pa[0]), rng.uniform(1.8, 3.4))
    if 1998 <= ano <= 2011 and rng.random() < .22:
        pp = q0 + u * La * rng.uniform(.2, .8) + v * Lb * rng.uniform(.3, .7)
        parabolica(m, *pp, topo - (.4 if tipo != 'laje' else 0), math.radians(90 - 300 - 20.2), 1.0, rng.uniform(.75, .95))
    if ano >= 2011 and rng.random() < (.4 if ano == 2011 else .6):
        disco_ku(m, *(q0 + u * La * rng.uniform(.1, .9) + v * Lb * .48), topo - .1, math.radians(90 - 310 - 20.2))
    cor = PALETA[int(rng.integers(0, len(PALETA)))]
    return m, cor


def muros_lote(B, ano, ruas):
    """muros de divisa simples em volta das casas próximas (evita ruas e outras construções)."""
    import shapely
    P = [shapely.Polygon(b['ret']).buffer(.35) for b in B]
    arv = shapely.STRtree(P)
    vias = shapely.union_all([shapely.LineString(r['p']).buffer(r['l'] / 2 + 1.7) for r in ruas] + [shapely.box(-90, -23.4, 160, -11)])
    lote = shapely.box(-31, -14, 9.5, 60)
    m = Malha()
    rng = np.random.default_rng(8)
    feitos = []
    for b in B:
        if b['d'] > 190 or b['ano'] > ano or b['i'] in FORA:
            continue
        r = np.random.default_rng(4000 + b['i'])
        R = shapely.Polygon(b['ret']).buffer(r.uniform(1.4, 3.4), join_style='mitre')
        c = np.array(R.exterior.coords)[:-1]
        for k in range(4):
            s = shapely.LineString([c[k], c[(k + 1) % 4]])
            s = s.difference(vias).difference(lote)
            for j in arv.query(s):
                if B[j]['ano'] <= ano or True:
                    s = s.difference(P[j])
            for g in getattr(s, 'geoms', [s]):
                if g.geom_type != 'LineString' or g.length < 1.2:
                    continue
                if any(g.distance(f) < .9 and g.hausdorff_distance(f) < 12 for f in feitos[-60:]):
                    continue
                feitos.append(g)
                a, e = np.array(g.coords[0]), np.array(g.coords[-1])
                L = np.linalg.norm(e - a)
                n = max(1, int(L / 3.0))
                hh = r.uniform(1.7, 2.5)
                mt = 0 if r.random() < .7 else 3
                ang = math.atan2(*(e - a)[::-1])
                for q in range(n):
                    p = a + (e - a) * (q + .5) / n
                    z = float(cota(*p))
                    m.caixa((*p, z + hh / 2 - .4), (L / n + .02, .16, hh + .8), mt, rot=ang)
                    m.caixa((*p, z + hh + .03), (L / n + .02, .22, .06), 3, rot=ang)
    return m


def frentes(ano, col, ms):
    """muros, portões e calçada na frente das casas do lado sul da Marechal Rondon."""
    m = Malha()
    rng = np.random.default_rng(21)
    x = -84.0
    out = []
    while x < 100:
        w = rng.uniform(6, 11)
        a = rng.uniform(1950, 2012)
        y = -24.55
        if a <= ano and not (-61 < x + w / 2 < -51) and not (-9 < x + w / 2 < 6):
            m = Malha()
            h = rng.uniform(1.5, 2.6)
            z = float(cota(x + w / 2, y))
            gx = x + rng.uniform(.3, .6) * w
            gw = rng.choice([1.1, 2.9, 3.2])
            for x0, x1 in ((x, gx - gw / 2), (gx + gw / 2, x + w)):
                if x1 - x0 > .1:
                    m.caixa(((x0 + x1) / 2, y, z + h / 2 - .3), (x1 - x0, .16, h + .6), 0)
                    m.caixa(((x0 + x1) / 2, y, z + h + .03), (x1 - x0 + .04, .24, .06), 3)
            if gw < 2 or rng.random() < .5:
                n = int(gw / .12)
                for k in range(n + 1):
                    m.tubo((gx - gw / 2 + k * gw / n, y, z + .08), (gx - gw / 2 + k * gw / n, y, z + min(h, 2.1)), .010, n=4, mat=6, caps=False)
                for dz in (.15, 1.0, min(h, 2.1)):
                    m.caixa((gx, y, z + dz), (gw, .04, .05), 6)
            else:
                m.caixa((gx, y, z + min(h, 2.2) / 2 + .05), (gw, .05, min(h, 2.2)), 6)
                for k in np.arange(-gw / 2 + .2, gw / 2, .22):
                    m.caixa((gx + k, y + .03, z + min(h, 2.2) / 2 + .05), (.03, .03, min(h, 2.2)), 6)
            o = m.obj('frente', ms, col)
            o.color = (*srgb(PALETA[int(rng.integers(0, len(PALETA)))]), 1)
            o['ano'] = a
            out.append(o)
        x += w
    return out


def monta(ano, col, raio=330, det_centros=((26, -31), (4, -96), (0, -20)), det_raio=46, max_det=60):
    ms = mats()
    B = dados()
    objs = []
    cand = [b for b in B if b['ano'] <= ano and b['i'] not in FORA and b['d'] < raio]
    if ano >= 1995 and not any(b['i'] == 376 for b in cand):
        cand.append(B[376])
    dist = np.array([min(math.hypot(b['c'][0] - x, b['c'][1] - y) for x, y in det_centros) for b in cand])
    dets = set(np.argsort(dist)[:max_det][np.sort(dist)[:max_det] < det_raio].tolist())
    for k, b in enumerate(cand):
        m, cor = casa(b, ano, k in dets)
        o = m.obj(f'casa_{b["i"]}', ms, col)
        o.color = (*srgb(cor), 1)
        o['ano'] = b['ano']
        if k in dets:
            at = o.data.attributes.new('relevo', 'FLOAT', 'POINT')
            at.data.foreach_set('value', np.ones(len(o.data.vertices), np.float32))
        objs.append(o)
    ruas = json.load(open(os.path.join(DADOS, 'ruas.json')))
    mu = muros_lote(B, ano, ruas).obj('muros_lote', ms, col)
    mu.color = (*srgb('#cfc8b6'), 1)
    objs += frentes(ano, col, ms)
    return objs, mu
