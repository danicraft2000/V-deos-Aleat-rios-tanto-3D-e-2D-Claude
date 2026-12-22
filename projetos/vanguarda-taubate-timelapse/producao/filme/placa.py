"""Placas renderizadas -> matrizes limpas (sem ruído) por grupo de luz, prontas para reiluminar.

uso: python -m filme.placa <pasta_da_placa> [...]      # gera <pasta>/limpa/*.npy
"""
import json
import os
import sys
import numpy as np

CEU = ('ceu', 'leste', 'oeste')
NOITE = ('poste', 'sede', 'torre', 'baliza', 'baliza2', 'casas')


def _canais(f):
    import OpenEXR
    d = {}
    for p in OpenEXR.File(f).parts:
        for k, v in p.channels.items():
            d[k.replace('ViewLayer.', '')] = v.pixels
    return d


def _amplia(q, al, nm, d):
    """luz rebatida em meia resolução -> resolução cheia: separa a cor da superfície, amplia só a iluminação e recoloca a textura."""
    import cv2
    H, W = al.shape[:2]
    h, w = q.shape[:2]
    if (h, w) != (H, W):
        a2, n2 = (np.ascontiguousarray(cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA)) for x in (al, nm))
        q = d(q, a2, n2, aux=True)
        E = q / (a2 + .02)
        v = (a2.max(-1, keepdims=True) > .012).astype(np.float32)
        E *= v
        for s in (1.2, 4, 14):                         # preenche o entorno das silhuetas
            b, bv = cv2.GaussianBlur(E, (0, 0), s), cv2.GaussianBlur(v, (0, 0), s)[..., None]
            E = np.where(v > 0, E, b / np.maximum(bv, 1e-4))
            v = np.maximum(v, (bv > .02).astype(np.float32))
        q = cv2.resize(E, (W, H), interpolation=cv2.INTER_LINEAR) * (al + .02) * (al.max(-1, keepdims=True) > .002)
    else:
        q = d(q, al, nm, aux=True)
    return np.clip(q, 0, 6e4).astype(np.float16)


def geometria(pasta):
    """distância, posição e índice em 1x. Nas bordas vale a distância do objeto, não a do céu atrás (senão a névoa apaga fios e galhos finos)."""
    import cv2
    sai = os.path.join(pasta, 'limpa')
    P, I = np.load(os.path.join(pasta, 'pos.npy'), mmap_mode='r'), np.load(os.path.join(pasta, 'idx.npy'), mmap_mode='r')
    cam = np.array(json.load(open(os.path.join(pasta, 'camera.json')))['pos'], np.float32)
    h, w = I.shape[0] // 2, I.shape[1] // 2
    I2, P2 = np.asarray(I[:2 * h, :2 * w]), P[:2 * h, :2 * w]
    D = np.linalg.norm(P2 - cam, axis=-1)
    ob = (I2 != 0) | (np.abs(P2).sum(-1) > 1e-6)
    T = np.where(ob, np.exp(-D / 9000.0), 0).reshape(h, 2, w, 2).sum((1, 3))
    n = ob.reshape(h, 2, w, 2).sum((1, 3))
    d = np.where(n > 0, -9000.0 * np.log(np.maximum(T / np.maximum(n, 1), 1e-6)), 6e4).astype(np.float32)
    al = np.load(os.path.join(sai, 'alfa.npy')).astype(np.float32)
    viz = cv2.erode(d, np.ones((5, 5), np.uint8))
    d = np.where((n == 0) & (al > .004), viz, d)
    np.save(os.path.join(sai, 'dist.npy'), d.astype(np.float32))
    np.save(os.path.join(sai, 'pos1.npy'), np.ascontiguousarray(P2[::2, ::2]).astype(np.float32))
    np.save(os.path.join(sai, 'idx1.npy'), np.ascontiguousarray(I2[::2, ::2]))


