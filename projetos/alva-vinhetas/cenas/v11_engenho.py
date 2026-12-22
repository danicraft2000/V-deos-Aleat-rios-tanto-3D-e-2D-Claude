"""11 · ENGENHO: por dentro de um relógio, a centelha é a última joia do mecanismo."""
from nucleo.base import *
from nucleo.letras import _malha, _normais
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'ENGENHO'
MOD = .115                                             # tamanho do dente (raio = dentes * MOD / 2)


def poligono(pts):
    v = [Vector(p) for p in pts]
    return [(a, a.lerp(b, 1 / 3), a.lerp(b, 2 / 3), b) for a, b in zip(v, v[1:] + v[:1])]


def engrenagem(c, z, esp, mat, raios=5, furo=.06, aro=.13):
    """Engrenagem de z dentes com raios vazados, deitada (eixo Z)."""
    r = z * MOD / 2
    pts = []
    for i in range(z):
        a = 2 * math.pi * i / z
        p = 2 * math.pi / z
        for da, rr in ((-.27, r - .055), (-.215, r - .01), (-.10, r + .040), (0, r + .046), (.10, r + .040), (.215, r - .01), (.27, r - .055)):
            pts.append((math.cos(a + da * p) * rr, math.sin(a + da * p) * rr))
    conts = [poligono(pts)]
    cubo = max(.13, furo + .07)
    if r - aro - .06 > cubo + .10 and raios:
        for k in range(raios):
            a0, a1 = 2 * math.pi * k / raios, 2 * math.pi * (k + 1) / raios
            e, i = r - aro - .06, cubo + .02
            ge, gi = .045 / e, .045 / i
            arco = [(math.cos(u) * e, math.sin(u) * e) for u in np.linspace(a0 + ge, a1 - ge, 12)]
            arco += [(math.cos(u) * i, math.sin(u) * i) for u in np.linspace(a1 - gi, a0 + gi, 6)]
            conts.append(poligono(arco[::-1]))
    me = _malha(conts, esp, .007, 2)
    me.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
    me.materials.append(mat)
    o = c.ligar(me, f'roda{z}')
    _normais(o)
    return o, r


