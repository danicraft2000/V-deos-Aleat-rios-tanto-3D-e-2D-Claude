"""03 · NOTÍCIA: a luz corre sobre tipos móveis de chumbo até a manchete se levantar."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'NOTÍCIA'
P = .40


def montar():
    c = Cena(5.0, 3)
    c.mundo_hdri('studio', .10, 40, (.6, .8, 1.0), fundo=(.004, .008, .010))
    chumbo = mt.metal('chumbo', (.30, .31, .32, 1), .36, .16, .35, mancha=(.075, .080, .085, 1), escala=2.2)
    gasto = mt.metal('gasto', (.52, .52, .51, 1), .26, .16, .5, mancha=(.10, .09, .085, 1), escala=2.6)
    tinta = mt.esmalte('tinta', (.62, .070, .040, 1), .22, .7)
    letras = 'ABCDEFGHILMNOPQRSTUVXZ'
    prot = []
    for i, ch in enumerate(letras):
        r, ls, _ = texto3d(c, FB, ch, tinta if i % 7 == 3 else gasto, .235, .07, .008, deitado=True, seg=2)
        r.location = (0, -.1175, .035)
        corpo = caixa(c, (P * .955, P * .955, 1.0), chumbo, .010, 2, (0, 0, -1.0))
        bpy.context.view_layer.update()
        prot.append(juntar(c, [corpo, *ls], f'tipo_{ch}'))
        bpy.data.objects.remove(r)
    nx, ny = 33, 25
    gx, gy = np.meshgrid((np.arange(nx) - nx // 2) * P, (np.arange(ny) - ny // 2) * P)
    base = np.stack([gx.ravel(), gy.ravel(), c.rng.normal(0, .022, nx * ny)], -1)
    dentro = (np.abs(base[:, 0]) < 1.9) & (np.abs(base[:, 1]) < 1.1)
    rot = np.zeros((nx * ny, 3))
    rot[:, 2] = c.rng.normal(0, .012, nx * ny)
    ins = Instancias(c, prot, base, rot, idx=c.rng.integers(0, len(prot), nx * ny))
    # chapa da manchete
    chapa = c.vazio('chapa')
    ph = caixa(c, (P * 9 * .995, P * 5 * .995, .9), mt.metal('ferro', (.050, .060, .066, 1), .42, .14, .3, mancha=(.018, .022, .026, 1)), .018, 3, (0, 0, -.9))
    ph.parent = chapa
    lat = mt.metal('manchete', (.95, .62, .30, 1), .20, .10, .12, mancha=(.80, .42, .20, 1))
    r1, _, L = texto3d(c, FB, NOME, lat, 1.0, .15, .014, deitado=True)
    r2, _, _ = texto3d(c, FD, PROGRAMA, mt.metal('claro', (.86, .82, .74, 1), .22), .25, .11, .009, largura=L * .985, deitado=True, seg=2)
    r1.location, r2.location = (0, -.235, .07), (0, -.70, .05)
    r1.parent = r2.parent = chapa
    sobe = lambda t: mix(-.62, .13, mola((t - 1.55) / 1.1, 1.15, 5.2)) if t > 1.55 else -.62
    c.animar(chapa, lambda t: dict(loc=(0, 0, sobe(t))))
    # a centelha rola por cima dos tipos
    r = .185
    q = FB.vale_do_v(r)
    xs, l = FB.dispor(NOME)
    vx, vy = xs[NOME.index('V')] - l / 2 + q.x, -.235 + q.y
    topo = .07 + r

    def rola(t):
        p = caminho([(0, (-3.9, -2.3, 0)), (.9, (-2.0, -1.55, 0)), (1.7, (-.2, -1.35, 0)), (2.25, (1.5, -.55, 0)), (2.62, (1.25, .55, 0)), (2.95, (vx, vy, 0))], t)
        z = topo + (.018 * abs(math.sin(p.x / P * math.pi)) if t < 2.5 else 0)
        z = z + .55 * math.sin(math.pi * limita((t - 1.7) / 1.25)) if t < 2.95 else z
        return (p.x, p.y, z + (max(0, sobe(t)) + .0) * passo(t, 1.8, 2.6))
    s = Centelha(c, r, 30)
    s.animar(rola)
    s.intensidade(lambda t: 1 + lampejo(t, 2.95, 1.6))

    def onda(t):
        p = base.copy()
        d = np.hypot(base[:, 0] - rola(t)[0], base[:, 1] - rola(t)[1])
        p[:, 2] += -.055 * np.exp(-(d / .45) ** 2)                                  # os tipos cedem sob o peso
        rr = np.hypot(base[:, 0], base[:, 1])
        u = np.clip(t - 1.6 - rr * .11, 0, None)
        p[:, 2] += .20 * np.sin(u * 9) * np.exp(-u * 3.2) * (u > 0)
        p[dentro, 2] = -1.2 if t > 1.75 else p[dentro, 2] - 1.0 * passo(t, 1.25, 1.75)
        ins.poe(p)
    c.por_quadro.append(onda)
    soft = c.area((.6, 4.3, 5.4), (0, 0, 0), 0, 5.5, (1, .82, .62), 2.2)
    c.animar_valor(soft.data, 'energy', lambda t: mix(40, 260, passo(t, 1.4, 3.0)))
    c.area((5.5, 1.5, 1.6), (0, 0, 0), 170, 2.4, LUZ_FRIA, .8)
    c.area((-5, 3.5, 1.2), (-1, 0, 0), 90, 2.0, (1, .45, .25), .6)

    def cam(t):
        k = passo(t, .9, 3.0)
        return dict(pos=caminho([(0, (-3.7, -4.0, .80)), (1.0, (-2.5, -3.7, .95)), (3.1, (0, -4.25, 4.95)), (5, (0, -3.95, 4.75))], t),
                    alvo=vmix(caminho([(0, (-2.6, -1.2, 0)), (1.6, (-.6, -.9, 0))], t), (0, .04, .1), k),
                    foco=vmix(rola(t), (0, -.1, .2), passo(t, 1.7, 2.8)), lente=mix(58, 46, k), f=mix(6.5, 6, k), giro=mix(-7, 0, k))
    c.camera(cam, .10)
    c.calmos = [(3.3, 5)]
    c.pos.update(bloom=.06, risco=.04, exposicao=.1)

    return c
