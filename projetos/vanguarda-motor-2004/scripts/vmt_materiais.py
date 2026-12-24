"""Materiais PBR da Vanguarda Motor 2004 (tudo procedural: marcas de usinagem, escovado, azul metalico)."""
import bpy
import numpy as np


def no(nt, tipo, x=0, y=0, **k):
    n = nt.nodes.new(tipo); n.location = (x, y)
    for a, v in k.items():
        if a.startswith('_'): continue
        setattr(n, a, v)
    return n


def lig(nt, a, b): nt.links.new(a, b)


def mat(nome, fake=True):
    m = bpy.data.materials.new(nome); m.use_nodes = True; m.use_fake_user = fake; m.node_tree.nodes.clear(); return m


def _conta(nt, op, a, b=None, x=0, y=0, limita=False):
    n = no(nt, 'ShaderNodeMath', x, y, operation=op, use_clamp=limita)
    for i, v in enumerate((a, b)):
        if v is None: continue
        if hasattr(v, 'is_output'): lig(nt, v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]


def _usinagem(nt, passo_topo, passo_lado, x=-1500, y=-200):
    """textura de ferramenta: riscos ao longo de X nas faces de frente e linhas de torno (z constante) nas laterais"""
    tc = no(nt, 'ShaderNodeTexCoord', x, y); geo = no(nt, 'ShaderNodeNewGeometry', x, y - 260); sep = no(nt, 'ShaderNodeSeparateXYZ', x + 180, y - 260); lig(nt, geo.outputs['True Normal'], sep.inputs[0])
    topo = _conta(nt, 'GREATER_THAN', _conta(nt, 'ABSOLUTE', sep.outputs[2], x=x + 340, y=y - 260), .7, x + 500, y - 260); saida = []
    for esc, dy in (((2.2, passo_topo, 2.2), 0), ((2.5, 2.5, passo_lado), -420)):
        mp = no(nt, 'ShaderNodeMapping', x + 200, y + dy); mp.inputs['Scale'].default_value = esc; lig(nt, tc.outputs['Object'], mp.inputs[0])
        n = no(nt, 'ShaderNodeTexNoise', x + 400, y + dy, noise_dimensions='3D'); n.inputs['Scale'].default_value = 1.; n.inputs['Detail'].default_value = 3.; n.inputs['Roughness'].default_value = .62; lig(nt, mp.outputs[0], n.inputs['Vector']); saida.append(n.outputs[0])
    mx = no(nt, 'ShaderNodeMix', x + 640, y - 100, data_type='FLOAT'); lig(nt, topo, mx.inputs[0]); lig(nt, saida[1], mx.inputs[2]); lig(nt, saida[0], mx.inputs[3])
    ln = no(nt, 'ShaderNodeTexNoise', x + 400, y - 860); ln.inputs['Scale'].default_value = 3.1; ln.inputs['Detail'].default_value = 4.; lig(nt, tc.outputs['Object'], ln.inputs['Vector'])
    return mx.outputs[0], ln.outputs[0], topo


def imagem(nome):
    import os, vmt_base as B
    im = bpy.data.images.get(nome)
    if im is None: im = bpy.data.images.load(os.path.join(B.RAIZ, 'texturas', nome)); im.colorspace_settings.name = 'Linear Rec.709'
    return im


FITA = ((138, 0.), (150, 1.))                # a luz das quinas entra quando os pistoes ja viraram letras
PAREDES = ((178, 0.), (188, 1.))             # as laterais medidas na marca final entram durante a explosao do R


def _animado(nt, nome, chaves, x, y):
    v = no(nt, 'ShaderNodeValue', x, y); v.name = v.label = nome
    for f, k in chaves: v.outputs[0].default_value = k; v.outputs[0].keyframe_insert('default_value', frame=f)
    return v.outputs[0]


def fita(nt, direcao, x=0, y=0):
    """horizonte do estudio, visto so pelos chanfros de 45 graus das letras prontas: faixas de luz estreitas medidas no video
    (ferramentas/medir_luz_letras.py).  E um grupo de nos: o mundo e os metais usam o mesmo.
    Saidas: Onde (quanto esta luz substitui o estudio) e Cor."""
    g = bpy.data.node_groups.get('FITA_QUINAS')
    if g is None:
        g = bpy.data.node_groups.new('FITA_QUINAS', 'ShaderNodeTree'); g.interface.new_socket('Direcao', in_out='INPUT', socket_type='NodeSocketVector'); g.interface.new_socket('Onde', in_out='OUTPUT', socket_type='NodeSocketFloat'); g.interface.new_socket('Cor', in_out='OUTPUT', socket_type='NodeSocketColor')
        e = no(g, 'NodeGroupInput', -1100, 0); o = no(g, 'NodeGroupOutput', 500, 0); s = no(g, 'ShaderNodeSeparateXYZ', -900, 0); lig(g, e.outputs[0], s.inputs[0])
        def sobe(a, b, dy):
            m = no(g, 'ShaderNodeMapRange', -660, dy, interpolation_type='SMOOTHSTEP'); lig(g, s.outputs[2], m.inputs[0]); m.inputs[1].default_value = a; m.inputs[2].default_value = b; return m.outputs[0]
        faixa = _conta(g, 'MULTIPLY', sobe(-.50, -.40, 0), _conta(g, 'SUBTRACT', 1., sobe(.44, .54, -280), -420, -280), -240, 0); lig(g, _conta(g, 'MULTIPLY', faixa, _animado(g, 'FITA_QUINAS', FITA, -240, 240), 200, 100), o.inputs[0])
        t = no(g, 'ShaderNodeTexEnvironment', -660, -560); t.image = imagem('luz_quinas.exr'); t.interpolation = 'Cubic'; lig(g, e.outputs[0], t.inputs[0]); lig(g, t.outputs[0], o.inputs[1])
    n = no(nt, 'ShaderNodeGroup', x, y); n.node_tree = g; lig(nt, direcao, n.inputs[0]); return n


