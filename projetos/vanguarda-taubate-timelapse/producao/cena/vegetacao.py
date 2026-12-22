"""Plantas procedurais: butiá, areca, estrelítzia/ravenala, jerivá, árvores de copa, arbustos, capim e mato."""
import math
import numpy as np
from .malha import Malha, norm, TAU, suave
from .nos import No, srgb


# ------------------------------------------------------------------ materiais
def mat_folha(nome, c1, c2, transl=.32, rug=.45, seco=0.0, cseco='#8b6b3b', brilho=.4, ponta=None):
    """variação por planta e por folha; 'seco' = fração de folhas secas; 'ponta' = cor das bordas."""
    g = No('folha_' + nome)
    r = g.aleat()
    uv = g.sep(g.uv())
    fo = g.ruido(g.m('MULTIPLY', uv[1], 1.0) if False else g.pos(), 2.3, 3)
    f = g.m('ADD', g.m('MULTIPLY', r, .45), g.m('MULTIPLY', g.faixa(fo, .3, .7), .55))
    c = g.mix(f, srgb(c1), srgb(c2))
    if ponta:
        c = g.mix(g.m('MULTIPLY', g.faixa(uv[0], .45, 1.0), .8), c, srgb(ponta))
    if seco:
        k = g.faixa(g.ruido(g.pos(), 1.6, 4, .6), .60 - .32 * seco, .66 - .30 * seco)
        c = g.mix(k, c, srgb(cseco))
    # nervura central levemente mais clara
    d = g.principled(c, rug, 0.0, None, spec=brilho)
    t = g.translucido(g.hsv(c, .487, 1.12, 1.7))
    return g.saida(g.mistura(transl, d, t))


def mat_casca(nome, c1, c2, esc=8.0, estica=.25, relevo=.8):
    g = No('casca_' + nome)
    p = g.obj()
    n = g.ruido(g.mapa(p, (1, 1, estica)), esc, 7, .68, .4)
    b = g.ruido(p, 1.2, 4)
    c = g.mix(g.faixa(n, .3, .7), srgb(c1), srgb(c2))
    c = g.mix(g.m('MULTIPLY', g.faixa(b, .5, .8), .4), c, srgb('#6f7360'))
    return g.saida(g.principled(c, .95, 0, g.bump(n, relevo, .03)))


# ------------------------------------------------------------------ peças
def _folhas(m, P, D, N, comp, larg, mat=0, dobra=.25, curva=.0, seg=2):
    """folhas em lote. P base, D direção, N normal; cada uma = tira dobrada na nervura."""
    n = len(P)
    D = norm(D)
    S = norm(np.cross(D, N))
    N = np.cross(S, D)
    comp = np.broadcast_to(comp, (n,))[:, None]
    larg = np.broadcast_to(larg, (n,))[:, None]
    t = np.linspace(0, 1, seg + 1)
    forma = np.sin(np.pi * np.clip(t * .92 + .06, 0, 1)) ** .8
    forma[-1] = .06
    V, U = [], []
    for k, a in enumerate(t):
        c = P + D * comp * a - N * comp * curva * a * a
        w = larg * forma[k] * .5
        V += [c - S * w + N * w * dobra, c, c + S * w + N * w * dobra]
        U += [np.c_[np.full(n, 1.0), np.full(n, a)], np.c_[np.zeros(n), np.full(n, a)], np.c_[np.full(n, 1.0), np.full(n, a)]]
    V = np.stack(V, 1).reshape(-1, 3)
    U = np.stack(U, 1).reshape(-1, 2)
    q = []
    for k in range(seg):
        a = 3 * k
        q += [[a, a + 1, a + 4, a + 3], [a + 1, a + 2, a + 5, a + 4]]
    q = np.array(q)
    F = (np.arange(n)[:, None, None] * 3 * (seg + 1) + q[None]).reshape(-1, 4)
    m.add(V, F, mat, U, True)


