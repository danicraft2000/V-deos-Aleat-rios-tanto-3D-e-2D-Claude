"""Bolas esportivas modeladas: gomos inflados e costuras em relevo (deslocamento real, não textura)."""
import math

import bpy
import numpy as np

from . import materiais as M


def _ico(sub):
    f = (1 + 5 ** .5) / 2
    V = [(-1, f, 0), (1, f, 0), (-1, -f, 0), (1, -f, 0), (0, -1, f), (0, 1, f), (0, -1, -f), (0, 1, -f), (f, 0, -1), (f, 0, 1), (-f, 0, -1), (-f, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4),
         (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = np.array(V, float)
    V /= np.linalg.norm(V, axis=1)[:, None]
    F = np.array(F)
    base = V.copy(), F.copy()
    for _ in range(sub):
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        u, inv = np.unique(e, axis=0, return_inverse=True)
        m = V[u[:, 0]] + V[u[:, 1]]
        m /= np.linalg.norm(m, axis=1)[:, None]
        n, k = len(V), len(F)
        a, b, c = inv.ravel()[:k] + n, inv.ravel()[k:2 * k] + n, inv.ravel()[2 * k:] + n
        V = np.vstack([V, m])
        F = np.concatenate([np.stack(t, 1) for t in ((F[:, 0], a, c), (F[:, 1], b, a), (F[:, 2], c, b), (a, b, c))])
    return V, F, base


def _objeto(c, nome, P, r, cor, F, mat):
    me = bpy.data.meshes.new(nome)
    me.from_pydata((P * r[:, None]).tolist(), [], F.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    at = me.attributes.new("cor", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.c_[cor, np.ones(len(cor))].astype(np.float32).ravel())
    me.materials.append(mat)
    me.update()
    o = bpy.data.objects.new(nome, me)
    return c.add(o, "Bolas")


def _material(nome, rug=.45, bump=0.0, escala=60, tipo="voronoi", coat=0.0, sheen=0.0, sss=0.0):
    """Superfície com `alfa` por instância (rastros estroboscópicos esmaecem sem sumir de vez)."""
    m, nt, out = M.novo(nome)
    cor = nt.atrib("cor").outputs["Color"]
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": cor, "Roughness": rug, "Coat Weight": coat, "Coat Roughness": .12,
                                           "Sheen Weight": sheen, "Sheen Roughness": .5})
    if sss:
        nt.poe(p, "Subsurface Weight", sss)
        nt.poe(p, "Subsurface Scale", .03)
    if bump:
        tc = nt.no("ShaderNodeTexCoord").outputs["Object"]
        if tipo == "voronoi":
            h = nt.conta("SUBTRACT", 1.0, nt.no("ShaderNodeTexVoronoi", {"Vector": tc, "Scale": escala}).outputs[0])
        else:
            h = nt.no("ShaderNodeTexNoise", {"Vector": tc, "Scale": escala, "Detail": 4, "Roughness": .75}).outputs[0]
        nt.poe(p, "Normal", nt.no("ShaderNodeBump", {"Strength": bump, "Distance": .02, "Height": h}).outputs[0])
    al = nt.no("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="alfa").outputs["Fac"]
    fixo = nt.no("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="solida").outputs["Fac"]
    f = nt.conta("MAXIMUM", al, fixo)
    nt.poe(p, "Specular IOR Level", nt.conta("ADD", .10, nt.conta("MULTIPLY", fixo, .40)))      # as cópias congeladas são foscas: sem faíscas nos poros
    tr = nt.no("ShaderNodeBsdfTransparent")
    mx = nt.no("ShaderNodeMixShader", {0: f})
    nt.t.links.new(tr.outputs[0], mx.inputs[1])
    nt.t.links.new(p.outputs[0], mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    m["bsdf"] = p.name
    return m


def basquete(c, raio=.3, sub=6):
    V, F, _ = _ico(sub)
    x, y, z = V.T
    d = np.minimum.reduce([np.abs(x), np.abs(z), np.abs(np.abs(y) - (.60 + .10 * (z * z)))])
    s = np.exp(-(d / .020) ** 2)
    cor = np.outer(1 - s, (.58, .155, .035)) + np.outer(s, (.006, .005, .005))
    return _objeto(c, "Basquete", V, raio * (1 - .022 * s), cor, F, _material("couro_basquete", .48, .55, 74))


def tenis(c, raio=.17, sub=6):
    V, F, _ = _ico(sub)
    t = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    a, b = .75, .25
    C = np.stack([a * np.cos(t) + b * np.cos(3 * t), a * np.sin(t) - b * np.sin(3 * t), 2 * math.sqrt(a * b) * np.sin(2 * t)], 1)
    C /= np.linalg.norm(C, axis=1)[:, None]
    d = np.arccos(np.clip((V @ C.T).max(1), -1, 1))
    s = np.exp(-(d / .045) ** 4)
    cor = np.outer(1 - s, (.62, .78, .05)) + np.outer(s, (.75, .75, .70))
    return _objeto(c, "Tenis", V, raio * (1 - .02 * s), cor, F, _material("feltro_tenis", .95, .9, 38, "noise", sheen=.9))


def volei(c, raio=.29, sub=6):
    V, F, _ = _ico(sub)
    ax = np.abs(V).argmax(1)
    u_, v_ = (ax + 1) % 3, (ax + 2) % 3
    i = np.arange(len(V))
    mx = np.abs(V[i, ax])
    # cubo -> esfera com faixas de largura quase constante
    u = np.arctan(V[i, u_] / mx) / (np.pi / 4)
    v = np.arctan(V[i, v_] / mx) / (np.pi / 4)
    f = np.clip(np.floor((u + 1) * 1.5), 0, 2).astype(int)
    db = np.minimum.reduce([np.abs(u + 1 / 3), np.abs(u - 1 / 3), 1 - np.abs(u), 1 - np.abs(v)])
    s = np.exp(-(db / .022) ** 2)
    pal = np.array([(.80, .47, .01), (.86, .86, .84), (.012, .03, .30)])
    sinal = (V[i, ax] > 0).astype(int)
    cor = pal[(f + ax + sinal) % 3] * (1 - .75 * s)[:, None]
    return _objeto(c, "Volei", V, raio * (1 - .028 * s), cor, F, _material("couro_volei", .33, .16, 95, coat=.25))


def futebol(c, raio=.33, sub=6):
    V, F, (iv, ifc) = _ico(sub)
    N6 = iv[ifc].mean(1)
    N6 /= np.linalg.norm(N6, axis=1)[:, None]
    # distâncias das faces do icosaedro truncado
    d5, d6 = .9393, .9149
    D = np.concatenate([V @ iv.T / d5, V @ N6.T / d6], 1)
    o = np.sort(D, 1)
    gap = o[:, -1] - o[:, -2]
    pent = D.argmax(1) < 12
    s = np.exp(-(gap / .012) ** 2)
    puff = 1 - np.exp(-gap / .05)
    cor = np.where(pent[:, None], (.012, .012, .014), (.84, .84, .82)) * (1 - .8 * s)[:, None]
    return _objeto(c, "Futebol", V, raio * (.975 + .025 * puff - .02 * s), cor, F, _material("couro_futebol", .28, .10, 120, coat=.35))


# ---------------------------------------------------------------- trajetória e rastro estroboscópico
class Quique:
    """Bola quicando sobre um plano y=0 (a face das letras), com gravidade para +Y.

    toques = [(t, (x, z)), ...]; entra/sai = segundos antes/depois; vh = velocidade vertical de saída.
    """

    def __init__(self, toques, raio, g=9.0, entra=.5, sai=.6, vh=3.2, h0=2.2, vsai=None, y0=0.0):
        self.T = toques
        self.r, self.g, self.te, self.ts, self.vh, self.h0, self.y0 = raio, g, entra, sai, vh, h0, y0
        self.vsai = vsai
        self.t0, self.t1 = toques[0][0] - entra, toques[-1][0] + sai

    def pos(self, t):
        T = self.T
        if t <= T[0][0]:
            a, b = T[0], T[1] if len(T) > 1 else (T[0][0] + 1, T[0][1])
            v = [(b[1][k] - a[1][k]) / (b[0] - a[0]) for k in (0, 1)] if not hasattr(self, "ve") else self.ve
            d = t - a[0]
            h = self.h0 * max(0, -d / self.te) ** 1.0 * (1 + .6 * max(0, 1 + d / self.te))
            x, z = a[1][0] + v[0] * d, a[1][1] + v[1] * d
        elif t >= T[-1][0]:
            a, b = T[-2] if len(T) > 1 else T[-1], T[-1]
            v = self.vsai or [(b[1][k] - a[1][k]) / max(.2, b[0] - a[0]) for k in (0, 1)]
            d = t - b[0]
            h = self.vh * d - .5 * self.g * d * d
            x, z = b[1][0] + v[0] * d, b[1][1] + v[1] * d
        else:
            i = max(j for j in range(len(T)) if T[j][0] <= t)
            a, b = T[i], T[i + 1]
            u = (t - a[0]) / (b[0] - a[0])
            h = .5 * self.g * (t - a[0]) * (b[0] - t)
            x, z = a[1][0] + (b[1][0] - a[1][0]) * u, a[1][1] + (b[1][1] - a[1][1]) * u
        return (x, self.y0 - self.r - max(h, -.0), z)

    def rot(self, t):
        # giro contínuo coerente com o deslocamento
        n = 40
        s = 0.0
        p0 = self.pos(self.t0)
        for i in range(1, n + 1):
            p = self.pos(self.t0 + (t - self.t0) * i / n)
            s += math.hypot(p[0] - p0[0], p[2] - p0[2])
            p0 = p
        return (s / self.r * .55 + (t - self.t0) * 1.5, .6, s / self.r * .30)


def anima_bola(c, bola, q, dt=.05, tau=.45, vida=1.1, alfa=.75):
    """Bola sólida + cópias congeladas no espaço (Edgerton): cada disparo do estrobo deixa uma."""
    from . import anim as A
    from . import geo
    bola["solida"] = 1.0
    A.anima(bola, "location", q.pos, c.dur, c.fps, sub=2)
    A.anima(bola, "rotation_euler", q.rot, c.dur, c.fps)
    A.visivel(bola, [(0, q.t0 <= 0), (q.t0, True), (q.t1, False)])
    molde = bpy.data.objects.new(bola.name + "_molde", bola.data)
    c.add(molde, "Pecas")
    geo.esconde(molde)
    molde["solida"] = 0.0
    ts = np.arange(max(0, q.t0) + dt * .5, q.t1, dt)
    P = [q.pos(t) for t in ts]
    R = [q.rot(t) for t in ts]
    pts = geo.nuvem_pontos(c, bola.name + "_rastro", P, dict(tq=ts, rot=R), col="Efeitos")
    g = geo.GN("GN rastro " + bola.name, c.fps)
    idade = g.conta("SUBTRACT", g.tempo, g.conta("ADD", g.atr("tq"), dt * .55))
    al = g.conta("MULTIPLY", g.conta("EXPONENT", g.conta("DIVIDE", idade, -tau)), alfa)
    vivo = g.conta("MULTIPLY", g.conta("GREATER_THAN", idade, 0), g.conta("LESS_THAN", idade, vida))
    ge = g.guarda(g.ent, "alfa", g.conta("MULTIPLY", al, g.faixa(idade, vida * .7, vida, 1, 0)))
    g.fim(g.instancia(ge, g.objeto(molde), escala=g.conta("MULTIPLY", vivo, .985), rot=g.rotor(g.atr("rot", "FLOAT_VECTOR"))), pts)
    return pts


def grama(c, obj, n=9000, altura=.10, larg=.010, semente=2, cor=((.045, .30, .015), (.17, .55, .03)), linha=None):
    """Grama de estádio nascendo da face frontal (material 0) de uma letra. linha=(x0, x1): faixa de cal."""
    from . import geo
    m, nt, out = M.novo("grama_" + obj.name)
    al = nt.atrib("alt").outputs["Fac"]
    rn = nt.no("ShaderNodeObjectInfo").outputs["Random"]
    cal = nt.atrib("cal", "INSTANCER").outputs["Fac"]
    base = nt.mistura(rn, (*cor[0], 1), (*cor[1], 1))
    cor_ = nt.mistura(al, nt.mistura(1.0, base, (.35, .4, .3, 1), modo="MULTIPLY"), base)
    cor_ = nt.mistura(nt.conta("MULTIPLY", cal, nt.faixa(al, .2, .8)), cor_, (.8, .8, .78, 1))
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": cor_, "Roughness": .42, "Specular IOR Level": .45,
                                           "Transmission Weight": 0.0, "Subsurface Weight": .0})
    tl = nt.no("ShaderNodeBsdfTranslucent", {"Color": cor_})
    mx = nt.no("ShaderNodeMixShader", {0: .28})
    nt.t.links.new(p.outputs[0], mx.inputs[1])
    nt.t.links.new(tl.outputs[0], mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    col = c.colecao("Laminas")
    r = np.random.default_rng(semente)
    for k in range(4):
        vs, fs, at = [], [], []
        curva, seg = r.uniform(.15, .55), 4
        for j in range(seg + 1):
            u = j / seg
            w = larg * (1 - u ** 1.6) * .5 + larg * .04
            y, x0 = -altura * u * (1 - .12 * u), curva * altura * u * u
            vs += [(-w + x0, y, .15 * w), (w + x0, y, -.15 * w)]
            at += [u, u]
            if j:
                fs.append((2 * j - 2, 2 * j - 1, 2 * j + 1, 2 * j))
        o = c.malha(f"lamina{k}_{obj.name}", vs, fs, m)
        a = o.data.attributes.new("alt", "FLOAT", "POINT")
        a.data.foreach_set("value", at)
        for cc in list(o.users_collection):
            cc.objects.unlink(o)
        col.objects.link(o)
        geo.esconde(o)
        o.location = (0, 0, 0)
    col.hide_render = True
    g = geo.GN("GN grama " + obj.name, c.fps)
    sel = g.igual(g.no("GeometryNodeInputMaterialIndex").outputs[0], 0)
    d = g.no("GeometryNodeDistributePointsOnFaces", {"Mesh": g.ent, "Selection": sel})
    area = .36
    d.inputs["Density"].default_value = n / area
    d.inputs["Seed"].default_value = semente
    r1 = g.aleatorio(0, 6.283, semente)
    r2 = g.aleatorio(-.42, .42, semente + 1)
    r3 = g.aleatorio(-.42, .42, semente + 2)
    es = g.aleatorio(.55, 1.15, semente + 3)
    rot = g.rotor(g.xyz(r2, r1, r3))
    pts = d.outputs["Points"]
    if linha:
        x, _, _ = g.sep(g.posicao())
        f = g.conta("MULTIPLY", g.conta("GREATER_THAN", x, linha[0]), g.conta("LESS_THAN", x, linha[1]))
    else:
        f = g.valor(0.0)
    pts = g.guarda(pts, "cal", f)
    ins = g.instancia(pts, g.colecao(col), escala=es, rot=rot, escolhe=g.aleatorio(0, 3, semente + 4, tipo="INT"))
    g.fim(g.junta(g.ent, ins), obj)
    return m
