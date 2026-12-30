"""20 · VIOLA TURBINADA — "A boca da viola é uma turbina"

Uma viola caipira de dez cordas em laca preta de piano e, no lugar da boca, um turbofan de titânio.
A câmera corre rente às cordas, do cravelhame ao tampo, atrás de cada pulso de som (as marcas de
madrepérola do braço soletram V-A-N-G-U-A-R-D-A), e mergulha na turbina. Ela acelera, engole as dez
cordas de uma vez e cospe as letras de VIOLA, que pousam em volta dela: o O é o anel do motor. A viola
dá um tunô, deixando ondas de som no ar, e TURBINADA entra deslizando pela lateral, curva por curva.
Nas nove últimas batidas as marcas do braço giram uma a uma e soletram VANGUARDA outra vez, agora no
sentido de quem lê a assinatura. O fundo psicodélico de 2004 continua lá, mas agora só existe refletido no espelho preto da laca.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import efeitos as E
from vg import formas as F
from vg import geo, luz, tipos, tubos
from vg import materiais as M
from vg.cena import Cena

DUR = 7.0333
AUDIO = (169.74, 7.07)
OBTURADOR = .34                                          # as marcas do braço precisam ser lidas de passagem
STORY = [.30, 1.10, 1.80, 2.45, 2.95, 3.50, 4.35, 5.05, 6.6]
XB, RB, D = .30, .47, .94                               # centro e raio da boca, altura da lateral
NUT, CAV = 6.30, -1.45                                   # pestana e cavalete: a escala da viola
SUGA, POUSO, FIM = 2.80, 3.77, 5.48
SOLETRA = [5.61, 5.75, 5.90, 6.16, 6.29, 6.39, 6.54, 6.63, 6.72]     # nove batidas finais, nove letras
CORES = [(.10, 1, .28), (.95, .05, .62), (.05, .55, 1), (1, .42, .03), (.50, .10, 1)]


def contorno(n=16):
    """Caixa vista de cima: x = comprimento (braço em +x), y = largura."""
    meia = [(-2.30, 0), (-2.24, .52), (-2.04, 1.02), (-1.68, 1.40), (-1.22, 1.58), (-.74, 1.54), (-.26, 1.33), (.18, 1.10), (.54, 1.01), (.94, 1.07), (1.38, 1.21), (1.78, 1.17),
            (2.08, .95), (2.26, .58), (2.32, 0)]
    P = np.array(meia + [(x, -y) for x, y in meia[-2:0:-1]], float)
    k = len(P)
    out = []
    for i in range(k):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % k], P[(i + 2) % k]
        for u in np.arange(n) / n:
            out.append(.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u**3))
    return np.array(out)


class Trilho:
    """Caminho por comprimento de arco: ponto e ângulo da tangente."""
    def __init__(self, P):
        self.P = np.asarray(P, float)
        L = np.linalg.norm(np.diff(self.P, axis=0), axis=1)
        self.s = np.r_[0, np.cumsum(L)]

    def __call__(self, s, e=.10):
        q = lambda v: np.array([np.interp(v, self.s, self.P[:, k]) for k in (0, 1)])
        a, b = q(s - e), q(s + e)
        return q(s), math.atan2(b[1] - a[1], b[0] - a[0])


def deita(o):
    """Peça feita no plano (x,z) passa a olhar para cima."""
    o.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    return o


def pas(c, n, r0, r1, mat):
    """Rotor: pás torcidas em cimitarra, com espessura."""
    nr, nc, vs, fs = 9, 6, [], []
    for b in range(n):
        f0, base = 2 * math.pi * b / n, len(vs)
        for lado in (1, -1):
            for i in range(nr):
                q = i / (nr - 1)
                r = r0 + (r1 - r0) * q
                be = math.radians(30 + 33 * q)
                corda = .115 + .085 * math.sin(math.pi * min(1, q * .8 + .15))
                varre = .055 * math.sin(math.pi * q) - .03 * q
                for j in range(nc):
                    u = j / (nc - 1) - .5
                    t = u * corda * math.sin(be) + varre
                    a = -u * corda * math.cos(be) + .018 * (1 - 4 * u * u) + lado * .0045 * (1 - 4 * u * u + .15)
                    f = f0 + t / r
                    vs.append((r * math.cos(f), r * math.sin(f), a))
        m = nr * nc
        for i in range(nr - 1):
            for j in range(nc - 1):
                q = base + i * nc + j
                fs.append((q, q + 1, q + nc + 1, q + nc))
                fs.append((q + m, q + m + nc, q + m + nc + 1, q + m + 1))
        borda = [base + j for j in range(nc)] + [base + i * nc + nc - 1 for i in range(1, nr)] + [base + (nr - 1) * nc + j for j in range(nc - 2, -1, -1)] + [base + i * nc for i in range(nr - 2, 0, -1)]
        for a_, b_ in zip(borda, borda[1:] + borda[:1]):
            fs.append((a_, a_ + m, b_ + m, b_))
    o = c.malha("Rotor", vs, fs, mat, suave=True)
    F._uv(o)
    return o


def monta():
    c = Cena("20_viola", "Viola Turbinada", DUR)
    c.pos.update(bloom=.26, limiar=1.5, tam=.60, vinheta=.30, dispersao=.010)
    c.mundo("studio_small_01", .10, rot=1.2)
    viola = c.vazio("Viola")
    pecas, laca_ = [], []

    def poe(o, lista=pecas):
        o.parent = viola
        lista.append(o)
        return o

    # ------------------------------------------------ materiais
    laca = M.laca("laca_piano", (.0020, .0020, .0026), rug=.05, coat=1.0, coat_rug=.012)
    nt = M.NT(laca.node_tree)
    ond = nt.no("ShaderNodeTexNoise", {"Vector": M._coord(nt), "Scale": .9, "Detail": 1.5}).outputs[0]
    nt.poe(M.bsdf(laca), "Normal", nt.no("ShaderNodeBump", {"Strength": .10, "Distance": .10, "Height": ond}).outputs[0])      # tampo real nunca é um plano perfeito
    nt.poe(M.bsdf(laca), "Coat Normal", nt.no("ShaderNodeBump", {"Strength": .10, "Distance": .10, "Height": ond}).outputs[0])
    ebano = M.fosco("ebano", (.0042, .0034, .0030), .30, .45)
    nt = M.NT(ebano.node_tree)
    v = nt.no("ShaderNodeTexNoise", {"Vector": M._coord(nt, (3, 60, 60)), "Scale": 1.0, "Detail": 5, "Roughness": .7}).outputs[0]
    nt.poe(M.bsdf(ebano), "Roughness", nt.faixa(v, .3, .7, .20, .42))
    nt.poe(M.bsdf(ebano), "Normal", nt.no("ShaderNodeBump", {"Strength": .25, "Distance": .004, "Height": v}).outputs[0])
    cromo = M.cromo("cromo_fino", rug=.05)
    face = M.empena(M.aluminio("face", rug=.20, aniso=.5, escova="x", riscos=.22), 2.0)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.18, aniso=0, escova=None)]

    # ------------------------------------------------ caixa
    P = contorno()
    boca = F.circulo(RB, 96, (XB, 0))
    filete = []
    corpo = poe(deita(F.prisma(c, "Caixa", [P, boca], -D, 0.0, [laca, laca], chanfro=.035, seg=4)), laca_)
    for z, nome in ((-.010, "alto"), (-D + .010, "baixo")):
        anel = np.c_[P * 1.0, np.full(len(P), z)]
        filete.append(poe(tubos.objeto_tubo(c, "Filete " + nome, [anel], .0165, cromo, seg=10, col="Efeitos")))
    # braço: ébano por cima, laca por baixo
    esc = [(1.02, -.29), (NUT, -.245), (NUT, .245), (1.02, .29)]
    poe(deita(F.prisma(c, "Escala", [np.array(esc)], 0.0, .10, [ebano, ebano], chanfro=.012)), laca_)
    poe(deita(F.prisma(c, "Braco", [np.array([(2.2, -.27), (NUT + .02, -.225), (NUT + .02, .225), (2.2, .27)])], -.20, 0.0, [laca, laca], chanfro=.09, seg=5)), laca_)
    poe(deita(F.prisma(c, "Pestana", [np.array([(NUT, -.25), (NUT + .05, -.25), (NUT + .05, .25), (NUT, .25)])], 0.0, .155, [cromo, cromo], chanfro=.012)))
    poe(deita(F.prisma(c, "Cavalete", [np.array([(CAV - .16, -.62), (CAV + .10, -.62), (CAV + .10, .62), (CAV - .16, .62)])], 0.0, .10, [ebano, ebano], chanfro=.03)), laca_)
    poe(deita(F.prisma(c, "Rastilho", [np.array([(CAV - .015, -.36), (CAV + .015, -.36), (CAV + .015, .36), (CAV - .015, .36)])], .08, .165, [cromo, cromo], chanfro=.008)))
    trasto = lambda n: NUT - (NUT - CAV) * (1 - 2 ** (-n / 12))
    fr = []
    for n in range(1, 13):
        x, w = trasto(n), .247 + .0100 * (NUT - trasto(n)) / 1.2
        fr.append(np.array([(x, -w + .004, .100), (x, -w * .5, .1035), (x, 0, .1045), (x, w * .5, .1035), (x, w - .004, .100)]))
    poe(tubos.objeto_tubo(c, "Trastes", fr, .0135, cromo, seg=10, fechado=False, col="Efeitos"))
    # madrepérola: o braço soletra o nome da casa
    mp, nt, out = M.novo("madreperola")
    q = nt.no("ShaderNodeTexNoise", {"Vector": M._coord(nt), "Scale": 9, "Detail": 3, "Distortion": 1.2}).outputs[0]
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": (.62, .66, .66), "Metallic": .55, "Roughness": .16, "Coat Weight": 1.0, "Coat Roughness": .03, "Thin Film Thickness": nt.faixa(q, .3, .7, 230, 620), "Thin Film IOR": 1.7,
                                           "Emission Color": nt.rampa(q, [(.30, (.10, .75, .55)), (.5, (.75, .70, .80)), (.70, (.85, .25, .60))]), "Emission Strength": nt.conta("MULTIPLY", .42, nt.atrib("aceso", "OBJECT").outputs["Fac"])})
    nt.t.links.new(p.outputs[0], out.inputs[0])
    mp.cycles.emission_sampling = "NONE"
    casa, giro = "VANGUARDA", Matrix.Rotation(math.pi, 4, "X")
    for i in range(9):
        a, b_ = trasto(i), trasto(i + 1)
        ti = SOLETRA[8 - i]
        eixo = c.vazio(f"Marca {i}", ((a + b_) / 2, 0, .0515), viola, .1)
        # frente: lida de passagem, no voo do cravelhame ao tampo. Verso: lida ao longo do braço, na assinatura
        for lado, ch, h, m in ((0, casa[i], min(.27, (a - b_) * .66), Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))),
                               (1, casa[8 - i], .27, Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))))):
            o = tipos.letra(ch, f"marca_{i}_{'verso' if lado else 'frente'}_{ch}", [mp] * 3, c.colecao("Tipografia"), prof=.05, b=.012)
            o.data.transform(Matrix.Scale(h, 4))
            tipos.centraliza(o, "xz")
            poe(o)
            o.parent = eixo
            o.matrix_basis = (giro if lado else Matrix()) @ Matrix.Translation((0, 0, .062 if lado else .05)) @ m
            o["aceso"] = 1.0
            A.anima(o, '["aceso"]', lambda t, ti=ti: 1 + (1.2 + 6 * A.queda(t - ti, .22) if t >= ti else 0), DUR)
            A.visivel(o, [(0, not lado), (ti - .16, True), (ti + .02, bool(lado))])
        A.anima(eixo, "rotation_euler", lambda t, ti=ti: (math.pi * A.entra(A.faixa(t, ti - .15, ti), 1.7) + .24 * A.pulso(t - ti, 5, .07), 0, 0), DUR)
    # cravelhame
    cab = np.array([(NUT + .05, -.25), (NUT + .30, -.31), (NUT + 1.45, -.36), (NUT + 1.62, -.20), (NUT + 1.70, 0), (NUT + 1.62, .20), (NUT + 1.45, .36), (NUT + .30, .31), (NUT + .05, .25)])
    o = poe(deita(F.prisma(c, "Cravelhame", [cab], -.16, 0.0, [laca, laca], chanfro=.02, seg=3)), laca_)
    incl = Matrix.Translation((NUT + .05, 0, 0)) @ Matrix.Rotation(math.radians(9), 4, "Y") @ Matrix.Translation((-NUT - .05, 0, 0))
    o.data.transform(incl)
    pinos = []
    for i in range(10):
        lado = -1 if i % 2 else 1
        x, y = NUT + .34 + .235 * (i // 2), lado * .185
        pinos.append((x, y))
        t1 = F.torno(c, f"Pino {i}", [(0, .20), (.030, .20), (.034, .185), (.026, .15), (.024, .09), (.034, .05), (.060, .035), (.070, .012), (.070, 0)], 28, cromo, eixo="Z")
        t1.data.transform(incl @ Matrix.Translation((x, y, 0)))
        poe(t1)
        t2 = F.torno(c, f"Tarraxa {i}", [(0, .30), (.05, .295), (.085, .25), (.075, .19), (.030, .165), (.018, .14), (.018, 0)], 20, cromo, eixo="Z")
        t2.data.transform(incl @ Matrix.Translation((x, lado * .33, -.08)) @ Matrix.Rotation(-lado * math.radians(90), 4, "X"))
        poe(t2)

    # ------------------------------------------------ cordas: dez, em cinco pares
    nx = 300
    xs = np.linspace(CAV, NUT, nx)
    vs, fs, ide, par, k = [], [], [], [], 0
    raio = [.0042, .0042, .0036, .0055, .0042, .0066, .0048, .0076, .0052, .0086]
    y_c = lambda i, x: ((i // 2) - 2) * (.088 + .017 * (NUT - x) / (NUT - CAV)) + (.013 if i % 2 else -.013) * (1.25)
    for i in range(10):
        z = .165 - .012 * (xs - CAV) / (NUT - CAV)
        v_, f_, _ = tubos.malha_tubo(np.c_[xs, y_c(i, xs), z], raio[i], 8, False)
        vs.append(v_); fs += [tuple(q + k for q in t) for t in f_]
        ide += [i] * len(v_); par += [i // 2] * len(v_); k += len(v_)
    mc = M.metal("corda", "niquel", rug=.14, marcas=0)
    nt = M.NT(mc.node_tree)
    s_ = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeTexCoord").outputs["Object"]})
    esp = nt.conta("SINE", nt.conta("MULTIPLY", s_.outputs[0], 900))                                                     # encordoamento (espira por espira)
    nt.poe(M.bsdf(mc), "Normal", nt.no("ShaderNodeBump", {"Strength": nt.conta("MULTIPLY", nt.atrib("grossa").outputs["Fac"], .55), "Distance": .004, "Height": esp}).outputs[0])
    em = nt.no("ShaderNodeEmission", {"Color": nt.atrib("cor_p").outputs["Color"], "Strength": nt.conta("MULTIPLY", nt.atrib("brilho").outputs["Fac"], 2.6)})
    ad = nt.no("ShaderNodeAddShader")
    sai = next(n for n in mc.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
    nt.t.links.new(M.bsdf(mc).outputs[0], ad.inputs[0]); nt.t.links.new(em.outputs[0], ad.inputs[1]); nt.t.links.new(ad.outputs[0], sai.inputs[0])
    mc.cycles.emission_sampling = "NONE"
    cordas = poe(c.malha("Cordas", np.vstack(vs).tolist(), fs, mc, col="Efeitos"))
    for nome, dados in (("ide", ide), ("par", par), ("grossa", [1.0 if q in (3, 5, 7, 9) else 0.0 for q in ide])):
        cordas.data.attributes.new(nome, "FLOAT", "POINT").data.foreach_set("value", np.array(dados, np.float32))
    cordas.data.attributes.new("cor_p", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array([(*CORES[q], 1) for q in par], np.float32).ravel())
    g = geo.GN("GN Cordas")
    t = g.tempo
    x, y, z = g.sep(g.posicao())
    pr, idn = g.atr("par"), g.atr("ide")
    desl, brilho = None, None
    for h, alvo, amp in ((.02, 2, .050), (.09, 0, .050), (.55, 3, .055), (.68, 1, .055), (.78, 4, .060), (1.15, 2, .05), (1.40, 0, .05), (1.91, 9, .05), (2.35, 9, .06)):
        dt = g.conta("SUBTRACT", t, h)
        xp = g.conta("SUBTRACT", NUT + .3, g.conta("MULTIPLY", dt, 7.4))
        dd = g.conta("SUBTRACT", x, xp)
        w = g.conta("EXPONENT", g.conta("MULTIPLY", g.conta("MULTIPLY", dd, dd), -11.0))
        w = g.conta("MULTIPLY", w, g.conta("GREATER_THAN", dt, 0.0))
        if alvo < 9:
            w = g.conta("MULTIPLY", w, g.conta("LESS_THAN", g.conta("ABSOLUTE", g.conta("SUBTRACT", pr, float(alvo))), .5))
        s = g.conta("MULTIPLY", g.conta("MULTIPLY", w, amp), g.conta("SINE", g.conta("ADD", g.conta("MULTIPLY", dd, 19.0), idn)))
        desl = s if desl is None else g.conta("ADD", desl, s)
        brilho = w if brilho is None else g.conta("ADD", brilho, w)
    # a turbina engole as cordas: cada ponto anda pela própria corda até a boca e desce em espiral
    L_ = g.conta("MULTIPLY", g.conta("POWER", g.conta("MAXIMUM", g.conta("DIVIDE", g.conta("SUBTRACT", t, SUGA), .40), 0.0), 1.7), 7.6)
    lado = g.conta("SIGN", g.conta("SUBTRACT", x, XB))
    d0 = g.conta("ABSOLUTE", g.conta("SUBTRACT", x, XB))
    d1 = g.conta("SUBTRACT", d0, L_)
    fora = g.conta("MAXIMUM", d1, 0.0)
    q = g.conta("MAXIMUM", g.conta("MULTIPLY", d1, -1.0), 0.0)
    anda = g.conta("GREATER_THAN", L_, .0001)
    ch = g.conta("MULTIPLY", g.conta("MULTIPLY", g.conta("SINE", g.conta("ADD", g.conta("MULTIPLY", fora, 5.5), g.conta("ADD", g.conta("MULTIPLY", t, 46), idn))), g.conta("MULTIPLY", anda, g.faixa(fora, 0, 3.2, .02, .34))), g.faixa(L_, 0, 2.0, 0, 1))
    r_ = g.conta("MULTIPLY", .33, g.conta("EXPONENT", g.conta("MULTIPLY", q, -.9)))
    fi = g.conta("ADD", g.conta("MULTIPLY", q, 5.5), g.conta("ADD", g.conta("MULTIPLY", idn, .628), g.conta("MULTIPLY", t, 20)))
    dentro_ = g.faixa(q, 0, .22, 0, 1, "SMOOTHSTEP")
    esmaga = g.faixa(L_, 0, 1.5, 1.0, .25)
    px = g.mistura(dentro_, g.conta("ADD", XB, g.conta("MULTIPLY", lado, fora)), g.conta("ADD", XB, g.conta("MULTIPLY", r_, g.conta("COSINE", fi))), tipo="FLOAT")
    py = g.mistura(dentro_, g.conta("ADD", g.conta("MULTIPLY", y, esmaga), ch), g.conta("MULTIPLY", r_, g.conta("SINE", fi)), tipo="FLOAT")
    pz = g.mistura(dentro_, g.conta("ADD", z, g.conta("ADD", desl, g.conta("MULTIPLY", g.conta("ABSOLUTE", ch), .55))), g.conta("SUBTRACT", .12, g.conta("MULTIPLY", q, .30)), tipo="FLOAT")
    parado = g.conta("SUBTRACT", 1.0, anda)
    px, py = g.mistura(parado, px, x, tipo="FLOAT"), g.mistura(parado, py, y, tipo="FLOAT")
    pz = g.mistura(parado, pz, g.conta("ADD", z, desl), tipo="FLOAT")
    ge = g.guarda(g.ent, "brilho", g.conta("ADD", brilho, g.conta("MULTIPLY", anda, .35)))
    g.fim(g.move(ge, pos=g.xyz(px, py, pz)), cordas)
    A.visivel(cordas, [(0, True), (SUGA + .47, False)])
    # do nut às tarraxas
    pt = []
    for i in range(10):
        j = [1, 3, 5, 7, 9, 8, 6, 4, 2, 0][i]          # as de fora vão às primeiras tarraxas; nenhuma cruza
        xj, yj = pinos[j]
        w_ = incl @ Vector((xj, yj, .13))
        a = np.array((NUT + .02, y_c(i, NUT), .157)); b2 = np.array(w_)
        volta = [np.array(incl @ Vector((xj + .036 * math.cos(f), yj + .036 * math.sin(f), .13 - .012 * f / 6.28))) for f in np.linspace(math.pi, math.pi + 4 * 6.28, 60)]
        pt.append(np.vstack([np.linspace(a, volta[0], 14)[:-1], volta]))
    sobra = poe(tubos.objeto_tubo(c, "Cordas na cabeca", pt, .0055, M.metal("corda_cabeca", "niquel", rug=.16, marcas=0), seg=8, fechado=False, col="Efeitos"))
    A.visivel(sobra, [(0, True), (SUGA + .10, False)])

    # ------------------------------------------------ a turbina
    motor = c.vazio("Motor", (XB, 0, -.17), pai=viola)
    filme = lambda nt: nt.conta("ADD", 150.0, nt.conta("MULTIPLY", nt.vet("LENGTH", nt.no("ShaderNodeTexCoord").outputs["Object"]), 330.0))
    ti = M.metal("titanio_pa", "titanio", rug=.13, marcas=.05, filme=filme)
    rotor = pas(c, 22, .10, RB - .018, ti)
    rotor.parent = motor
    # cone com a espiral branca dos motores de avião
    mk, nt, out = M.novo("cone")
    s_ = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeTexCoord").outputs["Object"]})
    an = nt.conta("ARCTAN2", s_.outputs[1], s_.outputs[0])
    esp = nt.conta("FRACT", nt.conta("ADD", nt.conta("DIVIDE", an, 2 * math.pi), nt.conta("MULTIPLY", s_.outputs[2], 5.2)))
    ma = nt.conta("MULTIPLY", nt.conta("MULTIPLY", nt.faixa(esp, .0, .03, 0, 1), nt.faixa(esp, .20, .17, 0, 1)), nt.faixa(s_.outputs[2], .015, .03, 0, 1))
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": nt.mistura(ma, (.012, .012, .014, 1), (.85, .87, .9, 1)), "Metallic": .0, "Roughness": .18, "Coat Weight": 1.0, "Coat Roughness": .03, "Emission Color": (.9, .95, 1, 1), "Emission Strength": nt.conta("MULTIPLY", ma, .35)})
    nt.t.links.new(p.outputs[0], out.inputs[0])
    mk.cycles.emission_sampling = "NONE"
    cone = F.torno(c, "Cone", [(0, .205), (.022, .200), (.052, .178), (.085, .135), (.110, .080), (.122, .02), (.122, -.05)], 64, mk, eixo="Z")
    cone.parent = motor
    W0 = lambda t: 0 if t < 1.55 else (42 * A.suave(A.faixa(t, 1.55, 2.85)) if t < 4.9 else 42 - 34 * A.suave(A.faixa(t, 4.9, 6.2)))
    fase, acum = [], 0.0
    for i in range(int(DUR * 30) + 3):
        fase.append(acum)
        acum += W0(i / 30) / 30
    gira = lambda t: float(np.interp(t * 30, np.arange(len(fase)), fase))
    A.anima(motor, "rotation_euler", lambda t: (0, 0, -gira(t)), DUR, interp="LINEAR")
    duto = poe(F.torno(c, "Duto", [(RB + .004, .02), (RB - .004, -.01), (RB - .006, -.06), (RB - .001, -.10), (RB - .001, -.30), (RB - .02, -.34), (RB - .05, -.60), (RB - .06, -D + .03)], 96, M.metal("duto", "aluminio", rug=.12, marcas=.06), eixo="Z"))
    duto.location = (XB, 0, 0)
    # câmara de combustão: brilho em anéis, atrás das pás
    mf, nt, out = M.novo("queima")
    co = nt.no("ShaderNodeTexCoord").outputs["Object"]
    rr = nt.vet("LENGTH", co)
    s_ = nt.no("ShaderNodeSeparateXYZ", {0: co})
    an = nt.conta("ARCTAN2", s_.outputs[1], s_.outputs[0])
    rai = nt.no("ShaderNodeTexNoise", {"Vector": nt.no("ShaderNodeCombineXYZ", {0: nt.conta("COSINE", an), 1: nt.conta("SINE", an), 2: nt.conta("MULTIPLY", rr, .6)}), "Scale": 5.5, "Detail": 2}, noise_dimensions="4D")
    vv = nt.no("ShaderNodeValue")
    A.anima(nt.t, vv.outputs[0].path_from_id("default_value"), lambda t: 2.2 * t, DUR)
    nt.poe(rai, "W", vv.outputs[0])
    cor = nt.rampa(nt.conta("ADD", nt.conta("MULTIPLY", rr, 1.7), nt.conta("MULTIPLY", nt.conta("SUBTRACT", rai.outputs[0], .5), .5)), [(0, (1, .82, .95)), (.22, (1, .16, .72)), (.45, (.42, .06, 1)), (.66, (.03, .38, 1)), (.85, (.02, .9, .55))])
    ff = nt.no("ShaderNodeValue")
    A.anima(nt.t, ff.outputs[0].path_from_id("default_value"), lambda t: .15 + 2.6 * A.suave(A.faixa(t, 1.6, 2.6)) + 9 * A.queda(t - SUGA - .33, .16) * (t > SUGA + .33) - 1.6 * A.suave(A.faixa(t, 3.4, 4.6)) + 5 * A.queda(t - 4.88, .30) * (t > 4.88), DUR)
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", ff.outputs[0], nt.faixa(rai.outputs[0], .3, .7, .35, 1.5))})
    nt.t.links.new(e.outputs[0], out.inputs[0])
    chama = deita(F.prisma(c, "Queima", [F.circulo(RB - .03, 64)], -.004, 0.0, [mf, mf]))
    chama.location = (XB, 0, -.55)
    chama.parent = viola

    # ------------------------------------------------ VIOLA: o O é o anel do motor
    plano = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))                                                  # letra em pé -> deitada, olhando para cima
    hO, hV = 1.30, .88
    let = {}
    for ch, x_, h, y_ in (("O", XB, hO, 0), ("I", XB - .65 - .06 - .075, hV, 0), ("V", 0, hV, 0), ("L", 0, hV, 0), ("A", 0, hV, 0)):
        o = tipos.letra(ch, "viola_" + ch, mats, c.colecao("Tipografia"), peso="Demi" if ch == "O" else "Bold", prof=.15 / h, b=.020 / h, especial=True, passo=3.0)
        o.data.transform(Matrix.Scale(h, 4))
        o["larg"] = o["larg"] * h
        tipos.centraliza(o, "xyz")
        let[ch] = [o, x_]
    e_ = .055
    let["I"][1] = XB - hO / 2 - e_ - let["I"][0]["larg"] / 2
    let["V"][1] = let["I"][1] - let["I"][0]["larg"] / 2 - e_ - let["V"][0]["larg"] / 2
    let["L"][1] = XB + hO / 2 + e_ + let["L"][0]["larg"] / 2
    let["A"][1] = let["L"][1] + let["L"][0]["larg"] / 2 - .06 + let["A"][0]["larg"] / 2
    pousa = {"O": 3.28, "V": 3.45, "I": 3.53, "L": 3.62, "A": POUSO}
    for ch, (o, x_) in let.items():
        o.parent = viola
        o.rotation_mode = "QUATERNION"
        t1, lado_ = pousa[ch], (-1 if ch in "VI" else 1)
        base = Vector((x_, 0, .078 + (.10 if ch in "LA" else 0)))

        def loc(t, ch=ch, t1=t1, base=base):
            if ch == "O":
                s = A.mola(t - (t1 - .16), 3.0, .42) if t > t1 - .16 else 0
                return (XB, 0, A.mix(-.35, base.z, s))
            u = A.faixa(t, t1 - .46, t1)
            v = Vector((XB, 0, -.35)).lerp(base, A.suave(u) ** 1.1)
            v.z += 1.55 * math.sin(math.pi * u) ** .9 + (.05 * A.pulso(t - t1, 4, .25) if t > t1 else 0)
            return tuple(v)

        def rot(t, ch=ch, t1=t1, lado_=lado_):
            u = A.sai(A.faixa(t, t1 - .46, t1 + .05), 2) if ch != "O" else 1
            return tuple((Matrix.Rotation(lado_ * 2 * math.pi * (1 - u), 3, "Y") @ Matrix.Rotation(math.radians(-90), 3, "X") @ Matrix.Rotation(.6 * (1 - u), 3, "Z")).to_quaternion())
        A.anima(o, "location", loc, DUR)
        A.anima(o, "rotation_quaternion", rot, DUR)
        A.anima(o, "scale", lambda t, t1=t1, ch=ch: (A.mix(.12, 1, A.suave(A.faixa(t, t1 - .46, t1 - .12))) if ch != "O" else (1 if t > t1 - .16 else .7),) * 3, DUR)
        A.visivel(o, [(0, False), (t1 - (.46 if ch != "O" else .16), True)])
        pecas.append(o)

    # ------------------------------------------------ TURBINADA corre pela lateral
    k_ = len(P) // 2
    volta = np.vstack([P[k_:], P[:1]])[::-1]                                                            # do fundo (x=-2,3) ao braço, pelo lado y<0
    corte = np.argmax((volta[:, 0] > 2.02) & (volta[:, 0] > 0))
    cam_ = np.vstack([volta[:corte], [(2.22, -.80), (2.46, -.56), (2.80, -.42), (3.4, -.36), (4.6, -.34), (6.4, -.32), (12, -.32)]])
    trilho = Trilho(cam_)
    hT = .64
    palavra = texto_lateral(c, "TURBINADA", mats, hT)
    s0 = np.interp(-2.06, volta[:, 0], trilho.s[:len(volta)] if len(volta) <= len(trilho.s) else np.r_[0, np.cumsum(np.linalg.norm(np.diff(volta, axis=0), axis=1))])
    s1 = np.interp(2.02, volta[:corte, 0], trilho.s[:corte])
    folga = (s1 - s0 - sum(o["larg"] for o in palavra)) / (len(palavra) - 1)
    print(f"[viola] lateral: {s1 - s0:.2f} de trilho, folga entre letras {folga:.3f}")
    s = s0
    golpe = [4.92, 5.00, 5.07, 5.14, 5.21, 5.28, 5.35, 5.42, FIM]
    for i, o in enumerate(palavra):
        sf = s + o["larg"] / 2
        s += o["larg"] + folga
        tq = golpe[i]

        def onde(t, sf=sf, tq=tq):
            u = A.faixa(t, tq - .62, tq)
            return sf + 8.2 * (1 - A.sai(u, 2.3)) + (.045 * A.pulso(t - tq, 4.5, .25) if t > tq else 0)

        def loc(t, onde=onde):
            p_, th = trilho(onde(t))
            k = A.mix(1, .32, A.suave(A.faixa(onde(t), s1 + .1, s1 + 1.6)))
            f = .058 * k + .010
            return (p_[0] + f * math.sin(th), p_[1] - f * math.cos(th), -D / 2 * A.mix(1, .25, 1 - (k - .32) / .68 if k < 1 else 0))
        A.anima(o, "location", loc, DUR)
        A.anima(o, "rotation_euler", lambda t, onde=onde: (0, 0, trilho(onde(t))[1]), DUR)
        A.anima(o, "scale", lambda t, onde=onde: (A.mix(1, .32, A.suave(A.faixa(onde(t), s1 + .1, s1 + 1.6))),) * 3, DUR)
        A.visivel(o, [(0, False), (tq - .60, True)])
        poe(o)

    # ------------------------------------------------ tunô
    A.anima(viola, "rotation_euler", lambda t: (-2 * math.pi * A.suave(A.faixa(t, 3.84, 4.90)) + .05 * math.sin(2.1 * t) * A.suave(A.faixa(t, 5.6, 6.6)) * 0, 0, 0), DUR)
    A.anima(viola, "location", lambda t: (0, 0, .55 * math.sin(math.pi * A.faixa(t, 3.84, 4.90)) - .02 * A.pulso(t - FIM, 4, .3) * (t > FIM)), DUR)

    # ------------------------------------------------ ondas de som: contornos coloridos que se afastam (2004)
    for i, h in enumerate((2.81, 3.17, 3.28, 3.62, 3.77, 4.07, 4.30)):
        o = tubos.objeto_tubo(c, f"Onda {i}", [np.c_[P, np.zeros(len(P))]], .0085, M.emissor(f"onda_{i}", CORES[i % 5], 1.0), seg=6, col="Efeitos")
        me_ = o.data.materials[0]
        me_.cycles.emission_sampling = "NONE"
        A.anima(me_.node_tree, M.bsdf(me_).inputs["Strength"].path_from_id("default_value"), lambda t, h=h: 7.0 * A.queda(t - h, .42) * A.faixa(t, h, h + .05) * (1 - A.suave(A.faixa(t, 4.75, 5.15))) if t >= h else 0.0, DUR)
        A.anima(o, "scale", lambda t, h=h: ((1.03 + 2.6 * (1 - math.exp(-1.7 * max(0, t - h)))),) * 2 + (1,), DUR)
        o.location = (0, 0, -.35)
        A.visivel(o, [(0, False), (h, True), (h + 1.9, False)])
        o.visible_diffuse = o.visible_shadow = False

    # ------------------------------------------------ aurora: só a laca enxerga
    ma, nt, out = M.novo("aurora")
    dirv = nt.vet("NORMALIZE", nt.no("ShaderNodeTexCoord").outputs["Object"])
    w1 = nt.no("ShaderNodeValue")
    A.anima(nt.t, w1.outputs[0].path_from_id("default_value"), lambda t: .30 * t, DUR)
    n1 = nt.no("ShaderNodeTexNoise", {"Vector": dirv, "Scale": 1.25, "Detail": 1.5, "Distortion": .9, "W": w1.outputs[0]}, noise_dimensions="4D")
    v2 = nt.vet("ADD", dirv, nt.vet("SCALE", n1.outputs[1], esc=.75))
    n2 = nt.no("ShaderNodeTexNoise", {"Vector": v2, "Scale": 2.3, "Detail": 1.0, "W": w1.outputs[0]}, noise_dimensions="4D").outputs[0]
    cor = nt.rampa(n1.outputs[0], [(.30, (.02, .20, 1)), (.40, (.02, .75, .70)), (.47, (.05, .85, .18)), (.53, (1, .42, .04)), (.60, (1, .07, .45)), (.70, (.62, .05, 1))])
    fz = nt.no("ShaderNodeValue")
    A.anima(nt.t, fz.outputs[0].path_from_id("default_value"), lambda t: 3.0 + 9.0 * A.suave(A.faixa(t, 1.3, 2.4)) + 4.0 * sum(A.queda(t - h, .20) for h in (3.28, 3.62, 4.07, 4.88) if t >= h) + 3.0 * A.suave(A.faixa(t, 4.8, 5.8)), DUR)
    dz = nt.no("ShaderNodeSeparateXYZ", {0: dirv}).outputs[2]
    bx = nt.no("ShaderNodeValue")
    A.anima(nt.t, bx.outputs[0].path_from_id("default_value"), lambda t: 1 - .90 * A.suave(A.faixa(t, 4.5, 5.2)), DUR)
    baixo = nt.mistura(nt.faixa(dz, -.05, .12, 0, 1, "SMOOTHSTEP"), bx.outputs[0], 1.0, tipo="FLOAT")
    cortina = nt.conta("MULTIPLY", nt.conta("POWER", nt.faixa(n2, .42, .68, 0, 1), 1.7), baixo)
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", fz.outputs[0], cortina)})
    nt.t.links.new(e.outputs[0], out.inputs[0])
    domo = F.torno(c, "Aurora", [(0 if i in (0, 24) else 26 * math.sin(math.pi * i / 24), 26 * math.cos(math.pi * i / 24)) for i in range(25)], 48, ma, eixo="Z", col="Luzes")
    domo.visible_camera = domo.visible_shadow = False
    c.so_ilumina([domo], laca_ + filete + [rotor, cordas], "Laca")

    # no mergulho a laca enche o quadro: ela se apaga para a turbina girar no preto, e reacende quando a viola inteira aparece
    M.escurece(laca, lambda t: 1.0 * A.suave(A.faixa(t, 1.50, 1.93)) * (1 - A.suave(A.faixa(t, 3.02, 3.58))), DUR)

    # ------------------------------------------------ luz de estúdio (só nas peças; o fundo é preto)
    todas = pecas + laca_ + [rotor, cone]
    R1 = [c.area("Regua alta", (3.8, 0, 2.6), (3.8, 0, 0), (7.5, .10), 55, (1, .97, .93)), c.area("Contra magenta", (4.2, -2.4, .9), (4.2, 0, 0), (6.5, .35), 150, (1, .10, .55)), c.area("Contra ciano", (4.2, 2.4, .9), (4.2, 0, 0), (6.5, .35), 170, (.05, .55, 1))]
    luz.acende(c, R1, lambda t: (.5 + .5 * A.suave(A.faixa(t, 0, .3)) + .8 * sum(A.queda(t - h, .14) for h in (.09, .55, .68, .78) if t >= h)) * (1 - A.suave(A.faixa(t, 2.9, 3.8))))
    c.so_ilumina(R1, todas, "Tudo")
    B1 = [c.area("Boca 1", (-.7, -1.3, 1.5), (XB, 0, -.1), (.8, .3), 26, (1, .95, .9)), c.area("Boca 2", (1.6, 1.0, 1.3), (XB, 0, -.1), (.8, .3), 22, (.8, .9, 1))]
    luz.acende(c, B1, lambda t: A.suave(A.faixa(t, 1.3, 1.9)))
    c.so_ilumina(B1, [rotor, cone, duto, let["O"][0]], "Turbina")
    liga = lambda t: A.suave(A.faixa(t, 3.0, 3.6))
    K = [c.area("Chave viola", (1.0, 3.6, 2.9), (-.2, 0, 0), (1.1, .7), 210, (1, .97, .92)), c.area("Chave viola 2", (3.4, 3.0, 2.2), (1.4, 0, 0), (.9, .6), 48, (.86, .93, 1)), c.area("Topo viola", (-.6, -.6, 5.0), (0, 0, 0), (1.4, .8), 90, (1, 1, 1))]
    luz.acende(c, K, liga)
    c.so_ilumina(K, [q[0] for q in let.values()], "Letras de cima")
    # visto de cima, o metal de VIOLA só tem o escuro para refletir: um rebatedor sobre a câmera até ela descer para o lado
    RT = c.painel("Rebatedor de cima", (.2, -1.0, 8.5), (.2, 0, 0), (17, 14), 2.0, (1, .98, .95), borda=.45)
    luz.acende(c, [RT], lambda t: A.suave(A.faixa(t, 2.85, 3.05)) * (1 - A.suave(A.faixa(t, 4.1, 4.8))))
    c.so_ilumina([RT], [q[0] for q in let.values()], "Letras vistas de cima")
    # cada trecho da curva espelha um ponto diferente: uma fonte para T, UR, BIN e ADA
    J = [c.area("Lateral T", (-5.2, -2.2, -2.3), (-2.0, -1.0, -.5), (1.0, .8), 230, (1, .97, .92)), c.area("Lateral UR", (-1.6, -5.0, -2.3), (-1.2, -1.5, -.5), (1.1, .8), 105, (1, .98, .95)),
         c.area("Lateral BIN", (2.9, -3.4, -2.4), (.2, -1.1, -.5), (1.0, .7), 105, (.88, .94, 1)), c.area("Lateral ADA", (3.8, -4.8, -2.2), (1.7, -1.1, -.5), (1.0, .8), 16, (1, 1, 1)),
         c.area("Rasante lateral", (-1.5, -3.6, 2.6), (0, -1.2, -.5), (3.5, .3), 70, (1, 1, 1))]
    luz.acende(c, J, lambda t: A.suave(A.faixa(t, 4.3, 5.0)))
    c.so_ilumina(J, palavra, "Letras do lado")

    # ------------------------------------------------ câmera
    c.camera(24, f=.35)
    tf = Vector((.42, -.16, -.40))
    df = Vector((-.36, -.80, .47)).normalized()
    PO = [(0, (8.35, -.34, .86)), (.55, (6.75, -.12, .72)), (1.15, (4.40, .06, .74)), (1.70, (2.25, .02, .84)), (2.10, (1.20, -.10, 1.02)), (2.50, (.62, -.24, .98)), (2.81, (.44, -.34, 1.30)), (3.20, (.15, -.40, 3.6)), (3.62, (-.05, -.55, 6.0)),
          (4.20, (-1.1, -3.1, 6.3)), (4.85, tuple(tf + df * 7.3)), (5.48, tuple(tf + df * 6.6)), (DUR, tuple(tf + df * 6.25))]
    AL = [(0, (6.9, .02, -.10)), (.55, (5.55, 0, .06)), (1.15, (3.15, 0, .08)), (1.70, (.75, 0, 0)), (2.10, (XB + .02, 0, -.05)), (2.50, (XB, 0, -.10)), (2.81, (XB, 0, -.10)), (3.20, (.32, 0, 0)), (3.62, (.70, 0, 0)), (4.20, (.62, 0, -.1)), (4.85, tuple(tf)), (DUR, tuple(tf))]

    def cima(t):
        an = math.radians(A.trilha(t, [(0, 180), (2.75, 180), (3.95, 62), (DUR, 62)]))
        h = Vector((math.cos(an), math.sin(an), 0))
        w = A.suave(A.faixa(t, 1.55, 2.2)) * (1 - A.suave(A.faixa(t, 3.7, 4.6)))
        return Vector((0, 0, 1)).lerp(h, w).normalized()
    c.anima_camera(lambda t: Vector(A.spline(t, PO)) + Vector(E.treme(t, [(2.35, .3), (SUGA + .33, 1.2), (3.28, .7), (POUSO, .5), (4.88, .5), (FIM, .8)], .030)), lambda t: A.spline(t, AL),
                   lambda t: A.trilha(t, [(0, 10), (.8, -9), (1.5, 6), (2.2, 0), (4.0, 0), (4.9, -11), (DUR, -11)]), cima=cima,
                   foco=lambda t: A.mix((float(A.spline(t, PO)[0]) - 1.15, 0, .12), A.spline(t, AL), A.suave(A.faixa(t, 1.3, 1.8))),
                   lente=lambda t: A.trilha(t, [(0, 24), (1.7, 24), (2.4, 30), (3.0, 26), (3.62, 28), (4.85, 26), (DUR, 26)]),
                   fstop=lambda t: A.trilha(t, [(0, .9), (1.6, .9), (2.4, .5), (3.4, 1.0), (DUR, 1.2)]), treme=.012)
    c.recentra(3.6, 4.85, dx=-.06, dy=.02)
    return c


def texto_lateral(c, palavra, mats, h):
    out = []
    for i, ch in enumerate(palavra):
        o = tipos.letra(ch, f"turbinada_{i}_{ch}", mats, c.colecao("Tipografia"), peso="Bold", prof=.115 / h, b=.018 / h, especial=True)
        o.data.transform(Matrix.Scale(h, 4))
        o["larg"] = o["larg"] * h
        tipos.centraliza(o, "xyz")
        out.append(o)
    return out
