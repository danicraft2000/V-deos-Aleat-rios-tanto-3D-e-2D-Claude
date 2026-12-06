"""Trilha de "A História do PlayStation": música original sintetizada (livre de direitos), efeitos e narração.

Uso: python3 audio_mix.py   -> build/audio/mix.wav (48 kHz, estéreo)
Lê timeline.json (a mesma linha do tempo do vídeo) e build/voz/*.wav (narração gerada por tts.py).

Cada geração tem um estilo de música próprio:
  abertura (tema)  · origem (curiosa) · ruptura (tensão) · PS1 (dance anos 90) · PS2 (trance)
  portáteis (chiptune) · PS3 (épico menor -> épico) · PS4 (moderno) · PS5 (cinemático) · final (emoção)
Nada de sons oficiais: tudo é gerado aqui, nota por nota.
"""
import json
import pathlib

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly, oaconvolve

AQUI = pathlib.Path(__file__).parent
BUILD = AQUI / "build"
TL = json.loads((AQUI / "timeline.json").read_text(encoding="utf-8"))
SR = 48000
DUR = TL["duracao"]
N = int(DUR * SR) + SR
rng = np.random.default_rng(1994)
EV = TL["ev"]


# ------------------------------------------------------------------ utilidades
def tt(d):
    return np.arange(max(1, int(d * SR))) / SR


def filt(x, kind, f, order=2):
    w = [fi / (SR / 2) for fi in f] if isinstance(f, (list, tuple)) else f / (SR / 2)
    return sosfilt(butter(order, w, btype=kind, output="sos"), x, axis=0)


def noise(d):
    return rng.standard_normal(max(1, int(d * SR)))


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def saw(f, t, phase=0.0):
    return 2 * ((f * t + phase) % 1.0) - 1


def square(f, t, duty=0.5):
    return np.where((f * t) % 1.0 < duty, 1.0, -1.0)


def supersaw(f, t, voices=5, det=0.12):
    out = np.zeros_like(t)
    for k in range(voices):
        d = (k - (voices - 1) / 2) / ((voices - 1) / 2) * det
        out += saw(f * 2 ** (d / 12), t, phase=rng.random())
    return out / voices


def env_ad(t, a=0.005, d=0.3):
    return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)


def env_pad(t, d, a=0.5, r=0.5):
    return np.clip(np.minimum(t / a, (d - t) / r), 0, 1)


def stereo(x, pan=0.0):
    if x.ndim == 2:
        return x
    lg, rg = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * lg * 1.414, x * rg * 1.414], axis=1)


class Faixa:
    """Pedaço de música de t0 a t1 (tempos absolutos). mus = instrumentos, dr = bateria."""

    def __init__(self, t0, t1, cauda=2.5):
        self.t0, self.t1 = t0, t1
        self.n = int((t1 - t0 + cauda) * SR)
        self.mus = np.zeros((self.n, 2))
        self.dr = np.zeros((self.n, 2))
        self.hits = []

    def put(self, x, t, g=1.0, pan=0.0, drum=False):
        buf = self.dr if drum else self.mus
        i = int((t - self.t0) * SR)
        if i >= self.n or g == 0:
            return
        x = stereo(x, pan)
        a, b = max(0, i), min(self.n, i + len(x))
        if b > a:
            buf[a:b] += x[a - i:b - i] * g

    def sidechain(self, depth=0.5):
        g = np.ones(self.n)
        k = np.arange(int(0.3 * SR))
        curva = 1 - depth * np.exp(-k / SR * 13)
        for h in self.hits:
            i = int((h - self.t0) * SR)
            j = min(self.n, i + len(k))
            if j > i >= 0:
                g[i:j] = np.minimum(g[i:j], curva[: j - i])
        self.mus *= g[:, None]


# ------------------------------------------------------------------ instrumentos
def kick(d=0.45, tom=46):
    t = tt(d)
    f = tom + 130 * np.exp(-t * 30)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.5)
    c = filt(noise(0.004), "highpass", 2000) * 0.5
    x[: len(c)] += c
    return np.tanh(x * 1.7) * 0.9


def snare(tone=185):
    t = tt(0.3)
    n = filt(noise(0.3), "bandpass", [1200, 7000]) * np.exp(-t * 16)
    return (n * 0.7 + np.sin(2 * np.pi * tone * t) * np.exp(-t * 22) * 0.5) * 0.8


def clap():
    out = np.zeros(int(0.35 * SR))
    for k, dt in enumerate([0, 0.011, 0.022]):
        x = filt(noise(0.02), "bandpass", [900, 2600]) * np.exp(-tt(0.02) * 120)
        i = int(dt * SR)
        out[i:i + len(x)] += x
    t = tt(0.33)
    tail = filt(noise(0.33), "bandpass", [900, 3000]) * np.exp(-t * 14) * 0.6
    out[int(0.022 * SR):int(0.022 * SR) + len(tail)] += tail[: len(out) - int(0.022 * SR)]
    return out * 0.7


def hat(open_=False):
    d = 0.25 if open_ else 0.06
    return filt(noise(d), "highpass", 7000) * np.exp(-tt(d) * (14 if open_ else 70)) * 0.35


def crash(d=2.2):
    return filt(noise(d), "highpass", 4500) * np.exp(-tt(d) * 2.0) * 0.45


def tom(n=45, d=0.6):
    t = tt(d)
    f = midi(n) * (1 + 0.6 * np.exp(-t * 18))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    x += filt(noise(d), "bandpass", [100, 1500]) * np.exp(-t * 30) * 0.4
    return np.tanh(x * 1.5) * 0.8


