"""Trilha provisória do vídeo (1:30), sintetizada do zero: original e livre de direitos.

Sincronizada com as tomadas (ver cena/tomadas.py) e com eventos exportados da cena
(eventos_10.json: horários dos 6 tiros de canhão e das explosões dos fogos).
Saída: build/trilha.wav (48 kHz, estéreo). Uso: python trilha.py
"""
import json, os
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

AQUI = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 90.0
N = int(SR * DUR)
rng = np.random.default_rng(2034)
MIX = np.zeros((2, N), np.float32)
REV = np.zeros((2, N), np.float32)  # envio para o reverb do estádio


# ------------------------------------------------------------------ utilidades
def tt(d):
    return np.arange(int(d * SR), dtype=np.float32) / SR


def ruido(d):
    return rng.standard_normal(int(d * SR)).astype(np.float32)


def filtro(x, tipo, f, ordem=2):
    if tipo == "bp":
        sos = butter(ordem, [f[0] / (SR / 2), min(f[1] / (SR / 2), 0.99)], "bandpass", output="sos")
    else:
        sos = butter(ordem, min(f / (SR / 2), 0.99), {"lp": "lowpass", "hp": "highpass"}[tipo], output="sos")
    return sosfilt(sos, x).astype(np.float32)


def env(d, ataque=0.005, tau=0.3, sustain=None):
    t = tt(d)
    e = np.minimum(1.0, t / max(ataque, 1e-4))
    if sustain is None:
        e *= np.exp(-np.maximum(0, t - ataque) / tau)
    else:  # segura e solta no fim
        e *= np.clip((d - t) / max(tau, 1e-3), 0, 1)
    return e.astype(np.float32)


def serra(f, t, fase=0.0):
    return (2.0 * ((f * t + fase) % 1.0) - 1.0).astype(np.float32)


def por(sig, t0, pan=0.0, g=1.0, rev=0.15):
    """Coloca um som mono (ou estéreo 2xN) na mixagem no tempo t0 (s), com pan de -1 a 1."""
    i = int(round(t0 * SR))
    if i >= N or g == 0:
        return
    if i < 0:
        sig = sig[..., -i:]
        i = 0
    if sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        sig = np.stack([sig * np.cos(a), sig * np.sin(a)])
    n = min(sig.shape[1], N - i)
    MIX[:, i:i + n] += sig[:, :n] * g
    REV[:, i:i + n] += sig[:, :n] * g * rev


def hz(nota):
    """'E2', 'F#4', 'Bb3' -> frequência."""
    nomes = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    n = nomes[nota[0]]
    k = 1
    if nota[1] in "#b":
        n += 1 if nota[1] == "#" else -1
        k = 2
    oit = int(nota[k:])
    return 440.0 * 2 ** ((n + 12 * (oit + 1) - 69) / 12)


# ------------------------------------------------------------------ bateria
def bumbo(g=1.0):
    t = tt(0.5)
    f = 46 + 95 * np.exp(-t / 0.035)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2)
    s[:240] += filtro(ruido(0.005), "hp", 2000) * 0.5
    return (s * g).astype(np.float32)


def caixa(gated=False):
    d = 0.5 if gated else 0.3
    t = tt(d)
    s = filtro(ruido(d), "bp", (1400, 7500)) * np.exp(-t / 0.11) * 1.1
    s += np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.06) * 0.7
    if gated:  # caixa anos 80: cauda cortada seca
        cauda = filtro(ruido(d), "bp", (600, 5000)) * 0.45 * (t < 0.24)
        s += cauda * np.minimum(1, t / 0.01)
    return s.astype(np.float32)


def chimbal(aberto=False):
    d = 0.35 if aberto else 0.08
    t = tt(d)
    return (filtro(ruido(d), "hp", 7000) * np.exp(-t / (0.12 if aberto else 0.03)) * 0.5).astype(np.float32)


def prato(d=2.2):
    t = tt(d)
    s = filtro(ruido(d), "hp", 3500) * np.exp(-t / 0.8) * 0.55
    for f in (3150, 4420, 5870, 7310):
        s += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / 0.5) * 0.05
    return s.astype(np.float32)


def tom(f0):
    t = tt(0.6)
    f = f0 * (1 + 0.5 * np.exp(-t / 0.05))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.25)).astype(np.float32)


# ------------------------------------------------------------------ instrumentos
def guitarra(raiz, d, abafado=False, g=1.0):
    """Power chord distorcido (fundamental, quinta, oitava)."""
    t = tt(d + 0.05)
    s = np.zeros_like(t)
    for mult, a in ((1.0, 1.0), (1.4983, 0.8), (2.0, 0.55)):
        for det in (-0.0018, 0.0021):
            s += serra(raiz * mult * (1 + det), t, rng.uniform()) * a
    s = np.tanh(s * (5.0 if abafado else 9.0))
    s = filtro(filtro(s, "lp", 1700 if abafado else 4800, 4), "hp", 95)
    e = env(d + 0.05, 0.004, 0.09 if abafado else 0.06, sustain=None if abafado else True)
    return (s * e * 0.32 * g).astype(np.float32)


