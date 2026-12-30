"""Efeitos físicos reaproveitáveis: faíscas, poeira, pisos, feixes de luz e anéis de choque."""
import math

import numpy as np

from . import anim as A
from . import geo
from . import materiais as M


def faiscas(c, nome, t0, origem, n=160, vel=9.0, abre=.9, direcao=(0, -.4, 1), vida=.7, grav=9.0, cor=(1, .55, .18),
            forca=60, tam=.0062, semente=1, area=(.1, .05, .1), arrasto=1.6):
    """Jato de faíscas incandescentes: posição analítica (balística com arrasto) + esfriamento por idade."""
    r = np.random.default_rng(semente)
    P = np.array(origem) + r.uniform(-1, 1, (n, 3)) * np.array(area)
    d = np.array(direcao, float) / np.linalg.norm(direcao)
    V = d + r.normal(0, abre * .55, (n, 3))
    V = V / np.linalg.norm(V, axis=1)[:, None] * (vel * r.uniform(.25, 1.15, n) ** 1.3)[:, None]
    pts = geo.nuvem_pontos(c, nome, P, dict(v=V, vida=vida * r.uniform(.35, 1.2, n), atr=r.uniform(0, .05, n),
                                            tm=tam * r.uniform(.5, 1.6, n)), col="Efeitos")
    m, nt, out = M.novo("mat_" + nome)
    idade = nt.atrib("idade", "INSTANCER").outputs["Fac"]
    cor_ = nt.rampa(idade, [(0, (1, .93, .80)), (.25, cor), (.75, (cor[0] * .8, cor[1] * .25, cor[2] * .1)), (1, (0, 0, 0))])
    e = nt.no("ShaderNodeEmission", {"Color": cor_, "Strength": nt.conta("MULTIPLY", nt.faixa(idade, 0, 1, 1, .02), forca)})
    nt.t.links.new(e.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    grao = geo.peca(c, nome + "_grao", *_octa(), m)
    g = geo.GN("GN " + nome, c.fps)
    t = g.conta("SUBTRACT", g.conta("SUBTRACT", g.tempo, t0), g.atr("atr"))
    x = g.conta("DIVIDE", t, g.atr("vida"))
    k = g.conta("DIVIDE", g.conta("SUBTRACT", 1.0, g.conta("EXPONENT", g.conta("MULTIPLY", t, -arrasto))), arrasto)
    dsl = g.vet("ADD", g.vet("SCALE", g.atr("v", "FLOAT_VECTOR"), esc=k),
                g.xyz(0, 0, g.conta("MULTIPLY", g.conta("MULTIPLY", t, t), -grav / 2)))
    vz = g.vet("ADD", g.vet("SCALE", g.atr("v", "FLOAT_VECTOR"), esc=g.conta("EXPONENT", g.conta("MULTIPLY", t, -arrasto))),
               g.xyz(0, 0, g.conta("MULTIPLY", t, -grav)))
    vivo = g.conta("MULTIPLY", g.conta("GREATER_THAN", t, 0.0), g.conta("LESS_THAN", x, 1.0))
    ge = g.guarda(g.ent, "idade", x)
    ge = g.move(ge, desl=dsl)
    rot = g.no("FunctionNodeAlignRotationToVector", {"Vector": vz}, axis="Z").outputs[0]
    compr = g.conta("ADD", 1.5, g.conta("MULTIPLY", g.vet("LENGTH", vz), 3.0))
    s = g.conta("MULTIPLY", vivo, g.atr("tm"))
    inst = g.instancia(ge, g.objeto(grao), escala=g.xyz(s, s, g.conta("MULTIPLY", s, compr)), rot=rot)
    g.fim(inst, pts)
    return pts


def _octa():
    return ([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)],
            [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])


def poeira(c, nome="Poeira", n=500, caixa=(14, 10, 8), centro=(0, -2, 0), tam=.008, deriva=(.15, .05, .08), mat=None,
           semente=5, forca=0.0, cor=(1, 1, 1)):
    """Partículas em suspensão: só aparecem onde a luz passa (ou emitem fraquinho)."""
    r = np.random.default_rng(semente)
    P = np.array(centro) + r.uniform(-.5, .5, (n, 3)) * np.array(caixa)
    pts = geo.nuvem_pontos(c, nome, P, dict(tm=tam * r.uniform(.4, 1.7, n) ** 1.5), col="Efeitos")
    mat = mat or (M.emissor("mat_" + nome, cor, forca) if forca else M.fosco("mat_" + nome, (.9, .9, .9), .4))
    if forca:
        mat.cycles.emission_sampling = "NONE"
    grao = geo.peca(c, nome + "_grao", *_octa(), mat, suave=True)
    g = geo.GN("GN " + nome, c.fps)
    _, v = g.ruido(g.posicao(), .5, 1.0, w=g.conta("MULTIPLY", g.tempo, .25))
    d = g.vet("ADD", g.vet("SCALE", g.xyz(*deriva), esc=g.tempo), g.vet("SCALE", g.vet("SUBTRACT", v, (.5, .5, .5)), esc=.8))
    inst = g.instancia(g.move(g.ent, desl=d), g.objeto(grao), escala=g.atr("tm"))
    g.fim(inst, pts)
    return pts


