"""Trilha do vídeo "Plano dos Sonhos 2027": música original sintetizada (livre de direitos),
efeitos sonoros sincronizados com a tela e a narração, com a música abaixando quando a voz fala.

Uso: python3 audio_mix.py   -> build/audio/mix.wav (48 kHz, estéreo, float)
Lê timeline.json (a mesma linha do tempo do vídeo) e build/voz/*.wav (narração do Kokoro).

Música: lo-fi a ~96 BPM em Fá maior (Fmaj7 - Am7 - Dm9 - Bbmaj7), com piano elétrico (FM),
pad, baixo, bateria com swing, kalimba e reverb de convolução. O grid de compassos começa
em 14,6 s (entra a batida) e é ajustado para o compasso cair exatamente em 124,1 s ("UM PLANO.").
"""
import json
import math
import pathlib

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d

AQUI = pathlib.Path(__file__).parent
BUILD = AQUI / "build"
TL = json.loads((AQUI / "timeline.json").read_text(encoding="utf-8"))
SR = 48000
DUR = TL["duracao"]
N = int(DUR * SR) + SR
rng = np.random.default_rng(2027)

# grid musical: compasso 0 em 14,6 s e compasso 44 em 124,1 s (~96,4 BPM)
G0 = TL["grid"]["inicio"]
BAR = (TL["grid"]["final"] - G0) / TL["grid"]["compassos"]
BEAT = BAR / 4
S16 = BEAT / 4


# ------------------------------------------------------------------ utilidades
def tt(d):
    return np.arange(int(d * SR)) / SR


def filt(x, kind, f, order=2):
    if isinstance(f, (list, tuple)):
        sos = butter(order, [fi / (SR / 2) for fi in f], btype=kind, output="sos")
    else:
        sos = butter(order, f / (SR / 2), btype=kind, output="sos")
    return sosfilt(sos, x, axis=0)


def noise(d):
    return rng.standard_normal(int(d * SR))


def noise_n(n):
    return rng.standard_normal(n)


def stereo(x, pan=0.0):
    if x.ndim == 2:
        return x
    lg, rg = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * lg * 1.414, x * rg * 1.414], axis=1)


def place(buf, x, t, gain=1.0, pan=0.0):
    """Soma o sinal x (mono ou estéreo) em buf a partir do tempo t (segundos)."""
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0:
        return
    x = stereo(x, pan)
    a, b = max(0, i), min(len(buf), i + len(x))
    buf[a:b] += x[a - i:b - i] * gain


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def saw(f, t, phase=0.0):
    return 2 * ((f * t + phase) % 1.0) - 1


def steps(t0, t1):
    """Passos de semicolcheia do grid global dentro de [t0, t1): (índice, tempo)."""
    k = math.ceil((t0 - G0) / S16 - 1e-9)
    while True:
        t = G0 + k * S16
        if t >= t1 - 1e-9:
            return
        yield k, t
        k += 1


# ------------------------------------------------------------------ instrumentos
def rhodes(notes, d, vel=1.0):
    """Piano elétrico por FM: corpo (1:1, índice caindo) + 'tine' curto (14:1) + tremolo estéreo."""
    tail = 0.35
    t = tt(d + tail)
    x = np.zeros_like(t)
    for n in notes:
        f = midi(n)
        idx = 1.5 * np.exp(-t * 3.2) + 0.22
        body = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
        tine = np.sin(2 * np.pi * f * t + 0.8 * np.exp(-t * 28) * np.sin(2 * np.pi * f * 14 * t)) * np.exp(-t * 11) * 0.3
        x += body + tine
    x /= len(notes) ** 0.8
    env = np.minimum(1, t / 0.004) * np.exp(-t / 1.5) * np.where(t < d, 1.0, np.exp(-(t - d) / 0.12))
    x = filt(x * env, "lowpass", 5200) * 0.32 * vel
    trem = 0.12 * np.sin(2 * np.pi * 4.2 * t)
    return np.stack([x * (1 + trem), x * (1 - trem)], axis=1)


def pad(notes, d, cutoff=900, gain=0.4):
    t = tt(d)
    x = np.zeros_like(t)
    for n in notes:
        for det in (-0.09, 0.0, 0.09):
            x += saw(midi(n) * 2 ** (det / 12), t, rng.random())
    x = filt(x / (3 * len(notes)), "lowpass", cutoff)
    e = np.minimum(1, t / 0.9) * np.minimum(1, np.maximum(0, d - t) / 0.9)
    l = x * e * gain
    r = np.roll(l, int(0.011 * SR))
    return np.stack([l, r], axis=1)


def bass(n, d, vel=1.0):
    t = tt(d + 0.04)
    f = midi(n)
    x = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * 2 * f * t) + 0.08 * np.sin(2 * np.pi * 3 * f * t)
    env = np.minimum(1, t / 0.006) * np.exp(-t / (d * 0.9 + 0.08)) * np.clip((d + 0.04 - t) / 0.04, 0, 1)
    return np.tanh(x * 1.3) * env * 0.42 * vel


