"""08 · VANGUARDA COMUNIDADE — "Revoada"

Uma comunidade é muita gente voando junta. 2.600 letrinhas de metal se comportam como um bando de
estorninhos no preto, riscadas pela luz do entardecer. O bando aparece inteiro, cresce, envolve a câmera
e escapa; faz a curva lá longe, volta e pousa grão por grão, formando as letras grandes. Na batida final
o mosaico se funde em metal maciço, e as douradas viram o D e o nome.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import geo, luz, tipos
from vg import materiais as M
from vg.bloco import ID, Bloco
from vg.cena import Cena

DUR = 8.7
AUDIO = (54.22, 8.68)
OBTURADOR = .30                                          # curto: cada letrinha do bando fica legível no meio do voo
STORY = [.6, 1.6, 2.6, 3.6, 4.5, 5.4, 6.3, 7.0, 8.2]


def graos(ch, peso, h, passo, camadas, prof):
    """Pontos regulares dentro do glifo (x, y, z) relativos ao centro da letra."""
    cs = tipos.contornos(tipos.ESPECIAIS.get(ch, ch), peso, 8)
    P = [ct["p"] * h for ct in cs]
    x0, x1 = min(p[:, 0].min() for p in P), max(p[:, 0].max() for p in P)
    z0, z1 = min(p[:, 1].min() for p in P), max(p[:, 1].max() for p in P)
    out = []
    nx, nz = max(2, round((x1 - x0) / passo)), max(2, round((z1 - z0) / passo))
    for i in range(nx):
        for j in range(nz):
            x, z = x0 + (i + .5) * (x1 - x0) / nx, z0 + (j + .5) * (z1 - z0) / nz
            if sum(tipos._dentro((x, z), p) for p in P) % 2:
                for k in range(camadas):
                    out.append((x - (x0 + x1) / 2, (k + .5) / camadas * prof - prof / 2, z - (z0 + z1) / 2))
    return out


def monta():
    c = Cena("08_comunidade", "Vanguarda Comunidade", DUR, exposicao=.1)
    c.pos.update(bloom=.30, limiar=1.35, tam=.58, vinheta=.32)
    c.mundo("venice_sunset", .35, rot=math.radians(-110))
    c.anima_mundo(forca=lambda t: .34 - .16 * (1 - A.suave(A.faixa(t, 4.2, 6.4))))
    # o entardecer existe só como luz: brasa por baixo, azul por cima, preto atrás
    for nome, loc, alvo_, f, cor_ in (("Brasa", (3, 4.5, -7.5), (0, -1, 0), 4600, (1, .27, .03)), ("Hora azul", (-5, 3.5, 7.5), (0, -1, 0), 3000, (.13, .28, 1))):
        q = c.area(nome, loc, alvo_, (9, 3), f, cor_)
        A.anima(q.data, "energy", lambda t, f=f: f * (1 - A.suave(A.faixa(t, 4.6, 6.9))), DUR)
    for nome, loc, tam, f, cor_ in (("Recorte E", (-7, 2.2, .6), (1, 8), 9, (1, .80, .60)), ("Recorte D", (7, 1.8, 0), (1, 8), 8, (.6, .75, 1)),
                                    ("Topo", (0, -2.5, 7), (10, 1.7), 5, (1, .95, .9)), ("Rebatedor", (-4, -14, 2.5), (13, 11), .30, (.9, .95, 1))):
        c.painel(nome, loc, (0, 0, 0), tam, f, cor_)

    face = M.aluminio("face", rug=.24, aniso=.6, escova="x", riscos=.24)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.2, aniso=0, escova=None)]
    ouro = [M.anodizado("ouro_anodizado", (.90, .33, .012), rug=.25), M.anodizado("ouro_bisel", (1.0, .45, .05), rug=.12, escova="x"), M.anodizado("ouro_lado", (.70, .20, .008), rug=.24, escova="z")]
    b = Bloco(c, "comunidade", mats, prof=.34, mats_semente=ouro, mats_nome=ouro, prof_nome=.22, avanco=.24)
    luz.desalinha(b, 1.5, 6)
    L = luz.degrade(c, 1.1)
    L[1].data.energy *= .55
    luz.acende(c, L, lambda t: .25 + .75 * A.suave(A.faixa(t, 5.6, 7.0)))

    # ------------------------------------------------ bando
    r = np.random.default_rng(12)
    ordem = ["V", "A", "N", "G", "U", "A2", "R", "A3", "D"]
    chega = {k: 3.35 + i * .24 for i, k in enumerate(ordem)}
    funde = {k: 5.99 + i * .085 for i, k in enumerate(ordem)}
    funde["D"] = 6.84
    letra_de = {ident: ch for lin in ("VAN", "GUAR", "DA") for ident, ch in zip(ID[lin], lin)}
    Rm = Matrix.Rotation(-math.radians(b.P["giro"]), 3, "Y")
    fim, tc, tf, au = [], [], [], []
    for k in ordem:
        for p in graos(letra_de[k], "Bold", 1.0, .083, 2, .28):
            fim.append(tuple(Rm @ (b.base[k] + Vector(p)))); tc.append(chega[k] + r.uniform(0, .38)); tf.append(funde[k]); au.append(float(k == "D"))
    for i, (ident, ch, x, z, h) in enumerate(b.P["nome"]):
        for p in graos(ch, "Demi", h, .052, 1, .18):
            fim.append(tuple(Rm @ (b.base["n_" + ident] + Vector(p)))); tc.append(5.30 + i * .10 + r.uniform(0, .30)); tf.append(7.02 + i * .05); au.append(1.0)
    n = len(fim)
    esfera = r.normal(size=(n, 3))
    esfera /= np.linalg.norm(esfera, axis=1)[:, None]
    esfera *= (r.random(n) ** .45)[:, None]
    pts = geo.nuvem_pontos(c, "Bando", np.array(fim), dict(tc=tc, tf=tf, ouro=au, lag=r.beta(1.6, 1.9, n) * 1.25, off=esfera, rnd=r.random(n),
                                                          vv=r.uniform(-1, 1, (n, 3)), tam=[.092 if a < .5 or q < 7 else .066 for a, q in zip(au, tf)]))
    # moldes: as sete letras da marca, em versão grão
    pal = []
    for ouro_ in (0, 1):
        col = c.colecao("Graos ouro" if ouro_ else "Graos metal")
        mt = M.anodizado("grao_ouro", (.92, .36, .015), rug=.25, escova="x") if ouro_ else M.metal("grao_metal", "aluminio", rug=.20, marcas=0)
        for q, ch in enumerate("VANGURD"):
            o = tipos.letra(ch, f"g{ouro_}{q}_{ch}", [mt] * 3, col, prof=.34, borda="chanfro", b=.03, passo=22)
            tipos.centraliza(o, "xyz")
            o.location = (0, 0, 0)
            o.hide_render = True
        col.hide_render = True
        pal.append(col)
    # rota do bando
    rota = [(-13, 6, 1.5), (-8, -1, 2.6), (-2.0, -5.5, .4), (4.6, -5.0, -1.4), (6.2, 1.5, .6), (1.5, 5.2, 2.9), (-4.6, 2.4, 1.2), (-4.4, -3.6, -.6), (0, -3.8, .3), (2.2, -1.6, .2)]
    cu = bpy.data.curves.new("Rota", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("NURBS")
    sp.points.add(len(rota) - 1)
    for q, p in zip(sp.points, rota):
        q.co = (*p, 1)
    sp.order_u, sp.use_endpoint_u = 4, True
    cu.resolution_u = 24
    oc = c.add(bpy.data.objects.new("Rota", cu), "Efeitos")
    oc.hide_render = True

    g = geo.GN("GN Revoada", c.fps)
    t = g.tempo
    s_ = g.conta("DIVIDE", g.conta("SUBTRACT", g.conta("ADD", t, 1.55), g.atr("lag")), 6.6)
    s_ = g.conta("MULTIPLY", g.conta("MINIMUM", g.conta("MAXIMUM", s_, 0.0), 1.0), 1.0)
    curva = g.no("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    curva.inputs["Object"].default_value = oc
    sc = g.no("GeometryNodeSampleCurve", {"Curves": curva.outputs["Geometry"], "Factor": s_}, use_all_curves=True)
    centro, tang = sc.outputs["Position"], sc.outputs["Tangent"]
    off = g.atr("off", "FLOAT_VECTOR")
    # respiração do bando: aperta e abre como cardume
    aberto = g.conta("ADD", 1.15, g.conta("MULTIPLY", g.conta("SINE", g.conta("ADD", g.conta("MULTIPLY", t, 2.3), g.conta("MULTIPLY", g.atr("lag"), 2.5))), .42))
    rot_ = g.no("ShaderNodeVectorRotate", {"Vector": off, "Axis": tang, "Angle": g.conta("ADD", g.conta("MULTIPLY", t, 1.7), g.conta("MULTIPLY", g.atr("lag"), 3.0))}, rotation_type="AXIS_ANGLE").outputs[0]
    _, nv = g.ruido(centro, .35, 1.0, w=g.conta("ADD", g.conta("MULTIPLY", t, .5), g.conta("MULTIPLY", g.atr("rnd"), .5)))
    voo = g.vet("ADD", g.vet("ADD", centro, g.vet("SCALE", rot_, esc=g.conta("MULTIPLY", aberto, 1.25))), g.vet("SCALE", g.vet("SUBTRACT", nv, (.5, .5, .5)), esc=2.2))
    x = g.faixa(g.conta("SUBTRACT", t, g.atr("tc")), 0, 1.05, 0, 1, "SMOOTHERSTEP")
    fimp = g.posicao()
    # pouso em arco, vindo de cima
    arco = g.xyz(0, g.conta("MULTIPLY", g.conta("SINE", g.conta("MULTIPLY", x, math.pi)), -1.1), g.conta("MULTIPLY", g.conta("SINE", g.conta("MULTIPLY", x, math.pi)), .55))
    p = g.vet("ADD", g.mistura(x, voo, fimp, tipo="VECTOR"), arco)
    fd = g.faixa(g.conta("SUBTRACT", t, g.atr("tf")), -.02, .26, 0, 1, "SMOOTHSTEP")
    p = g.vet("ADD", p, g.xyz(0, g.conta("MULTIPLY", fd, .16), 0))
    solto = g.conta("SUBTRACT", 1.0, x)
    giro = g.vet("SCALE", g.vet("MULTIPLY", g.vet("ADD", g.vet("SCALE", g.atr("vv", "FLOAT_VECTOR"), esc=4.0), g.vet("SCALE", g.atr("vv", "FLOAT_VECTOR"), esc=g.conta("MULTIPLY", t, 5.0))), (1, 1, 1)), esc=solto)
    giro = g.vet("ADD", giro, g.xyz(0, -math.radians(b.P["giro"]), 0))
    esc = g.conta("MULTIPLY", g.atr("tam"), g.conta("MULTIPLY", g.conta("SUBTRACT", 1.0, fd), g.conta("GREATER_THAN", s_, .002)))
    esc = g.conta("MULTIPLY", esc, g.conta("ADD", 1.0, g.conta("MULTIPLY", solto, .60)))                     # no ar as letrinhas são maiores: dá para ler cada uma
    olho = g.no("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    dist = g.no("ShaderNodeVectorMath", operation="DISTANCE")
    g.poe(dist, 0, p)
    g.poe(dist, 1, olho.outputs["Location"])
    esc = g.conta("MULTIPLY", esc, g.faixa(dist.outputs["Value"], 1.5, 2.7, 0, 1, "SMOOTHSTEP"))             # nada encosta na lente: borrão colorido viraria fundo
    ge = g.move(g.ent, pos=p)
    qual = g.no("ShaderNodeMath", operation="FLOOR")
    g.poe(qual, 0, g.conta("MULTIPLY", g.atr("rnd"), 6.999))
    partes = []
    for ouro_ in (0, 1):
        sel = g.conta("GREATER_THAN" if ouro_ else "LESS_THAN", g.atr("ouro"), .5)
        i = g.no("GeometryNodeInstanceOnPoints", {"Points": ge, "Instance": g.colecao(pal[ouro_]), "Selection": sel, "Pick Instance": True,
                                                  "Instance Index": qual.outputs[0], "Rotation": g.rotor(giro), "Scale": esc})
        partes.append(i.outputs[0])
    g.fim(g.junta(*partes), pts)

    # ------------------------------------------------ fusão em metal maciço
    for k, o in b.o.items():
        base, t0 = b.base[k].copy(), funde[k]
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + .36 * (1 - A.mola(t - t0, 2.8, .42)), base.z), DUR)
        A.visivel(o, [(0, False), (t0 - .01, True)])
    for i, (k, o) in enumerate(b.nome.items()):
        base, t0 = b.base["n_" + k].copy(), 7.02 + i * .05
        A.anima(o, "location", lambda t, base=base, t0=t0: (base.x, base.y + .24 * (1 - A.mola(t - t0, 3.0, .42)), base.z), DUR)
        A.visivel(o, [(0, False), (t0 - .01, True)])
    ln = c.area("Luz do nome", (1.6, -3.2, 1.6), (1.2, 0, -.7), (1.4, .8), 110, (1, .88, .66))
    A.anima(ln.data, "energy", lambda t: 110 * A.suave(A.faixa(t, 6.8, 7.5)), DUR)
    c.so_ilumina([ln], [*b.nome.values(), b.o["D"]], "Nome")
    lo = c.area("Clarao", (.8, -3.5, -1.0), (.8, 0, -1.0), (2.2, 1.4), 300, (1, .85, .55))
    A.anima(lo.data, "energy", lambda t: 130 * (A.queda(t - 6.84, .22) if t >= 6.84 else 0) + 90 * (A.queda(t - 7.27, .2) if t >= 7.27 else 0), DUR)

    # ------------------------------------------------ câmera: voa dentro do bando
    olho.inputs["Object"].default_value = c.camera(24, f=.26)
    # o bando aparece inteiro, cresce e envolve a câmera (1,3 s), escapa, faz a curva lá longe e volta para pousar
    kp = [(0, (-4.6, -6.8, 1.5)), (.6, (-2.7, -7.9, 1.0)), (1.2, (-.6, -8.0, .4)), (2.2, (4.2, -7.2, -2.2)), (3.2, (3.0, -6.0, -1.6)), (4.3, (-2.2, -6.5, -1.7)), (5.4, (-2.6, -7.2, .4)), (6.9, (.1, -9.6, .2)), (8.7, (0, -8.95, 0))]
    ka = [(0, (-8.0, -.2, 1.9)), (.6, (-4.8, -2.6, 1.3)), (1.2, (-1.0, -4.0, .5)), (2.2, (4.2, -2.0, -.5)), (3.2, (1.9, 2.0, 1.2)), (4.3, (-1.7, 0, .5)), (5.4, (-.2, 0, .1)), (6.9, (0, 0, 0)), (8.7, (0, 0, 0))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, -16), (2.2, 12), (4.3, -10), (6.6, 0)]),
                   foco=lambda t: A.spline(t, ka), lente=lambda t: A.trilha(t, [(0, 22), (4, 24), (6.9, 42), (8.7, 43)]),
                   fstop=lambda t: A.trilha(t, [(0, .30), (1.5, .38), (3.2, .30), (4.6, .28), (6.8, .6)]), treme=.03)
    c.recentra(5.4, 6.9, dx=-.02, dy=-.03)
    return c
