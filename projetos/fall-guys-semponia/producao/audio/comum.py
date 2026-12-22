"""Ferramentas de áudio usadas pelos outros scripts: filtros, envelopes, reverb, saturação e mistura (48 kHz, estéreo)."""
import json
import pathlib

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
BUILD = RAIZ / "build"
SR = 48000


def tempo():
    return json.loads((BUILD / "tempo.json").read_text(encoding="utf-8"))


def tt(d):
    return np.arange(max(1, int(round(d * SR)))) / SR


def semente(nome):
    """gerador fixo por nome: o mesmo efeito sai igual toda vez"""
    return np.random.default_rng(sum(ord(c) * (i * 131 + 7) for i, c in enumerate(nome)) % (2**32))


def filt(x, tipo, f, ordem=2, dupla=False):
    nyq = SR / 2
    w = [min(0.98, max(1e-4, q / nyq)) for q in f] if isinstance(f, (list, tuple)) else min(0.98, max(1e-4, f / nyq))
    s = butter(ordem, w, btype=tipo, output="sos")
    return (sosfiltfilt if dupla else sosfilt)(s, x, axis=0)


def sino(x, f, ganho_db, q=1.0):
    """equalizador em sino (biquad)"""
    a = 10 ** (ganho_db / 40)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * a, -2 * np.cos(w), 1 - al * a])
    d = np.array([1 + al / a, -2 * np.cos(w), 1 - al / a])
    return sosfilt(np.concatenate([b, d])[None, :] / d[0], x, axis=0)


def prateleira(x, f, ganho_db, alta=False):
    """prateleira de graves ou de agudos"""
    a = 10 ** (ganho_db / 40)
    w = 2 * np.pi * f / SR
    c, al = np.cos(w), np.sin(w) / np.sqrt(2)
    k = 2 * np.sqrt(a) * al
    s = -1 if alta else 1
    b = np.array([a * ((a + 1) - s * (a - 1) * c + k), s * 2 * a * ((a - 1) - s * (a + 1) * c), a * ((a + 1) - s * (a - 1) * c - k)])
    d = np.array([(a + 1) + s * (a - 1) * c + k, -s * 2 * ((a - 1) + s * (a + 1) * c), (a + 1) + s * (a - 1) * c - k])
    return sosfilt(np.concatenate([b, d])[None, :] / d[0], x, axis=0)


def varre(x, f0, f1, tipo="lowpass", q=0.8, blocos=256, curva=None):
    """filtro (SVF) com corte variando no tempo. f0/f1 em Hz ou um vetor de cortes"""
    n = len(x)
    if curva is None:
        curva = f0 * (f1 / f0) ** np.linspace(0, 1, n)
    m = x.ndim == 1
    y = np.zeros((n, 1 if m else x.shape[1]))
    z = x[:, None] if m else x
    ic1 = np.zeros(z.shape[1])
    ic2 = np.zeros(z.shape[1])
    k = 1 / q
    fc = np.clip(np.asarray(curva), 20, SR * 0.45)
    g_all = np.tan(np.pi * fc / SR)
    for c in range(z.shape[1]):
        a1s, a2s = ic1[c], ic2[c]
        v = z[:, c]
        out = np.empty(n)
        for i in range(n):
            g = g_all[i]
            a1 = 1 / (1 + g * (g + k))
            v3 = v[i] - a2s
            v1 = a1 * a1s + g * a1 * v3
            v2 = a2s + g * a1 * a1s + g * g * a1 * v3
            a1s, a2s = 2 * v1 - a1s, 2 * v2 - a2s
            out[i] = v2 if tipo == "lowpass" else (v[i] - k * v1 - v2 if tipo == "highpass" else v1)
        y[:, c] = out
    return y[:, 0] if m else y


try:  # versão rápida, se o numba estiver instalado
    from numba import njit

    @njit(cache=True)
    def _svf(v, g_all, k, modo):
        a1s = 0.0
        a2s = 0.0
        out = np.empty(len(v))
        for i in range(len(v)):
            g = g_all[i]
            a1 = 1 / (1 + g * (g + k))
            v3 = v[i] - a2s
            v1 = a1 * a1s + g * a1 * v3
            v2 = a2s + g * a1 * a1s + g * g * a1 * v3
            a1s = 2 * v1 - a1s
            a2s = 2 * v2 - a2s
            out[i] = v2 if modo == 0 else (v[i] - k * v1 - v2 if modo == 1 else v1)
        return out

    def varre(x, f0, f1, tipo="lowpass", q=0.8, blocos=256, curva=None):  # noqa: F811
        n = len(x)
        if curva is None:
            curva = f0 * (f1 / f0) ** np.linspace(0, 1, n)
        g = np.tan(np.pi * np.clip(np.asarray(curva, float), 20, SR * 0.45) / SR)
        modo = {"lowpass": 0, "highpass": 1, "bandpass": 2}[tipo]
        if x.ndim == 1:
            return _svf(x.astype(float), g, 1 / q, modo)
        return np.stack([_svf(x[:, c].astype(float), g, 1 / q, modo) for c in range(x.shape[1])], 1)
