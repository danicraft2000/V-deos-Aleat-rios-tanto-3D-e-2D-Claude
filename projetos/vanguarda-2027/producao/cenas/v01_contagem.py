"""01 · CONTAGEM REGRESSIVA — "Parede de titânio"

2004: mosaico de pirâmides coloridas onde o número só trocava de cor.
2027: 2.304 pistões de laca preta que respiram no escuro. O número SOBE em relevo, torcendo 90°, e
só os seus pistões viram titânio: a cor não é tinta, é a espessura da camada de óxido (190–330 nm)
mudando com o movimento. No zero, a parede inteira dispara contra a câmera e sobra o preto.
Câmera: um só braço de motion control, um ângulo novo por número, sempre no tempo do bipe.
"""
import math

import numpy as np

from vg import anim as A
from vg import geo, luz
from vg import materiais as M
from vg.cena import Cena

DUR = 5.0
AUDIO = (0.60, 5.0)
STORY = [.06, .62, 1.18, 1.75, 2.70, 3.20, 3.65, 4.40, 4.80]
OBTURADOR = .55

DIG = {
    "5": ["11111", "11000", "11000", "11111", "00011", "00011", "11111"],
    "4": ["11011", "11011", "11011", "11111", "00011", "00011", "00011"],
    "3": ["11111", "00011", "00011", "01111", "00011", "00011", "11111"],
    "2": ["11111", "00011", "00011", "11111", "11000", "11000", "11111"],
    "1": ["01110", "00110", "00110", "00110", "00110", "00110", "00110"],
}
# óxido (nm) da base e do topo de cada número: verde->ouro, ciano->azul, amarelo, verde->amarelo, ouro->laranja
FILME = {"5": (212, 232), "4": (192, 203), "3": (232, 244), "2": (308, 326), "1": (246, 236)}
FUNDO = {"5": (168, 46), "4": (268, 40), "3": (152, 26), "2": (258, 36), "1": (165, 44)}
NX, NZ = 64, 36
SAIDA = 4.56


