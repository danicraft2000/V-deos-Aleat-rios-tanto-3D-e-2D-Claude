"""Logo original da THE MEGA BORGES: emblema (frontão com 5 sinos) + letreiro com letras desenhadas aqui."""
import bpy, bmesh, math
from mathutils import Vector
from shapely.geometry import Polygon, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
from .base import cena, colecao, material, ruido_rugosidade, luz, malha_bm, material_emissivo, bsdf, suave, lerp, lerpv

H = 10.0
S = 2.3


def R(x0, y0, x1, y1):
    return box(x0, y0, x1, y1)


def traco(p0, p1, w):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    hw = w / 2 * L / max(1e-6, abs(y1 - y0))
    return Polygon([(x0 - hw, y0), (x0 + hw, y0), (x1 + hw, y1), (x1 - hw, y1)])


def letra(c):
    s = S
    if c == "T":
        return unary_union([R(0, H - s, 7.4, H), R(3.7 - s / 2, 0, 3.7 + s / 2, H)]), 7.4
    if c == "H":
        return unary_union([R(0, 0, s, H), R(7 - s, 0, 7, H), R(0, 4.0, 7, 4.0 + s * 0.9)]), 7.0
    if c == "E":
        return unary_union([R(0, 0, s, H), R(0, H - s, 6.2, H), R(0, (H - s * 0.9) / 2, 5.2, (H + s * 0.9) / 2), R(0, 0, 6.2, s)]), 6.2
    if c == "M":
        w = 9.8
        d1 = traco((s * 0.55, H), (w / 2, 2.6), s * 1.05)
        d2 = traco((w - s * 0.55, H), (w / 2, 2.6), s * 1.05)
        return unary_union([R(0, 0, s, H), R(w - s, 0, w, H), d1, d2]).intersection(R(0, 0, w, H)), w
    if c == "G":
        w = 7.6
        return unary_union([R(0, 0, s, H), R(0, H - s, w, H), R(0, 0, w, s), R(w - s, 0, w, H * 0.52),
                            R(w * 0.48, H * 0.52 - s * 0.85, w, H * 0.52)]), w
    if c == "A":
        w = 8.4
        l1 = traco((1.2, 0), (w / 2, H), s * 1.05)
        l2 = traco((w - 1.2, 0), (w / 2, H), s * 1.05)
        return unary_union([l1, l2, R(2.2, 2.4, w - 2.2, 2.4 + s * 0.85)]).intersection(R(0, 0, w, H)), w
    if c == "B":
        return unary_union([R(0, 0, s, H), R(0, H - s, 6.4, H), R(0, 0, 7.0, s), R(0, (H - s * 0.9) / 2, 6.4, (H + s * 0.9) / 2),
                            R(6.4 - s, H / 2, 6.4, H), R(7.0 - s, 0, 7.0, H / 2)]), 7.0
    if c == "O":
        return R(0, 0, 7.6, H).difference(R(s, s, 7.6 - s, H - s)), 7.6
    if c == "R":
        w = 7.2
        perna = traco((w * 0.52, H / 2), (w - 1.0, 0), s * 1.05)
        return unary_union([R(0, 0, s, H), R(0, H - s, w, H), R(w - s, H / 2, w, H), R(0, (H - s * 0.9) / 2, w, (H + s * 0.9) / 2),
                            perna]).intersection(R(0, 0, w, H)), w
    if c == "S":
        w = 7.0
        return unary_union([R(0, H - s, w, H), R(0, H / 2, s, H), R(0, (H - s * 0.9) / 2, w, (H + s * 0.9) / 2),
                            R(w - s, 0, w, H / 2), R(0, 0, w, s)]), w
    if c == " ":
        return None, 3.6
    raise ValueError(c)


def chanfrar(g, c=0.55):
    return g.buffer(-c, join_style="mitre").buffer(c, join_style="bevel")


def palavra(txt, esp=1.1, inclina=0.0):
    x = 0.0
    partes = []
    for ch in txt:
        g, w = letra(ch)
        if g is not None:
            g = chanfrar(g)
            partes.append(affinity.translate(g, x, 0))
            x += w + esp
        else:
            x += w
    total = x - esp
    u = unary_union(partes)
    u = affinity.translate(u, -total / 2, 0)
    if inclina:
        u = affinity.skew(u, xs=inclina, origin=(0, 0))
    return u, total


