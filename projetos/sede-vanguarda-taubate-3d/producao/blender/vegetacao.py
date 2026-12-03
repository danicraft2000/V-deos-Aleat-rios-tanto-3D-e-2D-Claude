"""Vegetação procedural: árvores de copa larga, palmeiras-reais, palmeiras de jardim, arbustos e árvores de fundo.
Folhas são pequenos losangos (sem transparência), gerados em lote com NumPy, com variação de cor por folha."""
import bpy
import bmesh
import math
import numpy as np
from mathutils import Vector

from base import Nos, novo_material, coord_mundo, ruido, objeto_malha, bm_tubo, _principled


# ------------------------------------------------------------------ malha rápida
def malha_rapida(nome, V, F, mats, col, atributo=None, suave=False):
    """Cria malha a partir de arrays (V: Nx3, F: Mx4 quads ou Mx3 tris)."""
    V = np.asarray(V, np.float32)
    F = np.asarray(F, np.int32)
    k = F.shape[1]
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    if atributo is not None:
        nomea, valores = atributo
        at = me.attributes.new(nomea, "FLOAT", "FACE")
        at.data.foreach_set("value", np.asarray(valores, np.float32))
    if suave:
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    ob = bpy.data.objects.new(nome, me)
    for m in mats:
        me.materials.append(m)
    col.objects.link(ob)
    return ob


def folhas_em_nuvens(centros, raios, n_por, tam, rng, achatar=0.8, para_fora=None, alongar=2.2):
    """Gera folhas (losangos) espalhadas em elipsoides. Retorna V, F, var."""
    centros = np.asarray(centros, np.float32)
    raios = np.asarray(raios, np.float32)
    total = len(centros) * n_por
    idx = np.repeat(np.arange(len(centros)), n_por)
    # pontos dentro da esfera (mais densos na casca)
    d = rng.normal(size=(total, 3)).astype(np.float32)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    r = rng.uniform(0.35, 1.0, size=(total, 1)).astype(np.float32) ** 0.5
    off = d * r * raios[idx, None]
    off[:, 2] *= achatar
    c = centros[idx] + off
    # orientação: eixo da folha aleatório, levemente para baixo; normal aleatória
    u = rng.normal(size=(total, 3)).astype(np.float32)
    u[:, 2] -= 0.4
    u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-6
    w = rng.normal(size=(total, 3)).astype(np.float32)
    w -= (w * u).sum(1, keepdims=True) * u
    w /= np.linalg.norm(w, axis=1, keepdims=True) + 1e-6
    s = (tam * rng.uniform(0.7, 1.3, size=(total, 1))).astype(np.float32)
    L, W = s * alongar / 2, s / 2
    v0 = c - u * L
    v1 = c + w * W + u * 0.1 * L
    v2 = c + u * L
    v3 = c - w * W + u * 0.1 * L
    V = np.stack([v0, v1, v2, v3], 1).reshape(-1, 3)
    F = np.arange(total * 4, dtype=np.int32).reshape(-1, 4)
    var = rng.uniform(0, 1, total).astype(np.float32)
    # folhas da casca externa mais claras (sol)
    var = np.clip(var * 0.7 + 0.3 * r[:, 0], 0, 1)
    return V, F, var


# ------------------------------------------------------------------ materiais
def mat_folha(nome, cores, translucidez=0.3, rough=0.45):
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    at = n.no("ShaderNodeAttribute", _a={"attribute_name": "var", "attribute_type": "GEOMETRY"})
    ram = n.rampa(n.o(at, "Fac"), cores)
    p = _principled(n, Base__Color=n.o(ram), Roughness=rough)
    n.i(p, "Specular IOR Level").default_value = 0.35
    tr = n.no("ShaderNodeBsdfTranslucent", Color=n.o(ram))
    mx = n.no("ShaderNodeMixShader", Fac=translucidez)
    n.ligar(p.outputs[0], mx.inputs[1])
    n.ligar(tr.outputs[0], mx.inputs[2])
    n.ligar(mx.outputs[0], out.inputs[0])
    return m