def _fronde(m, base, az, el0, comp, arco, pares, lf, wf, rng, mat_f=0, mat_r=1, v=.55, queda=.35, inicio=.18, torce=0.0, raio=.018):
    """folha pinada: ráquis arqueada + folíolos aos pares."""
    n = 26
    t = np.linspace(0, 1, n)
    el = el0 - arco * t ** 1.35
    ds = comp / (n - 1)
    a = az + torce * t
    d = np.c_[np.cos(el) * np.cos(a), np.cos(el) * np.sin(a), np.sin(el)]
    p = np.asarray(base) + np.concatenate([[np.zeros(3)], np.cumsum(d[:-1] * ds, axis=0)])
    m.cabo(p, np.linspace(raio, raio * .22, n), 5, mat_r)
    ti = np.linspace(inicio, .985, pares) + rng.normal(0, .003, pares)
    ti = np.clip(ti, 0, .995)
    P = np.stack([np.interp(ti, t, p[:, k]) for k in range(3)], 1)
    D = norm(np.stack([np.interp(ti, t, d[:, k]) for k in range(3)], 1))
    lat = norm(np.cross(D, [0, 0, 1.0]))
    up = np.cross(lat, D)
    env = np.sin(np.pi * np.clip(.12 + .86 * (ti - inicio) / (1 - inicio), 0, 1)) ** .55
    for sg in (-1, 1):
        e = v + rng.normal(0, .10, pares)
        fr = .55 + .5 * ti + rng.normal(0, .07, pares)
        dd = lat * sg * np.cos(e)[:, None] + up * np.sin(e)[:, None] + D * fr[:, None]
        L = lf * env * (1 + rng.normal(0, .06, pares))
        nn = up * np.cos(e)[:, None] - lat * sg * np.sin(e)[:, None]
        _folhas(m, P, dd, nn, L, wf, mat_f, dobra=.5, curva=queda, seg=3)
    return p


def butia(seed=0, htronco=1.0, nf=34, comp=2.6, secas=4):
    """butiá/jerivá baixo e gordo das calçadas (fotos 1-3). mats 0 folha, 1 ráquis, 2 tronco, 3 folha seca"""
    rng = np.random.default_rng(seed)
    m = Malha()
    # tronco com bases de folhas antigas
    n = 22
    zs = np.linspace(-.1, htronco, 16)
    rr = np.interp(zs, [-.1, .15, htronco * .6, htronco], [.30, .25, .23, .20])
    a = np.linspace(0, TAU, n, endpoint=False)
    P = np.stack([np.cos(a)[:, None] * rr * (1 + .05 * rng.normal(size=(n, 16))), np.sin(a)[:, None] * rr * (1 + .05 * rng.normal(size=(n, 16))), np.broadcast_to(zs, (n, 16))], -1)
    m.grade(P, 2, fecha_u=True)
    k = int(70 * htronco)
    for i in range(k):
        z = htronco * (i + .5) / k
        az = i * 2.39996
        r0 = float(np.interp(z, zs, rr)) * .9
        d = np.array([math.cos(az), math.sin(az), 1.3])
        d /= np.linalg.norm(d)
        p = np.array([math.cos(az) * r0, math.sin(az) * r0, z])
        m.tubo(p, p + d * rng.uniform(.10, .22), .042, .02, 5, 2)
    for i in range(nf):
        f = i / nf
        az = i * 2.39996 + rng.normal(0, .12)
        el = 1.45 - 1.25 * f ** .8 + rng.normal(0, .06)
        arco = 1.25 + 1.0 * f + rng.normal(0, .1)
        L = comp * (.72 + .36 * math.sin(math.pi * min(1, f + .15))) * rng.uniform(.92, 1.08)
        _fronde(m, (.08 * math.cos(az), .08 * math.sin(az), htronco + .03 - .12 * f), az, el, L, arco, 58, .58, .026, rng, 0, 1, v=.62, queda=.32, torce=rng.normal(0, .25))
    for i in range(secas):
        az = rng.uniform(0, TAU)
        _fronde(m, (.16 * math.cos(az), .16 * math.sin(az), htronco - .15), az, -.25, comp * .85, 1.35, 44, .45, .02, rng, 3, 3, v=.1, queda=.6)
    return m


