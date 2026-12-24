"""Malhas da Vanguarda Motor 2004: letras, pistoes, bielas, virabrequim, pinos e aneis de trava.

Tudo e gerado por codigo, com arcos finos (nada de low poly), cantos vivos marcados e chanfros reais.
"""
import json, os
import bpy, bmesh
import numpy as np
from mathutils.geometry import tessellate_polygon
from mathutils import Vector
import vmt_base as B

CONT = json.load(open(os.path.join(B.RAIZ, 'dados', 'contornos.json')))['letras']


# ------------------------------------------------------------------ utilidades
def malha(nome, V, F, vivas=(), colecao=None, material=None):
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.validate(clean_customdata=False)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if len(vivas):
        viv = {(min(a, b), max(a, b)) for a, b in vivas}; e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); e = np.sort(e.reshape(-1, 2), 1)
        me.edges.foreach_set('use_edge_sharp', [(int(a), int(b)) in viv for a, b in e])
    me.update(); o = bpy.data.objects.new(nome, me)
    (colecao or bpy.context.scene.collection).objects.link(o)
    if material is not None: me.materials.append(material)
    return o


class Contorno:
    """anel de pontos com deslocamento em esquadria: P, vetor de esquadria M, canto vivo?"""
    def __init__(s, P, M, vivo): s.P, s.M, s.vivo = np.asarray(P, float), np.asarray(M, float), np.asarray(vivo, bool)
    def __len__(s): return len(s.P)
    def recuo(s, d): return s.P - s.M * d


def _esq(n1, n2):
    k = 1 + n1 @ n2; return (n1 + n2) / max(k, .15)


def _refinar(p, n, k, fechado=False):
    """multiplica por k os pontos de um trecho curvo.  Hermite cubico: passa pelos mesmos pontos e tangentes, so alisa o reflexo em 4K"""
    if k < 2 or len(p) < 3: return p, n
    p, n = np.asarray(p, float), np.asarray(n, float); a, na, b, nb = (p, n, np.roll(p, -1, 0), np.roll(n, -1, 0)) if fechado else (p[:-1], n[:-1], p[1:], n[1:]); h = np.linalg.norm(b - a, axis=1)[:, None]; t = lambda m: np.stack([m[:, 1], -m[:, 0]], 1); s = np.sign(((b - a) * t(na)).sum()); ta, tb = s * h * t(na), s * h * t(nb); P, N = [], []
    for u in np.arange(k) / k:
        d = (6 * u * u - 6 * u) * a + (3 * u * u - 4 * u + 1) * ta + (6 * u - 6 * u * u) * b + (3 * u * u - 2 * u) * tb; d = s * d / np.linalg.norm(d, axis=1)[:, None]; P.append((2 * u ** 3 - 3 * u * u + 1) * a + (u ** 3 - 2 * u * u + u) * ta + (3 * u * u - 2 * u ** 3) * b + (u ** 3 - u * u) * tb); N.append(np.stack([-d[:, 1], d[:, 0]], 1))
    P, N = [np.stack(q, 1).reshape(-1, 2) for q in (P, N)]; return (P, N) if fechado else (np.vstack([P, p[-1:]]), np.vstack([N, n[-1:]]))


def contornos_letra(ch, escala=1., fino=1):
    out = []
    for c in CONT[ch]['contornos']:
        P, M, v = [], [], []; T = [(np.array(t['p']), np.array(t['n'])) for t in c['trechos']]
        if c['fechado']:
            p, n = _refinar(*T[0], fino, True); out.append(Contorno(p * escala, n * 1., np.zeros(len(p)))); continue
        T = [_refinar(p, n, fino) for p, n in T]
        for i, (p, n) in enumerate(T):
            na = T[i - 1][1][-1]; P.append(p[0]); M.append(_esq(na, n[0])); v.append(True)
            P += list(p[1:-1]); M += list(n[1:-1]); v += [False] * (len(p) - 2)
        out.append(Contorno(np.array(P) * escala, M, v))
    return out


def contorno_livre(P, ang=20.):
    """poligono (sentido horario = solido) ja com os arcos amostrados"""
    P = np.asarray(P, float); d = np.roll(P, -1, 0) - P; d /= np.linalg.norm(d, axis=1)[:, None]; n = np.stack([-d[:, 1], d[:, 0]], 1); na = np.roll(n, 1, 0)
    c = (na * n).sum(1); return Contorno(P, [_esq(a, b) for a, b in zip(na, n)], np.degrees(np.arccos(np.clip(c, -1, 1))) > ang)


