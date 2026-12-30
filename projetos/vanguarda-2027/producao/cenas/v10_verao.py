"""10 · VANGUARDA VERÃO — "Maré alta"

Oceano simulado (espectro de Phillips, FFT) e céu por espalhamento atmosférico: o sol sobe de
verdade, da hora azul ao dourado e volta a cair no crepúsculo roxo de 2004, em onze segundos. A câmera voa rente à água como uma lancha;
letras-monólito de aço espelhado emergem do mar escorrendo o céu. O Ã é aquecido pelo sol que
passa atrás dele e fica incandescente; no golpe final o til mergulha e assenta em cima do A.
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
STORY = [.6, 2.4, 4.0, 5.6, 7.2, 8.7, 9.9, 11.0]
MAR = -1.98


def monta():
    c = Cena("10_verao", "Vanguarda Verão", DUR, exposicao=-.2)
    c.pos.update(bloom=.38, limiar=1.4, tam=.66, vinheta=.24, dispersao=.008, raios=dict(limiar=3.5, forca=.12, tam=.26))

    # ------------------------------------------------ céu físico: elevação e azimute do sol animados
    w = bpy.data.worlds.new("Ceu")
    c.sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = c.nt_mundo = M.NT(w.node_tree, limpa=True)
    ceu = nt.no("ShaderNodeTexSky")
    for tipo in ("MULTIPLE_SCATTERING", "NISHITA"):
        try:
            ceu.sky_type = tipo
            break
        except TypeError:
            continue
    ceu.sun_disc = True
    ceu.sun_size = math.radians(1.6)
    ceu.sun_intensity = .12
    for k, v in (("air_density", 1.15), ("dust_density", 2.2), ("aerosol_density", 2.2), ("ozone_density", 2.6)):
        if hasattr(ceu, k):
            setattr(ceu, k, v)
    bg = c.no_mundo = nt.no("ShaderNodeBackground", {"Color": ceu.outputs[0], "Strength": .12})
    nt.t.links.new(bg.outputs[0], nt.no("ShaderNodeOutputWorld").inputs[0])
    el = lambda t: A.trilha(t, [(0, math.radians(-2.2)), (3.2, math.radians(.5)), (6.2, math.radians(2.5)), (8.6, math.radians(1.5)), (10.3, math.radians(-.5)), (11.65, math.radians(-1.1))])
    # azimute medido a partir de +Y (horizonte à frente da câmera)
    az = lambda t: A.trilha(t, [(0, math.radians(24)), (8.6, math.radians(1.5)), (11.65, math.radians(1.0))])
    A.anima(nt.t, ceu.path_from_id("sun_elevation"), el, DUR)
    A.anima(nt.t, ceu.path_from_id("sun_rotation"), lambda t: az(t), DUR)
    A.anima(nt.t, bg.inputs["Strength"].path_from_id("default_value"), lambda t: A.trilha(t, [(0, .85), (3.2, .34), (6.4, .18), (8.6, .15), (10.3, .30), (11.65, .34)]), DUR)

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
    p = nt2.no("ShaderNodeBsdfPrincipled", {"Base Color": (.002, .014, .020), "Roughness": .045, "IOR": 1.333, "Normal": bp.outputs[0]})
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
    A.anima(s, "energy", lambda t: 2.4 * A.suave(A.faixa(el(t), math.radians(-.5), math.radians(2))), DUR)
    s.color = (1, .62, .32)

    # ------------------------------------------------ letras-monólito
    aco = M.metal("aco_espelhado", "cromo", rug=.10, escova="z", riscos=.10, marcas=.06)
    mats = [M.aluminio("face", rug=.20, aniso=.5, escova="z", riscos=.2), M.cromo("bisel", rug=.05), aco]
    quente, ntq, outq = M.novo("aquecido")
    calor = ntq.no("ShaderNodeValue")
    calor.outputs[0].default_value = 1.0
    pr = ntq.no("ShaderNodeBsdfPrincipled", {"Base Color": (.95, .52, .02), "Metallic": .9, "Roughness": .28,
                                             "Emission Color": (1, .36, .004), "Emission Strength": ntq.conta("MULTIPLY", calor.outputs[0], .95)})
    ntq.t.links.new(pr.outputs[0], outq.inputs[0])
    quente.cycles.emission_sampling = "NONE"
    lado_q = M.anodizado("lado_quente", (.95, .22, .01), rug=.25, escova="z")
    b = Bloco(c, "verao", mats, prof=.50, mats_semente=mats, mats_nome=[quente, quente, lado_q], prof_nome=.24, avanco=.42)
    luz.desalinha(b, 1.0, 3)
    # o A comum (sem til) dá lugar ao A quente; o til é peça separada
    b.o["A2"].hide_render = True
    a_comum = tipos.letra("A", "A2_metal", mats, c.colecao("Tipografia"), prof=.50, b=.02)
    larg = a_comum["larg"]
    tipos.centraliza(a_comum, "xyz")
    a_comum.parent = b.raiz
    base_a = b.base["A2"].copy()
    base_a.z = b.base["G"].z
    a_q = tipos.letra("A", "A2_quente", [quente, quente, lado_q], c.colecao("Tipografia"), prof=.52, b=.02)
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
    til = c.malha("Til", vs, fs, [quente], suave=False, col="Tipografia")
    bv = til.modifiers.new("Chanfro", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.harden_normals = .02, 3, "ANGLE", True
    til.parent = b.raiz
    rep = Vector((base_a.x - larg / 2 + (ct[0] - x0), base_a.y - .05, base_a.z - .5 + ct[1]))
    A.anima(til, "location", lambda t: (rep.x + 3.2 * (1 - A.sai(A.faixa(t, 9.70, 10.34), 1.6)), rep.y - 1.2 * (1 - A.sai(A.faixa(t, 9.70, 10.34), 2)),
                                         rep.z + 3.4 * (1 - A.entra(A.faixa(t, 9.70, 10.34), 1.7)) + (.10 * abs(A.pulso(t - 10.34, 2.6, .22)) if t > 10.34 else 0)), DUR, sub=2)
    A.anima(til, "rotation_euler", lambda t: (0, -2 * math.pi * 1.5 * (1 - A.sai(A.faixa(t, 9.70, 10.34), 1.4)), 0), DUR)
    A.visivel(til, [(0, False), (9.70, True)])

    # emergem do mar, uma a uma, no tempo da trilha
    sobe = {"V": 1.84, "A": 2.34, "N": 2.84, "G": 3.17, "U": 3.50, "A2": 3.84, "R": 4.0, "D": 4.5, "A3": 5.0}
    for k_, t0 in sobe.items():
        ob = a_comum if k_ == "A2" else b.o[k_]
        base = base_a if k_ == "A2" else b.base[k_].copy()
        if k_ == "A2":
            b.base["A2"] = base_a
        # enquanto a câmera passa, as letras estão espalhadas em profundidade como monólitos na água
        esp = {"V": (-5.0, 9, 1.0), "A": (-1.2, 15, .3), "N": (4.6, 11, .5), "G": (-7.0, 22, .0), "U": (2.4, 24, .3), "A2": (7.6, 20, .3), "R": (-3.2, 31, .0), "D": (5.2, 33, .3), "A3": (0.4, 40, .0)}[k_]

        def loc(t, base=base, esp=esp, t0=t0):
            e = A.sai(A.faixa(t, t0, t0 + 1.3), 2.6)
            z = -4.4 + (esp[2] + 2.75 + .15 * math.sin(t * 1.4 + esp[0])) * e + MAR * 0
            x = A.suave(A.faixa(t, 6.5 + .10 * (abs(esp[0]) % 3), 8.55))
            return tuple(Vector((esp[0], esp[1], z)).lerp(base, x))
        A.anima(ob, "location", loc, DUR)
        A.anima(ob, "scale", lambda t: (A.mix(1.9, 1.0, A.suave(A.faixa(t, 6.5, 8.55))),) * 3, DUR)
        rx, rz = (b.o[k_]["dx"], b.o[k_]["dz"])
        A.anima(ob, "rotation_euler", lambda t, rx=rx, rz=rz, esp=esp: (rx, 0, rz + A.mix(.5 * math.sin(esp[1]), 0, A.suave(A.faixa(t, 6.3, 8.5)))), DUR)
    A.anima(a_q, "location", lambda t: (base_a.x, base_a.y + .60 - .72 * A.mola(t - 8.62, 2.2, .5), base_a.z), DUR)
    A.visivel(a_q, [(0, False), (8.60, True)])
    A.visivel(a_comum, [(0, True), (8.95, False)])
    A.anima(ntq.t, calor.outputs[0].path_from_id("default_value"), lambda t: .55 + 1.4 * A.queda(t - 8.6, .5) * (t >= 8.6) + 1.3 * A.queda(t - 10.34, .35) * (t >= 10.34), DUR)
    for i, k_ in enumerate(("v", "e", "r", "o")):
        ob, base = b.nome[k_], b.base["n_" + k_].copy()
        t0 = 9.84 + i * .07
        A.anima(ob, "location", lambda t, base=base, t0=t0: (base.x, base.y + .05, base.z - 1.0 * (1 - A.mola(t - t0, 2.4, .5))), DUR)
        A.anima(ob, "scale", lambda t, t0=t0: (max(.001, A.lim(A.mola(t - t0, 2.4, .6), 0, 1.5)),) * 3, DUR)
        A.visivel(ob, [(0, False), (t0, True)])
    # recorte frontal suave para a leitura contra o sol
    L = luz.degrade(c, .85, cores=((1, .84, .66), (.70, .80, 1), (1, .9, .8)))
    luz.acende(c, L, lambda t: A.suave(A.faixa(t, 7.8, 9.4)))
    c.so_ilumina(L, [*b.todas().values(), a_comum, a_q, til], "Letras")
    br = c.area("Brasa", (.1, -.12, -.2), (.1, 5, -.2), (3.4, .9), 34, (1, .30, .04))
    A.anima(br.data, "energy", lambda t: 34 * A.suave(A.faixa(t, 9.8, 10.4)), DUR)
    c.so_ilumina([br], list(b.o.values()) + [a_comum], "Metal")

    # ------------------------------------------------ câmera: lancha -> grua
    c.camera(24, f=.9)
    kp = [(0, (0, -30, -1.30)), (2.0, (-.6, -14, -1.25)), (3.6, (1.3, -1.5, -1.05)), (5.2, (-.8, 9.5, -.55)), (6.4, (-1.2, 7.0, 1.6)), (7.6, (-.8, -5.5, 1.3)), (8.6, (0, -11.6, -.35)), (11.65, (0, -10.9, -.15))]
    ka = [(0, (.5, 0, -.9)), (2.0, (.6, 10, -.4)), (3.6, (.4, 24, -.3)), (5.2, (.8, 34, -.5)), (6.4, (.2, 26, -.4)), (7.6, (0, 6, .1)), (8.6, (0, 0, .05)), (11.65, (0, 0, .05))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, -4), (2.0, 6), (3.6, -7), (5.2, 5), (7.8, 0)]),
                   foco=lambda t: A.mix(9.0, 11.0, A.faixa(t, 6, 8.6)), lente=lambda t: A.trilha(t, [(0, 22), (5.2, 24), (8.6, 46), (11.65, 47)]), treme=.03)
    c.raios_de(lambda t: Vector(A.spline(t, kp)) + dir_sol(t) * 500, lambda t: .10 * A.suave(A.faixa(t, 4, 8.6)) + .16 * A.queda(t - 8.6, .5) * (t >= 8.6))
    return c
