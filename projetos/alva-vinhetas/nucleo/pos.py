"""Acabamento de filme: brilho de lente, halo, raios, neblina, curva de cor AgX, grão e ampliação para 1080p.

Trabalha com os quadros EXR em luz linear, então dá para refazer a cor sem renderizar de novo.
"""
import math

import cv2
import numpy as np
import OpenEXR

cv2.setNumThreads(1)
LUMA = np.array([.2126, .7152, .0722], np.float32)
_AGX = np.array([[.842479062253094, .0784335999999992, .0792237451477643],
                 [.0423282422610123, .878468636469772, .0791661274605434],
                 [.0423756549057051, .0784336, .879142973793104]], np.float32)
_AGX_INV = np.array([[1.19687900512017, -.0980208811401368, -.0990297440797205],
                     [-.0528968517574562, 1.15190312990417, -.0989611768448433],
                     [-.0529716355144438, -.0980434501171241, 1.15107367264116]], np.float32)


def ler(arq):
    """Devolve (imagem linear HxWx3, neblina HxW ou None). Aceita EXR simples e multicamada (uma parte por passe)."""
    with OpenEXR.File(arq, separate_channels=True) as f:
        ch = {k: np.array(c.pixels, np.float32) for parte in f.parts for k, c in parte.channels.items()}
    cor = {k.split('.')[-1]: v for k, v in ch.items() if '.' not in k or '.Combined.' in k or k.startswith('Combined.')}
    nevoa = next((v for k, v in ch.items() if '.Mist.' in k or k.startswith('Mist')), None)
    return np.stack([cor[c] for c in 'RGB'], -1), nevoa


def agx(x):
    x = np.maximum(x @ _AGX.T, 1e-10)
    x = (np.clip(np.log2(x), -12.47393, 4.026069) + 12.47393) / (4.026069 + 12.47393)
    x2 = x * x
    x4 = x2 * x2
    x = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232
    return np.maximum(x, 0)


