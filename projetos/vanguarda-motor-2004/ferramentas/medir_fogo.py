"""Mede o fogo da marca no video original e grava um mapa grosseiro de brilho (dados/fogo_medido.npz).

Em cada quadro (178 a 302) cada ponto da imagem e explicado como  fogo + metal que passa atraves dele.  O metal vem de um render
sem fogo desta mesma cena; o fogo e uma soma de laranja e amarelo-oliva, com a lei de cor e de transparencia medida no video
(simular_fogo.py: LARANJA, AMARELO, GANHO_MARCA, passa).  O resultado e levado para o plano das letras com a camera rastreada.
Onde MOTO e o R azul tapam o fogo, o valor e completado pela vizinhanca.  Nenhum pixel do video e guardado: so o mapa numerico,
com um ponto a cada 0,04 unidade.  O simulador usa o mapa para a chama nascer nos mesmos lugares e momentos do original.

Uso:  python renderizar.py --saida quadros/metal --tamanho 1280x720 --quadros 178-246 --amostras 3 --sem-fogo --sem-lente
      python medir_fogo.py PASTA_COM_QUADROS quadros/metal        (f_0001.png ... f_0313.png do video, em 960x720)
"""
import json, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import vmt_base as B
import simular_fogo as SF

F0, F1, PARADA, DX, Z, RED = 178, 302, 246, .02, .13, 2         # Z = meio do volume de fogo;  RED = reducao da imagem
X = np.arange(0., 3.8, DX) + DX / 2; Y = np.arange(-.80, 2.10, DX) + DX / 2; ESPESSURA = .66
PASTA, METAL = (sys.argv + ['', ''])[1:3]; DEPURA = False

_e = np.linspace(0, 1, 21) ** 2 * 4.; _o, _y = [a.ravel() for a in np.meshgrid(_e, _e, indexing='ij')]; _k = _o + _y < 5.2; _o, _y = _o[_k], _y[_k]
FOGO = 255 * (SF.GANHO_MARCA * (1 - np.exp(-np.stack([_o + _y, _o * SF.LARANJA[1] + _y * SF.AMARELO[1], SF.azul(_o, _y)], 1)))) ** (1 / 2.2); SIGMA = (5., 5., 11.)      # o azul do video e o canal menos confiavel (vaza das letras azuis)
PASSA = SF.passa(_o + _y); PRIOR = .10 * (_o + _y)


def azuis(f):
    """onde o azul tapa o fogo, em 960x720: a face de MOTO (o fogo cobre as laterais) e o R inteiro, com a espessura.
    A partir do quadro 236 o fogo cobre tambem o que se ve por dentro do furo do segundo O."""
    C = json.load(open(os.path.join(B.RAIZ, 'dados', 'contornos.json')))['letras']; mt = B.D['moto']
    def pinta(k, x, y, e, zf, alturas, so=None):
        m = np.zeros((720, 960), np.uint8)
        for z in alturas:
            q = []
            for c in C[B.GLIFO[k]]['contornos'] if so is None else [C[B.GLIFO[k]]['contornos'][so]]: p = np.array([a for t in c['trechos'] for a in t['p']])[:, :2] @ np.array([[e, 0.], [(k != 'R') * B.inclina_moto(f) * e, e]]) + [x, y]; s, _ = B.projetar(f, np.column_stack([p, np.full(len(p), z)])); u, v = B.para_referencia(s[:, 0], s[:, 1]); q.append(np.round(np.column_stack([u, v])).astype(np.int32))
            a = np.zeros_like(m); cv2.fillPoly(a, q, 255); m |= a
        return m
    onde = lambda k: (mt['posicao'][k][0] + B.dx_moto(f), mt['posicao'][k][1], mt['escala'], mt['z_face']); m = pinta('R', *B.D['disposicao']['R'], 1., 0., np.linspace(0., -ESPESSURA, 9))
    if f >= 236: m[pinta('O2', *onde('O2'), (mt['z_face'],), 1) > 0] = 0
    for k in ('M', 'O1', 'T', 'O2'): m |= pinta(k, *onde(k), (mt['z_face'], mt['z_face'] - .02))
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))


def continuar(q, ve):
    """a direita da borda do 4:3 nao ha medida: o perfil da borda continua para fora, afinando em direcao ao centro (hipotese do 16:9)"""
    y, x = np.meshgrid(np.arange(len(Y), dtype=np.float32), np.arange(len(X), dtype=np.float32), indexing='ij'); ok = ve > .95; borda = np.where(ok.any(1), len(X) - 1 - np.argmax(ok[:, ::-1], 1), len(X) - 1); perfil = np.array([q[i, max(b - 1, 0):b + 1].mean() for i, b in enumerate(borda)], np.float32); perfil[~ok.any(1)] = 0; perfil = np.maximum(perfil - .03, 0)
    d = np.maximum(x - borda[:, None], 0) * DX; liso = gaussian_filter(perfil, .10 / DX); yc = (.40 - Y[0]) / DX; yy = (yc + (y - yc) * (1 + 1.1 * d)).ravel(); k = np.clip(d / .15, 0, 1); fora = np.interp(yy, np.arange(len(Y)), perfil).reshape(q.shape) * (1 - k) + np.interp(yy, np.arange(len(Y)), liso).reshape(q.shape) * k; return np.where(d > 0, fora, q).astype(np.float32)


