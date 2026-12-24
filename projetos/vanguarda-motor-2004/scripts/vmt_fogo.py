"""Fogo no Blender: volumes OpenVDB (simular_fogo.py) + textura animada de filamentos + luz alaranjada nos metais + camadas de render.

Explosoes: a chama absorve na mesma medida em que emite; por isso satura sozinha do vermelho para o amarelo, como em pelicula.
Fogo da marca: cor e transparencia medidas no video de 2004 (constantes em simular_fogo.py), com a mesma conta de composicao.
"""
import json, os
import bpy
import numpy as np
import vmt_base as B
import simular_fogo as SF
from vmt_materiais import no, lig, _conta

LEVE = os.path.join(B.RAIZ, 'cache_leve')      # mesmas chamas em malha menor; acompanham o .blend (ferramentas/aliviar_cache.py)
CACHE = SF.CACHE if os.path.exists(os.path.join(SF.CACHE, 'logo.json')) else LEVE
Z_LOGO = .32                                 # o volume (z de -0,42 a 0,04 na simulacao) fica entre a face das letras de aco e a face de MOTO

# ---- explosoes: cada uma comeca quando o pistao chega ao topo (G no 93, R no 123, G no 133, R no 163).
# centro no mundo e desvio-padrao do brilho medidos quadro a quadro no video; a do 123 fica acima do quadro e so a franja aparece
TAM = ([0, 1, 2, 3, 5, 8, 11, 15], [.036, .056, .066, .079, .088, .096, .101, .104])
EXPLOSOES = {
    'EXPLOSAO_1_G': dict(sim='rajada1', ini=93, tam=1.24, centro=lambda f: (.102, .362, .192 + .0090 * (f - 93))),
    'EXPLOSAO_2_R': dict(sim='rajada3', ini=123, tam=1.05, centro=lambda f: (2.47, .37, -.03 + .0145 * (f - 126))),
    'EXPLOSAO_3_G': dict(sim='rajada2', ini=133, tam=1.16, centro=lambda f: (.237, .362, .555 + .0341 * (f - 133))),
    'EXPLOSAO_4_R': dict(sim='rajada3', ini=163, tam=1.68, centro=lambda f: (float(np.interp(f, [163, 165, 178], [2.50, 2.43, 2.44])), .383, .25))}
BRILHO = ([0, 1, 2, 4, 5, 7, 9, 11, 12, 13, 14, 15], [.55, .92, 1.10, 1.26, 1.18, .98, .80, .86, .56, .32, .14, .0])      # forca no centro da bola, pela idade (medida)

# luz alaranjada que o fogo joga no metal, por distancia: (quadro, forca), centro e alcance (x, y, z)
LUZ = {'EXPLOSAO_1_G': dict(k=[(98, 0.), (101, .50), (103, .75), (105, .80), (106, .62), (107, .40), (109, 0.)], c=(.40, .40, -.14), r=(.80, .80, .72)),
       'EXPLOSAO_2_R': dict(k=[(123, 0.), (126, .4), (131, .8), (135, .6), (138, 0.)], c=(2.42, .37, -.05), r=(.95, .95, .95)),
       'EXPLOSAO_3_G': dict(k=[(135, 0.), (139, .35), (142, .65), (145, .80), (146, .55), (148, 0.)], c=(.38, .37, .05), r=(.72, .72, .72)),
       'EXPLOSAO_4_R': dict(k=[(149, 0.), (153, .16), (158, .30), (163, .28), (167, .45), (173, .65), (176, .35), (179, 0.)], c=(2.60, .15, .35), r=(1.45, 1.45, 1.2)),
       'LOGO': dict(k=None, c=(1.62, .27, .10), r=(1.75, .82, .60))}
OPACO_EXPLOSAO = .85
MARCA_INICIO = 178                           # daqui em diante vale a lei de cor e transparencia medida no fogo da marca (simular_fogo.passa)
TINGE = (.92, 1.18, 1.75)                    # absorcao relativa do fogo no vermelho, no verde e no azul
FILTRO, COR_LUZ = (.80, .61, .38), (.125, .062, .013)      # como a luz do fogo filtra o reflexo e quanto ela soma


