"""07 · VANGUARDA SERVIÇO — "Linha de entrega"

Uma central de distribuição vista como máquina de precisão: setas de vidro ciano, com fibra
óptica no miolo, correm em trilhos lineares e ENTREGAM as letras de VANGUARDA no lugar, uma por
batida (grade de 0,375 s). Os trilhos não existem no escuro: um risco de luz corre na frente e os revela,
anunciando cada entrega. O V vermelho chega como encomenda especial. A câmera também é um eixo de
máquina: só anda em linha reta, um eixo de cada vez, sempre no compasso.
"""
import math

import numpy as np
from mathutils import Vector

from vg import anim as A
from vg import luz
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 7.9
AUDIO = (46.31, 7.91)
STORY = [.30, .95, 1.60, 2.30, 2.95, 3.60, 4.60, 5.5, 7.0]
CARIMBO = (4.19, 4.38)                                  # "entregue": tranco em VANGUARDA, depois em SERVIÇO
FECHO = [(6.82, "V", 0, 0), (7.11, "D", 270, 0), (7.38, "A3", 180, 0), (7.67, "V", 0, 1)]     # as quatro batidas finais: (t, letra, direção, vermelho)
B = .375


def seta(c, nome, comp, larg, prof, mat, nucleo, pai):
    """Seta-lingote: barra chanfrada com ponta em V e cauda em V (aponta para +X local)."""
    w, p = larg / 2, larg * .62
    perfil = [(0, 0), (-p, w), (-comp, w), (-comp + p * .8, 0), (-comp, -w), (-p, -w)]
    n = len(perfil)
    vs = [(x, -prof / 2, z) for x, z in perfil] + [(x, prof / 2, z) for x, z in perfil]
    fs = [(0, 1, 2, 3), (0, 3, 4, 5), (n + 3, n + 2, n + 1, n), (n + 5, n + 4, n + 3, n)]
    fs += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = c.malha(nome, vs, fs, mat, col="Setas")
    m = o.modifiers.new("Chanfro", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit, m.harden_normals = .018, 3, "ANGLE", math.radians(30), True
    k = .030
    q = c.malha(nome + "_fibra", [(-p * .8, y, z) for y, z in ((-k, -k), (-k, k), (k, k), (k, -k))] +
                [(-comp + p, y, z) for y, z in ((-k, -k), (-k, k), (k, k), (k, -k))],
                [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)], nucleo, suave=False, col="Setas")
    q.parent = o
    o.parent = pai
    o.visible_shadow = False
    q.visible_shadow = False
    return o


