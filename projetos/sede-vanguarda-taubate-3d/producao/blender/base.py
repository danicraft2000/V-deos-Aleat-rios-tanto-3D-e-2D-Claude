"""Utilidades da cena: coleções, malhas (bmesh/numpy), curvas, textos e materiais PBR procedurais."""
import bpy
import bmesh
import math
import os
import random
import numpy as np
from mathutils import Vector, Matrix

PROJ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(PROJ, "build", "texturas")
FONTE_AG = os.path.join(PROJ, "material", "fontes", "ITCAvantGardeStd-Bold.ttf")
V_ESP, A_ESP = "", ""
VANGUARDA = V_ESP + A_ESP + "NGU" + A_ESP + "RD" + A_ESP

RNG = random.Random(2003)


# ------------------------------------------------------------------ coleções
def colecao(nome, pai=None):
    c = bpy.data.collections.get(nome)
    if c is None:
        c = bpy.data.collections.new(nome)
        (pai or bpy.context.scene.collection).children.link(c)
    return c


def ligar_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# ------------------------------------------------------------------ nós
def _sock(colecao_sockets, chave):
    for s in colecao_sockets:
        if s.identifier == chave:
            return s
    for s in colecao_sockets:
        if s.name == chave and getattr(s, "enabled", True):
            return s
    for s in colecao_sockets:
        if s.name == chave:
            return s
    raise KeyError(chave)


class Nos:
    """Ajuda a montar árvores de nós: n = Nos(mat); x = n.no('ShaderNodeTexNoise', Scale=3)."""

    def __init__(self, arvore):
        self.t = arvore
        self.nodes = arvore.nodes
        self.links = arvore.links

    def no(self, tipo, **kw):
        nd = self.nodes.new(tipo)
        attrs = kw.pop("_a", {})
        for k, v in attrs.items():
            setattr(nd, k, v)
        for k, v in kw.items():
            alvo = _sock(nd.inputs, k.replace("__", " "))
            if hasattr(v, "is_output") or isinstance(v, bpy.types.NodeSocket):
                self.links.new(v, alvo)
            else:
                alvo.default_value = v
        return nd

    def ligar(self, saida, entrada):
        self.links.new(saida, entrada)

    @staticmethod
    def o(nd, chave=0):
        if isinstance(chave, int):
            return nd.outputs[chave]
        return _sock(nd.outputs, chave)

    @staticmethod
    def i(nd, chave):
        return _sock(nd.inputs, chave)

    # atalhos
    def math(self, op, a, b=None, clamp=False):
        nd = self.nodes.new("ShaderNodeMath")
        nd.operation = op
        nd.use_clamp = clamp
        for idx, v in enumerate([a, b]):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.links.new(v, nd.inputs[idx])
            else:
                nd.inputs[idx].default_value = v
        return nd.outputs[0]

    def mix(self, fac, a, b, tipo="MIX"):
        nd = self.nodes.new("ShaderNodeMix")
        nd.data_type = "RGBA"
        nd.blend_type = tipo
        for chave, v in (("Factor_Float", fac), ("A_Color", a), ("B_Color", b)):
            s = _sock(nd.inputs, chave)
            if isinstance(v, bpy.types.NodeSocket):
                self.links.new(v, s)
            else:
                s.default_value = v if chave == "Factor_Float" else (tuple(v) + (1.0,))[:4]
        return _sock(nd.outputs, "Result_Color")

    def rampa(self, fac, pontos, interp="LINEAR"):
        nd = self.nodes.new("ShaderNodeValToRGB")
        cr = nd.color_ramp
        cr.interpolation = interp
        while len(cr.elements) > 1:
            cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = pontos[0][0]
        cr.elements[0].color = tuple(pontos[0][1]) + (1.0,) if len(pontos[0][1]) == 3 else pontos[0][1]
        for pos, cor in pontos[1:]:
            e = cr.elements.new(pos)
            e.color = tuple(cor) + (1.0,) if len(cor) == 3 else cor
        if isinstance(fac, bpy.types.NodeSocket):
            self.links.new(fac, nd.inputs[0])
        else:
            nd.inputs[0].default_value = fac
        return nd


def novo_material(nome):
    m = bpy.data.materials.get(nome)
    if m:
        return m, None
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, out


def _principled(n, **kw):
    return n.no("ShaderNodeBsdfPrincipled", **kw)


def coord_mundo(n):
    geo = n.no("ShaderNodeNewGeometry")
    return n.o(geo, "Position")


