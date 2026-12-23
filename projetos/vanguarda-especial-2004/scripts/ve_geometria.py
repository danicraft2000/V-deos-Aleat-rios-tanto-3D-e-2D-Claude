"""Geometria das letras de VANGUARDA (ITC Avant Garde Gothic Bold) e ESPECIAL (Demi).

Cada letra e um objeto MESH independente, feito do contorno exato da fonte do cliente:
  * slots de material separados: 0 = face (frente e verso), 1 = lateral colorida, 2 = chanfro
  * chanfro NAO destrutivo (modificador Bevel por peso de aresta): largura editavel a qualquer momento
  * a curva Bezier de origem fica na colecao "CURVAS_FONTE", para redesenhar a letra se precisar
Eixos locais: X = direita, Y = cima, Z = saindo da frente. A frente fica em z = 0 e o verso em z = -profundidade.
"""
import bpy, bmesh, math, json, os
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANG_VIVA = math.radians(14.)            # quina com angulo maior que isto = aresta viva


def achatar(contorno, grau=2., livre=0.):
    """segmentos M/L/Q (unidades da fonte) -> pontos em unidades da cena + marcador de quina.
    livre: distancia em volta de cada quina sem pontos de curva; sem isso o chanfro passa por cima do ponto vizinho e a face
    se cruza (acontecia nas pontas do S, do C e do G)"""
    P, at = [], None
    for s in contorno:
        if s[0] == 'M': at = Vector(s[1]); P.append(at); continue
        if s[0] == 'L': at = Vector(s[1]); P.append(at); continue
        a, b, c = at, Vector(s[1]), Vector(s[2]); n = max(3, math.ceil(math.degrees((b - a).angle(c - b, 0)) / grau))
        for k in range(1, n + 1): t = k / n; P.append((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c)
        at = c
    Q = [p for i, p in enumerate(P) if (p - P[i - 1]).length > .5]; R = []
    for i, p in enumerate(Q):
        a, b = p - Q[i - 1], Q[(i + 1) % len(Q)] - p
        if a.angle(b, 0) > 1e-3: R.append(p / 1000.)
    viva = [(R[i] - R[i - 1]).angle(R[(i + 1) % len(R)] - R[i], 0) > ANG_VIVA for i in range(len(R))]; quinas = [p for p, q in zip(R, viva) if q]; fica = [q or all((p - k).length > livre for k in quinas) for p, q in zip(R, viva)]
    return [p for p, k in zip(R, fica) if k], [q for q, k in zip(viva, fica) if k]


PESOS = ('bevel_weight_edge', 'peso_do_chanfro_de_tras')   # arestas da frente e de tras: cada uma tem o seu modificador Bevel


def malha(nome, contornos, prof, grau=2., escala=1., chanfro=0.):
    C = [achatar(c, grau, 2.2 * chanfro / escala) for c in contornos]; C = [([p * escala for p in P], q) for P, q in C]; v2, ed = [], []
    for P, _ in C: o = len(v2); v2 += P; ed += [(o + i, o + (i + 1) % len(P)) for i in range(len(P))]
    vo, _, faces, ov, _, _ = delaunay_2d_cdt(v2, ed, [], 5, 1e-7)
    if len(vo) != len(v2): raise RuntimeError('vertices extras em ' + nome)
    ordem = [x[0] for x in ov]

    def dentro(p):
        d = False
        for P, _ in C:
            for k in range(len(P)):
                a, b = P[k - 1], P[k]
                if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: d = not d
        return d
    faces = [q for q in faces if dentro(sum((v2[ordem[k]] for k in q), Vector((0, 0))) / len(q))]
    bm = bmesh.new(); f = [bm.verts.new((p.x, p.y, 0)) for p in v2]; t = [bm.verts.new((p.x, p.y, -prof)) for p in v2]; uv = bm.loops.layers.uv.new('UVMap'); pesos = [bm.edges.layers.float.new(n) for n in PESOS]
    for q in faces:
        i = [ordem[k] for k in q]
        if sum(v2[i[k - 1]].x * v2[i[k]].y - v2[i[k]].x * v2[i[k - 1]].y for k in range(len(i))) < 0: i.reverse()
        for vs in ([f[k] for k in i], [t[k] for k in reversed(i)]):
            a = bm.faces.new(vs); a.material_index = 0; a.smooth = True
            for l in a.loops: l[uv].uv = (l.vert.co.x, l.vert.co.y)
    o = 0
    for P, q in C:
        n = len(P); compr = 0.
        for i in range(n):
            j = (i + 1) % n; a, b = o + i, o + j; L = (P[j] - P[i]).length; e = bm.edges.get((f[a], f[b])); horario = e.link_loops[0].vert is f[a]
            s = bm.faces.new((f[b], f[a], t[a], t[b]) if horario else (f[a], f[b], t[b], t[a])); s.material_index = 1; s.smooth = True
            for l in s.loops: l[uv].uv = (compr + (0. if l.vert in (f[a], t[a]) else L), 2. + (0. if l.vert in (t[a], t[b]) else prof))
            compr += L
        for i in range(n):
            a, b = o + i, o + (i + 1) % n
            for v, peso in zip((f, t), pesos): e = bm.edges.get((v[a], v[b])); e[peso] = 1.; e.smooth = False
            if q[i]: bm.edges.get((f[a], t[a])).smooth = False
        o += n
    bm.normal_update(); internas = [e for e in bm.edges if len(e.link_faces) == 2 and all(q.material_index == 0 for q in e.link_faces)]
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.5), use_dissolve_boundaries=False, verts=[], edges=internas, delimit=set())
    bm.normal_update(); me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.validate(); return me


