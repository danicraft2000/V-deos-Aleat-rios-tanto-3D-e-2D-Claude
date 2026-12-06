"""Estádio inventado: arquibancada elíptica em dois anéis, cobertura com refletores, fachada e portão."""
import bpy, bmesh, math, random
from mathutils import Vector
from .base import (cena, colecao, caixa, cilindro, malha_bm, material, ruido_rugosidade, material_emissivo,
                   no_controle, controle, luz, bsdf)

CX, CY = 0.0, -44.0     # centro do campo
A, B = 46.0, 72.0       # semi-eixos do campo (x, y)
NS = 3.5                # expoente da superelipse (campo de cantos arredondados)
PORTAO_ANG = -math.pi / 2  # portão principal: lado sul
PORTAO_LARG = math.radians(4.2)
REF = {}


def _se(v):
    return math.copysign(abs(v) ** (2.0 / NS), v)


def ponto(theta, d, z):
    return Vector((CX + (A + d) * _se(math.cos(theta)), CY + (B + d) * _se(math.sin(theta)), z))


def dentro_campo(x, y, margem=0.0):
    return abs((x - CX) / (A - margem)) ** NS + abs((y - CY) / (B - margem)) ** NS < 1.0


def perfil():
    """(d, z, tipo): degraus do anel inferior, corredor, anel superior e muro de trás."""
    P = [(0.0, 0.0, "muro"), (0.0, 2.6, "muro"), (1.5, 2.6, "corr")]
    d, z = 1.5, 2.6
    for i in range(34):  # anel inferior
        P.append((d, z + 0.42, "esp"))
        d += 0.82
        P.append((d, z + 0.42, "deg"))
        z += 0.42
    P += [(d + 3.5, z + 0.0, "corr"), (d + 3.5, z + 3.2, "muro")]
    d += 3.5
    z += 3.2
    for i in range(32):  # anel superior (mais inclinado)
        P.append((d, z + 0.56, "esp"))
        d += 0.8
        P.append((d, z + 0.56, "deg"))
        z += 0.56
    P += [(d, z + 2.4, "muro"), (d + 1.0, z + 2.4, "muro"), (d + 1.0, 0.0, "muro")]
    return P