def montar():
    c = Cena(5.0, 11)
    c.mundo_hdri('studio', .20, 70, (1, .92, .82), fundo=(.01, .01, .01))
    lat = mt.metal('latao', (.90, .60, .24, 1), .20, .08, .10, mancha=(.74, .44, .17, 1), escala=1.6)
    rosa = mt.metal('ouro_rosa', (.95, .56, .40, 1), .15, .06, .05, escala=1.6, ondula=.016)
    aco = mt.metal('aco', (.62, .62, .60, 1), .18, .08, .10, escala=1.6)
    platina, n, p = mt.novo('platina', True)            # placa com perlage
    v = n.coord()
    h = n.tex('perlage', v, .42)
    n.poe(p.inputs['Base Color'], (.50, .46, .41, 1))
    p.inputs['Metallic'].default_value = 1
    n.poe(p.inputs['Roughness'], n.conta('ADD', .26, n.conta('MULTIPLY', h, .12)))
    n.poe(p.inputs['Normal'], n.relevo(h, .22, .012))
    plano(c, 24, platina, -.62)
    # trem de engrenagens: (dentes, x, y, z, material, raios). Cada roda gira a próxima.
    W0 = .85
    trem = [(44, -4.15, .55, -.40, lat, 5), (18, None, -8, -.40, aco, 0), (56, None, -62, -.40, rosa, 6), (22, None, 28, -.40, lat, 4), (48, None, 64, -.40, lat, 5)]
    ant = None
    rodas = []
    for z, x, y, zz, m, nr in trem:
        o, r = engrenagem(c, z, .10, m, nr)
        if ant is None:
            pos, w, f0 = Vector((x, y, zz)), W0, 0.0
        else:
            a = math.radians(y)
            pa, ra, wa, fa, za = ant
            pos = pa + Vector((math.cos(a), math.sin(a), 0)) * (ra + r)
            w = -wa * za / z
            f0 = (a + math.pi) - math.pi / z + (a - fa) * za / z      # encaixa os dentes
        o.location = pos
        c.animar(o, (lambda f0, w: lambda t: dict(rot=(0, 0, f0 + w * t)))(f0, w))
        rodas.append((pos, r))
        ant = (pos, r, w, f0, z)
    # rodas menores por cima e por baixo
    for (z, x, y, zz, m, nr, w) in ((30, -2.55, -2.30, -.22, rosa, 5, 1.7), (62, 3.35, 1.95, -.46, lat, 6, -.42), (26, 3.05, -2.05, -.30, aco, 4, 2.0), (36, -3.05, 2.75, -.28, aco, 5, -1.2)):
        o, r = engrenagem(c, z, .09, m, nr)
        o.location = (x, y, zz)
        c.animar(o, (lambda w: lambda t: dict(rot=(0, 0, w * t)))(w))
        rodas.append((Vector((x, y, zz)), r))
    rubi, n, p = mt.novo('rubi')
    n.poe(p.inputs['Base Color'], (.55, .010, .030, 1))
    p.inputs['Roughness'].default_value, p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .05, 1, .02
    p.inputs['Subsurface Weight'].default_value, p.inputs['Subsurface Scale'].default_value = .5, .12
    azul = mt.metal('aco_azul', (.030, .100, .42, 1), .30, .04, 0, ondula=.004)

    def joia(x, y, z, r=.085):
        torno(c, [(r * 1.02, 0), (r * 1.55, 0), (r * 1.62, .012), (r * 1.5, .030), (r * 1.15, .026), (r * 1.0, .010)], rosa, 40, (x, y, z), 'chaton', suaviza=2)
        torno(c, [(0, .004), (r * .28, .004), (r * .34, .022), (r * .75, .034), (r * 1.02, .014), (r * 1.02, -.02)], rubi, 40, (x, y, z), 'rubi', suaviza=3)

    fenda = mt.simples('fenda', (.006, .007, .012, 1), .5)

    def parafuso(x, y, z, r=.10, a=.5):
        """Cabeça chata com fenda de verdade: duas meias-luas de aço azulado sobre um fundo escuro."""
        al = math.asin(.13)
        for lado in (a, a + math.pi):
            me = _malha([poligono([(r * math.cos(u + lado), r * math.sin(u + lado)) for u in np.linspace(al, math.pi - al, 30)])], .05, .007, 3)
            me.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
            me.materials.append(azul)
            o = c.ligar(me, 'parafuso')
            _normais(o)
            o.location = (x, y, z + .025)
        torno(c, [(0, .018), (r * .96, .018), (r * .96, 0)], fenda, 40, (x, y, z), 'fundo', suaviza=0)
    for q, r in rodas:
        torno(c, [(0, .16), (.030, .16), (.045, .14), (.045, -.12)], aco, 24, (q.x, q.y, q.z), 'eixo', suaviza=1)
        joia(q.x, q.y, q.z + .055, .06)
    # ponte com listras de Genebra, onde fica o título
    ponte, n, p = mt.novo('ponte', True)
    v = n.coord()
    s = n('SeparateXYZ', Vector=v)
    onda = n.conta('FRACT', n.conta('MULTIPLY', n.conta('ADD', s.outputs[0], n.conta('MULTIPLY', s.outputs[1], .42)), 2.3))
    fino = n.tex('medio', n.mapa(v, (30, .8, 1), rot=(0, 0, -.40)), .5)
    alt = n.conta('ADD', n.conta('MULTIPLY', n.conta('POWER', onda, 2.0), .9), n.conta('MULTIPLY', fino, .10))
    n.poe(p.inputs['Base Color'], (.36, .37, .375, 1))
    p.inputs['Metallic'].default_value = 1
    n.poe(p.inputs['Roughness'], n.conta('ADD', .22, n.conta('MULTIPLY', fino, .12)))
    n.poe(p.inputs['Normal'], n.relevo(alt, .5, .035))
    T = []
    for (x, y, r) in ((-1.98, .96, .22), (-1.98, -1.02, .22), (1.98, -1.02, .22), (1.98, .96, .22)):
        a0 = math.atan2(1 if y > 0 else -1, 1 if x > 0 else -1)
        T += [(x + r * math.cos(a0 + u), y + r * math.sin(a0 + u)) for u in np.linspace(-math.pi / 4, math.pi / 4, 7)]
    me = _malha([poligono(T)], .26, .022, 3)
    me.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
    me.materials.append(ponte)
    pt = c.ligar(me, 'ponte')
    _normais(pt)
    pt.location = (0, 0, -.13)
    for x, y, a in ((-1.93, .90, .4), (1.93, .90, 1.3), (-1.93, -.96, 2.2), (1.93, -.96, .1)):
        parafuso(x, y, 0, .085, a)
    ouro = mt.metal('ouro_rosa_polido', (.95, .53, .36, 1), .21, .05, 0, escala=.8, ondula=.022)
    r1, _, L = texto3d(c, FB, NOME, ouro, 1.0, .13, .016, deitado=True)
    r2, _, _ = texto3d(c, FD, PROGRAMA, azul, .22, .06, .008, largura=L * .80, deitado=True, seg=2)
    r1.location, r2.location = (0, -.22, .062), (0, -.70, .028)
    # balanço que pulsa
    aro = torno(c, [(.70, .05), (.84, .05), (.86, .03), (.86, -.03), (.84, -.05), (.70, -.05), (.68, -.03), (.68, .03), (.70, .05)], lat, 96, nome='balanco', suaviza=0)
    br = caixa(c, (1.42, .075, .05), lat, .01, 2, (0, 0, -.025))
    br.parent = aro
    aro.location = (-2.95, -.75, .06)
    c.animar(aro, lambda t: dict(rot=(0, 0, 2.2 * math.sin(2 * math.pi * 1.5 * t))))
    joia(-2.95, -.75, .10, .09)
    c.area((.8, 4.4, 4.6), (0, 0, 0), 160, 5, (1, .86, .70), 1.6)
    c.area((-5.2, -.5, 2.2), (-2, 0, 0), 120, 1.4, (1, .62, .36), 3)
    c.area((4.5, -3.8, 2.2), (0, 0, 0), 70, 1.6, LUZ_FRIA)
    r = .185
    q = FB.vale_do_v(r)
    xs, l = FB.dispor(NOME)
    fim = Vector((xs[NOME.index('V')] - l / 2 + q.x, -.22 + q.y, r))
    s = Centelha(c, r, 24)

    def cai(t):
        TP = 3.0
        if t < TP - .22:
            return caminho([(0, (-4.6, -1.7, .75)), (1.0, (-3.3, -1.5, .70)), (2.0, (-1.4, .4, 1.25)), (TP - .22, (fim.x, fim.y, .80))], t)
        if t < TP:
            return Vector((fim.x, fim.y, .80)).lerp(fim, ((t - TP + .22) / .22) ** 2)
        u = t - TP
        return fim + Vector((0, 0, .16 * 4 * (u / .22) * (1 - u / .22) if u < .22 else 0))
    s.animar(cai)
    s.intensidade(lambda t: 1 + lampejo(t, 3.0, 1.5))

    def cam(t):
        k = passo(t, .8, 3.2)
        return dict(pos=caminho([(0, (-4.9, -3.1, 1.15)), (1.2, (-3.9, -3.2, 1.35)), (3.2, (0, -3.55, 4.2)), (5, (0, -3.30, 4.0))], t),
                    alvo=vmix(caminho([(0, (-3.7, -.3, -.3)), (1.6, (-2.0, -.2, -.2))], t), (0, .02, 0), k),
                    foco=vmix((-3.2, -.8, .0), (0, 0, .08), k), lente=mix(50, 47, k), f=mix(4.2, 6, k), giro=mix(8, 0, k))
    c.camera(cam, .08)
    c.calmos = [(3.4, 5.0)]
    c.pos.update(bloom=.06, exposicao=-.28)
    return c