def filetar(P, R, passo=2.5):
    """arredonda os cantos de um poligono; R = raio por vertice"""
    P = np.asarray(P, float); n = len(P); out = []
    for i in range(n):
        r = R[i] if np.ndim(R) else R; a, b, c = P[i - 1], P[i], P[(i + 1) % n]; u = (a - b) / np.linalg.norm(a - b); w = (c - b) / np.linalg.norm(c - b)
        ang = np.arccos(np.clip(u @ w, -1, 1))
        if r <= 0 or np.pi - ang < .02: out.append(b); continue
        t = min(r / np.tan(ang / 2), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b)); r = t * np.tan(ang / 2); bis = (u + w) / np.linalg.norm(u + w); o = b + bis * r / np.sin(ang / 2)
        p0, p1 = b + u * t - o, b + w * t - o; a0 = np.arctan2(p0[1], p0[0]); da = (np.arctan2(p1[1], p1[0]) - a0 + np.pi) % (2 * np.pi) - np.pi; k = max(3, int(abs(np.degrees(da)) / passo) + 1)
        out += [o + r * np.array([np.cos(a0 + da * q), np.sin(a0 + da * q)]) for q in np.linspace(0, 1, k)]
    Q = [out[0]]
    for p in out[1:]:
        if np.linalg.norm(p - Q[-1]) > 1e-6: Q.append(p)
    if np.linalg.norm(Q[0] - Q[-1]) < 1e-6: Q.pop()
    return np.array(Q)


def area(P): return .5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))
def horario(P): P = np.asarray(P, float); return P if area(P) < 0 else P[::-1]
def anti(P): P = np.asarray(P, float); return P if area(P) > 0 else P[::-1]
def circulo(c, r, n=256): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def tampa(aneis2d, indices, para_cima=True):
    """triangula a face plana entre um contorno externo e seus furos"""
    laco = [[Vector((p[0], p[1], 0)) for p in a] for a in aneis2d]; idx = np.concatenate(indices); T = tessellate_polygon(laco); Q = np.concatenate(aneis2d); F = []
    for a, b, c in T:
        A, Bb, C = Q[a], Q[b], Q[c]; s = (Bb[0] - A[0]) * (C[1] - A[1]) - (Bb[1] - A[1]) * (C[0] - A[0])
        if abs(s) < 1e-14: continue
        t = (idx[a], idx[b], idx[c]); F.append(t if (s > 0) == para_cima else t[::-1])
    return F


def solido(nome, conts, perfis, tampa_ini=True, tampa_fim=True, **k):
    """varre os contornos por um perfil [(recuo, z, vivo)], de z alto para z baixo"""
    V, F, viva = [], [], []; n0 = 0; topo, base = [], []
    perf = perfis if isinstance(perfis[0], list) else [perfis] * len(conts)
    for c, pf in zip(conts, perf):
        m = len(c); L = []
        for d, z, vv in pf:
            p = c.recuo(d); V += [(a, b, z) for a, b in p]; idx = np.arange(n0, n0 + m); n0 += m; L.append(idx)
            if vv: viva += list(zip(idx, np.roll(idx, -1)))
        for A, Bb in zip(L[:-1], L[1:]):
            A1, B1 = np.roll(A, -1), np.roll(Bb, -1); F += list(zip(A, A1, B1, Bb)); viva += [(a, b) for a, b, v in zip(A, Bb, c.vivo) if v]
        topo.append((c.recuo(pf[0][0]), L[0])); base.append((c.recuo(pf[-1][0]), L[-1]))
    if tampa_ini: F += tampa([a for a, _ in topo], [i for _, i in topo], True)
    if tampa_fim: F += tampa([a for a, _ in base], [i for _, i in base], False)
    return malha(nome, V, F, viva, **k)


# ------------------------------------------------------------------ letras e pistoes
def _chanfro45(bv, r=(.05, .17)):
    """chanfro de 45 graus: faixa plana, quase viva junto da face (r[0]) e levemente arredondada na borda de fora (r[1])"""
    lado = lambda r: [(bv - r * np.sin(a), -r * (1 - np.cos(a))) for a in np.radians([0, 22.5, 45])]; return lado(r[0] * bv) + [(-z, -d) for d, z in lado(r[1] * bv)[::-1]]