def monta():
    c = Cena("01_contagem", "Contagem Regressiva", DUR, exposicao=.25)
    c.pos.update(bloom=.30, limiar=1.6, tam=.6, dispersao=.010, vinheta=.38)

    # ------------------------------------------------ luz: quatro lados, quatro intensidades
    c.mundo("studio_small_01", .30, rot=.8)
    c.painel("Topo", (0, -13, 17), (0, 0, 0), (34, 9), 9, (1, .97, .92))
    c.painel("Esq", (-24, -12, 0), (0, 0, 0), (9, 26), 7, (.80, .90, 1))
    c.painel("Dir", (24, -14, 2), (0, 0, 0), (7, 24), 3.2, (1, .86, .92))
    c.painel("Baixo", (3, -14, -16), (0, 0, 0), (30, 6), 1.6, (.75, .8, 1))
    corre = c.area("Corre", (-20, -9, 4), (0, 0, 0), (3, 14), 2600, (1, 1, 1))
    A.anima(corre, "location", lambda t: (-24 + 48 * ((t * .5) % 1), -9, 5 * math.cos(t * 2)), DUR)

    # ------------------------------------------------ pistões
    pos, at = [], {k: [] for k in ("d5", "d4", "d3", "d2", "d1", "dist", "rnd", "gz")}
    r = np.random.default_rng(7)
    for j in range(NZ):
        for i in range(NX):
            x, z = i - NX / 2 + .5, j - NZ / 2 + .5
            pos.append((x, 0, z))
            cx, cz = int((x + 5) // 2), int((7 - z) // 2)
            for d, m in DIG.items():
                on = 0 <= x + 5 < 10 and 0 <= 7 - z < 14 and m[cz][cx] == "1"
                at["d" + d].append(float(on))
            at["dist"].append(math.hypot(x, z) / 14)
            at["rnd"].append(r.random())
            at["gz"].append((z + 7) / 14)
    pts = geo.nuvem_pontos(c, "Parede", pos, at)

    def filme(nt):
        return nt.atrib("filme", "INSTANCER").outputs["Fac"]
    ti = M.metal("titanio_anodizado", "cromo", rug=.17, escova=None, marcas=.10, escala=.8, filme=filme, filme_ior=2.36)
    lado = M.metal("titanio_lateral", "titanio", rug=.28, marcas=.06, filme=filme, filme_ior=2.36)
    M.apaga(ti, "aceso", cor=(.0009, .0009, .0011), rug=.36, spec=.016)
    M.apaga(lado, "aceso", cor=(.0008, .0008, .0010), rug=.40, spec=.013)
    w, p, f = .485, .56, 7.0
    pist = geo.peca(c, "Pistao", [(-w, 0, -w), (w, 0, -w), (w, 0, w), (-w, 0, w), (0, -p, 0),
                                  (-w, f, -w), (w, f, -w), (w, f, w), (-w, f, w)],
                    [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5, 6), (2, 1, 6, 7), (3, 2, 7, 8), (0, 3, 8, 5),
                     (5, 8, 7, 6)], [ti, lado], chanfro=.022, seg=3)
    for q in pist.data.polygons:
        q.material_index = 0 if q.index < 4 else 1

    g = geo.GN("GN Contagem")
    t, dist, rnd, gz = g.tempo, g.atr("dist"), g.atr("rnd"), g.atr("gz")
    atraso = g.conta("ADD", g.conta("MULTIPLY", dist, .17), g.conta("MULTIPLY", rnd, .055))
    P = g.posicao()
    n1, _ = g.ruido(P, .085, 1.5, w=g.conta("MULTIPLY", t, .42))
    alt = g.conta("MULTIPLY", g.conta("SUBTRACT", n1, .5), 1.5)
    fil, giro, aceso = None, None, None
    for k, d in enumerate("54321"):
        on = -.35 if k == 0 else k * 1.0 - .06
        tl = g.conta("SUBTRACT", g.conta("SUBTRACT", t, on), atraso)
        s_on = g.mola(tl, 2.7, .42)
        if k < 4:
            s_off = g.mola(g.conta("SUBTRACT", g.conta("SUBTRACT", t, k + .94), atraso), 2.7, .62)
            env = g.conta("SUBTRACT", s_on, s_off)
        else:
            env = s_on
        e = g.conta("MULTIPLY", env, g.atr("d" + d))
        alt = g.conta("ADD", alt, g.conta("MULTIPLY", e, 2.7))
        # fundo: o óxido muda em ondas a cada bipe
        a, b = FILME[d]
        alvo = g.faixa(gz, 0, 1, a, b)
        bg = g.conta("ADD", FUNDO[d][0], g.conta("MULTIPLY", g.conta("SUBTRACT", n1, .5), 2.2 * FUNDO[d][1]))
        ec = g.conta("MAXIMUM", g.conta("MINIMUM", env, 1.0), 0.0)
        cor = g.mistura(g.atr("d" + d), bg, alvo, tipo="FLOAT")
        fil = cor if fil is None else g.mistura(ec if k else 1.0, fil, cor, tipo="FLOAT")
        ac = g.conta("MULTIPLY", g.faixa(env, .12, .80, 0, 1, "SMOOTHSTEP"), g.atr("d" + d))
        aceso = ac if aceso is None else g.conta("MAXIMUM", aceso, ac)
        gg = g.conta("MULTIPLY", e, math.pi / 2)
        giro = gg if giro is None else g.conta("ADD", giro, gg)
    # zero: disparo na direção da câmera, do centro para as bordas
    td = g.conta("MAXIMUM", g.conta("SUBTRACT", g.conta("SUBTRACT", t, SAIDA), g.conta("MULTIPLY", dist, .10)), 0)
    vel = g.conta("ADD", 60.0, g.conta("MULTIPLY", rnd, 150.0))
    tiro = g.conta("MULTIPLY", g.conta("MULTIPLY", td, td), vel)
    alt = g.conta("ADD", alt, tiro)
    giro = g.conta("ADD", giro, g.conta("MULTIPLY", td, g.conta("MULTIPLY", g.conta("SUBTRACT", rnd, .5), 22)))
    geo_ = g.guarda(g.guarda(g.ent, "filme", fil), "aceso", aceso)
    geo_ = g.move(geo_, desl=g.xyz(0, g.conta("MULTIPLY", alt, -1.0), 0))
    inst = g.instancia(geo_, g.objeto(pist), rot=g.rotor(g.xyz(0, giro, 0)))
    g.fim(inst, pts)

    # ------------------------------------------------ câmera: cinco ângulos, um braço só
    c.camera(26, f=.11)
    V = [((-10.5, -21.0, -8.0), (-.4, -1.4, .2), -7), ((12.5, -20.5, 6.5), (.2, -1.4, 0), 6),
         ((-4.0, -21.5, 12.0), (0, -1.4, -.2), -4), ((-15.0, -18.0, 2.0), (-.4, -1.4, 0), 5),
         ((0.0, -27.0, 0.0), (0, -1, 0), 0)]
    W = [((-8.6, -22.6, -6.2), -3), ((10.6, -22.4, 5.0), 3), ((1.0, -23.0, 10.2), -1), ((-12.6, -20.4, .4), 2), ((0, -24.6, 0), 0)]

    def q(t):
        k = min(4, int(t + .10))
        return k, A.lim(t - k + .10), A.expo_sai((t - k + .10) / .55) if k else 1.0

    def pos_(t):
        k, x, tr = q(t)
        at_ = A.mix(V[k][0], W[k][0], x)
        if k == 0 and t < .5:
            at_ = A.mix((-2.6, -5.2, -1.8), at_, A.expo_sai((t + .02) / .5))
        if k:
            at_ = A.mix(W[k - 1][0], at_, tr)
        if t > SAIDA:
            at_ = (at_[0], at_[1] + 14 * A.faixa(t, SAIDA, DUR + .1) ** 2.2, at_[2])
        return at_

    def alvo(t):
        k, x, tr = q(t)
        a = V[k][1]
        if t > SAIDA:
            a = (0, 40, 0)
        return A.mix(V[k - 1][1], a, tr) if k else A.mix((-2.0, 0, -.8), a, A.expo_sai(t / .5))

    def rol(t):
        k, x, tr = q(t)
        a = A.mix(V[k][2], W[k][1], x)
        return A.mix(W[k - 1][1], a, tr) if k else a
    c.anima_camera(pos_, alvo, rol, foco=lambda t: (0, -2.9, 0) if t > .3 else (-2, -1.5, -1))
    return c