def _volume_shader(nt, chama, fumaca, fio=None, forca=1., cores=None, ganho=False, fumo=None, filme=None, amarelo=None, azul=None):
    """chama (0..1) e fumaca -> emissao + absorcao iguais por canal;  amarelo = fracao da segunda cor (padrao: a propria chama)"""
    c = _conta(nt, 'MULTIPLY', chama, SF.FORCA_CHAMA * forca, -600, 100)
    if fio is not None: c = _conta(nt, 'MULTIPLY', c, fio, -420, 100)
    f = _conta(nt, 'MULTIPLY', fumaca, SF.FORCA_FUMACA * forca, -600, -120); d = _conta(nt, 'ADD', c, f, -240, 40); cores = cores or (SF.COR_MORNA, SF.COR_QUENTE)
    if ganho: k = no(nt, 'ShaderNodeAttribute', -420, -320, attribute_type='OBJECT', attribute_name='ganho'); d = _conta(nt, 'MULTIPLY', d, k.outputs['Factor'] if 'Factor' in k.outputs else k.outputs['Fac'], -60, -260)      # forca por quadro, medida no video
    q = no(nt, 'ShaderNodeMix', -420, 420, data_type='RGBA'); lig(nt, chama if amarelo is None else amarelo, q.inputs[0]); q.inputs[6].default_value = (*cores[0], 1); q.inputs[7].default_value = (*cores[1], 1); cor = q.outputs[2]
    if azul is not None: q = no(nt, 'ShaderNodeMix', -240, 520, data_type='RGBA'); q.blend_type = 'ADD'; lig(nt, _conta(nt, 'MULTIPLY', azul, SF.AZUL_MAX, -420, 620), q.inputs[0]); lig(nt, cor, q.inputs[6]); q.inputs[7].default_value = (0, 0, 1, 1); cor = q.outputs[2]      # o amarelo mais quente e mais claro
    m = no(nt, 'ShaderNodeMix', -60, 320, data_type='RGBA'); lig(nt, _conta(nt, 'DIVIDE', f, _conta(nt, 'ADD', d, 1e-6, -240, -140), -80, -120), m.inputs[0]); lig(nt, cor, m.inputs[6]); m.inputs[7].default_value = (*(fumo or SF.COR_FUMACA), 1)
    e = no(nt, 'ShaderNodeEmission', 160, 200); lig(nt, m.outputs[2], e.inputs[0]); lig(nt, _conta(nt, 'MULTIPLY', d, filme or SF.GANHO, 40, 100), e.inputs[1]); i = no(nt, 'ShaderNodeInvert', 160, 40); lig(nt, m.outputs[2], i.inputs[1]); a = no(nt, 'ShaderNodeVolumeAbsorption', 340, 40); lig(nt, i.outputs[0], a.inputs[0]); lig(nt, d, a.inputs[1])
    s = no(nt, 'ShaderNodeAddShader', 520, 140); lig(nt, e.outputs[0], s.inputs[0]); lig(nt, a.outputs[0], s.inputs[1]); o = no(nt, 'ShaderNodeOutputMaterial', 700, 140); lig(nt, s.outputs[0], o.inputs['Volume'])


