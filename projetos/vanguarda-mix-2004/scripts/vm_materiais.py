"""Materiais: prata (metal real, PBR) e MIX (cor animada recuperada do video + metal da mesma cor)."""
import bpy, os, math

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ULTIMO_MAPA = 182                       # depois deste quadro o logotipo esta parado: repete o ultimo mapa


def imagem(caminho, cor=True, seq=False):
    im = bpy.data.images.load(caminho, check_existing=not seq); im.colorspace_settings.name = 'Linear Rec.709' if cor == 'linear' else 'sRGB' if cor else 'Non-Color'
    if seq: im.source = 'SEQUENCE'
    return im


def no(nt, tipo, x=0, y=0, nome=None, **k):
    n = nt.nodes.new(tipo); n.location = (x, y)
    if nome: n.name = n.label = nome
    for a, b in k.items(): setattr(n, a, b)
    return n


def mat(nt, op, a, b=None, x=0, y=0, nome=None, clamp=False):
    n = no(nt, 'ShaderNodeMath', x, y, nome, operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def mapa_animado(nt, pasta, prefixo, x=0, y=0, nome=None):
    """textura de ambiente com 1 imagem por quadro (1..182), projecao equiretangular em coordenadas do mundo"""
    t = no(nt, 'ShaderNodeTexEnvironment', x, y, nome); t.image = imagem(os.path.join(RAIZ, 'texturas', pasta, prefixo + '_0001.exr'), 'linear', True); t.interpolation = 'Cubic'
    u = t.image_user; u.frame_start = 1; u.frame_duration = ULTIMO_MAPA; u.frame_offset = 0; u.use_cyclic = False; u.use_auto_refresh = True; return t


def novo(nome):
    m = bpy.data.materials.new(nome); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = 'NONE'; return m, m.node_tree          # as letras nao iluminam umas as outras por luz direta: so por reflexo (render bem mais rapido)


def grupo_reflexo_somado():
    """Reflexo de uma letra na outra, como no original: ele e SOMADO ao ambiente (medido no video: brilho = ambiente x 1,0 + letra x ~0,45), nao substitui.
    Para raios de reflexo a letra vira 'transparente + Forca x material'. So a primeira superficie de frente conta (sem efeito raio-x)."""
    g = bpy.data.node_groups.get('REFLEXO_ENTRE_LETRAS')
    if g: return g
    g = bpy.data.node_groups.new('REFLEXO_ENTRE_LETRAS', 'ShaderNodeTree'); g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); s = g.interface.new_socket('Forca', in_out='INPUT', socket_type='NodeSocketFloat'); s.default_value = .45; s.min_value = 0; s.max_value = 1
    g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader'); i = no(g, 'NodeGroupInput', -700, 0); o = no(g, 'NodeGroupOutput', 700, 0); lp = no(g, 'ShaderNodeLightPath', -700, 500); ge = no(g, 'ShaderNodeNewGeometry', -700, 250)
    frente = mat(g, 'SUBTRACT', 1., ge.outputs['Backfacing'], -500, 250); primeira = mat(g, 'LESS_THAN', lp.outputs['Transparent Depth'], .5, -500, 420); k = mat(g, 'MULTIPLY', mat(g, 'MULTIPLY', frente, primeira, -300, 330), i.outputs['Forca'], -130, 250, 'Forca do reflexo')
    fr = no(g, 'ShaderNodeMixShader', 60, 100, 'Letra x forca'); g.links.new(k, fr.inputs[0]); g.links.new(i.outputs['Shader'], fr.inputs[2]); tr = no(g, 'ShaderNodeBsdfTransparent', 60, -80); ad = no(g, 'ShaderNodeAddShader', 260, 30, 'Soma'); g.links.new(fr.outputs[0], ad.inputs[0]); g.links.new(tr.outputs[0], ad.inputs[1])
    mx = no(g, 'ShaderNodeMixShader', 480, 0); g.links.new(lp.outputs['Is Glossy Ray'], mx.inputs[0]); g.links.new(i.outputs['Shader'], mx.inputs[1]); g.links.new(ad.outputs[0], mx.inputs[2]); g.links.new(mx.outputs[0], o.inputs[0]); return g


