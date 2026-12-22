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
            subprocess.check_call(['g++', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', so, src])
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


# ------------------------------------------------------------------ estrelas reais
class Estrelas:
    """catálogo até magnitude 8 (d3-celestial, BSD) + Via Láctea por contornos suavizados."""

    def __init__(self, pasta):
        d = np.load(os.path.join(pasta, 'estrelas.npz'))
        self.ra, self.de, self.mag, self.cor, self.mw = d['ra'], d['de'], d['mag'], d['cor'], d['mw'].astype(np.float32)

    @staticmethod
    def _horiz(ra, de, lst, lat=-23.0361):
        H, la = np.radians(lst - ra), math.radians(lat)
        d = np.radians(de)
        el = np.arcsin(np.sin(la) * np.sin(d) + np.cos(la) * np.cos(d) * np.cos(H))
        az = np.arctan2(-np.sin(H) * np.cos(d), np.sin(d) * math.cos(la) - np.cos(d) * np.cos(H) * math.sin(la))
        return np.degrees(az), np.degrees(el)

    def desenha(self, proj, W, H, lst, lim=7.6, ganho=1.0):
        """imagem (H, W, 3) linear das estrelas. proj: função (dir local n x 3) -> x, y, visível."""
        from .atmosfera import dir_local
        k = self.mag < lim
        az, el = self._horiz(self.ra[k], self.de[k], lst)
        a = el > .5
        d = dir_local(az[a], el[a])
        x, y, v = proj(d)
        v &= (x > 1) & (y > 1) & (x < W - 3) & (y < H - 3)
        x, y = x[v], y[v]
        ext = np.exp(-.22 / np.maximum(np.sin(np.radians(el[a][v])), .03))
        f = 10 ** (-.4 * (self.mag[k][a][v] - 1.0)) * ganho * ext
        c = self.cor[k][a][v] * f[:, None]
        im = np.zeros((H, W, 3), np.float32)
        s = .62 + .55 * np.clip((2.2 - self.mag[k][a][v]) / 3.5, 0, 1)
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        for dy in range(-1, 3):
            for dx in range(-1, 3):
                w = np.exp(-((xi + dx - x) ** 2 + (yi + dy - y) ** 2) / (2 * s * s)) / (2 * math.pi * s * s)
                np.add.at(im, (np.clip(yi + dy, 0, H - 1), np.clip(xi + dx, 0, W - 1)), (c * w[:, None]).astype(np.float32))
        return im

    def via_lactea(self, dirs, lst):
        """brilho da Via Láctea por direção (0..1). dirs em (…,3) no referencial local."""
        from .atmosfera import GIRO
        az = 90 - GIRO - np.degrees(np.arctan2(dirs[..., 1], dirs[..., 0]))
        el = np.arcsin(np.clip(dirs[..., 2], -1, 1))
        la, A = math.radians(-23.0361), np.radians(az)
        de = np.arcsin(np.sin(la) * np.sin(el) + np.cos(la) * np.cos(el) * np.cos(A))
        Hh = np.arctan2(-np.sin(A) * np.cos(el), np.sin(el) * math.cos(la) - np.cos(el) * np.cos(A) * math.sin(la))
        ra = (lst - np.degrees(Hh)) % 360
        h, w = self.mw.shape[:2]
        x, y = ra / 360 * w, (90 - np.degrees(de)) / 180 * (h - 1)
        import cv2
        m = np.concatenate([self.mw, self.mw[:, :2]], 1)
        return cv2.remap(m, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR)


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
