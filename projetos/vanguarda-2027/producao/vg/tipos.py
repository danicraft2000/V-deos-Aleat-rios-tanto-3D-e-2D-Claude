"""Tipografia 3D da Rede Vanguarda.

Converte os glifos da ITC Avant Garde Gothic (Bold/Demi) em malhas "usinadas":
chanfro com raio, degrau opcional, laterais e normais analíticas exatas (sem as
manchas de sombreamento que o texto 3D comum do Blender produz em metal polido).

Convenção de todas as cenas
    1 unidade = altura da maiúscula (cap height)
    x = direita, z = cima, frente da letra virada para -Y (vista frontal do Blender)
    a face da frente fica em y=0 e o corpo cresce para +Y (profundidade)
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, interpolate_bezier

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
DIR_FONTES = os.environ.get("VG_FONTES", os.path.join(RAIZ, "material", "fontes"))

# Caracteres especiais fornecidos (V.alt02 = U+E04F, A.alt01 = U+E000).
# A letra "Ã" usa a alternativa correspondente (Atilde.alt01 = U+E005).
ESPECIAIS = {"V": "\ue04f", "A": "\ue000", "Ã": "\ue005", "Á": "\ue001"}

_fontes = {}
_escala = {}
_cache_contorno = {}
_cache_malha = {}


def acha_fonte(peso):
    """Primeiro o nome oficial; depois qualquer arquivo com o peso no nome ("...-Bold-1.ttf", "Avant Garde Bold.otf")."""
    nomes = sorted(os.listdir(DIR_FONTES)) if os.path.isdir(DIR_FONTES) else []
    fora = ("obl", "ital", "cond", "bdcn", "demicn")
    bons = [n for n in nomes if n.lower().endswith((".ttf", ".otf")) and peso.lower() in n.lower() and not any(k in n.lower() for k in fora)]
    bons.sort(key=lambda n: (not n.lower().startswith(f"itcavantgardestd-{peso.lower()}"), len(n)))
    return os.path.join(DIR_FONTES, bons[0]) if bons else None


def fonte(peso="Bold"):
    if peso not in _fontes or _fontes[peso].name not in bpy.data.fonts:
        p = acha_fonte(peso)
        if not p:
            raise FileNotFoundError(
                f"Coloque ITCAvantGardeStd-{peso}.ttf em {DIR_FONTES} (ou defina VG_FONTES)")
        _fontes[peso] = bpy.data.fonts.load(p, check_existing=True)
    return _fontes[peso]


def _splines(ch, peso):
    """Lê os contornos Bézier do glifo (usa o próprio FreeType do Blender)."""
    c = bpy.data.curves.new("_vg_tmp", "FONT")
    c.body = ch
    c.font = fonte(peso)
    c.size = 1.0
    o = bpy.data.objects.new("_vg_tmp", c)
    dg = bpy.context.evaluated_depsgraph_get()
    cu = o.to_curve(dg, apply_modifiers=False)
    out = []
    for sp in cu.splines:
        out.append([(np.array(b.co[:2]), np.array(b.handle_left[:2]), np.array(b.handle_right[:2]))
                    for b in sp.bezier_points])
    o.to_curve_clear()
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    return out


def _escala_fonte(peso):
    if peso not in _escala:
        ys = [p[0][1] for sp in _splines("H", peso) for p in sp]
        _escala[peso] = 1.0 / (max(ys) - min(ys))
    return _escala[peso]


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def _dentro(pt, poly):
    x, y = pt
    c = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def contornos(ch, peso="Bold", passo=5.0, max_seg=None):
    """Contornos achatados e orientados (externo anti-horário, furos horário).

    Devolve lista de dicts {p: (N,2), canto: (N,) bool, furo: bool}.
    """
    chave = (ch, peso, passo, max_seg)
    if chave in _cache_contorno:
        return _cache_contorno[chave]
    k = _escala_fonte(peso)
    out = []
    for sp in _splines(ch, peso):
        n = len(sp)
        pts, canto = [], []
        for i in range(n):
            p0, _, h0 = sp[i]
            p1, h1, _ = sp[(i + 1) % n]
            if np.linalg.norm(p1 - p0) < 1e-6:
                continue
            d0, d1 = h0 - p0, p1 - h1
            reta = p1 - p0
            if np.linalg.norm(d0) < 1e-6:
                d0 = h1 - p0 if np.linalg.norm(h1 - p0) > 1e-6 else reta
            if np.linalg.norm(d1) < 1e-6:
                d1 = p1 - h0 if np.linalg.norm(p1 - h0) > 1e-6 else reta

            def ang(a, b):
                return abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], float(np.dot(a, b)))))

            curv = ang(d0, reta) + ang(reta, d1)
            if curv < 0.6:
                q = [p0]
                if max_seg:
                    m = max(1, int(math.ceil(np.linalg.norm(reta) * k / max_seg)))
                    q = [p0 + reta * t / m for t in range(m)]
            else:
                m = max(2, int(math.ceil(curv / passo)))
                if max_seg:
                    m = max(m, int(math.ceil(np.linalg.norm(reta) * k / max_seg)))
                b = interpolate_bezier(Vector((*p0, 0)), Vector((*h0, 0)),
                                       Vector((*h1, 0)), Vector((*p1, 0)), m + 1)
                q = [np.array(v[:2]) for v in b[:-1]]
            pts.extend(q)
        P = np.array(pts) * k
        # remove pontos repetidos
        d = np.linalg.norm(P - np.roll(P, 1, axis=0), axis=1)
        P = P[d > 1e-5]
        a = P - np.roll(P, 1, axis=0)
        b = np.roll(P, -1, axis=0) - P
        a /= np.linalg.norm(a, axis=1)[:, None]
        b /= np.linalg.norm(b, axis=1)[:, None]
        giro = np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))
        out.append({"p": P, "canto": giro > 14.0})
    # orientação por profundidade de aninhamento
    for i, c in enumerate(out):
        prof = sum(_dentro(c["p"][0], o["p"]) for j, o in enumerate(out) if j != i)
        c["furo"] = bool(prof % 2)
        if (_area(c["p"]) > 0) == c["furo"]:
            c["p"] = c["p"][::-1].copy()
            c["canto"] = c["canto"][::-1].copy()
    _cache_contorno[chave] = out
    return out


def _desloca(P, d):
    """Desloca o contorno para dentro (d>0) usando a bissetriz de cada vértice."""
    a = P - np.roll(P, 1, axis=0)
    b = np.roll(P, -1, axis=0) - P
    a /= np.linalg.norm(a, axis=1)[:, None]
    b /= np.linalg.norm(b, axis=1)[:, None]
    na = np.stack([a[:, 1], -a[:, 0]], 1)   # normal para fora (contorno anti-horário)
    nb = np.stack([b[:, 1], -b[:, 0]], 1)
    m = na + nb
    den = 1.0 + (na * nb).sum(1)
    m = m / np.maximum(den, 0.25)[:, None]
    return P - m * d, na, nb


def distancia(ch, pts, h=1.0, peso="Bold", especial=True, centro=True, passo=5.0):
    """Distância com sinal (positiva dentro) de cada ponto (N,2) ao contorno da letra de altura h, centrada na origem."""
    cs = contornos(ESPECIAIS.get(ch, ch) if especial else ch, peso, passo)
    tudo = np.vstack([c["p"] for c in cs])
    c0 = (tudo.min(0) + tudo.max(0)) / 2 if centro else np.array((tudo[:, 0].min(), 0.0))
    Q = np.asarray(pts, float) / h + c0
    d2, dentro = np.full(len(Q), 1e9), np.zeros(len(Q), bool)
    for c in cs:
        A_, B_ = c["p"], np.roll(c["p"], -1, axis=0)
        for a, b in zip(A_, B_):
            ab = b - a
            t = np.clip(((Q - a) @ ab) / max(1e-12, ab @ ab), 0, 1)
            d2 = np.minimum(d2, ((Q - a - t[:, None] * ab) ** 2).sum(1))
            cruza = (a[1] > Q[:, 1]) != (b[1] > Q[:, 1])
            if cruza.any():
                x = a[0] + (Q[:, 1] - a[1]) * ab[0] / (ab[1] if abs(ab[1]) > 1e-12 else 1e-12)
                dentro ^= cruza & (Q[:, 0] < x)
    d = np.sqrt(d2) * h
    return np.where(dentro, d, -d)


# ---------------------------------------------------------------- perfis de borda
def _arredonda(pts, raios, passo=15.0):
    """Polilinha (recuo, y) com filetes. Devolve pontos + normais (n_fora, n_y)."""
    out_p, out_n = [], []
    n = len(pts)
    P = [np.array(p, float) for p in pts]

    def normal(d):
        # percurso frente->fundo, d = (d_recuo, d_y). Normal = (para fora, para a frente)
        return np.array([d[1], -d[0]]) / np.linalg.norm(d)

    for i in range(n):
        if i == 0:
            d = P[1] - P[0]
            out_p.append(P[0]); out_n.append(normal(d))
            continue
        if i == n - 1:
            d = P[i] - P[i - 1]
            out_p.append(P[i]); out_n.append(normal(d))
            continue
        u = P[i] - P[i - 1]; v = P[i + 1] - P[i]
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        u, v = u / lu, v / lv
        cruz = u[0] * v[1] - u[1] * v[0]
        ang = math.atan2(cruz, float(np.dot(u, v)))
        r = raios[i]
        if r <= 0 or abs(ang) < 1e-3:
            out_p += [P[i], P[i]]; out_n += [normal(u), normal(v)]
            continue
        t = min(r * math.tan(abs(ang) / 2), 0.49 * lu, 0.49 * lv)
        r = t / math.tan(abs(ang) / 2)
        ini = P[i] - u * t
        s = 1 if ang > 0 else -1
        centro = ini + np.array([-u[1], u[0]]) * r * s
        m = max(2, int(math.ceil(abs(math.degrees(ang)) / passo)))
        for j in range(m + 1):
            th = ang * j / m
            c, se = math.cos(th), math.sin(th)
            rr = ini - centro
            q = centro + np.array([c * rr[0] - se * rr[1], se * rr[0] + c * rr[1]])
            dd = np.array([c * u[0] - se * u[1], se * u[0] + c * u[1]])
            out_p.append(q); out_n.append(normal(dd))
    return np.array(out_p), np.array(out_n)


def perfil(nome="classico", prof=0.32, b=0.022):
    """Perfis de borda. Cada ponto: (recuo, y). parte: 0 face, 1 chanfro, 2 lateral."""
    if nome == "classico":        # dupla linha da identidade de 2004: chanfro + degrau usinado
        s = b * 0.55
        pts = [(b + s + b * .4, 0), (b + s, 0), (s, b), (s, b * 1.9), (0, b * 1.9),
               (0, prof - b), (b, prof), (b * 1.4, prof)]
        r = [0, b * .35, b * .35, b * .12, b * .25, b * .4, b * .4, 0]
    elif nome == "chanfro":
        pts = [(b * 1.4, 0), (b, 0), (0, b), (0, prof - b), (b, prof), (b * 1.4, prof)]
        r = [0, b * .5, b * .5, b * .5, b * .5, 0]
    elif nome == "macio":         # filete redondo, bom para vidro/resina
        pts = [(b * 1.5, 0), (0, 0), (0, prof), (b * 1.5, prof)]
        r = [0, b * 1.2, b * 1.2, 0]
    elif nome == "pistao":        # saia de pistão: três canaletas de anel correndo pelo contorno da letra
        pts, r = [(b * 1.4, 0), (b, 0), (0, b)], [0, b * .5, b * .5]
        for y in (.11, .20, .29):
            pts += [(0, y), (.034, y), (.034, y + .046), (0, y + .046)]
            r += [0, 0, 0, 0]
        pts += [(0, prof - b), (b, prof), (b * 1.4, prof)]
        r += [b * .5, b * .5, 0]
    elif nome == "faca":          # quina viva com microfilete
        pts = [(b * .5, 0), (0, 0), (0, prof), (b * .5, prof)]
        r = [0, b * .22, b * .22, 0]
    else:
        raise ValueError(nome)
    P, N = _arredonda(pts, r)
    if nome == "classico":
        lim1, lim2 = b * 1.9 + 1e-6, prof - b * 1.05
    else:
        lim1, lim2 = b * 1.25, prof - b * 1.25
    return P, N, lim1, lim2


# ---------------------------------------------------------------- malha
def malha_glifo(ch, peso="Bold", prof=0.32, borda="classico", b=0.022, passo=5.0,
                max_seg=None, grade=None, especial=True, seg_prof=1, engorda=0.0):
    """Cria (ou reaproveita) a malha de uma letra. engorda>0 = contorno expandido (halos, moldes)."""
    c = ESPECIAIS.get(ch, ch) if especial else ch
    chave = (c, peso, round(prof, 5), borda, round(b, 5), passo, max_seg, grade, seg_prof, engorda)
    m = _cache_malha.get(chave)
    if m is not None:
        try:
            if m.name in bpy.data.meshes:
                return m
        except ReferenceError:
            pass
    cont = contornos(c, peso, passo, max_seg)
    if engorda:
        cont = [dict(ct, p=_desloca(ct["p"], -engorda)[0]) for ct in cont]
    P, N, lim1, lim2 = perfil(borda, prof, b)
    if seg_prof > 1:  # subdivide a lateral (para deformar)
        novoP, novoN = [], []
        for j in range(len(P) - 1):
            novoP.append(P[j]); novoN.append(N[j])
            if abs(P[j + 1][1] - P[j][1]) > prof * .4:
                for q in range(1, seg_prof):
                    t = q / seg_prof
                    novoP.append(P[j] * (1 - t) + P[j + 1] * t); novoN.append(N[j])
        novoP.append(P[-1]); novoN.append(N[-1])
        P, N = np.array(novoP), np.array(novoN)

    verts, faces, norms, uvs, mats = [], [], [], [], []
    nv = 0
    J = len(P)
    comp = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    aneis_frente, aneis_fundo = [], []
    for ct in cont:
        C, canto = ct["p"], ct["canto"]
        n = len(C)
        arco = np.r_[0, np.cumsum(np.linalg.norm(np.roll(C, -1, 0) - C, axis=1))]
        idx = np.zeros((J, n), int)
        _, na, nb = _desloca(C, 0)
        suav = na + nb
        suav /= np.linalg.norm(suav, axis=1)[:, None]
        n_ent = np.where(canto[:, None], na, suav)   # normal usada pela aresta anterior
        n_sai = np.where(canto[:, None], nb, suav)   # normal usada pela aresta seguinte
        for j in range(J):
            Q, _, _ = _desloca(C, P[j, 0])
            for i in range(n):
                verts.append((Q[i, 0], P[j, 1], Q[i, 1]))
                idx[j, i] = nv
                nv += 1
        for j in range(J - 1):
            if np.linalg.norm(P[j + 1] - P[j]) < 1e-9:
                continue
            ym = 0.5 * (P[j, 1] + P[j + 1, 1])
            parte = 1 if ym < lim1 else (2 if ym < lim2 else 3)
            for i in range(n):
                k = (i + 1) % n
                faces.append((idx[j, i], idx[j + 1, i], idx[j + 1, k], idx[j, k]))
                a, z = n_sai[i], n_ent[k]
                for (nn, jj) in ((a, j), (a, j + 1), (z, j + 1), (z, j)):
                    # N[j] = (componente para fora, componente para a frente)
                    norms.append((nn[0] * N[jj, 0], -N[jj, 1], nn[1] * N[jj, 0]))
                uvs += [(arco[i], comp[j]), (arco[i], comp[j + 1]),
                        (arco[i + 1], comp[j + 1]), (arco[i + 1], comp[j])]
                mats.append(min(parte, 2))
        aneis_frente.append(idx[0])
        aneis_fundo.append(idx[-1])

    def tampa(aneis, frente):
        ids = np.concatenate(aneis)
        P2 = [Vector((verts[q][0], verts[q][2])) for q in ids]
        loops, s = [], 0
        for a in aneis:
            loops.append(list(range(s, s + len(a))))
            s += len(a)
        extra = []
        if grade:
            xs = [p.x for p in P2]; zs = [p.y for p in P2]
            polys = [np.array([P2[q] for q in lp]) for lp in loops]
            for gx in np.arange(min(xs) + grade / 2, max(xs), grade):
                for gz in np.arange(min(zs) + grade / 2, max(zs), grade):
                    if sum(_dentro((gx, gz), pl) for pl in polys) % 2 == 1:
                        dmin = min(np.min(np.linalg.norm(pl - (gx, gz), axis=1)) for pl in polys)
                        if dmin > grade * .35:
                            extra.append(Vector((gx, gz)))
        ar = [(lp[q], lp[(q + 1) % len(lp)]) for lp in loops for q in range(len(lp))]
        v2, _, f2, ov, _, _ = delaunay_2d_cdt(P2 + extra, ar, [], 0, 1e-7)
        mapa = {}
        nonlocal nv
        polys = [np.array([P2[q] for q in lp]) for lp in loops]
        y = P[0, 1] if frente else P[-1, 1]
        for q, orig in enumerate(ov):
            o0 = [w for w in orig if w < len(ids)]
            if o0:
                mapa[q] = int(ids[o0[0]])
            else:
                verts.append((v2[q].x, y, v2[q].y))
                mapa[q] = nv
                nv += 1
        for f in f2:
            c_ = sum((v2[q] for q in f), Vector((0, 0))) / len(f)
            if sum(_dentro((c_.x, c_.y), pl) for pl in polys) % 2 == 0:
                continue
            t = [mapa[q] for q in f]
            if len(set(t)) < 3:
                continue
            ar2 = _area(np.array([(verts[q][0], verts[q][2]) for q in t]))
            if (ar2 > 0) != frente:
                t = t[::-1]
            faces.append(tuple(t))
            for q in t:
                norms.append((0, -1 if frente else 1, 0))
                uvs.append((verts[q][0], verts[q][2]))
            mats.append(0 if frente else 2)

    tampa(aneis_frente, True)
    tampa(aneis_fundo, False)

    me = bpy.data.meshes.new(f"glifo_{ch}_{peso}")
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("material_index", mats)
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    uv = me.uv_layers.new(name="UV")
    uv.data.foreach_set("uv", [c_ for t in uvs for c_ in t])
    me.validate(clean_customdata=False)
    me.update()
    if len(me.loops) == len(norms):
        nn = np.array(norms, float)
        nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
        me.normals_split_custom_set([tuple(v) for v in nn])
    x = [v[0] for v in verts]
    me["x0"], me["x1"] = float(min(x)), float(max(x))
    _cache_malha[chave] = me
    return me


def letra(ch, nome=None, mats=None, col=None, escala=1.0, **kw):
    """Objeto de uma letra com origem no canto inferior esquerdo da tinta (x0, linha de base)."""
    me = malha_glifo(ch, **kw).copy()
    x0 = me["x0"]
    me.transform(__import__("mathutils").Matrix.Translation((-x0, 0, 0)))
    o = bpy.data.objects.new(nome or f"L_{ch}", me)
    (col or bpy.context.scene.collection).objects.link(o)
    if mats:
        for m in (mats if isinstance(mats, (list, tuple)) else [mats] * 3):
            me.materials.append(m)
    o.scale = (escala,) * 3
    o["larg"] = me["x1"] - x0
    return o


def silhueta(ch, nome=None, h=1.0, peso="Bold", especial=True, grade=.07, passo=8.0):
    """Lâmina plana da letra (x, 0, z), centrada, com o atributo 'dentro' = distância à borda (0 no contorno)."""
    cs = contornos(ESPECIAIS.get(ch, ch) if especial else ch, peso, passo)
    P = [c["p"] for c in cs]
    tudo = np.vstack(P)
    c0 = (tudo.min(0) + tudo.max(0)) / 2
    P = [p - c0 for p in P]
    pts, ar, s = [], [], 0
    for p in P:
        pts += [Vector(q) for q in p]
        ar += [(s + i, s + (i + 1) % len(p)) for i in range(len(p))]
        s += len(p)
    a, b = np.vstack(P).min(0), np.vstack(P).max(0)
    for gx in np.arange(a[0] + grade / 2, b[0], grade):
        for gz in np.arange(a[1] + grade / 2, b[1], grade):
            if sum(_dentro((gx, gz), p) for p in P) % 2 and min(np.linalg.norm(p - (gx, gz), axis=1).min() for p in P) > grade * .3:
                pts.append(Vector((gx, gz)))
    v2, _, f2, _, _, _ = delaunay_2d_cdt(pts, ar, [], 0, 1e-7)
    fs = []
    for f in f2:
        m = sum((v2[q] for q in f), Vector((0, 0))) / len(f)
        if sum(_dentro((m.x, m.y), p) for p in P) % 2:
            fs.append(tuple(f))
    me = bpy.data.meshes.new(nome or f"silhueta_{ch}")
    me.from_pydata([(v.x * h, 0, v.y * h) for v in v2], [], fs)
    A_, B_ = np.vstack(P), np.vstack([np.roll(p, -1, 0) for p in P])
    V = np.array([v[:] for v in v2])
    d = B_ - A_
    t = np.clip((((V[:, None] - A_[None]) * d).sum(2)) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    dist = np.linalg.norm(V[:, None] - (A_ + t[..., None] * d), axis=2).min(1) * h
    at = me.attributes.new("dentro", "FLOAT", "POINT")
    at.data.foreach_set("value", dist.astype(np.float32))
    me.update()
    return me


def centraliza(o, eixo="xz"):
    """Move a origem para o centro do bloco da letra, sem deslocar a malha no mundo."""
    from mathutils import Matrix
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    c = (co.min(0) + co.max(0)) / 2
    d = Vector((c[0] if "x" in eixo else 0, c[1] if "y" in eixo else 0, c[2] if "z" in eixo else 0))
    me.transform(Matrix.Translation(-d))
    o.location = o.matrix_basis @ d
    return o
