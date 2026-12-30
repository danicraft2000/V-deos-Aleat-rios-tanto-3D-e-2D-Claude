"""14 · VANGUARDA VÍDEO — "Varredura"

O fenômeno é o próprio vídeo: 104 linhas de varredura viram relevo, como nos sintetizadores
analógicos Rutt-Etra dos anos 70. V, I, D, E e O brotam do raster em dois campos (entrelaçado:
primeiro as linhas pares, depois as ímpares), com perda de sincronismo nas batidas. A câmera
mergulha no O, a tela apaga, e ela sai pelo O de verdade, em fósforo verde, sobre o metal.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import geo, luz, tipos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 10.45
AUDIO = (112.38, 10.44)
SINCRONIA = 8.96
STORY = [.3, 1.2, 2.0, 3.2, 4.8, 5.7, 6.4, 7.0, 9.6]
T_ = [.15, 1.65, 2.50, 4.21, 5.29, 6.05]                      # entrada de cada letra; o último apaga
CORTE = 6.1333                                               # 6,14 s: dentro do O, tela preta
CORES = [(.95, .52, .008), (.95, .030, .015), (.42, .020, .80), (.012, .10, .98), (.0, .62, .40), (.01, .75, .22)]


def raster(c, larg=7.4, alt=4.1, nl=104, nc=330):
    z = np.linspace(alt / 2, -alt / 2, nl)
    x = np.linspace(-larg / 2, larg / 2, nc)
    X, Z = np.meshgrid(x, z)
    pts = np.c_[X.ravel(), np.zeros(X.size), Z.ravel()]
    borda = np.clip((larg / 2 - np.abs(X)) / .5, 0, 1).ravel() * np.clip((alt / 2 - np.abs(Z)) / .25, 0, 1).ravel()
    at = dict(linha=np.repeat(np.arange(nl), nc).astype(float), par=np.repeat(np.arange(nl) % 2, nc).astype(float), borda=borda)
    for k, ch in enumerate("VIDEO"):
        d = tipos.distancia(ch, pts[:, [0, 2]], h=2.9)
        q = np.clip(d / .20, 0, 1)
        at[f"h{k}"] = (1 - (1 - q) ** 2.2)                     # borda arredondada, topo plano
    fios = geo.nuvem_pontos(c, "Raster fios", pts, at, col="Raster")
    i = np.arange(nl * nc).reshape(nl, nc)
    ar = np.c_[i[:, :-1].ravel(), i[:, 1:].ravel()]
    fios.data.edges.add(len(ar))
    fios.data.edges.foreach_set("vertices", ar.ravel().astype(np.int32))
    fios.data.update()
    fs = np.c_[i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()]
    tela = c.malha("Raster tela", [tuple(p) for p in pts], [tuple(f) for f in fs.tolist()], None, suave=True, col="Raster")
    for k, v in at.items():
        a = tela.data.attributes.new(k, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(v, np.float32))
    return fios, tela


def nos(fios, tela, mat_fio, mat_tela):
    amp = .62
    for obj, eh_fio in ((fios, True), (tela, False)):
        g = geo.GN("GN Varredura " + ("fios" if eh_fio else "tela"))
        t, P = g.tempo, g.posicao()
        _, _, z = g.sep(P)
        lin, par = g.atr("linha"), g.atr("par")
        # a imagem é escrita de cima para baixo; o campo ímpar chega depois do par
        atraso = g.conta("ADD", g.conta("MULTIPLY", lin, .0020), g.conta("MULTIPLY", par, .11))
        tl = g.conta("SUBTRACT", t, atraso)
        h = None
        for k in range(5):
            w = g.conta("SUBTRACT", g.mola(g.conta("SUBTRACT", tl, T_[k]), 2.6, .42), g.mola(g.conta("SUBTRACT", tl, T_[k + 1]), 3.4, .9))
            q = g.conta("MULTIPLY", g.atr(f"h{k}"), w)
            h = q if h is None else g.conta("ADD", h, q)
        n, _ = g.ruido(g.vet("MULTIPLY", P, (.9, 1, 1.5)), 1.0, 2.0, w=g.conta("MULTIPLY", t, .55))
        chia, _ = g.ruido(g.vet("MULTIPLY", P, (16, 1, 60)), 1.0, 0.0, w=g.conta("MULTIPLY", t, 21))
        onda = g.conta("ADD", g.conta("MULTIPLY", g.conta("SUBTRACT", n, .5), .55), g.conta("MULTIPLY", g.conta("SUBTRACT", chia, .5), .020))
        desl = g.conta("MULTIPLY", g.conta("ADD", g.conta("MULTIPLY", h, amp), onda), g.atr("borda"))
        # perda de sincronismo: as linhas escorregam para o lado nas batidas
        esc = None
        for j, tb in enumerate((.23, .44, .79, 1.22, 1.65, 2.5, 3.78, 4.21, 5.29, 5.71, 5.92)):
            d = g.conta("SUBTRACT", t, tb)
            e = g.conta("MULTIPLY", g.conta("GREATER_THAN", d, 0.0), g.conta("EXPONENT", g.conta("MULTIPLY", g.conta("MAXIMUM", d, 0.0), -1 / .085)))
            esc = e if esc is None else g.conta("ADD", esc, e)
        r, _ = g.ruido(g.xyz(g.conta("MULTIPLY", lin, .21), g.conta("FLOOR", g.conta("MULTIPLY", t, 15.0)), 0), 1.0, 2.0)
        gx = g.conta("MULTIPLY", g.conta("MULTIPLY", g.conta("SUBTRACT", r, .5), esc), 1.7)
        ge = g.guarda(g.ent, "altura", h)
        fr = g.conta("FRACT", g.conta("DIVIDE", g.conta("SUBTRACT", t, .15), .4286))
        zf = g.conta("SUBTRACT", 2.2, g.conta("MULTIPLY", fr, 4.4))
        dz = g.conta("DIVIDE", g.conta("SUBTRACT", z, zf), .16)
        ge = g.guarda(ge, "feixe", g.conta("EXPONENT", g.conta("MULTIPLY", g.conta("MULTIPLY", dz, dz), -1.0)))
        ge = g.move(ge, desl=g.xyz(gx, g.conta("ADD", g.conta("MULTIPLY", desl, -1.0), 0.0 if eh_fio else .016), 0))
        if eh_fio:
            cu = g.no("GeometryNodeMeshToCurve", {"Mesh": ge}).outputs[0]
            pf = g.no("GeometryNodeCurvePrimitiveCircle", {"Resolution": 5, "Radius": .0052}).outputs[0]
            ge = g.no("GeometryNodeCurveToMesh", {"Curve": cu, "Profile Curve": pf}).outputs[0]
        g.fim(g.material(ge, mat_fio if eh_fio else mat_tela), obj)


def monta():
    c = Cena("14_video", "Vanguarda Vídeo", DUR)
    c.pos.update(bloom=.42, limiar=.9, tam=.58, vinheta=.34, dispersao=.016)
    P = luz.estudio(c, frente=.32, lateral=7, topo=4, amb=.26, cor_e=(.80, 1, .92), cor_d=(.62, 1, .80))
    luz.acende(c, P, lambda t: 0.0 if t < CORTE else A.suave(A.faixa(t, CORTE, CORTE + .5)))
    c.anima_mundo(forca=lambda t: .004 if t < CORTE else .26)

    # ------------------------------------------------ fósforo: cor do sinal, realce no relevo e no feixe
    m, nt, out = M.novo("fosforo")
    cor = nt.no("ShaderNodeRGB")
    alt, fx = nt.atrib("altura").outputs["Fac"], nt.atrib("feixe").outputs["Fac"]
    ganho = nt.no("ShaderNodeValue")
    f = nt.conta("ADD", nt.conta("ADD", .018, nt.conta("MULTIPLY", nt.conta("MAXIMUM", alt, 0.0), 1.15)), nt.conta("MULTIPLY", fx, nt.conta("ADD", .06, nt.conta("MULTIPLY", nt.conta("MAXIMUM", alt, 0.0), 1.6))))
    claro = nt.mistura(nt.conta("MULTIPLY", fx, .45, clamp=True), cor.outputs[0], (1, 1, 1, 1))
    e = nt.no("ShaderNodeEmission", {"Color": claro, "Strength": nt.conta("MULTIPLY", f, ganho.outputs[0])})
    nt.t.links.new(e.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"

    def cor_t(t):
        i = max(0, sum(t >= q for q in T_[:5]) - 1)
        x = A.suave(A.faixa(t, T_[i], T_[i] + .28))
        ant = CORES[max(0, i - 1)]
        q = A.mix(ant, CORES[i], x)
        # entre uma letra e outra a matiz deriva, como no original
        return A.mix(q, CORES[min(5, i + 1)], .35 * A.suave(A.faixa(t, T_[i] + .4, T_[i + 1])))
    A.anima(nt.t, cor.outputs[0].path_from_id("default_value"), lambda t: (*(cor_t(t) if t < CORTE else CORES[5]), 1), DUR)
    A.anima(nt.t, ganho.outputs[0].path_from_id("default_value"), lambda t: (1.25 * A.suave(A.faixa(t, .0, .18)) * (1 - A.suave(A.faixa(t, 5.86, 6.08)))), DUR)
    tela_m = M.laca("vidro_do_tubo", (.0015, .002, .002), rug=.16, coat=1.0, coat_rug=.05)
    fios, tela = raster(c)
    nos(fios, tela, m, tela_m)
    A.visivel(fios, [(0, True), (CORTE, False)])
    A.visivel(tela, [(0, True), (CORTE, False)])

    # ------------------------------------------------ assinatura: metal + fósforo verde com linhas próprias
    face = M.aluminio("face", rug=.24, aniso=.6, escova="x", riscos=.22)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.18, aniso=0, escova=None)]
    fv, ntv, outv = M.novo("fosforo_verde")
    P3 = ntv.no("ShaderNodeNewGeometry").outputs["Position"]
    eixo = Vector((math.sin(math.radians(-20)), 0, math.cos(math.radians(-20))))          # linhas paralelas à base das letras
    s = ntv.vet("DOT_PRODUCT", P3, tuple(eixo))
    onda = ntv.conta("SINE", ntv.conta("MULTIPLY", s, 2 * math.pi / .040))
    tempo = ntv.no("ShaderNodeValue")
    barra = ntv.conta("FRACT", ntv.conta("ADD", ntv.conta("MULTIPLY", s, .22), tempo.outputs[0]))
    est = ntv.conta("MULTIPLY", ntv.faixa(onda, -.4, .8, .20, 1.0, "SMOOTHSTEP"), ntv.conta("ADD", .62, ntv.conta("MULTIPLY", ntv.faixa(barra, .80, 1.0, 0, 1, "SMOOTHSTEP"), .9)))
    acende = ntv.no("ShaderNodeValue")
    pv = ntv.no("ShaderNodeBsdfPrincipled", {"Base Color": (.004, .20, .07), "Roughness": .22, "Metallic": .25, "Coat Weight": 1.0, "Coat Roughness": .04,
                                             "Emission Color": (.012, .80, .24), "Emission Strength": ntv.conta("MULTIPLY", est, acende.outputs[0])})
    ntv.t.links.new(pv.outputs[0], outv.inputs[0])
    fv.cycles.emission_sampling = "NONE"
    A.anima(ntv.t, tempo.outputs[0].path_from_id("default_value"), lambda t: t * 1.1667, DUR)
    A.anima(ntv.t, acende.outputs[0].path_from_id("default_value"), lambda t: .62 + 1.6 * A.queda(t - CORTE, .35) * (t >= CORTE) + sum(q * A.queda(t - h, .28) * (t >= h) for h, q in ((7.64, .9), (8.35, .5), (8.95, 1.1), (9.16, .4))), DUR)
    verde = [fv, M.anodizado("quina_verde", (.10, .85, .40), rug=.12), M.anodizado("lado_verde", (.006, .22, .085), rug=.22, escova="z")]
    b = Bloco(c, "video", mats, prof=.40, mats_semente=verde, mats_nome=verde, prof_nome=.26, avanco=.34)
    luz.desalinha(b, 1.3, 14)
    for k, o in b.todas().items():
        A.visivel(o, [(0, False), (CORTE, True)])
        # última batida: a imagem perde a sincronia por um instante, cada linha escorrega para um lado e trava de volta
        lado = -1 if k in ("G", "U", "A2", "R") else 1
        A.anima(o, "location", lambda t, q=b.base[k].copy(), lado=lado: (q.x + lado * .30 * A.pulso(t - SINCRONIA, 4.4, .12), q.y, q.z), DUR)
    L = luz.degrade(c, 1.1, cores=((.92, 1, .95), (.70, 1, .86), (1, 1, 1)))
    L[1].data.energy *= .5
    luz.acende(c, L, lambda t: 0 if t < CORTE else .25 + .75 * A.suave(A.faixa(t, CORTE + .1, CORTE + 1.0)) + (1.2 * A.queda(t - SINCRONIA, .20) if t >= SINCRONIA else 0))
    # epílogo: o feixe volta e varre o metal de cima a baixo, dois campos como na TV (7,63-8,35 e 8,35-8,95)
    fx = [luz.varre(c, a_, b_, de=(0, -4.4, 3.6), ate=(0, -4.4, -3.6), forca=80, cor=(.72, 1, .84), tam=(7.0, .30), giro=0, curva=lambda x: x, nome="Feixe no metal") for a_, b_ in ((7.63, 8.35), (8.35, 8.95))]
    c.so_ilumina([*L, *fx], list(b.todas().values()), "Letras")
    br = c.area("Verde no metal", tuple(b.mundo("n_d") + Vector((.2, .30, 0))), tuple(b.mundo("n_d") + Vector((.2, 5, 0))), (2.0, .8), 26, (.05, 1, .35))
    A.anima(br.data, "energy", lambda t: 0 if t < CORTE else 26, DUR)

    # ------------------------------------------------ câmera: segue o feixe, mergulha no O e sai pelo outro lado
    c.camera(24, f=.4)
    k1 = [(0, (-2.6, -.62, .62)), (.44, (-1.7, -.80, .10)), (1.10, (-1.7, -1.9, -1.35)), (1.65, (-.9, -2.3, -1.55)), (2.10, (.9, -1.9, -1.25)), (2.50, (1.9, -2.0, -.7)), (3.30, (2.3, -2.2, .9)),
          (4.21, (.6, -2.5, 1.75)), (4.80, (-1.3, -2.3, 1.55)), (5.29, (-1.1, -3.1, .55)), (5.71, (-.2, -2.7, .05)), (6.02, (0, -.75, 0)), (CORTE, (0, -.40, 0))]
    a1 = [(0, (-1.3, -.1, .45)), (.44, (-.6, -.2, .1)), (1.10, (-.1, -.3, .1)), (1.65, (0, -.3, .1)), (2.10, (0, -.3, 0)), (2.50, (.1, -.3, 0)), (3.30, (.1, -.3, 0)), (4.21, (0, -.3, .1)), (4.80, (-.1, -.3, 0)),
          (5.29, (0, -.2, 0)), (5.71, (0, 0, 0)), (CORTE, (0, 0, 0))]
    O_ = b.mundo("n_o")
    k2 = [(CORTE, (O_.x, -.52, O_.z)), (6.50, (O_.x - .05, -1.55, O_.z - .02)), (7.05, (O_.x - .7, -5.4, O_.z - .30)), (7.64, (-.05, -9.9, .05)), (10.45, (0, -8.5, .05))]
    a2 = [(CORTE, (O_.x, 0, O_.z)), (6.50, (O_.x - .08, 0, O_.z - .03)), (7.05, (O_.x - .6, 0, O_.z - .25)), (7.64, (0, 0, 0)), (10.45, (0, 0, 0))]
    antes = lambda t: t < CORTE - 1e-4
    c.anima_camera(lambda t: A.spline(t, k1 if antes(t) else k2), lambda t: A.spline(t, a1 if antes(t) else a2),
                   lambda t: A.trilha(t, [(0, 10), (1.1, 22), (2.1, -12), (3.3, -20), (4.5, 14), (5.7, 0), (CORTE, 60)]) if antes(t) else A.trilha(t, [(CORTE, -100), (7.64, 0, lambda x: A.sai(x, 2.4))]),
                   foco=lambda t: (A.spline(t, a1) if antes(t) else (0, -.2, 0) if t > 6.9 else tuple(O_)),
                   lente=lambda t: A.trilha(t, [(0, 26), (CORTE, 20)]) if antes(t) else A.trilha(t, [(CORTE, 22), (7.64, 43), (10.45, 43)]),
                   fstop=lambda t: A.trilha(t, [(0, .28), (1.1, .45), (5.3, .5)]) if antes(t) else .7, treme=.008, cortes=(CORTE,))
    c.recentra(7.05, 7.64, dy=-.03)
    return c