except ImportError:
    pass


def est(x):
    return np.repeat(x[:, None], 2, 1) if x.ndim == 1 else x


def pan(x, p=0.0):
    e, d = np.cos((p + 1) * np.pi / 4) * np.sqrt(2), np.sin((p + 1) * np.pi / 4) * np.sqrt(2)
    return est(x) * np.array([e, d])


def poe(buf, x, t, g=1.0, p=0.0):
    """soma x (mono ou estéreo) em buf no instante t"""
    i = int(round(t * SR))
    x = pan(x, p) if (x.ndim == 1 or p) else x
    a, b = max(0, i), min(len(buf), i + len(x))
    if b > a:
        buf[a:b] += x[a - i:b - i] * g


def ad(t, a=0.004, d=0.3):
    return np.minimum(1, t / max(a, 1e-5)) * np.exp(-np.maximum(0, t - a) / d)


def rampa(x, ini=0.004, fim=0.02):
    n = len(x)
    e = np.ones(n)
    a, b = min(n, int(ini * SR)), min(n, int(fim * SR))
    if a:
        e[:a] *= np.linspace(0, 1, a)
    if b:
        e[-b:] *= np.linspace(1, 0, b)
    return x * (e if x.ndim == 1 else e[:, None])


def norm(x, pico=0.9):
    m = np.max(np.abs(x))
    return x * (pico / m) if m > 0 else x


def satura(x, k=2.0):
    return np.tanh(x * k) / np.tanh(k)


_irs = {}


def ir(dur=1.8, brilho=6000, pre=0.012, sem=1):
    """resposta de sala sintética (estéreo)"""
    chave = (dur, brilho, pre, sem)
    if chave not in _irs:
        r = np.random.default_rng(sem)
        n = int(dur * SR)
        t = np.arange(n) / SR
        x = r.standard_normal((n, 2)) * np.exp(-t * 6.9 / dur)[:, None]
        grave = filt(x, "lowpass", 900) * 1.3
        agudo = filt(x, "bandpass", [900, brilho]) * np.exp(-t * 5 / dur)[:, None]
        x = grave * 0.7 + agudo
        x = filt(x, "highpass", 160)
        x[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))[:, None]
        for k in range(7):  # primeiras reflexões
            i = int((0.007 + 0.009 * k + 0.004 * r.random()) * SR)
            x[i, r.integers(0, 2)] += 3.5 * (0.8**k)
        x /= np.sqrt(np.sum(x**2) / 2)
        _irs[chave] = np.concatenate([np.zeros((int(pre * SR), 2)), x])
    return _irs[chave]


def reverb(x, mix=0.25, dur=1.8, brilho=6000, pre=0.012, sem=1, cauda=True):
    x = est(x)
    h = ir(dur, brilho, pre, sem)
    y = np.stack([fftconvolve(x[:, c], h[:, c]) for c in (0, 1)], 1)
    if not cauda:
        y = y[: len(x)]
    s = np.zeros_like(y)
    s[: len(x)] = x
    return s * (1 - mix * 0.4) + y * mix


def eco(x, dt=0.2, vezes=4, queda=0.5, ping=True, brilho=3500):
    x = est(x)
    n = int(dt * SR)
    y = np.zeros((len(x) + n * vezes, 2))
    y[: len(x)] += x
    z = x
    for k in range(1, vezes + 1):
        z = filt(z, "lowpass", brilho) * queda
        q = pan(z.mean(1), 0.6 * (1 if k % 2 else -1)) if ping else z
        y[n * k: n * k + len(x)] += q
    return y


def comprime(x, lim_db=-18, taxa=3.0, ataque=0.005, solta=0.12, ganho_db=0.0):
    """compressor simples com detector por envelope"""
    m = np.max(np.abs(est(x)), 1)
    passo = 64
    k = int(np.ceil(len(m) / passo))
    p = np.array([m[i * passo:(i + 1) * passo].max() if i * passo < len(m) else 0 for i in range(k)])
    a, s = np.exp(-passo / (ataque * SR)), np.exp(-passo / (solta * SR))
    e = np.empty(k)
    v = 0.0
    for i in range(k):
        v = a * v + (1 - a) * p[i] if p[i] > v else s * v + (1 - s) * p[i]
        e[i] = v
    db = 20 * np.log10(np.maximum(e, 1e-6))
    red = np.minimum(0, (lim_db - db) * (1 - 1 / taxa))
    g = np.interp(np.arange(len(m)), np.arange(k) * passo, 10 ** ((red + ganho_db) / 20))
    return x * (g if x.ndim == 1 else g[:, None])


def le(p):
    x, sr = sf.read(str(p), always_2d=False)
    if sr != SR:
        from scipy.signal import resample_poly
        from math import gcd
        d = gcd(SR, sr)
        x = resample_poly(x, SR // d, sr // d, axis=0)
    return x


def grava(p, x):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(p), np.asarray(x, dtype=np.float32), SR, subtype="FLOAT")