def perfil(prof, bv=B.CHANFRO, canaletas=(), largura=.0102, fundo=.0115, seg=6, reto=False):
    """chanfro redondo na coroa, canaletas de anel e chanfro na base; lacos de apoio mantem as faces planas"""
    s = [(bv + .0035, 0., False)] + ([(d, z, False) for d, z in _chanfro45(bv)] if reto else [(bv * (1 - np.sin(a)), -bv * (1 - np.cos(a)), False) for a in np.linspace(0, np.pi / 2, seg + 1)]) + [(0., -bv - .0035, False)]
    mb = .0014
    for z in canaletas:
        s += [(0., -z + mb + .002, False), (0., -z + mb, False), (mb * .3, -z + mb * .3, False), (mb, -z, False), (fundo, -z, True), (fundo, -z - largura, True), (mb, -z - largura, False), (mb * .3, -z - largura - mb * .3, False), (0., -z - largura - mb, False), (0., -z - largura - mb - .002, False)]
    s += [(0., -prof + bv + .0035, False)] + [(bv * (1 - np.cos(a)), -prof + bv * (1 - np.sin(a)), False) for a in np.linspace(0, np.pi / 2, seg + 1)] + [(bv + .0035, -prof, False)]
    return s


def letra(k, pistao=False, colecao=None, material=None, escala=1., sufixo=''):
    ch = B.GLIFO[k]; prof = (B.PT['profundidade_G'] if (pistao and k == 'G') else B.PROF) * escala
    can = [B.PT['canaletas'][i] for i in range(3)] if pistao else ()
    nome = ('PISTAO_' if pistao else 'LETRA_') + B.NOME[k] + sufixo
    return solido(nome, contornos_letra(ch, escala, 4 if pistao else 2), perfil(prof, B.CHANFRO if pistao else B.CHANFRO_LETRA, can, B.PT['largura_canaleta'], reto=not pistao), colecao=colecao, material=material)


