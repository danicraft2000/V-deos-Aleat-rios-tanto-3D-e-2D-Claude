"""06 · VANGUARDA ESPORTE — "O chão é o logotipo"

Gravidade virada: durante nove segundos a quadra é a própria face das letras. Basquete, tênis,
vôlei e futebol quicam no VAN GUAR DA, cada toque afunda a letra como uma tecla, e um estrobo à
Harold Edgerton congela cópias sólidas da bola no ar enquanto a câmera passa ENTRE elas.
A bola de futebol cai no R, que vira grama de estádio; a câmera levanta voo e o chão era a marca.
"""
import math

from mathutils import Matrix, Vector

from vg import anim as A
from vg import bolas, luz, tipos
from vg import efeitos as E
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 12.15
AUDIO = (34.00, 12.15)
STORY = [.62, 1.45, 2.5, 4.2, 5.7, 7.0, 8.55, 9.3, 11.3]


def monta():
    c = Cena("06_esporte", "Vanguarda Esporte", DUR, exposicao=.1)
    c.pos.update(bloom=.20, limiar=1.8, tam=.5, vinheta=.32)
    P = luz.estudio(c, frente=.25, lateral=6, topo=4, amb=.22)
    face = M.aluminio("face", rug=.23, aniso=.55, escova="x", riscos=.25)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.18, aniso=0, escova=None)]
    verde = M.anodizado("verde_anodizado", (.06, .72, .035), rug=.28)
    verde_l = M.anodizado("verde_lado", (.03, .40, .02), rug=.24, escova="z")
    b = Bloco(c, "esporte", mats, prof=.36, mats_nome=[verde, verde, verde_l], prof_nome=.24, avanco=.30)
    luz.desalinha(b, 1.1, 5)
    W = lambda k, dx=0.0, dz=0.0: (lambda v: (v.x, v.z))(b.mundo(k) + Matrix.Rotation(-math.radians(26), 3, "Y") @ Vector((dx, 0, dz)))

    # ------------------------------------------------ piso de quadra atrás das letras (some na revelação)
    m, nt, out = M.novo("quadra")
    tc = nt.no("ShaderNodeTexCoord").outputs["Object"]
    lin = nt.no("ShaderNodeSeparateXYZ", {0: tc})
    d1 = nt.conta("ABSOLUTE", nt.conta("SUBTRACT", nt.vet("LENGTH", nt.vet("SUBTRACT", tc, (-2.4, 1.2, 0))), 3.4))
    d2 = nt.conta("ABSOLUTE", nt.conta("ADD", lin.outputs[1], 2.35))
    d3 = nt.conta("ABSOLUTE", nt.conta("SUBTRACT", lin.outputs[0], 3.3))
    fx = nt.faixa(nt.conta("MINIMUM", d1, nt.conta("MINIMUM", d2, d3)), .045, .05, 1, 0)
    mad = nt.no("ShaderNodeTexNoise", {"Vector": nt.no("ShaderNodeMapping", {"Vector": tc, "Scale": (.6, 14, 1)}).outputs[0], "Scale": 2, "Detail": 6, "Distortion": .6})
    base = nt.rampa(mad.outputs[0], [(.3, (.0012, .0012, .0014)), (.7, (.0030, .0030, .0034))])
    liga = nt.conta("MULTIPLY", 1.0, 1.0)
    pr = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": nt.mistura(nt.conta("MULTIPLY", fx, liga), nt.mistura(liga, (0, 0, 0, 1), base), (.62, .64, .66, 1)),
                                            "Roughness": .16, "Coat Weight": nt.conta("MULTIPLY", liga, .6), "Coat Roughness": .05,
                                            "Specular IOR Level": nt.conta("MULTIPLY", liga, .5)})
    nt.t.links.new(pr.outputs[0], out.inputs[0])
    s = liga.node.inputs[0]
    A.anima(nt.t, s.path_from_id("default_value"), lambda t: 1 - A.suave(A.faixa(t, 9.0, 9.75)), DUR)
    quadra = c.plano("Quadra", (60, 60), (0, .42, 0), (math.radians(90), 0, 0), m)

    # ------------------------------------------------ bolas: toques nos tempos da trilha
    bq = bolas.Quique([(.14, W("A3", .15, -.12)), (.34, W("A3", -.05, .0)), (.55, W("D", .1, .1)), (1.79, W("A2", .0, -.1)), (2.62, W("G", .1, .05))],
                      .30, entra=.3, sai=.55, vh=3.6, h0=1.4)
    tn = bolas.Quique([(3.86, W("N", .15, .1)), (4.47, W("V", .0, .1)), (4.87, W("V", -1.0, -.6))], .17, g=7.5, entra=.9, sai=.4, vh=2.2, h0=1.6)
    tn.ve = (1.5, -1.1)                                          # chega pelo lado oposto ao da câmera
    vl = bolas.Quique([(5.31, W("V", -.1, .15)), (5.93, W("U", 0, .1)), (7.17, W("D", 0, 0)), (7.40, W("A3", 0, .1))], .29, g=6.2, entra=.45, sai=.6, vh=3.6, h0=2.2)
    fb = bolas.Quique([(8.24, (b.mundo("G").x - 2.2, b.mundo("G").z - 1.9)), (9.20, W("R", .02, .12))], .33, g=8.6, entra=.7, sai=.01, vh=1.05, h0=2.0)
    alvo_O = b.mundo("n_o")
    b1, b2, b3, b4 = bolas.basquete(c), bolas.tenis(c), bolas.volei(c), bolas.futebol(c, .33)
    rastros = [bolas.anima_bola(c, b1, bq, dt=.115), bolas.anima_bola(c, b2, tn, dt=.090, tau=.34),
               bolas.anima_bola(c, b3, vl, dt=.115), bolas.anima_bola(c, b4, fb, dt=.10)]
    # a bola encolhe e se aninha no O de ESPORTE
    r0 = fb.pos(9.20)
    alvo = Vector((alvo_O.x, -.42, alvo_O.z))

    def pos_f(t):
        if t <= 9.20:
            return fb.pos(t)
        x = A.faixa(t, 9.20, 9.86)
        p = Vector(r0).lerp(alvo, A.suave(x))
        p.y -= 1.5 * math.sin(math.pi * x) * (1 - .35 * x)
        d = t - 9.86
        return (p.x, p.y + (.05 * A.pulso(d, 5, .2) if d > 0 else 0), p.z)
    b4.animation_data_clear()
    A.anima(b4, "location", pos_f, DUR, sub=2)
    A.anima(b4, "rotation_euler", lambda t: tuple(k * 1.0 for k in fb.rot(min(t, 9.2))) if t < 9.2 else tuple(
        q + w * A.sai(A.faixa(t, 9.2, 10.3), 2) for q, w in zip(fb.rot(9.2), (3.5, 1.2, 1.7))), DUR)
    A.anima(b4, "scale", lambda t: (A.mix(1, .50, A.suave(A.faixa(t, 9.2, 9.86))),) * 3, DUR)
    A.visivel(b4, [(0, False), (fb.t0, True)])

    # ------------------------------------------------ letras-tecla
    toques = {}
    for q, ks in ((bq, ("A3", "A3", "D", "A2", "G")), (tn, ("N", "V", None)), (vl, ("V", "U", "D", "A3")), (fb, (None, "R"))):
        for (t0, _), k in zip(q.T, ks):
            if k:
                toques.setdefault(k, []).append((t0, 1.0 if q is not tn else .5))
    for k, o in b.o.items():
        base = b.base[k].copy()
        hs = toques.get(k, [])

        def y(t, hs=hs):
            return sum(p * (.24 * math.exp(-(t - h) / .16) * math.cos(2 * math.pi * 2.4 * (t - h)) * min(1, (t - h) / .02)) for h, p in hs if t >= h)
        A.anima(o, "location", lambda t, y=y, base=base: (base.x, base.y + y(t), base.z), DUR)
        for i, (h, p) in enumerate(hs):
            w = b.mundo(k)
            f = c.area(f"Flash {k}{i}", (w.x, -1.6, w.z), tuple(w), (.7, .7), 220 * p, (1, .97, .92))
            A.anima(f.data, "energy", lambda t, h=h, p=p: 220 * p * A.queda(t - h, .09) if t >= h else 0, DUR)

    # ------------------------------------------------ R vira grama
    R = b.o["R"]
    terra = M.fosco("terra", (.02, .035, .008), .9)
    gr = tipos.letra("R", "R_grama", [terra, M.cromo("bisel_r", rug=.06), mats[2]], c.colecao("Tipografia"), prof=.36, b=.022)
    tipos.centraliza(gr, "xyz")
    gr.parent, gr.location = b.raiz, b.base["R"]
    bolas.grama(c, gr, n=11000, altura=.095, linha=(.10, .19))
    vira = lambda t: A.faixa(t, 9.20, 9.62)
    A.anima(R, "rotation_euler", lambda t: (0, 0, math.radians(90) * A.entra(min(1, vira(t) * 2), 1.6)), DUR)
    A.anima(gr, "rotation_euler", lambda t: (0, 0, math.radians(-90) * (1 - A.sai(max(0, vira(t) * 2 - 1), 2)) + .10 * A.pulso(t - 9.62, 3.2, .2)), DUR)
    A.visivel(R, [(0, True), (9.41, False)])
    A.visivel(gr, [(0, False), (9.41, True)])

    # ------------------------------------------------ E S P O · T E saltam de trás do metal
    ordem = ["t", "o", "e2", "p", "s", "e"]
    for i, k in enumerate(ordem):
        o = b.nome[k]
        base = b.base["n_" + k].copy()
        t0 = 9.80 + i * .045
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + .95 * (1 - A.mola(t - t0, 2.6, .42)), base.z), DUR)
        A.anima(o, "scale", lambda t, t0=t0: (max(.001, A.lim(A.mola(t - t0 + .02, 2.6, .5), 0, 2)),) * 3, DUR)
        A.visivel(o, [(0, False), (t0 - .02, True)])
    # fita de LED laranja atrás do nome (o contorno de fogo de 2004 agora é luz de letreiro)
    led = M.emissor("led_laranja", (1, .055, .002), 5.0)
    led.cycles.emission_sampling = "NONE"
    e_led = M.bsdf(led).inputs["Strength"]
    A.anima(led.node_tree, e_led.path_from_id("default_value"), lambda t: 1.5 * A.suave(A.faixa(t, 9.9, 10.3)) + 4 * A.queda(t - 9.95, .2) * (t >= 9.95), DUR)
    for ident, ch, x, z, h in b.P["nome"]:
        pl = tipos.letra(ch, "led_" + ident, led, c.colecao("Tipografia"), peso="Demi", prof=.05 / h, borda="faca", b=.004, engorda=.020 / h)
        pl.data.transform(Matrix.Scale(h, 4))
        tipos.centraliza(pl, "xz")
        pl.parent, pl.location = b.nome[ident], (0, .10, 0)
        pl.visible_shadow = False
    for i, (k, w) in enumerate((("n_s", 1.4), ("n_o", .9), ("n_t", 1.1))):
        p = b.mundo(k)
        q = c.area(f"Brasa {i}", (p.x, -.10, p.z), (p.x, 5, p.z), (w * .8, .5), 3.2, (1, .16, .02), disco=True)
        A.anima(q.data, "energy", lambda t: 3.2 * (A.suave(A.faixa(t, 9.8, 10.2)) + 1.6 * A.queda(t - 9.85, .2) * (t >= 9.85)), DUR)
    p = b.mundo("R")
    luz_r = c.area("Sol no R", (p.x + .9, -2.6, p.z + 1.6), tuple(p), (.5, .5), 170, (1, .95, .82))
    A.anima(luz_r.data, "energy", lambda t: 170 * A.suave(A.faixa(t, 9.3, 9.8)), DUR)

    # ------------------------------------------------ luz: refletores rasantes de ginásio
    L = luz.degrade(c, 1.15)
    luz.acende(c, L, lambda t: .35 + .65 * A.suave(A.faixa(t, 9.0, 10.0)))
    g1 = c.spot("Refletor 1", (-7, -7.5, 6.5), (0, 0, 0), 5200, (1, .95, .86), 44, .5, .35)
    g2 = c.spot("Refletor 2", (8, -6.5, -5.5), (0, 0, 0), 3000, (.74, .86, 1), 44, .5, .35)
    luz.acende(c, [g1, g2], lambda t: 1 - .88 * A.suave(A.faixa(t, 8.75, 9.2)) + .13 * A.suave(A.faixa(t, 9.6, 10.2)))      # apagam antes de a câmera cruzar o reflexo
    # a quadra não vê refletor nenhum: preto puro, só as linhas de cal e o reflexo das letras e bolas
    pecas = [*b.todas().values(), gr, b1, b2, b3, b4, *rastros]
    c.so_ilumina([*L, luz_r, g1, g2, *P.values()], pecas, "Letras e bolas")
    c.domo(pecas, "studio_small_01", .24, rot=2.2)
    cal = c.spot("Luz das linhas", (2, -11, 5), (0, 0, 0), 5200, (1, .97, .92), 70, .7, .4)
    cal.visible_glossy = False
    c.so_ilumina([cal], [quadra], "Quadra so linhas")

    # ------------------------------------------------ câmera: voa rente ao "chão" e levanta no fim
    c.camera(26, f=.16)
    v = lambda k, h, dx=0, dz=0: (b.mundo(k).x + dx, -h, b.mundo(k).z + dz)
    kp = [(0, v("A3", .75, 1.9, -1.5)), (.55, v("A3", .62, 1.5, -1.6)), (1.79, v("A2", .85, 1.2, -1.55)), (2.75, v("U", 1.25, 1.1, -1.5)),
          (3.5, v("N", 1.55, 1.9, .75)), (4.47, v("A", 1.35, .9, 1.35)), (5.31, v("V", 1.15, -1.6, 1.3)), (6.4, v("U", 4.4, -.9, .3)), (7.3, v("D", 2.1, -1.7, -1.3)),
          (8.15, v("R", .95, 1.15, -1.25)), (9.05, v("R", .80, 1.0, -1.35)), (9.45, v("A2", 4.6, .4, -1.6)), (10.0, (-.15, -10.2, -.10)), (12.15, (.05, -9.3, .14))]

    def bola(t):
        """Bola da vez; na troca de esporte o olhar passa de uma para a outra sem tranco."""
        p = Vector(bq.pos(min(t, bq.t1)))
        for q, tc in ((tn, 3.30), (vl, 4.98), (fb, 7.85)):
            x = A.suave(A.faixa(t, tc - .30, tc + .30))
            if x > 0:
                p = p.lerp(Vector(q.pos(min(max(t, q.t0), 9.2))), x)
        return p
    ref = [(0, v("D", .1)), (1.79, v("G", .1, .6, .2)), (2.9, v("G", .1, -.2, .5)), (3.6, v("A", .1)), (4.6, v("V", .1, -.8, -.5)), (5.6, v("G", .1, .4)),
           (6.4, v("U", .1, .2, 0)), (7.3, v("A3", .1, .2, .1)), (8.35, v("R", .1, -.2)), (9.2, v("R", .1)), (10.0, (0, 0, .14)), (12.15, (0, 0, .14))]

    def alvo_c(t):
        a = Vector(A.spline(t, ref))
        q = .55 * (1 - A.suave(A.faixa(t, 9.0, 9.7)))
        d = bola(t) - a
        if d.length > 2.2:
            d *= 2.2 / d.length
        return a + d * q
    up = lambda t: Vector((0, -1, 0)).lerp(Vector((0, 0, 1)), A.suave(A.faixa(t, 9.15, 9.95))) + Vector((0, 0, .75 * A.suave(A.faixa(t, 5.5, 6.3)) * (1 - A.suave(A.faixa(t, 6.7, 7.3)))))
    olho = lambda t: Vector(A.spline(t, kp))

    def foco(t):
        """Foco na bola, mas nunca a menos de 1,3 da lente (bola colada na câmera vira borrão, não tela cheia)."""
        p, a = olho(t), alvo_c(t)
        q = bola(t).lerp(Vector((0, -.2, 0)), A.suave(A.faixa(t, 9.2, 9.8)))
        return max(1.3, (q - p).dot((a - p).normalized()))
    hits = [(h, p) for q in (bq, vl, fb) for (h, _), p in zip(q.T, [.5] * 6)]
    c.anima_camera(lambda t: olho(t) + Vector(E.treme(t, hits, .03)), alvo_c, lambda t: A.trilha(t, [(0, 8), (2.7, -8), (4.5, 10), (6.4, -6), (8.4, 7), (9.9, 0)]),
                   foco=foco,
                   lente=lambda t: A.trilha(t, [(0, 24), (9.0, 24), (10.0, 42), (12.15, 42)]),
                   fstop=lambda t: A.trilha(t, [(0, .20), (9.2, .22), (10, .5)]), cima=up)
    c.recentra(9.2, 10.0, dx=-.03, dy=-.05)
    return c
