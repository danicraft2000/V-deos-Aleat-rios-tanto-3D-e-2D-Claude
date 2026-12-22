"""Interface das nuvens em C++ e céu estrelado real."""
import ctypes
import json
import math
import os
import subprocess
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(AQUI, '..', '..', 'build')
_lib = None


def lib(semente=11):
    global _lib
    if _lib is None:
        so, src = os.path.join(BUILD, 'libnuvens.so'), os.path.join(AQUI, 'nuvens.cpp')
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            novo = f'{so}.{os.getpid()}'                           # troca de uma vez: outro processo pode estar usando a biblioteca atual
            subprocess.check_call(['g++', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', novo, src])
            os.replace(novo, so)
        _lib = ctypes.CDLL(so)
        _lib.prepara(ctypes.c_int(semente))
        _lib.sem = semente
    elif _lib.sem != semente:
        _lib.prepara(ctypes.c_int(semente))
        _lib.sem = semente
    return _lib


def _p(a, t=ctypes.c_float):
    return a.ctypes.data_as(ctypes.POINTER(t))


NUV = dict(base=1.35, topo=2.9, cob=.32, dens=55.0, escala=4.6, erosao=.62, vx=0.0, vy=0.0, evo=0.0, cirro=.35, estrato=0.0, clima=34.0)


def _par(k):
    q = dict(NUV, **k)
    return np.array([q[a] for a in NUV], np.float32)


def nuvens(dirs, masc, sol, passos=100, sem=0, semente=11, **k):
    d = np.ascontiguousarray(dirs.reshape(-1, 3), np.float32)
    m = np.ascontiguousarray(masc.reshape(-1), np.uint8)
    out = np.empty((len(d), 5), np.float32)
    s, p = np.asarray(sol, np.float32), _par(k)
    lib(semente).nuvens(_p(d), _p(m, ctypes.c_uint8), len(d), _p(p), _p(s), _p(out), passos, ctypes.c_uint32(sem))
    return out.reshape(*dirs.shape[:-1], 5)


def sombra(xy_km, sol, semente=11, **k):
    d = np.ascontiguousarray(xy_km.reshape(-1, 2), np.float32)
    out = np.empty(len(d), np.float32)
    s, p = np.asarray(sol, np.float32), _par(k)
    lib(semente).sombra(_p(d), len(d), _p(p), _p(s), _p(out))
    return out.reshape(xy_km.shape[:-1])


def neblina(cam, dirs, dist, ro, z0, H, esc=420.0, vx=0.0, vy=0.0, evo=0.0, contraste=.7, sem=0, semente=11):
    d = np.ascontiguousarray(dirs.reshape(-1, 3), np.float32)
    t = np.ascontiguousarray(dist.reshape(-1), np.float32)
    out = np.empty((len(d), 2), np.float32)
    c = np.asarray(cam, np.float32)
    f = ctypes.c_float
    lib(semente).neblina(_p(c), _p(d), _p(t), len(d), f(ro), f(z0), f(H), f(esc), f(vx), f(vy), f(evo), f(contraste), _p(out), ctypes.c_uint32(sem))
    return out.reshape(*dist.shape, 2)


FATIAS = np.array([8, 16, 26, 38, 52, 70, 95, 130, 180, 260, 400, 700, 1500, 9000], np.float32)


def neblina_fatias(cam, dirs, ro, z0, H, esc=420.0, vx=0.0, vy=0.0, evo=0.0, contraste=.7, sem=0, semente=11):
    """espessura óptica acumulada da neblina até cada distância de FATIAS, por raio: matriz (h, w, fatias)."""
    d = np.ascontiguousarray(dirs.reshape(-1, 3), np.float32)
    out = np.empty((len(d), len(FATIAS)), np.float32)
    c, f = np.asarray(cam, np.float32), ctypes.c_float
    lib(semente).neblina_fatias(_p(c), _p(d), len(d), _p(FATIAS), len(FATIAS), f(ro), f(z0), f(H), f(esc), f(vx), f(vy), f(evo), f(contraste), _p(out), ctypes.c_uint32(sem))
    return out.reshape(*dirs.shape[:2], len(FATIAS))


# ------------------------------------------------------------------ estrelas reais
class Estrelas:
    """catálogo até magnitude 8 (d3-celestial, BSD) + Via Láctea por contornos suavizados."""

    def __init__(self, pasta):
        d = np.load(os.path.join(pasta, 'estrelas.npz'))
        self.ra, self.de, self.mag, self.cor, self.mw = d['ra'], d['de'], d['mag'], d['cor'], d['mw'].astype(np.float32)
        self.po = poeira_de_estrelas()

    @staticmethod
    def _horiz(ra, de, lst, lat=-23.0361):
        H, la = np.radians(lst - ra), math.radians(lat)
        d = np.radians(de)
        el = np.arcsin(np.sin(la) * np.sin(d) + np.cos(la) * np.cos(d) * np.cos(H))
        az = np.arctan2(-np.sin(H) * np.cos(d), np.sin(d) * math.cos(la) - np.cos(d) * np.cos(H) * math.sin(la))
        return np.degrees(az), np.degrees(el)

    def desenha(self, proj, W, H, lst, lim=7.6, ganho=1.0, gama=.42):
        """imagem (H, W, 3) linear das estrelas. proj: função (dir local n x 3) -> x, y, visível."""
        from .atmosfera import dir_local
        k = self.mag < lim
        az, el = self._horiz(self.ra[k], self.de[k], lst)
        a = el > .5
        d = dir_local(az[a], el[a])
        x, y, v = proj(d)
        v &= (x > 1) & (y > 1) & (x < W - 3) & (y < H - 3)
        x, y = x[v], y[v]
        ext = np.exp(-.13 / np.maximum(np.sin(np.radians(el[a][v])), .03))
        f = 10 ** (-.4 * gama * (self.mag[k][a][v] - 1.0)) * ganho * ext       # gama < 1 levanta as estrelas fracas, como em foto de longa exposição
        c = self.cor[k][a][v] * f[:, None]
        im = np.zeros((H, W, 3), np.float32)
        s = .66 + .80 * np.clip((3.6 - self.mag[k][a][v]) / 4.5, 0, 1) ** 1.3
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        for dy in range(-3, 5):
            for dx in range(-3, 5):
                w = np.exp(-((xi + dx - x) ** 2 + (yi + dy - y) ** 2) / (2 * s * s))          # valor de pico, não fluxo
                np.add.at(im, (np.clip(yi + dy, 0, H - 1), np.clip(xi + dx, 0, W - 1)), (c * w[:, None]).astype(np.float32))
        return im

    def fracas(self, proj, W, H, lst):
        """as estrelas que dão o grão fino da Via Láctea (abaixo do limite do catálogo)."""
        from .atmosfera import dir_local
        ra, de, f, cor = self.po
        az, el = self._horiz(ra, de, lst)
        a = np.where(el > 1)[0]
        x, y, v = proj(dir_local(az[a], el[a]))
        v &= (x > 1) & (y > 1) & (x < W - 2) & (y < H - 2)
        a, x, y = a[v], x[v] - .5, y[v] - .5
        c = cor[a] * (f[a] * np.exp(-.16 / np.maximum(np.sin(np.radians(el[a])), .05)))[:, None]
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        u, w = x - xi, y - yi
        im = np.zeros((H * W, 3), np.float32)
        for dy, dx, k in ((0, 0, (1 - u) * (1 - w)), (0, 1, u * (1 - w)), (1, 0, (1 - u) * w), (1, 1, u * w)):
            j = (yi + dy) * W + xi + dx
            for q in range(3):
                im[:, q] += np.bincount(j, c[:, q] * k, H * W).astype(np.float32)
        return im.reshape(H, W, 3)

    def via_lactea(self, dirs, lst):
        """cor da Via Láctea por direção (…,3). dirs no referencial local."""
        import cv2
        from .atmosfera import GIRO
        az = 90 - GIRO - np.degrees(np.arctan2(dirs[..., 1], dirs[..., 0]))
        el = np.arcsin(np.clip(dirs[..., 2], -1, 1))
        la, A = math.radians(-23.0361), np.radians(az)
        de = np.arcsin(np.sin(la) * np.sin(el) + np.cos(la) * np.cos(el) * np.cos(A))
        Hh = np.arctan2(-np.sin(A) * np.cos(el), np.sin(el) * math.cos(la) - np.cos(el) * np.cos(A) * math.sin(la))
        ra = np.radians(lst) - Hh
        # equatorial -> galáctico (J2000)
        q = np.stack([np.cos(de) * np.cos(ra), np.cos(de) * np.sin(ra), np.sin(de)], -1)
        g = q @ np.array([[-.0548755604, -.8734370902, -.4838350155], [.4941094279, -.4448296300, .7469822445], [-.8676661490, -.1980763734, .4559837762]]).T
        l, b = np.degrees(np.arctan2(g[..., 1], g[..., 0])) % 360, np.degrees(np.arcsin(np.clip(g[..., 2], -1, 1)))
        if Estrelas._tex is None:
            Estrelas._tex = textura_galactica()
        T = Estrelas._tex
        h, w = T.shape[0], T.shape[1] - 2
        v = cv2.remap(T, (l / 360 * w).astype(np.float32), ((b + 40) / 80 * (h - 1)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        return v

    _tex = None


def textura_galactica(W=6144, H=1366, semente=8):
    """Via Láctea procedural em (longitude, latitude) galácticas: disco, bulbo, nuvens de estrelas, faixa de poeira e nebulosas nas posições reais."""
    import cv2
    f = os.path.join(BUILD, 'lut', f'galaxia4_{W}.npy')
    if os.path.exists(f):
        return np.load(f).astype(np.float32)
    r = np.random.default_rng(semente)

    def fbm(cel, oit, ganho=.55):
        o, a, t = np.zeros((H, W), np.float32), 1.0, 0.0
        for k in range(oit):
            c = cel / 2 ** k                                       # graus por célula
            nx, ny = int(round(360 / c)), int(80 / c) + 3
            g_ = r.normal(size=(ny, nx)).astype(np.float32)
            g_ = np.concatenate([g_[:, -3:], g_, g_[:, :3]], 1)
            m = np.float32([[W / nx, 0, -3 * W / nx], [0, H / (ny - 3), -H / (ny - 3)]])
            o += a * cv2.warpAffine(g_, m, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            t += a * a
            a *= ganho
        return o / math.sqrt(t)
    l = np.linspace(0, 360, W, endpoint=False, dtype=np.float32)[None]
    b = np.linspace(-40, 40, H, dtype=np.float32)[:, None]
    ll = np.where(l > 180, l - 360, l)
    G = lambda c, s: np.exp(-(((ll - c + 180) % 360 - 180) / s) ** 2)
    B = .20 + .80 * G(0, 34) + .32 * G(28, 9) + .30 * G(78, 16) + .34 * G(-73, 13) + .16 * G(-45, 25) + .10 * G(130, 25)
    sg = 3.3 + 5.8 * G(0, 22)
    n1, n2 = fbm(9, 7), fbm(3.2, 6)
    n3 = fbm(1.1, 5)
    v = B * (.78 * np.exp(-(b + .6) ** 2 / (2 * sg ** 2)) + .22 * np.exp(-np.abs(b) / (1.35 * sg))) * np.exp(.15 * n1 + .13 * n2 + .11 * n3)
    # poeira: a Grande Fenda, do Cisne ao Centauro, mais filamentos
    bd = .9 * np.sin(np.radians(ll * 2.1 + 20)) + .9 * fbm(42, 3) + .55 * n1
    wd = 1.7 + 2.3 * G(20, 26) + 1.0 * G(-40, 30)
    gr = np.exp(.62 * fbm(7, 8, .62) + .35 * n3)                       # borda fractal da poeira
    tau = (1.9 * G(16, 44) + 1.2 * G(-32, 34) + .5) * np.exp(-(np.abs(b - bd) / wd) ** 1.7) * gr
    fil = np.clip(1.15 - np.abs(fbm(11, 8, .6)) * 1.9, 0, None) ** 1.6
    tau += 1.1 * fil * np.exp(-np.abs(b - 3 * G(8, 40)) / 6.5) * (.35 + G(10, 60))
    v = v * np.exp(-tau)
    v *= np.exp(.12 * r.normal(size=v.shape).astype(np.float32))           # estrelas que o olho não separa
    q = np.clip(G(0, 30) * np.exp(-(b / 11) ** 2) + .25 * tau, 0, 1)[..., None]
    C = v[..., None] * (np.array([.86, .93, 1.10], np.float32) * (1 - q) + np.array([1.12, .90, .68], np.float32) * q)
    for lo, la, s, a in ((6.0, -1.2, .26, .62), (7.0, -.25, .10, .42), (15.1, -.7, .15, .5), (17.0, .8, .18, .36), (85.2, -.6, .5, .12), (78, 2, 1.0, .07), (287.6, -.7, .5, .95), (353, .7, .22, .36), (351.2, .7, .20, .36), (206.3, -2.1, .4, .3), (209, -19.4, .3, .8)):
        dl = (l - lo + 180) % 360 - 180
        C += (a * np.exp(-((dl * np.cos(np.radians(la))) ** 2 + (b - la) ** 2) / (2 * s * s)) * np.exp(.5 * n2))[..., None] * np.array([1.0, .30, .42], np.float32)
    C = np.concatenate([C, C[:, :2]], 1).astype(np.float32)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    np.save(f, C.astype(np.float16))
    return C


def poeira_de_estrelas(n=230000, semente=4):
    """estrelas fracas inventadas: posição sorteada pelo brilho da galáxia, brilho e cor sorteados."""
    f = os.path.join(BUILD, 'lut', f'poeira_{n}.npz')
    if os.path.exists(f):
        d = np.load(f)
        return d['ra'], d['de'], d['f'], d['cor']
    T = textura_galactica()[:, :-2].mean(-1)
    h, w = T.shape
    r = np.random.default_rng(semente)
    b = np.linspace(-40, 40, h)
    p = (np.minimum(T, np.percentile(T, 99.7)) + .035) * np.cos(np.radians(b))[:, None]
    c = np.cumsum(p.ravel())
    k = np.searchsorted(c, r.random(n) * c[-1])
    l, b = np.radians((k % w + r.random(n)) / w * 360), np.radians((k // w + r.random(n)) / (h - 1) * 80 - 40)
    G = np.array([[-.0548755604, -.8734370902, -.4838350155], [.4941094279, -.4448296300, .7469822445], [-.8676661490, -.1980763734, .4559837762]])
    q = np.stack([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)], -1) @ G
    t_ = r.random((n, 1))
    cor = np.where(t_ < .5, np.array([1.0, .93, .82]), np.where(t_ < .75, np.array([1.0, .80, .58]), np.array([.80, .90, 1.15])))
    d = dict(ra=(np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360).astype(np.float32), de=np.degrees(np.arcsin(np.clip(q[:, 2], -1, 1))).astype(np.float32),
             f=(.030 * r.pareto(2.1, n) + .020).clip(0, .22).astype(np.float32), cor=cor.astype(np.float32))
    np.savez(f, **d)
    return d['ra'], d['de'], d['f'], d['cor']


def prepara_estrelas(json_estrelas, json_mw, saida):
    """converte o catálogo (RA/Dec/magnitude/cor) e rasteriza a Via Láctea."""
    import cv2
    f = json.load(open(json_estrelas))['features']
    ra = np.array([q['geometry']['coordinates'][0] for q in f]) % 360
    de = np.array([q['geometry']['coordinates'][1] for q in f])
    mag = np.array([float(q['properties']['mag']) for q in f])
    bv = np.array([float(q['properties'].get('bv') or .5) for q in f]).clip(-.35, 1.9)
    T = 4600 * (1 / (.92 * bv + 1.7) + 1 / (.92 * bv + .62))
    c = np.stack([np.interp(T, [2500, 3500, 4500, 5500, 6500, 8000, 12000, 30000], v) for v in ([1, 1, 1, 1, 1, .82, .68, .58], [.45, .66, .82, .93, 1, .92, .82, .74], [.16, .38, .62, .84, 1, 1.12, 1.25, 1.35])], 1)
    W, H = 2048, 1024
    M = np.zeros((H, W), np.float32)
    for n, q in enumerate(json.load(open(json_mw))['features']):
        A = np.zeros((H, W), np.float32)
        for pol in q['geometry']['coordinates']:
            for anel in pol:
                p = np.array(anel)
                x = np.unwrap(np.radians(p[:, 0]))
                x = np.degrees(x)
                for d in (-720, -360, 0, 360, 720):
                    cv2.fillPoly(A, [np.round(np.c_[(x + d) / 360 * W, (90 - p[:, 1]) / 180 * H] * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4)
        M += cv2.GaussianBlur(A, (0, 0), 12 - n) * .2
    rng = np.random.default_rng(2)
    n = sum(cv2.resize(rng.normal(size=(max(4, H >> k), max(8, W >> k))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * .6 ** (7 - k) for k in range(2, 7))
    M = np.clip(M * (1 + .35 * n / n.std()), 0, None)
    M = cv2.GaussianBlur(M, (0, 0), 2)
    np.savez_compressed(saida, ra=ra.astype(np.float32), de=de.astype(np.float32), mag=mag.astype(np.float32), cor=c.astype(np.float32), mw=(M / M.max()).astype(np.float16))
