"""Materiais da vinheta, medidos no video original.

METAL (faces) e METAL_CHANFRO: metal polido (Principled BSDF, metalico 1) refletindo o estudio. O estudio foi
    recuperado do original e gravado em texturas/reflexo_*.exr: dois paineis de luz planos (perto e longe) e um
    ambiente no infinito, para a frente e para o verso. O reflexo e calculado com a posicao real de cada ponto
    (paralaxe correta), por isso corre pelas letras quando a camera anda. Funciona igual no Eevee e no Cycles.
LATERAL: plastico translucido e brilhante, com o arco-iris medido por altura.
RAIOS_FONTE e OURO_FONTE: usados so nas camadas que alimentam os raios no compositor, nunca aparecem direto.

Propriedades animaveis em cada letra (painel Object > Custom Properties):
    opacidade 0..1   ouro 0..1 (prata -> ouro)   quente 0..1 (metal -> branco incandescente)
"""
import bpy, json, math, os
from ve_nos import Nos, grupo, material

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OURO = (1.0, .655, .245, 1)                 # refletancia medida no ultimo A (linear)


def _imagem(arq, cor='Linear Rec.709'):
    im = bpy.data.images.get(arq) or bpy.data.images.load(os.path.join(RAIZ, 'texturas', arq), check_existing=True); im.name = arq; im.colorspace_settings.name = cor
    if not im.packed_file: im.pack()
    return im


def reflexo(nome, dados):
    """grupo que devolve a cor refletida pelo estudio 'nome' (linear; nas laterais, na escala de video)"""
    g = grupo('Reflexo ' + nome.replace('_', ' ')); N = Nos(g); sg = 1. if ('verso' in nome or 'lateral' in nome) else -1.; ge = N.no('ShaderNodeNewGeometry'); P, I, nn = ge.outputs['Position'], ge.outputs['Incoming'], ge.outputs['Normal']
    if dados.get('angulo'):   # chanfro plano: direcao no plano da letra + angulo medido no original
        a = math.radians(dados['angulo']); h = N.vet('NORMALIZE', N.vet('MULTIPLY', nn, (1, 0, 1))); nn = N.vet('ADD', N.vet('SCALE', h, math.sin(a)), (0, sg * math.cos(a), 0))
    elif dados.get('normal') != 'geometria': nn = (0, sg, 0)
    R = N.vet('REFLECT', N.vet('SCALE', I, -1.), nn, nome='raio refletido'); p, r = N.separa(P), N.separa(R); soma = None
    for m in dados['mapas']:
        if 'y' in m:
            x0, x1, z0, z1 = m['limites']; t = N.mat('DIVIDE', N.mat('SUBTRACT', m['y'], p[1]), r[1]); u = N.mat('MULTIPLY_ADD', N.mat('MULTIPLY_ADD', t, r[0], p[0]), 1 / (x1 - x0), -x0 / (x1 - x0)); v = N.mat('MULTIPLY_ADD', N.mat('MULTIPLY_ADD', t, r[2], p[2]), 1 / (z1 - z0), -z0 / (z1 - z0))
            tx = N.no('ShaderNodeTexImage', 'painel y=%.2f' % m['y'], {0: N.junta(u, v)}, image=_imagem(m['arquivo']), extension='CLIP', interpolation='Cubic'); c = N.vet('SCALE', tx.outputs[0], N.mat('GREATER_THAN', N.mat('MULTIPLY', r[1], sg), .03))
        else: c = N.no('ShaderNodeTexEnvironment', 'ambiente', {0: R}, image=_imagem(m['arquivo']), interpolation='Cubic').outputs[0]
        soma = c if soma is None else N.vet('ADD', soma, c)
    s = N.no('NodeGroupOutput'); g.links.new(soma, s.inputs[0]); return g


def video_para_linear():
    """grupo: escala de video (sRGB) -> luz linear; o original de 2004 somava tudo na escala de video"""
    g = bpy.data.node_groups.get('Video para linear')
    if g: return g
    g = grupo('Video para linear', entradas=(('Cor', 'NodeSocketColor'),)); N = Nos(g); e = N.no('NodeGroupInput'); a = N.vet('SCALE', N.vet('ADD', N.vet('MAXIMUM', e.outputs[0], (0, 0, 0)), (.055,) * 3), 1 / 1.055); c = N.no('ShaderNodeGamma', entradas={0: a, 1: 2.4}).outputs[0]; c = N.vet('MAXIMUM', N.vet('SUBTRACT', c, (.00083,) * 3), (0, 0, 0)); s = N.no('NodeGroupOutput'); g.links.new(c, s.inputs[0]); return g


