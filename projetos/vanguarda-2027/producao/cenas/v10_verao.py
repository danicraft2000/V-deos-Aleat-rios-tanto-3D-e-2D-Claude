"""10 · VANGUARDA VERÃO — "Maré alta"

Mar preto, céu preto. O til abre a vinheta quicando na água como pedra chata, um quique por batida;
cada toque acende um anel de plâncton luminoso (a ardentia das noites de verão) e no último nasce o V.
O pôr do sol de 2004 (azul, magenta, laranja) existe só como REFLEXO: ninguém
vê o céu, só as letras-monólito de aço espelhado o enxergam, e a água só enxerga as letras. O
oceano é simulado (espectro de Phillips, FFT) e a câmera voa rente a ele como uma lancha. O único
astro visível é o sol, um disco de brasa que risca a água, passa atrás do A e o deixa incandescente.
No golpe mais forte da trilha ele toca o horizonte e solta o raio verde, o último lampejo de um pôr
do sol no mar. No golpe final o til volta e assenta em cima do A.
"""
import math

import bpy
from mathutils import Vector

from vg import anim as A
from vg import luz, tipos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 11.65
AUDIO = (74.90, 11.65)
STORY = [.6, 2.4, 4.0, 5.6, 7.2, 8.7, 9.13, 9.9, 11.0]
MAR = -1.98
QUICA = [(.16, .5, -25.4), (.49, -.5, -18.6), (.83, -1.6, -11.4), (1.16, -2.7, -4.6), (1.50, -3.9, 2.4), (1.84, -5.0, 8.6)]      # toques do til na água: (t, x, y)
VERDE = 9.10            # o golpe mais forte da trilha: o sol toca o horizonte e solta o raio verde
SOBE = {"V": 1.84, "A": 2.34, "N": 2.84, "G": 3.17, "U": 3.50, "A2": 3.84, "R": 4.0, "D": 4.5, "A3": 5.0}
ESPALHA = {"V": (-5.0, 9, 1.0), "A": (-1.2, 15, .3), "N": (4.6, 11, .5), "G": (-7.0, 22, .0), "U": (2.4, 24, .3), "A2": (7.6, 20, .3), "R": (-3.2, 31, .0), "D": (5.2, 33, .3), "A3": (0.4, 40, .0)}


def raio_verde(t, tau):
    return A.queda(t - VERDE, tau) if t >= VERDE else 0.0


def esverdeia(cor, t, alvo=(.03, 1.0, .24)):
    v = min(1.0, 1.25 * raio_verde(t, .30))
    return tuple(a * (1 - v) + b * v for a, b in zip(cor, alvo))


