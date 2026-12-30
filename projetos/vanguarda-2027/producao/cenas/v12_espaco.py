"""12 · ESPAÇO VANGUARDA — "Vazio e cheio"

Arquitetura de luz: um monolito preto, invisível contra o preto, com o logotipo recortado de lado a
lado. Primeiro existe só o VAZIO, buracos em forma de letra por onde vaza luz sólida, ciano e anil
como em 2004; a câmera mergulha na luz por dentro do próprio A. No clarão, a parede vira uma porta
giratória: começa de costas, com o logotipo espelhado, e completa meia-volta enquanto os CHEIOS
deslizam para fora dos seus negativos. Ritmo de 1,25 s.
"""
import math

import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

from vg import anim as A
from vg import formas as F
from vg import luz, tipos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 11.8
AUDIO = (93.90, 11.77)
STORY = [.8, 1.9, 3.0, 3.75, 4.6, 5.4, 6.1, 7.2, 11.0]
ESPES = 1.1
CORTE = 4.2333          # 4,22 s da trilha: o quadro está todo tomado pela luz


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
    for a, bb in ar[:4]:                                      # contorno externo do bloco
        i, j = mapa[a], mapa[bb]
        fs.append((j, i, i + n, j + n))
        mi.append(0)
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
    f = nt.conta("POWER", nt.conta("SUBTRACT", 1.0, x), 3.0)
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
    c = Cena("12_espaco", "Espaço Vanguarda", DUR, exposicao=.05)
    c.pos.update(bloom=.36, limiar=1.5, tam=.70, vinheta=.30, dispersao=.006)
    c.mundo("studio_small_01", .05, rot=1.0)
    pivo = c.vazio("Pivo do monolito")
    b = Bloco(c, "espaco", None, prof=.42, mats_semente=None, mats_nome=None, prof_nome=.26, avanco=2.0, pai=pivo)
    A_, B_ = [(0, True), (CORTE, False)], [(0, False), (CORTE, True)]

    pedra = M.fosco("pedra_preta", (.0022, .0024, .0030), .62, .16)
    nt = M.NT(pedra.node_tree)
    q = nt.no("ShaderNodeTexNoise", {"Vector": M._coord(nt), "Scale": 1.3, "Detail": 9, "Roughness": .66}).outputs[0]
    poro = nt.no("ShaderNodeTexNoise", {"Vector": M._coord(nt), "Scale": 34, "Detail": 3}).outputs[0]
    nt.poe(M.bsdf(pedra), "Normal", nt.no("ShaderNodeBump", {"Strength": .18, "Distance": .02, "Height": nt.conta("ADD", q, nt.conta("MULTIPLY", poro, .35))}).outputs[0])
    corte = M.fosco("corte", (.42, .52, .60), .42, .5)
    furos = recortes(b)
    par = placa(c, "Parede", furos, 34, 22, 0, ESPES, pedra, corte)
    mono = placa(c, "Monolito", furos, 8.6, 6.8, 0, ESPES, pedra, corte)
    mono.parent = pivo
    A.visivel(par, A_)
    A.visivel(mono, B_)
    # segundo ato: a parede vira porta giratória. Começa de costas (logotipo espelhado) e completa meia-volta
    giro = lambda t: math.pi * (1 - A.vai_vem(A.faixa(t, CORTE - .1, 6.75), 2.6)) - .06 * A.pulso(t - 6.58, 1.1, .35)
    A.anima(pivo, "rotation_euler", lambda t: (0, 0, giro(t) if t >= CORTE else 0), DUR)

    # ------------------------------------------------ a luz mora DENTRO dos vazios: um núcleo por letra, nada atrás da parede
    anil = {"A", "N", "R", "A3"}
    CI, AN = (.20, .80, 1.0), (.16, .16, 1.0)
    batidas = (1.07, 1.58, 2.33, 3.59, 4.83, 6.33, 6.58, 7.59, 8.83)
    nivel = lambda t: .55 + 1.2 * A.suave(A.faixa(t, .2, 1.4)) + .9 * sum(A.queda(t - h, .26) for h in batidas if t >= h) - 1.15 * A.suave(A.faixa(t, 8.0, 9.8))
    ordem = {k: i for i, k in enumerate(("V", "G", "D", "A", "U", "A3", "N", "A2", "R"))}
    for k in ordem:
        lacos = [f for q_, f in furos if q_ == k]
        cor = AN if k in anil else CI
        m, nt, out = M.novo("nucleo_" + k)
        co = nt.no("ShaderNodeTexCoord").outputs["Object"]
        fum = nt.no("ShaderNodeTexNoise", {"Vector": co, "Scale": .9, "Detail": 3}).outputs[0]
        em = nt.no("ShaderNodeEmission", {"Color": nt.mistura(nt.faixa(fum, .35, .65, .30, .75), (*cor, 1), (.80, .97, 1, 1)), "Strength": 1.0})
        nt.t.links.new(em.outputs[0], out.inputs[0])
        t_on = .10 + .115 * ordem[k]                         # as letras acendem uma a uma, como janelas
        A.anima(nt.t, em.inputs[1].path_from_id("default_value"), lambda t, t_on=t_on: 1.35 * nivel(t) * A.suave(A.faixa(t, t_on, t_on + .22))
                + (7.0 * A.entra(A.faixa(t, 3.62, CORTE), 2) if t < CORTE else 5.0 * A.queda(t - CORTE, .16)), DUR)
        nu = F.prisma(c, "Nucleo " + k, lacos, ESPES * .52, ESPES * .56, [m, m], col="Efeitos")
        nu.parent = pivo
        nu.visible_shadow = False
    grupos = (("Feixes ciano", [f for f in furos if f[0] not in anil], (.10, .62, .95)), ("Feixes anil", [f for f in furos if f[0] in anil], (.13, .11, 1.0)))
    for nome_, fu, cor in grupos:
        fx = feixes(c, nome_, fu, -.01, 7.0, (-1.0, 9.5, 2.0), cor, .115)
        c.forca_painel(fx, lambda t: A.suave(A.faixa(t, .3, 1.3)) * nivel(t) / 1.6 * (1 - .985 * A.suave(A.faixa(t, 2.30, 3.25))) if t < CORTE else .30 * A.suave(A.faixa(t, 6.7, 7.8)) * (1 - A.suave(A.faixa(t, 8.9, 10.2))))      # recolhem: a assinatura fica no preto
        fx.parent = pivo
        ft = feixes(c, nome_ + " (verso)", [(k, f) for k, f in fu], ESPES + .01, -5.0, (.8, ESPES - 9.5, -1.4), cor, .20)
        c.forca_painel(ft, lambda t: 0.0 if t < CORTE else .9 * (1 - A.suave(A.faixa(t, 4.75, 5.35))))
        ft.parent = pivo
    # frente: penumbra; no segundo ato um refletor rasante modela a pedra e os cheios
    fr = c.area("Penumbra", (5, -14, 6), (0, 0, 0), (9, 7), 700, (.30, .55, 1))
    A.anima(fr.data, "energy", lambda t: 160 if t < CORTE else 160 + 700 * A.suave(A.faixa(t, 5.2, 7.4)), DUR)
    ch = c.area("Rasante", (-9, -4.6, 5.5), (0, 0, 0), (1.2, 4), 1500, (.70, .90, 1))
    A.anima(ch.data, "energy", lambda t: 90 if t < CORTE else 200 + 620 * A.suave(A.faixa(t, 4.8, 6.9)), DUR)
    c.so_ilumina([fr, ch], list(b.todas().values()), "Cheios")
    L = luz.degrade(c, .85, cores=((.92, .98, 1), (.60, .85, 1), (1, 1, 1)), centro=(0, -1.6, 0))
    luz.acende(c, L, lambda t: 0 if t < CORTE else A.suave(A.faixa(t, 5.8, 7.6)))
    c.so_ilumina(L, list(b.todas().values()), "Letras")

    # ------------------------------------------------ os cheios: acrílico ciano de quina branca + A e nome em azul profundo
    def acrilico(nome, cor, sss=.55, rug=.16):
        m, nt, out = M.novo(nome)
        p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": cor, "Roughness": rug, "Subsurface Weight": sss, "Subsurface Scale": .16, "Subsurface Radius": (.35, .8, 1.0),
                                               "Coat Weight": .8, "Coat Roughness": .03})
        nt.t.links.new(p.outputs[0], out.inputs[0])
        m["bsdf"] = p.name
        return m
    ciano, branco = acrilico("acrilico_ciano", (.02, .46, .62)), acrilico("quina_branca", (.80, .95, 1.0), .3, .10)
    azul, azul_q = acrilico("acrilico_azul", (.006, .045, .85), .25, .10), acrilico("quina_azul", (.22, .50, 1.0), .2, .08)
    p_ = M.bsdf(azul)
    p_.inputs["Emission Color"].default_value, p_.inputs["Emission Strength"].default_value = (.004, .035, 1.0, 1), .42      # acrílico aceso por dentro: lê no preto
    azul.cycles.emission_sampling = "NONE"
    # os cheios saem de dentro da luz e a trazem nas arestas: o acrílico conduz e devolve pela quina
    for mt, cor_q, f0 in ((branco, (.42, .90, 1.0), .45), (azul_q, (.16, .42, 1.0), .60)):
        q_ = M.bsdf(mt)
        q_.inputs["Emission Color"].default_value = (*cor_q, 1)
        mt.cycles.emission_sampling = "NONE"
        A.anima(mt.node_tree, q_.inputs["Emission Strength"].path_from_id("default_value"),
                lambda t, f0=f0: f0 * (.35 + .65 * A.suave(A.faixa(t, 5.4, 7.2)) + .8 * A.queda(t - 8.96, .5) * (t >= 8.96)), DUR)
    for k, o in b.todas().items():
        escuro = k == "A" or k.startswith("n_")
        M.troca(o, (azul, azul_q, azul) if escuro else (ciano, branco, ciano))
    # saem dos negativos enquanto a porta ainda gira: a paralaxe mostra a extrusão nascendo
    sai = {"N": 5.45, "R": 5.62, "G": 5.80, "A3": 5.98, "V": 6.15, "U": 6.33, "D": 6.58, "A2": 7.08, "A": 7.59}
    for k, t0 in sai.items():
        o, base = b.o[k], b.base[k].copy()
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + 2.2 + (-.21 - 1.55 - 2.2) * A.sai(A.faixa(t, t0 - .45, t0 + .45), 2.6) + .10 * A.pulso(t - t0 - .3, 2.4, .25), base.z), DUR)
        A.visivel(o, [(0, False), (t0 - .45, True)])
    for k, t0 in (("e", 8.22), ("s", 8.33), ("p", 8.52), ("c", 8.83), ("o", 8.96)):
        o, base = b.nome[k], b.base["n_" + k].copy()
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + 1.6 * (1 - A.mola(t - t0, 2.3, .5)), base.z), DUR)
        A.anima(o, "scale", lambda t, t0=t0: (max(.001, A.lim(A.mola(t - t0, 2.3, .6), 0, 1.4)),) * 3, DUR)
        A.visivel(o, [(0, False), (t0, True)])

    # ------------------------------------------------ câmera: atravessa a parede por dentro do A; no clarão, passa a esperar a porta girar
    c.camera(26, f=.6)
    a = b.mundo("A")
    porta = a + Matrix.Rotation(-math.radians(b.P["giro"]), 3, "Y") @ Vector((.02, 0, -.34))
    k1 = [(0, (6.5, -4.2, -3.0)), (1.58, (4.0, -7.6, -1.6)), (2.6, (.6, -8.2, .1)), (3.59, (porta.x + .1, -2.6, porta.z - .05)), (4.02, (porta.x, -.75, porta.z)), (CORTE, (porta.x, .45, porta.z))]
    a1 = [(0, (-1.0, 0, .4)), (1.58, (-.3, 0, .2)), (2.6, (-.2, 0, .3)), (3.59, (porta.x, 3, porta.z)), (4.02, (porta.x - .1, 6, porta.z)), (CORTE, (porta.x, 14, porta.z))]
    k2 = [(CORTE, (0, -4.5, .2)), (4.9, (1.2, -10.8, -.9)), (5.9, (2.6, -12.4, -1.5)), (7.0, (1.1, -12.4, -.7)), (8.6, (0, -12.7, 0)), (11.8, (0, -11.9, 0))]
    a2 = [(CORTE, (0, 0, 0)), (5.9, (0, 0, 0)), (7.0, (0, -1, 0)), (11.8, (0, -1, 0))]
    c.anima_camera(lambda t: A.spline(t, k1 if t < CORTE - 1e-4 else k2), lambda t: A.spline(t, a1 if t < CORTE - 1e-4 else a2),
                   lambda t: A.trilha(t, [(0, 14), (2.6, -8), (CORTE - .01, -24)]) if t < CORTE - 1e-4 else A.trilha(t, [(CORTE, 9), (5.9, 5), (8.0, 0)]),
                   foco=lambda t: (0, -1.6, 0) if t > 6 else (0, 0, 0),
                   lente=lambda t: A.trilha(t, [(0, 24), (2.6, 24), (CORTE - .01, 16)]) if t < CORTE - 1e-4 else A.trilha(t, [(CORTE, 30), (5.2, 36), (8.6, 45), (11.8, 46)]), treme=.015, cortes=(CORTE,))
    c.recentra(7.0, 8.6, dy=-.07)
    return c
