"""19 · VANGUARDA AVENTURA — "Bungee ao contrário"

VANGUARDA é uma cidade de torres: cada letra desce quinze alturas para dentro do escuro. A câmera
nasce lá no fundo, num cânion de metal, e é puxada para cima em arrancos no tempo da trilha,
desviando entre as paredes, enquanto rios de luz sobem mais rápido que ela. No tempo forte ela estoura
para fora, vira no ar e vê o logotipo de cima, com as torres convergindo para o abismo. As letras de
AVENTURA subiram junto: ficam um instante sem peso e caem de salto, AVEN e TURA, afundando as torres.
Um plano-sequência só; o arco-íris de 2004 é a própria rocha.
"""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from vg import anim as A
from vg import efeitos as E
from vg import luz
from vg import materiais as M
from vg.bloco import Bloco, texto
from vg.cena import Cena

DUR = 9.4
AUDIO = (160.29, 9.45)
STORY = [.35, 1.45, 2.45, 3.10, 3.60, 4.10, 4.60, 5.20, 7.6]
FUNDO = 15.0                                             # comprimento das torres
S0 = 1.80                                                # as ruas do cânion: o logotipo aberto
SAI, AVEN, TURA, FIM = 3.40, 4.55, 5.33, 6.31
ARRANCOS = [.06, .73, 1.03, 2.01, 2.65]
ECO = [7.67, 7.84, 8.00]                                 # os três últimos toques: VAN, GUAR, DA
LINHA = dict(V=0, A=0, N=0, G=1, U=1, A2=1, R=1, D=2, A3=2)
GIRO = 17
# da esquerda para a direita, como em 2004
ARCO = [(0.0, (.03, .10, .80)), (.17, (.01, .30, .90)), (.33, (.00, .55, .50)), (.47, (.05, .55, .06)), (.60, (.62, .62, .01)), (.74, (.95, .30, .005)), (.88, (.90, .04, .03)), (1.0, (.78, .015, .16))]


