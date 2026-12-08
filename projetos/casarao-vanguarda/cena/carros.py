"""Carros procedurais para a Galeria dos Carros e o estacionamento.

A carroceria é feita por seções transversais ao longo do comprimento (como um casco de barco),
suavizada por subdivisão, com caixas de roda recortadas por booleanas.
Não são réplicas exatas: são representações inspiradas no formato e nas cores de cada modelo.
"""
import math

import bpy
from mathutils import Matrix, Vector

from . import base, materiais as M


def _interp(pontos, u):
    """Interpolação suave (cosseno) numa lista de (u, valor) ordenada."""
    if u <= pontos[0][0]:
        return pontos[0][1]
    for (u0, v0), (u1, v1) in zip(pontos[:-1], pontos[1:]):
        if u <= u1:
            t = (u - u0) / max(1e-6, u1 - u0)
            t = (1 - math.cos(math.pi * t)) / 2
            return v0 + (v1 - v0) * t
    return pontos[-1][1]


# Perfis: u = 0 na frente, u = 1 na traseira. Alturas em metros.
MODELOS = {
    # Rolls-Royce: capô longo, grade vertical, traseira afinando ("cauda de barco"), conversível
    'rolls_conversivel': dict(
        L=5.6, W=2.0, rodas=(0.17, 0.76), raio_roda=0.4, aro=0.31, conversivel=True,
        topo=[(0, 0.86), (0.04, 1.0), (0.12, 1.02), (0.34, 1.0), (0.40, 1.03), (0.62, 0.96), (0.86, 0.92),
              (0.97, 0.8), (1.0, 0.62)],
        ombro=[(0, 0.62), (0.2, 0.78), (0.6, 0.8), (0.9, 0.74), (1.0, 0.6)],
        largura=[(0, 0.86), (0.05, 0.97), (0.2, 1.0), (0.7, 1.0), (0.9, 0.9), (1.0, 0.55)],
        topo_larg=[(0, 0.6), (0.1, 0.8), (0.5, 0.82), (0.85, 0.72), (1.0, 0.4)],
        para_brisa=(0.36, 0.42), cockpit=(0.42, 0.66), grade='rolls',
    ),
    'rolls_cupe': dict(
        L=5.7, W=2.0, rodas=(0.17, 0.74), raio_roda=0.4, aro=0.31, conversivel=False,
        topo=[(0, 0.86), (0.04, 1.0), (0.12, 1.02), (0.34, 1.02), (0.44, 1.5), (0.6, 1.52), (0.8, 1.3),
              (0.95, 0.95), (1.0, 0.7)],
        ombro=[(0, 0.62), (0.2, 0.8), (0.6, 0.82), (0.9, 0.76), (1.0, 0.62)],
        largura=[(0, 0.86), (0.05, 0.97), (0.2, 1.0), (0.7, 1.0), (0.9, 0.88), (1.0, 0.5)],
        topo_larg=[(0, 0.6), (0.12, 0.8), (0.4, 0.7), (0.6, 0.66), (0.85, 0.6), (1.0, 0.35)],
        para_brisa=(0.34, 0.45), vigia=(0.62, 0.9), grade='rolls',
    ),
    # Hipercarro de motor central (Bugatti, Pagani, SP Chaos...)
    'hiper': dict(
        L=4.6, W=2.03, rodas=(0.2, 0.78), raio_roda=0.37, aro=0.29, conversivel=False,
        topo=[(0, 0.42), (0.06, 0.62), (0.2, 0.76), (0.32, 0.92), (0.42, 1.18), (0.55, 1.2), (0.7, 1.05),
              (0.88, 0.95), (1.0, 0.82)],
        ombro=[(0, 0.4), (0.12, 0.6), (0.3, 0.66), (0.7, 0.78), (0.9, 0.78), (1.0, 0.7)],
        largura=[(0, 0.82), (0.08, 0.95), (0.25, 1.0), (0.5, 0.94), (0.75, 1.0), (0.95, 0.98), (1.0, 0.9)],
        topo_larg=[(0, 0.6), (0.2, 0.7), (0.4, 0.58), (0.55, 0.55), (0.75, 0.62), (1.0, 0.7)],
        para_brisa=(0.28, 0.44), vigia=(0.56, 0.7), grade='hiper',
    ),
    'hiper_barchetta': dict(
        L=4.9, W=2.05, rodas=(0.2, 0.79), raio_roda=0.36, aro=0.28, conversivel=True,
        topo=[(0, 0.42), (0.06, 0.6), (0.22, 0.74), (0.34, 0.86), (0.45, 0.9), (0.6, 0.95), (0.8, 0.94),
              (1.0, 0.8)],
        ombro=[(0, 0.4), (0.12, 0.58), (0.3, 0.66), (0.7, 0.76), (1.0, 0.7)],
        largura=[(0, 0.82), (0.08, 0.95), (0.25, 1.0), (0.5, 0.92), (0.75, 1.0), (1.0, 0.86)],
        topo_larg=[(0, 0.6), (0.2, 0.7), (0.4, 0.72), (0.6, 0.7), (1.0, 0.7)],
        para_brisa=(0.33, 0.37), cockpit=(0.37, 0.56), grade='hiper',
    ),
    # Esportivo de motor central (Ferrari)
    'esportivo': dict(
        L=4.53, W=1.94, rodas=(0.19, 0.78), raio_roda=0.35, aro=0.28, conversivel=False,
        topo=[(0, 0.45), (0.05, 0.64), (0.22, 0.76), (0.34, 0.9), (0.44, 1.19), (0.56, 1.2), (0.72, 1.06),
              (0.9, 0.98), (1.0, 0.86)],
        ombro=[(0, 0.42), (0.12, 0.62), (0.3, 0.66), (0.7, 0.8), (0.9, 0.8), (1.0, 0.72)],
        largura=[(0, 0.8), (0.08, 0.96), (0.24, 1.0), (0.5, 0.93), (0.76, 1.0), (1.0, 0.9)],
        topo_larg=[(0, 0.6), (0.2, 0.7), (0.42, 0.6), (0.56, 0.56), (0.8, 0.66), (1.0, 0.72)],
        para_brisa=(0.3, 0.45), vigia=(0.56, 0.68), grade='esportivo',
    ),
    # Carro comum (SUV / sedã) para o estacionamento
    'suv': dict(
        L=4.75, W=1.92, rodas=(0.17, 0.79), raio_roda=0.38, aro=0.26, conversivel=False,
        topo=[(0, 0.75), (0.05, 0.95), (0.2, 1.05), (0.3, 1.12), (0.38, 1.6), (0.82, 1.62), (0.95, 1.5),
              (1.0, 1.0)],
        ombro=[(0, 0.7), (0.2, 0.92), (0.8, 0.95), (1.0, 0.9)],
        largura=[(0, 0.86), (0.06, 0.97), (0.2, 1.0), (0.85, 1.0), (1.0, 0.9)],
        topo_larg=[(0, 0.65), (0.25, 0.82), (0.4, 0.76), (0.85, 0.74), (1.0, 0.7)],
        para_brisa=(0.29, 0.39), vigia=(0.86, 1.0), grade='comum',
    ),
}