def boom(d=2.8):
    t = tt(d)
    f = 30 + 60 * np.exp(-t * 5)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.4)
    x += filt(noise(d), "lowpass", 500) * np.exp(-t * 5) * 0.5
    return np.tanh(x * 2.0) * 0.9


def sub808(n, d, glide_de=None):
    t = tt(d)
    f0 = midi(n)
    f = f0 if glide_de is None else midi(glide_de) + (f0 - midi(glide_de)) * np.minimum(1, t / 0.08)
    x = np.sin(2 * np.pi * np.cumsum(np.ones_like(t) * f) / SR)
    return np.tanh(x * 2.2) * env_pad(t, d, 0.005, 0.06) * 0.6


def bass(n, d, cutoff=700, gain=0.55):
    t = tt(d)
    x = saw(midi(n), t) * 0.6 + np.sin(2 * np.pi * midi(n) * t) * 0.6
    return filt(x, "lowpass", cutoff) * env_ad(t, 0.004, d * 0.7) * gain


def pad(notes, d, cutoff=1400, det=0.18, a=0.6, r=0.5, gain=0.35):
    t = tt(d)
    x = sum(supersaw(midi(n), t, det=det) for n in notes) / len(notes)
    return filt(x, "lowpass", cutoff) * env_pad(t, d, a, r) * gain


def stab(notes, d, cutoff=3200, dec=0.12):
    t = tt(d)
    x = sum(supersaw(midi(n), t) for n in notes) / len(notes)
    return filt(x, "lowpass", cutoff) * env_ad(t, 0.005, dec) * 0.5


def pluck(n, d=0.3, bright=4500, dec=0.09):
    t = tt(d)
    f = midi(n)
    x = np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * 2 * t) * 0.3
    return filt(x, "lowpass", bright) * env_ad(t, 0.002, dec) * 0.32


def m1(notes, d=0.35):
    """Piano de house dos anos 90 (aditivo, ataque seco)."""
    t = tt(d)
    x = np.zeros_like(t)
    for n in notes:
        f = midi(n)
        for h, (amp, dec) in enumerate([(1, 5), (0.6, 8), (0.35, 12), (0.25, 16), (0.12, 22)], 1):
            x += np.sin(2 * np.pi * f * h * t) * amp * np.exp(-t * dec)
    return x / len(notes) * np.minimum(1, t / 0.002) * 0.3


def piano(n, d=2.0, vel=1.0):
    t = tt(d)
    f = midi(n)
    x = np.zeros_like(t)
    for h in range(1, 8):
        fh = f * h * (1 + 0.0004 * h * h)
        x += np.sin(2 * np.pi * fh * t) * (0.7 ** (h - 1)) * np.exp(-t * (1.1 + 0.9 * h))
    return x * np.minimum(1, t / 0.003) * 0.22 * vel


def sino(n, d=1.8):
    t = tt(d)
    f = midi(n)
    x = np.sin(2 * np.pi * f * t + 2.2 * np.exp(-t * 3) * np.sin(2 * np.pi * f * 3.5 * t))
    return x * np.exp(-t * 2.6) * 0.22


def metal(notes, d, cutoff=2200, a=0.04, gain=0.4):
    """Naipe de metais (serra filtrada com ataque suave)."""
    t = tt(d)
    x = sum(supersaw(midi(n), t, voices=3, det=0.08) for n in notes) / len(notes)
    y = filt(x, "lowpass", cutoff)
    return y * env_pad(t, d, a, 0.12) * gain


def chip(n, d, duty=0.25, dec=None):
    t = tt(d)
    x = square(midi(n), t, duty) * 0.5
    e = env_pad(t, d, 0.002, 0.02) if dec is None else env_ad(t, 0.002, dec)
    return filt(x, "lowpass", 9000) * e * 0.22


def chip_ruido(d=0.08):
    x = np.sign(noise(d)) * np.exp(-tt(d) * 40)
    return filt(x, "highpass", 3000) * 0.25


def ostinato(n, d=0.18):
    """Corda curta (staccato) para pulsos cinematográficos."""
    t = tt(d)
    x = supersaw(midi(n), t, voices=3, det=0.1) + supersaw(midi(n + 12), t, voices=3, det=0.1) * 0.5
    return filt(x, "lowpass", 2400) * env_ad(t, 0.004, d * 0.45) * 0.4


KICK, SNARE, CLAP, HC, HO, CRASH, BOOM = kick(), snare(), clap(), hat(), hat(True), crash(), boom()


def passos(f, bpm, cada=0.25):
    """Gera (tempo, passo) de f.t0 até f.t1 em frações de batida (0.25 = semicolcheia)."""
    beat = 60 / bpm
    k = 0
    while True:
        t = f.t0 + k * beat * cada
        if t >= f.t1 - 1e-6:
            return
        yield t, k
        k += 1


# ------------------------------------------------------------------ seções
TEMA = [65, 72, 69, 77]  # Fá – Dó – Lá – Fá: o tema que abre e fecha o vídeo


