"""13 · QUINTAL: um vagão de madeira entra na sala e as letras caem uma a uma, com bolinhas de gude em volta."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'QUINTAL'


def montar():
    c = Cena(4.8, 13)
    c.mundo_hdri('courtyard', .40, 90, (1, .96, .90))
    plano(c, 40, mt.madeira('assoalho', (.62, .40, .21, 1), (.36, .19, .085, 1), .42, .36, .4, plana=True))
    junta = mt.simples('junta', (.05, .025, .012, 1), .9)
    for i in range(-7, 14):
        malha(c, [(-20, i * 1.15 + .3, .002), (20, i * 1.15 + .3, .002), (20, i * 1.15 + .318, .002), (-20, i * 1.15 + .318, .002)], [(0, 1, 2, 3)], junta)
    verm, amar, verd, marf = mt.pintada('coral', cor('#E4502F')), mt.pintada('ambar', cor('#F0A32A')), mt.pintada('agua', cor('#1F7F78')), mt.pintada('marfim', cor('#F1E4CB'))
    AL = .36                                                            # altura do chassi
    t = Titulo(c, PROGRAMA, marf, mt.pintada('petroleo', cor('#15495A')), amar, prof=.40, chanfro=.05, pos=(0, 0, AL))
    for o, m in zip(t.letras, (verm, amar, verd, verm)):
        o.data = o.data.copy()
        o.data.materials[0] = m
    X0 = -8.2
    anda = lambda u: X0 * (1 - freia(limita((u + .1) / 1.75), 3.2)) + .10 * math.exp(-max(0, u - 1.65) * 5) * math.sin(max(0, u - 1.65) * 14)
    c.animar(t.raiz, lambda u: dict(loc=(anda(u), 0, AL)))
    eixo = mt.madeira('eixo', (.60, .38, .2, 1), (.34, .17, .08, 1), 2, .5, .1)
    for x in (-1.28, 0, 1.28):
        for y in (-.40, .40):
            sg = 1 if y > 0 else -1
            w = torno(c, [(0, -.055), (.19, -.055), (.205, -.040), (.205, .040), (.19, .055), (.158, .055), (.148, .034), (.096, .034), (.086, .055), (.066, .092), (0, .096)], verm if x else amar, 48, nome='roda', suaviza=2)
            w.data.transform(Matrix.Rotation(math.radians(90 if sg < 0 else -90), 4, 'X'))
            pin = caixa(c, (.030, .02, .030), marf, .006, 1, (.122, sg * .036, -.015))
            pin.parent = w
            c.animar(w, (lambda x, y: lambda u: dict(loc=(x + anda(u), y, .205), rot=(0, (x + anda(u)) / .205, 0)))(x, y))
        ex = torno(c, [(0, -.42), (.035, -.42), (.035, .42), (0, .42)], eixo, 20, nome='eixo', suaviza=0)
        ex.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
        sp = caixa(c, (.16, .46, .20), eixo, .02, 2, nome='mancal')
        for o_, z_ in ((ex, .205), (sp, .165)):
            c.animar(o_, (lambda x, z_: lambda u: dict(loc=(x + anda(u), 0, z_)))(x, z_))
    # letras caindo no vagão
    for i, o in enumerate(t.letras):
        base = Vector(o.location)
        t0 = .95 + .27 * i
        g0 = (c.rng.uniform(-.5, .5), c.rng.uniform(-.9, .9), c.rng.uniform(-.35, .35))

        def cai(u, base=base, t0=t0, g0=g0):
            k = quica((u - t0) / .72) if u > t0 else 0
            m_ = 1 - freia((u - t0) / .62, 2)
            return dict(loc=(base.x, base.y, base.z + 3.3 * (1 - k)), rot=(g0[0] * m_, g0[1] * m_, g0[2] * m_))
        c.animar(o, cai)
    # bolinhas de gude rolando
    cores = [(.05, .30, .32), (.75, .12, .05), (.85, .45, .05), (.80, .74, .62), (.04, .12, .30)]
    for i in range(15):
        r = float(c.rng.uniform(.095, .165))
        fora = mt.vidro(f'gude{i}', (.96, .98, .97, 1), 0, 1.45, .8)
        g = esfera(c, r, fora, seg=32, nome='gude')
        nu = []
        for k in range(3):
            pts = [(math.cos(a * 2.1 + k * 2.09) * r * .52 * math.sin(math.pi * a / 3), math.sin(a * 2.1 + k * 2.09) * r * .52 * math.sin(math.pi * a / 3), (a / 3 - .5) * r * 1.6) for a in np.linspace(0, 3, 16)]
            f = tubo(c, pts, r * .20, mt.simples(f'fita{i}{k}', (*cores[(i + k) % 5], 1), .4), lados=2)
            f.parent = g
            f.visible_shadow = False
        fx, fy = float(c.rng.uniform(-3.9, 3.9)), float(c.rng.choice([c.rng.uniform(-2.4, -.95), c.rng.uniform(.9, 3.6)]))
        a, dist, t0 = float(c.rng.uniform(-.5, .5)), float(c.rng.uniform(3, 7)), float(c.rng.uniform(1.7, 3.6))
        d = Vector((math.cos(a), math.sin(a), 0))
        ax = Vector((0, 0, 1)).cross(d)

        def rola(u, r=r, fx=fx, fy=fy, d=d, dist=dist, t0=t0, ax=ax):
            s = -dist * (1 - freia((u + .2) / t0, 2.4))
            return dict(loc=(fx + d.x * s, fy + d.y * s, r), rot=Quaternion(ax, s / r).to_euler())
        am = [rola(u) for u in c.tempos()]
        ant = None                                                     # ângulos contínuos entre quadros
        for q in am:
            if ant is not None:
                q['rot'].make_compatible(ant)
            ant = q['rot']
        gravar(g, 'location', [q['loc'] for q in am])
        gravar(g, 'rotation_euler', [tuple(q['rot']) for q in am])
    # brinquedos desfocados ao fundo
    for x, y, m, l, a in ((-3.3, 4.2, verd, .9, .4), (-2.35, 4.7, amar, .9, 1.0), (-2.85, 4.4, verm, .75, .2), (3.6, 4.0, verm, .95, .7), (2.7, 5.2, marf, .9, .3), (4.6, 4.9, verd, .9, 1.2)):
        o = caixa(c, (l, l, l), m, .05, 3, (x, y, .9 if (x, m) == (-2.85, verm) else 0))
        o.rotation_euler = (0, 0, a)
    piao = torno(c, [(0, 0), (.02, .02), (.10, .20), (.42, .48), (.47, .58), (.40, .68), (.12, .74), (.06, .80), (.055, 1.05), (.075, 1.10), (0, 1.12)], amar, 64, nome='piao')
    c.animar(piao, lambda u: dict(loc=(2.75 + .15 * math.sin(1.3 * u), 1.95 + .12 * math.cos(1.3 * u), 0), rot=(.13 * math.cos(6 * u), .13 * math.sin(6 * u), 24 * u)))
    # sol da tarde pela janela (com a cruz do caixilho)
    d = Vector((.60, -.55, -.56)).normalized()
    c.sol(d, 5.0, .9, (1, .80, .56))
    q = d.to_track_quat('-Z', 'Y')
    esc = mt.simples('escuro', (.02, .02, .02, 1), .9)
    for (lx, ly, px, py) in ((.22, 9, 0, 0), (9, .22, 0, 0), (6, 9, -5.2, 0), (6, 9, 5.2, 0), (16, 5, 0, -4.8), (16, 5, 0, 4.9)):
        o = caixa(c, (lx, ly, .02), esc, 0, nome='janela')
        o.rotation_mode, o.rotation_quaternion = 'QUATERNION', q
        o.location = -d * 9 + q @ Vector((px, py + .3, 0))
        o.visible_camera = False
    c.area((-3.5, -5.5, 4), (0, 0, .8), 95, 3.5, (.86, .93, 1))
    r = .185
    s = Centelha(c, r, 34)
    fim = t.pouso(r)
    qs = [(-.1, (-5.4, -2.6)), (.55, (-3.3, -2.1)), (1.15, (-1.5, -1.65)), (1.75, (.0, -1.25)), (2.45, (fim.x, 0))]

    def pula(u):
        if u >= 2.45:
            return voo([(0, fim)], fim, 2.45)(u)
        for (t0, a), (t1, b), h in zip(qs, qs[1:], (1.0, 1.15, 1.3, 2.1)):
            if u < t1:
                k = limita((u - t0) / (t1 - t0))
                return (mix(a[0], b[0], k), mix(a[1], b[1], k), mix(r, fim.z if t1 == 2.45 else r, k) + h * 4 * k * (1 - k) * .8)
        return fim
    s.animar(pula)
    s.intensidade(lambda u: 1 + lampejo(u, 2.45, 1.3))

    def cam(u):
        k = passo(u, .1, 2.4)
        return dict(pos=caminho([(0, (-1.6, -4.4, .50)), (2.4, (.25, -7.1, 1.35)), (4.8, (.05, -6.6, 1.25))], u),
                    alvo=vmix((-1.6, .2, .72), (0, 0, .98), k), foco=vmix((-1.4, -.9, .5), (0, -.25, .9), k), lente=mix(36, 44, k), f=mix(4.0, 5.2, k), giro=mix(3, 0, k))
    c.camera(cam, .12)
    c.calmos = [(3.2, 4.8)]
    c.pos.update(bloom=.055, exposicao=.0, saturacao=1.24)
    return c