def _malha_carroceria(p, n_x=56):
    L, W = p['L'], p['W']
    hw = W / 2
    zb = 0.14
    verts, faces = [], []
    us = [((1 - math.cos(math.pi * i / (n_x - 1))) / 2) for i in range(n_x)]
    anel = None
    for u in us:
        zt = _interp(p['topo'], u)
        zs = min(_interp(p['ombro'], u), zt - 0.08)
        w = hw * _interp(p['largura'], u)
        wt = hw * _interp(p['topo_larg'], u)
        x = L / 2 - u * L
        meia = [(0.0, zb + 0.02), (w * 0.88, zb), (w * 0.99, zb + 0.12), (w, zs), (w * 0.95, zs + 0.06),
                (wt, zt - 0.05), (wt * 0.55, zt - 0.005)]
        anel = [(0.0, zt)] + [(y, z) for y, z in reversed(meia[1:])] + [meia[0]] + [(-y, z) for y, z in meia[1:]]
        for y, z in anel:
            verts.append((x, y, z))
    k = len(anel)
    for i in range(n_x - 1):
        for j in range(k):
            a = i * k + j
            b = i * k + (j + 1) % k
            faces.append((a, b, b + k, a + k))
    # tampas (frente e trás)
    cf = len(verts)
    verts.append((L / 2 + 0.002, 0, sum(v[2] for v in verts[:k]) / k))
    ct = len(verts)
    verts.append((-L / 2 - 0.002, 0, sum(v[2] for v in verts[(n_x - 1) * k:(n_x) * k]) / k))
    for j in range(k):
        faces.append((cf, (j + 1) % k, j))
        a = (n_x - 1) * k
        faces.append((ct, a + j, a + (j + 1) % k))
    return verts, faces


def _avaliar(ob):
    """Aplica os modificadores e devolve uma malha nova (funciona sem interface)."""
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    sc.collection.objects.unlink(ob)
    return me


