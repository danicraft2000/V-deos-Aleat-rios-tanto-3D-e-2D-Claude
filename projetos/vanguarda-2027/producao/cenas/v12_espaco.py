"""12 · ESPAÇO VANGUARDA — "Vazio e cheio"

Arquitetura de luz (homenagem a James Turrell): uma parede de gesso branco com o logotipo
recortado. Primeiro existe só o VAZIO, buracos em forma de letra por onde entra luz sólida; a
câmera atravessa o olho... do próprio A. Do outro lado, ela se vira e vê os CHEIOS deslizando
para fora dos seus negativos. Ritmo de 1,25 s, como no original, em ciano e azul profundo.
"""
import math

import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

from vg import anim as A
from vg import luz, tipos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 11.8
AUDIO = (93.90, 11.77)
STORY = [.8, 1.9, 3.0, 4.0, 4.8, 6.0, 7.2, 8.6, 11.0]
ESPES = 1.1


def recortes(b, folga=.012):
    """Contornos (no mundo, x-z) das nove letras do bloco, levemente folgados."""
    R = np.array(Matrix.Rotation(-math.radians(b.P["giro"]), 3, "Y"))
    out = []
    letra = dict(V="V", A="A", N="N", G="G", U="U", A2="A", R="R", D="D", A3="A")
    for k, ch in letra.items():
        cs = tipos.contornos(tipos.ESPECIAIS.get(ch, ch), "Bold", 6.0)
        P = [tipos._desloca(q["p"], -folga)[0] for q in cs]
        allp = np.vstack(P)
        c0 = (allp.min(0) + allp.max(0)) / 2
        base = b.base[k]
        for q in P:
            v = np.c_[q[:, 0] - c0[0] + base.x, np.zeros(len(q)), q[:, 1] - c0[1] + base.z] @ R.T
            out.append((k, v[:, [0, 2]]))
    return out


def placa(c, nome, furos, larg, alt, y0, y1, mat, mat_borda):
    ret = np.array([(-larg / 2, -alt / 2), (larg / 2, -alt / 2), (larg / 2, alt / 2), (-larg / 2, alt / 2)])
    laços = [ret] + [f for _, f in furos]
    P, ar, s = [], [], 0
    for q in laços:
        n = len(q)
        P += [Vector(p) for p in q]
        ar += [(s + i, s + (i + 1) % n) for i in range(n)]
        s += n
    v2, _, f2, ov, _, _ = delaunay_2d_cdt(P, ar, [], 0, 1e-7)
    n = len(v2)
    vs = [(p.x, y0, p.y) for p in v2] + [(p.x, y1, p.y) for p in v2]
    fs, mi = [], []
    for f in f2:
        cx, cy = sum(v2[q].x for q in f) / len(f), sum(v2[q].y for q in f) / len(f)
        if sum(tipos._dentro((cx, cy), q) for q in laços[1:]) % 2:
            continue
        a = sum((v2[f[i]].x * v2[f[(i + 1) % 3]].y - v2[f[(i + 1) % 3]].x * v2[f[i]].y) for i in range(3))
        f = tuple(f) if a > 0 else tuple(f[::-1])
        fs += [f, tuple(q + n for q in f[::-1])]
        mi += [0, 0]
    mapa = {}
    for i, o in enumerate(ov):
        for q in o:
            mapa[q] = i
    for a, bb in ar[4:]:
        i, j = mapa[a], mapa[bb]
        fs.append((i, j, j + n, i + n))
        mi.append(1)
    o = c.malha(nome, vs, fs, [mat, mat_borda], suave=False)
    o.data.polygons.foreach_set("material_index", mi)
    return o


