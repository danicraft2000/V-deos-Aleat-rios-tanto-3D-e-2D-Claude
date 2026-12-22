"""Construtor de malhas (numpy -> Blender) usado por todas as peças da cena."""
import math
import numpy as np
import bpy

TAU = 2 * math.pi


def norm(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def base_ortonormal(d, up=(0, 0, 1)):
    """dois eixos perpendiculares a d (d = direção da peça)."""
    d = norm(d)
    up = np.asarray(up, float)
    if abs(float(np.dot(d, up))) > 0.98:
        up = np.array([1.0, 0, 0])
    x = norm(np.cross(up, d))
    y = np.cross(d, x)
    return x, y, d


class Malha:
    """Acumula vértices/faces/UV/material e gera um bpy.types.Mesh de uma vez."""

    def __init__(self):
        self.v, self.f3, self.f4, self.fn = [], [], [], []
        self.n = 0

    def add(self, verts, faces, mat=0, uv=None, smooth=False):
        verts = np.asarray(verts, float).reshape(-1, 3)
        faces = np.asarray(faces, np.int64)
        uvv = None if uv is None else np.asarray(uv, float).reshape(-1, 2)
        if uvv is None:
            uvv = np.zeros((len(verts), 2))
        self.v.append((verts, uvv))
        alvo = self.f3 if faces.shape[1] == 3 else self.f4
        alvo.append((faces + self.n, np.full(len(faces), mat), np.full(len(faces), smooth)))
        self.n += len(verts)
        return self

    # --- primitivas ---------------------------------------------------------
    def caixa(self, c, s, mat=0, rot=0.0, tilt=None):
        """caixa centrada em c, dimensões s, giro rot em Z."""
        c, s = np.asarray(c, float), np.asarray(s, float) / 2
        sg = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
                       [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float)
        p = sg * s
        if tilt is not None:
            p = p @ np.asarray(tilt).T
        if rot:
            cr, sr = math.cos(rot), math.sin(rot)
            p = p @ np.array([[cr, sr, 0], [-sr, cr, 0], [0, 0, 1]])
        q = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        # vértices separados por face para UV em metros
        vs, uv, fs = [], [], []
        dims = 2 * s
        for k, quad in enumerate(q):
            vs.append(p[quad] + c)
            if k < 2:
                w, h = dims[0], dims[1]
            elif k in (2, 4):
                w, h = dims[0], dims[2]
            else:
                w, h = dims[1], dims[2]
            uv.append([[0, 0], [w, 0], [w, h], [0, h]])
            fs.append([4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3])
        return self.add(np.concatenate(vs), fs, mat, np.concatenate(uv))

    def perfil(self, p0, p1, poly, mat=0, up=(0, 0, 1), caps=True, giro=0.0, smooth=False):
        """extruda um polígono 2D (seção) de p0 a p1."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        L = np.linalg.norm(p1 - p0)
        if L < 1e-6:
            return self
        x, y, _ = base_ortonormal(p1 - p0, up)
        poly = np.asarray(poly, float)
        if giro:
            cg, sg = math.cos(giro), math.sin(giro)
            poly = poly @ np.array([[cg, sg], [-sg, cg]])
        ring = poly[:, :1] * x + poly[:, 1:] * y
        n = len(poly)
        v = np.concatenate([p0 + ring, p1 + ring])
        i = np.arange(n)
        j = (i + 1) % n
        per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([poly, poly[:1]]), axis=0), axis=1))])[:n]
        uv = np.concatenate([np.c_[per, np.zeros(n)], np.c_[per, np.full(n, L)]])
        self.add(v, np.c_[i, j, j + n, i + n], mat, uv, smooth)
        if caps:
            for off, inv in ((0, True), (n, False)):
                c = v[off:off + n].mean(0)
                vv = np.vstack([v[off:off + n], c])
                tri = np.c_[i, j, np.full(n, n)]
                self.add(vv, tri[:, ::-1] if inv else tri, mat)
        return self

    def tubo(self, p0, p1, r0, r1=None, n=8, mat=0, caps=True, smooth=True):
        r1 = r0 if r1 is None else r1
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        x, y, _ = base_ortonormal(p1 - p0)
        a = np.arange(n) * TAU / n
        ring = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
        v = np.concatenate([p0 + r0 * ring, p1 + r1 * ring])
        i = np.arange(n)
        j = (i + 1) % n
        L = np.linalg.norm(p1 - p0)
        uv = np.concatenate([np.c_[a * r0, np.zeros(n)], np.c_[a * r0, np.full(n, L)]])
        self.add(v, np.c_[i, j, j + n, i + n], mat, uv, smooth)
        if caps:
            for off, c, inv in ((0, p0, True), (n, p1, False)):
                vv = np.vstack([v[off:off + n], c])
                tri = np.c_[i, j, np.full(n, n)]
                self.add(vv, tri[:, ::-1] if inv else tri, mat)
        return self

    def cabo(self, pts, r, n=5, mat=0, smooth=True):
        """tubo ao longo de uma polilinha (fios, canos, trilhos)."""
        pts = np.asarray(pts, float)
        m = len(pts)
        t = np.gradient(pts, axis=0)
        t = norm(t)
        ref = np.array([0, 0, 1.0])
        if abs(t[:, 2]).mean() > 0.9:
            ref = np.array([1.0, 0, 0])
        x = norm(np.cross(np.broadcast_to(ref, t.shape), t))
        y = np.cross(t, x)
        a = np.arange(n) * TAU / n
        rr = np.broadcast_to(np.asarray(r, float), (m,))[:, None, None]
        v = pts[:, None] + rr * (np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None])
        i = np.arange(n)
        j = (i + 1) % n
        fs = []
        for k in range(m - 1):
            fs.append(np.c_[k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        uv = np.stack([np.broadcast_to(a / TAU, (m, n)), np.broadcast_to(s[:, None], (m, n))], -1)
        return self.add(v.reshape(-1, 3), np.concatenate(fs), mat, uv.reshape(-1, 2), smooth)

    def grade(self, P, mat=0, uv=None, smooth=True, fecha_u=False, inv=False):
        """superfície a partir de uma grade (nu, nv, 3)."""
        P = np.asarray(P, float)
        nu, nv = P.shape[:2]
        iu = np.arange(nu if fecha_u else nu - 1)
        iv = np.arange(nv - 1)
        a, b = np.meshgrid(iu, iv, indexing='ij')
        a2 = (a + 1) % nu
        q = np.stack([a * nv + b, a2 * nv + b, a2 * nv + b + 1, a * nv + b + 1], -1).reshape(-1, 4)
        if inv:
            q = q[:, ::-1]
        if uv is None:
            du = np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1)
            dv = np.linalg.norm(np.diff(P[0], axis=0), axis=1)
            su = np.concatenate([[0], np.cumsum(du)])
            sv = np.concatenate([[0], np.cumsum(dv)])
            uv = np.stack(np.meshgrid(su, sv, indexing='ij'), -1)
        return self.add(P.reshape(-1, 3), q, mat, np.asarray(uv).reshape(-1, 2), smooth)

    def prisma(self, poly, z0, z1, mat=0, mat_topo=None, base=False, smooth=False):
        """polígono (planta, sentido anti-horário) extrudado em Z; topo triangulado."""
        poly = np.asarray(poly, float)
        if area2(poly) < 0:
            poly = poly[::-1]
        n = len(poly)
        z0a = np.broadcast_to(np.asarray(z0, float), (n,))
        z1a = np.broadcast_to(np.asarray(z1, float), (n,))
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([poly, poly[:1]]), axis=0), axis=1))])
        for i in range(n):
            j = (i + 1) % n
            v = [[*poly[i], z0a[i]], [*poly[j], z0a[j]], [*poly[j], z1a[j]], [*poly[i], z1a[i]]]
            uv = [[L[i], z0a[i]], [L[i + 1], z0a[j]], [L[i + 1], z1a[j]], [L[i], z1a[i]]]
            self.add(v, [[0, 1, 2, 3]], mat, uv, smooth)
        tri = triangula(poly)
        mt = mat if mat_topo is None else mat_topo
        self.add(np.c_[poly, z1a], tri, mt, poly)
        if base:
            self.add(np.c_[poly, z0a], tri[:, ::-1], mat, poly)
        return self

    def junta(self, outra, M=None, desloc=(0, 0, 0), mat_off=0):
        """copia outra Malha com transformação linear M (3x3) e deslocamento."""
        d = np.asarray(desloc, float)
        base = self.n
        for vv, uv in outra.v:
            p = vv if M is None else vv @ np.asarray(M).T
            self.v.append((p + d, uv))
        for a, b in ((outra.f3, self.f3), (outra.f4, self.f4)):
            for f, m, s in a:
                b.append((f + base, m + mat_off, s))
        self.n += outra.n
        return self

    # --- saída --------------------------------------------------------------
    def arrays(self):
        v = np.concatenate([a for a, _ in self.v]) if self.v else np.zeros((0, 3))
        uv = np.concatenate([b for _, b in self.v]) if self.v else np.zeros((0, 2))
        return v, uv

    def mesh(self, nome, mats=()):
        v, uv = self.arrays()
        me = bpy.data.meshes.new(nome)
        me.vertices.add(len(v))
        me.vertices.foreach_set('co', v.astype(np.float32).ravel())
        idx, st, mm, sm = [], [], [], []
        pos = 0
        for lst, k in ((self.f4, 4), (self.f3, 3)):
            if not lst:
                continue
            f = np.concatenate([a for a, _, _ in lst])
            idx.append(f.ravel())
            st.append(pos + np.arange(len(f)) * k)
            pos += f.size
            mm.append(np.concatenate([b for _, b, _ in lst]))
            sm.append(np.concatenate([c for _, _, c in lst]))
        if idx:
            idx = np.concatenate(idx)
            st = np.concatenate(st)
            me.loops.add(len(idx))
            me.loops.foreach_set('vertex_index', idx.astype(np.int32))
            me.polygons.add(len(st))
            me.polygons.foreach_set('loop_start', st.astype(np.int32))
            me.polygons.foreach_set('material_index', np.concatenate(mm).astype(np.int32))
            me.polygons.foreach_set('use_smooth', np.concatenate(sm).astype(bool))
            ul = me.uv_layers.new(name='UV')
            ul.data.foreach_set('uv', uv[idx].astype(np.float32).ravel())
        for m in mats:
            me.materials.append(m)
        me.update(calc_edges=True)
        me.validate(verbose=False)
        return me

    def obj(self, nome, mats=(), col=None, loc=(0, 0, 0), rot=(0, 0, 0), esc=(1, 1, 1)):
        return objeto(nome, self.mesh(nome, mats), col, loc, rot, esc)


def objeto(nome, me, col=None, loc=(0, 0, 0), rot=(0, 0, 0), esc=(1, 1, 1)):
    o = bpy.data.objects.new(nome, me)
    (col or bpy.context.scene.collection).objects.link(o)
    o.location, o.rotation_euler = loc, rot
    o.scale = esc if hasattr(esc, '__len__') else (esc,) * 3
    return o


def colecao(nome, pai=None):
    c = bpy.data.collections.new(nome)
    (pai or bpy.context.scene.collection).children.link(c)
    return c


# --- geometria 2D ------------------------------------------------------------
def area2(p):
    p = np.asarray(p, float)
    q = np.roll(p, -1, axis=0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum())


def triangula(poly):
    """triangulação por corte de orelhas (polígono simples anti-horário)."""
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    t = tessellate_polygon([[Vector((x, y, 0)) for x, y in poly]])
    t = np.asarray(t, np.int64)
    a, b, c = (np.asarray(poly)[t[:, k]] for k in range(3))
    s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    t[s < 0] = t[s < 0][:, ::-1]
    return t


def suave(pts, n=60, fechado=False):
    """Catmull-Rom centrípeta passando pelos pontos, reamostrada por comprimento."""
    p = np.asarray(pts, float)
    if fechado:
        P = np.vstack([p[-1], p, p[0], p[1]])
    else:
        P = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.concatenate(out + [P[-2:-1]])
    return reamostra(q, n)


def reamostra(q, n):
    q = np.asarray(q, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, q[:, k]) for k in range(q.shape[1])], 1)


def perfil_L(b, e):
    """cantoneira de aba b e espessura e (canto na origem)."""
    return np.array([[0, 0], [b, 0], [b, e], [e, e], [e, b], [0, b]], float)


def perfil_ret(a, b):
    a, b = a / 2, b / 2
    return np.array([[-a, -b], [a, -b], [a, b], [-a, b]], float)


def perfil_I(h, b, ta, tm):
    h, b, tm = h / 2, b / 2, tm / 2
    return np.array([[-b, -h], [b, -h], [b, -h + ta], [tm, -h + ta], [tm, h - ta], [b, h - ta],
                     [b, h], [-b, h], [-b, h - ta], [-tm, h - ta], [-tm, -h + ta], [-b, -h + ta]], float)
