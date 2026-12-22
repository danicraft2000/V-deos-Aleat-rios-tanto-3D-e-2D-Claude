"""08 · PALCO: grãos dançam sobre uma chapa que vibra com a música (figuras de Chladni) até formarem o título."""
from nucleo.base import *
from nucleo.letras import mascara
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'PALCO'
LX, LY = 4.5, 2.35


def casar(a, b):
    """Emparelha duas nuvens de pontos com viagens curtas (divisões pela mediana, como uma árvore k-d)."""
    ia, ib = np.arange(len(a)), np.arange(len(b))
    sa, pilha = np.empty(len(a), int), [(ia, ib, 0)]
    while pilha:
        x, y, e = pilha.pop()
        if len(x) <= 1:
            sa[x] = y
            continue
        x, y = x[np.argsort(a[x, e % 2], kind='stable')], y[np.argsort(b[y, e % 2], kind='stable')]
        m = len(x) // 2
        pilha += [(x[:m], y[:m], e + 1), (x[m:], y[m:], e + 1)]
    return b[sa]


def montar():
    c = Cena(4.8, 8)
    c.mundo_cor((.006, .010, .014), 1)
    chapa, n, p = mt.novo('chapa', True)
    v = n.coord()
    f = n.tex('medio', n.mapa(v, (.5, 26, 1)), .35)
    n.poe(p.inputs['Base Color'], (.030, .034, .038, 1))
    n.poe(p.inputs['Roughness'], n.conta('ADD', .20, n.conta('MULTIPLY', f, .22)))
    p.inputs['Metallic'].default_value = .85
    n.poe(p.inputs['Normal'], n.relevo(f, .06, .004))
    ch = caixa(c, (LX + .35, LY + .35, .05), chapa, .012, 3, (0, 0, -.05), 'chapa')
    ch.data.materials[0] = chapa
    plano(c, 40, mt.esmalte('chao', (.010, .012, .014, 1), .22), -1.6)
    torno(c, [(0, -1.6), (.55, -1.6), (.55, -1.55), (.09, -1.5), (.09, -.06), (0, -.06)], mt.aco(.2), 48, nome='pe', suaviza=0)
    # alvos: solto -> figura 1 -> figura 2 -> letras
    N = 30000
    m, ponto_v, _ = mascara(FB, FD, NOME, PROGRAMA, 1500, LX, LY, .30, .22)
    H, W = m.shape
    r = c.rng

    def chladni(a, b, s, q):
        saida = []
        while sum(map(len, saida)) < q:
            u = r.uniform(-1, 1, (q * 6, 2))
            x, y = (u[:, 0] + 1) / 2 * np.pi, (u[:, 1] + 1) / 2 * np.pi
            f = np.cos(a * x) * np.cos(b * y) + s * np.cos(b * x) * np.cos(a * y)
            saida.append(u[np.abs(f) < .055 + .03 * r.random(len(f))])
        u = np.concatenate(saida)[:q]
        return u * (LX / 2 * .985, LY / 2 * .985)
    j, i = np.nonzero(m > .55)
    k = r.integers(0, len(j), N)
    letras = np.stack([(i[k] + r.random(N)) / W * LX - LX / 2, LY / 2 - (j[k] + r.random(N)) / H * LY], -1)
    sobra = r.random(N) < .018                                       # alguns grãos sempre ficam fora do desenho
    letras[sobra] += r.normal(0, .16, (sobra.sum(), 2))
    p0 = chladni(3, 4, -1, N)
    p1 = casar(p0, chladni(5, 8, 1, N))
    p2 = casar(p1, letras)
    alt = r.random(N) ** 1.6 * .050
    raio = r.uniform(.0060, .0115, N)
    at, h1, h2 = r.uniform(0, .38, N), r.exponential(.10, N).clip(0, .5), r.exponential(.17, N).clip(0, .85)
    f1, giro = r.uniform(5, 11, N), r.uniform(0, 6.28, N)
    TQ = 2.05

    def pos(t):
        a = np.clip((t - .75 - at * .7) / .62, 0, 1)
        b = np.clip((t - TQ - at - np.hypot(p1[:, 0], p1[:, 1]) * .07) / .72, 0, 1)
        sa, sb = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        xy = p0 + (p1 - p0) * sa[:, None]
        xy = xy + (p2 - xy) * sb[:, None]
        z = raio + h1 * 4 * a * (1 - a) + h2 * 4 * b * (1 - b)
        viva = .018 * np.abs(np.sin(f1 * 6 * t + giro)) * (1 if t < TQ else math.exp(-(t - TQ) * 2.2))
        z = z + viva * (1 - np.clip(alt * 9, 0, .6)) + alt * sb
        tr = .004 * (1 if t < TQ + .6 else 0)
        return np.stack([xy[:, 0] + tr * np.sin(90 * t + giro), xy[:, 1] + tr * np.cos(83 * t + giro), z], -1)
    # grãos como nuvem de pontos (o Cycles desenha cada um como uma esfera perfeita)
    me = bpy.data.meshes.new('graos')
    me.vertices.add(N)
    me.attributes.new('raio', 'FLOAT', 'POINT').data.foreach_set('value', raio.astype(np.float32))
    me.attributes.new('tom', 'FLOAT', 'POINT').data.foreach_set('value', r.random(N).astype(np.float32))
    ob = c.ligar(me, 'graos')
    gm, n, p = mt.novo('grao')
    n.poe(p.inputs['Base Color'], n.mistura(n.atributo('tom', 'GEOMETRY').outputs['Fac'], (.86, .72, .50, 1), (.72, .48, .26, 1)))
    p.inputs['Roughness'].default_value = .5
    g = bpy.data.node_groups.new('graos', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    ge, gs = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    mp, sm, na = g.nodes.new('GeometryNodeMeshToPoints'), g.nodes.new('GeometryNodeSetMaterial'), g.nodes.new('GeometryNodeInputNamedAttribute')
    na.data_type = 'FLOAT'
    na.inputs['Name'].default_value = 'raio'
    sm.inputs['Material'].default_value = gm
    g.links.new(ge.outputs[0], mp.inputs['Mesh'])
    g.links.new(next(s for s in na.outputs if s.enabled and s.name == 'Attribute'), mp.inputs['Radius'])
    g.links.new(mp.outputs[0], sm.inputs[0])
    g.links.new(sm.outputs[0], gs.inputs[0])
    ob.modifiers.new('pts', 'NODES').node_group = g

    def mexe(t):
        me.vertices.foreach_set('co', pos(t).astype(np.float32).ravel())
        me.update()
        me.update_tag()
    c.por_quadro.append(mexe)
    # luz de show
    for k, (x, cor_, fa) in enumerate(((-3.6, (1, .30, .20), 0), (3.6, (.25, .75, .80), 1.7), (0, (1, .66, .34), 3.1))):
        l = c.facho((x, 4.2, 3.0), (0, 0, 0), 0, 46, .7, .22, cor_)
        c.animar_valor(l.data, 'energy', (lambda fa: lambda t: 620 * (.55 + .45 * math.sin(t * 6.5 + fa)) * (1 if t < TQ else math.exp(-(t - TQ) * 1.6)) + 330 * passo(t, 2.3, 3.4))(fa))
        c.animar(l, (lambda x, fa: lambda t: dict(rot=(Vector((math.sin(t * 2.1 + fa) * 1.1 * (1 - passo(t, 2.2, 3)), 0, 0)) - Vector((x, 4.2, 3.0))).to_track_quat('-Z', 'Y').to_euler()))(x, fa))
    c.area((0, 2.6, 4.6), (0, 0, 0), 60, 4, (1, .88, .74), 1.6)
    # a centelha bate na chapa e a onda do impacto escreve o nome
    q = ponto_v(.185)
    s = Centelha(c, .185, 26)

    def cai(t):
        if t < TQ:
            k = limita(t / TQ)
            return (mix(-1.6, .1, k), mix(.8, -.15, k), .185 + 2.3 * (1 - k * k) * (1 if t > .0 else 1))
        u = limita((t - TQ) / .95)
        return (mix(.1, q.x, u), mix(-.15, q.y, u), .185 + 1.25 * 4 * u * (1 - u))
    s.animar(cai)
    s.intensidade(lambda t: 1 + lampejo(t, TQ, 1.2, .25) + lampejo(t, 3.0, 1.0))

    def cam(t):
        k = passo(t, .9, 3.2)
        return dict(pos=caminho([(0, (-2.7, -2.7, .72)), (1.1, (-2.1, -3.0, .95)), (3.2, (0, -3.75, 4.35)), (4.8, (0, -3.50, 4.15))], t),
                    alvo=vmix((-.5, -.1, .05), (0, -.02, 0), k), foco=vmix((-.75, -.55, .03), (0, 0, .03), k), lente=mix(46, 47, k), f=mix(4.0, 5.5, k), giro=mix(-5, 0, k))
    c.camera(cam, .12)
    c.calmos = [(3.45, 4.8)]
    c.pos.update(bloom=.07, exposicao=.15)
    return c