def baixo(f, d, g=1.0):
    t = tt(d)
    s = filtro(serra(f, t), "lp", 900, 2) * 0.7 + np.sin(2 * np.pi * f * t) * 0.6
    return (np.tanh(s * 1.5) * env(d, 0.004, 0.05, sustain=True) * 0.55 * g).astype(np.float32)


def violino(f, d, g=1.0):
    t = tt(d)
    vib = 1 + 0.0045 * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1, t / 0.4)
    s = np.zeros_like(t)
    for det in (-0.004, 0.0, 0.0035):
        s += serra(1.0, np.cumsum(f * vib * (1 + det)) / SR, rng.uniform())
    s = filtro(filtro(s, "lp", 3800, 2), "hp", 250)
    s += filtro(s, "bp", (2500, 3300)) * 0.8
    return (s * env(d, 0.18, 0.25, sustain=True) * 0.13 * g).astype(np.float32)


def supersaw(f, d, g=1.0, corte=2600, tau=0.12):
    t = tt(d)
    s = np.zeros_like(t)
    for det in np.linspace(-0.012, 0.012, 7):
        s += serra(f * (1 + det), t, rng.uniform())
    s = filtro(s, "lp", corte, 2)
    return (s * env(d, 0.003, tau) * 0.09 * g).astype(np.float32)


def metais(f, d, g=1.0):
    """Metais sintéticos anos 80: ataque brilhante que escurece."""
    t = tt(d)
    s = np.zeros_like(t)
    for det in (-0.003, 0.003):
        s += serra(f * (1 + det), t) + serra(f * 2 * (1 + det), t) * 0.4
    brilho = filtro(s, "lp", 3500, 2) * np.exp(-t / 0.12)
    corpo = filtro(s, "lp", 900, 2)
    return ((brilho + corpo) * env(d, 0.02, 0.2, sustain=True) * 0.16 * g).astype(np.float32)


def coro(f, d, g=1.0):
    """Coro sintético ('aah')."""
    t = tt(d)
    s = np.zeros_like(t)
    for det in (-0.006, -0.002, 0.003, 0.007):
        vib = 1 + 0.003 * np.sin(2 * np.pi * (5.0 + det * 100) * t)
        s += serra(1.0, np.cumsum(f * (1 + det) * vib) / SR, rng.uniform())
    v = filtro(s, "bp", (600, 900)) * 1.0 + filtro(s, "bp", (1050, 1350)) * 0.6 + filtro(s, "bp", (2400, 2900)) * 0.25
    return (v * env(d, 0.5, 0.6, sustain=True) * 0.22 * g).astype(np.float32)


def orgao(f, d, g=1.0):
    t = tt(d)
    s = np.zeros_like(t)
    for mult, a in ((0.5, 0.5), (1, 1), (2, 0.6), (3, 0.35), (4, 0.3), (6, 0.15), (8, 0.12)):
        s += np.sin(2 * np.pi * f * mult * t) * a
    s *= 1 + 0.12 * np.sin(2 * np.pi * 6.2 * t)
    return (s * env(d, 0.06, 0.4, sustain=True) * 0.07 * g).astype(np.float32)


def sino(f, d=7.0, g=1.0):
    """Sino de igreja: parciais inarmônicas (hum, prime, terça, quinta, nominal...)."""
    t = tt(d)
    s = np.zeros_like(t)
    parciais = ((0.5, 0.55, 1.0), (1.0, 0.8, 0.8), (1.183, 0.65, 0.55), (1.506, 0.35, 0.45), (2.0, 0.9, 0.4),
                (2.514, 0.3, 0.22), (2.662, 0.22, 0.18), (3.011, 0.2, 0.14), (4.166, 0.12, 0.08), (5.433, 0.08, 0.05))
    for r, a, k in parciais:
        for bat in (-0.25, 0.25):  # batimento lento
            s += np.sin(2 * np.pi * (f * r + bat) * t + rng.uniform(0, 6)) * a * 0.5 * np.exp(-t / (d * k))
    golpe = filtro(ruido(0.04), "bp", (900, 5000)) * np.exp(-tt(0.04) / 0.01)
    s[:len(golpe)] += golpe * 0.8
    return (s * 0.16 * g).astype(np.float32)


