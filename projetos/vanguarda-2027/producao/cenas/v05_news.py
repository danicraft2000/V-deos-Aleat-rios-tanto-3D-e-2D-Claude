"""05 · VANGUARDA NEWS — "Plasma"

Neon de verdade: vidro dobrado a fogo, gás apagado (cinza leitoso) e a descarga correndo dentro
do tubo com a cabeça mais quente que o corpo. A câmera recua por um túnel de Ns vermelhos e azuis
que acendem um a um; o túnel sanfona e vira UM N, encaixado no VAN. O metal só existe porque o
neon o ilumina. E-W-S riscam no ritmo do teletipo da trilha original.
"""
import math

from vg import anim as A
from vg import efeitos as E
from vg import luz, tubos
from vg import materiais as M
from vg.bloco import Bloco
from vg.cena import Cena

DUR = 6.7
AUDIO = (27.33, 6.67)
STORY = [.35, 1.0, 1.6, 2.3, 3.4, 4.1, 6.0]
VERM, AZUL = (1.0, .035, .02), (.03, .10, 1.0)
TELETIPO = [2.88, 3.30, 3.45, 3.57, 3.71, 3.82, 3.95, 4.08, 4.20, 4.44, 4.58, 4.83, 4.95, 5.07, 5.45]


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
    c.pos.update(bloom=.55, limiar=1.1, tam=.68, vinheta=.30, dispersao=.012)
    P = luz.estudio(c, frente=.10, lateral=2.2, topo=1.2, amb=.10, cor_e=(1, .5, .5), cor_d=(.45, .6, 1))
    face = M.aluminio("face", rug=.21, aniso=.55, escova="x", riscos=.25)
    b = Bloco(c, "news", [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.16, aniso=0, escova=None)], prof=.40)
    luz.desalinha(b, 1.8, 3)
    L = luz.degrade(c, .85)
    # o metal sai do escuro: primeiro só o neon, depois o estúdio
    luz.acende(c, L, lambda t: .0 + 1.0 * A.suave(A.faixa(t, 1.9, 3.4)))
    luz.acende(c, P, lambda t: .10 + .90 * A.suave(A.faixa(t, 1.7, 3.2)))

    plasma_v, plasma_a = tubos.mat_plasma("plasma_vermelho", VERM, 16), tubos.mat_plasma("plasma_azul", AZUL, 16)
    bulbo = tubos.mat_bulbo()
    # o N do bloco e as letras do nome são de neon; os N/E/W/S de metal só guardam a posição
    b.o["N"].hide_render = True
    cam_N = tubos.contorno_letra("N", "Bold", recuo=.045, raio=.03)
    Ncx = [p - (b.o["N"]["larg"] / 2, .5) for p in cam_N]
    base = b.base["N"]

    # ------------------------------------------------ túnel: 15 quadros de N que sanfonam
    NT_ = 15
    for i in range(NT_):
        cor, pl = (VERM, plasma_v) if i % 2 == 0 else (AZUL, plasma_a)
        o = tubos.neon(c, f"N{i:02d}", Ncx, pl, bulbo, raio=.034, seg=10, pai=b.raiz)
        dist = -.62 * i
        liga = .02 + i * .085
        fecha = 1.12 + (NT_ - 1 - i) * .028              # os da frente recolhem primeiro

        def loc(t, dist=dist, fecha=fecha):
            x = A.sai(A.faixa(t, fecha, fecha + .55), 3)
            return (base.x, base.y - .18 + dist * (1 - x), base.z)
        A.anima(o, "location", loc, DUR)
        A.anima(o, "scale", lambda t, i=i, fecha=fecha: (1 + .17 * i * (1 - A.sai(A.faixa(t, fecha, fecha + .55), 3)),) * 3, DUR)
        A.anima(o, "rotation_euler", lambda t, i=i, fecha=fecha: (0, math.radians(7.5) * i * (1 - A.sai(A.faixa(t, fecha, fecha + .55), 3)), 0), DUR)
        apaga = 0.0 if i == 0 else 1.0
        A.anima(o, '["liga"]', lambda t, liga=liga, fecha=fecha, apaga=apaga, i=i:
                .75 * pisca(t, liga, i) * (1 - apaga * A.suave(A.faixa(t, fecha + .16, fecha + .46)))
                * (1.0 if i else (1 + .33 * A.suave(A.faixa(t, 1.2, 1.7)) + 1.6 * A.queda(t - 1.75, .22) * (t >= 1.75))), DUR)
        A.anima(o, '["frente"]', lambda t, liga=liga: 1.2 * A.faixa(t, liga, liga + .30), DUR)
        if i:
            for q in (o, *o.children):
                A.visivel(q, [(0, True), (fecha + .66, False)])

    # ------------------------------------------------ E W S em neon, no tempo do teletipo
    for k, ch, t0 in (("e", "E", 2.88), ("w", "W", 3.45), ("s", "S", 3.82)):
        o = b.nome[k]
        o.hide_render = True
        h = b.alt * 0 + next(q[4] for q in b.P["nome"] if q[0] == k)
        cs = [(p - (0, 0)) * h for p in tubos.contorno_letra(ch, "Demi", recuo=.045, raio=.03)]
        cs = [p - (o["larg"] / 2, h / 2) for p in cs]
        n = tubos.neon(c, f"neon_{ch}", cs, plasma_v, bulbo, raio=.026, seg=10, pai=b.raiz)
        n.location = b.base["n_" + k]
        A.anima(n, '["liga"]', lambda t, t0=t0, k=k: pisca(t, t0, ord(k)) * (1 + .45 * sum(A.queda(t - q, .05) for q in TELETIPO if t >= q > t0)), DUR)
        A.anima(n, '["frente"]', lambda t, t0=t0: 1.2 * A.sai(A.faixa(t, t0, t0 + .38), 2), DUR)

    # a luz que o neon joga no metal
    Rm = b.raiz.matrix_basis
    ln = c.area("Luz N", tuple(b.mundo("N") + __import__("mathutils").Vector((0, -.75, 0))), tuple(b.mundo("N") + __import__("mathutils").Vector((0, 5, 0))), (.9, .9), 60, VERM)
    ln.visible_camera = False
    A.anima(ln.data, "energy", lambda t: 60 * pisca(t, .02) * (.8 + 1.2 * A.queda(t - 1.75, .25) * (t >= 1.75)), DUR)
    ls = c.area("Luz EWS", tuple(b.mundo("n_w") + __import__("mathutils").Vector((0, -.6, 0))), tuple(b.mundo("n_w") + __import__("mathutils").Vector((0, 5, 0))), (1.6, .6), 34, VERM)
    A.anima(ls.data, "energy", lambda t: 34 * (pisca(t, 2.88) * .4 + pisca(t, 3.45) * .3 + pisca(t, 3.82) * .3), DUR)
    la = c.area("Luz azul", (-3.2, -2.0, -1.2), (0, .5, 0), (1.2, 2.0), 130, AZUL)
    A.anima(la.data, "energy", lambda t: 130 * (pisca(t, .1) * (1 - .55 * A.suave(A.faixa(t, 1.5, 2.6)))), DUR)
    lt = c.area("Luz azul tras", (3.6, 3.2, -1.0), (0, 0, 0), (1.0, 3.0), 260, AZUL)

    # quadros que passam varrendo a tela como em 2004 (agora com foco raso)
    for j, (t0, z, cor, pl) in enumerate(((3.30, -1, AZUL, plasma_a), (4.44, 1, VERM, plasma_v))):
        o = tubos.neon(c, f"Passa{j}", [p * 3.6 for p in Ncx], pl, bulbo, raio=.05, seg=10)
        A.anima(o, "location", lambda t, t0=t0, s=z: (A.mix(-9 * s, 9 * s, A.faixa(t, t0 - .15, t0 + 1.0)), -5.2, .3 * s), DUR)
        o.rotation_euler = (0, math.radians(-17.5), 0)
        o["liga"] = .5
        for q in (o, *o.children):
            A.visivel(q, [(0, False), (t0 - .15, True), (t0 + 1.0, False)])

    # ------------------------------------------------ câmera: recua pelo túnel (saindo do N), inclina e assenta
    c.camera(30, f=.16)
    nw = b.mundo("N")
    kp = [(0, (nw.x + .02, -.9, nw.z - .02)), (.75, (nw.x - .10, -6.2, nw.z - .10)), (1.35, (nw.x - .9, -11.4, nw.z - .8)),
          (2.0, (-1.9, -10.2, -1.2)), (3.4, (-1.0, -9.4, -.5)), (6.7, (.25, -9.0, .15))]
    ka = [(0, (nw.x, 3, nw.z)), (.75, (nw.x, 2, nw.z)), (1.35, (nw.x * .55, 0, nw.z * .55)), (2.0, (.1, 0, .25)), (3.4, (.05, 0, .05)), (6.7, (0, 0, 0))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka),
                   lambda t: A.trilha(t, [(0, 34), (1.45, -10), (2.3, -4), (6.7, 0)]),
                   foco=lambda t: A.mix((nw.x, -1.2, nw.z), (0, -.1, 0), A.suave(A.faixa(t, 1.0, 1.8))),
                   lente=lambda t: A.trilha(t, [(0, 22), (.8, 24), (2.2, 42), (6.7, 44)]),
                   fstop=lambda t: A.trilha(t, [(0, .30), (1.6, .30), (2.6, .34)]), treme=.012)
    return c
