"""13 · VANGUARDA AGENDA — "O mês inteiro"

Uma folhinha de parede feita de 77 cubos pretos com números de prata (domingos em vermelho, como manda a tradição).
Na grade de 0,25 s da trilha, linhas e colunas inteiras saem do plano, giram um quarto de volta e
revelam as cores de 2004 num friso em volta de cada dia, sobre o preto. Onde uma semana cruza com um dia da semana nasce um compromisso: a letra.
No fim o mês inteiro some no preto, e A·GEN·DA se encaixa sobre o metal.
"""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from vg import anim as A
from vg import luz, tipos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 6.65
AUDIO = (105.74, 6.64)
STORY = [.12, .42, .95, 1.45, 1.95, 2.5, 3.05, 4.75, 6.0]
P_, LADO = 1.12, 1.06
NC, NL = 11, 7
PAREDE = 1.75
COR = dict(ciano=(.010, .36, .46), azul=(.010, .085, .55), amarelo=(.80, .43, .012), rosa=(.72, .022, .16), laranja=(.86, .16, .008), verde=(.045, .42, .035), roxo=(.24, .035, .56))
FACES = [(0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)]


def cubo(c, nome):
    h = LADO / 2
    vs = [(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)]
    fs = [(0, 4, 5, 1), (6, 2, 3, 7), (4, 6, 7, 5), (2, 0, 1, 3), (1, 5, 7, 3), (0, 2, 6, 4)]
    o = c.malha(nome, vs, fs, None, suave=True, col="Calendario")
    uv = o.data.uv_layers.new(name="UV")
    for p in o.data.polygons:
        e = 0 if abs(p.normal.x) < .5 else 1
        for l in p.loop_indices:
            v = o.data.vertices[o.data.loops[l].vertex_index].co
            uv.data[l].uv = (v[e], v.z if abs(p.normal.z) < .5 else v.y)
    b = o.modifiers.new("Chanfro", "BEVEL")
    b.width, b.segments, b.limit_method, b.harden_normals = .035, 3, "ANGLE", True
    return o


