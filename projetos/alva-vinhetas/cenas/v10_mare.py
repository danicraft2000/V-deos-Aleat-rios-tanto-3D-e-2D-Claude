"""10 · MARÉ: a marca flutua no mar aberto e a centelha salta de dentro da água."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'MARÉ'


def agua_no_ar():
    """Gota em movimento: um risco meio transparente, tanto mais ralo quanto mais longo, aceso pelo sol que vem de trás."""
    m = bpy.data.materials.new('respingo')
    n = mt.Nos(m.node_tree)
    m.node_tree.nodes.clear()
    opaco, luz = n.atributo('opaco'), n.atributo('luz')
    gota = n('MixShader', Fac=.55)
    n.liga(n('BsdfGlass', Roughness=0.0, IOR=1.33), gota.inputs[1])
    n.liga(n('Emission', Color=(1, .66, .42, 1), Strength=luz), gota.inputs[2])
    mx = n('MixShader', Fac=opaco)
    n.liga(n('BsdfTransparent'), mx.inputs[1])
    n.liga(gota, mx.inputs[2])
    n.liga(mx, n('OutputMaterial').inputs[0])
    return m


def montar():
    c = Cena(5.0, 10)

    def sol(im, x, y, z):
        d = np.degrees(np.arccos(np.clip(-x * .30 + y * .952 + z * .035, -1, 1)))
        g = np.exp(-d / 4.5)[..., None] * np.array((8, 3.5, 1.2), np.float32) + np.exp(-d / 11)[..., None] * np.array((.95, .34, .13), np.float32)
        return im + g * (z > -.015)[..., None]
    c.mundo_degrade([(-1, (.003, .014, .020)), (-.01, (.12, .13, .14)), (.02, (.46, .27, .20)), (.08, (.21, .225, .255)), (.22, (.070, .145, .195)), (.5, (.022, .075, .115)), (1, (.010, .038, .065))], .95,
                    nuvens=.80, cor_nuvem=(1.05, .46, .30), pintar=sol, larg=2048)
    mar, n, p = mt.novo('mar', True)
    v = n.coord()
    T = n('Value')
    c.animar_valor(mar.node_tree, f'nodes["{T.name}"].outputs[0].default_value', lambda t: t)
    d1 = n('CombineXYZ', X=n.conta('MULTIPLY', T, .13), Y=n.conta('MULTIPLY', T, .07))
    d2 = n('CombineXYZ', X=n.conta('MULTIPLY', T, -.09), Y=n.conta('MULTIPLY', T, .12))
    a = n.tex('medio', n.vconta('ADD', v, d1), .33)
    b = n.tex('medio', n.vconta('ADD', n.mapa(v, (1, 1, 1), rot=(0, 0, 1.1)), d2), .62)
    n.poe(p.inputs['Base Color'], (.0040, .042, .052, 1))
    # ao longe, a ondulação miúda é menor que o desfoque: ela sai do relevo e vira brilho mais espalhado
    lonj = n.faixa(n('CameraData').outputs['View Z Depth'], 6.5, 15)
    n.poe(p.inputs['Roughness'], n.misturaf(lonj, .055, .24))
    p.inputs['IOR'].default_value = 1.33
    # o salto deixa ondas em anel, que se abrem e somem
    longe = n.vconta('DISTANCE', n.vconta('MULTIPLY', n('NewGeometry').outputs['Position'], (1, 1, 0)), (2.9, 1.6, 0))
    ha = n.conta('MAXIMUM', n.conta('SUBTRACT', T, 1.04), 0.0)
    frente = n.conta('SUBTRACT', longe, n.conta('ADD', .20, n.conta('MULTIPLY', ha, 1.0)))
    anel = n.conta('MULTIPLY', n.conta('EXPONENT', n.conta('MULTIPLY', n.conta('POWER', n.conta('DIVIDE', frente, .30), 2.0), -1.0)), n.conta('MULTIPLY', n.faixa(ha, .0, .12), n.faixa(ha, 1.5, .25)))
    anel = n.conta('MULTIPLY', anel, n.conta('SINE', n.conta('MULTIPLY', frente, 34.0)))
    n.poe(p.inputs['Normal'], n.relevo(n.conta('ADD', n.conta('ADD', a, n.conta('MULTIPLY', b, .6)), n.conta('MULTIPLY', anel, .9)), n.misturaf(lonj, .55, .06), .10))
    # antes do salto, a luz já aparece por baixo da superfície
    acende = n('Value')
    c.animar_valor(mar.node_tree, f'nodes["{acende.name}"].outputs[0].default_value', lambda t: 2.6 * passo(t, .08, .92) * (1 - passo(t, 1.02, 1.5)))
    brasa = n.conta('EXPONENT', n.conta('MULTIPLY', n.conta('POWER', n.conta('DIVIDE', longe, .42), 1.6), -1.0))
    n.poe(p.inputs['Emission Color'], (1, .50, .17, 1))
    n.poe(p.inputs['Emission Strength'], n.conta('MULTIPLY', n.conta('MULTIPLY', brasa, acende), n.conta('ADD', .45, b)))
    bpy.ops.mesh.primitive_plane_add()
    o = bpy.context.object
    o.name = 'mar'
    o.data.materials.append(mar)
    m = o.modifiers.new('oc', 'OCEAN')
    m.geometry_mode, m.repeat_x, m.repeat_y = 'GENERATE', 5, 6
    m.resolution = m.viewport_resolution = 11
    m.spatial_size, m.size = 13, 1.0
    m.wind_velocity, m.wave_scale, m.choppiness, m.wave_scale_min, m.damping = 5.5, .16, 1.15, .03, .3
    m.random_seed = 4
    gravar(o, 'modifiers["oc"].time', [2 + .85 * t for t in c.tempos()])
    o.location = (-32.5, -10, 0)
    # nácar: camada fina que muda de cor com o ângulo, sobre um fundo claro
    nac, n, p = mt.novo('nacar')
    v = n.coord()
    g = n.tex('medio', n.mapa(v, (1, 1, 2.2)), .30)
    veio = n.conta('FRACT', n.conta('ADD', n.conta('ADD', n.conta('MULTIPLY', n.tex('liso', n.mapa(v, (.8, 1, 1.35), rot=(0, .5, 0)), .26), 4.6), n.conta('MULTIPLY', g, .55)), n.conta('MULTIPLY', n('LayerWeight', Blend=.5).outputs['Facing'], 1.6)))
    n.poe(p.inputs['Base Color'], n.rampa(veio, [(0, (.94, .86, .76)), (.20, (.95, .72, .68)), (.42, (.72, .88, .78)), (.64, (.66, .80, .94)), (.84, (.88, .76, .90)), (1, (.94, .86, .76))]))
    p.inputs['Metallic'].default_value = .55
    n.poe(p.inputs['Roughness'], n.conta('ADD', .13, n.conta('MULTIPLY', g, .16)))
    n.poe(p.inputs['Thin Film Thickness'], n.conta('ADD', 230, n.conta('MULTIPLY', g, 190)))
    p.inputs['Thin Film IOR'].default_value = 1.42
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .8, .04
    n.poe(p.inputs['Normal'], n.relevo(g, .09, .03))
    casco = mt.esmalte('casco', (.010, .055, .068, 1), .18)
    t = Titulo(c, PROGRAMA, nac, casco, mt.esmalte('marfim', (.84, .76, .62, 1), .22), chanfro=.034)
    boia = lambda t: (.022 * math.sin(1.9 * t + .4) + .010 * math.sin(3.7 * t), math.radians(1.3) * math.sin(1.5 * t), math.radians(.9) * math.sin(1.75 * t + 1))
    Z0 = .025
    fundo = mt.esmalte('fundo', (.13, .022, .015, 1), .36)
    caixa(c, (t.largura + .126, .466, .36), fundo, .012, 2, (0, 0, -.335)).parent = t.raiz      # abaixo da linha d'água, tinta de fundo de navio
    c.animar(t.raiz, lambda u: dict(loc=(0, 0, Z0 + boia(u)[0]), rot=(boia(u)[1], boia(u)[2], 0)))
    r = .185
    q = Vector((t._xv + FB.vale_do_v(r).x, 0, t.alt_base + FB.vale_do_v(r).y))

    def no_v(u):
        z, rx, ry = boia(u)
        return Matrix.Translation((0, 0, Z0 + z)) @ Euler((rx, ry, 0)).to_matrix().to_4x4() @ q
    TS, TP = .95, 2.75
    ini = Vector((2.9, 1.6, -.45))

    def salta(u):
        if u < TS:
            return ini + Vector((0, 0, .10 * u))
        if u < TP:
            k = (u - TS) / (TP - TS)
            fim = no_v(TP)
            p_ = ini.lerp(fim, k)
            p_.z += 2.05 * 4 * k * (1 - k)
            return p_
        w = u - TP
        h = .26 * 4 * (w / .3) * (1 - w / .3) if w < .3 else (.07 * 4 * ((w - .3) / .16) * (1 - (w - .3) / .16) if w < .46 else 0)
        return no_v(u) + Vector((0, 0, h))
    s = Centelha(c, r, 44)
    s.animar(salta)
    s.intensidade(lambda t: mix(.4, 1.1, passo(t, .5, 1.2)) + lampejo(t, TP, 1.4))
    # respingo: a água sobe em fios que se rompem em gotas, finas na base e maiores na ponta
    rg = c.rng
    F, N = 120, 9500
    sobe = np.arange(F) < 44                                        # estes acompanham a centelha; os outros abrem em coroa
    fa = rg.uniform(0, 2 * np.pi, F)
    fl = np.where(sobe, rg.uniform(.04, .42, F), rg.uniform(.60, 1.45, F))
    fz = np.where(sobe, rg.uniform(2.4, 4.9, F), rg.uniform(1.5, 3.1, F))
    i = rg.integers(0, F, N)
    s_ = rg.beta(2.0, 1.25, N)                                      # lugar no fio: 0 na base, 1 na ponta
    s_[:3 * F], i[:3 * F] = rg.uniform(.93, 1.0, 3 * F), np.tile(np.arange(F), 3)
    an = fa[i] + rg.normal(0, .08, N)
    lado = fl[i] * s_ + np.abs(rg.normal(0, .06, N))
    vz = fz[i] * (.22 + .78 * s_) + rg.normal(0, .12, N)
    tam = np.minimum((rg.exponential(.0012, N) + .0007) * (.7 + .9 * s_ ** 3), .007)
    tam[:3 * F] = rg.uniform(.003, .0085, 3 * F)
    t0 = TS + .09 + (1 - s_) * .08 + rg.uniform(0, .03, N)
    arr = np.clip(.0022 / tam, .10, 2.6)                            # o ar segura a gota miúda, a grande segue
    sai = Vector((2.74, 1.46, 0))
    vx, vy = np.cos(an) * lado - .30 * s_, np.sin(an) * lado
    ini_r = np.where(sobe[i], .11, .19)
    ins = Instancias(c, [esfera(c, 1, agua_no_ar(), seg=10, nome='gota')], np.zeros((N, 3)), np.zeros((N, 3)), np.ones((N, 3)),
                     extras=dict(opaco=np.ones(N), luz=rg.lognormal(-.35, .95, N) * np.clip(.004 / tam, .35, 1.3)))
    ins.obj.visible_shadow = False

    def esguicho(t):
        u = np.clip(t - t0, 0, None)
        e = np.exp(-arr * u)
        anda = (1 - e) / arr
        z = .02 + vz * anda - 8.8 * (u - anda) / arr
        w = vz * e - 8.8 * anda
        hx, hy = vx * e, vy * e
        risco = np.sqrt(hx ** 2 + hy ** 2 + w ** 2) / 96            # meio caminho andado com o obturador aberto
        rot = np.stack([np.arccos(np.clip(w / (96 * risco + 1e-6), -1, 1)), np.zeros(N), np.arctan2(hx, -hy)], -1)
        x = sai.x + np.cos(an) * ini_r + vx * anda
        y = sai.y + np.sin(an) * ini_r + vy * anda
        ins.poe(np.stack([x, y, np.where((t > t0) & (z > -.05), z, -5)], -1), rot, np.stack([tam, tam, tam + risco], -1), opaco=tam / (tam + .55 * risco))
    c.por_quadro.append(esguicho)
    c.area((-4.8, -5.6, 2.6), (0, 0, .7), 470, 3.2, (1, .76, .54))
    c.area((4.6, -4.4, 2.6), (0, 0, .7), 130, 2.4, (.50, .78, 1))

    def cam(t):
        k = passo(t, .6, 3.0)
        b = .035 * math.sin(1.7 * t + 1)
        return dict(pos=caminho([(0, (.9, -3.4, .42)), (1.0, (.8, -3.9, .50)), (3.0, (.0, -6.9, .98)), (5, (0, -6.5, .94))], t) + Vector((0, 0, b)),
                    alvo=vmix((2.0, 1.4, .42), (0, 0, .85), k), foco=vmix((2.6, 1.5, .2), (0, -.2, .8), k), lente=mix(42, 44, k), f=mix(4.5, 7.0, k),
                    giro=mix(-2.5, 0, k) + .7 * math.sin(1.3 * t))
    c.camera(cam, .16)
    c.calmos = [(0, .7), (3.25, 5.0)]
    c.pos.update(bloom=.085, risco=.035, exposicao=.0)
    return c