def kalimba(n, vel=1.0):
    t = tt(1.3)
    f = midi(n)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.6) + 0.32 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 16)
         + 0.14 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 6))
    return x * np.minimum(1, t / 0.0015) * 0.2 * vel


def kick():
    t = tt(0.5)
    f = 44 + 100 * np.exp(-t * 26)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    x[: int(0.002 * SR)] += noise(0.002) * 0.3
    return np.tanh(x * 1.5) * 0.85


def snare():
    t = tt(0.35)
    n = filt(noise(0.35), "bandpass", [900, 5200]) * np.exp(-t * 17)
    tone = np.sin(2 * np.pi * 188 * t) * np.exp(-t * 24)
    return (n * 0.75 + tone * 0.42) * 0.62


def rim():
    t = tt(0.08)
    x = np.sin(2 * np.pi * 1720 * t) * np.exp(-t * 90) + filt(noise(0.08), "bandpass", [2000, 6000]) * np.exp(-t * 120) * 0.5
    return x * 0.35


def hat(open_=False):
    d = 0.32 if open_ else 0.05
    t = tt(d)
    return filt(noise(d), "bandpass", [6000, 13000]) * np.exp(-t * (11 if open_ else 85)) * 0.3


def crash():
    t = tt(2.2)
    return filt(noise(2.2), "highpass", 4200) * np.exp(-t * 2.0) * 0.4


def crackle(d, dens=0.0006):
    n = int(d * SR)
    x = np.zeros(n)
    k = rng.random(n) < dens
    x[k] = rng.standard_normal(k.sum())
    x = filt(x, "bandpass", [900, 7000]) * 0.5 + filt(noise(d), "bandpass", [2500, 9000]) * 0.012
    return x


KICK, SNARE, RIM, HC, HO, CRASH = kick(), snare(), rim(), hat(), hat(True), crash()

# Fmaj7 - Am7 - Dm9 - Bbmaj7 (vozes do piano, baixo)
CHORDS = [([57, 60, 64, 65], 41), ([55, 60, 64, 67], 45), ([53, 57, 60, 64], 38), ([53, 57, 62, 65], 46)]
SWING = 0.17


def groove(mus, drums, t0, t1, inten=0.8, lead=False, keys=True, hats_only=False):
    """Batida lo-fi no grid global, só dentro de [t0, t1). Devolve os tempos dos bumbos (para o sidechain)."""
    hits = []
    lr = np.random.default_rng(int(t0 * 10))
    for k, t in steps(t0, t1):
        bar, s = k // 16, k % 16
        chord, root = CHORDS[bar % 4]
        nroot = CHORDS[(bar + 1) % 4][1]
        ts = t + (SWING * S16 if s % 2 else 0.0)
        if not hats_only:
            if s in (0, 10) or (s == 7 and inten > 0.6):
                place(drums, KICK, ts, (1.0 if s == 0 else 0.75) * (0.6 + 0.4 * inten))
                hits.append(ts)
            if s in (4, 12):
                place(drums, SNARE, ts, 0.5 + 0.35 * inten)
            if s == 15 and bar % 2 == 1:
                place(drums, RIM, ts, 0.5)
        if s % 2 == 0:
            place(drums, HC, ts, (0.55 if s % 4 == 0 else 0.42) * (0.5 + 0.5 * inten), pan=0.25)
        elif inten > 0.8 and lr.random() < 0.35:
            place(drums, HC, ts, 0.16, pan=0.3)
        if s == 14 and bar % 2 == 1 and inten > 0.65:
            place(drums, HO, ts, 0.28, pan=-0.25)
        if hats_only:
            continue
        # baixo
        if s == 0:
            place(mus, bass(root, BEAT * 1.5), ts, 1.0)
        elif s == 7:
            place(mus, bass(root, BEAT * 0.45), ts, 0.7)
        elif s == 10:
            place(mus, bass(root + (7 if bar % 2 else 12), BEAT * 0.9), ts, 0.75)
        elif s == 14 and inten > 0.7:
            place(mus, bass(nroot - 1 if (nroot - root) % 12 else nroot + 2, BEAT * 0.4), ts, 0.55)
        # piano
        if keys:
            if s == 0:
                place(mus, rhodes(chord, BEAT * 1.7, 0.95), ts)
            elif s == 7:
                place(mus, rhodes(chord, BEAT * 0.7, 0.55), ts)
            elif s == 12 and inten > 0.7:
                place(mus, rhodes(chord[1:], BEAT * 0.9, 0.42), ts)
        # kalimba (melodia em arpejo)
        if lead and s % 2 == 0:
            arp = [chord[0] + 12, chord[2] + 12, chord[3] + 12, chord[1] + 24, chord[3] + 12, chord[2] + 12, chord[1] + 12, chord[2] + 24]
            if lr.random() < 0.82:
                place(mus, kalimba(arp[(s // 2) % 8], 0.8 + 0.2 * lr.random()), ts,
                      0.8, pan=-0.35 if s % 4 else 0.35)
    return hits


def sidechain(x, hits, depth=0.22):
    g = np.ones(len(x))
    for h in hits:
        i = int(h * SR)
        k = np.arange(min(len(x) - i, int(0.28 * SR)))
        if len(k) > 0:
            g[i:i + len(k)] = np.minimum(g[i:i + len(k)], 1 - depth * np.exp(-k / SR * 13))
    x *= g[:, None]


def reverb_ir(rt=1.9, d=2.4, pre=0.018):
    t = tt(d)
    chans = []
    for _ in range(2):
        x = noise(d) * np.exp(-t * 6.9 / rt)
        x = filt(x, "lowpass", 5500)
        x = np.concatenate([np.zeros(int(pre * SR)), x])
        chans.append(x)
    ir = np.stack(chans, axis=1)
    return ir / np.sqrt(np.sum(ir[:, 0] ** 2))


def reverb(x, wet=0.25, rt=1.9):
    ir = reverb_ir(rt)
    y = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], axis=1)
    return x + y * wet


# ------------------------------------------------------------------ efeitos
def whoosh(d=0.6, f0=300, f1=4000):
    t = tt(d)
    x = noise(d)
    low = filt(x, "bandpass", [f0, f0 * 3])
    high = filt(x, "bandpass", [f1 / 3, min(f1, 20000)])
    w = np.sin(np.pi * t / d)
    return (low * (1 - w) + high * w * 0.7) * np.sin(np.pi * t / d) ** 2 * 0.6


def impacto(big=False):
    d = 2.0 if big else 1.2
    t = tt(d)
    f = 62 * np.exp(-t * 1.4) + 30
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (2.0 if big else 3.4))
    x += filt(noise(d), "lowpass", 800) * np.exp(-t * 10) * 0.5
    if big:
        x += np.pad(CRASH, (0, max(0, len(x) - len(CRASH))))[: len(x)] * 0.9
    return np.tanh(x * 1.3) * 0.85