def curva_editavel(k, colecao):
    """contorno Bezier original de cada letra (editavel no Blender)"""
    ch = B.GLIFO[k]; cu = bpy.data.curves.new('CONTORNO_' + B.NOME[k], 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'FRONT'
    for c in CONT[ch]['bezier']:
        s = cu.splines.new('BEZIER'); s.bezier_points.add(len(c) - 1); s.use_cyclic_u = True
        for bp, (e, p, d) in zip(s.bezier_points, c):
            bp.handle_left_type = bp.handle_right_type = 'FREE'; bp.co = (*p, 0); bp.handle_left = (*e, 0); bp.handle_right = (*d, 0)
    o = bpy.data.objects.new('CONTORNO_' + B.NOME[k], cu); colecao.objects.link(o); return o


def torneado(nome, perf, n=384, eixo='X', **k):
    """solido de revolucao em torno de X: perfil [(x, raio, vivo)]"""
    V, F, viva = [], [], []; a = np.linspace(0, 2 * np.pi, n, endpoint=False); L = []
    for x, r, vv in perf:
        i0 = len(V)
        if r <= 0: V.append((x, 0, 0)); L.append(np.array([i0])); continue
        V += [(x, r * np.cos(t), r * np.sin(t)) for t in a]; idx = np.arange(i0, i0 + n); L.append(idx)
        if vv: viva += list(zip(idx, np.roll(idx, -1)))
    for A, C in zip(L[:-1], L[1:]):
        if len(A) == 1: F += [(A[0], q, p) for p, q in zip(C, np.roll(C, -1))]
        elif len(C) == 1: F += [(p, q, C[0]) for p, q in zip(A, np.roll(A, -1))]
        else: F += list(zip(A, np.roll(A, -1), np.roll(C, -1), C))
    o = malha(nome, V, F, viva, **k); bm = bmesh.new(); bm.from_mesh(o.data)
    if perf[0][:2] == perf[-1][:2]: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def juntar(nome, objs, colecao=None):
    """une varias malhas em um objeto so (mantem as arestas vivas)"""
    bm = bmesh.new(); mats = []
    for o in objs:
        m = o.data.materials[0] if o.data.materials else None
        if m is not None and m not in mats: mats.append(m)
        me = o.data.copy(); me.transform(o.matrix_basis); n = len(me.polygons)
        me.materials.clear()
        for x in mats: me.materials.append(x)
        me.polygons.foreach_set('material_index', np.full(n, mats.index(m) if m is not None else 0, np.int32))
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for o in objs: m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    for m in mats: me.materials.append(m)
    r = bpy.data.objects.new(nome, me); (colecao or bpy.context.scene.collection).objects.link(r); return r


# ------------------------------------------------------------------ furo do pino no pistao G
def furar(o, colecao_corte=None):
    """furo do pino (eixo X) com rebaixo circular na parede esquerda do G"""
    y, z, r, R = B.PT['pino_y'], -B.PINO, B.PT['raio_furo'], B.PT['raio_rebaixo']
    c = torneado('CORTE_furo_pino_G', [(-.2, 0, 0), (-.2, R, 1), (.0665, R, 1), (.0665, r + .004, 1), (.0705, r, 0), (.62, r, 1), (.62, 0, 0)], n=256)
    c.location = (0, y, z); bpy.context.view_layer.update()
    m = o.modifiers.new('Furo do pino', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    velho = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(velho); me.set_sharp_from_angle(angle=np.radians(24.))
    for p in me.polygons: p.use_smooth = True
    if colecao_corte is not None:
        for q in list(c.users_collection): q.objects.unlink(c)
        colecao_corte.objects.link(c); c.display_type = 'WIRE'; c.hide_render = True
    else: bpy.data.objects.remove(c)
    return o


# ------------------------------------------------------------------ biela
XB0, XB1 = .250, .385            # faces da biela em X (relativas a origem da letra)
RB_FURO, RB_LINHA, RB_CENTRO = .234, .274, .058      # mancal: raio, raio da linha fina gravada em volta e altura do centro acima do meio da capa (medidos nos quadros 49 a 54)
MEIA_CAPA, ALT_CAPA, BASE_CAPA = .345, .284, .338     # capa: meia largura, altura acima e abaixo da origem (a parte de baixo, nos quadros 12, 14 e 32 a 35)


def _placa(nome, fora, furos, x0, x1, bv, rec=None, colecao=None, material=None):
    """placa no plano (u, s) extrudada em X.  u = direita vista pela camera (-Y); s = ao longo da biela (Z)"""
    C = [contorno_livre(horario(fora))] + [contorno_livre(anti(f)) for f in furos]; seg = 4
    pf = [(bv + .004, 0., False)] + [(bv * (1 - np.sin(a)), -bv * (1 - np.cos(a)), False) for a in np.linspace(0, np.pi / 2, seg + 1)]
    H = x1 - x0; pf = pf + [(0., -bv - .004, False), (0., -H + bv + .004, False)] + [(d, -H - z, v) for d, z, v in pf[::-1]]
    if rec is None: o = solido(nome, C, pf)
    else:
        o = solido(nome, C, pf, tampa_ini=False, tampa_fim=False); me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        borda, piso, prof = rec; borda, piso = anti(borda), anti(piso)
        for z, s in ((0., 1), (-H, -1)):
            an, ix = [], []; n0 = len(bm.verts); vs = []
            for c in C: p = c.recuo(bv + .004); an.append(p); vs.append([bm.verts.new((a, b, z)) for a, b in p])
            vs.append([bm.verts.new((a, b, z)) for a, b in borda]); an.append(borda); vp = [bm.verts.new((a, b, z - s * prof)) for a, b in piso]
            tudo = [v for g in vs for v in g]; ini = np.cumsum([0] + [len(g) for g in vs]); ix = [np.arange(ini[i], ini[i + 1]) for i in range(len(vs))]
            for t in tampa(an, ix, s > 0): bm.faces.new([tudo[i] for i in t])
            m = len(borda)
            for i in range(m):
                q = [vs[-1][i], vs[-1][(i + 1) % m], vp[(i + 1) % m], vp[i]]; bm.faces.new(q if s < 0 else q[::-1])
            for t in tampa([piso], [np.arange(m)], s > 0): bm.faces.new([vp[i] for i in t])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.set_sharp_from_angle(angle=np.radians(22.))
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)   # (u, s, z) -> (x, y, z)
    me.vertices.foreach_set('co', np.column_stack([x0 - co[:, 2], -co[:, 0], co[:, 1]]).ravel()); me.update()
    for q in list(o.users_collection): q.objects.unlink(o)
    (colecao or bpy.context.scene.collection).objects.link(o)
    if material is not None: me.materials.append(material)
    return o


def _prisma(nome, P, z0, z1, bv, mat, cone=0.):
    """prisma vertical (eixo da biela): P = [(u, x)], entre as alturas z0 e z1; `cone` chanfra a ponta de baixo como em uma porca real"""
    C = [contorno_livre(horario(np.array(P, float)))]; H = z1 - z0; a = np.linspace(0, np.pi / 2, 4); fim = [(bv * (1 - np.sin(t)), -H + bv * (1 - np.cos(t)), False) for t in a[::-1]]
    if cone: fim = [(0., -H + cone * .55, True), (cone, -H, True)]
    o = solido(nome, C, [(bv * (1 - np.sin(t)), -bv * (1 - np.cos(t)), False) for t in a] + fim); me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    me.vertices.foreach_set('co', np.column_stack([co[:, 1], -co[:, 0], co[:, 2] + z1]).ravel()); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat); return o