def curva(nome, contornos, prof, chanfro, escala=1.):
    """curva Bezier editavel equivalente (quadratica -> cubica exata)"""
    cu = bpy.data.curves.new(nome, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.resolution_u = 24; cu.extrude = prof / 2 - chanfro; cu.bevel_depth = chanfro; cu.bevel_resolution = 1; cu.offset = -chanfro
    for c in contornos:
        N = []; at = None      # [ponto, alca esquerda, alca direita]
        for s in c:
            p = Vector(s[-1]) / 1000. * escala
            if s[0] == 'M': N.append([p, None, None]); at = p; continue
            if s[0] == 'L': h1, h2 = at + (p - at) / 3, p + (at - p) / 3
            else: q = Vector(s[1]) / 1000. * escala; h1, h2 = at + (q - at) * 2 / 3, p + (q - p) * 2 / 3
            N[-1][2] = h1; N.append([p, h2, None]); at = p
        if (N[-1][0] - N[0][0]).length < 1e-6: N[0][1] = N[-1][1]; N.pop()
        for k, (p, a, b) in enumerate(N):
            if a is None: N[k][1] = p + (N[k - 1][0] - p) / 3
            if b is None: N[k][2] = p + (N[(k + 1) % len(N)][0] - p) / 3
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(N) - 1); sp.use_cyclic_u = True
        for b, (p, l, r) in zip(sp.bezier_points, N): b.handle_left_type = b.handle_right_type = 'FREE'; b.co = (*p, 0); b.handle_left = (*l, 0); b.handle_right = (*r, 0)
    return cu


def colecao(nome, pai=None):
    c = bpy.data.collections.get(nome)
    if c is None: c = bpy.data.collections.new(nome); (pai or bpy.context.scene.collection).children.link(c)
    return c


def vazio(nome, pai=None, tam=.3):
    o = bpy.data.objects.new(nome, None); o.empty_display_size = tam; bpy.context.scene.collection.objects.link(o); o.parent = pai; return o


def chanfrar(ob, frente, tras):
    """dois modificadores Bevel, editaveis a qualquer momento. frente e tras: (largura, segmentos). Em VANGUARDA a quina da frente e um
    corte reto e a de tras e arredondada, como medido no original (docs)"""
    for nome, peso, (largura, segmentos) in (('Chanfro da frente', PESOS[0], frente), ('Chanfro de tras', PESOS[1], tras)):
        m = ob.modifiers.new(nome, 'BEVEL'); m.width = largura; m.segments = segmentos; m.limit_method = 'WEIGHT'; m.edge_weight = peso; m.profile = .5; m.harden_normals = True; m.material = 2; m.use_clamp_overlap = False; m.miter_outer = m.miter_inner = 'MITER_SHARP'; m.offset_type = 'OFFSET'; m.loop_slide = False


def criar(logo_json=None, grau=.6):
    """monta as 17 letras a partir de dados/logo.json; devolve (LOGO, dict nome -> objeto)"""
    J = json.load(open(logo_json or os.path.join(RAIZ, 'dados', 'logo.json'), encoding='utf-8')); K = json.load(open(os.path.join(RAIZ, 'dados', 'contornos.json'), encoding='utf-8')); logo = vazio('LOGO'); logo.rotation_euler = (math.pi / 2, 0, 0); obj = {}; cf = colecao('CURVAS_FONTE (origem editavel)'); feitas = {}
    for grupo in ('VANGUARDA', 'ESPECIAL'):
        if grupo not in J: continue
        g = J[grupo]; col = colecao('LETRAS_' + grupo)
        for L in g['letras']:
            pe = L.get('peso', g['peso']); ct = K[pe]['letras'][L['letra']]['contornos']; e = L.get('escala', g['escala']); pr = L.get('profundidade', g['profundidade']); ch = L.get('chanfro', g['chanfro']); cv = ch * g.get('chanfro_verso', 1.); me = malha(L['nome'], ct, pr, grau, e, ch); ob = bpy.data.objects.new(L['nome'], me); (colecao('ULTIMO_A_OURO') if L['nome'] == 'ESPECIAL_A' else col).objects.link(ob); ob.parent = logo; ob.location = (L['x'], L['y'], L.get('z', g['z'])); ob['letra'] = L['letra']; ob['peso'] = pe; chanfrar(ob, (ch, 1), (cv, g.get('chanfro_verso_segmentos', 1))); ob['profundidade'] = pr; ob['chanfro_frente'] = ch; ob['chanfro_verso'] = cv
            for _ in range(3): me.materials.append(bpy.data.materials.get('_vazio') or bpy.data.materials.new('_vazio'))
            obj[L['nome']] = ob; ck = (pe, L['letra'])
            if ck not in feitas:
                oc = bpy.data.objects.new('CURVA_%s_%s' % ck, curva('CURVA_%s_%s' % ck, ct, pr, ch, e)); cf.objects.link(oc); oc.location = (len(feitas) * .8 - 4, 0, -3); oc.rotation_euler = (math.pi / 2, 0, 0); feitas[ck] = oc
    cf.hide_render = True; lc = bpy.context.view_layer.layer_collection.children.get(cf.name)
    if lc: lc.exclude = True
    return logo, obj
