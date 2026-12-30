"""03 · INTERPROGRAMA LONGO — "O prisma"

Começa onde a contagem termina: dentro da parede de titânio, que agora se fecha num tambor.
Lá dentro é tudo preto. Três fitas de luz sobem em espiral pela parede, dando um bote a cada
acento da trilha, e só por onde passam as 1.700 pirâmides viram titânio colorido. A câmera sobe em
hélice, cruza a fenda em V rente a uma barra de cristal com o espectro aceso no núcleo e recua até
revelar a assinatura: tambor de alumínio escovado + VANGUARDA emergindo do vidro negro.
"""
import math

import numpy as np

from vg import anim as A
from vg import efeitos as E
from vg import geo, luz
from vg import materiais as M
from vg.bloco import texto
from vg.cena import Cena

DUR = 12.4
AUDIO = (5.60, 12.35)
STORY = [.5, 2.2, 3.7, 5.0, 6.0, 6.6, 7.6, 9.0, 11.2]
R, H, ESP = 5.0, 5.5, .30
A0, A1 = math.radians(14), math.radians(45)      # meia-abertura do V: base e topo
LB = math.radians(13)                              # largura angular de cada barra de cristal


def ang(z):
    return A0 + (A1 - A0) * min(1, max(0, z / H))


def pt(r, th, z):
    return (r * math.sin(th), -r * math.cos(th), z)


def tambor(c, mats, nt=168, nz=22):
    """Casca cilíndrica com a fenda em V (malha paramétrica, espessura real, frisos nas bordas)."""
    vs, fs, mi = [], [], []

    def grade(rf, zf, mat, inv=False, za=0.0, zb=H, n=nz):
        b = len(vs)
        for j in range(n + 1):
            z = za + (zb - za) * j / n
            a = ang(z)
            for i in range(nt + 1):
                th = a + (2 * math.pi - 2 * a) * i / nt
                vs.append(pt(rf, th, zf(z) if zf else z))
        for j in range(n):
            for i in range(nt):
                q = (b + j * (nt + 1) + i, b + j * (nt + 1) + i + 1, b + (j + 1) * (nt + 1) + i + 1, b + (j + 1) * (nt + 1) + i)
                fs.append(q[::-1] if inv else q)
                mi.append(mat)
    grade(R, None, 0)
    grade(R - ESP, None, 1, inv=True)
    for z, inv in ((0.0, True), (H, False)):        # aros
        b = len(vs)
        a = ang(z)
        for i in range(nt + 1):
            th = a + (2 * math.pi - 2 * a) * i / nt
            vs.extend([pt(R, th, z), pt(R - ESP, th, z)])
        for i in range(nt):
            q = (b + 2 * i, b + 2 * i + 2, b + 2 * i + 3, b + 2 * i + 1)
            fs.append(q[::-1] if inv else q)
            mi.append(2)
    for lado in (0, 1):                               # paredes da fenda
        b = len(vs)
        for j in range(nz + 1):
            z = H * j / nz
            th = ang(z) if lado == 0 else 2 * math.pi - ang(z)
            vs.extend([pt(R, th, z), pt(R - ESP, th, z)])
        for j in range(nz):
            q = (b + 2 * j, b + 2 * j + 1, b + 2 * j + 3, b + 2 * j + 2)
            fs.append(q if lado == 0 else q[::-1])
            mi.append(2)
    o = c.malha("Tambor", vs, fs, mats)
    o.data.polygons.foreach_set("material_index", mi)
    uv = o.data.uv_layers.new(name="UV")
    for l in o.data.loops:
        x, y, z = o.data.vertices[l.vertex_index].co
        uv.data[l.index].uv = (math.atan2(x, y) * R, z)
    return o