def _atributo(N, nome): return N.no('ShaderNodeAttribute', nome, attribute_type='OBJECT', attribute_name=nome).outputs['Fac']


def _metal(nome, frente, verso, rug, ganho_ouro=1.):
    m = material(nome); N = Nos(m.node_tree); ge = N.no('ShaderNodeNewGeometry'); y = N.separa(ge.outputs['Normal'])[1]
    def g(x): n = N.no('ShaderNodeGroup', x.name); n.node_tree = x; return n.outputs[0]
    cor = N.mistura(N.mat('GREATER_THAN', y, 0.), g(frente), g(verso), nome='frente / verso'); tinta = N.mistura(_atributo(N, 'ouro'), (1, 1, 1, 1), tuple(c * ganho_ouro for c in OURO[:3]) + (1,), nome='prata / ouro')
    cor = N.mistura(1., cor, tinta, 'MULTIPLY', 'reflexo x metal'); cor = N.mistura(_atributo(N, 'quente'), cor, (1.15, 1.15, 1.12, 1), nome='incandescente')
    b = N.no('ShaderNodeBsdfPrincipled', 'METAL PBR', {'Base Color': tinta, 'Metallic': 1., 'Roughness': rug, 'Emission Color': cor, 'Emission Strength': 1.}); return _fecha(m, N, _atributo(N, 'opacidade'), b.outputs[0])


def arco_iris(L, nome='Arco-iris das laterais'):
    """grupo: cor da lateral pela altura e pela orientacao da parede (valores medidos, escala de video)"""
    g = grupo(nome); N = Nos(g); ge = N.no('ShaderNodeNewGeometry'); z = N.separa(ge.outputs['Position'])[2]; zs = L['z']; t = N.mat('DIVIDE', N.mat('SUBTRACT', z, zs[0]), zs[-1] - zs[0], limita=True); r = N.no('ShaderNodeValToRGB', 'arco-iris por altura', {0: t}); cr = r.color_ramp; cr.interpolation = 'LINEAR'; e = cr.elements; mx = max(1., max(max(c) for c in L['cor']))
    while len(e) > 1: e.remove(e[-1])
    for k, (zz, c) in enumerate(zip(zs, L['cor'])): x = (zz - zs[0]) / (zs[-1] - zs[0]); q = e[0] if k == 0 else e.new(x); q.position = x; q.color = tuple(v / mx for v in c) + (1,)
    n = N.separa(ge.outputs['Normal']); f = N.mat('FRACT', N.mat('ADD', N.mat('DIVIDE', N.mat('ARCTAN2', n[2], n[0]), 2 * math.pi), 1.)); fc = N.no('ShaderNodeFloatCurve', 'sombra por orientacao', {1: f}); cv = fc.mapping.curves[0]; K = L['sombra']; K = K + [K[0]]; km = max(K)
    while len(cv.points) < len(K): cv.points.new(.5, .5)
    for i, v in enumerate(K): cv.points[i].location = (i / (len(K) - 1), v / km)
    fc.mapping.update(); cor = N.vet('SCALE', r.outputs[0], N.mat('MULTIPLY', fc.outputs[0], km * mx)); s = N.no('NodeGroupOutput'); g.links.new(cor, s.inputs[0]); return g


def _so_laterais(N): return N.mat('LESS_THAN', N.mat('ABSOLUTE', N.separa(N.no('ShaderNodeNewGeometry').outputs['True Normal'])[1]), .1, nome='so laterais')


def _fecha(m, N, fator, bsdf):
    t = N.no('ShaderNodeBsdfTransparent'); mx = N.no('ShaderNodeMixShader', 'opacidade final', {0: fator, 1: t.outputs[0], 2: bsdf}); o = N.no('ShaderNodeOutputMaterial'); m.node_tree.links.new(mx.outputs[0], o.inputs[0]); m.surface_render_method = 'BLENDED'; m.cycles.emission_sampling = 'NONE'; return m


