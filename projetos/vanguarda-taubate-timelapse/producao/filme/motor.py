"""Motor de composição: reilumina as placas, põe céu, ar, brilho de lente e revela com AgX."""
import math
import os
import numpy as np
import numba as nb
import cv2
from .atmosfera import Atmosfera, ang_local, dir_local, posicao_sol, GIRO, _trans, _lut_trans, RT
from . import ceu as Ceu

AQUI = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(AQUI, '..', '..', 'build')
ATM = {}


def atm(tb=2.0):
    if tb not in ATM:
        ATM[tb] = Atmosfera(tb, cache=os.path.join(BUILD, 'lut'))
    return ATM[tb]


# ------------------------------------------------------------------ câmera
class Camera:
    def __init__(self, pos, alvo, lente, res, **k):
        self.pos, self.W, self.H = np.array(pos, float), int(res[0]), int(res[1])
        self.f = self.W * lente / 36
        fw = np.array(alvo, float) - self.pos
        self.fw = fw / np.linalg.norm(fw)
        r = np.cross(self.fw, [0, 0, 1])
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.fw)

    def raios(self, w, h):
        x, y = np.meshgrid((np.arange(w) + .5) * self.W / w - self.W / 2, self.H / 2 - (np.arange(h) + .5) * self.H / h)
        d = self.fw * self.f + x[..., None] * self.r + y[..., None] * self.u
        return (d / np.linalg.norm(d, axis=-1, keepdims=True)).astype(np.float32)

    def proj(self, P):
        """pontos do mundo -> x, y (pixels da placa), profundidade."""
        q = np.asarray(P, float) - self.pos
        z = q @ self.fw
        zz = np.where(z > .05, z, np.inf)
        return self.W / 2 + self.f * (q @ self.r) / zz, self.H / 2 - self.f * (q @ self.u) / zz, z

    def proj_dir(self, D):
        z = D @ self.fw
        zz = np.where(z > .01, z, np.inf)
        return self.W / 2 + self.f * (D @ self.r) / zz, self.H / 2 - self.f * (D @ self.u) / zz, z > .01


@nb.njit(parallel=True, fastmath=True, cache=True)
def duas_camadas(D, fio, frente, fundo, frac):
    """separa as amostras em volta de cada pixel (4x4 em 2x, peso maior no centro) em frente e fundo; D = 0 é céu, fio fica de fora."""
    H, W = frente.shape
    p = np.array([.12, .38, .38, .12], np.float32)
    for y in nb.prange(H):
        for x in range(W):
            lo, hi, alt = 1e9, 0.0, 0.0
            for i in range(4):
                for j in range(4):
                    b, c = min(max(2 * y - 1 + i, 0), 2 * H - 1), min(max(2 * x - 1 + j, 0), 2 * W - 1)
                    d = D[b, c]
                    if d > 0:
                        alt = d
                        if not fio[b, c]:
                            lo, hi = min(lo, d), max(hi, d)
            if hi == 0:                                            # só céu, ou só fio
                frente[y, x] = fundo[y, x] = alt if alt > 0 else 6e4
                frac[y, x] = 1
                continue
            m = np.sqrt(lo * hi)
            a0 = a1 = w0 = w1 = 0.0
            for i in range(4):
                for j in range(4):
                    b, c = min(max(2 * y - 1 + i, 0), 2 * H - 1), min(max(2 * x - 1 + j, 0), 2 * W - 1)
                    d = D[b, c]
                    if d > 0 and not fio[b, c]:
                        q = p[i] * p[j]
                        if d <= m:
                            a0 += q * d
                            w0 += q
                        else:
                            a1 += q * d
                            w1 += q
            if w1 == 0:
                w1, a1 = 1e-9, 1e-9 * a0 / w0
            elif w0 == 0:
                w0, a0 = 1e-9, 1e-9 * a1 / w1
            frente[y, x], fundo[y, x], frac[y, x] = a0 / w0, a1 / w1, w0 / (w0 + w1)


