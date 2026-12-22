"""15 · MEMÓRIA: uma televisão de madeira sintoniza a marca e a centelha atravessa o vidro do tubo."""
import cv2

from nucleo.base import *
from nucleo.letras import _malha, imagem, mascara
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'MEMÓRIA'
LX, LZ = 4.6, 3.45                                       # tela 4:3
BOJO = .17                                               # quanto o vidro avança no centro


def tubo_de_imagem(w, h, r, barriga=.05, inverte=False):
    """Retângulo de cantos redondos e lados levemente curvos."""
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        pts += [Vector((sx * (w / 2 - r) + r * math.cos(math.radians(a0 + 11.25 * k)), sy * (h / 2 - r) + r * math.sin(math.radians(a0 + 11.25 * k)))) for k in range(9)]
    if inverte:
        pts = pts[::-1]
    segs = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        p, q = a.lerp(b, 1 / 3), a.lerp(b, 2 / 3)
        if (b - a).length > r * 1.2:
            fora = Vector((b.y - a.y, a.x - b.x)).normalized()
            fora = fora if fora.dot((a + b) / 2) > 0 else -fora
            p, q = p + fora * barriga, q + fora * barriga
        segs.append((a, p, q, b))
    return segs


def peca(c, contornos, prof, chanfro, mat, y=0.0, nome='peca'):
    me = _malha(contornos, prof, chanfro, 4)
    me.materials.append(mat)
    o = c.ligar(me, nome)
    o.location.y = y
    return suavizar(o)


def sinal():
    """O quadro que chega pela antena: marca sobre petróleo, com as cores um pouco fora de registro."""
    P = 1600
    m, ponto_v, _ = mascara(FB, FD, NOME, PROGRAMA, P, LX, LZ, .30, .24)
    H, W = m.shape
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = ponto_v(.185)
    d = np.hypot((x / W - .5) * LX - v.x, (.5 - y / H) * LZ - v.y)
    fundo = np.array((.012, .080, .105), np.float32) + np.exp(-(d / 1.5) ** 2)[..., None] * np.array((.12, .050, .010), np.float32)
    letra = np.where((y / H < .60)[..., None], np.array((1, .90, .74), np.float32), np.array((1, .56, .16), np.float32))
    m3 = np.stack([cv2.warpAffine(m, np.float32([[1, 0, dx], [0, 1, 0]]), (W, H)) for dx in (3.2, 0, -3.2)], -1)
    m3 = cv2.GaussianBlur(m3, (0, 0), 2.2, sigmaY=.8)
    fant = cv2.warpAffine(m, np.float32([[1, 0, 34], [0, 1, 0]]), (W, H))[..., None] * .06       # fantasma da antena
    im = fundo * (1 - m3) + letra * m3 + fant * (1 - m3)
    im *= np.clip(np.minimum(y, H - y) / (H * .012), 0, 1)[..., None]                             # faixa preta entre dois quadros
    return im, v


