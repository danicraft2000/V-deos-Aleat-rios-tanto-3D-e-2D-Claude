"""Efeitos sonoros do trailer, todos sintetizados (nenhum som baixado da internet).

Uso: python3 audio/efeitos.py            ->  build/efeitos.wav (a faixa inteira, no tempo do vídeo)
     python3 audio/efeitos.py --um latido ->  build/efeitos/latido.wav (para testar um som)
Cada função abaixo é um som; k = quantas vezes ele já tocou (serve para variar o tom).
Rode depois de vozes.py: três efeitos usam as vozes gravadas.
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.signal import lfilter

from comum import BUILD, SR, ad, eco, est, filt, grava, le, norm, pan, poe, rampa, reverb, satura, semente, sino, tempo, tt, varre

EF = {}
PI2 = 2 * np.pi


def ef(alvo, sala=0.0, tam=1.2):
    """alvo = força do som em dB (o pedaço mais alto); sala = quanto de eco de ambiente"""

    def dec(f):
        EF[f.__name__] = (f, alvo, sala, tam)
        return f

    return dec


# ------------------------------------------------------------------ peças de montar
def cv(t, *p, exp=True):
    x, y = [q[0] for q in p], [q[1] for q in p]
    return np.exp(np.interp(t, x, np.log(y))) if exp else np.interp(t, x, y)


def ru(r, d, c=2):
    return r.standard_normal((len(tt(d)), c)) if c > 1 else r.standard_normal(len(tt(d)))


def seno(f, fase=0.0):
    return np.sin(PI2 * np.cumsum(f) / SR + fase)


def serra(f, fase=0.0):
    ph = (np.cumsum(f) / SR + fase) % 1
    dt = np.clip(f / SR, 1e-6, 0.5)
    s = 2 * ph - 1
    a = ph < dt
    u = ph[a] / dt[a]
    s[a] -= u + u - u * u - 1
    a = ph > 1 - dt
    u = (ph[a] - 1) / dt[a]
    s[a] -= u * u + u + u + 1
    return s


def quad(f, larg=0.5):
    return (serra(f) - serra(f, larg)) * 0.7


def sopro(r, d, f0, fm, f1, pico=0.6, q=1.1, corpo=0.35, lado=0.0, forma=2.2):
    """whoosh: ruído que abre até o pico e fecha"""
    t = tt(d)
    u = t / d
    e = np.where(u < pico, (u / pico) ** forma, np.exp(-(u - pico) / (1 - pico + 1e-6) * 4.2) * np.minimum(1, (1 - u) / 0.12))
    c = cv(u, (0, f0), (pico, fm), (1, f1))
    n = ru(r, d)
    y = varre(n, 0, 0, "bandpass", q, curva=c) * 1.4 + filt(n, "lowpass", 380) * corpo * 1.6
    y = y * e[:, None]
    if lado:
        p = np.interp(u, [0, 1], [-lado, lado])
        y = y * np.stack([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)], 1) * 1.414
    return y


def baque(d=0.9, f=52, sobe=2.4, vel=36, dec=0.28, k=2.4):
    """grave da pancada"""
    t = tt(d)
    return np.tanh(np.sin(PI2 * np.cumsum(f * (1 + sobe * np.exp(-t * vel))) / SR) * np.exp(-t / dec) * k) * np.minimum(1, (d - t) / 0.03)


def estalo(r, d, lo, hi, dec, c=2):
    """ruído curto numa faixa"""
    return filt(ru(r, d, c), "bandpass", [lo, hi]) * (np.exp(-tt(d) / dec)[:, None] if c > 1 else np.exp(-tt(d) / dec))


def soma(*xs):
    n = max(len(x) for x in xs)
    y = np.zeros((n, 2))
    for x in xs:
        y[: len(x)] += est(x)
    return y


def em(d, *itens):
    """monta uma faixa curta: itens = (tempo, som, ganho, pan)"""
    y = np.zeros((len(tt(d)), 2))
    for i in itens:
        poe(y, i[1], i[0], i[2] if len(i) > 2 else 1.0, i[3] if len(i) > 3 else 0.0)
    return y


def metal(r, d, base, dec, n=9, esp=(1, 2.32, 3.86, 5.12, 6.7, 8.1, 9.4, 11.3, 13.2)):
    t = tt(d)
    y = np.zeros((len(t), 2))
    for i in range(n):
        f = base * esp[i % len(esp)] * r.uniform(0.985, 1.015)
        if f < SR * 0.45:
            y += pan(np.sin(PI2 * f * t + r.random() * 6) * np.exp(-t / (dec / (1 + 0.22 * i))) / (1 + 0.28 * i), r.uniform(-0.6, 0.6))
    return y * np.minimum(1, t / 0.0008)[:, None]


def sininho(m, d=0.7, dec=0.22, brilho=0.35):
    t = tt(d)
    f = 440 * 2 ** ((m - 69) / 12)
    return (np.sin(PI2 * f * t) + brilho * np.sin(PI2 * f * 2.756 * t) * np.exp(-t * 9) + 0.5 * brilho * np.sin(PI2 * f * 5.4 * t) * np.exp(-t * 22)) * ad(t, 0.0015, dec)


def cascata(r, notas, passo, d, dec=0.25, lado=0.7):
    return em(d, *[(i * passo, sininho(m, min(0.9, d - i * passo), dec), 0.7, r.uniform(-lado, lado)) for i, m in enumerate(notas) if i * passo < d - 0.05])


def mola(f, d=0.45, balanco=0.5, vel=17, dec=0.14):
    t = tt(d)
    fq = f * (1 + 0.55 * t / d) * (1 + balanco * np.sin(PI2 * vel * t) * np.exp(-t * 5))
    return (seno(fq) + 0.35 * seno(fq * 2.01) + 0.2 * seno(fq * 3.02)) * ad(t, 0.003, dec)


def bolhinha(f0, f1, d=0.09):
    t = tt(d)
    return seno(cv(t, (0, f0), (d, f1))) * np.sin(np.pi * np.minimum(1, t / d)) ** 0.6 * np.exp(-t / (d * 0.8))


FORM = {"a": (850, 1300, 2800), "e": (480, 2050, 2800), "i": (310, 2500, 3200), "o": (520, 900, 2600), "u": (340, 780, 2500)}


def voz(r, f, vogais, ar=0.08, esc=1.0, q=7):
    """vozinha por formantes. vogais = [(tempo, 'a'), ...]"""
    t = np.arange(len(f)) / SR
    src = serra(f) * 0.6 + r.standard_normal(len(f)) * ar
    y = np.zeros(len(f))
    for i, g in enumerate((1.0, 0.65, 0.28)):
        c = cv(t, *[(a, FORM[v][i] * esc) for a, v in vogais]) if len(vogais) > 1 else np.full(len(f), FORM[vogais[0][1]][i] * esc)
        y += varre(src, 0, 0, "bandpass", q * (0.8 + 0.3 * i), curva=c) * g
    return y


def pedrinhas(r, d, n, lo=300, hi=2500, quando=0.5):
    """cacos e pedrinhas caindo"""
    y = np.zeros((len(tt(d)), 2))
    for _ in range(n):
        a = r.beta(1.2, 3) * d * quando * 2
        f = np.exp(r.uniform(np.log(lo), np.log(hi)))
        dd = r.uniform(0.02, 0.07)
        t = tt(dd)
        poe(y, (np.sin(PI2 * f * t) * 0.6 + r.standard_normal(len(t)) * 0.5) * np.exp(-t / (dd * 0.25)), a, r.uniform(0.2, 1) * np.exp(-a * 1.6), r.uniform(-0.9, 0.9))
    return y


def vento(r, d, f=600, amp=0.5, vel=0.9, q=1.6, grave=0.5):
    t = tt(d)
    a, b = r.random(2) * 6
    c = f * np.exp(amp * (np.sin(PI2 * vel * t + a) + 0.5 * np.sin(PI2 * vel * 2.3 * t + b)))
    n = ru(r, d)
    return np.stack([varre(n[:, 0], 0, 0, "bandpass", q, curva=c), varre(n[:, 1], 0, 0, "bandpass", q, curva=c * 1.12)], 1) + filt(n, "lowpass", 300) * grave


def bits(x, passo=8, nv=6):
    """som de videogame quebrado: menos amostras e menos degraus"""
    y = np.repeat(x[::passo], passo, 0)[: len(x)]
    return np.round(y * nv) / nv


def fita_voz(nome):
    x = le(BUILD / "vozes" / f"{nome}.wav")
    return x if x.ndim == 1 else x.mean(1)


def acelera(x, taxa):
    i = np.arange(0, len(x) - 1, taxa)
    return np.interp(i, np.arange(len(x)), x)


# ------------------------------------------------------------------ São Paulo e a casa
@ef(-29)
def cidade(k, r):
    d = 5.6
    t = tt(d)
    y = filt(ru(r, d), "lowpass", 420, 2) * 2.2 * (0.8 + 0.2 * np.sin(PI2 * 0.23 * t))[:, None] + filt(ru(r, d), "bandpass", [600, 2600]) * 0.16
    for a, f, dd, p, g in ((0.5, 415, 0.16, -0.5, 0.3), (0.74, 415, 0.3, -0.5, 0.3), (2.35, 349, 0.45, 0.6, 0.22), (3.6, 466, 0.12, 0.3, 0.2), (3.8, 466, 0.2, 0.3, 0.2)):
        q = tt(dd)
        b = filt(quad(np.full(len(q), f), 0.4) + quad(np.full(len(q), f * 1.26), 0.4), "bandpass", [300, 1600]) * np.minimum(1, q / 0.02) * np.minimum(1, (dd - q) / 0.03)
        poe(y, reverb(b, 0.5, 2.2, 2500, 0.05), a, g, p)
    return rampa(y, 0.3, 0.7)


@ef(-24)
def subida_ar(k, r):
    return sopro(r, 3.6, 260, 700, 420, 0.55, 0.8, 0.6, 0.4, 1.2)


@ef(-26)
def heli(k, r):
    d = 3.8
    t = tt(d)
    ph = (t * 10.5) % 1
    pa = np.exp(-ph * 9) + 0.5 * np.exp(-((ph - 0.5) % 1) * 9)
    n = ru(r, d, 1)
    y = filt(n, "bandpass", [90, 520]) * pa * 1.8 + filt(n, "bandpass", [900, 2600]) * pa * 0.25 + serra(np.full(len(t), 84.0)) * 0.12
    e = np.sin(np.pi * np.minimum(1, t / d)) ** 0.8
    p = np.linspace(-0.5, 0.9, len(t))
    return np.stack([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)], 1) * (y * e)[:, None] * 1.4


@ef(-17)
def whoosh_longo(k, r):
    return sopro(r, 1.0, 180, (2300, 2000, 3200)[k % 3], 500, (0.65, 0.5, 0.3)[k % 3], 0.9, 0.8, 0.5, 2.0)


@ef(-27)
def pouso_ar(k, r):
    return sopro(r, 0.8, 1400, 900, 240, 0.08, 0.8, 0.5, -0.3, 1)


@ef(-31)
def grilos(k, r):
    d = 2.5
    y = filt(ru(r, d), "bandpass", [2500, 7500]) * 0.055
    for f, per, p, g, a in ((4110, 0.314, -0.6, 1, 0.05), (4400, 0.355, 0.6, 0.7, 0.2), (3820, 0.283, 0.1, 0.4, 0.12)):
        while a < d - 0.25:  # cada cri-cri são cinco pulsinhos
            for j in range(5):
                t = tt(0.013)
                poe(y, np.sin(PI2 * f * (1 - 1.5 * t) * t) * np.hanning(len(t)) ** 0.7, a + j * 0.045, g * (0.6 + 0.08 * j), p)
            a += per * r.uniform(0.95, 1.05)
    return rampa(y, 0.25, 0.4)


@ef(-28, 0.12, 0.6)
def tv_ao_longe(k, r):
    d = 2.6
    t = tt(d)
    f = 150 * np.exp(0.22 * np.interp(t, np.arange(0, d + 0.2, 0.13), r.standard_normal(int((d + 0.2) / 0.13) + 1)))
    vs = [(i * 0.13, "aeiou"[r.integers(0, 5)]) for i in range(21)]
    e = np.interp(t, np.arange(0, d + 0.2, 0.065), np.clip(r.uniform(-0.3, 1.2, int((d + 0.2) / 0.065) + 1), 0, 1))
    y = voz(r, f, vs, 0.1) * filt(e, "lowpass", 25)
    y = filt(y, "bandpass", [300, 1900], 2) + 0.05 * filt(ru(r, d, 1), "bandpass", [800, 2500])
    return rampa(est(y), 0.15, 0.12)


@ef(-21)
def croc(k, r):
    d = 0.3
    y = np.zeros(len(tt(d)))
    for i in range(16):
        a = r.uniform(0, 0.17)
        dd = r.uniform(0.004, 0.014)
        q = estalo(r, dd * 4, 1200, 7500, dd, 1)
        j = int(a * SR)
        y[j:j + len(q)] += q[: len(y) - j] * r.uniform(0.3, 1)
    return y + estalo(r, d, 350, 1100, 0.03, 1) * 0.6


@ef(-20, 0.35, 1.8)
def magia_curta(k, r):
    y = cascata(r, (88, 91, 95, 98, 100, 103), 0.045, 0.9, 0.22)
    return soma(y * 0.8, sopro(r, 0.5, 3000, 7500, 5000, 0.5, 2.0, 0) * 0.35)


# ------------------------------------------------------------------ plantão e apagão
@ef(-15, 0.2, 1.4)
def vinheta_plantao(k, r):
    y = sopro(r, 0.62, 300, 5200, 900, 0.72, 1.0, 0.6, 0.7, 2.4)
    t = tt(0.45)
    return soma(y, serra(cv(t, (0, 110), (0.45, 880))) * (t / 0.45) ** 2 * 0.12)


@ef(-15, 0.3, 1.2)
def impacto_leve(k, r):
    return soma(baque(0.7, 62, 1.6, 34, 0.18) * 0.8, estalo(r, 0.4, 180, 1500, 0.05), estalo(r, 0.2, 2000, 7000, 0.02) * 0.4)


@ef(-28)
def dados(k, r):
    return em(1.0, *[(i * 0.052, seno(np.full(int(0.034 * SR), r.choice([1319, 1568, 1760, 1976, 2349, 2637]))) * np.hanning(int(0.034 * SR)), r.uniform(0.4, 1), r.uniform(-0.5, 0.5)) for i in range(18)])


def _glitch(r, d, forte=False):
    y = np.zeros((len(tt(d)), 2))
    a = 0.0
    while a < d - 0.02:
        dd = r.choice([0.018, 0.028, 0.045, 0.07])
        t = tt(dd)
        m = r.integers(0, 5)
        if m == 0:
            x = quad(np.full(len(t), r.choice([82, 110, 164, 330, 659, 1318]))) * 0.8
        elif m == 1:
            x = bits(r.standard_normal(len(t)) * 0.4, int(r.choice([6, 14, 30])), 4)
        elif m == 2:
            x = seno(cv(t, (0, r.uniform(500, 4000)), (dd, r.uniform(80, 900))))
        elif m == 3:
            x = np.sign(np.sin(PI2 * r.uniform(18, 60) * t)) * quad(np.full(len(t), r.uniform(200, 900)))
        else:
            x = np.zeros(len(t))
        if forte:
            x = np.tanh(x * 2)
        for j in range(r.integers(1, 4)):
            poe(y, rampa(x, 0.001, 0.001), a, 0.8, r.uniform(-0.8, 0.8))
            a += dd
            if a > d:
                break
    return y


@ef(-19)
def glitch(k, r):
    return _glitch(r, (0.32, 0.45, 0.34, 0.28, 0.3, 0.3, 0.32)[k % 7])


@ef(-14, 0.12, 0.8)
def glitch_forte(k, r):
    d = 0.6
    t = tt(d)
    return soma(_glitch(r, d, True), bits(serra(cv(t, (0, 220), (d, 38))) * 0.5, 10, 5) * np.exp(-t * 3.5), baque(0.5, 44, 3, 25, 0.16) * 0.7)


@ef(-16, 0.2, 1.0)
def risada_glitch(k, r):
    x = fita_voz("amongo_risada")
    x = x[int(0.05 * SR):int(0.5 * SR)]
    y = np.zeros(int(0.62 * SR))
    a = 0
    for i, tx in enumerate((1, 1, 1.25, 1, 0.8, 0.7, 0.62, 0.5)):
        s = acelera(x[int(0.035 * SR) * i:int(0.035 * SR) * i + int(0.085 * SR)], tx)
        s = rampa(s, 0.002, 0.003)
        y[a:a + len(s)] += s[: max(0, len(y) - a)]
        a += int(0.074 * SR)
    return bits(y / (np.abs(y).max() + 1e-9), 6, 9)


@ef(-15)
def risco_disco(k, r):
    d = 0.2
    t = tt(d)
    v = np.interp(t, [0, 0.03, 0.075, 0.085, 0.13, 0.17, 0.2], [0, 1, 0.1, -0.2, -1.3, -0.3, 0])
    n = ru(r, d, 1)
    y = varre(n, 0, 0, "bandpass", 3.5, curva=300 + 3600 * np.abs(v)) * 1.5 + serra(60 + 900 * np.abs(v)) * 0.6
    return est(np.tanh(y * np.abs(v) ** 0.7 * 2))


@ef(-11, 0.25, 1.3)
def impacto(k, r):
    return soma(baque(0.9, 50 + 4 * (k % 3), 2.6, 34, 0.22), estalo(r, 0.5, 150, 1300, 0.07) * 1.3, estalo(r, 0.25, 1800, 8000, 0.025) * 0.7)


@ef(-17, 0.35, 1.8)
def suspense_corda(k, r):
    d = 1.05
    t = tt(d)
    y = np.zeros((len(t), 2))
    for i, m in enumerate((88, 89, 95, 94)):
        f = 440 * 2 ** ((m - 69) / 12) * (1 + 0.006 * np.sin(PI2 * r.uniform(6, 9) * t + i))
        y += pan(serra(f, r.random()), -0.6 + 0.4 * i)
    y = filt(y, "bandpass", [900, 6500]) * (0.65 + 0.35 * np.sin(PI2 * 15 * t))[:, None] + filt(ru(r, d), "bandpass", [2500, 6000]) * 0.15
    return y * (np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.5))[:, None]


@ef(-13, 0.15, 0.8)
def tv_desliga(k, r):
    t = tt(0.5)
    y = seno(cv(t, (0, 5200), (0.06, 1500), (0.32, 90), (0.5, 60))) * np.exp(-t * 7) + estalo(r, 0.5, 2500, 9000, 0.05, 1) * 0.35
    return soma(y, em(0.5, (0, estalo(r, 0.02, 800, 6000, 0.003, 1), 1.6), (0.3, estalo(r, 0.03, 500, 3000, 0.005, 1), 0.7)))


@ef(-14, 0.25, 1.6)
def energia_cai(k, r):
    d = 0.95 if k == 0 else 0.6
    t = tt(d)
    f = cv(t, (0, 480), (d * 0.35, 170), (d, 32))
    y = np.tanh((serra(f) + serra(f * 1.503) * 0.6 + seno(f * 0.5)) * 1.4) * (1 - t / d) ** 1.1
    y = varre(y, 0, 0, "lowpass", 1.1, curva=cv(t, (0, 5200), (d, 180)))
    return soma(y, em(0.4, (0, estalo(r, 0.05, 1200, 7000, 0.008, 1), 1.2), (0.02, baque(0.35, 58, 2, 40, 0.1), 0.7)))


@ef(-31, 0.4, 2.6)
def escuro(k, r):
    d = 2.6
    t = tt(d)
    y = seno(np.full(len(t), 55.0)) + 0.7 * seno(np.full(len(t), 58.3)) + 0.25 * seno(np.full(len(t), 233.0)) * (0.5 + 0.5 * np.sin(PI2 * 0.7 * t))
    return rampa(est(y) + vento(r, d, 420, 0.4, 0.5, 3) * 0.5, 0.5, 0.6)


@ef(-23)
def pisca(k, r):
    a = bolhinha(1250, 780, 0.045)
    b = bolhinha(820, 1400, 0.05)
    return em(0.2, (0, a, 1), (0.075, b, 0.9), (0, estalo(r, 0.02, 1500, 5000, 0.004, 1), 0.3))


@ef(-16)
def grave_sobe(k, r):
    d = 0.68
    t = tt(d)
    y = np.tanh(serra(cv(t, (0, 38), (d, 130))) * 1.5) * (t / d) ** 2.2
    return rampa(soma(filt(y, "lowpass", 900), sopro(r, d, 120, 1500, 1500, 0.99, 1.2, 1.2, 0, 2.5) * 0.8), 0.01, 0.01)


@ef(-13, 0.4, 2.2)
def grave_batida(k, r):
    return soma(baque(1.3, 41, 2.2, 22, 0.42), estalo(r, 0.6, 90, 700, 0.12) * 0.9)


def _trovao(r, d, perto=1.0):
    t = tt(d)
    e = np.zeros(len(t))
    for a, g, dc in [(0.0, 1.0, 0.16), (0.115, 0.8, 0.2)] + [(r.uniform(0.15, d * 0.75), r.uniform(0.3, 0.9), r.uniform(0.15, 0.5)) for _ in range(11)]:
        q = t - a
        e += np.where(q > 0, np.minimum(1, q / 0.03) * np.exp(-q / dc), 0) * g
    y = filt(ru(r, d), "lowpass", 200) * 5.6 * e[:, None] + filt(ru(r, d), "bandpass", [200, 900]) * 0.6 * (e**1.4)[:, None]
    if perto:  # estalo rasgado do raio
        cr = np.zeros(len(t) + 100)
        for _ in range(46):
            i = int(abs(r.normal(0, 0.09)) * SR)
            cr[i:i + 60] += r.uniform(-1, 1)
        y += pan(filt(cr[: len(t)], "highpass", 700) * 1.3, 0.1) + filt(ru(r, d), "bandpass", [700, 5500]) * (np.exp(-t * 15) * 0.9)[:, None]
    return rampa(np.tanh(y * 1.3), 0.002, 0.6)


@ef(-10, 0.3, 2.8)
def trovao(k, r):
    return _trovao(r, (2.0, 1.5)[k % 2])


@ef(-23, 0.45, 3.0)
def trovao_longe(k, r):
    return _trovao(r, 1.9, 0)


@ef(-9.5, 0.3, 1.9)
def impacto_forte(k, r):
    return soma(baque(1.4, 43, 3.2, 30, 0.36, 3), estalo(r, 0.8, 110, 1000, 0.12) * 1.7, estalo(r, 0.4, 1500, 9000, 0.05) * 1.0, metal(r, 0.8, 210, 0.16, 6) * 0.2)


@ef(-18, 0.2, 1.2)
def guitarra_vilao(k, r):
    d = 0.55  # palheta raspando na corda
    t = tt(d)
    f = cv(t, (0, 1500), (d, 210))
    y = np.tanh((serra(f) * 0.5 + r.standard_normal(len(t)) * (0.5 + 0.5 * np.sign(np.sin(PI2 * np.cumsum(f * 0.35) / SR)))) * 2.5)
    return rampa(est(filt(y, "bandpass", [500, 4200])), 0.01, 0.2)


# ------------------------------------------------------------------ portal
def _raios(r, d, n, lo=1500, hi=9000):
    y = np.zeros((len(tt(d)), 2))
    for _ in range(n):
        dd = r.uniform(0.02, 0.09)
        t = tt(dd)
        x = np.sign(np.sin(PI2 * r.uniform(60, 190) * t + r.random() * 6)) * r.standard_normal(len(t)) * np.exp(-t / (dd * 0.4))
        poe(y, filt(x, "bandpass", [lo, hi]), r.uniform(0, d - dd), r.uniform(0.3, 1), r.uniform(-0.8, 0.8))
    return y


@ef(-14)
def carrega(k, r):
    d = 0.72
    t = tt(d)
    u = t / d
    y = np.tanh((serra(cv(t, (0, 70), (d, 760))) + serra(cv(t, (0, 105), (d, 1150))) * 0.6) * (0.55 + 0.45 * np.sin(PI2 * np.cumsum(cv(t, (0, 9), (d, 46))) / SR)))
    return rampa(soma(varre(y, 0, 0, "lowpass", 1.4, curva=cv(t, (0, 300), (d, 6500))) * u**1.4, _raios(r, d, 16) * (0.3 + u)[:, None] * 0.6, sopro(r, d, 200, 6000, 6000, 0.99, 1, 0.5) * 0.7), 0.01, 0.008)


@ef(-10.5, 0.35, 2.2)
def portal_abre(k, r):
    d = 1.5
    t = tt(d)
    v = seno(cv(t, (0, 190), (0.25, 62), (d, 44)))
    y = np.tanh(v * 2.5) * np.exp(-t * 2.0)
    gira = varre(ru(r, d), 0, 0, "bandpass", 2.2, curva=cv(t, (0, 6500), (0.3, 900), (0.8, 1900), (d, 500))) * (np.exp(-t * 2.6) * (0.6 + 0.4 * np.sin(PI2 * 9 * t)))[:, None] * 1.6
    return soma(y, gira, _raios(r, 1.0, 26) * 0.9, estalo(r, 0.5, 200, 3000, 0.08) * 1.4)


@ef(-22, 0.2, 1.4)
def portal_loop(k, r):
    d = 1.5
    t = tt(d)
    y = varre(ru(r, d), 0, 0, "bandpass", 2.6, curva=900 * np.exp(0.8 * np.sin(PI2 * 2.2 * t))) + pan(np.sin(PI2 * 98 * t) * np.sin(PI2 * 1.5 * t) + 0.5 * serra(np.full(len(t), 98.6)), 0) * 0.35
    return rampa(y + _raios(r, d, 10) * 0.5, 0.15, 0.4)


@ef(-16, 0.15, 1.4)
def vento_portal(k, r):
    d = 1.95 if k == 0 else 2.75
    t = tt(d)
    y = vento(r, d, 640 if k == 0 else 820, 0.55, 1.4, 2.2)
    gira = np.sin(PI2 * (0.9 * t + 0.35 * t**2))
    y = y * np.stack([1 + 0.45 * gira, 1 - 0.45 * gira], 1) * (0.55 + 0.45 * t / d)[:, None]
    return rampa(y + _raios(r, d, int(d * 7)) * 0.35, 0.05, 0.12)


def _vidro(r, d, n):
    y = estalo(r, d, 4500, 9700, 0.029) * 1.2
    for i in range(n):
        a = 0 if i < n * 0.2 else r.beta(1.1, 3.1) * d * 0.85
        f = np.exp(r.uniform(np.log(3400), np.log(12500)))
        dd = min(d - a, r.uniform(0.01, 0.21))
        t = tt(dd)
        poe(y, (np.sin(PI2 * f * t) + 0.6 * np.sin(PI2 * f * 1.47 * t) + 0.9 * filt(r.standard_normal(len(t)), "highpass", 3500)) * np.exp(-t / (dd * 0.25)), a, r.uniform(0.1, 0.6), r.uniform(-0.9, 0.9))
    return rampa(y, 0.0005, 0.1)


@ef(-17, 0.15, 0.9)
def vidro(k, r):
    return _vidro(r, 0.9 if k == 0 else 1.3, 110 if k == 0 else 190)


@ef(-20, 0.2, 1.0)
def objeto(k, r):
    return soma(sopro(r, 0.45, 400, 2600, 700, 0.5, 1.6, 0.4, 0.8), em(0.8, (0.2, metal(r, 0.4, 480 if k == 0 else 310, 0.07, 6), 0.7, 0.3), (0.33, metal(r, 0.4, 560 if k == 0 else 370, 0.05, 6), 0.4, 0.5)))


@ef(-18)
def estica(k, r):
    d = 0.32
    t = tt(d)
    f = cv(t, (0, 85), (d, 330)) * (1 + 0.12 * filt(r.standard_normal(len(t)), "lowpass", 60) * 6)
    y = varre(serra(np.maximum(30, f)), 0, 0, "bandpass", 3, curva=cv(t, (0, 600), (d, 2100)))
    return rampa(est(y), 0.02, 0.02)


@ef(-17, 0.1, 0.6)
def dedo(k, r):
    s = (1, 1.12, 1.26, 1.45)[k % 4]
    return em(0.2, (0, bolhinha(700 * s, 1650 * s, 0.055), 1), (0.05, estalo(r, 0.03, 900, 4500, 0.006, 1), 0.9), (0.05, bolhinha(420 * s, 210 * s, 0.06), 0.8))


@ef(-14, 0.2, 1.6)
def tunel(k, r):
    d = 2.18
    t = tt(d)
    u = t / d
    n = ru(r, d)
    y = varre(n, 0, 0, "bandpass", 1.6, curva=cv(t, (0, 300), (d, 5200)))
    at = (0.0009 + 0.006 * (1 - u) ** 1.5) * SR  # efeito de túnel (flanger)
    i = np.arange(len(t))
    y = y + 0.8 * np.stack([np.interp(i - at, i, y[:, 0]), np.interp(i - at * 1.2, i, y[:, 1])], 1)
    pul = (0.5 + 0.5 * np.sin(PI2 * np.cumsum(cv(t, (0, 5), (d, 26))) / SR)) ** 2
    ton = varre(serra(cv(t, (0, 55), (d, 220))) + serra(cv(t, (0, 82), (d, 331))), 0, 0, "lowpass", 1.5, curva=cv(t, (0, 260), (d, 3500))) * 0.5
    return rampa((y * (0.4 + 0.6 * pul)[:, None] + est(ton)) * (0.35 + 0.65 * u**1.2)[:, None], 0.02, 0.01)


@ef(-24, 0.6, 2.8)
def grito_longe(k, r):
    x = filt(fita_voz("dani_grito"), "bandpass", [500, 2400])
    return eco(rampa(x, 0.05, 0.3), 0.19, 3, 0.5)


@ef(-15)
def clarao(k, r):
    d = 0.45
    t = tt(d)
    y = sum(pan(np.sin(PI2 * 440 * 2 ** ((m - 69) / 12) * t), p) for m, p in ((84, -0.5), (91, 0.5), (96, 0), (100, 0.3), (103, -0.3)))
    return rampa((y * 0.3 + filt(ru(r, d), "highpass", 4500) * 0.7) * ((t / d) ** 2.6)[:, None], 0.01, 0.006)


# ------------------------------------------------------------------ queda e lobby
@ef(-20)
def vento_queda(k, r):
    d = 3.4
    t = tt(d)
    pano = 0.85 + 0.5 * filt(r.standard_normal(len(t)), "lowpass", 5) * 40 * 0.1
    return rampa(vento(r, d, 780, 0.35, 0.7, 1.3, 0.12) * (pano * (0.6 + 0.4 * t / d))[:, None], 0.03, 0.12)


@ef(-18, 0.12, 0.7)
def pop(k, r):
    s = 2 ** ((0, 0, 2, 4, 7, 9, 0, 3, 5, 8)[k % 10] / 12)
    return soma(bolhinha(300 * s, 1050 * s, 0.075), estalo(r, 0.04, 1200, 6000, 0.005, 1) * 0.5)


@ef(-18)
def whoosh(k, r):
    s = r.uniform(0.85, 1.2)
    return sopro(r, 0.5, 350 * s, 3000 * s, 700 * s, 0.42, 1.1, 0.5, 0.8 * (1 if k % 2 else -1), 1.8)


@ef(-12, 0.15, 0.8)
def splat(k, r):
    t = tt(0.55)
    y = seno(cv(t, (0, 420), (0.05, 130), (0.55, 60))) * np.exp(-t * 14) + filt(ru(r, 0.55, 1), "lowpass", 1700) * np.exp(-t * 18) * 1.3
    got = em(0.7, *[(0.05 + r.uniform(0, 0.4), bolhinha(r.uniform(300, 700), r.uniform(700, 1600), 0.05), r.uniform(0.2, 0.5), r.uniform(-0.8, 0.8)) for _ in range(12)])
    return soma(y, got, estalo(r, 0.12, 900, 5000, 0.02) * 0.8)


@ef(-23, 0.15, 0.9)
def passarinhos(k, r):
    y = np.zeros((len(tt(1.75)), 2))
    for i in range(9):
        a = i * 0.18 + r.uniform(0, 0.03)
        for j in range(2):
            t = tt(0.07)
            f = r.uniform(2500, 3200) * (1 + 0.22 * np.sin(PI2 * (14 + 2 * j) * t)) * cv(t, (0, 0.9), (0.03, 1.2), (0.07, 0.95))
            poe(y, seno(f) * np.hanning(len(t)), a + j * 0.08, 0.8, np.sin(i * 1.5) * 0.9)
    return y * np.interp(np.linspace(0, 1, len(y)), [0, 0.6, 1], [1, 0.9, 0.2])[:, None]


@ef(-19, 0.35, 1.8)
def plim(k, r):
    return soma(sininho(91, 1.2, 0.35), sininho(98, 1.1, 0.3) * 0.6, sininho(103, 0.8, 0.2) * 0.3)


@ef(-18, 0.1, 0.7)
def blup(k, r):
    s = (1, 1.19, 1.5)[k % 3]
    t = tt(0.17)
    return seno(cv(t, (0, 190 * s), (0.06, 260 * s), (0.17, 640 * s))) * np.sin(np.pi * np.minimum(1, t / 0.17)) ** 0.7 + 0.2 * seno(cv(t, (0, 380 * s), (0.17, 1280 * s))) * np.exp(-t * 20)


def _torcida(r, d, n, forte=1.0, ini=0.25):
    """jujubinhas gritando juntas"""
    y = np.zeros((len(tt(d + 0.3)), 2))
    for i in range(n):
        dd = r.uniform(0.35, min(d, 1.0))
        t = tt(dd)
        b = np.exp(r.uniform(np.log(460), np.log(1150)))
        tp = r.integers(0, 3)
        f = b * (cv(t, (0, 0.8), (dd * 0.3, 1.15), (dd, 1.0)) if tp < 2 else cv(t, (0, 1.0), (dd * 0.4, 0.9), (dd * 0.55, 1.3), (dd, 1.1))) * (1 + 0.02 * np.sin(PI2 * 6.5 * t + i))
        vg = [[(0, "e"), (dd, "e")], [(0, "u"), (dd * 0.4, "a"), (dd, "a")], [(0, "u"), (dd * 0.5, "u"), (dd, "u")]][tp]
        poe(y, rampa(np.tanh(voz(r, f, vg, 0.24, 1.1) * 1.3), 0.04, 0.15), r.uniform(0, 0.12) if i < n * ini else r.uniform(0, max(0.01, d - dd)), r.uniform(0.3, 1) * forte, r.uniform(-0.95, 0.95))
    y += filt(ru(r, d + 0.3), "bandpass", [500, 2900]) * 0.02 * n**0.5
    return rampa(y, 0.05, 0.45)


@ef(-23, 0.25, 1.6)
def multidao(k, r):
    return _torcida(r, 2.3 if k == 0 else 1.5, 34 if k == 0 else 24)


# ------------------------------------------------------------------ provas
@ef(-17, 0.1, 0.8)
def bip(k, r):
    t = tt(0.17)
    f = np.full(len(t), 783.99)
    return (seno(f) + 0.35 * quad(f)) * np.minimum(1, t / 0.004) * np.minimum(1, (0.17 - t) / 0.03)


@ef(-13, 0.25, 1.5)
def buzina(k, r):
    d = 0.62
    t = tt(d)
    y = sum(serra(440 * 2 ** ((m - 69) / 12) * (1 + 0.01 * np.exp(-t * 20)) + 0 * t, 0.1 * m) for m in (67, 67.12, 72, 71.9, 76))
    y = np.tanh(filt(y, "bandpass", [350, 5200]) * 0.9) * np.minimum(1, t / 0.012) * np.minimum(1, (d - t) / 0.08)
    return est(y)


def _passo(r, leve=1.0):
    return soma(estalo(r, 0.07, 250 * leve, 1500 * leve, 0.012, 1), bolhinha(150 * leve, 90 * leve, 0.05) * 0.8)


@ef(-22)
def passos(k, r):
    return em(1.6, *[(i / 6.6, _passo(r, r.uniform(0.9, 1.2)), r.uniform(0.7, 1), 0.25 * (-1) ** i) for i in range(10)])


@ef(-11, 0.2, 1.0)
def porta_quebra(k, r):
    y = soma(baque(0.6, 74, 2.2, 38, 0.13), estalo(r, 0.4, 250, 2600, 0.05) * 1.6, metal(r, 0.4, 175, 0.07, 6, (1, 1.8, 2.7, 3.9, 5.2, 6.6)) * 0.8)
    return soma(y, pedrinhas(r, 0.9, 34, 250, 2200, 0.6) * 0.8)


@ef(-16)
def martelo_gira(k, r):
    return sopro(r, 0.34, 120, 900, 350, 0.55, 0.9, 1.4, 0.7, 1.7)


def _soco(r, s=1.0, d=0.45):
    """pancada de desenho"""
    t = tt(d)
    return soma(baque(d, 78 * s, 2.4, 40, 0.085), estalo(r, d, 500, 3800, 0.028) * 1.7, seno(cv(t, (0, 900 * s), (0.05, 240 * s), (d, 180 * s))) * np.exp(-t * 34) * 0.7, estalo(r, 0.1, 3500, 11000, 0.012) * 0.6)


@ef(-10.5, 0.2, 1.0)
def pancada(k, r):
    return _soco(r, (0.95, 1.05, 1.25, 0.8)[k % 4])


@ef(-20, 0.2, 1.4)
def voando(k, r):
    d = (0.62, 0.5, 0.42, 0.7)[k % 4]
    t = tt(d)
    f = cv(t, (0, 620), (d, 1900)) * (1 + 0.015 * np.sin(PI2 * 11 * t))
    return rampa(soma(seno(f) * (1 - t / d) ** 0.8 * 0.6, sopro(r, d, 1800, 1500, 500, 0.05, 1.3, 0.3) * 0.8), 0.01, 0.05)


@ef(-10, 0.22, 1.2)
def carimbo(k, r):
    return soma(baque(0.8, 56, 2.8, 42, 0.17, 3), estalo(r, 0.3, 300, 2200, 0.03) * 2.0, estalo(r, 0.12, 2500, 9000, 0.012) * 0.9, metal(r, 0.35, 145, 0.05, 5, (1, 1.7, 2.9, 4.3, 6.1)) * 0.7)


@ef(-19)
def erro(k, r):
    y = np.zeros(int(0.42 * SR))
    for a, m, d in ((0, 58, 0.12), (0.15, 52, 0.24)):
        t = tt(d)
        f = np.full(len(t), 440 * 2 ** ((m - 69) / 12))
        i = int(a * SR)
        y[i:i + len(t)] += quad(f, 0.35) * np.minimum(1, t / 0.003) * np.minimum(1, (d - t) / 0.02)
    return est(filt(y, "lowpass", 4200))


@ef(-22)
def barra_gira(k, r):
    return em(2.0, *[(i * 0.42, sopro(r, 0.42, 160, 620 + 60 * i, 200, 0.5, 1.0, 1.2, 0.9 * (-1) ** i, 1.5), 1) for i in range(4)])


@ef(-18, 0.1, 0.6)
def boing(k, r):
    return mola(150 * (1, 1.12, 1.0, 1.12, 1.26)[k % 5], 0.42)


@ef(-15)
def tecla(k, r):
    c = lambda: soma(estalo(r, 0.03, 1500, 8000, 0.003), bolhinha(330, 160, 0.03) * 0.7)  # noqa: E731
    return em(0.4, (0, c(), 0.6, -0.2), (0.06, c(), 0.6, 0.2), (0.13, c(), 1.2, 0), (0.17, soma(bolhinha(880, 890, 0.08), bolhinha(1318, 1330, 0.08)), 0.5))


@ef(-23)
def alarme(k, r):
    d = 1.05 if k == 0 else 2.9
    t = tt(d)
    f = filt(np.where((t * 2.5) % 1 < 0.5, 932.0, 659.0) - 659, "lowpass", 40, 1) + 659
    return rampa(est(filt(quad(f, 0.4), "bandpass", [500, 3000])), 0.01, 0.25)


@ef(-15)
def sobe_motor(k, r):
    d = 0.82
    t = tt(d)
    f = cv(t, (0, 70), (d, 880))
    y = np.tanh((serra(f) + serra(f * 2.01) * 0.5) * 1.5) * (0.4 + 0.6 * t / d)
    return rampa(soma(varre(y, 0, 0, "lowpass", 1.2, curva=cv(t, (0, 700), (d, 5200))), sopro(r, d, 200, 3000, 3000, 0.98, 1, 0.5) * 0.6), 0.02, 0.02)


@ef(-13)
def barra_louca(k, r):
    d = 0.6
    t = tt(d)
    ch = (0.5 + 0.5 * np.sin(PI2 * 17 * t)) ** 1.5
    p = 0.8 * np.sin(PI2 * 8.5 * t)
    y = varre(ru(r, d, 1), 0, 0, "bandpass", 1.2, curva=np.full(len(t), 1500.0)) * 1.8 * ch + np.tanh(serra(np.full(len(t), 176.0)) * 2) * 0.3
    return rampa(np.stack([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)], 1) * y[:, None] * 1.4, 0.01, 0.12)


@ef(-17, 0.45, 2.4)
def estrelinha(k, r):
    y = soma(sininho(100, 1.4, 0.45), sininho(107, 1.2, 0.35) * 0.7, sininho(112, 0.9, 0.2) * 0.4)
    return soma(y, estalo(r, 0.2, 6000, 13000, 0.04) * 0.3)


# ------------------------------------------------------------------ rinoceronte
@ef(-20)
def ronco_motor(k, r):
    d = 1.35
    t = tt(d)
    f = 46 * (1 + 0.25 * np.sin(PI2 * 1.6 * t) ** 2)
    y = np.tanh((serra(f) + serra(f * 1.5) * 0.5) * (0.6 + 0.4 * np.sin(PI2 * 23 * t)) * 2.2) + filt(ru(r, d, 1), "bandpass", [200, 1200]) * 0.4
    return rampa(est(sino(filt(y, "lowpass", 1600), 240, 5, 1)), 0.12, 0.25)


def _pesado(r, s=1.0):
    return soma(baque(0.55, 54 * s, 2.6, 36, 0.13, 3), estalo(r, 0.3, 160, 1100, 0.04) * 1.6, metal(r, 0.35, 260 * s, 0.06, 7) * 0.55)


@ef(-12, 0.22, 1.2)
def passo_pesado(k, r):
    return soma(_pesado(r, (1, 0.92, 0.85)[k % 3]), em(0.6, (0.16, estalo(r, 0.3, 2500, 9000, 0.09), 0.25)))


@ef(-16)
def hack_up(k, r):
    y = np.zeros((len(tt(0.42)), 2))
    for i, m in enumerate((52, 58, 64, 65, 70, 76, 77, 82)):
        t = tt(0.05)
        poe(y, bits(quad(np.full(len(t), 440 * 2 ** ((m - 69) / 12))), 5, 5) * np.minimum(1, (0.05 - t) / 0.008), i * 0.048, 0.8, 0.5 * (-1) ** i)
    return y


@ef(-9.5, 0.3, 1.8)
def rino_ruge(k, r):
    d = 0.95
    t = tt(d)
    f = cv(t, (0, 62), (0.12, 118), (0.4, 104), (d, 48)) * (1 + 0.05 * filt(r.standard_normal(len(t)), "lowpass", 90) * 8)
    f = np.maximum(30, f)
    src = np.tanh((serra(f) + serra(f * 0.5) * 0.8 + r.standard_normal(len(t)) * 0.35) * (0.62 + 0.38 * np.sin(PI2 * 31 * t)) * 2.5)
    y = sum(varre(src, 0, 0, "bandpass", q, curva=cv(t, (0, a), (0.15, b), (d, c))) * g for a, b, c, q, g in ((260, 720, 300, 3, 1.4), (700, 1700, 800, 4, 1.0), (1900, 2900, 2000, 4, 0.5)))
    y = np.tanh((y + 0.35 * y * np.sin(PI2 * 187 * t)) * 2.6) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.3)
    return soma(y, baque(d, 40, 1.5, 12, 0.4) * 0.5)


@ef(-13, 0.15, 1.0)
def galope_rino(k, r):
    d, n = (1.6, 11) if k == 0 else (0.82, 9)
    ts = np.linspace(0, d - 0.1, n) if k == 0 else (d - 0.08) * np.linspace(0, 1, n) ** 0.85
    return em(d + 0.4, *[(a, _pesado(r, r.uniform(0.9, 1.15)), (0.55 + 0.45 * i / n) * r.uniform(0.8, 1), 0.2 * (-1) ** i) for i, a in enumerate(ts)])


@ef(-17, 0.35, 1.8)
def ole(k, r):
    x = fita_voz("dani_ole")
    y = np.zeros((int(1.1 * SR), 2))
    for i in range(16):
        s = acelera(x, r.uniform(0.72, 1.45))
        poe(y, s, r.uniform(0, 0.07), r.uniform(0.4, 1), r.uniform(-0.95, 0.95))
    return soma(y, _torcida(r, 0.7, 8) * 0.4)


@ef(-17, 0.1, 0.8)
def freada(k, r):
    d = 0.5
    t = tt(d)
    n = r.standard_normal(len(t))
    f = np.maximum(200, 1088 * cv(t, (0, 1.1), (d, 0.93)) * (1 + 0.049 * filt(r.standard_normal(len(t)), "lowpass", 354) * 8))
    y = sum(varre(n, 0, 0, "bandpass", 39, curva=f * m) * g for m, g in ((1, 1), (1.13, 0.6), (1.9, 0.5), (2.7, 0.3))) * 4 + serra(f) * 0.04 + filt(n, "bandpass", [400, 5000]) * 0.3
    return rampa(est(np.tanh(y * 0.53)), 0.01, 0.15)


@ef(-12.5, 0.2, 0.9)
def vidro_cara(k, r):
    y = metal(r, 0.5, 138, 0.1, 6, (1, 2.9, 5.6, 8.7, 13.1, 17.7))
    return soma(y * 1.2, baque(0.4, 88, 1.8, 45, 0.07), estalo(r, 0.2, 400, 2600, 0.02) * 1.5, estalo(r, 0.1, 3000, 9000, 0.02) * 0.4)


@ef(-19)
def escorrega(k, r):
    d = 0.62
    t = tt(d)
    f = cv(t, (0, 1250), (0.2, 980), (0.34, 1100), (d, 470)) * (1 + 0.05 * filt(r.standard_normal(len(t)), "lowpass", 70) * 9)
    e = np.interp(t, [0, 0.04, 0.2, 0.25, 0.3, 0.55, d], [0, 1, 0.8, 0.35, 1, 0.7, 0])
    y = varre(serra(np.maximum(150, f)), 0, 0, "bandpass", 2.2, curva=np.maximum(200, f * 1.9))
    return est(y * e)


# ------------------------------------------------------------------ lama
@ef(-20, 0.12, 1.0)
def lama_sobe(k, r):
    d = 3.3
    t = tt(d)
    y = filt(ru(r, d), "bandpass", [70, 420]) * 1.7 * (0.5 + 0.5 * np.abs(np.sin(PI2 * 1.3 * t + np.sin(PI2 * 0.6 * t))))[:, None]
    for _ in range(58):
        b = np.exp(r.uniform(np.log(110), np.log(520)))
        dd = r.uniform(0.05, 0.15)
        poe(y, bolhinha(b, b * r.uniform(1.6, 2.8), dd), r.uniform(0, d - 0.2), r.uniform(0.25, 1), r.uniform(-0.9, 0.9))
    return rampa(y * (0.5 + 0.5 * t / d)[:, None], 0.08, 0.2)


@ef(-15, 0.12, 0.7)
def agarra(k, r):
    return soma(estalo(r, 0.16, 500, 3500, 0.02) * 1.5, baque(0.25, 110, 1.4, 50, 0.05) * 0.7, em(0.3, (0.05, estalo(r, 0.12, 1800, 6000, 0.03), 0.5)))


@ef(-10.5, 0.25, 1.3)
def pisao(k, r):
    return soma(_pesado(r, 1.1), estalo(r, 0.3, 700, 3000, 0.03) * 1.2, pedrinhas(r, 0.5, 10, 400, 2000) * 0.5)


@ef(-17, 0.3, 1.8)
def queda_lenta(k, r):
    d = 0.86
    t = tt(d)
    return rampa(soma(sopro(r, d, 2600, 1500, 220, 0.12, 1.4, 0.8), seno(cv(t, (0, 520), (d, 90))) * 0.35 * (1 - t / d)), 0.02, 0.1)


@ef(-10.5, 0.15, 1.0)
def splash(k, r):
    d = 1.2
    t = tt(d)
    y = filt(ru(r, d), "bandpass", [430, 4500]) * (np.minimum(1, t / 0.014) * np.exp(-t * 3.6))[:, None] * 1.8
    y += filt(ru(r, d), "highpass", 4000) * (np.exp(-np.maximum(0, t - 0.06) * 6.6) * np.minimum(1, t / 0.06))[:, None]
    for _ in range(110):
        q = r.uniform(420, 2600)
        poe(y, bolhinha(q, q * r.uniform(1.3, 2.4), r.uniform(0.02, 0.05)), 0.04 + r.beta(1.2, 2.4) * 0.9, r.uniform(0.1, 0.6), r.uniform(-0.9, 0.9))
    return soma(rampa(y, 0.001, 0.2), baque(0.5, 60, 2.2, 26, 0.12) * 0.12, filt(ru(r, 0.3), "bandpass", [280, 900]) * np.exp(-tt(0.3) * 16)[:, None] * 0.7)


# ------------------------------------------------------------------ classificados e eliminados
@ef(-18, 0.3, 1.8)
def multidao_festa(k, r):
    y = _torcida(r, 2.35, 62, 1.0, 0.35)
    for _ in range(90):  # palminhas
        poe(y, estalo(r, 0.05, 900, 5000, 0.008, 1), r.uniform(0.1, 2.3), r.uniform(0.15, 0.5), r.uniform(-1, 1))
    for a, p in ((0.5, -0.6), (1.35, 0.6)):  # assobios
        t = tt(0.42)
        poe(y, seno(cv(t, (0, 1700), (0.14, 2700), (0.2, 2100), (0.42, 3100))) * np.minimum(1, t / 0.02) * np.minimum(1, (0.42 - t) / 0.06), a, 0.35, p)
    return y


@ef(-18, 0.2, 1.2)
def fanfarra(k, r):
    itens = []
    for a, b, p in ((0.0, 523, -0.5), (0.45, 659, 0.5), (1.0, 784, 0.0)):  # língua de sogra e confete
        t = tt(0.36)
        f = cv(t, (0, b * 0.7), (0.08, b), (0.36, b * 1.06)) * (1 + 0.02 * np.sin(PI2 * 27 * t))
        itens.append((a, filt(quad(f, 0.25), "bandpass", [500, 3800]) * np.minimum(1, t / 0.03) * np.minimum(1, (0.36 - t) / 0.05), 0.6, p))
        itens.append((a + 0.12, soma(estalo(r, 0.1, 700, 6000, 0.012) * 1.6, estalo(r, 0.5, 4000, 12000, 0.14) * 0.3), 1.0, -p))
    return em(1.8, *itens)


@ef(-12, 0.55, 3.0)
def porta_ferro(k, r):
    return soma(metal(r, 1.4, 92, 0.32, 9, (1, 1.62, 2.71, 3.95, 5.1, 6.8, 8.9, 11.6, 14.3)) * 0.9, baque(0.8, 47, 2, 30, 0.18), estalo(r, 0.4, 300, 3000, 0.04) * 1.3, em(0.6, (0.13, metal(r, 0.4, 420, 0.06, 6), 0.4)))


@ef(-24, 0.8, 2.8)
def gota(k, r):
    s = (1, 0.88, 1.1)[k % 3]
    return em(0.3, (0, bolhinha(950 * s, 2100 * s, 0.045), 1), (0.05, bolhinha(620 * s, 1350 * s, 0.06), 0.5))


@ef(-22, 0.35, 1.6)
def passinho(k, r):
    s = (1, 1.12, 1.25)[k % 3]
    return em(0.2, (0, bolhinha(420 * s, 760 * s, 0.06), 0.8), (0, _passo(r, 1.4), 0.6))


@ef(-17, 0.3, 1.8)
def relogio_acorda(k, r):
    d = 1.05
    t = tt(d)
    y = cascata(r, (76, 83, 88, 91, 95, 100), 0.13, 1.4, 0.3, 0.5)
    hum = varre(serra(np.full(len(t), 82.4)) + serra(np.full(len(t), 123.9)), 0, 0, "lowpass", 2, curva=cv(t, (0, 150), (d, 2600))) * (t / d) ** 1.5 * (0.6 + 0.4 * np.sin(PI2 * 7.5 * t)) * 0.35
    return soma(y, hum, em(0.6, (0, baque(0.4, 62, 1.5, 30, 0.1), 0.5), (0.3, baque(0.3, 62, 1.5, 30, 0.1), 0.6)))


@ef(-17, 0.35, 1.8)
def brilho_oculos(k, r):
    d = 0.95
    t = tt(d)
    y = np.zeros((len(t), 2))
    for f in (2637, 3951, 5274, 6645, 8372, 9900):
        y += pan(np.sin(PI2 * f * (1 + 0.004 * t) * t + r.random() * 6), r.uniform(-0.7, 0.7)) / (f / 2637) ** 0.7
    e = np.where(t < 0.11, (t / 0.11) ** 2.5, np.exp(-(t - 0.11) * 5.5))
    return soma(y * e[:, None] * 0.4, sopro(r, 0.25, 3500, 9000, 7000, 0.45, 2, 0) * 0.5)


@ef(-15, 0.15, 0.9)
def punho_fecha(k, r):
    d = 0.4
    y = np.zeros((len(tt(d)), 2))
    for i in range(9):  # luva rangendo
        t = tt(0.03)
        poe(y, filt(serra(np.full(len(t), r.uniform(110, 240))), "bandpass", [600, 2600]) * np.hanning(len(t)), 0.02 * i + r.uniform(0, 0.01), 0.35 + 0.05 * i)
    return soma(y, em(0.7, (0.16, soma(baque(0.45, 66, 1.8, 38, 0.1), estalo(r, 0.15, 600, 3000, 0.02)), 0.9)))


# ------------------------------------------------------------------ transformação
@ef(-13, 0.15, 1.2)
def energia_sobe(k, r):
    d = 1.02
    t = tt(d)
    u = t / d
    tr = 0.6 + 0.4 * np.sin(PI2 * np.cumsum(cv(t, (0, 14), (d, 34))) / SR)
    y = varre(ru(r, d), 0, 0, "bandpass", 1.2, curva=cv(t, (0, 350), (d, 3600))) * (tr * (0.35 + 0.65 * u))[:, None] * 1.5
    ton = (serra(cv(t, (0, 82), (d, 329))) + serra(cv(t, (0, 123), (d, 494))) + seno(cv(t, (0, 659), (d, 2637))) * 0.5) * u**1.5 * 0.3
    return rampa(soma(y, varre(ton, 0, 0, "lowpass", 1.2, curva=cv(t, (0, 500), (d, 6000))), _raios(r, d, 14) * 0.4), 0.02, 0.01)


@ef(-11, 0.3, 1.6)
def tapa_relogio(k, r):
    return soma(estalo(r, 0.2, 700, 5500, 0.018) * 2.2, baque(0.5, 72, 2.4, 40, 0.11), metal(r, 1.0, 880, 0.35, 6) * 0.35)


def _luz(r, s=1.0):
    y = soma(baque(1.1, 46, 3, 26, 0.3), estalo(r, 0.9, 500, 5000, 0.16) * 1.2, estalo(r, 1.2, 5000, 14000, 0.3) * 0.6)
    return soma(y, cascata(r, (84, 88, 91, 96, 100, 103, 108), 0.028, 1.5, 0.4) * 0.5 * s)


@ef(-10.5, 0.35, 2.2)
def explosao_luz(k, r):
    return _luz(r, 1 if k == 0 else 0.6)


@ef(-19, 0.25, 1.6)
def fitas(k, r):
    d = 0.8
    t = tt(d)
    y = varre(ru(r, d), 0, 0, "bandpass", 1.8, curva=2600 * np.exp(0.6 * np.sin(PI2 * 4.5 * t))) * (np.sin(np.pi * t / d) * (0.6 + 0.4 * np.sin(PI2 * 19 * t)))[:, None]
    return soma(y, cascata(r, (79, 81, 83, 86, 88, 91, 93, 95, 98, 100, 103, 105), 0.055, 1.1, 0.2) * 0.55)


@ef(-16, 0.25, 1.5)
def boing_magico(k, r):
    return soma(mola(210, 0.4, 0.6, 19, 0.13), em(0.9, (0.02, mola(262, 0.36, 0.6, 21, 0.12), 0.7), (0.05, cascata(r, (91, 95, 98, 103), 0.03, 0.8, 0.2), 0.6)))


@ef(-15, 0.2, 1.0)
def pof(k, r):
    d = 0.42
    t = tt(d)
    return soma(varre(ru(r, d), 0, 0, "lowpass", 0.8, curva=cv(t, (0, 3500), (d, 280))) * (np.minimum(1, t / 0.006) * np.exp(-t * 11))[:, None] * 1.4, bolhinha(160, 520, 0.12) * 0.8)


@ef(-17, 0.2, 1.2)
def swish(k, r):
    return soma(sopro(r, 0.3, 900, 5200, 1800, 0.4, 1.3, 0.2, 0.9, 1.6), em(0.4, (0.16, estalo(r, 0.1, 1200, 5000, 0.016), 0.6)))


@ef(-17)
def mergulho(k, r):
    return rampa(sopro(r, 0.17, 700, 3800, 3000, 0.9, 1.1, 0.7), 0.004, 0.006)


@ef(-9, 0.3, 2.0)
def pouso_heroi(k, r):
    return soma(baque(1.4, 41, 3.4, 28, 0.4, 3.2), estalo(r, 0.9, 120, 1200, 0.13) * 2.0, estalo(r, 0.4, 1800, 8000, 0.05) * 0.9, pedrinhas(r, 1.3, 46, 220, 2200, 0.55) * 0.9)


@ef(-13, 0.28, 2.4)
def uivo(k, r):
    d = 1.3
    t = tt(d)
    f = cv(t, (0, 302), (0.153, 456), (1.1, 397), (d, 352)) * (1 + 0.013 * np.sin(PI2 * 6.6 * t) * np.minimum(1, t / 0.4))
    y = seno(f) + 0.88 * seno(2 * f, 0.3) + 0.175 * seno(4 * f) + varre(r.standard_normal(len(t)), 0, 0, "bandpass", 2, curva=f * 1.5) * 0.36
    return est(np.tanh(y * 0.5) * np.interp(t, [0, 0.16, d * 0.62, d], [0, 1, 0.88, 0]))


# ------------------------------------------------------------------ Coroa Montanha
@ef(-26, 0.4, 2.6)
def coro(k, r):
    return rampa(vento(r, 2.2, 1100, 0.3, 0.6, 1.4) * 0.6 + cascata(r, r.permutation([84, 88, 91, 96, 98, 100, 103]), 0.2, 2.2, 0.4) * 0.35, 0.3, 0.6)


@ef(-17, 0.2, 1.6)
def rastro_sobe(k, r):
    d = 1.75
    t = tt(d)
    y = sopro(r, d, 260, 2900, 1700, 0.8, 0.9, 0.7, 0.5, 1.1)
    return soma(y, cascata(r, (74, 76, 79, 81, 83, 86, 88, 91, 93, 95, 98, 100, 103), 0.12, d, 0.22) * 0.35)


@ef(-19, 0.15, 0.9)
def quique(k, r):
    s = (1, 1.12, 0.94, 1.2)[k % 4]
    t = tt(0.22)
    return soma(seno(cv(t, (0, 330 * s), (0.03, 170 * s), (0.22, 230 * s))) * np.exp(-t * 17), estalo(r, 0.06, 500, 2500, 0.01) * 0.7)


@ef(-18, 0.08, 0.7)
def galope_cao(k, r):
    d = (2.3, 1.05, 1.2, 0.34)[k % 4]
    itens, a, i = [], 0.0, 0
    while a < d - 0.03:
        for j, (q, g) in enumerate(((0, 0.8), (0.052, 1), (0.125, 0.75), (0.17, 0.9))):
            if a + q < d:
                itens.append((a + q, soma(_passo(r, 1.3 + 0.12 * j), estalo(r, 0.09, 1800, 6500, 0.02) * 0.45, baque(0.1, 96, 1.4, 60, 0.02) * 0.35), g * r.uniform(0.85, 1), 0.3 * (-1) ** j))
        a += 0.27
        i += 1
    return em(d + 0.15, *itens)


@ef(-10.5, 0.25, 1.4)
def bola_estoura(k, r):
    d = 0.6
    t = tt(d)
    sol = varre(ru(r, d), 0, 0, "bandpass", 2, curva=cv(t, (0, 2600), (d, 600))) * (np.exp(-t * 7) * (0.5 + 0.5 * np.sign(np.sin(PI2 * np.cumsum(cv(t, (0, 48), (d, 20))) / SR))))[:, None]
    return soma(estalo(r, 0.15, 500, 9000, 0.014) * 2.4, baque(0.4, 84, 3, 44, 0.09), sol * 0.7)


@ef(-15, 0.25, 1.4)
def risco_manga(k, r):
    return soma(sopro(r, 0.26, 2500, 8500, 4000, 0.3, 1.6, 0.1, 0.9, 1.5), em(0.8, (0.07, metal(r, 0.7, 1500, 0.2, 7), 0.35)))


# receitas de latido achadas testando a síntese com um classificador de sons
HEROI = dict(f=426, d=0.111, ini=0.83, ass=1.0, trem=0.0, sub=0.054, ar=0.004, ar2=0.58, f1=568, q1=0.4, f2=1216, q2=0.5, f3=4200, qa=1.24, qb=6, g2=1.2, g3=0.05, at=0.016, cai=0.48, sat=0.8)
FELIZ = dict(f=618, d=0.09, ini=0.744, ass=1.1, trem=0.015, sub=0.29, ar=0.5, ar2=0.19, f1=1008, q1=0.59, f2=1808, q2=1.0, f3=2300, qa=3.74, qb=1.54, g2=0.43, g3=0.06, at=0.016, cai=0.3, sat=1.8)


def _au(r, p, tom=1.0):
    """um latido: sobe e desce rápido, com a boca abrindo e fechando"""
    n = p["d"] + 0.05
    t = tt(n)
    u = np.minimum(1, t / p["d"])
    f0 = tom * p["f"] * (p["ini"] + (1 - p["ini"]) * np.sin(np.pi * np.clip(u ** p["ass"], 0, 1))) * (1 + p["trem"] * filt(r.standard_normal(len(t)), "lowpass", 140) * 6)
    src = serra(f0) + serra(f0 * 0.5) * p["sub"] + r.standard_normal(len(t)) * (p["ar"] * np.exp(-t * 60) + p["ar2"] * (0.5 + u))
    y = 0
    for f, q, k, g in ((p["f1"], p["q1"], p["qa"], 1.0), (p["f2"], p["q2"], p["qb"], p["g2"]), (p["f3"], 1.0, 4, p["g3"])):
        y = y + varre(src, 0, 0, "bandpass", k, curva=cv(t, (0, f * 0.8), (p["d"] * 0.3, f), (p["d"], f * q))) * g
    return np.tanh(y * p["sat"]) * np.minimum(1, t / p["at"]) * np.clip((n - t) / (n * p["cai"]), 0, 1) ** 1.2


@ef(-10.5, 0.22, 1.2)
def latido(k, r):
    return em(0.6, (0, _au(r, HEROI), 1), (0.24, _au(r, HEROI, 1.05), 1.1))


@ef(-9, 0.35, 2.2)
def choque(k, r):
    d = 1.3
    t = tt(d)
    onda = varre(ru(r, d), 0, 0, "bandpass", 1.6, curva=cv(t, (0, 5000), (0.4, 700), (d, 180))) * np.exp(-t * 3.6)[:, None] * 1.3
    return soma(_soco(r, 0.8, 0.7) * 1.3, baque(d, 39, 3.4, 24, 0.42, 3), metal(r, 1.2, 620, 0.28, 8) * 0.35, onda)


@ef(-11, 0.15, 0.9)
def rajada(k, r):
    n = 15
    return em(1.15, *[(i * 0.066, soma(_soco(r, 1 + 0.035 * i, 0.16), sopro(r, 0.1, 900, 3500, 1500, 0.4, 1.2, 0) * 0.5), 0.65 + 0.35 * i / n, 0.55 * (-1) ** i) for i in range(n)])


@ef(-8.5, 0.35, 2.4)
def pancada_final(k, r):
    return soma(_soco(r, 0.72, 0.9) * 1.5, baque(1.5, 40, 3.6, 24, 0.45, 3.2), estalo(r, 1.0, 150, 1600, 0.14) * 1.8, em(1.2, (0.03, sopro(r, 0.9, 5200, 3000, 400, 0.05, 1.2, 0.6), 1.0)))


@ef(-13, 0.25, 1.6)
def cresce(k, r):
    d = 0.8
    t = tt(d)
    f = cv(t, (0, 210), (d, 48)) * (1 + 0.16 * np.sin(PI2 * 9 * t))
    y = np.tanh((serra(f) + seno(f * 0.5) * 1.2) * 1.8) * (0.35 + 0.65 * t / d)
    return rampa(soma(varre(y, 0, 0, "lowpass", 1.6, curva=700 * np.exp(0.6 * np.sin(PI2 * 9 * t))), bits(serra(cv(t, (0, 900), (d, 160))) * 0.3, 12, 5), _glitch(r, 0.5) * 0.35), 0.02, 0.04)


@ef(-8.5, 0.35, 2.4)
def soco_chao(k, r):
    return soma(baque(1.6, 37, 3.6, 24, 0.5, 3.2), estalo(r, 1.0, 100, 1100, 0.17) * 2.3, estalo(r, 0.5, 1500, 7000, 0.06) * 1.0, pedrinhas(r, 1.6, 90, 160, 1900, 0.6) * 1.4)


@ef(-14, 0.0)
def silencio_carga(k, r):
    d = 0.715
    x = metal(r, d, 740, 0.4, 7) * 0.4 + estalo(r, d, 800, 9000, 0.2)
    x = reverb(x, 0.6, 1.6, 9000, 0, 3)[: int(d * SR)][::-1]
    t = tt(d)
    return rampa(x * ((t / d) ** 1.6)[:, None] + est(seno(cv(t, (0, 1200), (d, 4200))) * (t / d) ** 2 * 0.12), 0.02, 0.004)


@ef(-7.5, 0.4, 3.0)
def impacto_total(k, r):
    return soma(_soco(r, 0.65, 1.0) * 1.6, baque(2.0, 36, 4, 20, 0.62, 3.6), estalo(r, 1.4, 120, 1800, 0.2) * 2.2, estalo(r, 1.0, 3000, 13000, 0.16) * 0.8, em(1.8, (0.02, sopro(r, 1.5, 6500, 3500, 240, 0.03, 1.1, 1.0), 1.2)), metal(r, 1.4, 330, 0.3, 8) * 0.3)


@ef(-18, 0.25, 1.6)
def pixels(k, r):
    y = np.zeros((len(tt(0.95)), 2))
    esc = (88, 86, 83, 81, 79, 76, 74, 71, 69, 67, 64, 62)
    for i in range(34):
        t = tt(0.032)
        m = esc[min(11, i * 12 // 34)] + r.choice([0, 12, 7])
        poe(y, bits(quad(np.full(len(t), 440 * 2 ** ((m - 69) / 12))), 4, 4) * np.minimum(1, (0.032 - t) / 0.01), i * 0.024 + r.uniform(0, 0.01), 0.9 - 0.02 * i, r.uniform(-0.9, 0.9))
    return y


# ------------------------------------------------------------------ salto, título e fim
@ef(-14, 0.35, 2.2)
def salto_heroi(k, r):
    return soma(sopro(r, 0.7, 300, 4600, 900, 0.3, 1.0, 0.8, 0.3, 1.6), em(1.1, (0.02, mola(196, 0.3, 0.15, 12, 0.09), 0.4), (0.12, cascata(r, (79, 83, 86, 91, 95, 98), 0.05, 0.9, 0.3), 0.5)), baque(0.3, 80, 1.6, 45, 0.06) * 0.7)


@ef(-17, 0.4, 2.6)
def tempo_para(k, r):
    d = 1.1
    t = tt(d)
    y = seno(cv(t, (0, 260), (0.5, 70), (d, 42))) * np.exp(-t * 1.8)
    return soma(np.tanh(y * 2), varre(ru(r, d), 0, 0, "lowpass", 1.2, curva=cv(t, (0, 5000), (0.5, 420), (d, 150))) * np.exp(-t * 2.4)[:, None] * 0.7)


@ef(-13, 0.2, 1.4)
def coracao(k, r):
    a = soma(baque(0.35, 54, 1.5, 34, 0.1, 3), estalo(r, 0.12, 90, 500, 0.03) * 1.2)
    return em(0.7, (0, a, 1), (0.19, a, 0.75))


@ef(-16)
def agudo_sobe(k, r):
    d = 0.35
    t = tt(d)
    y = sum(seno(cv(t, (0, a), (d, a * 2.6))) for a in (880, 1108, 1320)) * 0.3
    return rampa(soma(y * (t / d) ** 1.6, sopro(r, d, 1500, 9500, 9500, 0.99, 1.1, 0) * 0.8), 0.01, 0.003)


@ef(-13)
def corte_preto(k, r):
    return soma(estalo(r, 0.05, 400, 5000, 0.005) * 1.4, baque(0.16, 74, 1.6, 50, 0.035))


@ef(-9.5, 0.3, 1.6)
def letra_bate(k, r):
    s = (0.84, 0.94, 1.0, 1.12)[k % 4]
    return soma(baque(1.0, 50 * s, 3, 36, 0.24, 3), estalo(r, 0.5, 220, 1800, 0.05) * 1.9, estalo(r, 0.2, 2500, 9000, 0.02) * 0.9, metal(r, 0.6, 185 * s, 0.12, 6) * 0.4)


@ef(-13, 0.15, 0.9)
def letra_quica(k, r):
    return soma(mola(262 * (1, 1.19, 1.33, 1.5)[k % 4], 0.3, 0.4, 20, 0.08), _soco(r, 1.3, 0.2) * 0.5, estalo(r, 0.05, 1500, 7000, 0.006) * 0.5)


@ef(-16)
def subida_curta(k, r):
    d = 0.25 if k == 0 else 0.48
    return rampa(sopro(r, d, 500, 6500, 6500, 0.99, 1.0, 0.4, 0.3, 1.8), 0.005, 0.004)


@ef(-9, 0.35, 2.4)
def titulo_explode(k, r):
    y = soma(_luz(r), baque(1.4, 42, 3.4, 26, 0.4, 3), estalo(r, 0.8, 160, 1600, 0.12) * 1.5)
    conf = np.zeros((len(tt(2.0)), 2))
    for _ in range(60):
        poe(conf, estalo(r, 0.04, 3000, 11000, 0.006, 1), 0.1 + r.beta(1.2, 2.5) * 1.7, r.uniform(0.1, 0.4), r.uniform(-1, 1))
    return soma(y, conf)


@ef(-17, 0.2, 1.0)
def faixa_abre(k, r):
    d = 0.5
    t = tt(d)
    y = varre(ru(r, d), 0, 0, "bandpass", 1.4, curva=cv(t, (0, 900), (d, 3600))) * (np.sin(np.pi * np.minimum(1, t / d)) * (0.55 + 0.45 * np.sin(PI2 * 26 * t)))[:, None]
    return soma(y, em(0.7, (0.44, soma(estalo(r, 0.12, 900, 6000, 0.014) * 1.3, bolhinha(300, 520, 0.08)), 1)))


@ef(-19, 0.4, 2.2)
def brilho_logo(k, r):
    return soma(cascata(r, (79, 83, 86, 88, 91, 95, 98, 100, 103, 107, 110), 0.035, 1.3, 0.3), sopro(r, 0.6, 3000, 9000, 5000, 0.5, 2, 0, 0.8) * 0.4)


@ef(-12.5, 0.2, 1.1)
def pata_fecha(k, r):
    t = tt(0.16)
    ap = voz(r, cv(t, (0, 700), (0.05, 1150), (0.16, 820)), [(0, "i"), (0.16, "u")], 0.1, 1.5) * np.hanning(len(t))
    return soma(sopro(r, 0.32, 500, 3200, 900, 0.75, 1.1, 0.8, 0, 2), em(0.9, (0.2, soma(baque(0.5, 66, 2.2, 36, 0.12), estalo(r, 0.3, 250, 1800, 0.035) * 1.4), 1.0), (0.24, ap, 0.9)))


@ef(-19, 0.12, 0.7)
def bolha(k, r):
    s = 2 ** ((0, 2, 4, 7, 9, 12, 14)[k % 7] / 12)
    return soma(bolhinha(392 * s, 1000 * s, 0.075), estalo(r, 0.03, 2000, 7000, 0.004, 1) * 0.3)


@ef(-13, 0.2, 1.1)
def latido_feliz(k, r):
    q = 1 if k == 0 else 1.06
    return em(0.65, (0, _au(r, FELIZ, q), 1), (0.3, _au(r, FELIZ, q * 1.05), 1))


@ef(-22, 0.5, 2.6)
def nota_final(k, r):
    return soma(sininho(79, 1.4, 0.5, 0.2), em(1.4, (0.09, sininho(83, 1.2, 0.45, 0.2), 0.8), (0.18, sininho(91, 1.1, 0.4, 0.2), 0.7)))


# ------------------------------------------------------------------ nível e montagem
_b1, _a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
_b2, _a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]


def forca(x):
    """volume percebido do pedaço mais alto (janela de 80 ms), em dB"""
    y = lfilter(_b2, _a2, lfilter(_b1, _a1, est(x), axis=0), axis=0)
    p = np.concatenate([[0], np.cumsum(np.sum(y**2, 1))])
    j = min(len(x), int(0.08 * SR))
    return 10 * np.log10(np.max(p[j:] - p[:-j]) / j + 1e-12) - 0.691


def faz(a):
    nome, k = a
    f, alvo, sala, tam = EF[nome]
    x = est(np.asarray(f(k, semente(f"{nome}{k}")), float))
    if sala:
        x = reverb(x, sala, tam, 6500, 0.008, 2)
    x = filt(x, "highpass", 30)
    x = x * 10 ** ((alvo - forca(x)) / 20)
    pico = np.abs(x).max()
    if pico > 0.97:  # segura o pico sem perder a força
        x = np.tanh(x / pico * 1.6) / np.tanh(1.6) * 0.97
        x *= min(1, 10 ** ((alvo - forca(x)) / 20))
    return x


def main():
    if "--um" in sys.argv:
        for nome in sys.argv[sys.argv.index("--um") + 1:]:
            grava(BUILD / "efeitos" / f"{nome}.wav", faz((nome, 0)))
        return
    T = tempo()
    vez, lista = {}, []
    for s in T["sons"]:
        k = vez.get(s["nome"], 0)
        vez[s["nome"]] = k + 1
        lista.append((s, k))
    falta = sorted({s["nome"] for s, _ in lista} - set(EF))
    assert not falta, f"efeitos sem som: {falta}"
    with ProcessPoolExecutor(4) as ex:
        sons = list(ex.map(faz, [(s["nome"], k) for s, k in lista], chunksize=4))
    y = np.zeros((int((T["duracao"] + 0.01) * SR), 2))
    for (s, _), x in zip(lista, sons):
        poe(y, x, s["t"], s["vol"], s["pan"])
    y = y[: int(T["duracao"] * SR)]
    grava(BUILD / "efeitos.wav", y)
    print(f"build/efeitos.wav  {len(lista)} efeitos ({len(vez)} sons diferentes)  pico {np.abs(y).max():.2f}")


if __name__ == "__main__":
    main()
