"""Pessoas: bonecos de corpo inteiro (skin modifier) e multidão instanciada com geometry nodes."""
import bpy, bmesh, math, random
from mathutils import Vector
from .base import cena, colecao, malha_bm, aplicar_modificadores, material, no_controle, controle, bsdf

REF = {}

# Juntas do corpo (metros), virado para +Y.  Raios (x, y) da pele.
CORPO = {
    "pelve": ((0, 0, 0.98), (0.15, 0.10)),
    "cintura": ((0, 0, 1.12), (0.13, 0.09)),
    "peito": ((0, 0, 1.36), (0.17, 0.10)),
    "pescoco": ((0, 0, 1.53), (0.055, 0.055)),
    "cabeca_base": ((0, 0.0, 1.58), (0.06, 0.06)),
    "ombro_e": ((0.2, 0, 1.45), (0.065, 0.06)),
    "ombro_d": ((-0.2, 0, 1.45), (0.065, 0.06)),
    "quadril_e": ((0.1, 0, 0.94), (0.085, 0.085)),
    "quadril_d": ((-0.1, 0, 0.94), (0.085, 0.085)),
}


def pose_base():
    return {
        "cotovelo_e": (0.25, 0.0, 1.17), "mao_e": (0.27, 0.06, 0.92),
        "cotovelo_d": (-0.25, 0.0, 1.17), "mao_d": (-0.27, 0.06, 0.92),
        "joelho_e": (0.11, 0.02, 0.52), "pe_e": (0.12, -0.02, 0.07), "ponta_e": (0.12, 0.13, 0.03),
        "joelho_d": (-0.11, 0.02, 0.52), "pe_d": (-0.12, -0.02, 0.07), "ponta_d": (-0.12, 0.13, 0.03),
    }


POSES = {
    "parado": {},
    "celular": {"cotovelo_d": (-0.22, 0.25, 1.38), "mao_d": (-0.14, 0.42, 1.72)},
    "bracos": {"cotovelo_e": (0.36, 0.05, 1.72), "mao_e": (0.42, 0.1, 2.02), "cotovelo_d": (-0.36, 0.05, 1.72), "mao_d": (-0.42, 0.1, 2.02)},
    "punho": {"cotovelo_d": (-0.27, 0.12, 1.75), "mao_d": (-0.22, 0.2, 2.06)},
    "palmas": {"cotovelo_e": (0.24, 0.22, 1.33), "mao_e": (0.03, 0.4, 1.5), "cotovelo_d": (-0.24, 0.22, 1.33), "mao_d": (-0.03, 0.4, 1.5)},
    "corre_a": {"cotovelo_e": (0.24, 0.2, 1.2), "mao_e": (0.22, 0.38, 1.33), "cotovelo_d": (-0.24, -0.18, 1.2), "mao_d": (-0.22, -0.25, 1.0),
                "joelho_e": (0.11, 0.32, 0.6), "pe_e": (0.12, 0.3, 0.12), "ponta_e": (0.12, 0.44, 0.1),
                "joelho_d": (-0.11, -0.1, 0.5), "pe_d": (-0.12, -0.38, 0.2), "ponta_d": (-0.12, -0.3, 0.12)},
    "corre_b": {"cotovelo_d": (-0.24, 0.2, 1.2), "mao_d": (-0.22, 0.38, 1.33), "cotovelo_e": (0.24, -0.18, 1.2), "mao_e": (0.22, -0.25, 1.0),
                "joelho_d": (-0.11, 0.32, 0.6), "pe_d": (-0.12, 0.3, 0.12), "ponta_d": (-0.12, 0.44, 0.1),
                "joelho_e": (0.11, -0.1, 0.5), "pe_e": (0.12, -0.38, 0.2), "ponta_e": (0.12, -0.3, 0.12)},
}

ARESTAS = [("pelve", "cintura"), ("cintura", "peito"), ("peito", "pescoco"), ("pescoco", "cabeca_base"),
           ("peito", "ombro_e"), ("ombro_e", "cotovelo_e"), ("cotovelo_e", "mao_e"),
           ("peito", "ombro_d"), ("ombro_d", "cotovelo_d"), ("cotovelo_d", "mao_d"),
           ("pelve", "quadril_e"), ("quadril_e", "joelho_e"), ("joelho_e", "pe_e"), ("pe_e", "ponta_e"),
           ("pelve", "quadril_d"), ("quadril_d", "joelho_d"), ("joelho_d", "pe_d"), ("pe_d", "ponta_d")]