def saida(nt, sh, forca, x=900):
    g = no(nt, 'ShaderNodeGroup', x, 0, 'Reflexo entre letras'); g.node_tree = grupo_reflexo_somado(); g.inputs['Forca'].default_value = forca; nt.links.new(sh, g.inputs[0]); o = no(nt, 'ShaderNodeOutputMaterial', x + 220, 0); nt.links.new(g.outputs[0], o.inputs[0])


def riscos(nt, escala=3., x=-900, y=-300):
    """micro-riscos (textura gerada por gerar_texturas.py) -> (cinza 0..1)"""
    uv = no(nt, 'ShaderNodeUVMap', x, y); uv.uv_map = 'UVMap'; mp = no(nt, 'ShaderNodeMapping', x + 180, y); mp.inputs['Scale'].default_value = (escala, escala, escala); t = no(nt, 'ShaderNodeTexImage', x + 380, y, 'Micro-riscos'); t.image = imagem(os.path.join(RAIZ, 'texturas', 'metal_riscos.png'), False); nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0]); return t.outputs[0]


def caixas_de_luz(nt, x=-900, y=500):
    """refletores virtuais vistos so pelo chanfro. No original a borda de cima acende e a de baixo fica escura: caixa grande no alto, duas menores nos lados"""
    rf = no(nt, 'ShaderNodeTexCoord', x, y); s = None
    for i, (d, a, b, k) in enumerate((((.05, -.15, 1.), 38, 14, 1.), ((1., -.2, .15), 24, 8, .45), ((-.85, -.25, .5), 22, 8, .55))):
        n = math.sqrt(sum(c * c for c in d)); v = no(nt, 'ShaderNodeVectorMath', x + 200, y - i * 160, operation='DOT_PRODUCT'); v.inputs[1].default_value = [c / n for c in d]; nt.links.new(rf.outputs['Reflection'], v.inputs[0])
        r = no(nt, 'ShaderNodeMapRange', x + 380, y - i * 160); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = math.cos(math.radians(a)); r.inputs[2].default_value = math.cos(math.radians(b)); r.inputs[4].default_value = k; nt.links.new(v.outputs['Value'], r.inputs[0]); s = r.outputs[0] if s is None else mat(nt, 'ADD', s, r.outputs[0], x + 560, y - i * 160)
    return s


def prata(nome, rug=.06, cor=(.97, .975, .985), brilho=0., forca=.30, risco=.02, difuso=.15):
    """cromo polido (PBR metalico) com micro-riscos na rugosidade. A luz direta do flash entra por um difuso que so existe enquanto o flash esta aceso (fora dele so geraria ruido)"""
    m, nt = novo(nome); r = riscos(nt); p = no(nt, 'ShaderNodeBsdfPrincipled', 200, 100, 'Cromo'); p.inputs['Metallic'].default_value = 1; p.inputs['Base Color'].default_value = (*cor, 1); ru = no(nt, 'ShaderNodeMapRange', -200, -200, 'Rugosidade'); ru.inputs[3].default_value = rug - risco; ru.inputs[4].default_value = rug + risco; nt.links.new(r, ru.inputs[0]); nt.links.new(ru.outputs[0], p.inputs['Roughness'])
    if brilho: p.inputs['Emission Color'].default_value = (.95, .97, 1, 1); nt.links.new(mat(nt, 'MULTIPLY', caixas_de_luz(nt), brilho, 0, 400, 'Brilho do chanfro'), p.inputs['Emission Strength'])
    ac = no(nt, 'ShaderNodeValue', 200, -500, 'Flash aceso'); ac.outputs[0].default_value = 1.; cd = no(nt, 'ShaderNodeCombineColor', 380, -450); k = mat(nt, 'MULTIPLY', ac.outputs[0], difuso, 290, -600)
    for i in range(3): nt.links.new(k, cd.inputs[i])
    df = no(nt, 'ShaderNodeBsdfDiffuse', 550, -250, 'Luz direta (flash)'); nt.links.new(cd.outputs[0], df.inputs[0]); sm = no(nt, 'ShaderNodeAddShader', 740, 0); nt.links.new(p.outputs[0], sm.inputs[0]); nt.links.new(df.outputs[0], sm.inputs[1])
    saida(nt, sm.outputs[0], forca, 950); return m


