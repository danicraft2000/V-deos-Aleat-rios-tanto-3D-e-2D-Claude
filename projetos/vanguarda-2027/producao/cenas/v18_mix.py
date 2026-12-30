"""18 · VANGUARDA MIX — "Ferrofluido"

Mix é mistura: um líquido magnético preto que dança no campo das letras de metal. Cada letra de
VANGUARDA é um ímã em órbita; os espinhos do fluido (instabilidade de Rosensweig) perseguem as mais
próximas e batem no tempo dos 130 BPM. A gota se divide em três e, só pela tensão superficial (fluxo
de curvatura calculado de verdade), cada uma cristaliza em letra: M, I, X. A cada tempo a dupla de
cores é remixada, até fechar no roxo com laranja de 2004.
"""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from vg import anim as A
from vg import efeitos as E
from vg import fluido, geo, luz
from vg import materiais as M
from vg.bloco import Bloco, texto
from vg.cena import Cena

DUR = 7.3
AUDIO = (152.85, 7.31)
STORY = [.25, .72, 1.25, 1.80, 2.45, 3.15, 3.95, 5.0, 6.7]
B = .2308                                                # um tempo de 130 BPM dividido em dois
BATE = [.0, .23, .58, .69, .93, 1.15, 1.39, 1.62, 2.08, 2.54, 2.77, 3.0, 3.46, 3.92, 4.39, 4.62, 4.85]
DIVIDE = 1.15
H = 1.60                                                 # altura de MIX em relação à maiúscula
# (face, lateral) por tempo: a história de cores de 2004 remixada
PARES = [(2.0, (.95, .03, .02), (.03, .06, .80)), (2.77, (.95, .05, .35), (.95, .30, .01)), (3.23, (.95, .52, .01), (.03, .45, .05)), (3.69, (.95, .70, .02), (.25, .03, .55)), (4.39, (.17, .055, .62), (.98, .26, .006))]

KP = [(0, (-1.05, -1.95, .62)), (.60, (-.35, -2.25, .30)), (1.05, (.55, -2.55, -.05)), (1.55, (1.4, -4.6, -.7)), (2.54, (.9, -6.6, -.5)), (3.46, (-1.1, -7.6, .7)), (4.39, (-.5, -9.0, .3)), (5.2, (0, -9.6, 0)), (7.3, (0, -9.0, 0))]