def biela(nome, colecao, mat, mat_parafuso=None):
    """origem no centro do munhao; +Z local aponta para o pino.  Comprimento nominal 1,315"""
    L = 1.315; hw, hs, hb = MEIA_CAPA, ALT_CAPA, BASE_CAPA
    dir_ = [(hw, -hb), (hw, hs), (.252, hs), (.196, .335), (.163, .42), (.136, .60), (.118, .95), (.108, 1.10)]
    R = [.012, .012, .05, .10, .20, .4, .4, .0]
    a = np.radians(np.linspace(-32, 212, 144)); re = .196; olho = [(re * np.cos(t), L + re * np.sin(t)) for t in a]
    # contorno anti-horario pela direita: capa, haste direita, olho, haste esquerda
    P = dir_ + olho + [(-x, y) for x, y in dir_[::-1]]; RR = R + [0.] * len(olho) + R[::-1]; fora = filetar(P, np.array(RR), 5.)
    wp = lambda s: np.interp(s, [.37, 1.15], [.1045, .070])
    b0, b1, t0, t1, pr = .3712, .4001, 1.105, 1.085, .0125
    borda = filetar([(-wp(b0), b0), (wp(b0), b0), (wp(t0), t0), (-wp(t0), t0)], .010, 12.); piso = filetar([(-wp(b1) + .0042, b1), (wp(b1) - .0042, b1), (wp(t1) - .0042, t1), (-wp(t1) + .0042, t1)], .0085, 12.)
    assert len(borda) == len(piso), (len(borda), len(piso))
    corpo = _placa(nome + '_corpo', fora, [circulo((0, RB_CENTRO), RB_FURO + .012, 192), circulo((0, L), .1385, 128)], XB0, XB1, .0040, rec=(borda, piso, pr), material=mat)
    bronze = torneado('casquilho', [(XB0 + .0025, RB_FURO + .0122, 0), (XB0 + .0030, RB_FURO + .0115, 0), (XB0 + .0140, RB_FURO, 1), (XB1 - .0140, RB_FURO, 1), (XB1 - .0030, RB_FURO + .0115, 0), (XB1 - .0025, RB_FURO + .0122, 0)], material=mat)      # chanfro largo do furo: a faixa cinza fina em volta do munhao
    for v in bronze.data.vertices: v.co.z += RB_CENTRO
    partes = [corpo, bronze]
    # filete circular em torno do mancal (linha fina visivel nos quadros 49 a 56)
    for x, s in ((XB0, -1), (XB1, 1)):
        q = [(.0, RB_LINHA - .0045, 0), (s * .0022, RB_LINHA - .0022, 0), (s * .0022, RB_LINHA + .0022, 0), (.0, RB_LINHA + .0045, 0)]; an = []
        an = [torneado('fil', [(x + d, r, v) for d, r, v in q], n=256, material=mat)]
        for v in an[0].data.vertices: v.co.z += RB_CENTRO
        bm = bmesh.new(); bm.from_mesh(an[0].data)   # so onde existe metal atras
        def dentro(v): u, w = -v.y, v.z; return (abs(u) < hw - .010 and -hb + .010 < w < hs - .012) or (w >= hs - .012 and abs(u) < np.interp(w, [.284, .335, .42], [.235, .185, .155]))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not dentro(v.co)], context='VERTS'); bm.to_mesh(an[0].data); bm.free(); partes += an
    # parafusos da capa (ampliacao dos quadros 26, 48 e 50): cabeca recuada .012 da face, com o canto de tras chanfrado; por baixo, porca sextavada com flange (quadros 12, 32 e 34)
    mp = mat_parafuso or mat; xm = (XB0 + XB1) / 2
    for su in (-1, 1):
        x0, x1, u0, u1, k = XB0 + .012, XB1 - .002, hw - .008, hw - .095, .030
        P = [(su * u0, x0), (su * u0, x1), (su * (u1 + k), x1), (su * u1, x1 - k), (su * u1, x0)]; partes.append(_prisma('cabeca', P, hs - .004, hs + .036, .0035, mp))
        c0 = su * (hw - .050); r = .0475; sx = [(c0 + r * np.sin(t), xm + r * np.cos(t)) for t in np.radians(np.arange(30, 390, 60))]
        partes.append(_prisma('flange', [(c0 + .054 * np.sin(t), xm + .054 * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 72, endpoint=False)], -hb - .007, -hb + .003, .0015, mp)); partes.append(_prisma('porca', sx, -hb - .052, -hb - .004, .0025, mp, cone=.010))
    return juntar(nome, partes, colecao)