PERFIL_SINO_2D = [(0.0, 1.26), (0.16, 1.26), (0.27, 1.23), (0.34, 1.15), (0.38, 1.0), (0.405, 0.82), (0.43, 0.62),
                  (0.47, 0.45), (0.54, 0.3), (0.64, 0.18), (0.74, 0.09), (0.8, 0.035), (0.81, 0.0)]


def sino2d(cx, cy, esc):
    pts = [(cx + r * esc, cy + z * esc) for r, z in PERFIL_SINO_2D]
    pts += [(cx - r * esc, cy + z * esc) for r, z in reversed(PERFIL_SINO_2D)]
    corpo = Polygon(pts)
    badalo = Polygon([(cx + 0.12 * esc * math.cos(a), cy - 0.1 * esc + 0.12 * esc * math.sin(a)) for a in
                      [i * math.tau / 16 for i in range(16)]])
    return unary_union([corpo, badalo])


def emblema(larg=27.0, base_y=0.0):
    """Frontão (contorno), arquitrave e cinco sinos."""
    alt = larg * 0.27
    ext = Polygon([(-larg / 2, base_y), (larg / 2, base_y), (0, base_y + alt)])
    inte = Polygon([(-larg / 2 + 2.6, base_y + 0.85), (larg / 2 - 2.6, base_y + 0.85), (0, base_y + alt - 1.6)])
    frontao = ext.difference(inte)
    viga = R(-larg / 2 - 0.3, base_y - 1.5, larg / 2 + 0.3, base_y - 0.35)
    pedra = chanfrar(unary_union([frontao, viga]), 0.3)
    sinos = []
    k = larg / 27.0
    for x, e in ((-6.2, 0.62), (-3.3, 0.82), (0.0, 1.0), (3.3, 0.82), (6.2, 0.62)):
        x *= k
        esc = 2.6 * e * k
        sinos.append(sino2d(x, base_y + 1.15 * k, esc))
    return pedra, unary_union(sinos)


