"""Bairro procedural em volta da sede (para os planos aéreos): grade de ruas, lotes com casas instanciadas
(protótipos compartilhando malha) com cor por instância, árvores instanciadas e chão distante urbano/verde."""
import bpy
import bmesh
import math
import numpy as np

from base import Nos, novo_material, coord_mundo, ruido, _principled, bm_caixa, objeto_malha
from vegetacao import folhas_em_nuvens

# retângulos já ocupados pela sede e pelas casas detalhadas (xmin, xmax, ymin, ymax)
OCUPADOS = [(-44.0, 26.0, -17.0, 50.0), (-146.0, 146.0, -41.0, -17.0), (34.0, 57.0, 0.0, 116.0),
            (-73.0, 23.0, 49.0, 96.0)]
CORES = [(0.85, 0.83, 0.76), (0.86, 0.76, 0.55), (0.80, 0.62, 0.50), (0.70, 0.78, 0.70), (0.65, 0.72, 0.80),
         (0.88, 0.86, 0.82), (0.75, 0.73, 0.70), (0.90, 0.80, 0.62), (0.62, 0.42, 0.36), (0.92, 0.90, 0.86),
         (0.80, 0.80, 0.78), (0.72, 0.55, 0.40)]


def _mat_parede_var():
    m, out = novo_material("Casa parede variada")
    if out is None:
        return m
    n = Nos(m.node_tree)
    oi = n.no("ShaderNodeObjectInfo")
    pts = [(k / len(CORES), c) for k, c in enumerate(CORES)]
    ram = n.rampa(n.o(oi, "Random"), pts, interp="CONSTANT")
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    r = ruido(n, 1.5, 3.0, 0.5, pos)
    suj = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("DIVIDE", n.o(sep, "Z"), 1.2, clamp=True)), 0.35)
    cor = n.mix(n.math("ADD", suj, n.math("MULTIPLY", n.o(r, "Fac"), 0.15)), n.o(ram), (0.30, 0.27, 0.24))
    p = _principled(n, Base__Color=cor, Roughness=0.88)
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_telhado_var():
    """Telha cerâmica na maioria, fibrocimento cinza e laje em algumas (pela cor aleatória da instância)."""
    m, out = novo_material("Telhado variado")
    if out is None:
        return m
    n = Nos(m.node_tree)
    oi = n.no("ShaderNodeObjectInfo")
    rnd = n.math("FRACT", n.math("MULTIPLY", n.o(oi, "Random"), 7.31))
    ram = n.rampa(rnd, [(0.0, (0.40, 0.13, 0.05)), (0.35, (0.50, 0.20, 0.08)), (0.62, (0.33, 0.10, 0.05)),
                        (0.80, (0.42, 0.42, 0.40)), (0.92, (0.62, 0.60, 0.56))], interp="CONSTANT")
    pos = coord_mundo(n)
    r = ruido(n, 0.7, 4.0, 0.6, pos)
    r2 = ruido(n, 9.0, 3.0, 0.6, pos)
    cor = n.mix(n.math("MULTIPLY", n.o(r, "Fac"), 0.5), n.o(ram), (0.12, 0.10, 0.09), "MULTIPLY")
    cor = n.mix(n.math("MULTIPLY", n.o(r2, "Fac"), 0.3), cor, (0.2, 0.17, 0.15))
    p = _principled(n, Base__Color=cor, Roughness=0.8)
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _malha(nome, V, F, mats, mat_idx, col=None):
    V = np.asarray(V, np.float32)
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    me.update()
    me.polygons.foreach_set("material_index", np.asarray(mat_idx, np.int32))
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(nome, me)
    if col is not None:
        col.objects.link(ob)
    return ob