def brilho(base=84):
    out = np.zeros(int(1.5 * SR))
    for k, n in enumerate([base, base + 4, base + 7, base + 12, base + 16]):
        t = tt(1.2)
        x = (np.sin(2 * np.pi * midi(n) * t) + 0.3 * np.sin(2 * np.pi * midi(n) * 2.76 * t)) * np.exp(-t * 4)
        i = int(k * 0.045 * SR)
        out[i:i + len(x)] += x[: len(out) - i] * 0.15
    return out


def tilim(pitch=1.0, d=0.32):
    """Moeda batendo (metal)."""
    t = tt(d)
    fs = np.array([2350, 3420, 5100, 6900]) * pitch
    x = sum(np.sin(2 * np.pi * f * t + rng.random() * 6) * np.exp(-t * (16 + 9 * i)) * (0.55 ** i) for i, f in enumerate(fs))
    x += filt(noise(d), "highpass", 4500) * np.exp(-t * 140) * 0.5
    return x * 0.28


def moeda_pilha(pitch=1.0):
    """Moeda caindo na pilha: tilim + batidinha grave."""
    t = tt(0.3)
    thud = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 40) * 0.25
    return tilim(pitch * 0.85, 0.3) + thud


def kaching():
    t = tt(1.6)
    sino = (np.sin(2 * np.pi * 1568 * t) + 0.6 * np.sin(2 * np.pi * 2093 * t) + 0.3 * np.sin(2 * np.pi * 3136 * t)) * np.exp(-t * 2.4)
    sino[: int(0.13 * SR)] *= 0.0
    gaveta = filt(noise(0.2), "bandpass", [200, 2500]) * np.exp(-tt(0.2) * 25) * 0.8
    out = sino * 0.22
    out[: len(gaveta)] += gaveta * 0.6
    for k in range(7):
        x = tilim(0.9 + rng.random() * 0.5)
        i = int((0.02 + k * 0.035 + rng.random() * 0.02) * SR)
        out[i:i + len(x)] += x[: len(out) - i] * 0.7
    return out


def notif():
    """Bip de notificação/anúncio (dois tons)."""
    t = tt(0.16)
    f = np.where(t < 0.07, 1318.5, 1975.5)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-((t % 0.07) * 30)) * (t < 0.14)
    return filt(x, "lowpass", 6000) * 0.32


def stab_tenso():
    t = tt(0.35)
    x = sum(saw(midi(n), t, rng.random()) for n in (62, 65, 68, 71)) / 4
    return filt(x, "lowpass", 2600) * np.exp(-t * 9) * 0.35


