"""Trilha original sintetizada (sem nenhum áudio de terceiros): cordas, piano, pulso, baixo e sons do lugar.

90 BPM: 1 batida = 16 quadros. Os sons ambientes seguem a elevação do sol de cada quadro do roteiro:
grilos à noite, pássaros ao amanhecer, obra em 2003, chaves desligando em 2019, vento e telemetria em 2026.

uso: python -m filme.trilha [parte a refazer ...]        # as pistas ficam guardadas em build/pistas; a mixagem sai em build/trilha.wav
"""
import math
import os
import sys
import numpy as np
import numba as nb
from scipy import signal
from . import roteiro as R

SR = 48000
FPS = 24
BAT = 60 / 90
S = lambda b: b * BAT                                          # batidas -> segundos
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(2003)


# ------------------------------------------------------------------ instrumentos
@nb.njit(parallel=True, fastmath=True, cache=True)
def _cordas(n, f, vozes, K, amp, det, fase, vr, vp, prof, sr):
    """naipe: várias vozes desafinadas com vibrato próprio. devolve (n, 2)."""
    out = np.zeros((n, 2), np.float64)
    for i in nb.prange(n):
        t = i / sr
        a = b = 0.0
        va = min(1.0, t / 1.2)
        for v in range(vozes):
            th = 2 * math.pi * f * (t * (1 + det[v]) + va * prof * math.sin(2 * math.pi * vr[v] * t + vp[v]) / (2 * math.pi * vr[v]))
            s = 0.0
            for k in range(1, K + 1):
                s += amp[k - 1] * math.sin(k * th + fase[v, k - 1])
            pan = (v + .5) / vozes
            a += s * math.cos(pan * math.pi / 2)
            b += s * math.sin(pan * math.pi / 2)
        out[i, 0], out[i, 1] = a / vozes, b / vozes
    return out


def cordas(m, dur, brilho=1.0, ataque=.9, solta=1.4, vozes=6):
    f = hz(m)
    n = int((dur + solta) * SR)
    K = int(min(26, 7500 / f))
    k = np.arange(1, K + 1)
    amp = k ** -1.25 * np.exp(-k * f / (900 + 1700 * brilho)) * (1 + .5 * np.exp(-((k * f - 520) / 260) ** 2) + .35 * np.exp(-((k * f - 1500) / 500) ** 2))
    amp /= np.sqrt((amp ** 2).sum())
    w = _cordas(n, f, vozes, K, amp, rng.normal(0, 3.2e-3, vozes), rng.uniform(0, 6.28, (vozes, K)), rng.uniform(4.3, 5.8, vozes), rng.uniform(0, 6.28, vozes), 2.4e-3, SR)
    t = np.arange(n) / SR
    e = np.clip(t / ataque, 0, 1)
    e = np.sin(e * math.pi / 2) ** 1.6
    r = np.clip((t - dur) / solta, 0, 1)
    return (w * (e * np.cos(r * math.pi / 2) ** 2)[:, None]).astype(np.float32)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _piano(n, F, A, D, P, sr):
    out = np.zeros(n)
    for i in nb.prange(n):
        t = i / sr
        s = 0.0
        for k in range(len(F)):
            s += A[k] * math.exp(-t * D[k]) * math.sin(2 * math.pi * F[k] * t + P[k])
        out[i] = s
    return out


def piano(m, vel=.6, dur=5.0):
    """piano de feltro: parciais inarmônicas, duas cordas batendo e o toque abafado do martelo."""
    f = hz(m)
    K = int(min(24, 9000 / f))
    k = np.arange(1, K + 1)
    B = 2.2e-4 * 2 ** ((m - 60) / 14)
    fk = f * k * np.sqrt(1 + B * k * k)
    a = k ** -(1.9 - .9 * vel) * np.exp(-fk / (1100 + 3200 * vel)) * (.35 + .65 * np.abs(np.sin(k * math.pi / 7.6)))
    d = (.42 + .020 * (m - 48) + .22 * k ** 1.05) * (.8 + .4 * rng.random(K))
    F = np.r_[fk * (1 + 2.6e-4), fk * (1 - 2.2e-4), fk]
    A = np.r_[a * .5, a * .42, a * .55]
    D = np.r_[d * .55, d * .62, d * 3.4]
    n = int(dur * SR)
    w = _piano(n, F, A / np.abs(a).sum(), D, rng.uniform(0, 6.28, len(F)), SR)
    t = np.arange(n) / SR
    ruido = signal.sosfilt(signal.butter(2, [90, 900], 'band', fs=SR, output='sos'), rng.normal(size=n)) * np.exp(-t * 70) * .10 * (.4 + vel)
    w = (w + ruido) * np.clip(t / .004, 0, 1) * np.clip((dur - t) / .5, 0, 1) * vel
    p = np.clip(.5 + (m - 64) / 90, .2, .8)
    return np.stack([w * math.cos(p * math.pi / 2), w * math.sin(p * math.pi / 2)], 1).astype(np.float32) * 1.4


_cache = {}