def sec_abertura(f):
    t0, tit = f.t0, EV["titulo"]
    # pad em Ré menor crescendo até o título
    d1 = tit - t0 + 0.4
    x = pad([50, 53, 57, 60, 64], d1, cutoff=900, a=2.5, r=0.4, gain=0.4)
    x *= np.linspace(0.35, 1.2, len(x))
    f.put(x, t0)
    f.put(np.sin(2 * np.pi * midi(38) * tt(d1)) * env_pad(tt(d1), d1, 1.5, 0.4) * 0.25, t0)
    for k, (n, dt) in enumerate([(69, 0.7), (74, 1.5), (76, 2.3), (81, 4.4), (77, 5.2), (76, 6.0)]):
        f.put(sino(n), t0 + dt, 0.9, pan=(-0.3 if k % 2 else 0.3))
    # no título: acorde de Fá maior, metais com o tema e um BUM
    d2 = f.t1 - tit + 0.6
    f.put(pad([41, 53, 57, 60, 65, 69], d2, cutoff=2200, a=0.05, r=1.2, gain=0.5), tit)
    f.put(BOOM, tit, 0.9, drum=True)
    beat = 60 / 120
    for k, n in enumerate(TEMA):
        dd = beat * (0.9 if k < 3 else 3.0)
        f.put(metal([n, n - 12], dd, cutoff=2600, gain=0.5), tit + 0.05 + k * beat)
    f.put(bass(29, d2, cutoff=300, gain=0.6), tit)


def sec_projeto(f, bpm):
    prog = [([65, 69, 72], 41), ([64, 67, 72], 36), ([62, 65, 69], 38), ([62, 65, 70], 34)]  # F C Dm Bb
    beat = 60 / bpm
    for t, k in passos(f, bpm, 0.5):
        bar, s = k // 8, k % 8
        acorde, raiz = prog[bar % 4]
        arp = acorde + [acorde[0] + 12]
        f.put(pluck(arp[[0, 1, 2, 3, 2, 1, 2, 3][s]] + 12, 0.4, 3500, 0.14), t, 0.8, pan=0.25 if s % 2 else -0.25)
        if s == 0:
            f.put(pad(acorde, beat * 4 + 0.3, cutoff=1100, a=0.3, r=0.4, gain=0.22), t)
            f.put(bass(raiz, beat * 1.8, cutoff=500), t, 0.8)
        if s == 4:
            f.put(bass(raiz, beat * 1.8, cutoff=500), t, 0.7)
        if bar >= 2:
            if s in (0, 4):
                f.put(kick(0.35), t, 0.6, drum=True)
            if s in (2, 6):
                f.put(snare(220) * 0.5, t, 0.45, drum=True)
            f.put(HC, t + beat / 4, 0.35, pan=0.3, drum=True)