def glitch_sfx(d=0.4):
    out = np.zeros(int(d * SR))
    seg = int(0.025 * SR)
    for k in range(len(out) // seg):
        f = rng.choice([180, 360, 1200, 2600, 90, 5200])
        ts = np.arange(seg) / SR
        out[k * seg:(k + 1) * seg] = np.sign(np.sin(2 * np.pi * f * ts)) * (0.15 + 0.15 * rng.random())
    return filt(out, "lowpass", 7000)


def erro_buzz():
    t = tt(0.5)
    x = np.sign(np.sin(2 * np.pi * 110 * t)) + np.sign(np.sin(2 * np.pi * 116.5 * t))
    return np.tanh(filt(x, "lowpass", 2200) * 0.8) * np.minimum(1, (0.5 - t) / 0.05) * 0.32


def carimbo():
    t = tt(0.4)
    x = np.sin(2 * np.pi * 82 * t) * np.exp(-t * 14) + filt(noise(0.4), "bandpass", [300, 3000]) * np.exp(-t * 30) * 0.8
    return np.tanh(x * 1.5) * 0.8


def virar():
    t = tt(0.45)
    x = filt(noise(0.45), "bandpass", [900, 7000]) * np.sin(np.pi * t / 0.45) ** 3
    flap = filt(noise(0.45), "lowpass", 1200) * np.exp(-((t - 0.38) ** 2) / 0.0006) * 0.8
    return (x * 0.45 + flap) * 0.8


def risco():
    t = tt(0.22)
    return filt(noise(0.22), "bandpass", [1500, 6000]) * np.sin(np.pi * t / 0.22) * 0.35


def vidro():
    """Pote de vidro pousando."""
    t = tt(0.9)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * dc) * a for f, dc, a in [(2080, 7, 0.5), (3270, 9, 0.35), (4950, 12, 0.25), (6900, 16, 0.15)])
    x += np.sin(2 * np.pi * 140 * t) * np.exp(-t * 30) * 0.4
    return x * 0.3


def tampa():
    """Tampa de metal fechando: rosca + clique."""
    t = tt(0.5)
    rosca = filt(noise(0.5), "bandpass", [2000, 6000]) * (np.sin(2 * np.pi * 28 * t) > 0.2) * np.exp(-t * 7) * 0.25
    clk = np.zeros_like(t)
    i = int(0.28 * SR)
    tc = t[: len(t) - i]
    clk[i:] = (np.sin(2 * np.pi * 1150 * tc) + 0.6 * np.sin(2 * np.pi * 2730 * tc)) * np.exp(-tc * 35) * 0.5
    return (rosca + clk) * 0.8


def cadeado():
    t = tt(0.4)
    out = np.zeros_like(t)
    for dt in (0.0, 0.07):
        i = int(dt * SR)
        tc = t[: len(t) - i]
        out[i:] += (np.sin(2 * np.pi * 4200 * tc) * np.exp(-tc * 160) + filt(noise_n(len(tc)), "highpass", 3500) * np.exp(-tc * 220) * 0.6) * 0.5
    out += np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 14) * 0.12
    return out


def pop():
    t = tt(0.1)
    f = 480 + 720 * t / 0.1
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35) * 0.5


def check():
    t = tt(0.32)
    f = np.where(t < 0.08, midi(84), midi(91))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-((t - np.where(t < 0.08, 0, 0.08)) * 14))
    return x * 0.22


def ding():
    t = tt(1.6)
    return (np.sin(2 * np.pi * 1318.5 * t) + 0.4 * np.sin(2 * np.pi * 2637 * t) + 0.2 * np.sin(2 * np.pi * 3955 * t)) * np.exp(-t * 2.6) * 0.28


def subida(d=2.0):
    t = tt(d)
    f = 220 * (6 ** (t / d))
    x = filt(noise(d), "highpass", 1500) * (t / d) ** 2 * 0.4
    x += np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / d) ** 1.6 * 0.18
    return x


def swell(d=1.4):
    """Prato ao contrário (sobe até o tempo final)."""
    t = tt(d)
    return filt(noise(d), "highpass", 3500) * (t / d) ** 3 * 0.45


def estatica(d=6.0):
    t = tt(d)
    x = filt(noise(d), "bandpass", [700, 6500]) * 0.16
    return x * np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.08)


def tv_liga():
    t = tt(0.7)
    x = np.sin(2 * np.pi * 7800 * t) * 0.04 * np.exp(-t * 2) + np.sin(2 * np.pi * 60 * t) * np.exp(-t * 12) * 0.5
    x += filt(noise(0.7), "bandpass", [1000, 6000]) * np.exp(-t * 7) * 0.18
    return x


def pincel(d=1.2):
    t = tt(d)
    x = filt(noise(d), "bandpass", [2500, 9000]) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t)) ** 2
    return x * np.sin(np.pi * t / d) * 0.3


def scanner(d=2.4, f0=400, f1=7000):
    t = tt(d)
    x = noise(d)
    out = np.zeros_like(x)
    blk = int(0.02 * SR)
    for i in range(0, len(x), blk):
        u = i / len(x)
        fc = f0 * (f1 / f0) ** u
        seg = x[i:i + blk + 400]
        y = filt(seg, "bandpass", [fc * 0.8, min(fc * 1.25, 20000)])
        out[i:i + blk] = y[: len(out[i:i + blk])]
    return out * np.sin(np.pi * t / d) * 0.5


