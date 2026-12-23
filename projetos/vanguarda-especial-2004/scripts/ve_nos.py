"""Atalhos para montar arvores de nos (materiais e compositor) em poucas linhas."""
import bpy


class Nos:
    def __init__(s, nt, passo=190): s.nt = nt; s.x = -1600; s.y = 500; s.passo = passo; s.n = 0

    def no(s, tipo, nome=None, entradas=None, **props):
        n = s.nt.nodes.new(tipo); n.location = (s.x + (s.n % 12) * s.passo, s.y - (s.n // 12) * 260); s.n += 1
        if nome: n.name = n.label = nome
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (entradas or {}).items(): s.liga(v, n.inputs[k])
        return n

    def liga(s, v, entrada):
        """v pode ser soquete (liga) ou valor (define)"""
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, entrada)
        else: entrada.default_value = v

    def mat(s, op, *a, nome=None, limita=False):
        n = s.no('ShaderNodeMath', nome, operation=op, use_clamp=limita)
        for i, v in enumerate(a): s.liga(v, n.inputs[i])
        return n.outputs[0]

    def vet(s, op, *a, nome=None):
        n = s.no('ShaderNodeVectorMath', nome, operation=op)
        for i, v in enumerate(a):
            if op == 'SCALE' and i == 1: s.liga(v, n.inputs['Scale'])
            else: s.liga(v, n.inputs[i])
        return n.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else 'Vector']

    def separa(s, v): return s.no('ShaderNodeSeparateXYZ', entradas={0: v}).outputs

    def junta(s, x=0., y=0., z=0.): return s.no('ShaderNodeCombineXYZ', entradas={0: x, 1: y, 2: z}).outputs[0]

    def mistura(s, fator, a, b, modo='MIX', nome=None):
        """mistura de cores (serve em material e em compositor)"""
        n = s.no('ShaderNodeMix', nome, data_type='RGBA', blend_type=modo, clamp_factor=True, clamp_result=False)
        s.liga(fator, n.inputs[0]); s.liga(a, n.inputs[6]); s.liga(b, n.inputs[7]); return n.outputs[2]

    def valor(s, nome, v=0.):
        n = s.no('ShaderNodeValue', nome); n.outputs[0].default_value = v; return n.outputs[0]

    def moldura(s, titulo, inicio):
        """agrupa numa moldura com titulo todos os nos criados desde 'inicio' (indice em nt.nodes)"""
        f = s.nt.nodes.new('NodeFrame'); f.label = titulo; f.label_size = 28
        for n in list(s.nt.nodes)[inicio:]:
            if n != f and n.parent is None: n.parent = f
        return f


def grupo(nome, tipo='ShaderNodeTree', saidas=(('Cor', 'NodeSocketColor'),), entradas=()):
    g = bpy.data.node_groups.new(nome, tipo)
    for n, t in entradas: g.interface.new_socket(n, in_out='INPUT', socket_type=t)
    for n, t in saidas: g.interface.new_socket(n, in_out='OUTPUT', socket_type=t)
    return g


def material(nome):
    m = bpy.data.materials.get(nome) or bpy.data.materials.new(nome); m.use_nodes = True; m.node_tree.nodes.clear(); return m
