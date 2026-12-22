"""Torre treliçada autoportante (62 m) sobre a base de aço, com plataformas, cabos e antenas por época."""
import math
import numpy as np
from .malha import Malha, perfil_L, perfil_ret, norm, TAU
from . import materiais as M

ZB = 4.9            # topo da base (os pés da torre apoiam aqui)
H = 62.0            # altura da treliça
BANDAS = 7          # faixas laranja/branco (padrão de sinalização aérea)
_hw = np.array([[0, 6.4], [8, 5.62], [38, 2.85], [50, 1.75], [62, 1.15]])


def largura(h):
    return np.interp(h, _hw[:, 0], _hw[:, 1])


def niveis():
    hs = [0.0, 7.6]
    while hs[-1] < H - 1.2:
        hs.append(min(H, hs[-1] + max(1.55, .92 * float(largura(hs[-1])))))
    hs[-1] = H
    return hs


def cantos(h):
    a = largura(h) / 2
    return np.array([[-a, -a, ZB + h], [a, -a, ZB + h], [a, a, ZB + h], [-a, a, ZB + h]])


def banda(h):
    return int(min(BANDAS - 1, h / H * BANDAS)) % 2      # 0 = laranja, 1 = branco


def _cant(m, p0, p1, b, mat, up=(0, 0, 1), giro=0.0):
    m.perfil(p0, p1, perfil_L(b, max(.012, b * .10)) - b * .3, mat, up=up, caps=False, giro=giro)


def paineis():
    """uma Malha por painel (permite a obra subir trecho por trecho)."""
    hs = niveis()
    out = []
    for k in range(len(hs) - 1):
        h0, h1 = hs[k], hs[k + 1]
        m = Malha()
        mt = banda((h0 + h1) / 2)
        c0, c1 = cantos(h0), cantos(h1)
        bp = .30 if h0 < 8 else .23 if h0 < 24 else .165 if h0 < 40 else .115
        bd = .13 if h0 < 8 else .105 if h0 < 24 else .08 if h0 < 40 else .055
        br = bd * .62
        # montantes (cantoneiras viradas para dentro)
        for i in range(4):
            v = c1[i] - c0[i]
            giro = 0
            m.perfil(c0[i], c1[i], perfil_L(bp, bp * .09) * [[(1, -1)[i in (1, 2)], (1, -1)[i in (2, 3)]]],
                     mt, up=(0, 1, 0), caps=False, giro=giro)
            # talas de emenda
            for zz in (c0[i], c1[i]):
                m.caixa(zz + norm(v) * .0, (bp * 1.12, bp * 1.12, .05), mt)
        for i in range(4):
            j = (i + 1) % 4
            a0, b0, a1, b1 = c0[i], c0[j], c1[i], c1[j]
            n_ = norm(np.cross(b0 - a0, a1 - a0))
            _cant(m, a1, b1, bd * 1.05, mt, up=n_)
            med = (a1 + b1) / 2
            if k == 0:
                _cant(m, a0 + (b0 - a0) * .0, b0, bd * .7, mt, up=n_)
            if h0 < 33:
                # V invertido + travamentos secundários
                for p, q, lado0, lado1 in ((a0, med, a0, a1), (b0, med, b0, b1)):
                    _cant(m, p, q, bd * 1.25, mt, up=n_)
                    ns = 3 if h0 < 8 else 2
                    ant = None
                    for s in range(1, ns + 1):
                        t = s / (ns + 1)
                        d = p + (q - p) * t
                        l = lado0 + (lado1 - lado0) * t
                        _cant(m, l, d, br, mt, up=n_)
                        if ant is not None:
                            _cant(m, ant, d if s % 2 else l, br, mt, up=n_)
                        ant = l if s % 2 else d
                        if s == ns:
                            _cant(m, d, lado1 + (q - lado1) * .45, br, mt, up=n_)
                m.caixa(med, (bd * 3.2, bd * 3.2, .02), mt, tilt=np.column_stack([norm(b1 - a1), np.cross(n_, norm(b1 - a1)), n_]))
            else:
                _cant(m, a0, b1, bd, mt, up=n_)
                _cant(m, b0, a1, bd, mt, up=n_, giro=math.pi / 2)
                if h1 - h0 > 2.2:
                    x = (a0 + b0 + a1 + b1) / 4
                    for l0, l1 in ((a0, a1), (b0, b1)):
                        _cant(m, (l0 + l1) / 2, x, br, mt, up=n_)
        # travamento horizontal interno
        if k % 2 == 0:
            md = [(c1[i] + c1[(i + 1) % 4]) / 2 for i in range(4)]
            for i in range(4):
                _cant(m, md[i], md[(i + 1) % 4], br, mt)
        out.append((h0, h1, m))
    return out