def pulso(m, vel=.5, abafa=1.0):
    """corda abafada curta: o tique-taque musical do timelapse."""
    ch = (m, round(vel, 2), round(abafa, 2))
    if ch not in _cache:
        f = hz(m)
        K = int(min(16, 8000 / f))
        k = np.arange(1, K + 1)
        a = k ** -1.1 * np.exp(-k * f / (700 + 2600 * vel)) * np.abs(np.sin(k * math.pi * .21))
        d = (5.5 + 1.9 * k) * abafa
        n = int(.75 * SR)
        w = _piano(n, f * k * np.sqrt(1 + 1.2e-4 * k * k), a / a.sum(), d, np.zeros(K), SR)
        t = np.arange(n) / SR
        w = (w + rng.normal(size=n) * np.exp(-t * 420) * .06) * np.clip(t / .0015, 0, 1) * np.clip((.75 - t) / .1, 0, 1)
        _cache[ch] = (w * vel).astype(np.float32)
    return _cache[ch]


def grave(m, dur, ataque=.25, solta=1.0):
    f = hz(m)
    n = int((dur + solta) * SR)
    t = np.arange(n) / SR
    w = np.sin(2 * math.pi * f * t) + .32 * np.sin(4 * math.pi * f * t + .4) + .12 * np.sin(6 * math.pi * f * t + 1)
    e = np.clip(t / ataque, 0, 1) ** .7 * np.cos(np.clip((t - dur) / solta, 0, 1) * math.pi / 2) ** 2
    return (np.tanh(w * .9) * e).astype(np.float32)


def bumbo(f0=92, f1=43, dur=.55, ruido=.0):
    t = np.arange(int(dur * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 26)
    w = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    if ruido:
        w += ruido * passa(rng.normal(size=len(t)), 200, 2600) * np.exp(-t * 30)
    return (w * np.clip(t / .003, 0, 1)).astype(np.float32)


def passa(x, lo=None, hi=None, ordem=2):
    if lo and hi:
        s = signal.butter(ordem, [lo, hi], 'band', fs=SR, output='sos')
    elif lo:
        s = signal.butter(ordem, lo, 'high', fs=SR, output='sos')
    else:
        s = signal.butter(ordem, hi, 'low', fs=SR, output='sos')
    return signal.sosfilt(s, x, axis=0)


def impacto(dur=4.5):
    """grande batida grave com cauda: chegada das cenas principais."""
    t = np.arange(int(dur * SR)) / SR
    f = 38 + 50 * np.exp(-t * 14)
    w = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 1.9)
    w = np.tanh(w * 1.6) + .5 * passa(rng.normal(size=len(t)), None, 420) * np.exp(-t * 5) + .10 * passa(rng.normal(size=len(t)), 2500, 9000) * np.exp(-t * 3.2)
    return (w * np.clip(t / .004, 0, 1)).astype(np.float32)


def subida(dur, lo=300, hi=6000):
    """ruído que sobe e abre até o corte."""
    n = int(dur * SR)
    q = np.linspace(0, 1, n)
    x = rng.normal(size=(n, 2))
    out = np.zeros((n, 2))
    for k, (a, b) in enumerate(((lo, lo * 2.2), (lo * 2.2, lo * 5), (lo * 5, hi))):
        out += passa(x, a, b) * (np.clip(q * 3 - k * .8, 0, 1) ** 1.5)[:, None]
    return (out * (q ** 2.6 * np.clip((1 - q) * dur / .03, 0, 1))[:, None]).astype(np.float32)


# ------------------------------------------------------------------ sons do lugar
def assobio(pontos, dur, harm=(1, .18, .05), vib=0, trem=0):
    """canto: frequência por pontos (tempo relativo, Hz)."""
    n = int(dur * SR)
    q = np.linspace(0, 1, n)
    f = np.interp(q, [p[0] for p in pontos], [p[1] for p in pontos])
    if vib:
        f = f * (1 + vib * np.sin(2 * math.pi * 24 * q * dur))
    th = 2 * math.pi * np.cumsum(f) / SR
    w = sum(a * np.sin((k + 1) * th) for k, a in enumerate(harm))
    e = np.sin(np.clip(q / .18, 0, 1) * math.pi / 2) * np.sin(np.clip((1 - q) / .3, 0, 1) * math.pi / 2)
    if trem:
        e = e * (1 - trem * (.5 + .5 * np.sin(2 * math.pi * 38 * q * dur)))
    return (w * e).astype(np.float32)


def bemtevi(k=1.0):
    a = assobio([(0, 2350 * k), (.5, 3150 * k), (1, 3000 * k)], .15, (1, .45, .22, .1))
    b = assobio([(0, 2900 * k), (1, 3350 * k)], .10, (1, .45, .22, .1)) * .8
    c = assobio([(0, 3100 * k), (.22, 3950 * k), (1, 2500 * k)], .36, (1, .5, .28, .12))
    z = lambda s: np.zeros(int(s * SR), np.float32)
    return np.concatenate([a, z(.05), b, z(.035), c])