def construir(col_nome="estadio"):
    col = colecao(col_nome)
    M = {}
    M["concreto"] = ruido_rugosidade(material("concreto", (0.36, 0.355, 0.34), 0.8), escala=1.5, var=0.1, relevo=0.08, cor_var=0.12)
    M["arq"] = material_arquibancada()
    M["metal"] = ruido_rugosidade(material("metal_cobertura", (0.62, 0.63, 0.65), 0.35, metal=0.8), escala=3, var=0.1, relevo=0.0)
    M["membrana"] = material("membrana", (0.85, 0.86, 0.88), 0.6)
    M["campo"] = material_piso_campo()
    M["refletor"] = material_emissivo("refletor", (1.0, 0.97, 0.9), 55.0, "refletores")
    M["fachada"] = ruido_rugosidade(material("fachada", (0.74, 0.74, 0.76), 0.45, metal=0.3), escala=2, var=0.12, relevo=0.02)
    M["vidro"] = material("vidro_fachada", (0.05, 0.07, 0.09), 0.08, metal=0.5)
    M["grade"] = material("grade_portao", (0.16, 0.17, 0.18), 0.4, metal=0.9)
    REF["M"] = M
    controle("refletores", 1.0)
    controle("lotacao", 0.0)
    controle("celulares_arq", 0.0)

    P = perfil()
    N = 288
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    tipo_mat = {"muro": 0, "corr": 0, "esp": 0, "deg": 1}
    anel = []
    for k in range(N + 1):
        th = math.tau * k / N
        anel.append([bm.verts.new(ponto(th, d, z)) for d, z, _ in P])
    perim = 0.0
    us = [0.0]
    for k in range(1, N + 1):
        perim += (anel[k][0].co - anel[k - 1][0].co).length
        us.append(perim)
    for k in range(N):
        th = math.tau * (k + 0.5) / N
        no_portao = abs(math.atan2(math.sin(th - PORTAO_ANG), math.cos(th - PORTAO_ANG))) < PORTAO_LARG
        for i in range(len(P) - 1):
            if no_portao and P[i + 1][1] < 9.5:
                continue
            f = bm.faces.new((anel[k][i], anel[k + 1][i], anel[k + 1][i + 1], anel[k][i + 1]))
            f.material_index = 1 if P[i][2] == "esp" and P[i + 1][2] == "deg" else 0
            if P[i][2] == "deg" and P[i + 1][2] == "esp":
                f.material_index = 0
            for lp, kk, ii in zip(f.loops, (k, k + 1, k + 1, k), (i, i, i + 1, i + 1)):
                lp[uv].uv = (us[kk] / 0.55, P[ii][0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = malha_bm("arquibancada", bm, col, M["concreto"])
    o.data.materials.append(M["arq"])
    for f in o.data.polygons:
        pass
    # túnel do portão: teto e paredes
    dmax = P[-1][0]
    th0, th1 = PORTAO_ANG - PORTAO_LARG, PORTAO_ANG + PORTAO_LARG
    for th in (th0, th1):
        a, b = ponto(th, 0, 0), ponto(th, dmax, 0)
        mid = (a + b) / 2
        caixa("tunel_parede", (mid.x, mid.y, 4.75), (0.8, (b - a).length, 9.5), M["concreto"], col,
              rot=(0, 0, math.atan2(b.y - a.y, b.x - a.x) - math.pi / 2))
    a, b = ponto(PORTAO_ANG, 0, 0), ponto(PORTAO_ANG, dmax, 0)
    larg = (ponto(th1, 0, 0) - ponto(th0, 0, 0)).length + 1
    caixa("tunel_teto", ((a.x + b.x) / 2, (a.y + b.y) / 2, 9.6), (larg + 2, (b - a).length, 0.4), M["concreto"], col)
    REF["dmax"] = dmax
    REF["zmax"] = P[-2][1]
    # piso do campo
    bm = bmesh.new()
    c = bm.verts.new((CX, CY, 0.02))
    vs = [bm.verts.new(ponto(math.tau * k / 144, 0.5, 0.02)) for k in range(144)]
    for k in range(144):
        bm.faces.new((c, vs[k], vs[(k + 1) % 144]))
    malha_bm("piso_campo", bm, col, M["campo"])
    # chão de fora (asfalto/praça) até longe
    caixa("chao_externo", (0, -50, -0.06), (40000, 40000, 0.1), material_chao_externo(), col, chanfro=0)
    construir_cobertura(col, M, dmax, REF["zmax"])
    construir_fachada(col, M, dmax)
    construir_portao(col, M, dmax)
    construir_extras_campo(col, M)
    return col


def construir_cobertura(col, M, dmax, zmax):
    N = 144
    bm = bmesh.new()
    d0, d1 = dmax - 30.0, dmax + 1.5
    z0, z1 = zmax + 7.5, zmax + 4.0
    a = [bm.verts.new(ponto(math.tau * k / N, d0, z0)) for k in range(N)]
    b = [bm.verts.new(ponto(math.tau * k / N, d1, z1)) for k in range(N)]
    a2 = [bm.verts.new(ponto(math.tau * k / N, d0, z0 + 0.6)) for k in range(N)]
    b2 = [bm.verts.new(ponto(math.tau * k / N, d1, z1 + 1.4)) for k in range(N)]
    for k in range(N):
        j = (k + 1) % N
        bm.faces.new((a[k], b[k], b[j], a[j]))
        bm.faces.new((a2[j], b2[j], b2[k], a2[k]))
        bm.faces.new((a[j], a2[j], a2[k], a[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malha_bm("cobertura", bm, col, M["membrana"])
    # anel de refletores na borda interna + treliças radiais
    bm = bmesh.new()
    for k in range(N):
        if k % 3 == 1:
            continue
        th = math.tau * (k + 0.5) / N
        p = ponto(th, d0 + 0.6, z0 - 0.35)
        bmesh.ops.create_cube(bm, size=1.0, matrix=_matriz(p, th, (1.6, 0.25, 0.45)))
    malha_bm("refletores", bm, col, M["refletor"])
    for k in range(0, N, 3):
        th = math.tau * k / N
        q0, q1 = ponto(th, d0 + 0.3, z0 + 0.75), ponto(th, d1 - 0.3, z1 + 1.55)
        mq = (q0 + q1) / 2
        dq = q1 - q0
        caixa("nervura", mq, (0.5, dq.length, 0.35), M["metal"], col,
              rot=(math.atan2(dq.z, math.hypot(dq.x, dq.y)), 0, math.atan2(dq.y, dq.x) - math.pi / 2), chanfro=0)
    for k in range(0, N, 4):
        th = math.tau * k / N
        p0, p1 = ponto(th, d0, z0 - 0.5), ponto(th, d1, z1 - 0.2)
        mid = (p0 + p1) / 2
        dvec = p1 - p0
        caixa("trelica", mid, (0.4, dvec.length, 0.9), M["metal"], col,
              rot=(math.atan2(dvec.z, math.hypot(dvec.x, dvec.y)), 0, math.atan2(dvec.y, dvec.x) - math.pi / 2), chanfro=0)
    # luz real dos refletores (poucas fontes grandes, controladas)
    REF["luzes_refletor"] = []
    for k in range(10):
        th = math.tau * (k + 0.5) / 10
        p = ponto(th, d0 + 1, z0 - 1)
        l = luz(f"refletor_luz{k}", "SPOT", p, 900000, (1.0, 0.96, 0.9), alvo=(CX, CY, 0), angulo=math.radians(75),
                mistura=0.9, raio=3.0, col=col)
        REF["luzes_refletor"].append(l)


def _matriz(p, th, esc):
    from mathutils import Matrix
    return (Matrix.Translation(p) @ Matrix.Rotation(th + math.pi / 2, 4, "Z") @
            Matrix.Diagonal((esc[0], esc[1], esc[2], 1.0)))


def construir_fachada(col, M, dmax):
    """Aletas verticais metálicas em volta do estádio, com vidro atrás."""
    N = 220
    bm = bmesh.new()
    alt = REF["zmax"] + 6.5
    for k in range(N):
        th = math.tau * k / N
        if abs(math.atan2(math.sin(th - PORTAO_ANG), math.cos(th - PORTAO_ANG))) < PORTAO_LARG * 0.9:
            continue
        p = ponto(th, dmax + 2.2, alt / 2)
        bmesh.ops.create_cube(bm, size=1.0, matrix=_matriz(p, th, (0.7, 2.4, alt)))
    o = malha_bm("fachada_aletas", bm, col, M["fachada"])
    bv = o.modifiers.new("chanfro", "BEVEL")
    bv.width = 0.08
    # pele de vidro logo atrás das aletas
    bm = bmesh.new()
    Nn = 220
    ba = [bm.verts.new(ponto(math.tau * k / Nn, dmax + 1.05, 0)) for k in range(Nn)]
    to = [bm.verts.new(ponto(math.tau * k / Nn, dmax + 1.05, alt - 1)) for k in range(Nn)]
    for k in range(Nn):
        th = math.tau * (k + 0.5) / Nn
        if abs(math.atan2(math.sin(th - PORTAO_ANG), math.cos(th - PORTAO_ANG))) < PORTAO_LARG:
            continue
        j = (k + 1) % Nn
        bm.faces.new((ba[k], ba[j], to[j], to[k]))
    malha_bm("fachada_vidro", bm, col, M["vidro"])


def construir_portao(col, M, dmax):
    """Portão de grades em duas folhas, na entrada sul."""
    p = ponto(PORTAO_ANG, dmax + 2.6, 0)
    REF["portao_centro"] = p
    larg = 10.0
    REF["folhas"] = []
    for s in (-1, 1):
        piv = bpy.data.objects.new(f"portao_pivo{s}", None)
        col.objects.link(piv)
        piv.location = (p.x + s * larg / 2, p.y, 0)
        bm = bmesh.new()
        for i in range(17):
            u = -s * (0.15 + i * 0.3)
            bmesh.ops.create_cube(bm, size=1.0, matrix=_mat_simples((u, 0, 4.2), (0.07, 0.07, 8.0)))
        for z in (0.4, 4.2, 7.9):
            bmesh.ops.create_cube(bm, size=1.0, matrix=_mat_simples((-s * larg / 4, 0, z), (larg / 2, 0.12, 0.16)))
        f = malha_bm(f"portao_folha{s}", bm, col, M["grade"])
        f.parent = piv
        REF["folhas"].append(piv)
    caixa("portao_viga", (p.x, p.y, 9.0), (larg + 3, 1.2, 1.2), M["fachada"], col)
    for s in (-1, 1):
        caixa("portao_pilar", (p.x + s * (larg / 2 + 0.9), p.y, 4.5), (1.6, 1.6, 9.0), M["fachada"], col)


def _mat_simples(c, e):
    from mathutils import Matrix
    return Matrix.Translation(c) @ Matrix.Diagonal((e[0], e[1], e[2], 1.0))


def construir_extras_campo(col, M):
    """Torre de som/luz (FOH) no meio do campo e torres de delay."""
    preto = material("preto_fosco", (0.015, 0.015, 0.016), 0.8)
    REF["foh"] = Vector((0, -88, 0))
    caixa("foh_base", (0, -88, 1.2), (9, 6, 2.4), preto, col)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cilindro("foh_poste", (sx * 4.2, -88 + sy * 2.7, 6), 0.12, 12, M["metal"], col, lados=10)
    caixa("foh_teto", (0, -88, 12.2), (10, 7, 0.4), preto, col)
    for x in (-30, 30):
        caixa("delay_torre", (x, -82, 9), (1.2, 1.2, 18), M["metal"], col, chanfro=0)
        for k in range(8):
            caixa("delay_cx", (x, -81.4, 17 - k * 0.5), (1.1, 0.8, 0.45), preto, col, chanfro=0.02)


def material_arquibancada():
    """Assentos coloridos que vão sendo cobertos pelo público (lotacao) e celulares à noite."""
    m = bpy.data.materials.new("arquibancada")
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    b = bsdf(m)
    b.inputs["Roughness"].default_value = 0.7
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # assentos: listras ao longo da fileira
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.08
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 0.82
    br.inputs["Color1"].default_value = (0.05, 0.09, 0.22, 1)
    br.inputs["Color2"].default_value = (0.08, 0.12, 0.28, 1)
    br.inputs["Mortar"].default_value = (0.25, 0.25, 0.25, 1)
    L.new(tc.outputs["UV"], br.inputs["Vector"])
    # público: manchas de roupas
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 2.2
    L.new(tc.outputs["UV"], vor.inputs["Vector"])
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.45
    hsv.inputs["Value"].default_value = 0.35
    L.new(vor.outputs["Color"], hsv.inputs["Color"])
    # máscara de lotação
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.05
    n.inputs["Detail"].default_value = 3
    L.new(tc.outputs["UV"], n.inputs["Vector"])
    rnd = nt.nodes.new("ShaderNodeTexWhiteNoise")
    L.new(vor.outputs["Position"], rnd.inputs["Vector"])
    mixr = nt.nodes.new("ShaderNodeMix")
    mixr.inputs["Factor"].default_value = 0.5
    L.new(n.outputs["Fac"], mixr.inputs["A"])
    L.new(rnd.outputs["Value"], mixr.inputs["B"])
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    L.new(mixr.outputs["Result"], lt.inputs[0])
    lot = no_controle(nt, "lotacao")
    sc = nt.nodes.new("ShaderNodeMapRange")
    sc.inputs["To Min"].default_value = 0.0
    sc.inputs["To Max"].default_value = 1.05
    L.new(lot, sc.inputs["Value"])
    L.new(sc.outputs["Result"], lt.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(lt.outputs[0], mix.inputs["Factor"])
    L.new(br.outputs["Color"], mix.inputs["A"])
    L.new(hsv.outputs["Color"], mix.inputs["B"])
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    # celulares: pontinhos que piscam
    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 1.6
    L.new(tc.outputs["UV"], vor2.inputs["Vector"])
    pt = nt.nodes.new("ShaderNodeMath")
    pt.operation = "LESS_THAN"
    pt.inputs[1].default_value = 0.09
    L.new(vor2.outputs["Distance"], pt.inputs[0])
    sel = nt.nodes.new("ShaderNodeTexWhiteNoise")
    sel.noise_dimensions = "4D"
    L.new(vor2.outputs["Position"], sel.inputs["Vector"])
    tq = nt.nodes.new("ShaderNodeMath")
    tq.operation = "FLOOR"
    tmul = nt.nodes.new("ShaderNodeMath")
    tmul.operation = "MULTIPLY"
    tmul.inputs[1].default_value = 0.6
    L.new(no_controle(nt, "tempo"), tmul.inputs[0])
    L.new(tmul.outputs[0], tq.inputs[0])
    L.new(tq.outputs[0], sel.inputs["W"])
    on = nt.nodes.new("ShaderNodeMath")
    on.operation = "GREATER_THAN"
    on.inputs[1].default_value = 0.7
    L.new(sel.outputs["Value"], on.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    L.new(pt.outputs[0], m1.inputs[0])
    L.new(on.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    L.new(m1.outputs[0], m2.inputs[0])
    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.inputs[1].default_value = 35.0
    L.new(no_controle(nt, "celulares_arq"), m3.inputs[0])
    L.new(m3.outputs[0], m2.inputs[1])
    b.inputs["Emission Color"].default_value = (0.85, 0.9, 1.0, 1)
    L.new(m2.outputs[0], b.inputs["Emission Strength"])
    m.cycles.emission_sampling = "NONE"
    return m


def material_piso_campo():
    m = bpy.data.materials.new("piso_campo")
    m.use_nodes = True
    nt = m.node_tree
    b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ck = nt.nodes.new("ShaderNodeTexBrick")
    ck.inputs["Scale"].default_value = 0.5
    ck.inputs["Mortar Size"].default_value = 0.015
    ck.inputs["Brick Width"].default_value = 1.0
    ck.inputs["Row Height"].default_value = 1.0
    ck.offset = 0.0
    ck.inputs["Color1"].default_value = (0.11, 0.11, 0.115, 1)
    ck.inputs["Color2"].default_value = (0.13, 0.13, 0.135, 1)
    ck.inputs["Mortar"].default_value = (0.05, 0.05, 0.05, 1)
    nt.links.new(tc.outputs["Object"], ck.inputs["Vector"])
    nt.links.new(ck.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    return m


def material_chao_externo():
    m = material("chao_externo", (0.16, 0.16, 0.16), 0.85)
    return ruido_rugosidade(m, escala=0.4, var=0.1, relevo=0.05, cor_var=0.25)


def nivel_refletores(f):
    sc = cena()
    sc["refletores"] = f
    for l in REF.get("luzes_refletor", []):
        l.data.energy = 900000 * f
        l.hide_render = f <= 0.001


def abrir_portao(t):
    """t de 0 (fechado) a 1 (aberto)."""
    for s, piv in zip((-1, 1), REF["folhas"]):
        piv.rotation_euler.z = s * math.radians(100) * t * -1


def material_predio():
    """Fachada de prédio: vidro escuro com grade de janelas; parte delas acesa (controle 'janelas')."""
    m = bpy.data.materials.new("predio")
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 2.2
    br.inputs["Row Height"].default_value = 3.4
    br.inputs["Mortar Size"].default_value = 0.45
    br.inputs["Color1"].default_value = (1, 1, 1, 1)
    br.inputs["Color2"].default_value = (1, 1, 1, 1)
    br.inputs["Mortar"].default_value = (0, 0, 0, 1)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    xy = nt.nodes.new("ShaderNodeMath")
    xy.operation = "ADD"
    L.new(sep.outputs["X"], xy.inputs[0])
    L.new(sep.outputs["Y"], xy.inputs[1])
    uv = nt.nodes.new("ShaderNodeCombineXYZ")
    L.new(xy.outputs[0], uv.inputs["X"])
    L.new(sep.outputs["Z"], uv.inputs["Y"])
    L.new(uv.outputs[0], br.inputs["Vector"])
    base = nt.nodes.new("ShaderNodeMix")
    base.data_type = "RGBA"
    L.new(br.outputs["Fac"], base.inputs["Factor"])
    tom = nt.nodes.new("ShaderNodeValToRGB")
    tom.color_ramp.elements[0].color = (0.25, 0.24, 0.22, 1)
    tom.color_ramp.elements[1].color = (0.6, 0.58, 0.55, 1)
    L.new(oi.outputs["Random"], tom.inputs["Fac"])
    L.new(tom.outputs["Color"], base.inputs["B"])
    base.inputs["A"].default_value = (0.03, 0.04, 0.05, 1)
    L.new(base.outputs["Result"], b.inputs["Base Color"])
    rug = nt.nodes.new("ShaderNodeMapRange")
    rug.inputs["To Min"].default_value = 0.06
    rug.inputs["To Max"].default_value = 0.75
    L.new(br.outputs["Fac"], rug.inputs["Value"])
    L.new(rug.outputs["Result"], b.inputs["Roughness"])
    # janelas acesas
    cel = nt.nodes.new("ShaderNodeTexWhiteNoise")
    fl = nt.nodes.new("ShaderNodeVectorMath")
    fl.operation = "SNAP"
    fl.inputs[1].default_value = (2.2, 3.4, 1.0)
    L.new(uv.outputs[0], fl.inputs[0])
    L.new(fl.outputs[0], cel.inputs["Vector"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    L.new(cel.outputs["Value"], gt.inputs[0])
    # quanto menor o controle 'janelas', menos janelas acesas (limiar = 1 - 0.3 * janelas)
    lim = nt.nodes.new("ShaderNodeMath")
    lim.operation = "MULTIPLY_ADD"
    lim.inputs[1].default_value = -0.3
    lim.inputs[2].default_value = 1.0
    L.new(no_controle(nt, "janelas"), lim.inputs[0])
    L.new(lim.outputs[0], gt.inputs[1])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(br.outputs["Fac"], inv.inputs[1])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    L.new(gt.outputs[0], m1.inputs[0])
    L.new(inv.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    L.new(m1.outputs[0], m2.inputs[0])
    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.inputs[1].default_value = 4.0
    L.new(no_controle(nt, "janelas"), m3.inputs[0])
    L.new(m3.outputs[0], m2.inputs[1])
    b.inputs["Emission Color"].default_value = (1.0, 0.75, 0.45, 1)
    L.new(m2.outputs[0], b.inputs["Emission Strength"])
    m.cycles.emission_sampling = "NONE"
    controle("janelas", 0.0)
    return m


def construir_cidade(semente=11):
    """Prédios em volta (bem longe), deixando livre o corredor da ferrovia ao norte."""
    random.seed(semente)
    col = colecao("cidade")
    mat = material_predio()
    bm = bmesh.new()
    n = 0
    tentativas = 0
    while n < 260 and tentativas < 5000:
        tentativas += 1
        r = random.uniform(330, 1500)
        a = random.uniform(0, math.tau)
        x, y = CX + r * math.cos(a), CY + r * math.sin(a)
        if abs(x) < 90 and y > 60:
            continue  # corredor do trem
        w, d = random.uniform(18, 45), random.uniform(18, 45)
        h = random.uniform(12, 40) * (1.0 + 2.2 * max(0.0, 1 - r / 1500) * random.random())
        if r > 900 and random.random() < 0.3:
            h *= 2.2
        from mathutils import Matrix
        mtx = Matrix.Translation((x, y, h / 2)) @ Matrix.Rotation(random.uniform(-0.3, 0.3), 4, "Z") @ Matrix.Diagonal((w, d, h, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)
        n += 1
    o = malha_bm("predios", bm, col, mat)
    # cada prédio vira um objeto separado (para variar a cor por 'Random')
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    return col
