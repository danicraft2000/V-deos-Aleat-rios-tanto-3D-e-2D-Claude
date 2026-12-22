"""Materiais: prata (metal real, PBR) e MIX (cor animada recuperada do video + verniz com reflexo real)."""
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
    m = bpy.data.materials.new(nome); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree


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


def prata(nome, rug=.045, cor=(.97, .975, .985), brilho=0., forca=.30, risco=.02, acetinado=.09, difuso=.15):
    """cromo escovado: lobulo nitido (espelho) + um pouco de lobulo aberto (acetinado) + micro-riscos"""
    m, nt = novo(nome); r = riscos(nt); mx = no(nt, 'ShaderNodeMixShader', 550, 0, 'Acetinado'); ac = no(nt, 'ShaderNodeMapRange', 330, 330, 'Quantidade de acetinado'); ac.inputs[3].default_value = acetinado * .15; ac.inputs[4].default_value = acetinado * 1.85; nt.links.new(r, ac.inputs[0]); nt.links.new(ac.outputs[0], mx.inputs[0])
    bp = no(nt, 'ShaderNodeBump', 0, -420, 'Relevo dos riscos'); bp.inputs['Strength'].default_value = .0015; bp.inputs['Distance'].default_value = .002; nt.links.new(r, bp.inputs['Height'])
    for i, (nm, q, dq) in enumerate((('Metal nitido', rug, risco), ('Metal acetinado', .32, .06))):
        p = no(nt, 'ShaderNodeBsdfPrincipled', 200, 100 - 500 * i, nm); p.inputs['Metallic'].default_value = 1; p.inputs['Base Color'].default_value = (*cor, 1); ru = no(nt, 'ShaderNodeMapRange', -200, -200 - 300 * i, 'Rugosidade ' + nm); ru.inputs[3].default_value = q - dq; ru.inputs[4].default_value = q + dq
        nt.links.new(r, ru.inputs[0]); nt.links.new(ru.outputs[0], p.inputs['Roughness']); nt.links.new(bp.outputs[0], p.inputs['Normal']); nt.links.new(p.outputs[0], mx.inputs[1 + i])
        if brilho: p.inputs['Emission Color'].default_value = (.95, .97, 1, 1); nt.links.new(mat(nt, 'MULTIPLY', caixas_de_luz(nt), brilho, 0, 400, 'Brilho do chanfro'), p.inputs['Emission Strength'])
    df = no(nt, 'ShaderNodeBsdfDiffuse', 550, -250, 'Luz direta (flash)'); df.inputs[0].default_value = (difuso, difuso, difuso, 1); sm = no(nt, 'ShaderNodeAddShader', 740, 0); nt.links.new(mx.outputs[0], sm.inputs[0]); nt.links.new(df.outputs[0], sm.inputs[1])
    saida(nt, sm.outputs[0], forca, 950); return m


def colorido(nome, pasta, prefixo, verniz=.02, brilho=0., forca=.45, ganho=1., base=1.):
    """cor medida no video (mapa de reflexo animado, como o slot Reflection Map do 3D da epoca) + verniz que reflete a cena de verdade"""
    m, nt = novo(nome); tc = no(nt, 'ShaderNodeTexCoord', -900, 0); t = mapa_animado(nt, pasta, prefixo, -700, 0, 'Cor animada'); nt.links.new(tc.outputs['Reflection'], t.inputs[0])
    hs = no(nt, 'ShaderNodeHueSaturation', -400, 0, 'Ajuste de cor'); hs.inputs['Saturation'].default_value = 1.; nt.links.new(t.outputs[0], hs.inputs['Color']); em = no(nt, 'ShaderNodeEmission', 0, 100, 'Cor'); nt.links.new(hs.outputs[0], em.inputs[0]); em.inputs[1].default_value = ganho
    hs.inputs['Value'].default_value = base
    if brilho:
        c = caixas_de_luz(nt); cl = no(nt, 'ShaderNodeMixRGB', -200, 200, 'Clareia borda', blend_type='MIX'); cl.inputs[2].default_value = (.92, .90, 1., 1); nt.links.new(hs.outputs[0], cl.inputs[1]); nt.links.new(mat(nt, 'MULTIPLY', c, brilho, -350, 350, 'Brilho do chanfro', True), cl.inputs[0]); nt.links.new(cl.outputs[0], em.inputs[0])
    gl = no(nt, 'ShaderNodeBsdfGlossy', 0, -150, 'Verniz'); ru = no(nt, 'ShaderNodeMapRange', -200, -300); ru.inputs[3].default_value = .03; ru.inputs[4].default_value = .11; nt.links.new(riscos(nt), ru.inputs[0]); nt.links.new(ru.outputs[0], gl.inputs['Roughness'])
    lw = no(nt, 'ShaderNodeLayerWeight', -200, 450); lw.inputs[0].default_value = .35; k = mat(nt, 'ADD', mat(nt, 'MULTIPLY', lw.outputs['Fresnel'], .28, 0, 450), verniz, 180, 450, 'Forca do verniz', True); mx = no(nt, 'ShaderNodeMixShader', 400, 0); nt.links.new(k, mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); saida(nt, mx.outputs[0], forca); return m


def aplicar(objs, prata_letras):
    P = [prata('PRATA_FRENTE'), prata('PRATA_LATERAL', .035), prata('PRATA_CHANFRO', .06, (.9, .91, .93), .30, .30, .02, .3)]
    M = [colorido('MIX_FRENTE', 'mix_frente', 'mix_frente'), colorido('MIX_LATERAL', 'mix_lateral', 'mix_lateral'), colorido('MIX_CHANFRO', 'mix_frente', 'mix_frente', .05, .75, base=.7)]
    for L, o in objs.items():
        for i, m in enumerate(P if L in prata_letras else M): o.data.materials[i] = m
    v = bpy.data.materials.get('_vazio')
    if v: bpy.data.materials.remove(v)
    return P, M