def mat_casca(nome, cor=(0.20, 0.16, 0.12), aneis=0.0, escala_aneis=6.0):
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    mp = n.no("ShaderNodeMapping", Vector=pos, Scale=(4.0, 4.0, 0.6))
    r = ruido(n, 6.0, 8.0, 0.7, n.o(mp))
    r2 = ruido(n, 0.8, 3.0, 0.5, pos)
    c0 = tuple(x * 0.55 for x in cor)
    c1 = tuple(min(1, x * 1.35) for x in cor)
    cr = n.mix(n.o(r2, "Fac"), c0, c1)
    alt = n.o(r, "Fac")
    if aneis:
        sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
        an = n.math("SINE", n.math("MULTIPLY", n.o(sep, "Z"), escala_aneis * 2 * math.pi))
        alt = n.math("ADD", alt, n.math("MULTIPLY", an, aneis))
    bp = n.no("ShaderNodeBump", Strength=0.8, Distance=0.02, Height=alt)
    p = _principled(n, Base__Color=cr, Roughness=0.9, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def materiais():
    V = {}
    V["folha_arvore"] = mat_folha("Folha árvore", [(0.0, (0.015, 0.05, 0.01)), (0.45, (0.04, 0.11, 0.02)),
                                                  (0.8, (0.09, 0.17, 0.03)), (1.0, (0.16, 0.22, 0.05))])
    V["folha_palmeira"] = mat_folha("Folha palmeira", [(0.0, (0.03, 0.08, 0.02)), (0.6, (0.08, 0.16, 0.04)),
                                                      (1.0, (0.18, 0.24, 0.08))], translucidez=0.25, rough=0.35)
    V["folha_butia"] = mat_folha("Folha butiá", [(0.0, (0.10, 0.16, 0.12)), (0.6, (0.22, 0.30, 0.25)),
                                                (1.0, (0.35, 0.40, 0.33))], translucidez=0.2, rough=0.4)
    V["folha_arbusto"] = mat_folha("Folha arbusto", [(0.0, (0.02, 0.06, 0.015)), (0.5, (0.05, 0.13, 0.03)),
                                                    (0.85, (0.12, 0.20, 0.04)), (1.0, (0.30, 0.12, 0.08))])
    V["folha_seca"] = mat_folha("Folha seca", [(0.0, (0.25, 0.17, 0.08)), (1.0, (0.45, 0.33, 0.18))], translucidez=0.15)
    V["casca"] = mat_casca("Casca árvore", (0.22, 0.18, 0.14))
    V["tronco_palmeira"] = mat_casca("Tronco palmeira-real", (0.45, 0.44, 0.40), aneis=0.6, escala_aneis=6.0)
    V["tronco_phoenix"] = mat_casca("Tronco palmeira jardim", (0.30, 0.24, 0.16), aneis=1.2, escala_aneis=9.0)
    m, out = novo_material("Palmito verde")
    if out is not None:
        n = Nos(m.node_tree)
        p = _principled(n, Base__Color=(0.12, 0.22, 0.06, 1), Roughness=0.35)
        n.ligar(p.outputs[0], out.inputs[0])
    V["palmito"] = m
    return V


# ------------------------------------------------------------------ árvore de copa larga
def arvore(nome, base, altura, raio_copa, V, col, seed=1, n_folhas=320, tam_folha=0.15, niveis=4):
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    terminais = []
    b = Vector(base)
    h_tronco = altura * 0.38
    r0 = 0.06 * altura ** 0.9 / 2.2
    topo = b + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), h_tronco))
    bm_tubo(bm, b + Vector((0, 0, -0.3)), topo, r0 * 1.25, r0, lados=12)

    def galho(p0, d, comp, raio, nivel):
        d = d.normalized()
        # curvatura natural em 2 segmentos
        meio = p0 + d * comp * 0.5 + Vector((rng.normal(0, 0.15), rng.normal(0, 0.15), rng.normal(0, 0.1))) * comp
        p1 = meio + (d + Vector((0, 0, 0.15))).normalized() * comp * 0.5
        bm_tubo(bm, p0, meio, raio, raio * 0.82, lados=max(5, 10 - 2 * nivel), tampa=False)
        bm_tubo(bm, meio, p1, raio * 0.82, raio * 0.62, lados=max(5, 10 - 2 * nivel), tampa=False)
        if nivel >= niveis:
            terminais.append(tuple(p1))
            if rng.uniform() < 0.5:
                terminais.append(tuple(meio))
            return
        nf = int(rng.integers(2, 4))
        for k in range(nf):
            ang = 2 * math.pi * (k / nf) + rng.uniform(-0.6, 0.6)
            horiz = Vector((math.cos(ang), math.sin(ang), 0))
            abertura = rng.uniform(0.35, 0.75)
            nd = (d * (1 - abertura) + horiz * abertura + Vector((0, 0, rng.uniform(0.05, 0.35)))).normalized()
            galho(p1, nd, comp * rng.uniform(0.62, 0.8), raio * 0.62, nivel + 1)

    n_principais = int(rng.integers(3, 6))
    comp0 = (altura - h_tronco) * 0.55
    for k in range(n_principais):
        ang = 2 * math.pi * k / n_principais + rng.uniform(-0.4, 0.4)
        d = Vector((math.cos(ang) * 0.75, math.sin(ang) * 0.75, 0.9))
        galho(topo, d, comp0 * rng.uniform(0.8, 1.1), r0 * 0.7, 1)
    tronco = objeto_malha(nome + " galhos", bm, [V["casca"]], col)
    # ajusta as nuvens de folhas para caber no raio da copa
    T = np.array(terminais, np.float32)
    ctr = np.array([base[0], base[1]], np.float32)
    dxy = T[:, :2] - ctr
    dist = np.linalg.norm(dxy, axis=1, keepdims=True) + 1e-6
    escala = np.minimum(1.0, (raio_copa * 0.82) / dist)
    T[:, :2] = ctr + dxy * escala
    rc = np.full(len(T), raio_copa * 0.32, np.float32)
    Vf, Ff, var = folhas_em_nuvens(T, rc, n_folhas, tam_folha, rng, achatar=0.75)
    malha_rapida(nome + " folhas", Vf, Ff, [V["folha_arvore"]], col, ("var", var))
    return tronco


