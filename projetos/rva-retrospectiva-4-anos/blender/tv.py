"""TV de tubo dos anos 90, videocassete, fitas VHS e monitor fino, modelados por código."""
import math
import bpy, bmesh
from logos import chapa, material, pai


def caixa(nome, dim, pos, mat, dono, bisel=.02, seg=4, afina=None):
    """Caixa com cantos arredondados; 'afina' (sx, sz) estreita a face de trás (+Y)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x *= dim[0]; v.co.y *= dim[1]; v.co.z *= dim[2]
        if afina and v.co.y > 0:
            v.co.x *= afina[0]; v.co.z *= afina[1]
    if bisel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bisel, segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    for f in me.polygons:
        f.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.parent = pos, dono
    return o


def ret(w, h, r=.08, n=8, cx=0, cz=0):
    """Retângulo de cantos arredondados."""
    p = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            p.append([cx + sx * (w / 2 - r) + r * math.cos(a), cz + sy * (h / 2 - r) + r * math.sin(a)])
    return p


def tela_curva(nome, w, h, bojo, mat, dono, pos, nx=32, ny=24):
    """Vidro do cinescópio: superfície abaulada com UV 0..1."""
    vs, fs, uv = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x, z = (u - .5) * 2, (v - .5) * 2
            vs.append((x * w / 2, -bojo * (1 - .5 * x * x - .5 * z * z), z * h / 2))
            uv.append((u, v))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(nome)
    me.from_pydata(vs, [], fs)
    cam = me.uv_layers.new(name='UV')
    for l in me.loops:
        cam.data[l.index].uv = uv[l.vertex_index]
    for f in me.polygons:
        f.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.parent = pos, dono
    return o


TELA_TV = (1.60, 1.20)          # 4:3
CENTRO_TV = (-.16, -.50, .06)


def tv(mat_tela=None):
    p = pai('TV')
    preto = material('tv_plastico', '1B1C20', 0, .42, .15)
    fosco = material('tv_fosco', '0B0B0D', 0, .65)
    cromo = material('tv_cromo', 'C4C8CF', 1, .22)
    cx, _, cz = CENTRO_TV
    caixa('corpo', (2.30, .55, 1.72), (0, -.20, 0), preto, p, .07, 6)
    caixa('traseira', (2.06, .95, 1.46), (0, .50, -.02), fosco, p, .09, 5, (.62, .68))
    chapa('moldura', [ret(1.86, 1.46, .13, 8, cx, cz), ret(1.60, 1.20, .10, 8, cx, cz)], .12, .035, preto, p, 5).location.y = -.50
    chapa('friso', [ret(1.66, 1.26, .115, 8, cx, cz), ret(1.605, 1.205, .10, 8, cx, cz)], .03, .006, cromo, p, 2).location.y = -.545
    tela_curva('tela', 1.66, 1.26, .075, mat_tela or material('tv_tela', '050507', 0, .08, 1), p, (cx, -.455, cz))
    # painel direito: alto-falante, botões giratórios e LED
    for i in range(15):
        caixa(f'grade{i}', (.20, .02, .014), (.955, -.478, .62 - i * .042), fosco, p, .004, 1)
    for z in (-.14, -.36):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.082, depth=.07, location=(.955, -.505, z), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        o.data.materials.append(cromo); o.parent = p
        b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments = .012, 4
        for f in o.data.polygons:
            f.use_smooth = len(f.vertices) == 4
        caixa('risco', (.012, .02, .06), (.955, -.545, z + .03), fosco, p, .003, 1)
    caixa('liga', (.13, .035, .06), (.955, -.49, -.58), cromo, p, .012, 3)
    caixa('led', (.022, .02, .022), (.955, -.482, -.68), material('led', 'FF2A1E', 0, .3, 0, 6), p, .005, 2)
    for x in (-.8, .8):
        caixa('pe', (.24, .6, .07), (x, -.1, -.885), fosco, p, .02, 2)
    # antena interna
    caixa('ant_base', (.34, .2, .07), (.1, .0, .89), fosco, p, .03, 4)
    for s, a in ((-1, .55), (1, .42)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.0085, depth=1.35, location=(.1 + s * (.05 + math.sin(a) * .67), 0, .93 + math.cos(a) * .67), rotation=(0, s * a, 0))
        o = bpy.context.object
        o.data.materials.append(cromo); o.parent = p
        for f in o.data.polygons:
            f.use_smooth = True
    return p


def fita(nome='fita', etiqueta='E8E2D2'):
    p = pai(nome)
    preto = material('vhs', '111114', 0, .38, .2)
    caixa('casco', (1.87, .25, 1.03), (0, 0, 0), preto, p, .025, 3)
    chapa('jan', [ret(.62, .34, .03, 4, 0, .08)], .02, .004, material('vhs_janela', '3A3A40', 0, .08, 1), p, 2).location.y = -.127
    chapa('etq', [ret(1.5, .24, .015, 3, 0, .36)], .012, .002, material('vhs_etq', etiqueta, 0, .7), p, 1).location.y = -.127
    for x in (-.52, .52):
        chapa('carretel', [ret(.36, .36, .178, 10, x, .08), ret(.17, .17, .084, 8, x, .08)], .03, .005, material('vhs_branco', 'D8D8D4', 0, .4), p, 2).location.y = -.125
    return p


def videocassete():
    p = pai('VCR')
    corpo = material('vcr', '17181B', .2, .4)
    caixa('v_corpo', (2.5, 1.5, .42), (0, 0, 0), corpo, p, .03, 4)
    caixa('v_boca', (1.25, .03, .17), (-.4, -.755, .06), material('vcr_boca', '060607', 0, .3, .5), p, .015, 2)
    caixa('v_visor', (.62, .02, .15), (.78, -.755, .05), material('vcr_visor', '02140F', 0, .1, 1), p, .01, 2)
    for i in range(5):
        caixa('v_bt', (.13, .03, .045), (-.95 + i * .2, -.757, -.12), material('vcr_bt', 'A9ADB5', 1, .3), p, .01, 2)
    return p


def monitor():
    """Tela fina moderna 16:9 com moldura de alumínio (a tela em si entra no motor)."""
    p = pai('MONITOR')
    chapa('m_borda', [ret(3.36, 1.96, .05, 6), ret(3.22, 1.82, .02, 4)], .09, .014, material('m_metal', '9AA0AA', 1, .25), p, 4)
    caixa('m_costas', (3.24, .05, 1.84), (0, .03, 0), material('m_costas', '101114', .3, .4), p, .015, 2)
    return p
