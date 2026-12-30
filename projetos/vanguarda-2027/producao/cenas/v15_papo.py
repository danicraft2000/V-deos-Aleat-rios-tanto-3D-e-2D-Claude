"""15 · VANGUARDA PAPO — "Balões de fala"

Conversa é sopro: cada sílaba sai como uma bolha de sabão de verdade (interferência de filme fino
calculada para três comprimentos de onda, com o filme escorrendo e afinando no topo) levando uma
letra de resina âmbar dentro. Linguagem de câmera: campo e contracampo, como todo bom papo.
Na batida de 3,61 s as duas bolhas se juntam numa só parede; em 6,61 s tudo estoura e vira PAPO.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import efeitos as E
from vg import geo, luz
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 10.05
AUDIO = (122.96, 10.04)
STORY = [.55, 1.0, 1.55, 2.5, 3.3, 4.3, 5.8, 6.66, 9.4]
ESTOURO = 6.61


def filme_sabao(nome):
    """Bolha: |r|² = 4·R0·sen²(2π·n·d·cosθ/λ) por canal; d (nm) cai no topo e gira com o vento."""
    m, nt, out = M.novo(nome)
    g = nt.no("ShaderNodeNewGeometry")
    ob = nt.no("ShaderNodeTexCoord").outputs["Object"]
    tempo = nt.no("ShaderNodeValue")
    tempo.name = "tempo"
    cos_i = nt.conta("ABSOLUTE", nt.vet("DOT_PRODUCT", g.outputs["Incoming"], g.outputs["Normal"]))
    sen2 = nt.conta("DIVIDE", nt.conta("SUBTRACT", 1.0, nt.conta("MULTIPLY", cos_i, cos_i)), 1.33 ** 2)
    cos_t = nt.conta("SQRT", nt.conta("SUBTRACT", 1.0, sen2))
    z = nt.no("ShaderNodeSeparateXYZ", {0: ob}).outputs[2]
    acaso = nt.no("ShaderNodeObjectInfo").outputs["Random"]
    dist = nt.no("ShaderNodeTexNoise", {"Vector": nt.vet("ADD", nt.vet("MULTIPLY", ob, (1.1, 1.1, 2.4)), nt.vet("SCALE", (3.1, 1.7, .4), esc=nt.conta("MULTIPLY", acaso, 9.0))),
                                        "W": nt.conta("MULTIPLY", tempo.outputs[0], .32), "Scale": 1.0, "Detail": 4, "Roughness": .55, "Distortion": 1.4}, noise_dimensions="4D").outputs[0]
    esp = nt.conta("ADD", nt.conta("ADD", 330.0, nt.conta("MULTIPLY", z, -170.0)), nt.conta("MULTIPLY", nt.conta("SUBTRACT", dist, .5), 620.0))
    esp = nt.conta("MAXIMUM", esp, 40.0)
    fres = nt.no("ShaderNodeFresnel", {"IOR": 1.33}).outputs[0]
    canais = []
    for lam in (612.0, 549.0, 465.0):
        fase = nt.conta("MULTIPLY", nt.conta("MULTIPLY", esp, cos_t), 2 * math.pi * 1.33 / lam)
        s = nt.conta("SINE", fase)
        canais.append(nt.conta("MINIMUM", nt.conta("MULTIPLY", nt.conta("MULTIPLY", s, s), nt.conta("MULTIPLY", fres, 4.0)), 1.0))
    cor = nt.no("ShaderNodeCombineColor", {0: canais[0], 1: canais[1], 2: canais[2]}).outputs[0]
    inv = nt.no("ShaderNodeInvert", {"Color": cor}).outputs[0]
    gl = nt.no("ShaderNodeBsdfGlossy", {"Color": cor, "Roughness": .0})
    tr = nt.no("ShaderNodeBsdfTransparent", {"Color": inv})
    ad = nt.no("ShaderNodeAddShader")
    nt.t.links.new(gl.outputs[0], ad.inputs[0])
    nt.t.links.new(tr.outputs[0], ad.inputs[1])
    nt.t.links.new(ad.outputs[0], out.inputs[0])
    return m


def ambar(nome="resina_ambar", cor=(1.0, .46, .03), abs_=(.98, .36, .008), dens=2.5, brilho=.20):
    m = M.vidro(nome, cor=cor, ior=1.54, dispersao=0, absorve=abs_, densidade=dens, sombra=1.0)
    nt = M.NT(m.node_tree)
    p = M.bsdf(m)
    P = nt.no("ShaderNodeTexCoord").outputs["Object"]
    n = nt.no("ShaderNodeTexNoise", {"Vector": P, "Scale": 2.6, "Detail": 5, "Distortion": 1.6}).outputs[0]
    nt.poe(p, "Emission Color", nt.rampa(n, [(.35, (1, .30, .01)), (.65, (1, .56, .06))]))
    nt.poe(p, "Emission Strength", nt.conta("MULTIPLY", nt.faixa(n, .3, .7, .55, 1.5), brilho))
    nt.poe(p, "Coat Weight", .6)
    m.cycles.emission_sampling = "NONE"
    return m


def bolha(c, nome, mat, sub=5):
    """Icosfera com modos de vibração (harmônicos de baixa ordem) e uma parede plana opcional quando encosta em outra."""
    import bmesh
    import bpy
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    o = c.add(bpy.data.objects.new(nome, me), "Bolhas")
    g = geo.GN("GN " + nome)
    P = g.posicao()
    x, y, z = g.sep(P)
    a, corta = g.valor(0.0, "vibra"), g.valor(9.0, "parede")
    t = g.tempo
    y2 = g.conta("SUBTRACT", g.conta("MULTIPLY", g.conta("MULTIPLY", z, z), 1.5), .5)
    y22 = g.conta("SUBTRACT", g.conta("MULTIPLY", x, x), g.conta("MULTIPLY", y, y))
    y3 = g.conta("MULTIPLY", g.conta("MULTIPLY", x, z), 1.4)
    f = g.conta("ADD", g.conta("ADD", g.conta("MULTIPLY", y2, g.conta("SINE", g.conta("MULTIPLY", t, 9.1))), g.conta("MULTIPLY", y22, g.conta("SINE", g.conta("MULTIPLY", t, 11.7)))),
                g.conta("MULTIPLY", y3, g.conta("SINE", g.conta("MULTIPLY", t, 7.3))))
    r = g.conta("ADD", 1.0, g.conta("MULTIPLY", f, a))
    q = g.vet("SCALE", P, esc=r)
    qx, qy, qz = g.sep(q)
    pos = g.xyz(g.conta("MINIMUM", qx, corta), qy, qz)
    mod = g.fim(g.move(g.ent, pos=pos), o)
    o["gn"] = g.t.name
    return o, g.t


def monta():
    c = Cena("15_papo", "Vanguarda Papo", DUR)
    c.pos.update(bloom=.36, limiar=1.25, tam=.60, vinheta=.32, dispersao=.008)
    P = luz.estudio(c, frente=.40, lateral=8, topo=6, amb=.55, cor_e=(1, .86, .66), cor_d=(.55, .82, 1))
    face = M.aluminio("face", rug=.24, aniso=.55, escova="x", riscos=.22)
    mats = [face, M.cromo("bisel", rug=.045), M.aluminio("lado", rug=.17, aniso=0, escova=None)]
    res = ambar()
    b = Bloco(c, "papo", mats, prof=.42, mats_semente=[res] * 3, mats_nome=[res] * 3, prof_nome=.26, avanco=.40, borda_nome="macio")
    luz.desalinha(b, 1.3, 15)
    sabao = filme_sabao("filme_de_sabao")
    ns = sabao.node_tree
    A.anima(ns, ns.nodes["tempo"].outputs[0].path_from_id("default_value"), lambda t: t, DUR)

    # ------------------------------------------------ quem fala: esquerda (P A) e direita (P O)
    # (letra, instante do sopro, lado, posição de encontro, raio)
    falas = [("n_p", .35, -1, (-1.55, -3.4, .55), .78), ("A", 1.10, -1, (-.62, -3.3, -.30), 1.02), ("n_p2", 1.60, 1, (.98, -3.3, .42), .80), ("n_o", 2.61, 1, (1.72, -3.5, -.40), .74)]
    boca = {-1: Vector((-5.2, -3.4, -.3)), 1: Vector((5.2, -3.4, -.3))}
    ru = A.Ruido(21)
    for k, t0, lado, pe, R in falas:
        o = b.todas()[k]
        base = b.base[k].copy()
        pe = Vector(pe)
        o.rotation_mode = "XYZ"

        def centro(t, t0=t0, lado=lado, pe=pe):
            x = A.sai(A.faixa(t, t0 - .30, t0 + 1.9), 2.6)
            p = boca[lado].lerp(pe, x)
            f = A.suave(A.faixa(t, t0, t0 + 1.0))
            d = Vector(ru.vec(t * .42 + t0 * 9)) * .16 * f
            # na segunda metade as falas se aproximam e se tocam
            j = A.suave(A.faixa(t, 3.2, 3.75))
            return (p + d).lerp(Vector((pe.x * .86, pe.y, pe.z * .80)) + d * .4, j)
        raio = lambda t, t0=t0, R=R: R * (.08 + .92 * A.mola(t - t0 + .34, 1.5, .55)) * (1 + .035 * A.pulso(t - 3.61, 3, .15) + .03 * A.pulso(t - 4.61, 3, .15) + .03 * A.pulso(t - 5.60, 3, .15))
        bo, arv = bolha(c, "Bolha " + k, sabao)
        A.anima(bo, "location", lambda t, centro=centro: tuple(centro(min(t, ESTOURO))), DUR)
        A.anima(bo, "scale", lambda t, raio=raio: (max(.001, raio(min(t, ESTOURO))),) * 3, DUR)
        A.anima(bo, "rotation_euler", lambda t, t0=t0: (.3 * math.sin(t * .7 + t0), .25 * math.cos(t * .5 + t0), t * .22), DUR)
        nv = arv.nodes["vibra"].outputs[0]
        A.anima(arv, nv.path_from_id("default_value"), lambda t, t0=t0: .014 + .15 * A.queda(t - t0 + .1, .55) * (t > t0 - .1) + .07 * sum(A.queda(t - h, .35) for h in (3.61, 4.61, 5.60) if t >= h), DUR)
        A.visivel(bo, [(0, False), (t0 - .30, True), (ESTOURO, False)])
        # a letra viaja dentro, balançando; no estouro cai no lugar com peso
        fase = t0 * 5

        # epílogo: cada letra dá a sua resposta nos últimos toques, e no fim todas concordam
        vez = {"n_p": 7.35, "A": 7.60, "n_p2": 7.85, "n_o": 8.11}[k]

        def fala(t, vez=vez):
            return sum(p * math.sin(math.pi * A.faixa(t, h, h + .26)) for h, p in ((vez, 1.0), (8.51, .45)))

        def loc(t, base=base, centro=centro, fala=fala):
            if t < ESTOURO:
                p = centro(t)
                return (p.x, p.y + .02, p.z - .05)
            p0 = centro(ESTOURO)
            x = A.faixa(t, ESTOURO, ESTOURO + .62)
            q = Vector((p0.x, p0.y, p0.z)).lerp(base, A.suave(x))
            q.z += .55 * math.sin(math.pi * x) * (1 - x * .4)
            return (q.x, q.y + (.07 * A.pulso(t - ESTOURO - .62, 4, .2)) - .22 * fala(t), q.z + .15 * fala(t))

        def rot(t, fase=fase, o=o):
            v = 1 - A.suave(A.faixa(t, ESTOURO, ESTOURO + .60))
            return (v * .35 * math.sin(t * 1.1 + fase) + o["dx"], v * .28 * math.sin(t * .9 + fase * 1.7) + .16 * (-1 if fase % 2 > 1 else 1) * A.pulso(t - vez, 3.2, .22), v * (.55 * math.sin(t * .8 + fase * .6)) + o["dz"])
        A.anima(o, "location", loc, DUR)
        A.anima(o, "rotation_euler", rot, DUR)
        esc = .80 * R / (1.0 if k == "A" else .52) * (.86 if k == "A" else .95)
        A.anima(o, "scale", lambda t, t0=t0, esc=esc: (max(.001, A.mix(esc * A.sai(A.faixa(t, t0 - .30, t0 + .35), 3), 1.0, A.suave(A.faixa(t, ESTOURO, ESTOURO + .62)))),) * 3, DUR)
        A.visivel(o, [(0, False), (t0 - .30, True)])
        # gotículas do estouro: o filme se rompe em coroa
        pf, rf = centro(ESTOURO), raio(ESTOURO)
        r = np.random.default_rng(int(t0 * 100))
        n = 260
        d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
        pts = geo.nuvem_pontos(c, "Gotas " + k, np.array(pf) + d * rf, dict(v=d * r.uniform(.3, 2.2, (n, 1)) + (0, -.5, .5), tm=.012 * r.uniform(.35, 1.6, n) ** 1.6, vida=r.uniform(.25, .95, n)), col="Bolhas")
        g = geo.GN("GN Gotas " + k)
        t = g.conta("SUBTRACT", g.tempo, ESTOURO)
        dsl = g.vet("ADD", g.vet("SCALE", g.atr("v", "FLOAT_VECTOR"), esc=g.conta("MULTIPLY", g.conta("SUBTRACT", 1.0, g.conta("EXPONENT", g.conta("MULTIPLY", t, -2.4))), .42)), g.xyz(0, 0, g.conta("MULTIPLY", g.conta("MULTIPLY", t, t), -1.7)))
        vivo = g.conta("MULTIPLY", g.conta("GREATER_THAN", t, 0.0), g.faixa(g.conta("DIVIDE", t, g.atr("vida")), .5, 1.0, 1.0, 0.0))
        gota = geo.peca(c, "gota " + k, *_esfera(), agua(c), suave=True)
        g.fim(g.instancia(g.move(g.ent, desl=dsl), g.objeto(gota), escala=g.conta("MULTIPLY", g.atr("tm"), vivo)), pts)

    # murmúrio: bolhinhas soltas ao redor, uma nuvem para cada interlocutor
    r = np.random.default_rng(6)
    for i in range(13):
        lado = -1 if i % 2 else 1
        t0 = (.35, .89, 1.10, 1.60, 2.10, 2.61, 2.83, 3.61, 4.0, 4.61, 5.1, 5.60, 6.0)[i]
        p1 = Vector((lado * r.uniform(.4, 3.4), r.uniform(-5.4, -1.2), r.uniform(-1.7, 1.9)))
        R = r.uniform(.10, .27)
        bo, arv = bolha(c, f"Bolhinha {i}", sabao, 4)
        A.anima(bo, "location", lambda t, t0=t0, p1=p1, lado=lado, i=i: tuple(boca[lado].lerp(p1, A.sai(A.faixa(t, t0 - .2, t0 + 2.4), 3)) + Vector(ru.vec(t * .5 + i * 7)) * .22 + Vector((0, 0, .10 * max(0, t - t0)))), DUR)
        A.anima(bo, "scale", lambda t, R=R, t0=t0: (max(.001, R * A.sai(A.faixa(t, t0 - .2, t0 + .3), 3)),) * 3, DUR)
        arv.nodes["vibra"].outputs[0].default_value = .03
        A.visivel(bo, [(0, False), (max(.01, t0 - .2), True), (ESTOURO + .06 * (i % 6) + (1.0 if i > 9 else 0), False)])

    # a última palavra: o O sopra uma bolha só, que sobe na frente do metal até o fim
    boc = b.mundo("n_o") + Vector((.02, -.30, .05))
    bo, arv = bolha(c, "Última bolha", sabao, 5)
    A.anima(bo, "location", lambda t: tuple(boc + Vector((.62 * A.sai(A.faixa(t, 8.05, 10.6), 1.6) + .05 * math.sin(t * 2.6), -.9 * A.sai(A.faixa(t, 8.05, 9.4), 2), .80 * A.faixa(t, 8.05, 10.05) ** 1.15))), DUR)
    A.anima(bo, "scale", lambda t: (max(.001, .27 * A.mola(t - 8.08, 1.6, .5)),) * 3, DUR)
    nv = arv.nodes["vibra"].outputs[0]
    A.anima(arv, nv.path_from_id("default_value"), lambda t: .02 + .16 * A.queda(t - 8.11, .5) * (t > 8.11), DUR)
    A.visivel(bo, [(0, False), (8.08, True)])

    # ------------------------------------------------ o metal escuta no fundo e depois assume
    for n, k in enumerate(("V", "N", "G", "U", "A2", "R", "D", "A3")):
        o, base = b.o[k], b.base[k].copy()
        A.anima(o, "location", lambda t, base=base: (base.x, base.y + 3.6 * (1 - A.suave(A.faixa(t, 5.6, 7.1))), base.z), DUR)
        A.visivel(o, [(0, False), (3.6, True)])
    prof = lambda t: .10 + .90 * A.suave(A.faixa(t, 4.4, 7.0))
    L = luz.degrade(c, .85, cores=((1, .93, .84), (.72, .88, 1), (1, 1, 1)))
    luz.acende(c, L, prof)
    c.so_ilumina(L, list(b.todas().values()), "Letras")
    for i, (x, cor) in enumerate(((-4.4, (1, .55, .18)), (4.4, (.16, .62, 1)))):      # cada lado da conversa tem a sua luz
        q = c.area(f"Voz {i}", (x, -1.4, 1.6), (0, -3.3, 0), (1.2, 2.2), 330, cor)
        hs = (.61, 1.10, 3.61, 5.60) if i == 0 else (1.60, 2.61, 4.61, 6.61)
        A.anima(q.data, "energy", lambda t, hs=hs: 330 * (.45 + .9 * sum(A.queda(t - h, .35) for h in hs if t >= h)) * (1 - .6 * A.suave(A.faixa(t, 6.7, 7.8))), DUR)
    br = c.area("Âmbar no metal", tuple(b.mundo("A") + Vector((.25, -.02, -.1))), tuple(b.mundo("A") + Vector((.25, 5, -.1))), (2.2, .6), 16, (1, .42, .05))
    A.anima(br.data, "energy", lambda t: 16 * A.suave(A.faixa(t, 7.0, 7.5)), DUR)
    c.so_ilumina([br], [b.o[k] for k in ("V", "N", "G", "U", "A2")], "Metal")

    # ------------------------------------------------ câmera: campo / contracampo / plano de dois / assinatura
    c.camera(65, f=.5)
    C1, C2, C3 = 1.6, 2.6, 3.6
    planos = [
        (0, [(0, (-5.6, -8.4, .6)), (C1, (-3.3, -7.9, .40))], [(0, (-4.1, -3.4, .10)), (.7, (-3.0, -3.4, .20)), (C1, (-1.75, -3.4, .10))], 58),
        (C1, [(C1, (3.7, -8.2, -.35)), (C2, (3.3, -7.3, -.10))], [(C1, (1.5, -3.4, .30)), (C2, (1.15, -3.4, .25))], 62),
        (C2, [(C2, (-.2, -9.4, -.75)), (C3, (.2, -9.0, -.45))], [(C2, (.45, -3.4, .05)), (C3, (.15, -3.4, .05))], 50),
        (C3, [(C3, (-1.9, -9.6, 1.5)), (5.0, (.4, -9.2, .7)), (6.61, (.3, -9.5, .2)), (7.61, (0, -9.6, 0)), (10.05, (0, -8.9, 0))], [(C3, (0, -3.0, 0)), (5.6, (0, -2.6, .05)), (7.1, (0, 0, 0)), (10.05, (0, 0, 0))], 45),
    ]
    plano = lambda t: [q for q in planos if t >= q[0] - 1e-4][-1]
    alvo = lambda t: A.spline(t, plano(t)[2])
    c.anima_camera(lambda t: Vector(A.spline(t, plano(t)[1])), alvo, lambda t: 1.6 * math.sin(t * .8) * (1 - A.suave(A.faixa(t, 6.0, 7.4))),
                   foco=lambda t: (0, A.mix(-3.7, -.3, A.suave(A.faixa(t, 6.61, 7.2))), 0), lente=lambda t: plano(t)[3] if t < C3 else A.trilha(t, [(C3, 42), (7.6, 44)]),
                   fstop=lambda t: A.trilha(t, [(0, .55), (6.6, .55), (7.4, .9)]), treme=.03, cortes=(C1, C2, C3))
    return c


def _esfera(nu=8, nv=6):
    vs = [(0, 0, 1)] + [(math.sin(math.pi * j / nv) * math.cos(2 * math.pi * i / nu), math.sin(math.pi * j / nv) * math.sin(2 * math.pi * i / nu), math.cos(math.pi * j / nv)) for j in range(1, nv) for i in range(nu)] + [(0, 0, -1)]
    fs = [(0, 1 + i, 1 + (i + 1) % nu) for i in range(nu)]
    fs += [(1 + (j - 1) * nu + i, 1 + j * nu + i, 1 + j * nu + (i + 1) % nu, 1 + (j - 1) * nu + (i + 1) % nu) for j in range(1, nv - 1) for i in range(nu)]
    u = 1 + (nv - 2) * nu
    return vs, fs + [(u + (i + 1) % nu, u + i, len(vs) - 1) for i in range(nu)]


def agua(c):
    import bpy
    m = bpy.data.materials.get("gota_de_sabao")
    if m is None:
        m = M.metal("gota_de_sabao", "prata", rug=.05, marcas=0)
    return m
