"""Mede o acabamento das duas esferas de referencia do cliente: branco acetinado (VANGUARDA) e ouro cromado (ESPECIAL).

    python scripts/extrair_acabamentos.py [referencia/esfera_branco.png referencia/esfera_ouro.png]

A foto de uma esfera mostra a cor do material para cada inclinacao da superficie. Daqui saem:
    texturas/esfera_branco.exr   luz do branco por inclinacao (128 x 128)
    texturas/esfera_ouro.exr     luz refletida pelo ouro por inclinacao (512 x 512), sem o detalhe miudo da foto e com as bordas das luzes nitidas
    dados/acabamentos.json       'paleta' do ouro: a cor da esfera em cada nivel de luz, do quase preto ao branco-amarelado
O centro do mapa e a superficie de frente para a camera; a borda e a superficie de lado. As imagens de referencia nao vao para o repositorio.
Precisa do modulo bpy (so para ler e gravar imagens)."""
import bpy, json, os, sys
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PESO = np.array([.2126, .7152, .0722])
NIVEIS = [.01, .03, .06, .1, .15, .2, .28, .36, .45, .55, .65, .75, .85, .93, .985]


def le(arq):
    im = bpy.data.images.load(os.path.abspath(arq)); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; w, h = im.size; return np.array(im.pixels[:], np.float64).reshape(h, w, 4)[::-1]


def grava(arq, a):
    n = len(a); im = bpy.data.images.new(os.path.basename(arq), n, n, alpha=False, float_buffer=True, is_data=True); im.pixels[:] = np.dstack([a] * 3 + [np.ones_like(a)])[::-1].astype(np.float32).ravel()
    sc = bpy.context.scene; sc.view_settings.view_transform = 'Raw'; q = sc.render.image_settings; q.file_format = 'OPEN_EXR'; q.color_mode = 'BW'; q.color_depth = '16'; q.exr_codec = 'ZIP'; im.save_render(os.path.join(RAIZ, 'texturas', arq), scene=sc)


def disco(a):
    """centro e raio da esfera, pelo recorte transparente"""
    y, x = np.where(a[..., 3] > .5); return (x.min() + x.max()) / 2, (y.min() + y.max()) / 2, (x.max() - x.min() + y.max() - y.min()) / 4 + .5


def desdobra(a, n, borda, sub=1):
    """mapa n x n da esfera inteira, com 'sub' x 'sub' leituras por ponto; fora do disco repete a cor da borda"""
    cx, cy, r = disco(a); g = (np.arange(n * sub) + .5) / (n * sub) * 2 - 1; X, Y = np.meshgrid(g, -g); d = np.hypot(X, Y); k = np.where(d > borda, borda / np.maximum(d, 1e-9), 1.) * r; x, y = cx + X * k, cy - Y * k; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = (x - i)[..., None], (y - j)[..., None]; c = a[..., :3]
    m = (c[j, i] * (1 - u) + c[j, i + 1] * u) * (1 - v) + (c[j + 1, i] * (1 - u) + c[j + 1, i + 1] * u) * v; return m.reshape(n, sub, n, sub, 3).mean((1, 3))


def limpa(m, voltas, s, faixa):
    """filtro bilateral: alisa o detalhe miudo e guarda as bordas fortes. s = tamanho em pontos; faixa = diferenca que ja conta como borda"""
    r = int(2 * s)
    for _ in range(voltas):
        soma, peso = np.zeros_like(m), np.zeros(m.shape[:2] + (1,))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1): q = np.roll(m, (dy, dx), (0, 1)); w = np.exp(-(dx * dx + dy * dy) / (2 * s * s) - ((q - m) ** 2).sum(-1, keepdims=True) / (2 * faixa * faixa)); soma += w * q; peso += w
        m = soma / peso
    return m


def paleta(a):
    """cor media da esfera em cada nivel de luz"""
    cx, cy, r = disco(a); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; c = a[..., :3][np.hypot(xx - cx, yy - cy) < .93 * r]; L = c @ PESO; P = [c[np.abs(L - v) < (.012 if v < .2 else .02)].mean(0) for v in NIVEIS]; P[0] = P[0] * .4; return [[round(v, 3)] + [round(float(x), 4) for x in p] for v, p in zip(NIVEIS, P)]


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; b, o = a or [os.path.join(RAIZ, 'referencia', 'esfera_%s.png' % n) for n in ('branco', 'ouro')]
    B = desdobra(le(b), 128, .965, 4) @ PESO; f = lambda v: (v + np.roll(v, 1, 0) + np.roll(v, -1, 0)) / 3; B = f(f(B).T).T; grava('esfera_branco.exr', B); o = le(o); m = desdobra(o, 512, .965, 2); O = (limpa(m, 3, 3., .08) + limpa(m, 4, 4., .14)) / 2 @ PESO; grava('esfera_ouro.exr', O)
    f = os.path.join(RAIZ, 'dados', 'acabamentos.json'); D = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; D.setdefault('ouro', {})['paleta'] = paleta(o); json.dump(D, open(f, 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('branco: luz %.2f a %.2f; ouro: luz %.2f a %.2f' % (B.min(), B.max(), O.min(), O.max())); [print(p) for p in D['ouro']['paleta']]
