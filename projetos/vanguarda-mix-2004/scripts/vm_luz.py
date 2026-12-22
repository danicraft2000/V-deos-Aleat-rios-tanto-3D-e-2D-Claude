"""Luz: ambiente refletido animado (recuperado do video), flash estroboscopico com halo e pos-producao no compositor."""
import bpy, json, math, os
from vm_materiais import no, mat, mapa_animado, novo, imagem, RAIZ, _driver
from vm_animacao import fcurvas, vazio

CURVA = .70          # daqui para cima o branco do cromado sobe devagar ate 1, para as janelas nao virarem um chapado branco
CONTRASTE, CLARO, OMBRO, BASE, JANELAS, LIMITE = 1.25, 1.8, 1.15, .035, .40, 1.3          # cromado: contraste, claridade, quanto segura o branco, luz minima nos pretos, forca das janelas e a partir de que valor o estudio conta como janela


def mundo(logo, cromado=1.):
    """so os reflexos enxergam o ambiente; a camera ve preto.
    Duas camadas: 1) reflexo HISTORICO recuperado do video (um mapa por quadro); 2) CROMADO pedido pelo cliente: mais claro e contrastado, com sala e janelas refletidas.
    LOGO["cromado"] mistura as duas: 0 = igual ao original de 2004, 1 = cromado completo."""
    w = bpy.data.worlds.new('AMBIENTE_RECUPERADO'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); t = mapa_animado(nt, 'ambiente_prata', 'ambiente_prata', -1300, 0, 'Ambiente por quadro (historico)')
    logo['cromado'] = float(cromado); logo.id_properties_ui('cromado').update(min=0., max=1., description='0 = reflexo historico de 2004; 1 = cromado claro com janelas'); vm = lambda op, x, y, a, b=None, c=None, nome=None: _vet(nt, op, x, y, a, b, *((None, c) if isinstance(c, str) else (c, nome)))
    es = no(nt, 'ShaderNodeTexEnvironment', -1300, -400, 'Estudio (troque por qualquer HDRI)'); es.image = imagem(os.path.join(RAIZ, 'texturas', 'estudio_cromado.exr'), 'linear'); es.interpolation = 'Linear'
    ga = no(nt, 'ShaderNodeGamma', -1000, -100, 'Contraste do cromado'); ga.inputs[1].default_value = CONTRASTE; nt.links.new(t.outputs[0], ga.inputs[0]); g = CLARO * .2 ** (1 - CONTRASTE)
    tom = vm('DIVIDE', -650, -100, vm('MULTIPLY', -800, -50, ga.outputs[0], (g * .985, g * .995, g * 1.015), 'Claridade do cromado'), vm('MULTIPLY_ADD', -800, -200, ga.outputs[0], (OMBRO,) * 3, (1.,) * 3, nome='Segura o branco')); sala = vm('MINIMUM', -1000, -350, es.outputs[0], (LIMITE,) * 3, 'Sala (multiplica)'); jan = vm('MULTIPLY', -600, -500, vm('MAXIMUM', -800, -500, vm('SUBTRACT', -1000, -550, es.outputs[0], (LIMITE,) * 3), (0,) * 3), (JANELAS,) * 3, 'Janelas (soma)')
    cr = vm('ADD', -300, -250, vm('MULTIPLY', -500, -200, vm('ADD', -600, -200, tom, (BASE,) * 3, 'Clareia os pretos'), sala), jan, 'Cromado'); so = vm('MAXIMUM', -300, -420, vm('SUBTRACT', -420, -420, cr, (CURVA,) * 3, 'Acima da curva'), (0,) * 3); f = 1 - CURVA; cr = vm('ADD', -200, -250, vm('MINIMUM', -300, -330, cr, (CURVA,) * 3), vm('DIVIDE', -200, -420, vm('MULTIPLY', -250, -480, so, (f,) * 3), vm('ADD', -250, -540, so, (f,) * 3)), 'Cromado com curva suave'); hi = vm('MULTIPLY', -500, 50, t.outputs[0], (.99, 1., 1.01), 'Historico'); mi = no(nt, 'ShaderNodeMixRGB', -100, 0, 'CROMADO x HISTORICO'); nt.links.new(hi, mi.inputs[1]); nt.links.new(cr, mi.inputs[2]); _driver(mi.inputs[0], 'default_value', logo, 'cromado', 'v')
    b = no(nt, 'ShaderNodeBackground', 100, 0, 'Reflexo'); nt.links.new(mi.outputs[0], b.inputs[0]); p = no(nt, 'ShaderNodeBackground', 100, -200, 'Fundo (camera)'); p.inputs[0].default_value = (0, 0, 0, 1); p.inputs[1].default_value = 1
    lp = no(nt, 'ShaderNodeLightPath', 0, 350); mx = no(nt, 'ShaderNodeMixShader', 350, 0); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(p.outputs[0], mx.inputs[2]); o = no(nt, 'ShaderNodeOutputWorld', 550, 0); nt.links.new(mx.outputs[0], o.inputs[0]); w.cycles.sampling_method = 'NONE'; w.cycles_visibility.diffuse = False; return w      # o ambiente so existe nos reflexos


def _vet(nt, op, x, y, a, b=None, c=None, nome=None):
    n = no(nt, 'ShaderNodeVectorMath', x, y, nome, operation=op)
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, tuple): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _chave(ob, caminho, quadro, interp, indice=-1):
    ob.keyframe_insert(caminho, index=indice, frame=quadro)
    for fc in fcurvas(ob):
        if fc.data_path == caminho:
            for k in fc.keyframe_points:
                if abs(k.co[0] - quadro) < 1e-6: k.interpolation = interp


