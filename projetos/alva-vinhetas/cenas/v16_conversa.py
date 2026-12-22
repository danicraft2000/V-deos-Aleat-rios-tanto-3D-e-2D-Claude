"""16 · CONVERSA: a luz atravessa a grade de um microfone de estúdio e o foco corre até o título."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'CONVERSA'
MIC = Vector((-2.42, -.42, 0))


def arames(c, P, N, raio, mat, fechado=False, lados=5, nome='arame'):
    """Varre um fio redondo por muitas linhas de uma vez. P, N: (linhas, pontos, 3)."""
    L, n, _ = P.shape
    T = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    if not fechado:
        T[:, 0], T[:, -1] = P[:, 1] - P[:, 0], P[:, -1] - P[:, -2]
    B = np.cross(T, N)
    B /= np.maximum(np.linalg.norm(B, axis=-1, keepdims=True), 1e-9)
    a = np.arange(lados) * 2 * np.pi / lados
    V = P[:, :, None] + raio * (np.cos(a)[None, None, :, None] * N[:, :, None] + np.sin(a)[None, None, :, None] * B[:, :, None])
    i = np.arange(L * n * lados).reshape(L, n, lados)
    m = n if fechado else n - 1
    d = (np.arange(m) + 1) % n
    j = np.roll(i, -1, 2)
    o = malha(c, V.reshape(-1, 3), np.stack([i[:, :m], j[:, :m], j[:, d], i[:, d]], -1).reshape(-1, 4), mat, nome)
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o


def trama(c, mat, R, H, topo, nv=84, nh=44, fio=.0062):
    """Grade trançada: arames em pé e deitados passando por cima e por baixo uns dos outros."""
    am = fio * .95

    def perfil(s):                                              # s de 0 a 1: sobe o cilindro e fecha a cúpula
        q = np.clip((s - .60) / .40, 0, 1) * math.radians(86)
        r = np.where(s < .60, R, R * np.cos(q) ** .75)
        z = np.where(s < .60, H * s / .60, H + topo * np.sin(q))
        return r, z
    s = np.linspace(0, 1, nh * 4 + 1)
    r, z = perfil(s)
    nr, nz = np.gradient(z), -np.gradient(r)
    k = np.hypot(nr, nz)
    nr, nz = nr / k, nz / k
    te = np.arange(nv) * 2 * np.pi / nv
    of = am * np.cos(np.pi * s[None] * nh + np.arange(nv)[:, None] * np.pi)
    N = np.stack([np.cos(te)[:, None] * nr, np.sin(te)[:, None] * nr, np.repeat(nz[None], nv, 0)], -1)
    P = np.stack([np.cos(te)[:, None] * r, np.sin(te)[:, None] * r, np.repeat(z[None], nv, 0)], -1) + N * of[..., None]
    a = arames(c, P, N, fio, mat, nome='trama_v')
    sj = (np.arange(nh)) / nh
    r, z = perfil(sj)
    nr, nz = np.interp(sj, s, nr), np.interp(sj, s, nz)
    te = np.linspace(0, 2 * np.pi, nv * 4, endpoint=False)
    of = am * np.cos(np.pi * te[None] * nv / (2 * np.pi) + (np.arange(nh)[:, None] + 1) * np.pi)
    N = np.stack([np.cos(te)[None] * nr[:, None], np.sin(te)[None] * nr[:, None], np.repeat(nz[:, None], len(te), 1)], -1)
    P = np.stack([np.cos(te)[None] * r[:, None], np.sin(te)[None] * r[:, None], np.repeat(z[:, None], len(te), 1)], -1) + N * of[..., None]
    return a, arames(c, P, N, fio, mat, True, nome='trama_h')


def montar():
    c = Cena(4.8, 16)
    c.mundo_hdri('studio', .06, 30, (1, .86, .70), fundo=(.004, .004, .005))
    # mesa e parede ripada
    plano(c, 40, mt.madeira('mesa', (.200, .092, .040, 1), (.060, .024, .010, 1), .5, .26, .55, plana=True))
    carv = mt.madeira('ripa', (.40, .215, .100, 1), (.150, .066, .028, 1), .8, .52, .08, eixo='Z')
    rp = caixa(c, (.125, .10, 7), carv, .010, 1, nome='ripa')
    xs = np.arange(-8, 8.01, .205)
    Instancias(c, [rp], np.stack([xs, np.full(len(xs), 3.4), np.full(len(xs), -.5)], -1), idx=np.zeros(len(xs), int), nome='ripas')
    placa(c, 40, 16, mt.simples('feltro', (.012, .011, .012, 1), .95), (0, 3.46, 4))
    for x, e in ((-5.2, 300), (-2.0, 340), (1.2, 340), (4.4, 300)):
        c.facho((x, 2.75, 4.5), (x, 3.42, .4), e, 62, .8, .06, (1, .60, .30))
    # aviso de estúdio no ar
    caixa(c, (1.42, .14, .50), mt.esmalte('caixa', (.020, .018, .018, 1), .3), .03, 3, (2.30, 3.18, 1.72))
    verm = mt.brilho('no_ar', (1, .16, .07), 1)
    em = next(q for q in verm.node_tree.nodes if q.type == 'EMISSION')
    c.animar_valor(verm.node_tree, f'nodes["{em.name}"].inputs[1].default_value', lambda t: 7.5 * (0 if t < 1.55 else .3 if 1.60 < t < 1.68 else 1))
    r, _, _ = texto3d(c, FB, 'NO AR', verm, .25, .02, .003, seg=1)
    r.location = (2.30, 3.10, 1.85)
    la = c.ponto((2.30, 2.7, 1.95), 0, .3, (1, .20, .10))
    c.animar_valor(la.data, 'energy', lambda t: 22 * (0 if t < 1.55 else .3 if 1.60 < t < 1.68 else 1))
    # microfone
    niq = mt.metal('niquel', (.72, .66, .58, 1), .20, .06, 0, escala=2.5)
    preto = mt.metal('grafite', (.045, .046, .050, 1), .38, .08, .1, escala=2)
    lat = mt.latao(.16)
    ouro = mt.metal('ouro', (1.0, .66, .27, 1), .12, .05, 0, escala=3)
    R, Z = .47, 1.42
    g = trama(c, niq, R, .66, .40)
    for o in g:
        o.location = MIC + Vector((0, 0, Z))
    torno(c, [(0, .02), (R - .02, .02), (R + .015, .03), (R + .03, .015), (R + .03, -.045), (R + .012, -.06), (R - .01, -.065), (R - .02, -.10), (R - .02, -.72), (R - .04, -.76), (R - .16, -.86), (.16, -.90), (0, -.90)],
          preto, 128, MIC + Vector((0, 0, Z)), 'corpo', suaviza=3)
    for z in (-.075, -.70):
        torno(c, [(R - .025, z - .022), (R + .006, z - .016), (R + .006, z + .016), (R - .025, z + .022)], lat, 128, MIC + Vector((0, 0, Z)), 'anel', suaviza=1)
    for z in np.arange(-.20, -.60, -.052):
        torno(c, [(R - .026, z - .012), (R - .010, z), (R - .026, z + .012)], preto, 96, MIC + Vector((0, 0, Z)), 'friso', suaviza=1)
    for k in range(3):                                          # travessas da cúpula
        a = k * math.pi / 3 + .26
        cu = [Vector((math.cos(a) * (R + .012) * math.cos(q) ** .75 * s, math.sin(a) * (R + .012) * math.cos(q) ** .75 * s, .66 + .412 * math.sin(q))) for s, qs in ((-1, np.linspace(0, 1.5, 20)), (1, np.linspace(1.5, 0, 20))) for q in qs]
        o = tubo(c, [Vector((cu[0].x, cu[0].y, 0)), *cu, Vector((cu[-1].x, cu[-1].y, 0))], .017, niq, lados=4)
        o.location = MIC + Vector((0, 0, Z))
    o = torno(c, [(0, .025), (.140, .025), (.145, .036), (.172, .040), (.184, .032), (.184, -.032), (.172, -.040), (.145, -.036), (.140, -.025), (0, -.025)], ouro, 96, nome='capsula', suaviza=2)
    o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    o.location, o.rotation_euler = MIC + Vector((0, 0, Z + .27)), (0, 0, math.radians(-24))       # cápsula de ouro
    torno(c, [(.05, 0), (.05, .07), (.08, .09), (0, .09)], preto, 32, MIC + Vector((0, 0, Z)), 'poste', suaviza=1)
    torno(c, [(0, .58), (.075, .58), (.075, .10), (.12, .075), (.60, .055), (.64, .03), (.64, 0), (0, 0)], preto, 96, MIC, 'base_mic', suaviza=3)
    torno(c, [(.115, .18), (.135, .20), (.135, .28), (.115, .30)], lat, 64, MIC, 'trava', suaviza=1)
    # xícara de quem conversa
    xi = Vector((2.62, .55, 0))
    torno(c, [(0, .02), (.24, .02), (.27, 0), (.29, .02), (.33, .22), (.335, .66), (.325, .68), (.31, .66), (.305, .24), (.24, .07), (0, .06)], mt.esmalte('caneca', cor('#C94A33'), .22), 96, xi, 'caneca')
    tubo(c, [xi + Vector((.32 + .20 * math.sin(a), -.02, .37 + .20 * math.cos(a))) for a in np.linspace(.15, 2.99, 20)], .035, mt.esmalte('alca', cor('#C94A33'), .22), lados=5)
    # título
    t = Titulo(c, PROGRAMA, mt.metal('latao_escovado', (.90, .60, .26, 1), .24, escovado='X', escala=.8), mt.madeira('nogueira', (.27, .125, .055, 1), (.075, .030, .013, 1), 1.0, .32, .55),
               mt.esmalte('marfim', (.82, .74, .60, 1), .25), chanfro=.026, pos=(.22, 0, 0))
    c.area((-3.2, -5.0, 3.8), (0, 0, .7), 215, 2.6, (1, .82, .62))
    c.area((4.6, -1.4, 2.6), (0, 0, .8), 95, 1.5, LUZ_FRIA, 2.6)
    c.area((-4.6, 1.8, 2.8), MIC + Vector((0, 0, 1.7)), 60, 1.2, (1, .55, .28))
    s = Centelha(c, .185, 36)
    s.animar(voo([(0, (-2.72, .80, 1.50)), (.80, (-2.14, .56, 2.00)), (1.45, (-1.50, .50, 1.92)), (2.2, (-.45, -.42, 1.68))], t.pouso(.185), 2.95, .42))
    s.intensidade(lambda u: mix(1.7, 1, passo(u, 1.2, 2.4)) + lampejo(u, 2.95, 1.3))

    def cam(u):
        k = passo(u, .75, 3.0)
        return dict(pos=caminho([(0, (-3.05, -2.25, 1.98)), (.9, (-2.75, -2.42, 1.96)), (3.0, (.06, -7.35, 1.28)), (4.8, (.10, -6.85, 1.20))], u),
                    alvo=vmix((-2.42, -.4, 1.86), (.02, 0, .82), k), foco=vmix(MIC + Vector((0, -.45, 1.9)), (.2, -.2, .85), passo(u, 1.1, 2.6)),
                    lente=mix(62, 45, k), f=mix(2.6, 3.4, k), giro=mix(3, 0, k))
    c.camera(cam, .10)
    c.calmos = [(3.2, 4.8)]
    c.spp, c.ciclos = 16, dict(adaptive_threshold=.30)       # a grade fina do microfone, fora de foco, pede mais amostras
    c.pos.update(bloom=.07, risco=.03, exposicao=.05)
    return c
