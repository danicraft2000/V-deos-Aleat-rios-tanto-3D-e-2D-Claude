"""17 · MADRUGADA: a cidade dorme em miniatura, as janelas se apagam e a centelha pousa como lua."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'MADRUGADA'
QUENTE = [(0, (1, .56, .22)), (.45, (1, .70, .38)), (.72, (1, .84, .60)), (.86, (.72, .86, 1)), (1, (.38, .74, .86))]


def fachada(c, nome, parede, dx, dz, acesas, forca, vao=(.20, .80, .24, .76), rug=.55, metal=0.0, lente=None):
    """Prédio com janelas por posição no mundo; cada janela sorteia se está acesa, a cor e o brilho.

    lente(t) -> (distância do foco, abertura): onde o desfoque fica maior que a janela, a fachada mostra o brilho médio."""
    m, n, p = mt.novo(nome)
    g = n('NewGeometry')
    s, nn = n('SeparateXYZ', Vector=g.outputs['Position']), n('SeparateXYZ', Vector=g.outputs['Normal'])
    lado = n.conta('GREATER_THAN', n.conta('ABSOLUTE', nn.outputs[0]), .5)
    pe = n.conta('LESS_THAN', n.conta('ABSOLUTE', nn.outputs[2]), .5)
    a = n.conta('MULTIPLY', n.misturaf(lado, s.outputs[0], s.outputs[1]), dx)
    b = n.conta('MULTIPLY', s.outputs[2], dz)
    fa, fb = n.conta('FRACT', a), n.conta('FRACT', b)
    ia, ib = n.conta('COMPARE', fa, (vao[0] + vao[1]) / 2, (vao[1] - vao[0]) / 2), n.conta('COMPARE', fb, (vao[2] + vao[3]) / 2, (vao[3] - vao[2]) / 2)
    ve = None
    if lente:
        fo, ab = n('Value'), n('Value')
        for no, i in ((fo, 0), (ab, 1)):
            c.animar_valor(m.node_tree, f'nodes["{no.name}"].outputs[0].default_value', lambda t, i=i: lente(t)[i])
        d = n('CameraData').outputs['View Z Depth']
        borrao = n.conta('ADD', n.conta('MULTIPLY', n.conta('ABSOLUTE', n.conta('SUBTRACT', d, fo)), ab), n.conta('MULTIPLY', d, .0004))      # raio do desfoque, em unidades da cena
        frente = n.conta('ABSOLUTE', n.vconta('DOT_PRODUCT', g.outputs['Incoming'], g.outputs['Normal']))
        va = n.faixa(n.conta('DIVIDE', frente, n.conta('MULTIPLY', borrao, dx)), .6, 1.7)
        vb = n.faixa(n.conta('DIVIDE', 1.0, n.conta('MULTIPLY', borrao, dz)), .6, 1.7)
        ia, ib, ve = n.misturaf(va, vao[1] - vao[0], ia), n.misturaf(vb, vao[3] - vao[2], ib), n.conta('MULTIPLY', va, vb)
    dentro = n.conta('MULTIPLY', ia, ib)
    fundo = n.conta('FLOOR', n.conta('MULTIPLY', n.misturaf(lado, s.outputs[1], s.outputs[0]), 3.7))
    r = n('TexWhiteNoise', _noise_dimensions='3D', Vector=n('CombineXYZ', X=n.conta('FLOOR', a), Y=n.conta('FLOOR', b), Z=n.conta('ADD', fundo, n.conta('MULTIPLY', lado, 57.0))))
    lim = n('Value')
    c.animar_valor(m.node_tree, f'nodes["{lim.name}"].outputs[0].default_value', acesas)
    acesa = n.faixa(n.conta('SUBTRACT', lim.outputs[0], r.outputs[0]), 0, .02)
    cc = n('SeparateColor', Color=r.outputs[1])
    luz, tom = n.conta('MULTIPLY', acesa, n.conta('ADD', .35, n.conta('MULTIPLY', cc.outputs[1], 1.1))), n.rampa(cc.outputs[0], QUENTE)
    if lente:
        onda = n.faixa(n('TexNoise', Vector=g.outputs['Position'], Scale=5.5, Detail=0.0).outputs[0], .25, .75, .25, 1.55)
        luz, tom = n.misturaf(ve, n.conta('MULTIPLY', n.conta('MULTIPLY', lim.outputs[0], .9), onda), luz), n.mistura(ve, (1, .70, .42, 1), tom)
    e = n.conta('MULTIPLY', n.conta('MULTIPLY', dentro, pe), luz)
    vidro_ = n.conta('MULTIPLY', dentro, pe)
    n.poe(p.inputs['Base Color'], n.mistura(vidro_, n.mistura(n.conta('MULTIPLY', n.tex('medio', g.outputs['Position'], .8), .6), parede, tuple(x * .5 for x in parede[:3]) + (1,)), (.010, .016, .022, 1)))
    n.poe(p.inputs['Roughness'], n.misturaf(vidro_, rug, .10))
    p.inputs['Metallic'].default_value = metal
    n.poe(p.inputs['Emission Color'], tom)
    n.poe(p.inputs['Emission Strength'], n.conta('MULTIPLY', e, forca))
    m.cycles.emission_sampling = 'NONE'                          # luz decorativa: não entra no sorteio de lâmpadas
    return m


def montar():
    c = Cena(5.0, 17)
    c.mundo_degrade([(-1, (.002, .003, .005)), (-.01, (.075, .050, .040)), (.05, (.055, .052, .062)), (.18, (.016, .032, .050)), (.5, (.006, .014, .026)), (1, (.002, .006, .013))], 1.0,
                    estrelas=2.6, nuvens=.35, cor_nuvem=(.075, .065, .075), semente=3)
    r = np.random.default_rng(17)
    apaga = lambda a, b: lambda t: mix(a, b, passo(t, .2, 4.2))

    def cam(u):
        k = passo(u, .1, 3.5)
        return dict(pos=caminho([(0, (-3.6, -8.4, 5.6)), (3.5, (.0, -7.35, 1.80)), (5, (.05, -6.95, 1.68))], u), alvo=vmix((-.5, .9, .10), (0, 0, .74), k),
                    foco=vmix((-.6, .2, .2), (0, -.2, .8), k), lente=mix(40, 45, k), f=mix(3.0, 3.8, k), giro=mix(5, 0, k))

    def lente(u):
        q = cam(u)
        fo = (Vector(q['foco']) - Vector(q['pos'])).length
        return fo, q['lente'] * .005 / q['f'] / fo
    mats = [fachada(c, 'predio0', (.090, .078, .068, 1), 22, 24, apaga(.62, .21), 2.9, lente=lente),
            fachada(c, 'predio1', (.045, .056, .066, 1), 17, 21, apaga(.50, .16), 2.3, (.10, .92, .30, .78), .30, .3, lente=lente),
            fachada(c, 'predio2', (.125, .098, .078, 1), 27, 27, apaga(.56, .18), 3.0, (.26, .74, .28, .72), lente=lente),
            fachada(c, 'predio3', (.060, .044, .038, 1), 19, 26, apaga(.44, .13), 2.7, lente=lente)]
    prot = [caixa(c, (1, 1, 1), m, 0, nome='predio') for m in mats]
    pos, esc, idx = [], [], []
    PX, PY, RUA = .74, .70, .17
    for j in range(-9, 24):
        for i in range(-16, 17):
            x0, y0 = i * PX, j * PY + .92
            if abs(x0) > 2.4 + .72 * (y0 + 8.4) or (abs(x0) < 2.35 and -.75 < y0 < .62) or (-1.75 < y0 < -.75):
                continue                                            # praça da marca, avenida e o que a câmera não vê
            n_ = r.choice([1, 2, 4], p=[.22, .38, .40])
            div = {1: (1, 1), 2: ((2, 1) if r.random() < .5 else (1, 2)), 4: (2, 2)}[n_]
            w, d = (PX - RUA) / div[0], (PY - RUA) / div[1]
            teto = np.interp(y0, [-6, -1.8, .7, 3, 7, 15], [.20, .24, .62, .95, 1.45, 2.3])
            for a in range(div[0]):
                for b in range(div[1]):
                    h = max(.09, teto * (.28 + .72 * r.beta(1.4, 2.4)) * (1.18 if n_ == 1 else 1))
                    if abs(x0) < 2.1 and .5 < y0 < 2.2:
                        h = min(h, .62)                              # atrás da marca, prédios baixos
                    pos.append((x0 + (a - (div[0] - 1) / 2) * w, y0 + (b - (div[1] - 1) / 2) * d, 0))
                    esc.append((w * r.uniform(.82, .97), d * r.uniform(.82, .97), h))
                    idx.append(r.integers(0, 4))
    pos, esc, idx = np.array(pos), np.array(esc), np.array(idx)
    Instancias(c, prot, pos, esc=esc, idx=idx, nome='cidade')
    # janelas soltas e balizadores da cidade distante, como discos de lente; dois terços se apagam ao longo da vinheta
    lg = np.random.default_rng(71)
    alvo_ = lg.choice(np.flatnonzero(pos[:, 1] > 2.2), 1500)
    ux, uz = lg.uniform(-.46, .46, 1500), lg.uniform(.35, .97, 1500)
    jan = np.stack([pos[alvo_, 0] + ux * esc[alvo_, 0], pos[alvo_, 1] - esc[alvo_, 1] / 2 - .004, uz * esc[alvo_, 2]], -1)
    tons = np.array([q[1] for q in QUENTE])[lg.choice(5, 1500, p=[.34, .30, .20, .10, .06])]
    NEVOA = (7.35, 9.5, 'LINEAR')
    c.luzes_ao_longe(jan, tons, 15 * lg.lognormal(0, .7, 1500), .0137, (.10, .40), apaga=np.where(lg.random(1500) < .64, lg.uniform(.4, 4.4, 1500), -1), nevoa=NEVOA[:2])
    # caixas d'água, casas de máquinas e luzes de topo
    q = r.random(len(pos)) < .62
    cin = mt.simples('laje', (.060, .056, .052, 1), .8)
    Instancias(c, [caixa(c, (1, 1, 1), cin, 0), torno(c, [(0, 1), (.5, 1), (.5, 0)], mt.simples('dagua', (.030, .080, .105, 1), .5), 16, suaviza=0)],
               pos[q] + np.c_[esc[q, :2] * r.uniform(-.25, .25, (q.sum(), 2)), esc[q, 2] - .002], esc=np.stack([r.uniform(.03, .10, q.sum()), r.uniform(.03, .08, q.sum()), r.uniform(.02, .055, q.sum())], -1), idx=r.integers(0, 2, q.sum()), nome='topos')
    alto = np.argsort(-esc[:, 2])[:44]
    verm = mt.brilho('balizador', (1, .10, .04), 14)
    verm.cycles.emission_sampling = 'NONE'
    Instancias(c, [esfera(c, .012, verm, seg=8)], pos[alto] + np.c_[np.zeros((44, 2)), esc[alto, 2] + .02], nome='balizas')
    # chão molhado
    asf, n, p = mt.novo('asfalto', True)
    v = n.coord()
    poca = n.faixa(n.tex('medio', v, .16), .44, .60)
    n.poe(p.inputs['Base Color'], n.mistura(poca, (.020, .021, .023, 1), (.008, .010, .012, 1)))
    n.poe(p.inputs['Roughness'], n.misturaf(poca, .42, .06))
    n.poe(p.inputs['Normal'], n.relevo(n.tex('grao', v, .9), .10, .004))
    plano(c, 90, asf, centro=(0, 20))
    # postes: pontos de luz ao longo das ruas
    P = [(x, y, .105) for y in (-.86, -1.66) for x in np.arange(-9, 9, .30)]
    P += [(i * PX + PX / 2 + s * .055, y, .085) for i in range(-9, 9) for y in np.arange(-6.5, 14, .38) for s in (-1, 1) if not (abs(i * PX + PX / 2) < 2.1 and -1.75 < y < .75)]
    P = np.array(P)
    P = P[np.abs(P[:, 0]) < 2.6 + .72 * (P[:, 1] + 8.4)]
    luzp = mt.brilho('poste', (1, .58, .24), 16)
    luzp.cycles.emission_sampling = 'NONE'
    Instancias(c, [esfera(c, .0085, luzp, seg=8)], P, nome='postes')
    c.area((0, -1.26, .55), (0, -1.26, 0), 11, 15, (1, .56, .24), .5)
    # carros
    far, lan = mt.brilho('farol', (1, .90, .72), 26), mt.brilho('lanterna', (1, .07, .03), 13)
    far.cycles.emission_sampling = lan.cycles.emission_sampling = 'NONE'
    pc = []
    for m in (far, lan):
        a, b = (esfera(c, .0075, m, (0, y, 0), 8) for y in (-.014, .014))
        bpy.context.view_layer.update()
        pc.append(juntar(c, [a, b], 'carro'))
    NC = 120
    via = r.integers(0, 4, NC)
    s0, vel = r.uniform(-9, 9, NC), r.uniform(.75, 1.35, NC)
    cruz = r.integers(-6, 7, NC) * PX + PX / 2
    tras = r.random(NC) < .55

    def anda(t):
        d = (s0 + vel * t + 9) % 18 - 9
        av = via < 3
        dir_ = np.where(via % 2 == 0, 1, -1)
        x = np.where(av, d * dir_, cruz + np.where(dir_ > 0, .035, -.035))
        y = np.where(av, np.where(dir_ > 0, -1.40, -1.12) + np.where(via == 2, .10, 0), d * dir_ + 3)
        y = np.where(~av & (y > -1.9) & (y < .9) & (np.abs(x) < 2.3), -50, y)
        rot = np.zeros((NC, 3))
        rot[:, 2] = np.where(av, 0, math.pi / 2)
        return np.stack([x, y, np.full(NC, .020)], -1), rot
    # na avenida, quem vai para a direita mostra o farol à direita; quem vem, a lanterna
    ic = np.where(via < 3, np.where(tras, 1, 0), np.where(via % 2 == 0, 1, 0))
    p0, r0 = anda(0)
    car = Instancias(c, pc, p0, r0, np.tile([2.6, 1, 1], (NC, 1)), ic, nome='carros')
    c.por_quadro.append(lambda t: car.poe(*anda(t)))
    # as letras são torres; o letreiro fica no embasamento
    torre = fachada(c, 'torre', (.30, .26, .22, 1), 17.0, 16.0, lambda t: mix(.04, .97, passo(t, 1.0, 3.0)), 5.2, (.17, .83, .17, .79), .45)
    lumi = mt.brilho('letreiro', (1, .60, .25), 5.5)
    em = next(q for q in lumi.node_tree.nodes if q.type == 'EMISSION')
    c.animar_valor(lumi.node_tree, f'nodes["{em.name}"].inputs[1].default_value', lambda t: 6.0 * (passo(t, 2.3, 2.42) * (.25 if 2.48 < t < 2.56 else 1)))
    t = Titulo(c, PROGRAMA, torre, mt.pedra('granito', (.075, .070, .066, 1), (.035, .034, .034, 1), 2.2, .30, .12), lumi, chanfro=.010, pos=(0, 0, 0))
    la = c.area((0, -.75, .30), (0, -.3, .18), 0, 3.0, (1, .55, .22), .3)
    c.animar_valor(la.data, 'energy', lambda t: 5 * passo(t, 2.3, 2.6))
    # luar
    lua = Centelha(c, .185, 42, (1, .84, .64), brilho=2.6)
    lua.animar(voo([(0, (3.9, 13.0, 1.7)), (1.3, (2.9, 7.0, 3.1)), (2.3, (1.4, 1.6, 2.55))], t.pouso(.185), 3.2, .5, .7, .16))
    lua.intensidade(lambda u: mix(7, 1, passo(u, .8, 3.0)) + lampejo(u, 3.2, 1.2))
    c.sol((.45, -.55, -.60), .55, 2, (.55, .74, 1))
    c.area((-4.2, -5.5, 3.6), (0, 0, .8), 62, 3.0, (.66, .80, 1))
    c.camera(cam, .07)
    c.calmos = [(3.8, 5.0)]
    c.usa_neblina = NEVOA
    c.ciclos = dict(max_bounces=4)
    c.pos.update(bloom=.10, risco=.02, exposicao=.30, vinheta=.36, neblina=((.034, .052, .080), .90, .13))
    return c