def monta():
    c = Cena("07_servico", "Vanguarda Serviço", DUR)
    c.pos.update(bloom=.36, limiar=1.35, tam=.6, vinheta=.30)
    luz.estudio(c, frente=.40, lateral=7, topo=5, amb=.30, cor_e=(.75, .9, 1), cor_d=(.55, .8, 1))
    face = M.aluminio("face", rug=.31, aniso=.55, escova="x", riscos=.25)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.2, aniso=0, escova=None)]
    verm = M.peca_anodizada("vermelho", (.86, .040, .008), lado=.8)
    lar = M.peca_anodizada("laranja", (1.0, .19, .008), lado=.8)
    b = Bloco(c, "servico", mats, prof=.36, mats_semente=verm, mats_nome=lar, prof_nome=.22, avanco=.46)
    luz.desalinha(b, 1.5, 11)
    L = luz.degrade(c, 1.15)

    ciano = M.vidro("vidro_ciano", cor=(.62, .90, 1.0), ior=1.46, dispersao=0, absorve=(.10, .62, .95), densidade=2.4, sombra=1)
    azul = M.vidro("vidro_azul", cor=(.35, .62, 1.0), ior=1.46, dispersao=0, absorve=(.02, .22, .85), densidade=3.6, sombra=1)
    for g_, cor_ in ((ciano, (.03, .34, .80)), (azul, (.01, .11, .62))):      # leve luz guiada pelo próprio vidro
        p_ = M.bsdf(g_)
        p_.inputs["Emission Color"].default_value = (*cor_, 1)
        p_.inputs["Emission Strength"].default_value = .34
        g_.cycles.emission_sampling = "NONE"
    fibra = M.emissor("fibra_optica", (.10, .62, 1.0), 3.2)
    fibra_v = M.emissor("fibra_vermelha", (1.0, .10, .02), 5.0)
    for f in (fibra, fibra_v):
        f.cycles.emission_sampling = "NONE"

    # ------------------------------------------------ trilhos: invisíveis até o risco de luz passar
    tr, nt, out = M.novo("trilho")
    x_ = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeTexCoord").outputs["Object"]}).outputs[0]
    d_ = nt.conta("SUBTRACT", nt.atrib("ponta", "OBJECT").outputs["Fac"], x_)          # >0 = o risco já passou
    ras = nt.conta("MULTIPLY", nt.faixa(d_, 0, .10, 0, 1, "SMOOTHSTEP"), nt.conta("EXPONENT", nt.conta("DIVIDE", nt.conta("MAXIMUM", d_, 0), -2.6)))
    cab = nt.conta("MULTIPLY", nt.faixa(d_, 0, .10, 0, 1, "SMOOTHSTEP"), nt.conta("EXPONENT", nt.conta("DIVIDE", nt.conta("MAXIMUM", d_, 0), -.22)))
    f_ = nt.conta("MULTIPLY", nt.conta("ADD", nt.conta("MULTIPLY", ras, .9), nt.conta("MULTIPLY", cab, 7.0)), nt.atrib("brilho", "OBJECT").outputs["Fac"])
    nt.t.links.new(nt.no("ShaderNodeEmission", {"Color": nt.atrib("cor", "OBJECT").outputs["Color"], "Strength": f_}).outputs[0], out.inputs[0])
    tr.cycles.emission_sampling = "NONE"

    def trilho(k, ponto, ang, t0, cor):
        """Par de guias passando pelo encaixe da letra; `ponta` corre .30 s na frente da seta."""
        for lado in (-1, 1):
            h, z = .0085, lado * .25
            o = c.malha(f"Trilho {k}{lado}", [(-14, .02, z - h), (14, .02, z - h), (14, .02, z + h), (-14, .02, z + h)], [(0, 1, 2, 3)], tr, suave=False, col="Trilhos")
            o.parent, o.location, o.rotation_euler = b.raiz, ponto, (0, -ang, 0)
            o["cor"], o["ponta"], o["brilho"] = cor, 0.0, 1.0
            o.visible_shadow = False
            A.anima(o, '["ponta"]', lambda t: -13.5 + 13.8 * A.sai(A.faixa(t, t0 - 1.05, t0 - .22), 2.0) + 24 * A.entra(A.faixa(t, t0 - .02, t0 + .95), 1.7), DUR)
            A.anima(o, '["brilho"]', lambda t: 1 - .75 * A.faixa(t, t0 - .2, t0 + .9), DUR)
            A.visivel(o, [(0, t0 < 1.0), (max(.01, t0 - 1.05), True), (t0 + 1.5, False)])

    def relance(n, h, k, graus, verm):
        """Batida final: um par de riscos cruza o quadro por trás do nome; a ponta passa pela letra exatamente na batida."""
        for lado in (-1, 1):
            q = .012
            z = lado * .30
            o = c.malha(f"Relance {n}{lado}", [(-14, 0, z - q), (14, 0, z - q), (14, 0, z + q), (-14, 0, z + q)], [(0, 1, 2, 3)], tr, suave=False, col="Trilhos")
            v = b.base[k]
            o.parent, o.location, o.rotation_euler = b.raiz, (v.x, .70, v.z), (0, -math.radians(graus), 0)
            o["cor"], o["ponta"], o["brilho"] = ((1.0, .14, .04) if verm else (.25, .72, 1.0)), 0.0, 1.5
            o.visible_shadow = False
            A.anima(o, '["ponta"]', lambda t: -9.0 + 20 * A.faixa(t, h - .18, h + .22), DUR)
            A.visivel(o, [(0, False), (h - .18, True), (h + .60, False)])
    for n, (h, k, graus, verm) in enumerate(FECHO):
        relance(n, h, k, graus, verm)

    # ------------------------------------------------ entregas: (letra, batida, direção de chegada)
    dirs = {"E": (1, 0), "O": (-1, 0), "S": (0, 1), "N": (0, -1)}         # sentido do movimento em (u, w)
    ent = [("G", .07, "E"), ("N", .45, "O"), ("D", .82, "S"), ("A", 1.19, "N"), ("A3", 1.38, "O"), ("R", 1.76, "O"), ("U", 1.95, "S"),
           ("A2", 2.49, "N"), ("V", 3.07, "E")]
    cam = lambda t, t0, d0, T=.80: d0 * (1 - A.sai(A.faixa(t, t0 - T, t0), 2.6))
    r = np.random.default_rng(4)
    for k, t0, d in ent:
        o = b.o[k]
        base = b.base[k].copy()
        u, w = dirs[d]
        ang = math.atan2(w, u)
        esp = k == "V"
        s = seta(c, f"Seta {k}", 6.5 if not esp else 8, .36, .15, ciano if not esp else azul, fibra if not esp else fibra_v, b.raiz)
        s.rotation_euler = (0, -ang, 0)
        yy = .56
        trilho(k, (base.x, yy + .12, base.z), ang, t0, (.25, .72, 1.0) if not esp else (1.0, .16, .05))

        def loc(t, base=base, u=u, w=w, t0=t0):
            e = cam(t, t0, 11.0) - .10 * A.pulso(t - t0, 4.2, .24)
            return (base.x - u * e, base.y + .10 * A.pulso(t - CARIMBO[0], 4.2, .20), base.z - w * e)
        A.anima(o, "location", loc, DUR)
        # a seta atravessa o encaixe e segue viagem sem a carga
        A.anima(s, "location", lambda t, base=base, u=u, w=w, t0=t0, yy=yy: (
            base.x + u * (.62 - (11.0 * (1 - A.sai(A.faixa(t, t0 - .80, t0), 2.6)) if t < t0 else -22 * A.entra(A.faixa(t, t0 + .02, t0 + 1.7), 2.0))),
            yy, base.z + w * (.62 - (11.0 * (1 - A.sai(A.faixa(t, t0 - .80, t0), 2.6)) if t < t0 else -22 * A.entra(A.faixa(t, t0 + .02, t0 + 1.7), 2.0)))), DUR)
        A.visivel(o, [(0, t0 < .5), (max(0.0, t0 - .80), True)])
        for q in (s, *s.children):
            A.visivel(q, [(0, t0 < .8), (max(0.0, t0 - .80), True), (t0 + 1.7, False)])

    # ------------------------------------------------ S E R <- V -> I Ç O
    for ks, t0, sg in ((("r", "e", "s"), 3.44, -1), (("i", "c", "o"), 3.82, 1)):
        for i, k in enumerate(ks):
            o = b.nome[k]
            base = b.base["n_" + k].copy()
            A.anima(o, "location", lambda t, base=base, t0=t0, sg=sg, i=i: (
                base.x + sg * (10 * (1 - A.sai(A.faixa(t, t0 - .62 + i * .03, t0 + i * .045), 2.8)) - .09 * A.pulso(t - t0 - i * .045, 4.5, .22)), base.y - .20 * A.pulso(t - CARIMBO[1] - i * .02, 3.6, .20), base.z), DUR)
            A.visivel(o, [(0, False), (t0 - .60, True)])

    # ------------------------------------------------ tráfego permanente (sempre na grade de 0,375 s)
    faixas_u = [-2.05, -1.25, -.62, .42, 1.62, 2.2]
    faixas_w = [-3.3, -2.35, -1.05, .15, 1.35, 2.75, 3.5]
    for i in range(24):
        t0 = B * (i * .44 + .3)
        t0 = round(t0 / B) * B
        hor = i % 2 == 0
        sg = 1 if (i // 2) % 2 == 0 else -1
        frente = i % 5 in (1, 3) and t0 > 2.6
        y = (-.62 - .22 * (i % 3)) if frente else (.85 + .30 * (i % 4))
        fx = (faixas_u[(i * 5 + 1) % 6] if hor else faixas_w[(i * 3 + 2) % 7])
        if frente:                                      # na frente só pela borda do quadro: o nome fica livre
            fx = (-2.75, 2.75)[(i // 2) % 2] if hor else (-4.3, 4.4)[(i // 2) % 2]
        s = seta(c, f"Trafego {i:02d}", r.uniform(3.0, 7.5), r.uniform(.22, .40), .13, ciano if i % 3 else azul, fibra, b.raiz)
        ang = (0 if sg > 0 else math.pi) if hor else (math.pi / 2 if sg > 0 else -math.pi / 2)
        s.rotation_euler = (0, -ang, 0)

        def loc(t, t0=t0, hor=hor, sg=sg, y=y, fx=fx):
            # anda em trancos: um avanço por batida, como esteira indexada
            n = (t - t0) / B
            q = math.floor(n) + A.sai(n - math.floor(n), 3.2)
            v = sg * (-9.0 + 2.35 * q)
            return (v, y, fx) if hor else (fx, y, v)
        A.anima(s, "location", loc, DUR)
        for q in (s, *s.children):
            A.visivel(q, [(0, False), (max(.01, t0), True), (t0 + B * 8.2, False)])

    # luz vermelha que acompanha o V chegando
    lv = c.area("Entrega especial", (0, -2.4, 1.4), tuple(b.mundo("V")), (.6, .6), 80, (1, .3, .12))
    A.anima(lv.data, "energy", lambda t: 80 * sum(k * A.queda(t - h, .5 if h < 4 else .25) for k, h in ((1, 3.07), (1, CARIMBO[0]), (1, CARIMBO[1]), (.28, FECHO[-1][0])) if t >= h) + 30 * A.suave(A.faixa(t, 3.0, 3.3)), DUR)
    L[1].data.energy *= .45
    va = luz.varre(c, 6.45, 7.45, de=(-6, -4.4, 1.4), ate=(6, -4.4, -.4), forca=95, cor=(.85, .95, 1))      # última passada de luz
    luz.acende(c, L, lambda t: 1 + sum(k * A.queda(t - h, .16) for k, h in zip((.9, 1.3, .6, .6, .6, .8), (*CARIMBO, *(q[0] for q in FECHO))) if t >= h))
    c.so_ilumina([*L, va], list(b.todas().values()), "Letras")
    c.so_ilumina([lv], [b.o["V"]], "SoV")

    # ------------------------------------------------ câmera-pórtico: um eixo por vez
    c.camera(57, f=.42)
    K = [(0.0, (-7.2, -8.5, -4.4)), (.82, (-7.2, -8.5, -4.4)), (1.19, (5.8, -8.5, -4.4)), (1.76, (5.8, -8.5, -4.4)), (2.13, (5.8, -8.5, 3.6)), (2.49, (5.8, -8.5, 3.6)),
         (2.87, (5.8, -13.2, 3.6)), (3.07, (5.8, -13.2, 3.6)), (3.44, (0, -13.2, 3.6)), (3.60, (0, -13.2, 3.6)), (3.95, (0, -13.2, 0)), (4.35, (0, -13.2, 0)), (4.62, (0, -12.85, 0)), (5.33, (0, -12.85, 0)), (5.60, (0, -12.4, 0)), (6.63, (0, -12.4, 0)), (6.90, (0, -12.0, 0)), (7.9, (0, -12.0, 0))]

    def pos(t):
        p = A.trilha(t, [(a, v, A.vai_vem) for a, v in K])
        d = .35 * (1 - A.suave(A.faixa(t, 3.2, 3.9)))            # respiro contínuo entre os trancos
        return (p[0] + d * math.sin(t * 1.7), p[1], p[2] + d * math.cos(t * 1.3))
    c.anima_camera(pos, lambda t: A.trilha(t, [(0, (-.6, 0, -.2)), (1.19, (.4, 0, -.2)), (3.4, (0, 0, .05)), (3.9, (0, 0, 0))]),
                   lambda t: A.trilha(t, [(0, 0), (3.44, 0)]), foco=lambda t: (0, -.1, 0),
                   fstop=lambda t: A.trilha(t, [(0, .30), (3.4, .35), (4, .7)]))
    c.recentra(3.44, 4.35, dy=-.08)
    return c
