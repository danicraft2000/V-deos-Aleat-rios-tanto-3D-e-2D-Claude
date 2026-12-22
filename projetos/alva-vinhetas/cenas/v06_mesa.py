"""06 · MESA: farinha peneirada sobre a pedra escreve o nome do programa; a centelha chega como uma gema."""
import cv2

from nucleo.base import *
from nucleo.letras import mascara
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'MESA'
LX, LY = 4.6, 2.5


def montar():
    c = Cena(4.8, 6)
    c.mundo_hdri('interior', .22, 60, (.85, .95, 1.05))
    plano(c, 24, mt.pedra('ardosia', (.040, .046, .050, 1), (.018, .021, .024, 1), .8, .46, .30, plana=True))
    # relevo de farinha a partir das letras
    m, ponto_v, base = mascara(FB, FD, NOME, PROGRAMA, 1150, LX, LY, .30, .20)
    H, W = m.shape
    r0 = np.random.default_rng(66)
    n1 = cv2.GaussianBlur(r0.standard_normal((H, W)).astype(np.float32), (0, 0), 9)
    n2 = cv2.GaussianBlur(r0.standard_normal((H, W)).astype(np.float32), (0, 0), 2.2)
    n1, n2 = n1 / n1.std(), n2 / n2.std()
    corpo = np.clip(cv2.GaussianBlur(m, (0, 0), 5.5) * 1.15 + n2 * .035 - .16, 0, 1)
    alt = .085 * np.sqrt(corpo) * (1 + .10 * n1) + .0030 * n2 * (corpo > .02)
    alt = np.where(corpo > .02, alt, -.012)
    xx, yy = (np.arange(W) + .5) / W * LX - LX / 2, LY / 2 - (np.arange(H) + .5) / H * LY
    far, n, p = mt.novo('farinha')
    v = n.coord()
    n.poe(p.inputs['Base Color'], n.mistura(n.tex('medio', v, .8, 'FLAT'), (.86, .82, .74, 1), (.76, .70, .60, 1)))
    p.inputs['Roughness'].default_value = 1
    p.inputs['Specular IOR Level'].default_value = .1
    n.poe(p.inputs['Normal'], n.relevo(n.tex('grao', v, .9, 'FLAT'), .5, .006))
    f = grade(c, xx, yy[::-1], np.full((H, W), -.012), far, 'farinha')
    alt_i = alt[::-1].astype(np.float32)
    co = np.empty(H * W * 3, np.float32)
    f.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    X = np.repeat(xx[None], H, 0)
    chega = .02 + (X + LX / 2) / LX * 1.75                          # a peneira passa da esquerda para a direita

    def cresce(t):
        k = np.clip((t - chega) / .55, 0, 1)
        k = k * k * (3 - 2 * k)
        co[:, 2] = np.where(alt_i > 0, mix(-.012, alt_i, k), -.012).ravel()
        f.data.vertices.foreach_set('co', co.ravel())
        f.data.update()
    c.por_quadro.append(cresce)
    # poeira espalhada na pedra + farinha caindo
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    me = bpy.data.meshes.new('grao')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(far)
    N1, N2 = 5200, 3400
    p1 = np.stack([c.rng.normal(0, 1.45, N1), c.rng.normal(0, .80, N1), np.full(N1, .002)], -1)
    ang = c.rng.uniform(0, 2 * np.pi, N1)
    rr = np.abs(c.rng.normal(0, .5, N1)) ** 1.4
    p1[:, 0] += np.cos(ang) * rr
    p1[:, 1] += np.sin(ang) * rr
    t1 = .02 + (p1[:, 0] + LX / 2) / LX * 1.75 + c.rng.uniform(.0, .3, N1)
    e1 = c.rng.exponential(.0042, N1) + .0022
    ys, xs_ = np.nonzero(m > .5)
    k = c.rng.integers(0, len(ys), N2)
    alvo = np.stack([xx[xs_[k]] + c.rng.normal(0, .035, N2), yy[ys[k]] + c.rng.normal(0, .035, N2)], -1)
    t2 = .02 + (alvo[:, 0] + LX / 2) / LX * 1.75 + c.rng.uniform(-.05, .5, N2)
    e2 = c.rng.uniform(.0040, .0085, N2)
    ins = Instancias(c, [c.ligar(me, 'grao')], np.concatenate([p1, np.zeros((N2, 3))]), esc=np.concatenate([e1, e2]))

    def cai(t):
        q = t2 - t                                                 # tempo que falta para tocar a mesa
        z = np.where((q > 0) & (q < .55), 2.2 * q + 1.5 * q * q, -.5)
        pos = np.concatenate([p1, np.c_[alvo + np.c_[.10 * q, .05 * q], z + .03]])
        s1 = np.where(t > t1, e1, 0)
        s2 = np.stack([e2, e2, e2 * 6.5], -1)
        ins.poe(pos, esc=np.concatenate([np.repeat(s1[:, None], 3, 1), s2]))
    c.por_quadro.append(cai)
    # a mesa de quem cozinha
    cob = mt.cobre(.17)
    ox, oy = 2.42, 1.30
    torno(c, [(0, 0), (.45, 0), (.72, .10), (.95, .36), (1.02, .62), (1.05, .64), (1.05, .60), (.98, .34), (.74, .06 + .06), (.45, .035), (0, .03)], cob, pos=(ox, oy, 0), nome='tigela')
    torno(c, [(0, .60), (.25, .575), (.55, .49), (.80, .43), (.985, .40)], far, pos=(ox, oy, 0), nome='farinha_tigela')
    ovo = mt.porcelana('ovo', (.62, .33, .19, 1), .42)
    perfil = [(math.sin(a) * .235 * (1 - .10 * math.cos(a)), -math.cos(a) * .30) for a in np.linspace(0, math.pi, 22)]
    for (x, y, rz, tb) in ((-2.22, .92, 40, 80), (-1.80, 1.22, -25, 84), (-2.36, 1.46, 100, 78)):
        o = torno(c, perfil, ovo, 48, nome='ovo', suaviza=2)
        o.location, o.rotation_euler = (x, y, .225), (math.radians(tb), 0, math.radians(rz))
    rolo = torno(c, [(0, -1.75), (.07, -1.75), (.10, -1.6), (.075, -1.32), (.09, -1.22), (.235, -1.20), (.25, -1.12), (.25, 1.12), (.235, 1.20), (.09, 1.22), (.075, 1.32), (.10, 1.6), (.07, 1.75), (0, 1.75)],
                 mt.madeira('rolo', (.62, .38, .19, 1), (.33, .16, .07, 1), 1.2, .5, .1, eixo='Z'), nome='rolo', suaviza=3)
    rolo.location, rolo.rotation_euler = (-1.7, -1.72, .25), (0, math.radians(90), math.radians(7))
    tom, n, p = mt.novo('tomate')
    n.poe(p.inputs['Base Color'], n.mistura(n.tex('liso', n.coord(), .8), (.62, .030, .012, 1), (.80, .115, .018, 1)))
    p.inputs['Roughness'].default_value, p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .24, .55, .07
    p.inputs['Subsurface Weight'].default_value, p.inputs['Subsurface Scale'].default_value = .25, .08
    verde = mt.simples('verde', (.055, .175, .022, 1), .42)
    for x, y, rr, g in ((-2.28, -.70, .215, 0), (-1.98, -1.06, .195, 40), (-2.46, -1.08, .20, 100)):
        o = torno(c, [(0, -.86), (.35, -.84), (.72, -.62), (.97, -.18), (1.0, .10), (.86, .52), (.55, .78), (.22, .84), (.08, .78), (0, .74)], tom, 64, (x, y, rr * .86), 'tomate', suaviza=3)
        o.scale = (rr,) * 3
        for k in range(6):
            s_ = folha(c, verde, .11, .3, -.32)
            s_.scale, s_.location, s_.rotation_euler = (rr * .78,) * 3, (x, y, rr * 1.62), (.12, 0, math.radians(g + 60 * k))
    manj, n, p = mt.novo('manjericao')
    s_ = n('SeparateXYZ', Vector=n.coord('UV'))
    lado = n.conta('ABSOLUTE', s_.outputs[0])
    veia = n.conta('PINGPONG', n.conta('SUBTRACT', n.conta('MULTIPLY', s_.outputs[1], 6.0), n.conta('MULTIPLY', lado, 1.6)), .5)
    veia = n.conta('MAXIMUM', n.faixa(veia, .10, .0), n.faixa(lado, .07, .02))                    # nervuras claras
    n.poe(p.inputs['Base Color'], n.mistura(n.conta('MULTIPLY', veia, .55), n.mistura(n.tex('medio', n.coord(), .6), (.022, .105, .010, 1), (.050, .175, .018, 1)), (.165, .300, .060, 1)))
    p.inputs['Roughness'].default_value, p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .34, .45, .16
    p.inputs['Subsurface Weight'].default_value, p.inputs['Subsurface Scale'].default_value = .15, .05
    for x, y, g, e, ca in ((-1.72, -.98, 100, .42, .12), (-1.60, -1.10, 40, .36, -.2), (-1.86, -.84, 165, .30, .3), (1.98, -.98, 10, .40, .15), (2.12, -.86, 75, .34, -.1), (1.90, -1.12, -70, .30, .25)):
        o = folha(c, manj, .31, .30, -.34, 36, 9, .035)
        o.scale, o.location, o.rotation_euler = (e,) * 3, (x, y, .035), (.10, ca, math.radians(g))
    c.area((-5.2, 3.4, 2.7), (0, 0, 0), 480, 2.6, (1, .86, .70))
    c.area((4.5, -4, 4.5), (0, 0, 0), 60, 3, (.62, .80, 1))
    # a centelha pula da tigela e rola até o V
    r = .185
    v2 = ponto_v(r * 1.05)
    ini = Vector((ox - .15, oy - .15, .74))

    def rola(t):
        if t < 1.95:
            return ini + Vector((0, 0, -.6 * (1 - passo(t, .9, 1.5))))
        if t < 2.55:
            u = (t - 1.95) / .6
            q = ini.lerp(Vector((1.55, .95, r)), u)
            q.z += .75 * 4 * u * (1 - u) * .6
            return q
        u = freia((t - 2.55) / .75, 2)
        q = Vector((1.55, .95, r)).lerp(Vector((v2.x, v2.y, r)), u)
        q.y += .22 * math.sin(math.pi * u)
        return q
    s = Centelha(c, r, 20)
    s.animar(rola)
    s.intensidade(lambda t: passo(t, .9, 1.5) + lampejo(t, 3.25, .9))

    def cam(t):
        k = passo(t, .55, 3.1)
        return dict(pos=caminho([(0, (-2.7, -2.5, .85)), (.7, (-2.3, -2.6, .95)), (3.1, (0, -3.10, 5.75)), (4.8, (0, -2.90, 5.45))], t),
                    alvo=vmix((-1.5, -.1, .05), (0, -.05, 0), k), foco=vmix((-1.35, -.1, .08), (0, 0, .05), k), lente=mix(50, 45, k), f=mix(2.6, 5, k), giro=mix(5, 0, k))
    c.camera(cam, .09)
    c.calmos = [(3.3, 4.8)]
    c.pos.update(exposicao=.12, bloom=.055, risco=.02)
    return c
