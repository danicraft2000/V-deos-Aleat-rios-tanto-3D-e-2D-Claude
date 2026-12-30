"""Animação: curvas de velocidade, molas e gravação em F-Curves editáveis.

Tempo sempre em segundos; quadro = 1 + t * fps.
"""
import math

import bpy
import numpy as np


# ------------------------------------------------------------------ curvas 0..1
def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def faixa(t, a, b):
    """Progresso linear 0..1 de t entre a e b."""
    return lim((t - a) / (b - a)) if b != a else float(t >= a)


def suave(x):
    x = lim(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def entra(x, p=3):
    return lim(x) ** p


def sai(x, p=3):
    return 1 - (1 - lim(x)) ** p


def expo_sai(x):
    x = lim(x)
    return 1.0 if x >= 1 else (1 - 2 ** (-10 * x)) / (1 - 2 ** -10)


def expo_entra(x):
    x = lim(x)
    return 0.0 if x <= 0 else (2 ** (10 * (x - 1)) - 2 ** -10) / (1 - 2 ** -10)


def vai_vem(x, p=4):
    x = lim(x)
    return 0.5 * (2 * x) ** p if x < .5 else 1 - 0.5 * (2 - 2 * x) ** p


def rapido_lento(x, k=.18, p=5):
    """Acelera depressa e freia longamente (movimento de grua/motion control)."""
    x = lim(x)
    if x < k:
        a = (x / k) ** 2 * k
        return a / (k + (1 - k) * 2 / p) * 1.0
    base = k / (k + (1 - k) * 2 / p)
    return base + (1 - base) * (1 - (1 - (x - k) / (1 - k)) ** p)


def mola(t, f=3.0, z=0.35):
    """Resposta ao degrau de uma mola: 0 -> 1 com ultrapassagem. t em segundos."""
    if t <= 0:
        return 0.0
    w = 2 * math.pi * f
    if z >= 1:
        return 1 - math.exp(-w * t) * (1 + w * t)
    wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * t) * (math.cos(wd * t) + z * w / wd * math.sin(wd * t))


def pulso(t, f=4.0, z=0.12):
    """Vibração que decai depois de um impacto em t=0."""
    if t <= 0:
        return 0.0
    w = 2 * math.pi * f
    return math.exp(-z * w * t) * math.sin(w * t)


def queda(t, tau=.25):
    return math.exp(-t / tau) if t >= 0 else 0.0


def mix(a, b, x):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(p + (q - p) * x for p, q in zip(a, b))
    return a + (b - a) * x


def trilha(t, ks):
    """Interpola [(tempo, valor, curva?)]; a curva vale para o trecho que CHEGA na chave."""
    if t <= ks[0][0]:
        return ks[0][1]
    for a, b in zip(ks, ks[1:]):
        if t <= b[0]:
            x = (t - a[0]) / (b[0] - a[0])
            c = b[2] if len(b) > 2 else suave
            return mix(a[1], b[1], c(x) if c else x)
    return ks[-1][1]


def spline(t, ks):
    """Catmull-Rom com tempos (trajetórias de câmera sem quinas). ks=[(t, valor)]"""
    n = len(ks)
    if t <= ks[0][0]:
        return ks[0][1]
    if t >= ks[-1][0]:
        return ks[-1][1]
    i = max(j for j in range(n - 1) if ks[j][0] <= t)
    t0, t1 = ks[i][0], ks[i + 1][0]
    p0 = np.array(ks[i][1], float); p1 = np.array(ks[i + 1][1], float)

    def tang(j):
        if j == 0 or j == n - 1:
            return np.zeros_like(p0)
        return (np.array(ks[j + 1][1], float) - np.array(ks[j - 1][1], float)) / (ks[j + 1][0] - ks[j - 1][0])
    h = t1 - t0
    x = (t - t0) / h
    m0, m1 = tang(i) * h, tang(i + 1) * h
    v = (2 * x**3 - 3 * x**2 + 1) * p0 + (x**3 - 2 * x**2 + x) * m0 + (-2 * x**3 + 3 * x**2) * p1 + (x**3 - x**2) * m1
    return tuple(v) if v.ndim else float(v)


