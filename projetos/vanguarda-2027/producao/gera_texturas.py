#!/usr/bin/env python3
"""Gera as texturas próprias da coleção (só é preciso rodar de novo se quiser mudar o desenho).

geada_tempo.png   0..255 = instante em que cada ponto congela (frentes dendríticas, simetria de 60°)
geada_altura.png  relevo das nervuras de gelo
marcas_metal.jpg  desgaste dos metais: manchas de pano e digitais, microrriscos e poeira
Precisa de numpy + opencv (pip install opencv-python-headless). As imagens prontas já estão em texturas/.
"""
import math
import os
import sys

import cv2
import numpy as np

AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "texturas")
N = 2048


def geada(semente=11, sementes=15):
    r = np.random.default_rng(semente)
    seg = []                       # (tempo, x0, y0, x1, y1, largura, altura)

    def pena(p, ang, comp, t0, vel, nivel, larg, curva):
        """Uma pena de gelo: haste levemente curva, ramos a 60° que nascem quando a haste passa por eles."""
        passo = 5.0 if nivel == 0 else 4.0 if nivel == 1 else 5.0
        n = max(2, int(comp / passo))
        x, y, a = p[0], p[1], ang
        lado = 1
        ramo = [18, 9, 0][nivel]
        prox = r.uniform(.3, 1) * ramo
        for i in range(n):
            f = i / n
            a += curva * passo + (r.normal(0, .010) if nivel == 0 else 0)
            x1, y1 = x + math.cos(a) * passo, y + math.sin(a) * passo
            t = t0 + i * passo / vel
            w = larg * (1 - .75 * f)
            seg.append((t, x, y, x1, y1, w, (1.0, .74, .52)[nivel] * (1 - .35 * f)))
            if ramo and i * passo > prox and f < .97:
                prox += ramo * r.uniform(.7, 1.3) * (1.0 if nivel == 0 else 1.1)
                envelope = math.sin(math.pi * min(1, .16 + f * .92)) ** .8
                L = comp * (.40 if nivel == 0 else .34) * envelope * r.uniform(.65, 1.15)
                if L > 8:
                    for s in ((-1, 1) if nivel == 0 else (lado,)):
                        pena((x1, y1), a + s * math.radians(60 + r.normal(0, 3)), L * r.uniform(.8, 1.1), t, vel * .62, nivel + 1,
                             larg * .55, -s * curva * .5)
                    lado = -lado
            x, y = x1, y1

    cent = []
    while len(cent) < sementes:                    # Poisson: núcleos bem espalhados
        q = r.uniform(0, N, 2)
        if all(np.hypot(*(((q - c + N / 2) % N) - N / 2)) > N * .17 for c in cent):
            cent.append(q)
    for c in cent:
        t0 = r.uniform(0, .30) * 900
        a0 = r.uniform(0, math.pi / 3)
        for j in range(6):
            if r.random() < .84:
                pena(c, a0 + j * math.pi / 3 + r.normal(0, .06), r.uniform(330, 760), t0, 1.0, 0, 7.0, r.normal(0, .0006))
    seg.sort(key=lambda s: -s[0])                  # quem congela primeiro é desenhado por cima
    tempo = np.full((N, N), 1.0, np.float32)
    altura = np.zeros((N, N), np.float32)
    tmax = 1250.0
    for t, x0, y0, x1, y1, w, h in seg:
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                a, b = (x0 + ox, y0 + oy), (x1 + ox, y1 + oy)
                if max(a[0], b[0]) < -12 or min(a[0], b[0]) > N + 12 or max(a[1], b[1]) < -12 or min(a[1], b[1]) > N + 12:
                    continue
                pa, pb = (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16))
                v = min(.86, t / tmax * .86)
                cv2.line(tempo, pa, pb, v, max(1, int(round(w + 2))), cv2.LINE_AA, 4)
                cv2.line(altura, pa, pb, h * .55, max(1, int(round(w))), cv2.LINE_AA, 4)
                cv2.line(altura, pa, pb, h, max(1, int(round(w * .4))), cv2.LINE_AA, 4)
    # véu fino que fecha os vazios por último
    g = np.random.default_rng(3).normal(0, 1, (N, N)).astype(np.float32)
    def borra(im, s):
        im = cv2.copyMakeBorder(im, 64, 64, 64, 64, cv2.BORDER_WRAP)
        return cv2.GaussianBlur(im, (0, 0), s)[64:-64, 64:-64]
    v = borra(g, 9); v = (v - v.min()) / np.ptp(v)
    vazio = tempo > .985
    tempo[vazio] = (.88 + .12 * v)[vazio]
    fino = borra(g, 1.2); fino = (fino - fino.min()) / np.ptp(fino)
    altura = np.maximum(borra(altura, .8), .22 * fino * vazio)
    print(len(seg), "segmentos; cobertura das nervuras %.0f%%" % (100 * (1 - vazio.mean())))
    return tempo, altura