# ------------------------------------------------------------------ palmeiras
def _folha_pinada(rng, origem, azimute, elev, comp, n_fol, comp_fol, larg_fol, caida=0.55, curvatura=1.0, rigidez=0.0):
    """Uma folha de palmeira (ráquis em arco + folíolos dos dois lados). Retorna V, F, var, pontos da ráquis."""
    o = np.asarray(origem, np.float32)
    t = np.linspace(0, 1, n_fol, dtype=np.float32)
    dirh = np.array([math.cos(azimute), math.sin(azimute), 0], np.float32)
    # arco: sobe e depois cai
    ang = elev - curvatura * t * 1.6
    seg = comp / n_fol
    passos = np.stack([np.cos(ang)[:, None] * dirh[None, :2], ], 0)[0]
    px = np.cumsum(np.cos(ang) * seg)
    pz = np.cumsum(np.sin(ang) * seg)
    P = o[None, :] + px[:, None] * dirh[None, :] + np.stack([np.zeros_like(pz), np.zeros_like(pz), pz], 1)
    tang = np.stack([np.cos(ang)[:, None] * dirh[None, :2], ], 0)[0]
    T = np.concatenate([np.cos(ang)[:, None] * dirh[None, :2], np.sin(ang)[:, None]], 1)
    lado = np.array([-dirh[1], dirh[0], 0], np.float32)
    perfil = np.sin(np.clip(t * 1.05 + 0.04, 0, 1) * math.pi) ** 0.7
    L = comp_fol * (0.35 + 0.65 * perfil) * rng.uniform(0.9, 1.1, n_fol)
    Vs, Fs, vs = [], [], []
    base_idx = 0
    for s in (-1, 1):
        d = lado[None, :] * s * (1 - caida) + np.array([0, 0, -1], np.float32)[None, :] * caida * (0.4 + 0.6 * t[:, None]) \
            + T * (0.35 - rigidez)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        w = np.cross(d, T)
        w /= np.linalg.norm(w, axis=1, keepdims=True) + 1e-6
        ponta = P + d * L[:, None]
        meio = P + d * L[:, None] * 0.5 - np.array([0, 0, 1], np.float32) * (L[:, None] * 0.08)
        a0 = P + w * larg_fol * 0.3
        a1 = P - w * larg_fol * 0.3
        b0 = meio + w * larg_fol * 0.5
        b1 = meio - w * larg_fol * 0.5
        c = ponta
        n = len(P)
        V = np.stack([a0, a1, b1, b0, c, c], 1).reshape(-1, 3)
        idx = base_idx + np.arange(n)[:, None] * 6
        F1 = np.concatenate([idx + 0, idx + 1, idx + 2, idx + 3], 1)
        F2 = np.concatenate([idx + 3, idx + 2, idx + 4, idx + 5], 1)
        Vs.append(V)
        Fs.append(np.concatenate([F1, F2], 0))
        vs.append(np.concatenate([rng.uniform(0, 1, n), rng.uniform(0, 1, n)]))
        base_idx += len(V)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(vs), P


