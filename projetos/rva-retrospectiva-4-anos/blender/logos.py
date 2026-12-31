"""Biblioteca de logos da RVA em geometria 3D real (Blender Python API).

Todas as funções devolvem um Empty "pai" com as peças como filhas, para animar em conjunto.
Escala comum: cada logo tem cerca de 2 unidades de altura, de frente para -Y.
"""
import json, math, pathlib
import bpy

AQUI = pathlib.Path(__file__).resolve().parent
FAIXAS = ['7413FF', '518FFE', '33D4F1', '00F2A0', '7BFC2D', 'FEE912', 'FFA101', 'FF5301', 'FF0016', 'FD007D']
FAIXAS_2 = [('F9002F', .125), ('FA7A17', .315), ('FCE22A', .465), ('2FAF4E', .645), ('2C62FB', .83), ('7716A8', 1.0)]

# Logo principal, vetorizado do arquivo original (espaço de 1600 px)
R_FORA = [[99,364,0],[99,1193,0],[301,1193,0],[303,934,0],[467,1194,0],[696,1194,0],[514,912,0],[573,878,1],[623,834,1],[656,792,1],[680,737,1],[692,671,1],[692,602,1],[676,536,1],[648,485,1],[607,440,1],[568,411,1],[521,387,1],[468,371,1],[415,364,0]]
R_FURO = [[303,548,0],[387,548,0],[418,552,1],[449,565,1],[472,585,1],[487,612,1],[492,648,1],[483,695,1],[460,724,1],[435,739,1],[407,747,0],[301,747,0]]
A_FORA = [[1210,416,0],[1477,416,0],[1477,1192,0],[1277,1192,0],[1275,1084,0],[1034,1084,0],[971,1192,0],[757,1192,0],[1194,475,0]]
A_FURO = [[1275,692,0],[1277,937,0],[1125,937,0]]
# V: as bordas seguem a barriga do R e a diagonal do A, com folga de 16 px
V_FORA = [[575,386],[1172,386],[1180,392],[1183,404],[1178,428],[722,1172],[712,1186],[702,1180],[536,919],[600,880],[648,830],[683,775],[704,720],[715,660],[714,600],[703,545],[680,487],[640,434],[605,404]]


def cor(h, a=1.0):
    """Hex sRGB -> linear RGBA."""
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v) + (a,)


def material(nome, base, metal=0.0, rugoso=.35, verniz=0.0, emite=0.0, trans=0.0):
    m = bpy.data.materials.new(nome)
    if not m.node_tree:
        m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = cor(base) if isinstance(base, str) else base
    b.inputs['Base Color'].default_value = c
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rugoso
    b.inputs['Coat Weight'].default_value = verniz
    b.inputs['Coat Roughness'].default_value = .06
    b.inputs['Transmission Weight'].default_value = trans
    if emite:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = emite
    return m


def gradiente(m, paradas, eixo='Z', de=-1.0, ate=1.0, constante=False):
    """Pinta o Base Color por posição do objeto (coordenadas do próprio objeto)."""
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc, sx = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ')
    mr, cr = nt.nodes.new('ShaderNodeMapRange'), nt.nodes.new('ShaderNodeValToRGB')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = de, ate
    cr.color_ramp.interpolation = 'CONSTANT' if constante else 'EASE'
    el = cr.color_ramp.elements
    while len(el) < len(paradas):
        el.new(.5)
    for e, (p, h) in zip(el, paradas):
        e.position, e.color = p, cor(h)
    nt.links.new(tc.outputs['Object'], sx.inputs[0])
    nt.links.new(sx.outputs[eixo], mr.inputs['Value'])
    nt.links.new(mr.outputs[0], cr.inputs[0])
    nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    return m


def pai(nome):
    o = bpy.data.objects.new(nome, None)
    bpy.context.scene.collection.objects.link(o)
    return o


def chapa(nome, contornos, prof, bisel, mat, dono, segmentos=4):
    """Extrusão com bisel de um ou mais contornos [(x, y[, curva])]; o segundo em diante são furos."""
    cu = bpy.data.curves.new(nome, 'CURVE')
    cu.dimensions, cu.fill_mode = '2D', 'BOTH'
    cu.extrude, cu.bevel_depth, cu.offset = max(prof / 2 - bisel, 0), bisel, -bisel
    cu.bevel_resolution, cu.resolution_u = segmentos, 10
    for pts in contornos:
        sp = cu.splines.new('BEZIER')
        sp.bezier_points.add(len(pts) - 1)
        for bp, p in zip(sp.bezier_points, pts):
            bp.co = (p[0], p[1], 0)
            t = 'AUTO' if len(p) > 2 and p[2] else 'VECTOR'
            bp.handle_left_type = bp.handle_right_type = t
        sp.use_cyclic_u = True
    cu.materials.append(mat)
    o = bpy.data.objects.new(nome, cu)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler.x = math.pi / 2
    o.parent = dono
    return o