@nb.njit(parallel=True, fastmath=True, cache=True)
def fatia_neblina(T, ds, d1, d2, f, df, c, a, out):
    """transmitância por pixel a partir das fatias T (h, w, k): soma frente, fundo, fio e céu, cada um na sua distância exata."""
    H, W = d1.shape
    h, w, K = T.shape
    for y in nb.prange(H):
        fy = min(max((y + .5) * h / H - .5, 0.0), h - 1.001)
        j = int(fy)
        v = fy - j
        for x in range(W):
            fx = min(max((x + .5) * w / W - .5, 0.0), w - 1.001)
            i = int(fx)
            u = fx - i
            p, q, r, s = (1 - v) * (1 - u), (1 - v) * u, v * (1 - u), v * u
            wf = min(c[y, x], a[y, x])
            wo = a[y, x] - wf
            t = 0.0
            for n in range(4):
                if n == 0:
                    g, d = 1 - a[y, x], ds[K - 1]
                elif n == 1:
                    g, d = wo * f[y, x], d1[y, x]
                elif n == 2:
                    g, d = wo * (1 - f[y, x]), d2[y, x]
                else:
                    g, d = wf, df[y, x]
                if g < .002:
                    continue
                k = 0
                while k < K - 1 and ds[k] < d:
                    k += 1
                b = T[j, i, k] * p + T[j, i + 1, k] * q + T[j + 1, i, k] * r + T[j + 1, i + 1, k] * s
                z, e = 0.0, 0.0
                if k:
                    z = T[j, i, k - 1] * p + T[j, i + 1, k - 1] * q + T[j + 1, i, k - 1] * r + T[j + 1, i + 1, k - 1] * s
                    e = ds[k - 1]
                t += g * np.exp(-(z + (b - z) * min((d - e) / (ds[k] - e), 1.0)))
            out[y, x] = t


def az_el(D):
    return 90 - GIRO - np.degrees(np.arctan2(D[..., 1], D[..., 0])), np.degrees(np.arcsin(np.clip(D[..., 2], -1, 1)))


# ------------------------------------------------------------------ núcleo de reiluminação
@nb.njit(parallel=True, fastmath=True, cache=True)
def _relight(G, w, d0, d1, fd, S, R, wr, sh, shm, out):
    n, H, W, _ = G.shape
    m = R.shape[0]
    for y in nb.prange(H):
        for x in range(W):
            s = sh[y, x]
            for c in range(3):
                a = 0.0
                for k in range(n):
                    if w[k, c] != 0:
                        a += G[k, y, x, c] * w[k, c]
                if S[c] > 0:
                    b = (d0[y, x, c] * (1 - fd) + d1[y, x, c] * fd) * s
                    for k in range(m):
                        if wr[k] > 0:
                            b += R[k, y, x, c] * wr[k] * shm
                    a += b * S[c]
                out[y, x, c] = a


@nb.njit(parallel=True, fastmath=True, cache=True)
def _ar(L, alfa, dist, col, k, esc):
    """névoa seca do ar: atenua com a distância e soma a cor do céu junto ao horizonte (por coluna)."""
    H, W, _ = L.shape
    for y in nb.prange(H):
        for x in range(W):
            d = dist[y, x] / esc
            a = alfa[y, x]
            for c in range(3):
                t = math.exp(-d * k[c])
                L[y, x, c] = L[y, x, c] * t + col[x, c] * (1 - t) * a


@nb.njit(parallel=True, fastmath=True, cache=True)
def _mistura(A, B, m, out):
    H, W, C = A.shape
    for y in nb.prange(H):
        for x in range(W):
            t = m[y, x]
            for c in range(C):
                out[y, x, c] = A[y, x, c] * (1 - t) + B[y, x, c] * t


@nb.njit(parallel=True, fastmath=True, cache=True)
def _compoe(L, alfa, ceu, out):
    H, W, _ = L.shape
    for y in nb.prange(H):
        for x in range(W):
            t = 1 - alfa[y, x]
            for c in range(3):
                out[y, x, c] = L[y, x, c] + ceu[y, x, c] * t


