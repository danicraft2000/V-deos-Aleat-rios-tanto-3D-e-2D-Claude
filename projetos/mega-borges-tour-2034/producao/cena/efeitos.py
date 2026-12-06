"""Efeitos: partículas (fogos, faíscas), fumaça, fogo das torres, feixes de luz e lasers."""
import bpy, bmesh, math, random
from mathutils import Vector
from .base import (cena, colecao, malha_bm, material, no_controle, controle, luz, so_visivel_para_camera, bsdf, FPS)

REF = {"sistemas": [], "fumacas": [], "refletores": []}
G = Vector((0, 0, -9.8))


# ======================= partículas (rastros brilhantes) =======================
def material_particula(nome, forca=60.0):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    ac = nt.nodes.new("ShaderNodeAttribute")
    ac.attribute_type = "GEOMETRY"
    ac.attribute_name = "cor"
    ab = nt.nodes.new("ShaderNodeAttribute")
    ab.attribute_type = "GEOMETRY"
    ab.attribute_name = "brilho"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = forca
    nt.links.new(ab.outputs["Fac"], mul.inputs[0])
    nt.links.new(ac.outputs["Color"], em.inputs["Color"])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    return m


def arvore_rastros(nome, mat):
    ng = bpy.data.node_groups.new(nome, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    mc = N.new("GeometryNodeMeshToCurve")
    L.new(gi.outputs[0], mc.inputs["Mesh"])
    ra = N.new("GeometryNodeInputNamedAttribute")
    ra.data_type = "FLOAT"
    ra.inputs["Name"].default_value = "raio"
    pc = N.new("GeometryNodeCurvePrimitiveCircle")
    pc.inputs["Resolution"].default_value = 5
    pc.inputs["Radius"].default_value = 1.0
    cm = N.new("GeometryNodeCurveToMesh")
    L.new(mc.outputs[0], cm.inputs["Curve"])
    # No Blender 5 o Curve to Mesh não usa mais o raio da curva sozinho: a espessura entra pelo "Scale".
    L.new(ra.outputs["Attribute"], cm.inputs["Scale"])
    L.new(pc.outputs["Curve"], cm.inputs["Profile Curve"])
    cm.inputs["Fill Caps"].default_value = True
    sm = N.new("GeometryNodeSetMaterial")
    sm.inputs["Material"].default_value = mat
    L.new(cm.outputs[0], sm.inputs["Geometry"])
    L.new(sm.outputs[0], go.inputs[0])
    return ng


class Particulas:
    """Partículas balísticas com arrasto; cada uma vira um rastro (tubo brilhante)."""

    def __init__(self, nome, forca=60.0, luzes=0, energia_luz=0.0, col=None):
        self.nome = nome
        self.parts = []
        me = bpy.data.meshes.new(nome)
        self.obj = bpy.data.objects.new(nome, me)
        (col or colecao("efeitos")).objects.link(self.obj)
        mat = material_particula(nome + "_mat", forca)
        mod = self.obj.modifiers.new("rastros", "NODES")
        mod.node_group = arvore_rastros(nome + "_gn", mat)
        so_visivel_para_camera(self.obj)
        self.obj.visible_glossy = True
        self.explosoes = []  # (t0, pos, cor, energia, duração) para as luzes
        self.luzes = [luz(f"{nome}_luz{i}", "POINT", (0, 0, -100), 0, raio=2.0, col=col or colecao("efeitos")) for i in range(luzes)]
        self.energia_luz = energia_luz
        REF["sistemas"].append(self)

    def add(self, t0, p0, v0, vida, cor, raio=0.08, arrasto=0.6, gravidade=1.0, rastro=0.12, cintila=0.0):
        self.parts.append(dict(t0=t0, p0=Vector(p0), v0=Vector(v0), vida=vida, cor=cor, raio=raio, k=arrasto,
                               g=gravidade, rastro=rastro, cint=cintila, sem=random.random() * 100))

    @staticmethod
    def pos(p, a):
        k = p["k"]
        g = G * p["g"]
        if k < 1e-4:
            return p["p0"] + p["v0"] * a + 0.5 * g * a * a
        e = (1 - math.exp(-k * a)) / k
        return p["p0"] + (g / k) * a + (p["v0"] - g / k) * e

    def atualizar(self, t):
        vs, es, cores, brilhos, raios = [], [], [], [], []
        for p in self.parts:
            a = t - p["t0"]
            if a < 0 or a > p["vida"]:
                continue
            a0 = max(0.0, a - p["rastro"])
            q1 = self.pos(p, a)
            q0 = self.pos(p, a0)
            if (q1 - q0).length < 1e-3:
                q0 = q1 - Vector((0, 0, 0.01))
            f = (1 - a / p["vida"]) ** 1.4
            if p["cint"]:
                f *= 0.55 + 0.45 * abs(math.sin(p["sem"] + a * 37.0)) ** 0.5 if a > p["vida"] * 0.5 else 1.0
            n = len(vs)
            vs += [q0[:], q1[:]]
            es.append((n, n + 1))
            cores += [p["cor"], p["cor"]]
            brilhos += [f * 0.35, f]
            raios += [p["raio"] * 0.6, p["raio"]]
        me = self.obj.data
        me.clear_geometry()
        me.from_pydata(vs, es, [])
        if vs:
            ac = me.attributes.new("cor", "FLOAT_COLOR", "POINT")
            ac.data.foreach_set("color", [c for cor in cores for c in (*cor, 1.0)])
            ab = me.attributes.new("brilho", "FLOAT", "POINT")
            ab.data.foreach_set("value", brilhos)
            ar = me.attributes.new("raio", "FLOAT", "POINT")
            ar.data.foreach_set("value", raios)
        me.update()
        # luzes das explosões (as mais recentes e ainda vivas)
        vivas = [(t - t0, pos, cor, en, dur) for t0, pos, cor, en, dur in self.explosoes if 0 <= t - t0 <= dur]
        vivas.sort(key=lambda x: x[0])
        for i, l in enumerate(self.luzes):
            if i < len(vivas):
                a, pos, cor, en, dur = vivas[i]
                l.location = pos
                l.data.color = cor
                l.data.energy = en * (1 - a / dur) ** 2
                l.hide_render = False
            else:
                l.data.energy = 0
                l.hide_render = True


def cor_hex(h):
    h = h.lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4))


