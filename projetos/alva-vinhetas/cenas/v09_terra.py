"""09 · TERRA: um trigal ao vento no fim da madrugada, com o sol passando entre as espigas."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'TERRA'


def pe_de_trigo(c, r, mc, me_):
    """Um pé de trigo com colmo curvo, folha, espiga e aristas (~200 faces)."""
    vs, fs, mi = [], [], []
    inc = r.uniform(.05, .22)
    curva = lambda z: np.array([inc * z ** 2.2, .04 * math.sin(3 * z), z])

    def fita(pts, larg, mat, lados=3):
        b = len(vs)
        for q, w in zip(pts, larg):
            for a in range(lados):
                an = a * 2 * math.pi / lados
                vs.append(q + np.array([math.cos(an) * w, math.sin(an) * w, 0]))
        for i in range(len(pts) - 1):
            for a in range(lados):
                fs.append((b + i * lados + a, b + i * lados + (a + 1) % lados, b + (i + 1) * lados + (a + 1) % lados, b + (i + 1) * lados + a))
                mi.append(mat)
    H = r.uniform(.86, 1.06)
    fita([curva(z) for z in np.linspace(0, H, 7)], np.linspace(.0075, .0045, 7), 0)
    d = curva(H) - curva(H - .05)
    d /= np.linalg.norm(d)
    lat = np.cross(d, [0, 1, 0])
    for i in range(16):                                            # grãos em duas fileiras
        q = curva(H) + d * (i * .0135)
        s = 1 if i % 2 else -1
        tam = .024 * (1 - .45 * abs(i / 15 - .42))
        ponta = d * .75 + lat * s * .55 + np.array([0, r.uniform(-.25, .25), 0])
        ponta /= np.linalg.norm(ponta)
        o = q + lat * s * .009
        fita([o, o + ponta * tam * .6, o + ponta * tam * 1.35, o + ponta * tam * 1.9], [.002, .0095, .0080, .0008], 1, 5)
        fita([o + ponta * tam * 1.6, o + ponta * tam * 1.6 + (ponta * .55 + d * .8) * r.uniform(.07, .13)], [.0011, .0003], 1, 3)
    if r.random() < .75:                                           # folha seca
        z0 = r.uniform(.3, .6)
        an = r.uniform(0, 6.28)
        e = np.array([math.cos(an), math.sin(an), 0])
        b = len(vs)
        for i in range(6):
            u = i / 5
            q = curva(z0) + e * .30 * u + np.array([0, 0, .16 * u - .34 * u * u])
            l = np.cross(e, [0, 0, 1]) * .010 * (1 - u) ** .6
            vs += [q - l, q + l]
        for i in range(5):
            fs.append((b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2))
            mi.append(0)
    o = malha(c, vs, fs, None, 'trigo')
    o.data.materials.append(mc)
    o.data.materials.append(me_)
    o.data.polygons.foreach_set('material_index', np.array(mi, np.int32))
    o.data.polygons.foreach_set('use_smooth', [True] * len(fs))
    return o


def palha(nome, a, b, tr):
    m, n, p = mt.novo(nome)
    t = n('ObjectInfo').outputs['Random']
    c = n.mistura(t, a, b)
    n.poe(p.inputs['Base Color'], c)
    p.inputs['Roughness'].default_value = .55
    p.inputs['Specular IOR Level'].default_value = .35
    mx = n('MixShader', Fac=tr)
    n.liga(p, mx.inputs[1])
    n.liga(n('BsdfTranslucent', Color=c), mx.inputs[2])
    n.liga(mx, m.node_tree.nodes['Material Output'].inputs[0])
    return m


def montar():
    c = Cena(5.0, 9)

    def sol(im, x, y, z):
        d = np.degrees(np.arccos(np.clip(x * .16 + y * .985 + z * .06, -1, 1)))
        g = np.exp(-d / 5)[..., None] * np.array((6.5, 2.9, .95), np.float32) + np.exp(-d / 12)[..., None] * np.array((.95, .36, .12), np.float32)
        return im + g * (z > -.01)[..., None]
    c.mundo_degrade([(-1, (.05, .03, .015)), (0, (.78, .36, .16)), (.07, (.42, .27, .20)), (.20, (.115, .190, .235)), (.5, (.035, .090, .135)), (1, (.016, .050, .085))], .70,
                    nuvens=.75, cor_nuvem=(1.35, .60, .32), pintar=sol)
    plano(c, 160, mt.pedra('terra', (.16, .085, .045, 1), (.075, .040, .022, 1), 1.0, .95, 1.0, plana=True))
    r = np.random.default_rng(9)
    colmo, esp = palha('colmo', (.60, .37, .13, 1), (.46, .30, .10, 1), .30), palha('espiga', (.80, .52, .20, 1), (.62, .38, .13, 1), .34)
    prot = [pe_de_trigo(c, r, colmo, esp) for _ in range(6)]
    # plantio em linhas, com uma faixa ceifada na frente do título
    P = []
    for (x0, x1, y0, y1, dx) in ((-6.5, 6.5, -6.6, 6, .082), (-15, 15, 6, 24, .24)):
        gx, gy = np.meshgrid(np.arange(x0, x1, dx), np.arange(y0, y1, dx * 1.2))
        P.append(np.stack([gx.ravel(), gy.ravel()], -1) + r.normal(0, dx * .33, (gx.size, 2)))
    P = np.concatenate(P)
    x, y = P[:, 0], P[:, 1]
    fora = (np.abs(x) > 2.35 + .22 * (-y).clip(0) + .15 * np.sin(5 * y)) | (y > .55)
    fora &= ~((y < -4.2) & (np.abs(x) < 3.6))
    fora &= (np.abs(x) < 1.6 + .62 * (y + 7.6).clip(0))             # nada fora do campo de visão
    ceifa = ~fora & (np.abs(x) < 3) & (y > -5.2) & (r.random(len(x)) < .45) & ((np.abs(x) > 2.1) | (y < -1.0))
    P, alt = P[fora | ceifa], np.where(ceifa, .085, 1.0)[fora | ceifa]
    N = len(P)
    pos = np.c_[P, np.zeros(N)]
    esc = np.stack([np.ones(N) * 1.12, np.ones(N) * 1.12, alt * r.uniform(.86, 1.14, N)], -1)
    idx = np.where(alt < .5, 0, r.integers(0, 6, N))
    gira = r.uniform(0, 6.28, N)
    ins = Instancias(c, prot, pos, np.zeros((N, 3)), esc, idx)
    kx = P[:, 0] * .9 + P[:, 1] * .55

    def vento(t):
        a = .085 * np.sin(kx * 1.3 - t * 3.3) + .055 * np.sin(kx * 2.9 - t * 5.1 + gira) + .05
        b = .040 * np.sin(kx * 1.9 - t * 4.0 + 1.2 * gira)
        a, b = np.where(alt < .5, 0, a), np.where(alt < .5, 0, b)
        # inclina para o lado do vento e depois gira cada pé em torno de si
        ins.poe(rot=np.stack([b, a, gira], -1))
    c.por_quadro.append(vento)
    t = Titulo(c, PROGRAMA, mt.madeira('nogueira', (.40, .205, .095, 1), (.115, .050, .022, 1), 1.1, .40, .35),
               mt.pintada('petroleo', cor('#16505F'), .77), mt.pintada('marfim', cor('#F1E2C6'), .84), chanfro=.028)
    c.sol((-.16, -.985, -.13), 5.0, 1.2, (1, .60, .30))
    c.area((-4, -6.5, 3.8), (0, 0, .7), 330, 4, (1, .86, .72))
    c.area((5, -5, 2.4), (0, 0, .7), 90, 2.4, (.55, .78, 1))
    s = Centelha(c, .185, 40)
    s.animar(voo([(0, (3.6, 14.0, 2.35)), (1.2, (2.6, 8.5, 2.2)), (2.3, (1.4, 2.2, 2.25))], t.pouso(.185), 3.0))
    s.intensidade(lambda t: mix(14, 1, passo(t, .8, 2.8)) + lampejo(t, 3.0, 1.4))

    def cam(t):
        k = passo(t, .5, 3.2)
        return dict(pos=caminho([(0, (-2.75, -5.0, .82)), (3.2, (.0, -7.0, 1.12)), (5, (.05, -6.6, 1.08))], t),
                    alvo=vmix((.6, 3.0, 1.02), (0, 0, .84), k), foco=vmix((-1.0, -2.0, .9), (0, -.2, .8), passo(t, .7, 2.6)), lente=mix(46, 44, k), f=mix(3.4, 6.0, k), giro=mix(2, 0, k))
    c.camera(cam, .13)
    c.calmos = [(3.3, 5.0)]
    c.ciclos = dict(max_bounces=4, transmission_bounces=2)
    c.pos.update(bloom=.10, risco=.03, raios=.09, exposicao=-.08)
    return c