def marcado(nome, cor):
    """Dia marcado na agenda: o cubo continua preto, só um friso anodizado da cor contorna a face."""
    m, nt, out = M.novo("dia_" + nome)
    uv = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeUVMap", uv_map="UV").outputs[0]}).outputs
    d = nt.conta("MAXIMUM", nt.conta("ABSOLUTE", uv[0]), nt.conta("ABSOLUTE", uv[1]))
    k = nt.faixa(d, LADO / 2 - .112, LADO / 2 - .104, 0, 1)
    viva = tuple(min(1, .08 + 1.15 * q) for q in cor)
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": nt.mistura(k, (.010, .011, .013, 1), (*viva, 1)), "Metallic": .90, "Roughness": nt.faixa(k, 0, 1, .30, .17),
                                           "Emission Color": (*cor, 1), "Emission Strength": nt.conta("MULTIPLY", k, .34)})
    nt.t.links.new(p.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    return m


EIXO = {"X": Vector((1, 0, 0)), "Z": Vector((0, 0, 1))}


def frente(q):
    """Qual face local (índice em FACES) está virada para a câmera depois da rotação q."""
    d = q.inverted() @ Vector((0, -1, 0))
    return max(range(6), key=lambda n: d.dot(Vector(FACES[n])))


def resolve(ev):
    """Giros 'livres' (letra e noite) escolhem o sentido que mostra uma face ainda não usada."""
    q, usado = Quaternion(), {0}
    for n, (t0, ax, sg, cor) in enumerate(ev):
        if cor in (None, "noite"):
            for a2, s2 in ((ax, sg), (ax, -sg), ("X" if ax == "Z" else "Z", sg), ("X" if ax == "Z" else "Z", -sg)):
                if frente(Quaternion(EIXO[a2], s2 * math.pi / 2) @ q) not in usado:
                    ax, sg = a2, s2
                    break
            ev[n] = (t0, ax, sg, cor)
        q = Quaternion(EIXO[ax], sg * math.pi / 2) @ q
        usado.add(frente(q))


def monta():
    c = Cena("13_agenda", "Vanguarda Agenda", DUR)
    c.pos.update(bloom=.26, limiar=1.35, tam=.50, vinheta=.30)
    P = luz.estudio(c, frente=.36, lateral=7, topo=5, amb=.30)
    face = M.aluminio("face", rug=.25, aniso=.55, escova="x", riscos=.24)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.18, aniso=0, escova=None)]
    b = Bloco(c, "agenda", mats, prof=.40, mats_semente=mats, mats_nome=mats, prof_nome=.24, avanco=.36)
    luz.desalinha(b, 1.3, 13)
    esmalte = {k: M.anodizado("anod_" + k, v, rug=.26, escova="x", filme_metal=.55) for k, v in COR.items()}
    lateral = {k: M.anodizado("lado_" + k, tuple(.42 * q for q in v), rug=.2, escova="z") for k, v in COR.items()}
    quina = {k: M.anodizado("quina_" + k, tuple(min(1, .25 + 1.1 * q) for q in v), rug=.12, escova="x") for k, v in COR.items()}
    friso = {k: marcado(k, v) for k, v in COR.items()}
    placa = M.anodizado("dia", (.010, .011, .013), rug=.30, aniso=.45, escova="x", filme_metal=.8)
    grafite = M.anodizado("grafite", (.006, .006, .008), rug=.40, aniso=.4, escova="x", filme_metal=.75)
    preto = M.laca("preto_fosco", (.010, .011, .013), rug=.38, coat=.35, coat_rug=.22)
    tinta = M.aluminio("numero_prata", rug=.22, aniso=0, escova=None)
    domingo = M.anodizado("domingo", (.80, .014, .012), rug=.24, filme_metal=.45)

    # ------------------------------------------------ o mês: 7 dias x 5 semanas no centro da parede 11 x 7
    lin = lambda j: (3 - j) * P_
    colx = lambda i: (i - 5) * P_
    eventos = {(i, j): [] for i in range(NC) for j in range(NL)}
    T_GIRO = .20

    def linha(j, t, cor, sg=1):
        for i in range(NC):
            eventos[i, j].append((t + .012 * (i if sg > 0 else NC - 1 - i), "X", sg, cor))

    def coluna(i, t, cor, sg=1):
        for j in range(NL):
            eventos[i, j].append((t + .016 * (j if sg > 0 else NL - 1 - j), "Z", sg, cor))
    coluna(4, .30, "ciano", -1)
    linha(3, .80, "azul", 1)
    linha(2, 1.05, "amarelo", -1)
    coluna(5, 1.55, "rosa", 1)
    linha(4, 1.80, "laranja", 1)
    # compromissos: (letra do bloco, coluna, semana, cor, batida)
    comp = [("A", 4, 2, "amarelo", 1.30), ("n_g", 3, 3, "rosa", 1.55), ("n_n", 5, 3, "laranja", 1.80), ("n_d", 5, 4, "verde", 2.05), ("n_e", 4, 3, "azul", 2.30), ("n_a", 6, 4, "roxo", 2.55)]
    for k, i, j, cor, t in comp:
        eventos[i, j] = [e for e in eventos[i, j] if e[0] < t - .22] + [(t, "X", -1, None)] + [e for e in eventos[i, j] if e[0] > t + .22]
    # a noite cai em onda a partir da agenda
    centro = (4.6, 3.2)
    dist = lambda i, j: math.hypot(i - centro[0], j - centro[1])
    for (i, j), ev in eventos.items():
        ev.append((2.80 + .040 * dist(i, j), "X" if (i + j) % 2 else "Z", 1 if i % 2 else -1, "noite"))
    eixo = EIXO
    giro = lambda t, t0: A.suave(A.faixa(t, t0 - T_GIRO, t0)) + (.055 * A.pulso(t - t0, 6.0, .28) if t > t0 else 0)
    salto = lambda t, t0: math.sin(math.pi * A.lim((t - t0 + T_GIRO + .04) / (T_GIRO + .24))) ** .8 if t0 - T_GIRO - .04 < t < t0 + .20 else 0.0
    recuo = lambda t, i, j: 1.55 * A.suave(A.faixa(t, 2.75 + .03 * dist(i, j), 3.55 + .03 * dist(i, j)))
    pos_cubo = lambda t, i, j: Vector((colx(i), PAREDE + recuo(t, i, j) - 1.0 * sum(salto(t, e[0]) for e in eventos[i, j]), lin(j)))
    for (i, j), ev in eventos.items():
        ev.sort(key=lambda e: e[0])
        resolve(ev)
        o = cubo(c, f"dia_{j}{i}")
        o.rotation_mode = "QUATERNION"
        dentro = 2 <= i <= 8 and 1 <= j <= 5
        faces = [placa] + [preto] * 5
        q, usado = Quaternion(), {0}
        for t0, ax, sg, cor in ev:                       # descobre qual face fica à mostra depois de cada giro
            q = Quaternion(eixo[ax], sg * math.pi / 2) @ q
            f = frente(q)
            if f not in usado:
                faces[f] = preto if cor is None else (grafite if cor == "noite" else friso[cor])
                usado.add(f)
        for m in faces:
            o.data.materials.append(m)
        for n, p in enumerate(o.data.polygons):
            p.material_index = n

        def rot(t, ev=ev):
            q = Quaternion()
            for t0, ax, sg, _ in ev:
                q = Quaternion(eixo[ax], sg * math.pi / 2 * giro(t, t0)) @ q
            return tuple(q)
        A.anima(o, "rotation_quaternion", rot, DUR)
        A.anima(o, "location", lambda t, i=i, j=j: tuple(pos_cubo(t, i, j)), DUR)
        n = (j - 1) * 7 + (i - 2) - 2
        if dentro and 1 <= n <= 31:
            x = -.44
            for ch in str(n):
                dg = tipos.letra(ch, f"num_{n}_{ch}", [domingo if i == 2 else tinta] * 3, c.colecao("Calendario"), peso="Demi", prof=.10, borda="faca", b=.012, passo=9)
                h = .46
                dg.scale = (h, h, h)
                dg.parent = o
                dg.location = (x, -LADO / 2 - .030, .44 - h)
                x += dg["larg"] * h + .035

    # ------------------------------------------------ as letras-compromisso
    for n, (k, i, j, cor, t0) in enumerate(comp):
        o = b.todas()[k]
        M.troca(o, (esmalte[cor], quina[cor], lateral[cor]))
        base, alt = b.base[k].copy(), (1.0 if k == "A" else .67)
        e0 = .80 / alt
        t1 = 2.93 + .03 * n
        meio = .20 if k == "A" else .12
        t2 = 4.46 + .052 * n                                  # "vira a folha": cada letra dá uma volta inteira nos últimos toques
        folha = lambda t, t2=t2: A.suave(A.faixa(t, t2, t2 + .40)) + (.030 * A.pulso(t - t2 - .40, 5.0, .25) if t > t2 + .40 else 0)
        ax, sg = next((e[1], e[2]) for e in eventos[i, j] if e[3] is None)       # rola junto com o cubo
        vira = lambda t, t0=t0, ax=ax, sg=sg: Quaternion(EIXO[ax], sg * math.pi / 2 * (giro(t, t0) - 1))

        def loc(t, i=i, j=j, base=base, t1=t1, meio=meio, vira=vira, t2=t2, alt=alt):
            p = pos_cubo(min(t, 2.70), i, j) + vira(t) @ Vector((0, -LADO / 2 - meio, 0))
            x = A.suave(A.faixa(t, t1 - .28, t1 + .42))
            r = p.lerp(base, x)
            r.y -= 1.5 * math.sin(math.pi * x) + (.55 if alt == 1 else .38) * math.sin(math.pi * A.faixa(t, t2 - .04, t2 + .44))
            return tuple(r)
        A.anima(o, "location", loc, DUR)
        o.rotation_mode = "QUATERNION"
        fino = Matrix.Rotation(o["dx"], 3, "X").to_quaternion()
        A.anima(o, "rotation_quaternion", lambda t, vira=vira, fino=fino, t1=t1, folha=folha: tuple((fino if t > t1 else Quaternion()) @ Quaternion(EIXO["X"], -2 * math.pi * folha(t)) @ vira(t)), DUR)
        A.anima(o, "scale", lambda t, e0=e0, t1=t1: (A.mix(e0, 1.0, A.suave(A.faixa(t, t1 - .28, t1 + .42))),) * 3, DUR)
        A.visivel(o, [(0, False), (t0 - T_GIRO, True)])

    # ------------------------------------------------ VAN GUAR DA abre como persiana, letra a letra
    for n, k in enumerate(("V", "G", "N", "U", "D", "A2", "R", "A3")):
        o = b.o[k]
        t0 = 3.02 + n * .062
        A.anima(o, "rotation_euler", lambda t, o=o, t0=t0: (o["dx"], 0, o["dz"] + math.radians(-96) * (1 - A.mola(t - t0 + .16, 2.3, .52))), DUR)
        A.visivel(o, [(0, False), (t0 - .16, True)])

        A.anima(o, "location", lambda t, p=b.base[k].copy(), n=n: (p.x, p.y - .10 * A.pulso(t - 4.86 - .016 * n, 4.0, .26), p.z), DUR)      # clique de carimbo

    # ------------------------------------------------ luz rasante no calendário + estúdio nas letras
    # a noite engole o mês: um véu preto entre as letras e a parede fecha até sobrar só o metal
    mv, nv, sv = M.novo("veu")
    fecha = nv.no("ShaderNodeValue").outputs[0]
    mx = nv.no("ShaderNodeMixShader", {0: fecha})
    nv.t.links.new(nv.no("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
    nv.t.links.new(nv.no("ShaderNodeEmission", {"Color": (0, 0, 0), "Strength": 0.0}).outputs[0], mx.inputs[2])
    nv.t.links.new(mx.outputs[0], sv.inputs[0])
    mv.cycles.emission_sampling = "NONE"
    veu = c.plano("Veu da noite", (44, 26), (0, PAREDE - LADO / 2 - .02 + .9, 0), (math.radians(90), 0, 0), mv)
    veu.visible_glossy = veu.visible_diffuse = veu.visible_shadow = veu.visible_transmission = False
    A.anima(nv.t, fecha.path_from_id("default_value"), lambda t: A.suave(A.faixa(t, 3.25, 4.4)), DUR)
    A.visivel(veu, [(0, False), (3.25, True)])
    for o in c.colecao("Calendario").objects:
        A.visivel(o, [(0, True), (4.45, False)])

    L = luz.degrade(c, .85)
    L[1].data.energy *= .6
    luz.acende(c, L, lambda t: A.suave(A.faixa(t, 2.5, 3.5)))
    va = luz.varre(c, 4.95, 5.95, de=(-6, -4.4, 1.6), ate=(6, -4.4, -.8), forca=130)
    c.so_ilumina([*L, va], list(b.todas().values()), "Letras")
    luz.acende(c, P, lambda t: .35 + .65 * A.suave(A.faixa(t, 2.4, 3.3)))
    c.so_ilumina(list(P.values()), list(b.todas().values()), "Estudio")
    r1 = c.area("Rasante", (-6.5, -1.6, 5.0), (0, 1.2, -.4), (3.4, .7), 900, (1, .94, .86))
    r2 = c.area("Rasante fria", (7.5, -2.6, -3.6), (0, 1.2, 0), (2.4, 1.2), 230, (.62, .80, 1))
    # a fria acende os números; nos cubos ela vem bem mais de lado, para o reflexo cair fora do quadro e a face continuar preta
    r3 = c.area("Rasante dos cubos", (13.5, -.8, -4.6), (0, .7, 0), (2.4, 1.0), 150, (.62, .80, 1))
    dias = [o for o in c.colecao("Calendario").objects if o.name.startswith("dia_")]
    c.so_ilumina([r3], dias, "Cubos")
    c.so_ilumina([r2], [o for o in c.colecao("Calendario").objects if o not in dias] + list(b.todas().values()), "Numeros")
    luz.acende(c, [r1, r2, r3], lambda t: A.mix(1.0, .0, A.suave(A.faixa(t, 2.6, 3.7))) * (.25 + .75 * A.suave(A.faixa(t, 0, .22))))

    # ------------------------------------------------ câmera: tele oblíqua que se endireita junto com os giros
    c.camera(58, f=.35)
    kp = [(0, (-6.6, -2.5, -2.9)), (.80, (-6.1, -4.6, -2.0)), (1.55, (-4.4, -7.8, 2.3)), (2.30, (-1.3, -10.2, 1.2)), (2.93, (-.2, -10.7, .15)), (3.6, (-.25, -9.9, .05)), (4.45, (-.75, -9.65, .16)), (5.40, (.45, -9.35, -.05)), (6.65, (0, -9.1, 0))]
    ka = [(0, (-1.9, 1.2, .1)), (.80, (-1.2, 1.2, .2)), (1.55, (-.6, 1.2, .1)), (2.30, (-.2, .9, .05)), (2.93, (0, 0, 0)), (6.65, (0, 0, 0))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka), lambda t: A.trilha(t, [(0, 13), (1.55, -7), (2.93, 0)]),
                   foco=lambda t: tuple(Vector(A.spline(t, ka))) if t < 2.3 else (0, A.mix(.9, -.2, A.faixa(t, 2.3, 3.1)), 0),
                   lente=lambda t: A.trilha(t, [(0, 46), (1.55, 46), (3.4, 45), (6.65, 45)]), fstop=lambda t: A.trilha(t, [(0, .30), (2.4, .40), (3.4, .9)]), treme=.006)
    return c
