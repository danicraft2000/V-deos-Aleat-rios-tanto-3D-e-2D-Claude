"""20 · ENCERRAMENTO: a centelha deixa a marca, toca a água e se apaga; a noite guarda a próxima alva."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'ATÉ A PRÓXIMA ALVA'
TOQUE = 3.35                                             # instante em que a centelha toca a água
PONTO = Vector((1.62, -1.95, 0))


def astros():
    """Direção, brilho e cor de cada estrela."""
    r = np.random.default_rng(201)
    d = r.normal(0, 1, (18000, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    d = d[d[:, 2] > .012][:9000]
    b = (r.pareto(1.55, len(d)).clip(0, 26) * .16 + .05) * np.clip(d[:, 2] * 9, .15, 1)
    tom = np.stack([1 - .25 * (r.random(len(d)) < .4), np.full(len(d), .88), .75 + .35 * r.random(len(d))], -1)
    return d, b, tom


def ceu(im, x, y, z, estrelas=True):
    """Estrelas pintadas no próprio céu, para também aparecerem no espelho d'água. Para a câmera elas são discos de lente."""
    import cv2
    r = np.random.default_rng(200)
    H, W = im.shape[:2]
    faixa = np.exp(-((z * .55 + x * .62 - y * .08 - .12) / .20) ** 2)
    nuv = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), 26)
    det = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), 8)
    nuv = np.clip(.55 + .30 * nuv / nuv.std() + .16 * det / det.std(), 0, 1.4)
    im = im + (faixa * nuv * np.clip(z * 6, 0, 1))[..., None] * np.array((.030, .034, .046), np.float32)
    if not estrelas:
        return im
    d, b, tom = astros()
    v = np.arctan2(d[:, 1], d[:, 0])
    j, i = ((.5 - np.arcsin(d[:, 2]) / np.pi) * H).astype(int).clip(1, H - 2), ((.5 - v / (2 * np.pi)) * W).astype(int) % W
    est = np.zeros_like(im)
    np.add.at(est, (j, i), (b[:, None] * tom * 5).astype(np.float32))
    return im + cv2.GaussianBlur(est, (0, 0), .62)