# ------------------------------------------------------------------ gravação
def _fcurve(db, caminho, indice, grupo=None):
    ad = db.animation_data or db.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(db.name + "_anim")
    act = ad.action
    if hasattr(act, "fcurve_ensure_for_datablock"):
        fc = act.fcurve_ensure_for_datablock(db, caminho, index=indice)
    else:                                    # Blender 4.x
        fc = act.fcurves.find(caminho, index=indice) or act.fcurves.new(caminho, index=indice)
    return fc


def grava(db, caminho, tempos, valores, fps=30, interp="BEZIER", limpa_tol=1e-6, cortes=()):
    """Grava uma curva amostrada. valores: (N,) escalar ou (N,k) vetor.

    Remove chaves redundantes para o .blend continuar editável. cortes = instantes de corte seco
    (a chave anterior fica constante, para o desfoque de movimento não borrar a troca de plano).
    """
    V = np.asarray(valores, float)
    T = np.asarray(tempos, float) * fps + 1
    esc = V.ndim == 1
    if esc:
        V = V[:, None]
    antes = {int(np.searchsorted(np.asarray(tempos), tc - 1e-6)) - 1 for tc in cortes}
    for k in range(V.shape[1]):
        v = V[:, k]
        if np.ptp(v) < 1e-9:
            idx = [0]
        else:
            keep = [0]
            for i in range(1, len(v) - 1):
                if abs(v[i] - v[i - 1]) > limpa_tol or abs(v[i + 1] - v[i]) > limpa_tol or i in antes or i - 1 in antes:
                    keep.append(i)
            keep.append(len(v) - 1)
            idx = keep
        fc = _fcurve(db, caminho, 0 if esc else k)
        n0 = len(fc.keyframe_points)
        fc.keyframe_points.add(len(idx))
        co = np.empty(len(fc.keyframe_points) * 2)
        fc.keyframe_points.foreach_get("co", co)
        co[n0 * 2::2] = T[idx]
        co[n0 * 2 + 1::2] = v[idx]
        fc.keyframe_points.foreach_set("co", co)
        for i, kp in zip(idx, list(fc.keyframe_points)[n0:]):
            kp.interpolation = "CONSTANT" if i in antes else interp
            if interp == "BEZIER":
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def anima(db, caminho, func, dur, fps=30, t0=0.0, sub=1, interp="BEZIER"):
    """Amostra func(t) em todos os quadros (sub>1 = subquadros) e grava."""
    n = int(round((dur - t0) * fps * sub)) + 1
    T = t0 + np.arange(n) / (fps * sub)
    grava(db, caminho, T, [func(float(t)) for t in T], fps, interp)


def chaves(db, caminho, ks, fps=30, interp="CUBIC", ease="EASE_IN_OUT"):
    """Poucas chaves, totalmente editáveis: ks=[(t, valor[, interp, ease])]"""
    v0 = ks[0][1]
    n = len(v0) if isinstance(v0, (tuple, list)) else None
    for k in range(n or 1):
        fc = _fcurve(db, caminho, k if n else 0)
        for key in ks:
            v = key[1][k] if n else key[1]
            kp = fc.keyframe_points.insert(1 + key[0] * fps, v, options={"FAST"})
            kp.interpolation = key[2] if len(key) > 2 else interp
            kp.easing = key[3] if len(key) > 3 else ease
        fc.update()


def visivel(o, ks, fps=30):
    """ks=[(t, bool)] - liga/desliga objeto no render."""
    for t, v in ks:
        f = 1 + t * fps
        for p in ("hide_render", "hide_viewport"):
            fc = _fcurve(o, p, 0)
            kp = fc.keyframe_points.insert(f, 0.0 if v else 1.0, options={"FAST"})
            kp.interpolation = "CONSTANT"


class Ruido:
    """Ruído suave 1D/3D determinístico para respiração de câmera e flutuação."""
    def __init__(self, semente=0, n=512):
        r = np.random.default_rng(semente)
        self.v = r.uniform(-1, 1, (n, 4))
        self.n = n

    def __call__(self, t, k=0):
        i = math.floor(t)
        f = t - i
        f = f * f * (3 - 2 * f)
        return float(self.v[i % self.n, k] * (1 - f) + self.v[(i + 1) % self.n, k] * f)

    def vec(self, t):
        return tuple(self(t + 17.3 * k, k) for k in range(3))