def claquete():
    t = tt(0.5)
    x = filt(noise(0.5), "bandpass", [900, 6500]) * np.exp(-t * 70)
    x += np.sin(2 * np.pi * 760 * t) * np.exp(-t * 30) * 0.5 + np.sin(2 * np.pi * 120 * t) * np.exp(-t * 25) * 0.6
    return np.tanh(x * 2.0) * 0.6


def cartao():
    """Cartão de papel batendo na mesa de madeira."""
    t = tt(0.35)
    x = filt(noise(0.35), "lowpass", 2600) * np.exp(-t * 45) + np.sin(2 * np.pi * 115 * t) * np.exp(-t * 30) * 0.6
    return np.tanh(x * 1.6) * 0.55


def carrossel():
    t = tt(0.9)
    motor = np.sin(2 * np.pi * 92 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) * 0.12
    return (whoosh(0.9, 200, 2500) * 0.6 + motor) * np.sin(np.pi * t / 0.9)


def tique(f=2400):
    t = tt(0.04)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 160) * 0.5


def contador(d=1.1, n=14):
    out = np.zeros(int((d + 0.1) * SR))
    for k in range(1, n + 1):
        p = k / n
        tk = (1 - (1 - p) ** (1 / 3)) * d  # segue o easeOutCubic do número
        x = tique(3000 + 50 * k)
        i = int(tk * SR)
        out[i:i + len(x)] += x[: len(out) - i] * 0.5
    return out


def baque_suave():
    t = tt(0.4)
    return np.sin(2 * np.pi * 70 * t) * np.exp(-t * 14) * 0.5 + filt(noise(0.4), "lowpass", 600) * np.exp(-t * 25) * 0.3


def queda(d=1.65):
    """Saldo escorrendo: tom descendo de 1200 Hz a 140 Hz com 'vibrato' nervoso."""
    t = tt(d)
    f = 1200 * (140 / 1200) ** (t / d) * (1 + 0.04 * np.sin(2 * np.pi * 13 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    return filt(x, "lowpass", 3000) * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.2) * 0.22


def blip(f=1760):
    t = tt(0.12)
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 38) * 0.3


def chiado(d=4.4, limpo_em=2.0):
    """Trilha antiga: chiado e estalos de vinil, que somem conforme a 'restauração' passa (de 2,0 s até o fim)."""
    t = tt(d)
    x = crackle(d, 0.004) * 1.4 + filt(noise(d), "bandpass", [1800, 7500]) * 0.06
    env = np.minimum(1, t / 0.3) * np.clip(1 - (t - limpo_em) / (d - limpo_em), 0, 1)
    return x * env * 0.6


SFX = {
    "whoosh": lambda: whoosh(0.6), "whoosh_curto": lambda: whoosh(0.35, 500, 6000), "whoosh_longo": lambda: whoosh(1.1, 200, 3500),
    "impacto": impacto, "impacto_grande": lambda: impacto(True), "brilho": brilho, "brilho_alto": lambda: brilho(91),
    "kaching": kaching, "notif": notif, "stab_tenso": stab_tenso, "glitch": glitch_sfx, "erro_buzz": erro_buzz,
    "carimbo": carimbo, "virar": virar, "risco": risco, "vidro": vidro, "tampa": tampa, "cadeado": cadeado,
    "pop": pop, "check": check, "ding": ding, "subida": lambda: subida(1.9), "subida_final": lambda: subida(2.6),
    "swell": swell, "estatica": lambda: estatica(6.0), "tv_liga": tv_liga, "pincel": pincel,
    "scanner": lambda: scanner(2.4), "scanner_render": lambda: scanner(2.2, 300, 5000), "claquete": claquete,
    "cartao": cartao, "carrossel": carrossel, "contador": contador, "baque": baque_suave, "tique": tique,
    "contador_gancho": lambda: contador(2.4, 26), "queda": queda, "blip": blip, "chiado": chiado,
}
SFX_GAIN = {"impacto": 0.7, "impacto_grande": 0.45, "kaching": 0.9, "whoosh": 0.5, "whoosh_curto": 0.4, "whoosh_longo": 0.5,
            "carimbo": 0.75, "estatica": 0.3, "subida": 0.6, "subida_final": 0.45, "swell": 0.45, "claquete": 1.0, "cartao": 0.9,
            "carrossel": 0.6, "brilho": 0.8, "brilho_alto": 0.7, "pop": 0.5, "notif": 0.9, "check": 0.9, "vidro": 0.8,
            "tampa": 0.9, "cadeado": 0.9, "scanner": 0.6, "scanner_render": 0.55, "pincel": 0.8, "glitch": 0.7,
            "contador_gancho": 0.45, "contador": 0.55, "queda": 0.8, "blip": 0.6, "chiado": 0.7, "stab_tenso": 0.8}


