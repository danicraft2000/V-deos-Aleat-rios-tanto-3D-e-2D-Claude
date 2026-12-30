"""Ferrofluido: gota que vira letra (chaves de forma do fluxo de curvatura) + espinhos de Rosensweig.

Os espinhos nascem numa rede quase hexagonal (espiral de Fibonacci) e a altura de cada um segue o
campo magnético: aqui, os ímãs são as próprias letras de metal que orbitam o líquido.
"""
import math
import os

import bpy
import numpy as np

from . import geo

_AQUI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "texturas", "mix_fluido.npz")


def sementes(n, giro=0.0):
    i = np.arange(n) + .5
    z = 1 - 2 * i / n
    a = math.pi * (1 + 5 ** .5) * i + giro
    r = np.sqrt(1 - z * z)
    return np.c_[r * np.cos(a), r * np.sin(a), z]


def perfil_espinhos(D, n, semente=0, k=2.3):
    """Para cada direção unitária: (perfil 0..1 do cone de flanco côncavo, altura relativa do seu espinho)."""
    S = sementes(n)
    r = np.random.default_rng(semente)
    S = S + r.normal(0, .10 * math.sqrt(4 * math.pi / n), S.shape)
    S /= np.linalg.norm(S, axis=1)[:, None]
    alt = r.uniform(.72, 1.18, n)
    meio = math.sqrt(4 * math.pi / n) * .60
    p, a = np.empty(len(D), np.float32), np.empty(len(D), np.float32)
    for q in range(0, len(D), 20000):
        c = D[q:q + 20000] @ S.T
        j = c.argmax(1)
        d = np.arccos(np.clip(c[np.arange(len(j)), j], -1, 1)) / meio
        p[q:q + 20000] = np.clip((np.exp(-k * d) - math.exp(-k)) / (1 - math.exp(-k)), 0, 1)
        a[q:q + 20000] = alt[j]
    return p, a


def _atributos(o, dados):
    for k, v in dados.items():
        v = np.asarray(v, np.float32)
        a = o.data.attributes.new(k, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", "POINT")
        a.data.foreach_set("vector" if v.ndim == 2 else "value", v.ravel())


def esfera(c, nome, raio, mat, sub=7, n=260, semente=1):
    import bmesh
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=raio)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    o = c.add(bpy.data.objects.new(nome, me), "Fluido")
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    D = P.reshape(-1, 3) / raio
    p, a = perfil_espinhos(D, n, semente)
    _atributos(o, dict(dir=D, esp=p, esp_a=a))
    return o


def gota_letra(c, ch, h, mats, n=110, semente=2):
    """Malha com chaves de forma absolutas: tempo de avaliação 0 = gota, 'fim' = letra (altura h)."""
    d = np.load(_AQUI)
    K = d[ch + "_k"].astype(np.float32) / 32767 * float(d[ch + "_esc"]) * h
    F, m, R = d[ch + "_f"], d[ch + "_m"], float(d[ch + "_r"]) * h
    me = bpy.data.meshes.new("gota_" + ch)
    me.from_pydata(K[0].tolist(), [], F.tolist())
    for q in mats:
        me.materials.append(q)
    me.polygons.foreach_set("material_index", m.astype(np.int32))
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.update()
    o = c.add(bpy.data.objects.new("Gota " + ch, me), "Fluido")
    # quinas da letra pronta (na gota, quase não se notam)
    L = K[-1]
    nf = np.cross(L[F[:, 1]] - L[F[:, 0]], L[F[:, 2]] - L[F[:, 0]])
    nf /= np.maximum(np.linalg.norm(nf, axis=1), 1e-12)[:, None]
    # UV planar pela normal da letra pronta: sem ela a tangente do metal escovado não existe e a face sai preta
    lo = F.ravel()
    ex = np.repeat(np.abs(nf).argmax(1), 3)
    co = L[lo]
    uv = np.where((ex == 0)[:, None], co[:, [1, 2]], np.where((ex == 1)[:, None], co[:, [0, 2]], co[:, [0, 1]]))
    me.uv_layers.new(name="UV").data.foreach_set("uv", uv.astype(np.float32).ravel())
    e2f = {}
    for i, f in enumerate(F):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            e2f.setdefault((min(a, b), max(a, b)), []).append(i)
    ed = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", ed)
    viva = [bool(len(q) == 2 and nf[q[0]] @ nf[q[1]] < .80) for q in (e2f.get((min(a, b), max(a, b)), []) for a, b in ed.reshape(-1, 2))]
    at = me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    at.data.foreach_set("value", viva)
    D = K[0] / np.linalg.norm(K[0], axis=1)[:, None]
    p, a = perfil_espinhos(D, n, semente)
    _atributos(o, dict(dir=D, esp=p, esp_a=a))
    for i, k in enumerate(K):
        sk = o.shape_key_add(name=f"fluxo_{i}", from_mix=False)
        sk.data.foreach_set("co", k.ravel())
        sk.interpolation = "KEY_CARDINAL" if 0 < i < len(K) - 1 else "KEY_LINEAR"
    me.shape_keys.use_relative = False
    o["fim"] = float(me.shape_keys.key_blocks[-1].frame)
    o["ini"] = float(me.shape_keys.key_blocks[0].frame)
    o["raio"] = R
    return o


def espinhos(c, o, imas, altura, expo=6.0, incha=.10, foco=1.0):
    """Geometry Nodes: desloca a superfície pelos espinhos; imas = objetos que atraem; altura(t) em unidades."""
    g = geo.GN("GN Ferro " + o.name)
    d, esp, ea = g.atr("dir", "FLOAT_VECTOR"), g.atr("esp"), g.atr("esp_a")
    campo, puxa = None, None
    for q in imas:
        info = g.no("GeometryNodeObjectInfo", transform_space="RELATIVE")
        info.inputs["Object"].default_value = q
        L = info.outputs["Location"]
        u = g.vet("NORMALIZE", L)
        # intensidade cai com a distância, como um dipolo macio
        r = g.vet("LENGTH", L)
        f = g.conta("DIVIDE", 1.0, g.conta("ADD", .25, g.conta("MULTIPLY", g.conta("MULTIPLY", r, r), .16)))
        w = g.conta("MULTIPLY", g.conta("POWER", g.conta("MAXIMUM", g.vet("DOT_PRODUCT", d, u), 0.0), expo), g.conta("MULTIPLY", f, foco))
        campo = w if campo is None else g.conta("ADD", campo, w)
        v = g.vet("SCALE", u, esc=w)
        puxa = v if puxa is None else g.vet("ADD", puxa, v)
    alt = g.valor(0.0, "altura")
    anim_alvo = (g.t, alt.node.outputs[0].path_from_id("default_value"))
    campo = g.conta("MINIMUM", campo, 1.6)
    h = g.conta("MULTIPLY", g.conta("MULTIPLY", esp, ea), g.conta("MULTIPLY", alt, g.conta("ADD", .22, campo)))
    direc = g.vet("NORMALIZE", g.vet("ADD", d, g.vet("SCALE", puxa, esc=.30)))
    des = g.vet("ADD", g.vet("SCALE", direc, esc=h), g.vet("SCALE", d, esc=g.conta("MULTIPLY", g.conta("MULTIPLY", campo, alt), incha)))
    g.fim(g.move(g.ent, desl=des), o)
    from . import anim
    anim.anima(*anim_alvo, altura, c.dur, c.fps)
    return o
