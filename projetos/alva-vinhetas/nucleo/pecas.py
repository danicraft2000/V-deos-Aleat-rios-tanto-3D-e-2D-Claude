"""Peças que se repetem nas vinhetas: a centelha, o título-escultura, malhas geradas e instâncias em massa."""
import json
import math
import os

import bpy                          # precisa vir antes do bmesh
import bmesh
import numpy as np
from mathutils import Matrix, Vector

from . import materiais as mt
from .base import (AMBAR, CORAL, LUZ_AMBAR, MARFIM, NOITE, PETROLEO, RAIZ, caminho, cor, freia, gravar, limita, mix, passo,
                   suave, vmix)
from .letras import Fonte, texto3d

# ------------------------------------------------------------------ marca
with open(os.path.join(RAIZ, 'marca.json'), encoding='utf-8') as _f:
    MARCA = json.load(_f)


def _fonte(chave):
    arq = os.path.join(os.environ.get('ALVA_FONTES', os.path.join(RAIZ, 'fontes')), MARCA[chave])
    if not os.path.exists(arq):
        raise SystemExit(f'Falta a fonte {arq}. Copie os seus arquivos .ttf para a pasta "fontes" (veja o README).')
    return Fonte(arq)


FB, FD = _fonte('fonte_marca'), _fonte('fonte_programa')
NOME = MARCA['nome']


# ------------------------------------------------------------------ malhas
def suavizar(o, graus=40, pesos=True):
    me = o.data
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if graus < 180:
        me.set_sharp_from_angle(angle=math.radians(graus))
    if pesos:
        m = o.modifiers.new('normais', 'WEIGHTED_NORMAL')
        m.keep_sharp, m.weight = True, 80
    return o