def palmeira_real(nome, base, altura, V, col, seed=1, n_folhas=13):
    rng = np.random.default_rng(seed)
    b = Vector(base)
    bm = bmesh.new()
    incl = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
    pts = [b + Vector((0, 0, -0.3)) + incl * (k / 6) ** 2 + Vector((0, 0, altura * k / 6)) for k in range(7)]
    raios = [0.24, 0.21, 0.19, 0.18, 0.17, 0.16, 0.16]
    for k in range(6):
        bm_tubo(bm, pts[k], pts[k + 1], raios[k], raios[k + 1], lados=14, tampa=False)
    tronco = objeto_malha(nome + " tronco", bm, [V["tronco_palmeira"]], col)
    topo = pts[-1]
    bm = bmesh.new()
    bm_tubo(bm, topo, topo + Vector((0, 0, 1.3)), 0.19, 0.15, lados=14)
    objeto_malha(nome + " palmito", bm, [V["palmito"]], col)
    coroa = topo + Vector((0, 0, 1.3))
    Vs, Fs, vs, raq = [], [], [], []
    off = 0
    for k in range(n_folhas):
        az = 2 * math.pi * k / n_folhas + rng.uniform(-0.2, 0.2)
        elev = rng.uniform(0.6, 1.25)
        comp = rng.uniform(2.6, 3.4)
        Vv, Ff, vv, P = _folha_pinada(rng, coroa, az, elev, comp, 46, 0.75, 0.05, caida=0.62, curvatura=1.0)
        Vs.append(Vv)
        Fs.append(Ff + off)
        vs.append(vv)
        off += len(Vv)
        raq.append(P)
    malha_rapida(nome + " folhas", np.concatenate(Vs), np.concatenate(Fs), [V["folha_palmeira"]], col,
                 ("var", np.concatenate(vs)))
    bm = bmesh.new()
    for P in raq:
        for a, c in zip(P[:-1:3], P[3::3]):
            bm_tubo(bm, Vector(a), Vector(c), 0.02, 0.016, lados=5, tampa=False)
    objeto_malha(nome + " ráquis", bm, [V["folha_palmeira"]], col)
    return tronco


def palmeira_jardim(nome, base, altura, V, col, seed=1, n_folhas=34, mat="folha_palmeira", comp=(1.4, 2.2)):
    """Palmeira baixa e cheia (tipo fênix/butiá) como as da calçada."""
    rng = np.random.default_rng(seed)
    b = Vector(base)
    bm = bmesh.new()
    bm_tubo(bm, b + Vector((0, 0, -0.2)), b + Vector((0, 0, altura)), 0.24, 0.2, lados=14)
    objeto_malha(nome + " tronco", bm, [V["tronco_phoenix"]], col)
    coroa = b + Vector((0, 0, altura))
    Vs, Fs, vs = [], [], []
    off = 0
    for k in range(n_folhas):
        az = rng.uniform(0, 2 * math.pi)
        elev = rng.uniform(0.25, 1.35)
        c = rng.uniform(*comp)
        Vv, Ff, vv, P = _folha_pinada(rng, coroa + Vector((rng.normal(0, 0.05), rng.normal(0, 0.05), 0)), az, elev, c, 30,
                                      0.38, 0.035, caida=0.3, curvatura=0.55, rigidez=-0.1)
        Vs.append(Vv)
        Fs.append(Ff + off)
        vs.append(vv)
        off += len(Vv)
    malha_rapida(nome + " folhas", np.concatenate(Vs), np.concatenate(Fs), [V[mat]], col, ("var", np.concatenate(vs)))
    # folhas secas penduradas
    Vv, Ff, vv, P = _folha_pinada(rng, coroa, rng.uniform(0, 6.28), -0.9, 1.0, 16, 0.3, 0.03, caida=0.7, curvatura=0.2)
    malha_rapida(nome + " folhas secas", Vv, Ff, [V["folha_seca"]], col, ("var", vv))


