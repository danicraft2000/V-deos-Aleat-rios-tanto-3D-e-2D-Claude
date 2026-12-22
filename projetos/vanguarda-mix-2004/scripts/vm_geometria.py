"""Geometria das 12 letras do logotipo Vanguarda Mix (Blender 4.5 LTS ou 5.x).

Cada letra e um objeto MESH independente, feito a partir do contorno exato da fonte:
  * frente, verso e laterais com slots de material separados (0 = frente/verso, 1 = lateral, 2 = chanfro)
  * chanfro NAO destrutivo (modificador Bevel por peso de aresta) -> largura editavel a qualquer momento
  * curva Bezier de origem guardada na colecao "CURVAS_FONTE" para quem quiser redesenhar a letra
Eixos locais: X = direita, Y = cima, Z = saindo da frente da letra. Origem = centro da caixa da letra (pivo do giro).
"""
import bpy, bmesh, math, json, os
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

LETRAS = ['V', 'A1', 'N', 'G', 'U', 'A2', 'R', 'D', 'A3', 'M', 'I', 'X']      # A1 = vAn   A2 = guAr   A3 = dA
PRATA = LETRAS[:9]; MIX = LETRAS[9:]
NOMES = {'V': 'V', 'A1': 'A (VAN)', 'N': 'N', 'G': 'G', 'U': 'U', 'A2': 'A (GUAR)', 'R': 'R', 'D': 'D', 'A3': 'A (DA)', 'M': 'M', 'I': 'I', 'X': 'X'}
ANG_SUAVE = math.radians(14.0)          # quina com angulo maior que isto = aresta viva


def carregar_contornos(arq):
    return json.load(open(arq, encoding='utf-8'))['letras']


def achatar(contorno, grau_por_trecho=2.5):
    """curva -> pontos; devolve pontos e um marcador de quina para cada ponto"""
    P = []
    for s in contorno:
        if s[0] == 'L': P.append(Vector(s[1])); continue
        p0, p1, p2, p3 = (Vector(q) for q in s[1:]); a = (p1 - p0).angle(p2 - p1, 0) + (p2 - p1).angle(p3 - p2, 0); n = max(4, math.ceil(math.degrees(a) / grau_por_trecho))
        for k in range(n):
            t = k / n; P.append((1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3)
    # remove pontos repetidos e colineares
    Q = [p for i, p in enumerate(P) if (p - P[i - 1]).length > 1e-5]; R = []
    for i, p in enumerate(Q):
        a, b = p - Q[i - 1], Q[(i + 1) % len(Q)] - p
        if a.length > 0 and b.length > 0 and a.angle(b, 0) > 1e-4: R.append(p)
    quina = [(R[i] - R[i - 1]).angle(R[(i + 1) % len(R)] - R[i], 0) > ANG_SUAVE for i in range(len(R))]
    return R, quina


def malha_letra(nome, contornos, prof, grau=2.5):
    """extrusao do contorno: frente em z=+prof/2, verso em z=-prof/2"""
    C = [achatar(c, grau) for c in contornos]; h = prof / 2; v2, ed = [], []
    for P, _ in C:
        o = len(v2); v2 += P; ed += [(o + i, o + (i + 1) % len(P)) for i in range(len(P))]
    vo, _, faces, ov, _, _ = delaunay_2d_cdt(v2, ed, [], 5, 1e-7)       # triangulos so dentro do contorno (furos omitidos)
    if len(vo) != len(v2): raise RuntimeError('CDT criou vertices extras em ' + nome)
    ordem = [orig[0] for orig in ov]                                    # indice de saida -> indice original

    def dentro(p):                                                       # regra par-impar: descarta triangulos dentro dos furos
        d = False
        for P, _ in C:
            for k in range(len(P)):
                a, b = P[k - 1], P[k]
                if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: d = not d
        return d
    faces = [q for q in faces if dentro(sum((v2[ordem[k]] for k in q), Vector((0, 0))) / len(q))]
    bm = bmesh.new(); f = [bm.verts.new((p.x, p.y, h)) for p in v2]; t = [bm.verts.new((p.x, p.y, -h)) for p in v2]
    uv = bm.loops.layers.uv.new('UVMap'); peso = bm.edges.layers.float.new('bevel_weight_edge')
    for q in faces:
        i = [ordem[k] for k in q]; area = sum(v2[i[k - 1]].x * v2[i[k]].y - v2[i[k]].x * v2[i[k - 1]].y for k in range(len(i)))
        if area < 0: i.reverse()
        a = bm.faces.new([f[k] for k in i]); a.material_index = 0; a.smooth = True
        b = bm.faces.new([t[k] for k in reversed(i)]); b.material_index = 0; b.smooth = True
        for l in a.loops: l[uv].uv = (l.vert.co.x + .5, l.vert.co.y + .5)
        for l in b.loops: l[uv].uv = (1.5 - l.vert.co.x, l.vert.co.y + .5)
    o = 0
    for P, q in C:
        n = len(P); area = sum(P[k - 1].x * P[k].y - P[k].x * P[k - 1].y for k in range(n)); compr = 0.
        externo = area > 0      # CCW: material a esquerda (contorno externo em CCW; furo em CW)
        for i in range(n):
            j = (i + 1) % n; a, b = o + i, o + j; L = (P[j] - P[i]).length
            # descobre o lado de fora testando a face da frente que usa a aresta
            e = bm.edges.get((f[a], f[b])); lf = [l for l in e.link_loops][0]; horario = lf.vert is f[a]      # frente percorre a->b
            s = bm.faces.new((f[b], f[a], t[a], t[b]) if horario else (f[a], f[b], t[b], t[a])); s.material_index = 1; s.smooth = True
            for l in s.loops:
                k = 0. if l.vert in (f[a], t[a]) else L; l[uv].uv = (compr + k, 2.0 + (0. if l.vert in (t[a], t[b]) else prof))
            compr += L
        for i in range(n):
            a = o + i; bm.edges.get((f[a], f[o + (i + 1) % n]))[peso] = 1.0; bm.edges.get((t[a], t[o + (i + 1) % n]))[peso] = 1.0
            ev = bm.edges.get((f[a], t[a]))
            if q[i]: ev[peso] = 0.22; ev.smooth = False
        o += n
    for e in bm.edges:
        if e[peso] == 1.0: e.smooth = False
    # junta os triangulos coplanares da frente e do verso em poucos poligonos grandes (malha limpa de editar)
    bm.normal_update(); internas = [e for e in bm.edges if len(e.link_faces) == 2 and all(q.material_index == 0 for q in e.link_faces)]
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.5), use_dissolve_boundaries=False, verts=[], edges=internas, delimit=set())
    bm.normal_update(); me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.validate(); return me