def piso(c, z=-2.2, cor=(.004, .004, .005), rug=.06, tam=120, onda=0.0, y=0):
    """Vidro negro / laca: reflexo profundo sob a assinatura."""
    m, nt, out = M.novo("piso_negro")
    r = rug
    n = nt.no("ShaderNodeTexNoise", {"Vector": M._coord(nt), "Scale": .9, "Detail": 6, "Roughness": .6})
    r = nt.conta("ADD", rug, nt.conta("MULTIPLY", nt.faixa(n.outputs[0], .4, .7, 0, 1), rug * 1.2))
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": cor, "Roughness": r, "IOR": 1.5})
    if onda:
        n2 = nt.no("ShaderNodeTexNoise", {"Vector": M._coord(nt), "Scale": 1.6, "Detail": 2})
        nt.poe(p, "Normal", nt.no("ShaderNodeBump", {"Strength": onda, "Distance": .05, "Height": n2.outputs[0]}).outputs[0])
    nt.t.links.new(p.outputs[0], out.inputs[0])
    m["bsdf"] = p.name
    return c.plano("Piso", (tam, tam), (0, y, z), (0, 0, 0), m)


def cartao(c, nome, loc, alvo, tam, cor=(1, 1, 1), forca=1.0, queda=2.0, camera=True, pai=None):
    """Halo de luz visível (cartão aditivo com queda radial): brilho atmosférico barato, sem volume."""
    m, nt, out = M.novo("mat_" + nome)
    uv = nt.no("ShaderNodeTexCoord").outputs["UV"]
    d = nt.vet("LENGTH", nt.vet("SUBTRACT", uv, (.5, .5, 0)))
    f = nt.conta("POWER", nt.faixa(d, .5, 0, 0, 1, "SMOOTHSTEP"), queda)
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", f, forca)})
    tr = nt.no("ShaderNodeBsdfTransparent")
    ad = nt.no("ShaderNodeAddShader")
    nt.t.links.new(e.outputs[0], ad.inputs[0])
    nt.t.links.new(tr.outputs[0], ad.inputs[1])
    nt.t.links.new(ad.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    m["forca_no"] = [n.name for n in nt.t.nodes if n.type == "MATH"][-1]
    o = c.plano(nome, tam, loc, mat=m)
    c.aponta(o, alvo, eixo="Z")
    o.visible_shadow = False
    o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    o.visible_camera = camera
    if pai:
        o.parent = pai
    return o


def cone_luz(c, nome, topo, base, r0=.05, r1=1.0, cor=(1, 1, 1), forca=.6, seg=48, queda=1.6, macio=1.6):
    """Feixe volumétrico analítico: cone aditivo com borda macia (ângulo rasante) e queda ao longo do eixo."""
    from mathutils import Vector
    a, b = Vector(topo), Vector(base)
    ax = (b - a)
    L = ax.length
    q = ax.to_track_quat("Z", "Y").to_matrix()
    vs, fs = [], []
    nz = 12
    for j in range(nz + 1):
        x = j / nz
        r = r0 + (r1 - r0) * x
        for i in range(seg):
            an = 2 * math.pi * i / seg
            vs.append(tuple(a + q @ Vector((r * math.cos(an), r * math.sin(an), L * x))))
    for j in range(nz):
        for i in range(seg):
            k = (i + 1) % seg
            fs.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    m, nt, out = M.novo("mat_" + nome)
    lw = nt.no("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    borda = nt.conta("POWER", nt.conta("SUBTRACT", 1.0, lw), macio)
    x = nt.atrib("ao_longo").outputs["Fac"]
    f = nt.conta("MULTIPLY", borda, nt.conta("POWER", nt.conta("SUBTRACT", 1.0, x), queda))
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", f, forca)})
    tr = nt.no("ShaderNodeBsdfTransparent")
    ad = nt.no("ShaderNodeAddShader")
    nt.t.links.new(e.outputs[0], ad.inputs[0])
    nt.t.links.new(tr.outputs[0], ad.inputs[1])
    nt.t.links.new(ad.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    m["forca_no"] = [n.name for n in nt.t.nodes if n.type == "MATH"][-1]
    o = c.malha(nome, vs, fs, m, col="Efeitos")
    at = o.data.attributes.new("ao_longo", "FLOAT", "POINT")
    at.data.foreach_set("value", [j / nz for j in range(nz + 1) for _ in range(seg)])
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    return o


def fogo(c, nome, loc, tam, energia, semente=0.0, escala=1.0, vel=2.2, alt=.62, larg=1.9, forca=2.6, centro=(0, 0), dur=None, frente=True):
    """Lâmina de chama aditiva: turbulência advectada para cima, temperatura -> cor. Várias lâminas em
    profundidades diferentes dão paralaxe de volume. energia(t) = 0..1+ (0 apaga)."""
    m, nt, out = M.novo("mat_" + nome)
    uv = nt.vet("SUBTRACT", nt.no("ShaderNodeTexCoord").outputs["UV"], (.5, .5, 0))
    P = nt.vet("ADD", nt.vet("MULTIPLY", uv, (tam[0], tam[1], 0)), (-centro[0], -centro[1], 0))
    x, z, _ = (nt.no("ShaderNodeSeparateXYZ", {0: P}).outputs[i] for i in range(3))
    t, en = nt.no("ShaderNodeValue"), nt.no("ShaderNodeValue")
    t.name, en.name = "tempo", "energia"
    sobe = lambda k: nt.no("ShaderNodeCombineXYZ", {0: semente * 3.1, 1: nt.conta("MULTIPLY", t.outputs[0], -k)}).outputs[0]
    P2 = nt.vet("SCALE", P, esc=escala)
    dob = nt.no("ShaderNodeTexNoise", {"Vector": nt.vet("ADD", nt.vet("SCALE", P2, esc=.9), sobe(vel * .55)), "W": nt.conta("ADD", semente, nt.conta("MULTIPLY", t.outputs[0], .5)), "Scale": 1.0, "Detail": 3}, noise_dimensions="4D").outputs[1]
    Q = nt.vet("ADD", P2, nt.vet("SCALE", nt.vet("SUBTRACT", dob, (.5, .5, .5)), esc=1.25))
    n = nt.no("ShaderNodeTexNoise", {"Vector": nt.vet("ADD", nt.vet("MULTIPLY", Q, (1.7, .95, 1)), sobe(vel)), "W": nt.conta("ADD", semente * 2, nt.conta("MULTIPLY", t.outputs[0], .8)), "Scale": 1.0, "Detail": 7, "Roughness": .56}, noise_dimensions="4D").outputs[0]
    ex = nt.conta("POWER", nt.conta("ABSOLUTE", nt.conta("DIVIDE", x, larg)), 2.6)
    # queda rápida embaixo, longa em cima (a chama sobe)
    zz = nt.conta("DIVIDE", z, nt.mistura(nt.faixa(z, -.05, .05), alt * .62, alt * 1.75, tipo="FLOAT"))
    ez = nt.conta("MULTIPLY", zz, zz)
    env = nt.conta("EXPONENT", nt.conta("MULTIPLY", nt.conta("ADD", ex, ez), -1.0))
    f = nt.conta("SUBTRACT", nt.conta("ADD", nt.conta("MULTIPLY", n, 1.9), nt.conta("MULTIPLY", env, 1.25)), nt.conta("SUBTRACT", 2.02, nt.conta("MULTIPLY", en.outputs[0], .55)))
    f = nt.conta("MULTIPLY", nt.faixa(f, 0, .85, 0, 1), nt.faixa(env, .02, .22, 0, 1, "SMOOTHSTEP"))
    cor = nt.rampa(f, [(0, (0, 0, 0)), (.14, (.30, .012, .0)), (.38, (1, .12, .004)), (.66, (1, .36, .02)), (1, (1, .74, .26))])
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", nt.conta("MULTIPLY", nt.conta("ADD", .25, f), forca), nt.conta("MINIMUM", en.outputs[0], 1.0))})
    ad = nt.no("ShaderNodeAddShader")
    # a chama também cobre um pouco o que está atrás (fuligem/plasma opticamente denso)
    tr = nt.no("ShaderNodeBsdfTransparent", {"Color": nt.rampa(nt.conta("MULTIPLY", f, nt.conta("MINIMUM", en.outputs[0], 1.0)), [(0, (1, 1, 1)), (.8, (.35, .30, .28))])})
    nt.t.links.new(e.outputs[0], ad.inputs[0])
    nt.t.links.new(tr.outputs[0], ad.inputs[1])
    nt.t.links.new(ad.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    A.anima(nt.t, t.outputs[0].path_from_id("default_value"), lambda q: q, c.dur, c.fps)
    A.anima(nt.t, en.outputs[0].path_from_id("default_value"), energia, c.dur, c.fps)
    o = c.plano(nome, tam, loc, (math.radians(90), 0, 0), m)
    o.visible_shadow = o.visible_diffuse = False
    return o


def forca_mat(c, o, func, t0=0.0):
    """Anima o multiplicador de emissão de cartões, cones e painéis."""
    c.forca_painel(o, func, t0)


def treme(t, golpes, amp=.05, f=9.0, tau=.14):
    """Tremor de câmera a partir de uma lista de instantes de impacto (ou (instante, peso))."""
    x = y = z = 0.0
    for g in golpes:
        g, p = g if isinstance(g, (tuple, list)) else (g, 1.0)
        d = t - g
        if d >= 0:
            e = amp * p * math.exp(-d / tau)
            x += e * math.sin(2 * math.pi * f * d + g * 7)
            y += e * math.sin(2 * math.pi * f * .83 * d + g * 3 + 1)
            z += e * math.cos(2 * math.pi * f * 1.17 * d + g * 5)
    return x, y, z
