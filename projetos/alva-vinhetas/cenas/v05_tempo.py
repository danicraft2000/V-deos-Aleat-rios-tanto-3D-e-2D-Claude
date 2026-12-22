"""05 · TEMPO: alguém escreve no vidro embaçado e, por trás das letras, a serra amanhece depois da chuva."""
import cv2

from nucleo.base import *
from nucleo.letras import imagem, mascara
from nucleo.pecas import *
from nucleo import materiais as mt

PROGRAMA = 'TEMPO'
LX, LZ, PX = 9.0, 4.5, 2048


def montar():
    c = Cena(4.8, 5)
    r0 = np.random.default_rng(55)

    def serra(im, x, y, z):
        az = np.arctan2(x, y)
        sol = np.exp(-((az - .10) / .42) ** 2 - ((z - .015) / .055) ** 2)[..., None]
        im = im + sol * np.array((1.5, .62, .20), np.float32)
        for base, amp, cor_, f in ((.030, .034, (.050, .085, .110), 3.1), (-.012, .040, (.020, .046, .060), 5.3), (-.055, .040, (.006, .018, .024), 9.7)):
            h = base + amp * (np.sin(az * f + f) * .5 + np.sin(az * f * 2.3 + 1.7 * f) * .3 + np.sin(az * f * 5.9) * .12 + np.sin(az * f * 13) * .05)
            m = np.clip((h - z) / .004, 0, 1)[..., None]
            im = im * (1 - m) + (np.array(cor_, np.float32) + sol * .10) * m
        return im
    c.mundo_degrade([(-1, (.004, .010, .014)), (0, (.34, .20, .13)), (.05, (.13, .15, .17)), (.14, (.045, .095, .130)), (.4, (.022, .060, .090)), (1, (.012, .036, .056))], 1,
                    nuvens=.85, cor_nuvem=(.16, .19, .22), pintar=serra, larg=3072)
    # máscara do título, hora em que cada ponto é limpo pelo dedo e trilhas das gotas
    m, ponto_v, base = mascara(FB, FD, NOME, PROGRAMA, PX, LX, LZ, .34, .22)
    H, W = m.shape
    xx = (np.arange(W) + .5) / W * LX - LX / 2
    zz = LZ / 2 - (np.arange(H) + .5) / H * LZ
    X, Z = np.meshgrid(xx, zz)
    xs, l = FB.dispor(NOME)
    quando = np.full_like(m, 9.0)
    for i, ch in enumerate(NOME):
        x0 = xs[i] - l / 2 + FB.caixa(ch)[0]
        x1 = xs[i] - l / 2 + FB.caixa(ch)[1]
        d = .85 + .30 * i + .26 * (.55 * (1 - (Z - base).clip(0, 1)) + .45 * ((X - x0) / (x1 - x0)).clip(0, 1))
        ok = (X > x0 - .12) & (X < x1 + .12) & (Z > base - .1)
        quando = np.where(ok, np.minimum(quando, d), quando)
    quando = np.where(Z < base - .1, 2.15 + .5 * (X + l / 2) / l, quando)
    v2 = ponto_v(.19)                                               # e, por último, um círculo para o sol
    disco = np.hypot(X - v2.x, Z - v2.y)
    m = np.maximum(m, np.clip((.178 - disco) / .012, 0, 1))
    quando = np.where(disco < .20, 2.72 + .30 * (np.arctan2(X - v2.x, Z - v2.y) / (2 * np.pi) % 1), quando)
    ruidoso = cv2.GaussianBlur(r0.standard_normal((H, W)).astype(np.float32), (0, 0), 7)
    ruidoso /= ruidoso.std()
    m = np.clip((cv2.GaussianBlur(m, (0, 0), 3.0) + ruidoso * .05 - .30) / .32, 0, 1)
    trilha, tq = np.zeros_like(m), np.full_like(m, 9.0)
    gotas = []
    for k in range(13):
        gx = (-1 if k % 2 else 1) * r0.uniform(l / 2 + .20, 3.3)     # pelos lados, para não cortar as letras
        gz, t0, v = r0.uniform(.7, 1.9), r0.uniform(-.5, 2.6), r0.uniform(.45, 1.3)
        raio = r0.uniform(.034, .058)
        if k < 2:                                                    # duas pingam do pé das letras
            gx, gz, t0, v, raio = (-.41, .29)[k], base + .02, (2.95, 3.45)[k], .42, .028
        gotas.append((gx, gz, t0, v, raio, r0.uniform(0, 9)))
    desce = lambda g, t: g[1] - max(0, t - g[2]) * g[3] * (.75 + .35 * math.sin(3.1 * (t - g[2]) + g[5]))
    lado = lambda g, z: g[0] + .05 * math.sin(2.7 * z + g[5]) + .02 * math.sin(7 * z)
    for g in gotas:
        for t in np.arange(max(g[2], -.5), 5.0, .004):
            z = desce(g, t)
            if z < -LZ / 2:
                break
            j, i = int((LZ / 2 - z) / LZ * H), int((lado(g, z) + LX / 2) / LX * W)
            w = max(1, int(g[4] * .62 / LX * W))
            if 0 <= j < H:
                a = slice(max(0, i - w), i + w)
                trilha[j, a] = 1
                tq[j, a] = np.minimum(tq[j, a], t)
    trilha = cv2.GaussianBlur(trilha, (0, 0), 1.6)
    mapa1 = imagem('mapa_titulo', np.stack([m, np.minimum(quando + ruidoso * .012, 9) / 10, np.zeros_like(m)], -1))
    mapa2 = imagem('mapa_trilha', np.stack([trilha, cv2.erode(tq, np.ones((3, 3))) / 10, np.zeros_like(m)], -1))
    mat = bpy.data.materials.new('vidro_embacado')
    n = mt.Nos(mat.node_tree)
    mat.node_tree.nodes.clear()
    uv = n.coord('UV')
    T = n('Value')
    gravar(mat.node_tree, f'nodes["{T.name}"].outputs[0].default_value', [t / 10 for t in c.tempos()])

    def limpo(im):
        no = n('TexImage', Vector=uv, _extension='EXTEND')
        no.image = im
        s = n('SeparateColor', Color=no.outputs[0])
        return n.conta('MULTIPLY', s.outputs[0], n.faixa(n.conta('SUBTRACT', T, s.outputs[1]), .0, .0035))
    lim = n.conta('MAXIMUM', limpo(mapa1), limpo(mapa2))
    obj = n.coord('Object')
    micro = n.tex('grao', n.mapa(obj, (1, 1, 1), rot=(math.pi / 2, 0, 0)), .42, 'FLAT')
    mancha = n.tex('medio', n.mapa(obj, (1, 1, 1), rot=(math.pi / 2, 0, 0)), .16, 'FLAT')
    borda = n.conta('MULTIPLY', lim, n.conta('SUBTRACT', 1.0, lim))
    alt = n.conta('ADD', n.conta('MULTIPLY', borda, 2.2), n.conta('MULTIPLY', micro, n.conta('SUBTRACT', 1.0, lim)))
    nr = n.relevo(alt, .35, .02)
    nev = n('MixShader', Fac=n.conta('ADD', .20, n.conta('MULTIPLY', mancha, .22)))
    n.liga(n('BsdfRefraction', Color=(.93, .96, 1, 1), Roughness=.42, IOR=1.25, Normal=nr), nev.inputs[1])
    n.liga(n('BsdfDiffuse', Color=(.80, .88, .92, 1), Normal=nr), nev.inputs[2])
    cl = n('MixShader', Fac=n.conta('MULTIPLY', n('Fresnel', IOR=1.45, Normal=nr).outputs[0], .8))
    n.liga(n('BsdfRefraction', Color=(1, 1, 1, 1), Roughness=0, IOR=1.02, Normal=nr), cl.inputs[1])
    n.liga(n('BsdfGlossy', Roughness=.02, Normal=nr), cl.inputs[2])
    mx = n('MixShader', Fac=lim)
    n.liga(nev, mx.inputs[1])
    n.liga(cl, mx.inputs[2])
    n.liga(mx, n('OutputMaterial').inputs[0])
    placa(c, LX, LZ, mat, nome='vidro')
    # gotas: paradas e escorrendo
    agua = mt.vidro('agua', (1, 1, 1, 1), 0, 1.33)
    prot = []
    for k in range(3):
        o = esfera(c, 1, agua, seg=20, nome=f'gota{k}')
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        co[:, 0] *= 1 + .16 * np.sin(2 * co[:, 2] + k) + .05 * k
        co[:, 2] = co[:, 2] * (1.05 + .12 * k) - .10 * (co[:, 0] ** 2)
        co[:, 1] = np.minimum(co[:, 1] * .42, .02)
        o.data.vertices.foreach_set('co', co.ravel())
        prot.append(o)
    N = 1500
    px, pz = c.rng.uniform(-3.9, 3.9, N), c.rng.uniform(-2, 2, N)
    dentro = m[((LZ / 2 - pz) / LZ * H).astype(int), ((px + LX / 2) / LX * W).astype(int)] > .2
    tam = np.where(dentro, .010, 1) * (c.rng.exponential(.012, N) + .007).clip(0, .052)
    fixas = np.stack([px, np.full(N, -.001), pz], -1)
    pos = np.concatenate([fixas, np.zeros((len(gotas), 3))])
    esc = np.concatenate([tam, [g[4] for g in gotas]])
    ins = Instancias(c, prot, pos, esc=esc, idx=c.rng.integers(0, 3, len(pos)))

    def corre(t):
        p, e = pos.copy(), esc.copy()
        for k, g in enumerate(gotas):
            z = desce(g, t)
            p[N + k] = (lado(g, z), -.002, z)
        ins.poe(p, esc=e)
    c.por_quadro.append(corre)
    # o sol fica exatamente no vale do V, visto da posição final da câmera
    fimc = Vector((0, -6.35, .02))
    alvo_v = Vector((v2.x, 0, v2.y))
    longe = 4.4
    sol = fimc + (alvo_v - fimc) * longe
    s = Centelha(c, .19 * longe, 900, casca=False, brilho=2.6)
    s.animar(lambda t: vmix(sol + Vector((-1.4, 0, -5.4)), sol, freia(passo(t, .2, 3.3), 1)))
    s.intensidade(lambda t: mix(.6, 1, passo(t, .5, 3)) + lampejo(t, 3.2, .5))
    c.area((-4.5, -5.5, 3.5), (0, 0, 0), 250, 3.5, (.62, .82, 1))

    def cam(t):
        k = passo(t, .5, 3.2)
        return dict(pos=caminho([(0, (-2.05, -1.75, .62)), (.7, (-1.85, -1.95, .55)), (3.2, (0, -6.35, .02)), (4.8, (0, -6.05, .02))], t),
                    alvo=vmix((-1.45, 0, .42), (0, 0, .0), k), foco=vmix((-1.5, 0, .4), (0, 0, 0), k), lente=mix(52, 48, k), f=mix(2.4, 3.6, k), giro=mix(-4, 0, k))
    c.camera(cam, .08)
    c.calmos = [(0, .7), (3.2, 4.8)]
    c.ciclos = dict(transmission_bounces=4, max_bounces=6)
    c.pos.update(exposicao=.25, bloom=.085, risco=.012, vinheta=.42)
    return c
