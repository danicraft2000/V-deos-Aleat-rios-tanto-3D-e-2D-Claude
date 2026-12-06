"""Ferramentas comuns: coleções, primitivas, materiais e controles animados."""
import bpy, bmesh, math
from mathutils import Vector, Euler

FPS = 24


def cena():
    return bpy.context.scene


def colecao(nome, pai=None):
    c = bpy.data.collections.get(nome)
    if c is None:
        c = bpy.data.collections.new(nome)
        (pai or cena().collection).children.link(c)
    return c


def ligar(obj, col=None):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    (col or cena().collection).objects.link(obj)
    return obj


def objeto_de_malha(nome, me, col=None, mat=None):
    o = bpy.data.objects.new(nome, me)
    (col or cena().collection).objects.link(o)
    if mat:
        o.data.materials.append(mat)
    return o


def malha_bm(nome, bm, col=None, mat=None, suave=False):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    if suave:
        for p in me.polygons:
            p.use_smooth = True
    return objeto_de_malha(nome, me, col, mat)


def caixa(nome, centro, tam, mat, col=None, rot=(0, 0, 0), chanfro=0.04, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * tam[0], v.co.y * tam[1], v.co.z * tam[2]))
    o = malha_bm(nome, bm, col, mat)
    o.location = centro
    o.rotation_euler = rot
    if chanfro:
        b = o.modifiers.new("chanfro", "BEVEL")
        b.width = chanfro
        b.segments = seg
        b.limit_method = "ANGLE"
        b.harden_normals = False
    return o


def cilindro(nome, centro, raio, altura, mat, col=None, lados=48, rot=(0, 0, 0), suave=True, tampa=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=tampa, cap_tris=False, segments=lados, radius1=raio, radius2=raio, depth=altura)
    o = malha_bm(nome, bm, col, mat, suave)
    o.location = centro
    o.rotation_euler = rot
    if suave:
        o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def esfera(nome, centro, raio, mat, col=None, seg=24, aneis=12, escala=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=aneis, radius=raio)
    o = malha_bm(nome, bm, col, mat, True)
    o.location = centro
    o.scale = escala
    return o