@nb.njit(parallel=True, fastmath=True, cache=True)
def _lut3(img, lut, ev, out):
    n = lut.shape[0]
    H, W, _ = img.shape
    for y in nb.prange(H):
        p = np.empty(3)
        for x in range(W):
            for c in range(3):
                v = max(img[y, x, c] * ev, 1e-7)
                p[c] = min(max((math.log2(v) + 12.5) / 20.0, 0.0), 1.0) * (n - 1.0001)
            i, j, k = int(p[0]), int(p[1]), int(p[2])
            a, b, g = p[0] - i, p[1] - j, p[2] - k
            for c in range(3):
                q00 = lut[i, j, k, c] * (1 - g) + lut[i, j, k + 1, c] * g
                q01 = lut[i, j + 1, k, c] * (1 - g) + lut[i, j + 1, k + 1, c] * g
                q10 = lut[i + 1, j, k, c] * (1 - g) + lut[i + 1, j, k + 1, c] * g
                q11 = lut[i + 1, j + 1, k, c] * (1 - g) + lut[i + 1, j + 1, k + 1, c] * g
                out[y, x, c] = (q00 * (1 - b) + q01 * b) * (1 - a) + (q10 * (1 - b) + q11 * b) * a


_LUT = {}


def lut_agx(look='AgX - Medium High Contrast'):
    if look not in _LUT:
        f = os.path.join(BUILD, 'lut', 'agx_' + ''.join(ch for ch in look if ch.isalnum()) + '.npy')
        if not os.path.exists(f):
            import glob
            import PyOpenColorIO as O
            import importlib.util
            raiz = os.path.dirname(importlib.util.find_spec('bpy').origin)
            cfg = O.Config.CreateFromFile(glob.glob(os.path.join(raiz, '**', 'colormanagement', 'config.ocio'), recursive=True)[0])
            n = 65
            v = 2.0 ** (np.linspace(0, 1, n) * 20 - 12.5)
            g = np.stack(np.meshgrid(v, v, v, indexing='ij'), -1).reshape(-1, 3).astype(np.float32)
            t = O.LookTransform(src='Linear Rec.709', dst='AgX Base sRGB', looks=look) if False else None
            dv = O.DisplayViewTransform(src=cfg.getColorSpace('scene_linear').getName(), display='sRGB', view='AgX')
            lv = O.LegacyViewingPipeline()
            lv.setDisplayViewTransform(dv)
            lv.setLooksOverrideEnabled(True)
            lv.setLooksOverride(look)
            cpu = lv.getProcessor(cfg).getDefaultCPUProcessor()
            q = np.ascontiguousarray(g)
            cpu.applyRGB(q)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            np.save(f, q.reshape(n, n, n, 3))
        _LUT[look] = np.load(f).astype(np.float32)
    return _LUT[look]


def revela(L, ev, look='AgX - Medium High Contrast'):
    out = np.empty_like(L)
    _lut3(L, lut_agx(look), float(ev), out)
    return out


