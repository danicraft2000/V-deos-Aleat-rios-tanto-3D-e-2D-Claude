"""Mede no video original a luz refletida nas quinas (chanfros) e nas laterais das letras de aco.

O programa de 2004 usava um mapa de reflexo com faixas de luz estreitas. Cada ponto de quina ou de lateral, com posicao conhecida,
diz quanto brilho vem de uma direcao. O resultado sao tres texturas pequenas, sem nenhum pixel do video:
  texturas/luz_quinas.exr      brilho no horizonte do estudio, visto pelos chanfros de 45 graus (media de todas as letras)
  texturas/luz_quinas_letras.exr   o mesmo, uma placa por letra: na mesma direcao a quina do A mede 201 e a do D, 56
  texturas/luz_laterais.exr    uma placa por letra de aco (V A N G U A R D A): brilho das paredes na marca final, pela direcao do reflexo

Uso:  python medir_luz_letras.py PASTA_COM_QUADROS        (f_0001.png ... f_0313.png do video, em 960x720)
"""
import json, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.special import erf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import vmt_base as B
import simular_fogo as SF

PASTA = (sys.argv + [''])[1]; REFLETE, BORRAO = .60, 1.3         # refletancia do aco das letras; borrao do video em pixels
FAIXA, FAIXA_W, FAIXA_H = 40., 144, 32                           # placas das quinas: +-40 graus de elevacao, 360 de azimute
PLACA, ALCANCE = 40, .52                                         # lado de cada placa do atlas e alcance da direcao (|x|, |y| do reflexo)
QUADROS = list(range(150, 163, 2)) + list(range(179, 246, 2)) + list(range(248, 301, 4))
RES, X0, Y0, W, H = 400, -.6, -1.4, 1840, 1440                   # mascara das letras no plano da marca
_c = json.load(open(os.path.join(B.RAIZ, 'dados', 'contornos.json')))['letras']; _m = B.D['moto']; _f = dict(np.load(os.path.join(B.RAIZ, 'dados', 'fogo_medido.npz')))      # dict: le tudo antes de dividir em processos


def contorno(k):
    """pontos do contorno (a cada 0,006), normais para fora e mascara da letra"""
    e = _m['escala'] if k in _m['posicao'] else 1.; pos = np.array(_m['posicao'][k][:2] if k in _m['posicao'] else B.D['disposicao'][k]); L = []
    for c in _c[B.GLIFO[k]]['contornos']:
        P = []
        for t in c['trechos']:
            p = np.array(t['p'])[:, :2]
            for a, b in zip(p[:-1], p[1:]): P.append(a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / .006)), endpoint=False)[:, None])
        if c['fechado']: P.append(p[-1:])
        L.append(np.vstack(P) * e + pos)
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round((q - [X0, Y0]) * RES * 16).astype(np.int32) for q in L], 255, cv2.LINE_8, 4); m = m > 0; A, N = [], []
    for a in L:
        t = np.roll(a, -2, 0) - np.roll(a, 2, 0); t /= np.hypot(*t.T)[:, None] + 1e-9; n = np.column_stack([t[:, 1], -t[:, 0]]); q = a + n * .012
        n = np.where(m[((q[:, 1] - Y0) * RES).astype(int), ((q[:, 0] - X0) * RES).astype(int)][:, None], -n, n); d = np.degrees(np.arctan2(n[:, 1], n[:, 0])); bom = np.abs((np.roll(d, 6) - np.roll(d, -6) + 180) % 360 - 180) < 25; A.append(a[bom]); N.append(n[bom])      # longe dos cantos
    return np.vstack(A), np.vstack(N), m


CONT = {k: contorno(k) for k in B.LETRAS9}; MOTO = np.any([contorno(k)[2] for k in ('M', 'O1', 'T', 'O2')], 0)
def altura(k, f): return float(np.array(B.PT['z_coroa'][k])[f - 1])


def tapado(f, P, cam):
    """existe outro metal entre o ponto e a camera?"""
    d = cam - P; r = np.zeros(len(P), bool); L = np.linalg.norm(d, axis=1)
    def corta(m, z, dx=0., k=0.):
        t = (z - P[:, 2]) / d[:, 2]; q = P + d * t[:, None]; v = (t * L > .02) & (t < 1); x = q[:, 0] - dx - k * (q[:, 1] - _m['posicao']['M'][1]); return v & m[np.clip(((q[:, 1] - Y0) * RES).astype(int), 0, H - 1), np.clip(((x - X0) * RES).astype(int), 0, W - 1)]
    for k in B.LETRAS9:
        for z in np.linspace(altura(k, f) - .47, altura(k, f) - .002, 14): r |= corta(CONT[k][2], z)
    if f >= B.MOTO_ENTRA:
        for z in np.arange(.005, _m['posicao']['M'][2], .03): r |= corta(MOTO, z, B.dx_moto(f), B.inclina_moto(f))
    return r


