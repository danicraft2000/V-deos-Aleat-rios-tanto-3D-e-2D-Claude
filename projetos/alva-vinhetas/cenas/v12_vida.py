"""12 · VIDA: onde a luz passa, a marca brota em folhas e flores brancas."""
from nucleo.base import *
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'VIDA'


def flor(c, petala, miolo):
    ps = []
    for k in range(5):
        a = 2 * math.pi * k / 5
        o = folha(c, petala, .30, .35, .22, 4)
        o.rotation_euler = (math.radians(14), 0, a)
        o.location = (0, 0, .02)
        ps.append(o)
    ps.append(esfera(c, .15, miolo, (0, 0, .05), 10))
    bpy.context.view_layer.update()
    return juntar(c, ps, 'flor')


def verde(nome, a, b, tr=.38, brilho=.38):
    m, n, p = mt.novo(nome)
    cc = n.mistura(n('ObjectInfo').outputs['Random'], a, b)
    n.poe(p.inputs['Base Color'], cc)
    p.inputs['Roughness'].default_value = brilho
    mx = n('MixShader', Fac=tr)
    n.liga(p, mx.inputs[1])
    n.liga(n('BsdfTranslucent', Color=n.mistura(1.0, cc, (1.3, 1.25, .6, 1), 'MULTIPLY')), mx.inputs[2])
    n.liga(mx, m.node_tree.nodes['Material Output'].inputs[0])
    return m


def amostra(objs, n, r):
    """n pontos sobre a superfície dos objetos, com a normal de cada um (coordenadas do mundo)."""
    dg = bpy.context.evaluated_depsgraph_get()
    P, Q, A = [], [], []
    for o in objs:
        me = o.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get('vertices', tri)
        M = np.array(o.matrix_world)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        t = co[tri.reshape(-1, 3)]
        k = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        a = np.linalg.norm(k, axis=1)
        P.append(t)
        Q.append(k / np.maximum(a, 1e-9)[:, None])
        A.append(a)
    P, Q, A = np.concatenate(P), np.concatenate(Q), np.concatenate(A)
    A = A * np.where(Q[:, 1] > .5, .05, 1) * np.where(Q[:, 2] < -.5, .15, 1)     # quase nada atrás e embaixo
    i = r.choice(len(P), n, p=A / A.sum())
    u, v = r.random(n), r.random(n)
    f = u + v > 1
    u, v = np.where(f, 1 - u, u), np.where(f, 1 - v, v)
    return P[i, 0] + (P[i, 1] - P[i, 0]) * u[:, None] + (P[i, 2] - P[i, 0]) * v[:, None], Q[i]


def orienta(normal, abre, giro):
    """Euler que põe o eixo Y da folha saindo da superfície, tombado para fora e girado em volta da normal."""
    out = np.empty((len(normal), 3))
    for i, (q, a, g) in enumerate(zip(normal, abre, giro)):
        z = Vector(q)
        t = z.orthogonal().normalized()
        t = Quaternion(z, g) @ t
        y = (t * math.cos(a) + z * math.sin(a)).normalized()
        x = y.cross(z).normalized()
        out[i] = Matrix((x, y, x.cross(y))).transposed().to_euler()
    return out