def segundo_rebote(nt, fecho, cor, x=80, y=-420, ganho=(1., 1.), difuso=.5, reto=.0, soma=None):
    """reflexo dentro do reflexo: do segundo rebote em diante o metal devolve direto o estudio, sem a sombra das outras pecas.
    Equivale ao programa de 2004 (um rebote + mapa de ambiente): por isso o interior do pino e do G aparece claro no original.
    `ganho` = (perto, longe): dentro da propria letra / vindo de outra peca; calibrado contra o video, por classe de peca.
    `reto` = quanto do reflexo segue direto ate o estudio, como se a outra peca nao estivesse la; `soma` = quanto da outra peca aparece por cima, como em um espelho
    (padrao 1 - reto).  No original as luzes nao sao tapadas pelas pecas, e mesmo assim o metal espelha o vizinho: o eixo no colar, o pistao A no topo dos parafusos."""
    tc = no(nt, 'ShaderNodeTexCoord', x - 700, y); e = no(nt, 'ShaderNodeTexEnvironment', x - 520, y); e.image = imagem('estudio_motor.exr'); lig(nt, tc.outputs['Reflection'], e.inputs[0])
    d = no(nt, 'ShaderNodeTexEnvironment', x - 520, y - 260); d.image = imagem('estudio_difuso.exr'); lig(nt, tc.outputs['Reflection'], d.inputs[0])
    md = no(nt, 'ShaderNodeMix', x - 240, y - 60, data_type='RGBA'); md.inputs[0].default_value = difuso; lig(nt, e.outputs[0], md.inputs[6]); lig(nt, d.outputs[0], md.inputs[7])
    mu = no(nt, 'ShaderNodeMix', x - 80, y, data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1.; lig(nt, md.outputs[2], mu.inputs[6]); saida = mu.outputs[2]
    if hasattr(cor, 'is_output'): lig(nt, cor, mu.inputs[7])
    else: mu.inputs[7].default_value = (*cor, 1)
    em = no(nt, 'ShaderNodeEmission', x + 90, y); 
    if True:          # parte do raio segue reto ate o estudio, sem ver a outra peca (o mapa de ambiente puro do original)
        g = no(nt, 'ShaderNodeNewGeometry', x - 900, y - 700); sz = no(nt, 'ShaderNodeSeparateXYZ', x - 700, y - 900); lig(nt, g.outputs['Incoming'], sz.inputs[0]); sb = no(nt, 'ShaderNodeMapRange', x - 520, y - 900, interpolation_type='SMOOTHSTEP'); lig(nt, sz.outputs[2], sb.inputs[0]); sb.inputs[1].default_value = -.10; sb.inputs[2].default_value = -.35; sb.inputs[3].default_value = 0.; sb.inputs[4].default_value = 1.      # raio que sobe (+Z) saiu de uma face de frente: so ve o estudio
        iv = no(nt, 'ShaderNodeVectorMath', x - 700, y - 700, operation='SCALE'); iv.inputs[3].default_value = -1.; lig(nt, g.outputs['Incoming'], iv.inputs[0]); er = no(nt, 'ShaderNodeTexEnvironment', x - 520, y - 700); er.image = imagem('estudio_motor.exr'); lig(nt, iv.outputs[0], er.inputs[0])
        an = fita(nt, iv.outputs[0], x - 520, y - 1160); sobe = _conta(nt, 'MAXIMUM', sb.outputs[0], an.outputs['Onde'], x - 340, y - 1060); peso = _conta(nt, 'ADD', _conta(nt, 'MULTIPLY', sobe, 1. - reto, x - 340, y - 900), reto, x - 180, y - 900)      # os chanfros refletem o anel sem a sombra das letras vizinhas
        ea = no(nt, 'ShaderNodeMix', x - 180, y - 700, data_type='RGBA'); lig(nt, an.outputs['Onde'], ea.inputs[0]); lig(nt, er.outputs[0], ea.inputs[6]); lig(nt, an.outputs['Cor'], ea.inputs[7])
        mr_ = no(nt, 'ShaderNodeMix', x + 20, y - 640, data_type='RGBA'); lig(nt, peso, mr_.inputs[0]); lig(nt, saida, mr_.inputs[6]); lig(nt, ea.outputs[2], mr_.inputs[7])
        if soma is not None and soma > 1. - reto:
            ex = no(nt, 'ShaderNodeMix', x + 20, y - 1000, data_type='RGBA', blend_type='ADD'); ex.clamp_result = False; lig(nt, _conta(nt, 'MULTIPLY', _conta(nt, 'SUBTRACT', 1., sobe, x - 180, y - 1300), soma - (1. - reto), x - 20, y - 1300), ex.inputs[0]); lig(nt, mr_.outputs[2], ex.inputs[6]); lig(nt, saida, ex.inputs[7]); saida = ex.outputs[2]
        else: saida = mr_.outputs[2]
    lig(nt, saida, em.inputs[0]); lp = no(nt, 'ShaderNodeLightPath', x + 90, y + 760)
    mr = no(nt, 'ShaderNodeMapRange', x - 80, y - 260, interpolation_type='SMOOTHSTEP'); lig(nt, lp.outputs['Ray Length'], mr.inputs[0]); mr.inputs[1].default_value = .30; mr.inputs[2].default_value = .80; mr.inputs[3].default_value = ganho[0]; mr.inputs[4].default_value = ganho[1]
    cn = no(nt, 'ShaderNodeMapRange', x - 80, y - 520, interpolation_type='SMOOTHSTEP'); lig(nt, lp.outputs['Ray Length'], cn.inputs[0]); cn.inputs[1].default_value = .012; cn.inputs[2].default_value = .085; cn.inputs[3].default_value = .30; cn.inputs[4].default_value = 1.; gm = no(nt, 'ShaderNodeMix', x + 90, y - 460, data_type='FLOAT'); lig(nt, sobe, gm.inputs[0]); lig(nt, _conta(nt, 'MULTIPLY', mr.outputs[0], cn.outputs[0], x + 90, y - 300), gm.inputs[2]); gm.inputs[3].default_value = 1.; lig(nt, gm.outputs[0], em.inputs[1])      # canaletas continuam escuras
    mx = no(nt, 'ShaderNodeMixShader', x + 280, y + 420); lig(nt, _conta(nt, 'GREATER_THAN', lp.outputs['Ray Depth'], .5, x + 280, y + 760), mx.inputs[0]); lig(nt, fecho, mx.inputs[1]); lig(nt, em.outputs[0], mx.inputs[2]); return mx.outputs[0]


def metal(nome, cor, aspereza, passo_topo=240., passo_lado=260., risco=.06, relevo=.10, mancha=.05, cor_lado=None, asp_lado=None, verniz=0., ganho=(1., 1.), reto=0., soma=None):
    m = mat(nome); nt = m.node_tree; r, manchas, topo = _usinagem(nt, passo_topo, passo_lado)
    p = no(nt, 'ShaderNodeBsdfPrincipled', 0, 0); o = no(nt, 'ShaderNodeOutputMaterial', 640, 0); p.inputs['Metallic'].default_value = 1.; m.cycles.emission_sampling = 'NONE'
    if cor_lado:
        mc = no(nt, 'ShaderNodeMix', -260, 260, data_type='RGBA'); lig(nt, topo, mc.inputs[0]); mc.inputs[6].default_value = (*cor_lado, 1); mc.inputs[7].default_value = (*cor, 1); lig(nt, mc.outputs[2], p.inputs['Base Color'])
    else: p.inputs['Base Color'].default_value = (*cor, 1)
    if asp_lado is not None:
        ma = no(nt, 'ShaderNodeMix', -620, 120, data_type='FLOAT'); lig(nt, topo, ma.inputs[0]); ma.inputs[2].default_value = asp_lado; ma.inputs[3].default_value = aspereza; base = ma.outputs[0]
    else: base = aspereza
    a = _conta(nt, 'MULTIPLY', _conta(nt, 'SUBTRACT', r, .5, -640, -100), risco * 2, -480, -100); b = _conta(nt, 'MULTIPLY', _conta(nt, 'SUBTRACT', manchas, .5, -640, -260), mancha * 2, -480, -260)
    lig(nt, _conta(nt, 'MAXIMUM', _conta(nt, 'ADD', base, _conta(nt, 'ADD', a, b, -320, -160), -160, -100), .02, -20, -160), p.inputs['Roughness'])
    if relevo > 0:
        bp = no(nt, 'ShaderNodeBump', -220, -340); bp.inputs['Strength'].default_value = relevo; bp.inputs['Distance'].default_value = .0012; lig(nt, r, bp.inputs['Height']); lig(nt, bp.outputs[0], p.inputs['Normal'])
    lig(nt, segundo_rebote(nt, p.outputs[0], [min(1, c * (1.5 if verniz else 1)) for c in cor], ganho=ganho, reto=reto, soma=soma), o.inputs['Surface'])
    if verniz: lig(nt, _conta(nt, 'MULTIPLY', topo, verniz, -300, 420), p.inputs['Coat Weight']); p.inputs['Coat Roughness'].default_value = .035; p.inputs['Coat IOR'].default_value = 1.62
    return m


def criar():
    """dicionario de materiais usado por vmt_cena.montar"""
    d = dict(
        letra=metal('ACO_PRATEADO', (.590, .60, .612), .12, relevo=.045, risco=.05, asp_lado=.09, ganho=(1.3, 1.1), reto=.55),
        pistao=metal('ACO_GRAFITE_PISTAO', (.585, .588, .592), .11, passo_lado=330., relevo=.06, risco=.05, cor_lado=(.625, .627, .630), asp_lado=.10, ganho=(3.6, 2.0), reto=.80),
        virabrequim=metal('ACO_FORJADO_POLIDO', (.650, .652, .655), .07, relevo=.03, risco=.03, passo_topo=120., passo_lado=120., ganho=(1.6, 1.2), reto=.85, soma=.40),
        munhao=metal('ACO_RETIFICADO', (.650, .652, .655), .06, relevo=.03, risco=.03, ganho=(1.6, 1.2), reto=.85, soma=.40),
        biela=metal('ACO_BIELA', (.610, .612, .615), .11, relevo=.05, risco=.05, passo_topo=90., passo_lado=60., ganho=(2.0, 1.4), reto=.85, soma=.35),
        parafuso=metal('ACO_PARAFUSO', (.610, .612, .615), .07, relevo=.02, ganho=(2.0, 1.6), reto=.85, soma=1.),
        pino=metal('CROMO_PINO', (.74, .75, .76), .045, relevo=.012, risco=.02, passo_lado=80., ganho=(2.2, 1.5)),
        trava=metal('ACO_MOLA', (.52, .53, .55), .12, relevo=.0, risco=.02, ganho=(2.0, 1.4)),
        azul=metal('AZUL_METALICO', (.070, .095, .44), .13, relevo=.04, risco=.04, cor_lado=(.075, .10, .40), asp_lado=.06, verniz=1., ganho=(2.0, 1.2), reto=.4),
    )
    topo_dos_parafusos(d['parafuso']); d['r_fusao'] = fusao_R(d['letra'], d['azul']); brilho_de_face(d['azul']); brilho_de_face(d['r_fusao'], d['r_fusao'].node_tree.nodes['AZUL'].outputs[0]); quinas_do_azul(d['azul']); quinas_do_azul(d['r_fusao'], d['r_fusao'].node_tree.nodes['AZUL'].outputs[0]); laterais_do_azul(d['azul']); laterais_do_azul(d['r_fusao'], d['r_fusao'].node_tree.nodes['AZUL'].outputs[0]); laterais_de_aco(d['letra']); desbota(d['azul']); desbota(d['r_fusao'])
    ganho_da_face(d['letra']); escovado(d['letra'], .30); escovado(d['r_fusao'], .22); escovado(d['azul'], .18); return d


TOPO_PARAFUSO = ((23, 0.), (24, .05), (25, .46), (26, .51), (27, .44), (28, .30), (29, .10), (30, 0.), (44, 0.), (45, .30), (46, .43), (47, .48), (50, .52), (51, .50), (52, .32), (53, .12), (54, .05), (55, 0.))


def topo_dos_parafusos(m):
    """o topo dos parafusos da esquerda espelha a parede clara do pistao A so quando a biela esta inclinada para esse lado (medido nos quadros 24 a 26 e 46 a 54)"""
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); topo = next(n for n in nt.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN' and abs(n.inputs[1].default_value - .7) < 1e-4).outputs[0]
    tc = no(nt, 'ShaderNodeTexCoord', -900, 900); s = no(nt, 'ShaderNodeSeparateXYZ', -720, 900); lig(nt, tc.outputs['Object'], s.inputs[0]); lado = _conta(nt, 'GREATER_THAN', s.outputs[1], 0., -540, 900); cima = _conta(nt, 'GREATER_THAN', s.outputs[2], 0., -540, 740)
    p.inputs['Emission Color'].default_value = (.98, 1., 1., 1); lig(nt, _conta(nt, 'MULTIPLY', _conta(nt, 'MULTIPLY', topo, lado, -360, 900), _conta(nt, 'MULTIPLY', cima, _animado(nt, 'TOPO_PARAFUSO', TOPO_PARAFUSO, -540, 1100), -360, 1060), -180, 960), p.inputs['Emission Strength'])


def quinas_do_azul(m, valor=None, cima=.42, baixo=((.50, .53, .66), .14)):
    """no azul a quina que olha para cima e quase preta e a que olha para baixo brilha um pouco mais clara que a letra (medido em MOTO e no R).
    `cima` = quanto sobra da cor; `baixo` = (cor do brilho, quanto entra); `valor` = saida da fusao aco -> azul"""
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); cor = p.inputs['Base Color'].links[0].from_socket; g = no(nt, 'ShaderNodeNewGeometry', -1500, 1500); s = no(nt, 'ShaderNodeSeparateXYZ', -1320, 1500); lig(nt, g.outputs['True Normal'], s.inputs[0])
    def sobe(k, a, b, dy):
        r = no(nt, 'ShaderNodeMapRange', -1120, 1500 + dy, interpolation_type='SMOOTHSTEP'); lig(nt, s.outputs[k], r.inputs[0]); r.inputs[1].default_value = a; r.inputs[2].default_value = b; return r.outputs[0]
    ch = _conta(nt, 'MULTIPLY', sobe(2, .40, .62, -260), _conta(nt, 'SUBTRACT', 1., sobe(2, .80, .92, -520), -920, 1240), -740, 1240)      # so as faixas de 45 graus
    if valor is not None: ch = _conta(nt, 'MULTIPLY', ch, valor, -580, 1240)
    b = no(nt, 'ShaderNodeMix', -120, 1400, data_type='RGBA'); b.label = 'QUINA_DE_BAIXO'; lig(nt, _conta(nt, 'MULTIPLY', _conta(nt, 'MULTIPLY', ch, sobe(1, -.20, -.62, 260), -420, 1500), baixo[1], -280, 1500), b.inputs[0]); lig(nt, cor, b.inputs[6]); b.inputs[7].default_value = (*baixo[0], 1)
    k = _conta(nt, 'SUBTRACT', 1., _conta(nt, 'MULTIPLY', _conta(nt, 'MULTIPLY', ch, sobe(1, .30, .62, 0), -420, 1240), 1. - cima, -280, 1240), -120, 1240); c = no(nt, 'ShaderNodeCombineColor', 60, 1240); [lig(nt, k, c.inputs[i]) for i in range(3)]
    mu = no(nt, 'ShaderNodeMix', 240, 1300, data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1.; mu.label = 'QUINA_DE_CIMA'; lig(nt, b.outputs[2], mu.inputs[6]); lig(nt, c.outputs[0], mu.inputs[7]); lig(nt, mu.outputs[2], p.inputs['Base Color'])


def laterais_do_azul(m, valor=None, quanto=.88, tinta=(.62, .66, .78), esquerda=.10, embaixo=2.4, deitada=2.6, teto=(.66, .69, .75)):
    """laterais de MOTO e do R azul: no original sao cromadas e refletem so o estudio (mapa de reflexo), sem as letras vizinhas.
    Por isso ficam quase brancas embaixo e quase pretas a esquerda (`esquerda` e `embaixo` corrigem o mapa nesses dois lados, medidos no R;
    `deitada` = lateral esquerda enquanto MOTO chega inclinado; `teto` = brilho maximo).
    O resto (1 - quanto) continua como metal comum e recebe o fogo."""
    nt = m.node_tree; o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); antes = o.inputs['Surface'].links[0].from_socket
    tc = no(nt, 'ShaderNodeTexCoord', 500, -700); e = no(nt, 'ShaderNodeTexEnvironment', 680, -700); e.image = imagem('estudio_motor.exr'); lig(nt, tc.outputs['Reflection'], e.inputs[0])
    t = no(nt, 'ShaderNodeMix', 960, -700, data_type='RGBA', blend_type='MULTIPLY'); t.inputs[0].default_value = 1.; lig(nt, e.outputs[0], t.inputs[6]); t.inputs[7].default_value = (*tinta, 1); em = no(nt, 'ShaderNodeEmission', 1140, -700)
    g = no(nt, 'ShaderNodeNewGeometry', 500, -1000); s = no(nt, 'ShaderNodeSeparateXYZ', 680, -1000); lig(nt, g.outputs['True Normal'], s.inputs[0]); r = no(nt, 'ShaderNodeMapRange', 1020, -1000, interpolation_type='SMOOTHSTEP'); lig(nt, _conta(nt, 'ABSOLUTE', s.outputs[2], x=860, y=-1000), r.inputs[0]); r.inputs[1].default_value = .40; r.inputs[2].default_value = .10; r.inputs[3].default_value = 0.; r.inputs[4].default_value = quanto
    def lado(k, a, b, dy, v):
        n = no(nt, 'ShaderNodeMapRange', 1020, dy, interpolation_type='SMOOTHSTEP'); lig(nt, s.outputs[k], n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; n.inputs[3].default_value = 1.; n.inputs[4].default_value = v; return n.outputs[0]
    fator = _conta(nt, 'MULTIPLY', lado(0, -.972, -.996, -1500, esquerda), lado(1, -.30, -.62, -1780, embaixo), 1200, -1500); inclinada = _conta(nt, 'MULTIPLY', _conta(nt, 'SUBTRACT', lado(1, .10, .24, -2060, 2.), 1., 1200, -2060), _conta(nt, 'SUBTRACT', lado(0, -.85, -.93, -2340, 2.), 1., 1200, -2340), 1360, -2060)
    fator = _conta(nt, 'MULTIPLY', fator, _conta(nt, 'ADD', _conta(nt, 'MULTIPLY', inclinada, deitada - 1., 1520, -2060), 1., 1680, -2060), 1840, -1500)
    fc = no(nt, 'ShaderNodeCombineColor', 1360, -1500); [lig(nt, fator, fc.inputs[i]) for i in range(3)]; tf = no(nt, 'ShaderNodeMix', 1040, -520, data_type='RGBA', blend_type='MULTIPLY'); tf.inputs[0].default_value = 1.; lig(nt, t.outputs[2], tf.inputs[6]); lig(nt, fc.outputs[0], tf.inputs[7])
    tm = no(nt, 'ShaderNodeMix', 1200, -520, data_type='RGBA', blend_type='DARKEN'); tm.inputs[0].default_value = 1.; lig(nt, tf.outputs[2], tm.inputs[6]); tm.inputs[7].default_value = (*teto, 1); lig(nt, tm.outputs[2], em.inputs[0])
    lp = no(nt, 'ShaderNodeLightPath', 860, -1240); q = _conta(nt, 'MULTIPLY', r.outputs[0], lp.outputs['Is Camera Ray'], 1200, -1000)
    if valor is not None: q = _conta(nt, 'MULTIPLY', q, valor, 1360, -1000)
    mx = no(nt, 'ShaderNodeMixShader', 1360, 0); mx.label = 'LATERAIS_CROMADAS'; o.location = (1560, 0); lig(nt, q, mx.inputs[0]); lig(nt, antes, mx.inputs[1]); lig(nt, em.outputs[0], mx.inputs[2]); lig(nt, mx.outputs[0], o.inputs['Surface'])


def laterais_de_aco(m, quanto=.86, placas=9, alcance=.52, faixa=40., reflete=(.585, .60, .618)):
    """laterais e quinas das letras de aco com o brilho medido no original, lido pela direcao do reflexo:
    laterais = texturas/luz_laterais.exr (na marca final);  quinas = texturas/luz_quinas_letras.exr.  As duas tem uma placa por letra.
    O relevo da usinagem desvia o reflexo e da o acabamento em 4K; o resto (1 - quanto) e metal comum e recebe o fogo."""
    nt = m.node_tree; o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); antes = o.inputs['Surface'].links[0].from_socket; bp = next((n for n in nt.nodes if n.type == 'BUMP'), None)
    g = no(nt, 'ShaderNodeNewGeometry', 300, -1000); iv = no(nt, 'ShaderNodeVectorMath', 480, -900, operation='SCALE'); iv.inputs[3].default_value = -1.; lig(nt, g.outputs['Incoming'], iv.inputs[0])
    r = no(nt, 'ShaderNodeVectorMath', 640, -900, operation='REFLECT'); lig(nt, iv.outputs[0], r.inputs[0]); lig(nt, bp.outputs[0] if bp else g.outputs['Normal'], r.inputs[1]); s = no(nt, 'ShaderNodeSeparateXYZ', 800, -900); lig(nt, r.outputs[0], s.inputs[0]); a = no(nt, 'ShaderNodeAttribute', 640, -1160, attribute_type='OBJECT', attribute_name='placa')
    def eixo(k, dy):
        q = no(nt, 'ShaderNodeMapRange', 960, dy); lig(nt, s.outputs[k], q.inputs[0]); q.inputs[1].default_value = -alcance; q.inputs[2].default_value = alcance; q.inputs[3].default_value = 0.; q.inputs[4].default_value = 1.; return _conta(nt, 'MINIMUM', _conta(nt, 'MAXIMUM', q.outputs[0], .03, 1120, dy), .97, 1260, dy)
    c = no(nt, 'ShaderNodeCombineXYZ', 1580, -900); lig(nt, _conta(nt, 'DIVIDE', _conta(nt, 'ADD', eixo(0, -800), a.outputs['Factor'] if 'Factor' in a.outputs else a.outputs['Fac'], 1400, -800), float(placas), 1500, -760), c.inputs[0]); lig(nt, eixo(1, -1060), c.inputs[1])
    t = no(nt, 'ShaderNodeTexImage', 1740, -900); t.image = imagem('luz_laterais.exr'); t.interpolation = 'Cubic'; t.extension = 'EXTEND'; lig(nt, c.outputs[0], t.inputs[0]); mu = no(nt, 'ShaderNodeMix', 2000, -900, data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1.; lig(nt, t.outputs[0], mu.inputs[6]); mu.inputs[7].default_value = (*reflete, 1); em = no(nt, 'ShaderNodeEmission', 2160, -900); lig(nt, mu.outputs[2], em.inputs[0])
    # quina: a normal suavizada muda ao longo do chanfro e o reflexo varreria o estudio; aqui a inclinacao fica fixa em 45 graus e so a direcao (x, y) e suave
    nx = no(nt, 'ShaderNodeVectorMath', 960, -1160, operation='MULTIPLY'); lig(nt, bp.outputs[0] if bp else g.outputs['Normal'], nx.inputs[0]); nx.inputs[1].default_value = (1, 1, 0); nu = no(nt, 'ShaderNodeVectorMath', 1120, -1160, operation='NORMALIZE'); lig(nt, nx.outputs[0], nu.inputs[0]); n45 = no(nt, 'ShaderNodeVectorMath', 1280, -1160, operation='MULTIPLY_ADD'); lig(nt, nu.outputs[0], n45.inputs[0]); n45.inputs[1].default_value = (.7071,) * 3; n45.inputs[2].default_value = (0, 0, .7071); r45 = no(nt, 'ShaderNodeVectorMath', 1440, -1160, operation='REFLECT'); lig(nt, iv.outputs[0], r45.inputs[0]); lig(nt, n45.outputs[0], r45.inputs[1])
    anel = fita(nt, r45.outputs[0], 1740, -1200); s45 = no(nt, 'ShaderNodeSeparateXYZ', 1600, -1400); lig(nt, r45.outputs[0], s45.inputs[0]); placa = a.outputs['Factor'] if 'Factor' in a.outputs else a.outputs['Fac']
    azi = _conta(nt, 'ADD', _conta(nt, 'DIVIDE', _conta(nt, 'ARCTAN2', s45.outputs[1], s45.outputs[0], 1760, -1400), 2 * np.pi, 1900, -1400), .5, 2040, -1400); ele = _conta(nt, 'ADD', _conta(nt, 'DIVIDE', _conta(nt, 'ARCSINE', s45.outputs[2], x=1760, y=-1560), 2 * np.radians(faixa), 1900, -1560), .5, 2040, -1560)
    c45 = no(nt, 'ShaderNodeCombineXYZ', 2300, -1400); lig(nt, azi, c45.inputs[0]); lig(nt, _conta(nt, 'DIVIDE', _conta(nt, 'ADD', placa, _conta(nt, 'MINIMUM', _conta(nt, 'MAXIMUM', ele, .03, 2100, -1700), .97, 2180, -1700), 2240, -1560), float(placas), 2300, -1560), c45.inputs[1])
    tq = no(nt, 'ShaderNodeTexImage', 2460, -1400); tq.image = imagem('luz_quinas_letras.exr'); tq.interpolation = 'Cubic'; tq.extension = 'REPEAT'; lig(nt, c45.outputs[0], tq.inputs[0]); cq = no(nt, 'ShaderNodeMix', 1880, -1100, data_type='RGBA'); lig(nt, t.outputs[0], cq.inputs[6]); lig(nt, tq.outputs[0], cq.inputs[7]); lig(nt, cq.outputs[2], mu.inputs[6])
    z = no(nt, 'ShaderNodeSeparateXYZ', 480, -1300); lig(nt, g.outputs['True Normal'], z.inputs[0]); w = no(nt, 'ShaderNodeMapRange', 800, -1300, interpolation_type='SMOOTHSTEP'); lig(nt, _conta(nt, 'ABSOLUTE', z.outputs[2], x=640, y=-1300), w.inputs[0]); w.inputs[1].default_value = .40; w.inputs[2].default_value = .10; w.inputs[3].default_value = 0.; w.inputs[4].default_value = quanto
    lp = no(nt, 'ShaderNodeLightPath', 800, -1560); parede = _conta(nt, 'MULTIPLY', w.outputs[0], _animado(nt, 'PAREDES', PAREDES, 1000, -1500), 1000, -1300)
    def sobe(a, b, dy): n = no(nt, 'ShaderNodeMapRange', 800, dy, interpolation_type='SMOOTHSTEP'); lig(nt, z.outputs[2], n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
    chanfro = _conta(nt, 'MULTIPLY', sobe(.30, .45, -1760), _conta(nt, 'SUBTRACT', 1., sobe(.86, .97, -2020), 960, -2020), 1100, -1760); lig(nt, chanfro, cq.inputs[0]); quina = _conta(nt, 'MULTIPLY', _conta(nt, 'MULTIPLY', chanfro, anel.outputs['Onde'], 1240, -1760), quanto, 1380, -1760)
    q = _conta(nt, 'MULTIPLY', _conta(nt, 'ADD', parede, quina, 1520, -1400), lp.outputs['Is Camera Ray'], 1660, -1400)
    mx = no(nt, 'ShaderNodeMixShader', 2340, 0); mx.label = 'LATERAIS_E_QUINAS_MEDIDAS'; o.location = (2540, 0); lig(nt, q, mx.inputs[0]); lig(nt, antes, mx.inputs[1]); lig(nt, em.outputs[0], mx.inputs[2]); lig(nt, mx.outputs[0], o.inputs['Surface'])


def fusao_R(aco, azul):
    """R compartilhado: o R de aco de VANGUARDA vira o R azul de MOTOR (mesma peca, mesma posicao, como no original)"""
    import vmt_base as B
    m = aco.copy(); m.name = 'R_ACO_PARA_AZUL'; m.use_fake_user = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); pa = next(n for n in azul.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    v = no(nt, 'ShaderNodeValue', -900, 520); v.label = v.name = 'AZUL'; v.outputs[0].default_value = 0.
    for f, x in ((B.R_AZUL[0], 0.), (B.R_AZUL[1], 1.)): v.outputs[0].default_value = x; v.outputs[0].keyframe_insert('default_value', frame=f)
    c = no(nt, 'ShaderNodeMix', -260, 420, data_type='RGBA'); lig(nt, v.outputs[0], c.inputs[0]); c.inputs[6].default_value = p.inputs['Base Color'].default_value; 
    orig = pa.inputs['Base Color'].links[0].from_node if pa.inputs['Base Color'].is_linked else None
    if orig is not None:      # azul: lateral mais escura que a face
        lt = no(nt, 'ShaderNodeMix', -520, 520, data_type='RGBA'); tp = next(n for n in nt.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN' and abs(n.inputs[1].default_value - .7) < 1e-4); lig(nt, tp.outputs[0], lt.inputs[0]); lt.inputs[6].default_value = orig.inputs[6].default_value; lt.inputs[7].default_value = orig.inputs[7].default_value; lig(nt, lt.outputs[2], c.inputs[7])
    else: c.inputs[7].default_value = pa.inputs['Base Color'].default_value
    lig(nt, c.outputs[2], p.inputs['Base Color'])
    tp = next(n for n in nt.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN' and abs(n.inputs[1].default_value - .7) < 1e-4); lig(nt, _conta(nt, 'MULTIPLY', v.outputs[0], tp.outputs[0], -300, 420), p.inputs['Coat Weight']); p.inputs['Coat Roughness'].default_value = pa.inputs['Coat Roughness'].default_value; p.inputs['Coat IOR'].default_value = pa.inputs['Coat IOR'].default_value
    mu = next(n for n in nt.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY'); ma = next(n for n in azul.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY')
    d = no(nt, 'ShaderNodeMix', -260, 640, data_type='RGBA'); lig(nt, v.outputs[0], d.inputs[0]); d.inputs[6].default_value = mu.inputs[7].default_value; d.inputs[7].default_value = ma.inputs[7].default_value; lig(nt, d.outputs[2], mu.inputs[7]); return m


def brilho_de_face(m, valor=None):
    """luz medida na face das letras azuis: no original o M brilha no canto de cima, o segundo O e o R no canto de baixo a direita.
    Le os quatro cantos de cada objeto (`brilho_be`, `brilho_bd`, `brilho_te`, `brilho_td`, RGB linear); `valor` = saida da fusao aco -> azul."""
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); lig(nt, _cantos(nt, 'brilho', -1300, 1000), p.inputs['Emission Color'])
    g = no(nt, 'ShaderNodeNewGeometry', -720, 820); sn = no(nt, 'ShaderNodeSeparateXYZ', -540, 820); lig(nt, g.outputs['Normal'], sn.inputs[0]); mr = no(nt, 'ShaderNodeMapRange', -360, 820, interpolation_type='SMOOTHSTEP'); lig(nt, sn.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = .80; mr.inputs[2].default_value = .995
    lig(nt, mr.outputs[0] if valor is None else _conta(nt, 'MULTIPLY', mr.outputs[0], valor, -180, 820), p.inputs['Emission Strength'])


def _cantos(nt, nome, x, y):
    """cor que varia pela face, lida de quatro propriedades do objeto (nome_be, nome_bd, nome_te, nome_td)"""
    tc = no(nt, 'ShaderNodeTexCoord', x, y); s = no(nt, 'ShaderNodeSeparateXYZ', x + 180, y); lig(nt, tc.outputs['Generated'], s.inputs[0]); a = {n: no(nt, 'ShaderNodeAttribute', x + 180, y + 160 + 160 * i, attribute_type='OBJECT', attribute_name=nome + '_' + n).outputs['Color'] for i, n in enumerate(('be', 'bd', 'te', 'td'))}
    def mistura(f, u, v, dx, dy): mx = no(nt, 'ShaderNodeMix', x + dx, y + dy, data_type='RGBA'); lig(nt, f, mx.inputs[0]); lig(nt, u, mx.inputs[6]); lig(nt, v, mx.inputs[7]); return mx.outputs[2]
    return mistura(s.outputs[1], mistura(s.outputs[0], a['be'], a['bd'], 400, 100), mistura(s.outputs[0], a['te'], a['td'], 400, 300), 620, 100)


def ganho_da_face(m):
    """acerto fino da claridade de cada letra de aco na marca pronta: propriedades `ganho_*` do objeto; entra junto com as laterais medidas"""
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); topo = next(n for n in nt.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN' and abs(n.inputs[1].default_value - .7) < 1e-4).outputs[0]; g = _cantos(nt, 'ganho', -900, 2900)
    w = no(nt, 'ShaderNodeMix', -40, 2900, data_type='RGBA'); lig(nt, _conta(nt, 'MULTIPLY', topo, _animado(nt, 'GANHO_DA_FACE', PAREDES, -400, 2700), -200, 2760), w.inputs[0]); w.inputs[6].default_value = (1, 1, 1, 1); lig(nt, g, w.inputs[7]); mu = no(nt, 'ShaderNodeMix', 160, 2900, data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1.; b = p.inputs['Base Color']
    if b.is_linked: lig(nt, b.links[0].from_socket, mu.inputs[6])
    else: mu.inputs[6].default_value = b.default_value
    lig(nt, w.outputs[2], mu.inputs[7]); lig(nt, mu.outputs[2], b)


def escovado(m, forca, escala=(.55, 15., .55)):
    """marcas de lixa em varias larguras nas faces de frente: clareiam e escurecem o metal em torno da mesma media (a cor medida nao muda)"""
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); topo = next(n for n in nt.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN' and abs(n.inputs[1].default_value - .7) < 1e-4).outputs[0]
    tc = no(nt, 'ShaderNodeTexCoord', -900, 2300); mp = no(nt, 'ShaderNodeMapping', -720, 2300); mp.inputs['Scale'].default_value = escala; lig(nt, tc.outputs['Object'], mp.inputs[0]); n = no(nt, 'ShaderNodeTexNoise', -540, 2300, noise_dimensions='3D')
    for k, v in (('Scale', 1.), ('Detail', 6.), ('Roughness', .68)): n.inputs[k].default_value = v
    lig(nt, mp.outputs[0], n.inputs['Vector']); f = _conta(nt, 'ADD', _conta(nt, 'MULTIPLY', _conta(nt, 'MULTIPLY', _conta(nt, 'SUBTRACT', n.outputs[0], .5, -360, 2300), 2. * forca, -200, 2300), topo, -40, 2300), 1., 120, 2300); c = no(nt, 'ShaderNodeCombineColor', 280, 2300); [lig(nt, f, c.inputs[i]) for i in range(3)]
    mu = no(nt, 'ShaderNodeMix', 460, 2300, data_type='RGBA', blend_type='MULTIPLY'); mu.label = mu.name = 'ESCOVADO'; mu.inputs[0].default_value = 1.; mu.clamp_result = False; b = p.inputs['Base Color']
    if b.is_linked: lig(nt, b.links[0].from_socket, mu.inputs[6])
    else: mu.inputs[6].default_value = b.default_value
    lig(nt, c.outputs[0], mu.inputs[7]); lig(nt, mu.outputs[2], b)


DESBOTA = ((238, 304), (2.30, 1.98, .92), (1.42, 1.34, .96))      # quadros; quanto cada canal da cor muda no fim; idem para a luz da face


def desbota(m):
    """no original o azul de MOTOR perde saturacao em linha reta durante a sustentacao (quadros 240 a 304): vermelho e verde sobem, azul cai um pouco"""
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); (a, b), cor, luz = DESBOTA; t = _animado(nt, 'DESBOTA', [(int(round(a + (b - a) * i / 6.)), i / 6.) for i in range(7)], 60, 1700)
    for i, (entrada, ganho) in enumerate((('Base Color', cor), ('Emission Color', luz))):
        g = no(nt, 'ShaderNodeMix', 260, 1700 + 240 * i, data_type='RGBA'); lig(nt, t, g.inputs[0]); g.inputs[6].default_value = (1, 1, 1, 1); g.inputs[7].default_value = (*ganho, 1); g.clamp_result = False
        mu = no(nt, 'ShaderNodeMix', 460, 1700 + 240 * i, data_type='RGBA', blend_type='MULTIPLY'); mu.label = 'DESBOTA'; mu.inputs[0].default_value = 1.; lig(nt, p.inputs[entrada].links[0].from_socket, mu.inputs[6]); lig(nt, g.outputs[2], mu.inputs[7]); lig(nt, mu.outputs[2], p.inputs[entrada])