# ------------------------------------------------------------------ efeitos
def multidao(d, g=1.0, animo=0.5):
    t = tt(d)
    s = np.zeros_like(t)
    for k in range(24):  # muitas "vozes": ruído com cara de fala, ligando e desligando em sílabas
        sil = rng.uniform(3.0, 7.0)
        pts = np.arange(0, d + 1, 1 / sil)
        sil_env = np.interp(t, pts, (rng.uniform(0, 1, len(pts)) > 0.35) * rng.uniform(0.4, 1, len(pts)))
        sil_env = filtro(sil_env.astype(np.float32), "lp", 14, 1)
        fc = rng.uniform(450, 1100)
        voz = filtro(ruido(d), "bp", (fc * 0.6, fc * 2.6)) + filtro(ruido(d), "bp", (fc * 2.2, fc * 3.0)) * 0.4
        s += voz * np.clip(sil_env, 0, 1) * rng.uniform(0.5, 1.0)
    s *= 0.07
    # gritos ("uhuu") espalhados
    for _ in range(int(d * 6 * animo)):
        t0 = rng.uniform(0, d - 0.8)
        dd = rng.uniform(0.3, 0.8)
        tg = tt(dd)
        f = rng.uniform(380, 900) * (1 + 0.25 * np.sin(np.pi * tg / dd))
        grito = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tg / dd) ** 2
        grito = filtro(grito + filtro(ruido(dd), "bp", (700, 2500)) * 0.3, "lp", 3000) * 0.05
        i = int(t0 * SR)
        s[i:i + len(grito)] += grito[: len(s) - i]
    return (s * g).astype(np.float32)


def vento(d, g=1.0):
    t = tt(d)
    lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t) * np.sin(2 * np.pi * 0.071 * t + 1)
    s = filtro(ruido(d), "lp", 500, 2) * 0.6 + filtro(ruido(d), "bp", (900, 1400)) * 0.08
    return (s * lfo * g).astype(np.float32)


def portao(g=1.0):
    t = tt(2.0)
    s = np.zeros_like(t)
    for f, a, k in ((180, 1, 0.5), (463, 0.7, 0.35), (1130, 0.45, 0.2), (1870, 0.3, 0.12), (2950, 0.2, 0.08)):
        s += np.sin(2 * np.pi * f * t) * a * np.exp(-t / k)
    s[:2400] += filtro(ruido(0.05), "bp", (300, 4000)) * 1.2
    rangido = filtro(serra(1.0, np.cumsum(60 + 25 * np.sin(2 * np.pi * 1.3 * t)) / SR), "bp", (300, 1800)) * 0.15
    return ((s * 0.25 + rangido * np.exp(-t / 0.9)) * g).astype(np.float32)


def apito(d, g=1.0, longe=False):
    t = tt(d)
    glide = 1 - 0.035 * np.exp(-t / 0.18)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 6.0 * t)
    s = np.zeros_like(t)
    for f, a in ((466, 1.0), (587, 0.8), (698, 0.65), (932, 0.25)):
        s += np.sin(2 * np.pi * np.cumsum(f * glide * vib) / SR) * a
        s += filtro(ruido(d), "bp", (f * 0.97, f * 1.03)) * a * 1.5
    s = s * env(d, 0.08, 0.35, sustain=True) * 0.18
    if longe:
        s = filtro(s, "lp", 1800)
    return (s * g).astype(np.float32)


def bafo(g=1.0):
    """Baforada do vapor (o 'tchu' da locomotiva)."""
    t = tt(0.25)
    s = filtro(ruido(0.25), "bp", (180, 2200)) * np.exp(-t / 0.07) + np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.05) * 0.6
    return (s * 0.45 * g).astype(np.float32)


def trilho(g=1.0):
    t = tt(0.3)
    um = filtro(ruido(0.3), "hp", 1500) * np.exp(-t / 0.012) + np.sin(2 * np.pi * 2300 * t) * np.exp(-t / 0.03) * 0.3
    s = um.copy()
    k = int(0.11 * SR)
    s[k:] += um[:-k] * 0.8
    return (s * 0.3 * g).astype(np.float32)


def explosao(g=1.0):
    d = 4.0
    t = tt(d)
    f = 24 + 50 * np.exp(-t / 0.25)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.2)
    grave = filtro(ruido(d), "lp", 260, 4) * np.exp(-t / 1.0) * 2.0
    estalo = filtro(ruido(d), "bp", (500, 5000)) * np.exp(-t / 0.18) * 1.4
    s = boom + grave + estalo
    for _ in range(90):  # pedaços de telão caindo
        t0 = rng.uniform(0.05, 3.2) ** 1.3
        dd = rng.uniform(0.02, 0.08)
        p = filtro(ruido(dd), "bp", (rng.uniform(800, 2500), rng.uniform(3000, 9000))) * np.exp(-tt(dd) / (dd / 3))
        i = int(t0 * SR)
        if i + len(p) < len(s):
            s[i:i + len(p)] += p * rng.uniform(0.2, 0.7) * np.exp(-t0 / 1.6)
    return (np.tanh(s * 0.8) * g).astype(np.float32)


def labareda(d=0.9, g=1.0):
    t = tt(d)
    e = np.sin(np.pi * np.minimum(1, t / d)) ** 1.5
    s = filtro(ruido(d), "bp", (120, 1400)) * e * 0.8 + filtro(ruido(d), "lp", 150) * e * 0.8
    return (s * g).astype(np.float32)


