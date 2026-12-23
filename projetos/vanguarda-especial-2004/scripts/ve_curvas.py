"""Curvas de animacao medidas no original -> keyframes editaveis no Blender.

Uma curva e uma lista [[quadro do video, valor], ...]. Entre os pontos vale a interpolacao cubica monotona (PCHIP),
que nao cria "barriga" fora dos valores medidos. No Blender ela vira keyframes Bezier com alcas a 1/3 do intervalo,
que reproduzem a mesma cubica. Quadro do Blender = quadro do video + 1."""
import numpy as np


def inclinacoes(X, Y):
    """derivadas PCHIP (Fritsch-Carlson), iguais as do scipy"""
    X, Y = np.asarray(X, float), np.asarray(Y, float); h, d = np.diff(X), np.diff(Y) / np.diff(X); n = len(X); m = np.zeros(n)
    if n == 2: return np.array([d[0], d[0]])
    for k in range(1, n - 1):
        if d[k - 1] * d[k] > 0: a, b = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]; m[k] = (a + b) / (a / d[k - 1] + b / d[k])

    def ponta(h0, h1, d0, d1):
        v = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
        if np.sign(v) != np.sign(d0): return 0.
        return 3 * d0 if np.sign(d0) != np.sign(d1) and abs(v) > 3 * abs(d0) else v
    m[0], m[-1] = ponta(h[0], h[1], d[0], d[1]), ponta(h[-1], h[-2], d[-1], d[-2]); return m


def valor(curva, q):
    """valor da curva no quadro q do video (constante fora das pontas)"""
    X = np.array([c[0] for c in curva], float); Y = np.array([c[1] for c in curva], float)
    if len(X) == 1 or q <= X[0]: return float(Y[0])
    if q >= X[-1]: return float(Y[-1])
    m = inclinacoes(X, Y); k = int(np.searchsorted(X, q, side='right') - 1); h = X[k + 1] - X[k]; t = (q - X[k]) / h
    return float((2 * t ** 3 - 3 * t ** 2 + 1) * Y[k] + (t ** 3 - 2 * t ** 2 + t) * h * m[k] + (3 * t ** 2 - 2 * t ** 3) * Y[k + 1] + (t ** 3 - t ** 2) * h * m[k + 1])


def _fcurvas(dono):
    a = dono.animation_data.action
    if hasattr(a, 'layers') and len(a.layers):
        for l in a.layers:
            for st in l.strips:
                cb = st.channelbag(dono.animation_data.action_slot)
                if cb: return cb.fcurves
    return a.fcurves


def anima(alvo, caminho, curva, indice=-1, degrau=False):
    """grava a curva como keyframes. alvo = objeto, soquete ou bloco; degrau=True para trocas instantaneas"""
    X = [float(c[0]) + 1 for c in curva]; Y = [float(c[1]) for c in curva]; dono = alvo.id_data
    if len(X) == 1:
        if indice >= 0: getattr(alvo, caminho)[indice] = Y[0]
        elif caminho.startswith('["'): alvo[caminho[2:-2]] = Y[0]
        else: setattr(alvo, caminho, Y[0])
        return None
    alvo.keyframe_insert(caminho, index=indice, frame=X[0]); completo = (alvo.path_from_id() + ('' if caminho.startswith('[') else '.') if alvo != dono else '') + caminho
    fc = [f for f in _fcurvas(dono) if f.data_path == completo and f.array_index == max(indice, 0)][0]; fc.keyframe_points.clear(); fc.keyframe_points.add(len(X)); M = inclinacoes(X, Y) if not degrau else [0] * len(X)
    for i, k in enumerate(fc.keyframe_points):
        a = (X[i] - X[i - 1]) / 3 if i else (X[1] - X[0]) / 3; b = (X[i + 1] - X[i]) / 3 if i < len(X) - 1 else a; k.co = (X[i], Y[i]); k.interpolation = 'CONSTANT' if degrau else 'BEZIER'; k.handle_left_type = k.handle_right_type = 'FREE'; k.handle_left = (X[i] - a, Y[i] - a * M[i]); k.handle_right = (X[i] + b, Y[i] + b * M[i])
    fc.extrapolation = 'CONSTANT'; fc.update(); return fc