def sabia():
    """frase aflautada, no jeito do sabiá-laranjeira."""
    esc = np.array([1650, 1850, 2050, 2200, 2470, 2750])
    L = []
    for _ in range(rng.integers(3, 6)):
        a, b = rng.choice(esc, 2)
        d = rng.uniform(.13, .30)
        L += [assobio([(0, a), (.4, b), (1, b * rng.uniform(.93, 1.05))], d, (1, .07, .02), vib=.006), np.zeros(int(rng.uniform(.04, .13) * SR), np.float32)]
    return np.concatenate(L)


def pardal():
    a = rng.uniform(4200, 5600)
    return assobio([(0, a), (.4, a * 1.14), (1, a * .72)], rng.uniform(.05, .10), (1, .2))


def cor_ruido(n, exp=1.0, canais=2):
    """ruído com espectro 1/f^exp."""
    F = np.fft.rfftfreq(n, 1 / SR)
    F[0] = F[1]
    x = np.fft.irfft((rng.normal(size=(canais, len(F))) + 1j * rng.normal(size=(canais, len(F)))) * F ** (-exp / 2), n)
    return (x / x.std(axis=1, keepdims=True)).T.astype(np.float32)


def rajada(n, passo_s=1.3, semente=0):
    """envelope lento e irregular de vento, 0..1."""
    r = np.random.default_rng(semente)
    k = int(n / SR / passo_s) + 4
    v = r.random(k) ** 1.4
    x = np.linspace(0, k - 1.01, n)
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return v[i] * (1 - f) + v[i + 1] * f


def martelo(metal=True):
    n = int(.35 * SR)
    t = np.arange(n) / SR
    fs = np.array([760, 1310, 2080, 3170, 4480]) * rng.uniform(.9, 1.15) if metal else np.array([170, 265, 410, 720]) * rng.uniform(.85, 1.2)
    w = sum(rng.uniform(.4, 1) * np.sin(2 * math.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * (22 if metal else 48) * (1 + i * .5)) for i, f in enumerate(fs))
    return ((w * .4 + passa(rng.normal(size=n), 900, 7000) * np.exp(-t * 260) * 1.2) * np.clip(t / .001, 0, 1)).astype(np.float32)