RAIOS = {"cotovelo_e": (0.048, 0.048), "cotovelo_d": (0.048, 0.048), "mao_e": (0.042, 0.03), "mao_d": (0.042, 0.03),
         "joelho_e": (0.06, 0.06), "joelho_d": (0.06, 0.06), "pe_e": (0.045, 0.05), "pe_d": (0.045, 0.05),
         "ponta_e": (0.04, 0.03), "ponta_d": (0.04, 0.03)}


def juntas(pose, extra=None):
    J = {k: v[0] for k, v in CORPO.items()}
    J.update(pose_base())
    J.update(POSES.get(pose, {}) if isinstance(pose, str) else pose)
    if extra:
        J.update(extra)
    return J


def boneco(nome, pose="parado", col=None, mat_roupa=None, mat_pele=None, extra=None, sub=1, cabeca=True):
    """Cria um boneco de corpo inteiro. Retorna o objeto (malha já aplicada)."""
    J = juntas(pose, extra)
    nomes = list(J.keys())
    me = bpy.data.meshes.new(nome)
    me.from_pydata([J[n] for n in nomes], [(nomes.index(a), nomes.index(b)) for a, b in ARESTAS], [])
    o = bpy.data.objects.new(nome, me)
    (col or cena().collection).objects.link(o)
    sk = o.modifiers.new("pele", "SKIN")
    sk.use_smooth_shade = True
    sv = me.skin_vertices[0].data
    for i, n in enumerate(nomes):
        r = CORPO[n][1] if n in CORPO else RAIOS.get(n, (0.05, 0.05))
        sv[i].radius = r
    sv[nomes.index("pelve")].use_root = True
    sd = o.modifiers.new("sub", "SUBSURF")
    sd.levels = sub
    sd.render_levels = sub
    aplicar_modificadores(o)
    if mat_roupa:
        o.data.materials.append(mat_roupa)
    if cabeca:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        c = Vector(J["cabeca_base"]) + Vector((0, 0.01, 0.09))
        geom = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.1)
        for v in geom["verts"]:
            v.co = Vector((v.co.x * 0.9, v.co.y * 1.0, v.co.z * 1.16)) + c
        for f in bm.faces:
            if all(v in geom["verts"] for v in f.verts):
                f.material_index = 1
                f.smooth = True
        bm.to_mesh(o.data)
        bm.free()
        o.data.materials.append(mat_pele or mat_roupa)
    return o


