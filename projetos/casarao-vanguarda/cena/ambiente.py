"""Céu físico, sol, névoa de distância, terreno do Vale do Paraíba e a Serra da Mantiqueira ao fundo."""
import math
import random

import bpy
from mathutils import Vector, noise

from . import base, materiais as M


def configurar_render(largura=1920, altura=1080, amostras=64, limiar=0.02, fps=24, exposicao=0.0,
                      contraste='AgX - Medium High Contrast', persistente=False):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = amostras
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = limiar
    cy.adaptive_min_samples = 0
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    try:
        cy.denoising_prefilter = 'ACCURATE'
        cy.denoising_quality = 'HIGH'
    except Exception:
        pass
    cy.max_bounces = 8
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 4
    cy.transmission_bounces = 8
    cy.transparent_max_bounces = 16
    cy.volume_bounces = 0
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    cy.sample_clamp_direct = 0.0
    cy.sample_clamp_indirect = 8.0
    cy.use_animated_seed = True
    cy.tile_size = 2048
    sc.render.use_persistent_data = persistente
    sc.render.resolution_x = largura
    sc.render.resolution_y = altura
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 15
    vs = sc.view_settings
    try:
        vs.view_transform = 'AgX'
        vs.look = contraste
    except TypeError:
        pass
    vs.exposure = exposicao
    return sc


def ceu(elevacao=12.0, rotacao=200.0, forca=1.0, intensidade_sol=1.0, poeira=1.2, ar=1.0, ozonio=1.0,
        tamanho_sol=0.6):
    """Céu com espalhamento múltiplo (modelo físico do Blender 5). Ângulos em graus.

    rotacao: 0 = sol vindo do norte (+Y); 90 = do leste (+X); 180 = do sul; 270 = do oeste.
    """
    sc = bpy.context.scene
    w = bpy.data.worlds.new('Ceu')
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'MULTIPLE_SCATTERING'
    except TypeError:
        sky.sky_type = 'NISHITA'
    sky.sun_disc = True
    sky.sun_size = math.radians(tamanho_sol)
    sky.sun_intensity = intensidade_sol
    sky.sun_elevation = math.radians(elevacao)
    sky.sun_rotation = math.radians(rotacao)
    sky.altitude = 600.0
    sky.air_density = ar
    sky.aerosol_density = poeira
    sky.ozone_density = ozonio
    nt.links.new(sky.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = forca
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    try:
        w.cycles.sampling_method = 'MANUAL'
        w.cycles.sample_map_resolution = 2048
    except Exception:
        pass
    return w, sky


def direcao_sol(elevacao, rotacao):
    """Vetor que aponta para o sol (mesma convenção do céu acima)."""
    e, r = math.radians(elevacao), math.radians(rotacao)
    return Vector((math.cos(e) * math.sin(r), math.cos(e) * math.cos(r), math.sin(e)))


def mat_nevoa(nome, mat_base_fn, cor_nevoa=(0.55, 0.65, 0.78), distancia=3500.0, forca_nevoa=1.0):
    """Envolve um material com 'perspectiva aérea': quanto mais longe da câmera, mais azulado."""
    m = mat_base_fn()
    if m.get('nevoa'):
        return m
    nt = m.node_tree
    saida = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
    original = saida.inputs['Surface'].links[0].from_socket
    lp = nt.nodes.new('ShaderNodeLightPath')
    cam = nt.nodes.new('ShaderNodeCameraData')
    div = nt.nodes.new('ShaderNodeMath')
    div.operation = 'DIVIDE'
    nt.links.new(cam.outputs['View Distance'], div.inputs[0])
    div.inputs[1].default_value = distancia
    ex = nt.nodes.new('ShaderNodeMath')
    ex.operation = 'MULTIPLY'
    nt.links.new(div.outputs[0], ex.inputs[0])
    ex.inputs[1].default_value = -1.0
    ep = nt.nodes.new('ShaderNodeMath')
    ep.operation = 'EXPONENT'
    nt.links.new(ex.outputs[0], ep.inputs[0])
    um = nt.nodes.new('ShaderNodeMath')
    um.operation = 'SUBTRACT'
    um.inputs[0].default_value = 1.0
    nt.links.new(ep.outputs[0], um.inputs[1])
    # só raios de câmera recebem névoa
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(um.outputs[0], mul.inputs[0])
    nt.links.new(lp.outputs['Is Camera Ray'], mul.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*cor_nevoa, 1)
    em.inputs['Strength'].default_value = forca_nevoa
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mx.inputs[0])
    nt.links.new(original, mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], saida.inputs['Surface'])
    m['nevoa'] = True
    m['nevoa_emissao'] = em.name
    return m


def ajustar_nevoa(cor, forca=1.0):
    """Atualiza a cor/força da névoa de todos os materiais com névoa (muda com a hora do dia)."""
    for m in bpy.data.materials:
        if m.get('nevoa'):
            em = m.node_tree.nodes.get(m['nevoa_emissao'])
            if em:
                em.inputs['Color'].default_value = (*cor, 1)
                em.inputs['Strength'].default_value = forca