def areca(seed=0, h=3.6, nf=9, comp=1.9, inclina=.12):
    """palmeira fina de tronco anelado com pontas amareladas (foto 4). mats 0 folha, 1 ráquis, 2 tronco"""
    rng = np.random.default_rng(seed)
    m = Malha()
    az0 = rng.uniform(0, TAU)
    z = np.linspace(0, 1, 40)
    p = np.c_[inclina * h * z ** 1.6 * math.cos(az0), inclina * h * z ** 1.6 * math.sin(az0), h * z - .05]
    m.cabo(p, .055 * (1 - .25 * z) * (1 + .10 * (np.arange(40) % 3 == 0)), 9, 2)
    topo = p[-1]
    m.cabo(np.linspace(topo, topo + [0, 0, .55], 5), [.05, .06, .055, .04, .02], 8, 1)
    for i in range(nf):
        f = i / nf
        az = i * 2.39996 + rng.normal(0, .2)
        _fronde(m, topo + [0, 0, .5 - .2 * f], az, 1.25 - 1.0 * f, comp * rng.uniform(.85, 1.1), 1.35 + .7 * f, 36, .60, .055, rng, 0, 1, v=.42, queda=.35, inicio=.22, torce=rng.normal(0, .2))
    return m


def jeriva(seed=0, h=9.0, nf=16, comp=3.2):
    rng = np.random.default_rng(seed)
    m = Malha()
    z = np.linspace(0, 1, 30)
    p = np.c_[.25 * z ** 2, .1 * z, h * z - .1]
    m.cabo(p, .15 * (1 - .2 * z), 10, 2)
    for i in range(nf):
        f = i / nf
        az = i * 2.39996 + rng.normal(0, .2)
        _fronde(m, p[-1] + [0, 0, .2 - .2 * f], az, 1.3 - 1.25 * f, comp * rng.uniform(.9, 1.1), 1.3 + .9 * f, 60, .75, .045, rng, 0, 1, v=rng.uniform(-.2, .7), queda=.7, torce=rng.normal(0, .3), raio=.03)
    return m


def _lamina(m, base, d, up, comp, larg, rng, mat=0, rasgos=.5, curva=.35, mat_n=1):
    """lâmina tipo bananeira/estrelítzia com nervura e rasgos."""
    n = 15
    t = np.linspace(0, 1, n)
    d = norm(d)
    s = norm(np.cross(d, up))
    u = np.cross(s, d)
    c = np.asarray(base) + d * comp * t[:, None] - u * comp * curva * t[:, None] ** 2
    m.cabo(c, np.linspace(.020, .004, n), 5, mat_n)
    w = larg * .5 * np.clip(np.sin(np.pi * np.clip(t * .97 + .02, 0, 1)) ** .42, 0, 1)
    tang = norm(np.gradient(c, axis=0))
    nr = norm(np.cross(np.broadcast_to(s, tang.shape), tang))
    for sg in (-1, 1):
        i = 0
        while i < n - 1:
            j = min(n - 1, i + int(rng.choice([1, 1, 2, 3, 4] if rasgos > .4 else [3, 5, 7])))
            ang = rng.normal(.28, .10) - (rng.random() < rasgos * .5) * rng.uniform(.1, .7)
            k = np.arange(i, j + 1)
            jj = np.linspace(0, 1, 5)
            ap = np.zeros(len(k))
            if rasgos > .1:
                ap[0], ap[-1] = .012 * comp, -.012 * comp
            G = c[k][:, None] + sg * s * (w[k][:, None] * jj)[..., None] * math.cos(ang) + nr[k][:, None] * ((w[k][:, None] * jj)[..., None] * math.sin(ang) - (jj ** 2)[None, :, None] * w[k][:, None, None] * .22) + tang[k][:, None] * (ap[:, None] * jj)[..., None] + tang[k][:, None] * (jj * .10 * w[k][:, None])[..., None]
            uv = np.stack(np.broadcast_arrays(jj[None, :], t[k][:, None]), -1)
            m.grade(G, mat, uv, inv=sg < 0)
            i = j