def monta():
    c = Cena("10_verao", "Vanguarda Verão", DUR, exposicao=-.2)
    c.pos.update(bloom=.38, limiar=1.4, tam=.66, vinheta=.24, dispersao=.008, raios=dict(limiar=3.5, forca=.12, tam=.26))

    # ------------------------------------------------ céu que ninguém vê: cúpula ligada só às letras
    c.mundo(None, 0.0)
    m, nt, out = M.novo("ceu_invisivel")
    D = nt.no("ShaderNodeSeparateXYZ", {0: nt.vet("NORMALIZE", nt.no("ShaderNodeTexCoord").outputs["Object"])})
    alt = D.outputs[2]
    tempo = nt.no("ShaderNodeValue")
    tempo.outputs[0].default_value = 0
    # nuvens: ruído esticado na horizontal, mais denso perto do horizonte
    pr = nt.vet("DIVIDE", nt.vet("MULTIPLY", nt.no("ShaderNodeTexCoord").outputs["Object"], (.01, .01, 0)), nt.no("ShaderNodeCombineXYZ", {0: nt.conta("ADD", nt.conta("ABSOLUTE", alt), .16), 1: nt.conta("ADD", nt.conta("ABSOLUTE", alt), .16), 2: 1.0}).outputs[0])
    nv = nt.no("ShaderNodeTexNoise", {"Vector": nt.vet("ADD", nt.vet("MULTIPLY", pr, (1.0, 1.9, 1)), nt.no("ShaderNodeCombineXYZ", {0: nt.conta("MULTIPLY", tempo.outputs[0], .06)}).outputs[0]), "Scale": 1.15, "Detail": 9, "Roughness": .58, "Distortion": .5}).outputs[0]
    nuvem = nt.faixa(nv, .47, .72, 0, 1, "SMOOTHSTEP")
    h = nt.faixa(alt, -.10, .75, 0, 1)
    fases = [([(0, (.004, .010, .10)), (.4, (.008, .030, .34)), (1, (.002, .006, .10))], (.03, .10, .75)),                       # hora azul
             ([(0, (.95, .10, .16)), (.22, (.80, .05, .36)), (.5, (.22, .03, .46)), (1, (.02, .02, .22))], (1.5, .34, .55)),       # magenta
             ([(0, (1.5, .46, .06)), (.18, (1.35, .20, .03)), (.45, (.55, .05, .20)), (1, (.07, .03, .30))], (2.4, .95, .28)),    # laranja
             ([(0, (1.0, .58, .36)), (.25, (.55, .40, .40)), (.6, (.22, .25, .40)), (1, (.09, .11, .22))], (1.05, .86, .74))]       # assinatura
    est = nt.no("ShaderNodeValue")
    cor = None
    for k_, (r_, nc) in enumerate(fases):
        q = nt.mistura(nuvem, nt.rampa(h, r_), (*nc, 1))
        cor = q if cor is None else nt.mistura(nt.faixa(est.outputs[0], k_ - 1, k_, 0, 1), cor, q)
    ganho = nt.no("ShaderNodeValue")
    em = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": ganho.outputs[0]})
    nt.t.links.new(em.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    A.anima(nt.t, tempo.outputs[0].path_from_id("default_value"), lambda t: t, DUR)
    A.anima(nt.t, est.outputs[0].path_from_id("default_value"), lambda t: A.trilha(t, [(0, 0.0), (3.9, 0.0), (5.3, 1.0), (6.9, 2.0), (8.7, 2.0), (9.8, 3.0)]), DUR)
    A.anima(nt.t, ganho.outputs[0].path_from_id("default_value"), lambda t: A.trilha(t, [(0, 2.2), (1.8, 5.0), (4.2, 4.6), (5.3, 1.35), (7.2, 1.25), (8.7, 1.2), (9.8, .20)]) + 1.0 * A.queda(t - 8.6, .35) * (t >= 8.6), DUR)
    import bmesh
    me = bpy.data.meshes.new("Cupula")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=600)
    bm.to_mesh(me); bm.free()
    me.materials.append(m)
    cup = c.add(bpy.data.objects.new("Cupula", me), "Luzes")
    cup.visible_camera = cup.visible_shadow = False

    el = lambda t: A.trilha(t, [(0, math.radians(-3.0)), (3.6, math.radians(-2.2)), (5.6, math.radians(1.2)), (7.4, math.radians(3.4)), (8.6, math.radians(1.9)), (10.2, math.radians(-2.6)), (11.65, math.radians(-3.2))])
    # azimute medido a partir de +Y (horizonte à frente da câmera)
    az = lambda t: A.trilha(t, [(0, math.radians(24)), (8.6, math.radians(1.5)), (11.65, math.radians(1.0))])

    # ------------------------------------------------ mar
    o = c.plano("Mar", (2, 2), (-60, -24, MAR), mat=None)
    oc = o.modifiers.new("Oceano", "OCEAN")
    oc.geometry_mode = "GENERATE"
    oc.repeat_x, oc.repeat_y = 4, 6
    oc.resolution, oc.viewport_resolution = 15, 8
    oc.spatial_size = 40
    oc.wave_scale = .46
    oc.choppiness = 1.15
    oc.wind_velocity = 7.5
    oc.wave_scale_min = .01
    oc.wave_alignment = .35
    oc.random_seed = 7
    oc.size = 1.0
    A.chaves(o, 'modifiers["Oceano"].time', [(0, 0.0, "LINEAR"), (DUR, 14.0, "LINEAR")])
    m, nt2, out = M.novo("agua")
    n = nt2.no("ShaderNodeTexNoise", {"Vector": M._coord(nt2), "Scale": 5.5, "Detail": 5, "Roughness": .62})
    n.noise_dimensions = "4D"
    A.anima(nt2.t, n.inputs["W"].path_from_id("default_value"), lambda t: t * .8, DUR)
    bp = nt2.no("ShaderNodeBump", {"Strength": .16, "Distance": .05, "Height": n.outputs[0]})
    p = nt2.no("ShaderNodeBsdfPrincipled", {"Base Color": (.0005, .0008, .0012), "Roughness": .05, "IOR": 1.333, "Normal": bp.outputs[0]})
    # ardentia: o plâncton acende onde alguma coisa toca a água, e o anel corre com a onda
    xy = nt2.vet("MULTIPLY", nt2.no("ShaderNodeNewGeometry").outputs["Position"], (1, 1, 0))
    brilho = 0.0
    for ti, x_, y_, k_, cai in [(*q, 1.0, .42) for q in QUICA] + [(SOBE[k] + .10, *ESPALHA[k][:2], 1.9, .75) for k in SOBE if k != "V"]:
        raio, forca_ = nt2.no("ShaderNodeValue"), nt2.no("ShaderNodeValue")
        dist = nt2.vet("DISTANCE", xy, (x_, y_, 0))
        A.anima(nt2.t, raio.outputs[0].path_from_id("default_value"), lambda t, ti=ti, k_=k_: .05 + 2.9 * k_ * max(0.0, t - ti) ** .72, DUR)
        A.anima(nt2.t, forca_.outputs[0].path_from_id("default_value"), lambda t, ti=ti, cai=cai: A.queda(t - ti, cai) if t >= ti else 0.0, DUR)
        letra = k_ > 1.0                                        # anel de letra é fio de luz: a água por dentro dele continua preta
        anel = nt2.faixa(nt2.conta("ABSOLUTE", nt2.conta("SUBTRACT", dist, raio.outputs[0])), 0, .30 if letra else .34, 1, 0, "SMOOTHSTEP")
        miolo = nt2.conta("MULTIPLY", nt2.faixa(dist, 0, raio.outputs[0], .0, .02 if letra else .30, "SMOOTHSTEP"), nt2.conta("LESS_THAN", dist, raio.outputs[0]))      # rastro aceso dentro do anel
        brilho = nt2.conta("ADD", brilho, nt2.conta("MULTIPLY", nt2.conta("ADD", anel, miolo), forca_.outputs[0]))
    graos_ = nt2.no("ShaderNodeTexNoise", {"Vector": xy, "Scale": 7.5, "Detail": 8, "Roughness": .74}).outputs[0]
    brilho = nt2.conta("MULTIPLY", brilho, nt2.faixa(graos_, .44, .64, .05, 1.0, "SMOOTHSTEP"))
    # rente à lente o mar é sempre preto: só acende o que está em volta das letras
    perto = nt2.no("ShaderNodeValue")
    A.anima(nt2.t, perto.outputs[0].path_from_id("default_value"), lambda t: A.suave(A.faixa(t, 2.4, 3.8)), DUR)
    longe = nt2.faixa(nt2.no("ShaderNodeCameraData").outputs["View Distance"], 3.2, 9.5, 0, 1, "SMOOTHSTEP")
    brilho = nt2.conta("MULTIPLY", brilho, nt2.conta("ADD", nt2.conta("SUBTRACT", 1.0, perto.outputs[0]), nt2.conta("MULTIPLY", perto.outputs[0], longe)))
    nt2.poe(p, "Emission Color", nt2.rampa(brilho, [(0, (0, 0, 0)), (.18, (.0, .035, .40)), (.55, (.01, .30, 1.0)), (1, (.45, .92, 1.0))]))
    nt2.poe(p, "Emission Strength", 2.2)
    m.cycles.emission_sampling = "NONE"
    nt2.t.links.new(p.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    # luz de pôr do sol verdadeira para o brilho no mar e no metal
    s = bpy.data.lights.new("Sol", "SUN")
    s.angle = math.radians(1.3)
    so = c.add(bpy.data.objects.new("Sol", s), "Luzes")

    def dir_sol(t):
        e, a = el(t), az(t)
        return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    A.anima(so, "rotation_euler", lambda t: tuple((-dir_sol(t)).to_track_quat("-Z", "Y").to_euler()), DUR)
    A.anima(s, "energy", lambda t: 2.0 * A.suave(A.faixa(el(t), math.radians(-1.0), math.radians(1.6))) + 3.5 * raio_verde(t, .18), DUR)
    A.anima(s, "color", lambda t: esverdeia((1, .50, .16), t), DUR)
    # o disco: brasa com limbo escurecido; é ele que risca a água
    ds, dn, do = M.novo("disco_do_sol")
    r_ = dn.conta("MULTIPLY", dn.vet("LENGTH", dn.vet("SUBTRACT", dn.no("ShaderNodeTexCoord").outputs["UV"], (.5, .5, 0))), 2.0)
    mu = dn.conta("SQRT", dn.conta("MAXIMUM", dn.conta("SUBTRACT", 1.0, dn.conta("MULTIPLY", r_, r_)), 0.0))
    liga, verde = dn.no("ShaderNodeValue"), dn.no("ShaderNodeValue")
    ec = dn.no("ShaderNodeEmission", {"Color": dn.mistura(verde.outputs[0], dn.mistura(mu, (1, .13, .008, 1), (1, .46, .09, 1)), (.03, 1.0, .24, 1)), "Strength": dn.conta("MULTIPLY", dn.conta("MULTIPLY", dn.conta("ADD", .35, mu), dn.faixa(r_, .985, 1.0, 1, 0)), liga.outputs[0])})
    ad = dn.no("ShaderNodeAddShader")
    dn.t.links.new(ec.outputs[0], ad.inputs[0]); dn.t.links.new(dn.no("ShaderNodeBsdfTransparent").outputs[0], ad.inputs[1]); dn.t.links.new(ad.outputs[0], do.inputs[0])
    ds.cycles.emission_sampling = "NONE"
    A.anima(dn.t, liga.outputs[0].path_from_id("default_value"), lambda t: 13.0 * A.suave(A.faixa(el(t), math.radians(-2.2), math.radians(.6))) * (1 - A.suave(A.faixa(t, VERDE, 9.8))) + 7.0 * raio_verde(t, .15), DUR)
    A.anima(dn.t, verde.outputs[0].path_from_id("default_value"), lambda t: min(1.0, 1.25 * raio_verde(t, .30)), DUR)
    disco = c.plano("Disco do sol", (27, 27), (0, 500, 0), (math.radians(90), 0, 0), ds)
    disco.visible_shadow = False

    # ------------------------------------------------ letras-monólito
    aco = M.metal("aco_espelhado", "cromo", rug=.10, escova="z", riscos=.10, marcas=.06)
    mats = [M.metal("face", "aluminio", rug=.17, aniso=.5, escova="x", riscos=.22, marcas=.05), M.cromo("bisel", rug=.05), aco]
    # metal aquecido pelo sol: nasce em brasa e esfria até virar ouro escovado
    quente = M.anodizado("aquecido", (1.0, .47, .035), rug=.22, escova="x")
    pq = M.bsdf(quente)
    pq.inputs["Emission Color"].default_value = (1, .36, .004, 1)
    quente.cycles.emission_sampling = "NONE"
    lado_q = M.anodizado("lado_quente", (.95, .22, .01), rug=.25, escova="z")
    quina_q = M.anodizado("quina_quente", (1.0, .74, .30), rug=.09, escova="x")
    b = Bloco(c, "verao", mats, prof=.50, mats_semente=mats, mats_nome=[quente, quina_q, lado_q], prof_nome=.24, avanco=.42)
    luz.desalinha(b, 1.0, 3)
    # o A comum (sem til) dá lugar ao A quente; o til é peça separada
    b.o["A2"].hide_render = True
    a_comum = tipos.letra("A", "A2_metal", mats, c.colecao("Tipografia"), prof=.50, b=.02)
    larg = a_comum["larg"]
    tipos.centraliza(a_comum, "xyz")
    a_comum.parent = b.raiz
    base_a = b.base["A2"].copy()
    base_a.z = b.base["G"].z
    a_q = tipos.letra("A", "A2_quente", [quente, quina_q, lado_q], c.colecao("Tipografia"), prof=.52, b=.02)
    tipos.centraliza(a_q, "xyz")
    a_q.parent = b.raiz
    # til extraído do Ã (contorno acima da altura da maiúscula)
    cs = [q for q in tipos.contornos(tipos.ESPECIAIS["Ã"], "Bold", 5.0) if q["p"][:, 1].min() > 1.0]
    ca = [q for q in tipos.contornos(tipos.ESPECIAIS["Ã"], "Bold", 5.0) if q["p"][:, 1].min() < .5]
    x0 = min(q["p"][:, 0].min() for q in ca)
    P_ = cs[0]["p"]
    ct = (P_.min(0) + P_.max(0)) / 2
    from mathutils.geometry import delaunay_2d_cdt
    v2, _, f2, _, _, _ = delaunay_2d_cdt([Vector(q - ct) for q in P_], [], [list(range(len(P_)))], 1, 1e-6)
    nv = len(v2)
    vs = [(v.x, -.26, v.y) for v in v2] + [(v.x, .26, v.y) for v in v2]
    fs = [tuple(f) for f in f2] + [tuple(q + nv for q in f[::-1]) for f in f2]
    k = len(P_)
    fs += [(i, i + nv, (i + 1) % k + nv, (i + 1) % k) for i in range(k)]
    til = c.malha("Til", vs, fs, [quente, quina_q], suave=False, col="Tipografia")
    uv = til.data.uv_layers.new(name="UV")                       # o escovado precisa de UV
    for l_ in til.data.loops:
        q = til.data.vertices[l_.vertex_index].co
        uv.data[l_.index].uv = (q.x + .3 * q.y, q.z + .7 * q.y)
    bv = til.modifiers.new("Chanfro", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.harden_normals = .02, 3, "ANGLE", True
    bv.material = 1
    til.parent = b.raiz
    rep = Vector((base_a.x - larg / 2 + (ct[0] - x0), base_a.y - .05, base_a.z - .5 + ct[1]))
    def pedra(t):
        """O til quica no mar: arcos cada vez mais curtos, sempre tocando a água na batida."""
        ks = [(-.16, 1.4, -32.2), *QUICA]
        for i, ((ta, xa, ya), (tb, xb, yb)) in enumerate(zip(ks, ks[1:])):
            if t <= tb or i == len(ks) - 2:
                u = A.faixa(t, ta, tb)
                return Vector((A.mix(xa, xb, u), A.mix(ya, yb, u), MAR + .16 + (1.0, .85, .72, .60, .50, .42)[i] * 4 * u * (1 - u))) - b.raiz.location

    def pousa(t):
        return (rep.x + 3.2 * (1 - A.sai(A.faixa(t, 9.70, 10.34), 1.6)), rep.y - 1.2 * (1 - A.sai(A.faixa(t, 9.70, 10.34), 2)),
                                         rep.z + 3.4 * (1 - A.entra(A.faixa(t, 9.70, 10.34), 1.7)) + (.10 * abs(A.pulso(t - 10.34, 2.6, .22)) if t > 10.34 else 0))
    A.anima(til, "location", lambda t: tuple(pedra(t)) if t < 3 else pousa(t), DUR, sub=2)
    A.anima(til, "rotation_euler", lambda t: (math.radians(-46 + 7 * math.sin(t * 11)), 2 * math.pi * 1.9 * t, 0) if t < 3 else (0, -2 * math.pi * 1.5 * (1 - A.sai(A.faixa(t, 9.70, 10.34), 1.4)), 0), DUR)
    til.rotation_mode = "YXZ"                                   # gira no próprio eixo e só depois inclina a face para a câmera
    A.anima(til, "scale", lambda t: (A.mix(1.9, 4.4, A.faixa(t, .1, 1.6)), .42, A.mix(1.9, 4.4, A.faixa(t, .1, 1.6))) if t < 3 else (1, 1, 1), DUR)
    A.visivel(til, [(0, True), (1.85, False), (9.70, True)])
    for n_, d_, tam_, f_, cor_ in (("Til de frente", Vector((-1.5, -2.0, 2.4)), (2.4, .8), 300, (1, .80, .52)), ("Til de recorte", Vector((1.6, 2.2, 1.3)), (1.8, 1.1), 420, (.30, .58, 1))):
        q = c.area(n_, tuple(d_), (0, 0, 0), tam_, f_, cor_)                      # duas luzes voam junto com o til: chave quente e recorte de lua
        A.anima(q, "location", lambda t, d_=d_: tuple(pedra(min(t, 1.84)) + b.raiz.location + d_), DUR)
        A.visivel(q, [(0, True), (1.86, False)])
        c.so_ilumina([q], [til], n_)

    # emergem do mar, uma a uma, no tempo da trilha
    for k_, t0 in SOBE.items():
        ob = a_comum if k_ == "A2" else b.o[k_]
        base = base_a if k_ == "A2" else b.base[k_].copy()
        if k_ == "A2":
            b.base["A2"] = base_a
        # enquanto a câmera passa, as letras estão espalhadas em profundidade como monólitos na água
        esp = ESPALHA[k_]

        def loc(t, base=base, esp=esp, t0=t0):
            e = A.sai(A.faixa(t, t0, t0 + 1.3), 2.6)
            z = -4.4 + (esp[2] + 2.75 + .15 * math.sin(t * 1.4 + esp[0])) * e + MAR * 0
            x = A.suave(A.faixa(t, 6.5 + .10 * (abs(esp[0]) % 3), 8.55))
            return tuple(Vector((esp[0], esp[1], z)).lerp(base, x))
        A.anima(ob, "location", loc, DUR)
        A.anima(ob, "scale", lambda t: (A.mix(1.9, 1.0, A.suave(A.faixa(t, 6.5, 8.55))),) * 3, DUR)
        rx, rz = (b.o[k_]["dx"] - (.10 if k_ in ("D", "A3") else 0), b.o[k_]["dz"])       # a linha de baixo deita um pouco: reflete céu, não mar
        A.anima(ob, "rotation_euler", lambda t, rx=rx, rz=rz, esp=esp: (rx - .20 * A.suave(A.faixa(t, 4.3, 5.4)) * (1 - A.suave(A.faixa(t, 7.4, 8.4))), 0, rz + A.mix(.5 * math.sin(esp[1]), 0, A.suave(A.faixa(t, 6.3, 8.5)))), DUR)
    A.anima(a_q, "location", lambda t: (base_a.x, base_a.y + .60 - .72 * A.mola(t - 8.62, 2.2, .5), base_a.z), DUR)
    A.visivel(a_q, [(0, False), (8.60, True)])
    A.visivel(a_comum, [(0, True), (8.95, False)])
    A.anima(quente.node_tree, pq.inputs["Emission Strength"].path_from_id("default_value"), lambda t: .55 - .27 * (t < 3) - .47 * A.suave(A.faixa(t, 9.0, 10.0)) + 1.4 * A.queda(t - 8.6, .5) * (t >= 8.6) + 1.3 * A.queda(t - 10.34, .35) * (t >= 10.34), DUR)
    for i, k_ in enumerate(("v", "e", "r", "o")):
        ob, base = b.nome[k_], b.base["n_" + k_].copy()
        t0 = 9.84 + i * .07
        A.anima(ob, "location", lambda t, base=base, t0=t0: (base.x, base.y + .05, base.z - 1.0 * (1 - A.mola(t - t0, 2.4, .5))), DUR)
        A.anima(ob, "scale", lambda t, t0=t0: (max(.001, A.lim(A.mola(t - t0, 2.4, .6), 0, 1.5)),) * 3, DUR)
        A.visivel(ob, [(0, False), (t0, True)])
    # recorte frontal suave para a leitura contra o sol
    L = luz.degrade(c, 1.15, cores=((1, .84, .66), (.70, .80, 1), (1, .9, .8)))
    luz.acende(c, L, lambda t: A.suave(A.faixa(t, 7.8, 9.4)))
    c.so_ilumina(L, [*b.todas().values(), a_comum, a_q, til], "Letras")
    # depois que o sol passa, o metal deixa de ver céu e vê estúdio: rebatedor em degradê e recortes, só nas letras
    P = [c.painel(n_, loc_, (0, 0, 0), tam_, f_, cor_, borda=bd_, vazado=True) for n_, loc_, tam_, f_, cor_, bd_ in (
        ("Rebatedor", (-4.6, -14, 2.6), (13, 11), 1.15, (1, .93, .85), .5), ("Faixa", (2.4, -13, -3.0), (12, 1.6), 1.7, (1, .84, .66), .45),
        ("Topo", (0, -2.6, 7), (10, 1.7), 5, (1, .92, .82), .35), ("Recorte E", (-7, 2.2, .6), (1, 8), 9, (1, .70, .40), .35), ("Recorte D", (7, 1.8, 0), (1, 8), 7, (.62, .74, 1), .35))]
    c.so_ilumina(P, [*b.todas().values(), a_comum, a_q, til], "Estudio das letras")
    luz.acende(c, P, lambda t: A.suave(A.faixa(t, 8.9, 9.9)))
    # cada letra de VERÃO aquece o metal que tem atrás de si
    for i, (k_, w_) in enumerate((("v", .34), ("e", .24), ("r", .26), ("o", .36))):
        q = b.mundo("n_" + k_)
        br = c.area(f"Brasa {k_}", (q.x, -.17, q.z), (q.x, 5, q.z), (w_, .34), 1.5, (1, .28, .03), disco=True)
        A.anima(br.data, "energy", lambda t, a=9.95 + i * .07: 1.5 * (A.suave(A.faixa(t, a, a + .4)) + 2.2 * A.queda(t - 10.34, .3) * (t >= 10.34)), DUR)
        c.so_ilumina([br], list(b.o.values()) + [a_comum], f"Metal {k_}")

    # ------------------------------------------------ câmera: lancha -> grua
    c.camera(24, f=.9)
    kp = [(0, (0, -30, -.70)), (2.0, (-.6, -14, -1.25)), (3.6, (1.3, -1.5, -1.05)), (5.2, (-.8, 9.5, -.55)), (6.4, (-1.2, 7.0, 1.6)), (7.6, (-.8, -5.5, 1.3)), (8.6, (0, -11.6, -.25)), (11.65, (0, -10.9, -.05))]
    ka = [(0, (.2, -12, -1.35)), (2.0, (.6, 10, -.4)), (3.6, (.4, 24, -.3)), (5.2, (.8, 34, -.5)), (6.4, (.2, 26, -.4)), (7.6, (0, 6, .1)), (8.6, (0, 0, .05)), (11.65, (0, 0, .05))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, -4), (2.0, 6), (3.6, -7), (5.2, 5), (7.8, 0)]),
                   foco=lambda t: A.mix(9.0, 11.0, A.faixa(t, 6, 8.6)), lente=lambda t: A.trilha(t, [(0, 22), (5.2, 24), (8.6, 46), (11.65, 47)]), treme=.03)
    A.anima(disco, "location", lambda t: tuple(Vector(A.spline(t, kp)) + dir_sol(t) * 480), DUR)
    metal_ = [o_ for k_, o_ in b.todas().items()] + [a_comum, a_q, til]
    c.so_ilumina([cup], metal_, "Ceu so nas letras")
    # fio de luz no horizonte que só a água vê: dá o brilho das ondas sem clarear o fundo
    fio = c.painel("Horizonte", (0, 470, 9), (0, 0, 0), (900, 9), 1.0, (1, 1, 1), borda=.6, modo="caixa")
    fio.visible_camera = False
    fm = fio.data.materials[0]
    tinta = lambda t: esverdeia(A.trilha(t, [(0, (.02, .10, .55)), (4.2, (.05, .10, .60)), (5.4, (.55, .06, .42)), (7.0, (1.0, .30, .05)), (8.7, (1.0, .36, .08)), (10.0, (.10, .05, .24))]), t)
    ln_ = next(n_ for n_ in fm.node_tree.nodes if n_.type == "EMISSION")
    if not ln_.inputs["Color"].is_linked:
        A.anima(fm.node_tree, ln_.inputs["Color"].path_from_id("default_value"), lambda t: (*tinta(t), 1), DUR)
    c.forca_painel(fio, lambda t: (1.6 + 5.4 * (1 - A.suave(A.faixa(t, 3.6, 5.3)))) * A.suave(A.faixa(t, .02, .6)) * (1 - .55 * A.suave(A.faixa(t, 8.9, 10.2))) + 1.5 * raio_verde(t, .20))
    c.so_ilumina([fio], [o], "Mar")
    # raios do sol; no último toque (10,34) o til pousa e os raios saem do próprio Ã
    c.raios_de(lambda t: Vector(A.spline(t, kp)) + dir_sol(t) * 500 if t < 9.9 else b.mundo("A2"),
               lambda t: (.10 * A.suave(A.faixa(t, 4, 8.6)) + .16 * A.queda(t - 8.6, .5) * (t >= 8.6)) * (1 - A.suave(A.faixa(t, 9.1, 9.8))) + .15 * A.queda(t - 10.34, .30) * (t >= 10.34) + .07 * raio_verde(t, .24))
    return c
