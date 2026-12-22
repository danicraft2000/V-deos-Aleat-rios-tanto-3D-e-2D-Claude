"""04 · ARENA: a centelha dispara pela raia de uma pista de atletismo enquanto o estádio acende."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'ARENA'


def montar():
    c = Cena(4.5, 4)
    c.mundo_degrade([(-1, (.002, .003, .004)), (-.02, (.02, .035, .045)), (.03, (.045, .078, .095)), (.16, (.014, .030, .042)), (1, (.002, .006, .010))], 1)
    m, n, p = mt.novo('pista', True)
    v = n.coord()
    g = n.tex('grao', v, .55)
    n.poe(p.inputs['Base Color'], n.mistura(n.tex('medio', v, .12), (.42, .060, .030, 1), (.24, .032, .020, 1)))
    n.poe(p.inputs['Roughness'], n.conta('ADD', .68, n.conta('MULTIPLY', g, .4)))
    n.poe(p.inputs['Normal'], n.relevo(g, .55, .02))
    plano(c, 160, m, centro=(0, 30))
    tinta, n, p = mt.novo('tinta', True)
    n.poe(p.inputs['Base Color'], n.mistura(n.faixa(n.tex('aspero', n.coord('Object'), .5), .60, .74), (.82, .80, .74, 1), (.45, .22, .16, 1)))
    p.inputs['Roughness'].default_value = .7
    LR = 1.30

    def faixa(x0, x1, y0, y1, z=.004):
        return malha(c, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], tinta, 'faixa')
    for i in range(-5, 5):
        faixa((i + .5) * LR - .028, (i + .5) * LR + .028, -26, 90)
    faixa(-6, 6, -1.32, -1.22, .005)
    faixa(-6, 6, -9.0, -8.9, .005)
    for i in range(-4, 5):
        for y in (-2.45, -10.2):
            r, _, _ = texto3d(c, FB, str(i + 5), tinta, .74, .006, .001, deitado=True, seg=1)
            r.location = (i * LR, y, .003)
    # letras do mesmo piso emborrachado da pista, em branco, com alguns grânulos vermelhos que vieram junto
    bor, n, p = mt.novo('borracha')
    v = n.coord()
    g = n.tex('grao', v, .30)
    claro = n.mistura(n.faixa(n.tex('aspero', v, .9), .46, .70), (.93, .90, .84, 1), (.80, .76, .69, 1))
    n.poe(p.inputs['Base Color'], n.mistura(n.conta('MULTIPLY', n.faixa(n.tex('grao', n.mapa(v, loc=(.37, .11, .23)), .24), .72, .77), .62), claro, (.42, .070, .035, 1)))
    n.poe(p.inputs['Roughness'], n.conta('ADD', .42, n.conta('MULTIPLY', g, .3)))
    n.poe(p.inputs['Normal'], n.relevo(g, .8, .016))
    t = Titulo(c, PROGRAMA, bor, mt.esmalte('petroleo', cor('#0B3A4A'), .22), mt.latao(.2), chanfro=.03)
    # torres de refletores: cada uma acende na sua hora
    haste = mt.simples('haste', (.02, .025, .03, 1), .6)
    for k, (x, y, z, ta) in enumerate(((-15, 24, 8.2, .25), (15, 24, 8.2, .55), (-15.2, 46, 7.3, .85), (15.2, 46, 7.3, 1.1))):
        alvo = Vector((0, -1, 0))
        caixa(c, (.35, .35, z), haste, 0, pos=(x, y, 0))
        lamp = mt.brilho('refletor', (1, .93, .80), 1)
        lamp.cycles.emission_sampling = 'NONE'
        lig = (lambda ta: lambda t: 0 if t < ta else (.55 if t < ta + .06 else .1 if t < ta + .12 else 1))(ta)
        em = next(q for q in lamp.node_tree.nodes if q.type == 'EMISSION')
        c.animar_valor(lamp.node_tree, f'nodes["{em.name}"].inputs[1].default_value', lambda t: 15 * lig(t))
        vs, fs = [], []
        for a in range(6):
            for b in range(4):
                o = len(vs)
                cx, cz = (a - 2.5) * .72, (b - 1.5) * .72
                vs += [(cx + .27 * math.cos(q * math.pi / 4), 0, cz + .27 * math.sin(q * math.pi / 4)) for q in range(8)]
                fs += [(o, o + 1, o + 2, o + 3), (o, o + 3, o + 4, o + 7), (o + 4, o + 5, o + 6, o + 7)]
        pn = malha(c, vs, fs, lamp, 'painel')
        pn.location = (x, y - .3, z + .4)
        pn.rotation_euler = (0, 0, math.atan2(alvo.x - x, -(alvo.y - y)))
        l = c.area((x, y - .5, z + .4), alvo, 0, 4.2, (1, .92, .80), 2.8, 70)
        c.animar_valor(l.data, 'energy', lambda t: (1150 if k < 2 else 1500) * lig(t))
        # o feixe aparece no ar úmido da noite: cone que só soma luz, mais forte no meio e perto da torre
        ar = bpy.data.materials.new('feixe')
        n = mt.Nos(ar.node_tree)
        ar.node_tree.nodes.clear()
        u = n('SeparateXYZ', Vector=n.coord('UV')).outputs[1]
        meio = n.conta('POWER', n.conta('SUBTRACT', 1.0, n('LayerWeight', Blend=.5).outputs['Facing']), 2.2)
        ganho = n('Value')
        ganho.name = 'ganho'
        e = n('Emission', Color=(1, .90, .76, 1), Strength=n.conta('MULTIPLY', n.conta('MULTIPLY', meio, n.conta('POWER', n.conta('SUBTRACT', 1.0, u), 1.7)), ganho.outputs[0]))
        so = n('AddShader')
        n.liga(e, so.inputs[0])
        n.liga(n('BsdfTransparent'), so.inputs[1])
        n.liga(so, n('OutputMaterial').inputs[0])
        ar.cycles.emission_sampling = 'NONE'
        c.animar_valor(ar.node_tree, 'nodes["ganho"].outputs[0].default_value', lambda t: 1.2 * lig(t))
        comp = 30.0
        lados = 28
        vs = [((1.75 + .9 * h) * math.cos(j * 2 * math.pi / lados), (1.15 + .9 * h) * math.sin(j * 2 * math.pi / lados), -comp * h) for h in (0, .25, .5, .75, 1) for j in range(lados)]
        fs = [(i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j) for i in range(4) for j in range(lados)]
        fx = malha(c, vs, fs, ar, 'feixe')
        uv = fx.data.uv_layers.new(name='UVMap')
        for q in fx.data.loops:
            uv.data[q.index].uv = (0, (q.vertex_index // lados) / 4)
        for q in fx.data.polygons:
            q.use_smooth = True
        fx.location = (x, y - .3, z + .4)
        fx.rotation_euler = (Vector((-x * .12, 3, -1)) - Vector(fx.location)).to_track_quat('-Z', 'Y').to_euler()
        fx.visible_shadow = fx.visible_diffuse = fx.visible_glossy = False
    # arquibancada: luzes de celular e alguns flashes, tudo muito fora de foco
    N = 330
    a, f = c.rng.uniform(-1, 1, N), c.rng.uniform(0, 1, N)
    frio = c.rng.random((N, 1))
    c.luzes_ao_longe(np.stack([a * 34, 41 + f * 12, .9 + f * 4.6], -1), frio * (.72, .86, 1) + (1 - frio) * (1, .80, .58), 34 * c.rng.lognormal(0, .75, N), .045, (.20, .60),
                     np.where(c.rng.random(N) < .06, c.rng.uniform(.1, 4.3, N), -1), balanco=.10)
    malha(c, [(-60, 40, .0), (60, 40, .0), (60, 60, 7), (-60, 60, 7)], [(0, 1, 2, 3)], mt.simples('arquib', (.012, .017, .021, 1), .9), 'arquibancada')
    frente = c.area((-4.0, -5.6, 3.6), (0, 0, .7), 0, 1.9, (1, .86, .70))                       # refletor do lado de cá: acende junto com os outros
    c.animar_valor(frente.data, 'energy', lambda t: mix(70, 270, passo(t, .3, 1.5)))
    c.area((4.5, -3.0, 1.4), (0, 0, .7), 60, 1.6, LUZ_FRIA)
    r = .185
    s = Centelha(c, r, 44)
    fim = t.pouso(r)
    toques = [(-.55, -15.5), (.0, -12.2), (.52, -9.0), (1.04, -6.2), (1.58, -3.5), (2.42, 0)]
    alt = [.5, .55, .62, .80, 2.35]

    def corre(t):
        if t >= 2.42:
            return voo([(0, fim)], fim, 2.42)(t)
        for (t0, y0), (t1, y1), h in zip(toques, toques[1:], alt):
            if t < t1:
                u = limita((t - t0) / (t1 - t0))
                z0, z1 = r, (fim.z if t1 == 2.42 else r)
                return (mix(0, fim.x, passo(t, 1.3, 2.4)), mix(y0, y1, u), mix(z0, z1, u) + h * 4 * u * (1 - u))
        return fim
    s.animar(corre)
    s.intensidade(lambda t: 1.25 + lampejo(t, 2.42, 1.6))

    def cam(t):
        k = passo(t, 1.35, 3.0)
        y = corre(min(t, 1.9))[1]
        return dict(pos=vmix((.55, y - 3.5, .46), caminho([(0, (.15, -6.9, .92)), (3, (.15, -6.9, .92)), (4.5, (.05, -6.45, .90))], t), k),
                    alvo=vmix((.0, y + 2.6, .52), (0, 0, .82), k), foco=vmix(corre(min(t, 1.9)), (0, -.2, .8), k), lente=mix(30, 44, k), f=mix(3.0, 6.5, k),
                    giro=mix(3, 0, k))
    c.camera(cam, .16)
    c.calmos = [(3.0, 4.5)]
    c.usa_neblina = (9, 60, 'LINEAR')
    c.pos.update(bloom=.085, risco=.035, exposicao=-.05, neblina=((.022, .036, .048), .22, .05))
    return c
