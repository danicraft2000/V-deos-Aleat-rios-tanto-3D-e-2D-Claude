"""11 · VANGUARDA INVERNO — "Geada"

Macrofotografia de laboratório: a geada cresce em frentes dendríticas sobre o alumínio, no ritmo
dos graves da trilha. A câmera recua por dentro do hexágono de um cristal de neve (cada cristal é
gerado por regra de ramificação a 60°, nenhum igual ao outro). O V e o nome são blocos de gelo
turquesa, com índice de refração do gelo (1,31) e absorção por espessura.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import geo, luz
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 7.25
AUDIO = (86.55, 7.21)
STORY = [.35, 1.2, 2.1, 2.9, 3.6, 4.5, 5.2, 6.6]


def cristal(semente, esp=.022):
    """Dendrita hexagonal: braço principal + ramos a 60°, simetria sêxtupla. Lista de barras chanfradas."""
    r = np.random.default_rng(semente)
    bars = []
    w0 = r.uniform(.040, .062)
    n = r.integers(4, 7)
    bars.append(((0.0, 0.0), (1.0, 0.0), w0, w0 * .35))
    pos = np.sort(r.uniform(.26, .93, n))
    for p in pos:
        L = (1 - p) * r.uniform(.45, .95) * (.75 if p < .4 else 1)
        w = w0 * r.uniform(.55, .85)
        for s in (-1, 1):
            a = math.radians(60) * s
            q = (p + L * math.cos(a), L * math.sin(a))
            bars.append(((p, 0), q, w, w * .3))
            if L > .30:
                for u in (.45, .72):
                    m = (p + L * u * math.cos(a), L * u * math.sin(a))
                    l2 = L * (1 - u) * .7
                    bars.append((m, (m[0] + l2, m[1]), w * .7, w * .25))
    vs, fs = [], []
    raio_hex = r.uniform(.13, .22)
    k = 0
    for j in range(6):
        R = np.array([[math.cos(j * math.pi / 3), -math.sin(j * math.pi / 3)], [math.sin(j * math.pi / 3), math.cos(j * math.pi / 3)]])
        for i, (a, b, w1, w2) in enumerate(bars):
            a, b = np.array(a), np.array(b)
            if i == 0:
                a = np.array((raio_hex * .9, 0.0))
            d = (b - a) / max(1e-6, np.linalg.norm(b - a))
            nn = np.array((-d[1], d[0]))
            tip = b + d * w2 * 1.2
            pts = [a - nn * w1 / 2, b - nn * w2 / 2, tip, b + nn * w2 / 2, a + nn * w1 / 2]
            e = esp * (1 - .012 * (i + 3 * j)) * (1.0 if i == 0 else .72)
            P = [R @ q for q in pts]
            c0 = R @ (a + (b - a) * .1)
            # crista central: dá facetas de cristal em vez de chapa
            vs += [(q[0], -e / 2 * .35, q[1]) for q in P] + [(q[0], e / 2 * .35, q[1]) for q in P]
            m1, m2 = R @ a, R @ b
            vs += [(m1[0], -e, m1[1]), (m2[0], -e * .7, m2[1]), (m1[0], e, m1[1]), (m2[0], e * .7, m2[1])]
            f = k
            fs += [(f, f + 1, f + 11, f + 10), (f + 1, f + 2, f + 11), (f + 2, f + 3, f + 11), (f + 3, f + 4, f + 10, f + 11), (f + 4, f, f + 10),
                   (f + 6, f + 5, f + 12, f + 13), (f + 7, f + 6, f + 13), (f + 8, f + 7, f + 13), (f + 9, f + 8, f + 13, f + 12), (f + 5, f + 9, f + 12)]
            fs += [(f + i_ + 5, f + (i_ + 1) % 5 + 5, f + (i_ + 1) % 5, f + i_) for i_ in range(5)]
            k += 14
    # anel hexagonal central
    for raio, wa in ((raio_hex, .03), (raio_hex * 1.9, .016)):
        for j in range(6):
            a0, a1 = j * math.pi / 3, (j + 1) * math.pi / 3
            q = [(raio - wa, a0), (raio + wa, a0), (raio + wa, a1), (raio - wa, a1)]
            f = k
            for y in (-esp * .5, esp * .5):
                vs += [(rr * math.cos(t), y, rr * math.sin(t)) for rr, t in q]
            fs += [(f, f + 1, f + 2, f + 3), (f + 7, f + 6, f + 5, f + 4), (f, f + 4, f + 5, f + 1), (f + 2, f + 6, f + 7, f + 3)]
            k += 8
    return vs, fs


def metal_geada(nome, base_rug=.24):
    """Alumínio escovado + geada com frente de crescimento animável (nó 'cresce')."""
    m, nt, out = M.novo(nome)
    n, k = M.CONDUTORES["aluminio"]
    v, nor = M._escovado(nt, "x", 1.0, .25)
    met = nt.no("ShaderNodeBsdfMetallic", {"IOR": n, "Extinction": k, "Roughness": nt.conta("ADD", base_rug, nt.conta("MULTIPLY", v, .05)), "Normal": nor},
                fresnel_type="PHYSICAL_CONDUCTOR")
    cresce = nt.no("ShaderNodeValue")
    cresce.name = "cresce"
    P = nt.no("ShaderNodeNewGeometry").outputs["Position"]
    dom = nt.no("ShaderNodeTexNoise", {"Vector": P, "Scale": 2.2, "Detail": 2}).outputs[1]
    Pd = nt.vet("ADD", P, nt.vet("SCALE", nt.vet("SUBTRACT", dom, (.5, .5, .5)), esc=.55))
    # penas de gelo: ruído muito esticado, com a direção girando por região
    pena = nt.no("ShaderNodeTexNoise", {"Vector": nt.no("ShaderNodeMapping", {"Vector": Pd, "Rotation": (0, .9, 0), "Scale": (3.0, 1, 26)}).outputs[0], "Scale": 1, "Detail": 5, "Roughness": .7}).outputs[0]
    pena2 = nt.no("ShaderNodeTexNoise", {"Vector": nt.no("ShaderNodeMapping", {"Vector": Pd, "Rotation": (0, -.45, 0), "Scale": (3.4, 1, 30)}).outputs[0], "Scale": 1, "Detail": 5, "Roughness": .7}).outputs[0]
    mac = nt.no("ShaderNodeTexNoise", {"Vector": P, "Scale": 1.1, "Detail": 3}).outputs[0]
    pn = nt.conta("MAXIMUM", pena, pena2)
    x, _, z = (nt.no("ShaderNodeSeparateXYZ", {0: P}).outputs[i] for i in range(3))
    d = nt.conta("ADD", nt.conta("MULTIPLY", nt.conta("ADD", x, 2.2), .20), nt.conta("MULTIPLY", nt.conta("ADD", z, 1.6), -.10))
    campo = nt.conta("ADD", nt.conta("ADD", d, nt.conta("MULTIPLY", mac, .55)), nt.conta("MULTIPLY", pn, -.95))
    masc = nt.faixa(nt.conta("SUBTRACT", cresce.outputs[0], campo), 0, .10, 0, 1, "SMOOTHSTEP")
    alt = nt.conta("ADD", nt.conta("MULTIPLY", pn, 1.0), nt.conta("MULTIPLY", masc, .7))
    grao = nt.no("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 95})
    b1 = nt.no("ShaderNodeBump", {"Strength": .85, "Distance": .03, "Height": nt.conta("ADD", alt, nt.conta("MULTIPLY", grao.outputs[0], .22))})
    # cada grão tem normal própria: é o que faz a geada cintilar quando a luz anda
    cint = nt.vet("NORMALIZE", nt.vet("ADD", b1.outputs[0], nt.vet("SCALE", nt.vet("SUBTRACT", grao.outputs[1], (.5, .5, .5)), esc=.9)))
    gelo = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": (.70, .84, .97), "Roughness": .42, "Normal": b1.outputs[0], "Subsurface Weight": .35,
                                              "Subsurface Scale": .05, "Subsurface Radius": (.5, .8, 1.0), "IOR": 1.31, "Coat Weight": .5, "Coat Roughness": .10})
    nt.poe(gelo, "Coat Normal", cint)
    mx = nt.no("ShaderNodeMixShader", {0: nt.conta("MULTIPLY", masc, nt.faixa(pn, .36, .56, .55, 1.0))})
    nt.t.links.new(met.outputs[0], mx.inputs[1])
    nt.t.links.new(gelo.outputs[0], mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    m["bsdf"] = met.name
    return m


def gelo_macico(nome, cor=(.55, .93, .95), abs_=(.10, .72, .78), dens=1.7):
    m = M.vidro(nome, cor=cor, ior=1.31, dispersao=.4, abbe=40, absorve=abs_, densidade=dens, sombra=1.0)
    nt = M.NT(m.node_tree)
    p = M.bsdf(m)
    P = nt.no("ShaderNodeTexCoord").outputs["Object"]
    n1 = nt.no("ShaderNodeTexNoise", {"Vector": P, "Scale": 3.2, "Detail": 4, "Distortion": 1.2}).outputs[0]
    tr = nt.no("ShaderNodeTexVoronoi", {"Vector": nt.vet("ADD", P, nt.vet("SCALE", nt.no("ShaderNodeTexNoise", {"Vector": P, "Scale": 5}).outputs[1], esc=.25)), "Scale": 3.4}, feature="DISTANCE_TO_EDGE").outputs[0]
    h = nt.conta("ADD", nt.conta("MULTIPLY", n1, .7), nt.conta("MULTIPLY", nt.faixa(tr, 0, .05, 1, 0), .5))
    nt.poe(p, "Normal", nt.no("ShaderNodeBump", {"Strength": .45, "Distance": .06, "Height": h}).outputs[0])
    nt.poe(p, "Roughness", nt.faixa(n1, .40, .65, .02, .24))
    nt.poe(p, "Emission Color", (.05, .62, .72))
    nt.poe(p, "Emission Strength", nt.conta("ADD", .07, nt.conta("MULTIPLY", nt.faixa(tr, 0, .035, 1, 0), .35)))
    m.cycles.emission_sampling = "NONE"
    return m


def monta():
    c = Cena("11_inverno", "Vanguarda Inverno", DUR, exposicao=.1)
    c.pos.update(bloom=.42, limiar=1.25, tam=.62, vinheta=.32, dispersao=.012)
    luz.estudio(c, frente=.42, lateral=7, topo=6, amb=.30, cor_e=(.70, .84, 1), cor_d=(.55, .72, 1), cor_f=(.85, .93, 1), fundo=(.0015, .004, .011))
    met = metal_geada("aluminio_geada")
    bis = metal_geada("bisel_geada", .10)
    gelo = gelo_macico("gelo_turquesa")
    gelo_n = gelo_macico("gelo_nome", (.45, .92, .98), (.05, .60, .80), 2.6)
    b = Bloco(c, "inverno", [met, bis, bis], prof=.38, mats_semente=[gelo] * 3, mats_nome=[gelo_n] * 3, prof_nome=.26, avanco=.34)
    luz.desalinha(b, 1.4, 10)
    L = luz.degrade(c, 1.35, cores=((.90, .96, 1), (.62, .80, 1), (1, 1, 1)))
    cont = c.area("Contra turquesa", (-1.0, 2.8, 1.2), (-.6, 0, 1.0), (2.6, 1.4), 380, (.25, .92, 1.0))
    c.area("Contra violeta", (2.6, 3.0, -1.6), (1.0, 0, -.6), (2.4, 1.6), 300, (.45, .42, 1.0))

    # crescimento em degraus: a cada grave a frente de gelo dá um bote
    degraus = [(.13, .16), (1.39, .24), (2.39, .24), (2.77, .30), (4.13, .30), (4.92, .22)]
    cresce = lambda t: -.42 + .06 * t + sum(v * A.expo_sai(A.faixa(t, t0, t0 + .9)) for t0, v in degraus)
    for m in (met, bis):
        nd = m.node_tree.nodes["cresce"]
        A.anima(m.node_tree, nd.outputs[0].path_from_id("default_value"), cresce, DUR)
    corre = c.area("Vela", (-4, -2.6, 1.6), (0, 0, 0), (.35, .35), 150, (1, 1, 1))
    A.anima(corre, "location", lambda t: (3.4 * math.sin(t * 1.15 - 1.2), -2.4, 1.9 * math.cos(t * .9)), DUR)

    # ------------------------------------------------ nome em gelo: brota facetado
    for i, k in enumerate(("i", "n", "e", "r", "n2", "o")):
        o, base = b.nome[k], b.base["n_" + k].copy()
        t0 = 4.13 + i * .13
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + .12 * (1 - A.mola(t - t0, 3, .5)), base.z), DUR)

        def esc(t, t0=t0):
            x = A.faixa(t, t0, t0 + .42)
            q = math.floor(x * 5) / 5 + .2 * A.sai((x * 5) % 1, 3) if x < 1 else 1.0
            return (max(.001, min(1, .55 + .45 * q)), max(.001, q), max(.001, q))
        A.anima(o, "scale", esc, DUR)
        A.visivel(o, [(0, False), (t0, True)])

    # ------------------------------------------------ cristais de neve
    mc, nt, out = M.novo("cristal_neve")
    fr = nt.no("ShaderNodeFresnel", {"IOR": 1.45}).outputs[0]
    gl = nt.no("ShaderNodeBsdfGlossy", {"Color": (.92, .97, 1), "Roughness": .08})
    tl = nt.no("ShaderNodeBsdfTranslucent", {"Color": (.55, .74, .95)})
    df = nt.no("ShaderNodeBsdfDiffuse", {"Color": (.42, .58, .80)})
    tr = nt.no("ShaderNodeBsdfTransparent", {"Color": (.80, .90, 1)})
    m1 = nt.no("ShaderNodeMixShader", {0: .5}); nt.t.links.new(tl.outputs[0], m1.inputs[1]); nt.t.links.new(df.outputs[0], m1.inputs[2])
    m2 = nt.no("ShaderNodeMixShader", {0: .42}); nt.t.links.new(m1.outputs[0], m2.inputs[1]); nt.t.links.new(tr.outputs[0], m2.inputs[2])
    m3 = nt.no("ShaderNodeMixShader", {0: nt.conta("ADD", nt.conta("MULTIPLY", fr, 1.0), .12)}); nt.t.links.new(m2.outputs[0], m3.inputs[1]); nt.t.links.new(gl.outputs[0], m3.inputs[2])
    nt.t.links.new(m3.outputs[0], out.inputs[0])
    col = c.colecao("Cristais")
    for i in range(9):
        vs, fs = cristal(40 + i)
        o = c.malha(f"cristal{i}", vs, fs, mc, suave=False)
        for q in list(o.users_collection):
            q.objects.unlink(o)
        col.objects.link(o)
        o.hide_render = True
    col.hide_render = True
    r = np.random.default_rng(17)
    n = 150
    P = np.c_[r.uniform(-7, 7, n), r.uniform(-8.5, 5.5, n), r.uniform(-4.5, 6.5, n)]
    s = np.where(P[:, 1] < -5, r.uniform(.05, .16, n), r.uniform(.09, .34, n))
    # corredor livre na frente do bloco, para a assinatura respirar
    livre = (np.abs(P[:, 0]) < 2.9) & (P[:, 1] < -.6) & (P[:, 1] > -8.2)
    s[livre & (r.random(n) < .78)] *= .22
    pts = geo.nuvem_pontos(c, "Nevasca", P, dict(tm=s, ini=r.uniform(-math.pi, math.pi, (n, 3)), vv=r.uniform(-1, 1, (n, 3)), qual=r.integers(0, 9, n).astype(float)), col="Efeitos")
    g = geo.GN("GN Neve")
    t = g.tempo
    _, nv = g.ruido(g.posicao(), .35, 1.0, w=g.conta("MULTIPLY", t, .35))
    dsl = g.vet("ADD", g.vet("SCALE", (.10, .16, -.52), esc=t), g.vet("SCALE", g.vet("SUBTRACT", nv, (.5, .5, .5)), esc=1.1))
    rot = g.vet("ADD", g.atr("ini", "FLOAT_VECTOR"), g.vet("SCALE", g.atr("vv", "FLOAT_VECTOR"), esc=g.conta("MULTIPLY", t, .9)))
    g.fim(g.instancia(g.move(g.ent, desl=dsl), g.colecao(col), escala=g.atr("tm"), rot=g.rotor(rot), escolhe=g.atr("qual")), pts)
    # o cristal-portal: a câmera passa pelo hexágono central
    vs, fs = cristal(77)
    portal = c.malha("Cristal portal", vs, fs, mc, suave=False, col="Efeitos")

    # ------------------------------------------------ câmera: trilho de macro -> recuo pelo portal
    c.camera(70, f=.2)
    N, R_ = b.mundo("N"), b.mundo("U")
    kp = [(0, (N.x - .75, -1.55, N.z - .75)), (1.39, (N.x - .15, -1.75, N.z - .15)), (2.2, (R_.x + .7, -2.1, R_.z + .55)), (2.77, (R_.x + .5, -2.8, R_.z + .40)),
          (3.5, (.25, -6.4, .25)), (4.13, (.05, -9.7, .05)), (7.25, (0, -9.1, 0))]
    ka = [(0, (N.x - .20, 0, N.z - .35)), (1.39, (N.x + .10, 0, N.z + .10)), (2.2, (R_.x + .1, 0, R_.z + .1)), (2.77, (.0, 0, .1)), (3.5, (0, 0, 0)), (7.25, (0, 0, 0))]
    pos = lambda t: Vector(A.spline(t, kp))
    A.anima(portal, "location", lambda t: tuple(Vector((.17, -5.35, .20))), DUR)
    A.anima(portal, "scale", lambda t: (2.6, 2.6, 2.6), DUR)
    A.anima(portal, "rotation_euler", lambda t: (.10 * math.sin(t), .55 * t, .12 * math.cos(t * .8)), DUR)
    A.visivel(portal, [(0, True), (3.95, False)])
    c.anima_camera(pos, lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, -20), (1.39, -8), (2.4, 14), (4.1, 0)]),
                   foco=lambda t: (0, -.02, 0), lente=lambda t: A.trilha(t, [(0, 70), (2.77, 52), (4.13, 43), (7.25, 43)]),
                   fstop=lambda t: A.trilha(t, [(0, .16), (2.6, .16), (4.2, .34)]), treme=.006)
    return c
