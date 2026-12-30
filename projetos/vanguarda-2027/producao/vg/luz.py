"""Kits de iluminação de estúdio. Metal polido só parece real pelo que reflete: aqui cada
painel é um softbox com queda suave, invisível para a câmera e visível nos reflexos.

`estudio`  -> rebatedores grandes e distantes (recortes, topo, preenchimento)
`degrade`  -> três fontes pequenas e PRÓXIMAS: são elas que criam o degradê claro->escuro
              dentro de cada letra, marca registrada do metal de 2004
`varre`    -> faz uma dessas fontes atravessar o bloco (o "brilho que corre")
"""
import math
import random

from . import anim


def estudio(c, dist=14.0, frente=.35, lateral=9.0, topo=4.0, contra=0.0, cor_e=(1, .95, .88), cor_d=(.72, .86, 1),
            cor_f=(.93, .97, 1), hdri="studio_small_09", amb=.35, rot=2.2, fundo=(0, 0, 0), espelho=(0, 0)):
    """Rebatedor grande em degradê atrás da câmera + recortes laterais + faixa de topo."""
    c.mundo(hdri, amb, rot=rot, fundo=fundo)
    ex, ez = espelho
    P = {}
    P["frente"] = c.painel("Rebatedor", (ex - dist * .30, -dist, ez + dist * .16), (0, 0, 0), (dist * .95, dist * .8),
                           frente, cor_f, borda=.5)
    P["faixa"] = c.painel("Faixa", (ex + dist * .16, -dist * .92, ez - dist * .20), (0, 0, 0), (dist * .9, dist * .10),
                          frente * 1.6, cor_f, borda=.45)
    P["topo"] = c.painel("Topo", (0, -dist * .18, dist * .5), (0, 0, 0), (dist * .75, dist * .12), topo, (1, 1, 1))
    P["esq"] = c.painel("Recorte E", (-dist * .5, dist * .16, .6), (0, 0, 0), (dist * .07, dist * .55), lateral, cor_e)
    P["dir"] = c.painel("Recorte D", (dist * .5, dist * .12, 0), (0, 0, 0), (dist * .07, dist * .55), lateral, cor_d)
    if contra:
        P["contra"] = c.painel("Contra", (0, dist * .5, -dist * .1), (0, 0, 0), (dist * .8, dist * .25), contra, cor_d)
    return P


def degrade(c, k=1.0, cores=((1, .96, .90), (.80, .90, 1), (1, 1, 1)), centro=(0, 0, 0), esc=1.0, pai=None):
    """Três fontes próximas da face. Devolve [chave, preenchimento, canto]."""
    cx, cy, cz = centro
    e = esc

    def p(x, y, z):
        return (cx + x * e, cy + y * e, cz + z * e)
    L = [c.area("Chave", p(-2.6, -4.2, 2.6), p(-.8, 0, .6), (1.2 * e, .8 * e), 215 * k * e * e, cores[0]),
         c.area("Preenche", p(2.8, -3.6, -1.8), p(1.0, 0, -.6), (1.0 * e, .8 * e), 125 * k * e * e, cores[1]),
         c.area("Canto", p(3.4, -5.2, 3.2), p(1.6, 0, 1.0), (.8 * e, .8 * e), 95 * k * e * e, cores[2])]
    if pai:
        for o in L:
            o.parent = pai
    return L


def varre(c, t0, t1, de=(-7, -4.2, 1.6), ate=(7, -4.2, -.6), forca=260, cor=(1, 1, 1), tam=(.5, 4.0), giro=-18,
          curva=None, nome="Varredura"):
    """Um tubo de luz estreito atravessa o bloco: o reflexo corre letra por letra."""
    o = c.area(nome, de, (de[0], 0, de[2]), tam, forca, cor)
    base = o.rotation_euler.copy()
    o.rotation_euler = (base.x, math.radians(giro), base.z)
    curva = curva or anim.suave
    anim.anima(o, "location", lambda t: anim.mix(de, ate, curva(anim.faixa(t, t0, t1))), c.dur, c.fps)
    anim.anima(o.data, "energy", lambda t: forca * math.sin(math.pi * anim.lim(anim.faixa(t, t0 - .15, t1 + .15))) ** .5
               if t0 - .15 < t < t1 + .15 else 0.0, c.dur, c.fps)
    return o


def desalinha(bloco, graus=1.4, semente=4):
    """Microdesalinhamento de cada peça: cada letra passa a refletir um pedaço diferente do estúdio."""
    r = random.Random(semente)
    for k, o in bloco.todas().items():
        o["dx"] = math.radians(r.uniform(-graus, graus))
        o["dz"] = math.radians(r.uniform(-graus, graus))
        o.rotation_euler = (o["dx"], 0, o["dz"])


def acende(c, luzes, func):
    """func(t) multiplica a energia nominal de lâmpadas (area/spot/ponto) ou painéis."""
    for o in (luzes.values() if isinstance(luzes, dict) else luzes):
        if o.type == "LIGHT":
            e = o.data.energy
            anim.anima(o.data, "energy", lambda t, e=e: e * func(t), c.dur, c.fps)
        else:
            c.forca_painel(o, func)