def eixo_cabos(h0=0.0, h1=H, n_cabos=14):
    """leito de cabos + escada com gaiola no centro da torre. mats: 0 aço claro, 1 cabo preto."""
    m = Malha()
    x0, y0 = .15, -.25
    z0, z1 = ZB + h0, ZB + h1
    for dx in (-.26, .26):
        m.perfil((x0 + dx, y0, z0), (x0 + dx, y0, z1), perfil_ret(.05, .03), 0, up=(0, 1, 0))
    for z in np.arange(z0 + .2, z1, .55):
        m.perfil((x0 - .26, y0, z), (x0 + .26, y0, z), perfil_ret(.03, .03), 0, caps=False)
    rng = np.random.default_rng(3)
    fila = np.linspace(-.22, .22, n_cabos)
    for i, dx in enumerate(fila):
        topo = z0 + (z1 - z0) * (1.0 if i % 4 == 0 else rng.uniform(.52, .95))
        r = rng.choice([.012, .017, .024])
        zz = np.linspace(z0, topo, 24)
        m.cabo(np.c_[x0 + dx + rng.normal(0, .006, 24), np.full(24, y0 - .035) + rng.normal(0, .005, 24), zz], r, 5, 1)
    # escada de marinheiro com gaiola
    ex, ey = -.75, .35
    zf = z1 - 2.0
    for dx in (-.2, .2):
        m.tubo((ex + dx, ey, z0), (ex + dx, ey, zf), .018, n=5, mat=0)
    for z in np.arange(z0 + .3, zf, .32):
        m.tubo((ex - .2, ey, z), (ex + .2, ey, z), .011, n=4, mat=0, caps=False)
    ang = np.linspace(-.15, math.pi + .15, 9)
    for z in np.arange(z0 + 2.2, zf, 1.15):
        m.cabo(np.c_[ex + .36 * np.cos(ang), ey - .02 + .62 * np.sin(ang), np.full(9, z)], .013, 4, 0)
    for a in (math.pi * .2, math.pi * .5, math.pi * .8):
        m.tubo((ex + .36 * math.cos(a), ey + .62 * math.sin(a), z0 + 2.2), (ex + .36 * math.cos(a), ey + .62 * math.sin(a), zf), .009, n=4, mat=0, caps=False)
    return m


PLATAFORMAS = (31.2, 40.0, 50.5)


