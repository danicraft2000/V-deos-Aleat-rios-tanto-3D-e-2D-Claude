"""01 · ABERTURA: a primeira luz do dia nasce atrás de uma duna e encontra a marca."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'ABERTURA'


def areia():
    m, n, p = mt.novo('areia', True)
    v = n.coord()
    g = n.ruido(v, 260, 3, .7)
    c = n.mistura(n.ruido(v, 1.3, 5), (.60, .36, .20, 1), (.42, .23, .12, 1))
    c = n.mistura(n.faixa(g, .55, .75), c, (.80, .58, .38, 1))
    n.poe(p.inputs['Base Color'], c)
    b = n('TexVoronoi', Vector=v, Scale=150.0)                       # grãos que faíscam
    f = n.faixa(n('SeparateColor', Color=b.outputs['Color']).outputs[0], .975, .99)
    n.poe(p.inputs['Roughness'], n.misturaf(f, .92, .12))
    n.poe(p.inputs['Normal'], n.relevo(g, .45, .006))
    return m


def duna(x, y):
    X, Y = np.meshgrid(x, y)
    crista = 5.6 + .9 * np.sin(.30 * X + .6) + .3 * np.sin(.71 * X)
    d = Y - crista
    z = .95 * np.where(d < 0, np.exp(-(d / 2.3) ** 2), np.exp(-(d / 1.1) ** 2)) * (1 + .22 * np.sin(.24 * X + 1))
    z += .55 * np.exp(-((Y - 13 - 1.5 * np.sin(.17 * X)) / 3.0) ** 2) + .05 * np.sin(.55 * X + .8) * np.cos(.4 * Y)
    w = .55 * np.sin(.9 * X + 1.7 * np.sin(.5 * Y)) + .30 * np.sin(2.3 * X + .9 * Y) + .12 * np.sin(6.1 * X - 2 * Y)
    fase = 2 * np.pi * (Y * .98 + X * .12 + .16 * w) / .165
    forca = .55 + .45 * np.sin(.8 * X + .6 * np.sin(1.1 * Y)) * np.cos(.7 * Y)
    z += .0125 * forca * (np.sin(fase) + .35 * np.sin(2 * fase + .9)) * (Y < 9)
    # areia acumulada no pé das letras
    z += .10 * np.exp(-((np.abs(X) - 1.45).clip(0) / .30) ** 2 - ((Y + .02) / .36) ** 2)
    return z


def montar():
    c = Cena(7.5, 1)
    x = np.r_[-40 + 34 * np.linspace(0, 1, 70)[:-1] ** .55, np.arange(-6, 6, .0145), 6 + 34 * np.linspace(0, 1, 70) ** 1.8]
    y = np.r_[np.arange(-7, 3.2, .0145), 3.2 + 36 * np.linspace(0, 1, 190)[1:] ** 1.6]
    grade(c, x, y, duna(x, y), areia(), 'duna')
    t = Titulo(c, '', mt.metal('ouro_rosa', (.96, .56, .34, 1), .15, .05, 0, mancha=(.88, .44, .24, 1), ondula=.014), prof=.42, chanfro=.03, pos=(0, 0, -.06))
    r, _, _ = texto3d(c, FD, MARCA['assinatura'].upper(), mt.latao(.24), .19, .08, .010, largura=2.44, seg=2)
    r.location = (.065, -1.60, .03)
    s = Centelha(c, .19, 60)
    p = t.pouso(.19)
    s.animar(voo([(0, (6.4, 8.6, -.9)), (1.0, (5.4, 7.6, .25)), (2.4, (3.4, 5.4, 1.55)), (3.7, (1.5, 2.2, 2.35))], p, 4.75, .7))
    s.intensidade(lambda t: mix(mix(0, 20, passo(t, .1, 1.7)), 1, passo(t, 2.2, 4.6)) + lampejo(t, 4.75, 2.2, .5))
    c.mundo_degrade([(-1, (.004, .007, .010)), (-.03, (.05, .035, .03)), (.012, (1.05, .40, .13)), (.055, (.46, .22, .13)), (.13, (.105, .135, .155)),
                         (.30, (.026, .080, .115)), (.65, (.009, .034, .056)), (1, (.004, .014, .026))], 1, estrelas=1.6, nuvens=.50, cor_nuvem=(.80, .30, .17))
    c.forca_mundo(lambda t: mix(.22, 1.0, passo(t, .2, 4.6)))
    fr = c.area((-5, -6, 3.2), (0, 0, .5), 0, 4, LUZ_FRIA)
    c.animar_valor(fr.data, 'energy', lambda t: mix(26, 95, passo(t, 1.8, 4.8)))

    def cam(t):
        k = passo(t, .7, 5.1)
        return dict(pos=caminho([(0, (-1.9, -3.35, .34)), (1.6, (-1.55, -3.6, .40)), (5.2, (.05, -7.0, .98)), (7.5, (.12, -6.55, .94))], t),
                    alvo=vmix((-.2, 1.5, .24), (0, 0, .60), k), foco=vmix((-1.2, -1.4, .1), (0, -.2, .5), passo(t, .6, 2.6)),
                    lente=mix(38, 44, k), f=mix(3.2, 9, passo(t, 1, 5)))
    c.camera(cam, .09)
    c.calmos = [(5.4, 7.5)]
    c.pos.update(bloom=.075, risco=.05, raios=.10, entra=.5, vinheta=.38, exposicao=.28)
    return c