def mat_simples(nome, cor, rough=0.5, metal=0.0, spec=0.5, coat=0.0, emis=None, emis_forca=0.0, alpha=1.0):
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    kw = dict(Base__Color=tuple(cor) + (1,), Roughness=rough, Metallic=metal)
    kw["Specular IOR Level".replace(" ", "__")] = spec
    p = _principled(n, **kw)
    if coat:
        n.i(p, "Coat Weight").default_value = coat
        n.i(p, "Coat Roughness").default_value = 0.05
    if emis is not None:
        n.i(p, "Emission Color").default_value = tuple(emis) + (1,)
        n.i(p, "Emission Strength").default_value = emis_forca
    if alpha < 1:
        n.i(p, "Alpha").default_value = alpha
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def ruido(n, escala, detalhe=4.0, rough=0.55, vetor=None, dim="3D"):
    kw = dict(Scale=escala, Detail=detalhe, Roughness=rough)
    if vetor is not None:
        kw["Vector"] = vetor
    nd = n.no("ShaderNodeTexNoise", _a={"noise_dimensions": dim}, **kw)
    return nd


def mat_pintura(nome, cor, rough=0.75, sujeira=0.25, z_sujeira=0.8, escala_var=0.6, bump=0.06,
                manchas=0.0, cor_mancha=(0.35, 0.22, 0.12), metal=0.0, coat=0.0, var=0.05):
    """Tinta/reboco com variação de cor, poeira subindo do chão e textura fina em relevo."""
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    # variação ampla de cor
    r1 = ruido(n, escala_var, 3.0, 0.5, pos)
    base = n.mix(n.math("MULTIPLY", n.o(r1, "Fac"), 1.0), tuple(c * (1 - var) for c in cor), tuple(min(1, c * (1 + var * 0.6)) for c in cor))
    # poeira de baixo para cima
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    alt = n.o(sep, "Z")
    r2 = ruido(n, 3.0, 6.0, 0.6, pos)
    g = n.math("DIVIDE", n.math("SUBTRACT", z_sujeira, alt), z_sujeira)
    g = n.math("ADD", g, n.math("MULTIPLY", n.math("SUBTRACT", n.o(r2, "Fac"), 0.5), 0.6))
    g = n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", g, 0.0), 1.5), sujeira, clamp=True)
    base = n.mix(g, base, tuple(c * 0.55 for c in cor) if max(cor) > 0.3 else tuple(c * 1.6 + 0.04 for c in cor))
    if manchas > 0:
        # escorridos verticais (ferrugem/água)
        mp = n.no("ShaderNodeMapping", Vector=pos, Scale=(6.0, 6.0, 0.35))
        r3 = ruido(n, 2.0, 2.0, 0.5, n.o(mp))
        ram = n.rampa(n.o(r3, "Fac"), [(0.0, (0, 0, 0)), (0.62, (0, 0, 0)), (0.75, (1, 1, 1))])
        fm = n.math("MULTIPLY", n.o(ram), manchas)
        base = n.mix(fm, base, cor_mancha, "MULTIPLY")
    # rugosidade variável
    r4 = ruido(n, 9.0, 5.0, 0.6, pos)
    rr = n.math("ADD", rough - 0.08, n.math("MULTIPLY", n.o(r4, "Fac"), 0.16))
    # relevo fino
    r5 = ruido(n, 180.0, 8.0, 0.7, pos)
    bp = n.no("ShaderNodeBump", Strength=bump, Distance=0.002, Height=n.o(r5, "Fac"))
    p = _principled(n, Base__Color=base, Roughness=rr, Metallic=metal, Normal=n.o(bp, "Normal"))
    if coat:
        n.i(p, "Coat Weight").default_value = coat
        n.i(p, "Coat Roughness").default_value = 0.08
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def mat_arco_iris(nome, z0, z1, rough=0.45, brilho=1.0):
    """Degradê arco-íris pela altura (mundo): azul no alto, magenta embaixo."""
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    t = n.math("DIVIDE", n.math("SUBTRACT", z1, n.o(sep, "Z")), (z1 - z0), clamp=True)
    ram = n.rampa(t, [(0.00, (0.03, 0.06, 0.75)), (0.16, (0.0, 0.42, 0.85)), (0.33, (0.04, 0.55, 0.10)),
                      (0.50, (0.95, 0.80, 0.02)), (0.66, (1.0, 0.33, 0.01)), (0.83, (0.85, 0.03, 0.03)),
                      (1.00, (0.70, 0.01, 0.25))])
    r = ruido(n, 40.0, 4.0, 0.6, pos)
    bp = n.no("ShaderNodeBump", Strength=0.04, Distance=0.002, Height=n.o(r, "Fac"))
    p = _principled(n, Base__Color=n.o(ram), Roughness=rough, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def mat_metal(nome, cor=(0.8, 0.8, 0.82), rough=0.3, aniso=0.0, escovado=0.0, rot_aniso=0.0):
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    rr = rough
    if escovado > 0:
        mp = n.no("ShaderNodeMapping", Vector=pos, Scale=(1.0, 1.0, 1.0))
        mp2 = n.no("ShaderNodeMapping", Vector=n.o(mp), Scale=(2.0, 400.0, 400.0))
        r = ruido(n, 3.0, 2.0, 0.5, n.o(mp2))
        rr = n.math("ADD", rough - escovado * 0.5, n.math("MULTIPLY", n.o(r, "Fac"), escovado))
    p = _principled(n, Base__Color=tuple(cor) + (1,), Metallic=1.0, Roughness=rr)
    if aniso:
        n.i(p, "Anisotropic").default_value = aniso
        n.i(p, "Anisotropic Rotation").default_value = rot_aniso
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def mat_vidro(nome, tinta=(0.85, 0.92, 0.9), reflexo=1.0, rough=0.0, alpha_min=0.0):
    """Vidro arquitetônico leve: transparente para a luz (sem cáusticas) e com reflexo de Fresnel."""
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    lw = n.no("ShaderNodeLayerWeight", Blend=0.12)
    fres = n.math("ADD", n.math("MULTIPLY", n.o(lw, "Fresnel"), 0.9 * reflexo), 0.06 * reflexo, clamp=True)
    tr = n.no("ShaderNodeBsdfTransparent", Color=tuple(tinta) + (1,))
    gl = n.no("ShaderNodeBsdfGlossy", Color=(1, 1, 1, 1), Roughness=rough)
    mx = n.no("ShaderNodeMixShader", Fac=fres)
    n.ligar(tr.outputs[0], mx.inputs[1])
    n.ligar(gl.outputs[0], mx.inputs[2])
    n.ligar(mx.outputs[0], out.inputs[0])
    return m


def carregar_imagem(caminho, nao_cor=False):
    nome = os.path.basename(caminho)
    img = bpy.data.images.get(nome)
    if img is None:
        img = bpy.data.images.load(caminho)
    if nao_cor:
        img.colorspace_settings.name = "Non-Color"
    return img


def mat_imagem(nome, arquivo, emissao=0.0, rough=0.4, metal=0.0, coat=0.0, ext="REPEAT", mapeamento=None,
               interp="Linear", alpha=False):
    """Material com textura de imagem (UV). Com emissao>0 vira tela/luminoso."""
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    img = carregar_imagem(os.path.join(TEX, arquivo) if not os.path.isabs(arquivo) else arquivo)
    tc = n.no("ShaderNodeTexCoord")
    vec = n.o(tc, "UV")
    if mapeamento is not None:
        mp = n.no("ShaderNodeMapping", Vector=vec, Location=mapeamento.get("loc", (0, 0, 0)),
                  Scale=mapeamento.get("esc", (1, 1, 1)))
        vec = n.o(mp)
    ti = n.no("ShaderNodeTexImage", Vector=vec, _a={"image": img, "extension": ext, "interpolation": interp})
    if emissao > 0:
        # tela: emite a imagem e tem um vidro frontal com leve reflexo
        em = n.no("ShaderNodeEmission", Color=n.o(ti, "Color"), Strength=emissao)
        gl = n.no("ShaderNodeBsdfGlossy", Color=(1, 1, 1, 1), Roughness=0.04)
        lw = n.no("ShaderNodeLayerWeight", Blend=0.1)
        fr = n.math("MULTIPLY", n.o(lw, "Fresnel"), 0.6 * coat if coat else 0.35)
        ad = n.no("ShaderNodeMixShader", Fac=fr)
        n.ligar(em.outputs[0], ad.inputs[1])
        n.ligar(gl.outputs[0], ad.inputs[2])
        n.ligar(ad.outputs[0], out.inputs[0])
    else:
        p = _principled(n, Base__Color=n.o(ti, "Color"), Roughness=rough, Metallic=metal)
        if coat:
            n.i(p, "Coat Weight").default_value = coat
            n.i(p, "Coat Roughness").default_value = 0.05
        if alpha:
            n.ligar(n.o(ti, "Alpha"), n.i(p, "Alpha"))
        n.ligar(p.outputs[0], out.inputs[0])
    return m


def mat_emissao(nome, cor, forca, visivel_brilho=True):
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    em = n.no("ShaderNodeEmission", Color=tuple(cor) + (1,), Strength=forca)
    n.ligar(em.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ malhas
def objeto_malha(nome, bm, mats=None, col=None, suave=False):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    if suave:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(nome, me)
    for mt in (mats or []):
        me.materials.append(mt)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def malha_arrays(nome, verts, faces, mats=None, col=None, mat_idx=None, uvs=None, suave=False):
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if mat_idx is not None:
        me.polygons.foreach_set("material_index", np.asarray(mat_idx, np.int32))
    if uvs is not None:
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    if suave:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(nome, me)
    for mt in (mats or []):
        me.materials.append(mt)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def bm_caixa(bm, centro, dims, rot=None, mat=0):
    """Adiciona uma caixa ao bmesh (rot: Matrix 3x3 ou Euler)."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    vs = res["verts"]
    M = Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0))
    if rot is not None:
        R = rot.to_matrix().to_4x4() if hasattr(rot, "to_matrix") else rot.to_4x4()
        M = R @ M
    M = Matrix.Translation(Vector(centro)) @ M
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mat
    return vs


def _base_ortonormal(d):
    d = d.normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    x = up.cross(d).normalized()
    y = d.cross(x).normalized()
    return x, y, d


def bm_tubo(bm, p0, p1, r0, r1=None, lados=8, mat=0, tampa=True):
    """Cilindro entre dois pontos."""
    p0, p1 = Vector(p0), Vector(p1)
    r1 = r0 if r1 is None else r1
    d = p1 - p0
    if d.length < 1e-6:
        return
    x, y, _ = _base_ortonormal(d)
    a0, a1 = [], []
    for k in range(lados):
        t = 2 * math.pi * k / lados
        off = x * math.cos(t) + y * math.sin(t)
        a0.append(bm.verts.new(p0 + off * r0))
        a1.append(bm.verts.new(p1 + off * r1))
    for k in range(lados):
        f = bm.faces.new((a0[k], a0[(k + 1) % lados], a1[(k + 1) % lados], a1[k]))
        f.material_index = mat
        f.smooth = True
    if tampa:
        f = bm.faces.new(list(reversed(a0)))
        f.material_index = mat
        f = bm.faces.new(a1)
        f.material_index = mat


def bm_cantoneira(bm, p0, p1, aba=0.06, esp=0.008, mat=0, giro=0.0):
    """Perfil L (cantoneira) entre dois pontos: duas chapas finas."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    if d.length < 1e-6:
        return
    x, y, z = _base_ortonormal(d)
    c, s = math.cos(giro), math.sin(giro)
    x, y = x * c + y * s, -x * s + y * c
    for (u, w) in ((x, y), (y, x)):
        # chapa de largura 'aba' na direção u, espessura 'esp' na direção w
        cs = [Vector((0, 0, 0)), u * aba, u * aba + w * esp, w * esp]
        a0 = [bm.verts.new(p0 + q) for q in cs]
        a1 = [bm.verts.new(p1 + q) for q in cs]
        for k in range(4):
            f = bm.faces.new((a0[k], a0[(k + 1) % 4], a1[(k + 1) % 4], a1[k]))
            f.material_index = mat


def bm_prisma(bm, poly, eixo_ini, eixo_fim, mat=0, plano="XZ", mats_lados=None):
    """Extruda um polígono 2D. plano XZ: poly em (x,z), extrudado em y de eixo_ini a eixo_fim."""
    def p3(a, b, e):
        if plano == "XZ":
            return Vector((a, e, b))
        if plano == "XY":
            return Vector((a, b, e))
        return Vector((e, a, b))  # YZ
    f0 = [bm.verts.new(p3(a, b, eixo_ini)) for a, b in poly]
    f1 = [bm.verts.new(p3(a, b, eixo_fim)) for a, b in poly]
    n = len(poly)
    fa = bm.faces.new(f0)
    fb = bm.faces.new(list(reversed(f1)))
    fa.material_index = mat
    fb.material_index = mat
    faces = []
    for k in range(n):
        f = bm.faces.new((f0[k], f1[k], f1[(k + 1) % n], f0[(k + 1) % n]))
        f.material_index = mats_lados[k] if mats_lados else mat
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=[fa, fb] + faces)
    return fa, fb, faces


def caixa(nome, dims, centro, mats, col=None, rot=None, bevel=0.0, segs=2):
    bm = bmesh.new()
    bm_caixa(bm, centro, dims, rot)
    ob = objeto_malha(nome, bm, mats if isinstance(mats, (list, tuple)) else [mats], col)
    if bevel > 0:
        chanfro(ob, bevel, segs)
    return ob


def chanfro(ob, largura, segs=2, angulo=40):
    md = ob.modifiers.new("Chanfro", "BEVEL")
    md.width = largura
    md.segments = segs
    md.limit_method = "ANGLE"
    md.angle_limit = math.radians(angulo)
    md.harden_normals = False
    return md


def plano_uv(nome, larg, alt, centro, normal_rot, mats, col=None):
    """Retângulo com UV 0..1 (para telas, placas, quadros). normal_rot: Euler."""
    verts = [(-larg / 2, 0, -alt / 2), (larg / 2, 0, -alt / 2), (larg / 2, 0, alt / 2), (-larg / 2, 0, alt / 2)]
    ob = malha_arrays(nome, verts, [(0, 1, 2, 3)], mats if isinstance(mats, (list, tuple)) else [mats], col,
                      uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    ob.location = centro
    ob.rotation_euler = normal_rot
    return ob


def curva(nome, pontos, raio, mats, col=None, resol=4, fechada=False, tipo="POLY"):
    cu = bpy.data.curves.new(nome, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = raio
    cu.bevel_resolution = 1 if raio < 0.01 else 2
    cu.resolution_u = resol
    cu.use_fill_caps = True
    sp = cu.splines.new(tipo)
    sp.points.add(len(pontos) - 1)
    for p, q in zip(sp.points, pontos):
        p.co = (q[0], q[1], q[2], 1.0)
    sp.use_cyclic_u = fechada
    ob = bpy.data.objects.new(nome, cu)
    for mt in (mats if isinstance(mats, (list, tuple)) else [mats]):
        cu.materials.append(mt)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def curvas_multiplas(nome, lista_pontos, raio, mats, col=None, bevel_res=1):
    cu = bpy.data.curves.new(nome, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = raio
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = False
    for pontos in lista_pontos:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pontos) - 1)
        for p, q in zip(sp.points, pontos):
            p.co = (q[0], q[1], q[2], 1.0)
    ob = bpy.data.objects.new(nome, cu)
    for mt in (mats if isinstance(mats, (list, tuple)) else [mats]):
        cu.materials.append(mt)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def catenaria(p0, p1, flecha, n=24):
    p0, p1 = Vector(p0), Vector(p1)
    pts = []
    for k in range(n + 1):
        t = k / n
        p = p0.lerp(p1, t)
        p.z -= flecha * 4 * t * (1 - t)
        pts.append(tuple(p))
    return pts


_fontes = {}


def fonte(caminho=FONTE_AG):
    if caminho not in _fontes:
        _fontes[caminho] = bpy.data.fonts.load(caminho)
    return _fontes[caminho]


def texto3d(nome, corpo, tamanho, extrusao, mats, col=None, fonte_path=FONTE_AG, bevel=0.0, alinhar="CENTER",
            espaco=1.0, kern=None, converter=True):
    cu = bpy.data.curves.new(nome, "FONT")
    cu.body = corpo
    cu.font = fonte(fonte_path)
    cu.size = tamanho
    cu.extrude = extrusao
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.align_x = alinhar
    cu.align_y = "BOTTOM_BASELINE"
    cu.space_character = espaco
    if kern:
        for i, k in kern.items():
            cu.body_format[i].kerning = k
    ob = bpy.data.objects.new(nome, cu)
    for mt in (mats if isinstance(mats, (list, tuple)) else [mats]):
        cu.materials.append(mt)
    (col or bpy.context.scene.collection).objects.link(ob)
    if converter:
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob2 = bpy.data.objects.new(nome, me)
        (col or bpy.context.scene.collection).objects.link(ob2)
        bpy.data.objects.remove(ob)
        ob = ob2
    return ob


def instanciar(ob, loc, rot=(0, 0, 0), escala=(1, 1, 1), col=None, nome=None):
    o2 = ob.copy()
    if nome:
        o2.name = nome
    o2.location = loc
    o2.rotation_euler = rot
    o2.scale = escala
    (col or ob.users_collection[0]).objects.link(o2)
    return o2


def juntar(objs, nome):
    """Junta objetos de malha (mesma coleção do primeiro)."""
    if len(objs) == 1:
        objs[0].name = nome
        return objs[0]
    ctx = bpy.context
    with ctx.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    objs[0].name = nome
    return objs[0]