def caixa(cena, tam, mat, chanfro=.02, seg=3, pos=(0, 0, 0), nome='caixa', base=True):
    """Caixa com quinas chanfradas. base=True deixa a origem no centro da face de baixo."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*tam, 1)), verts=bm.verts)
    if chanfro:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=chanfro, segments=seg, profile=.5, affect='EDGES')
    if base:
        bmesh.ops.translate(bm, vec=(0, 0, tam[2] / 2), verts=bm.verts)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    o = cena.ligar(me, nome)
    if mat:
        me.materials.append(mat)
    o.location = pos
    return suavizar(o)


def esfera(cena, raio, mat, pos=(0, 0, 0), seg=48, nome='esfera'):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=raio)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    o = cena.ligar(me, nome)
    if mat:
        me.materials.append(mat)
    o.location = pos
    return suavizar(o, 180, False)


def torno(cena, perfil, mat, passos=96, pos=(0, 0, 0), nome='torno', graus=35, suaviza=6):
    """Peça de torno: gira um perfil [(raio, z), ...] em volta do eixo Z. suaviza arredonda o perfil."""
    p = np.array(perfil, float)
    if suaviza:
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        u = np.linspace(0, d[-1], len(p) * suaviza)
        p = np.c_[np.interp(u, d, p[:, 0]), np.interp(u, d, p[:, 1])]
        for _ in range(2):
            p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    ang = np.linspace(0, 2 * np.pi, passos, endpoint=False)
    m = len(p)
    v = np.stack([p[:, 0][None] * np.cos(ang)[:, None], p[:, 0][None] * np.sin(ang)[:, None],
                  np.repeat(p[:, 1][None], passos, 0)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(passos), np.arange(m - 1), indexing='ij')
    i2 = (i + 1) % passos
    f = np.stack([i * m + j, i2 * m + j, i2 * m + j + 1, i * m + j + 1], -1).reshape(-1, 4)
    o = malha(cena, v, f, mat, nome)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.location = pos
    return suavizar(o, graus)


def malha(cena, verts, faces4, mat=None, nome='malha', liga=True):
    """Malha de quadriláteros a partir de matrizes numpy (rápido, aguenta milhões de faces)."""
    me = bpy.data.meshes.new(nome)
    v, f = np.asarray(verts, np.float32), np.asarray(faces4, np.int32)
    k = f.shape[1]
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    if mat:
        me.materials.append(mat)
    if not liga:
        return me
    return cena.ligar(me, nome)


def grade(cena, x, y, z, mat=None, nome='grade', liso=True):
    """Superfície z(x, y) em grade regular. x, y: vetores; z: matriz (len(y), len(x))."""
    X, Y = np.meshgrid(x, y)
    v = np.stack([X, Y, z], -1).reshape(-1, 3)
    nx, ny = len(x), len(y)
    a = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    f = np.stack([a, a + 1, a + nx + 1, a + nx], -1)
    o = malha(cena, v, f, mat, nome)
    if liso:
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o


def plano(cena, lado, mat, z=0.0, nome='chao', centro=(0, 0)):
    h = lado / 2
    cx, cy = centro
    return malha(cena, [(cx - h, cy - h, z), (cx + h, cy - h, z), (cx + h, cy + h, z), (cx - h, cy + h, z)], [(0, 1, 2, 3)], mat, nome)


def placa(cena, larg, alt, mat, pos=(0, 0, 0), rot=(0, 0, 0), nome='placa', liga=True):
    """Retângulo em pé virado para -Y, com UV de 0 a 1."""
    a, b = larg / 2, alt / 2
    o = malha(cena, [(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b)], [(0, 1, 2, 3)], mat, nome)
    uv = o.data.uv_layers.new(name='UV')
    uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    o.location, o.rotation_euler = pos, rot
    return o


def tubo(cena, pontos, raio, mat, fechado=False, lados=3, nome='tubo', suave_=True, raios=None):
    cu = bpy.data.curves.new(nome, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', raio, lados, True
    sp = cu.splines.new('POLY')
    sp.points.add(len(pontos) - 1)
    for i, (p, q) in enumerate(zip(sp.points, pontos)):
        p.co = (*q, 1)
        if raios is not None:
            p.radius = raios[i]
    sp.use_cyclic_u, sp.use_smooth = fechado, suave_
    if mat:
        cu.materials.append(mat)
    return cena.ligar(cu, nome)


def folha(c, mat, larg, dobra, curva, n=5, m=1, gomos=0.0):
    """Folha de comprimento 1 ao longo de Y, com nervura dobrada e ponta caída. O UV tem (lado de -1 a 1, comprimento).
    n, m: divisões no comprimento e em cada metade. gomos: altura das bolhas entre as nervuras (manjericão)."""
    vs, fs, uv = [], [], []
    k = 2 * m + 1
    for i in range(n + 1):
        u = i / n
        w = larg * math.sin(math.pi * (u * .92 + .04) ** .8) ** .8 * (1 if i < n else 0)
        for j in range(-m, m + 1):
            s = j / m
            b = gomos * abs(math.sin(math.pi * (u * 6 - abs(s) * 1.6))) * math.sin(math.pi * min(1, abs(s) * 1.02)) * math.sin(math.pi * u)
            vs.append((s * w, u, curva * u * u + dobra * w * abs(s) ** (1.6 if m > 1 else 1) + b))
            uv.append((s, u))
    for i in range(n):
        fs += [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for j in range(k - 1)]
    o = malha(c, vs, fs, mat, 'folha')
    o.data.polygons.foreach_set('use_smooth', [True] * len(fs))
    o.data.uv_layers.new(name='UV').data.foreach_set('uv', [x for f in fs for q in f for x in uv[q]])
    return o


def juntar(cena, objs, nome='junto'):
    """Une objetos (já com transformação) em uma malha só, para servir de protótipo de instância."""
    bm = bmesh.new()
    dg = bpy.context.evaluated_depsgraph_get()
    mats = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        troca = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            troca.append(mats.index(m))
        n0 = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for fc in bm.faces[n0:]:
            fc.material_index = troca[fc.material_index] if troca else 0
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for o in objs:
        bpy.data.objects.remove(o)
    return cena.ligar(me, nome)


# ------------------------------------------------------------------ instâncias em massa (Geometry Nodes)
class Instancias:
    """Milhares de cópias leves. pos (N,3), rot (N,3) em radianos, esc (N,) ou (N,3), idx (N,), extras: dict nome->(N,)."""

    def __init__(self, cena, prototipos, pos, rot=None, esc=None, idx=None, extras=None, nome='instancias'):
        n = len(pos)
        self.n = n
        col = bpy.data.collections.new(nome + '_prot')
        cena.sc.collection.children.link(col)
        for i, p in enumerate(prototipos):
            p.name = f'p{i:02d}_{nome}'            # o índice segue a ordem alfabética
            for c in list(p.users_collection):
                c.objects.unlink(p)
            col.objects.link(p)
            p.location = (0, 0, -900)              # guardados longe da câmera
        me = bpy.data.meshes.new(nome)
        me.vertices.add(n)
        self.me = me
        for a, t in (('rot', 'FLOAT_VECTOR'), ('esc', 'FLOAT_VECTOR'), ('idx', 'INT'), *[(k, 'FLOAT') for k in (extras or {})]):
            me.attributes.new(a, t, 'POINT')
        self.poe(pos, rot if rot is not None else np.zeros((n, 3)), esc if esc is not None else np.ones(n), **(extras or {}))
        me.attributes['idx'].data.foreach_set('value', np.zeros(n, np.int32) if idx is None else np.asarray(idx, np.int32))
        self.obj = cena.ligar(me, nome)
        g = bpy.data.node_groups.new(nome, 'GeometryNodeTree')
        g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
        g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        N = g.nodes.new
        ent, sai = N('NodeGroupInput'), N('NodeGroupOutput')
        ci = N('GeometryNodeCollectionInfo')
        ci.inputs['Collection'].default_value = col
        ci.inputs['Separate Children'].default_value = True
        ci.inputs['Reset Children'].default_value = True
        ip = N('GeometryNodeInstanceOnPoints')
        ip.inputs['Pick Instance'].default_value = True

        def atr(nome_, tipo):
            a = N('GeometryNodeInputNamedAttribute')
            a.data_type = tipo
            a.inputs['Name'].default_value = nome_
            return next(s for s in a.outputs if s.enabled and s.name == 'Attribute')
        er = N('FunctionNodeEulerToRotation')
        L = g.links.new
        L(ent.outputs[0], ip.inputs['Points'])
        L(ci.outputs[0], ip.inputs['Instance'])
        L(atr('idx', 'INT'), ip.inputs['Instance Index'])
        L(atr('rot', 'FLOAT_VECTOR'), er.inputs[0])
        L(er.outputs[0], ip.inputs['Rotation'])
        L(atr('esc', 'FLOAT_VECTOR'), ip.inputs['Scale'])
        L(ip.outputs[0], sai.inputs[0])
        self.obj.modifiers.new('inst', 'NODES').node_group = g

    def poe(self, pos=None, rot=None, esc=None, **extras):
        """Atualiza as cópias (pode ser chamado a cada quadro)."""
        me = self.me
        if pos is not None:
            me.vertices.foreach_set('co', np.asarray(pos, np.float32).ravel())
        if rot is not None:
            me.attributes['rot'].data.foreach_set('vector', np.asarray(rot, np.float32).ravel())
        if esc is not None:
            e = np.asarray(esc, np.float32)
            if e.ndim == 1:
                e = np.repeat(e[:, None], 3, 1)
            me.attributes['esc'].data.foreach_set('vector', e.ravel())
        for k, v in extras.items():
            me.attributes[k].data.foreach_set('value', np.asarray(v, np.float32))
        me.update()
        me.update_tag()


# ------------------------------------------------------------------ água no ar
def _agua_no_ar(cor_, reflexo):
    """Gota em movimento: um risco meio transparente, tanto mais ralo quanto mais longo, aceso pela luz que vem de trás."""
    m = bpy.data.materials.new('respingo')
    n = mt.Nos(m.node_tree)
    m.node_tree.nodes.clear()
    gota = n('MixShader', Fac=reflexo)
    n.liga(n('BsdfGlass', Roughness=0.0, IOR=1.33), gota.inputs[1])
    n.liga(n('Emission', Color=(*cor_, 1), Strength=n.atributo('luz')), gota.inputs[2])
    mx = n('MixShader', Fac=n.atributo('opaco'))
    n.liga(n('BsdfTransparent'), mx.inputs[1])
    n.liga(gota, mx.inputs[2])
    n.liga(mx, n('OutputMaterial').inputs[0])
    return m


def respingo(cena, centro, quando, coroa, coluna=(0, (0, 0), (0, 0)), n=9500, raio=(.19, .11), gota=1.0, deriva=0.0, cor_=(1, .66, .42), luz=.70, reflexo=.55):
    """Água que salta: sobe em fios que se rompem em gotas, finas na base e maiores na ponta.

    coroa (abre para os lados) e coluna (sobe reta): (quantos fios, velocidade para os lados, velocidade para cima)."""
    rg = cena.rng
    junta = lambda k: np.concatenate([rg.uniform(*coluna[k], coluna[0]), rg.uniform(*coroa[k], coroa[0])])
    f = coluna[0] + coroa[0]
    fa, fl, fz = rg.uniform(0, 2 * np.pi, f), junta(1), junta(2)
    i = rg.integers(0, f, n)
    s = rg.beta(2.0, 1.25, n)                                       # lugar no fio: 0 na base, 1 na ponta
    s[:3 * f], i[:3 * f] = rg.uniform(.93, 1.0, 3 * f), np.tile(np.arange(f), 3)
    an = fa[i] + rg.normal(0, .08, n)
    lado = fl[i] * s + np.abs(rg.normal(0, .06, n))
    vz = fz[i] * (.22 + .78 * s) + rg.normal(0, .12, n) * fz.mean() / 2.9
    tam = np.minimum((rg.exponential(.0012, n) + .0007) * (.7 + .9 * s ** 3), .007)
    tam[:3 * f] = rg.uniform(.003, .0085, 3 * f)
    tam *= gota
    t0 = quando + (1 - s) * .08 + rg.uniform(0, .03, n)
    arr = np.clip(.0022 / tam, .10, 2.6)                            # o ar segura a gota miúda, a grande segue
    vx, vy = np.cos(an) * lado + deriva * s, np.sin(an) * lado
    r0 = np.where(i < coluna[0], raio[1], raio[0])
    ins = Instancias(cena, [esfera(cena, 1, _agua_no_ar(cor_, reflexo), seg=10, nome='gota')], np.zeros((n, 3)), extras=dict(opaco=np.ones(n), luz=luz * rg.lognormal(0, .95, n) * np.clip(.004 / tam, .35, 1.3)), nome='respingo')
    ins.obj.visible_shadow = False

    def salta(t):
        u = np.clip(t - t0, 0, None)
        e = np.exp(-arr * u)
        anda = (1 - e) / arr
        z = .02 + vz * anda - 8.8 * (u - anda) / arr
        w, hx, hy = vz * e - 8.8 * anda, vx * e, vy * e
        risco = np.sqrt(hx ** 2 + hy ** 2 + w ** 2) / 96            # meio caminho andado com o obturador aberto
        rot = np.stack([np.arccos(np.clip(w / (96 * risco + 1e-6), -1, 1)), np.zeros(n), np.arctan2(hx, -hy)], -1)
        x, y = centro[0] + np.cos(an) * r0 + vx * anda, centro[1] + np.sin(an) * r0 + vy * anda
        ins.poe(np.stack([x, y, np.where((t > t0) & (z > -.05), z, -5)], -1), rot, np.stack([tam, tam, tam + risco], -1), opaco=tam / (tam + .55 * risco))
    cena.por_quadro.append(salta)
    return ins


# ------------------------------------------------------------------ a centelha
def _casca():
    """Vidro soprado bem fino: não desvia a imagem do núcleo, só acrescenta os reflexos do ambiente."""
    m = bpy.data.materials.new('casca')
    n = mt.Nos(m.node_tree)
    m.node_tree.nodes.clear()
    mx = n('MixShader', Fac=n.conta('MULTIPLY', n('Fresnel', IOR=1.35).outputs[0], .55))
    n.liga(n('BsdfTransparent', Color=(1, .99, .97, 1)), mx.inputs[1])
    n.liga(n('BsdfGlossy', Roughness=.02), mx.inputs[2])
    n.liga(mx, n('OutputMaterial').inputs[0])
    return m


class Centelha:
    """A luz da marca: um núcleo incandescente dentro de uma casca de vidro, que ilumina a cena de verdade."""

    def __init__(self, cena, raio=.185, energia=55, cor_=LUZ_AMBAR, casca=True, brilho=2.9):
        self.cena, self.raio, self.energia, self.forca = cena, raio, energia, brilho
        self.raiz = cena.vazio('centelha')
        self.luz = cena.ponto((0, 0, 0), energia, raio * .8, cor_, 'luz_centelha')
        self.luz.parent = self.raiz
        m = bpy.data.materials.new('nucleo')
        n = mt.Nos(m.node_tree)
        m.node_tree.nodes.clear()
        g = n('NewGeometry')
        frente = n.vconta('DOT_PRODUCT', g.outputs['Normal'], g.outputs['Incoming'])     # 1 no centro do disco, 0 na borda
        r_, g_, b_ = cor_
        c = n.rampa(frente, [(0, (r_ * .42, g_ * .17, b_ * .05)), (.28, (r_ * .86, g_ * .44, b_ * .20)), (.60, (r_, g_ * .86, b_ * .70)), (1, (1, .5 + g_ * .58, .42 + b_ * .58))])
        self.no = n('Emission', Color=c, Strength=brilho)
        n.liga(self.no, n('OutputMaterial').inputs[0])
        self.nucleo = esfera(cena, raio * (.955 if casca else 1), m, nome='nucleo')
        pecas = [self.nucleo]
        if casca:
            pecas.append(esfera(cena, raio, _casca(), nome='casca'))
        for o in pecas:
            o.parent = self.raiz
            o.visible_shadow = o.visible_diffuse = False
        cena.centelha = self

    def animar(self, fn):
        """fn(t) -> (x, y, z)."""
        self.cena.animar(self.raiz, lambda t: dict(loc=fn(t)))
        return self

    def intensidade(self, fn):
        """fn(t) -> multiplicador da luz (1 = normal)."""
        self.cena.animar_valor(self.luz.data, 'energy', lambda t: max(0, fn(t)) * self.energia)
        self.cena.animar_valor(self.no.id_data, f'nodes["{self.no.name}"].inputs[1].default_value', lambda t: max(0, fn(t)) * self.forca)
        return self


# ------------------------------------------------------------------ título
class Titulo:
    """Escultura da marca: ALVA em pé sobre uma base com o nome do programa em relevo.

    .pouso(raio) devolve o ponto do vale do V onde a centelha descansa (no mundo).
    """

    def __init__(self, cena, programa, mat, mat_base=None, mat_prog=None, prof=.34, chanfro=.022, alt_base=.40,
                 alt_prog=.215, escala=1.0, pos=(0, 0, 0), giro=0.0, espaco_prog=None, base=True, aba=.14):
        self.cena = cena
        self.raiz = cena.vazio('titulo')
        self.alt_base = alt_base if (programa and base) else 0
        r, self.letras, self.largura = texto3d(cena, FB, NOME, mat, 1.0, prof, chanfro)
        r.parent, r.location = self.raiz, (0, 0, self.alt_base)
        self.grupo_marca, self.prog, self.base = r, [], None
        L = self.largura + aba
        if self.alt_base:
            self.base = caixa(cena, (L, prof + aba, self.alt_base - .012), mat_base or mat, .018, 3, nome='base')
            self.base.parent = self.raiz
            alvo = self.largura * {3: .40, 4: .52, 5: .66, 6: .78, 7: .86}.get(len(programa), .93)
            rp, self.prog, _ = texto3d(cena, FD, programa, mat_prog or mat, alt_prog, .05, .008,
                                       largura=alvo if espaco_prog is None else None, espaco=espaco_prog or 0, seg=2)
            tem_acento = any(c in 'ÃÁÂÉÊÍÓÔÕÚ' for c in programa)
            rp.parent = self.raiz
            rp.location = (0, -(prof + aba) / 2 - .012, (self.alt_base - alt_prog) / 2 - (.028 if tem_acento else 0) - ('Ç' in programa) * -.01)
            self.grupo_prog = rp
        self.raiz.scale = (escala,) * 3
        self.raiz.location, self.raiz.rotation_euler = pos, (0, 0, math.radians(giro))
        self.escala = escala
        xs, l = FB.dispor(NOME)
        self._v = NOME.index('V')
        self._xv = xs[self._v] - l / 2
        bpy.context.view_layer.update()

    def pouso(self, r, y=0.0):
        q = FB.vale_do_v(r / self.escala)
        return self.raiz.matrix_world @ Vector((self._xv + q.x, y, self.alt_base + q.y))

    def ponto(self, x=0, y=0, z=0):
        return self.raiz.matrix_world @ Vector((x, y, z))


def voo(pontos, chegada, t_pouso, salto=.55, dur_quique=.55, altura=.30):
    """Trajeto da centelha: passa pelos pontos, cai no vale do V e dá um pequeno quique ao encaixar."""
    fim = Vector(chegada)
    alto = fim + Vector((0, 0, salto))
    trilha = [*pontos, (t_pouso - .20, tuple(alto))]

    def fn(t):
        if t < t_pouso - .20:
            return caminho(trilha, t)
        if t < t_pouso:
            return alto.lerp(fim, ((t - t_pouso + .20) / .20) ** 2)
        u = t - t_pouso
        for d, h in ((dur_quique * .5, altura), (dur_quique * .3, altura * .3), (dur_quique * .2, altura * .08)):
            if u < d:
                k = u / d
                return fim + Vector((0, 0, h * 4 * k * (1 - k)))
            u -= d
        return fim.copy()
    return fn


def lampejo(t, t0, forca=1.6, queda=.45):
    """Clarão curto no instante t0 (soma ao brilho normal)."""
    return forca * math.exp(-(t - t0) / queda) if t >= t0 else 0.0


__all__ = [k for k in globals() if not k.startswith('_')]
