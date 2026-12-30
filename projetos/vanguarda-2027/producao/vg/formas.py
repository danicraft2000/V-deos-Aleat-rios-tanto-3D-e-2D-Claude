"""Peças mecânicas e formas livres: prismas com furos, sólidos de revolução, vigas e chapas."""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from . import tipos


def circulo(r, n=64, c=(0, 0), a0=0.0, a1=2 * math.pi):
    fecha = abs(a1 - a0 - 2 * math.pi) < 1e-6
    m = n if fecha else n + 1
    return np.array([(c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(m)])


def _uv(o):
    """UV planar por face (mantém a escovação e a tangente coerentes)."""
    me = o.data
    uv = me.uv_layers.new(name="UV")
    for p in me.polygons:
        n = p.normal
        e = max(range(3), key=lambda k: abs(n[k]))
        a, b = [(1, 2), (0, 2), (0, 1)][e]
        for l in p.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co
            uv.data[l].uv = (v[a], v[b])


def chanfra(o, larg, seg=2, ang=28):
    b = o.modifiers.new("Chanfro", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit, b.harden_normals = larg, seg, "ANGLE", math.radians(ang), True
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def prisma(c, nome, lacos, y0, y1, mats=None, chanfro=0.0, seg=2, col=None):
    """Extrusão em y de um contorno (x,z) com furos. lacos[0] = externo. Material 0 = tampas, 1 = paredes."""
    P, ar, s = [], [], 0
    for q in lacos:
        n = len(q)
        P += [Vector((float(p[0]), float(p[1]))) for p in q]
        ar += [(s + i, s + (i + 1) % n) for i in range(n)]
        s += n
    v2, _, f2, ov, _, _ = delaunay_2d_cdt(P, ar, [], 0, 1e-7)
    n = len(v2)
    vs = [(p.x, y0, p.y) for p in v2] + [(p.x, y1, p.y) for p in v2]
    fs, mi = [], []
    for f in f2:
        cx, cy = sum(v2[q].x for q in f) / len(f), sum(v2[q].y for q in f) / len(f)
        if sum(tipos._dentro((cx, cy), q) for q in lacos) % 2 == 0:
            continue
        a = sum(v2[f[i]].x * v2[f[(i + 1) % len(f)]].y - v2[f[(i + 1) % len(f)]].x * v2[f[i]].y for i in range(len(f)))
        f = tuple(f) if a > 0 else tuple(f[::-1])
        fs += [f, tuple(q + n for q in f[::-1])]
        mi += [0, 0]
    mapa = {q: i for i, o in enumerate(ov) for q in o}
    s = 0
    for k, q in enumerate(lacos):
        m = len(q)
        anti = tipos._area(np.asarray(q, float)) > 0
        ext = k == 0
        for i in range(m):
            a, b = mapa[s + i], mapa[s + (i + 1) % m]
            f = (a, b, b + n, a + n)
            fs.append(f if anti != ext else f[::-1])
            mi.append(1)
        s += m
    lista = mats if isinstance(mats, (list, tuple)) else [mats] if mats else []
    o = c.malha(nome, vs, fs, lista, suave=False, col=col)
    if len(lista) > 1:
        o.data.polygons.foreach_set("material_index", mi)
    _uv(o)
    if chanfro:
        chanfra(o, chanfro, seg)
    return o


def torno(c, nome, perfil, seg=72, mats=None, eixo="Y", col=None, chanfro=0.0, suave=True):
    """Sólido de revolução. perfil = [(raio, posição no eixo)...]; raio 0 fecha a ponta."""
    vs, fs, an = [], [], []
    for r, y in perfil:
        if r < 1e-6:
            an.append([len(vs)])
            vs.append((0, y, 0))
        else:
            an.append(list(range(len(vs), len(vs) + seg)))
            vs += [(r * math.cos(2 * math.pi * i / seg), y, r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    for a, b in zip(an, an[1:]):
        for i in range(seg):
            k = (i + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                fs.append((a[0], b[i], b[k]))
            elif len(b) == 1:
                fs.append((a[i], b[0], a[k]))
            else:
                fs.append((a[i], b[i], b[k], a[k]))
    if eixo == "X":
        vs = [(y, -x, z) for x, y, z in vs]
    elif eixo == "Z":
        vs = [(x, -z, y) for x, y, z in vs]
    o = c.malha(nome, vs, fs, mats, suave=False, col=col)
    _uv(o)
    if chanfro:
        chanfra(o, chanfro)
    elif suave:
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(32))
    return o


def junta(c, objs, nome):
    """Funde várias peças num único objeto (aplica modificadores e transformações)."""
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs, mi, mats, s = [], [], [], [], 0
    for o in objs:
        bpy.context.view_layer.update()
        me = o.evaluated_get(dg).to_mesh()
        M = o.matrix_world
        base = []
        for m in o.data.materials:
            if m not in mats:
                mats.append(m)
            base.append(mats.index(m))
        vs += [tuple(M @ v.co) for v in me.vertices]
        for p in me.polygons:
            fs.append(tuple(q + s for q in p.vertices))
            mi.append(base[p.material_index] if base else 0)
        s = len(vs)
    n = c.malha(nome, vs, fs, mats, suave=True)
    n.data.polygons.foreach_set("material_index", mi)
    n.data.set_sharp_from_angle(angle=math.radians(30))
    _uv(n)
    for o in objs:
        bpy.data.objects.remove(o)
    return n