def canhao(g=1.0):
    d = 2.5
    t = tt(d)
    estalo = filtro(ruido(d), "hp", 600) * np.exp(-t / 0.006) * 2.5
    boom = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-t / 0.06)) / SR) * np.exp(-t / 0.7) * 1.4
    grave = filtro(ruido(d), "lp", 400, 4) * np.exp(-t / 0.5) * 2.2
    s = np.tanh((estalo + boom + grave) * 0.9)
    eco = np.zeros_like(s)
    for atraso, a in ((0.42, 0.35), (1.05, 0.18)):  # eco nas arquibancadas
        k = int(atraso * SR)
        eco[k:] += filtro(s, "lp", 1200)[:-k] * a
    return ((s + eco) * g).astype(np.float32)


def estouro(salgueiro=False, g=1.0):
    d = 2.6
    t = tt(d)
    s = filtro(ruido(d), "hp", 300) * np.exp(-t / 0.01) * 1.5
    s += filtro(ruido(d), "lp", 220, 2) * np.exp(-t / 0.35) * 1.8
    n = 160 if salgueiro else 40
    for _ in range(n):  # crepitar
        t0 = rng.uniform(0.15, 2.3 if salgueiro else 1.0)
        i = int(t0 * SR)
        c = filtro(ruido(0.01), "hp", 2500) * np.exp(-tt(0.01) / 0.002)
        s[i:i + len(c)] += c * rng.uniform(0.1, 0.4)
    return (s * g).astype(np.float32)


def lancamento(g=1.0, assobio=False):
    d = 2.0
    t = tt(d)
    s = filtro(ruido(d), "lp", 300) * np.exp(-t / 0.05) * 1.2
    if assobio:
        f = 900 + 1800 * np.minimum(1, t / 1.6)
        s += np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.08 * env(d, 0.05, 0.3, sustain=True)
    return (s * g).astype(np.float32)


def subida_ruido(d, g=1.0):
    """'Riser': ruído que sobe e cresce até o impacto."""
    t = tt(d)
    s = np.zeros_like(t)
    partes = 12
    for k in range(partes):
        a, b = int(k * len(t) / partes), int((k + 1) * len(t) / partes)
        fc = 300 * 2 ** (k / partes * 4.5)
        s[a:b] = filtro(ruido(d), "bp", (fc * 0.7, fc * 1.4))[a:b]
    s *= (t / d) ** 2
    tom_sobe = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (2 * t / d)) / SR) * (t / d) ** 2 * 0.25
    return ((s * 0.7 + tom_sobe) * g).astype(np.float32)


def passagem(d=0.8, g=1.0):
    """'Whoosh' de transição."""
    t = tt(d)
    e = np.sin(np.pi * t / d) ** 2
    return (filtro(ruido(d), "bp", (400, 3500)) * e * 0.5 * g).astype(np.float32)


def brilho(d=3.0, g=1.0):
    t = tt(d)
    s = np.zeros_like(t)
    for f in (1975.5, 2637, 3136, 3951, 5274):
        s += np.sin(2 * np.pi * f * t) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(3, 7) * t))
    return (s * env(d, 0.6, 1.2, sustain=True) * 0.025 * g).astype(np.float32)


# ------------------------------------------------------------------ cenas
def cena_intro():
    por(vento(14.0, 0.5), 0.0, 0, 1, 0.1)
    por(sino(hz("E3"), 9.0, 1.2), 0.55, 0, 1, 0.5)
    por(sino(hz("E3"), 8.0, 0.8), 3.05, 0, 1, 0.5)
    por(coro(hz("E3"), 6.5, 0.6), 0.6, -0.3, 1, 0.4)
    por(coro(hz("B3"), 6.5, 0.45), 0.6, 0.3, 1, 0.4)
    por(brilho(3.5, 0.8), 3.0, 0, 1, 0.3)


def cena_portoes():
    por(portao(1.0), 7.35, 0.2, 1, 0.3)
    m = multidao(7.6, 1.0, 1.2)
    m *= np.minimum(1, tt(7.6) / 0.6) * np.clip((7.6 - tt(7.6)) / 1.0, 0.3, 1)
    por(m, 7.3, 0, 1.1, 0.15)
    pisadas = filtro(ruido(7.0), "lp", 120, 2) * 0.5
    por(pisadas * np.minimum(1, tt(7.0) / 1.0), 7.5, 0, 1, 0.05)


