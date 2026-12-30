"""02 · INTERPROGRAMA CURTO — "Três golpes"

Três golpes de forja: VAN, GUAR e DA chegam do escuro como barras de metal infinitas,
batem num batente invisível e a cauda da barra recolhe como fita métrica. Cada golpe acende,
por trás, uma fatia do espectro da marca; o braço da câmera dá um tranco a cada impacto
e termina de frente. 1,7 s de ação + 0,3 s de respiro.
"""
import math

from vg import anim as A
from vg import efeitos as E
from vg import luz
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 2.0
AUDIO = (177.21, 1.72)
STORY = [.22, .34, .58, .70, 1.10, 1.70]
OBTURADOR = .6
GOLPES = {"VAN": .27, "GUAR": .61, "DA": 1.03}
FATIA = {"VAN": ((.10, .35, 1.0), (.0, .85, .75)), "GUAR": ((.15, .95, .15), (1.0, .62, .0)), "DA": ((1.0, .22, .02), (1.0, .02, .45))}
LINHA = {"V": "VAN", "A": "VAN", "N": "VAN", "G": "GUAR", "U": "GUAR", "A2": "GUAR", "R": "GUAR", "D": "DA", "A3": "DA"}


def monta():
    c = Cena("02_curto", "Interprograma Curto", DUR)
    c.pos.update(bloom=.45, limiar=1.3, tam=.7, vinheta=.32)
    face = M.aluminio("face", rug=.24, aniso=.6, escova="x", riscos=.22)
    b = Bloco(c, "curto", [face, M.cromo("bisel", rug=.06), M.aluminio("lado", rug=.17, aniso=.0, escova=None)], prof=.40)
    luz.desalinha(b, 1.8, 9)
    P = luz.estudio(c, frente=.30, lateral=8, topo=4)
    L = luz.degrade(c, 1.35)
    frente = lambda t: .06 + .94 * A.suave(A.faixa(t, .25, 1.15))
    luz.acende(c, L, frente)
    luz.acende(c, P, lambda t: .2 + .8 * A.suave(A.faixa(t, .25, 1.0)))

    comp = 34.0                                  # a cauda infinita, em múltiplos da espessura
    for k, o in b.o.items():
        lin = LINHA[k]
        t0 = GOLPES[lin]
        base = b.base[k].copy()
        i = [q for q in b.o if LINHA[q] == lin].index(k)
        at = t0 + i * .012

        def y(t, at=at):
            if t < at:
                x = A.faixa(t, at - .24, at)
                return 26 * (1 - A.entra(x, 1.9))
            return -.42 * A.pulso(t - at, 5.2, .26)

        def cauda(t, at=at):
            x = A.faixa(t, at + .02, at + .26)
            return comp + (1 - comp) * A.sai(x, 3)
        rx, rz = o["dx"], o["dz"]
        # a face fica no lugar: a origem está no centro da peça, então a cauda desloca y
        A.anima(o, "location", lambda t, y=y, base=base, cauda=cauda: (base.x, base.y + y(t) + (cauda(t) - 1) * .20, base.z), DUR, sub=2)
        A.anima(o, "scale", lambda t, cauda=cauda: (1, cauda(t), 1), DUR, sub=2)
        A.anima(o, "rotation_euler", lambda t, rx=rx, rz=rz, at=at: (rx + .05 * A.pulso(t - at, 6, .16), 0, rz), DUR)
        A.visivel(o, [(0, False), (at - .22, True)])

    z = {"VAN": 1.10, "GUAR": 0, "DA": -1.10}
    for lin, t0 in GOLPES.items():
        ca, cb = FATIA[lin]
        for s, cor in ((-1, ca), (1, cb)):
            a = c.area(f"Contra {lin}{s}", (s * 4.6, 2.6, z[lin] * 1.9), (s * .4, .3, z[lin]), (.5, 2.2), 900, cor)
            A.anima(a.data, "energy", lambda t, t0=t0: 900 * (.0 + (2.4 * A.queda(t - t0, .16) + .55 * A.suave(A.faixa(t, t0, t0 + .2)) if t >= t0 else 0)), DUR)
        h = E.cartao(c, f"Halo {lin}", (0, 7, z[lin] * 1.6), (0, -10, 0), (20, 7), A.mix(ca, cb, .5), 1.0, 3.4)
        E.forca_mat(c, h, lambda t, t0=t0: (.60 * A.queda(t - t0, .13) + .045 if t >= t0 else 0))
        E.faiscas(c, f"Faiscas {lin}", t0, (0, -.05, z[lin] - .45), n=130, vel=8, abre=1.1, direcao=(0, -1, .5), vida=.5,
                  area=(2.0, .05, .05), semente=len(lin) * 7 + int(t0 * 100), forca=45)

    c.camera(48, f=.35)
    az = lambda t: A.trilha(t, [(0, -46), (.27, -40), (.44, -22, A.expo_sai), (.61, -20), (.80, 13, A.expo_sai), (1.03, 11), (1.30, -5, A.expo_sai), (2.0, 0, A.suave)])
    el = lambda t: A.trilha(t, [(0, -16), (.27, -14), (.44, 9, A.expo_sai), (.61, 8), (.80, -7, A.expo_sai), (1.03, -6), (1.30, 1.5, A.expo_sai), (2.0, 0)])
    di = lambda t: A.trilha(t, [(0, 7.0), (.27, 7.2), (.5, 8.0, A.expo_sai), (1.03, 8.6), (1.35, 9.9, A.expo_sai), (2.0, 9.6)])

    def pos(t):
        a, e, d = math.radians(az(t)), math.radians(el(t)), di(t)
        s = E.treme(t, [.27, .61, (1.03, 1.3)], .07)
        return (d * math.sin(a) * math.cos(e) + s[0], -d * math.cos(a) * math.cos(e) + s[1], d * math.sin(e) + s[2])
    alvo = lambda t: A.trilha(t, [(0, (-.5, 0, .9)), (.5, (-.3, 0, .8)), (.75, (.1, 0, .25), A.expo_sai), (1.3, (0, 0, 0), A.expo_sai)])
    rol = lambda t: A.trilha(t, [(0, 16), (.27, 14), (.45, 6, A.expo_sai), (.61, 5), (.8, -8, A.expo_sai), (1.03, -7), (1.3, 0, A.expo_sai)])
    c.anima_camera(pos, alvo, rol, foco=lambda t: (0, -.1, 0))
    return c