def estrelitzia(seed=0, h=4.0, hastes=5, nf=8, comp=1.35, larg=.52, espalha=.9, rasgos=.6):
    """touceira de estrelítzia-gigante/ravenala (fotos 5, 6 e 10). mats 0 folha, 1 pecíolo, 2 tronco"""
    rng = np.random.default_rng(seed)
    m = Malha()
    for k in range(hastes):
        az = rng.uniform(0, TAU)
        r = espalha * math.sqrt(rng.random())
        hh = h * rng.uniform(.35, .75)
        b = np.array([r * math.cos(az), r * math.sin(az), -.05])
        topo = b + np.array([rng.normal(0, .25), rng.normal(0, .25), hh])
        z = np.linspace(0, 1, 14)
        m.cabo(b + (topo - b) * z[:, None], .11 * (1 - .2 * z) * (1 + .06 * rng.normal(size=14)), 9, 2)
        plano = rng.uniform(0, math.pi)
        for i in range(nf):
            f = (i + .5) / nf
            lado = 1 if i % 2 else -1
            ab = (.10 + .95 * f) * lado + rng.normal(0, .08)
            a = plano + rng.normal(0, .22)
            d = np.array([math.sin(ab) * math.cos(a), math.sin(ab) * math.sin(a), math.cos(ab)])
            pc = rng.uniform(.9, 1.5) * h / 4.0
            q = np.linspace(0, 1, 9)
            pts = topo - [0, 0, .5 * f] + d * pc * q[:, None] - np.array([0, 0, .10]) * (q ** 2)[:, None] * f
            m.cabo(pts, np.linspace(.035, .014, 9), 6, 1)
            dl = norm(d + np.array([0, 0, -.45 * f]) + rng.normal(0, .06, 3))
            up = norm(np.array([-math.sin(a), math.cos(a), .2]) * rng.choice([-1, 1]) + rng.normal(0, .4, 3))
            _lamina(m, pts[-1], dl, up, comp * rng.uniform(.8, 1.15) * h / 4.0, larg * h / 4.0 * rng.uniform(.85, 1.1), rng, 0, rasgos * rng.uniform(.4, 1.3), curva=.15 + .4 * f)
    return m


def arvore(seed=0, h=9.0, raio=4.2, base_copa=.32, tufos=70, por_tufo=620, folha=.17, larg=.085, tronco=.30, achat=.75, abre=1.0):
    """árvore de copa cheia feita de tufos ligados por galhos. mats 0 folha, 1 casca"""
    rng = np.random.default_rng(seed)
    m = Malha()
    zc = h * (base_copa + (1 - base_copa) * .52)
    rz = h * (1 - base_copa) * .5
    # centros dos tufos: casca irregular + alguns internos
    C = []
    i = 0
    while len(C) < tufos:
        i += 1
        u = rng.normal(size=3)
        u /= np.linalg.norm(u)
        rr = rng.uniform(.62, 1.0) if len(C) < tufos * .82 else rng.uniform(.2, .6)
        lob = 1 + .16 * math.sin(3 * math.atan2(u[1], u[0]) + seed) + .10 * math.sin(5 * math.atan2(u[1], u[0]) + 2 * seed)
        c = np.array([u[0] * raio * lob, u[1] * raio * lob, u[2] * rz * (1 if u[2] > 0 else achat)]) * rr + [0, 0, zc]
        if c[2] < h * base_copa * .9:
            continue
        if C and np.min(np.linalg.norm(np.array(C) - c, axis=1)) < raio * .20 and i < 4000:
            continue
        C.append(c)
    C = np.array(C)
    # tronco e galhos principais
    fork = np.array([rng.normal(0, .15), rng.normal(0, .15), h * base_copa * .85])
    m.cabo(suave([(0, 0, -.2), (rng.normal(0, .08), rng.normal(0, .08), h * base_copa * .4), fork], 14), np.linspace(tronco * 1.35, tronco * .8, 14) * (1 + .35 * np.exp(-np.linspace(0, 6, 14))), 12, 1)
    nl = 6
    az = rng.uniform(0, TAU) + np.arange(nl) * TAU / nl + rng.normal(0, .25, nl)
    lim = [fork + np.array([math.cos(a) * raio * .42, math.sin(a) * raio * .42, h * (1 - base_copa) * rng.uniform(.22, .48)]) for a in az]
    lim.append(fork + [rng.normal(0, .3), rng.normal(0, .3), h * (1 - base_copa) * .55])
    for q in lim:
        md = (fork + q) / 2 + rng.normal(0, .22, 3) + [0, 0, .15]
        m.cabo(suave([fork, md, q], 12), np.linspace(tronco * .58, tronco * .28, 12), 8, 1)
    lim = np.array(lim)
    P, D, N = [], [], []
    for c in C:
        j = int(np.argmin(np.linalg.norm(lim - c, axis=1)))
        md = (lim[j] + c) / 2 + rng.normal(0, .2, 3)
        m.cabo(suave([lim[j], md, c], 9), np.linspace(tronco * .22, .018, 9), 6, 1)
        rt = raio * rng.uniform(.22, .34)
        for _ in range(5):
            e = c + norm(rng.normal(size=3)) * rt * rng.uniform(.5, .9)
            m.cabo(np.linspace(c, e, 3), [.016, .011, .005], 4, 1)
        k = int(por_tufo * (rt / (raio * .28)) ** 2)
        u = norm(rng.normal(size=(k, 3)))
        u[:, 2] = np.where(u[:, 2] < -.25, -u[:, 2] * .8, u[:, 2])
        q = c + u * rt * np.array([1.12, 1.12, .72]) * (rng.uniform(.35, 1.0, (k, 1)) ** .45)
        P.append(q)
        out = norm(q - c + (q - [0, 0, zc]) * .15)
        D.append(norm(out + rng.normal(0, .75, (k, 3)) + [0, 0, -.18]))
        N.append(norm(out * .7 + [0, 0, .85] + rng.normal(0, .42, (k, 3))))
    P, D, N = map(np.concatenate, (P, D, N))
    k = len(P)
    _folhas(m, P, D, N, folha * rng.uniform(.7, 1.25, k), larg * rng.uniform(.8, 1.2, k), 0, dobra=.3, curva=.18, seg=2)
    return m