# ------------------------------------------------------------------ eventos gerados (mesmas contas de scenes.js)
def moedas_gancho():
    """Moedas caindo nas 3 pilhas (0,7 s a 4,8 s): pousam 0,42 s depois de começar a cair."""
    pilhas = [9, 12, 7]
    coins = [(i, si) for si, n in enumerate(pilhas) for i in range(n)]
    coins.sort()
    return [0.7 + (k / len(coins)) * 4.1 + 0.42 for k in range(len(coins))]


def moedas_potes():
    """Moedas entrando em cada pote (janelas FILL de scenes.js); pousam 0,32 s depois."""
    fill = [[25.2, 26.5], [26.9, 28.6], [29.0, 30.2], [30.9, 32.2]]
    valores = [1000, 5400, 450, 1900]
    out = []
    for (a, b), v in zip(fill, valores):
        fill_h = 0.05 + (v / 5400) * 1.1
        niveis = 0
        y = 0.03
        while y < fill_h:
            niveis += 1
            y += 0.04
        n = niveis * 6
        out.append([a + (k / n) * (b - a) + 0.32 for k in range(n)])
    return out


# ------------------------------------------------------------------ música por seção
def musica():
    mus = np.zeros((N, 2))
    drums = np.zeros((N, 2))
    hits = []
    for sec in TL["musica"]:
        t0, t1, tipo = sec["ini"], sec["fim"], sec["tipo"]
        if tipo == "groove":
            hits += groove(mus, drums, t0, t1, sec.get("intensidade", 0.8), sec.get("lead", False), sec.get("piano", True),
                           sec.get("so_pratos", False))
        elif tipo == "intro":
            # abertura quente: pad em Fá + piano; pratos crescendo enquanto o contador sobe
            place(mus, pad([53, 57, 60, 64], t1 - t0 + 0.6, 1100, 0.32), t0)
            place(mus, rhodes([57, 60, 64, 65], 2.2, 0.8), t0 + 0.25)
            place(mus, rhodes([55, 60, 64, 67], 2.2, 0.75), 2.6)
            place(mus, bass(41, 2.2), t0 + 0.25, 0.7)
            place(mus, bass(45, 2.2), 2.6, 0.7)
            for i, n in enumerate([72, 76, 79, 84]):
                place(mus, kalimba(n), 0.55 + i * 0.16, 0.7, pan=-0.3 + i * 0.2)
            k = 0
            while 2.6 + k * S16 < 5.0:
                tk = 2.6 + k * S16
                place(drums, HC, tk, 0.12 + 0.4 * (tk - 2.6) / 2.4, pan=0.25)
                k += 1
        elif tipo == "medo":
            # depois do "ka-ching": tudo escurece (Ré menor), coração batendo
            dd = t1 - t0
            place(mus, rhodes([60, 65, 69, 72, 77], 2.4, 1.0), t0)  # acorde de chegada (Fá)
            place(mus, pad([50, 57, 60, 65], dd, 600, 0.3), t0 + 0.5)
            x = filt(saw(midi(26), tt(dd)) + saw(midi(26) * 1.003, tt(dd)), "lowpass", 220) * 0.18
            place(mus, x * np.minimum(1, tt(dd) / 1.0)[:] * np.minimum(1, (dd - tt(dd)) / 0.2), t0)
            for tb in (5.85, 6.75, 7.6):
                place(drums, KICK * 0.7, tb, 0.8)
                place(drums, KICK * 0.45, tb + 0.2, 0.8)
        elif tipo == "caos":
            # anúncios: semicolcheias rápidas, bumbo reto, acorde tenso em cada pop
            for k, t in steps(t0, t1):
                place(drums, HC, t, 0.35, pan=0.3)
                place(drums, HC, t + S16 / 2, 0.2, pan=-0.3)
                if k % 4 == 0:
                    place(drums, KICK, t, 0.75)
                    hits.append(t)
            dd = t1 - t0
            tt_ = tt(dd)
            f = midi(62) * (1 + 0.5 * tt_ / dd)
            sirene = filt(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), "lowpass", 1800) * 0.06 * (tt_ / dd)
            place(mus, sirene, t0)
            place(mus, bass(38, dd), t0, 0.8)
        elif tipo == "respiro":
            # silêncio respirando: pad em Fá abrindo + piano no "eu fiz um plano"
            dd = t1 - t0
            place(mus, pad([53, 57, 60, 64], dd + 0.5, 1300, 0.36), t0)
            place(mus, rhodes([57, 60, 64, 65, 72], 1.6, 0.9), 13.2)
            for i, n in enumerate([65, 69, 72, 76]):
                place(mus, kalimba(n + 12, 0.9), 13.25 + i * 0.12, 0.8, pan=-0.3 + i * 0.2)
        elif tipo == "pausa":
            # antes do final: sem bateria, piano + pad, subida até 124,1
            dd = t1 - t0
            for k, t in steps(t0, t1):
                bar, s = k // 16, k % 16
                chord, root = CHORDS[bar % 4]
                if s == 0:
                    place(mus, rhodes(chord, BEAT * 3.5, 0.85), t)
                    place(mus, pad(chord, BAR, 1000, 0.3), t)
                    place(mus, bass(root, BEAT * 3.5), t, 0.7)
        elif tipo == "final":
            # acorde final grande (Fmaj9) + arpejo de kalimba subindo, e o fim calmo
            place(mus, rhodes([53, 57, 60, 64, 67, 72], 3.5, 1.15), t0)
            place(mus, pad([53, 60, 64, 67, 69], t1 - t0 + 0.3, 1500, 0.3), t0)
            place(mus, bass(41, 3.5), t0, 1.1)
            place(drums, KICK, t0, 1.0)
            place(drums, CRASH, t0, 0.5)
            for i, n in enumerate([77, 81, 84, 88, 89, 93]):
                place(mus, kalimba(n, 0.9), t0 + 0.1 + i * 0.11, 0.75, pan=-0.4 + i * 0.16)
            hits += groove(mus, drums, t0 + BAR, t1, 0.3, lead=True, keys=False)
    sidechain(mus, hits)
    return mus, drums


