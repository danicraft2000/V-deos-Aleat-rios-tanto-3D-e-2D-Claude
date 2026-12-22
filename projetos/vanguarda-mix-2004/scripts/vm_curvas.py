"""Reduz a animacao densa (1 valor por quadro) a poucas chaves Bezier por curva.

Entrada : dados/cena_densa.json  (saida do rastreamento, um valor por quadro)
Saida   : dados/animacao.json    (chaves: quadro, valor, inclinacao antes, inclinacao depois)

Cada trecho entre duas chaves e uma cubica de Hermite. No Blender isso vira uma F-curve BEZIER com alcas
a 1/3 do intervalo, que reproduz a cubica exatamente (ver vm_animacao.aplicar_curva).
Uso: python3 vm_curvas.py dados/cena_densa.json dados/animacao.json
"""
import json, sys
import numpy as np


def _base(ks, quebras, f):
    """matriz (len(f) x n_incognitas) da spline de Hermite: valores nos nos + inclinacoes (dupla nos nos de quebra)"""
    n = len(ks); idx = {}; c = n
    for i, k in enumerate(ks):
        if k in quebras: idx[(i, 'e')] = c; idx[(i, 'd')] = c + 1; c += 2
        else: idx[(i, 'e')] = idx[(i, 'd')] = c; c += 1
    A = np.zeros((len(f), c)); j = np.clip(np.searchsorted(ks, f, 'right') - 1, 0, n - 2)
    for r, (x, i) in enumerate(zip(f, j)):
        h = ks[i + 1] - ks[i]; s = (x - ks[i]) / h
        A[r, i] += 2 * s**3 - 3 * s**2 + 1; A[r, i + 1] += -2 * s**3 + 3 * s**2
        A[r, idx[(i, 'd')]] += (s**3 - 2 * s**2 + s) * h; A[r, idx[(i + 1, 'e')]] += (s**3 - s**2) * h
    return A, idx


def ajustar(f, y, tol, quebras=(), fixos=None, peso=None, max_chaves=70, min_dist=2):
    """minimos quadrados com insercao de chaves onde o erro e maior, ate o erro maximo ficar abaixo de tol"""
    f = np.asarray(f, float); y = np.asarray(y, float); w = np.ones(len(f)) if peso is None else np.asarray(peso, float)
    ks = sorted({f[0], f[-1], *[q for q in quebras if f[0] < q < f[-1]]}); fixos = dict(fixos or {})
    while True:
        ks_ = np.array(ks); A, idx = _base(ks_, set(quebras), f); n = A.shape[1]; W = w[:, None]
        R = [A * W, 1e-3 * np.eye(n)[len(ks_):]]; b = [y * w, np.zeros(n - len(ks_))]
        for q, v in fixos.items():
            if q in ks: e = np.zeros(n); e[ks.index(q)] = 1e4; R.append(e[None]); b.append([v * 1e4])
        x = np.linalg.lstsq(np.vstack(R), np.concatenate(b), rcond=None)[0]; e = np.abs(A @ x - y) * np.minimum(w, 1)
        if e.max() <= tol or len(ks) >= max_chaves: break
        # nova chave no trecho de maior erro (perto do ponto de erro maximo, nunca colada em outra chave)
        novo = None
        for k in np.argsort(-e):
            if e[k] <= tol: break
            i = int(np.clip(np.searchsorted(ks_, f[k], 'right') - 1, 0, len(ks_) - 2)); a, z = ks_[i], ks_[i + 1]
            if z - a < 2 * min_dist: continue
            novo = float(min(max(round(.5 * f[k] + .25 * (a + z)), a + min_dist), z - min_dist)); break
        if novo is None or novo in ks: break
        ks = sorted(ks + [novo])
    return [[float(k), float(x[i]), float(x[idx[(i, 'e')]]), float(x[idx[(i, 'd')]])] for i, k in enumerate(ks_)], float(e.max())