def marcas(semente=27):
    """marcas_metal.jpg: desgaste de metal de verdade, emendável nas bordas.
    R = panos e dedos (manchas), G = microrriscos, B = poeira e poros."""
    r = np.random.default_rng(semente)
    fx, fy = np.fft.fftfreq(N)[:, None] * N, np.fft.fftfreq(N)[None, :] * N

    def ruido(beta, ang=0.0, alonga=1.0, corte=1.0):
        """Ruído 1/f emendável; alonga > 1 estica na direção ang (marca de pano)."""
        u, v = fx * math.cos(ang) + fy * math.sin(ang), -fx * math.sin(ang) + fy * math.cos(ang)
        f = np.sqrt((u * alonga) ** 2 + v ** 2)
        f[0, 0] = 1
        e = np.fft.fft2(r.normal(size=(N, N))) / np.maximum(f, corte) ** beta
        e[0, 0] = 0
        g = np.fft.ifft2(e).real
        return ((g - g.mean()) / g.std()).astype(np.float32)
    S = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    manchas = .55 * S(ruido(1.9, corte=3), .1, 2.2)
    for ang in (.35, 1.9, 2.65):                                   # passadas de pano: fios finos dentro de áreas grandes
        manchas += .42 * S(ruido(1.1, ang, 26, 4), -.2, 2.4) * S(ruido(2.4, corte=2), .3, 1.6)

    def cola(alvo, img, x, y):
        """Soma um carimbo com volta nas bordas."""
        h, w = img.shape
        alvo[np.ix_((np.arange(h) + int(y)) % N, (np.arange(w) + int(x)) % N)] += img
    for _ in range(7):                                             # digitais: cristas concêntricas deformadas
        h, w = 250, 180
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        a = r.uniform(-.7, .7)
        u, v = (xx - w / 2) * math.cos(a) + (yy - h / 2) * math.sin(a), -(xx - w / 2) * math.sin(a) + (yy - h / 2) * math.cos(a)
        d = np.hypot(u * 1.25, v + .0035 * u * u * np.sign(v + 30))
        cr = .5 + .5 * np.sin(d * 2 * math.pi / 7.6 + 1.1 * np.sin(np.arctan2(v, u) * 2 + r.uniform(0, 6)) + r.normal(0, .25, (h, w)))
        borda = 1 - S(np.hypot(u / 66, v / 92), .62, 1.0)
        falha = cv2.GaussianBlur(r.normal(size=(h, w)).astype(np.float32), (0, 0), 11)
        cola(manchas, cv2.GaussianBlur((cr * borda * S(falha / falha.std(), -.9, .9) * .55).astype(np.float32), (0, 0), .8), r.uniform(0, N), r.uniform(0, N))
    riscos = np.zeros((N, N), np.uint8)                              # 8 bits: só assim o OpenCV suaviza a linha
    dom = r.uniform(0, math.pi)
    for i in range(1500):
        L = r.uniform(25, 160) if i % 6 else r.uniform(260, 1100)
        a, k = (dom + r.normal(0, .30)) if r.random() < .5 else r.uniform(0, math.pi), r.normal(0, .0007)
        x, y = r.uniform(0, N, 2)
        s = np.linspace(-L / 2, L / 2, max(6, int(L / 18)))
        an = a + k * s
        P = np.c_[x + np.cumsum(np.cos(an)) * (s[1] - s[0]), y + np.cumsum(np.sin(an)) * (s[1] - s[0])]
        f = float(.10 + .90 * r.random() ** 3.2)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                Q = P + (ox, oy)
                if Q[:, 0].max() < 0 or Q[:, 0].min() > N or Q[:, 1].max() < 0 or Q[:, 1].min() > N:
                    continue
                for j in range(len(Q) - 1):                         # o risco nasce e morre fino
                    v = f * math.sin(math.pi * (j + .7) / (len(Q) + .4)) ** .6
                    cv2.line(riscos, tuple(np.round(Q[j] * 16).astype(int).tolist()), tuple(np.round(Q[j + 1] * 16).astype(int).tolist()), int(255 * v), 1, cv2.LINE_AA, 4)
    po = np.zeros((N, N), np.uint8)
    for _ in range(1500):
        cv2.circle(po, tuple(r.integers(4, N - 4, 2).tolist()), int(r.random() ** 4 * 3), int(r.uniform(60, 255)), -1, cv2.LINE_AA)
    po = cv2.GaussianBlur(po, (0, 0), .7)
    bgr = np.dstack([po, riscos, (np.clip(manchas, 0, 1) * 255).astype(np.uint8)])
    cv2.imwrite(os.path.join(AQUI, "marcas_metal.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 82, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


if __name__ == "__main__":                         # python gera_texturas.py [geada] [marcas]
    os.makedirs(AQUI, exist_ok=True)
    quer = sys.argv[1:] or ["geada", "marcas"]
    if "marcas" in quer:
        marcas()
    if "geada" not in quer:
        sys.exit()
    t, h = geada()
    cv2.imwrite(os.path.join(AQUI, "geada_tempo.png"), (np.clip(t, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    cv2.imwrite(os.path.join(AQUI, "geada_altura.png"), (np.clip(h, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