def materiais():
    M = {}
    # roupa: cor aleatória por pessoa (Object Info > Random)
    m = bpy.data.materials.new("roupa")
    m.use_nodes = True
    nt = m.node_tree
    b = bsdf(m)
    b.inputs["Roughness"].default_value = 0.85
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    cores = [(0.0, (0.012, 0.012, 0.013)), (0.32, (0.03, 0.035, 0.06)), (0.48, (0.09, 0.09, 0.09)),
             (0.6, (0.02, 0.03, 0.012)), (0.7, (0.5, 0.5, 0.48)), (0.8, (0.25, 0.02, 0.02)), (0.88, (0.1, 0.06, 0.03)),
             (0.95, (0.25, 0.2, 0.05))]
    cr.elements[0].position, cr.elements[0].color = cores[0][0], (*cores[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = cores[1][0], (*cores[1][1], 1)
    for p, c in cores[2:]:
        e = cr.elements.new(p)
        e.color = (*c, 1)
    nt.links.new(oi.outputs["Random"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    M["roupa"] = m
    # cabeça: pele na frente, cabelo atrás/em cima
    m = bpy.data.materials.new("cabeca")
    m.use_nodes = True
    nt = m.node_tree
    b = bsdf(m)
    b.inputs["Roughness"].default_value = 0.55
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    pele = nt.nodes.new("ShaderNodeValToRGB")
    pele.color_ramp.elements[0].color = (0.12, 0.06, 0.035, 1)
    pele.color_ramp.elements[1].color = (0.62, 0.4, 0.3, 1)
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
    nt.links.new(oi.outputs["Random"], wn.inputs["Vector"])
    nt.links.new(wn.outputs["Value"], pele.inputs["Fac"])
    cab = nt.nodes.new("ShaderNodeValToRGB")
    cab.color_ramp.elements[0].color = (0.01, 0.008, 0.006, 1)
    cab.color_ramp.elements[1].color = (0.3, 0.2, 0.08, 1)
    cab.color_ramp.elements[1].position = 1.0
    nt.links.new(oi.outputs["Random"], cab.inputs["Fac"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # rosto: y > 0.02 e z < 1.71
    a = nt.nodes.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = 0.02
    nt.links.new(sep.outputs["Y"], a.inputs[0])
    z = nt.nodes.new("ShaderNodeMath"); z.operation = "LESS_THAN"; z.inputs[1].default_value = 1.71
    nt.links.new(sep.outputs["Z"], z.inputs[0])
    e = nt.nodes.new("ShaderNodeMath"); e.operation = "MULTIPLY"
    nt.links.new(a.outputs[0], e.inputs[0]); nt.links.new(z.outputs[0], e.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(e.outputs[0], mix.inputs["Factor"])
    nt.links.new(cab.outputs["Color"], mix.inputs["A"])
    nt.links.new(pele.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    M["cabeca"] = m
    # celular: tela/lanterna acesa em parte das pessoas
    m = bpy.data.materials.new("celular")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.85, 0.9, 1.0, 1)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.25
    nt.links.new(oi.outputs["Random"], gt.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.inputs[1].default_value = 22.0
    nt.links.new(gt.outputs[0], m1.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(no_controle(nt, "celulares"), m2.inputs[1])
    nt.links.new(m2.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    M["celular"] = m
    controle("celulares", 0.0)
    return M


def variantes(M, col_nome="pessoas_variantes", poses=("parado", "celular", "bracos", "punho", "palmas", "parado")):
    col = colecao(col_nome)
    col.hide_render = True
    objs = []
    for i, p in enumerate(poses):
        o = boneco(f"pessoa_{i}_{p}", p, col, M["roupa"], M["cabeca"], sub=1)
        if p == "celular":
            bm = bmesh.new()
            bm.from_mesh(o.data)
            J = juntas(p)
            c = Vector(J["mao_d"]) + Vector((0, 0.02, 0.09))
            g = bmesh.ops.create_cube(bm, size=1.0)
            for v in g["verts"]:
                v.co = Vector((v.co.x * 0.075, v.co.y * 0.012, v.co.z * 0.15)) + c
            for f in bm.faces:
                if all(v in g["verts"] for v in f.verts):
                    f.material_index = 2
            bm.to_mesh(o.data)
            bm.free()
            o.data.materials.append(M["celular"])
        objs.append(o)
    return col, objs


def arvore_multidao(nome, col_variantes, freq=2.2, alterna=False):
    """Geometry nodes: instancia bonecos nos pontos; 'Lotacao' esconde quem ainda não chegou; 'Pulo' faz pular."""
    ng = bpy.data.node_groups.new(nome, "GeometryNodeTree")
    it = ng.interface
    it.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    it.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    L = ng.links
    gi = N.new("NodeGroupInput")
    go = N.new("NodeGroupOutput")
    v_lot = N.new("ShaderNodeValue")
    v_lot.name = "lotacao"
    v_lot.outputs[0].default_value = 1.0
    v_pulo = N.new("ShaderNodeValue")
    v_pulo.name = "pulo"
    v_pulo.outputs[0].default_value = 0.0

    def attr(nome, tipo="FLOAT"):
        a = N.new("GeometryNodeInputNamedAttribute")
        a.data_type = tipo
        a.inputs["Name"].default_value = nome
        return a.outputs["Attribute"]

    def mth(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                L.new(v, n.inputs[k])
        return n.outputs[0]

    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = col_variantes
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    ip = N.new("GeometryNodeInstanceOnPoints")
    ip.inputs["Pick Instance"].default_value = True
    L.new(gi.outputs["Geometry"], ip.inputs["Points"])
    L.new(ci.outputs[0], ip.inputs["Instance"])
    t = N.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    var = attr("variante")
    if alterna:  # alterna entre duas poses de corrida 4x por segundo
        passo = mth("FLOOR", mth("ADD", mth("MULTIPLY", t, 4.0), mth("MULTIPLY", attr("fase"), 2.0)))
        var = mth("ADD", var, mth("MODULO", passo, 2.0))
    L.new(var, ip.inputs["Instance Index"])
    sel = mth("LESS_THAN", attr("ordem"), v_lot.outputs[0])
    L.new(sel, ip.inputs["Selection"])
    rot = N.new("ShaderNodeCombineXYZ")
    L.new(attr("rot"), rot.inputs["Z"])
    L.new(rot.outputs[0], ip.inputs["Rotation"])
    esc = attr("escala")
    L.new(esc, ip.inputs["Scale"])
    # pulo: |sen(2*pi*f*t + fase)| * pulo * 0.28
    onda = mth("ABSOLUTE", mth("SINE", mth("ADD", mth("MULTIPLY", t, freq * math.tau), mth("MULTIPLY", attr("fase"), math.tau))))
    dz = mth("MULTIPLY", mth("MULTIPLY", onda, v_pulo.outputs[0]), mth("ADD", 0.12, mth("MULTIPLY", attr("fase"), 0.2)))
    tr = N.new("GeometryNodeTranslateInstances")
    off = N.new("ShaderNodeCombineXYZ")
    L.new(dz, off.inputs["Z"])
    L.new(ip.outputs["Instances"], tr.inputs["Instances"])
    L.new(off.outputs[0], tr.inputs["Translation"])
    L.new(tr.outputs["Instances"], go.inputs["Geometry"])
    return ng


def nuvem_de_pontos(nome, pontos, col):
    """pontos: lista de dicts com co, variante, ordem, fase, escala, rot."""
    me = bpy.data.meshes.new(nome)
    me.from_pydata([p["co"] for p in pontos], [], [])
    for chave, tipo in (("variante", "FLOAT"), ("ordem", "FLOAT"), ("fase", "FLOAT"), ("escala", "FLOAT"), ("rot", "FLOAT")):
        a = me.attributes.new(chave, tipo, "POINT")
        a.data.foreach_set("value", [float(p[chave]) for p in pontos])
    o = bpy.data.objects.new(nome, me)
    col.objects.link(o)
    return o


def pontos_campo(evitar, densidade=2.0, semente=3):
    """Gera posições do público no gramado; 'evitar(x, y)' diz onde não pode ter gente."""
    from .estadio import CX, CY, A, B, dentro_campo
    random.seed(semente)
    passo = 1.0 / math.sqrt(densidade)
    pts = []
    y = -10.2
    while y > CY - B + 2:
        x = -A
        while x < A:
            px = x + random.uniform(-0.35, 0.35) * passo
            py = y + random.uniform(-0.35, 0.35) * passo
            if dentro_campo(px, py, 1.5) and not evitar(px, py):
                dist = (-10.2 - py) / (B * 1.6)
                pts.append(dict(co=(px, py, 0.02), ordem=min(0.999, 0.65 * dist + 0.35 * random.random()),
                                fase=random.random(), escala=random.uniform(0.9, 1.08),
                                rot=math.radians(random.uniform(-25, 25)) + math.atan2(-px * 0.15, 30),
                                variante=_sortear()))
            x += passo * (1.0 + 0.25 * max(0, (-py - 40) / 80))
        y -= passo * (1.0 + 0.25 * max(0, (-y - 40) / 80))
    return pts


def _sortear():
    r = random.random()
    if r < 0.42:
        return 0
    if r < 0.62:
        return 1
    if r < 0.74:
        return 2
    if r < 0.84:
        return 3
    if r < 0.92:
        return 4
    return 5


def construir_campo(evitar, densidade=2.0):
    M = materiais()
    REF["M"] = M
    colv, _ = variantes(M)
    col = colecao("publico")
    pts = pontos_campo(evitar, densidade)
    o = nuvem_de_pontos("publico_campo", pts, col)
    mod = o.modifiers.new("multidao", "NODES")
    mod.node_group = arvore_multidao("multidao", colv)
    REF["campo"] = o
    REF["mod"] = mod
    REF["n"] = len(pts)
    return o


def ajustar(lotacao=None, pulo=None, mod=None):
    mod = mod or REF.get("mod")
    if not mod:
        return
    ng = mod.node_group
    if lotacao is not None:
        ng.nodes["lotacao"].outputs[0].default_value = float(lotacao)
    if pulo is not None:
        ng.nodes["pulo"].outputs[0].default_value = float(pulo)