def plataforma(h):
    m = Malha()
    a = largura(h) / 2 + .62
    b = .55
    z = ZB + h
    for x0, x1, y0, y1 in ((-a, a, -a, -b), (-a, a, b, a), (-a, -b, -b, b), (b, a, -b, b)):
        m.caixa(((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0, y1 - y0, .05), 0)
    for s in np.linspace(-a, a, 5):
        m.perfil((s, -a, z - .08), (s, a, z - .08), perfil_ret(.07, .11), 0)
        m.perfil((-a, s, z - .08), (a, s, z - .08), perfil_ret(.07, .11), 0)
    for i in range(4):
        c = [(-a, -a), (a, -a), (a, a), (-a, a)]
        p, q = c[i], c[(i + 1) % 4]
        for dz in (.55, 1.05):
            m.tubo((*p, z + dz), (*q, z + dz), .018, n=5, mat=0)
        for t in np.linspace(0, 1, 4, endpoint=False):
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.tubo((x, y, z), (x, y, z + 1.05), .018, n=5, mat=0)
    return m


# --- antenas ------------------------------------------------------------------
def _orienta(az, el=0.0):
    """matriz com +X local apontando para o azimute az (ângulo no plano XY) e elevação el."""
    ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    fx = np.array([ca * ce, sa * ce, se])
    fy = np.array([-sa, ca, 0])
    return np.column_stack([fx, fy, np.cross(fx, fy)])


def parabola(r=1.0, f=.42, n=36, feed=True, nerv=True):
    """refletor aberto olhando para +X. mats: 0 refletor, 1 ferragem."""
    m = Malha()
    rr = np.linspace(.02, r, 9)
    a = np.linspace(0, TAU, n, endpoint=False)
    for desl, inv in ((0.0, False), (-.03, True)):
        P = np.stack([(rr ** 2 / (4 * f * r))[None, :] * np.ones((n, 1)) + desl, np.cos(a)[:, None] * rr, np.sin(a)[:, None] * rr], -1)
        m.grade(P, 0, fecha_u=True, inv=inv)
    x = r ** 2 / (4 * f * r)
    m.cabo(np.c_[np.full(n + 1, x), r * np.cos(np.append(a, 0)), r * np.sin(np.append(a, 0))], .022, 6, 0)
    if nerv:
        for k in range(12):
            t = k * TAU / 12
            q = np.linspace(.12, r, 6)
            m.cabo(np.c_[q ** 2 / (4 * f * r) - .05, q * math.cos(t), q * math.sin(t)], .016, 4, 0)
        m.tubo((-.22, 0, 0), (0, 0, 0), .17, .2, 16, 1)
    if feed:
        fo = f * r * 1.0
        for k in range(3):
            t = k * TAU / 3 + .5
            m.tubo((r ** 2 * .6 / (4 * f * r), .78 * r * math.cos(t), .78 * r * math.sin(t)), (fo * 1.9, 0, 0), .012, n=5, mat=1)
        m.tubo((fo * 1.75, 0, 0), (fo * 2.1, 0, 0), .06, .085, 10, 1)
    return m


def tambor(r=.9, prof=.95):
    """parábola blindada com radome (tambor) olhando para +X. mats: 0 corpo, 1 ferragem, 2 radome."""
    m = Malha()
    n = 36
    a = np.linspace(0, TAU, n, endpoint=False)
    xs = np.array([-.34, -.28, -.10, .05, prof * .5, prof])
    rs = np.array([.18, .30, .78, 1.0, 1.0, 1.0]) * r
    P = np.stack([np.broadcast_to(xs, (n, 6)), np.cos(a)[:, None] * rs, np.sin(a)[:, None] * rs], -1)
    m.grade(P, 0, fecha_u=True)
    q = np.linspace(1, 0.02, 7)
    P = np.stack([np.broadcast_to(prof + .10 * (1 - q ** 2) * r, (n, 7)), np.cos(a)[:, None] * q * r, np.sin(a)[:, None] * q * r], -1)
    m.grade(P, 2, fecha_u=True)
    m.cabo(np.c_[np.full(n + 1, prof), r * 1.012 * np.cos(np.append(a, 0)), r * 1.012 * np.sin(np.append(a, 0))], .02, 5, 1)
    m.caixa((-.42, 0, 0), (.22, .3, .5), 1)
    return m


def painel(alt=1.6):
    m = Malha()
    m.caixa((.1, 0, 0), (.12, .28, alt), 0)
    m.tubo((-.08, 0, -alt * .6), (-.08, 0, alt * .6), .03, n=6, mat=1)
    for z in (-alt * .35, alt * .35):
        m.caixa((0, 0, z), (.2, .06, .06), 1)
    return m


def dipolo_fm():
    """elemento de FM vertical com haste, como no topo da torre."""
    m = Malha()
    m.tubo((0, 0, 0), (1.25, 0, 0), .025, n=6, mat=1)
    for x in (.75, 1.25):
        m.tubo((x, 0, -.85), (x, 0, .85), .018, n=6, mat=1)
    return m


def yagi(n=7, comp=1.7):
    m = Malha()
    m.tubo((0, 0, 0), (comp, 0, 0), .016, n=5, mat=1)
    for i, x in enumerate(np.linspace(.05, comp, n)):
        e = .52 - .02 * i
        m.tubo((x, 0, -e), (x, 0, e), .006, n=4, mat=1)
    return m


def antena(m_out, tipo, h, face, r=1.0, az=0.0, desl=0.0):
    """prende a antena na face (0=-Y,1=+X,2=+Y,3=-X) na altura h, apontando para az (graus, plano XY)."""
    g = {'tambor': lambda: tambor(r), 'parabola': lambda: parabola(r), 'painel': lambda: painel(r),
         'fm': dipolo_fm, 'yagi': yagi}[tipo]()
    a = largura(h) / 2
    n_ = np.array([[0, -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0]], float)[face]
    t_ = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]], float)[face]
    p = n_ * a + t_ * desl * a + np.array([0, 0, ZB + h])
    fora = {'tambor': .55 + r * .35, 'parabola': .45 + r * .35, 'painel': .22, 'fm': .05, 'yagi': .1}[tipo]
    c = p + n_ * fora
    m_out.junta(g, _orienta(math.radians(az)), c)
    if tipo in ('tambor', 'parabola'):
        e = p + n_ * .14
        m_out.tubo(e - [0, 0, .9 * r], e + [0, 0, .9 * r], .055, n=8, mat=1)
        m_out.tubo(e, c, .05, n=6, mat=1)
        m_out.tubo(e + [0, 0, .7 * r], c + [0, 0, .25 * r], .025, n=5, mat=1)


