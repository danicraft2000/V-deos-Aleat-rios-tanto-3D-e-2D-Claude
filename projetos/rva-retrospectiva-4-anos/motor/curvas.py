"""Curvas de animação: Bézier, molas, easings, ruído de câmera e trilhos."""
import math
import numpy as np


def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def faixa(t, a, b):
    """Progresso 0..1 de t entre a e b."""
    return lim((t - a) / (b - a)) if b != a else float(t >= a)


def mistura(a, b, k):
    return a + (b - a) * k


def bezier(x1, y1, x2, y2):
    """cubic-bezier como no CSS/After Effects; devolve f(x)."""
    def f(x):
        x = lim(x)
        u = x
        for _ in range(8):
            bx = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3
            d = 3 * (1 - u) ** 2 * x1 + 6 * (1 - u) * u * (x2 - x1) + 3 * u * u * (1 - x2)
            if abs(d) < 1e-6:
                break
            u = lim(u - (bx - x) / d)
        return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3
    return f


suave = bezier(.65, 0, .35, 1)          # entra e sai macio
chega = bezier(.16, 1, .3, 1)           # sai rápido, pousa macio
parte = bezier(.7, 0, .84, 0)           # acelera
rampa = bezier(.85, 0, .15, 1)          # speed ramp
linear = lim


def mola(t, freq=2.2, amort=.42):
    """Resposta de mola 0 -> 1 (t em segundos)."""
    if t <= 0:
        return 0.0
    w = freq * math.tau
    if amort >= 1:
        return 1 - math.exp(-w * t) * (1 + w * t)
    wd = w * math.sqrt(1 - amort ** 2)
    return 1 - math.exp(-amort * w * t) * (math.cos(wd * t) + amort * w / wd * math.sin(wd * t))


def acaso(n, s=0):
    return (math.sin(n * 127.1 + s * 311.7 + 17.3) * 43758.5453) % 1.0


def tremido(t, s=0, amp=1.0):
    """Respiração de câmera na mão, somando senos incomensuráveis."""
    return amp * (math.sin(t * .83 + s * 5.1) * .5 + math.sin(t * 1.71 + s * 2.3) * .3 + math.sin(t * 3.07 + s * 9.7) * .12)


def impacto(t, t0, dur=.5, amp=1.0, freq=17):
    d = t - t0
    return 0.0 if d < 0 or d > dur else amp * math.sin(d * freq * math.tau / 2) * (1 - d / dur) ** 2


def trilho(t, chaves):
    """Interpola quadros-chave [(t, valores..., easing?)] com vetores; cada trecho usa o easing do seu destino."""
    if t <= chaves[0][0]:
        return [np.array(v, float) for v in chaves[0][1]]
    for a, b in zip(chaves, chaves[1:]):
        if t <= b[0]:
            k = (b[2] if len(b) > 2 else suave)((t - a[0]) / (b[0] - a[0]))
            return [mistura(np.array(x, float), np.array(y, float), k) for x, y in zip(a[1], b[1])]
    return [np.array(v, float) for v in chaves[-1][1]]


def catmull(pts, u):
    """Curva suave por pontos, u em 0..1."""
    p = np.asarray(pts, float)
    n = len(p) - 1
    x = lim(u) * n
    i = min(int(x), n - 1)
    f = x - i
    a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n)]
    return .5 * ((2 * b) + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