def _px(pts, cx=788.0, cy=779.0, s=2 / 830):
    return [[(p[0] - cx) * s, -(p[1] - cy) * s] + list(p[2:]) for p in pts]


def _cantos(pts, bisel, folga=1.15):
    """Tira os pontos da curva colados aos cantos vivos: segmento menor que o bisel faz a borda dobrar sobre si mesma."""
    n, tira = len(pts), set()
    lado = lambda i, j: (pts[j % n][0] - pts[i % n][0], pts[j % n][1] - pts[i % n][1])
    def giro(i):
        a, b = lado(i - 1, i), lado(i, i + 1)
        return abs(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]))
    vivos = {i for i in range(n) if giro(i) > .4}
    for i in vivos:
        alcance = folga * bisel * math.tan(giro(i) / 2)      # quanto o bisel anda ao longo de cada lado do canto
        for passo in (1, -1):
            j = i + passo
            while j % n not in vivos and math.hypot(*lado(i, j)) < alcance:
                tira.add(j % n)
                j += passo
    return [q for i, q in enumerate(pts) if i not in tira]


def _cortar(poly, y0, y1):
    """Fatia horizontal de um polígono côncavo (mantém y0 <= y <= y1)."""
    for lim, sinal in ((y0, 1), (y1, -1)):
        fora = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            fp, fq = sinal * (p[1] - lim), sinal * (q[1] - lim)
            if fp >= 0:
                fora.append(p)
            if (fp >= 0) != (fq >= 0):
                t = fp / (fp - fq)
                fora.append([p[0] + (q[0] - p[0]) * t, lim])
        poly = fora
    return poly


def rva(letras='FFFFFF', metal=0.0, prof=.34):
    """Logo principal: R e A brancos com o V arco-íris em dez faixas separadas."""
    p = pai('RVA')
    m = material('letras', letras, metal, .16 if metal else .28, .6)
    pecas = {'R': chapa('R', [_px(R_FORA), _px(R_FURO)], prof, .022, m, p),
             'A': chapa('A', [_px(A_FORA), _px(A_FURO)], prof, .022, m, p), 'faixas': []}
    y0, y1 = 386, 1190
    h = (y1 - y0) / 10
    for i, c in enumerate(FAIXAS):
        fatia = _cortar(V_FORA, y0 + i * h + 3, y0 + (i + 1) * h - 3)
        f = chapa(f'V{i}', [_px(fatia)], prof * .8, .014, material(f'faixa{i}', c, 0, .22, 1, .12), p)
        pecas['faixas'].append(f)
    return p, pecas


ARCOS = [('vermelho', -.05, .18, .47, .80, 74, 220, 'C8180A', 'FF6A1E'),
         ('azul', .25, -.18, .44, .77, -50, 95, '0A3FA8', '2A9BF0'),
         ('verde', -.15, -.18, .44, .83, 203, 330, '0E5A12', '35B52A')]


def arcos(prof=.3):
    """Os três arcos da RVA emissora."""
    p, pecas = pai('ARCOS'), []
    for nome, cx, cy, ri, re, a0, a1, c1, c2 in ARCOS:
        n = 40
        ang = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        pts = [[cx + re * math.cos(a), cy + re * math.sin(a)] for a in ang]
        pts += [[cx + ri * math.cos(a), cy + ri * math.sin(a)] for a in reversed(ang)]
        m = gradiente(material(nome, c1, 0, .24, 1), [(0, c1), (1, c2)], 'X', cx - re, cx + re)
        pecas.append(chapa(nome, [_cantos(pts, .07)], prof, .07, m, p, 6))
    return p, pecas


def dois(prof=.4):
    """O '2' arco-íris dos dois anos, entre os dois triângulos brancos."""
    p = pai('DOIS')
    c = json.loads((AQUI / 'contornos.json').read_text())['dois']
    base = 0.0
    paradas = []
    for h, fim in reversed(FAIXAS_2):   # a rampa cresce de baixo para cima
        paradas.append((base, h))
        ini = [x[1] for x in FAIXAS_2][[x[0] for x in FAIXAS_2].index(h) - 1] if h != FAIXAS_2[0][0] else 0
        base = 1 - ini
    m = gradiente(material('arcoiris2', 'FFFFFF', 0, .2, 1), paradas, 'Y', -1, 1, True)
    num = chapa('num2', [c], prof, .03, m, p)
    b = material('perola', 'E9ECF8', 0, .3, .8)
    tri = [[-2.62, 1.28], [-2.42, 1.28], [-.82, -1.42], [-.88, -1.58], [-2.62, -1.58]]
    esq = chapa('triE', [tri], prof, .09, b, p, 6)
    dire = chapa('triD', [[[-x, y] for x, y in reversed(tri)]], prof, .09, b, p, 6)
    return p, {'num': num, 'esq': esq, 'dir': dire}