def fogo_de_artificio(sis, t0, base, altura, cor, n=180, tipo="peonia", luz_energia=4.0e6):
    """Lança um morteiro de 'base' que explode a 'altura' metros, no tempo t0 + subida."""
    base = Vector(base)
    subida = 1.6 + altura / 120.0
    vz = altura / subida + 0.5 * 9.8 * subida * 0.55
    alvo = base + Vector((random.uniform(-8, 8), random.uniform(-8, 8), altura))
    v0 = (alvo - base) / subida
    v0.z = vz
    sis.add(t0, base, v0, subida, (1.0, 0.75, 0.4), raio=0.12, arrasto=0.0, gravidade=0.55, rastro=0.35)
    tb = t0 + subida
    pb = Particulas.pos(dict(p0=base, v0=v0, k=0.0, g=0.55), subida)
    vel = 26.0 + altura * 0.12
    for i in range(n):
        d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        if tipo == "salgueiro":
            sis.add(tb, pb, d * vel * random.uniform(0.85, 1.0), random.uniform(3.2, 4.2), cor, raio=0.16,
                    arrasto=0.9, gravidade=0.5, rastro=0.9, cintila=1.0)
        elif tipo == "anel":
            d = Vector((d.x, d.y, 0.15 * d.z)).normalized()
            sis.add(tb, pb, d * vel, random.uniform(1.6, 2.1), cor, raio=0.16, arrasto=1.2, gravidade=0.25, rastro=0.25)
        else:
            sis.add(tb, pb, d * vel * random.uniform(0.92, 1.0), random.uniform(1.8, 2.4), cor, raio=0.15,
                    arrasto=1.1, gravidade=0.35, rastro=0.3, cintila=0.6)
    sis.explosoes.append((tb, pb, cor, luz_energia, 1.6))
    return tb


def faiscas(sis, t0, t1, origem_fn, taxa=60, cor=(1.0, 0.55, 0.15), vel=(4, 9), vida=(0.3, 0.8), dirb=Vector((0, 0, 1)), abertura=0.8,
            raio=0.025, gravidade=1.0):
    """Faíscas contínuas entre t0 e t1; origem_fn(t) dá a posição de saída."""
    t = t0
    while t < t1:
        d = (Vector(dirb) + Vector((random.gauss(0, abertura), random.gauss(0, abertura), random.gauss(0, abertura)))).normalized()
        sis.add(t, origem_fn(t), d * random.uniform(*vel), random.uniform(*vida), cor, raio=raio, arrasto=0.4,
                gravidade=gravidade, rastro=0.06)
        t += 1.0 / taxa * random.uniform(0.5, 1.5)


