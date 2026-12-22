"""Materiais básicos (metal pintado, concreto, folha, vidro...). Desgaste controlado por parâmetros."""
from .nos import No, srgb

_cache = {}


def _guarda(f):
    def g(*a, **k):
        ch = (f.__name__,) + a + tuple(sorted(k.items()))
        if ch not in _cache:
            _cache[ch] = f(*a, **k)
        return _cache[ch]
    return g


def limpa_cache():
    _cache.clear()


@_guarda
def aco(cor='#d2451e', desbote=.15, ferrugem=.0, rug=.45):
    """aço pintado: desbote do sol, sujeira escorrida e pontos de ferrugem."""
    g = No('aco_' + cor)
    p = g.pos()
    grande = g.ruido(p, .7, 4, .6)
    fino = g.ruido(p, 14, 5, .65)
    esc = g.ruido(g.mapa(p, (9, 9, .7)), 1.0, 4, .6)          # escorridos verticais
    c0 = srgb(cor)
    claro = tuple(min(1, x * .55 + .42 * (.30 + .5 * x) + .06) for x in c0)
    c = g.mix(g.m('MULTIPLY', g.faixa(grande, .3, .75), desbote * 1.6), c0, claro)
    c = g.mix(g.m('MULTIPLY', g.faixa(esc, .5, .85), .22 + ferrugem * .5), c, (.10, .075, .06))
    r = g.m('ADD', rug, g.m('MULTIPLY', fino, .25))
    if ferrugem > 0:
        lim = .80 - ferrugem * .38
        fr = g.faixa(g.m('ADD', g.m('MULTIPLY', fino, .55), g.m('MULTIPLY', esc, .5)), lim * .72, lim * .72 + .09)
        cf = g.mix(g.ruido(p, 40, 3), srgb('#5a2a14'), srgb('#8e4a22'))
        c = g.mix(fr, c, cf)
        r = g.mix(fr, r, (.9, .9, .9))
    b = g.bump(fino, .12, .004)
    return g.saida(g.principled(c, r, 0.0, b, coat=.12 if ferrugem < .3 else 0.0, coat_rug=.3))


@_guarda
def metal(cor='#a9adb0', rug=.42, sujo=.2, m=1.0):
    g = No('metal_' + cor)
    p = g.pos()
    a = g.ruido(p, 3, 5, .6)
    b = g.voronoi(p, 34, 'F1', 'Color')
    c = g.mix(g.m('MULTIPLY', g.faixa(a, .35, .8), sujo * 1.8), srgb(cor), (.16, .15, .14))
    c = g.mix(.10, c, b, 'OVERLAY')
    r = g.m('ADD', rug, g.m('MULTIPLY', a, .28))
    return g.saida(g.principled(c, r, m, g.bump(a, .05, .003)))


@_guarda
def pintura(cor='#e9e9e4', rug=.6, sujo=.15, relevo=.10, esc=1.0):
    """superfície pintada genérica (chapa, alvenaria lisa, plástico)."""
    g = No('pint_' + cor)
    p = g.pos()
    a = g.ruido(p, 1.3 * esc, 6, .62)
    f = g.ruido(p, 60 * esc, 4, .7)
    s = g.ruido(g.mapa(p, (5, 5, .45)), 1.0, 5, .62)
    c = g.mix(g.m('MULTIPLY', g.faixa(a, .35, .8), sujo), srgb(cor), tuple(x * .45 for x in srgb(cor)))
    c = g.mix(g.m('MULTIPLY', g.faixa(s, .52, .82), sujo * 1.2), c, (.12, .105, .085))
    return g.saida(g.principled(c, g.m('ADD', rug, g.m('MULTIPLY', a, .15)), 0.0, g.bump(f, relevo, .004)))


@_guarda
def concreto(cor='#9a968c', sujo=.4, relevo=.35):
    g = No('concreto_' + cor)
    p = g.pos()
    a = g.ruido(p, 1.1, 8, .62)
    f = g.ruido(p, 38, 6, .72)
    s = g.ruido(g.mapa(p, (6, 6, .5)), 1.0, 5, .6)
    poro = g.faixa(g.voronoi(p, 55, 'F1'), .05, .22, 1, 0)
    c0 = srgb(cor)
    c = g.mix(g.faixa(a, .25, .8), tuple(x * .72 for x in c0), tuple(min(1, x * 1.18) for x in c0))
    c = g.mix(g.m('MULTIPLY', f, .35), c, tuple(x * .55 for x in c0))
    c = g.mix(g.m('MULTIPLY', g.faixa(s, .48, .8), sujo), c, (.055, .05, .042))
    h = g.m('SUBTRACT', f, g.m('MULTIPLY', poro, .6))
    return g.saida(g.principled(c, .88, 0.0, g.bump(h, relevo, .008)))


@_guarda
def borracha(cor='#161616', rug=.75):
    g = No('borr_' + cor)
    return g.saida(g.principled(srgb(cor), rug, 0.0, g.bump(g.ruido(g.pos(), 80, 3), .1, .002)))


@_guarda
def vidro(cor='#0c1013', rug=.05):
    """vidro escuro de janela/carro (opaco e reflexivo: bem mais rápido que refração)."""
    g = No('vidro_' + cor)
    a = g.ruido(g.pos(), 1.2, 3)
    return g.saida(g.principled(srgb(cor), g.m('ADD', rug, g.m('MULTIPLY', g.faixa(a, .5, .9), .08)), 0.0,
                                g.bump(a, .015, .02), spec=.9))


@_guarda
def cromado(rug=.08):
    g = No('cromado')
    return g.saida(g.principled((.82, .83, .85), rug, 1.0))


@_guarda
def folha(cor='#4d6b2a', cor2='#6f8436', transl=.35, rug=.42, seco=0.0):
    """folha com variação por instância, nervura suave e luz atravessando."""
    g = No('folha_' + cor)
    r = g.aleat()
    a = g.ruido(g.pos(), 1.7, 3)
    f = g.m('ADD', g.m('MULTIPLY', r, .5), g.m('MULTIPLY', a, .5))
    c = g.mix(g.faixa(f, .2, .8), srgb(cor), srgb(cor2))
    if seco:
        c = g.mix(g.faixa(g.ruido(g.pos(), 2.6, 4), .62 - seco * .35, .74 - seco * .3), c, srgb('#8a6a3c'))
    v = g.atributo('sombra', 'Fac')
    c = g.mix(g.m('MULTIPLY', v, .65), c, tuple(x * .35 for x in srgb(cor)))
    d = g.principled(c, rug, 0.0, None, spec=.35)
    t = g.translucido(g.hsv(c, .485, 1.15, 1.6))
    return g.saida(g.mistura(transl, d, t))


@_guarda
def luz(cor=(1, .8, .5), forca=10.0):
    g = No('luz')
    return g.saida(g.emissao(cor, forca))