def sec_tensao(f, bpm):
    beat = 60 / bpm
    prog = [([50, 53, 57], 26), ([50, 53, 58], 22), ([50, 55, 58], 31), ([49, 52, 57], 33)]  # Dm Bb Gm A
    f.put(BOOM, f.t0, 0.8, drum=True)
    exp = EV["explode"]
    for t, k in passos(f, bpm, 0.5):
        bar, s = k // 8, k % 8
        acorde, raiz = prog[bar % 4]
        if s == 0:
            f.put(pad([n - 12 for n in acorde] + acorde, beat * 4 + 0.4, cutoff=800, det=0.25, a=0.4, r=0.5, gain=0.4), t)
        # pulso grave em colcheias
        f.put(bass(raiz + (12 if s % 2 else 0), beat * 0.45, cutoff=420, gain=0.5), t, 0.9)
        f.put(hat() * 0.6, t, 0.4, pan=0.4 if s % 2 else -0.4, drum=True)
        if t >= exp and s in (0, 3, 6):
            f.put(tom(40 + (s // 3) * 3), t, 0.55, pan=-0.2 + 0.2 * (s // 3), drum=True)
    # rufar de tambores para o PS1
    k = 0
    while True:
        tk = f.t1 - 2.4 + k * beat / (2 if k < 8 else 4)
        if tk > f.t1 - 0.06:
            break
        f.put(tom(43 + (k % 3) * 2, 0.4), tk, 0.25 + 0.5 * k / 24, drum=True)
        k += 1


def sec_anos90(f, bpm):
    beat = 60 / bpm
    prog = [([57, 60, 64], 33), ([57, 60, 65], 29), ([55, 60, 64], 36), ([55, 59, 62], 31)]  # Am F C G
    f.put(CRASH, f.t0, 0.6, drum=True)
    for t, k in passos(f, bpm):
        bar, s = k // 16, k % 16
        acorde, raiz = prog[bar % 4]
        if s % 4 == 0:
            f.put(KICK, t, 0.95, drum=True)
            f.hits.append(t)
        if s in (4, 12):
            f.put(CLAP, t, 0.6, drum=True)
        if s % 4 == 2:
            f.put(HO, t, 0.32, pan=-0.3, drum=True)
            f.put(bass(raiz + 12, beat * 0.45, cutoff=900), t, 0.95)
        if s % 2 == 1:
            f.put(HC, t, 0.22, pan=0.3, drum=True)
        if s in (0, 3, 6, 10, 12):
            f.put(m1([n + 12 for n in acorde], 0.4), t, 0.85, pan=0.1)
        if s == 0 and bar % 8 >= 4:
            f.put(pad(acorde, beat * 4, cutoff=1800, a=0.2, gain=0.18), t)
        if bar % 8 >= 4 and s % 2 == 0:
            arp = [acorde[0] + 24, acorde[1] + 24, acorde[2] + 24, acorde[1] + 24]
            f.put(pluck(arp[(s // 2) % 4], 0.25, 5000), t, 0.32, pan=-0.3 if s % 4 else 0.3)
    f.sidechain(0.45)


def sec_trance(f, bpm):
    beat = 60 / bpm
    prog = [([62, 65, 69], 38), ([62, 65, 70], 34), ([60, 65, 69], 41), ([60, 64, 67], 36)]  # Dm Bb F C
    coroa = EV["ps2_coroa"]
    rufo0 = coroa - 8 * beat
    f.put(CRASH, f.t0, 0.6, drum=True)
    for t, k in passos(f, bpm):
        bar, s = k // 16, k % 16
        acorde, raiz = prog[bar % 4]
        rufando = rufo0 <= t < coroa
        if s % 4 == 0 and not rufando:
            f.put(KICK, t, 0.95, drum=True)
            f.hits.append(t)
        if s in (4, 12) and not rufando:
            f.put(CLAP, t, 0.5, drum=True)
        if s % 4 == 2:
            f.put(HO, t, 0.3, pan=-0.25, drum=True)
        if s % 4 != 0:
            f.put(bass(raiz + 12, beat * 0.22, cutoff=1100, gain=0.5), t, 0.8)
        if s == 0:
            f.put(pad([n + 12 for n in acorde] + [acorde[0] + 24], beat * 4 + 0.2, cutoff=3000, det=0.22, a=0.05, r=0.3, gain=0.3), t)
        arp = [acorde[0] + 24, acorde[2] + 24, acorde[1] + 24, acorde[2] + 24, acorde[0] + 36, acorde[2] + 24]
        f.put(pluck(arp[s % 6], 0.2, 6000, 0.06), t, 0.3 if not rufando else 0.3 + 0.3 * (t - rufo0) / (coroa - rufo0), pan=-0.35 if s % 2 else 0.35)
    # rufar antes da coroa e a "queda" em cima dela
    k = 0
    while True:
        tk = rufo0 + k * beat / (2 if k < 8 else 4)
        if tk >= coroa - 0.03:
            break
        f.put(SNARE, tk, 0.2 + 0.55 * (tk - rufo0) / (coroa - rufo0), drum=True)
        k += 1
    f.put(CRASH, coroa, 0.7, drum=True)
    f.sidechain(0.55)


def sec_chip(f, bpm):
    beat = 60 / bpm
    prog = [([60, 64, 67], 48), ([57, 60, 64], 45), ([53, 57, 60], 41), ([55, 59, 62], 43)]  # C Am F G
    melodia = [76, None, 79, None, 84, 83, 79, None, 81, None, 77, None, 79, None, None, None]
    for t, k in passos(f, bpm):
        bar, s = k // 16, k % 16
        acorde, raiz = prog[bar % 4]
        arp = [acorde[0] + 12, acorde[1] + 12, acorde[2] + 12, acorde[1] + 12]
        f.put(chip(arp[s % 4], beat / 4, 0.125, 0.05), t, 0.55, pan=0.2)
        if s % 2 == 0:
            f.put(chip(raiz + (12 if s % 4 == 2 else 0), beat / 2 * 0.9, 0.5), t, 0.8)
        if s % 4 == 0:
            f.put(kick(0.2, 60) * 0.7, t, 0.6, drum=True)
        if s in (4, 12):
            f.put(chip_ruido(0.12), t, 0.9, drum=True)
        elif s % 2 == 1:
            f.put(chip_ruido(0.03), t, 0.4, drum=True)
        n = melodia[s]
        if bar % 2 == 1 and n is not None:
            f.put(chip(n, beat * 0.45, 0.25, 0.25), t, 0.6, pan=-0.2)


def sec_epico_menor(f, bpm):
    beat = 60 / bpm
    prog = [([48, 51, 55], 36), ([48, 51, 56], 32), ([46, 51, 55], 39), ([46, 50, 53], 34)]  # Cm Ab Eb Bb
    f.put(BOOM, f.t0, 0.8, drum=True)
    for t, k in passos(f, bpm, 0.5):
        bar, s = k // 8, k % 8
        acorde, raiz = prog[bar % 4]
        if s == 0:
            f.put(pad(acorde + [acorde[0] + 12], beat * 4 + 0.4, cutoff=1200, det=0.2, a=0.5, r=0.5, gain=0.35), t)
            f.put(tom(36, 1.0), t, 0.7, drum=True)
        f.put(ostinato(raiz + 12 + (12 if s in (3, 6) else 0)), t, 0.55, pan=-0.2 if s % 2 else 0.2)
        if s == 4:
            f.put(tom(40, 0.8), t, 0.5, drum=True)
        if s in (6, 7):
            f.put(tom(45, 0.4), t, 0.35, drum=True)


def sec_epico(f, bpm):
    beat = 60 / bpm
    prog = [([51, 55, 58], 39), ([50, 53, 58], 34), ([51, 55, 60], 36), ([51, 56, 60], 32)]  # Eb Bb Cm Ab
    vir = EV["ps3_virada"]
    for t, k in passos(f, bpm, 0.5):
        bar, s = k // 8, k % 8
        acorde, raiz = prog[bar % 4]
        forte = t >= vir - 0.05
        if s == 0:
            f.put(pad(acorde + [acorde[0] + 12, acorde[1] + 12], beat * 4 + 0.4, cutoff=2400 if forte else 1600, det=0.2, a=0.2, r=0.5, gain=0.38), t)
        f.put(ostinato(raiz + 24 + (7 if s % 4 == 3 else 0)), t, 0.5, pan=-0.2 if s % 2 else 0.2)
        if s in (0, 4) or (forte and s == 5):
            f.put(KICK, t, 0.85, drum=True)
        if s in (2, 6):
            f.put(SNARE, t, 0.55, drum=True)
        if forte:
            f.put(HC, t, 0.25, pan=0.3, drum=True)
        f.put(bass(raiz, beat * 0.45, cutoff=600), t, 0.7)
    # tema nos metais na virada
    f.put(CRASH, vir, 0.75, drum=True)
    f.put(BOOM, vir, 0.6, drum=True)
    for k, n in enumerate([63, 70, 67, 75]):
        f.put(metal([n, n - 12], beat * (0.9 if k < 3 else 3.2), gain=0.42), vir + k * beat)


def sec_moderno(f, bpm):
    beat = 60 / bpm
    prog = [([53, 56, 60], 29), ([53, 56, 61], 25), ([51, 56, 60], 32), ([51, 55, 58], 27)]  # Fm Db Ab Eb
    meme = EV["ps4_meme"]
    luz = EV["ps4_luz"]
    for t, k in passos(f, bpm):
        bar, s = k // 16, k % 16
        acorde, raiz = prog[bar % 4]
        pausa = meme - 0.02 <= t < meme + beat * 2  # respiro no carimbo do meme
        if s == 0:
            f.put(pad(acorde + [acorde[2] + 12], beat * 4 + 0.3, cutoff=1500, det=0.15, a=0.3, r=0.5, gain=0.26), t)
        if t < luz:
            continue
        if s in (0, 6, 10) and not pausa:
            f.put(sub808(raiz + 12, beat * (1.4 if s == 0 else 0.9)), t, 0.9)
            f.put(kick(0.4, 44), t, 0.85, drum=True)
            f.hits.append(t)
        if s == 8 and not pausa:
            f.put(CLAP, t, 0.65, drum=True)
            f.put(snare(200) * 0.4, t, 0.4, drum=True)
        rolo = (bar % 4 == 3 and s >= 12)
        if (s % 2 == 0 or rolo) and not pausa:
            f.put(HC, t, 0.3 if s % 4 == 0 else 0.2, pan=0.25, drum=True)
        if s in (2, 7, 11, 14) and not pausa:
            f.put(pluck(acorde[(s // 4) % 3] + 24, 0.4, 3000, 0.18), t, 0.5, pan=-0.3)
    f.sidechain(0.35)


def sec_cinematico(f, bpm):
    beat = 60 / bpm
    prog = [([50, 53, 57], 38), ([50, 53, 58], 34), ([48, 53, 57], 41), ([48, 52, 55], 36)]  # Dm Bb F C
    trinta, cem = EV["ps5_30anos"], EV["ps5_cem"]
    calmo = lambda t: trinta - 0.1 <= t < cem - 2.0
    f.put(BOOM, EV["ps5_titulo"] - 0.1, 0.9, drum=True)
    for t, k in passos(f, bpm, 0.5):
        bar, s = k // 8, k % 8
        acorde, raiz = prog[bar % 4]
        if s == 0:
            f.put(pad(acorde + [acorde[0] + 12, acorde[2] + 12], beat * 4 + 0.4, cutoff=2000, det=0.2, a=0.3, r=0.5, gain=0.34), t)
            if t >= EV["ps5_titulo"] and not calmo(t):
                f.put(BOOM * 0.6, t, 0.55, drum=True)
        if t < EV["ps5_luz"]:
            continue
        if calmo(t):
            if s in (0, 3, 6):
                f.put(piano(acorde[(s // 3) % 3] + 24, 1.6), t, 0.8, pan=0.15)
            continue
        f.put(ostinato(raiz + 24 + (12 if s in (2, 5) else 0), 0.16), t, 0.5, pan=-0.25 if s % 2 else 0.25)
        if s in (0, 3, 6):
            f.put(KICK, t, 0.6, drum=True)
        if s == 4:
            f.put(SNARE, t, 0.45, drum=True)
        if s in (6, 7) and bar % 2 == 1:
            f.put(tom(43, 0.5), t, 0.4, drum=True)
    f.put(CRASH, cem - 1.6, 0.6, drum=True)
    for k, n in enumerate([62, 69, 65, 74]):
        f.put(metal([n, n - 12], beat * (0.9 if k < 3 else 3.5), gain=0.4), cem - 1.6 + k * beat)


def sec_emocao(f, bpm):
    beat = 60 / bpm
    prog = [([53, 57, 60], 41), ([52, 55, 60], 36), ([53, 57, 62], 38), ([53, 58, 62], 34)]  # F C Dm Bb
    cor = EV["coracao"]
    fim_notas = f.t1 - 3.4
    for t, k in passos(f, bpm, 0.5):
        if t > fim_notas:
            break
        bar, s = k // 8, k % 8
        acorde, raiz = prog[bar % 4]
        if s == 0:
            f.put(pad(acorde + [acorde[0] + 12], beat * 4 + 0.5, cutoff=1300, det=0.14, a=0.6, r=0.6, gain=0.26), t)
            f.put(piano(raiz + 12, 3.0), t, 0.9)
        arp = [acorde[0] + 12, acorde[1] + 12, acorde[2] + 12, acorde[1] + 24, acorde[2] + 12, acorde[1] + 12, acorde[0] + 24, acorde[2] + 12]
        f.put(piano(arp[s], 1.4, 0.8), t, 0.75, pan=-0.2 + 0.05 * s)
        if t >= EV["total"]:
            if s in (0, 4):
                f.put(kick(0.4, 44) * 0.7, t, 0.5, drum=True)
            if s in (2, 6):
                f.put(snare(200) * 0.35, t, 0.3, drum=True)
    # o tema volta no coração
    for k, n in enumerate(TEMA):
        f.put(sino(n + 12, 2.4), cor + 1.2 + k * beat, 0.9)
        f.put(piano(n, 2.4), cor + 1.2 + k * beat, 0.7)
    # acorde final de Fá maior, longo
    f.put(pad([41, 53, 57, 60, 65, 69, 72], 4.2, cutoff=1800, a=0.3, r=2.5, gain=0.42), fim_notas)
    f.put(piano(41, 4.0), fim_notas, 1.0)
    f.put(piano(65, 4.0), fim_notas, 0.8)


# volume de cada estilo (equilibrado medindo a música contra a voz)
GANHO = {"abertura": 1.0, "projeto": 1.25, "tensao": 1.0, "anos90": 0.82, "trance": 0.82, "chip": 1.1,
         "epico_menor": 1.1, "epico": 1.0, "moderno": 0.62, "cinematico": 1.0, "emocao": 1.2}

SECOES = {
    "abertura": lambda f, s: sec_abertura(f),
    "projeto": lambda f, s: sec_projeto(f, s["bpm"]),
    "tensao": lambda f, s: sec_tensao(f, 100),
    "anos90": lambda f, s: sec_anos90(f, s["bpm"]),
    "trance": lambda f, s: sec_trance(f, s["bpm"]),
    "chip": lambda f, s: sec_chip(f, s["bpm"]),
    "epico_menor": lambda f, s: sec_epico_menor(f, s["bpm"]),
    "epico": lambda f, s: sec_epico(f, s["bpm"]),
    "moderno": lambda f, s: sec_moderno(f, s["bpm"]),
    "cinematico": lambda f, s: sec_cinematico(f, s["bpm"]),
    "emocao": lambda f, s: sec_emocao(f, s["bpm"]),
}


# ------------------------------------------------------------------ efeitos
def whoosh(d=0.6, f0=300, f1=4000):
    t = tt(d)
    x = noise(d)
    low = filt(x, "bandpass", [f0, f0 * 3])
    high = filt(x, "bandpass", [f1 / 3, min(f1, 20000)])
    w = np.sin(np.pi * t / d)
    return (low * (1 - w) + high * w * 0.7) * w ** 2 * 0.7


def impacto(big=False):
    d = 1.8 if big else 1.2
    t = tt(d)
    f = 70 * np.exp(-t * 1.5) + 32
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (2.2 if big else 3.2))
    x += filt(noise(d), "lowpass", 900) * np.exp(-t * 9) * 0.6
    if big:
        c = crash(d)
        x += c[: len(x)] * 0.9
    return np.tanh(x * 1.4) * 0.9


def brilho():
    out = np.zeros(int(1.4 * SR))
    for k, n in enumerate([84, 88, 91, 96, 100]):
        t = tt(1.2)
        x = (np.sin(2 * np.pi * midi(n) * t) + 0.3 * np.sin(2 * np.pi * midi(n) * 2.76 * t)) * np.exp(-t * 4)
        i = int(k * 0.045 * SR)
        out[i:i + len(x)] += x[: len(out) - i] * 0.16
    return out


def clique(f=2200, d=0.03):
    t = tt(d)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 180) * 0.7


def pop():
    t = tt(0.1)
    f = 500 + 700 * t / 0.1
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35) * 0.6


def carimbo():
    t = tt(0.35)
    x = np.sin(2 * np.pi * 85 * t) * np.exp(-t * 14) + filt(noise(0.35), "bandpass", [300, 3000]) * np.exp(-t * 30) * 0.8
    return np.tanh(x * 1.5) * 0.85


def foto():
    out = np.zeros(int(0.25 * SR))
    for k, dt in enumerate([0.0, 0.07]):
        x = filt(noise(0.05), "highpass", 2500) * np.exp(-tt(0.05) * 90)
        i = int(dt * SR)
        out[i:i + len(x)] += x * (0.6 if k else 0.8)
    return out


def clack():
    t = tt(0.4)
    x = sum(np.sin(2 * np.pi * fr * t) * np.exp(-t * dcy) for fr, dcy in [(930, 14), (1480, 18), (2290, 22), (3610, 30), (5200, 40)])
    x += filt(noise(0.4), "highpass", 3000) * np.exp(-t * 80)
    return x * 0.22


def ding():
    t = tt(1.6)
    return (np.sin(2 * np.pi * 1318.5 * t) + 0.4 * np.sin(2 * np.pi * 2637 * t) + 0.2 * np.sin(2 * np.pi * 3955 * t)) * np.exp(-t * 2.6) * 0.3


def subida(d=3.2):
    t = tt(d)
    f = 180 * (8 ** (t / d))
    x = filt(noise(d), "highpass", 1500) * (t / d) ** 2 * 0.5
    x += np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / d) ** 1.5 * 0.25
    return x


def contador():
    out = np.zeros(int(1.8 * SR))
    for k in range(1, 22):  # segue a curva do número na tela (easeOutCubic em 1,6 s)
        p = k / 22
        tk = (1 - (1 - p) ** (1 / 3)) * 1.6
        x = clique(3200 + 40 * k, 0.025)
        i = int(tk * SR)
        out[i:i + len(x)] += x[: len(out) - i] * 0.5
    return out


def disco():
    """Disco girando e assentando."""
    d = 1.3
    t = tt(d)
    rot = 8 + 30 * np.minimum(1, t / 0.8)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(rot) / SR)
    x = filt(noise(d), "bandpass", [400, 2500]) * 0.25 * am
    x += np.sin(2 * np.pi * np.cumsum(120 + 380 * np.minimum(1, t / 0.9)) / SR) * 0.12
    x *= env_pad(t, d, 0.05, 0.4)
    x[: int(0.4 * SR)] += clack()[: int(0.4 * SR)] * 0.7
    return x


_simb = iter([0, 1, 2, 3] * 4)


def simbolo():
    n = [79, 83, 86, 91][next(_simb)]
    x = sino(n, 1.2) * 1.6
    p = pop()
    x[: len(p)] += p * 0.3
    return x


def digital():
    out = np.zeros(int(0.6 * SR))
    for k in range(9):
        fr = rng.choice([1200, 1600, 2000, 2400, 3200])
        x = square(fr, tt(0.035), 0.5) * 0.15 * np.exp(-tt(0.035) * 30)
        i = int(k * 0.045 * SR)
        out[i:i + len(x)] += x
    return filt(out, "lowpass", 8000) + brilho()[: len(out)] * 0.4


def bandeja():
    d = 0.75
    t = tt(d)
    motor = filt(saw(95 + 15 * np.sin(2 * np.pi * 7 * t), t), "lowpass", 800) * 0.18
    motor += filt(noise(d), "bandpass", [600, 2500]) * 0.08
    x = motor * env_pad(t, d, 0.04, 0.12)
    c = clack() * 0.8
    i = int(0.6 * SR)
    x[i:] += c[: len(x) - i]
    return x


def racha():
    d = 0.45
    out = np.zeros(int(d * SR))
    for k in range(14):
        tk = (k / 14) ** 1.4 * 0.35
        x = filt(noise(0.012), "highpass", 2500) * np.exp(-tt(0.012) * 200) * (1 - k / 18)
        i = int(tk * SR)
        out[i:i + len(x)] += x * 0.8
    out += np.sin(2 * np.pi * 70 * tt(d)) * np.exp(-tt(d) * 20) * 0.4
    return out


def estilhaco():
    d = 1.4
    t = tt(d)
    x = filt(noise(d), "highpass", 1800) * np.exp(-t * 7) * 0.55
    imp = impacto()
    x[: len(imp)] += imp[: len(x)] * 0.6
    for _ in range(45):
        tk = rng.random() ** 1.8 * 1.1
        fr = rng.uniform(3000, 9000)
        dd = rng.uniform(0.04, 0.18)
        y = np.sin(2 * np.pi * fr * tt(dd)) * np.exp(-tt(dd) * 30) * rng.uniform(0.05, 0.16)
        i = int(tk * SR)
        x[i:i + len(y)] += y[: len(x) - i]
    return x


def tampa():
    x = clack() * 0.6
    t = tt(0.4)
    x[: len(t)] += np.sin(2 * np.pi * 110 * t) * np.exp(-t * 25) * 0.4
    return x


def spot():
    d = 2.0
    t = tt(d)
    x = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 9) * 0.8
    x += filt(noise(d), "bandpass", [150, 1800]) * np.exp(-t * 18) * 0.5
    x += np.sin(2 * np.pi * 120 * t) * 0.04 * np.exp(-t * 1.5)  # zumbido do refletor
    return np.tanh(x * 1.3)


def botao():
    t = tt(0.06)
    x = np.sin(2 * np.pi * 260 * t) * np.exp(-t * 90) * 0.4
    c = clique(1300, 0.03)
    x[: len(c)] += c * 0.6
    return x


def apito():
    out = np.zeros(int(0.9 * SR))
    for a, b in [(0.0, 0.16), (0.24, 0.7)]:
        d = b - a
        t = tt(d)
        trinado = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 28 * t))
        x = np.sin(2 * np.pi * 2850 * t + 0.4 * np.sin(2 * np.pi * 28 * t)) * trinado
        x += filt(noise(d), "bandpass", [2400, 3600]) * 0.25
        x *= env_pad(t, d, 0.01, 0.04) * 0.25
        out[int(a * SR):int(a * SR) + len(x)] += x
    return out


def descida():
    d = 1.1
    t = tt(d)
    f = 820 * (0.15 ** (t / d))
    x = filt(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), "lowpass", 2500) * 0.18
    return x * env_pad(t, d, 0.02, 0.3)


def liga_luz():
    d = 0.9
    t = tt(d)
    f = 180 * (4.5 ** np.minimum(1, t / 0.45))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 + np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) * 0.1
    x += np.sin(2 * np.pi * 60 * t) * 0.15
    return x * env_pad(t, d, 0.03, 0.4) + brilho()[: len(t)] * 0.5


def haptico():
    out = np.zeros(int(1.2 * SR))
    for k in range(5):
        d = 0.11
        t = tt(d)
        x = np.tanh((np.sin(2 * np.pi * 52 * t) + 0.5 * np.sin(2 * np.pi * 104 * t)) * 2) * env_pad(t, d, 0.01, 0.03)
        i = int(k * 0.2 * SR)
        out[i:i + len(x)] += x * (0.5 - k * 0.06)
    return out


def whoosh_simbolos():
    x = whoosh(0.9, 200, 7000) * 1.1
    b = brilho() * 0.35
    i = int(0.4 * SR)
    y = np.zeros(i + len(b))
    y[: len(x)] += x
    y[i:] += b
    return y


SFX = {
    "whoosh": lambda: whoosh(0.6),
    "whoosh_lento": lambda: whoosh(1.6, 150, 3000) * 1.1,
    "whoosh_simbolos": whoosh_simbolos,
    "impacto": impacto,
    "impacto_grande": lambda: impacto(True),
    "brilho": brilho, "clique": clique, "pop": pop, "carimbo": carimbo, "flash_foto": foto, "ding": ding,
    "subida": lambda: subida(2.2), "subida_curta": lambda: subida(0.8) * 1.2, "contador": contador,
    "disco": disco, "simbolo": simbolo, "digital": digital, "bandeja": bandeja, "racha": racha,
    "estilhaco": estilhaco, "tampa": tampa, "spot": spot, "botao": botao, "apito": apito,
    "descida": descida, "liga_luz": liga_luz, "haptico": haptico,
}
SFX_GAIN = {"whoosh": 0.5, "whoosh_lento": 0.6, "whoosh_simbolos": 0.6, "impacto": 0.85, "impacto_grande": 1.0,
            "brilho": 0.7, "carimbo": 0.8, "contador": 0.75, "subida": 0.45, "subida_curta": 0.4, "apito": 0.55,
            "estilhaco": 0.5, "haptico": 0.9, "spot": 0.8, "racha": 0.5, "simbolo": 0.75, "flash_foto": 0.35,
            "descida": 1.1, "digital": 0.9}


# ------------------------------------------------------------------ reverb (sala simples por convolução)
def reverb(x, seg=2.2, tom=5000, mix=0.2):
    t = tt(seg)
    ir = np.stack([filt(noise(seg), "lowpass", tom) * np.exp(-t * 3.2) for _ in range(2)], axis=1)
    ir[: int(0.012 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2, axis=0))
    wet = np.stack([oaconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], axis=1)
    return x + wet * mix


# ------------------------------------------------------------------ montagem
def main():
    mus = np.zeros((N, 2))
    dr = np.zeros((N, 2))
    for sec in TL["musica"]:
        t0, t1, tipo = sec["ini"], sec["fim"], sec["tipo"]
        cauda = 3.0 if tipo == "emocao" else 1.0
        f = Faixa(t0, t1, cauda)
        SECOES[tipo](f, sec)
        # recorte: entra seco, sai com rampa curta (os símbolos da transição cobrem a troca)
        g = np.full(f.n, GANHO[tipo])
        r = int(0.012 * SR)
        g[:r] *= np.linspace(0, 1, r)
        fim = int((t1 - t0) * SR)
        if tipo != "emocao":
            k = np.arange(f.n - fim)
            g[fim:] *= np.exp(-k / (0.18 * SR))
        a = int(t0 * SR)
        b = min(N, a + f.n)
        mus[a:b] += (f.mus * g[:, None])[: b - a]
        dr[a:b] += (f.dr * g[:, None])[: b - a]
        print(f"  {sec['secao']:<12} {tipo:<12} {t0:7.2f}–{t1:7.2f}")
    musica = reverb(mus * 0.55, mix=0.28) + reverb(dr * 0.6, seg=1.2, mix=0.1)
    musica *= 0.75

    # narração
    voz = np.zeros((N, 2))
    for fid, fl in TL["falas"].items():
        x, sr = sf.read(BUILD / "voz" / f"{fid}.wav")
        if x.ndim == 2:
            x = x.mean(axis=1)
        if sr != SR:
            x = resample_poly(x, SR, sr)
        x = filt(x, "highpass", 85)
        x = x + filt(x, "bandpass", [2500, 6000]) * 0.25  # presença
        i = int(fl["t"] * SR)
        j = min(N, i + len(x))
        voz[i:j] += stereo(x[: j - i])
    pk = np.max(np.abs(voz)) or 1
    voz = np.tanh(voz / pk * 1.6) / np.tanh(1.6) * 0.8  # compressão leve
    voz = reverb(voz, seg=0.8, tom=4000, mix=0.06)

    # ducking: a música abaixa quando a voz fala (ataque rápido, soltura lenta)
    env = np.abs(voz[:, 0])
    win = int(0.04 * SR)
    env = np.convolve(env, np.ones(win) / win, mode="same")
    env = np.minimum(1, env / 0.04)
    blocos = env[::64].copy()
    rel = np.exp(-1 / (0.35 * SR / 64))
    for i in range(1, len(blocos)):
        blocos[i] = max(blocos[i], blocos[i - 1] * rel)
    sm = np.repeat(blocos, 64)[:N]
    musica *= (1 - 0.62 * sm)[:, None]

    # efeitos
    fx = np.zeros((N, 2))
    for nome, t in TL["sfx"]:
        x = SFX[nome]()
        i = int(t * SR)
        j = min(N, i + len(x))
        if j > i:
            fx[i:j] += stereo(x[: j - i], float(rng.uniform(-0.25, 0.25))) * SFX_GAIN.get(nome, 0.7)
    fx = reverb(fx, seg=1.4, mix=0.15)

    mix = musica * 0.85 + voz * 1.0 + fx * 0.6
    mix = mix[: int(DUR * SR)]
    end = int(1.2 * SR)
    mix[-end:] *= np.linspace(1, 0, end)[:, None] ** 2
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    mix /= max(1e-6, np.max(np.abs(mix))) / 0.95
    (BUILD / "audio").mkdir(parents=True, exist_ok=True)
    sf.write(BUILD / "audio" / "mix.wav", mix.astype(np.float32), SR, subtype="FLOAT")
    sf.write(BUILD / "audio" / "musica.wav", (musica[: int(DUR * SR)] * 0.85).astype(np.float32), SR, subtype="FLOAT")
    sf.write(BUILD / "audio" / "voz.wav", voz[: int(DUR * SR)].astype(np.float32), SR, subtype="FLOAT")
    sf.write(BUILD / "audio" / "efeitos.wav", (fx[: int(DUR * SR)] * 0.6).astype(np.float32), SR, subtype="FLOAT")
    print("mix pronto:", BUILD / "audio" / "mix.wav", f"{DUR:.1f}s")


if __name__ == "__main__":
    main()