def montar():
    c = Cena(4.8, 12)
    c.mundo_hdri('forest', .55, 200, (1.0, .98, .82))
    r = np.random.default_rng(12)
    terra = mt.pedra('terra', (.075, .045, .026, 1), (.028, .018, .011, 1), 1.6, .92, 1.2, plana=True)
    x = np.linspace(-9, 9, 260)
    y = np.linspace(-6, 10, 230)
    X, Y = np.meshgrid(x, y)
    zc = .05 * np.sin(1.3 * X + .4) * np.cos(1.1 * Y) + .03 * np.sin(4.1 * X + 2 * Y) + .02 * np.sin(9 * X - 5 * Y)
    zc *= np.clip((np.hypot(X / 2.1, Y / .7) - .8) * 2, 0, 1)
    grade(c, x, y, zc - .01, terra, 'chao')
    musgo = mt.pedra('musgo', (.045, .080, .018, 1), (.018, .034, .010, 1), 2.5, .95, 1.3)
    t = Titulo(c, PROGRAMA, musgo, mt.madeira('tronco', (.30, .185, .10, 1), (.10, .055, .030, 1), 1.0, .72, .05), mt.esmalte('marfim', (.90, .84, .72, 1), .3), chanfro=.03)
    fm = verde('folha', (.115, .235, .030, 1), (.040, .125, .022, 1))
    fc = verde('broto', (.26, .37, .055, 1), (.17, .30, .045, 1), .45)
    pet, n, p = mt.novo('petala')
    n.poe(p.inputs['Base Color'], (.90, .87, .80, 1))
    p.inputs['Roughness'].default_value = .55
    p.inputs['Subsurface Weight'].default_value, p.inputs['Subsurface Scale'].default_value = .3, .1
    mio = mt.simples('miolo', (.85, .48, .06, 1), .7)
    prot = [folha(c, fm, .30, .35, -.22), folha(c, fm, .22, .25, -.32), folha(c, fc, .26, .5, -.12), flor(c, pet, mio)]
    N, M = 8600, 86
    P1, Q1 = amostra(t.letras, N, r)
    P2, Q2 = amostra(t.letras, 900, r)
    ok = (Q2[:, 1] < -.6) | (Q2[:, 2] > .6)
    P2, Q2 = P2[ok][:M], Q2[ok][:M]
    M = len(P2)
    # folhagem do chão
    G = 5200
    gx, gy = r.uniform(-6.5, 6.5, G), r.uniform(-4.2, 6.5, G)
    vale = ~((np.abs(gx) < 1.95) & (np.abs(gy) < .42)) & (r.random(G) < np.clip(.25 + .5 * np.hypot(gx / 3, (gy - .5) / 2), 0, 1)) & ((gy > -1.1) | (np.abs(gx) > 1.2) | (r.random(G) < .35))
    P3 = np.stack([gx, gy, np.zeros(G)], -1)[vale]
    G = len(P3)
    Q3 = np.tile([0, 0, 1.0], (G, 1)) + r.normal(0, .15, (G, 3))
    P = np.concatenate([P1, P2, P3])
    Q = np.concatenate([Q1, Q2, Q3])
    Q /= np.linalg.norm(Q, axis=1)[:, None]
    abre = np.concatenate([r.uniform(.12, .62, N), np.zeros(M), r.uniform(.3, 1.1, G)])
    rot = orienta(Q, abre, r.uniform(0, 6.28, len(P)))
    for i in range(N, N + M):                                       # flores: eixo Z = normal
        rot[i] = Vector(Q[i] + r.normal(0, .18, 3)).to_track_quat('Z', 'Y').to_euler()
    idx = np.concatenate([r.choice([0, 1, 2], N, p=[.42, .33, .25]), np.full(M, 3), r.choice([0, 1, 2], G, p=[.5, .35, .15])])
    esc = np.concatenate([r.uniform(.045, .088, N), r.uniform(.050, .080, M), r.uniform(.10, .30, G) * np.clip(.6 + np.abs(P3[:, 1]) * .16, .6, 1.5)])
    P[N:N + M] += Q[N:N + M] * .034
    nasce = np.concatenate([.75 + (P1[:, 0] + 1.7) / 3.4 * 1.35 + r.uniform(0, .35, N), 1.55 + (P2[:, 0] + 1.7) / 3.4 * 1.0 + r.uniform(0, .45, M), np.full(G, -9.0)])
    ins = Instancias(c, prot, P, rot, np.zeros(len(P)), idx)

    def brota(t):
        u = np.clip((t - nasce) / .75, 0, 1)
        k = 1 - np.exp(-5 * u) * np.cos(2 * np.pi * 1.1 * u)
        w = rot.copy()
        w[:, 0] += .035 * np.sin(2.6 * t + P[:, 0] * 2.2 + P[:, 1])
        w[:, 1] += .025 * np.sin(3.1 * t + P[:, 0] * 1.7)
        ins.poe(rot=w, esc=esc * np.where(u > 0, k, 0))
    c.por_quadro.append(brota)
    # orvalho
    Dn = 150
    P4, Q4 = P3[r.choice(G, Dn)], None
    gota = esfera(c, 1, mt.vidro('orvalho', (1, 1, 1, 1), 0, 1.33), seg=12)
    Instancias(c, [gota], P4 + np.c_[np.zeros((Dn, 2)), r.uniform(.05, .11, Dn)], esc=r.uniform(.008, .020, Dn), nome='orvalho')
    c.sol((.55, -.62, -.50), 4.2, 1.5, (1, .80, .52))
    c.area((-3.5, -5, 4), (0, 0, .7), 85, 3.2, (.95, 1, .92))
    c.so_em(c.area((-1.6, -4.2, 1.4), (0, 0, .2), 60, 1.6, (1, .95, .86)), t.prog)
    s = Centelha(c, .185, 34)
    s.animar(voo([(0, (-3.4, -1.3, .75)), (.8, (-2.0, -.95, 1.0)), (1.5, (-.5, -.85, 1.7)), (2.1, (1.0, -.7, 1.45)), (2.55, (1.2, -.3, 2.2))], t.pouso(.185), 3.1))
    s.intensidade(lambda t: 1.1 + lampejo(t, 3.1, 1.3))

    def cam(t):
        k = passo(t, .7, 3.1)
        return dict(pos=caminho([(0, (-3.1, -3.2, .72)), (.9, (-2.6, -3.5, .85)), (3.1, (0, -6.55, 1.30)), (4.8, (0, -6.15, 1.24))], t),
                    alvo=vmix((-1.5, 0, .85), (0, 0, .80), k), foco=vmix((-1.7, -.3, .8), (0, -.2, .85), k), lente=mix(52, 45, k), f=mix(3.4, 4.6, k), giro=mix(-3, 0, k))
    c.camera(cam, .11)
    c.calmos = [(3.4, 4.8)]
    c.ciclos = dict(max_bounces=4)
    c.pos.update(bloom=.07, risco=.03, exposicao=.28, saturacao=1.2)
    return c