# ------------------------------------------------------------------ arbustos e árvores de fundo
def arbusto(nome, centro, raio, altura, V, col, seed=1, densidade=900, tam=0.07):
    rng = np.random.default_rng(seed)
    c = np.asarray(centro, np.float32)
    n = int(rng.integers(3, 6))
    cs = c[None, :] + np.stack([rng.uniform(-raio * 0.5, raio * 0.5, n), rng.uniform(-raio * 0.3, raio * 0.3, n),
                                rng.uniform(altura * 0.35, altura * 0.7, n)], 1)
    rs = rng.uniform(raio * 0.45, raio * 0.7, n)
    Vf, Ff, var = folhas_em_nuvens(cs, rs, densidade // n, tam, rng, achatar=1.0, alongar=1.8)
    return malha_rapida(nome, Vf, Ff, [V["folha_arbusto"]], col, ("var", var))


def arvore_fundo(nome, base, altura, raio, V, col, seed=1):
    rng = np.random.default_rng(seed)
    b = np.asarray(base, np.float32)
    bm = bmesh.new()
    bm_tubo(bm, Vector(base), Vector((base[0], base[1], base[2] + altura * 0.5)), 0.18, 0.12, lados=6)
    objeto_malha(nome + " tronco", bm, [V["casca"]], col)
    n = int(rng.integers(6, 11))
    cs = b[None, :] + np.stack([rng.normal(0, raio * 0.45, n), rng.normal(0, raio * 0.45, n),
                                altura * 0.62 + rng.normal(0, altura * 0.1, n)], 1)
    rs = rng.uniform(raio * 0.4, raio * 0.65, n)
    Vf, Ff, var = folhas_em_nuvens(cs, rs, 170, 0.32, rng, achatar=0.8)
    malha_rapida(nome + " folhas", Vf, Ff, [V["folha_arvore"]], col, ("var", var))


def construir(col_ext):
    V = materiais()
    col = col_ext
    # árvores grandes à esquerda (atrás do muro, como no Street View)
    arvore("Árvore 1", (-24.5, 4.0, 0.0), 12.5, 6.0, V, col, seed=11, n_folhas=420)
    arvore("Árvore 2", (-18.6, 5.2, 0.0), 10.0, 4.6, V, col, seed=12, n_folhas=380)
    arvore("Árvore 3", (-34.0, 3.2, 0.0), 9.0, 4.2, V, col, seed=13, n_folhas=340)
    arvore("Árvore 4", (-46.0, -12.0 + 30.0, 0.0), 11.0, 5.5, V, col, seed=14, n_folhas=300)
    # palmeiras-reais à direita (lado da rua lateral e dentro do terreno)
    for i, (x, y, h) in enumerate([(23.3, 9.0, 12.5), (23.3, 17.5, 11.0), (23.3, 26.0, 13.0), (14.5, 12.0, 10.5),
                                   (19.0, 30.0, 12.0)]):
        palmeira_real(f"Palmeira-real {i}", (x, y, 0.0), h, V, col, seed=20 + i)
    # palmeiras de jardim (calçada/jardineiras)
    palmeira_jardim("Palmeira jardim 1", (16.6, -0.45, 0.28), 1.2, V, col, seed=31)
    palmeira_jardim("Palmeira jardim 2", (-6.9, -0.42, 0.28), 0.9, V, col, seed=32, mat="folha_butia", comp=(1.2, 1.9))
    palmeira_jardim("Palmeira jardim 3", (-29.0, -7.4, 0.0), 1.4, V, col, seed=33)
    # arbustos na jardineira em frente ao muro
    rng = np.random.default_rng(5)
    x = -6.0
    i = 0
    while x < 9.4:
        arbusto(f"Arbusto {i}", (x, -0.42, 0.28), rng.uniform(0.45, 0.7), rng.uniform(0.5, 0.85), V, col, seed=40 + i)
        x += rng.uniform(0.9, 1.5)
        i += 1
    for j, (xx, yy) in enumerate([(17.0, -0.3), (-38.5, -0.6), (-36.0, -0.5)]):
        arbusto(f"Arbusto extra {j}", (xx, yy, 0.28 if xx > 0 else 0.0), 0.6, 0.8, V, col, seed=80 + j)
    # árvores de fundo na vizinhança
    rng = np.random.default_rng(9)
    for k in range(70):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(45.0, 260.0)
        x, y = dist * math.cos(ang), dist * math.sin(ang) - 10.0
        if -45 < x < 30 and -10 < y < 48:
            continue
        if -17.0 < y < -7.5:
            continue
        arvore_fundo(f"Árvore fundo {k}", (x, y, 0.0), rng.uniform(6.0, 13.0), rng.uniform(2.5, 5.0), V, col, seed=100 + k)
    return V