def quadro(f):
    cv2.setNumThreads(1); W, H = 960 // RED, 720 // RED; im = cv2.imread(os.path.join(PASTA, 'f_%04d.png' % f)).astype(np.float32); im = np.clip(im - np.array([4, 8, 5], np.float32), 0, None) * (255 / 235.)
    me = cv2.imread(os.path.join(METAL, 'q%04d.png' % min(f, PARADA))).astype(np.float32); x, y = np.meshgrid(np.arange(960, dtype=np.float32), np.arange(720, dtype=np.float32)); O = B.D['optica']; k = 1280. / me.shape[1]
    me = cv2.remap(me, (((x - O['CX']) * O['FY'] / O['FX'] + 640) / k).astype(np.float32), ((y - (O['CY'] - 360)) / k).astype(np.float32), cv2.INTER_LINEAR); fundo = np.repeat(me.mean(2, keepdims=True), 3, 2)
    a, m = [cv2.resize(cv2.GaussianBlur(q, (0, 0), 1.2), (W, H), interpolation=cv2.INTER_AREA)[..., ::-1].reshape(-1, 3) for q in (im, fundo)]; Eo = np.zeros(len(a), np.float32); Ey = np.zeros(len(a), np.float32); m = np.maximum(m[:, 0], 6.); D = FOGO.astype(np.float32); T = PASSA.astype(np.float32); Dm = D.mean(1)
    viva = np.nonzero((a[:, 0] - a[:, 2] > 5) | (a[:, 1] - a[:, 2] > 8))[0]                  # metal e neutro: sem diferenca de cor nao ha fogo
    for i in range(0, len(viva), 8000):
        j = viva[i:i + 8000]; am = a[j].mean(1, keepdims=True); s = np.clip((am - Dm[None]) / T[None], 0, 255); q = T[None] * s; r = sum((a[j][:, c:c + 1] - D[None, :, c] - q) ** 2 / (2 * SIGMA[c] ** 2) for c in range(3))      # s = metal neutro que melhor explica o resto
        r += PRIOR[None] + np.minimum(3. * np.log(np.maximum(s, 6.) / m[j][:, None]) ** 2, 8.) * np.minimum(T[None] * 4, 1); P = np.exp(-(r - r.min(1, keepdims=True))); P /= P.sum(1, keepdims=True); Eo[j] = P @ _o; Ey[j] = P @ _y
    az = cv2.resize(azuis(f), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.; w = np.clip(1 - az * 1.5, 0, 1); q = cv2.resize(fundo[..., 0], (W, H), interpolation=cv2.INTER_AREA); borda = (np.abs(cv2.Sobel(q, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(q, cv2.CV_32F, 0, 1))) * (cv2.dilate(az, np.ones((9, 9), np.uint8)) < .02); w = w / (1 + (borda / 80.) ** 2); U, V = np.meshgrid(np.arange(W) * RED + 1., np.arange(H) * RED + 1.); ve = B.suave(np.minimum.reduce([U - 8, 948 - U, V - 6, 712 - V]), 0, 18).astype(np.float32)
    XX, YY = np.meshgrid(X, Y); p, _ = B.projetar(f, np.stack([XX, YY, np.full_like(XX, Z)], -1).reshape(-1, 3)); u, v = B.para_referencia(p[:, 0], p[:, 1]); u = ((u.reshape(XX.shape) - 1) / RED).astype(np.float32); v = ((v.reshape(XX.shape) - 1) / RED).astype(np.float32); leva = lambda q: cv2.remap(cv2.GaussianBlur(q, (0, 0), .9), u, v, cv2.INTER_LINEAR, borderValue=0)
    w = w * ve; ww = leva(w) + 1e-4; w0 = np.clip(ww, 0, 1); out = []
    for q in (Eo, Ey):
        q = leva(q.reshape(H, W) * w) / ww; s = n = 0.
        for sg, peso in ((.022, 1.), (.07, .12), (.20, .012)): gw = gaussian_filter(w0, sg / DX); s = s + peso * gaussian_filter(q * w0, sg / DX); n = n + peso * gw
        out.append(continuar(s / (n + 1e-6), leva(ve)))
    return (out[0], out[1], leva(ve)) if not DEPURA else (out[0], out[1], leva(ve), a.reshape(H, W, 3), np.repeat(m.reshape(H, W, 1), 3, 2), Eo.reshape(H, W), Ey.reshape(H, W), w)


def main():
    with Pool(os.cpu_count()) as pool: R = pool.map(quadro, range(F0, F1 + 1), chunksize=4)
    L, A, V = [np.array(a) for a in zip(*R)]; L, A = [gaussian_filter(a, (.8, .8, .8)) for a in (L, A)]; p = lambda a: a[:, :len(Y) // 2 * 2, :].reshape(len(a), -1, 2, len(X) // 2, 2).mean((2, 4)); cod = lambda a: np.clip(np.sqrt(np.clip(p(a), 0, None) / 4.5) * 255, 0, 255).round().astype(np.uint8)
    np.savez_compressed(os.path.join(B.RAIZ, 'dados', 'fogo_medido.npz'), laranja=cod(L), amarelo=cod(A), visivel=np.clip(p(V) * 255, 0, 255).astype(np.uint8), quadros=np.array([F0, F1]), origem=np.array([0., -.80]), passo=np.array(2 * DX), maximo=np.array(4.5)); print('mapa', p(L).shape, 'laranja max %.2f  amarelo max %.2f' % (L.max(), A.max()))


if __name__ == '__main__': main()