def cipreste(seed=0, h=5.5, raio=1.9, n=26000):
    """arbusto grande podado/conífera arredondada (à direita na foto 2)."""
    rng = np.random.default_rng(seed)
    m = Malha()
    m.cabo(np.array([(0, 0, -.1), (0, 0, h * .4), (0, 0, h * .8)]), [.14, .1, .03], 8, 1)
    u = rng.random(n) ** .8
    z = h * (.03 + .95 * u)
    a = rng.uniform(0, TAU, n)
    r = raio * np.sqrt(np.clip(1 - ((z / h - .33) / .68) ** 2, 0, 1)) * (.80 + .2 * rng.random(n)) * (1 + .10 * np.sin(5 * a + z * 3) + .07 * np.sin(11 * a - z * 5))
    P = np.c_[r * np.cos(a), r * np.sin(a), z]
    o = norm(np.c_[np.cos(a), np.sin(a), np.full(n, .7)])
    _folhas(m, P, norm(o + rng.normal(0, .35, (n, 3))), norm(rng.normal(size=(n, 3))), rng.uniform(.10, .2, n), .035, 0, seg=1)
    return m


def arbusto(seed=0, h=.8, raio=.5, n=900, folha=.075, larg=.034):
    rng = np.random.default_rng(seed)
    m = Malha()
    for _ in range(12):
        a = rng.uniform(0, TAU)
        e = np.array([math.cos(a) * raio * rng.uniform(.3, .9), math.sin(a) * raio * rng.uniform(.3, .9), h * rng.uniform(.5, .95)])
        m.cabo(suave([(0, 0, -.03), e * [.35, .35, .55], e], 6), np.linspace(.014, .004, 6), 4, 1)
    u = norm(rng.normal(size=(n, 3)))
    q = u * np.array([raio, raio, h * .5]) * (rng.uniform(.3, 1, (n, 1)) ** .5) * (1 + .15 * rng.normal(size=(n, 1))) + [0, 0, h * .55]
    _folhas(m, q, norm(u + rng.normal(0, .6, (n, 3)) + [0, 0, .3]), norm(u + [0, 0, .8] + rng.normal(0, .4, (n, 3))), folha * rng.uniform(.7, 1.3, n), larg, 0, seg=1)
    return m