# ======================= fumaça (planos virados para a câmera) =======================
def material_fumaca(nome="fumaca", densidade=0.6, cor=(0.55, 0.55, 0.56), escuro=False):
    """Fumaça em 'sprites': ruído suave com borda redonda, difusa + translúcida (brilha em contraluz)."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    oi = nt.nodes.new("ShaderNodeObjectInfo")

    def mth(op, a, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                L.new(v, n.inputs[k])
        return n.outputs[0]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 5
    nz.inputs["Roughness"].default_value = 0.6
    vec = nt.nodes.new("ShaderNodeVectorMath")
    vec.operation = "ADD"
    L.new(tc.outputs["Object"], vec.inputs[0])
    L.new(oi.outputs["Random"], vec.inputs[1])
    L.new(vec.outputs[0], nz.inputs["Vector"])
    L.new(mth("ADD", mth("MULTIPLY", no_controle(nt, "tempo"), 0.25), mth("MULTIPLY", oi.outputs["Random"], 10.0)), nz.inputs["W"])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L.new(tc.outputs["Object"], ln.inputs[0])
    borda = mth("MAXIMUM", mth("SUBTRACT", 1.0, mth("POWER", ln.outputs["Value"], 2.0)), 0.0)
    a = mth("MULTIPLY", mth("MAXIMUM", mth("SUBTRACT", nz.outputs["Fac"], 0.36), 0.0), 3.2)
    a = mth("MULTIPLY", mth("MULTIPLY", a, borda), oi.outputs["Alpha"])
    a = mth("MINIMUM", mth("MULTIPLY", a, densidade), 1.0)
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (*cor, 1)
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tl.inputs["Color"].default_value = (*cor, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs["Fac"].default_value = 0.55
    L.new(df.outputs[0], mx.inputs[1])
    L.new(tl.outputs[0], mx.inputs[2])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    fim = nt.nodes.new("ShaderNodeMixShader")
    L.new(a, fim.inputs["Fac"])
    L.new(tr.outputs[0], fim.inputs[1])
    L.new(mx.outputs[0], fim.inputs[2])
    L.new(fim.outputs[0], out.inputs["Surface"])
    return m


class Fumaca:
    """Baforadas de fumaça: cada uma é um grupo de planos virados para a câmera que nasce, cresce, sobe e some."""

    def __init__(self, nome, n, mat, col=None, camadas=3):
        self.puffs = []
        self.eventos = []
        col = col or colecao("efeitos")
        cam = cena().camera
        for i in range(n):
            piv = bpy.data.objects.new(f"{nome}{i}", None)
            col.objects.link(piv)
            planos = []
            for k in range(camadas):
                bm = bmesh.new()
                bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
                o = malha_bm(f"{nome}{i}_{k}", bm, col, mat)
                o.parent = piv
                o.location = (random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25))
                o.scale = (random.uniform(0.85, 1.15),) * 3
                c = o.constraints.new("TRACK_TO")
                c.target = cam
                c.track_axis = "TRACK_Z"
                c.up_axis = "UP_Y"
                o.visible_shadow = False
                o.hide_render = True
                planos.append(o)
            self.puffs.append((piv, planos))
        REF["fumacas"].append(self)

    def add(self, t0, pos, vel, vida, r0, r1, dens=1.0, subida=1.0):
        self.eventos.append(dict(t0=t0, p=Vector(pos), v=Vector(vel), vida=vida, r0=r0, r1=r1, d=dens, s=subida))

    def atualizar(self, t):
        vivos = [e for e in self.eventos if 0 <= t - e["t0"] <= e["vida"]]
        vivos = vivos[-len(self.puffs):]
        for i, (piv, planos) in enumerate(self.puffs):
            if i < len(vivos):
                e = vivos[i]
                a = t - e["t0"]
                u = a / e["vida"]
                k = 1.6
                desl = e["v"] * (1 - math.exp(-k * a)) / k + Vector((0, 0, e["s"] * a))
                piv.location = e["p"] + desl
                r = e["r0"] + (e["r1"] - e["r0"]) * (1 - (1 - u) ** 2)
                piv.scale = (r, r, r)
                alfa = e["d"] * min(1.0, a * 6) * (1 - u) ** 1.5
                for o in planos:
                    o.color = (1, 1, 1, alfa)
                    o.hide_render = False
            else:
                for o in planos:
                    o.hide_render = True


# ======================= fogo das torres (volume emissivo) =======================
def material_fogo(controle_nome):
    m = bpy.data.materials.new("fogo_" + controle_nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Density"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    t = no_controle(nt, "tempo")

    def mth(op, a, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                L.new(v, n.inputs[k])
        return n.outputs[0]

    # coordenada que sobe com o tempo
    cx = mth("SUBTRACT", sep.outputs["X"], 0.5)
    cy = mth("SUBTRACT", sep.outputs["Y"], 0.5)
    r = mth("MULTIPLY", mth("SQRT", mth("ADD", mth("MULTIPLY", cx, cx), mth("MULTIPLY", cy, cy))), 2.0)
    z = sep.outputs["Z"]
    v = nt.nodes.new("ShaderNodeCombineXYZ")
    L.new(mth("MULTIPLY", sep.outputs["X"], 2.5), v.inputs["X"])
    L.new(mth("MULTIPLY", sep.outputs["Y"], 2.5), v.inputs["Y"])
    L.new(mth("SUBTRACT", mth("MULTIPLY", z, 3.0), mth("MULTIPLY", t, 4.5)), v.inputs["Z"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 6
    nz.inputs["Roughness"].default_value = 0.55
    L.new(v.outputs[0], nz.inputs["Vector"])
    L.new(mth("MULTIPLY", t, 1.3), nz.inputs["W"])
    nivel = no_controle(nt, controle_nome)
    # altura da chama cresce com o nível
    alt = mth("ADD", mth("MULTIPLY", nivel, 0.85), 0.05)
    forma = mth("SUBTRACT", mth("SUBTRACT", 1.0, mth("DIVIDE", z, alt)), mth("MULTIPLY", r, mth("ADD", 0.6, mth("MULTIPLY", z, 1.2))))
    massa = mth("MULTIPLY", mth("ADD", forma, mth("MULTIPLY", mth("SUBTRACT", nz.outputs["Fac"], 0.5), 1.4)), 2.6)
    massa = mth("MAXIMUM", massa, 0.0)
    massa = mth("MULTIPLY", mth("MINIMUM", massa, 1.0), mth("MINIMUM", mth("MULTIPLY", nivel, 3.0), 1.0))
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.0, 0.0, 0.0, 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (1.0, 0.85, 0.45, 1)
    e = cr.elements.new(0.25)
    e.color = (0.6, 0.06, 0.0, 1)
    e = cr.elements.new(0.6)
    e.color = (1.0, 0.38, 0.03, 1)
    L.new(massa, ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], pv.inputs["Emission Color"])
    L.new(mth("MULTIPLY", mth("POWER", massa, 1.5), 45.0), pv.inputs["Emission Strength"])
    L.new(pv.outputs[0], out.inputs["Volume"])
    return m


def chama(nome, base, altura, raio, controle_nome, col=None):
    col = col or colecao("efeitos")
    controle(controle_nome, 0.0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    o = malha_bm(nome, bm, col, material_fogo(controle_nome))
    o.scale = (raio * 2, raio * 2, altura)
    o.location = Vector(base) + Vector((0, 0, altura / 2))
    o.visible_shadow = False
    l = luz(nome + "_luz", "POINT", Vector(base) + Vector((0, 0, altura * 0.3)), 0, (1.0, 0.45, 0.1), raio=raio, col=col)
    REF.setdefault("chamas", []).append((o, l, controle_nome))
    return o


# ======================= feixes de luz (moving heads) e lasers =======================
def material_feixe():
    m = bpy.data.materials.new("feixe")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    add = nt.nodes.new("ShaderNodeAddShader")
    rgb = nt.nodes.new("ShaderNodeCombineColor")
    L.new(no_controle(nt, "feixe_r"), rgb.inputs[0])
    L.new(no_controle(nt, "feixe_g"), rgb.inputs[1])
    L.new(no_controle(nt, "feixe_b"), rgb.inputs[2])
    L.new(rgb.outputs[0], em.inputs["Color"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    face = nt.nodes.new("ShaderNodeMath")
    face.operation = "POWER"
    face.inputs[1].default_value = 3.0
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], inv.inputs[1])
    L.new(inv.outputs[0], face.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    ao = nt.nodes.new("ShaderNodeMath")
    ao.operation = "POWER"
    ao.inputs[1].default_value = 1.8
    inv2 = nt.nodes.new("ShaderNodeMath")
    inv2.operation = "SUBTRACT"
    inv2.inputs[0].default_value = 1.0
    L.new(sep.outputs["Z"], inv2.inputs[1])
    L.new(inv2.outputs[0], ao.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 0.08
    nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(no_controle(nt, "tempo"), nz.inputs["W"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.35
    mr.inputs["To Max"].default_value = 1.4
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    a = nt.nodes.new("ShaderNodeMath")
    a.operation = "MULTIPLY"
    L.new(face.outputs[0], a.inputs[0])
    L.new(ao.outputs[0], a.inputs[1])
    b = nt.nodes.new("ShaderNodeMath")
    b.operation = "MULTIPLY"
    L.new(a.outputs[0], b.inputs[0])
    L.new(mr.outputs[0], b.inputs[1])
    c = nt.nodes.new("ShaderNodeMath")
    c.operation = "MULTIPLY"
    L.new(b.outputs[0], c.inputs[0])
    L.new(no_controle(nt, "feixe_forca"), c.inputs[1])
    L.new(c.outputs[0], em.inputs["Strength"])
    L.new(tr.outputs[0], add.inputs[0])
    L.new(em.outputs[0], add.inputs[1])
    L.new(add.outputs[0], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    for k, v in (("feixe_r", 1.0), ("feixe_g", 1.0), ("feixe_b", 1.0), ("feixe_forca", 0.0)):
        controle(k, v)
    return m


def cone(nome, comprimento, raio_fim, raio_ini=0.12, col=None, mat=None, lados=24):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=lados, radius1=raio_ini, radius2=raio_fim, depth=comprimento)
    for v in bm.verts:
        v.co.z += comprimento / 2
    o = malha_bm(nome, bm, col, mat, suave=True)
    so_visivel_para_camera(o)
    return o


class Refletor:
    """Moving head: corpo, luz spot e cone de feixe; mira com apontar(dir)."""

    def __init__(self, nome, pos, mat_feixe, corpo_mat, col, comp=70.0, abertura=3.0, energia=1.2e5):
        self.pos = Vector(pos)
        self.corpo = bpy.data.objects.new(nome, bpy.data.meshes.new(nome))
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.45, v.co.y * 0.45, v.co.z * 0.55))
        bm.to_mesh(self.corpo.data)
        bm.free()
        self.corpo.data.materials.append(corpo_mat)
        col.objects.link(self.corpo)
        self.corpo.location = self.pos
        self.feixe = cone(nome + "_feixe", comp, math.tan(math.radians(abertura / 2)) * comp + 0.1, 0.1, col, mat_feixe)
        self.feixe.location = self.pos
        self.luz = luz(nome + "_luz", "SPOT", self.pos, energia, angulo=math.radians(abertura), mistura=0.15, raio=0.05, col=col)
        self.energia = energia
        REF["refletores"].append(self)

    def apontar(self, direcao):
        d = Vector(direcao).normalized()
        self.feixe.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        self.luz.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        self.corpo.rotation_euler = self.feixe.rotation_euler

    def ligar(self, nivel, cor):
        self.luz.data.energy = self.energia * nivel
        self.luz.data.color = cor
        self.luz.hide_render = nivel <= 0.001
        self.feixe.hide_render = nivel <= 0.001


def material_laser(cor):
    m = bpy.data.materials.new("laser")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*cor, 1)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 40.0
    nt.links.new(no_controle(nt, "laser"), mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    controle("laser", 0.0)
    return m


def atualizar(t):
    for s in REF["sistemas"]:
        s.atualizar(t)
    for f in REF["fumacas"]:
        f.atualizar(t)
    sc = cena()
    for o, l, c in REF.get("chamas", []):
        nivel = float(sc.get(c, 0.0))
        o.hide_render = nivel <= 0.001
        tremor = 0.75 + 0.25 * math.sin(t * 23.0) * math.sin(t * 7.3 + 1.0)
        l.data.energy = 2.2e5 * nivel * tremor
        l.hide_render = nivel <= 0.001
