"""19 · BOAS FESTAS: as letras balançam penduradas na guirlanda e a centelha é a estrela da festa."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'BOAS FESTAS'
ALTO = 3.35                                              # altura de onde tudo pende
CHAO = .62                                               # base das letras


def ramo(c, r, agulha, galho, n=150):
    """Galho de pinheiro com ~150 agulhas."""
    vs, fs, mi = [], [], []
    L = .62
    eixo = lambda u: np.array([.05 * math.sin(2.2 * u), u * L, -.10 * u * u])

    def fio(a, b, ra, rb, m, lados=3):
        k = len(vs)
        d = (b - a) / np.linalg.norm(b - a)
        s = np.cross(d, [.3, .1, 1])
        s /= np.linalg.norm(s)
        t = np.cross(d, s)
        for q, w in ((a, ra), (b, rb)):
            vs.extend(q + (s * math.cos(j * 2 * math.pi / lados) + t * math.sin(j * 2 * math.pi / lados)) * w for j in range(lados))
        for j in range(lados):
            fs.append((k + j, k + (j + 1) % lados, k + lados + (j + 1) % lados, k + lados + j))
            mi.append(m)
    for i in range(8):
        fio(eixo(i / 8), eixo((i + 1) / 8), .011 * (1 - i / 10), .011 * (1 - (i + 1) / 10), 1, 5)
    for i in range(n):
        u = r.uniform(.04, 1) ** .9
        a = i * 2.39996
        ab = r.uniform(.62, 1.05) * (1 if u < .93 else .5)
        d = np.array([math.cos(a) * math.sin(ab), math.cos(ab), math.sin(a) * math.sin(ab)])
        q = eixo(u)
        fio(q, q + d * r.uniform(.115, .175) * (1 - .25 * u), .0040, .0010, 0)
    o = malha(c, vs, fs, None, 'ramo')
    o.data.materials.append(agulha)
    o.data.materials.append(galho)
    o.data.polygons.foreach_set('material_index', np.array(mi, np.int32))
    o.data.polygons.foreach_set('use_smooth', [True] * len(fs))
    return o


def bola(nome, cor_, rug=.07, onda=.02, malha_=.8):
    """Vidro soprado espelhado por dentro: metal colorido com verniz por cima."""
    m, n, p = mt.novo(nome)
    v = n.coord()
    n.poe(p.inputs['Base Color'], cor_)
    p.inputs['Metallic'].default_value = 1
    n.poe(p.inputs['Roughness'], n.conta('ADD', rug, n.conta('MULTIPLY', n.tex('medio', v, .7), .10)))
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = 1, .015
    n.poe(p.inputs['Normal'], n.relevo(n.tex('liso', v, malha_), .25, onda))
    return m


def montar():
    c = Cena(5.6, 19)
    c.mundo_hdri('interior', .16, 60, (1, .78, .56), fundo=(.006, .016, .020))
    r = np.random.default_rng(19)
    # agulhas com duas tonalidades
    ag, n, p = mt.novo('agulha')
    n.poe(p.inputs['Base Color'], n.mistura(n('ObjectInfo').outputs['Random'], (.030, .105, .050, 1), (.075, .160, .060, 1)))
    p.inputs['Roughness'].default_value = .42
    gal = mt.simples('galho', (.10, .055, .030, 1), .8)
    prot = [ramo(c, r, ag, gal) for _ in range(3)]
    curva = lambda x: 2.36 - .17 * math.cos(x * .95) + .05 * math.sin(2.3 * x)
    N = 330
    gx = r.uniform(-5.2, 5.2, N)
    gz = np.array([curva(x) for x in gx]) + r.normal(0, .055, N)
    gy = .05 + r.normal(0, .12, N)
    rot = np.zeros((N, 3))
    lado = np.where(r.random(N) < .5, 1, -1)
    rot[:, 2] = np.where(lado > 0, -math.pi / 2, math.pi / 2) + r.normal(0, .55, N)
    rot[:, 0] = r.normal(-.10, .42, N)
    rot[:, 1] = r.uniform(0, 6.28, N) * .15
    Instancias(c, prot, np.stack([gx, gy, gz], -1), rot, r.uniform(.72, 1.15, N), r.integers(0, 3, N), nome='guirlanda')
    # pisca-pisca enrolado na guirlanda: acende conforme a centelha passa
    lamp = bpy.data.materials.new('lampadinha')
    n = mt.Nos(lamp.node_tree)
    lamp.node_tree.nodes.clear()
    br = n.atributo('brilho').outputs['Fac']
    fc = n('LayerWeight', Blend=.3).outputs['Facing']
    a = n('AddShader')
    n.liga(n('Emission', Color=n.rampa(fc, [(0, (1, .82, .50)), (.7, (1, .52, .19)), (1, (.7, .22, .05))]), Strength=n.conta('MULTIPLY', br, 24.0)), a.inputs[0])
    n.liga(n('BsdfGlossy', Color=(.5, .45, .4, 1), Roughness=.05), a.inputs[1])
    n.liga(a, n('OutputMaterial').inputs[0])
    lamp.cycles.emission_sampling = 'NONE'
    NL = 74
    lx = np.linspace(-4.7, 4.7, NL) + r.normal(0, .03, NL)
    fio_ = [(x, -.10 - .10 * math.cos(9 * x), curva(x) - .02 + .13 * math.sin(9 * x)) for x in lx]
    tubo(c, fio_, .007, mt.simples('fio', (.012, .030, .018, 1), .6), lados=2, nome='fio')
    bulbo = torno(c, [(0, -.055), (.016, -.045), (.022, -.020), (.018, .004), (.011, .012), (.011, .034), (0, .036)], lamp, 14, nome='bulbo', suaviza=0, graus=180)
    luzes = Instancias(c, [bulbo], np.array(fio_) + (0, -.012, -.02), np.c_[r.normal(0, .5, NL), r.normal(0, .5, NL), np.zeros(NL)], extras=dict(brilho=np.zeros(NL)), nome='pisca')
    fase = r.uniform(0, 6.28, NL)

    def acende(t):
        lig = np.clip((t - .05 - (lx + 3.6) / 7.2 * 1.9) / .16, 0, 1)
        luzes.poe(brilho=lig * (.72 + .28 * np.sin(2.6 * t + fase)) + 1.3 * lig * np.exp(-np.clip(t - .05 - (lx + 3.6) / 7.2 * 1.9, 0, 9) / .25))
    c.por_quadro.append(acende)
    lg = c.area((0, -.35, 2.45), (0, -.1, 0), 0, 6.5, (1, .66, .34), .3)
    c.animar_valor(lg.data, 'energy', lambda t: 46 * passo(t, .1, 2.0))
    # letras penduradas
    verm = bola('vermelho_v', (.84, .050, .030, 1), .06, .085, .17)
    lat = mt.latao(.17)
    corda = mt.simples('corda', (.60, .42, .20, 1), .7)
    xs, L = FB.dispor(NOME)
    _, letras, _ = texto3d(c, FB, NOME, verm, 1.0, .26, .030)
    pend = {'A': [.60], 'L': [.125], 'V': [.215, .86]}
    W = 2 * math.pi * .56
    pivos = []

    def balanco(i, t, forca=1.0):
        u = t + .55
        return (forca * .20 * math.exp(-.62 * u) * math.cos(W * u + i * 1.15), 0, forca * .16 * math.exp(-.55 * u) * math.sin(W * .72 * u + i * 2.1))
    for i, (ch, xi, o) in enumerate(zip(NOME, xs, letras)):
        x0, x1 = FB.caixa(ch)[:2]
        ganchos = [xi - L / 2 + g for g in pend[ch]]
        xc = sum(ganchos) / len(ganchos)
        pv = c.vazio(f'pivo{i}')
        pv.location = (xc, 0, ALTO)
        mx = xi + (x0 + x1) / 2 - L / 2
        o.parent, o.location = pv, (mx - xc, 0, CHAO - ALTO)
        for g in ganchos:
            for q in (tubo(c, [(g - xc, 0, CHAO + 1.0 - ALTO + .035), (g - xc, 0, 0)], .0085, corda, lados=3),
                      torno(c, [(.016, 0), (.030, .004), (.030, .018), (.014, .024), (.014, .050), (0, .052)], lat, 24, (g - xc, 0, CHAO + 1.0 - ALTO - .004), 'gancho', suaviza=1)):
                q.parent = pv
        c.animar(pv, (lambda i: lambda t: dict(rot=balanco(i, t)))(i))
        pivos.append((xc, i))
    # tabuleta de madeira com o nome do programa
    pt = c.vazio('pivo_tabuleta')
    pt.location = (0, .24, ALTO)
    tb = caixa(c, (L + .10, .075, .40), mt.madeira('tabuleta', (.50, .29, .135, 1), (.19, .085, .035, 1), 1.1, .5, .12), .016, 3, (0, 0, .10 - ALTO))
    tb.parent = pt
    rn, _, _ = texto3d(c, FD, PROGRAMA, lat, .215, .045, .008, largura=L * .90, seg=2)
    rn.parent, rn.location = pt, (0, -.055, .10 + .0925 - ALTO)
    for x in (-L / 2 + .02, L / 2 - .02):
        tubo(c, [(x, .045, .50 - ALTO), (x, .045, 0)], .0085, corda, lados=3).parent = pt
    c.animar(pt, lambda t: dict(rot=(balanco(2.6, t, .55)[0], 0, balanco(1.3, t, .35)[2])))
    # bolas de vidro
    tons = [bola('coral_v', (.90, .16, .07, 1)), bola('petroleo_v', (.030, .22, .27, 1)), bola('ambar_v', (1.0, .52, .12, 1)), bola('marfim_v', (.93, .80, .62, 1), .16)]
    for k, (x, y, z, ra, tm) in enumerate(((-2.35, -1.15, 1.55, .30, 1), (-2.02, .35, 1.86, .19, 0), (-1.30, .42, 2.00, .14, 3), (-.42, .45, 1.98, .13, 2), (.55, .50, 2.00, .14, 1), (1.42, .45, 1.97, .15, 0),
                                           (2.06, .20, 1.72, .22, 2), (2.62, -.95, 1.36, .27, 0), (2.42, .5, 2.05, .15, 3), (-2.75, .5, 1.45, .20, 2), (3.0, .8, 1.75, .2, 1), (-1.75, -2.6, 2.22, .21, 0))):
        pv = c.vazio('pivo_bola')
        topo = curva(x) + .1 if y > -1 else ALTO
        pv.location = (x, y, topo)
        for q in (esfera(c, ra, tons[tm], (0, 0, z - topo), 64), torno(c, [(ra * .30, 0), (ra * .32, ra * .10), (ra * .26, ra * .30), (0, ra * .32)], lat, 32, (0, 0, z - topo + ra * .93), 'tampa', suaviza=1),
                  tubo(c, [(0, 0, z - topo + ra * 1.2), (0, 0, 0)], .006, corda, lados=2)):
            q.parent = pv
        c.animar(pv, (lambda k: lambda t: dict(rot=(.05 * math.exp(-.3 * t) * math.sin(3.3 * t + k * 1.7), .035 * math.sin(2.7 * t + k), .3 * math.sin(.8 * t + k))))(k))
    # fundo: luzinhas longe, viram bolas de luz na lente
    NB = 210
    b = [mt.brilho(f'fundo{i}', cc, f) for i, (cc, f) in enumerate((((1, .60, .26), 20), ((1, .80, .55), 16), ((1, .22, .10), 15), ((.35, .75, .85), 9)))]
    for m in b:
        m.cycles.emission_sampling = 'NONE'
    lf = np.stack([r.uniform(-7.5, 7.5, NB), r.uniform(4.0, 9.5, NB), r.uniform(-1.4, 4.0, NB)], -1)
    tom, tam = r.choice(4, NB, p=[.52, .24, .15, .09]), r.uniform(.7, 1.2, NB)
    ins = Instancias(c, [esfera(c, .020, m, seg=8) for m in b], lf, idx=tom, esc=tam, nome='bokeh')
    ins.obj.visible_camera = False                       # nos reflexos são esferas; na lente, discos feitos no acabamento
    c.luzes_ao_longe(lf, np.array([(1, .60, .26), (1, .80, .55), (1, .22, .10), (.35, .75, .85)])[tom], np.array([20, 16, 15, 9])[tom] * .95 * r.lognormal(0, .55, NB), .020 * tam, (.05, .95))
    c.usa_neblina = (8, 4, 'LINEAR')
    # o que as letras espelham fica atrás da câmera: uma sala acesa, em faixas macias, e outras luzinhas
    sala = bpy.data.materials.new('sala')
    n = mt.Nos(sala.node_tree)
    sala.node_tree.nodes.clear()
    uv = n('SeparateXYZ', Vector=n.coord('UV'))
    faixas = n.conta('ADD', .60, n.conta('MULTIPLY', n.conta('SINE', n.conta('MULTIPLY', uv.outputs[0], 41.0)), .40))
    n.liga(n('Emission', Color=n.rampa(uv.outputs[1], [(0, (.30, .10, .04)), (.45, (1, .50, .24)), (.75, (1, .80, .58))]), Strength=n.conta('MULTIPLY', faixas, n.faixa(uv.outputs[1], .16, .74, .05, 2.3))), n('OutputMaterial').inputs[0])
    sala.cycles.emission_sampling = 'NONE'
    q = placa(c, 16, 6, sala, (0, -13.0, 1.6))
    q.visible_diffuse = False
    NF = 110
    fy = Instancias(c, [esfera(c, .075, m, seg=8) for m in b], np.stack([r.uniform(-7, 7, NF), r.uniform(-12.5, -10.0, NF), r.uniform(-1.5, 4.5, NF)], -1), idx=r.choice(4, NF, p=[.55, .27, .10, .08]), esc=r.uniform(.7, 1.3, NF), nome='reflexo')
    fy.obj.visible_diffuse = False
    placa(c, 40, 20, mt.simples('noite', (.010, .030, .038, 1), .9), (0, 11, 2))
    c.area((-3.6, -5.2, 3.0), (0, 0, .9), 150, 2.8, (1, .84, .66))
    c.area((4.4, -2.2, 1.4), (0, 0, .9), 62, 1.6, LUZ_FRIA)
    # a centelha acende as luzes e pousa no V, que ainda balança
    ra = .185
    q = FB.vale_do_v(ra)
    xv, iv = next(p_ for p_ in pivos if p_[1] == NOME.index('V'))
    rel = Vector((xs[NOME.index('V')] - L / 2 + q.x - xv, 0, CHAO + q.y - ALTO))
    no_v = lambda t: Vector((xv, 0, ALTO)) + Euler(balanco(iv, t)).to_matrix() @ rel
    TP = 3.15

    def voa(t):
        alto = no_v(TP - .2) + Vector((0, 0, .45))
        if t < TP - .2:
            return caminho([(0, (-3.7, -.55, 1.95)), (.55, (-2.3, -.60, 2.12)), (1.25, (-.4, -.62, 1.98)), (1.95, (1.75, -.62, 2.10)), (2.5, (1.55, -.75, 2.2)), (TP - .2, tuple(alto))], t)
        if t < TP:
            return alto.lerp(no_v(TP), ((t - TP + .2) / .2) ** 2)
        u = t - TP
        return no_v(t) + Vector((0, 0, .12 * 4 * (u / .26) * (1 - u / .26) if u < .26 else 0))
    s = Centelha(c, ra, 34)
    s.animar(voa)
    s.intensidade(lambda t: 1 + lampejo(t, TP, 1.7))

    def cam(t):
        k = passo(t, .65, 3.2)
        return dict(pos=caminho([(0, (-2.75, -2.75, 1.98)), (.9, (-2.05, -2.9, 1.92)), (3.2, (0, -7.55, 1.22)), (5.6, (0, -6.95, 1.18))], t),
                    alvo=vmix(caminho([(0, (-2.25, .0, 1.86)), (1.6, (-.9, 0, 1.75))], t), (0, 0, 1.13), k), foco=vmix((-2.02, .18, 1.86), (0, -.15, 1.1), passo(t, .9, 3.0)),
                    lente=mix(58, 45, k), f=mix(7.0, 3.0, k), giro=mix(-5, 0, k))
    c.camera(cam, .11)
    c.calmos = [(3.8, 5.6)]
    c.ciclos = dict(max_bounces=4)
    c.pos.update(bloom=.095, risco=.03, exposicao=.05)
    return c