def flash(logo, cam, arq, potencia=5.3):
    """luz pontual que dispara 19 vezes no meio das letras. Tudo e controlado por FLASH: posicao + propriedade 'intensidade' (0..1)"""
    D = json.load(open(arq, encoding='utf-8')); lz = bpy.data.lights.new('FLASH', 'POINT'); lz.shadow_soft_size = .2; ob = bpy.data.objects.new('FLASH', lz); bpy.context.scene.collection.objects.link(ob); ob.parent = logo; ob.visible_camera = ob.visible_glossy = False
    ob['intensidade'] = 0.; ob.id_properties_ui('intensidade').update(min=0., max=1., description='Forca do disparo: controla a luz e o halo'); _chave(ob, '["intensidade"]', 1, 'CONSTANT')
    for d in D['disparos']:
        ob.location = d['pos_inicio']; _chave(ob, 'location', d['inicio'], 'LINEAR')
        if d['fim'] > d['inicio']: ob.location = d['pos_fim']; _chave(ob, 'location', d['fim'], 'CONSTANT')
        else: _chave(ob, 'location', d['inicio'], 'CONSTANT')
        for i, v in enumerate(d['intensidade']): ob['intensidade'] = v; _chave(ob, '["intensidade"]', d['inicio'] + i, 'LINEAR' if i < len(d['intensidade']) - 1 else 'CONSTANT')
        ob['intensidade'] = 0.; _chave(ob, '["intensidade"]', d['fim'] + 1, 'CONSTANT')
    _driver(lz, 'energy', ob, 'intensidade', 'v*%g' % potencia)
    for m in bpy.data.materials:
        if m.node_tree and 'Flash aceso' in m.node_tree.nodes: _driver(m.node_tree.nodes['Flash aceso'].outputs[0], 'default_value', ob, 'intensidade', '1.0 if v > 0 else 0.0')
    # halo: plano atras de todas as letras, sempre alinhado camera -> FLASH
    dist = 16.; s = D['raio_px'] / D['f_px'] * dist; mira = vazio('MIRA_HALO', cam, .1); c = mira.constraints.new('DAMPED_TRACK'); c.target = ob; c.track_axis = 'TRACK_NEGATIVE_Z'; h = 6.5 * s
    me = bpy.data.meshes.new('HALO'); me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)]); hl = bpy.data.objects.new('HALO', me); bpy.context.scene.collection.objects.link(hl); hl.parent = mira; hl.location = (0, 0, -dist)
    for a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow', 'visible_volume_scatter'): setattr(hl, a, False)
    m, nt = novo('HALO'); me.materials.append(m); tc = no(nt, 'ShaderNodeTexCoord', -900, 0); ln = no(nt, 'ShaderNodeVectorMath', -700, 0, operation='LENGTH'); nt.links.new(tc.outputs['Object'], ln.inputs[0]); r = mat(nt, 'DIVIDE', ln.outputs['Value'], s, -500, 0, 'Raio do halo'); e = mat(nt, 'EXPONENT', mat(nt, 'MULTIPLY', r, -1., -350, 0), None, -200, 0)
    iv = no(nt, 'ShaderNodeValue', -500, -200, 'Intensidade'); _driver(iv.outputs[0], 'default_value', ob, 'intensidade', 'v'); lum = mat(nt, 'POWER', mat(nt, 'MULTIPLY', e, iv.outputs[0], -50, 0), 2.2, 100, 0, 'Curva de video'); em = no(nt, 'ShaderNodeEmission', 300, 0); em.inputs[0].default_value = (.97, 1., .985, 1); nt.links.new(lum, em.inputs[1]); o = no(nt, 'ShaderNodeOutputMaterial', 500, 0); nt.links.new(em.outputs[0], o.inputs[0]); return ob, hl


def compositor(forca=.09, limiar=.85, fim=219):
    """brilho (bloom) discreto nos pontos claros + corte para preto nos quadros 220-221"""
    sc = bpy.context.scene
    if hasattr(sc, 'compositing_node_group') and not hasattr(sc, 'node_tree'):
        nt = bpy.data.node_groups.new('POS_PRODUCAO', 'CompositorNodeTree'); sc.compositing_node_group = nt; nt.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); saida = nt.nodes.new('NodeGroupOutput')
    else: sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear(); saida = nt.nodes.new('CompositorNodeComposite')
    saida.location = (900, 0); rl = nt.nodes.new('CompositorNodeRLayers'); rl.location = (-300, 0); g = nt.nodes.new('CompositorNodeGlare'); g.location = (50, 0); g.name = g.label = 'Brilho'
    if hasattr(g, 'glare_type'):
        try: g.glare_type = 'BLOOM'
        except TypeError: g.glare_type = 'FOG_GLOW'
        g.quality = 'HIGH'
    else: g.inputs['Type'].default_value = 'Bloom'; g.inputs['Quality'].default_value = 'High'
    for n, v in (('Threshold', limiar), ('Highlights Threshold', limiar), ('Strength', forca), ('Size', .35), ('Smoothness', .3)):
        if n in g.inputs: g.inputs[n].default_value = v
    ct = nt.nodes.new('CompositorNodeBrightContrast'); ct.location = (350, 0); nt.links.new(rl.outputs['Image'], g.inputs['Image']); nt.links.new(g.outputs[0], ct.inputs[0]); ex = nt.nodes.new('CompositorNodeExposure'); ex.location = (600, 0); ex.name = ex.label = 'Corte para preto'; nt.links.new(ct.outputs[0], ex.inputs[0]); nt.links.new(ex.outputs[0], saida.inputs[0])
    s = ex.inputs['Exposure']; s.default_value = 0.; s.keyframe_insert('default_value', frame=1); s.default_value = -30.; s.keyframe_insert('default_value', frame=fim + 1)
    for fc in fcurvas(nt):
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    return nt
