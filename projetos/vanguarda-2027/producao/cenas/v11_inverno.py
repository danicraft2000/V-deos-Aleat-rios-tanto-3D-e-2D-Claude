"""11 · VANGUARDA INVERNO — "Geada"

Macrofotografia de laboratório: a geada cresce em frentes dendríticas sobre o alumínio, no ritmo dos
graves da trilha, em três macros de corte seco. A câmera recua por dentro do hexágono de um cristal de
neve (cada cristal é gerado por regra de ramificação a 60°, nenhum igual ao outro). O V e o nome são
blocos de gelo turquesa, com índice de refração do gelo (1,31) e absorção por espessura. Na assinatura o
gelo estala com a trilha e as trincas acendem por dentro, como no fenômeno real da fratoluminescência; a
pancada final solta a geada das letras em pó que cintila.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import geo, luz, recursos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 7.25
AUDIO = (86.55, 7.21)
STORY = [.35, 1.2, 2.1, 2.9, 3.6, 4.5, 5.2, 5.9, 6.4]
ESTALOS = ((4.92, .75), (5.14, .45), (5.63, .70), (6.31, 1.0), (6.55, .85))      # acentos da trilha em que o gelo trinca (s, força)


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


def metal_geada(nome, base_rug=.22):
    """Alumínio escovado sobre o qual a geada cresce de verdade: a textura guarda o instante em que
    cada ponto congela, e o nó 'cresce' (animado) é o relógio dessa frente."""
    m, nt, out = M.novo(nome)
    n, k = M.CONDUTORES["aluminio"]
    v, nor = M._escovado(nt, "x", 1.0, .25)
    met = nt.no("ShaderNodeBsdfMetallic", {"IOR": n, "Extinction": k, "Roughness": nt.conta("ADD", base_rug, nt.conta("MULTIPLY", v, .05)), "Normal": nor},
                fresnel_type="PHYSICAL_CONDUCTOR")
    cresce = nt.no("ShaderNodeValue")
    cresce.name = "cresce"
    P = nt.no("ShaderNodeTexCoord").outputs["Object"]
    s = nt.no("ShaderNodeSeparateXYZ", {0: P})
    acaso = nt.no("ShaderNodeObjectInfo").outputs["Random"]
    # as laterais recebem a mesma pena, dobrada na quina (cisalhamento em y)
    uv = nt.no("ShaderNodeCombineXYZ", {0: nt.conta("ADD", s.outputs[0], nt.conta("MULTIPLY", s.outputs[1], .8)),
                                        1: nt.conta("ADD", s.outputs[2], nt.conta("MULTIPLY", s.outputs[1], .8))}).outputs[0]
    uv = nt.vet("ADD", nt.vet("SCALE", uv, esc=1 / 1.45), nt.vet("SCALE", nt.no("ShaderNodeCombineXYZ", {0: acaso, 1: nt.conta("MULTIPLY", acaso, 3.7)}).outputs[0], esc=5.3))
    im = [nt.no("ShaderNodeTexImage", {"Vector": uv}, image=recursos.textura(q), interpolation="Cubic", extension="REPEAT") for q in ("geada_tempo.png", "geada_altura.png")]
    tempo, alt = im[0].outputs[0], im[1].outputs[0]
    relogio = nt.conta("SUBTRACT", cresce.outputs[0], nt.conta("MULTIPLY", acaso, .10))
    masc = nt.faixa(nt.conta("SUBTRACT", relogio, tempo), 0, .035, 0, 1, "SMOOTHSTEP")
    grao = nt.no("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 120})
    rel = nt.conta("MULTIPLY", masc, nt.conta("ADD", alt, nt.conta("MULTIPLY", grao.outputs[0], .10)))
    b1 = nt.no("ShaderNodeBump", {"Strength": .9, "Distance": .022, "Height": rel}).outputs[0]
    # cada grão tem normal própria: é o que faz a geada cintilar quando a luz anda
    cint = nt.vet("NORMALIZE", nt.vet("ADD", b1, nt.vet("SCALE", nt.vet("SUBTRACT", grao.outputs[1], (.5, .5, .5)), esc=1.1)))
    neve = nt.no("ShaderNodeBsdfDiffuse", {"Color": nt.rampa(alt, [(.08, (.16, .25, .46)), (.36, (.50, .64, .88)), (.90, (.90, .95, 1.0))]), "Normal": b1})
    brilho = nt.no("ShaderNodeBsdfGlossy", {"Color": (.86, .94, 1), "Roughness": .16, "Normal": cint})
    gelo = nt.no("ShaderNodeMixShader", {0: .20})
    nt.t.links.new(neve.outputs[0], gelo.inputs[1])
    nt.t.links.new(brilho.outputs[0], gelo.inputs[2])
    mx = nt.no("ShaderNodeMixShader", {0: nt.conta("MULTIPLY", masc, nt.faixa(alt, .10, .40, .30, .98))})
    nt.t.links.new(met.outputs[0], mx.inputs[1])
    nt.t.links.new(gelo.outputs[0], mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    m["bsdf"] = met.name
    return m


def gelo_macico(nome, cor=(.55, .93, .95), abs_=(.10, .72, .78), dens=1.7, brilho=.13):
    m = M.vidro(nome, cor=cor, ior=1.31, dispersao=0.0, absorve=abs_, densidade=dens, sombra=1.0)
    nt = M.NT(m.node_tree)
    p = M.bsdf(m)
    P = nt.no("ShaderNodeTexCoord").outputs["Object"]
    n1 = nt.no("ShaderNodeTexNoise", {"Vector": P, "Scale": 3.2, "Detail": 4, "Distortion": 1.2}).outputs[0]
    tr = nt.no("ShaderNodeTexVoronoi", {"Vector": nt.vet("ADD", P, nt.vet("SCALE", nt.no("ShaderNodeTexNoise", {"Vector": P, "Scale": 5}).outputs[1], esc=.25)), "Scale": 3.4}, feature="DISTANCE_TO_EDGE").outputs[0]
    h = nt.conta("ADD", nt.conta("MULTIPLY", n1, .7), nt.conta("MULTIPLY", nt.faixa(tr, 0, .05, 1, 0), .5))
    nt.poe(p, "Normal", nt.no("ShaderNodeBump", {"Strength": .45, "Distance": .06, "Height": h}).outputs[0])
    nt.poe(p, "Roughness", nt.faixa(n1, .40, .65, .02, .24))
    nt.poe(p, "Emission Color", (.01, .42, .62))
    # o estalo: a luz nasce num ponto e corre pelas trincas ('frente' é o raio já percorrido, 'estalo' a força)
    luz_, frente = nt.no("ShaderNodeValue"), nt.no("ShaderNodeValue")
    luz_.name, frente.name = "estalo", "frente"
    luz_.outputs[0].default_value = 0.0
    onda = nt.faixa(nt.conta("SUBTRACT", frente.outputs[0], nt.vet("DISTANCE", P, (.10, -.1, -.30))), 0, .16, 0, 1, "SMOOTHSTEP")
    fenda = nt.conta("ADD", nt.conta("MULTIPLY", nt.faixa(tr, 0, .026, 1, 0), 3.6), nt.conta("MULTIPLY", nt.faixa(tr, 0, .16, 1, 0), .12))
    fixo = nt.conta("ADD", brilho, nt.conta("MULTIPLY", nt.faixa(tr, 0, .035, 1, 0), .45))
    nt.poe(p, "Emission Strength", nt.conta("ADD", fixo, nt.conta("MULTIPLY", nt.conta("MULTIPLY", fenda, onda), luz_.outputs[0])))
    m.cycles.emission_sampling = "NONE"
    return m


def monta():
    c = Cena("11_inverno", "Vanguarda Inverno", DUR, exposicao=.1)
    c.pos.update(bloom=.42, limiar=1.25, tam=.62, vinheta=.32, dispersao=.012)
    luz.estudio(c, frente=.34, lateral=6, topo=5, amb=.22, cor_e=(.70, .84, 1), cor_d=(.55, .72, 1), cor_f=(.85, .93, 1))
    met = metal_geada("aluminio_geada")
    bis = metal_geada("bisel_geada", .10)
    gelo = gelo_macico("gelo_turquesa")
    gelo_n = gelo_macico("gelo_nome", (.45, .92, .98), (.05, .60, .80), 2.2, .42)
    b = Bloco(c, "inverno", [met, bis, bis], prof=.38, mats_semente=[gelo] * 3, mats_nome=[gelo_n] * 3, prof_nome=.26, avanco=.34)
    luz.desalinha(b, 1.4, 10)
    L = luz.degrade(c, .46, cores=((.86, .93, 1), (.52, .70, 1), (.92, .95, 1)))
    cont = c.area("Contra turquesa", (-1.0, 2.8, 1.2), (-.6, 0, 1.0), (2.6, 1.4), 20, (.20, .80, 1.0))
    c.area("Contra violeta", (2.6, 3.0, -1.6), (1.0, 0, -.6), (2.4, 1.6), 160, (.45, .42, 1.0))

    # crescimento em degraus: a cada grave a frente de gelo dá um bote
    degraus = [(.13, .26), (1.39, .22), (2.39, .16), (2.77, .08), (4.13, .12), (4.92, .10)]
    cresce = lambda t: .03 + .035 * t + sum(v * A.expo_sai(A.faixa(t, t0, t0 + 1.0)) for t0, v in degraus)
    for m in (met, bis):
        nd = m.node_tree.nodes["cresce"]
        A.anima(m.node_tree, nd.outputs[0].path_from_id("default_value"), cresce, DUR)
    # o gelo estala nos acentos: trincas acesas por dentro e um sopro de luz turquesa nas letras vizinhas
    estalo = lambda t: sum(q * A.queda(t - h, .20) for h, q in ESTALOS)
    frente = lambda t: 6.0 * max([t - h for h, _ in ESTALOS if t >= h] or [0], key=lambda x: -x)
    for m in (gelo, gelo_n):
        for no_, f_ in (("estalo", estalo), ("frente", frente)):
            A.anima(m.node_tree, m.node_tree.nodes[no_].outputs[0].path_from_id("default_value"), f_, DUR)
    A.anima(cont.data, "energy", lambda t: 20 + 9 * estalo(t), DUR)
    corre = c.area("Vela", (-4, -2.6, 1.6), (0, 0, 0), (.35, .35), 55, (.9, .96, 1))
    A.anima(corre, "location", lambda t: (3.4 * math.sin(t * 1.15 - 1.2), -2.4, 1.9 * math.cos(t * .9)), DUR)

    # a aurora passa pelas letras: duas cortinas de luz que cruzam o gelo em 4,61-5,76 e 5,62-6,84 s
    v1 = luz.varre(c, 4.55, 5.80, de=(-6, -4.4, 2.2), ate=(6, -4.4, -.6), forca=170, cor=(.55, 1, .86))
    v2 = luz.varre(c, 5.55, 6.90, de=(6, -4.6, -1.8), ate=(-6, -4.4, 1.4), forca=170, cor=(.66, .74, 1))
    c.so_ilumina([v1, v2], list(b.todas().values()), "Aurora")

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
    raj = g.conta("ADD", g.conta("MULTIPLY", g.faixa(t, 5.0, 5.75), 1.9), g.conta("MULTIPLY", g.faixa(t, 6.31, 7.25), 1.5))      # rajadas nos toques de 5,13 e 6,31 s
    dsl = g.vet("ADD", g.vet("ADD", g.vet("SCALE", (.10, .16, -.52), esc=t), g.vet("SCALE", (1.0, .12, .16), esc=raj)), g.vet("SCALE", g.vet("SUBTRACT", nv, (.5, .5, .5)), esc=1.1))
    rot = g.vet("ADD", g.atr("ini", "FLOAT_VECTOR"), g.vet("SCALE", g.atr("vv", "FLOAT_VECTOR"), esc=g.conta("MULTIPLY", t, .9)))
    g.fim(g.instancia(g.move(g.ent, desl=dsl), g.colecao(col), escala=g.atr("tm"), rot=g.rotor(rot), escolhe=g.atr("qual")), pts)
    # a pancada de 6,31 s solta a geada das letras: lâminas finas que cintilam ao girar e caem devagar
    bpy.context.view_layer.update()
    r = np.random.default_rng(23)
    P, V = [], []
    for k, o in b.o.items():
        mw = np.array(o.matrix_world)
        co = np.array([q.co[:] for q in o.data.vertices])
        ar = np.array([q.vertices[:] for q in o.data.edges])
        a_, z_ = co[ar[:, 0]], co[ar[:, 1]]
        peso = np.linalg.norm(z_ - a_, axis=1) * (np.maximum(a_[:, 1], z_[:, 1]) < co[:, 1].min() + .08)      # só as quinas da frente
        q, u = r.choice(len(ar), 170, p=peso / peso.sum()), r.random((170, 1))
        x = (a_[q] * (1 - u) + z_[q] * u) @ mw[:3, :3].T
        d = x * (1, 0, 1)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-6
        P.append(x + mw[:3, 3])
        V.append(d * r.uniform(.25, 1.7, (170, 1)) + np.c_[r.normal(0, .25, 170), -r.uniform(.3, 2.2, 170), r.uniform(0, .7, 170)])
    n = len(P) * 170
    pts = geo.nuvem_pontos(c, "Pó de geada", np.vstack(P), dict(v=np.vstack(V), tm=.0125 * r.uniform(.45, 1.7, n), atr=r.uniform(0, .05, n), vida=r.uniform(.5, 1.5, n),
                                                              ini=r.uniform(-math.pi, math.pi, (n, 3)), vv=r.uniform(-7, 7, (n, 3))), col="Efeitos")
    grao = geo.peca(c, "Lâmina de geada", [(math.cos(i * math.pi / 3), 0, math.sin(i * math.pi / 3)) for i in range(6)], [tuple(range(6))], mc)
    g = geo.GN("GN Pó de geada")
    t = g.conta("SUBTRACT", g.conta("SUBTRACT", g.tempo, 6.31), g.atr("atr"))
    x = g.conta("DIVIDE", t, g.atr("vida"))
    vivo = g.conta("MULTIPLY", g.conta("GREATER_THAN", t, 0.0), g.conta("LESS_THAN", x, 1.0))
    freio = g.conta("DIVIDE", g.conta("SUBTRACT", 1.0, g.conta("EXPONENT", g.conta("MULTIPLY", t, -3.2))), 3.2)
    dsl = g.vet("ADD", g.vet("SCALE", g.atr("v", "FLOAT_VECTOR"), esc=freio), g.xyz(g.conta("MULTIPLY", t, .22), 0, g.conta("MULTIPLY", g.conta("MULTIPLY", t, t), -.38)))
    rot = g.vet("ADD", g.atr("ini", "FLOAT_VECTOR"), g.vet("SCALE", g.atr("vv", "FLOAT_VECTOR"), esc=t))
    tam = g.conta("MULTIPLY", g.conta("MULTIPLY", vivo, g.atr("tm")), g.conta("SUBTRACT", 1.0, g.conta("MULTIPLY", x, x)))
    g.fim(g.instancia(g.move(g.ent, desl=dsl), g.objeto(grao), escala=tam, rot=g.rotor(rot)), pts)
    # o cristal-portal: a câmera passa pelo hexágono central
    vs, fs = cristal(77)
    portal = c.malha("Cristal portal", vs, fs, mc, suave=False, col="Efeitos")

    # ------------------------------------------------ câmera: três macros com corte seco nos graves -> recuo pelo portal
    c.camera(50, f=.75)
    N, U_, G_ = b.mundo("N"), b.mundo("U"), b.mundo("G")
    f = -.19                                              # plano da face
    C1, C2 = 1.4, 2.4                                     # 1,39 e 2,39 s da trilha
    planos = [
        (0, [(0, (N.x - .95, f - .62, N.z - .80)), (C1, (N.x - .62, f - .74, N.z - .52))], [(0, (N.x - .20, f, N.z - .20)), (C1, (N.x + .02, f, N.z + .06))], (-20, -13)),
        (C1, [(C1, (G_.x + .95, f - .56, G_.z + .30)), (C2, (G_.x + .62, f - .70, G_.z + .42))], [(C1, (G_.x + .10, f, G_.z + .02)), (C2, (G_.x - .06, f, G_.z + .10))], (16, 9)),
        (C2, [(C2, (U_.x + 1.0, f - 1.25, U_.z - .62)), (2.77, (U_.x + .95, f - 1.7, U_.z - .40)), (3.5, (.25, -6.4, .25)), (4.13, (.35, -9.9, .20)), (5.62, (-.30, -9.35, -.10)), (7.25, (0, -8.55, 0))],
         [(C2, (U_.x + .30, f, U_.z + .10)), (2.77, (U_.x + .45, f, U_.z + .15)), (3.5, (0, f, 0)), (7.25, (0, f, 0))], (-9, 0)),
    ]
    plano = lambda t: [q for q in planos if t >= q[0] - 1e-4][-1]
    alvo = lambda t: A.spline(t, plano(t)[2])
    A.anima(portal, "location", lambda t: (.17, -5.35, .20), DUR)
    A.anima(portal, "scale", lambda t: (2.6, 2.6, 2.6), DUR)
    A.anima(portal, "rotation_euler", lambda t: (.10 * math.sin(t), .55 * t, .12 * math.cos(t * .8)), DUR)
    A.visivel(portal, [(0, False), (C2, True), (3.95, False)])
    c.anima_camera(lambda t: A.spline(t, plano(t)[1]), alvo, lambda t: A.mix(*plano(t)[3], A.suave(A.faixa(t, plano(t)[0], (C1, C2, 4.0)[planos.index(plano(t))]))),
                   foco=alvo, lente=lambda t: A.trilha(t, [(0, 46), (2.77, 46), (4.13, 43), (7.25, 43)]),
                   fstop=lambda t: A.trilha(t, [(0, .9), (2.6, .9), (4.2, .24)]), treme=.006, cortes=(C1, C2))
    return c
