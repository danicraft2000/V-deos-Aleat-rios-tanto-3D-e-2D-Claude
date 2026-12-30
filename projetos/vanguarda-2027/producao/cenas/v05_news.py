"""05 · VANGUARDA NEWS — "Plasma"

Neon de verdade: vidro dobrado a fogo, gás apagado (cinza leitoso) e a descarga correndo dentro
do tubo com a cabeça mais quente que o corpo. A câmera nasce colada no N e recua em parafuso por um
túnel de Ns, passando exatamente pela janela triangular da letra; cada N acende no instante em que ela
o atravessa. O túnel sanfona de volta num estalo e vira UM N, encaixado no VAN. O metal só existe
porque o neon o ilumina. E-W-S riscam no ritmo do teletipo, e os Ns voltam como ondas de rádio.
"""
import math

from mathutils import Vector

from vg import anim as A
from vg import luz, tubos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 6.7
AUDIO = (27.33, 6.67)
STORY = [.12, .62, 1.0, 1.35, 1.7, 2.35, 3.0, 3.6, 6.2]
VERM, MAG, AZUL, CIANO = (1.0, .035, .02), (1.0, .03, .30), (.03, .10, 1.0), (.02, .50, .85)
TELETIPO = [2.88, 3.30, 3.45, 3.57, 3.71, 3.82, 3.95, 4.08, 4.20, 4.44, 4.58, 4.83, 4.95, 5.07, 5.50]
NQ, PASSO, CRESCE, GIRO = 13, .66, .20, 5.0          # quadros do túnel: quantos, distância, crescimento, graus por quadro
T_RECUA, T_ESTALO = 1.03, 1.47


def pisca(t, t0, sem=0.0):
    """Partida de neon: dois ensaios falhos e então firma, com zumbido de 60 Hz quase invisível."""
    d = t - t0
    if d < 0:
        return 0.0
    if d < .05:
        return .9
    if d < .09:
        return .06
    if d < .13:
        return 1.15
    if d < .17:
        return .25
    return 1.0 + .35 * math.exp(-(d - .17) / .12) + .035 * math.sin(2 * math.pi * 7.3 * d + sem)