def tres(camadas=5, passo=.19, prof=.05):
    """O '3' em camadas: cada cópia recuada fica mais azul, como na arte dos três anos."""
    p, pecas = pai('TRES'), []
    c = json.loads((AQUI / 'contornos.json').read_text())['tres']
    for i in range(camadas):
        nome = f'tres{i}'
        if i == 0:
            m = material(nome, 'E4EEFF', 0, .3, .5, .1)
        else:
            m = gradiente(material(nome, 'A9C6F2', 0, .3, .5), [(0, 'B9D0F5'), (.45, '6E9BE0'), (1, '0B4FBE')], 'X', -.75, .3)
        o = chapa(nome, [c], prof, .008, m, p, 2)
        o.location = (-i * passo, i * .16, -i * .006)
        pecas.append(o)
    return p, pecas


def _meio_plano(poly, a, b, c):
    fora = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= 0:
            fora.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            fora.append([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t])
    return fora


def _reta(p, q, lado):
    a, b = -(q[1] - p[1]), q[0] - p[0]
    c = -(a * p[0] + b * p[1])
    return (a, b, c) if a * lado[0] + b * lado[1] + c >= 0 else (-a, -b, -c)


def disco4(prof=.22):
    """Disco prateado em cinco peças; o vão entre elas desenha o '4'."""
    p, pecas = pai('DISCO4'), []
    circ = [[math.cos(i / 180 * math.tau), math.sin(i / 180 * math.tau)] for i in range(180)]
    d1 = _reta([.2175, .975], [-.9825, -.2375], [-1, 1])
    d2 = _reta([.4175, .9], [-.895, -.4], [.3, -.3])
    esq, dire, cima, baixo = (-1, 0, .4175), (1, 0, -.58), (0, 1, .4075), (0, -1, -.5125)
    m = material('aco', 'C9CED8', 1, .2)
    for i, planos in enumerate([[d1], [d2, esq, cima], [dire, cima], [esq, baixo], [dire, baixo]]):
        poly = circ
        for pl in planos:
            poly = _meio_plano(poly, *pl)
        cx, cy = sum(q[0] for q in poly) / len(poly), sum(q[1] for q in poly) / len(poly)
        o = chapa(f'disco{i}', [[[x - cx, y - cy] for x, y in _cantos(poly, .035)]], prof, .035, m, p, 5)
        o.location = (cx, 0, cy)
        pecas.append(o)
    return p, pecas


def digitos(prof=.42):
    """Algarismos 0-9 em Jost Black, cada um centrado na origem, altura 2."""
    p = pai('DIGITOS')
    f = bpy.data.fonts.load(str(AQUI.parent / 'fontes' / 'tipografia' / 'Jost-Black.ttf'))
    m = material('cromo_ano', 'DDE2EA', 1, .16)
    for i in range(10):
        cu = bpy.data.curves.new(f'd{i}', 'FONT')
        cu.body, cu.font, cu.align_x, cu.size = str(i), f, 'CENTER', 2.82
        cu.extrude, cu.bevel_depth, cu.offset, cu.bevel_resolution, cu.resolution_u = prof / 2 - .04, .04, -.02, 4, 14
        cu.materials.append(m)
        o = bpy.data.objects.new(f'd{i}', cu)
        bpy.context.scene.collection.objects.link(o)
        o.rotation_euler.x, o.location.z, o.parent = math.pi / 2, -1.0, p
    return p


def estudio(cena, fundo=(.012, .014, .03), forca=1.0):
    """Iluminação de estúdio: três softboxes e ambiente escuro, boa para cromados."""
    w = bpy.data.worlds.new('mundo')
    cena.world = w
    if not w.node_tree:
        w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*fundo, 1), 1
    for nome, pos, rot, tam, e, c in [('chave', (-3.5, -5, 4.5), (.85, 0, -.6), 4, 420, (1, .96, .9)),
                                      ('recorte', (4.5, 1.5, 3), (1.2, 0, 1.9), 3, 380, (.55, .72, 1)),
                                      ('frente', (2.5, -6.5, .5), (1.5, 0, .35), 3, 130, (1, 1, 1))]:
        l = bpy.data.lights.new(nome, 'AREA')
        l.energy, l.size, l.color = e * forca, tam, c
        o = bpy.data.objects.new(nome, l)
        o.location, o.rotation_euler = pos, rot
        cena.collection.objects.link(o)


def camera(cena, pos, alvo=(0, 0, 0), lente=50):
    from mathutils import Vector
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cena.collection.objects.link(c)
    c.data.lens, c.location = lente, pos
    c.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cena.camera = c
    return c


def cycles(cena, w, h, amostras, transparente=False):
    r = cena.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.film_transparent, r.use_persistent_data = transparente, True
    c = cena.cycles
    c.device, c.samples, c.use_denoising, c.max_bounces = 'CPU', amostras, True, 4
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA' if transparente else 'RGB'