def montar():
    c = Cena(4.8, 15)
    c.mundo_hdri('interior', .085, 20, (1, .80, .60))
    DIST = lambda t: math.exp(mix(math.log(.40), math.log(10.9), passo(t, .30, 2.75))) * (1 - .13 * passo(t, 2.4, 6.2))
    im, v2 = sinal()
    tela = bpy.data.materials.new('tela')
    n = mt.Nos(tela.node_tree)
    tela.node_tree.nodes.clear()

    def valor(fn):
        no = n('Value')
        c.animar_valor(tela.node_tree, f'nodes["{no.name}"].outputs[0].default_value', fn)
        return no.outputs[0]
    s = n('SeparateXYZ', Vector=n.coord())
    u = n.conta('ADD', n.conta('DIVIDE', s.outputs[0], LX), .5)
    v = n.conta('ADD', n.conta('DIVIDE', s.outputs[1], LZ), .5)
    T = valor(lambda t: t)
    # ligar: ponto -> linha -> quadro. Cresce em proporção (e não em linha reta) porque a câmera está colada no vidro
    abre = lambda ini, a, b: lambda t: math.exp(math.log(ini) * (1 - passo(t, a, b)))
    du = n.conta('DIVIDE', n.conta('SUBTRACT', u, .5), valor(abre(.006, .12, .70)))
    dv = n.conta('DIVIDE', n.conta('SUBTRACT', v, .5), valor(abre(.008, .36, .92)))
    feixe = n.conta('EXPONENT', n.conta('MULTIPLY', n.conta('ADD', n.conta('MULTIPLY', du, du), n.conta('MULTIPLY', dv, dv)), -6.0))
    dentro = n.misturaf(valor(lambda t: passo(t, .62, .95)), feixe, 1.0)
    # sintonia: a imagem rola, treme e estabiliza
    rola = valor(lambda t: 2.0 * (1 - freia((t - .5) / 1.55, 2.6)))
    treme = valor(lambda t: .16 * (1 - passo(t, .7, 2.2)) + .05 * math.exp(-((t - 1.85) / .10) ** 2) + .0022)
    onda = n.tex('medio', n('CombineXYZ', X=n.conta('ADD', n.conta('MULTIPLY', v, 3.1), n.conta('MULTIPLY', T, 2.3)), Y=n.conta('MULTIPLY', T, 5.1)), .30, 'FLAT')
    u2 = n.conta('ADD', u, n.conta('MULTIPLY', n.conta('SUBTRACT', onda, .5), treme))
    v3 = n.conta('FRACT', n.conta('ADD', v, rola))
    q = n('TexImage', Vector=n('CombineXYZ', X=u2, Y=v3), _extension='EXTEND')
    q.image = imagem('sinal', im)
    chuva = n('TexWhiteNoise', _noise_dimensions='3D', Vector=n('CombineXYZ', X=n.conta('FLOOR', n.conta('MULTIPLY', u, 330.0)), Y=n.conta('FLOOR', n.conta('MULTIPLY', v, 240.0)), Z=n.conta('FLOOR', n.conta('MULTIPLY', T, 24.0))))
    foto = n.mistura(valor(lambda t: mix(.62, .030, passo(t, .70, 1.75)) + .30 * math.exp(-((t - 1.85) / .08) ** 2)), q.outputs[0], n.cinza(n.conta('MULTIPLY', n.conta('POWER', chuva.outputs[0], 2.2), .50)))
    foto = n.mistura(valor(lambda t: passo(t, .44, .68)), (.42, .42, .44, 1), foto)               # antes do sinal, só o feixe branco
    # máscara do tubo: trios de fósforo (de perto) e linhas de varredura
    tri = np.zeros((16, 24, 3), np.float32)
    for k in range(3):
        for metade, dy in ((0, 0), (1, 8)):
            col = np.exp(-((np.arange(24) - (4 * k + 1.7 + 12 * metade)) / 1.25) ** 4)
            lin = np.clip(1.15 - np.exp(-(((np.arange(16) + dy) % 16 - 15.0) / 1.5) ** 2), 0, 1)
            tri[..., k] += col[None] * lin[:, None]
    f = n('TexImage', Vector=n('CombineXYZ', X=n.conta('MULTIPLY', u, 160.0), Y=n.conta('MULTIPLY', v, 160.0)), _extension='REPEAT')
    f.image = imagem('trios', tri)
    perto = valor(lambda t: 1 - passo(math.log(DIST(t)), math.log(1.6), math.log(5.0)))
    foto = n.mistura(1.0, foto, n.mistura(perto, (1, 1, 1, 1), n.mistura(1.0, f.outputs[0], (3.0, 3.0, 3.0, 1), 'MULTIPLY')), 'MULTIPLY')
    linhas = n.conta('MULTIPLY', n.conta('ADD', n.conta('COSINE', n.conta('MULTIPLY', v, 2 * math.pi * 160)), 1.0), .5)
    varre = n.conta('SUBTRACT', 1.0, n.conta('MULTIPLY', linhas, valor(lambda t: mix(.0, .34, passo(t, 1.0, 2.6)))))
    clarao = valor(lambda t: mix(1.05, 1.60, passo(t, 1.2, 2.7)) * (1 + 8 * (1 - passo(t, .22, .62)) + 3.2 * math.exp(-max(0, t - .52) / .16) + lampejo(t, 1.85, .8, .18)) * (1 if t > .10 else 0) * (1 + .02 * math.sin(t * 150)))
    em = n('Emission', Color=foto, Strength=n.conta('MULTIPLY', n.conta('MULTIPLY', dentro, varre), clarao))
    ad = n('AddShader')
    n.liga(em, ad.inputs[0])
    n.liga(n('BsdfDiffuse', Color=(.020, .024, .022, 1)), ad.inputs[1])
    mx = n('MixShader', Fac=n.conta('MULTIPLY', n('Fresnel', IOR=1.5).outputs[0], .85))
    n.liga(ad, mx.inputs[1])
    n.liga(n('BsdfGlossy', Roughness=.035), mx.inputs[2])
    n.liga(mx, n('OutputMaterial').inputs[0])
    x, y = np.linspace(-LX / 2, LX / 2, 90), np.linspace(-LZ / 2, LZ / 2, 70)
    X, Y = np.meshgrid(x, y)
    vid = grade(c, x, y, BOJO * (1 - .5 * (X / (LX / 2)) ** 2 - .5 * (Y / (LZ / 2)) ** 2), tela, 'tela')
    vid.rotation_euler = (math.pi / 2, 0, 0)
    vid.location = (0, -.02, 0)
    # gabinete
    imbuia = mt.madeira('imbuia', (.36, .170, .070, 1), (.10, .038, .015, 1), .55, .26, .75)
    corpo = caixa(c, (7.16, 2.5, 4.62), imbuia, .10, 5, (.80, 1.26, -2.31), 'corpo')
    borda = peca(c, [tubo_de_imagem(7.16, 4.62, .16, 0), tubo_de_imagem(6.86, 4.32, .10, 0, True)], .34, .035, imbuia, -.10, 'moldura')
    borda.location.x = .80
    plastico = mt.esmalte('baquelite', (.030, .026, .022, 1), .22, .6)
    peca(c, [tubo_de_imagem(LX + .60, LZ + .56, .42, .04), tubo_de_imagem(LX - .10, LZ - .10, .46, .05, True)], .26, .055, plastico, -.10, 'aro')
    painel = caixa(c, (6.90, .05, 4.36), mt.simples('fosco', (.022, .019, .017, 1), .55), .01, 2, (.80, -.005, -2.18))
    alum = mt.metal('aluminio', (.62, .55, .44, 1), .28, escovado='Z', escala=.5)
    peca(c, [tubo_de_imagem(1.30, 4.02, .07, 0)], .05, .010, alum, -.045, 'chapa').location.x = 3.48
    lat, marf = mt.latao(.18), mt.esmalte('marfim', (.70, .61, .46, 1), .24)
    for z, r in ((1.28, .37), (.36, .37), (-.36, .13), (-.36, .13)):
        x0 = 3.48 if r > .2 else (3.26 if z == -.36 and not c.sc.objects.get('botao_a') else 3.70)
        o = torno(c, [(0, .27), (r * .70, .27), (r * .78, .25), (r * .84, .10), (r * .98, .06), (r, .03), (r, 0)], marf if r > .2 else lat, 64, nome='botao_a' if x0 == 3.26 else 'botao', suaviza=3)
        o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
        o.location = (x0, -.07, z)
        if r > .2:
            for k in range(13):
                a = math.radians(-150 + 25 * k)
                q_ = caixa(c, (.012, .012, .06), plastico, 0, pos=(3.48 + math.sin(a) * .47, -.072, z + math.cos(a) * .47), base=False)
                q_.rotation_euler = (0, a, 0)
            ind = caixa(c, (.028, .02, .22), plastico, .004, 1, (3.48, -.345, z + .03))
            pv = c.vazio('eixo_botao')
            pv.location = (3.48, 0, z)
            ind.parent, ind.location = pv, (0, -.345, .02)
            c.animar(pv, (lambda z: lambda t: dict(rot=(0, mix(-1.5, .5, passo(t, .7, 1.95)) if z > 1 else .9, 0)))(z))
    for k in range(13):
        caixa(c, (1.06, .05, .035), plastico, .008, 2, (3.48, -.085, -.78 - .088 * k), 'grade_som')
    rn, _, _ = texto3d(c, FB, NOME, lat, .135, .03, .006, seg=2)
    rn.location = (0, -.245, -LZ / 2 - .195)
    # sala: parede com papel estampado, aparador e abajur
    U = 256
    yy, xx = np.mgrid[0:U, 0:U].astype(np.float32) / U
    pap = np.full((U, U, 3), (.115, .080, .042), np.float32)
    for cx, cy in ((.5, .5), (0, 0), (1, 0), (0, 1), (1, 1)):
        d = np.maximum(np.abs(xx - cx) * 1.25, np.abs(yy - cy)) * .5 + np.hypot(xx - cx, yy - cy) * .5
        for r1, r0, cc in ((.31, .25, (.26, .115, .035)), (.21, .13, (.045, .095, .092)), (.075, 0, (.32, .19, .070))):
            pap[(d < r1) & (d >= r0)] = cc
    par, n, p = mt.novo('papel_de_parede')
    k = n('TexImage', Vector=n.mapa(n.coord(), (.9, .9, .9), rot=(math.pi / 2, 0, 0)))
    k.image = imagem('estampa', cv2.GaussianBlur(pap, (0, 0), 1.2))
    n.poe(p.inputs['Base Color'], k.outputs[0])
    p.inputs['Roughness'].default_value = .85
    placa(c, 40, 18, par, (0, 4.4, 2))
    plano(c, 40, mt.madeira('aparador', (.30, .145, .062, 1), (.085, .033, .014, 1), .5, .30, .6, plana=True), -2.32)
    cup, n, p = mt.novo('cupula')
    zz = n('SeparateXYZ', Vector=n.coord()).outputs[2]
    n.poe(p.inputs['Base Color'], (.70, .42, .20, 1))
    n.poe(p.inputs['Emission Color'], (1, .50, .19, 1))
    n.poe(p.inputs['Emission Strength'], n.conta('ADD', .55, n.conta('MULTIPLY', n.faixa(n.conta('ABSOLUTE', n.conta('SUBTRACT', zz, .55)), .55, 0), 2.6)))
    for xl, yl in ((-4.55, 2.6), (6.6, 3.3)):
        torno(c, [(.86, 0), (.52, 1.15), (.50, 1.15), (.84, 0), (.86, 0)], cup, 64, (xl, yl, -.10), 'cupula', suaviza=0)
        torno(c, [(0, 0), (.45, 0), (.45, .06), (.10, .14), (.16, .5), (.30, .85), (.26, 1.25), (.07, 1.6), (.05, 2.3)], mt.esmalte('ceramica', (.055, .20, .20, 1), .15), 48, (xl, yl, -2.32), 'pe_abajur')
        c.ponto((xl, yl, .45), 95, .25, (1, .58, .28))
    c.area((-3.4, -5.2, 3.6), (.6, 0, 0), 120, 2.6, (1, .74, .50))
    c.area((6.4, -3.6, 1.2), (3, 0, 0), 55, 1.8, LUZ_FRIA)
    # a centelha: primeiro é o ponto do tubo, depois sai do vidro e pousa no V
    ce = Centelha(c, .185, 30)
    fim = Vector((v2.x, -.02 - BOJO - .10, v2.y))
    TP = 2.95

    def sai(t):
        if t < 1.85:
            return Vector((-.35, .75, .10))
        if t < TP:
            k = (t - 1.85) / (TP - 1.85)
            q = caminho([(1.85, (-.35, .75, .10)), (2.15, (-.25, -1.15, .45)), (2.60, (.35, -1.55, 1.50)), (TP - .18, (fim.x, fim.y - .10, fim.z + .60))], t)
            return q if t < TP - .18 else Vector((fim.x, fim.y - .10, fim.z + .60)).lerp(fim, ((t - TP + .18) / .18) ** 2)
        w = t - TP
        return fim + Vector((0, 0, .15 * 4 * (w / .24) * (1 - w / .24) if w < .24 else 0))
    ce.animar(sai)
    ce.intensidade(lambda t: passo(t, 1.8, 1.95) + lampejo(t, 1.88, 1.6, .25) + lampejo(t, TP, 1.3))

    def cam(t):
        d = DIST(t)
        k = passo(t, .5, 2.75)
        return dict(pos=(mix(.004, .52, k), -.02 - BOJO - d, mix(.004, .32, k)), alvo=(mix(0, .42, k), 0, mix(0, .06, k)), foco=(0, -.02 - BOJO, 0),
                    lente=mix(50, 46, k), f=mix(4.5, 4.0, k), giro=mix(-3, 0, k))
    c.camera(cam, .06)
    c.calmos = [(3.3, 4.8)]
    c.pos.update(bloom=.085, risco=.02, exposicao=.05, vinheta=.36)
    return c