def para_malha(nome, geom, prof, mat, col, chanfro=0.12):
    """Extruda geometria shapely (com furos) num objeto de malha."""
    cu = bpy.data.curves.new(nome, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = prof / 2
    cu.bevel_depth = chanfro
    cu.bevel_resolution = 2
    cu.offset = -chanfro
    polys = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    for p in polys:
        if p.is_empty:
            continue
        for anel in [p.exterior] + list(p.interiors):
            cs = list(anel.coords)[:-1]
            sp = cu.splines.new("POLY")
            sp.points.add(len(cs) - 1)
            for i, (x, y) in enumerate(cs):
                sp.points[i].co = (x, y, 0, 1)
            sp.use_cyclic_u = True
    o = bpy.data.objects.new(nome, cu)
    col.objects.link(o)
    o.data.materials.append(mat)
    return o


def materiais():
    M = {}
    m = material("logo_aco", (0.75, 0.76, 0.8), 0.16, metal=1.0)
    nt = m.node_tree
    b = bsdf(m)
    b.inputs["Anisotropic"].default_value = 0.6
    ruido_rugosidade(m, escala=40, var=0.05, relevo=0.0)
    M["aco"] = m
    M["ouro"] = ruido_rugosidade(material("logo_ouro", (0.95, 0.56, 0.13), 0.22, metal=1.0), escala=20, var=0.05, relevo=0.0)
    M["fundo"] = material("logo_fundo", (0.012, 0.012, 0.014), 0.9)
    return M


def construir_logo(col_nome="logo", origem=(0, 0, 0), escala=0.1):
    col = colecao(col_nome)
    M = materiais()
    raiz = bpy.data.objects.new("logo", None)
    col.objects.link(raiz)
    pedra, sinos = emblema(36.0, 0.0)
    the, wthe = palavra("THE", esp=1.0)
    the = affinity.scale(the, 0.42, 0.42, origin=(0, 0))
    principal, wp = palavra("MEGA BORGES", esp=1.15)
    # barras ao lado do THE
    barra_e = chanfrar(R(-wp / 2, 0, -wthe * 0.42 / 2 - 2.0, 1.0), 0.25)
    barra_d = chanfrar(R(wthe * 0.42 / 2 + 2.0, 0, wp / 2, 1.0), 0.25)
    linha_the = unary_union([affinity.translate(the, 0, 0), affinity.translate(barra_e, 0, 1.6), affinity.translate(barra_d, 0, 1.6)])
    partes = [
        ("logo_emblema", affinity.translate(pedra, 0, 17.6), M["aco"], 1.6),
        ("logo_sinos", affinity.translate(sinos, 0, 17.6), M["ouro"], 1.8),
        ("logo_the", affinity.translate(linha_the, 0, 11.6), M["aco"], 1.2),
        ("logo_nome", principal, M["aco"], 2.0),
    ]
    objs = []
    for nome, g, mat, prof in partes:
        o = para_malha(nome, g, prof, mat, col)
        o.parent = raiz
        objs.append(o)
    raiz.location = origem
    raiz.scale = (escala, escala, escala)
    raiz.rotation_euler = (math.pi / 2, 0, 0)  # de pé, de frente para -Y
    return raiz, objs, wp


def cena_logo(cam, f0, f1):
    """Cartão final: fundo escuro, logo metálico com brilho passando."""
    sc = cena()
    for c in bpy.data.collections:
        c.hide_render = True
    for o in list(sc.collection.objects):
        if o.type in ("MESH", "LIGHT", "CURVE", "EMPTY") and o.name != "camera":
            o.hide_render = True
    w = bpy.data.worlds.new("preto")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    sc.world = w
    O = Vector((0, 5000, 100))
    raiz, objs, wp = construir_logo("logo", O, 0.1)
    col = bpy.data.collections["logo"]
    col.hide_render = False
    M = materiais()
    # fundo com leve gradiente e fumaça escura
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
    fundo = malha_bm("logo_fundo_plano", bm, col, M["fundo"])
    fundo.location = O + Vector((0, 8, 0))
    fundo.rotation_euler = (math.pi / 2, 0, 0)
    # luzes de estúdio: chave suave, recortes e um brilho que passa
    luz("logo_chave", "AREA", O + Vector((-4, -9, 6)), 1800, (1.0, 0.95, 0.9), alvo=O, col=col, tam=(6, 2))
    luz("logo_recorte_e", "AREA", O + Vector((-9, 3, 2)), 900, (0.7, 0.8, 1.0), alvo=O, col=col, tam=(1, 8))
    luz("logo_recorte_d", "AREA", O + Vector((9, 3, 2)), 900, (1.0, 0.7, 0.45), alvo=O, col=col, tam=(1, 8))
    luz("logo_baixo", "AREA", O + Vector((0, -6, -5)), 500, (1.0, 0.6, 0.3), alvo=O, col=col, tam=(10, 1))
    # tira brilhante que passa e reflete nas letras (reflexo do metal)
    tira_mat = material_emissivo("logo_tira", (1.0, 0.97, 0.92), 60.0)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    tira = malha_bm("logo_tira", bm, col, tira_mat)
    tira.scale = (0.6, 1, 14)
    tira.rotation_euler = (math.pi / 2, 0, math.radians(8))
    tira.visible_camera = False
    for f in range(f0, f1 + 1):
        u = (f - f0) / (f1 - f0)
        tira.location = O + Vector((lerp(-16, 16, suave(u * 1.3)), -12, 1.5))
        tira.keyframe_insert("location", frame=f)
    # "softboxes" atrás da câmera: é o que o metal polido reflete
    for nome, z, forca, cor, alt in (("logo_softbox_alto", 6.0, 3.0, (1.0, 0.97, 0.93), 3.0), ("logo_softbox_baixo", -4.0, 0.8, (1.0, 0.75, 0.5), 2.0)):
        sm = material_emissivo(nome, cor, forca)
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
        sb = malha_bm(nome, bm, col, sm)
        sb.location = O + Vector((0, -30, z))
        sb.scale = (22, alt, 1)
        sb.rotation_euler = (-math.pi / 2, 0, 0)
        sb.visible_camera = False
    # luz de brilho nos sinos
    luz("logo_sinos_luz", "POINT", O + Vector((0, -2.5, 2.4)), 120, (1.0, 0.7, 0.35), raio=1.0, col=col)
    cam.rotation_mode = "QUATERNION"
    from .tomadas import olhar
    for f in range(f0, f1 + 1):
        u = (f - f0) / (f1 - f0)
        cam.location = O + Vector((0, lerp(-19.8, -18.2, suave(u)), 0.2))
        cam.rotation_quaternion = olhar(cam.location, O + Vector((0, 0, -0.05)))  # logo no alto; textos embaixo
        cam.data.lens = 50
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    sc.render.use_motion_blur = False
    return raiz