# (tipo, altura, face, raio/altura, azimute no plano local, deslocamento lateral)
ANTENAS = {
    1988: [('parabola', 33.2, 3, 1.3, 205, .2), ('tambor', 42.0, 0, .9, 262, 0), ('fm', 58.5, 0, 1, 270, 0), ('fm', 58.5, 2, 1, 90, 0)],
    1998: [('parabola', 33.2, 3, 1.5, 205, .2), ('tambor', 42.0, 0, .9, 262, 0), ('tambor', 28.6, 3, 1.0, 188, -.2),
           ('parabola', 36.6, 1, 1.2, 12, 0), ('fm', 58.5, 0, 1, 270, 0), ('fm', 58.5, 2, 1, 90, 0), ('yagi', 9.4, 1, 1, 30, .6)],
    2003: [('parabola', 34.4, 1, 1.65, 18, .1), ('tambor', 42.4, 3, 1.05, 200, 0), ('tambor', 36.2, 3, 1.15, 186, .2),
           ('tambor', 33.0, 3, .85, 214, -.3), ('parabola', 38.4, 3, 1.0, 172, 0), ('tambor', 28.0, 0, .75, 282, .4),
           ('fm', 58.5, 0, 1, 270, 0), ('fm', 58.5, 2, 1, 90, 0), ('fm', 60.4, 1, 1, 0, 0), ('fm', 60.4, 3, 1, 180, 0),
           ('yagi', 9.4, 1, 1, 30, .6), ('painel', 46, 1, 1.3, 0, 0)],
}
ANTENAS[2011] = ANTENAS[2003] + [('painel', 47, 0, 1.6, 270, 0), ('painel', 47, 2, 1.6, 90, 0), ('tambor', 25.0, 0, .55, 300, -.3)]
ANTENAS[2026] = ANTENAS[2011] + [('tambor', 44.8, 1, .8, 350, 0), ('painel', 52.5, 1, 1.9, 20, 0), ('painel', 52.5, 3, 1.9, 200, 0),
                                 ('parabola', 22.0, 1, .6, 40, .2), ('tambor', 30.0, 1, .5, 5, -.5)]


def antenas(ano):
    m = Malha()
    for a in ANTENAS[ano]:
        antena(m, *a)
    # mastro e luz de balizamento no topo
    z = ZB + H
    m.tubo((0, 0, z - .4), (0, 0, z + 3.4), .045, .03, 8, 1)
    m.tubo((0, 0, z + 3.4), (0, 0, z + 5.0), .012, .006, 5, 1)
    m.caixa((.42, 0, z + .25), (.5, .06, .06), 1)
    return m


def balizas():
    """lanternas vermelhas (corpo + globo). mats: 0 corpo, 1 globo."""
    m = Malha()
    pts = [(.62, 0, ZB + H + .30)]
    for h in (31.2, 50.5):
        a = largura(h) / 2 + .62
        pts += [(a, -a, ZB + h + 1.1), (-a, a, ZB + h + 1.1)]
    for x, y, z in pts:
        m.tubo((x, y, z), (x, y, z + .10), .07, n=10, mat=0)
        n = 12
        a = np.linspace(0, TAU, n, endpoint=False)
        t = np.linspace(0, math.pi / 2, 6)
        r = .085 * np.cos(t)
        P = np.stack([x + np.cos(a)[:, None] * r, y + np.sin(a)[:, None] * r, np.broadcast_to(z + .10 + .15 * np.sin(t), (n, 6))], -1)
        m.grade(P, 1, fecha_u=True)
    return m, pts


CORES = {   # ano: (laranja, branco, desbote, ferrugem)
    1988: ('#d8431a', '#e8e6df', .05, 0.0),
    1998: ('#cf4a22', '#dcd8cc', .30, .12),
    2003: ('#d9451c', '#e6e3da', .10, .05),
    2011: ('#cf3f1c', '#dedbd2', .22, .12),
    2026: ('#c9532b', '#d3d0c6', .40, .16),
}


def monta(ano, col):
    """cria os objetos da torre; devolve [(h0, h1, obj)] dos painéis."""
    lar, bra, desb, fer = CORES[ano]
    ml, mb = M.aco(lar, desbote=desb, ferrugem=fer), M.aco(bra, desbote=desb * .5, ferrugem=fer)
    mclaro = M.metal('#8d9092', rug=.5, sujo=.35)
    mcabo = M.borracha('#0f1011')
    objs = []
    for i, (h0, h1, m) in enumerate(paineis()):
        o = m.obj(f'torre_{i:02d}', (ml, mb), col)
        o['h0'], o['h1'] = h0, h1
        objs.append((h0, h1, o))
    extras = [eixo_cabos().obj('torre_cabos', (mclaro, mcabo), col)]
    mp = M.aco('#a8391a', desbote=desb, ferrugem=max(.15, fer))
    for h in PLATAFORMAS:
        extras.append(plataforma(h).obj(f'torre_plat_{h:.0f}', (mp,), col))
    corpo = M.pintura('#77796f', rug=.55, sujo=.35) if ano >= 2003 else M.pintura('#c9c9c2', rug=.5, sujo=.3)
    extras.append(antenas(ano).obj('torre_antenas', (corpo, mclaro, M.pintura('#5e625c', rug=.6, sujo=.3)), col))
    b, pts = balizas()
    return objs, extras, b, pts
