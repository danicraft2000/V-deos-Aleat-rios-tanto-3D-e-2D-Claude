"""14 · ATELIÊ: um livro pop-up se abre em camadas de papel e as letras se levantam da página."""
from nucleo.base import *
from nucleo.letras import _malha
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'ATELIÊ'


def suavizado(pts):
    """Polígono suave fechado (Catmull-Rom -> Bézier)."""
    v = [Vector(p) for p in pts]
    n = len(v)
    return [(v[i], v[i] + (v[(i + 1) % n] - v[i - 1]) / 6, v[(i + 1) % n] - (v[(i + 2) % n] - v[i]) / 6, v[(i + 1) % n]) for i in range(n)]


def reto(pts):
    v = [Vector(p) for p in pts]
    return [(a, a.lerp(b, 1 / 3), a.lerp(b, 2 / 3), b) for a, b in zip(v, v[1:] + v[:1])]


def montar():
    c = Cena(4.8, 14)
    c.mundo_cor((.055, .060, .065), 1)
    r = np.random.default_rng(14)
    # folhas recortadas: do azul da noite, na frente, ao âmbar, no fundo
    tons = ['#0E2F3B', '#17505C', '#3E7F7C', '#D9A06B', '#E9784E', '#F2A65A', '#F7CF8E']
    for i, h in enumerate(tons):
        m = mt.papel(f'papel{i}', cor(h), .30 if i > 2 else .14)
        fr = 1 - i * .085
        n = 15
        furo = []
        for k in range(n):
            a = 2 * math.pi * k / n
            rr = 1 + .17 * math.sin(3 * a + i * 1.7) + .11 * math.sin(5 * a + i * 2.9) + r.uniform(-.05, .05)
            furo.append((math.cos(a) * 3.45 * fr * rr + .15 * math.sin(i * 2), 1.02 + math.sin(a) * 1.72 * fr * rr))
        W = 7.5
        me = _malha([reto([(-W, -2.5), (W, -2.5), (W, 6), (-W, 6)]), suavizado(furo[::-1])], .035, .006, 1)
        me.materials.append(m)
        o = c.ligar(me, f'folha{i}')
        y = .95 + i * .62
        c.animar(o, (lambda i, y: lambda t: dict(loc=((1 if i % 2 else -1) * 6.0 * (1 - freia((t + .35 - i * .05) / 1.25, 3)), y, 0),
                                                 rot=(0, 0, math.radians((1 if i % 2 else -1) * 16 * (1 - freia((t + .35 - i * .05) / 1.3, 3))))))(i, y))
    fundo = placa(c, 16, 9, mt.papel('fundo', cor('#F6B455'), .5), (0, 5.6, 1.5))
    c.area((0, 7.4, 1.0), (0, 0, 1.0), 520, 5, (1, .60, .28))
    # página do livro
    pag = mt.papel('pagina', cor('#F3E8D3'), .0, plana=True)
    # as duas páginas mergulham na dobra do livro, à frente das letras
    dobra = -1.02
    ys = np.unique(np.r_[-10, np.linspace(dobra - .9, dobra + .7, 90), 10])
    zs = -.17 * np.exp(-np.abs(ys - dobra) / .15) * np.where(np.abs(ys - dobra) < 1.2, 1, 0) + np.where(ys < dobra, .012, 0) * (1 - np.exp(-np.abs(ys - dobra) / .3))
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(ys) - 1)]
    livro = malha(c, [(x, y, z) for y, z in zip(ys, zs) for x in (-10, 10)], faces, pag, 'livro')
    livro.data.polygons.foreach_set('use_smooth', [True] * len(faces))
    # letras em papel empilhado: riscos finos nas laterais mostram as folhas coladas
    pl, n, p = mt.novo('empilhado')
    v = n.coord()
    fio = n.conta('PINGPONG', n.conta('MULTIPLY', n('SeparateXYZ', Vector=v).outputs[1], 48.0), 1.0)
    n.poe(p.inputs['Base Color'], n.mistura(n.conta('MULTIPLY', n.faixa(fio, .0, .35, 1, 0), .5), cor('#F6EBD8'), cor('#A88B66')))
    p.inputs['Roughness'].default_value = .9
    n.poe(p.inputs['Normal'], n.relevo(n.conta('ADD', n.conta('MULTIPLY', fio, .7), n.conta('MULTIPLY', n.tex('grao', v, .6), .5)), .30, .008))
    t = Titulo(c, PROGRAMA, pl, mt.papel('base', cor('#E4633F'), 0), mt.papel('nome', cor('#FBF3E2'), 0), prof=.34, chanfro=.008)
    # atrás da frente creme, duas folhas um pouco maiores fazem contorno, como em arte de papel recortado
    for desl, y, tom in ((.020, -.125, '#E4633F'), (.040, -.085, '#1F6670')):
        r_, fs, _ = texto3d(c, FB, NOME, mt.papel('contorno' + tom[1:], cor(tom), 0), 1.0, .032, .003, desloc=desl, seg=1)
        for o, f in zip(t.letras, fs):
            f.parent, f.location = o, (0, y, 0)
        bpy.data.objects.remove(r_)
    for i, o in enumerate(t.letras):
        b = Vector(o.location)
        t0 = .95 + .16 * i
        c.animar(o, (lambda b, t0: lambda u: dict(loc=(b.x, b.y, b.z), rot=(math.radians(-91) * (1 - mola((u - t0) / .95, 1.05, 4.6)), 0, 0)))(b, t0))
    bb = Vector(t.base.location)
    c.animar(t.base, lambda u: dict(loc=bb, esc=(1, 1, max(.02, mola((u - .62) / .8, 1.0, 5.5)))))
    gp = Vector(t.grupo_prog.location)
    c.animar(t.grupo_prog, lambda u: dict(loc=(gp.x, gp.y, gp.z), esc=tuple([max(.001, mola((u - 1.55) / .7, 1.0, 5.5))] * 3)))
    # passarinhos de dobradura
    for k, (tom, x0, y0, z0, vel, fa) in enumerate((('#F3E8D3', -4.6, -.9, 1.5, 2.0, 0), ('#F2A65A', -6.0, .7, 2.05, 2.15, 2), ('#E9784E', 5.4, .45, 2.15, -1.75, 4))):
        mp = mt.papel(f'ave{k}', cor(tom), .25)
        sg = 1 if vel > 0 else -1
        ave = c.vazio('ave')
        corpo = malha(c, [(.42 * sg, 0, .10), (-.05 * sg, .0, -.12), (-.40 * sg, 0, .16), (.02 * sg, 0, .06)], [(0, 1, 2, 3)], mp, 'corpo')
        corpo.parent = ave
        for lado_ in (1, -1):
            asa = malha(c, [(.16 * sg, 0, .05), (-.16 * sg, 0, .03), (-.20 * sg, lado_ * .46, .02), (.05 * sg, lado_ * .30, .03)], [(0, 1, 2, 3)], mp, 'asa')
            asa.parent = ave
            c.animar(asa, (lambda lado_, fa: lambda u: dict(rot=(lado_ * (.25 + .62 * math.sin(11 * u + fa)), 0, 0)))(lado_, fa))
        c.animar(ave, (lambda x0, y0, z0, vel, fa: lambda u: dict(loc=(x0 + vel * u, y0 + .25 * math.sin(1.2 * u + fa), z0 + .10 * math.sin(11 * u + fa + 2.6) + .16 * math.sin(1.5 * u + fa)),
                                                                   rot=(.10 * math.sin(1.5 * u), 0, .15 * math.sin(1.2 * u + fa))))(x0, y0, z0, vel, fa))
    c.area((-4.6, -4.6, 4.9), (0, 0, .7), 960, 1.7, (1, .93, .82))
    c.area((5, -3, 2.4), (0, 0, .7), 40, 2, (.60, .84, 1))
    s = Centelha(c, .185, 46)
    s.animar(voo([(0, (.4, 5.1, 1.2)), (1.0, (-.7, 3.2, 1.45)), (1.9, (.4, .95, 1.9))], t.pouso(.185), 2.75))
    s.intensidade(lambda u: mix(2.4, 1, passo(u, .8, 2.6)) + lampejo(u, 2.75, 1.3))

    def cam(u):
        k = passo(u, .2, 2.8)
        return dict(pos=caminho([(0, (.55, -3.6, 1.35)), (2.8, (0, -6.75, 1.25)), (4.8, (0, -6.35, 1.18))], u), alvo=vmix((-.1, 3.0, 1.15), (0, 0, .82), k),
                    foco=vmix((0, 2.2, 1.2), (0, -.2, .8), passo(u, .6, 2.3)), lente=mix(38, 44, k), f=mix(4.0, 5.6, k), giro=mix(-2, 0, k))
    c.camera(cam, .09)
    c.calmos = [(3.2, 4.8)]
    c.pos.update(bloom=.05, exposicao=.05, saturacao=1.2)
    return c