def serras(col, cor_nevoa=(0.55, 0.65, 0.78)):
    """Montanhas em volta do Vale: Mantiqueira (alta, ao norte) e Serra do Mar (mais baixa, ao sul)."""
    return [
        serra(col, ang_ini=-95, ang_fim=95, altura=750, semente=7, cor_nevoa=cor_nevoa, nome='Serra_da_Mantiqueira'),
        serra(col, raio_min=5000, raio_max=11000, ang_ini=95, ang_fim=265, altura=420, semente=21,
              cor_nevoa=cor_nevoa, nome='Serra_do_Mar'),
    ]


def serra(col, centro=(0, 0), raio_min=3500, raio_max=9000, ang_ini=-75, ang_fim=75, altura=650, semente=7,
          resolucao=(220, 40), cor_nevoa=(0.55, 0.65, 0.78), nome='Serra_da_Mantiqueira'):
    """Cordilheira em arco (ângulos medidos a partir do norte, sentido horário)."""
    nu, nv = resolucao
    verts, faces = [], []
    rnd = random.Random(semente)
    off = Vector((rnd.uniform(0, 100), rnd.uniform(0, 100), 0))
    for j in range(nv + 1):
        r = raio_min + (raio_max - raio_min) * (j / nv) ** 0.8
        for i in range(nu + 1):
            a = math.radians(ang_ini + (ang_fim - ang_ini) * i / nu)
            x = centro[0] + r * math.sin(a)
            y = centro[1] + r * math.cos(a)
            p = Vector((x / 2600.0, y / 2600.0, 0)) + off
            h = noise.hetero_terrain(p, 0.9, 2.1, 7, 0.6, noise_basis='PERLIN_NEW')
            h = max(0.0, h) * 0.55 + noise.fractal(p * 3, 0.6, 2.0, 5) * 0.12
            borda = min(1.0, j / (nv * 0.25))
            z = altura * h * borda * (0.55 + 0.45 * (r - raio_min) / (raio_max - raio_min)) - 15
            verts.append((x, y, z))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat_nevoa('montanha', M.montanha, cor_nevoa, 6000.0))
    o = base.obj(nome, me, col)
    o.visible_shadow = False
    return o


def matas(col, modelos, lote, n=420, raio=1400, semente=5):
    """Capões de mata e árvores soltas nos pastos em volta do terreno (instâncias leves)."""
    rnd = random.Random(semente)
    x0, x1, y0, y1 = lote
    nucleos = [(rnd.uniform(-raio, raio), rnd.uniform(-raio, raio), rnd.uniform(40, 160)) for _ in range(22)]
    pts = []
    tent = 0
    while len(pts) < n and tent < n * 50:
        tent += 1
        cx, cy, r = nucleos[rnd.randrange(len(nucleos))] if rnd.random() < 0.8 else (0, 0, raio)
        x = cx + rnd.gauss(0, r * 0.5)
        y = cy + rnd.gauss(0, r * 0.5)
        if x0 - 25 < x < x1 + 25 and y0 - 25 < y < y1 + 25:
            continue
        pts.append((x, y, -0.05))
    out = []
    for i, p in enumerate(pts):
        m = modelos[i % len(modelos)]
        e = base.instancia_colecao('mata_%d' % i, m, col, p, rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.5))
        out.append(e)
    return out


def chao_regiao(col, tamanho=24000, cor_nevoa=(0.55, 0.65, 0.78), furo=(-220.0, 220.0, -190.0, 150.0)):
    """Pasto e campos do Vale ao redor do terreno (vai até o horizonte)."""
    m = M._c('pasto')
    if m is None:
        m, t = M._novo('pasto')
        v = t.coord('mundo')
        a = t.ruido(v, 0.0025, 4, 0.6)
        b = t.ruido(v, 0.03, 6, 0.6)
        base_cor = t.rampa(t.o(a, 'Fac'), [(0.3, (0.07, 0.12, 0.03)), (0.55, (0.13, 0.17, 0.05)),
                                           (0.75, (0.20, 0.19, 0.08))])
        det = t.rampa(t.o(b, 'Fac'), [(0.3, (0.75, 0.75, 0.75)), (0.7, (1.15, 1.15, 1.1))])
        cor = t.multiplica_cor(base_cor, det)
        f = t.ruido(v, 2.0, 6, 0.6)
        nrm = t.relevo(t.o(f, 'Fac'), 0.4, 0.1)
        p = t.principled(cor=cor, aspereza=0.9, normal=nrm)
        t.fim(t.o(p, 'BSDF'))
    mat_nevoa('pasto', lambda: m, cor_nevoa, 4500.0)
    # quadrado enorme com um furo onde fica o lote (o lote tem o próprio terreno)
    h = tamanho / 2
    x0, x1, y0, y1 = furo
    mm = base.Malha('Regiao')
    for (a0, a1, b0, b1) in ((-h, h, -h, y0), (-h, h, y1, h), (-h, x0, y0, y1), (x1, h, y0, y1)):
        mm.faces([(a0, b0, -0.05), (a1, b0, -0.05), (a1, b1, -0.05), (a0, b1, -0.05)], [(0, 1, 2, 3)], m)
    return mm.criar(col)