def carro_modelo(nome, tipo, cor, cor2=None, cor_pinca=(0.85, 0.65, 0.05), aro_cor='escuro', escala=1.0,
                 madeira_traseira=False, asa=False, metal=0.55):
    """Cria o modelo (coleção escondida) de um carro, com o centro no chão entre as rodas."""
    p = dict(MODELOS[tipo])
    L, W = p['L'] * escala, p['W']
    p['L'] = L
    col = base.colecao_modelo(nome)
    m_pint = M.pintura_carro('pintura_' + nome, cor, metal)
    m_pint2 = M.pintura_carro('pintura2_' + nome, cor2, metal) if cor2 else m_pint
    m_vid = M.vidro_carro()
    m_preto = M.plastico('plastico_preto', (0.015, 0.015, 0.017), 0.4)
    m_couro = M.tecido('couro_' + nome, (0.55, 0.42, 0.3) if cor[0] > 0.3 else (0.08, 0.07, 0.065), 0.45, 0.2)

    verts, faces = _malha_carroceria(p)
    me = bpy.data.meshes.new(nome + '_bruta')
    me.from_pydata(verts, [], faces)
    tmp = bpy.data.objects.new(nome + '_tmp', me)
    sub = tmp.modifiers.new('sub', 'SUBSURF')
    sub.levels = 2
    sub.render_levels = 2
    # caixas de roda
    cortes = []
    for ur in p['rodas']:
        x = L / 2 - ur * L
        for s in (-1, 1):
            cme = bpy.data.meshes.new('corte')
            mm = base.Malha('corte')
            y_in = s * (W / 2 - 0.32)
            y_out = s * (W / 2 + 0.3)
            mm.cilindro((x, min(y_in, y_out), p['raio_roda']), p['raio_roda'] + 0.06, abs(y_out - y_in), None,
                        lados=40, eixo='Y')
            mm.bm.to_mesh(cme)
            mm.bm.free()
            co = bpy.data.objects.new('corte', cme)
            bpy.context.scene.collection.objects.link(co)
            co.hide_render = True
            cortes.append(co)
            b = tmp.modifiers.new('roda', 'BOOLEAN')
            b.operation = 'DIFFERENCE'
            b.object = co
            b.solver = 'EXACT'
    me_final = _avaliar(tmp)
    for co in cortes:
        bpy.data.objects.remove(co)
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(me)

    # materiais por região (vidros, cockpit, saia inferior, grade)
    for mt in (m_pint, m_vid, m_preto, m_couro, m_pint2):
        me_final.materials.append(mt)
    for f in me_final.polygons:
        c = f.center
        u = (L / 2 - c.x) / L
        zt = _interp(p['topo'], u)
        zs = _interp(p['ombro'], u)
        hw_top = W / 2 * _interp(p['topo_larg'], u)
        idx = 0
        cintura = zs + 0.1
        if c.z < 0.3:
            idx = 2
        elif cor2 and c.z < zs - 0.05:
            idx = 4
        if not p.get('conversivel'):
            pb0, pb1 = p['para_brisa']
            vg0, vg1 = p.get('vigia', (pb1, pb1))
            if pb0 <= u <= vg1 and c.z > cintura:
                teto = (pb1 < u < vg0) and abs(c.y) < hw_top - 0.12 and c.z > zt - 0.06
                idx = 0 if teto else 1
        else:
            pb0, pb1 = p['para_brisa']
            c0, c1 = p['cockpit']
            if c0 <= u <= c1 and abs(c.y) < W / 2 * 0.62 and c.z > cintura - 0.05:
                idx = 3
        if u < 0.025 and 0.25 < c.z < zs - 0.05 and abs(c.y) < W * 0.3:
            idx = 2
        if madeira_traseira and u > 0.72 and c.z > zs and abs(c.y) < W / 2 * 0.7:
            idx = 5
        f.material_index = idx
    if madeira_traseira:
        me_final.materials.append(M.madeira('madeira_iate', (0.2, 0.09, 0.03), (0.48, 0.25, 0.1), 0.2, 'X', 2.0, 1.0))
    for f in me_final.polygons:
        f.use_smooth = True
    corpo = base.obj(nome + '_carroceria', me_final, col)

    # rodas
    pe = base.Malha(nome + '_rodas')
    m_aro = {'escuro': M.simples('aro_grafite', (0.06, 0.06, 0.065), 0.25, 1.0), 'cromo': M.cromado(),
             'prata': M.simples('aro_prata', (0.7, 0.7, 0.72), 0.22, 1.0)}[aro_cor]
    m_pneu = M.borracha()
    m_pinca = M.simples('pinca_' + nome, cor_pinca, 0.3)
    m_disco = M.simples('disco_freio', (0.25, 0.25, 0.26), 0.35, 1.0)
    r = p['raio_roda']
    for ur in p['rodas']:
        x = L / 2 - ur * L
        for s in (-1, 1):
            yc = s * (W / 2 - 0.2)
            lado = 0.27
            # pneu (com ombro arredondado: três cilindros)
            pe.cilindro((x, yc - lado / 2, r), r - 0.02, lado, m_pneu, lados=40, eixo='Y')
            pe.cilindro((x, yc - lado / 2 + 0.02, r), r, lado - 0.04, m_pneu, lados=40, eixo='Y')
            # aro com raios
            yf = yc + s * (lado / 2 + 0.002)
            pe.cilindro((x, yf - (0.012 if s > 0 else 0.0), r), p['aro'] * 0.25, 0.014, m_aro, lados=24, eixo='Y')
            for k in range(10):
                a = 2 * math.pi * k / 10
                mtx = (Matrix.Translation((x, yf, r)) @ Matrix.Rotation(a, 4, 'Y'))
                pe.caixa((-0.022, -0.012, 0.03), (0.022, 0.012, p['aro'] - 0.01), m_aro, matriz=mtx)
            pe.cilindro((x, yf - 0.03 * s - 0.004, r), p['aro'], 0.008, m_disco, lados=40, eixo='Y')
            # pinça de freio
            mtx = Matrix.Translation((x, yc + s * 0.05, r)) @ Matrix.Rotation(-0.6, 4, 'Y')
            pe.caixa((-0.06, -0.035, p['aro'] * 0.55), (0.06, 0.035, p['aro'] * 0.85), m_pinca, matriz=mtx)
    pe.criar(col)

    # faróis, lanternas, grade e detalhes
    de = base.Malha(nome + '_detalhes')
    farol = M.emissao('farol_led', (0.9, 0.95, 1.0), 6.0)
    lanterna = M.emissao('lanterna_led', (1.0, 0.04, 0.02), 5.0)
    zs_f = _interp(p['ombro'], 0.03)
    zs_t = _interp(p['ombro'], 0.98)
    for s in (-1, 1):
        y = s * W * 0.36
        de.caixa_c((L / 2 - 0.12, y, zs_f - 0.04), (0.12, 0.32, 0.06), farol)
        de.caixa_c((-L / 2 + 0.06, y, zs_t - 0.05), (0.05, 0.42, 0.05), lanterna)
    if p['grade'] == 'rolls':
        cromo = M.cromado()
        de.caixa_c((L / 2 - 0.02, 0, 0.66), (0.14, 0.62, 0.5), cromo)
        for k in range(15):
            de.caixa_c((L / 2 + 0.055, -0.27 + k * 0.0386, 0.66), (0.02, 0.012, 0.44), cromo)
        de.caixa_c((L / 2 + 0.06, 0, 0.66), (0.01, 0.58, 0.44), M.plastico('grade_fundo', (0.01, 0.01, 0.01)))
    elif p['grade'] == 'hiper':
        de.caixa_c((L / 2 - 0.05, 0, 0.36), (0.1, 0.42, 0.2), M.cromado())
        de.caixa_c((-L / 2 + 0.03, 0, 0.34), (0.05, W * 0.8, 0.04), lanterna)
    if asa:
        de.caixa_c((-L / 2 + 0.25, 0, 1.28), (0.32, W * 0.9, 0.035), m_preto)
        for s in (-1, 1):
            de.caixa_c((-L / 2 + 0.3, s * 0.45, 1.1), (0.12, 0.02, 0.35), m_preto)
    if p.get('conversivel'):
        # para-brisa e bancos
        pb0, pb1 = p['para_brisa']
        x0 = L / 2 - pb0 * L
        x1 = L / 2 - pb1 * L
        zc = _interp(p['ombro'], pb0) + 0.12
        alt = 0.34 if tipo.startswith('rolls') else 0.26
        v = [(x0, -W * 0.36, zc), (x0, W * 0.36, zc), (x1, W * 0.33, zc + alt), (x1, -W * 0.33, zc + alt)]
        de.faces(v, [(0, 1, 2, 3)], m_vid)
        c0, c1 = p['cockpit']
        for s in (-1, 1):
            xb = L / 2 - (c0 + (c1 - c0) * 0.55) * L
            de.caixa_c((xb, s * W * 0.2, _interp(p['ombro'], c0) + 0.05), (0.55, 0.52, 0.18), m_couro)
            de.caixa_c((xb - 0.3, s * W * 0.2, _interp(p['ombro'], c0) + 0.32), (0.14, 0.5, 0.62), m_couro)
    de.criar(col)
    return col