# ------------------------------------------------------------------ virabrequim
# Medidas tiradas dos quadros 3 a 46: cada quadro foi projetado sobre a face da alma e girado de volta; os contornos coincidem a ~1 px.
XW0, ESP_W, XW1 = .051, .106, .445           # face da primeira alma, espessura e face da segunda alma (relativas a origem de cada cilindro)
DOBRA = -.0623                               # dobra viva entre alma e contrapeso: passa pelos cantos dos ombros
INCLINACAO = [(-.52, 0.), (-.30, 0.), (-.20, .8), (-.12, 1.6), (-.0624, 2.4), (-.0623, 12.6), (-.03, 13.8), (.0, 14.4), (.02, 14.2), (.04, 13.0), (.06, 10.6), (.08, 6.8), (.10, 2.8), (.12, .7), (.14, 0.), (.60, 0.)]      # (v, graus): a face sobe em curva ate a dobra; depois dela o contrapeso e quase paralelo a alma (medido pela luz, quadros 4 a 46)
_V = np.concatenate([np.linspace(.60, .14, 8), np.arange(.135, DOBRA, -.005), [DOBRA], np.arange(-.070, -.31, -.012), [-.52]]); _T = np.tan(np.radians(np.interp(_V, *np.array(INCLINACAO).T))); _T2 = np.where(_V <= DOBRA, np.tan(np.radians(np.interp(np.minimum(_V, -.0624), *np.array(INCLINACAO).T))), _T)
RAMPA = np.column_stack([_V, np.concatenate([[0.], np.cumsum([(_T[i] if _V[i] > DOBRA else _T2[i]) * .5 * (_V[i] - _V[i + 1]) + (_T[i + 1] if _V[i + 1] >= DOBRA else _T2[i + 1]) * .5 * (_V[i] - _V[i + 1]) for i in range(len(_V) - 1)])])])      # (v, avanco da face)
PONTA = (.0300, .0278)                       # corte da ponta da primeira alma: chanfro de 47 graus (profundidade, altura)
FUNDO = [(-.066, .106), (-.140, .124), (-.310, .105), (-.420, .084), (-.490, .048), (-.515, .040)]   # borda de tras do contrapeso: (v, x - x da face)
R_COLAR, R_EIXO, L_COLAR, L_EIXO, R_MUNHAO = .1586, .0925, .1279, .2654, .220


def contorno_contrapeso(redonda=False):
    """alma + contrapeso: v = sentido do munhao, u = direita.  Vertices do original (poligono facetado) ligados por curvas continuas.
    So a primeira alma termina em corte reto; as outras tem a ponta arredondada"""
    d = ([(.0800, .5270, .30), (.1750, .4960, .11), (.2370, .3800, .16)] if redonda else [(.2248, .4362, .010)]) + [(.2331, .3460, .60), (.2400, .1305, .60), (.2932, .0261, .16), (.4546, -.0583, .008), (.4351, -.2374, .60), (.3942, -.3636, .60), (.2684, -.4725, .60), (.1684, -.4960, .60)]
    P = [q[:2] for q in d]; R = [q[2] for q in d]
    return filetar(P + [(-x, y) for x, y in P[::-1]], np.array(R + R[::-1]), 1.5)


def alma(nome, x0, x1, mat, frente=True, redonda=False):
    """placa do virabrequim com aresta fina.  A face avanca em rampa curva ate a dobra do contrapeso; so a dobra e viva (quadros 4 a 46)"""
    fora = contorno_contrapeso(redonda); C = [contorno_livre(horario(fora))]; H = x1 - x0; bv = .0016
    pf = [(bv + .003, 0., False), (bv, 0., False), (bv * .62, -bv * .22, False), (bv * .22, -bv * .62, False), (0., -bv, False), (0., -bv - .003, False)]
    meio = [] if redonda else [(0., -PONTA[0], False)]
    pf = pf + meio + [(d, -H - z, v) for d, z, v in pf[::-1]]
    o = solido(nome, C, pf, tampa_ini=False, tampa_fim=False); me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    Q = C[0].recuo(bv + .003)
    for z, s in ((0., 1), (-H, -1)):
        vs = [bm.verts.new((a, b, z)) for a, b in Q]
        for t in tampa([Q], [np.arange(len(Q))], s > 0): bm.faces.new([vs[i] for i in t])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); rv, rh = RAMPA[::-1].T
    for v in rv[(rv < .15) & (rv > -.32)]: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, float(v), 0), plane_no=(0, 1, 0))
    fv, fx = np.array(FUNDO)[::-1].T
    if not redonda:                              # ponta da primeira alma cortada em chanfro: a faixa clara dos quadros 32 a 34 e 50 a 54
        for v in bm.verts:
            if v.co.y > .4362 - .02 and v.co.z < 1e-6: v.co.y += PONTA[1] * min(1., max(0., -v.co.z - bv) / (PONTA[0] - bv)) * min(1., (v.co.y - .4162) / .02)
    for v in bm.verts:                           # frente avanca, fundo recua em curva; espelhado na segunda alma de cada par
        da, db = float(np.interp(v.co.y, rv, rh)), (H - float(np.interp(v.co.y, fv, fx)) * H / ESP_W) if v.co.y < DOBRA - 1e-5 else 0.
        if not frente: da, db = db, da
        if v.co.z > -H / 2: v.co.z += da if frente else -da
        else: v.co.z += db if frente else -db
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    for e in bm.edges:
        dobra = all(abs(v.co.y - DOBRA) < 1e-4 for v in e.verts); e.smooth = bool(not dobra and (len(e.link_faces) < 2 or e.calc_face_angle(0) < np.radians(40)))
    bm.to_mesh(me); bm.free()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); me.vertices.foreach_set('co', np.column_stack([x0 - co[:, 2], -co[:, 0], co[:, 1]]).ravel()); me.update(); me.materials.append(mat); return o