def cena_dia():
    por(passagem(1.0), 13.6, 0, 1, 0.2)
    # shows de abertura ao longe, abafados e acelerados
    bpm = 168
    b = 60 / bpm
    loop = np.zeros(int(10.0 * SR), np.float32)
    k = 0
    while k * b < 10.0:
        i = int(k * b * SR)
        for sig in ([bumbo(1.0)] if k % 2 == 0 else [caixa()]) + [baixo(hz(("E2", "E2", "G2", "A2")[(k // 4) % 4]), b * 0.9, 0.8)]:
            loop[i:i + len(sig)] += sig[: len(loop) - i]
        k += 1
    loop = filtro(loop, "lp", 700, 4) * 0.35
    loop *= np.minimum(1, tt(10.0) / 1.0) * np.clip((10.0 - tt(10.0)) / 1.0, 0, 1)
    por(loop, 14.0, 0.1, 1, 0.6)
    m = multidao(10.5, 0.6, 0.4)
    por(m * np.minimum(1, tt(10.5) / 1.0), 14.0, 0, 1, 0.2)


def cena_2125():
    m = multidao(6.0, 1.0, 1.0)
    curva = np.interp(tt(6.0), [0, 0.9, 1.1, 2.0, 4.0, 6.0], [0.5, 0.5, 1.6, 1.4, 0.45, 0.35])
    por(m * curva, 24.0, 0, 1.2, 0.2)
    clique = filtro(ruido(0.2), "lp", 200) * np.exp(-tt(0.2) / 0.05) * 2.0  # luzes do estádio desligando
    por(clique, 25.0, 0, 1, 0.6)
    por(apito(2.2, 0.55, longe=True), 28.1, -0.4, 1, 0.7)


def cena_trem():
    t0, t1 = 30.0, 40.75
    # baforadas e trilhos
    k, t = 0, t0
    while t < t1:
        por(bafo(0.9 if k % 4 == 0 else 0.55), t, 0.2 * np.sin(k), 1, 0.08)
        t += 1 / 7.0
        k += 1
    t = t0 + 0.2
    while t < t1:
        por(trilho(0.8), t, 0.3, 1, 0.05)
        t += 0.62
    rugido = filtro(ruido(t1 - t0), "lp", 400, 2) * 0.45 + filtro(ruido(t1 - t0), "hp", 3500) * 0.06
    por(rugido * np.minimum(1, tt(t1 - t0) / 1.5), t0, 0, 1, 0.1)
    por(apito(2.4, 1.0), 30.5, 0.1, 1, 0.4)
    por(apito(1.6, 1.0), 35.9, 0.1, 1, 0.4)
    # música começa a crescer debaixo do trem (132 bpm, alinhada com o impacto)
    b = 60 / 132
    k = -21
    while True:
        tb = 40.75 + k * b
        if tb >= 40.75:
            break
        if tb > 31.0:
            por(baixo(hz("E1"), b * 0.5, 0.8), tb, 0, 1, 0.05)
            por(baixo(hz("E1"), b * 0.5, 0.6), tb + b / 2, 0, 1, 0.05)
            if k % 2 == 0:
                por(tom(70) * 0.7, tb, 0, 1, 0.2)
        k += 1
    # caixa acelerando até o impacto
    t = 38.6
    passo = 0.22
    while t < 40.7:
        por(caixa() * (0.25 + 0.6 * (t - 38.6) / 2.1), t, 0, 1, 0.2)
        passo = max(0.055, passo * 0.9)
        t += passo
    por(subida_ruido(3.2, 0.9), 40.75 - 3.2, 0, 1, 0.3)


def riff_trem():
    """Rock Of In Train: 40,75 s até 56 s."""
    b = 60 / 132
    T0, T1 = 40.75, 56.0
    padrao = ["E", "E", None, "E", "G", "E", "A", "E", "E", "E", None, "E", "C", "B", "A", "G"]
    raizes = {"E": hz("E2"), "G": hz("G2"), "A": hz("A2"), "C": hz("C3"), "B": hz("B2")}
    k = 0
    while T0 + k * b / 2 < T1:
        t = T0 + k * b / 2
        n = padrao[k % 16]
        if n:
            abaf = n == "E" and k % 16 not in (0, 8)
            por(guitarra(raizes[n], b / 2 * (0.9 if abaf else 1.0), abaf), t, -0.35, 1, 0.08)
            por(guitarra(raizes[n] * 1.003, b / 2 * (0.9 if abaf else 1.0), abaf), t + 0.012, 0.35, 1, 0.08)
            por(baixo(raizes[n] / 2, b / 2 * 0.9), t, 0, 1, 0.03)
        k += 1
    # bateria
    k = 0
    while T0 + k * b < T1:
        t = T0 + k * b
        tempo = k % 4
        if tempo in (0, 2):
            por(bumbo(1.0), t, 0, 1, 0.05)
        if tempo == 2:
            por(bumbo(0.8), t + b / 2, 0, 1, 0.05)
        if tempo in (1, 3):
            por(caixa(), t, 0, 1, 0.3)
        por(chimbal(), t, 0.3, 1, 0.05)
        por(chimbal() * 0.6, t + b / 2, 0.3, 1, 0.05)
        if k % 16 == 0:
            por(prato(), t, -0.2, 1, 0.3)
        k += 1
    # labaredas no 1º tempo de cada compasso das tomadas 07b e 07e (casando com a imagem)
    for i in range(30):
        t = T0 + i * 4 * b
        if 48.0 <= t < 50.0 or 54.0 <= t < 56.0:
            por(labareda(0.9, 0.7), t - 0.05, -0.7, 1, 0.2)
            por(labareda(0.9, 0.7), t - 0.05, 0.7, 1, 0.2)
    # violinos (à esquerda do palco) e teclados a partir das 46 s
    frase = [("B4", "G4", 2), ("A4", "F#4", 2), ("G4", "E4", 2), ("F#4", "D4", 1), ("B4", "G4", 1), ("E5", "B4", 2)]
    t = 46.2
    for alto, baixo_n, comp in frase:
        dd = comp * 4 * b / 2
        if t >= T1:
            break
        dd = min(dd, T1 - t + 0.3)
        por(violino(hz(alto), dd, 1.0), t, -0.6, 1, 0.35)
        por(violino(hz(baixo_n), dd, 0.8), t, -0.45, 1, 0.35)
        t += dd
    por(supersaw(hz("E3"), 15.0, 0.5, corte=1200, tau=4.0), T0, 0.2, 1, 0.3)


def unexpectanse():
    """3ª mais tocada, estilo 2010: 140 bpm, arpejo de sintetizador e 'pump'."""
    T0, T1 = 56.0, 64.0
    b = 60 / 140
    por(passagem(0.9), T0 - 0.6, 0, 1, 0.3)
    por(prato(), T0, 0, 1, 0.3)
    acordes = [("E3", "G3", "B3"), ("C3", "E3", "G3"), ("G3", "B3", "D4"), ("D3", "F#3", "A3")]
    k = 0
    while T0 + k * b / 4 < T1:
        t = T0 + k * b / 4
        c = acordes[(k // 16) % 4]
        nota = hz(c[(k % 3)]) * (2 if (k // 3) % 2 else 1) * 2
        por(supersaw(nota, b / 4 * 1.6, 0.75, corte=3200, tau=0.08), t, 0.4 * np.sin(k * 0.7), 1, 0.25)
        k += 1
    k = 0
    while T0 + k * b < T1:
        t = T0 + k * b
        por(bumbo(1.1), t, 0, 1, 0.05)
        if k % 2 == 1:
            por(caixa(), t, 0, 1, 0.3)
        por(chimbal(aberto=True) * 0.7, t + b / 2, 0.25, 1, 0.1)
        c = acordes[(k // 4) % 4]
        por(baixo(hz(c[0]) / 2, b * 0.45), t + b / 2, 0, 1, 0.03)
        por(baixo(hz(c[0]) / 4, b * 0.45, 0.8), t, 0, 1, 0.03)
        k += 1
    # pad com 'pump' de sidechain
    t = tt(T1 - T0)
    pump = 1 - 0.65 * np.exp(-((t % b) / 0.09))
    pad = np.zeros_like(t)
    for comp in range(5):
        c = acordes[comp % 4]
        a, bb = int(comp * 4 * b * SR), int(min(len(t), (comp + 1) * 4 * b * SR))
        if a >= len(t):
            break
        for n in c:
            pad[a:bb] += supersaw(hz(n), (bb - a) / SR, 0.6, corte=1800, tau=10.0)[: bb - a]
    por(pad * pump, T0, 0, 1, 0.4)
    for z in (57.3, 59.1, 61.0, 62.6):  # 'zap' dos lasers
        tz = tt(0.25)
        zap = np.sin(2 * np.pi * np.cumsum(3500 * np.exp(-tz / 0.06) + 250) / SR) * np.exp(-tz / 0.1) * 0.06
        por(zap.astype(np.float32), z, rng.uniform(-0.6, 0.6), 1, 0.4)


def wars():
    """2ª mais tocada, estilo 1984: marcial, 120 bpm, caixa com reverb cortado e metais."""
    T0, T1 = 64.0, 72.0
    b = 0.5
    por(passagem(0.9), T0 - 0.6, 0, 1, 0.3)
    por(prato(), T0, 0, 1, 0.3)
    k = 0
    while T0 + k * b / 4 < T1:  # caixa marcial em semicolcheias
        t = T0 + k * b / 4
        acento = 1.0 if k % 4 == 0 else 0.35
        if (k // 4) % 4 in (1, 3) and k % 4 == 0:
            por(caixa(gated=True) * 1.1, t, 0, 1, 0.5)
        elif (k // 16) % 2 == 1 or k % 2 == 0:
            por(caixa() * 0.35 * acento, t, -0.15, 1, 0.15)
        k += 1
    k = 0
    while T0 + k * b < T1:
        t = T0 + k * b
        if k % 2 == 0:
            por(bumbo(1.1), t, 0, 1, 0.05)
            por(tom(85) * 0.8, t, -0.3, 1, 0.3)
        por(baixo(hz("E1"), b * 0.45), t, 0, 1, 0.03)
        por(baixo(hz("E1"), b * 0.45, 0.7), t + b / 2, 0, 1, 0.03)
        k += 1
    for i, (n1, n2) in enumerate([("E3", "B3"), ("D3", "A3"), ("C3", "G3"), ("B2", "F#3")]):
        t = T0 + i * 2.0
        por(metais(hz(n1), 1.6, 1.0), t, -0.25, 1, 0.4)
        por(metais(hz(n2), 1.6, 0.9), t, 0.25, 1, 0.4)
        por(guitarra(hz(n1) / 2, 1.9, False, 0.8), t, -0.4, 1, 0.1)
        por(guitarra(hz(n1) / 2 * 1.003, 1.9, False, 0.8), t + 0.01, 0.4, 1, 0.1)
    for s in range(8):  # labareda a cada segundo (torre esquerda forte, direita fraca)
        por(labareda(0.8, 0.8), T0 + s - 0.03, -0.75, 1, 0.2)
        por(labareda(0.8, 0.3), T0 + s - 0.03, 0.75, 1, 0.2)


def its_my_mind():
    """1ª mais tocada: sinos, coro, órgão, 6 canhões e fogos."""
    T0, T1 = 72.0, 84.0
    b = 0.6
    por(passagem(1.0), T0 - 0.7, 0, 1, 0.3)
    progr = [("E3", "G3", "B3", "E2"), ("C3", "E3", "G3", "C2"), ("A2", "C3", "E3", "A1"), ("B2", "D#3", "F#3", "B1"), ("E3", "G3", "B3", "E2")]
    for i, c in enumerate(progr):
        t = T0 + i * 4 * b
        if t >= T1:
            break
        dd = min(4 * b + 0.2, T1 - t + 0.3)
        for n in c[:3]:
            por(coro(hz(n), dd, 0.9), t, rng.uniform(-0.5, 0.5), 1, 0.6)
            por(orgao(hz(n), dd, 0.9), t, 0, 1, 0.5)
        por(guitarra(hz(c[3]), dd, False, 0.7), t, -0.4, 1, 0.15)
        por(guitarra(hz(c[3]) * 1.003, dd, False, 0.7), t + 0.01, 0.4, 1, 0.15)
        por(baixo(hz(c[3]) / 2 if hz(c[3]) > 60 else hz(c[3]), dd), t, 0, 1, 0.05)
        por(violino(hz(c[2]) * 2, dd, 0.9), t, -0.6, 1, 0.4)
    k = 0
    while T0 + k * b < T1:
        t = T0 + k * b
        if k % 4 == 0:
            por(bumbo(1.2), t, 0, 1, 0.1)
            por(prato(2.5) * 0.8, t, -0.2, 1, 0.4)
        if k % 4 == 2:
            por(caixa(gated=True), t, 0, 1, 0.6)
        if t > 76.8 and k % 2 == 1:
            por(tom(65) * 0.9, t, 0.3, 1, 0.3)
        k += 1
    # final: acorde que fica soando
    for n in ("E2", "B2", "E3", "G3", "B3", "F#4"):
        por(coro(hz(n), 6.5, 0.8), 84.0, rng.uniform(-0.5, 0.5), 1, 0.7)
        por(orgao(hz(n), 6.0, 0.7), 84.0, 0, 1, 0.6)
    por(guitarra(hz("E2"), 5.5, False, 0.8), 84.0, -0.4, 1, 0.3)
    por(guitarra(hz("E2") * 1.003, 5.5, False, 0.8), 84.01, 0.4, 1, 0.3)
    por(prato(4.0), 84.0, 0, 1, 0.5)
    por(bumbo(1.3), 84.0, 0, 1, 0.2)


def sinos_its_my_mind():
    """Os 5 sinos balançam (do menor ao maior) e batem nos extremos, como na imagem."""
    sinos = [(-7.4, 0.62, "B3"), (-3.95, 0.82, "G3"), (0.0, 1.0, "E3"), (3.95, 0.82, "A3"), (7.4, 0.62, "D4")]
    ordem = (0, 4, 1, 3, 2)

    def batidas(inicio, amp, t_ini, t_fim):
        for k, i in enumerate(ordem):
            x, e, nota = sinos[i]
            T = 1.3 + 0.9 * e
            n = 0
            while True:
                a = T / 4 + n * T / 2
                tb = inicio + k * 0.35 + a
                n += 1
                if tb >= t_fim:
                    break
                if tb < t_ini:
                    continue
                forca = amp * min(1.0, a / 0.6)
                por(sino(hz(nota), 5.5 + 2.5 * e, 0.55 * forca * (0.8 + 0.4 * e)), tb, x / 10, 1, 0.45)

    batidas(72.2, 1.0, 72.0, 84.0)
    batidas(78.0, 0.5, 84.0, 86.0)
    por(sino(hz("E3"), 9.0, 1.3), 86.05, 0, 1, 0.6)  # última badalada no logo


def canhoes_e_fogos(ev):
    for i, t in enumerate(ev["tiros"]):
        x = -6.25 + 2.5 * i
        por(canhao(1.1), t, x / 12, 1, 0.35)
    for k, (tb, pos, en) in enumerate(ev["fogos"]):
        x, y, z = pos
        alto = en > 1e5
        atraso = 0.12 + (0.25 if alto else 0.1)
        sub = 1.6 + z / 120
        por(lancamento(0.25 if alto else 0.18, assobio=(k % 3 == 0)), tb - sub, x / 40, 1, 0.3)
        por(estouro(salgueiro=(k % 4 == 1), g=0.8 if alto else 0.5), tb + atraso, float(np.clip(x / 35, -0.8, 0.8)), 1, 0.4)
    # público vibrando nos canhões e nos fogos
    m = multidao(14.0, 1.0, 1.4)
    curva = np.interp(tt(14.0), [0, 4.5, 5.5, 8.0, 12.0, 14.0], [0.5, 0.6, 1.3, 1.5, 1.3, 0.6])
    por(m * curva, 76.0, 0, 1.0, 0.2)


def publico_no_show():
    m = multidao(35.5, 1.0, 0.8)
    curva = np.interp(tt(35.5), [0, 0.3, 2.5, 15.0, 16.0, 23.0, 24.0, 31.0, 35.5], [0.3, 1.6, 0.6, 0.6, 1.0, 0.6, 1.0, 0.6, 0.6])
    por(m * curva, 40.6, 0, 0.8, 0.2)
    m = multidao(6.0, 1.0, 0.5)
    por(m * np.interp(tt(6.0), [0, 2, 6], [0.25, 0.3, 0.6]), 30.0, 0, 0.7, 0.2)


# ------------------------------------------------------------------ montagem
def reverb_estadio(x):
    d = 2.8
    t = tt(d)
    ir = np.zeros((2, len(t)), np.float32)
    for c in range(2):
        r = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t / 0.65)
        r = filtro(r, "lp", 5000)
        r[: int(0.03 * SR)] = 0  # pré-atraso
        ir[c] = r / np.sqrt(np.sum(r ** 2))
    return np.stack([fftconvolve(x[c], ir[c])[:N] for c in range(2)]).astype(np.float32)


def main():
    ev = json.load(open(os.path.join(AQUI, "eventos_10.json")))
    cena_intro()
    cena_portoes()
    cena_dia()
    cena_2125()
    cena_trem()
    por(explosao(1.6), 40.75, 0, 1, 0.5)
    por(labareda(1.5, 1.2), 40.75, -0.8, 1, 0.3)
    por(labareda(1.5, 1.2), 40.75, 0.8, 1, 0.3)
    por(prato(3.0), 40.75, 0, 1, 0.4)
    riff_trem()
    unexpectanse()
    wars()
    its_my_mind()
    sinos_its_my_mind()
    canhoes_e_fogos(ev)
    publico_no_show()
    por(brilho(3.5, 1.2), 86.2, 0, 1, 0.5)
    mix = MIX + reverb_estadio(REV) * 0.9
    mix = filtro(mix, "hp", 25)
    t = np.arange(N) / SR
    # volume por trecho: o começo (ambiente) não pode ficar sumido perto do show
    pts = [(0, 6), (3.5, 6), (10.5, 10), (19, 6), (27, 9), (35, 4), (40.3, 2), (41.2, 0), (90, 0)]
    mix *= (10 ** (np.interp(t, [p[0] for p in pts], [p[1] for p in pts]) / 20)).astype(np.float32)
    # entrada e saída suaves
    mix *= np.clip(t / 0.4, 0, 1) * np.clip((DUR - t) / 2.5, 0, 1)
    mix /= np.max(np.abs(mix)) + 1e-9
    mix = np.tanh(mix * 1.6) / np.tanh(1.6)  # limitador suave
    from scipy.io import wavfile
    os.makedirs(os.path.join(AQUI, "build"), exist_ok=True)
    saida = os.path.join(AQUI, "build", "trilha_bruta.wav")
    wavfile.write(saida, SR, (mix.T * 0.89 * 32767).astype(np.int16))
    print("trilha:", saida)
    for a, b, nome in ((0, 7, "amanhecer"), (7, 14, "portões"), (14, 24, "dia"), (24, 30, "21:25"), (30, 40.7, "trem"),
                       (40.7, 46, "explosão"), (46, 56, "banda"), (56, 64, "3º"), (64, 72, "2º"), (72, 84, "1º"), (84, 90, "final")):
        seg = mix[:, int(a * SR):int(b * SR)]
        print(f"  {nome:10s} rms {20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9):6.1f} dB  pico {20 * np.log10(np.max(np.abs(seg)) + 1e-9):5.1f} dB")


if __name__ == "__main__":
    main()
