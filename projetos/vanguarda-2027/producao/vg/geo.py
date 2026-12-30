"""Geometry Nodes escritos em Python: enxames, paredes cinéticas e efeitos com milhares de peças
que continuam editáveis no .blend (nada depende de scripts depois de salvo)."""
import math

import bpy
import numpy as np

from .materiais import NT


class GN(NT):
    """Árvore de Geometry Nodes com atalhos de tempo, atributos, instâncias e física de mola."""

    def __init__(self, nome, fps=30):
        ng = bpy.data.node_groups.new(nome, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        super().__init__(ng)
        self.fps = fps
        self.ent = self.no("NodeGroupInput").outputs[0]
        self._sai = self.no("NodeGroupOutput")
        self._t = None

    @property
    def tempo(self):
        """Segundos desde o primeiro quadro."""
        if self._t is None:
            q = self.no("GeometryNodeInputSceneTime").outputs["Frame"]
            self._t = self.conta("DIVIDE", self.conta("SUBTRACT", q, 1.0), float(self.fps))
        return self._t

    def valor(self, v=0.0, nome=None):
        n = self.no("ShaderNodeValue")
        n.outputs[0].default_value = v
        if nome:
            n.label = n.name = nome
        return n.outputs[0]

    def atr(self, nome, tipo="FLOAT"):
        return self.no("GeometryNodeInputNamedAttribute", {"Name": nome}, data_type=tipo).outputs["Attribute"]

    def indice(self):
        return self.no("GeometryNodeInputIndex").outputs[0]

    def posicao(self):
        return self.no("GeometryNodeInputPosition").outputs[0]

    def xyz(self, x=0.0, y=0.0, z=0.0):
        return self.no("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z}).outputs[0]

    def sep(self, v):
        n = self.no("ShaderNodeSeparateXYZ", {0: v})
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def rotor(self, v):
        """Vetor de Euler -> socket de rotação."""
        return self.no("FunctionNodeEulerToRotation", {0: v}).outputs[0]

    def aleatorio(self, a=0.0, b=1.0, semente=0, ident=None, tipo="FLOAT"):
        n = self.no("FunctionNodeRandomValue", data_type=tipo)
        self.poe(n, "Min", a)
        self.poe(n, "Max", b)
        self.poe(n, "Seed", semente)
        if ident is not None:
            self.poe(n, "ID", ident)
        return next(o for o in n.outputs if o.enabled)

    def igual(self, a, b, tipo="INT", op="EQUAL"):
        n = self.no("FunctionNodeCompare", data_type=tipo, operation=op)
        self.poe(n, "A", a)
        self.poe(n, "B", b)
        return n.outputs[0]

    def mola(self, t, f=3.0, z=.4):
        """0->1 com ultrapassagem elástica (t = socket em segundos desde o disparo)."""
        w = 2 * math.pi * f
        wd = w * math.sqrt(1 - z * z)
        tp = self.conta("MAXIMUM", t, 0.0)
        e = self.conta("EXPONENT", self.conta("MULTIPLY", tp, -z * w))
        a = self.conta("COSINE", self.conta("MULTIPLY", tp, wd))
        b = self.conta("MULTIPLY", self.conta("SINE", self.conta("MULTIPLY", tp, wd)), z * w / wd)
        return self.conta("SUBTRACT", 1.0, self.conta("MULTIPLY", e, self.conta("ADD", a, b)))

    def degrau(self, t, dur=.3, tipo="SMOOTHERSTEP"):
        return self.faixa(t, 0.0, dur, 0.0, 1.0, tipo)

    def ruido(self, v, escala=1.0, detalhe=1.0, w=None, dist=0.0):
        n = self.no("ShaderNodeTexNoise", {"Vector": v, "Scale": escala, "Detail": detalhe, "Distortion": dist},
                    noise_dimensions="4D" if w is not None else "3D")
        if w is not None:
            self.poe(n, "W", w)
        return n.outputs[0], n.outputs[1]

    def guarda(self, geo, nome, valor, dominio="POINT", tipo="FLOAT"):
        n = self.no("GeometryNodeStoreNamedAttribute", {"Geometry": geo, "Name": nome, "Value": valor},
                    data_type=tipo, domain=dominio)
        return n.outputs[0]

    def objeto(self, o, relativo=False):
        n = self.no("GeometryNodeObjectInfo", transform_space="RELATIVE" if relativo else "ORIGINAL")
        n.inputs["Object"].default_value = o
        n.inputs["As Instance"].default_value = True
        return n.outputs["Geometry"]

    def colecao(self, col, separa=True):
        n = self.no("GeometryNodeCollectionInfo")
        n.inputs["Collection"].default_value = col
        n.inputs["Separate Children"].default_value = separa
        n.inputs["Reset Children"].default_value = separa
        return n.outputs[0]

    def instancia(self, pontos, inst, escala=None, rot=None, escolhe=None):
        ent = {"Points": pontos, "Instance": inst}
        if escala is not None:
            ent["Scale"] = escala
        if rot is not None:
            ent["Rotation"] = rot
        n = self.no("GeometryNodeInstanceOnPoints", ent)
        if escolhe is not None:
            n.inputs["Pick Instance"].default_value = True
            self.poe(n, "Instance Index", escolhe)
        return n.outputs[0]

    def move(self, geo, pos=None, desl=None):
        ent = {"Geometry": geo}
        if pos is not None:
            ent["Position"] = pos
        if desl is not None:
            ent["Offset"] = desl
        return self.no("GeometryNodeSetPosition", ent).outputs[0]

    def material(self, geo, m):
        n = self.no("GeometryNodeSetMaterial", {"Geometry": geo})
        n.inputs["Material"].default_value = m
        return n.outputs[0]

    def junta(self, *gs):
        n = self.no("GeometryNodeJoinGeometry")
        for g in gs:
            self.t.links.new(g, n.inputs[0])
        return n.outputs[0]

    def fim(self, geo, obj, nome="Movimento"):
        self.t.links.new(geo, self._sai.inputs[0])
        m = obj.modifiers.new(nome, "NODES")
        m.node_group = self.t
        return m


def nuvem_pontos(cena, nome, pos, atributos=None, col=None):
    """Malha só de vértices + atributos por ponto (float ou vetor)."""
    me = bpy.data.meshes.new(nome)
    pos = np.asarray(pos, np.float32)
    me.vertices.add(len(pos))
    me.vertices.foreach_set("co", pos.ravel())
    for k, v in (atributos or {}).items():
        v = np.asarray(v, np.float32)
        a = me.attributes.new(k, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", "POINT")
        a.data.foreach_set("vector" if v.ndim == 2 else "value", v.ravel())
    me.update()
    o = bpy.data.objects.new(nome, me)
    return cena.add(o, col)


def peca(cena, nome, verts, faces, mats=None, suave=False, chanfro=0.0, seg=2):
    """Malha-protótipo para instanciar (fica escondida do render)."""
    o = cena.malha(nome, verts, faces, mats, suave=suave, col="Pecas")
    if chanfro:
        b = o.modifiers.new("Chanfro", "BEVEL")
        b.width, b.segments, b.limit_method = chanfro, seg, "ANGLE"
        b.angle_limit = math.radians(25)
        b.harden_normals = True
        for p in o.data.polygons:
            p.use_smooth = True
    esconde(o)
    return o


def esconde(o):
    o.hide_render = True
    o.hide_viewport = False
    o.location = (0, 0, -500)
    return o