def avaliar(ch, f):
    """valor da curva reduzida em qualquer quadro (constante fora do intervalo)"""
    ch = np.array(ch); f = np.atleast_1d(np.asarray(f, float)); o = np.empty(len(f))
    for r, x in enumerate(f):
        if x <= ch[0, 0]: o[r] = ch[0, 1]; continue
        if x >= ch[-1, 0]: o[r] = ch[-1, 1]; continue
        i = int(np.searchsorted(ch[:, 0], x, 'right') - 1); h = ch[i + 1, 0] - ch[i, 0]; s = (x - ch[i, 0]) / h
        o[r] = (2*s**3-3*s**2+1)*ch[i, 1] + (s**3-2*s**2+s)*h*ch[i, 3] + (-2*s**3+3*s**2)*ch[i+1, 1] + (s**3-s**2)*h*ch[i+1, 2]
    return o


def reduzir(cena, fim_prata=141, fim=182, tol=None):
    """gera o dicionario de chaves: camera (loc, rot), letras prateadas (giro, deslocamento) e MIX (loc, giro)"""
    T = dict(cam_loc=.003, cam_rot=.06, giro=.35, desl=.004, escala=.002, mix_loc=.0025, mix_giro=.5); T.update(tol or {}); rel = {}; out = dict(camera={}, prata={}, mix={})
    def curva(nome, y, t, f1, zero=True):
        f = np.arange(1, f1 + 1); y = np.asarray(y)[1:f1 + 1]
        if np.abs(y - y[-1]).max() < t * .7: ch, e = [[1., float(y[-1]), 0., 0.], [float(f1), float(y[-1]), 0., 0.]], float(np.abs(y - y[-1]).max())
        else: ch, e = ajustar(f, y, t, fixos={f1: 0. if zero else float(y[-1])})
        rel[nome] = (len(ch), e); return ch
    c = cena['camera']
    for i, k in enumerate('xyz'):
        out['camera']['loc_' + k] = curva('camera.loc_' + k, np.array(c['loc'])[:, i], T['cam_loc'], fim_prata, False)
        out['camera']['rot_' + k] = curva('camera.rot_' + k, np.array(c['rot'])[:, i], T['cam_rot'], fim_prata, False)
    for L, q in cena['prata'].items():
        o = out['prata'][L] = dict(pivo=q['pivo'])
        for i, k in enumerate('xyz'):
            o['giro_' + k] = curva(L + '.giro_' + k, np.array(q['ang'])[:, i], T['giro'], fim_prata); o['desl_' + k] = curva(L + '.desl_' + k, np.array(q['desl'])[:, i], T['desl'], fim_prata)
        if 'escala' in q: o['escala'] = curva(L + '.escala', q['escala'], T['escala'], fim_prata, False)          # so profundidade: ver ferramentas/ajustar_profundidade.py
    for L, q in cena['mix'].items():
        o = out['mix'][L] = dict(final=q['final'], ordem=q.get('ordem', 'xyz'), lado=q.get('lado', 'dir'), escala=q.get('escala', 1.))
        for i, k in enumerate('xyz'):
            e = q.get('ordem', 'xyz')[i]            # angulos na ordem de rotacao -> nome do eixo
            o['loc_' + k] = curva(L + '.loc_' + k, np.array(q['loc'])[:, i], T['mix_loc'], fim, False); o['giro_' + e] = curva(L + '.giro_' + e, np.array(q['ang'])[:, i], T['mix_giro'], fim)
    return out, rel


if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); o, rel = reduzir(d)
    for k in ('f', 'ay', 'cx', 'cy'): o['camera'][k] = d['camera'][k]
    json.dump(o, open(sys.argv[2], 'w'), indent=0)
    for k, (n, e) in rel.items(): print('%-16s %3d chaves  erro max %.4f' % (k, n, e))
    print('total de chaves', sum(n for n, _ in rel.values()))