def torno(nome, perfil, mat, col=None, passos=64, espessura=0.0, fechar_topo=False):
    """Gira um perfil (raio, z) em volta do eixo Z."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in perfil]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=passos, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = malha_bm(nome, bm, col, mat, True)
    if espessura:
        s = o.modifiers.new("espessura", "SOLIDIFY")
        s.thickness = espessura
    return o


def prisma(nome, pontos2d, y0, y1, mat, col=None):
    """Extruda um polígono no plano XZ entre y0 e y1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pontos2d]
    b = [bm.verts.new((x, y1, z)) for x, z in pontos2d]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    n = len(pontos2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return malha_bm(nome, bm, col, mat)


def aplicar_modificadores(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    o.modifiers.clear()
    velho = o.data
    o.data = me
    if velho.users == 0:
        bpy.data.meshes.remove(velho)
    return o


def mirar(obj, alvo):
    d = Vector(alvo) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


# ---------------- controles animados ----------------
# Valores lidos pelos materiais com o nó Attribute (tipo View Layer).
CONTROLES = {}


def controle(nome, valor=0.0):
    sc = cena()
    sc[nome] = float(valor)
    CONTROLES[nome] = float(valor)
    return nome


def no_controle(nt, nome):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type = "VIEW_LAYER"
    a.attribute_name = nome
    return a.outputs["Fac"]


# ---------------- materiais ----------------
def material(nome, cor=(0.8, 0.8, 0.8), rug=0.5, metal=0.0, emissao=None, forca=0.0, coat=0.0, ior=1.5):
    m = bpy.data.materials.get(nome)
    if m:
        return m
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.05
    if emissao:
        b.inputs["Emission Color"].default_value = (*emissao, 1)
        b.inputs["Emission Strength"].default_value = forca
    return m


def bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def ruido_rugosidade(m, escala=4.0, var=0.15, relevo=0.05, detalhe=8.0, cor_var=0.0):
    """Variação de rugosidade/cor e relevo leve para tirar o ar de 'plástico'."""
    nt = m.node_tree
    b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = escala
    n.inputs["Detail"].default_value = detalhe
    n.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeMapRange")
    rug = b.inputs["Roughness"].default_value
    r.inputs["To Min"].default_value = max(0.0, rug - var)
    r.inputs["To Max"].default_value = min(1.0, rug + var)
    nt.links.new(n.outputs["Fac"], r.inputs["Value"])
    nt.links.new(r.outputs["Result"], b.inputs["Roughness"])
    if relevo:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = relevo
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if cor_var:
        base = b.inputs["Base Color"].default_value[:3]
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*[c * (1 - cor_var) for c in base], 1)
        mix.inputs["B"].default_value = (*[min(1, c * (1 + cor_var)) for c in base], 1)
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = escala * 0.37
        n2.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        nt.links.new(n2.outputs["Fac"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def material_emissivo(nome, cor, forca, controle_nome=None):
    """Emissão pura (luzes, celulares, farol). Opcionalmente multiplicada por um controle."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*cor, 1)
    if controle_nome:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = forca
        nt.links.new(no_controle(nt, controle_nome), mul.inputs[0])
        nt.links.new(mul.outputs[0], em.inputs["Strength"])
    else:
        em.inputs["Strength"].default_value = forca
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    if forca < 20:
        m.cycles.emission_sampling = "NONE"
    return m


def material_aditivo(nome, cor, forca, controle_nome=None, borda=True, ao_longo=None, ruido=0.0):
    """Brilho aditivo transparente: feixes de luz, lasers e clarões."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*cor, 1)
    add = nt.nodes.new("ShaderNodeAddShader")
    fator = None

    def mult(a, b):
        mm = nt.nodes.new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        if isinstance(a, float):
            mm.inputs[0].default_value = a
        else:
            nt.links.new(a, mm.inputs[0])
        if isinstance(b, float):
            mm.inputs[1].default_value = b
        else:
            nt.links.new(b, mm.inputs[1])
        return mm.outputs[0]

    fator = forca
    if borda:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(lw.outputs["Facing"], inv.inputs[1])
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = 2.0
        nt.links.new(inv.outputs[0], pw.inputs[0])
        fator = mult(pw.outputs[0], forca)
    if ao_longo:  # some ao longo do eixo local Z (0 = origem do feixe, 1 = ponta)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(sep.outputs["Z"], inv.inputs[1])
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = ao_longo
        nt.links.new(inv.outputs[0], pw.inputs[0])
        fator = mult(pw.outputs[0], fator)
    if ruido:
        tc2 = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = 0.35
        nz.inputs["Detail"].default_value = 3
        nt.links.new(tc2.outputs["Object"], nz.inputs["Vector"])
        tempo = no_controle(nt, "tempo")
        nt.links.new(tempo, nz.inputs["W"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 1.0 - ruido
        mr.inputs["To Max"].default_value = 1.0 + ruido
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        fator = mult(mr.outputs[0], fator)
    if controle_nome:
        fator = mult(no_controle(nt, controle_nome), fator)
    if isinstance(fator, float):
        em.inputs["Strength"].default_value = fator
    else:
        nt.links.new(fator, em.inputs["Strength"])
    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    return m


def so_visivel_para_camera(o):
    o.visible_shadow = False
    o.visible_diffuse = False
    o.visible_glossy = False
    o.visible_transmission = False
    o.visible_volume_scatter = False


# ---------------- luzes ----------------
def luz(nome, tipo, local, energia, cor=(1, 1, 1), alvo=None, angulo=None, mistura=0.3, raio=0.2, col=None, tam=None):
    l = bpy.data.lights.new(nome, tipo)
    l.energy = energia
    l.color = cor
    if tipo == "SPOT":
        l.spot_size = angulo or math.radians(20)
        l.spot_blend = mistura
        l.shadow_soft_size = raio
    elif tipo == "POINT":
        l.shadow_soft_size = raio
    elif tipo == "AREA":
        l.shape = "RECTANGLE"
        l.size = tam[0] if tam else 1
        l.size_y = tam[1] if tam else 1
    elif tipo == "SUN":
        l.angle = math.radians(0.6)
    o = bpy.data.objects.new(nome, l)
    (col or cena().collection).objects.link(o)
    o.location = local
    if alvo is not None:
        mirar(o, alvo)
    return o


# ---------------- animação ----------------
def suave(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def suave5(t):
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def lerpv(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def keyframes_linear(obj):
    ad = obj.animation_data
    if ad and ad.action:
        for layer in getattr(ad.action, "layers", []):
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation = "LINEAR"
        for fc in getattr(ad.action, "fcurves", []):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