def _lateral(L, ai, brilho):
    m = material('LATERAL'); N = Nos(m.node_tree); gi = N.no('ShaderNodeGroup', 'arco-iris'); gi.node_tree = ai; gb = N.no('ShaderNodeGroup', 'brilho branco'); gb.node_tree = brilho; cor = N.vet('ADD', N.vet('SCALE', gi.outputs[0], N.valor('acende', 1.)), N.vet('SCALE', gb.outputs[0], N.valor('forca_brilho', 1.)))
    ouro = N.vet('MULTIPLY', N.vet('ADD', N.vet('SCALE', gb.outputs[0], 1.1), (.22, .22, .22)), (1.0, .83, .53)); cor = N.mistura(_atributo(N, 'ouro'), cor, ouro, nome='colorida / ouro'); cor = N.mistura(_atributo(N, 'quente'), cor, (1.05, 1., .9, 1), nome='incandescente'); v = N.no('ShaderNodeGroup', 'video para linear', {0: cor}, node_tree=video_para_linear())
    b = N.no('ShaderNodeBsdfPrincipled', 'PLASTICO PBR', {'Base Color': (0, 0, 0, 1), 'Roughness': .15, 'Specular IOR Level': 0., 'Emission Color': v.outputs[0], 'Emission Strength': 1.}); mn = N.mistura(_atributo(N, 'ouro'), (0, 0, 0, 1), (1, 1, 1, 1)); op = N.mat('MULTIPLY', _atributo(N, 'opacidade'), N.mat('MAXIMUM', N.valor('opacidade_laterais', 1.), mn)); return _fecha(m, N, op, b.outputs[0])


def _raios(F, sombra):
    """fonte dos raios do fundo: letras translucidas com o arco-iris (cores proprias, medidas no fundo do original)"""
    m = material('RAIOS_FONTE'); N = Nos(m.node_tree); gi = N.no('ShaderNodeGroup', 'arco-iris dos raios'); gi.node_tree = arco_iris(dict(z=F['z'], cor=F['cor'], sombra=sombra), 'Arco-iris dos raios'); e = N.no('ShaderNodeEmission', entradas={0: N.vet('SCALE', gi.outputs[0], N.valor('acende', 1.)), 1: 1.}); lt = _so_laterais(N); return _fecha(m, N, N.mat('MULTIPLY', N.mat('ADD', N.mat('MULTIPLY', lt, F['alfa_laterais'] - F['alfa_faces']), F['alfa_faces']), _atributo(N, 'fonte_raios')), e.outputs[0])


def _ouro_fonte():
    """silhueta para os raios dourados: ESPECIAL em vermelho, ultimo A em verde (os dois canais usados no compositor)"""
    m = material('OURO_FONTE'); N = Nos(m.node_tree); a = _atributo(N, 'eh_o_A'); y = N.separa(N.no('ShaderNodeNewGeometry').outputs['True Normal'])[1]; e = N.no('ShaderNodeEmission', entradas={0: N.junta(N.mat('SUBTRACT', 1., a), a, 0.), 1: 1.}); return _fecha(m, N, N.mat('MAXIMUM', N.mat('LESS_THAN', y, -.1), a), e.outputs[0])


def criar(letras):
    D = json.load(open(os.path.join(RAIZ, 'dados', 'reflexos.json'), encoding='utf-8')); L = json.load(open(os.path.join(RAIZ, 'dados', 'laterais.json'), encoding='utf-8')); G = {k: reflexo(k, D[k]) for k in ('frente', 'verso', 'chanfro_frente', 'chanfro_verso')}; ai = arco_iris(L); GL = reflexo('lateral', L['brilho']); M = dict(METAL=_metal('METAL', G['frente'], G['verso'], .12), CHANFRO=_metal('METAL_CHANFRO', G['chanfro_frente'], G['chanfro_verso'], .12), LATERAL=_lateral(L, ai, GL), RAIOS=_raios(json.load(open(os.path.join(RAIZ, 'dados', 'raios.json'), encoding='utf-8'))['fonte'], L['sombra']), OURO_FONTE=_ouro_fonte())
    for nome, ob in letras.items():
        esp = nome.startswith('ESPECIAL')
        for k, v in dict(opacidade=0. if esp else 1., ouro=1. if esp else 0., quente=0., fonte_raios=0. if esp else 1., eh_o_A=1. if nome == 'ESPECIAL_A' else 0.).items(): ob[k] = float(v); ob.id_properties_ui(k).update(min=0., max=1., soft_min=0., soft_max=1.)
        for i, k in enumerate(('METAL', 'LATERAL', 'CHANFRO')): ob.data.materials[i] = M[k]
    w = bpy.context.scene.world or bpy.data.worlds.new('ESTUDIO_ESCURO'); bpy.context.scene.world = w; w.use_nodes = True
    for n in w.node_tree.nodes:
        if n.type == 'BACKGROUND': n.inputs[1].default_value = 0.
    w.cycles.sampling_method = 'NONE'; return M
