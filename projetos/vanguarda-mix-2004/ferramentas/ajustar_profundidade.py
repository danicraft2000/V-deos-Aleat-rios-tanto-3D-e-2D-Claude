"""Resolve a duvida "maior e mais longe" ou "menor e mais perto" pelas sobreposicoes do video.

Uma letra K vezes maior e K vezes mais longe da camera aparece IGUAL na imagem. O contorno nao decide, mas a hora em que uma letra cobre a outra decide.
Medido no video original (r = profundidade de uma letra / profundidade da outra, no mesmo pixel):
  I x M   quadros 120, 121 e 122: o I esta escondido (r <= 1,218), cortado ao meio na linha r = 1,222 e livre (r >= 1,248)  ->  K(I) / K(M) = 1,222
  D x I   quadros 52 e 53: o I aparece onde r > 0,99 a 1,00                                                              ->  K(I) = 1,00  ->  K(M) = 0,818
  D x X   quadros 85 a 91: o X entra no D na linha r = 1,015 a 1,025                                                     ->  K(X) = 1,02
  D x A3  quadros 62 a 71: o D cobre o A de "DA", que o rastreamento tinha posto perto demais                            ->  K(A3) = 1,12 so nesse trecho

Uso: python3 ferramentas/ajustar_profundidade.py dados/cena_densa.json     (grava no proprio arquivo; nao faz nada se ja foi aplicado)
Depois: python3 scripts/vm_curvas.py dados/cena_densa.json dados/animacao.json   e remontar a cena com scripts/vm_cena.py
"""
import json, sys
import numpy as np
K_MIX = {'M': .818, 'I': 1.0, 'X': 1.02}
K_PRATA = {'A3': ((50, 1.), (59, 1.12), (75, 1.12), (86, 1.))}          # (quadro, K): sobe e desce suave


def suave(f, pts):
    x, y = np.array(pts, float).T; k = np.clip(np.searchsorted(x, f, 'right') - 1, 0, len(x) - 2); s = np.clip((f - x[k]) / (x[k + 1] - x[k]), 0, 1); return y[k] + (y[k + 1] - y[k]) * s * s * (3 - 2 * s)


def ajustar(c):
    for L, k in K_MIX.items():
        q = c['mix'][L]
        if 'escala' in q: print(L, 'ja ajustada'); continue
        q['loc'] = (np.array(q['loc'], float) * k).round(6).tolist(); q['escala'] = k; print(L, 'escala', k)
    cam = np.array(c['camera']['loc'], float)
    for L, pts in K_PRATA.items():
        q = c['prata'][L]
        if 'escala' in q: print(L, 'ja ajustada'); continue
        d = np.array(q['desl'], float); p = np.array(q['pivo'], float); k = suave(np.arange(len(d)), pts); C = cam[:len(d)]
        q['desl'] = (C + k[:, None] * (p + d - C) - p).round(6).tolist(); q['escala'] = k.round(5).tolist(); print(L, 'escala ate', k.max())
    return c


if __name__ == '__main__':
    c = json.load(open(sys.argv[1], encoding='utf-8')); json.dump(ajustar(c), open(sys.argv[1], 'w', encoding='utf-8'))
