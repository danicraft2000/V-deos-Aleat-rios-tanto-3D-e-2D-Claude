"""02 · MANHÃ: o sol nasce de dentro de uma xícara de café."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'MANHÃ'
XIC = Vector((2.75, .75, .07))


def cafe():
    m, n, p = mt.novo('cafe')
    v = n.coord()
    r = n.vconta('LENGTH', v)
    esp = n.faixa(n.conta('ADD', r, n.conta('MULTIPLY', n.ruido(v, 7, 5), .16)), .72, .86)
    n.poe(p.inputs['Base Color'], n.mistura(esp, (.030, .011, .004, 1), (.30, .135, .045, 1)))
    n.poe(p.inputs['Roughness'], n.misturaf(esp, .035, .38))
    onda = n.conta('SINE', n.conta('SUBTRACT', n.conta('MULTIPLY', r, 34.0), n('Value').outputs[0]))
    m['no_fase'] = next(x.name for x in m.node_tree.nodes if x.type == 'VALUE')
    b = n('Bump', Height=onda, Strength=0.0, Distance=.02)
    m['no_onda'] = b.name
    n.poe(p.inputs['Normal'], b)
    return m


def vapor(c, i):
    """Fiapo de vapor: nasce estreito na xícara, serpenteia e se abre enquanto sobe."""
    m = bpy.data.materials.new('vapor')
    n = mt.Nos(m.node_tree)
    m.node_tree.nodes.clear()
    uv = n.coord('UV')
    s = n('SeparateXYZ', Vector=uv)
    v = s.outputs[1]
    T = n('Value')
    c.animar_valor(m.node_tree, f'nodes["{T.name}"].outputs[0].default_value', lambda t: t + 7.3 * i)
    fase = n.conta('SUBTRACT', n.conta('MULTIPLY', v, 7.0), n.conta('MULTIPLY', T, 1.9))
    curva = n.conta('MULTIPLY', n.conta('SINE', fase), n.conta('MULTIPLY', v, .11))
    larg = n.conta('ADD', .055, n.conta('MULTIPLY', v, .15))
    u = n.conta('DIVIDE', n.conta('SUBTRACT', n.conta('SUBTRACT', s.outputs[0], .5 + .08 * (i - 1)), curva), larg)
    corpo = n.conta('EXPONENT', n.conta('MULTIPLY', n.conta('MULTIPLY', u, u), -1.0))
    sobe = n.conta('SUBTRACT', n.conta('MULTIPLY', v, 5.2), n.conta('MULTIPLY', T, 1.05))
    dobra = n.conta('SUBTRACT', n.ruido_exato(n('CombineXYZ', X=n.conta('MULTIPLY', u, .22), Y=sobe, Z=3.7 + i), 1.1, 1.0, .5, 0), .5)      # enrola os fios
    vt = n('CombineXYZ', X=n.conta('ADD', n.conta('MULTIPLY', u, .34), n.conta('MULTIPLY', dobra, 2.1)), Y=n.conta('ADD', n.conta('MULTIPLY', sobe, .62), dobra), Z=n.conta('MULTIPLY', T, .16))
    f = n.faixa(n.ruido_exato(vt, 1.5, 2.5, .5, .4), .32, .78)
    alto = n.conta('MULTIPLY', n.faixa(v, .052, .27), n.faixa(v, .98, .25))       # .05 é a altura do café: o vapor nasce do nada, sem linha de corte
    k = n.conta('MULTIPLY', n.conta('MULTIPLY', f, corpo), n.conta('MULTIPLY', alto, .36))
    mx = n('MixShader', Fac=k)
    n.liga(n('BsdfTransparent'), mx.inputs[1])
    n.liga(n('Emission', Color=(1, .88, .74, 1), Strength=.80), mx.inputs[2])
    n.liga(mx, n('OutputMaterial').inputs[0])
    return m


def montar():
    c = Cena(5.0, 2)
    c.mundo_hdri('interior', .42, 190, (.93, .88, 1.0))
    plano(c, 40, mt.madeira('mesa', (.46, .25, .115), (.13, .055, .024), .55, .34, .35, plana=True))
    porc = mt.porcelana()
    azul = mt.esmalte('azul', PETROLEO, .16)
    t = Titulo(c, PROGRAMA, porc, azul, mt.esmalte('marfim', (.88, .80, .66, 1), .20), chanfro=.045)
    # xícara, pires e café
    k = torno(c, [(0, .06), (.36, .06), (.40, 0), (.44, 0), (.46, .05), (.62, .20), (.76, .47), (.825, .80), (.845, 1.0), (.83, 1.025),
                  (.80, 1.0), (.775, .80), (.715, .50), (.57, .25), (.40, .13), (0, .11)], porc, pos=XIC, nome='xicara')
    torno(c, [(0, .05), (.5, .05), (.55, 0), (.62, 0), (.68, .05), (1.25, .16), (1.42, .235), (1.43, .26), (1.40, .27), (1.24, .20),
              (.66, .095), (0, .085)], porc, pos=(XIC.x, XIC.y, 0), nome='pires')
    torno(c, [(1.385, .262), (1.43, .285), (1.445, .262), (1.43, .243)], azul, pos=(XIC.x, XIC.y, 0), nome='friso', suaviza=0)
    ang = math.radians(-28)
    asa = [Vector((math.cos(ang) * r, math.sin(ang) * r, z)) + XIC for r, z in
           ((.79, .82), (.93, .86), (1.10, .83), (1.21, .72), (1.23, .58), (1.15, .44), (.98, .33), (.80, .27), (.66, .25))]
    asa = [caminho([(i, p) for i, p in enumerate(asa)], u) for u in np.linspace(0, 8, 40)]
    tubo(c, asa, .066, porc, lados=6)
    mc = cafe()
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    disco = [(0, 0, 0)] + [(.782 * math.cos(q), .782 * math.sin(q), 0) for q in a]
    cf = malha(c, disco, [(0, i + 1, (i + 1) % 96 + 1) for i in range(96)], mc, 'cafe')
    cf.location = XIC + Vector((0, 0, .80))
    c.animar_valor(mc.node_tree, f'nodes["{mc["no_fase"]}"].outputs[0].default_value', lambda t: t * 16)
    c.animar_valor(mc.node_tree, f'nodes["{mc["no_onda"]}"].inputs["Strength"].default_value', lambda t: .55 * passo(t, .0, .35) * math.exp(-max(0, t - .5) * 1.1))
    for i in range(3):
        o = placa(c, 1.7, 3.0, vapor(c, i), XIC + Vector((.05 * i, .12 * (i - 1), 2.15)), (math.radians(-6), 0, math.radians(8 * i)), 'vapor')
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    # manhã entrando pela persiana
    d = Vector((.62, -.52, -.46)).normalized()
    c.sol(d, 5.2, 1.0, (1, .70, .42))
    quadro = c.vazio('persiana')
    q = d.to_track_quat('-Z', 'Y')
    esc = mt.simples('escuro', (.02, .02, .02, 1), .9)
    for i in range(16):
        o = caixa(c, (16, .34, .02), esc, 0, nome='ripa')
        o.parent, o.location = quadro, (0, (i - 7.5) * .66, 0)
        o.visible_camera = False
    quadro.rotation_mode, quadro.rotation_quaternion = 'QUATERNION', q
    c.animar(quadro, lambda t: dict(loc=-d * 7 + q @ Vector((0, .75 * t / 5 - .2, 0))))
    c.area((-3.5, -5, 4.5), (0, 0, .6), 65, 3, (.72, .86, 1))
    # a centelha nasce do café
    s = Centelha(c, .185, 38)
    ini = XIC + Vector((0, 0, .55))
    s.animar(voo([(0, ini), (.35, ini + Vector((0, 0, .02))), (1.05, ini + Vector((-.05, -.05, .95))), (1.75, (1.5, .1, 2.35))], t.pouso(.185), 2.55))
    s.intensidade(lambda t: mix(.6, 1, passo(t, .2, 1)) + lampejo(t, 2.55, 1.4))

    def cam(t):
        k = passo(t, .55, 2.75)
        return dict(pos=caminho([(0, (2.15, -1.55, 2.95)), (.6, (2.12, -1.72, 2.85)), (2.8, (.60, -7.3, 1.62)), (5, (.50, -6.9, 1.50))], t),
                    alvo=vmix(XIC + Vector((0, -.05, .78)), (.58, 0, .74), k),
                    foco=vmix(XIC + Vector((0, 0, .9)), (0, -.2, .8), k), lente=mix(46, 50, k), f=mix(2.6, 4.0, k), giro=mix(-5, 0, k))
    c.camera(cam, .10)
    c.calmos = [(0, .5), (3.2, 5)]
    c.pos.update(exposicao=.1, bloom=.06, risco=.03)

    return c