def material_chama(nome, filamentos=None, detalhe=False, **k):
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); A = []
    for i, g in enumerate(('chama', 'fumaca')): a = no(nt, 'ShaderNodeAttribute', -900, 100 - 240 * i); a.attribute_name = g; A.append(a.outputs['Factor'] if 'Factor' in a.outputs else a.outputs['Fac'])
    fio = am = az = None; tc = None
    if filamentos:                                   # textura animada: 1 imagem por quadro, no plano das letras
        org, tam, f0, f1 = filamentos; tc = no(nt, 'ShaderNodeTexCoord', -1500, 500); mp = no(nt, 'ShaderNodeMapping', -1300, 500); lig(nt, tc.outputs['Object'], mp.inputs[0]); mp.inputs[1].default_value = (-org[0] / tam[0], -org[1] / tam[1], 0); mp.inputs[3].default_value = (1 / tam[0], 1 / tam[1], 0)
        t = no(nt, 'ShaderNodeTexImage', -1080, 500); im = bpy.data.images.load(os.path.join(CACHE, 'filamentos_%04d.png' % f0)); im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Non-Color'; t.image = im; t.extension = 'EXTEND'; t.interpolation = 'Cubic'
        u = t.image_user; u.frame_start = f0; u.frame_duration = f1 - f0 + 1; u.frame_offset = f0 - 1; u.use_auto_refresh = True; lig(nt, mp.outputs[0], t.inputs[0]); s = no(nt, 'ShaderNodeSeparateColor', -900, 640); lig(nt, t.outputs[0], s.inputs[0]); fio = _conta(nt, 'MULTIPLY', s.outputs[0], 4., -720, 640); am = s.outputs[1]; az = s.outputs[2]
    if detalhe:                                      # explosoes: grao fino de turbulencia, preso a propria bola de fogo
        tc = no(nt, 'ShaderNodeTexCoord', -1500, 500); n = no(nt, 'ShaderNodeTexNoise', -1200, 500); n.inputs['Scale'].default_value = 26.; n.inputs['Detail'].default_value = 3.; n.inputs['Roughness'].default_value = .62; n.inputs['Distortion'].default_value = 1.1; lig(nt, tc.outputs['Object'], n.inputs['Vector'])
        r = no(nt, 'ShaderNodeMapRange', -960, 500); lig(nt, n.outputs[0], r.inputs[0]); r.inputs[1].default_value = .32; r.inputs[2].default_value = .70; r.inputs[3].default_value = .50; r.inputs[4].default_value = 1.55; fio = r.outputs[0]
    _volume_shader(nt, A[0], A[1], fio, amarelo=am, azul=az, **k); return m


def grupo_luz():
    """grupo LUZ_DO_FOGO: soma as fontes pela distancia ate o ponto do metal; saidas Filtro (multiplica a cor) e Luz (soma)"""
    g = bpy.data.node_groups.new('LUZ_DO_FOGO', 'ShaderNodeTree'); g.interface.new_socket('Logo', in_out='INPUT', socket_type='NodeSocketFloat').default_value = 1.
    for n in ('Filtro', 'Luz'): g.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocketColor')
    en = no(g, 'NodeGroupInput', -900, 400); ge = no(g, 'ShaderNodeNewGeometry', -900, 0); tot = None; y = 0
    for nome, l in LUZ.items():
        d = no(g, 'ShaderNodeVectorMath', -660, y, operation='SUBTRACT'); d.inputs[0].default_value = l['c']; lig(g, ge.outputs['Position'], d.inputs[1]); e = no(g, 'ShaderNodeVectorMath', -480, y, operation='DIVIDE'); lig(g, d.outputs[0], e.inputs[0]); e.inputs[1].default_value = l['r']
        q = no(g, 'ShaderNodeVectorMath', -300, y, operation='DOT_PRODUCT'); lig(g, e.outputs[0], q.inputs[0]); lig(g, e.outputs[0], q.inputs[1]); a = _conta(g, 'POWER', _conta(g, 'SUBTRACT', 1., q.outputs['Value'], -120, y, limita=True), 2., 60, y)
        u = no(g, 'ShaderNodeVectorMath', -480, y - 160, operation='NORMALIZE'); lig(g, d.outputs[0], u.inputs[0]); w = no(g, 'ShaderNodeVectorMath', -300, y - 160, operation='DOT_PRODUCT'); lig(g, u.outputs[0], w.inputs[0]); lig(g, ge.outputs['Normal'], w.inputs[1]); a = _conta(g, 'MULTIPLY', a, _conta(g, 'ADD', _conta(g, 'MULTIPLY', w.outputs['Value'], .45, -120, y - 160), .55, 60, y - 160, limita=True), 240, y)
        v = no(g, 'ShaderNodeValue', 60, y - 300); v.name = v.label = 'FORCA_' + nome; v.outputs[0].default_value = 0.; a = _conta(g, 'MULTIPLY', a, v.outputs[0], 420, y)
        for f, k in l['k'] or []: v.outputs[0].default_value = k; v.outputs[0].keyframe_insert('default_value', frame=f)
        if nome == 'LOGO': a = _conta(g, 'MULTIPLY', a, en.outputs[0], 600, y)
        tot = a if tot is None else _conta(g, 'ADD', tot, a, 780, y, limita=True); y -= 460
    o = no(g, 'NodeGroupOutput', 1200, 0)
    for n, c0, c1 in (('Filtro', (1, 1, 1), FILTRO), ('Luz', (0, 0, 0), COR_LUZ)): m = no(g, 'ShaderNodeMix', 980, 0 if n == 'Filtro' else -260, data_type='RGBA'); lig(g, tot, m.inputs[0]); m.inputs[6].default_value = (*c0, 1); m.inputs[7].default_value = (*c1, 1); lig(g, m.outputs[2], o.inputs[n])
    return g