def _munhao(nome, mat, o=0., z=0., R=R_MUNHAO):
    """munhao da biela entre as duas almas, com as tampas que aparecem alem delas"""
    xb, xc = o + XW0 + ESP_W, o + XW1; c = .004
    m = torneado(nome, [(xb + .0005, 0, 0), (xb + .0005, R - c, 1), (xb + .0005 + c, R, 0), (xb + .010, R, 0), (xc - .010, R, 0), (xc - .0005 - c, R, 0), (xc - .0005, R - c, 1), (xc - .0005, 0, 0)], material=mat)
    for v in m.data.vertices: v.co.z += z
    return m


def cabeca_munhao(nome, mat, r=.2265, cv=.4014):
    """ponta do munhao alem do corte da primeira alma: disco plano que encontra o chanfro da alma em curva concava (a faixa escura que clareia, quadros 32 a 36 e 50 a 54);
    a lateral, ate a face da biela, e a faixa clara dos quadros 49 a 54"""
    x = XW0 + PONTA[0]; H = XB0 - .002 - x; v0, v1 = .4362 + PONTA[1], .592; q = np.linspace(v0, v1, 27); t = np.tan(np.radians(33.) * (1 - (q - v0) / (v1 - v0)) ** 1.15); g = np.concatenate([[0.], np.cumsum((t[1:] + t[:-1]) / 2 * np.diff(q))]); bv = .0012
    o = solido(nome, [contorno_livre(horario(circulo((0, cv), r, 240)))], [(bv + .002, 0., False), (bv, 0., False), (0., -bv, False), (0., -.050, False), (0., -H, True)], tampa_fim=False); me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    for v in q: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, float(v), 0), plane_no=(0, 1, 0))
    for v in bm.verts:
        if v.co.z > -.01: v.co.z -= float(np.interp(v.co.y, q, g))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    for e in bm.edges: e.smooth = bool(len(e.link_faces) < 2 or e.calc_face_angle(0) < np.radians(40))
    bm.to_mesh(me); bm.free()
    if me.polygons[0].normal.z < 0: me.flip_normals()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); me.vertices.foreach_set('co', np.column_stack([x - co[:, 2], -co[:, 0], co[:, 1]]).ravel()); me.update(); me.materials.append(mat); return o


def munhao(nome, colecao, mat):
    """munhao do G, peca a parte que acompanha a biela. Origem no meio da capa da biela"""
    return juntar(nome, [_munhao(nome, mat, z=RB_CENTRO)], colecao)


