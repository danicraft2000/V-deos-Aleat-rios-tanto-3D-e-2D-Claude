"""17 · VANGUARDA MOTOR — "Pistões de letra"

Um motor impossível e mecanicamente correto: cada letra é o próprio pistão, com canaletas e anéis
que correm pelo contorno, subindo e descendo em camisas de vidro presas a três virabrequins
(biela-manivela calculada, ordem de ignição 1-3-4-2 na colcheia da trilha, 120 BPM). A câmera
nasce no virabrequim e sobe até a cabeça dos pistões. A explosão final azula o titânio do R, como
em um escapamento de verdade, e dispara MOTO no meio do fogo.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import efeitos as E
from vg import formas as F
from vg import luz, tipos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 10.0
AUDIO = (142.48, 10.01)
STORY = [.45, 1.2, 1.95, 2.7, 3.45, 4.45, 5.5, 6.75, 9.0]
R_, L_ = .35, 1.35                       # raio da manivela e comprimento da biela
YC = 1.65                                # eixo do virabrequim
TOPO = -1.30                             # cabeçote (junta de cobre)
T0 = .43                                 # primeira ignição
FASE = {"G": 0, "R": 0, "U": math.pi, "A2": math.pi, "V": 0, "A": math.pi, "N": 0, "D": math.pi, "A3": 0}
IGN = [(.43, "G"), (.68, "A2"), (.93, "R"), (1.18, "U"), (1.43, "G"), (1.68, "A2"), (1.92, "R"), (2.18, "U"), (2.43, "G"), (2.43, "V"), (2.68, "A2"), (2.83, "D"), (2.93, "R"), (2.93, "N"), (3.18, "U"), (3.18, "A"),
       (3.43, "G"), (3.43, "A3"), (3.68, "A2"), (3.68, "D"), (3.92, "R"), (3.92, "V"), (4.17, "U"), (4.17, "A"), (4.42, "G"), (4.42, "N"), (4.67, "A2"), (4.67, "D")]
EXPLODE = 5.42


def camisa(c, nome, ch, y0, y1, folga, mats, col):
    """Tubo de vidro com a seção da letra + junta de cobre no topo."""
    cs = tipos.contornos(tipos.ESPECIAIS.get(ch, ch), "Bold", 7.0)
    tudo = np.vstack([q["p"] for q in cs])
    c0 = (tudo.min(0) + tudo.max(0)) / 2
    vs, fs, s = [], [], 0
    jun = []
    for q in cs:
        a = tipos._desloca(q["p"], -folga)[0] - c0
        n = len(a)
        vs += [(p[0], y0, p[1]) for p in a] + [(p[0], y1, p[1]) for p in a]
        fs += [(s + i, s + n + i, s + n + (i + 1) % n, s + (i + 1) % n) for i in range(n)]
        s += 2 * n
        b = tipos._desloca(q["p"], -folga - .034)[0] - c0
        jun.append((a, b) if not q["furo"] else (b, a))
    o = c.malha(nome, vs, fs, mats[0], suave=True, col=col)
    o.data.set_sharp_from_angle(angle=math.radians(30))
    ps = []
    for j, (a, b) in enumerate(jun):
        ps.append(F.prisma(c, f"{nome} junta{j}", [b, a], y0 - .035, y0 + .012, [mats[1], mats[1]], .006, 2, col))
        ps[-1].parent = o
    return o


def biela(c, mat):
    def arco(cx, r, a0, a1, n=26):
        return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    fora = np.array(arco(0, .205, 32, 328) + arco(L_, .125, -142, 142))
    f1, f2 = F.circulo(.118, 36), F.circulo(.066, 28, (L_, 0))
    al = np.array(arco(.40, .036, 90, 270, 8) + arco(L_ - .27, .026, -90, 90, 8))
    o = F.prisma(c, "biela", [fora, f1, f2, al], -.075, .075, [mat, mat], .012, 2, "Motor")
    o.data.transform(Matrix.Rotation(math.radians(-90), 4, "Z"))
    return o


def monta():
    c = Cena("17_motor", "Vanguarda Motor", DUR)
    c.pos.update(bloom=.22, limiar=1.7, tam=.60, vinheta=.32, dispersao=.008)
    P = luz.estudio(c, frente=.30, lateral=8, topo=6, amb=.30, cor_e=(1, .84, .66), cor_d=(.55, .74, 1))
    face = M.aluminio("coroa", rug=.24, aniso=.55, escova="x", riscos=.28)
    lado = M.metal("saia", "aluminio", rug=.24, escova="u", riscos=.5, marcas=.10)
    anel = M.metal("anel_de_ferro", "cromo", rug=.30, marcas=.15)
    mats = [face, M.cromo("bisel", rug=.06), lado]
    prof = .95
    # titânio que azula com o calor: a espessura do óxido é a temperatura
    calor = {}

    def tit(nome, rug):
        m = M.metal(nome, "titanio", rug=rug, escova="x", riscos=.18, filme=110.0, filme_ior=2.45, marcas=.04)
        nt = M.NT(m.node_tree)
        v = nt.no("ShaderNodeValue")
        n = nt.no("ShaderNodeTexNoise", {"Vector": nt.no("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.4, "Detail": 3}).outputs[0]
        nt.poe(M.bsdf(m), "Thin Film Thickness", nt.conta("ADD", v.outputs[0], nt.conta("MULTIPLY", nt.conta("SUBTRACT", n, .5), 16.0)))
        calor[nome] = (nt.t, v.outputs[0].path_from_id("default_value"), v)
        return m
    azul = [tit("titanio_face", .20), tit("titanio_quina", .08), tit("titanio_lado", .22)]
    # MOTO sai incandescente do fogo e esfria até o azul de chama de maçarico
    nome_m = [M.anodizado("moto_" + q, cor, rug=rg, escova="x", filme_metal=.93) for q, cor, rg in (("face", (.010, .13, 1.0), .22), ("quina", (.16, .46, 1.0), .08), ("lado", (.004, .040, .40), .24))]
    for m in nome_m:
        p = M.bsdf(m)
        p.inputs["Emission Color"].default_value = (1, .20, .012, 1)
        m.cycles.emission_sampling = "NONE"
        A.anima(m.node_tree, p.inputs["Emission Strength"].path_from_id("default_value"), lambda t: 3.0 * A.queda(t - 6.62, .30) if t >= 6.62 else 3.0, DUR)
    b = Bloco(c, "motor", mats, prof=prof, borda="pistao", chanfro=.022, mats_semente=mats, mats_nome=nome_m, prof_nome=.26, avanco=.30 + prof / 2 - .20, borda_nome="classico")
    luz.desalinha(b, 1.2, 17)
    for k, o in b.o.items():
        if k == "R":
            M.troca(o, azul)
        o.data.materials.append(anel)
        for p in o.data.polygons:
            y = p.center.y + prof / 2
            if p.material_index == 2 and any(a - .002 < y < a + .048 for a in (.11, .20, .29)):
                p.material_index = 3

    # ------------------------------------------------ cinemática
    giro_tot = lambda t: 4 * math.pi * (t - T0) if t < 4.9 else 4 * math.pi * (4.9 - T0) + 4 * math.pi * .55 * A.sai(A.faixa(t, 4.9, 6.3), 2.2)
    pino = lambda t, k: YC - (R_ * math.cos(giro_tot(t) + FASE[k]) + math.sqrt(L_ ** 2 - (R_ * math.sin(giro_tot(t) + FASE[k])) ** 2))
    y_let = lambda t, k: pino(t, k) - .30
    volta = lambda t: A.suave(A.faixa(t, 4.75, 5.35))
    recua = lambda t: 5.5 * A.entra(A.faixa(t, 4.85, 5.9), 2)
    aco = M.metal("aco_forjado", "niquel", rug=.34, escova="u", riscos=.5, marcas=.18)
    mancal = M.cromo("munhao_retificado", rug=.10)
    al = M.metal("biela_aluminio", "aluminio", rug=.30, escova="x", riscos=.4, marcas=.10)
    bi = biela(c, al)
    for linha, ks in (("VAN", ("V", "A", "N")), ("GUAR", ("G", "U", "A2", "R")), ("DA", ("D", "A3"))):
        z0 = b.base[ks[0]].z
        ex = c.vazio("Virabrequim " + linha, (0, YC, z0))
        A.anima(ex, "rotation_euler", lambda t: (giro_tot(t), 0, 0), DUR)
        A.anima(ex, "location", lambda t, z0=z0: (0, YC + recua(t), z0), DUR)
        xs = [b.base[k].x for k in ks]
        lim_ = [xs[0] - .75] + xs + [xs[-1] + .75]
        for i in range(len(lim_) - 1):                       # munhões entre as manivelas
            a_, b_ = lim_[i] + (.165 if i else 0), lim_[i + 1] - (.165 if i < len(lim_) - 2 else 0)
            q = F.torno(c, f"munhao {linha}{i}", [(0, a_), (.125, a_), (.125, b_), (0, b_)], 40, mancal, "X", "Motor", chanfro=.012)
            q.parent = ex
        for k, x in zip(ks, xs):
            fi = FASE[k]
            G_ = Matrix.Rotation(fi, 4, "X")
            pm = F.torno(c, "moente " + k, [(0, x - .135), (.105, x - .135), (.105, x + .135), (0, x + .135)], 36, mancal, "X", "Motor")
            pm.data.transform(G_ @ Matrix.Translation((0, -R_, 0)))
            pm.parent = ex
            contra = [(.43 * math.cos(math.radians(a)), .43 * math.sin(math.radians(a))) for a in np.linspace(118, 242, 22)]
            ponta = [(R_ + .175 * math.cos(math.radians(a)), .175 * math.sin(math.radians(a))) for a in np.linspace(-92, 92, 18)]
            for sg in (-1, 1):
                w = F.prisma(c, f"contrapeso {k}{sg}", [np.array(contra + ponta)], -.040, .040, [aco, aco], .014, 2, "Motor")
                w.data.transform(G_ @ Matrix.Translation((x + sg * .122, 0, 0)) @ Matrix.Rotation(math.radians(-90), 4, "Z"))
                w.parent = ex
            # biela
            o = bi.copy()
            o.name = "biela " + k
            c.colecao("Motor").objects.link(o)
            th = lambda t, fi=fi: giro_tot(t) + fi
            A.anima(o, "location", lambda t, x=x, z0=z0, th=th: (x, YC - R_ * math.cos(th(t)) + recua(t), z0 - R_ * math.sin(th(t))), DUR, sub=2)
            A.anima(o, "rotation_euler", lambda t, th=th: (-math.asin(R_ * math.sin(th(t)) / L_), 0, 0), DUR, sub=2)
            A.visivel(o, [(0, True), (6.2, False)])
        for q in ex.children:
            A.visivel(q, [(0, True), (6.2, False)])
    bi.hide_render = True
    bi.hide_viewport = True

    # ------------------------------------------------ pistões-letra, camisas e chamas
    vd, nt, out = M.novo("vidro_da_camisa")
    fr = nt.no("ShaderNodeFresnel", {"IOR": 1.46}).outputs[0]
    mx = nt.no("ShaderNodeMixShader", {0: nt.conta("ADD", nt.conta("MULTIPLY", fr, .85), .02)})
    nt.t.links.new(nt.no("ShaderNodeBsdfTransparent", {"Color": (.90, .96, 1)}).outputs[0], mx.inputs[1])
    nt.t.links.new(nt.no("ShaderNodeBsdfGlossy", {"Color": (.9, .97, 1), "Roughness": .02}).outputs[0], mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    cobre = M.metal("junta_de_cobre", "cobre", rug=.22, marcas=.12)
    ch = dict(V="V", A="A", N="N", G="G", U="U", A2="A", R="R", D="D", A3="A")
    mf, ntf, outf = M.novo("combustao")
    en = ntf.atrib("chama", "OBJECT").outputs["Fac"]
    P3 = ntf.no("ShaderNodeNewGeometry").outputs["Position"]
    tw = ntf.no("ShaderNodeValue")
    A.anima(ntf.t, tw.outputs[0].path_from_id("default_value"), lambda t: t * 5.0, DUR)
    n = ntf.no("ShaderNodeTexNoise", {"Vector": P3, "W": tw.outputs[0], "Scale": 3.4, "Detail": 5, "Distortion": .8}, noise_dimensions="4D").outputs[0]
    f = ntf.conta("MULTIPLY", ntf.faixa(ntf.conta("ADD", n, ntf.conta("MULTIPLY", en, .42)), .48, .95, 0, 1), ntf.conta("MINIMUM", ntf.conta("MULTIPLY", en, 2.2), 1.0))
    ef = ntf.no("ShaderNodeEmission", {"Color": ntf.rampa(f, [(0, (.10, .01, .30)), (.25, (.9, .07, .003)), (.6, (1, .27, .012)), (1, (1, .60, .16))]), "Strength": ntf.conta("MULTIPLY", f, 2.1)})
    ad = ntf.no("ShaderNodeAddShader")
    ntf.t.links.new(ef.outputs[0], ad.inputs[0]); ntf.t.links.new(ntf.no("ShaderNodeBsdfTransparent").outputs[0], ad.inputs[1]); ntf.t.links.new(ad.outputs[0], outf.inputs[0])
    mf.cycles.emission_sampling = "NONE"
    sobe = lambda t: 11.0 * A.entra(A.faixa(t, 4.55, 5.40), 2.2)          # o cabeçote sai voando em direção à câmera
    for k, o in b.o.items():
        bs = b.base[k].copy()
        fogos = [t for t, q in IGN if q == k]

        def y(t, k=k, bs=bs):
            return A.mix(y_let(t, k), 0.0, volta(t)) + (.30 * A.pulso(t - EXPLODE, 2.6, .22) if k == "R" and t > EXPLODE else .10 * A.pulso(t - EXPLODE - .03, 3.4, .25) if t > EXPLODE else 0)
        A.anima(o, "location", lambda t, y=y, bs=bs: (bs.x, y(t), bs.z), DUR, sub=2)
        dx, dz = o["dx"], o["dz"]
        A.anima(o, "rotation_euler", lambda t, dx=dx, dz=dz: (dx * volta(t), 0, dz * volta(t)), DUR)
        cm = camisa(c, "camisa " + k, ch[k], TOPO, .62, .022, (vd, cobre), "Motor")
        A.anima(cm, "location", lambda t, bs=bs: (bs.x, -sobe(t), bs.z), DUR)
        for q in (cm, *cm.children):
            A.visivel(q, [(0, True), (5.35, False)])
        if fogos:
            g = tipos.letra(ch[k], "chama " + k, [mf] * 3, c.colecao("Motor"), prof=1.0, borda="faca", b=.004, engorda=.012, passo=9)
            tipos.centraliza(g, "xz")
            g.location = (0, 0, 0)
            cresce = lambda t, k=k: max(.02, y_let(t, k) - prof / 2 - TOPO)
            A.anima(g, "location", lambda t, bs=bs: (bs.x, TOPO, bs.z), DUR)
            A.anima(g, "scale", lambda t, cresce=cresce: (1, cresce(t), 1), DUR, sub=2)
            e = lambda t, fogos=fogos: sum(A.queda(t - h + .02, .085) for h in fogos if t >= h - .02)
            g["chama"] = 0.0
            A.anima(g, '["chama"]', e, DUR)
            g.visible_shadow = False
            ks = [(0, False)]
            for h in sorted(set(fogos)):
                ks += [(max(.001, h - .03), True), (h + .42, False)]
            A.visivel(g, ks)
            l = c.ponto("Ignição " + k, (bs.x, -.95, bs.z), 60, (1, .42, .12), .16)
            A.anima(l.data, "energy", lambda t, e=e: 34 * e(t), DUR)

    # ------------------------------------------------ explosão no R: faíscas, choque térmico e MOTO
    Rw = b.mundo("R")
    E.faiscas(c, "Faiscas R", EXPLODE, (Rw.x, -.6, Rw.z), n=420, vel=9.5, abre=1.5, direcao=(-.2, -1, .55), vida=.95, tam=.0075, semente=3, area=(.35, .1, .35))
    E.faiscas(c, "Faiscas MOTO", 6.62, (Rw.x - .3, -.7, Rw.z), n=300, vel=8.0, abre=.8, direcao=(-1, -.5, .35), vida=.85, tam=.007, semente=5, area=(.2, .1, .3))
    esfria = lambda t, a: 112 + a * A.sai(A.faixa(t, EXPLODE, EXPLODE + 1.0), 2)       # ouro -> magenta -> azul
    for nome in ("titanio_face", "titanio_quina", "titanio_lado"):
        A.anima(calor[nome][0], calor[nome][1], lambda t: 0.0 if t < EXPLODE else esfria(t, 51), DUR, interp="LINEAR")
    for i, k in enumerate(("m", "o", "t", "o2")):
        o, bs = b.nome[k], b.base["n_" + k].copy()
        t1 = 6.62 + .05 * (3 - i)
        x0 = Rw.x + .1
        A.anima(o, "location", lambda t, bs=bs, t1=t1, x0=x0: (bs.x + (x0 - bs.x) * (1 - A.mola(t - t1 + .12, 2.3, .55)), bs.y, bs.z), DUR, sub=2)
        A.anima(o, "scale", lambda t, t1=t1: (max(.001, A.lim(A.faixa(t, t1 - .12, t1 + .08))),) * 3, DUR)
        A.visivel(o, [(0, False), (t1 - .12, True)])
    bo = lambda t: 1.35 * A.queda(t - EXPLODE, .30) * (t >= EXPLODE)
    fg = lambda t: (1.45 * A.queda(t - 6.62, .55) + .80 * A.suave(A.faixa(t, 6.6, 7.0)) * (1 - .30 * A.faixa(t, 7.6, 10.0))) * (t >= 6.6)
    cx, cz = (b.mundo("n_m").x + Rw.x) / 2, b.mundo("n_o").z
    frente = -prof / 2 - .03
    fb = lambda t: (1.5 * A.queda(t - 6.62, .6) + 1.12 * A.suave(A.faixa(t, 6.6, 7.0))) * (t >= 6.6)
    fp = lambda t: 1.45 * A.queda(t - 6.62, .28) * (t >= 6.6)          # à frente de MOTO só no estouro; depois a chama lambe por trás e o metal fica limpo
    for i, (yy, w, h, fo, s) in enumerate(((frente - .02, 6.2, 3.8, .80, 1.0), (frente - .12, 6.2, 3.8, .55, 4.3), (.75, 7.4, 5.2, 1.9, 7.7), (1.4, 8.4, 6.0, 1.7, 11.2))):
        E.fogo(c, f"Fogo {i}", (cx, yy, cz + .25), (w, h), (fg, fp, fb, fb)[i], semente=s, escala=1.15 - .12 * i, larg=1.95 + .22 * i, alt=.38 + .17 * i, forca=fo, centro=(0, -.22))
        A.visivel(c.sc.objects[f"Fogo {i}"], [(0, False), (6.6, True)])
    for i, yy in enumerate((frente - .06, .7)):
        E.fogo(c, f"Bola de fogo {i}", (Rw.x, yy, Rw.z + .2), (4.4, 4.4), bo, semente=20 + i * 5, escala=1.3, larg=.95, alt=.80, forca=2.6)
        A.visivel(c.sc.objects[f"Bola de fogo {i}"], [(0, False), (EXPLODE, True), (EXPLODE + 1.1, False)])
    lf = c.area("Luz do fogo", (cx, -1.9, cz - .1), (cx, 0, cz), (3.2, .8), 170, (1, .34, .06))
    r = A.Ruido(9)
    trem = lambda t: 1 + .22 * r(t * 11) + .12 * r(t * 23, 1)
    A.anima(lf.data, "energy", lambda t: 13 * fg(t) * trem(t) + 260 * bo(t), DUR)
    c.so_ilumina([lf], list(b.o.values()), "Metal do fogo")
    lt = c.area("Fogo por tras", (cx, 1.8, cz + .3), (cx, 0, cz + .2), (4.0, 1.4), 300, (1, .30, .05))
    A.anima(lt.data, "energy", lambda t: 260 * fg(t) * trem(t), DUR)

    # ------------------------------------------------ luz de oficina
    L = luz.degrade(c, 1.0, cores=((1, .95, .88), (.70, .85, 1), (1, 1, 1)))
    L[1].data.energy *= .7
    luz.acende(c, L, lambda t: .25 + .75 * A.suave(A.faixa(t, 4.6, 6.0)))
    c.so_ilumina(L, list(b.o.values()) + list(b.nome.values()), "Letras")
    o1 = c.area("Oficina", (-4.6, 1.2, -4.2), (0, .8, 0), (1.0, 3.6), 520, (1, .93, .84))
    o2 = c.area("Oficina fria", (4.5, 2.6, -3.0), (0, 1.0, 0), (1.0, 3.0), 360, (.55, .75, 1))
    luz.acende(c, [o1, o2], lambda t: 1 - A.suave(A.faixa(t, 4.2, 5.4)))

    # ------------------------------------------------ câmera: do cárter ao cabeçote, girando sobre o próprio eixo
    c.camera(35, f=.4)
    G, U = b.mundo("G"), b.mundo("U")
    kp = [(0, (G.x - 1.10, 2.75, -2.2)), (.93, (G.x - .55, 1.85, -2.7)), (1.92, (G.x + .10, .10, -3.2)), (2.68, (G.x + .9, -2.0, -3.4)), (3.43, (.5, -4.8, -2.9)), (4.42, (.9, -7.0, -1.5)), (5.42, (.5, -9.3, -.5)), (6.62, (0, -10.2, 0)), (10.0, (0, -9.6, 0))]
    ka = [(0, (G.x + .10, 1.75, .1)), (.93, (U.x - .5, 1.15, 0)), (1.92, (U.x - .4, .05, 0)), (2.68, (U.x + .1, -.45, 0)), (3.43, (.1, -.3, .1)), (4.42, (0, -.2, 0)), (10.0, (0, 0, 0))]
    pos, alvo = (lambda t: Vector(A.spline(t, kp))), (lambda t: Vector(A.spline(t, ka)))

    def cima(t):                                             # inclinação pura: olhando para +z o "alto" é -y; de frente é +z
        d = alvo(t) - pos(t)
        return (0, -d.z, d.y)
    batidas = [(t, .5) for t, _ in IGN if t > 2.4] + [(EXPLODE, 2.4), (6.62, 1.8)]
    c.anima_camera(lambda t: pos(t) + Vector(E.treme(t, batidas, .022)), alvo, lambda t: A.trilha(t, [(0, -16), (1.92, 9), (3.43, -10), (5.42, 3), (6.62, 0)]),
                   foco=lambda t: tuple(alvo(t)) if t < 5 else (0, -.5, 0), lente=lambda t: A.trilha(t, [(0, 32), (2.68, 30), (5.42, 42), (6.62, 45), (10, 45)]),
                   fstop=lambda t: A.trilha(t, [(0, .55), (3.4, .8), (5.4, 1.2)]), cima=cima)
    return c