def aplicar_luz(m, g, logo):
    nt = m.node_tree; p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if p is None: return
    l = no(nt, 'ShaderNodeGroup', -500, 760); l.node_tree = g; l.inputs['Logo'].default_value = logo; mu = no(nt, 'ShaderNodeMix', -120, 620, data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1.; b = p.inputs['Base Color']
    if b.is_linked: lig(nt, b.links[0].from_socket, mu.inputs[6])
    else: mu.inputs[6].default_value = b.default_value
    lig(nt, l.outputs['Filtro'], mu.inputs[7]); lig(nt, mu.outputs[2], b); saidas = [k.to_socket for k in p.outputs[0].links]; e = no(nt, 'ShaderNodeEmission', 60, 420); lig(nt, l.outputs['Luz'], e.inputs[0]); s = no(nt, 'ShaderNodeAddShader', 240, 300); lig(nt, p.outputs[0], s.inputs[0]); lig(nt, e.outputs[0], s.inputs[1])
    for k in saidas: lig(nt, s.outputs[0], k)


def volume(nome, prefixo, a0, a1, col, mat, cena=None):
    """arquivos a0..a1; o arquivo a0 aparece no quadro `cena` (padrao: o proprio a0)"""
    v = bpy.data.volumes.new(nome); v.filepath = os.path.join(CACHE, '%s_%04d.vdb' % (prefixo, a0)); v.is_sequence = True; v.frame_start = a0 if cena is None else cena; v.frame_duration = a1 - a0 + 1; v.frame_offset = a0 - 1; v.sequence_mode = 'CLIP'; v.materials.append(mat); o = bpy.data.objects.new(nome, v); col.objects.link(o); return o


def montar(sc, C, obj):
    from vmt_cena import chaves, visivel, colecao
    C['08_LUZ_DO_FOGO'] = colecao('08_LUZ_DO_FOGO'); info = json.load(open(os.path.join(CACHE, 'logo.json'))); org, tam, f0, f1 = info['origem'], info['tamanho'], info['quadros'][0], info['quadros'][1]; marca = dict(cores=(SF.LARANJA, SF.AMARELO), fumo=SF.FUMACA_MARCA, filme=SF.GANHO_MARCA)
    o = volume('FOGO_LOGO', 'logo', f0, f1, C['07_FOGO'], material_chama('CHAMA_LOGO', (org, tam, f0, f1), **marca)); o.location = (0, 0, Z_LOGO); visivel(o, f0, B.PRETO_FIM - 1)
    l = volume('LUZ_LOGO', 'luz', f0, f1, C['08_LUZ_DO_FOGO'], material_chama('CHAMA_LOGO_REFLEXO', **marca)); l.location = (0, 0, Z_LOGO); visivel(l, f0, B.PRETO_FIM - 1); l.visible_camera = False; obj['FOGO_LOGO'], obj['LUZ_LOGO'] = o, l
    mr = material_chama('CHAMA_EXPLOSAO', detalhe=True, ganho=True, cores=((1., .135, .0095), (1., .225, .013)))
    for n, e in EXPLOSOES.items():
        a, b, _ = SF.RAJADAS[e['sim']]; c0 = e['ini'] - 1; o = volume(n, e['sim'], a, b, C['07_FOGO'], mr, cena=c0); q = np.arange(c0, c0 + b - a + 1); P = np.array([e['centro'](f) for f in q]); sim = json.load(open(os.path.join(CACHE, e['sim'] + '.json'))); s = np.array([np.interp(f - e['ini'], *TAM) * e['tam'] / max(sim['raio'][str(f - c0 + a)], .02) for f in q]); s = np.convolve(np.pad(s, 1, 'edge'), [.25, .5, .25], 'valid')
        k = [min(float(np.interp(f - e['ini'], *BRILHO)) / max(sim['brilho'][str(f - c0 + a)] * s[i], .05), 2.5) for i, f in enumerate(q)]; o['ganho'] = 1.; chaves(o, '["ganho"]', q, k)
        if n == 'EXPLOSAO_2_R': o.rotation_euler = (0, 0, 2.6)
        for j in range(3): chaves(o, 'location', q, P[:, j], j); chaves(o, 'scale', q, s, j)
        visivel(o, e['ini'], q[-1]); obj[n] = o
    g = grupo_luz(); v = g.nodes['FORCA_LOGO'].outputs[0]; en = info['energia']; ref = float(np.mean([en[str(f)] for f in range(210, f1)]))
    for f in range(f0, B.PRETO_FIM + 1): v.default_value = min(1.6, en[str(min(f, f1))] / ref) * .55; v.keyframe_insert('default_value', frame=f)      # pisca junto com a chama simulada
    for m in list(bpy.data.materials):
        if m.use_nodes and not m.name.startswith('CHAMA'): aplicar_luz(m, g, 0. if m.name in ('AZUL_METALICO', 'R_ACO_PARA_AZUL') else 1.)


def frente(sc, obj):
    """mascara FRENTE: quem fica na frente do fogo, na mesma ordem de camadas do original"""
    from vmt_cena import chaves
    for k, o in obj.items():
        if o.type == 'MESH': o['frente'] = 0.
    for k in ('L_M', 'L_O1', 'L_T', 'L_O2'): obj[k]['frente'] = 1.
    obj['L_R2']['frente'] = 0.; chaves(obj['L_R2'], '["frente"]', [1, 176, 180], [0., 0., 1.]); chaves(obj['P_G'], '["frente"]', [1, 98.5, 102, 108, 109], [0., 0., .25, .25, 0.])
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith('CHAMA') or not any(n.bl_idname == 'ShaderNodeOutputMaterial' for n in m.node_tree.nodes): continue
        nt = m.node_tree; a = no(nt, 'ShaderNodeAttribute', 1500, -400); a.attribute_type = 'OBJECT'; a.attribute_name = 'frente'; v = no(nt, 'ShaderNodeOutputAOV', 1700, -400); v.aov_name = 'FRENTE'; quanto = a.outputs['Factor'] if 'Factor' in a.outputs else a.outputs['Fac']
        if m.name in ('AZUL_METALICO', 'R_ACO_PARA_AZUL'): quanto = _conta(nt, 'MULTIPLY', quanto, _ordem_2004(nt, m.name == 'AZUL_METALICO'), 1620, -520)
        lig(nt, quanto, v.inputs['Value'])


FURO_DO_O = (224, 236)      # neste intervalo o fogo passa a cobrir tambem o que se ve por dentro do furo do segundo O


def _contorno(ch, i):
    c = json.load(open(os.path.join(B.RAIZ, 'dados', 'contornos.json')))['letras'][ch]['contornos'][i]; return np.array([q for t in c['trechos'] for q in t['p']])[:, :2]


def _ordem_2004(nt, moto, x=600, y=-2700):
    """ordem de camadas do original, medida quadro a quadro.  MOTO: so a face e as quinas ficam na frente do fogo; as laterais ficam atras dele,
    menos onde a letra passa por cima do R.  R: inteiro na frente.  Excecao: por dentro do furo do segundo O o fogo cobre tudo a partir do quadro 236."""
    g = no(nt, 'ShaderNodeNewGeometry', x, y); n, p, i = [no(nt, 'ShaderNodeSeparateXYZ', x + 180, y - 180 * k) for k in range(3)]
    for s, q in ((n, 'True Normal'), (p, 'Position'), (i, 'Incoming')): lig(nt, g.outputs[q], s.inputs[0])
    def onde(eixo, z): return _conta(nt, 'SUBTRACT', p.outputs[eixo], _conta(nt, 'MULTIPLY', i.outputs[eixo], _conta(nt, 'DIVIDE', _conta(nt, 'SUBTRACT', p.outputs[2], z, x + 360, y - 300), i.outputs[2], x + 500, y - 300), x + 640, y - 300), x + 780, y - 300)      # onde o olhar cruza a altura z
    def chave(nome, valores, dy):
        v = no(nt, 'ShaderNodeValue', x + 780, y - dy); v.name = v.label = nome
        for f, k in valores: v.outputs[0].default_value = k; v.outputs[0].keyframe_insert('default_value', frame=f)
        return v.outputs[0]
    mt = B.D['moto']; e, (ox, oy, _) = mt['escala'], mt['posicao']['O2']; fora, dentro = _contorno('O', 0), _contorno('O', 1); c = (dentro.min(0) + dentro.max(0)) / 2; raio = e * (np.hypot(*(dentro - c).T).max() + np.hypot(*(fora - c).T).min()) / 2; qs = range(FURO_DO_O[0] - 2, 247)
    cx = chave('FURO_X', [(f, ox + B.dx_moto(f) + e * (c[0] + B.inclina_moto(f) * c[1])) for f in qs], 1300); dx = _conta(nt, 'SUBTRACT', onde(0, mt['z_face']), cx, x + 940, y - 1300); dy = _conta(nt, 'SUBTRACT', onde(1, mt['z_face']), oy + e * c[1], x + 940, y - 1460)
    furo = _conta(nt, 'MULTIPLY', _conta(nt, 'LESS_THAN', _conta(nt, 'ADD', _conta(nt, 'MULTIPLY', dx, dx, x + 1080, y - 1300), _conta(nt, 'MULTIPLY', dy, dy, x + 1080, y - 1460), x + 1220, y - 1300), raio ** 2, x + 1360, y - 1300), chave('FURO_COBERTO', [(FURO_DO_O[0], 0.), (FURO_DO_O[1], 1.)], 1560), x + 1500, y - 1300); livre = _conta(nt, 'SUBTRACT', 1., furo, x + 1640, y - 1300)
    if not moto: return livre
    x0, y0 = B.D['disposicao']['R']; pts = _contorno('R', 0) + [x0, y0]; (xa, ya), (xb, yb) = pts.min(0), pts.max(0); sobre = _conta(nt, 'GREATER_THAN', onde(0, -B.PROF + .03), xa, x + 940, y - 640)
    for v, op, lim in ((onde(0, 0.), 'LESS_THAN', xb), (onde(1, 0.), 'GREATER_THAN', ya), (onde(1, 0.), 'LESS_THAN', yb)): sobre = _conta(nt, 'MULTIPLY', sobre, _conta(nt, op, v, lim, x + 940, y - 780), x + 1080, y - 700)
    return _conta(nt, 'MAXIMUM', _conta(nt, 'GREATER_THAN', n.outputs[2], .35, x + 940, y), _conta(nt, 'MULTIPLY', sobre, livre, x + 1780, y - 700), x + 1920, y - 200)


def camadas(sc, C):
    """METAL = letras, mecanica e luz;  FOGO = so os volumes.  Um F12 rende as duas e o compositor junta."""
    a = sc.view_layers[0]; a.name = 'METAL'; b = sc.view_layers.new('FOGO'); v = a.aovs.add(); v.name = 'FRENTE'; v.type = 'VALUE'
    for l, fora in ((a, ('07_FOGO', '90_CONSTRUCAO')), (b, ('01_VANGUARDA', '02_MOTOR', '03_PISTOES', '04_MECANICA', '06_LUZ', '08_LUZ_DO_FOGO', '90_CONSTRUCAO'))):
        for n in fora:
            if n in l.layer_collection.children: l.layer_collection.children[n].exclude = True
    b.cycles.use_denoising = False; b.samples = 4; return a, b


def compositor(sc):
    """imagem = metal x transparencia do fogo + fogo, com MOTO e o R azul sempre na frente; depois um brilho de lente discreto"""
    g = bpy.data.node_groups.new('COMPOSICAO_MOTOR', 'CompositorNodeTree'); sc.compositing_node_group = g; sc.render.use_compositing = True; g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    def n(t, x, y, **k):
        a = g.nodes.new(t); a.location = (x, y)
        for q, w in k.items(): setattr(a, q, w)
        return a
    def conta(op, a, b, x, y, limita=False):
        m = n('ShaderNodeMath', x, y, operation=op, use_clamp=limita)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: g.links.new(v, m.inputs[i])
        return m.outputs[0]
    def mistura(op, a, b, x, y):
        m = n('ShaderNodeMix', x, y, data_type='RGBA', blend_type=op); m.inputs[0].default_value = 1.; g.links.new(a, m.inputs[6]); g.links.new(b, m.inputs[7]); return m.outputs[2]
    M = n('CompositorNodeRLayers', -1100, 300); M.layer = 'METAL'; F = n('CompositorNodeRLayers', -1100, -200); F.layer = 'FOGO'; s = n('CompositorNodeSeparateColor', -820, -200); g.links.new(F.outputs['Image'], s.inputs[0]); sm = n('CompositorNodeSeparateColor', -820, 300); g.links.new(M.outputs['Image'], sm.inputs[0]); atras = conta('SUBTRACT', 1., M.outputs['FRENTE'], -820, 80, True)
    # explosoes (ate o quadro 177): o fogo absorve luz por canal;  atraves dele o metal perde mais azul do que vermelho
    passa = conta('POWER', conta('SUBTRACT', 1., conta('DIVIDE', s.outputs[0], SF.GANHO, -640, -200), -540, -200, True), OPACO_EXPLOSAO, -440, -200); T = conta('SUBTRACT', 1., conta('MULTIPLY', atras, conta('SUBTRACT', 1., passa, -340, -200), -240, -60), -140, -60); A = n('CompositorNodeCombineColor', 260, 420)
    for i, e in enumerate(TINGE): g.links.new(conta('ADD', conta('MULTIPLY', sm.outputs[i], conta('POWER', T, e, -40, 420 - 60 * i), 60, 420 - 60 * i), conta('MULTIPLY', s.outputs[i], atras, 60, 180 - 60 * i), 160, 420 - 60 * i), A.inputs[i])
    # fogo da marca: composto em valores de video, com a mesma opacidade nos tres canais, como em 2004
    E = conta('MULTIPLY', conta('LOGARITHM', conta('MAXIMUM', conta('SUBTRACT', 1., conta('DIVIDE', s.outputs[0], SF.GANHO_MARCA, -640, -460), -540, -460), 1e-4, -440, -460), 2.718282, -340, -460), -1., -240, -460); a, p, b, e0 = SF.PASSA; passa = conta('EXPONENT', conta('SUBTRACT', conta('MULTIPLY', conta('SUBTRACT', conta('POWER', conta('ADD', conta('MAXIMUM', E, 0., -140, -460), e0, -90, -460), p, -40, -460), e0 ** p, 10, -460), -a, 60, -460), conta('MULTIPLY', E, b, -40, -560), 160, -460), 0., 260, -460)
    T = conta('SUBTRACT', 1., conta('MULTIPLY', atras, conta('SUBTRACT', 1., passa, 360, -460), 460, -460), 560, -460); C = n('CompositorNodeCombineColor', 960, -300)
    for i in range(3): g.links.new(conta('POWER', conta('ADD', conta('MULTIPLY', conta('POWER', sm.outputs[i], 1 / 2.2, 560, -160 - 60 * i), T, 660, -160 - 60 * i), conta('MULTIPLY', conta('POWER', s.outputs[i], 1 / 2.2, 560, -700 - 60 * i), atras, 660, -700 - 60 * i), 760, -300 - 60 * i), 2.2, 860, -300 - 60 * i), C.inputs[i])
    ov = n('ShaderNodeValue', 960, 0); ov.name = ov.label = 'FOGO_DA_MARCA'
    for q, v in ((1, 0.), (MARCA_INICIO, 1.)): ov.outputs[0].default_value = v; ov.outputs[0].keyframe_insert('default_value', frame=q)
    for k in g.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for q in k.keyframe_points: q.interpolation = 'CONSTANT'
    soma = mistura('MIX', A.outputs[0], C.outputs[0], 1120, 160); g.links.new(ov.outputs[0], soma.node.inputs[0]); gl = n('CompositorNodeGlare', 1320, 160); g.links.new(soma, gl.inputs['Image'])
    for k, v in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', .60), ('Smoothness', .35), ('Strength', .10), ('Saturation', 1.), ('Size', .55)): gl.inputs[k].default_value = v
    gl.name = 'BRILHO_DE_LENTE'; o = n('NodeGroupOutput', 1560, 160); g.links.new(gl.outputs['Image'], o.inputs[0]); return g