def _espelha(nt, normal, x, y):
    """direcao refletida pela normal dada (o no Reflection usa sempre a normal da propria superficie)"""
    ge = no(nt, 'ShaderNodeNewGeometry', x, y); inv = no(nt, 'ShaderNodeVectorMath', x + 180, y, operation='SCALE'); inv.inputs['Scale'].default_value = -1; nt.links.new(ge.outputs['Incoming'], inv.inputs[0]); r = no(nt, 'ShaderNodeVectorMath', x + 360, y, operation='REFLECT'); nt.links.new(inv.outputs[0], r.inputs[0]); nt.links.new(normal, r.inputs[1]); return r.outputs[0]


def _cor_do_chanfro(nt):
    """chanfro das letras do MIX: cor da frente com um pouco da cor da lateral, no mesmo ponto (como uma quina pintada de verdade)"""
    ge = no(nt, 'ShaderNodeNewGeometry', -2100, 0); ei = no(nt, 'ShaderNodeVectorTransform', -2100, -250, vector_type='NORMAL', convert_from='OBJECT', convert_to='WORLD'); ei.inputs[0].default_value = (0, 0, 1); vm = lambda op, x, y: no(nt, 'ShaderNodeVectorMath', x, y, operation=op); L = nt.links.new
    dt = vm('DOT_PRODUCT', -1900, -100); L(ge.outputs['Normal'], dt.inputs[0]); L(ei.outputs[0], dt.inputs[1]); sg = mat(nt, 'SIGN', dt.outputs['Value'], None, -1720, -50); fr = vm('SCALE', -1550, -150); L(ei.outputs[0], fr.inputs[0]); L(sg, fr.inputs['Scale'])          # normal da frente (ou do verso)
    pj = vm('SCALE', -1720, -300); L(ei.outputs[0], pj.inputs[0]); L(dt.outputs['Value'], pj.inputs['Scale']); su = vm('SUBTRACT', -1550, -350); L(ge.outputs['Normal'], su.inputs[0]); L(pj.outputs[0], su.inputs[1]); la = vm('NORMALIZE', -1380, -350); L(su.outputs[0], la.inputs[0])          # normal da lateral
    A = mapa_animado(nt, 'mix_frente', 'mix_frente', -700, 100, 'Cor da frente'); B = mapa_animado(nt, 'mix_lateral', 'mix_lateral', -700, -200, 'Cor da lateral'); L(_espelha(nt, fr.outputs[0], -1300, 100), A.inputs[0]); L(_espelha(nt, la.outputs[0], -1300, -200), B.inputs[0]); mi = no(nt, 'ShaderNodeMixRGB', -500, 0, 'Frente x lateral'); mi.inputs[0].default_value = .15; L(A.outputs[0], mi.inputs[1]); L(B.outputs[0], mi.inputs[2]); return mi.outputs[0]


def _driver(alvo, caminho, ob, prop, expr='v'):
    dr = alvo.driver_add(caminho).driver; dr.type = 'SCRIPTED'; v = dr.variables.new(); v.name = 'v'; v.targets[0].id = ob; v.targets[0].data_path = '["%s"]' % prop; dr.expression = expr