def fogo(f, P, cam):
    """laranja e amarelo medidos sobre o ponto (o mapa vive no plano z = 0,13)"""
    if f < 178: return np.zeros(len(P)), np.zeros(len(P))
    q = P + (cam - P) * ((.13 - P[:, 2]) / (cam - P)[:, 2])[:, None]; i = min(f, 302) - int(_f['quadros'][0]); ps = float(_f['passo']); x = ((q[:, 0] - _f['origem'][0]) / ps - .5).astype(np.float32)[None]; y = ((q[:, 1] - _f['origem'][1]) / ps - .5).astype(np.float32)[None]
    return [cv2.remap(((_f[c][i] / 255.) ** 2 * 4.5).astype(np.float32), x, y, cv2.INTER_LINEAR, borderValue=0)[0].astype(float) for c in ('laranja', 'amarelo')]


def quadro(f):
    """linhas: tipo (0 quina, 1 lateral), letra, reflexo xyz, brilho linear, peso"""
    fs = [f] if f < 246 else [q for q in range(f - 2, f + 3) if q <= 302]; im = np.mean([cv2.imread(os.path.join(PASTA, 'f_%04d.png' % q)).astype(np.float32) for q in fs], 0); im = np.clip((im - np.array([4, 8, 5], np.float32)) * 255 / 235, 0, 255); cam = B.camera(f)[:3]; S = []
    def brilho(P):
        s, _ = B.projetar(f, P); u, v = B.para_referencia(s[:, 0], s[:, 1]); px = cv2.remap(im, u.astype(np.float32)[None], v.astype(np.float32)[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]; la, am = fogo(f, P, cam); E = la + am; T = SF.passa(E)
        az = 255 * (SF.GANHO_MARCA * (1 - np.exp(-SF.azul(la, am)))) ** (1 / 2.2); g = np.where(E < 1e-3, px.mean(1), (px[:, 0] - az) / T); return np.clip(g, 0, 255), np.where(E < .35, T ** 2, 0) * ((u > 12) & (u < 948) & (v > 10) & (v < 708)), s      # com fogo por cima, so o azul do video serve
    for i, k in enumerate(B.LETRAS9):
        if f < B.TROCA[k] + 2 or (k == 'R' and f > 174): continue
        a, n = [q[::3] for q in CONT[k][:2]]; z = altura(k, f); um = np.ones(len(a)); bv = B.CHANFRO_LETRA; V = []
        for s in (.0062, .0085, .0105, .030, -.012): P = np.column_stack([a - n * s, um * (z - max(0, bv - s))]); V.append(brilho(P))
        px = np.hypot(*(V[3][2] - V[4][2]).T) * bv / .042; c = np.clip(erf(px / 2 / (BORRAO * 2 ** .5)), .6, 1.); g = np.clip((np.median([q[0] for q in V[:3]], 0) - (1 - c) / 2 * (V[3][0] + V[4][0])) / c, 0, 255)      # desconta o borrao do video, que mistura o chanfro com a face e com o fundo
        nn = np.column_stack([n, um]) / 2 ** .5; v = cam - P; v /= np.linalg.norm(v, axis=1)[:, None]; c = (nn * v).sum(1); r = 2 * c[:, None] * nn - v; w = V[1][1] * (c > .15) * ~tapado(f, P, cam); S.append(np.column_stack([um * 0, um * i, r, (g / 255) ** 2.2, w])[w > 0])
        s0, s1 = [B.projetar(f, np.column_stack([a, um * h]))[0] for h in (z, z - B.PROF)]; t = np.roll(s0, -1, 0) - np.roll(s0, 1, 0); t /= np.hypot(*t.T)[:, None] + 1e-9; larg = np.abs((s1 - s0)[:, 0] * t[:, 1] - (s1 - s0)[:, 1] * t[:, 0])      # largura da parede na tela
        for q in (.12, .25, .4, .55, .7, .85):
            P = np.column_stack([a, um * (z - B.PROF * q)]); v = cam - P; v /= np.linalg.norm(v, axis=1)[:, None]; c = (v[:, :2] * n).sum(1); o = (c > .06) & (larg * min(q, 1 - q) > 3.)
            if not o.any(): continue
            g, w, _ = brilho(P); r = 2 * c[:, None] * np.column_stack([n, um * 0]) - v; w = w * o * ~tapado(f, P + np.column_stack([n * .012, um * 0]), cam) * (f >= 179); S.append(np.column_stack([um, um * i, r, (g / 255) ** 2.2, w])[w > 0])
    return np.vstack(S) if S else np.zeros((0, 7))


def preencher(x, y, v, w, forma, escalas, volta=False, base=None):
    """media suave em varias escalas: onde ha medida ela manda; onde falta, vale a vizinhanca cada vez mais larga"""
    h, l = forma; N = np.zeros(forma); D = np.zeros(forma); i, j = np.clip(np.round(y).astype(int), 0, h - 1), np.round(x).astype(int); j = j % l if volta else np.clip(j, 0, l - 1); np.add.at(N, (i, j), v * w); np.add.at(D, (i, j), w); d1 = np.minimum(D, 4.) / np.maximum(D, 1e-9); N, D = N * d1, D * d1; n = d = 0.; m = ('nearest', 'wrap' if volta else 'nearest')
    for sg, p in escalas: n = n + p * gaussian_filter(N, sg, mode=m); d = d + p * gaussian_filter(D, sg, mode=m)
    if base is not None: n = n + 2e-5 * base; d = d + 2e-5
    return n / (d + 1e-12)


def gravar(img, nome):
    """EXR de 16 bits; linha 0 da matriz = topo da imagem"""
    import bpy
    h, l = img.shape; im = bpy.data.images.new(nome, l, h, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'; p = np.ones((h, l, 4), np.float32); p[..., :3] = img[::-1, :, None]; im.pixels.foreach_set(p.ravel()); s = bpy.context.scene.render.image_settings; s.file_format = 'OPEN_EXR'; s.color_depth = '16'; s.color_mode = 'RGB'; s.exr_codec = 'ZIP'
    d = os.path.join(B.RAIZ, 'texturas', nome + '.exr'); im.save_render(d, scene=bpy.context.scene); bpy.data.images.remove(im); print(nome, img.shape, 'max %.2f' % img.max(), os.path.getsize(d) // 1024, 'KB')


if __name__ == '__main__':
    with Pool(os.cpu_count()) as p: S = np.vstack(p.map(quadro, QUADROS, chunksize=1))
    q, l = S[S[:, 0] == 0], S[S[:, 0] == 1]; print('amostras: %d nas quinas, %d nas laterais' % (len(q), len(l)))
    # quinas: imagem equiretangular de 360 x 180 (azimute decrescente da esquerda para a direita, como o Cycles le)
    az, el = np.degrees(np.arctan2(q[:, 3], q[:, 2])), np.degrees(np.arcsin(np.clip(q[:, 4], -1, 1))); Q = preencher((179.5 - az) % 360, 89.5 - el, q[:, 5] / REFLETE, q[:, 6], (180, 360), (((1.5, 1.6), 1.), ((3.5, 5.), 1e-2), ((7., 12.), 1e-4), ((16., 34.), 1e-6)), True); gravar(Q.astype(np.float32), 'luz_quinas')
    # quinas letra por letra (linha 0 da imagem = topo da ultima placa; coluna = azimute de -180 a 180); longe do que a letra mostrou vale o mapa geral
    ea, ee = np.meshgrid((np.arange(FAIXA_W) + .5) * 360 / FAIXA_W - 180, FAIXA - (np.arange(FAIXA_H) + .5) * 2 * FAIXA / FAIXA_H); base = cv2.remap(np.hstack([Q, Q[:, :1]]).astype(np.float32), ((179.5 - ea) % 360).astype(np.float32), (89.5 - ee).astype(np.float32), cv2.INTER_LINEAR); PL = []
    for i in range(9): s = q[:, 1] == i; PL.append(preencher((az[s] + 180) / 360 * FAIXA_W - .5, (FAIXA - el[s]) / 2 / FAIXA * FAIXA_H - .5, q[s, 5] / REFLETE, q[s, 6] * (np.abs(el[s]) < FAIXA), (FAIXA_H, FAIXA_W), ((.8, 1.), (1.7, 1e-2), (3.5, 1e-4)), True, base))
    gravar(np.vstack(PL[::-1]).astype(np.float32), 'luz_quinas_letras')
    # laterais: 9 placas lado a lado; onde a letra nao foi vista, vale a media das outras
    g = lambda s, base=None, o=(1., 2.2, 5., 12.): preencher((s[:, 2] / ALCANCE + 1) / 2 * PLACA - .5, (1 - s[:, 3] / ALCANCE) / 2 * PLACA - .5, s[:, 5] / REFLETE, s[:, 6] * (np.abs(s[:, 2:4]).max(1) < ALCANCE), (PLACA, PLACA), [(e, 10. ** (-2 * i)) for i, e in enumerate(o)], False, base)
    geral = g(l); gravar(np.hstack([g(l[l[:, 1] == i], geral) if (l[:, 1] == i).sum() > 30 else geral for i in range(9)]).astype(np.float32), 'luz_laterais'); np.save(os.environ['DEPURA'], S) if os.environ.get('DEPURA') else None
