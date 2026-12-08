"""Funções básicas para montar as cenas do Casarão no Blender (módulo bpy), sem abrir o programa.

Tudo é procedural: nenhuma textura ou modelo baixado da internet.
Unidades em metros. Eixo X = leste, Y = norte, Z = para cima.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

FONTES = {
    'sans': '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',
    'sans_bold': '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf',
    'sans_black': '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
    'serif': '/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf',
}


def limpar():
    """Começa um arquivo vazio, sem o cubo, a câmera e a luz padrão."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def colecao(nome, pai=None):
    c = bpy.data.collections.get(nome)
    if c is None:
        c = bpy.data.collections.new(nome)
        (pai or bpy.context.scene.collection).children.link(c)
    return c


def obj(nome, dados, col, loc=(0, 0, 0), rot=(0, 0, 0), escala=(1, 1, 1)):
    o = bpy.data.objects.new(nome, dados)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.scale = escala
    return o


def suavizar(me, angulo=35):
    """Sombreamento suave só onde o ângulo entre faces é pequeno (Blender 4.1+)."""
    try:
        me.set_sharp_from_angle(angle=math.radians(angulo))
    except AttributeError:
        for p in me.polygons:
            p.use_smooth = True


def chanfro(o, largura=0.015, segmentos=2, angulo=40):
    """Quina levemente arredondada: pega luz como na vida real."""
    m = o.modifiers.new('Chanfro', 'BEVEL')
    m.width = largura
    m.segments = segmentos
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(angulo)
    m.harden_normals = False
    return m


class Malha:
    """Junta muitas peças (caixas, cilindros, faces) numa malha só, com vários materiais.

    Muito mais rápido do que criar um objeto por peça.
    """

    def __init__(self, nome):
        self.nome = nome
        self.bm = bmesh.new()
        self.mats = []
        self.uv = self.bm.loops.layers.uv.new('UVMap')

    def _idx(self, mat):
        if mat is None:
            return 0
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _uv_caixa(self, f):
        """UV por projeção na direção da normal (1 unidade = 1 metro)."""
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for lp in f.loops:
            co = lp.vert.co
            lp[self.uv].uv = (co[a], co[b])

    def faces(self, verts, faces, mat=None, matriz=None, suave=False):
        idx = self._idx(mat)
        vs = []
        for v in verts:
            co = Vector(v)
            if matriz is not None:
                co = matriz @ co
            vs.append(self.bm.verts.new(co))
        criadas = []
        for f in faces:
            try:
                nf = self.bm.faces.new([vs[i] for i in f])
            except ValueError:
                continue
            nf.material_index = idx
            nf.smooth = suave
            criadas.append(nf)
        self.bm.normal_update()
        for nf in criadas:
            self._uv_caixa(nf)
        return criadas

    def caixa(self, a, b, mat=None, matriz=None):
        """Caixa alinhada aos eixos entre os cantos a=(x0,y0,z0) e b=(x1,y1,z1)."""
        x0, y0, z0 = (min(a[i], b[i]) for i in range(3))
        x1, y1, z1 = (max(a[i], b[i]) for i in range(3))
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self.faces(v, f, mat, matriz)

    def caixa_c(self, centro, tamanho, mat=None, rot_z=0.0):
        """Caixa pelo centro e tamanho, com giro opcional em Z."""
        cx, cy, cz = centro
        sx, sy, sz = (t / 2 for t in tamanho)
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z')
        return self.caixa((-sx, -sy, -sz), (sx, sy, sz), mat, m)

    def cilindro(self, centro, raio, altura, mat=None, lados=24, raio_topo=None, tampa=True, suave=True,
                 eixo='Z', matriz=None):
        cx, cy, cz = centro
        rt = raio if raio_topo is None else raio_topo
        v = []
        for k in range(lados):
            t = 2 * math.pi * k / lados
            v.append((raio * math.cos(t), raio * math.sin(t), 0))
        for k in range(lados):
            t = 2 * math.pi * k / lados
            v.append((rt * math.cos(t), rt * math.sin(t), altura))
        f = [(k, (k + 1) % lados, lados + (k + 1) % lados, lados + k) for k in range(lados)]
        if tampa:
            f.append(tuple(reversed(range(lados))))
            f.append(tuple(range(lados, 2 * lados)))
        m = Matrix.Translation((cx, cy, cz))
        if eixo == 'X':
            m = m @ Matrix.Rotation(math.pi / 2, 4, 'Y')
        elif eixo == 'Y':
            m = m @ Matrix.Rotation(-math.pi / 2, 4, 'X')
        if matriz is not None:
            m = matriz @ m
        criadas = self.faces(v, f, mat, m, suave=False)
        if suave:
            for nf in criadas[:lados]:
                nf.smooth = True
        return criadas

    def esfera(self, centro, raio, mat=None, seg=24, aneis=12, escala=(1, 1, 1), suave=True):
        v = [(0, 0, -1)]
        for i in range(1, aneis):
            phi = -math.pi / 2 + math.pi * i / aneis
            for k in range(seg):
                t = 2 * math.pi * k / seg
                v.append((math.cos(phi) * math.cos(t), math.cos(phi) * math.sin(t), math.sin(phi)))
        v.append((0, 0, 1))
        f = []
        for k in range(seg):
            f.append((0, 1 + (k + 1) % seg, 1 + k))
        for i in range(aneis - 2):
            b = 1 + i * seg
            for k in range(seg):
                f.append((b + k, b + (k + 1) % seg, b + seg + (k + 1) % seg, b + seg + k))
        topo = len(v) - 1
        b = 1 + (aneis - 2) * seg
        for k in range(seg):
            f.append((b + k, b + (k + 1) % seg, topo))
        m = Matrix.Translation(centro) @ Matrix.Diagonal((raio * escala[0], raio * escala[1], raio * escala[2], 1))
        return self.faces(v, f, mat, m, suave=suave)

    def poligono_extrudado(self, pontos, z0, z1, mat=None, matriz=None, tampas=True):
        """Prisma a partir de um polígono 2D (lista de (x, y)) no sentido anti-horário."""
        n = len(pontos)
        v = [(x, y, z0) for x, y in pontos] + [(x, y, z1) for x, y in pontos]
        f = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        if tampas:
            f.append(tuple(reversed(range(n))))
            f.append(tuple(range(n, 2 * n)))
        return self.faces(v, f, mat, matriz)

    def placa(self, centro, largura, altura, normal='-Y', mat=None):
        """Retângulo vertical fino (uma face), virado para a direção dada."""
        cx, cy, cz = centro
        w, h = largura / 2, altura / 2
        if normal in ('-Y', '+Y'):
            v = [(cx - w, cy, cz - h), (cx + w, cy, cz - h), (cx + w, cy, cz + h), (cx - w, cy, cz + h)]
            f = [(0, 1, 2, 3)] if normal == '-Y' else [(3, 2, 1, 0)]
        else:
            v = [(cx, cy - w, cz - h), (cx, cy + w, cz - h), (cx, cy + w, cz + h), (cx, cy - w, cz + h)]
            f = [(0, 1, 2, 3)] if normal == '+X' else [(3, 2, 1, 0)]
        return self.faces(v, f, mat)

    def criar(self, col, chanfrar=0.0, suave_ang=None):
        me = bpy.data.meshes.new(self.nome)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        if suave_ang:
            suavizar(me, suave_ang)
        o = obj(self.nome, me, col)
        if chanfrar:
            chanfro(o, chanfrar)
        return o


