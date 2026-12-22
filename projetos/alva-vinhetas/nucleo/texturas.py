"""Texturas geradas uma vez só (numpy), todas ladrilháveis. Consultar uma imagem é muito mais rápido
do que recalcular ruído procedural em cada raio, e o resultado visual é o mesmo."""
import bpy
import cv2
import numpy as np

N = 1024


def _fractal(semente, inclinacao, ciclos=5, alto=None, estica=1.0):
    r = np.random.default_rng(semente)
    fy, fx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.rfftfreq(N) * N, indexing='ij')
    f = np.hypot(fx * estica, fy)
    a = np.where(f >= ciclos * .55, 1 / np.maximum(f, 1e-6) ** inclinacao, 0) * (1 - np.exp(-(f / ciclos) ** 4))
    if alto:
        a *= np.exp(-(f / alto) ** 2)
    x = np.fft.irfft2(a * np.exp(2j * np.pi * r.random(f.shape)) * r.normal(1, .3, f.shape), s=(N, N))
    return np.clip(.5 + .135 * (x - x.mean()) / x.std(), 0, 1)


def _riscos():
    r = np.random.default_rng(5)
    im = np.zeros((N * 3, N * 3), np.float32)
    for _ in range(420):
        x, y = r.uniform(N, 2 * N, 2)
        a, l = r.normal(.5, .5) if r.random() < .7 else r.uniform(0, np.pi), r.exponential(170) + 20
        cur = r.normal(0, .0012)
        pts = [(x + l * u * np.cos(a + cur * l * u), y + l * u * np.sin(a + cur * l * u)) for u in np.linspace(-.5, .5, 9)]
        for dx in (-N, 0, N):
            for dy in (-N, 0, N):
                cv2.polylines(im, [np.int32([[(p[0] + dx) * 8, (p[1] + dy) * 8] for p in pts])], False, float(r.uniform(.25, 1)), 1, cv2.LINE_AA, 3)
    return np.clip(im[N:2 * N, N:2 * N], 0, 1)


def _poros():
    r = np.random.default_rng(6)
    im = np.zeros((N, N), np.float32)
    y, x = np.mgrid[-16:17, -16:17]
    for _ in range(1500):
        cx, cy, s = r.integers(0, N), r.integers(0, N), r.uniform(1.5, 7) * (1 if r.random() < .9 else 1.7)
        k = np.clip(1.25 - np.hypot(x * r.uniform(.8, 1.3), y) / s, 0, 1)
        im[np.ix_((cy + np.arange(-16, 17)) % N, (cx + np.arange(-16, 17)) % N)] = np.maximum(im[np.ix_((cy + np.arange(-16, 17)) % N, (cx + np.arange(-16, 17)) % N)], k)
    return im


def _perlage():
    """Polimento circular de relojoaria: discos sobrepostos com risquinhos concêntricos."""
    im = np.zeros((N, N), np.float32)
    p = N // 8
    y, x = np.mgrid[-p:p, -p:p].astype(np.float32)
    d = np.hypot(x, y)
    disco = .5 + .32 * np.sin(d * .95) + .18 * np.sin(d * 2.1 + 1)
    for j in range(8):
        for i in range(8):
            cx, cy = i * p + (p // 2 if j % 2 else 0), j * p
            iy, ix = (cy + np.arange(-p, p)) % N, (cx + np.arange(-p, p)) % N
            im[np.ix_(iy, ix)] = np.where(d < p * .74, disco, im[np.ix_(iy, ix)])
    return im


GERADORES = {
    'perlage': _perlage,
    'liso': lambda: _fractal(1, 2.2, 5, 26),            # manchas grandes e macias
    'medio': lambda: _fractal(2, 1.75, 5),              # nuvem com detalhe
    'aspero': lambda: _fractal(3, 1.25, 5),             # pedra, reboco
    'grao': lambda: _fractal(4, .35, 60, 330),          # grãos finos, todos do mesmo tamanho
    'fibra': lambda: _fractal(7, 1.1, 5, estica=26),    # fibras compridas no eixo X
    'riscos': _riscos,
    'poros': _poros,
}
_guardadas = {}


def textura(nome):
    im = bpy.data.images.get('tx_' + nome)
    if im:
        return im
    if nome not in _guardadas:
        _guardadas[nome] = GERADORES[nome]().astype(np.float32)
    m = _guardadas[nome]
    im = bpy.data.images.new('tx_' + nome, N, N, float_buffer=True, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((N, N, 4), np.float32)
    px[..., :3] = m[..., None]
    im.pixels.foreach_set(px.ravel())
    im.update()
    return im
