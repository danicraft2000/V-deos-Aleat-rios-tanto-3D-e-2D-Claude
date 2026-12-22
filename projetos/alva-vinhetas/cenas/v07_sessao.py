"""07 · SESSÃO: letreiro de cinema de rua, lâmpada por lâmpada, diante da cortina de veludo."""
from nucleo.base import *
from nucleo.letras import _malha
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'SESSÃO'


def tracos(ch):
    """Linhas de centro das letras (em alturas de maiúscula) por onde passam as lâmpadas."""
    ps = [s[0] for ct in FB.contornos(ch) for s in ct]
    if ch == 'A':
        return [[(.125, .070), (.715, .925)], [(.757, .80), (.757, .075)], [(.43, .246), (.64, .246)]]
    if ch == 'V':
        return [[(.218, .925), (.218, .085)], [(.325, .125), (.875, .925)]]
    x0, x1 = min(p.x for p in ps), max(p.x for p in ps)
    xs = sorted({round(p.x, 3) for p in ps})
    ys = sorted({round(p.y, 3) for p in ps})
    cx, cy = (x0 + xs[1]) / 2, ys[1] / 2
    return [[(cx, .925), (cx, cy)], [(cx + .13, cy), (x1 - .075, cy)]]


def montar():
    c = Cena(4.8, 7)
    c.mundo_cor((.010, .012, .016), 1)
    # cortina de veludo
    vel, n, p = mt.novo('veludo')
    v = n.coord()
    n.poe(p.inputs['Base Color'], n.mistura(n.tex('medio', v, .5), (.30, .018, .014, 1), (.16, .008, .008, 1)))
    p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = .85, .15
    p.inputs['Sheen Weight'].default_value, p.inputs['Sheen Roughness'].default_value = .9, .35
    p.inputs['Sheen Tint'].default_value = (1, .42, .30, 1)
    x = np.linspace(-8, 8, 900)
    z = np.linspace(-.05, 6, 40)
    X, Z = np.meshgrid(x, z)
    dobra = .20 * np.sin(6.2 * X + .9 * np.sin(1.3 * X)) + .07 * np.sin(14.5 * X + 1.1 * np.sin(2.1 * X) + .25 * Z) + .10 * np.sin(1.1 * X)
    o = grade(c, x, z, dobra * (1 - .12 * Z / 6), vel, 'cortina')
    o.rotation_euler, o.location = (math.radians(90), 0, 0), (0, 2.3, 0)
    pis, n, p = mt.novo('palco', True)
    v = n.coord()
    n.poe(p.inputs['Base Color'], (.018, .012, .010, 1))
    n.poe(p.inputs['Roughness'], n.conta('ADD', .10, n.conta('MULTIPLY', n.tex('medio', v, .22), .30)))
    plano(c, 30, pis)
    # letras-caixa: fundo esmaltado + paredes de metal + lâmpadas
    raiz = c.vazio('letreiro')
    AB = .42
    fundo = mt.esmalte('fundo', (.62, .075, .045, 1), .25, .6)
    parede = mt.metal('parede', (.80, .50, .24, 1), .24)
    xs, L = FB.dispor(NOME)
    pos, letra = [], []
    for i, (ch, xi) in enumerate(zip(NOME, xs)):
        cont = [[tuple(p for p in s) for s in ct] for ct in FB.contornos(ch)]
        me = _malha(cont, .05, .004, 1)
        me.materials.append(fundo)
        f = c.ligar(me, 'fundo')
        f.parent, f.location = raiz, (xi - L / 2, .13, AB)
        for ct in FB.contornos(ch):
            pts = [(s[0].x, 0, s[0].y) for s in ct]
            q = len(pts)
            vs = [(a, -.155, b) for a, _, b in pts] + [(a, .155, b) for a, _, b in pts]
            w = malha(c, vs, [(j, (j + 1) % q, (j + 1) % q + q, j + q) for j in range(q)], parede, 'parede')
            so = w.modifiers.new('esp', 'SOLIDIFY')
            so.thickness, so.offset = .022, 0
            be = w.modifiers.new('ch', 'BEVEL')
            be.width, be.segments = .006, 2
            w.parent, w.location = raiz, (xi - L / 2, 0, AB)
        for tr in tracos(ch):
            for a, b in zip(tr, tr[1:]):
                a, b = Vector(a), Vector(b)
                k = max(1, round((b - a).length / .112))
                for j in range(k + 1):
                    q = a.lerp(b, j / k)
                    pos.append((xi - L / 2 + q.x, .035, AB + q.y))
                    letra.append(i)
    pos, letra = np.array(pos), np.array(letra)
    ordem = np.argsort(np.argsort(pos[:, 0] + .15 * pos[:, 2]))
    nb = len(pos)
    lamp = bpy.data.materials.new('lampada')
    n = mt.Nos(lamp.node_tree)
    lamp.node_tree.nodes.clear()
    br = n.atributo('brilho').outputs['Fac']
    bd = n('LayerWeight', Blend=.3).outputs['Facing']
    e = n('Emission', Color=n.rampa(bd, [(0, (1, .82, .52)), (.22, (1, .62, .27)), (.55, (.62, .24, .06)), (1, (.30, .08, .015))]), Strength=n.conta('MULTIPLY', br, n.misturaf(n('LightPath').outputs['Is Camera Ray'], 23.0, 6.5)))     # a câmera vê o vidro do bulbo sem estourar
    d = n('BsdfGlossy', Color=(.5, .45, .4, 1), Roughness=.05)
    a = n('AddShader')
    n.liga(e, a.inputs[0])
    n.liga(d, a.inputs[1])
    n.liga(a, n('OutputMaterial').inputs[0])
    bulbo = torno(c, [(0, -.036), (.020, -.032), (.034, -.012), (.036, .004), (.028, .026), (.016, .042), (.016, .06)], lamp, 14, nome='bulbo', suaviza=0, graus=180)
    bulbo.data.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))
    ins = Instancias(c, [bulbo], pos, extras=dict(brilho=np.zeros(nb)))
    fase = c.rng.uniform(0, 9, nb)

    def acende(t):
        lig = np.clip((t - .25 - ordem / nb * 1.9) / .05, 0, 1)
        corre = .72 + .28 * (np.sin(ordem * .9 - t * 13) > .1)
        b = lig * (corre if t < 2.75 else 1) * (1 + .03 * np.sin(t * 40 + fase))
        if t > 2.62:
            b = b + .9 * math.exp(-(t - 2.62) / .22)
            if t < 2.72:
                b = b * .25
        ins.poe(brilho=b)
    c.por_quadro.append(acende)
    # caixa de luz com o nome do programa, letras pretas trocáveis
    cx = caixa(c, (L + .30, .52, AB - .012), parede, .012, 3)
    luz, n, p = mt.novo('caixa_luz')
    s = n('SeparateXYZ', Vector=n.coord('UV'))
    g = n.conta('MULTIPLY', n.faixa(s.outputs[0], -.12, .10), n.faixa(s.outputs[0], 1.12, .90))
    n.poe(p.inputs['Base Color'], (.8, .74, .62, 1))
    n.poe(p.inputs['Emission Color'], (1, .78, .50, 1))
    n.poe(p.inputs['Emission Strength'], n.conta('MULTIPLY', g, 1.0))
    est = next(q for q in luz.node_tree.nodes if q.type == 'MATH' and q.operation == 'MULTIPLY' and q.inputs[1].default_value == 1.0)
    c.animar_valor(luz.node_tree, f'nodes["{est.name}"].inputs[1].default_value', lambda t: 1.15 * passo(t, 1.5, 1.62) * (1 if t > 1.75 or t < 1.66 else .3))
    placa(c, L + .22, AB - .09, luz, (0, -.266, (AB - .012) / 2))
    r, _, _ = texto3d(c, FD, PROGRAMA, mt.simples('preto', (.012, .012, .014, 1), .35), .185, .02, .003, largura=L * .82, seg=1)
    r.location = (0, -.28, .095)
    c.area((-4, -5, 4), (0, 0, .8), 70, 2.5, (1, .72, .5))
    c.area((0, .6, 5.2), (0, 2.3, 1.2), 160, 5, (1, .45, .30), .6)
    c.area((5, -2, 2.5), (0, 0, .8), 45, 1.5, LUZ_FRIA)
    q = FB.vale_do_v(.185)
    iv = NOME.index('V')
    s = Centelha(c, .185, 40)
    s.animar(voo([(0, (-3.6, -1.6, 2.9)), (1.0, (-2.2, -1.2, 2.5)), (1.9, (.0, -.9, 2.45))], (xs[iv] - L / 2 + q.x, 0, AB + q.y), 2.62))
    s.intensidade(lambda t: mix(.35, 1, passo(t, .4, 2)) + lampejo(t, 2.62, 1.5))

    def cam(t):
        k = passo(t, .8, 2.9)
        return dict(pos=caminho([(0, (-2.5, -1.75, 1.28)), (1.0, (-1.55, -1.95, 1.22)), (2.9, (.0, -6.35, 1.12)), (4.8, (0, -5.95, 1.10))], t),
                    alvo=vmix(caminho([(0, (-1.55, 0, .98)), (1.4, (-.4, 0, .95))], t), (0, 0, .80), k),
                    foco=vmix((-1.0, 0, .95), (0, -.1, .8), k), lente=mix(48, 45, k), f=mix(3.6, 4.5, k), giro=mix(-6, 0, k))
    c.camera(cam, .10)
    c.calmos = [(3.0, 4.8)]
    c.pos.update(bloom=.075, risco=.025, exposicao=-.25)
    return c