def limpa(pasta):
    """tira o ruído de cada grupo com albedo e normal pré-filtrados e grava em float16."""
    import pyoidn
    sai = os.path.join(pasta, 'limpa')
    os.makedirs(sai, exist_ok=True)

    def d(c, a=None, n=None, hdr=True, aux=False, q='high'):
        return pyoidn.denoise(np.ascontiguousarray(c, np.float32), a, n, hdr=hdr, clean_aux=aux, quality=q)

    def poe(nome, v):
        np.save(os.path.join(sai, nome + '.npy'), np.clip(v, 0, 6e4).astype(np.float16))
    b = _canais(os.path.join(pasta, 'base.exr'))
    al = np.ascontiguousarray(d(np.clip(b['Denoising Albedo'].astype(np.float32), 0, 1), hdr=False))
    nm = np.ascontiguousarray(d(np.stack([b['Denoising Normal.' + c] for c in 'XYZ'], -1).astype(np.float32), hdr=False))
    poe('albedo', al)
    np.save(os.path.join(sai, 'normal.npy'), nm.astype(np.float16))
    alfa = np.repeat(b['Combined'][..., 3:4].astype(np.float32), 3, 2)
    poe('alfa', np.clip(d(alfa, al, nm, hdr=False, aux=True)[..., 0], 0, 1))
    if b['Emission'].max() > 0:
        poe('emissao', b['Emission'].astype(np.float32))
    grupos = []
    for g in CEU + NOITE:
        v = b.get('Combined_' + g)
        if v is None or (g not in CEU and float(v.max()) <= 0):
            continue
        poe(g, d(v.astype(np.float32), al, nm, aux=True))
        grupos.append(g)
    json.dump(grupos, open(os.path.join(sai, 'grupos.json'), 'w'))
    f = os.path.join(pasta, 'direto.npy')
    if os.path.exists(f):
        q = np.load(f, mmap_mode='r')
        o = np.lib.format.open_memmap(os.path.join(sai, 'direto.npy'), 'w+', np.float16, q.shape)
        for i in range(len(q)):
            o[i] = np.clip(d(q[i].astype(np.float32), al, nm, aux=True, q='fast'), 0, 6e4)
        o.flush()
        del q, o
        os.remove(f)
    r = np.load(os.path.join(pasta, 'rebote_bruto.npy'), mmap_mode='r')
    np.save(os.path.join(sai, 'rebote.npy'), np.stack([_amplia(q.astype(np.float32), al, nm, d) for q in r]))
    os.remove(os.path.join(pasta, 'rebote_bruto.npy'))
    geometria(pasta)
    fios(pasta)
    print('LIMPA', pasta, grupos, 'rebotes', len(r), flush=True)


def _segue(r, k, y, x, ty, tx, sig, out):
    """média de r / média de k caminhando pelo fio a partir de cada pixel, nos dois sentidos (peso gaussiano, bilinear)."""
    global _segue_nb
    if _segue_nb is None:
        import numba as nb

        @nb.njit(parallel=True, fastmath=True)
        def f(r, k, y, x, ty, tx, sig, out):
            H, W = k.shape
            n = int(2.2 * sig)
            for j in nb.prange(len(y)):
                a0 = a1 = a2 = p = 0.0
                for lado in (-1.0, 1.0):
                    fy, fx = float(y[j]), float(x[j])
                    oy, ox = ty[y[j], x[j]] * lado, tx[y[j], x[j]] * lado
                    for t in range(n):
                        i0, j0 = int(fy), int(fx)
                        if fy < 0 or fx < 0 or i0 >= H - 1 or j0 >= W - 1:
                            break
                        if t > 0 or lado > 0:
                            u, v, g = fy - i0, fx - j0, np.exp(-t * t / (2 * sig * sig))
                            for di, wi in ((0, 1 - u), (1, u)):
                                for dj, wj in ((0, 1 - v), (1, v)):
                                    q = g * wi * wj
                                    p += q * k[i0 + di, j0 + dj]
                                    a0 += q * r[i0 + di, j0 + dj, 0]
                                    a1 += q * r[i0 + di, j0 + dj, 1]
                                    a2 += q * r[i0 + di, j0 + dj, 2]
                        c, d = ty[int(fy + .5), int(fx + .5)], tx[int(fy + .5), int(fx + .5)]
                        e = c * oy + d * ox
                        if abs(e) > .8:                            # perto de um cruzamento segue reto
                            oy, ox = (c, d) if e > 0 else (-c, -d)
                        fy += oy
                        fx += ox
                p = max(p, 1e-4)
                out[j, 0], out[j, 1], out[j, 2] = a0 / p, a1 / p, a2 / p
        _segue_nb = f
    _segue_nb(r, k, y, x, ty, tx, sig, out)


_segue_nb = None