def prototipo_casa(nome, larg, prof, andares, mats, rng):
    """Casa com corpo, telhado de 4 águas com beiral, janelas e muro com portão (origem no centro da base)."""
    bm = bmesh.new()
    h = 2.9 * andares
    bm_caixa(bm, (0, 0, h / 2), (larg, prof, h), mat=0)
    # janelas na frente (-y) e nos fundos
    for a in range(andares):
        nj = max(1, int(larg / 3.2))
        for k in range(nj):
            xx = -larg / 2 + (k + 0.5) * larg / nj
            bm_caixa(bm, (xx, -prof / 2 - 0.02, 1.5 + a * 2.9), (1.2, 0.06, 1.0), mat=2)
            bm_caixa(bm, (xx, prof / 2 + 0.02, 1.5 + a * 2.9), (1.0, 0.06, 0.9), mat=2)
    # muro e portão na frente do lote
    ym = -prof / 2 - rng.uniform(3.0, 4.5)
    xe, xd = -larg / 2 - 0.5, larg / 2 + 0.5
    g0, g1 = larg * 0.1 - 0.1, larg * 0.1 + 2.7
    bm_caixa(bm, ((xe + g0) / 2, ym, 0.9), (g0 - xe, 0.16, 1.8), mat=0)
    bm_caixa(bm, ((g1 + xd) / 2, ym, 0.9), (xd - g1, 0.16, 1.8), mat=0)
    bm_caixa(bm, ((g0 + g1) / 2, ym, 0.88), (g1 - g0, 0.05, 1.75), mat=3)
    # telhado de 4 águas
    beiral = 0.5
    lx, ly = larg / 2 + beiral, prof / 2 + beiral
    alt_t = min(larg, prof) * rng.uniform(0.18, 0.26)
    if larg > prof:
        c = (larg - prof) / 2
        vs = [(-lx, -ly, h), (lx, -ly, h), (lx, ly, h), (-lx, ly, h), (-c, 0, h + alt_t), (c, 0, h + alt_t)]
        fs = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
    else:
        c = (prof - larg) / 2
        vs = [(-lx, -ly, h), (lx, -ly, h), (lx, ly, h), (-lx, ly, h), (0, -c, h + alt_t), (0, c, h + alt_t)]
        fs = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    bv = [bm.verts.new(v) for v in vs]
    for f in fs:
        ff = bm.faces.new([bv[i] for i in f])
        ff.material_index = 1
    # beiral com espessura: face de baixo
    ff = bm.faces.new([bv[3], bv[2], bv[1], bv[0]])
    ff.material_index = 0
    ob = objeto_malha(nome, bm, mats, None)
    return ob


def prototipo_arvore(nome, mats, rng, altura, raio):
    V, F, idx = [], [], []
    # tronco (6 lados)
    lados = 6
    r0, r1 = 0.16 * altura / 9, 0.1 * altura / 9
    for k in range(lados):
        a = 2 * math.pi * k / lados
        V.append((r0 * math.cos(a), r0 * math.sin(a), -0.2))
        V.append((r1 * math.cos(a), r1 * math.sin(a), altura * 0.55))
    for k in range(lados):
        a, b = 2 * k, 2 * ((k + 1) % lados)
        F.append((a, b, b + 1, a + 1))
        idx.append(0)
    n = int(rng.integers(6, 10))
    cs = np.stack([rng.normal(0, raio * 0.42, n), rng.normal(0, raio * 0.42, n),
                   altura * 0.64 + rng.normal(0, altura * 0.09, n)], 1)
    rs = rng.uniform(raio * 0.42, raio * 0.66, n)
    Vf, Ff, var = folhas_em_nuvens(cs, rs, 130, 0.42, rng, achatar=0.8)
    base = len(V)
    V = np.concatenate([np.asarray(V, np.float32), Vf])
    F = [tuple(f) for f in F] + [tuple(f + base) for f in Ff]
    idx = idx + [1] * len(Ff)
    ob = _malha(nome, V, F, mats, idx)
    at = ob.data.attributes.new("var", "FLOAT", "FACE")
    at.data.foreach_set("value", np.concatenate([np.zeros(lados, np.float32), var]))
    return ob


def _livre(x0, x1, y0, y1):
    for (a, b, c, d) in OCUPADOS:
        if x1 > a and x0 < b and y1 > c and y0 < d:
            return False
    return True


