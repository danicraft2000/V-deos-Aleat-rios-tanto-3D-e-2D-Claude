"""16 · VANGUARDA GENTE — "Luz de gente"

Vista de cima, à noite: a multidão são letras de acrílico colorido andando num chão preto e polido.
O sol baixo atravessa cada uma e projeta no chão não uma sombra, mas a sua LUZ, como um vitral. As
luzes se cruzam e somam cores. Cada letra anda com o próprio gingado, no passo da trilha. No tempo
forte todas param nas suas marcas, as luzes escrevem VAN GUAR DA, e cada uma se deita na sua.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from vg import anim as A
from vg import geo, luz, tipos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 9.15
AUDIO = (133.20, 9.14)
STORY = [.6, 1.5, 2.6, 3.6, 4.5, 5.1, 5.7, 6.4, 8.6]
PLATA = (.72, .84, 1.0)
CHAO = .21                         # o chão fica logo atrás das letras deitadas
GOLPES = ((1.24, 1.6), (5.10, 2.6))  # as duas pancadas mais fortes da trilha: a luz de todo mundo pulsa junta
CORES = [(.95, .13, .008), (.93, .018, .10), (.90, .02, .015), (.98, .40, .012), (.78, .012, .30), (.99, .62, .03)]


def gel(nome, cor, brilho=.0, ior=1.49):
    """Acrílico tingido: transparente colorido (sombra = vitral) + corpo leitoso + reflexo de placa."""
    m, nt, out = M.novo(nome)
    tr = nt.no("ShaderNodeBsdfTransparent", {"Color": tuple(q ** .55 for q in cor)})
    di = nt.no("ShaderNodeBsdfDiffuse", {"Color": cor})
    tl = nt.no("ShaderNodeBsdfTranslucent", {"Color": tuple(min(1, 1.25 * q) for q in cor)})
    gl = nt.no("ShaderNodeBsdfGlossy", {"Roughness": .06})
    em = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": brilho})
    fr = nt.no("ShaderNodeFresnel", {"IOR": ior}).outputs[0]
    lk = nt.t.links.new

    def mix(f, a, b):
        n = nt.no("ShaderNodeMixShader", {0: f})
        lk(a.outputs[0], n.inputs[1]); lk(b.outputs[0], n.inputs[2])
        return n
    corpo = mix(.5, di, tl)
    x = mix(.42, corpo, tr)
    x.name = "transparencia"
    ad = nt.no("ShaderNodeAddShader"); lk(x.outputs[0], ad.inputs[0]); lk(em.outputs[0], ad.inputs[1])
    y = mix(fr, ad, gl)
    lp = nt.no("ShaderNodeLightPath")
    z = mix(lp.outputs["Is Shadow Ray"], y, nt.no("ShaderNodeBsdfTransparent", {"Color": tuple(q ** .8 for q in cor)}))
    lk(z.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    m["em"] = em.name
    return m


def pancada(t):
    return 1 + sum(f * A.queda(t - h, .17) for h, f in GOLPES if t >= h)


def monta():
    c = Cena("16_gente", "Vanguarda Gente", DUR, exposicao=-.15)
    c.pos.update(bloom=.24, limiar=1.5, tam=.60, vinheta=.34, dispersao=.006)
    P = luz.estudio(c, frente=.34, lateral=6, topo=5, amb=.28, cor_e=(1, .84, .66), cor_d=(1, .70, .66))
    noite = lambda t: A.suave(A.faixa(t, 5.0, 6.3))
    luz.acende(c, P, lambda t: .42 + .58 * noite(t))

    # ------------------------------------------------ o chão: granito preto polido, só devolve reflexo
    m, nt, out = M.novo("granito_preto")
    co = nt.no("ShaderNodeTexCoord").outputs["Object"]
    n2 = nt.no("ShaderNodeTexNoise", {"Vector": co, "Scale": 38, "Detail": 4}).outputs[0]
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": (.0008, .0008, .0010), "Roughness": nt.faixa(n2, .3, .7, .10, .20), "Specular IOR Level": .32})
    nt.t.links.new(p.outputs[0], out.inputs[0])
    chao = c.plano("Chao", (70, 50), (0, CHAO, 0), (math.radians(90), 0, 0), m)

    # sol a 45°: a sombra tem exatamente o tamanho da letra e fica de pé no quadro
    s = bpy.data.lights.new("Sol", "SUN")
    s.angle, s.color = math.radians(.7), (1, .80, .56)
    sol = c.add(bpy.data.objects.new("Sol", s), "Luzes")
    # começa rasante (sombras compridas) e chega aos 45° quando todas param
    elev = lambda t: A.trilha(t, [(0, 24), (4.0, 45, lambda x: x), (9.2, 45)])
    desvio = lambda t: A.trilha(t, [(0, -34), (4.0, 0), (9.2, 0)])

    def dir_sol(t):
        e, d = math.radians(elev(t)), math.radians(desvio(t))
        return Vector((math.sin(d) * math.cos(e), math.sin(e), math.cos(d) * math.cos(e)))
    A.anima(sol, "rotation_euler", lambda t: tuple(dir_sol(t).to_track_quat("-Z", "Y").to_euler()), DUR)
    A.anima(s, "energy", lambda t: 4.6 * (1 - .965 * noite(t)) * (.6 + .4 * pancada(t)), DUR)

    # ------------------------------------------------ a luz de cada um: a letra projetada no chão, ao longo do raio de sol
    projs, laminas, tintas = [], {}, {}

    def tinta_luz(cor):
        if cor not in tintas:
            m, nt, out = M.novo(f"luz_{len(tintas)}")
            d_, alt_ = nt.atrib("dentro").outputs["Fac"], nt.atrib("alto").outputs["Fac"]
            # penumbra: nítida no pé, macia no alto (o sol não é um ponto)
            f = nt.conta("SMOOTH_MIN", nt.conta("DIVIDE", d_, nt.conta("ADD", .012, nt.conta("MULTIPLY", alt_, .075))), 1.0, .25)
            v = nt.no("ShaderNodeTexVoronoi", {"Vector": nt.no("ShaderNodeNewGeometry").outputs["Position"], "Scale": 3.6}, feature="SMOOTH_F1").outputs[0]
            caus = nt.faixa(v, .05, .55, 1.35, .72)                   # ondulação do acrílico
            e = nt.no("ShaderNodeEmission", {"Color": (*cor, 1), "Strength": nt.conta("MULTIPLY", nt.conta("MULTIPLY", nt.conta("MAXIMUM", f, 0.0), caus), nt.atrib("forca", "OBJECT").outputs["Fac"])})
            ad = nt.no("ShaderNodeAddShader")
            nt.t.links.new(e.outputs[0], ad.inputs[0]); nt.t.links.new(nt.no("ShaderNodeBsdfTransparent").outputs[0], ad.inputs[1]); nt.t.links.new(ad.outputs[0], out.inputs[0])
            m.cycles.emission_sampling = "NONE"
            tintas[cor] = m
        return tintas[cor]

    def projeta(o, ch, cor, forca, h=1.0, peso="Bold"):
        ch_k = (ch, h, peso)
        if ch_k not in laminas:
            laminas[ch_k] = tipos.silhueta(ch, h=h, peso=peso)
        me = laminas[ch_k].copy()
        me.materials.append(tinta_luz(cor))
        q = c.add(bpy.data.objects.new("Luz de " + o.name, me), "Projecoes")
        g = geo.GN("GN Luz " + o.name)
        info = g.no("GeometryNodeObjectInfo", transform_space="RELATIVE")
        info.inputs["Object"].default_value = o
        W = g.no("FunctionNodeTransformPoint", {0: g.posicao(), 1: info.outputs["Transform"]}).outputs[0]
        x, y, z = g.sep(W)
        kx, kz = g.valor(0.0, "kx"), g.valor(1.0, "kz")
        H = g.conta("MAXIMUM", g.conta("SUBTRACT", CHAO, y), 0.0)
        n = len(projs)
        pos = g.xyz(g.conta("ADD", x, g.conta("MULTIPLY", H, kx)), CHAO - .004 - .0006 * n, g.conta("ADD", z, g.conta("MULTIPLY", H, kz)))
        g.fim(g.move(g.guarda(g.ent, "alto", H), pos=pos), q)
        A.anima(g.t, kx.node.outputs[0].path_from_id("default_value"), lambda t: dir_sol(t).x / dir_sol(t).y, DUR)
        A.anima(g.t, kz.node.outputs[0].path_from_id("default_value"), lambda t: dir_sol(t).z / dir_sol(t).y, DUR)
        q["forca"] = 1.0
        A.anima(q, '["forca"]', lambda t: forca(t) * pancada(t), DUR)
        q.visible_shadow = q.visible_diffuse = False
        projs.append(q)
        return q

    # ------------------------------------------------ elenco
    face = M.aluminio("face", rug=.24, aniso=.55, escova="x", riscos=.22)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.18, aniso=0, escova=None)]
    laranja, vermelho = gel("gel_G", (.96, .13, .006), .0, 1.72), gel("gel_ENTE", (.92, .008, .016), .0, 1.72)
    # acrílico de verdade conduz a luz por dentro e a devolve pelas arestas: a quina acende mais que a face
    q_lar, q_ver = gel("gel_G_quina", (1.0, .30, .02), .0, 1.72), gel("gel_ENTE_quina", (1.0, .055, .035), .0, 1.72)
    b = Bloco(c, "gente", mats, prof=.40, mats_semente=[laranja, q_lar, laranja], mats_nome=[vermelho, q_ver, vermelho], prof_nome=.20, avanco=.34)
    luz.desalinha(b, 1.0, 16)
    for mt, f0 in ((laranja, .13), (vermelho, .16), (q_lar, .95), (q_ver, 1.0)):
        q = mt.node_tree.nodes["transparencia"].inputs[0]              # de vitral a esmalte: na assinatura precisa ler
        A.anima(mt.node_tree, q.path_from_id("default_value"), lambda t: .42 - .40 * noite(t), DUR)
        e = mt.node_tree.nodes[mt["em"]].inputs[1]
        A.anima(mt.node_tree, e.path_from_id("default_value"), lambda t, f0=f0: f0 * noite(t) * (1 + .5 * A.queda(t - 6.11, .4) * (t >= 6.11)), DUR)

    B = .48                                                  # meio compasso = um passo

    def ginga(t, fase, peso=1.0):
        """(altura, bamboleio, inclinação) do passo."""
        f = math.pi * (t / B + fase)
        return .055 * peso * abs(math.sin(f)), math.radians(8.5) * peso * math.sin(f), math.radians(3.5) * peso * math.cos(2 * f)

    def de_pe(x, z, giro, t, fase, meia_alt, peso, cai=0.0, meia_prof=0.0):
        """Matriz de uma letra em pé na praça (alto = -Y) na posição (x, z do pé), girada em torno da vertical."""
        h, bam, inc = ginga(t, fase, peso)
        # origem da letra é o centro: sobe meia altura a partir do pé
        R = Matrix.Rotation(math.radians(90) * (1 - cai), 4, "X")
        G = Matrix.Rotation(giro * (1 - cai), 4, "Y")
        W = Matrix.Rotation(bam * (1 - cai), 4, "Z") @ Matrix.Rotation(inc * (1 - cai), 4, "X")
        pe = Matrix.Translation((x, CHAO - h * (1 - cai) - .0, z))
        return pe @ G @ W @ R @ Matrix.Translation((0, -meia_prof * cai, meia_alt))

    def poe(o, f, t0=0.0, sub=1):
        o.rotation_mode = "QUATERNION"
        A.anima(o, "location", lambda t: tuple(f(t).to_translation()), DUR, sub=sub)
        A.anima(o, "rotation_quaternion", lambda t: tuple(f(t).to_quaternion()), DUR, sub=sub)

    # os nove do VANGUARDA + ENTE: chegam andando à marca, param em 4,18 e deitam na sombra a partir de 5,14
    r = np.random.default_rng(16)
    ent = {"G": (-.62, -.55, 0.0), "V": (-6.5, 2.2, 2.6), "A": (-5.6, -3.0, 2.4), "N": (3.0, 5.6, 2.7), "U": (-2.5, -5.8, 2.2), "A2": (6.6, -.6, 2.5), "R": (6.0, 2.5, 2.8), "D": (1.5, -6.0, 2.3), "A3": (6.4, -4.0, 2.6)}
    ordem = ["V", "A", "N", "G", "U", "A2", "R", "D", "A3"]
    for n, k in enumerate(ordem):
        o, bs = b.o[k], b.base[k].copy()
        z0 = bs.z - .5
        x1, z1 = ent[k][0], ent[k][1]
        t0 = 0.0 if k == "G" else 1.2
        if k == "G":                                       # a primeira pessoa: atravessa a praça sozinha
            cam = [(0, (-3.6, -1.9)), (1.27, (-1.2, -1.0)), (2.6, (.9, .2)), (4.18, (bs.x, z0))]
        else:
            cam = [(t0, (x1, z1)), (2.7, ((x1 + bs.x) / 2 + r.uniform(-.8, .8), (z1 + z0) / 2 + r.uniform(-.8, .8))), (4.18, (bs.x, z0))]
        tq = 5.14 + n * .045
        fase = r.uniform(0, 1) if k != "G" else 0
        mp = .20

        def f(t, cam=cam, tq=tq, fase=fase, bs=bs, z0=z0, o=o, mp=mp, k=k):
            x, z = A.spline(t, cam)
            q = A.spline(min(t + .12, 4.18), cam)
            anda = 1 - A.suave(A.faixa(t, 3.9, 4.22))
            giro = math.atan2(q[1] - z, max(1e-3, abs(q[0] - x))) * (-1 if q[0] > x else 1) * .75 * anda
            queda = A.entra(A.faixa(t, tq, tq + .34), 2.1)
            quica = .045 * abs(A.pulso(t - tq - .34, 3.2, .22)) if t > tq + .34 else 0
            c_ = queda * (1 - quica)
            # deitada, a face volta ao plano do bloco (y = 0 no centro da letra)
            return de_pe(x, z, giro, t, fase, .5, anda, c_, mp + (CHAO - mp) * 0) if c_ < .999 else Matrix.Translation(bs) @ Matrix.Rotation(o["dx"], 4, "X") @ Matrix.Rotation(o["dz"], 4, "Z")
        poe(o, f, sub=2)
        projeta(o, k[0], (1.0, .17, .008) if k == "G" else PLATA, lambda t, tq=tq, g_=k == "G": (.95 if g_ else .62 + .30 * A.suave(A.faixa(t, 3.9, 4.25))) * (1 - A.suave(A.faixa(t, tq + .05, tq + .42))))
    # E N T E: quatro amigos que chegam por último, param sobre o GUAR e deitam em 6,11
    for n, k in enumerate(("e", "n", "t", "e2")):
        o, bs = b.nome[k], b.base["n_" + k].copy()
        h = .54
        z0 = bs.z - h / 2
        cam = [(3.6, (7.5 + n * .8, z0 - 1.4)), (5.6, (bs.x + .30, z0)), (5.9, (bs.x, z0))]
        tq = 5.93 + n * .05
        al = bs.y - .10

        def f(t, cam=cam, tq=tq, n=n, bs=bs, al=al, o=o):
            x, z = A.spline(t, cam)
            anda = 1 - A.suave(A.faixa(t, 5.6, 5.92))
            q = A.entra(A.faixa(t, tq, tq + .26), 2.0)
            q *= 1 - (.05 * abs(A.pulso(t - tq - .26, 3.6, .22)) if t > tq + .26 else 0)
            Mz = de_pe(x, z, 0, t, n * .5, .27, anda, q, .10)
            if t > 6.9:                                          # epílogo: a turma ainda ginga nos últimos toques
                Mz = Mz @ Matrix.Rotation(math.radians(7) * (1 if n % 2 else -1) * sum(A.pulso(t - h - n * .045, 2.2, .20) for h in (7.01, 7.85)), 4, "Y")
            # caminha por cima do metal: sobe para a frente do bloco
            sobe = A.suave(A.faixa(t, 4.9, 5.5))
            return Matrix.Translation((0, (bs.y - (CHAO - .10)) * sobe, 0)) @ Mz
        poe(o, f, sub=2)
        q = projeta(o, k[0].upper(), (1.0, .02, .03), lambda t, tq=tq: .85 * A.suave(A.faixa(t, 3.6, 3.9)) * (1 - A.suave(A.faixa(t, 4.9, 5.4))), h=.54, peso="Demi")
        A.visivel(q, [(0, False), (3.6, True), (5.4, False)])
        A.visivel(o, [(0, False), (3.6, True)])

    # ------------------------------------------------ a multidão: 40 letras de acrílico cruzando a praça
    gels = [gel(f"gel_{i}", q) for i, q in enumerate(CORES)]
    letras = "GENTEGENTEEGNTE"
    for i in range(42):
        ch = letras[i % len(letras)]
        ig = int(r.integers(0, 6))
        o = tipos.letra(ch, f"gente_{i:02d}_{ch}", [gels[ig]] * 3, c.colecao("Multidao"), prof=.09, borda="chanfro", b=.012, passo=8)
        tipos.centraliza(o, "xyz")
        esc = r.uniform(.72, 1.12)
        o.scale = (esc,) * 3
        ang = r.choice([0, math.pi, math.pi / 2, -math.pi / 2]) + r.normal(0, .30)
        vel = r.uniform(.95, 1.7) * B * 2
        ce = Vector((r.uniform(-5.2, 5.2), r.uniform(-3.2, 3.0)))
        t_c = r.uniform(1.6, 3.3)                             # instante em que passa pelo meio da praça
        dx, dz = math.cos(ang) * vel, math.sin(ang) * vel
        ent_t = 1.0 + .25 * (i % 4)
        gi = r.normal(0, .5)
        fase = r.uniform(0, 1)

        def f(t, ce=ce, t_c=t_c, dx=dx, dz=dz, gi=gi, fase=fase, esc=esc):
            foge = 1 + 1.6 * A.entra(A.faixa(t, 3.3, 5.0), 2)      # no tempo forte a praça esvazia
            q = (t - t_c) * foge
            return de_pe(ce.x + dx * q * 1.25, ce.y + dz * q * 1.25, gi * (1 - .5 * A.faixa(t, 1, 3)), t, fase, .5 * esc, 1.0)
        poe(o, f)
        # quem ainda estiver no centro sai de cena antes da assinatura
        ks = [(0, abs(ce.x - dx * t_c * 1.25) > 5.2 or abs(ce.y - dz * t_c * 1.25) > 3.3), (ent_t, True), (5.5, False)]
        A.visivel(o, ks)
        q = projeta(o, ch, tuple(v_ ** 1.15 for v_ in CORES[ig]), lambda t, ent_t=ent_t: .80 * A.suave(A.faixa(t, ent_t, ent_t + .3)) * (1 - A.suave(A.faixa(t, 4.6, 5.5))))
        A.visivel(q, ks)

    # ------------------------------------------------ luz da assinatura
    L = luz.degrade(c, .95, cores=((1, .93, .86), (1, .82, .80), (1, 1, 1)))
    luz.acende(c, L, noite)
    c.so_ilumina(L, list(b.todas().values()), "Letras")

    # o chão não vê nem o estúdio nem o sol: só devolve o reflexo das letras e a luz que cada uma projeta
    elenco = [*b.todas().values(), *c.colecao("Multidao").objects]
    c.so_ilumina([*P.values(), sol], elenco, "Elenco")
    c.domo(elenco, "studio_small_01", .27, rot=2.2)

    # ------------------------------------------------ câmera: drone na vertical, abre com a multidão e assenta de frente
    c.camera(35, f=2.0)
    kp = [(0, (-2.6, -6.2, -4.3)), (1.27, (-1.7, -7.6, -4.6)), (2.4, (1.0, -10.6, -4.4)), (3.4, (1.1, -11.6, -2.6)), (4.18, (.3, -11.4, -.9)), (5.14, (0, -11.0, -.2)), (6.2, (0, -10.2, 0)), (9.15, (0, -9.4, 0))]
    ka = [(0, (-2.2, 0, -.7)), (1.27, (-.9, 0, -.1)), (2.4, (.2, 0, .1)), (3.4, (0, 0, .1)), (4.18, (0, 0, .0)), (9.15, (0, 0, 0))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, -9), (2.4, 6), (4.18, 0)]),
                   foco=lambda t: (0, -.1, 0), lente=lambda t: A.trilha(t, [(0, 40), (2.4, 38), (4.18, 42), (9.15, 45)]), fstop=lambda t: A.trilha(t, [(0, .8), (4, 1.2)]), treme=.012)
    return c