def fios(pasta, longo=15.0):
    """a luz direta tem uma amostra no centro de cada pixel e o brilho do fio (ou cano, grade, arame) é mais fino que isso: ora pega, ora não, e o fio sai picotado.
    Troca por: cobertura x média da luz ao longo do fio + (1 - cobertura) x fundo limpo ao lado. A energia total fica igual."""
    import cv2
    sai = os.path.join(pasta, 'limpa')
    I = np.load(os.path.join(pasta, 'idx.npy'), mmap_mode='r')
    q = np.load(os.path.join(sai, 'direto.npy'), mmap_mode='r+')
    n, H, W, _ = q.shape
    b = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
    I = np.asarray(I[:2 * H, :2 * W])
    c = (I == 10).astype(np.uint8)
    for j in (2, 6, 16, 17):                                       # peças finas de uma cor só: guarda-corpo, canos, grades, arame farpado, andaime
        m = (I == j).astype(np.uint8)
        c |= m & ~cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) & 1
    fino = c
    c = cv2.resize(b(c.astype(np.float32), .9), (W, H), interpolation=cv2.INTER_AREA)
    y, x = np.where(c > .015)
    if len(y):
        y0, y1, x0, x1 = max(0, y.min() - 40), min(H, y.max() + 41), max(0, x.min() - 40), min(W, x.max() + 41)
        c = np.ascontiguousarray(c[y0:y1, x0:x1])
        gy, gx = (cv2.Sobel(b(c, 1.2), cv2.CV_32F, *o) for o in ((0, 1), (1, 0)))
        a = .5 * np.arctan2(2 * b(gx * gy, 2.5), b(gx * gx, 2.5) - b(gy * gy, 2.5))      # direção que atravessa o fio
        ty, tx = np.cos(a), -np.sin(a)                                                   # e a que corre por ele
        y, x = np.where(c > .015)
        c[c <= .015] = 0
        D = np.linalg.norm(np.load(os.path.join(pasta, 'pos.npy'), mmap_mode='r')[2 * y0:2 * y1, 2 * x0:2 * x1] - np.array(json.load(open(os.path.join(pasta, 'camera.json')))['pos'], np.float32), axis=-1)
        m = fino[2 * y0:2 * y1, 2 * x0:2 * x1].astype(np.float32)
        r = np.stack([cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA), cv2.resize(m * D, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA), c], -1)
        v = np.empty((len(y), 3), np.float32)
        _segue(np.ascontiguousarray(r), np.ones_like(c), y, x, ty, tx, longo, v)
        np.savez(os.path.join(sai, 'fio.npz'), y=y + y0, x=x + x0, cob=np.clip(v[:, 2], 0, 1).astype(np.float16), dist=(v[:, 1] / np.maximum(v[:, 0], 1e-4)).astype(np.float32))
        k, limpo = c[y, x][:, None], (c == 0).astype(np.float32)
        pesos = [(s, b(limpo, s)) for s in (1.2, 3.0, 8.0)]
        antes = np.empty((n, len(y), 3), np.float16)
        for i in range(n):
            D = np.ascontiguousarray(q[i, y0:y1, x0:x1], np.float32)
            antes[i] = D[y, x]
            m, F, ok = D * limpo[..., None], np.zeros((len(y), 3), np.float32), np.zeros(len(y), bool)
            for s, w in pesos:                                     # fundo: vizinho limpo mais próximo; em feixe de fios, busca mais longe
                v = ~ok & (w[y, x] > .02)
                if v.any():
                    F[v] = b(m, s)[y[v], x[v]] / w[y[v], x[v]][:, None]
                    ok |= v
            r = np.zeros_like(D)
            r[y, x] = D[y, x] - (1 - k) * F
            fio = np.empty((len(y), 3), np.float32)
            _segue(r, c, y, x, ty, tx, longo, fio)
            q[i, y0 + y, x0 + x] = np.clip(k * np.maximum(fio, 0) + (1 - k) * F, 0, 6e4)
        q.flush()
        np.savez(os.path.join(sai, 'fios_antes.npz'), y=y + y0, x=x + x0, v=antes)
    json.dump(dict(pixels=len(y), sois=n), open(os.path.join(sai, 'fios.json'), 'w'))
    print('FIOS', pasta, len(y), 'pixels,', n, 'sóis', flush=True)