def monta():
    c = Cena("18_mix", "Vanguarda Mix", DUR)
    c.pos.update(bloom=.30, limiar=1.4, tam=.58, vinheta=.32, dispersao=.008)
    P = luz.estudio(c, frente=.36, lateral=8, topo=6, amb=.30, cor_e=(1, .55, .22), cor_d=(.50, .34, 1))
    face = M.aluminio("face", rug=.24, aniso=.55, escova="x", riscos=.22)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.18, aniso=0, escova=None)]
    b = Bloco(c, "mix", mats, prof=.42)
    luz.desalinha(b, 1.4, 18)

    # ------------------------------------------------ tinta magnética: preta enquanto líquida, colorida quando cristaliza
    def cor_t(t, q):
        v = PARES[0][1 + q]
        for t0, *par in PARES[1:]:
            v = A.mix(v, par[q], A.suave(A.faixa(t, t0 - .03, t0 + .07)))
        return (*v, 1)

    def tinta(nome, q, rug, escova=None):
        m = M.anodizado(nome, (.1, .1, .1), rug=rug, escova=escova or "x", aniso=.35 if escova else 0, filme_metal=.62)
        nt = M.NT(m.node_tree)
        p = M.bsdf(m)
        rgb = nt.no("ShaderNodeRGB")
        claro = .0 if nome != "mix_quina" else .38                      # quina polida: devolve mais luz que a face

        def viva(t):                                                    # clareia sem mudar o matiz (amarelo não vira limão)
            v = cor_t(t, q % 2)[:3]
            k = 1.0 if claro else min(1.45, 1 / max(v))
            return (*(min(1, claro + k * u) for u in v), 1)
        A.anima(nt.t, rgb.outputs[0].path_from_id("default_value"), viva, DUR)
        cor = rgb.outputs[0]
        if q == 0:                                        # degradê claro -> escuro dentro da letra, como no original
            z = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeTexCoord").outputs["Object"]})
            f = nt.faixa(nt.conta("ADD", z.outputs[2], nt.conta("MULTIPLY", z.outputs[0], -.55)), -1.1, 1.1, .42, 0)
            gr = nt.no("ShaderNodeValue")                  # só na dupla final, como em 2004
            A.anima(nt.t, gr.outputs[0].path_from_id("default_value"), lambda t: .12 + .88 * A.suave(A.faixa(t, 4.3, 4.6)), DUR)
            cor = nt.mistura(nt.conta("MULTIPLY", f, gr.outputs[0]), cor, (.80, .74, .95, 1))
        s = nt.atrib("solido", "OBJECT").outputs["Fac"]
        nt.poe(p, "Base Color", nt.mistura(s, (.0022, .0022, .0028, 1), cor))
        nt.poe(p, "Roughness", nt.mistura(s, .045, rug, tipo="FLOAT"))
        nt.poe(p, "Metallic", nt.mistura(s, 0.0, .94, tipo="FLOAT"))      # anodizado: a cor está no metal, não numa tinta por cima
        nt.poe(p, "Coat Weight", nt.mistura(s, 1.0, .30, tipo="FLOAT"))
        return m
    tin = [tinta("mix_face", 0, .21, "x"), tinta("mix_quina", 0, .07), tinta("mix_lado", 1, .20, "z")]
    ferro = M.laca("ferrofluido", (.0020, .0020, .0026), rug=.05, coat=1.0, coat_rug=.02)

    # ------------------------------------------------ órbita dos ímãs (as oito letras de metal + A)
    ordem = ["V", "A", "N", "G", "U", "A2", "R", "D", "A3"]
    trava = {"V": 3.92, "A": 3.98, "N": 4.04, "G": 4.39, "U": 4.44, "A2": 4.49, "R": 4.54, "D": 4.62, "A3": 4.72}
    r = np.random.default_rng(18)
    orb = {}
    for i, k in enumerate(ordem):
        f0 = 2 * math.pi * i / 9 + r.uniform(-.2, .2)
        inc = r.uniform(-.75, .75)
        R_ = 2.05 + .55 * (i % 3) + r.uniform(-.1, .1)
        a_ = Vector((math.cos(f0), math.sin(f0) * .8, math.sin(f0 * 1.7) * .55)).normalized()
        b_ = Vector((-math.sin(f0), math.cos(f0), inc)).normalized()
        b_ = (b_ - a_ * a_.dot(b_)).normalized()
        w = 1.55 + r.uniform(-.3, .3)
        eixo = Vector(r.normal(size=3)).normalized()
        g0 = Quaternion(Vector(r.normal(size=3)).normalized(), r.uniform(1, 5))
        orb[k] = (R_, a_, b_, w, eixo, g0)

    def orbita(k, t):
        R_, a_, b_, w, *_ = orb[k]
        # nos tempos fortes o campo puxa a letra para perto
        R2 = R_ * (1 - .10 * sum(A.queda(t - h, .16) for h in BATE if 0 <= t - h < 1)) + 1.2 * A.suave(A.faixa(t, 1.2, 2.2))
        an = w * t + .25 * math.sin(2.2 * t)
        p = (a_ * math.cos(an) + b_ * math.sin(an)) * R2
        p = Vector((p.x * 1.25, p.y, p.z))
        # ninguém atropela a lente: quem cruza o eixo da câmera desvia para a borda do quadro
        cam = Vector(A.spline(t, KP))
        d = p - cam
        ax = (Vector((0, -.4, 0)) - cam).normalized()
        prof_ = d.dot(ax)
        lat = d - ax * prof_
        if prof_ < cam.length:
            m_ = .95 if t < 1.3 else 1.75
            falta = m_ - lat.length
            if falta > 0:
                p += (lat.normalized() if lat.length > 1e-3 else Vector((1, 0, 0))) * falta * A.suave(A.faixa(cam.length - prof_, 0, .8))
        return p
    for k in ordem:
        o, base, t1 = b.o[k], b.base[k].copy(), trava[k]
        _, _, _, _, eixo, g0 = orb[k]
        fim = (Matrix.Rotation(o["dz"], 3, "Z") @ Matrix.Rotation(o["dx"], 3, "X")).to_quaternion()

        def loc(t, k=k, base=base, t1=t1):
            x = A.entra(A.faixa(t, t1 - .52, t1), 2.4)           # ímã: acelera até grudar
            p = orbita(k, min(t, t1))
            q = p.lerp(base, x)
            q.y += .16 * A.pulso(t - t1, 5.0, .22) if t > t1 else 0
            return tuple(q)

        def rot(t, eixo=eixo, g0=g0, t1=t1, fim=fim):
            q = Quaternion(eixo, 2.0 * min(t, t1)) @ g0
            return tuple(q.slerp(fim, A.entra(A.faixa(t, t1 - .52, t1), 2.0)))
        o.rotation_mode = "QUATERNION"
        A.anima(o, "location", loc, DUR)
        A.anima(o, "rotation_quaternion", rot, DUR)

    # ------------------------------------------------ a gota-mãe
    R0 = .345 * H * 1.42
    mae = fluido.esfera(c, "Gota mae", R0, ferro, sub=7, n=250, semente=3)
    pulsa = lambda t: .10 + .30 * sum(A.queda(t - h + .03, .13) for h in BATE if t >= h - .03 and h <= DIVIDE) + .16 * A.suave(A.faixa(t, .0, 1.1))
    fluido.espinhos(c, mae, [b.o[k] for k in ordem], lambda t: pulsa(t) * (1 - .8 * A.faixa(t, DIVIDE + .02, DIVIDE + .2)), expo=7.0, incha=.16)
    A.anima(mae, "scale", lambda t: (max(.001, 1 + .05 * A.queda(t - DIVIDE + .12, .1) * (t > DIVIDE - .12) - .72 * A.suave(A.faixa(t, DIVIDE, DIVIDE + .22))),) * 3, DUR)
    A.anima(mae, "rotation_euler", lambda t: (.25 * math.sin(t), .2 * t, .55 * t), DUR)
    A.visivel(mae, [(0, True), (DIVIDE + .22, False)])

    # ------------------------------------------------ as três gotas -> M I X
    diag = c.vazio("Diagonal MIX", (-.10, -1.02, -.02))
    Rd = Matrix.Rotation(math.radians(15), 4, "Z") @ Matrix.Rotation(math.radians(8), 4, "X") @ Matrix.Rotation(-math.radians(29), 4, "Y")      # vira para mostrar as laterais laranja
    diag.rotation_euler = Rd.to_euler()
    inv = (Matrix.Translation((-.10, -1.02, -.02)) @ Rd).inverted()
    prontas = texto(c, "MIX", tin, h=H, prof=.36 * H, borda="macio", chanfro=.022 * H, pai=diag, col="Tipografia", prefixo="mix", esp=.06)
    nasce = {"M": 2.08, "I": 2.54, "X": 3.0}
    # giros do final: (letra) -> [(tempo de chegada, duração, eixo, voltas)]
    giros = {"M": [(3.46, 1.3, (0, 0, 1), 1), (5.08, .44, (0, 0, 1), 1), (5.78, .52, (1, 0, 0), 1)],
             "I": [(3.70, 1.1, (1, 0, 0), 1), (5.31, .44, (1, 0, 0), 1), (5.92, .52, (0, 0, 1), 1)],
             "X": [(3.92, .9, (0, 1, 0), 1), (5.54, .44, (0, 0, 1), -1), (6.06, .52, (0, 1, 0), 1)]}
    lado = {"M": Vector((-1.75, -1.0, -.50)), "I": Vector((.05, -1.5, .70)), "X": Vector((1.75, -.9, -.25))}
    r3 = A.Ruido(31)
    for i, (ch, o) in enumerate(zip("MIX", prontas)):
        base = o.location.copy()
        t0 = nasce[ch]
        gm = fluido.gota_letra(c, ch, H, tin, n=100, semente=5 + i)
        o.rotation_mode = "QUATERNION"
        pl = lado[ch]

        def loc(t, base=base, pl=pl, i=i, t0=t0, inv=inv):
            x = A.mola(t - DIVIDE, 1.15, .62)
            an = .75 * (t - DIVIDE)
            p = Vector((pl.x * math.cos(an * .5) - .5 * pl.y * math.sin(an * .5), pl.y * math.cos(an * .5) + .35 * pl.x * math.sin(an * .5), pl.z)) * x
            p += Vector(r3.vec(t * .8 + i * 9)) * .16
            p = inv @ p
            y = A.suave(A.faixa(t, 3.55, 4.62))
            q = p.lerp(base, y)
            q.y -= .9 * math.sin(math.pi * y) + .55 * sum(math.sin(math.pi * A.faixa(t, h - d, h)) for h, d, _, _ in giros["MIX"[i]][1:])
            return tuple(q)

        def rot(t, ch=ch):
            q = Quaternion()
            for h, d, ax, v in giros[ch]:
                e = A.suave(A.faixa(t, h - d, h)) + (.018 * A.pulso(t - h, 4.5, .25) if t > h else 0)
                q = Quaternion(ax, 2 * math.pi * v * (e - 1)) @ q
            return tuple(q)
        A.anima(o, "location", loc, DUR)
        A.anima(o, "rotation_quaternion", rot, DUR)
        gm.parent = o
        ini, fim_ = gm["ini"], gm["fim"]
        cres = lambda t, t0=t0: A.suave(A.faixa(t, t0 - .30, t0 + .20)) ** .9
        sk = gm.data.shape_keys
        A.anima(sk, "eval_time", lambda t, ini=ini, fim_=fim_, cres=cres: ini + (fim_ - ini) * cres(t), DUR)
        fluido.espinhos(c, gm, [b.o[k] for k in ordem], lambda t, cres=cres, t0=t0: (.16 + .26 * sum(A.queda(t - h + .03, .12) for h in BATE if t >= h - .03 and t - h < 1)) * (1 - A.suave(A.faixa(t, t0 - .30, t0 + .02))) * A.suave(A.faixa(t, DIVIDE, DIVIDE + .3)), expo=5.0, incha=.10)
        for q in (o, gm):
            q["solido"] = 0.0
            A.anima(q, '["solido"]', lambda t, t0=t0: A.suave(A.faixa(t, t0 - .04, t0 + .30)), DUR)
        A.visivel(gm, [(0, False), (DIVIDE - .02, True), (t0 + .24, False)])
        A.visivel(o, [(0, False), (t0 + .24, True)])

    # respingos da divisão
    n = 150
    d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    pts = geo.nuvem_pontos(c, "Respingos", d * R0 * .8, dict(v=d * r.uniform(.8, 4.6, (n, 1)) * np.array([1.5, .9, .8]), tm=.050 * r.uniform(.25, 1.0, n) ** 1.6 + .006, vida=r.uniform(.5, 1.3, n)), col="Fluido")
    g = geo.GN("GN Respingos")
    t = g.conta("SUBTRACT", g.tempo, DIVIDE)
    s = g.conta("MULTIPLY", g.conta("SUBTRACT", 1.0, g.conta("EXPONENT", g.conta("MULTIPLY", t, -2.2))), .46)
    vivo = g.conta("MULTIPLY", g.conta("GREATER_THAN", t, 0.0), g.faixa(g.conta("DIVIDE", t, g.atr("vida")), .5, 1.0, 1.0, 0.0))
    import bmesh
    import bpy
    me = bpy.data.meshes.new("gotinha")
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(ferro)
    got = geo.esconde(c.add(bpy.data.objects.new("gotinha", me), "Pecas"))
    g.fim(g.instancia(g.move(g.ent, desl=g.vet("SCALE", g.atr("v", "FLOAT_VECTOR"), esc=s)), g.objeto(got), escala=g.conta("MULTIPLY", g.atr("tm"), vivo)), pts)

    # ------------------------------------------------ luz: preto líquido precisa de contornos limpos de cor
    K = [c.area("Laranja", (-3.4, -1.2, 2.6), (0, 0, 0), (.7, 3.2), 420, (1, .34, .05)), c.area("Violeta", (3.4, -.6, -2.2), (0, 0, 0), (.7, 3.2), 480, (.30, .13, 1)),
         c.area("Fio branco", (.6, -2.4, 3.4), (0, 0, 0), (2.8, .35), 210, (1, 1, 1)), c.area("Contra", (0, 3.6, 1.0), (0, 0, 0), (4.6, .5), 300, (.8, .85, 1))]
    c.so_ilumina(K, [*b.o.values(), *c.colecao("Fluido").objects], "Metal e liquido")
    luz.acende(c, K, lambda t: (.75 + .5 * sum(A.queda(t - h, .12) for h in BATE if 0 <= t - h < 1)) * (1 - .82 * A.suave(A.faixa(t, 3.4, 4.6))))
    # dois véus enormes que só o líquido enxerga: é o contorno que desenha preto sobre preto
    V = [c.painel("Veu laranja", (-4.2, 1.6, 1.4), (0, -.4, 0), (4.2, 8), 5.0, (1, .30, .04), borda=.5), c.painel("Veu violeta", (4.2, 1.6, -1.0), (0, -.4, 0), (4.2, 8), 6.0, (.26, .12, 1), borda=.5),
         c.painel("Veu alto", (0, -2.5, 5.0), (0, 0, 0), (7, 2.2), 4.0, (.9, .93, 1), borda=.5)]
    c.so_ilumina(V, [q for q in c.colecao("Fluido").objects], "Liquido")
    luz.acende(c, V, lambda t: .22 + .78 * A.suave(A.faixa(t, 1.0, 1.25)) - .55 * A.suave(A.faixa(t, 1.95, 2.3)) - .4 * A.suave(A.faixa(t, 2.9, 3.5)))
    L = luz.degrade(c, 1.0, cores=((1, .95, .90), (.86, .84, 1), (1, 1, 1)))
    L[1].data.energy *= .7
    luz.acende(c, L, lambda t: .45 + .55 * A.suave(A.faixa(t, 3.0, 4.6)))
    cristal = [*prontas, *[q for q in c.colecao("Fluido").objects if q.name.startswith("Gota ") and q is not mae]]
    c.so_ilumina(L, [*b.o.values(), *cristal], "Letras")
    # rebatedor na direção exata para onde a face inclinada de MIX olha: o metal colorido precisa ter o que refletir
    RM = c.painel("Rebatedor MIX", (3.3, -8.4, -1.7), (0, -1, 0), (12, 8), 1.0, (1, .97, 1), borda=.6)
    luz.acende(c, [RM], lambda t: A.suave(A.faixa(t, 2.0, 2.6)) * (1 + .5 * sum(A.queda(t - h, .14) for h in BATE if 2 < h <= t < h + 1)))
    c.so_ilumina([RM], cristal, "Cristal")

    # ------------------------------------------------ câmera: rasante sobre os espinhos -> recuo na divisão -> frontal
    c.camera(35, f=.28)
    ka = [(0, (-.20, -.55, .42)), (.60, (.05, -.45, .18)), (1.05, (.12, -.3, 0)), (1.62, (0, -.4, 0)), (2.54, (-.1, -.8, 0)), (3.46, (0, -.6, .05)), (4.39, (0, 0, 0)), (7.3, (0, 0, 0))]
    c.anima_camera(lambda t: Vector(A.spline(t, KP)) + Vector(E.treme(t, [(DIVIDE, .9), (3.92, .5), (4.39, .5), (4.62, .5), (6.06, .8)], .035)), lambda t: A.spline(t, ka),
                   lambda t: A.trilha(t, [(0, 22), (1.0, 6), (1.7, -14), (3.0, 9), (4.6, 0)]),
                   foco=lambda t: A.mix((-.35, -.72, .42), (0, -.62, 0), A.faixa(t, 0, 1.0)) if t < 1.12 else (0, -.9, 0),
                   lente=lambda t: A.trilha(t, [(0, 42), (1.0, 38), (1.7, 34), (4.6, 43), (7.3, 43)]), fstop=lambda t: A.trilha(t, [(0, .30), (1.1, .40), (2.0, .6), (4.6, .9)]))
    return c