def virabrequim(colecao, mat, mat_eixo=None):
    """devolve (frente, resto).  frente = nariz, colar e primeira alma com a ponta do munhao, que no original sobe um pouco nos quadros 44 a 56 (B.subida); resto = as outras sete almas e os munhoes. Origem no eixo, X = 0 na origem do G.  Disposicao medida nos quadros 41 a 59: passo igual de 0,84
    e fases 0/180/180/0, como em um motor real de quatro cilindros em linha.  O munhao do G e peca a parte (munhao)"""
    partes = []; me_ = mat_eixo or mat; c = .0012
    partes.append(torneado('nariz', [(XW0 - L_COLAR - L_EIXO, 0, 0), (XW0 - L_COLAR - L_EIXO, R_EIXO - .016, 0), (XW0 - L_COLAR - L_EIXO, R_EIXO - c, 1), (XW0 - L_COLAR - L_EIXO + c, R_EIXO, 0), (XW0 - L_COLAR - L_EIXO + c + .004, R_EIXO, 0), (XW0 - L_COLAR - .004, R_EIXO, 0), (XW0 - L_COLAR + .001, R_EIXO, 1)], material=me_))
    partes.append(torneado('colar', [(XW0 - L_COLAR, R_EIXO - .01, 0), (XW0 - L_COLAR, R_COLAR - c - .004, 0), (XW0 - L_COLAR, R_COLAR - c, 1), (XW0 - L_COLAR + c, R_COLAR, 0), (XW0 - L_COLAR + c + .004, R_COLAR, 0), (XW0 + .004, R_COLAR, 0)], material=me_))
    partes += [alma('alma1_1', XW0, XW0 + ESP_W, mat), cabeca_munhao('ponta_1', me_)]; frente = juntar('VIRABREQUIM_FRENTE', partes, colecao); partes = []; fim = None
    for i, g in enumerate(np.radians(B.VB['fases_graus'])):
        o = i * B.VB['passo']; k = str(i + 1); xa, xb = o + XW0, o + XW0 + ESP_W; xc = o + XW1; xd = o + XW1 + ESP_W
        grupo = ([alma('alma1_' + k, xa, xb, mat, redonda=True)] if i else []) + [alma('alma2_' + k, xc, xd, mat, frente=False, redonda=True)] + ([_munhao('munhao_' + k, me_, o, .320, .190)] if i else [])
        for q in grupo:
            q.data.transform(__import__('mathutils').Matrix.Rotation(g, 4, 'X')); q.data.update()
        partes += grupo
        if fim is not None: partes.append(torneado('central_' + k, [(fim - .004, R_COLAR, 0), (fim + .004, R_COLAR, 0), (xa - .004, R_COLAR, 0), (xa + .004, R_COLAR, 0)], material=me_))
        fim = xd
    partes.append(torneado('flange', [(fim - .004, R_COLAR, 0), (fim + .004, R_COLAR, 0), (fim + .11, R_COLAR, 0), (fim + .12, R_COLAR - c, 1), (fim + .12, 0, 0)], material=me_))
    return frente, juntar('VIRABREQUIM', partes, colecao)


# ------------------------------------------------------------------ pino oco e aneis de trava
def pino(nome, x0, x1, colecao, mat):
    R, r, c = .1372, .1165, .006
    p = [(x0, r + .0035, 0), (x0, R - c, 1), (x0 + c, R, 0), (x0 + c + .003, R, 0), (x1 - c - .003, R, 0), (x1 - c, R, 0), (x1, R - c, 1), (x1, r + .0035, 1), (x1 - .0035, r, 0), (x1 - .007, r, 0), (x0 + .007, r, 0), (x0 + .0035, r, 1), (x0, r + .0035, 0)]
    o = torneado(nome, p, n=256, material=mat)
    for q in list(o.users_collection): q.objects.unlink(o)
    colecao.objects.link(o); return o


def trava(nome, x, colecao, mat, r=.1285, fio=.0062, meia=33.):
    """anel elastico com dois olhais, aberto embaixo (visivel nas duas pontas do pino)"""
    a = np.radians(np.linspace(-90 + meia, 270 - meia, 160)); P = [(x, r * np.cos(t), r * np.sin(t)) for t in a]; V, F = [], []; nt = 18
    for i, (t, p) in enumerate(zip(a, P)):
        n = np.array([0, np.cos(t), np.sin(t)]); V += [tuple(np.array(p) + fio * (np.cos(q) * n + np.sin(q) * np.array([1, 0, 0]))) for q in np.linspace(0, 2 * np.pi, nt, endpoint=False)]
    for i in range(len(a) - 1):
        for j in range(nt): F.append((i * nt + j, i * nt + (j + 1) % nt, (i + 1) * nt + (j + 1) % nt, (i + 1) * nt + j))
    F += [tuple(range(nt))[::-1], tuple(range((len(a) - 1) * nt, len(a) * nt))]; partes = [malha('fio', V, F, material=mat)]
    for t in (a[0], a[-1]):
        c = circulo((0, 0), .0195, 64); f = circulo((0, 0), .0088, 48); q = _placa('olhal', c, [f], -fio, fio, .002, material=mat); q.data.transform(__import__('mathutils').Matrix.Translation((x, (r - .012) * np.cos(t), (r - .012) * np.sin(t)))); partes.append(q)
    o = juntar(nome, partes, colecao); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