def montar():
    c = Cena(7.0, 20)
    c.mundo_degrade([(-1, (.001, .002, .003)), (-.004, (.030, .058, .072)), (.02, (.055, .080, .088)), (.10, (.020, .046, .062)), (.35, (.005, .014, .024)), (1, (.0015, .005, .011))], 1.0,
                    pintar=ceu, pintar_camera=lambda *a: ceu(*a, estrelas=False), larg=4096)
    d, b, tom = astros()
    q = (d[:, 1] > .5) & (d[:, 2] < .6)                      # só as que ficam na frente da câmera
    c.luzes_ao_longe(d[q] * 1000, tom[q], 5.6 * b[q], 1.0, (.55, .95), desfoque=.18, cintila=.22)
    # água: espelho com ondas que nascem do toque
    ag, n, p = mt.novo('agua', True)
    v = n.coord()
    T = n('Value')
    c.animar_valor(ag.node_tree, f'nodes["{T.name}"].outputs[0].default_value', lambda t: t)
    dist = n.vconta('LENGTH', n.vconta('SUBTRACT', v, tuple(PONTO)))
    tau = n.conta('MAXIMUM', n.conta('SUBTRACT', T, TOQUE), 0.0)
    frente = n.conta('SUBTRACT', dist, n.conta('MULTIPLY', tau, 1.15))
    pacote = n.conta('MULTIPLY', n.faixa(frente, .12, -.10), n.conta('EXPONENT', n.conta('MULTIPLY', n.conta('MINIMUM', frente, 0.0), 1.15)))
    amort = n.conta('DIVIDE', n.conta('EXPONENT', n.conta('MULTIPLY', tau, -.55)), n.conta('ADD', .55, dist))
    aneis = n.conta('MULTIPLY', n.conta('MULTIPLY', n.conta('SINE', n.conta('MULTIPLY', frente, 27.0)), pacote), n.conta('MULTIPLY', amort, n.conta('GREATER_THAN', tau, 0.0)))
    m1 = n.tex('liso', n.vconta('ADD', v, n('CombineXYZ', X=n.conta('MULTIPLY', T, .10), Y=n.conta('MULTIPLY', T, .05))), .30)
    m2 = n.tex('medio', n.vconta('ADD', v, n('CombineXYZ', X=n.conta('MULTIPLY', T, -.07), Y=n.conta('MULTIPLY', T, .09))), .45)
    h = n.conta('ADD', n.conta('MULTIPLY', aneis, .017), n.conta('ADD', n.conta('MULTIPLY', m1, .020), n.conta('MULTIPLY', m2, .006)))
    nr = n.relevo(h, 1.0, 1.0)
    p.inputs['Transmission Weight'].default_value, p.inputs['IOR'].default_value, p.inputs['Roughness'].default_value = 1, 1.33, .015
    n.poe(p.inputs['Base Color'], (.30, .62, .66, 1))
    n.poe(p.inputs['Normal'], nr)
    plano(c, 120, ag, 0, 'agua', (0, 40))
    plano(c, 120, mt.pedra('fundo', (.020, .034, .038, 1), (.008, .014, .017, 1), .8, .9, .8, plana=True), -.95, centro=(0, 40))
    t = Titulo(c, PROGRAMA, mt.cobre(.16, riscos=0, sujeira=.06, ondula=.030), mt.pedra('basalto', (.052, .054, .056, 1), (.022, .024, .026, 1), 2.0, .36, .20), mt.esmalte('marfim', (.80, .70, .55, 1), .25), chanfro=.03, alt_base=.44, pos=(0, 0, -.03))
    # contraluz frio que sobra quando a centelha se vai
    marca_ = [*t.letras, t.base, *t.prog]
    for pos_, e in (((-3.8, 3.4, 2.4), 190), ((4.2, 2.8, 2.0), 130)):
        c.so_em(c.area(pos_, (0, 0, .9), e, 2.4, (.46, .72, 1), 1.2), marca_)
    c.so_em(c.area((3.4, -6.2, 3.4), (0, 0, .7), 70, 3.4, (.50, .74, 1)), marca_)
    fr = c.so_em(c.area((-3.2, -6.0, 3.6), (0, 0, .7), 0, 3.6, (1, .74, .50)), marca_)
    c.animar_valor(fr.data, 'energy', lambda u: mix(230, 45, passo(u, 3.3, 5.8)))
    # adeus: um pulinho, o voo, o toque e o mergulho
    r = .185
    v0 = t.pouso(r)
    s = Centelha(c, r, 52)
    TS = 1.75

    def adeus(u):
        if u < TS:
            k = limita((u - 1.15) / .30)
            return v0 + Vector((0, 0, .09 * 4 * k * (1 - k) + .010 * math.sin(2.2 * u)))
        if u < TOQUE:
            k = (u - TS) / (TOQUE - TS)
            q = v0.lerp(PONTO + Vector((0, 0, r * .9)), k)
            return q + Vector((0, 0, 1.55 * 4 * k * (1 - k) * (1 - .25 * k)))
        w = u - TOQUE
        return PONTO + Vector((.10 * w, 0, r * .9 - .74 * (1 - math.exp(-1.15 * w)) + .05 * math.exp(-2.4 * w) * math.sin(9 * w)))
    s.animar(adeus)
    s.intensidade(lambda u: (1 + lampejo(u, TS, .8) + lampejo(u, TOQUE, 1.2, .3)) * (1 - passo(u, 3.9, 6.1)))
    N = 170
    g = c.rng
    an, vv, vz = g.uniform(0, 6.28, N), g.uniform(.25, 1.1, N), g.uniform(.8, 2.6, N)
    t0, tam = TOQUE + g.uniform(0, .05, N), g.exponential(.007, N) + .005
    gota = Instancias(c, [esfera(c, 1, mt.vidro('gota', (1, 1, 1, 1), 0, 1.33), seg=10)], np.zeros((N, 3)), esc=tam)

    def respinga(u):
        w = np.clip(u - t0, 0, None)
        z = .02 + vz * w - 4.4 * w * w
        gota.poe(np.stack([PONTO.x + np.cos(an) * (.12 + vv * w * .6), PONTO.y + np.sin(an) * (.12 + vv * w * .6), np.where((u > t0) & (z > 0), z, -5)], -1), esc=tam)
    c.por_quadro.append(respinga)

    def cam(u):
        k = passo(u, .8, 6.6)
        return dict(pos=(mix(-.10, .18, k), mix(-6.6, -8.7, k), mix(.86, 1.42, k)), alvo=(mix(0, .10, k), 0, mix(.72, .62, k)),
                    foco=vmix((0, -.2, .8), (.3, -.5, .6), k), lente=45, f=mix(3.6, 5.0, k))
    c.camera(cam, .07)
    c.calmos = [(0, 1.1), (5.0, 7.0)]
    c.usa_neblina = (20, 300, 'LINEAR')                      # só para saber onde o céu aparece
    c.ciclos = dict(transmission_bounces=4)
    c.pos.update(bloom=.08, risco=.04, sai=1.3, vinheta=.36, exposicao=.22)
    return c