# ------------------------------------------------------------------ brilho de lente
def brilho(L, ev, forca=.055, limiar=None):
    """glare: soma de gaussianas em pirâmide sobre a imagem HDR (com teto para não estourar)."""
    H, W = L.shape[:2]
    x = np.minimum(L, 60 / ev)
    b = np.zeros_like(L)
    a = cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    for i, (s, p) in enumerate(((2, .36), (3.5, .26), (5, .18), (6, .12), (7, .08))):
        g = cv2.GaussianBlur(a, (0, 0), s)
        b += p * cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        a = cv2.resize(a, (max(8, a.shape[1] // 2), max(8, a.shape[0] // 2)), interpolation=cv2.INTER_AREA)
    return L * (1 - forca) + b * forca


def ponto(img, x, y, cor, s=1.6):
    """acrescenta um ponto de luz gaussiano."""
    H, W = img.shape[:2]
    r = int(4 * s + 2)
    x0, y0 = int(math.floor(x)) - r, int(math.floor(y)) - r
    xs, ys = np.arange(max(0, x0), min(W, x0 + 2 * r + 1)), np.arange(max(0, y0), min(H, y0 + 2 * r + 1))
    if len(xs) and len(ys):
        g = np.exp(-((xs + .5 - x)[None] ** 2 + (ys + .5 - y)[:, None] ** 2) / (2 * s * s)) / (2 * math.pi * s * s)
        img[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] += (g[..., None] * np.asarray(cor)).astype(np.float32)


def estrela(img, x, y, cor, comp=60, pontas=6, ang=.26, esp=.8):
    """raios de difração de uma luz forte."""
    H, W = img.shape[:2]
    r = int(comp)
    xs, ys = np.arange(max(0, int(x) - r), min(W, int(x) + r + 1)), np.arange(max(0, int(y) - r), min(H, int(y) + r + 1))
    if not len(xs) or not len(ys):
        return
    dx, dy = np.meshgrid(xs + .5 - x, ys + .5 - y)
    t = np.zeros(dx.shape)
    for i in range(pontas // 2):
        a = ang + i * 2 * math.pi / pontas
        al, ac = np.abs(dx * math.cos(a) + dy * math.sin(a)), np.abs(-dx * math.sin(a) + dy * math.cos(a))
        t += np.exp(-(ac / (esp * (1 + al * .004))) ** 2) * np.clip(1 - al / comp, 0, 1) ** 2.4
    img[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] += (t[..., None] * np.asarray(cor)).astype(np.float32)


# ------------------------------------------------------------------ céu completo
_ts = {}


def sol_alto(el, h, tb=2.0):
    """cor do sol a uma altitude h (as nuvens continuam acesas depois do pôr do sol)."""
    k = (h, tb)
    e = np.linspace(-6, 90, 385)
    if k not in _ts:
        o, L = np.zeros(3), []
        for q in e:
            mu = math.sin(math.radians(q))
            r = RT + h
            if mu < 0 and r * r * (mu * mu - 1) + RT * RT >= 0:
                L.append([0, 0, 0])
                continue
            _trans(r, mu, tb, o)
            L.append(o.copy())
        L = np.array(L)
        # poeira e espalhamento múltiplo tiram um pouco da saturação do sol rasante
        lu = L @ np.array([.30, .55, .15])
        q = np.clip(1 - e / 14, 0, 1)[:, None] * .42
        L = L * (1 - q) + lu[:, None] * np.array([1.35, .92, .66]) * q
        # penumbra do disco solar no horizonte
        L = np.stack([np.convolve(np.pad(L[:, c], 2, mode='edge'), np.ones(5) / 5, 'valid') for c in range(3)], 1)
        _ts[k] = L
    return np.array([np.interp(el, e, _ts[k][:, c]) for c in range(3)])


class Fundo:
    """céu + nuvens + estrelas para uma câmera."""

    def __init__(self, cam, esc=.5, alfa=None):
        self.cam = cam
        self.w, self.h = int(cam.W * esc), int(cam.H * esc)
        self.D = cam.raios(self.w, self.h)
        self.az, self.el = az_el(self.D)
        self.masc = np.ones((self.h, self.w), np.uint8)
        if alfa is not None:
            a = cv2.erode(cv2.resize(alfa, (self.w, self.h), interpolation=cv2.INTER_AREA), np.ones((3, 3)))
            self.masc = (a < .995).astype(np.uint8)
        self.mf = self.masc.astype(np.float32)
        g = cv2.GaussianBlur(self.mf, (0, 0), 2.5)
        self.mg = np.maximum(g, 1e-3)
        k = np.nonzero((self.masc == 0) & (g > 2e-3))
        self.buraco = k if len(k[0]) else None
        self.est = Ceu.Estrelas(os.path.join(AQUI, '..', 'dados'))
        self.col_az = az_el(cam.raios(cam.W, 9)[4])[0]
        self.gx, self.gy = np.meshgrid(np.arange(self.w, dtype=np.float32), np.arange(self.h, dtype=np.float32))
        self.fluxo = self._fluxo()

    def _fluxo(self, alt=1.9, e=.02):
        """quantos pixels a nuvem anda na imagem quando o vento a leva 1 km em x e em y."""
        D = self.cam.raios(self.w // 8, self.h // 8).astype(float)
        P = D * (alt / np.maximum(D[..., 2:], math.sin(math.radians(3))))
        r = []
        for v in ((e / 2, 0, 0), (0, e / 2, 0)):
            (xa, ya, _), (xb, yb, _) = self.cam.proj_dir(P - v), self.cam.proj_dir(P + v)
            for q in (xa - xb, ya - yb):
                r.append(cv2.resize((q / e * self.w / self.cam.W).astype(np.float32), (self.w, self.h), interpolation=cv2.INTER_LINEAR))
        return r

    def _rastro(self, N, bx, by, obturador=.5):
        """rastro de movimento das nuvens, como num obturador de 180 graus. bx, by: km por quadro."""
        ax, ay, cx, cy = self.fluxo
        dx, dy = (ax * bx + cx * by) * obturador, (ay * bx + cy * by) * obturador
        c = np.hypot(dx, dy)
        if c.max() < 1:
            return N
        k = 1 / (1 + c / 150)                                  # dias que voam: rastro longo, mas a nuvem ainda se reconhece
        dx, dy = dx * k, dy * k
        m = self.mf
        q = np.ascontiguousarray(N[..., :4] * m[..., None])
        o = dict(interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        for f in (1 / 3, 1 / 9, 1 / 27):
            a, b = (self.gx + dx * f, self.gy + dy * f), (self.gx - dx * f, self.gy - dy * f)
            q = (q + cv2.remap(q, *a, **o) + cv2.remap(q, *b, **o)) / 3
            m = (m + cv2.remap(m, *a, **o) + cv2.remap(m, *b, **o)) / 3
        N[..., :4] = np.where(m[..., None] > .02, q / np.maximum(m, .02)[..., None], N[..., :4])
        return N

    def horizonte(self, el, az, tb=2.0, elev=2.5):
        """cor do céu junto ao horizonte por coluna da imagem."""
        return atm(tb).ceu(el, az, np.full(len(self.col_az), elev), self.col_az).astype(np.float32)

    def desenha(self, az, el, nuv, tb=2.0, lst=0.0, noite=None, estrelas=1.0, passos=90, sem=0, poluicao=(0, 0, 0), ganho_nuv=1.0):
        """devolve (radiância do céu HxWx3 em resolução de placa, transmitância das nuvens, disco do sol visível)."""
        A = atm(tb)
        S = A.ceu(el, az, self.el, self.az)
        zen = A.ceu(el, az, np.array([90., 35., 35., 35.]), np.array([0., az, az + 120, az + 240])).mean(0)
        pol = np.asarray(poluicao, np.float32)
        hz = np.exp(-np.maximum(self.el, 0) / 16.0)[..., None]
        ar_noite = np.array([4.6e-6, 7.8e-6, 1.65e-5])
        S = S + ar_noite + pol * (.10 + hz)
        s = dir_local(az, el)
        if nuv is not None:
            N = Ceu.nuvens(self.D, self.masc, s, passos=passos, sem=sem, **nuv)
            if self.buraco is not None:                                 # atrás de folhas e fios: continua a nuvem vizinha (sem isso sobra um contorno claro)
                y, x = self.buraco
                N[y, x] = (cv2.GaussianBlur(N * self.mf[..., None], (0, 0), 2.5) / self.mg[..., None])[y, x]
            q = np.ascontiguousarray(N[..., :3])                      # tira o pontilhado sem borrar o contorno: mais forte nas nuvens próximas
            m3, m5 = cv2.medianBlur(q, 3), cv2.medianBlur(q, 5)
            N[..., :3] = m3 + (m5 - m3) * np.clip((self.el - 11) / 12, 0, 1)[..., None].astype(np.float32)
            N = cv2.GaussianBlur(N, (0, 0), .75)
            if nuv.get('bx') or nuv.get('by'):
                N = self._rastro(N, nuv['bx'], nuv['by'])
            sc = sol_alto(el, 2300.0, tb) * ganho_nuv
            sci = sol_alto(el, 8500.0, tb) * ganho_nuv
            d = N[..., 3:4]
            ar = np.exp(-d / 46.0 * np.array([.55, .85, 1.5], np.float32))
            C = N[..., 1:2] * sc * 2.3 + N[..., 2:3] * (zen * 1.55 + sc * .012 + pol * 1.1 + ar_noite * .55) + N[..., 4:5] * sci * 1.9
            S = S * N[..., :1] + C * ar + S * (1 - ar) * (1 - N[..., :1])
            T = N[..., 0]
        else:
            T = np.ones((self.h, self.w), np.float32)
        S = S.astype(np.float32)
        out = cv2.resize(S, (self.cam.W, self.cam.H), interpolation=cv2.INTER_CUBIC)
        np.maximum(out, 0, out=out)
        Tg = cv2.resize(T.astype(np.float32), (self.cam.W, self.cam.H), interpolation=cv2.INTER_LINEAR)
        if estrelas > 0 and el < -7:
            k = float(np.clip((-7 - el) / 7, 0, 1)) ** 1.5 * estrelas
            e = self.est.desenha(self.cam.proj_dir, self.cam.W, self.cam.H, lst) * 5.5e-5
            mw = self.est.via_lactea(self.D, lst) * 1.15e-5
            mw = cv2.resize(mw.astype(np.float32) * np.clip(self.el / 12, 0, 1)[..., None].astype(np.float32), (self.cam.W, self.cam.H), interpolation=cv2.INTER_LINEAR)
            out += (e + mw) * k * Tg[..., None] ** 2
        # disco do sol
        x, y, v = self.cam.proj_dir(s[None])
        disco = None
        if v[0] and el > -.6 and -40 < x[0] < self.cam.W + 40 and -40 < y[0] < self.cam.H + 40:
            xi, yi = int(np.clip(x[0], 0, self.cam.W - 1)), int(np.clip(y[0], 0, self.cam.H - 1))
            c = A.sol(el) * float(Tg[yi, xi])
            r = self.cam.f * math.radians(.30)
            yy, xx = np.ogrid[-int(r) - 3:int(r) + 4, -int(r) - 3:int(r) + 4]
            m = np.clip(r + .5 - np.hypot(xx, yy), 0, 1)
            y0, x0 = yi - int(r) - 3, xi - int(r) - 3
            ya, yb, xa, xb = max(0, y0), min(self.cam.H, y0 + m.shape[0]), max(0, x0), min(self.cam.W, x0 + m.shape[1])
            if ya < yb and xa < xb:
                out[ya:yb, xa:xb] += (m[ya - y0:yb - y0, xa - x0:xb - x0, None] * c * 900).astype(np.float32)
            disco = (float(x[0]), float(y[0]), c)
        return out, Tg, disco


# ------------------------------------------------------------------ luz da cena
def pesos_luz(P, az, el, tb, cob=0.0, noite=None, poluicao=(0, 0, 0), luar=0.0):
    """pesos (grupo, rgb) para a placa: céu em três lobos + luzes da noite."""
    L = atm(tb).lobos(el, az)
    if cob > 0:                                            # nublado: sol espalhado vira domo branco
        E = sol_alto(max(el, -1.5), 2300.0, tb) * max(0.0, math.sin(math.radians(max(el, 0))) + .02)
        L = L * (1 - .55 * cob)
        L[0] += cob * .34 * E / math.pi
    L[0] += np.array([.9e-5, 1.25e-5, 2.1e-5]) * (1 + luar) + np.asarray(poluicao) * .30
    w = np.zeros((len(P.grupos), 3), np.float32)
    for k, g in enumerate(P.grupos):
        if g in ('ceu', 'leste', 'oeste'):
            w[k] = L[('ceu', 'leste', 'oeste').index(g)]
        elif noite and g in noite:
            w[k] = noite[g]
    return w


def ilumina(P, az, el, tb=2.0, cob=0.0, noite=None, sombra=None, sombra_media=1.0, sel=None, poluicao=(0, 0, 0), forca_sol=1.0, luar=0.0):
    """radiância da cena sob o sol (az, el) e as luzes da noite."""
    w = pesos_luz(P, az, el, tb, cob, noite, poluicao, luar)
    S = (atm(tb).sol(el) * forca_sol).astype(np.float32)
    out = np.empty((P.H, P.W, 3), np.float32)
    if S.max() > 1e-5:
        i, j, f = P.sol(az, el, sel)
        d0, d1 = P.direto[i].astype(np.float32), P.direto[j].astype(np.float32)
        wr = P.rebote(az, el)
    else:
        S = np.zeros(3, np.float32)
        d0 = d1 = np.zeros((1, 1, 3), np.float32)
        f, wr = 0.0, np.zeros(len(P.R), np.float32)
    sh = np.ones((P.H, P.W), np.float32) if sombra is None else sombra
    _relight(P.G, w, d0, d1, f, S, P.R, wr, sh, float(sombra_media), out)
    if P.emissao is not None and noite and 'casas' in noite:
        out += P.emissao * np.asarray(noite['casas'], np.float32)
    return out


def sombra_nuvens(P, az, el, nuv):
    """sombra das nuvens sobre a cena."""
    if nuv is None or el <= 0:
        return None, 1.0
    return amplia_sombra(P, mapa_sombra(P, az, el, nuv))


def mapa_sombra(P, az, el, nuv):
    """quanto do sol passa pelas nuvens, em 1/4 da resolução."""
    return Ceu.sombra(np.clip(P.pos[::4, ::4, :2], -3e4, 3e4) / 1000, dir_local(az, max(el, 2.0)), **nuv)


def amplia_sombra(P, s):
    s = cv2.resize(cv2.GaussianBlur(s, (0, 0), 1.2), (P.W, P.H), interpolation=cv2.INTER_LINEAR)
    return s, float(np.clip(s[P.dist < 300].mean() if (P.dist < 300).any() else 1, 0, 1))


def branco(el):
    """balanço de branco parcial da câmera com o sol baixo (ganho rgb)."""
    e = [-12, -7, -3.5, -1, .5, 3, 7, 14, 25]
    return np.array([np.interp(el, e, v) for v in ([1, 1, .93, .84, .82, .87, .94, .98, 1], [1, 1, 1, 1.0, 1.0, 1.0, 1, 1, 1], [1, 1, 1.07, 1.20, 1.26, 1.17, 1.07, 1.02, 1])], np.float32)


def realce(el):
    """filtro graduado: quanto o chão é clareado em relação ao céu quando o sol está baixo."""
    return float(np.interp(el, [-12, -7, -3, 0, 5, 12, 30], [1.0, 1.25, 1.75, 2.0, 1.62, 1.32, 1.14]))


def exposicao(el, noite=0.0, vies=0.0):
    """ganho de exposição ao longo do dia, como o 'holy grail' dos fotógrafos de timelapse."""
    e = [-90, -14, -10, -8, -6, -4.5, -3, -1.5, 0, 2, 5, 10, 20, 40, 90]
    v = [11.8, 11.8, 11.5, 11.0, 10.1, 9.05, 7.9, 6.85, 5.85, 4.65, 3.90, 3.36, 2.98, 2.78, 2.68]
    return 2.0 ** (float(np.interp(el, e, v)) + vies)
