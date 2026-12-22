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
    print('LIMPA', pasta, grupos, 'rebotes', len(r), flush=True)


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
        self.telhas = self._telhas()
        self.folhas = self._folhas()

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
    for p in sys.argv[1:]:
        limpa(p)