def monta():
    c = Cena("05_news", "Vanguarda News", DUR)
    c.pos.update(bloom=.20, limiar=1.9, tam=.48, vinheta=.30, dispersao=.012)
    P = luz.estudio(c, frente=.10, lateral=2.2, topo=1.2, amb=.10, cor_e=(1, .5, .5), cor_d=(.45, .6, 1))
    face = M.aluminio("face", rug=.21, aniso=.55, escova="x", riscos=.25)
    b = Bloco(c, "news", [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.16, aniso=0, escova=None)], prof=.40)
    luz.desalinha(b, 1.8, 3)
    L = luz.degrade(c, .85)
    # o metal sai do escuro: primeiro só o neon, depois o estúdio
    luz.acende(c, L, lambda t: .16 * A.suave(A.faixa(t, T_ESTALO - .02, T_ESTALO + .2)) + .70 * A.suave(A.faixa(t, 2.2, 3.5)))
    luz.acende(c, P, lambda t: .06 + .54 * A.suave(A.faixa(t, T_ESTALO - .04, T_ESTALO + .25)) + .40 * A.suave(A.faixa(t, 2.2, 3.4)))

    plasma = [tubos.mat_plasma(n, k, 16) for n, k in (("plasma_vermelho", VERM), ("plasma_azul", AZUL), ("plasma_magenta", MAG), ("plasma_ciano", CIANO))]
    bulbo = tubos.mat_bulbo()
    # o N do bloco e as letras do nome são de neon; os N/E/W/S de metal só guardam a posição
    b.o["N"].hide_render = True
    cam_N = tubos.contorno_letra("N", "Bold", recuo=.045, raio=.03)
    Ncx = [p - (b.o["N"]["larg"] / 2, .5) for p in cam_N]
    base = b.base["N"]
    mundo = b.raiz.matrix_basis

    # ------------------------------------------------ o túnel e a rota da câmera pela janela do N
    def janela(i, jan=(-.10, -.29)):
        s, g = 1 + CRESCE * i, math.radians(GIRO) * i
        x, z = s * (jan[0] * math.cos(g) + jan[1] * math.sin(g)), s * (-jan[0] * math.sin(g) + jan[1] * math.cos(g))
        return mundo @ Vector((base.x + x, base.y - .18 - PASSO * i, base.z + z))

    def indice(t):
        """Em que quadro (contínuo) a câmera está."""
        return 1.0 + (NQ + .4) * A.vai_vem(A.faixa(t, .06, T_RECUA + .10), 1.9)

    passa = []
    for i in range(NQ):
        t = 0.0
        while indice(t) < i + .15 and t < T_RECUA:
            t += .004
        passa.append(t)
    for i in range(NQ):
        o = tubos.neon(c, f"N{i:02d}", Ncx, plasma[(0, 1, 2, 3)[i % 4]], bulbo, raio=.034 if i == 0 else .026, seg=10, pai=b.raiz)
        liga = .03 if i == 0 else passa[i] - .03
        fecha = T_RECUA + .02 + (NQ - 1 - i) * .010              # os da frente recolhem primeiro
        fim = lambda t, f=fecha: A.entra(A.faixa(t, f, f + .29), 2.2)
        A.anima(o, "location", lambda t, i=i, fim=fim: (base.x, base.y - .18 - PASSO * i * (1 - fim(t)), base.z), DUR)
        A.anima(o, "scale", lambda t, i=i, fim=fim: (1 + CRESCE * i * (1 - fim(t)),) * 3, DUR)
        A.anima(o, "rotation_euler", lambda t, i=i, fim=fim: (0, math.radians(GIRO) * i * (1 - fim(t)), 0), DUR)
        if i == 0:
            A.anima(o, '["liga"]', lambda t: pisca(t, .03) * (.50 + .45 * A.suave(A.faixa(t, 1.2, 1.6)) + 2.2 * A.queda(t - T_ESTALO, .16) + .9 * A.queda(t - 5.50, .16)), DUR)
        else:
            A.anima(o, '["liga"]', lambda t, liga=liga, i=i: (.42 * pisca(t, liga, i) if t < liga + .2 else .42) * (1 - A.faixa(t, T_ESTALO - .03, T_ESTALO + .10)), DUR)
        A.anima(o, '["frente"]', lambda t, liga=liga, i=i: 1.2 * A.faixa(t, liga, liga + (.24 if i == 0 else .16)), DUR)
        if i:
            for q in (o, *o.children):
                A.visivel(q, [(0, False), (max(.01, liga - .01), True), (T_ESTALO + .12, False)])

    # ------------------------------------------------ E W S em neon, no tempo do teletipo
    for k, ch, t0 in (("e", "E", 2.88), ("w", "W", 3.45), ("s", "S", 3.82)):
        o = b.nome[k]
        o.hide_render = True
        h = next(q[4] for q in b.P["nome"] if q[0] == k)
        cs = [p * h - (o["larg"] / 2, h / 2) for p in tubos.contorno_letra(ch, "Demi", recuo=.045, raio=.03)]
        n = tubos.neon(c, f"neon_{ch}", cs, plasma[0], bulbo, raio=.026, seg=10, pai=b.raiz)
        n.location = b.base["n_" + k]
        A.anima(n, '["liga"]', lambda t, t0=t0, k=k: pisca(t, t0, ord(k)) * (1 + .45 * sum(A.queda(t - q, .05) for q in TELETIPO if t >= q > t0) + .9 * A.queda(t - 5.50, .16)), DUR)
        A.anima(n, '["frente"]', lambda t, t0=t0: 1.2 * A.sai(A.faixa(t, t0, t0 + .38), 2), DUR)

    # ------------------------------------------------ ondas: o N se propaga para fora do quadro, como em 2004
    kf = Vector((.10, -9.2, .08))
    for j, t0 in enumerate((3.30, 3.45, 3.57, 3.71, 4.44, 4.58, 4.83, 4.95, 5.07)):
        o = tubos.neon(c, f"Onda{j}", Ncx, plasma[(1, 2, 3, 0)[j % 4]], bulbo, raio=.013, seg=10)
        ini = mundo @ Vector((base.x, base.y - .22, base.z))

        vida = min(.80, 5.62 - t0)                             # a última onda se apaga no toque final, e a assinatura fica limpa

        def anda(t, t0=t0, vida=vida):
            return A.faixa(t, t0, t0 + vida)
        A.anima(o, "location", lambda t, a=anda, ini=ini: tuple(ini.lerp(Vector((kf.x, kf.y - .4, kf.z)), a(t) ** 1.55)), DUR)
        A.anima(o, "scale", lambda t, a=anda: (1 + 2.4 * a(t) ** 1.15,) * 3, DUR)
        A.anima(o, "rotation_euler", lambda t, a=anda, s=(1 if j < 4 else -1): (0, mundo.to_euler().y + s * math.radians(16) * a(t) ** 1.3, 0), DUR)
        A.anima(o, '["liga"]', lambda t, a=anda: .60 * (1 - .45 * a(t)) * (1 - A.suave(A.faixa(a(t), .50, .82))), DUR)      # apaga antes de chegar à lente
        for q in (o, *o.children):
            A.visivel(q, [(0, False), (t0, True), (t0 + (.84 if q is o else .58) * vida, False)])      # o vidro sai antes: apagado, viraria fumaça na frente do nome

    # a luz que o neon joga no metal
    def em(k, d):
        return tuple(b.mundo(k) + Vector(d))
    ln = c.area("Luz N", em("N", (0, -.75, 0)), em("N", (0, 5, 0)), (.9, .9), 60, VERM)
    A.anima(ln.data, "energy", lambda t: 60 * pisca(t, .02) * (.8 + 2.4 * A.queda(t - T_ESTALO, .22) + .8 * A.queda(t - 5.5, .2)), DUR)
    ls = c.area("Luz EWS", em("n_w", (0, -.6, 0)), em("n_w", (0, 5, 0)), (1.6, .6), 34, VERM)
    A.anima(ls.data, "energy", lambda t: 34 * (pisca(t, 2.88) * .4 + pisca(t, 3.45) * .3 + pisca(t, 3.82) * .3), DUR)
    la = c.area("Luz azul", (-3.2, -2.0, -1.2), (0, .5, 0), (1.2, 2.0), 150, AZUL)
    A.anima(la.data, "energy", lambda t: 150 * A.suave(A.faixa(t, T_ESTALO - .02, T_ESTALO + .12)) * (1 - .55 * A.suave(A.faixa(t, 2.6, 3.6))), DUR)
    c.area("Luz azul tras", (3.6, 3.2, -1.0), (0, 0, 0), (1.0, 3.0), 260, AZUL)

    # ------------------------------------------------ câmera: parafuso, estalo elástico, macro no metal, assenta
    c.camera(24, f=.9)
    n0 = b.mundo("N")
    p_fim = janela(indice(T_RECUA + .10))
    kp = [(T_RECUA, tuple(p_fim)), (T_ESTALO + .01, (-2.75, -2.55, -1.35)), (2.30, (-1.15, -3.0, -1.05)), (2.95, (.75, -4.9, -.40)), (3.85, tuple(kf)), (DUR, (.10, -8.85, .05))]
    ka = [(T_RECUA, tuple(n0)), (T_ESTALO + .01, (-.85, 0, .22)), (2.30, (-.10, 0, .42)), (2.95, (.45, 0, .30)), (3.85, (0, 0, .02)), (DUR, (0, 0, 0))]

    def pos(t):
        if t < T_RECUA:
            return tuple(janela(indice(t)))
        if t < T_ESTALO + .01:                                    # o elástico: solta devagar e bate
            x = A.entra(A.faixa(t, T_RECUA, T_ESTALO + .01), 2.4)
            return A.mix(tuple(janela(indice(t))), kp[1][1], x)
        return A.spline(t, kp[1:])

    def alvo(t):
        if t < T_ESTALO + .01:
            x = A.suave(A.faixa(t, T_RECUA, T_ESTALO + .01))
            return A.mix(tuple(janela(0, (-.04, -.12))), ka[1][1], x)
        return A.spline(t, ka[1:])
    c.anima_camera(pos, alvo, lambda t: A.mix(-GIRO * indice(t) * .8, 0, A.suave(A.faixa(t, T_RECUA, T_ESTALO))) + A.trilha(t, [(T_RECUA, 0), (T_ESTALO, 9), (3.85, 0)]),
                   foco=lambda t: A.mix(tuple(n0), alvo(t), A.suave(A.faixa(t, 1.0, 1.45))),
                   lente=lambda t: A.trilha(t, [(0, 21), (T_RECUA, 21), (T_ESTALO, 30), (2.6, 35), (3.85, 44), (DUR, 44)]),
                   fstop=lambda t: A.trilha(t, [(0, .8), (1.2, .8), (T_ESTALO, 1.1), (2.6, .8), (3.8, .36)]), treme=.010)
    c.recentra(3.4, 4.6, dx=.02, dy=.02)
    return c