def feixes(c, nome, furos, y0, compr, foco, cor, forca):
    """Volume de luz com a forma exata da letra: paredes extrudadas a partir do ponto de luz, aditivas."""
    vs, fs, ax = [], [], []
    nz = 10
    F = Vector(foco)
    k = 0
    for _, q in furos:
        n = len(q)
        for j in range(nz + 1):
            y = y0 - compr * j / nz
            e = (F.y - y) / (F.y - y0)
            for p in q:
                vs.append((F.x + (p[0] - F.x) * e, y, F.z + (p[1] - F.z) * e))
                ax.append(j / nz)
        for j in range(nz):
            for i in range(n):
                fs.append((k + j * n + i, k + j * n + (i + 1) % n, k + (j + 1) * n + (i + 1) % n, k + (j + 1) * n + i))
        k += n * (nz + 1)
    m, nt, out = M.novo("mat_" + nome)
    x = nt.atrib("ao_longo").outputs["Fac"]
    f = nt.conta("POWER", nt.conta("SUBTRACT", 1.0, x), 1.9)
    pr = nt.no("ShaderNodeTexNoise", {"Vector": nt.no("ShaderNodeTexCoord").outputs["Object"], "Scale": .8, "Detail": 3}).outputs[0]
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", nt.conta("MULTIPLY", f, nt.faixa(pr, .3, .7, .55, 1.2)), forca)})
    tr = nt.no("ShaderNodeBsdfTransparent")
    ad = nt.no("ShaderNodeAddShader")
    nt.t.links.new(e.outputs[0], ad.inputs[0]); nt.t.links.new(tr.outputs[0], ad.inputs[1]); nt.t.links.new(ad.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    m["forca_no"] = [q.name for q in nt.t.nodes if q.type == "MATH"][-1]
    o = c.malha(nome, vs, fs, m, col="Efeitos")
    at = o.data.attributes.new("ao_longo", "FLOAT", "POINT")
    at.data.foreach_set("value", ax)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    return o


def monta():
    c = Cena("12_espaco", "Espaço Vanguarda", DUR, exposicao=.1)
    c.pos.update(bloom=.36, limiar=1.5, tam=.70, vinheta=.24, dispersao=.006)
    c.mundo("studio_small_09", .10, rot=1.0, fundo=(.002, .010, .020))
    b = Bloco(c, "espaco", None, prof=.42, mats_semente=None, mats_nome=None, prof_nome=.26, avanco=2.0)

    gesso = M.fosco("gesso", (.80, .82, .84), .75, .3)
    corte = M.fosco("corte", (.86, .90, .92), .55, .4)
    furos = recortes(b)
    par = placa(c, "Parede", furos, 34, 22, 0, ESPES, gesso, corte)

    # sala de trás: luz ciano intensa e difusa (a "névoa" de Turrell)
    fundo = c.plano("Fundo de luz", (60, 40), (0, 15, 0), (math.radians(90), 0, 0), M.emissor("ciclorama", (.30, .80, 1.0), 1.0))
    mf = fundo.data.materials[0]
    nivel = lambda t: .9 + 1.5 * A.suave(A.faixa(t, .2, 1.4)) + 1.2 * sum(A.queda(t - h, .30) for h in (1.58, 2.33, 3.59, 6.33, 7.59) if t >= h)
    A.anima(mf.node_tree, M.bsdf(mf).inputs[1].path_from_id("default_value"), nivel, DUR)
    c.area("Sol de tras", (-1.5, 13, 3.0), (0, 0, 0), (7, 5), 5200, (.72, .93, 1))
    fx = feixes(c, "Feixes", furos, -.01, 10.5, (-1.0, 14, 2.4), (.22, .74, 1.0), .16)
    c.forca_painel(fx, lambda t: nivel(t) / 2.0 * (1 - .55 * A.suave(A.faixa(t, 7.2, 9.0))))
    # frente: penumbra azul, com um rebatedor que acende na segunda metade
    fr = c.area("Penumbra", (5, -14, 6), (0, 0, 0), (9, 7), 900, (.35, .62, 1))
    A.anima(fr.data, "energy", lambda t: 700 + 2600 * A.suave(A.faixa(t, 5.6, 7.8)), DUR)
    ch = c.area("Rasante", (-11, -3.2, 5), (0, 0, 0), (1.5, 6), 1500, (.60, .86, 1))
    A.anima(ch.data, "energy", lambda t: 300 + 1400 * A.suave(A.faixa(t, 5.6, 7.6)), DUR)

    # ------------------------------------------------ os cheios: acrílico ciano leitoso + A e nome em azul profundo
    def acrilico(nome, cor, sss=.55, rug=.16):
        m, nt, out = M.novo(nome)
        p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": cor, "Roughness": rug, "Subsurface Weight": sss, "Subsurface Scale": .16, "Subsurface Radius": (.35, .8, 1.0),
                                               "Coat Weight": .7, "Coat Roughness": .04})
        nt.t.links.new(p.outputs[0], out.inputs[0])
        m["bsdf"] = p.name
        return m
    ciano = acrilico("acrilico_ciano", (.10, .58, .66))
    azul = acrilico("acrilico_azul", (.006, .022, .40), .15, .12)
    for k, o in b.todas().items():
        o.data.materials.clear()
        for _ in range(3):
            o.data.materials.append(azul if (k == "A" or k.startswith("n_")) else ciano)
    # saem dos negativos, um a cada tempo (1,25 s = dois tempos), voando para o observador
    sai = {"N": 5.07, "R": 5.38, "G": 5.70, "A3": 6.01, "V": 6.33, "U": 6.58, "D": 6.83, "A2": 7.08, "A": 7.59}
    for k, t0 in sai.items():
        o, base = b.o[k], b.base[k].copy()
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + 2.4 + (-.21 - 1.55 - 2.4) * A.sai(A.faixa(t, t0 - .55, t0 + .45), 2.6) + .10 * A.pulso(t - t0 - .3, 2.4, .25), base.z), DUR)
        A.visivel(o, [(0, False), (t0 - .55, True)])
    for i, (k, t0) in enumerate((("e", 8.22), ("s", 8.33), ("p", 8.52), ("c", 8.83), ("o", 8.96))):
        o, base = b.nome[k], b.base["n_" + k].copy()
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + 1.6 * (1 - A.mola(t - t0, 2.3, .5)), base.z), DUR)
        A.anima(o, "scale", lambda t, t0=t0: (max(.001, A.lim(A.mola(t - t0, 2.3, .6), 0, 1.4)),) * 3, DUR)
        A.visivel(o, [(0, False), (t0, True)])

    # ------------------------------------------------ câmera: atravessa a parede pelo A, dá meia-volta e retorna pelo U
    c.camera(26, f=.6)
    a = b.mundo("A")
    # a passagem é feita pela perna aberta do A (entre as hastes, abaixo da barra)
    porta = a + Matrix.Rotation(-math.radians(b.P["giro"]), 3, "Y") @ Vector((.02, 0, -.34))
    u = b.mundo("U") + Matrix.Rotation(-math.radians(b.P["giro"]), 3, "Y") @ Vector((0, 0, .18))
    kp = [(0, (6.5, -4.2, -3.0)), (1.58, (4.0, -7.6, -1.6)), (2.6, (.6, -8.2, .1)), (3.59, (porta.x + .1, -2.4, porta.z - .05)), (3.95, (porta.x, .2, porta.z)), (4.35, (porta.x - .2, 3.6, porta.z + .1)),
          (5.2, (2.4, 6.2, -.6)), (6.1, (6.6, 1.0, -7.4)), (6.75, (5.2, -5.6, -4.2)), (7.7, (1.2, -11.0, -.8)), (8.8, (0, -12.6, 0)), (11.8, (0, -11.9, 0))]
    ka = [(0, (-1.0, 0, .4)), (1.58, (-.3, 0, .2)), (2.6, (-.2, 0, .3)), (3.59, (porta.x, 3, porta.z)), (3.95, (porta.x - .1, 6, porta.z)), (4.35, (porta.x + 1.2, 7, porta.z)),
          (5.2, (.4, 0, .1)), (6.1, (0, .2, 0)), (6.75, (0, -.6, 0)), (7.7, (0, -1, 0)), (8.8, (0, -1, 0)), (11.8, (0, -1, 0))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, 14), (2.6, -8), (3.95, -24), (5.2, 10), (7.8, 0)]),
                   foco=lambda t: (0, -1.6, 0) if t > 6 else (0, 0, 0), lente=lambda t: A.trilha(t, [(0, 24), (2.6, 24), (3.95, 17), (5.4, 20), (8.8, 45), (11.8, 46)]), treme=.015)
    return c