def curva_letra(nome, contornos, prof, chanfro):
    cu = bpy.data.curves.new(nome + '_curva', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.resolution_u = 32; cu.extrude = prof / 2 - chanfro; cu.bevel_depth = chanfro; cu.bevel_resolution = 2; cu.offset = -chanfro
    for c in contornos:
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(c) - 1); sp.use_cyclic_u = True
        for i, s in enumerate(c):
            a = c[i - 1]; b = sp.bezier_points[i]; b.handle_left_type = b.handle_right_type = 'FREE'; p = Vector(s[1]); b.co = (*p, 0)
            b.handle_right = (*(p + (Vector(s[2]) - p) / 3), 0) if s[0] == 'L' else (*s[2], 0)
            b.handle_left = (*(p + (Vector(a[1]) - p) / 3), 0) if a[0] == 'L' else (*a[3], 0)
    return cu


def colecao(nome, pai=None):
    c = bpy.data.collections.get(nome)
    if c is None: c = bpy.data.collections.new(nome); (pai or bpy.context.scene.collection).children.link(c)
    return c


def criar_letras(arq_contornos, prof, chanfro, segmentos=3, grau=2.5):
    """devolve dict letra -> objeto"""
    K = carregar_contornos(arq_contornos); cp, cm = colecao('LETRAS_VANGUARDA (prata)'), colecao('LETRAS_MIX (coloridas)'); cf = colecao('CURVAS_FONTE (origem editavel)'); obj = {}; malhas = {}
    for L in LETRAS:
        ch = L[0]; me = malha_letra(L, K[ch]['contornos'], prof, grau); ob = bpy.data.objects.new(L, me); (cp if L in PRATA else cm).objects.link(ob); ob['letra'] = NOMES[L]
        m = ob.modifiers.new('Chanfro', 'BEVEL'); m.width = chanfro; m.segments = segmentos; m.limit_method = 'WEIGHT'; m.profile = .5; m.harden_normals = True; m.material = 2; m.use_clamp_overlap = False; m.miter_outer = 'MITER_SHARP'; m.miter_inner = 'MITER_SHARP'; m.offset_type = 'OFFSET'
        for k in ('Frente', 'Lateral', 'Chanfro'):                   # slots reservados; os materiais finais entram em vm_materiais
            me.materials.append(bpy.data.materials.get('_vazio') or bpy.data.materials.new('_vazio'))
        obj[L] = ob
        if ch not in malhas:
            cu = curva_letra(ch, K[ch]['contornos'], prof, chanfro); oc = bpy.data.objects.new('CURVA_' + ch, cu); cf.objects.link(oc); malhas[ch] = oc; oc.location = (len(malhas) * .95 - 5.2, 0, -3); oc.rotation_euler = (math.pi / 2, 0, 0)
    cf.hide_render = True
    lc = bpy.context.view_layer.layer_collection.children.get(cf.name)
    if lc: lc.exclude = True
    return obj