def monta():
    c = Cena("19_aventura", "Vanguarda Aventura", DUR)
    c.pos.update(bloom=.26, limiar=1.5, tam=.60, vinheta=.30, dispersao=.006)
    # o palco deita o logotipo: a frente das letras olha para cima, a extrusão cai no abismo
    palco = c.vazio("Palco")
    palco.rotation_euler = (math.radians(-90), 0, 0)
    P = luz.estudio(c, frente=.34, lateral=5, topo=5, amb=.18, cor_e=(.55, .75, 1), cor_d=(1, .80, .62))
    for o in P.values():
        o.parent = palco

    # ------------------------------------------------ rocha anodizada
    cg, sg = math.cos(math.radians(GIRO)), math.sin(math.radians(GIRO))
    m, nt, out = M.novo("rocha")
    s = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeTexCoord").outputs["Object"]})
    lx, ly, lz = s.outputs
    at = lambda n: nt.atrib(n, "OBJECT").outputs["Fac"]
    X = nt.conta("SUBTRACT", nt.conta("MULTIPLY", nt.conta("ADD", lx, at("cx")), cg), nt.conta("MULTIPLY", nt.conta("ADD", lz, at("cz")), sg))
    fundo = nt.conta("ADD", ly, FUNDO / 2)                 # 0 no topo, 15 no pé

    def veio(e, k=.03, det=4, desl=0.0):
        v = nt.no("ShaderNodeCombineXYZ", {0: nt.conta("MULTIPLY", nt.conta("ADD", lx, at("cx")), e), 1: nt.conta("ADD", nt.conta("MULTIPLY", ly, k), desl), 2: nt.conta("MULTIPLY", nt.conta("ADD", lz, at("cz")), e)})
        return nt.no("ShaderNodeTexNoise", {"Vector": v, "Scale": 1.0, "Detail": det, "Roughness": .6}).outputs[0]
    v1, v2 = veio(5.5), veio(24, .02, 3)
    f = nt.conta("ADD", nt.faixa(X, -2.35, 2.45, 0, 1), nt.conta("MULTIPLY", nt.conta("SUBTRACT", v1, .5), .16))
    cor = nt.rampa(f, ARCO)
    abismo = nt.rampa(nt.conta("ADD", nt.faixa(fundo, 15, 3.0, 0, 1), nt.conta("MULTIPLY", nt.conta("SUBTRACT", v1, .5), .5)), [(0, (.02, .05, .55)), (.45, (.22, .02, .60)), (.80, (.60, .03, .42)), (1, (.05, .40, .75))])
    ra = nt.no("ShaderNodeValue")                          # profundidade em que o arco-íris vira abismo
    A.anima(nt.t, ra.outputs[0].path_from_id("default_value"), lambda t: 3.0 + 6.0 * A.suave(A.faixa(t, 2.9, 4.2)), DUR)
    cor = nt.mistura(nt.faixa(nt.conta("SUBTRACT", fundo, ra.outputs[0]), 0, 4.3, 0, .90, "SMOOTHSTEP"), cor, abismo)
    val = nt.conta("MULTIPLY", nt.faixa(v1, .30, .70, .34, 1.30), nt.faixa(v2, .25, .75, .62, 1.22))
    # dentro do cânion a pedra perto da lente some no preto: a cor só existe lá em cima, para onde a câmera vai
    kv = nt.no("ShaderNodeValue")
    A.anima(nt.t, kv.outputs[0].path_from_id("default_value"), lambda t: 1 - A.suave(A.faixa(t, 3.32, 3.95)), DUR)
    alc = nt.no("ShaderNodeValue")                         # alcance da luz: encurta conforme o topo se aproxima
    A.anima(nt.t, alc.outputs[0].path_from_id("default_value"), lambda t: A.mix(8.5, 3.1, A.suave(A.faixa(t, 1.7, 2.7))), DUR)
    dist = nt.conta("DIVIDE", nt.no("ShaderNodeCameraData").outputs["View Distance"], alc.outputs[0])
    longe = nt.faixa(dist, .19, 1.0, 0, 1, "SMOOTHSTEP")
    claro = nt.conta("SUBTRACT", 1.0, nt.conta("MULTIPLY", kv.outputs[0], nt.conta("SUBTRACT", 1.0, longe)))
    base = nt.vet("SCALE", cor, esc=nt.conta("MULTIPLY", val, claro))
    nor = nt.no("ShaderNodeBump", {"Strength": .50, "Distance": .030, "Height": nt.conta("ADD", v1, nt.conta("MULTIPLY", v2, .35))}).outputs[0]
    # rios de luz: riscos que correm ao longo da torre
    rv = nt.no("ShaderNodeValue")
    q = nt.no("ShaderNodeTexNoise", {"Vector": nt.no("ShaderNodeCombineXYZ", {0: nt.conta("MULTIPLY", nt.conta("ADD", lx, at("cx")), 8.5), 1: nt.conta("ADD", nt.conta("MULTIPLY", ly, .30), rv.outputs[0]), 2: nt.conta("MULTIPLY", nt.conta("ADD", lz, at("cz")), 8.5)}), "Scale": 1.0, "Detail": 2, "Roughness": .5}).outputs[0]
    risco = nt.conta("POWER", nt.faixa(q, .56, .78, 0, 1), 1.6)
    fv = nt.no("ShaderNodeValue")
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": base, "Metallic": .92, "Roughness": nt.faixa(v2, .3, .7, .17, .34), "Normal": nor, "Coat Weight": nt.conta("MULTIPLY", claro, .04), "Coat Roughness": .10, "Specular Tint": cor,
                                           "Emission Color": nt.mistura(nt.conta("MULTIPLY", risco, .22), cor, (1, 1, 1, 1)), "Emission Strength": nt.conta("MULTIPLY", nt.conta("MULTIPLY", risco, nt.faixa(claro, 0, .6, .22, 1)), nt.conta("MULTIPLY", fv.outputs[0], at("aceso")))})
    nt.t.links.new(p.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    # subindo com a câmera; depois do impacto final viram cachoeiras
    A.anima(nt.t, rv.outputs[0].path_from_id("default_value"), lambda t: 2.9 * min(t, 3.6) + 1.2 * (1 - math.exp(-max(0, t - 3.6) * 1.5)) - .62 * max(0, t - FIM), DUR)
    A.anima(nt.t, fv.outputs[0].path_from_id("default_value"), lambda t: 1.5 * A.suave(A.faixa(t, 0, .35)) + 1.5 * sum(A.queda(t - h, .22) for h in ARRANCOS if t >= h) - 1.25 * A.suave(A.faixa(t, 3.5, 4.4)) + 1.4 * sum(A.queda(t - h, .35) for h in (AVEN, TURA, FIM) if t >= h), DUR)

    face = M.empena(M.metal("face", "aluminio", rug=.19, aniso=.5, escova="x", riscos=.22), 4.5)
    b = Bloco(c, "aventura", [face, M.cromo("bisel", rug=.05), m], prof=FUNDO, chanfro=.022, pai=palco)
    b.raiz.rotation_euler = (0, -math.radians(GIRO), 0)
    r = np.random.default_rng(19)
    afunda = {k: [] for k in b.o}
    for k in ("V", "A", "N"):
        afunda[k].append((AVEN + {"V": -.10, "A": -.04, "N": 0}[k], .42))
    for k in ("U", "A2", "R"):
        afunda[k].append((TURA + {"U": -.10, "A2": -.04, "R": 0}[k], .42))
    fecha = {k: 4.42 + .10 * i for i, k in enumerate(("U", "A2", "G", "A", "R", "V", "N", "D", "A3"))}
    alt0 = {k: r.uniform(-1.3, .7) for k in b.o}           # silhueta de cordilheira até travar
    abre = lambda t, k: A.mix(S0, 1.0, A.suave(A.faixa(t, 3.55, fecha[k])))
    for k, o in b.o.items():
        ba = b.base[k].copy()
        o["cx"], o["cz"], o["aceso"] = ba.x, ba.z, 1.0

        def loc(t, ba=ba, k=k):
            s_ = abre(t, k)
            y = -alt0[k] * (1 - A.suave(A.faixa(t, 3.7, fecha[k] + .05))) + .030 * A.pulso(t - fecha[k], 5, .25)
            for h, q_ in afunda[k]:
                if t >= h:
                    y += q_ * A.pulso(t - h, 2.1, .30)
            y += .16 * A.pulso(t - FIM - .02 * ba.x, 2.6, .30) if t > FIM + .02 * ba.x else 0
            y -= .24 * A.pulso(t - ECO[LINHA[k]], 2.6, .24) if t > ECO[LINHA[k]] else 0
            return (ba.x * s_, ba.y + y, ba.z * s_)
        A.anima(o, "location", loc, DUR)
        A.anima(o, '["aceso"]', lambda t, h=ECO[LINHA[k]]: 1.0 + (14 * A.queda(t - h, .40) if t >= h else 0), DUR)

    # ------------------------------------------------ AVEN / TURA: escaladoras
    def perola(nome, cor_, rug, met, luz_):
        m_ = M.laca(nome, cor_, rug=rug, coat=.8, coat_rug=.05)
        p_ = M.bsdf(m_)
        p_.inputs["Metallic"].default_value = met
        p_.inputs["Emission Color"].default_value, p_.inputs["Emission Strength"].default_value = (.86, .93, 1, 1), luz_
        m_.cycles.emission_sampling = "NONE"
        return m_
    mats = [perola("perola", (.90, .92, .95), .34, .45, .34), perola("quina", (.95, .96, 1), .10, .9, .10), perola("lado", (.42, .47, .55), .22, .8, .02)]
    h = .76
    gav, gtu = c.vazio("AVEN", pai=b.raiz), c.vazio("TURA", pai=b.raiz)
    av = texto(c, "AVEN", mats, h=h, peso="Demi", prof=.20, chanfro=.018, pai=gav, prefixo="aven", esp=.05)
    tu = texto(c, "TURA", mats, h=h, peso="Demi", prof=.20, chanfro=.018, pai=gtu, prefixo="tura", esp=.05)
    c0 = b.centro
    pos_av, pos_tu = Vector((1.82 - c0.x, 0, 1.14 - c0.z)), Vector((2.56 - c0.x, 0, .20 - c0.z))

    # ------------------------------------------------ caminho da câmera, no sistema do logotipo (x, z) e altura
    meia = {k: b.o[k]["larg"] / 2 for k in b.o}
    vao = lambda a_, b_: (b.base[a_].x * S0 + meia[a_] + b.base[b_].x * S0 - meia[b_]) / 2
    rua1 = (b.base["V"].z + b.base["U"].z) / 2 * S0       # entre VAN e GUAR
    rua2 = (b.base["U"].z + b.base["D"].z) / 2 * S0       # entre GUAR e DA
    xg = vao("A2", "R")
    zg = b.base["U"].z * S0
    CAM = [(0.0, (xg - 2.9, rua2 - .02)), (.8, (xg - 1.65, rua2 + .02)), (1.45, (xg - .35, rua2 + .12)), (1.95, (xg, zg)), (2.40, (xg - .05, rua1 - .14)), (2.95, (xg - 1.25, rua1)), (3.45, (xg - 2.75, rua1 - .05))]
    giro_v = lambda x, z: (x * cg - z * sg, x * sg + z * cg)

    def sobe(t):
        u = A.faixa(t, 0, SAI)
        g = .42 * u ** 1.25 + sum(.116 * A.suave(A.faixa(t, h_ - .04, h_ + .52)) for h_ in ARRANCOS)
        return -14.2 + 13.4 * g
    # final: olhar de 50° sobre o tampo das torres
    dirc = lambda yaw, pit: Vector((math.sin(math.radians(yaw)) * math.cos(math.radians(pit)), math.cos(math.radians(yaw)) * math.cos(math.radians(pit)), math.sin(math.radians(pit))))
    alvo_f, d_f, pit_f = Vector((.03, -.30, -.66)), 6.05, -50.0
    p_f = alvo_f - dirc(0, pit_f) * d_f
    p_g = alvo_f - dirc(0, pit_f) * (d_f - .40)

    def dentro(t):
        x, z = giro_v(*A.spline(min(t, 3.45), CAM))
        return Vector((x, z, sobe(t)))
    fora = [(SAI, None), (3.75, (-.45, .20, 3.6)), (4.10, (-.05, -.10, 6.6)), (4.55, (.0, -1.9, 6.7)), (5.33, tuple(p_f + Vector((-.25, -.35, .35)))), (FIM, tuple(p_f)), (DUR, tuple(p_g))]
    fora[0] = (SAI, tuple(dentro(SAI)))
    # derivada contínua na saída: o último arranco vira o salto
    fora.insert(0, (SAI - .15, tuple(dentro(SAI - .15))))

    def pos(t):
        if t <= SAI:
            return dentro(t) * 1.0
        v = Vector(A.spline(t, fora))
        return v + Vector(E.treme(t, [(AVEN, .8), (TURA, .8), (FIM, 1.2)], .035))
    PIT = [(0, 60), (1.0, 54), (1.7, 58), (2.2, 48), (2.75, 26), (3.15, 0), (3.45, -36), (3.75, -70), (4.10, -88), (4.55, -68), (5.33, -53), (FIM, pit_f), (DUR, pit_f)]
    YAW = [(0, 62), (1.0, 52), (1.7, 18), (2.2, -22), (2.75, -66), (3.2, -62), (3.6, -40), (4.10, -17), (4.55, -6), (5.33, 0), (DUR, 0)]
    pitch, yaw = (lambda t: float(A.spline(t, PIT))), (lambda t: float(A.spline(t, YAW)))
    mira = lambda t: pos(t) + dirc(yaw(t), pitch(t)) * 3.0

    def cima(t):
        y_, p_ = math.radians(yaw(t)), math.radians(pitch(t))
        return (-math.sin(y_) * math.sin(p_), -math.cos(y_) * math.sin(p_), math.cos(p_))

    # as letras sobem à frente da câmera, saltam e caem nas marcas
    inv = (palco.matrix_basis @ Matrix.Rotation(-math.radians(GIRO), 4, "Y")).inverted() if False else (Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Rotation(-math.radians(GIRO), 4, "Y")).inverted()
    fila = [(av, gav, pos_av, AVEN, .055), (tu, gtu, pos_tu, TURA, .055)]
    n = 0
    for objs, grupo, centro, t1, passo in fila:
        grupo.location = centro
        for i, o in enumerate(objs):
            base_ = o.location.copy()
            tq = t1 - passo * (len(objs) - 1 - i)
            t0 = 2.95 + .03 * n
            fase, lado = r.uniform(0, 6.28), r.uniform(.22, .50)
            eixo = Vector(r.normal(size=3)).normalized()
            volta = r.uniform(2.2, 3.4)
            frente_ = 2.6 + .85 * n
            alvo_l = Vector((base_.x + centro.x, -.115, base_.z + centro.z))
            ap = (1.7 if objs is av else 2.5) + .20 * (i % 2)
            leva = (Vector((-1.5 + .5 * i, 0, 1.3)) if objs is av else Vector((1.9 + .3 * i, 0, -1.7 + .9 * i)))

            def voo(t, fase=fase, lado=lado, frente_=frente_):
                """dentro do cânion: à frente da câmera, em ziguezague"""
                tt = min(t + .16 * (frente_ / 3), 3.45)
                x, z = A.spline(tt, CAM)
                w = 2.6 * t + fase
                return Vector((x + lado * math.cos(w), -(sobe(min(t, SAI)) + frente_ * (1 - .55 * A.faixa(t, 2.6, SAI)) + 5.5 * max(0, t - SAI)), z + lado * .8 * math.sin(w * 1.1)))

            def loc(t, base_=base_, tq=tq, t0=t0, eco=ECO[0 if objs is av else 1], alvo_l=alvo_l, ap=ap, leva=leva, centro=centro, voo=voo):
                if t <= t0:
                    v = voo(t)
                else:
                    a_ = voo(t0)
                    u = A.faixa(t, t0, tq)
                    v = a_.lerp(alvo_l, A.suave(u))
                    v += leva * math.sin(math.pi * u) ** 1.3
                    v.y = A.mix(a_.y, alvo_l.y, u) - ap * 4 * u * (1 - u)      # parábola: salto e queda livres
                    if t > tq:
                        v.y += .30 * A.pulso(t - tq, 2.1, .30) + (.16 * A.pulso(t - FIM, 2.6, .30) if t > FIM else 0)
                        v.y -= .24 * A.pulso(t - eco, 2.6, .24) if t > eco else 0
                return tuple(v - Vector(centro))

            def rot(t, eixo=eixo, volta=volta, tq=tq):
                u = A.faixa(t, 0, tq)
                return tuple(Quaternion(eixo, volta * math.pi * (1 - A.suave(A.faixa(t, 3.3, tq))) + (1 - u) * 2.2 * (1 if t < tq else 0)))
            o.rotation_mode = "QUATERNION"
            A.anima(o, "location", loc, DUR)
            A.anima(o, "rotation_quaternion", rot, DUR)
            n += 1
    # poeira de impacto, rasante sobre os tampos
    for t_, ce in ((AVEN, pos_av), (TURA, pos_tu)):
        w = Matrix.Rotation(math.radians(-90), 3, "X") @ (Matrix.Rotation(-math.radians(GIRO), 3, "Y") @ Vector((ce.x, -.05, ce.z)))
        E.faiscas(c, f"Impacto {t_:.2f}", t_, tuple(w), n=70, vel=3.4, abre=1.45, direcao=(0, 0, 1), vida=.45, grav=7.0, cor=(1, .86, .66), tam=.006, area=(1.1, .4, .02), forca=9)

    # ------------------------------------------------ luz
    torres = list(b.o.values())
    pecas = torres + av + tu
    ceu = c.area("Boca do canion", (0, 0, 7.5), (0, 0, -10), (10, 10), 3400, (.72, .86, 1))
    A.anima(ceu.data, "energy", lambda t: 3400 * (1 - A.suave(A.faixa(t, 3.0, 4.0))), DUR)
    # o abismo brilha: violeta na largada, branco quando a câmera olha para baixo (as paredes viram raios de cor)
    brasa = c.area("Fundo do abismo", (0, 0, -17.5), (0, 0, 0), (11, 11), 2600, (.62, .10, 1))
    A.anima(brasa.data, "energy", lambda t: A.trilha(t, [(0, 2600), (2.4, 1500), (3.6, 3600), (4.3, 3200), (5.0, 1500), (DUR, 1100)]), DUR)
    A.anima(brasa.data, "color", lambda t: tuple(A.mix((.62, .10, 1), (1, .97, .94), A.suave(A.faixa(t, 2.4, 3.4)))), DUR)
    farol = c.area("Farol", (0, 0, 0), (0, 0, 1), (.9, .5), 22, (1, .93, .84))
    A.anima(farol, "location", lambda t: tuple(pos(t) - dirc(yaw(t), pitch(t)) * .05), DUR)
    farol.rotation_mode = "QUATERNION"
    A.anima(farol, "rotation_quaternion", lambda t: tuple(dirc(yaw(t), pitch(t)).to_track_quat("-Z", "Y")), DUR)
    A.anima(farol.data, "energy", lambda t: 22 * (1 - A.suave(A.faixa(t, 3.2, 3.9))), DUR)
    subiu = lambda t: A.suave(A.faixa(t, 3.4, 4.6))
    # o que a face espelha para esta câmera fica adiante e no alto: um céu em degradê, escuro de um lado
    F_ = [c.painel("Ceu da face", (2.2, 6.6, 7.6), (0, 0, 0), (11, 6.5), .16, (.92, .96, 1), modo="gradiente"), c.area("Brilho 1", (-1.9, 3.0, 3.5), (-1.1, 0, 0), (.5, .4), 11, (1, .96, .90)), c.area("Brilho 2", (.9, 2.6, 3.1), (.4, 0, 0), (.45, .35), 11, (.86, .93, 1)), c.area("Brilho 3", (2.3, 1.6, 2.6), (1.3, -.8, 0), (.45, .35), 9, (1, 1, 1))]
    c.so_ilumina(F_, torres, "So as torres")
    luz.acende(c, F_, subiu)
    # as paredes espelham o que está embaixo e na frente: uma cortina de luz com frestas
    W = [c.painel("Cortina", (0, -8.0, -8.6), (0, -1.2, -2.0), (17, 9), 1.9, (1, .98, .96), borda=.45), c.painel("Fresta E", (-3.6, -7.2, -7.6), (-1.0, -1.2, -2.0), (.8, 9), 7.0, (1, 1, 1), borda=.5), c.painel("Fresta C", (.7, -7.2, -7.6), (.4, -1.2, -2.0), (.45, 9), 6.0, (1, 1, 1), borda=.5),
         c.painel("Fresta D", (4.2, -7.0, -7.2), (1.0, -1.2, -2.0), (.7, 9), 6.0, (1, 1, 1), borda=.5), c.painel("Lateral E", (-9, -2, -6), (-1, 0, -2), (8, 8), 1.6, (.9, .95, 1), borda=.5), c.painel("Lateral D", (9, -2, -6), (1, 0, -2), (8, 8), 1.6, (1, .95, .9), borda=.5)]
    c.so_ilumina(W, torres, "So as torres")
    luz.acende(c, W, subiu)
    # AVENTURA tem a própria luz, vinda do alto: é a palavra que o olho lê primeiro
    K = [c.area("Chave aventura", (-3.2, -2.2, 5.2), (-.5, .5, 0), (2.2, 1.2), 620, (1, .98, .95)), c.area("Contra aventura", (2.6, 4.4, 3.6), (.3, .3, 0), (2.4, .6), 120, (.86, .93, 1))]
    c.so_ilumina(K, av + tu, "Aventura")
    luz.acende(c, K, subiu)
    luz.acende(c, P, lambda t: .55 * subiu(t))
    c.so_ilumina([ceu, brasa, farol, *P.values()], pecas, "Pecas acesas")

    # ------------------------------------------------ câmera
    c.camera(20, f=.5)
    c.anima_camera(pos, mira, lambda t: A.trilha(t, [(0, 0), (1.2, -12), (2.2, 14), (3.1, -9), (4.3, 5), (5.4, 0)]), cima=cima,
                   foco=lambda t: 2.6 if t < 3.2 else A.mix(2.6, (pos(t) - Vector((0, 0, .1))).length, A.suave(A.faixa(t, 3.2, 3.9))),
                   lente=lambda t: A.trilha(t, [(0, 19), (2.6, 18), (3.4, 20), (4.55, 24), (FIM, 28), (DUR, 28)]),
                   fstop=lambda t: A.trilha(t, [(0, .5), (3.2, .5), (4.5, 1.1), (DUR, 1.1)]), treme=.03)
    return c