def serra(dur=1.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 118 * (np.clip(t / .25, 0, 1) ** .6) * (1 - .16 * np.clip((t - .35) / .3, 0, 1) + .10 * np.clip((t - dur + .35) / .3, 0, 1))
    th = 2 * math.pi * np.cumsum(f) / SR
    w = sum(np.sin(k * th) / k ** .7 for k in range(1, 30)) * .16 + passa(rng.normal(size=n), 2200, 7500) * (.35 + .5 * np.clip((t - .35) / .15, 0, 1) * np.clip((dur - .3 - t) / .1, 0, 1))
    return (w * np.clip(t / .12, 0, 1) * np.clip((dur - t) / .3, 0, 1)).astype(np.float32)


def obturador():
    n = int(.13 * SR)
    t = np.arange(n) / SR
    x = passa(rng.normal(size=n), 1400, 7500)
    e = np.exp(-np.abs(t - .006) * 420) + .8 * np.exp(-np.abs(t - .058) * 330) * (t > .05)
    return (x * e + .5 * np.sin(2 * math.pi * 180 * t) * np.exp(-t * 60)).astype(np.float32)


def chave():
    """disjuntor desligando: estalo duplo e baque."""
    n = int(.6 * SR)
    t = np.arange(n) / SR
    c = passa(rng.normal(size=n), 700, 6000)
    w = c * (np.exp(-t * 330) + .7 * np.exp(-np.clip(t - .034, 0, 9) * 240) * (t > .034)) * 1.3
    w += np.sin(2 * math.pi * 74 * t) * np.exp(-t * 15) * .9 + .3 * np.sin(2 * math.pi * 410 * t) * np.exp(-t * 34)
    return w.astype(np.float32)


# ------------------------------------------------------------------ mesa
class Mesa:
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.b = {}

    def bus(self, nome):
        if nome not in self.b:
            self.b[nome] = np.zeros((self.n, 2), np.float32)
        return self.b[nome]

    def poe(self, nome, w, t, g=1.0, pan=0.0):
        """pan -1..1 para fontes mono."""
        B = self.bus(nome)
        if w.ndim == 1:
            p = (pan + 1) * math.pi / 4
            w = np.stack([w * math.cos(p), w * math.sin(p)], 1)
        i = int(round(t * SR))
        a, b = max(0, i), min(self.n, i + len(w))
        if a < b:
            B[a:b] += w[a - i:b - i] * g


def sala(x, rt=3.4, rt_agudo=1.1, pre=.022, semente=4):
    """reverberação por convolução com uma sala sintética."""
    r = np.random.default_rng(semente)
    n = int(rt * 1.15 * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for lo, hi, q in ((None, 350, rt), (350, 1400, rt * .85), (1400, 4500, (rt + rt_agudo) / 2.4), (4500, 14000, rt_agudo * .7)):
        ir += passa(r.normal(size=(n, 2)), lo, hi) * np.exp(-6.9 * t / q)[:, None]
    ir *= (np.clip(t / .03, 0, 1) ** .5)[:, None]
    for _ in range(14):                                          # primeiras reflexões
        i = int(r.uniform(.006, .075) * SR)
        ir[i, r.integers(0, 2)] += r.choice([-1, 1]) * r.uniform(3, 9) * math.exp(-i / SR * 20)
    ir /= np.sqrt((ir ** 2).sum(0)).mean()
    y = np.stack([signal.oaconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
    return np.roll(y, int(pre * SR), 0).astype(np.float32)


# ------------------------------------------------------------------ partitura (em batidas)
ACORDES = [  # início, duração, baixo, notas, volume, brilho
    (0, 8, 38, (57, 62, 64, 65), .34, .15), (8, 8, 34, (53, 57, 62, 65), .46, .35),
    (16, 4, 38, (57, 62, 65, 69), .52, .45), (20, 4, 34, (53, 58, 62, 65), .56, .50), (24, 4, 41, (57, 60, 65, 69), .62, .6), (28, 2, 36, (55, 60, 64, 67), .66, .7),
    (30, 4, 34, (53, 57, 62, 65), .60, .5), (34, 4, 33, (53, 57, 60, 65), .56, .5), (38, 2, 36, (55, 60, 65, 67), .54, .5),
    (40, 4, 38, (57, 62, 65), .48, .4), (44, 4, 41, (57, 60, 65), .52, .5), (48, 2, 36, (55, 60, 64, 67), .56, .6),
    (50, 4, 43, (58, 62, 65, 69), .54, .75), (54, 2, 36, (55, 58, 60, 65), .54, .7),
    (56, 4, 41, (57, 60, 65, 67), .56, .5), (60, 4, 34, (57, 62, 65), .54, .45),
    (64, 4, 38, (57, 62, 65), .46, .35), (68, 4, 34, (53, 58, 62, 65), .52, .45), (72, 4, 41, (57, 60, 65, 69), .60, .6), (76, 4, 36, (55, 60, 64, 67, 72), .68, .8), (80, 2, 36, (55, 60, 65, 67, 72), .78, 1.0),
    (82, 4, 29, (57, 60, 65, 69, 72, 77), .92, 1.15), (86, 4, 28, (55, 60, 64, 67, 72, 76), .84, 1.0), (90, 2, 38, (57, 60, 65, 69), .74, .8),
    (92, 5, 34, (53, 57, 60, 62, 65), .66, .8), (97, 3, 33, (57, 60, 65), .58, .55), (100, 4, 31, (58, 62, 65), .50, .3),
    (104, 4, 38, (57, 60, 65, 69), .50, .5), (108, 4, 34, (53, 58, 62), .48, .45),
    (112, 4, 31, (55, 58, 62, 65), .52, .5), (116, 3, 41, (57, 62, 65), .46, .35), (119, 3, 33, (52, 57, 62), .36, .2),
    (122, 10, 26, (50, 57), .26, .05), (132, 8, 26, (53, 57, 64), .24, .05),
    (140, 4, 34, (53, 57, 60, 62), .38, .3), (144, 4, 36, (57, 60, 65), .46, .45), (148, 4, 36, (55, 60, 64, 69), .54, .6), (152, 4, 38, (57, 64, 65, 69), .58, .6),
    (156, 2, 38, (57, 62, 65, 69), .60, .6), (158, 2, 34, (58, 62, 65, 70), .66, .7), (160, 2, 41, (57, 60, 65, 72), .72, .8), (162, 2, 40, (60, 64, 67, 72, 76), .80, 1.0), (164, 2, 31, (58, 62, 65, 70), .68, .7), (166, 2, 36, (55, 58, 60, 65), .50, .35),
    (168, 8, 29, (57, 60, 65, 67, 72), .62, .6),
]
PIANO = [  # batida, nota, força
    (2, 81, .34), (4, 76, .30), (6.5, 77, .32), (8, 58, .30), (8, 74, .36), (10.5, 72, .32), (12, 69, .34), (14, 72, .30), (15, 74, .32),
    (30, 77, .46), (31.5, 76, .40), (32, 74, .44), (34, 72, .44), (35.5, 69, .36), (36, 67, .40), (38, 65, .38), (39, 67, .38),
    (50, 74, .44), (51, 77, .46), (52, 81, .50), (53.5, 79, .42), (54, 77, .44), (55, 72, .40),
    (56, 69, .42), (57.5, 72, .40), (58, 77, .46), (60, 76, .42), (61, 74, .42), (62.5, 69, .36),
    (82, 81, .72), (82, 69, .60), (83.5, 79, .56), (84, 77, .64), (84, 65, .5), (86, 79, .66), (86, 67, .52), (87.5, 76, .54), (88, 72, .60), (90, 77, .58), (91, 81, .62),
    (92, 82, .56), (92, 74, .46), (94, 81, .46), (95, 77, .44), (97, 76, .40), (98.5, 72, .36), (100, 74, .36), (102, 70, .32),
    (104, 69, .42), (105.5, 72, .38), (106, 77, .44), (108, 74, .42), (110, 70, .36), (111, 69, .34),
    (112, 74, .44), (113.5, 72, .38), (114, 70, .42), (116, 69, .42), (118, 65, .34), (119, 64, .36), (121, 57, .28),
    (124, 50, .30), (127.5, 63, .20), (130, 57, .22), (133, 69, .26), (136.5, 76, .24), (138, 65, .22),
    (142, 69, .30), (143, 74, .32), (145, 72, .34), (146.5, 77, .38), (149, 76, .40), (150.5, 79, .42), (152, 77, .46), (154, 76, .40), (155, 74, .38),
    (156, 74, .58), (156, 62, .5), (158, 77, .60), (158, 65, .5), (160, 81, .64), (160, 69, .52), (162, 79, .68), (162, 67, .56), (164, 82, .60), (164, 70, .5), (166, 77, .44),
    (168, 81, .52), (168, 65, .44), (169, 72, .34), (170.5, 79, .34), (172, 77, .36), (174, 84, .22),
]
# trechos com pulso: início, fim, subdivisões por batida, volume inicial, final
PULSO = [(17, 22, 2, .10, .22), (22, 30, 4, .20, .42), (40, 50, 4, .22, .40), (56, 64, 2, .20, .24), (64, 82, 4, .22, .62), (82, 92, 2, .40, .30), (97, 104, 4, .26, .14), (104, 112, 2, .24, .22), (112, 119, 2, .20, .16),
         (124, 131, 2, .10, .05), (144, 156, 2, .10, .26), (156, 166, 4, .34, .52)]


def acorde_em(b):
    return next((a for a in reversed(ACORDES) if a[0] <= b + 1e-6), ACORDES[0])


def musica(M):
    for b, d, bx, notas, g, br in ACORDES:
        at = .10 if b in (82, 156, 158, 160, 162, 164) else .5 if d <= 4 else 1.8
        for m in notas:
            M.poe('cordas', cordas(m, S(d), br, at, 1.1 if b < 166 else 3.5), S(b), g * .20)
        M.poe('grave', grave(bx, S(d) - .1, .10 if b >= 156 else .3, .8 if b < 168 else 3), S(b), g * .30)
        if bx > 33 and g > .5:
            M.poe('grave', grave(bx - 12, S(d) - .1, .2, .8), S(b), g * .16)
    for b, m, v in PIANO:
        jog = float(rng.normal(0, .006))
        M.poe('piano', piano(m, v, 5.5 if b < 166 else 7), S(b) + max(jog, -S(b)), .85)
    dese = (0, 2, 1, 2, 3, 2, 1, 2)
    for a, z, sub, g0, g1 in PULSO:
        for k in range(int((z - a) * sub)):
            b = a + k / sub
            ac = acorde_em(b)
            nt = sorted(ac[3])[:4]
            j = dese[int(round(b * sub)) % 8] % len(nt)
            forte = 1.0 if k % sub == 0 else .62 if k % 2 == 0 else .46
            m = nt[j] + (12 if sub == 4 and int(round(b * 4)) % 8 == 4 else 0)
            M.poe('pulso', pulso(m, round(.35 + .4 * forte, 2), 1.0), S(b) + rng.normal(0, .002), (g0 + (g1 - g0) * k / ((z - a) * sub)) * (.6 + .4 * forte), pan=(-1) ** k * .28)
    # coração do timelapse
    for a, z, g0, g1, sub in ((20, 30, .16, .46, 1), (40, 50, .26, .44, 1), (64, 82, .30, .62, 1), (82, 92, .40, .34, 1), (104, 112, .24, .20, 1), (112, 116, .20, .12, 1), (156, 166, .50, .62, 1)):
        for k in range(int((z - a) * sub)):
            M.poe('bumbo', bumbo(), S(a + k / sub), g0 + (g1 - g0) * k / ((z - a) * sub))
    for a, z, g0, g1 in ((68, 82, .05, .20), (156, 166, .14, .20)):
        for k in range(int((z - a) * 2)):
            if k % 2:
                M.poe('bumbo', bumbo(170, 88, .30, .5), S(a + k / 2), g0 + (g1 - g0) * k / ((z - a) * 2), pan=.2 if k % 4 == 1 else -.2)
    for b, g in ((16, .22), (30, .34), (50, .26), (82, .95), (104, .30), (140, .30), (156, .50), (158, .50), (160, .52), (162, .62), (164, .5), (166, .34), (168, .55)):
        M.poe('impacto', impacto(), S(b), g * .62)
    for b, d, g in ((30, 3, .10), (50, 2, .06), (82, 5, .30), (104, 2, .07), (156, 5, .22), (168, 2, .08)):
        M.poe('impacto', subida(S(d)), S(b - d), g)


# ------------------------------------------------------------------ ambiente
def liga(n_total, *trechos, rampa=.35):
    """envelope 0..1 em amostras: trechos = (batida0, batida1, ganho)."""
    e = np.zeros(n_total, np.float32)
    t = np.arange(n_total) / SR
    for a, b, g in trechos:
        e = np.maximum(e, g * np.clip((t - S(a) + rampa / 2) / rampa, 0, 1) * np.clip((S(b) - t + rampa / 2) / rampa, 0, 1))
    return e


def ambiente(M):
    n = M.n
    t = np.arange(n) / SR
    # elevação do sol quadro a quadro
    el, tom = [], []
    for nome, C in R.FILME:
        for i in range(C.n):
            el.append(C.sol(i)[1])
            tom.append(nome)
    el = np.array(el)
    tq = np.arange(len(el)) / FPS
    E = np.interp(t, tq, el)
    lenta = lambda x, s: signal.filtfilt(*signal.butter(1, 1 / s, fs=SR), x) if False else x
    noite = lenta(np.clip((-E - 3) / 6, 0, 1), .2)
    manha = np.clip(1 - np.abs(E - 5) / 14, 0, 1)
    dia = np.clip((E + 1) / 8, 0, 1)
    # vento
    base = cor_ruido(n, 1.0)
    grav, med, agu = passa(base, 55, 240), passa(base, 280, 900), passa(base, 1100, 4200)
    r1, r2 = rajada(n, 1.7, 1), rajada(n, .9, 2)
    g = liga(n, (0, 16, .55), (16, 30, .25), (30, 40, .42), (40, 50, .2), (50, 56, .22), (56, 64, .25), (82, 92, .18), (92, 104, .22), (104, 112, .26), (112, 122, .34), (122, 132, .75), (132, 140, .95), (140, 156, .85), (156, 168, .2), (168, 177, .55), rampa=1.0)
    v = (.5 + .5 * r1)[:, None]
    M.bus('vento')[:] += ((grav * .55 * v + med * (.42 * v ** 2) + agu * (.20 * (v * (.4 + .6 * r2[:, None])) ** 2)) * g[:, None] * .22).astype(np.float32)
    # assobio do vento na treliça da torre (2026)
    a = liga(n, (122, 156, .8), (166, 176, .5), rampa=2.0)
    for f0, gg, sm in ((311, 1.0, 5), (466, .7, 6), (627, .45, 7)):
        rj = rajada(n, 1.4, sm)
        f = f0 * (1 + .035 * (rajada(n, 2.1, sm + 9) - .5))
        w = np.sin(2 * math.pi * np.cumsum(f) / SR) * rj ** 3 * a * gg * .010
        M.poe('eolico', w.astype(np.float32), 0, 1.0, pan=(sm - 6) * .6)
    # grilos: indivíduos com canto próprio
    gn = noite * liga(n, (0, 16, .9), (16, 30, .8), (30, 40, 1), (40, 50, .5), (56, 64, .75), (64, 82, .25), (82, 92, .7), (92, 104, .3), (112, 122, .8), (122, 132, .5), (140, 156, .9), (156, 168, .45), (168, 177, .9))
    for k in range(7):
        fc = rng.uniform(3900, 5100)
        per = rng.uniform(.42, .78)
        fase = rng.uniform(0, per)
        q = (t + fase + .02 * np.sin(t * .7 + k)) % per
        pul = (q < .115) * np.sin(np.clip((q % .023) / .015, 0, 1) * math.pi) ** 2
        w = np.sin(2 * math.pi * fc * t * (1 + 0)) * pul
        M.poe('bichos', (w * gn).astype(np.float32), 0, .030 * rng.uniform(.4, 1.1), pan=rng.uniform(-.9, .9))
    w = np.sin(2 * math.pi * 3080 * t) * (.5 + .5 * np.sin(2 * math.pi * 41 * t)) ** 2
    M.poe('bichos', (w * gn * (.6 + .4 * rajada(n, 3, 8))).astype(np.float32), 0, .012, pan=.4)
    # pássaros: só quando há luz, mais no começo da manhã
    ev = np.random.default_rng(12)
    trechos = [(6.5, 16, 1.0, 4.2), (16.5, 29, .5, 3.0), (30, 36, .35, 1.2), (41, 50, .4, 2.0), (50, 56, .9, 2.6), (82, 87, .6, 2.2), (92, 98, .9, 2.4), (98, 104, .4, 1.5), (104, 112, .7, 2.2), (112, 116, .35, 1.0), (133, 140, .4, 1.1)]
    for a, b, g, dens in trechos:
        for _ in range(int(S(b - a) * dens * .62)):
            q = S(ev.uniform(a, b))
            luz = float(np.interp(q, tq, el))
            if luz < -5 or ev.random() > np.clip((luz + 6) / 8, .1, 1):
                continue
            u = ev.random()
            pan, longe = ev.uniform(-.85, .85), ev.uniform(.35, 1.0)
            if u < .16:
                M.poe('passaros', bemtevi(ev.uniform(.95, 1.05)), q, .085 * g * longe, pan)
            elif u < .55:
                M.poe('passaros', sabia(), q, .060 * g * longe, pan)
            else:
                for k in range(int(ev.integers(1, 5))):
                    M.poe('passaros', pardal(), q + k * ev.uniform(.10, .19), .026 * g * longe, pan)
    # bairro e trânsito
    hum = passa(cor_ruido(n, 1.7), 45, 420)
    g = liga(n, (30, 40, .25), (40, 50, .4), (50, 56, .45), (56, 64, .6), (64, 82, .5), (82, 92, .55), (104, 112, .6), (112, 122, .75), (156, 168, .4), rampa=1.0)
    M.bus('cidade')[:] += (hum * g[:, None] * .050).astype(np.float32)
    for a, b, k, g in ((36, 40, 1, .4), (57, 64, 4, .8), (64, 82, 4, .5), (84, 92, 4, .8), (104, 112, 3, .7), (112, 121, 6, 1.0), (141, 150, 2, .4)):
        for _ in range(k):
            d = ev.uniform(1.8, 3.2)
            m = int(d * SR)
            q = np.linspace(-1, 1, m)
            x = passa(ev.normal(size=m), 120, 1500) + .7 * passa(ev.normal(size=m), 60, 220)
            env = np.exp(-(q * 2.3) ** 2)
            s = 1 if ev.random() < .5 else -1
            p = (np.tanh(q * 2.2) * s + 1) * math.pi / 4
            M.poe('cidade', (np.stack([x * np.cos(p), x * np.sin(p)], 1) * env[:, None]).astype(np.float32), S(ev.uniform(a, b)) - d / 2, .055 * g)
    # sopro de luz a cada amanhecer
    for nome in ('02_cresce', '04_asfalto', '07_obra', '09_arcoiris', '12_abandono'):
        C, q0 = R.acha(nome)[1], R.inicio(nome)
        e = np.array([C.sol(i)[1] for i in range(C.n)])
        for i in np.where((e[1:] > 0) & (e[:-1] <= 0))[0]:
            tt = (q0 + i) / FPS
            m = int(.55 * SR)
            q = np.arange(m) / SR
            env = np.where(q < .16, (q / .16) ** 2, np.exp(-(q - .16) * 9))
            M.poe('sopro', (passa(rng.normal(size=(m, 2)), 700, 5200) * env[:, None]).astype(np.float32), tt - .16, .040)
            M.poe('foley', obturador(), tt, .050, pan=.15)
    # obturador nos cortes
    t0 = 0
    for nome, C in R.FILME[1:]:
        t0 = R.inicio(nome) / FPS
        M.poe('foley', obturador(), t0, .11)
    for k in range(6):
        M.poe('foley', obturador(), S(156 + 2 * k), .16)


def obra(M):
    """canteiro de 2003, no tempo da música."""
    a = 64
    padrao = [0, .5, .75, 1.5, 2, 2.75, 3, 3.5]
    for c in range(4):
        for p in padrao:
            b = a + 1 + c * 4 + p
            if b < 80 and rng.random() < .80:
                M.poe('obra', martelo(c in (0, 2, 3) and rng.random() < .65), S(b), rng.uniform(.06, .13) * (.7 if c == 3 else 1), pan=rng.choice([-.5, .15, .55]))
    for b, g, p in ((65.5, .9, -.4), (69, 1, .5), (72.5, .7, -.2), (75.5, .8, .4)):
        M.poe('obra', serra(rng.uniform(.9, 1.5)), S(b), .045 * g, pan=p)
    n = int(S(12) * SR)
    t = np.arange(n) / SR
    bet = passa(rng.normal(size=n), 70, 520) * (.55 + .45 * np.sin(2 * math.pi * 1.5 * t)) + .4 * passa(rng.normal(size=n), 1500, 4000) * (np.sin(2 * math.pi * 1.5 * t + 1) > .82)
    M.poe('obra', (bet * np.clip(t, 0, 1) * np.clip((S(12) - t) / 1.5, 0, 1)).astype(np.float32), S(65), .040, pan=-.6)
    for k in range(5):
        m = int(.30 * SR)
        q = np.arange(m) / SR
        w = passa(np.sign(np.sin(2 * math.pi * 1050 * q)), None, 1900) * np.clip(q / .01, 0, 1) * np.clip((.30 - q) / .02, 0, 1)
        M.poe('obra', w.astype(np.float32), S(66 + k), .010, pan=.7)
    # rolo de tinta: chiado curto
    for b in (76, 76.75, 77.5, 78.25):
        m = int(.42 * SR)
        q = np.linspace(0, 1, m)
        M.poe('obra', (passa(rng.normal(size=m), 1800, 5200) * np.sin(q * math.pi) ** 1.5).astype(np.float32), S(b), .035, pan=-.3 + .2 * (b - 76))
    # letras encaixando
    for k in range(9):
        M.poe('obra', martelo(True), S(77.6 + k * .36), .055 + .004 * k, pan=-.4 + .1 * k)


def apagoes(M):
    """2019: zumbido das luzes some a cada chave."""
    q0 = R.inicio('11_despedida') / FPS
    ap = [q0 + i / FPS for i in R.Despedida.apagoes]
    t = np.arange(M.n) / SR
    ini = q0 + 86 / FPS
    for k, (tt, f) in enumerate(zip(ap, (120, 180, 240))):
        w = sum(np.sin(2 * math.pi * f * h * t + h) / h ** 1.2 for h in (1, 2, 3, 5)) * np.clip((t - ini) / 1.0, 0, 1) * np.clip((tt - t) / .02 + .5, 0, 1)
        M.poe('foley', w.astype(np.float32), 0, .010, pan=(-.4, .3, 0)[k])
        M.poe('foley', chave(), tt - .004, .34 - .02 * k, pan=(-.35, .25, 0)[k])


def torre_viva(M):
    """2026: relé da baliza e telemetria do satélite."""
    for b in range(140, 176, 2):
        if 156 <= b < 166:
            continue
        g = np.clip((b - 138) / 10, .25, 1) * (.6 if b >= 166 else 1)
        m = int(2.4 * SR)
        q = np.arange(m) / SR
        w = (np.sin(2 * math.pi * hz(86) * q) + .4 * np.sin(2 * math.pi * hz(93) * q) + .2 * np.sin(2 * math.pi * hz(98.02) * q)) * np.exp(-q * 3.2) * np.clip(q / .004, 0, 1)
        M.poe('sino', w.astype(np.float32), S(b), .050 * g, pan=.1)
        M.poe('foley', chave()[: int(.05 * SR)], S(b), .05 * g)
    for b, seq in ((148.5, (88, 91, 88, 95, 91)), (151.5, (93, 88, 95, 95)), (154.25, (88, 95, 91, 88, 93, 95)), (170, (88, 91, 95)), (173, (95, 91, 88))):
        for k, m_ in enumerate(seq):
            m = int(.075 * SR)
            q = np.arange(m) / SR
            w = np.sin(2 * math.pi * hz(m_) * q) * np.sin(np.clip(q / .075, 0, 1) * math.pi) ** .6
            M.poe('sino', w.astype(np.float32), S(b) + k * BAT / 6, .030, pan=-.6 + .22 * k)


def master(M):
    dur = M.n / SR
    G = dict(cordas=1.7, grave=.48, piano=.88, pulso=1.7, bumbo=.90, impacto=.95, vento=2.0, eolico=3.0, bichos=3.0, passaros=1.3, cidade=3.0, sopro=2.2, foley=1.7, obra=3.2, sino=2.2)
    envio = dict(cordas=.34, piano=.42, pulso=.22, impacto=.22, bumbo=.05, passaros=.55, bichos=.16, obra=.24, foley=.22, sino=.85, eolico=.5, vento=.05, cidade=.12, sopro=.2, grave=.03)
    seco, molhado = np.zeros((M.n, 2), np.float32), np.zeros((M.n, 2), np.float32)
    M.b['passaros'] = passa(M.bus('passaros'), None, 5200).astype(np.float32)         # distância come os agudos
    for k, b in M.b.items():
        rms = float(np.sqrt((b ** 2).mean()))
        print(f'  {k:9s} rms {20 * math.log10(rms + 1e-9):6.1f} dB  pico {np.abs(b).max():.3f}')
        seco += b * G[k]
        molhado += b * G[k] * envio[k]
    x = seco + sala(molhado) * .95
    # as chaves de 2019 abrem espaço: a música recua a cada apagão
    x = passa(x, 26, None)
    t = np.arange(M.n) / SR
    # compressão suave
    e = np.sqrt(signal.sosfilt(signal.butter(1, 3.5, fs=SR, output='sos'), (x ** 2).mean(1)).clip(1e-12))
    al = .16
    g = np.where(e > al, (al / np.maximum(e, 1e-9)) ** .38, 1.0)
    x = x * g[:, None]
    x *= .95 / np.quantile(np.abs(x[::7]), .9992)
    x = np.tanh(x * 1.02) * .97                                # teto suave, nunca passa de 0,97
    fim = np.clip((dur - t) / 2.2, 0, 1) ** 1.2
    return (x * fim[:, None] * np.clip(t / .4, 0, 1)[:, None]).astype(np.float32)


PARTES = dict(musica=musica, ambiente=ambiente, obra=obra, apagoes=apagoes, torre_viva=torre_viva)

if __name__ == '__main__':
    import json
    import subprocess
    import time
    import soundfile as sf
    pist = os.path.join(R.M.BUILD, 'pistas')
    os.makedirs(pist, exist_ok=True)
    dur = sum(c.n for _, c in R.FILME) / FPS
    if len(sys.argv) > 2 and sys.argv[1] == 'parte':           # sintetiza uma parte e guarda as pistas
        rng = np.random.default_rng(2003 + len(sys.argv[2]))
        M = Mesa(dur)
        PARTES[sys.argv[2]](M)
        for k, b in M.b.items():
            np.save(os.path.join(pist, f'{sys.argv[2]}__{k}.npy'), b.astype(np.float16))
        sys.exit()
    t0 = time.time()
    novas = [q for q in PARTES if q in sys.argv or not any(f.startswith(q + '__') for f in os.listdir(pist))]
    for q in [subprocess.Popen([sys.executable, '-m', 'filme.trilha', 'parte', q]) for q in novas]:
        q.wait()
    M = Mesa(dur)
    for f in sorted(os.listdir(pist)):
        b = M.bus(f[:-4].split('__')[1])
        x = np.load(os.path.join(pist, f)).astype(np.float32)[:M.n]
        b[:len(x)] += x
    x = master(M)
    sai = os.path.join(R.M.BUILD, 'trilha.wav')
    sf.write(sai, x, SR, subtype='PCM_24')
    print('TRILHA', sai, f'{len(x) / SR:.2f}s', 'pico', round(float(np.abs(x).max()), 3), round(time.time() - t0, 1), 's')