def _brilho_de_lente(im, forca):
    """Soma de desfoques cada vez maiores (pirâmide), como a luz que se espalha dentro da lente."""
    h, w = im.shape[:2]
    pir, a = [], im
    for _ in range(7):
        a = cv2.resize(a, (max(2, a.shape[1] // 2), max(2, a.shape[0] // 2)), interpolation=cv2.INTER_AREA)
        a = cv2.GaussianBlur(a, (0, 0), 1.4)
        pir.append(a)
    pesos = [.10, .16, .20, .20, .16, .11, .07]
    acc = pir[-1] * pesos[-1]
    for a, p in zip(pir[-2::-1], pesos[-2::-1]):
        acc = cv2.resize(acc, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR) + a * p
    acc = cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR)
    return im * (1 - forca) + acc * forca


def _raios(brilho, centro, forca):
    """Feixes de luz que saem da centelha (desfoque radial por dobras)."""
    h, w = brilho.shape[:2]
    c = (centro[0] * w / 4, centro[1] * h / 4)
    a = cv2.resize(brilho, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    s = 1.018
    for _ in range(6):
        M = cv2.getRotationMatrix2D(c, 0, s)
        a = (a + cv2.warpAffine(a, M, (w // 4, h // 4), flags=cv2.INTER_LINEAR)) * .5
        s = s * s
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR) * forca


def _recorte(neblina, im, r=8, eps=1e-3):
    """Tira o ruído do passe de neblina seguindo as bordas da imagem (filtro guiado pelas três cores).

    Assim o recorte fica nítido onde o objeto está em foco e macio onde ele está desfocado."""
    m = lambda x: cv2.blur(x, (2 * r + 1,) * 2, borderType=cv2.BORDER_REFLECT)
    g = np.log2(1 + 8 * np.clip(im, 0, 90))
    mg, mn = m(g), m(neblina)
    b = m(g * neblina[..., None]) - mg * mn[..., None]
    A = np.empty(neblina.shape + (3, 3), np.float32)
    for i in range(3):
        for j in range(i, 3):
            A[..., i, j] = A[..., j, i] = m(g[..., i] * g[..., j]) - mg[..., i] * mg[..., j] + eps * (i == j)
    a = np.linalg.solve(A, b[..., None])[..., 0]
    return (m(a) * g).sum(-1) + m(mn - (a * mg).sum(-1))


def luzes_ao_longe(im, neblina, luzes, cam, t=0.0):
    """Soma os pontos de luz distantes, cada um com o disco de desfoque que a lente faria naquele quadro.

    cam: matriz do mundo para a câmera (12 números), lente em mm, distância do foco e abertura.
    """
    h, w = im.shape[:2]
    P, M = np.asarray(luzes['pontos'], np.float32), np.asarray(cam[:12], np.float32).reshape(3, 4)
    lente, foco, fstop = cam[12:15]
    pos_ = P[:, :3].copy()
    pos_[:, 0] += luzes.get('balanco', 0) * np.sin(t * (2.2 + 1.7 * np.modf(np.arange(len(P)) * .618)[0]) + np.arange(len(P)) * 2.4)
    q = pos_ @ M[:, :3].T + M[:, 3]
    P, q = P[q[:, 2] < -.05], q[q[:, 2] < -.05]
    d, k = -q[:, 2], lente / 36 * w                            # k: distância focal em pixels
    X, Y = w / 2 + q[:, 0] / d * k, h / 2 - q[:, 1] / d * k
    ponto = P[:, 7] / d * k
    R = np.hypot(np.hypot(luzes.get('desfoque', 1) * lente * .0005 / fstop * np.abs(d - foco) / (d * foco) * k, ponto), .9)
    F = P[:, 6] * ponto ** 2 * luzes['oval'] / R ** 2          # a mesma luz, espalhada pela área do disco
    F = F * (1 + 40 * np.exp(-np.maximum(t - P[:, 8], 0) / .07) * ((P[:, 8] >= 0) & (t >= P[:, 8])))
    F = F * np.where(P[:, 9] >= 0, np.clip((P[:, 9] - t) / .12, 0, 1), 1)
    n = np.arange(len(P))
    F = F * (1 + luzes.get('cintila', 0) * np.sin(t * (7 + 9 * np.modf(n * .618)[0]) + n * 2.4))
    if neblina is not None:
        neblina = _recorte(neblina, im)
        if luzes.get('nevoa'):                                 # o que passa na frente do centro da luz a esconde
            a, b = luzes['nevoa'][:2]
            xi, yi = np.clip(X, 0, w - 1).astype(int), np.clip(Y, 0, h - 1).astype(int)
            F = F * np.clip((neblina[yi, xi] - np.clip((d - a) / b, 0, 1) + .10) / .06, 0, 1)
    soma = np.zeros((h, w, 3), np.float32)
    for x, y, r, f, c in zip(X, Y, R, F, P[:, 3:6]):
        if f < 1e-4:
            continue
        x0, x1, y0, y1 = int(max(0, x - r - 2)), int(min(w, x + r + 3)), int(max(0, y - r - 2)), int(min(h, y + r + 3))
        if x0 >= x1 or y0 >= y1:
            continue
        dy, dx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = (dx + .5 - x) * luzes['oval'], dy + .5 - y
        rho = np.hypot(dx, dy)
        disco = np.clip((r - rho) / 2.0 + .5, 0, 1) * (.78 + .47 * np.minimum(rho / r, 1) ** 4)      # borda um pouco mais clara
        sx, sy = .30 * r * (x / w - .5) * 2, .30 * r * (y - h / 2) / w * 2                            # longe do centro a lente corta o disco
        disco *= np.clip((r * 1.04 - np.hypot(dx + sx, dy + sy)) / 1.6 + .5, 0, 1)
        soma[y0:y1, x0:x1] += disco[..., None] * c * f
    if neblina is not None:
        a, b = luzes['atras']
        soma *= np.clip((neblina - a) / (b - a), 0, 1)[..., None]
    return im + soma


def acabar(im, p, t=0.0, dur=1.0, quadro=0, neblina=None, centelha=None, saida=(1920, 1080)):
    """Imagem linear -> quadro final em 8 bits (RGB)."""
    h, w = im.shape[:2]
    im = np.nan_to_num(np.minimum(im, 90), nan=0, posinf=90, neginf=0) * 2 ** (p['exposicao'] + .55)
    if p.get('neblina') and neblina is not None:
        c, dens = p['neblina'][:2]
        m = cv2.GaussianBlur(np.clip(neblina, 0, 1), (0, 0), 1.2)[..., None] * dens
        nev = np.broadcast_to(np.array(c, np.float32), im.shape)
        if len(p['neblina']) > 2 and centelha:                 # a neblina acende em volta da centelha
            y, x = np.mgrid[0:h, 0:w].astype(np.float32)
            d = np.hypot((x / w - centelha[0]) * 16 / 9, y / h - centelha[1])
            nev = nev + (np.exp(-d * 4.5) * p['neblina'][2])[..., None] * np.array((1, .55, .22), np.float32)
        im = im * (1 - m) + nev * m
    lum = (im @ LUMA)[..., None]
    claro = np.minimum(im * np.clip(1 - 1.9 / np.maximum(lum, 1e-3), 0, 1), 30)          # só o que estoura, sem mudar de cor
    if p['raios'] and centelha and centelha[2] > 0:
        im = im + _raios(claro, centelha, p['raios'])
    if p['halo']:
        b = cv2.resize(claro, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        b = cv2.resize(cv2.GaussianBlur(b, (0, 0), w / 4 * .010), (w, h), interpolation=cv2.INTER_LINEAR)
        im = im + b * np.array((1, .30, .09), np.float32) * p['halo']
    if centelha and centelha[2] > 0:                           # aura e risco de lente anamórfica, só quando a centelha aparece
        cx, cy = centelha[0] * w, centelha[1] * h
        r = max(2, h * .012)
        pts = [(int(cx + r * i), int(cy + r * j)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        vis = [min(1.0, float(im[j, i] @ LUMA) / 1.6) if 0 <= i < w and 0 <= j < h else 0.0 for i, j in pts]
        vis = max(0.0, sum(vis) / len(vis) - .25) / .75
        if vis:
            x = np.abs(np.arange(w, dtype=np.float32) - cx) / w
            y = np.abs(np.arange(h, dtype=np.float32) - cy) / h
            f = np.exp(-x / .11)[None] * (1 / (1 + (y / .0045) ** 2) + .10 * np.exp(-y / .02))[:, None]
            im = im + f[..., None] * np.array((1, .60, .30), np.float32) * (p['risco'] * 14 * vis)
            raio, forca = centelha[3], min(centelha[4], 6) if len(centelha) > 4 else 1
            d = np.hypot(x[None], y[:, None] * h / w) / max(raio, 1e-4)
            aura = np.exp(-np.maximum(d - .8, 0) / .55) * .42 + np.exp(-np.maximum(d - .8, 0) / 2.2) * .075
            im = im + aura[..., None] * np.array((1, .50, .19), np.float32) * (p.get('aura', 1.0) * vis * forca ** .7)
    im = _brilho_de_lente(im, p['bloom'])
    if p['vinheta']:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        d2 = ((x / w - .5) * 2) ** 2 * .75 + ((y / h - .5) * 2) ** 2 * .45
        im = im * (1 / (1 + p['vinheta'] * d2) ** 2)[..., None]
    v = 1.0
    if p.get('entra'):
        v *= min(1, max(0, t / p['entra']))
    if p.get('sai'):
        v *= min(1, max(0, (dur - t) / p['sai']))
    if v < 1:
        im = im * (v * v)
    x = agx(im)
    l = (x @ LUMA)[..., None]
    x = np.maximum(l + (x - l) * p['saturacao'], 0)
    x = np.power(x, p['contraste'])
    x = x @ _AGX_INV.T
    l = np.clip(x @ LUMA, 0, 1)[..., None]
    x = x * (np.array(p['tinta_sombra'], np.float32) * (1 - l) + np.array(p['tinta_luz'], np.float32) * l)
    x = np.clip(x, 0, 1).astype(np.float32)
    # ampliação com nitidez + leve aberração nas bordas
    W, H = saida
    if (w, h) != (W, H):
        x = cv2.resize(x, (W, H), interpolation=cv2.INTER_LANCZOS4 if W > w else cv2.INTER_AREA)
    if W >= 1280:
        x = x + (x - cv2.GaussianBlur(x, (0, 0), 1.3 * W / 1920)) * .55
        for k, s in ((0, 1.0007), (2, .9993)):
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
            x[..., k] = cv2.warpAffine(x[..., k], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if p['grao'] and W >= 1000:                                # na prévia pequena o grão enganaria
        r = np.random.default_rng(quadro * 7919 + 13)
        g = r.standard_normal((H // 2 + 2, W // 2 + 2, 1), np.float32)
        g = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
        f = r.standard_normal((H, W), np.float32)
        l = x @ LUMA
        x = x + ((g * .75 + f * .45) * p['grao'] * (.35 + 1.3 * np.sqrt(np.clip(l * (1 - l), 0, 1))))[..., None]
    return (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