def barra(c, nome, lado, r0, r1, folga, mat, z0=0.0, z1=H, nz=40, chanfro=.05):
    vs, fs = [], []
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        a, b = ang(z) - LB + folga, ang(z) - folga
        for r, th in ((r0, a), (r0, b), (r1, b), (r1, a)):
            vs.append(pt(r, lado * th, z))
    for j in range(nz):
        for i in range(4):
            k = (i + 1) % 4
            q = (j * 4 + i, j * 4 + k, (j + 1) * 4 + k, (j + 1) * 4 + i)
            fs.append(q if lado > 0 else q[::-1])
    t = (3, 2, 1, 0)
    fs.append(t if lado > 0 else t[::-1])
    t = tuple(nz * 4 + i for i in range(4))
    fs.append(t if lado > 0 else t[::-1])
    o = c.malha(nome, vs, fs, mat)
    if chanfro:
        m = o.modifiers.new("Chanfro", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = chanfro, 3, "ANGLE", math.radians(40)
        m.harden_normals = True
    return o


def monta():
    c = Cena("03_longo", "Interprograma Longo", DUR)
    c.pos.update(bloom=.26, limiar=1.7, tam=.55, vinheta=.30, dispersao=.008)
    P = luz.estudio(c, dist=26, frente=.34, lateral=2.1, topo=0, amb=.085)
    teto = c.painel("Teto", (0, 0, 15), (0, 0, 0), (13, 13), 5.0, (1, .97, .94), modo="disco")
    c.forca_painel(teto, lambda t: 1 - .82 * A.suave(A.faixa(t, 5.6, 7.2)))
    raiz = c.vazio("LOGO")

    # ------------------------------------------------ tambor
    alu = M.aluminio("alu_escovado", rug=.25, aniso=.72, escova="u", riscos=.30)
    inter = M.metal("alu_interno", "aluminio", rug=.32, marcas=.05)
    aro = M.cromo("aro_polido", rug=.07)
    M.apaga(inter, "liso", tipo="OBJECT", rug=.5, spec=.0)          # a parede só vira metal quando as pirâmides recolhem
    tb = tambor(c, [alu, inter, aro])
    tb.parent = raiz
    tb["liso"] = 0.0
    A.anima(tb, '["liso"]', lambda t: A.suave(A.faixa(t, 6.35, 7.3)), DUR)

    # ------------------------------------------------ barras de cristal com o espectro no núcleo
    cristal = M.vidro("cristal", ior=1.52, abbe=22, dispersao=1.0, sombra=1.0)
    m, nt, out = M.novo("nucleo_espectro")
    z = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    cor = nt.rampa(nt.faixa(z, H, 0, 0, 1), [(p, q) for p, q in M.ESPECTRO], "EASE")
    fo = nt.conta("MULTIPLY", 1.0, 9.0)
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": fo})
    nt.t.links.new(e.outputs[0], out.inputs[0])
    esp = nt.t.nodes[[n.name for n in nt.t.nodes if n.type == "MATH"][-1]].inputs[1]
    A.anima(nt.t, esp.path_from_id("default_value"),
            lambda t: .4 + .75 * A.suave(A.faixa(t, 4.4, 6.1)) + .15 * A.suave(A.faixa(t, 6.8, 8.0))
            + 1.1 * A.queda(t - 8.24, .35) * (t >= 8.24) + .9 * A.queda(t - 11.14, .4) * (t >= 11.14), DUR)
    for s in (-1, 1):
        barra(c, f"Cristal {s}", s, R + .05, R - .85, .004, cristal).parent = raiz
        n = barra(c, f"Nucleo {s}", s, R - .42, R - .72, .035, m, .06, H - .06, chanfro=0)
        n.parent = raiz
    anel = c.malha("Anel magenta", [pt(r, 2 * math.pi * i / 128, -.03) for r in (R - .05, R - ESP + .05) for i in range(128)],
                   [(i, (i + 1) % 128, 128 + (i + 1) % 128, 128 + i) for i in range(128)], M.emissor("anel_magenta", (1, .02, .35), 5))
    anel.parent = raiz

    # ------------------------------------------------ pirâmides internas (mesma família da contagem)
    nc, nl = 100, 18
    d = 2 * math.pi * (R - ESP) / nc
    pos, th_, zz = [], [], []
    for j in range(nl):
        z_ = (j + .5) * H / nl
        for i in range(nc):
            th = 2 * math.pi * (i + .5) / nc
            if ang(z_) + .03 < th < 2 * math.pi - ang(z_) - .03:
                pos.append(pt(R - ESP - .004, th, z_)); th_.append(th); zz.append(z_ / H)
    pts = geo.nuvem_pontos(c, "Piramides", pos, dict(th=th_, zz=zz, rnd=np.random.default_rng(3).random(len(pos))))
    pts.parent = raiz
    filme = lambda nt: nt.atrib("filme", "INSTANCER").outputs["Fac"]
    ti = M.metal("titanio_interno", "cromo", rug=.16, marcas=.08, filme=filme, filme_ior=2.36)
    M.apaga(ti, "aceso", cor=(.0010, .0010, .0012), rug=.40, spec=.012)
    w = d * .49
    h = H / nl * .49
    pir = geo.peca(c, "Piramide", [(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h), (0, -w * 1.15, 0)],
                   [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], ti, chanfro=.006, seg=2)
    g = geo.GN("GN Tambor")
    t, th, zz, rnd = g.tempo, g.atr("th"), g.atr("zz"), g.atr("rnd")
    n1, _ = g.ruido(g.posicao(), .32, 1.0, w=g.conta("MULTIPLY", t, .34))
    # a onda: o óxido engrossa conforme a câmera avança (magenta -> violeta -> azul -> verde -> ouro)
    base = g.faixa(t, 0, 5.6, 146, 246)
    onda = g.conta("MULTIPLY", g.conta("SINE", g.conta("SUBTRACT", g.conta("MULTIPLY", th, 2.0), g.conta("MULTIPLY", t, 1.9))), 16)
    fil = g.conta("ADD", g.conta("ADD", base, onda), g.conta("MULTIPLY", g.conta("SUBTRACT", n1, .5), 120))
    # recolhem quando a câmera sai: o interior vira metal liso, como na marca
    rec = g.degrau(g.conta("SUBTRACT", g.conta("SUBTRACT", t, 6.5), g.conta("MULTIPLY", zz, .5)), .9)
    pulsa = g.conta("ADD", 1.0, g.conta("MULTIPLY", g.conta("SINE", g.conta("SUBTRACT", g.conta("MULTIPLY", th, 5), g.conta("MULTIPLY", t, 6.28))), .28))
    # três fitas de luz em espiral correm pela parede; fora delas tudo é preto. Elas dão um bote a cada acento da trilha
    av = g.valor(0.0, "avanco")
    A.anima(g.t, av.node.outputs[0].path_from_id("default_value"), lambda t: .13 * t + sum(q * A.sai(A.faixa(t, h_ - .04, h_ + .55), 3) for h_, q in
            ((.19, .14), (.67, .16), (1.22, .10), (1.60, .10), (2.20, .18), (3.19, .18), (3.66, .14), (4.61, .20), (5.29, .20))), DUR)
    fase = g.conta("FRACT", g.conta("SUBTRACT", g.conta("ADD", g.conta("MULTIPLY", th, 3 / (2 * math.pi)), g.conta("MULTIPLY", zz, 1.05)), av))
    perto = g.conta("ADD", g.conta("MULTIPLY", g.conta("ABSOLUTE", g.conta("SUBTRACT", fase, .5)), 2.0), g.conta("MULTIPLY", g.conta("SUBTRACT", rnd, .5), .16))
    fita = g.faixa(perto, .30, .47, 1.0, 0.0, "SMOOTHSTEP")
    aceso = g.conta("MAXIMUM", fita, rec)
    esc_y = g.conta("MULTIPLY", g.conta("MULTIPLY", g.conta("SUBTRACT", 1.0, g.conta("MULTIPLY", rec, .985)), pulsa), g.conta("ADD", .40, g.conta("MULTIPLY", aceso, .85)))
    ge = g.guarda(g.guarda(g.ent, "aceso", aceso), "filme", g.mistura(rec, fil, 70.0, tipo="FLOAT"))
    inst = g.instancia(ge, g.objeto(pir), escala=g.xyz(1, esc_y, 1),
                       rot=g.rotor(g.xyz(0, 0, g.conta("ADD", th, math.pi))))
    g.fim(inst, pts)

    # ------------------------------------------------ luz que corre dentro do tambor
    corre = c.area("Corre", (0, 0, 3), (0, -1, 3), (1.4, 3.5), 420, (1, .98, .95))
    A.anima(corre, "location", lambda t: (1.6 * math.cos(1.1 * t + 2), 1.6 * math.sin(1.1 * t + 2), 3 + math.sin(t)), DUR)
    A.anima(corre, "rotation_euler", lambda t: (math.radians(90), 0, 1.1 * t + 2 - math.pi / 2), DUR)
    A.anima(corre.data, "energy", lambda t: (300 - 190 * A.suave(A.faixa(t, 3.8, 5.0))) * (1 - A.suave(A.faixa(t, 6.2, 7.2))) * (.25 + .75 * A.faixa(t, 0, .5)), DUR)

    # ------------------------------------------------ VANGUARDA + piso
    E.piso(c, -2.42, rug=.09, tam=34)
    face = M.aluminio("face", rug=.24, aniso=.6, escova="x", riscos=.25)
    L = texto(c, "VANGUARDA", [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.18, aniso=0, escova=None)],
              h=1.46, prof=.45, chanfro=.03, esp=.035)
    larg = max(o.location.x + o["larg"] / 2 for o in L) - min(o.location.x - o["larg"] / 2 for o in L)
    k = 2 * R / larg
    bate = [8.24, 8.32, 8.40, 8.48, 8.56, 8.66, 8.75, 8.88, 9.01]
    for i, o in enumerate(L):
        o.scale = (k, k, k)
        x = o.location.x * k
        t0 = bate[i]
        A.anima(o, "location", lambda t, x=x, t0=t0: (x, -R + .2, -1.42 - 2.2 * (1 - A.sai(A.faixa(t, t0 - .30, t0 + .30), 4)) + .05 * A.pulso(t - t0 - .1, 3, .3)), DUR)
        A.anima(o, "rotation_euler", lambda t, t0=t0: (math.radians(-68) * (1 - A.sai(A.faixa(t, t0 - .25, t0 + .5), 4)), 0, 0), DUR)
        A.visivel(o, [(0, False), (t0 - .35, True)])
    dg = luz.degrade(c, .48, centro=(0, -R - .5, 1.6), esc=2.4)
    dt = luz.degrade(c, 1.9, centro=(0, -R - .5, -1.2), esc=2.4)           # só para a palavra
    luz.acende(c, [*dg, *dt], lambda t: A.suave(A.faixa(t, 6.6, 8.2)))
    c.so_ilumina(dt, L, "Palavra")
    luz.acende(c, P, lambda t: .15 + .85 * A.suave(A.faixa(t, 6.4, 7.8)))
    luz.varre(c, 8.9, 10.4, de=(-11, -13, -.8), ate=(11, -13, -1.6), forca=1500, tam=(.8, 6))
    for i, a in enumerate((-34, -14, 8, 27)):          # raios rasantes sob a palavra
        cone = E.cone_luz(c, f"Raio {i}", (a * .05, -R + 1.0, -2.2), (a * .30, -R - 9, -2.35 + abs(a) * .012), .05, 1.25, (.85, .92, 1), 1.0)
        E.forca_mat(c, cone, lambda t, i=i: .09 * A.suave(A.faixa(t, 9.6 + i * .08, 10.1)) * (1 - A.suave(A.faixa(t, 10.5, 11.3))))
    A.anima(raiz, "rotation_euler", lambda t: (0, 0, math.radians(26) * (1 - A.sai(A.faixa(t, 6.3, 8.35), 3))), DUR)

    # o piso não vê o estúdio: reflete só o logotipo, o resto é preto
    c.so_ilumina(list(P.values()) + dg, [o for o in c.sc.objects if o.type == "MESH" and o.name != "Piso" and not o.name.startswith("Raio")], "Tudo menos o piso")

    # ------------------------------------------------ câmera
    c.camera(22, f=.20)
    # dentro: (raio, ângulo, altura) em hélice; depois atravessa a fenda
    PC = [(0.0, (3.3, 205, 1.0)), (1.2, (3.0, 188, 1.5)), (2.4, (2.6, 160, 2.5)), (3.6, (2.4, 122, 3.6)), (4.6, (2.2, 88, 3.5)), (5.3, (1.7, 50, 3.3))]
    OL = [(0.0, (4.9, 238, 1.8)), (1.2, (4.9, 236, 2.0)), (2.4, (4.9, 222, 2.7)), (3.6, (4.9, 196, 3.2)), (4.6, (4.9, 140, 3.1)), (5.3, (4.6, 62, 3.0))]
    cil = lambda p: np.array(pt(p[0], math.radians(p[1]), p[2]))
    kp = [(t, cil(p)) for t, p in PC] + [(5.85, np.array((1.70, -3.05, 3.35))), (6.10, np.array((2.02, -4.30, 3.33))), (6.38, np.array((1.90, -6.3, 3.22))), (6.90, np.array((0, -11.8, 2.6))),
                                         (7.6, np.array((-1.4, -18.5, 1.9))), (8.6, np.array((-.3, -24.2, 1.45))), (12.4, np.array((0, -22.8, 1.20)))]
    ka = [(t, cil(p)) for t, p in OL] + [(5.85, np.array((3.70, -2.80, 3.05))), (6.10, np.array((3.52, -2.85, 3.0))), (6.38, np.array((2.9, -2.7, 2.9))),
                                         (6.95, np.array((.3, 0, 2.3))), (7.6, np.array((0, 0, 1.75))), (8.6, np.array((0, 0, 1.12))), (12.4, np.array((0, 0, 1.08)))]
    # ao cruzar a fenda a câmera vira sem tirar o olho do cristal da direita, que passa a dois palmos da lente
    pos = lambda t: A.spline(t, kp)
    alvo = lambda t: A.spline(t, ka)
    rol = lambda t: A.trilha(t, [(0, -14), (2.4, 6), (4.6, 12), (5.9, -8), (7.4, 0)])
    lente = lambda t: A.trilha(t, [(0, 20), (5.6, 20), (6.6, 24), (8.6, 42), (12.4, 42)])

    def foco(t):
        if t < 6.0:
            return A.spline(t, ka)
        return A.mix((3.2, -3.0, 2.9), (0, -R, 1.0), A.suave(A.faixa(t, 6.4, 7.4)))
    c.anima_camera(pos, alvo, rol, foco=foco, lente=lente, fstop=lambda t: A.trilha(t, [(0, .16), (6.2, .14), (8, .6), (12.4, .6)]))
    return c