def capim(seed=0, n=70, h=.55, raio=.16, larg=.010, tomba=.8, semente=0):
    """touceira de capim: lâminas curvas; 'semente' = nº de hastes com espiga. mats 0 lâmina, 1 haste seca"""
    rng = np.random.default_rng(seed)
    m = Malha()
    a, r = rng.uniform(0, TAU, n), raio * np.sqrt(rng.random(n))
    P = np.c_[r * np.cos(a), r * np.sin(a), np.full(n, -.02)]
    b = a + rng.normal(0, .8, n)
    inc = np.clip(rng.normal(.32, .2, n), .02, 1.0)
    D = np.c_[np.sin(inc) * np.cos(b), np.sin(inc) * np.sin(b), np.cos(inc)]
    N = np.c_[-np.cos(b) * np.cos(inc), -np.sin(b) * np.cos(inc), np.sin(inc)] * -1
    L = h * rng.uniform(.45, 1.15, n)
    seg = 4
    t = np.linspace(0, 1, seg + 1)
    S = norm(np.cross(D, N))
    V, U = [], []
    fora = np.c_[np.cos(b), np.sin(b), np.zeros(n)]
    cv = tomba * rng.uniform(.3, 1.0, n)
    for k, x in enumerate(t):
        c = P + D * (L * x)[:, None] + fora * (L * cv * .55 * x ** 2)[:, None] - np.array([0, 0, 1.0]) * (L * cv * .42 * x ** 2.4)[:, None]
        w = larg * .5 * (1 - x ** 1.8) + .0006
        V += [c - S * w, c + S * w]
        U += [np.c_[np.zeros(n), np.full(n, x)], np.c_[np.ones(n), np.full(n, x)]]
    V, U = np.stack(V, 1).reshape(-1, 3), np.stack(U, 1).reshape(-1, 2)
    q = np.array([[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(seg)])
    m.add(V, (np.arange(n)[:, None, None] * 2 * (seg + 1) + q[None]).reshape(-1, 4), 0, U, True)
    for _ in range(semente):
        az = rng.uniform(0, TAU)
        hh = h * rng.uniform(1.2, 1.7)
        e = np.array([math.cos(az) * hh * .22, math.sin(az) * hh * .22, hh])
        c = suave([(0, 0, 0), e * [.3, .3, .55], e], 8)
        m.cabo(c, np.linspace(.003, .0015, 8), 3, 1)
        k = 22
        ti = rng.uniform(.68, 1, k)
        pp = np.stack([np.interp(ti, np.linspace(0, 1, 8), c[:, j]) for j in range(3)], 1)
        _folhas(m, pp, norm(rng.normal(0, .6, (k, 3)) + [0, 0, .7]), norm(rng.normal(size=(k, 3))), .05, .008, 1, seg=1)
    return m


def mato(seed=0, h=.45, n=14):
    """erva daninha de folha larga. mats 0 folha, 1 caule"""
    rng = np.random.default_rng(seed)
    m = Malha()
    P, D, N = [], [], []
    for _ in range(rng.integers(3, 6)):
        a = rng.uniform(0, TAU)
        e = np.array([math.cos(a) * h * .4, math.sin(a) * h * .4, h * rng.uniform(.6, 1.1)])
        c = suave([(0, 0, 0), e * [.4, .4, .6], e], 8)
        m.cabo(c, np.linspace(.006, .002, 8), 4, 1)
        for t in np.linspace(.15, 1, n):
            p = np.array([np.interp(t, np.linspace(0, 1, 8), c[:, j]) for j in range(3)])
            b = rng.uniform(0, TAU)
            P.append(p)
            D.append([math.cos(b), math.sin(b), rng.uniform(-.1, .6)])
            N.append([-.3 * math.cos(b), -.3 * math.sin(b), 1])
    P, D, N = map(np.array, (P, D, N))
    _folhas(m, P, D, N, h * .26 * rng.uniform(.6, 1.2, len(P)), h * .10, 0, curva=.3, seg=2)
    return m