def texto(nome, conteudo, col, fonte='sans_bold', tamanho=1.0, extrusao=0.05, mat=None,
          loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), alinhar='CENTER', espaco=1.0, chanfro_t=0.0):
    """Letreiro 3D (letras com volume)."""
    cu = bpy.data.curves.new(nome, 'FONT')
    cu.body = conteudo
    try:
        cu.font = bpy.data.fonts.load(FONTES.get(fonte, fonte), check_existing=True)
    except Exception:
        pass
    cu.size = tamanho
    cu.extrude = extrusao
    cu.bevel_depth = chanfro_t
    cu.align_x = alinhar
    cu.align_y = 'BOTTOM_BASELINE'
    cu.space_character = espaco
    cu.resolution_u = 6
    o = obj(nome, cu, col, loc, rot)
    if mat:
        cu.materials.append(mat)
    return o


def instancia_colecao(nome, col_fonte, col_destino, loc, rot_z=0.0, escala=1.0):
    e = bpy.data.objects.new(nome, None)
    e.instance_type = 'COLLECTION'
    e.instance_collection = col_fonte
    e.location = loc
    e.rotation_euler = (0, 0, rot_z)
    e.scale = (escala, escala, escala)
    col_destino.objects.link(e)
    return e


def colecao_modelo(nome):
    """Coleção que não aparece na cena: guarda modelos (palmeira, carro...) para instanciar."""
    c = bpy.data.collections.get(nome)
    if c is None:
        c = bpy.data.collections.new(nome)
    return c


def luz_area(nome, col, loc, tamanho, energia, cor=(1, 0.85, 0.65), rot=(0, 0, 0), forma='RECTANGLE',
             tamanho_y=None, visivel_camera=False):
    lu = bpy.data.lights.new(nome, 'AREA')
    lu.energy = energia
    lu.color = cor
    lu.shape = forma
    lu.size = tamanho
    if tamanho_y is not None:
        lu.size_y = tamanho_y
    o = obj(nome, lu, col, loc, rot)
    o.visible_camera = visivel_camera
    return o


def luz_ponto(nome, col, loc, energia, cor=(1, 0.8, 0.55), raio=0.05):
    lu = bpy.data.lights.new(nome, 'POINT')
    lu.energy = energia
    lu.color = cor
    lu.shadow_soft_size = raio
    return obj(nome, lu, col, loc)


def luz_spot(nome, col, loc, alvo, energia, angulo=40, cor=(1, 0.85, 0.65), raio=0.05, suave=0.3):
    lu = bpy.data.lights.new(nome, 'SPOT')
    lu.energy = energia
    lu.color = cor
    lu.spot_size = math.radians(angulo)
    lu.spot_blend = suave
    lu.shadow_soft_size = raio
    o = obj(nome, lu, col, loc)
    d = Vector(alvo) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o


def olhar_para(o, alvo, rolagem=0.0):
    d = Vector(alvo) - o.location
    q = d.to_track_quat('-Z', 'Y')
    o.rotation_euler = q.to_euler()
    if rolagem:
        o.rotation_euler.rotate_axis('Z', rolagem)


def camera(nome, col, loc, alvo, lente=24, sensor=36):
    ca = bpy.data.cameras.new(nome)
    ca.lens = lente
    ca.sensor_width = sensor
    ca.clip_start = 0.05
    ca.clip_end = 6000
    o = obj(nome, ca, col, loc)
    olhar_para(o, alvo)
    return o


def semente(s):
    random.seed(s)