class Placa:
    """acesso aos dados de uma placa; grupos empilhados em float32 para o núcleo de reiluminação."""

    def __init__(self, pasta):
        self.raiz, self.p = pasta, os.path.join(pasta, 'limpa')
        j = lambda n: json.load(open(n))
        self.cj = j(os.path.join(pasta, 'camera.json'))
        self.cam = np.array(self.cj['pos'], float)
        self.grupos = j(os.path.join(self.p, 'grupos.json'))
        self.direto = np.load(os.path.join(self.p, 'direto.npy'), mmap_mode='r')
        f = os.path.join(pasta, 'faixas.json')
        self.faixas = j(f) if os.path.exists(f) else {}
        self.sois = np.array(j(os.path.join(pasta, 'direto.json')))
        self.rsois = np.array(j(os.path.join(pasta, 'rebote.json')))
        self.G = np.stack([self._l(g) for g in self.grupos])
        self.R = np.load(os.path.join(self.p, 'rebote.npy')).astype(np.float32)
        self.alfa, self.albedo = self._l('alfa'), self._l('albedo')
        self.dist, self.pos, self.idx = (np.load(os.path.join(self.p, n + '.npy')) for n in ('dist', 'pos1', 'idx1'))
        import cv2                                                 # as folhas balançam ~1 pixel: o céu vizinho herda a distância delas, senão a borda recebe a névoa do horizonte
        self.dist = np.where(self.dist > 5e4, cv2.erode(self.dist, np.ones((9, 9), np.uint8)), self.dist)
        f = os.path.join(self.p, 'emissao.npy')
        self.emissao = np.load(f).astype(np.float32) if os.path.exists(f) else None
        self.H, self.W = self.alfa.shape
        self._cam = None
        self.telhas = self._telhas()
        self.folhas = self._folhas()
        self.terra = self._terra()
        self._poste()

    def camadas(self):
        """para a neblina: distância da frente, do fundo e fração da frente em cada pixel (amostras em 2x), mais a distância e a cobertura do fio."""
        if self._cam is None:
            from . import motor as M
            P, I = (np.load(os.path.join(self.raiz, n + '.npy'), mmap_mode='r') for n in ('pos', 'idx'))
            h, w = 2 * self.H, 2 * self.W
            P, I = P[:h, :w], np.asarray(I[:h, :w])
            D = np.linalg.norm(P - np.float32(self.cam), axis=-1).astype(np.float32)
            D[(I == 0) & (np.abs(P).sum(-1) <= 1e-6)] = 0
            q = [np.empty((self.H, self.W), np.float32) for _ in range(3)]
            M.duas_camadas(D, (I == 10), *q)
            c, d = np.zeros((self.H, self.W), np.float32), np.full((self.H, self.W), 100, np.float32)
            f = os.path.join(self.p, 'fio.npz')
            if os.path.exists(f):
                z = np.load(f)
                c[z['y'], z['x']], d[z['y'], z['x']] = z['cob'], z['dist']
            self._cam = (*q, d, c)
        return self._cam

    def _folhas(self, s=2.2, k=.36):
        """o redutor de ruído borra folhas miúdas: devolve o contraste pela geometria (folha da frente mais clara, vão mais escuro)."""
        import cv2
        m = (np.isin(self.idx, (8, 15)) & (self.dist < 160)).astype(np.float32)
        if m.sum() < 50:
            return None
        g = lambda q: cv2.GaussianBlur(q, (0, 0), s)
        w, d = np.maximum(g(m), 1e-3), (np.minimum(self.dist, 500) * m).astype(np.float32)
        a = g(d) / w
        q = np.clip((a - d) / np.sqrt(np.maximum(g(d * d) / w - a * a, 1e-5) + 1e-4), -2.2, 1.6)
        q -= g(q * m) / w
        return np.where(m > 0, np.exp(k * q), 1).astype(np.float32)[..., None]

    def _poste(self, teto=.0004):
        """transformador e poste ficam a um metro da lâmpada: segura o brilho deles para não virarem um borrão branco à noite."""
        import cv2
        if 'poste' not in self.grupos:
            return
        ano = int(''.join(c for c in self.cj['cena'] if c.isdigit())[:4])
        teto *= {1988: 50, 1998: 64}.get(ano, 74)                  # mesma escala das intensidades de tomadas.NOITE
        g = self.G[self.grupos.index('poste')]
        m = cv2.dilate((self.idx == 9).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        v = g[m]
        l = np.maximum(v.mean(-1, keepdims=True), 1e-9)
        g[m] = v * np.where(l > teto, (teto + (l - teto) / (1 + (l - teto) / (.8 * teto))) / l, 1)

    def _terra(self, a=-.30, b=.18, perto=95.0):
        """rua de terra (só na câmera A de 1988): a pista é uma tira com degrau reto na borda. Devolve de onde copiar terra e capim para
        trocar o degrau por uma transição irregular: (linhas, colunas, peso da terra, amostra da terra, amostra do capim)."""
        import cv2
        if self.cj['cam'] != 'A' or not self.cj['cena'].startswith('c1988'):
            return None
        e, x0, y0, nx, ny = .05, -75.0, -45.0, 3000, 2400          # mapa do chão com 5 cm por célula: distância até a borda, positiva dentro da rua
        q = np.zeros((ny, nx), np.uint8)
        for c in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados', 'rua_terra.json'))).values():
            cv2.fillPoly(q, [np.round((np.array(c) - (x0, y0)) / e).astype(np.int32)], 1)
        sd = (cv2.distanceTransform(q, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - q, cv2.DIST_L2, 5)) * e
        r, z = np.random.default_rng(5), 0
        for s, k in ((2.2, .5), (6, .8), (16, 1.0)):                # torrões, tufos e curvas largas
            n = cv2.GaussianBlur(r.normal(size=(ny, nx)).astype(np.float32), (0, 0), s)
            z = z + n / n.std() * k
        z /= z.std()
        mx, my = ((self.pos[..., i].astype(np.float32) - o) / e for i, o in ((0, x0), (1, y0)))
        le = lambda f: cv2.remap(f.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderValue=-9)
        chao = (self.idx == 7) & (self.dist < perto)
        S, c = np.where(chao, le(sd), 0), chao.astype(np.float32)
        S = cv2.GaussianBlur(S, (0, 0), 1.6) / np.maximum(cv2.GaussianBlur(c, (0, 0), 1.6), 1e-3)   # atravessa folhas e o vão sob a pista
        gy, gx = np.gradient(cv2.GaussianBlur(S * c, (0, 0), 3) / np.maximum(cv2.GaussianBlur(c, (0, 0), 3), 1e-3))
        f = (self.idx == 8).astype(np.float32)
        solta = (f > 0) & (cv2.blur(f, (7, 7)) < .55) & (np.abs(S) < .35) & (cv2.blur(c, (7, 7)) > .3)   # folha isolada em cima do degrau sai junto
        y, x = np.where((chao & (np.abs(S) < .80)) | solta)
        s, gx, gy = S[y, x], gx[y, x], gy[y, x]
        g2 = np.maximum(gx * gx + gy * gy, 2e-5)

        def vai(alvo, serve):                                      # pixel onde a distância até a borda vale 'alvo'; se cair em outra coisa, tenta mais adiante
            v, u, ok = y.copy(), x.copy(), np.zeros(len(y), bool)
            for f in (1, 1.25, 1.6, 2.1, 2.8):
                d = (alvo - s) * f / g2
                a, b = (np.clip(np.round(c + d * g), 0, m - 1).astype(np.int32) for c, g, m in ((y, gy, self.H), (x, gx, self.W)))
                k = ~ok & serve(a, b) & (np.abs(self.dist[a, b] - self.dist[y, x]) < 5)
                v[k], u[k], ok = a[k], b[k], ok | k
            return (v, u), ok
        A, oa = vai(np.where(s < b, 2 * b - s, s), lambda v, u: chao[v, u] & (S[v, u] > b - .03))
        B, ob = vai(np.where(s > a, 2 * a - s, s), lambda v, u: (self.idx[v, u] == 8) | (chao[v, u] & (S[v, u] < a + .03)))
        w = np.clip((s + .10 + .13 * le(z)[y, x]) / .16 + .5, 0, 1)
        w = np.where(oa & ob, w * w * (3 - 2 * w), oa)             # só um lado encontrado: usa ele inteiro
        ok = oa | ob
        return y[ok], x[ok], w[ok, None].astype(np.float32), tuple(c[ok] for c in A), tuple(c[ok] for c in B)

    def _telhas(self, longe=70.0, sigma=7.0):
        """águas de telhado de fibrocimento distantes: a ondulação fica menor que 3 pixels e vira serrilhado em arcos (moiré)."""
        import cv2
        I, P, A = self.idx, self.pos, self.albedo
        k = ((I >= 1000) | (((I == 12) | (I == 2)) & (P[..., 2] > 1.5))) & (self.dist > longe) & (self.dist < 400)
        k[[0, -1]] = k[:, [0, -1]] = False
        y, x = np.where(k)
        if not len(y):
            return []
        n = np.cross(P[y, x + 1] - P[y, x - 1], P[y + 1, x] - P[y - 1, x]).astype(np.float64)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        n *= np.sign(n[:, 2:3] + 1e-9)
        a = A[y, x]
        ok = (n[:, 2] > .80) & (n[:, 2] < .9999) & (a.max(1) - a.min(1) < .22 * (a.max(1) + 1e-6))
        y, x, n = y[ok], x[ok], n[ok]
        L = []
        for q in np.unique(I[y, x]):
            j = I[y, x] == q
            h = n[j, :2] - np.median(n[j, :2], 0)
            if j.sum() < 150:
                continue
            u = np.linalg.svd(np.cov(n[j, :2].T))[0][:, 0]
            t = n[j, :2] @ u
            lados = [np.ones(len(t), bool)] if t.std() < .06 else [t > (t.min() + t.max()) / 2, t <= (t.min() + t.max()) / 2]
            for d in lados:
                yy, xx = y[j][d], x[j][d]
                if len(yy) < 120:
                    continue
                r = int(sigma * 3)
                y0, y1, x0, x1 = max(0, yy.min() - r), min(self.H, yy.max() + r + 1), max(0, xx.min() - r), min(self.W, xx.max() + r + 1)
                m = np.zeros((y1 - y0, x1 - x0), np.float32)
                m[yy - y0, xx - x0] = 1
                m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
                w = cv2.GaussianBlur(m, (0, 0), sigma)
                L.append((slice(y0, y1), slice(x0, x1), m[..., None], (m / np.maximum(w, 1e-3))[..., None], np.maximum(A[y0:y1, x0:x1], .02), sigma))
        return L

    def desonda(self, L):
        """alisa só a luz dentro de cada água do telhado; a cor e a sujeira ficam como estão."""
        import cv2
        for ys, xs, m, inv, a, s in self.telhas:
            q = L[ys, xs]
            e = cv2.GaussianBlur(q / a * m, (0, 0), s) * inv
            L[ys, xs] = q * (1 - m) + e * a * m
        if self.folhas is not None:
            L *= self.folhas
        if self.terra is not None:
            y, x, w, a, b = self.terra
            L[y, x] = L[a] * w + L[b] * (1 - w)
        return L

    def _l(self, n):
        return np.load(os.path.join(self.p, n + '.npy')).astype(np.float32)

    @staticmethod
    def _dir(az, el):
        a, e = np.radians(az), np.radians(el)
        return np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)

    def sol(self, az, el, sel=None):
        """índices e peso das duas posições renderizadas vizinhas do sol pedido (sel = faixa de índices do caminho)."""
        a, b = self.faixas.get(sel, sel) if sel else (0, len(self.sois))
        S = self._dir(*self.sois[a:b].T)
        d = self._dir(az, el)
        if len(S) == 1:
            return a, a, 0.0
        # projeta no segmento mais próximo do caminho
        s0, e = S[:-1], S[1:] - S[:-1]
        t = np.clip(((d - s0) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
        k = int(np.argmin(((s0 + e * t[:, None] - d) ** 2).sum(1)))
        return a + k, a + k + 1, float(t[k])

    def rebote(self, az, el):
        """combinação suave das luzes rebatidas mais próximas."""
        c = self._dir(*self.rsois.T) @ self._dir(az, el)
        a = np.arccos(np.clip(c, -1, 1))
        w = 1 / (a + .06) ** 3
        w[np.argsort(w)[:-3]] = 0
        return (w / w.sum()).astype(np.float32)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'fios':                                             # só os fios, em placas já limpas
        for p in a[1:]:
            if not os.path.exists(os.path.join(p, 'limpa', 'fios.json')):
                fios(p)
    else:
        for p in a:
            limpa(p)