def fita(mus, chiado_rw=True):
    """10,3 s a 11,7 s: travada (stutter), fita parando e rebobinando (o trecho dos anúncios ao contrário).
    Aplicada à música e à bateria (o chiado da fita entra só uma vez)."""
    a = int(10.30 * SR)
    seg = mus[a:a + int(S16 / 2 * SR)].copy()
    reps = int(0.25 * SR) // len(seg) + 1
    mus[a:a + reps * len(seg)] = np.tile(seg, (reps, 1))[: len(mus[a:a + reps * len(seg)])]
    # fita parando (velocidade 1 -> 0 em 0,35 s)
    b = int(10.55 * SR)
    T = 0.35
    n = int(T * SR)
    src = mus[b:b + n].copy()
    tl = np.arange(n) / SR
    pos = (tl - tl ** 2 / (2 * T)) * SR
    stop = np.stack([np.interp(pos, np.arange(n), src[:, c]) for c in range(2)], axis=1) * np.linspace(1, 0.2, n)[:, None]
    mus[b:b + n] = stop
    mus[b + n:int(11.75 * SR)] = 0
    # rebobinando: 8,4 s -> 10,55 s ao contrário, 2,6x mais rápido, com "warble"
    rev = mus[int(8.4 * SR):int(10.55 * SR)][::-1].copy()
    m = len(rev)
    out_n = int(m / 2.6)
    tl = np.arange(out_n)
    warble = 1 + 0.06 * np.sin(2 * np.pi * 7 * tl / SR)
    pos = np.clip(np.cumsum(warble) * 2.6, 0, m - 1)
    rw = np.stack([np.interp(pos, np.arange(m), rev[:, c]) for c in range(2)], axis=1)
    rw = filt(rw, "bandpass", [250, 5000]) * 0.8
    env = np.minimum(1, tl / (0.05 * SR)) * np.minimum(1, (out_n - tl) / (0.15 * SR))
    rw *= env[:, None]
    if chiado_rw:
        rw = rw + stereo(filt(noise_n(out_n), "bandpass", [2000, 8000]) * 0.05 * env)
    place(mus, rw, 10.88)


def limitador(x, thr=0.7, look=0.004, rel=0.12):
    """Limitador com antecipação (look-ahead): segura os picos em thr sem distorcer, para a
    normalização final (-14 LUFS) ficar linear e o pico real abaixo de -1,5 dBTP."""
    a = np.max(np.abs(x), axis=1)
    w = int(look * SR)
    g = np.minimum(1.0, thr / np.maximum(maximum_filter1d(a, size=2 * w + 1), 1e-9))
    B = 32
    gm = np.minimum.reduceat(g, np.arange(0, len(g), B))
    r = np.exp(-B / (rel * SR))
    out = np.empty_like(gm)
    prev = 1.0
    for i, v in enumerate(gm):
        prev = min(v, 1 - (1 - prev) * r)  # volta a 1 devagar (soltura)
        out[i] = prev
    gs = np.minimum(np.repeat(out, B)[: len(g)], g)
    gs = uniform_filter1d(gs, size=w)  # ataque suave, já antes do pico
    return x * gs[:, None]