def colorido(nome, logo, pasta, brilho=0., forca=.45, rug=.07, ganho=1.12):
    """Letras do MIX = cor animada medida no video (mapa de reflexo, como o slot Reflection Map do 3D da epoca) misturada com METAL da mesma cor.
    LOGO["metal_mix"] controla a mistura: 0 = so a cor de 2004, 0.5 = pedido do cliente, 1 = metal colorido puro. pasta=None: chanfro"""
    m, nt = novo(nome); L = nt.links.new
    if pasta: tc = no(nt, 'ShaderNodeTexCoord', -900, 0); t = mapa_animado(nt, pasta, pasta, -700, 0, 'Cor animada'); L(tc.outputs['Reflection'], t.inputs[0]); cor = t.outputs[0]
    else: cor = _cor_do_chanfro(nt)
    hs = no(nt, 'ShaderNodeHueSaturation', -400, 0, 'Ajuste de cor'); hs.inputs['Value'].default_value = 1. if pasta else .88; L(cor, hs.inputs['Color']); em = no(nt, 'ShaderNodeEmission', 0, 100, 'Cor de 2004'); _driver(em.inputs[1], 'default_value', logo, 'metal_mix', '%g*(1+0.6*v)' % ganho);          # o metal rouba cor onde reflete escuro: a base compensa e o brilho medio continua o de 2004
    L(hs.outputs[0], em.inputs[0])
    if brilho:
        c = caixas_de_luz(nt); cl = no(nt, 'ShaderNodeMixRGB', -200, 200, 'Clareia borda', blend_type='MIX'); cl.inputs[2].default_value = (.92, .90, 1., 1); L(hs.outputs[0], cl.inputs[1]); L(mat(nt, 'MULTIPLY', c, brilho, -350, 350, 'Brilho do chanfro', True), cl.inputs[0]); L(cl.outputs[0], em.inputs[0])
    sp = no(nt, 'ShaderNodeSeparateColor', -400, -300); L(hs.outputs[0], sp.inputs[0]); mxc = mat(nt, 'ADD', mat(nt, 'MAXIMUM', mat(nt, 'MAXIMUM', sp.outputs[0], sp.outputs[1], -230, -300), sp.outputs[2], -80, -300), .02, 60, -300); dv = no(nt, 'ShaderNodeVectorMath', 200, -250, 'Cor pura do metal', operation='DIVIDE'); L(hs.outputs[0], dv.inputs[0]); L(mxc, dv.inputs[1])          # so o matiz: quem da o claro e o escuro e o reflexo
    p = no(nt, 'ShaderNodeBsdfPrincipled', 380, -150, 'Metal colorido'); p.inputs['Metallic'].default_value = 1; L(dv.outputs[0], p.inputs['Base Color']); ru = no(nt, 'ShaderNodeMapRange', 200, -500, 'Rugosidade'); ru.inputs[3].default_value = rug - .02; ru.inputs[4].default_value = rug + .03; L(riscos(nt), ru.inputs[0]); L(ru.outputs[0], p.inputs['Roughness'])
    mx = no(nt, 'ShaderNodeMixShader', 680, 0, 'METAL DO MIX'); _driver(mx.inputs[0], 'default_value', logo, 'metal_mix'); L(em.outputs[0], mx.inputs[1]); L(p.outputs[0], mx.inputs[2]); saida(nt, mx.outputs[0], forca); return m


def aplicar(objs, prata_letras, logo, metal_mix=.5):
    logo['metal_mix'] = float(metal_mix); logo.id_properties_ui('metal_mix').update(min=0., max=1., description='Metal das letras do MIX: 0 = so a cor de 2004, 1 = metal colorido puro')
    P = [prata('PRATA_FRENTE'), prata('PRATA_LATERAL', .05), prata('PRATA_CHANFRO', .07, (.9, .91, .93), .30)]
    M = [colorido('MIX_FRENTE', logo, 'mix_frente'), colorido('MIX_LATERAL', logo, 'mix_lateral'), colorido('MIX_CHANFRO', logo, None, .75)]
    for L, o in objs.items():
        for i, m in enumerate(P if L in prata_letras else M): o.data.materials[i] = m
    v = bpy.data.materials.get('_vazio')
    if v: bpy.data.materials.remove(v)
    return P, M