def construir(M, V, col, raio=950.0, seed=17):
    """M: materiais do exterior; V: materiais da vegetação; col: coleção de destino."""
    rng = np.random.default_rng(seed)
    protos_col = bpy.data.collections.new("Protótipos cidade")
    mp, mt = _mat_parede_var(), _mat_telhado_var()
    mats_casa = [mp, mt, M["vidro_escuro"], M["metal_escuro"]]
    casas = []
    for k in range(14):
        larg = float(rng.uniform(7.5, 12.5))
        prof = float(rng.uniform(9.0, 14.0))
        andares = int(rng.choice([1, 1, 1, 2, 2]))
        ob = prototipo_casa(f"Proto casa {k}", larg, prof, andares, mats_casa, rng)
        bpy.context.scene.collection.objects.unlink(ob)
        protos_col.objects.link(ob)
        casas.append((ob, larg, prof))
    arvores = []
    for k in range(7):
        ob = prototipo_arvore(f"Proto árvore {k}", [V["casca"], V["folha_arvore"]], rng,
                              float(rng.uniform(6.0, 12.0)), float(rng.uniform(2.5, 5.0)))
        protos_col.objects.link(ob)
        arvores.append(ob)

    # grade de ruas (alinhada com a rua da sede em y=-12,25 e a rua lateral em x=28,6)
    ys = sorted(set([-12.25 - 56.0 * k for k in range(1, 19)] + [100.0 + 56.0 * k for k in range(0, 17)] + [-12.25]))
    xs = sorted(set([28.6 + 112.0 * k for k in range(-10, 10)]))
    bm_rua, bm_calc = bmesh.new(), bmesh.new()
    L = 2 * raio + 200
    for y in ys:
        if y == -12.25:
            continue
        bm_caixa(bm_rua, (0, y, -0.2), (L, 8.0, 0.1))
        for s in (-1, 1):
            bm_caixa(bm_calc, (0, y + s * 5.2, -0.1), (L, 2.4, 0.1))
    for x in xs:
        if x == 28.6:
            bm_caixa(bm_rua, (x, -raio / 2 - 60, -0.2), (8.0, raio, 0.1))
            bm_caixa(bm_rua, (x, 110.0 + raio / 2, -0.2), (8.0, raio, 0.1))
            continue
        bm_caixa(bm_rua, (x, 0, -0.21), (8.0, L, 0.1))
        for s in (-1, 1):
            bm_caixa(bm_calc, (x + s * 5.2, 0, -0.11), (2.4, L, 0.1))
    # rua principal estendida
    bm_caixa(bm_rua, (-raio / 2 - 150, -12.25, -0.2), (raio, 8.5, 0.1))
    bm_caixa(bm_rua, (raio / 2 + 150, -12.25, -0.2), (raio, 8.5, 0.1))
    objeto_malha("Ruas bairro", bm_rua, [M["asfalto"]], col)
    objeto_malha("Calçadas bairro", bm_calc, [M["concreto"]], col)

    # lotes ao longo das ruas (paralelas a x), dos dois lados de cada rua
    n_casas = n_arv = 0
    for y in ys:
        for lado in (-1, 1):
            x = -raio + rng.uniform(0, 8)
            while x < raio:
                ob, larg, prof = casas[int(rng.integers(len(casas)))]
                lote = larg + rng.uniform(2.0, 5.0)
                cx = x + lote / 2
                # recuo: frente a 3,5-4,5 m da calçada
                cy = y + lado * (6.4 + 4.0 + prof / 2)
                perto_x = min(abs(cx - xx) for xx in xs)
                if math.hypot(cx, cy) < raio and perto_x > lote / 2 + 6.0 and \
                        _livre(cx - lote / 2, cx + lote / 2, cy - prof / 2 - 5, cy + prof / 2 + 5):
                    inst = ob.copy()
                    inst.location = (cx, cy, 0.0)
                    inst.rotation_euler = (0, 0, 0.0 if lado > 0 else math.pi)
                    col.objects.link(inst)
                    n_casas += 1
                    # árvores no quintal
                    if rng.uniform() < 0.55:
                        a = arvores[int(rng.integers(len(arvores)))].copy()
                        a.location = (cx + rng.uniform(-lote / 3, lote / 3), cy + lado * (prof / 2 + rng.uniform(2, 6)), 0)
                        a.rotation_euler = (0, 0, rng.uniform(0, 6.28))
                        s = rng.uniform(0.8, 1.25)
                        a.scale = (s, s, s)
                        col.objects.link(a)
                        n_arv += 1
                x += lote
    # árvores de rua e praças
    for k in range(260):
        ang = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(70.0, raio)
        x, y = d * math.cos(ang), d * math.sin(ang)
        if not _livre(x - 3, x + 3, y - 3, y + 3):
            continue
        a = arvores[int(rng.integers(len(arvores)))].copy()
        a.location = (x, y, 0)
        a.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        s = rng.uniform(0.9, 1.4)
        a.scale = (s, s, s)
        col.objects.link(a)
        n_arv += 1
    print(f"[cidade] {n_casas} casas, {n_arv} árvores")
    return protos_col


def mat_chao_urbano(M):
    """Chão distante: manchas de bairro (telhados, asfalto) e de verde, com perspectiva aérea."""
    m = M["chao_longe"]
    nt = m.node_tree
    nt.nodes.clear()
    n = Nos(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pos = coord_mundo(n)
    vo = n.no("ShaderNodeTexVoronoi", Vector=pos, Scale=0.09)
    ram = n.rampa(n.o(vo, "Color"), [(0.0, (0.06, 0.10, 0.04)), (0.25, (0.10, 0.14, 0.05)), (0.45, (0.36, 0.17, 0.09)),
                                      (0.6, (0.42, 0.40, 0.37)), (0.72, (0.55, 0.52, 0.47)), (0.85, (0.13, 0.17, 0.07))],
                  interp="CONSTANT")
    r = ruido(n, 0.01, 5.0, 0.6, pos)
    verde = n.math("GREATER_THAN", n.o(r, "Fac"), 0.56)
    cor = n.mix(verde, n.o(ram), (0.07, 0.11, 0.04))
    r2 = ruido(n, 0.6, 3.0, 0.6, pos)
    cor = n.mix(n.math("MULTIPLY", n.o(r2, "Fac"), 0.4), cor, (0.1, 0.1, 0.1), "MULTIPLY")
    p = _principled(n, Base__Color=cor, Roughness=0.9)
    from exterior import _neblina
    _neblina(n, p.outputs[0], out, d0=250.0, d1=5000.0, maximo=0.9)
    return m