# ------------------------------------------------------------------ montagem
def main():
    mus, drums = musica()
    fita(mus)
    fita(drums, chiado_rw=False)
    mus = reverb(mus, 0.28, 2.0)
    drums = filt(drums, "lowpass", 9500)  # bateria "lo-fi"
    drums = reverb(drums, 0.08, 1.0)
    musica_bus = mus * 0.62 + drums * 0.55
    # chiado de vinil bem discreto por baixo de tudo
    vin = stereo(crackle(DUR + 1, 0.0003) * 0.35)
    vin = np.pad(vin, ((0, max(0, N - len(vin))), (0, 0)))[:N]
    musica_bus += vin * 0.5
    # restauração das trilhas (80,2 s a 85,0 s): a música soa "gravação antiga" (faixa estreita)
    # e volta limpa conforme a varredura do scanner passa (82,6 s a 85,0 s)
    tl = np.arange(N) / SR
    m = np.clip((tl - 80.2) / 0.4, 0, 1) * np.clip(1 - (tl - 82.6) / 2.4, 0, 1)
    velho = filt(filt(musica_bus, "highpass", 380), "lowpass", 2600) * 1.5
    musica_bus = musica_bus * (1 - m[:, None]) + velho * m[:, None]

    # narração
    voz = np.zeros((N, 2))
    for nn in TL["narracao"]:
        x, sr = sf.read(BUILD / "voz" / f"{nn['id']}.wav")
        if x.ndim > 1:
            x = x.mean(axis=1)
        if sr != SR:
            x = resample_poly(x, SR, sr)
        x = filt(x, "highpass", 85)
        x = x / (np.max(np.abs(x)) or 1) * 0.8
        place(voz, x, nn["t"])
    # ducking: a música abaixa quando a voz fala (ataque rápido, soltura lenta)
    env = np.abs(voz[:, 0])
    win = int(0.04 * SR)
    c = np.concatenate([[0.0], np.cumsum(env)])
    env = (c[np.minimum(np.arange(N) + win // 2, N)] - c[np.maximum(np.arange(N) - win // 2, 0)]) / win
    env = np.minimum(1, env / 0.04)
    blocks = env[::64].copy()
    rel = np.exp(-1 / (0.3 * SR / 64))
    for i in range(1, len(blocks)):
        blocks[i] = max(blocks[i], blocks[i - 1] * rel)
    sm = np.repeat(blocks, 64)[:N]
    musica_bus *= (1 - 0.62 * sm)[:, None]

    # efeitos (lista do timeline.json + eventos gerados pelas mesmas contas da animação)
    fx = np.zeros((N, 2))
    for nome, t in TL["sfx"]:
        place(fx, SFX[nome](), t, SFX_GAIN.get(nome, 0.7), pan=float(rng.uniform(-0.2, 0.2)))
    for k, t in enumerate(moedas_gancho()):
        place(fx, moeda_pilha(0.9 + rng.random() * 0.35), t, 0.55, pan=float(rng.uniform(-0.35, 0.35)))
    for pote in moedas_potes():
        g = 0.4 / math.sqrt(max(1, len(pote) / 30))
        for t in pote:
            place(fx, tilim(0.8 + rng.random() * 0.6), t, g, pan=float(rng.uniform(-0.3, 0.3)))
    # moedas voando no impulso (8,7 s a 10,4 s)
    for k in range(18):
        place(fx, tilim(1.1 + rng.random() * 0.5), 8.75 + k * 0.09 + rng.random() * 0.04, 0.25, pan=float(rng.uniform(-0.6, 0.6)))
    # linha do tempo: um tique por mês (98,0 s + 0,5 s por mês)
    for i in range(12):
        place(fx, tique(1800 + 90 * i), 98.0 + i * 0.5, 0.6)
    # etiquetas de preço do carrossel (58,3 s)
    for i in range(5):
        place(fx, blip(1400 + 120 * i), 58.3 + i * 0.07, 0.35, pan=-0.5 + i * 0.25)
    # as 20 vinhetas aparecendo (90,3 s + 0,04 s cada)
    for i in range(20):
        place(fx, tique(2200 + 40 * i), 90.38 + i * 0.04, 0.35, pan=-0.4 + (i % 4) * 0.27)

    mix = musica_bus * 0.85 + voz * 1.0 + fx * 0.7
    mix = mix[: int(DUR * SR)]
    # fim: acompanha o escurecimento do vídeo (último 1 s)
    end = int(1.2 * SR)
    mix[-end:] *= np.linspace(1, 0, end)[:, None] ** 1.5
    mix /= max(1e-6, np.max(np.abs(mix)))
    mix = limitador(mix, 0.7)
    mix *= 0.89 / max(1e-6, np.max(np.abs(mix)))  # pico em -1 dBFS
    (BUILD / "audio").mkdir(parents=True, exist_ok=True)
    sf.write(BUILD / "audio" / "mix.wav", mix.astype(np.float32), SR, subtype="FLOAT")
    sf.write(BUILD / "audio" / "musica.wav", (musica_bus[: int(DUR * SR)] * 0.85).astype(np.float32), SR, subtype="FLOAT")
    print("mix pronto:", BUILD / "audio" / "mix.wav", f"{DUR:.1f}s", f"(compasso {BAR:.4f}s, {60 / BEAT:.2f} BPM)")


if __name__ == "__main__":
    main()
