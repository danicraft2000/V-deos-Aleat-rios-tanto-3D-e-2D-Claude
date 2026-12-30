"""Exporta logos e objetos como malhas (.npz) com normais, cor, metal/rugosidade e oclusão por vértice.

Uso: python exportar.py todos            grava cache/malhas/*.npz para o motor
     python exportar.py todos --blend    grava blender/projetos/*.blend editáveis
     (ou só alguns nomes: rva arcos dois tres disco4 digitos tv fita videocassete monitor)
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import logos, tv as T

SAIDA = pathlib.Path(__file__).resolve().parent.parent / "cache" / "malhas"
SAIDA.mkdir(parents=True, exist_ok=True)
RAIOS = 40


def direcoes(n):
    i = np.arange(n) + .5
    r, t = np.sqrt(i / n), np.pi * (1 + 5 ** .5) * i
    return np.stack([r * np.cos(t), r * np.sin(t), np.sqrt(1 - i / n)], 1)   # cosseno-ponderado


def exportar(nome):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if hasattr(logos, nome):
        logos_fn = getattr(logos, nome)
        logos_fn()
    else:
        getattr(T, nome)()
    dg = bpy.context.evaluated_depsgraph_get()
    partes, V, F, FP = [], [], [], []
    for o in bpy.context.scene.objects:
        if o.type not in ('MESH', 'CURVE', 'FONT'):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        if not me.polygons:
            continue
        me.transform(o.matrix_world)
        if o.type != 'MESH':
            for p in me.polygons:
                p.use_smooth = True
            me.set_sharp_from_angle(angle=.6)
        me.calc_loop_triangles()
        nc = np.array([c.vector for c in me.corner_normals])
        co = np.array([v.co for v in me.vertices])
        tri = np.array([t.loops for t in me.loop_triangles]).ravel()
        lv = np.array([l.vertex_index for l in me.loops])
        uv = np.zeros((len(lv), 2))
        if me.uv_layers:
            uv = np.array([u.uv for u in me.uv_layers[0].data])
        mat = me.materials[0]
        b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        cor = np.tile(np.array(b.inputs['Base Color'].default_value[:3]), (len(tri), 1))
        rampa = next((n for n in mat.node_tree.nodes if n.type == 'VALTORGB'), None)
        pos = co[lv[tri]]
        if rampa:                                     # avalia o degradê do material por vértice
            mr = next(n for n in mat.node_tree.nodes if n.type == 'MAP_RANGE')
            sep = next(n for n in mat.node_tree.nodes if n.type == 'SEPXYZ')
            eixo = next(s.name for s in sep.outputs if s.links)
            loc = (np.linalg.inv(np.array(o.matrix_world)) @ np.c_[pos, np.ones(len(pos))].T).T
            q = loc[:, 'XYZ'.index(eixo)]
            a, z = mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value
            cor = np.array([rampa.color_ramp.evaluate(float(np.clip((x - a) / (z - a), 0, 1)))[:3] for x in q])
        mr_ = [b.inputs['Metallic'].default_value, b.inputs['Roughness'].default_value, b.inputs['Emission Strength'].default_value, b.inputs['Coat Weight'].default_value]
        partes.append(dict(nome=o.name, pos=pos, nor=nc[tri], uv=uv[tri], cor=cor, mat=np.tile(mr_, (len(tri), 1)), origem=np.array(o.matrix_world.translation)))
        FP.append([[lv[l] + sum(len(x) for x in V) for l in t.loops] for t in me.loop_triangles])
        F += FP[-1]
        V.append(co)
    bvh = BVHTree.FromPolygons([tuple(v) for v in np.vstack(V)], F)
    D = direcoes(RAIOS)
    dados = {}
    for k, p in enumerate(partes):
        if nome == 'digitos':
            bvh = BVHTree.FromPolygons([tuple(v) for v in V[k]], [[a - sum(len(x) for x in V[:k]) for a in f] for f in FP[k]])
        chave = np.round(np.c_[p['pos'], p['nor']], 3)
        unic, inv = np.unique(chave, axis=0, return_inverse=True)
        ao = np.empty(len(unic))
        for i, u in enumerate(unic):
            n = Vector(u[3:]).normalized()
            t = n.orthogonal().normalized(); s = n.cross(t)
            org = Vector(u[:3]) + n * .004
            ao[i] = sum(bvh.ray_cast(org, t * d[0] + s * d[1] + n * d[2], .9)[0] is None for d in D) / RAIOS
        a = np.c_[p['pos'], p['nor'], p['uv'], p['cor'], p['mat'], ao[inv.ravel()]].astype('f4')   # 3+3+2+3+4+1 = 16 floats
        dados[f'{k:02d}|{p["nome"]}'] = a
        dados[f'o{k:02d}'] = p['origem'].astype('f4')
    np.savez(SAIDA / f'{nome}.npz', **dados)
    print(nome, len(partes), 'peças', sum(len(p['pos']) for p in partes) // 3, 'triângulos', flush=True)


TODOS = ["rva", "arcos", "dois", "tres", "disco4", "digitos", "tv", "fita", "videocassete", "monitor"]


def salvar(nome):
    """Grava o objeto como projeto do Blender, com câmera e luzes de estúdio, pronto para abrir e editar."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    getattr(logos if hasattr(logos, nome) else T, nome)()
    c = bpy.context.scene; logos.estudio(c)
    larg = 13 if nome == "digitos" else 5.2
    logos.camera(c, (larg * .35, -larg * 1.15, larg * .3), (0, 0, 0)); logos.cycles(c, 1920, 1080, 64)
    d = SAIDA.parent.parent / "blender/projetos"; d.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(d / f"{nome}.blend"), compress=True)


if __name__ == "__main__":
    nomes = [n for n in sys.argv[1:] if n != "--blend"]
    for n in TODOS if nomes in ([], ["todos"]) else nomes:
        salvar(n) if "--blend" in sys.argv else exportar(n)
