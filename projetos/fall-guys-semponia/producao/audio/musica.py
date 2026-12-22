"""Trilha original do trailer, composta em código e encaixada nos cortes do vídeo.

Uso: python3 audio/musica.py [banco.sf2]   ->  build/musica.wav
Um tema só (T1..T8) costura o filme: violão em São Paulo, pop nas arenas, piano na sala dos eliminados,
épico na Coroa Montanha e versão alegre no "Em Breve!". Instrumentos: FluidSynth + sintetizadores em numpy.
"""
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import mido
import numpy as np
from numba import njit

from comum import BUILD, SR, ad, comprime, est, filt, grava, le, norm, pan, poe, prateleira, rampa, reverb, satura, semente, sino, tempo, tt, varre

SF2 = next((a for a in sys.argv[1:] if a.endswith(".sf2")), "/usr/share/sounds/sf2/FluidR3_GM.sf2")
B = 0.4  # 150 bpm
DUR = tempo()["duracao"]
N = int((DUR + 3) * SR)
SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def n(s):
    """'F#5' -> número MIDI"""
    if isinstance(s, (int, float)):
        return int(s)
    k = SEMI[s[0]]
    s = s[1:]
    while s and s[0] in "#b":
        k += 1 if s[0] == "#" else -1
        s = s[1:]
    return k + 12 * (int(s) + 1)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------------ instrumentos de amostra (FluidSynth)
class Faixa:
    todas = {}

    def __init__(self, nome, prog, bateria=False):
        self.nome, self.prog, self.bateria, self.ev, self.dobra = nome, prog, bateria, [], []
        Faixa.todas[nome] = self

    def __call__(self, t, notas, d, v=90, arp=0.0, hum=0.004):
        r = semente(f"{self.nome}{t:.3f}")
        for i, q in enumerate(notas if isinstance(notas, (list, tuple)) else [notas]):
            self.ev.append((max(0, t + i * arp + r.uniform(-hum, hum)), d, n(q), int(np.clip(v + r.integers(-4, 5), 1, 127))))
        return self

    def desliza(self, t, d, semis):
        """pitch bend (até 12 semitons)"""
        k = 24
        for i in range(k + 1):
            self.dobra.append((t + d * i / k, semis * i / k))
        self.dobra.append((t + d + 0.25, 0))

    def midi(self, caminho):
        m = mido.MidiFile(ticks_per_beat=960)
        tr = mido.MidiTrack()
        m.tracks.append(tr)
        c = 9 if self.bateria else 0
        ev = [(0, 0, mido.MetaMessage("set_tempo", tempo=500000)), (0, 1, mido.Message("program_change", channel=c, program=self.prog)), (0, 1, mido.Message("control_change", channel=c, control=91, value=0)), (0, 1, mido.Message("control_change", channel=c, control=93, value=0)), (0, 1, mido.Message("control_change", channel=c, control=101, value=0)), (0, 2, mido.Message("control_change", channel=c, control=100, value=0)), (0, 3, mido.Message("control_change", channel=c, control=6, value=12))]
        for t, d, q, v in self.ev:
            ev.append((t, 5, mido.Message("note_on", channel=c, note=q, velocity=v)))
            ev.append((t + d, 4, mido.Message("note_off", channel=c, note=q)))
        for t, s in self.dobra:
            ev.append((t, 3, mido.Message("pitchwheel", channel=c, pitch=int(np.clip(s / 12 * 8191, -8192, 8191)))))
        ev.sort(key=lambda e: (e[0], e[1]))
        ult = 0
        for t, _, msg in ev:
            k = int(round(t * 1920))
            msg.time = k - ult
            ult = k
            tr.append(msg)
        m.save(caminho)

    def toca(self, pasta):
        a, w = pasta / f"{self.nome}.mid", pasta / f"{self.nome}.wav"
        self.midi(str(a))
        subprocess.run(["fluidsynth", "-ni", "-R", "0", "-C", "0", "-g", "0.6", "-r", str(SR), "-O", "float", "-F", str(w), SF2, str(a)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x = le(w)
        y = np.zeros((N, 2))
        k = min(N, len(x))
        y[:k] = x[:k]
        return y


violao, rhodes, baixo_ac, flauta = Faixa("violao", 24), Faixa("rhodes", 4), Faixa("baixo_ac", 32), Faixa("flauta", 73)
piano, cordas, lentas, tremolo, pizz = Faixa("piano", 0), Faixa("cordas", 48), Faixa("lentas", 49), Faixa("tremolo", 44), Faixa("pizz", 45)
metais, trompas, trombone, trompete, surdina = Faixa("metais", 61), Faixa("trompas", 60), Faixa("trombone", 57), Faixa("trompete", 56), Faixa("surdina", 59)
coro, coro2, golpe, timpano = Faixa("coro", 52), Faixa("coro2", 53), Faixa("golpe", 55), Faixa("timpano", 47)
marimba, glock, tambor_aco, assovio, caixinha, celesta = Faixa("marimba", 12), Faixa("glock", 9), Faixa("tambor_aco", 114), Faixa("assovio", 78), Faixa("caixinha", 10), Faixa("celesta", 8)
vidro, contrabaixo = Faixa("vidro", 92), Faixa("contrabaixo", 43)
kit, kit_leve, kit_orq, taiko = Faixa("kit", 16, True), Faixa("kit_leve", 40, True), Faixa("kit_orq", 48, True), Faixa("taiko", 116)

# ------------------------------------------------------------------ sintetizadores
sint = {k: np.zeros((N, 2)) for k in ("guitarra", "super", "lead", "baixo", "bumbo", "caixa", "palma", "sobe", "arp", "sub")}
BATIDAS = []  # tempos de bumbo (para o "respiro" dos pads)


@njit(cache=True)
def _ks(nt, per, ganho, b, exc):
    lp = b
    fr = per - lp
    L = int(np.floor(fr - 0.2))
    d = fr - L
    c = (1 - d) / (1 + d)
    buf = np.zeros(L)
    out = np.empty(nt)
    i = 0
    x1 = 0.0
    a1 = 0.0
    y1 = 0.0
    for k in range(nt):
        v = buf[i]
        f = ganho * ((1 - b) * v + b * x1)
        x1 = v
        y = c * f + a1 - c * y1
        a1 = f
        y1 = y
        s = y + (exc[k] if k < len(exc) else 0.0)
        buf[i] = s
        out[k] = s
        i = i + 1
        if i >= L:
            i = 0
    return out


def corda(m, d, mudo, r):
    f = hz(m)
    per = SR / f
    nt = int((d + 0.05) * SR)
    e = r.standard_normal(int(per) + 1)
    e = filt(e, "lowpass", 2600 if mudo else 5200)
    e -= e.mean()
    t60 = 0.16 if mudo else 3.2
    g = 10 ** (-3 / (t60 * f))
    y = _ks(nt, per, min(g, 0.9995), 0.5 if mudo else 0.32, e / (np.max(np.abs(e)) + 1e-9))
    t = np.arange(nt) / SR
    return y * np.minimum(1, (d + 0.05 - t) / 0.03)


def amp(x):
    """amplificador e caixa de guitarra"""
    x = filt(x, "highpass", 95)
    x = sino(x, 750, 5, 0.7)
    x = np.tanh(x * 9)
    x = filt(x, "highpass", 80)
    x = np.tanh(x * 2.6 + 0.12) - np.tanh(0.12)
    x = filt(x, "lowpass", 4700, 4)
    x = sino(sino(sino(x, 115, 3.5, 1.0), 430, -3, 0.9), 2500, 4.5, 1.1)
    return filt(x, "highpass", 70)


_g_ev = []


def guitarra(t, notas, d, mudo=False, v=1.0):
    _g_ev.append((t, [n(q) for q in notas], d, mudo, v))


def fecha_guitarra():
    for lado in (0, 1):
        r = semente(f"guit{lado}")
        di = np.zeros(N)
        for t, ns, d, mudo, v in _g_ev:
            for i, m in enumerate(ns):
                y = corda(m + r.uniform(-0.04, 0.04), d, mudo, r) * v
                k = int((t + i * 0.004 + r.uniform(0, 0.009)) * SR)
                di[k:k + len(y)] += y[: max(0, N - k)] * 0.55
        x = amp(di)
        sint["guitarra"] += pan(x, -0.82 if lado == 0 else 0.82)


def poder(raiz):
    r = n(raiz)
    return [r, r + 7, r + 12]


def onda_serra(f, vozes=7, det=0.16, r=None):
    """serras desafinadas em estéreo. f = vetor de frequência"""
    r = r or np.random.default_rng(3)
    y = np.zeros((len(f), 2))
    for k in range(vozes):
        q = (k - (vozes - 1) / 2) / max(1, (vozes - 1) / 2)
        fk = f * 2 ** (q * det / 12)
        ph = (np.cumsum(fk) / SR + r.random()) % 1
        dt = np.clip(fk / SR, 1e-6, 0.5)
        s = 2 * ph - 1
        a = ph < dt  # corrige o serrilhado digital (polyBLEP)
        u = ph[a] / dt[a]
        s[a] -= u + u - u * u - 1
        a = ph > 1 - dt
        u = (ph[a] - 1) / dt[a]
        s[a] -= u * u + u + u + 1
        y += pan(s, q * 0.75) / vozes
    return y


def super_acorde(t, notas, d, v=1.0, f0=900, f1=6500, abre=0.05, solta=0.12, bus="super"):
    tq = tt(d + solta)
    r = semente(f"sup{t:.2f}")
    y = sum(onda_serra(np.full(len(tq), hz(n(q))), r=r) for q in notas) / len(notas) ** 0.7
    c = f0 + (f1 - f0) * np.minimum(1, tq / max(abre, 1e-3)) * np.exp(-tq / max(d, 0.2) * 0.7)
    y = varre(y, 0, 0, "lowpass", 0.8, curva=c)
    e = np.minimum(1, tq / 0.006) * np.minimum(1, (d + solta - tq) / solta)
    poe(sint[bus], y * e[:, None], t, 0.5 * v)


def lead(t, mel, u, v=1.0, oit=0, brilho=5200):
    """melodia de sintetizador com portamento. mel = [(nota, colcheias), ...], u = duração da colcheia"""
    tot = sum(d for _, d in mel) * u
    nt = int((tot + 0.12) * SR)
    f = np.zeros(nt)
    e = np.zeros(nt)
    k = 0.0
    for q, d in mel:
        a, b = int(k * SR), int((k + d * u) * SR)
        if q:
            f[a:] = hz(n(q) + 12 * oit)
            tq = np.arange(b - a) / SR
            e[a:b] = np.minimum(1, tq / 0.008) * (0.72 + 0.28 * np.exp(-tq / 0.12)) * np.minimum(1, (d * u - tq) / 0.02 + 0.15).clip(0, 1)
        k += d * u
    f[f == 0] = f[f > 0][0]
    lf = np.log2(f)
    lf = filt(lf - lf[0], "lowpass", 22, 1) + lf[0]
    tq = np.arange(nt) / SR
    f = 2 ** (lf + 0.012 * np.sin(2 * np.pi * 5.6 * tq) * np.minimum(1, tq / 0.5) / 1.6)
    y = onda_serra(f, 5, 0.13, semente(f"lead{t:.2f}"))
    ph = np.cumsum(f) / SR
    y += est(np.tanh(3 * np.sin(2 * np.pi * ph)) * 0.32)
    y = filt(y, "lowpass", brilho) * e[:, None]
    poe(sint["lead"], y, t, 0.42 * v)


def baixo(t, nota, d, v=1.0, brilho=900, sujo=1.6):
    tq = tt(d)
    f = hz(n(nota))
    r = semente(f"bx{t:.2f}")
    s = onda_serra(np.full(len(tq), f), 2, 0.05, r).mean(1)
    s = varre(s, 0, 0, "lowpass", 1.0, curva=180 + brilho * np.exp(-tq / 0.11))
    y = satura(s * 0.8 + np.sin(2 * np.pi * f * tq) * 0.75, sujo) * np.minimum(1, tq / 0.004) * np.minimum(1, (d - tq) / 0.02)
    poe(sint["baixo"], y, t, 0.52 * v)


def sub808(t, nota, d, v=1.0, cai=0):
    tq = tt(d)
    f = hz(n(nota)) * 2 ** (cai * (tq / d) ** 2 / 12) * (1 + 1.6 * np.exp(-tq / 0.018))
    y = np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * 2.0) * np.exp(-tq / (d * 0.8)) * np.minimum(1, (d - tq) / 0.03)
    poe(sint["sub"], y, t, 0.6 * v)


def _bumbo():
    t = tt(0.36)
    f = 46 + 95 * np.exp(-t * 34) + 700 * np.exp(-t * 260)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8.5)
    x += filt(semente("bumbo").standard_normal(len(t)), "highpass", 2500) * np.exp(-t * 420) * 0.25
    return np.tanh(x * 1.9)


def _caixa():
    t = tt(0.3)
    r = semente("caixa").standard_normal(len(t))
    x = filt(r, "bandpass", [1400, 9000]) * np.exp(-t * 17) * 0.9 + (np.sin(2 * np.pi * 196 * t) + 0.6 * np.sin(2 * np.pi * 331 * t)) * np.exp(-t * 26) * 0.6
    return reverb(np.tanh(x * 1.6), 0.16, 0.5, 7000, 0.004, 5)


def _palma():
    t = tt(0.26)
    r = semente("palma").standard_normal((len(t), 2))
    e = sum(np.where(t >= d, np.exp(-(t - d) * k), 0) for d, k in ((0, 260), (0.011, 260), (0.021, 240), (0.031, 24)))
    return filt(r, "bandpass", [900, 6500]) * e[:, None] * 0.7


BUMBO, CAIXA, PALMA = _bumbo(), _caixa(), _palma()


def bumbo(t, v=1.0):
    poe(sint["bumbo"], BUMBO, t, 0.8 * v)
    BATIDAS.append(t)


def caixa(t, v=1.0):
    poe(sint["caixa"], CAIXA, t, 0.62 * v)


def palma(t, v=1.0):
    poe(sint["palma"], PALMA, t, 0.6 * v)


def sobe(t0, t1, v=1.0, f0=300, f1=9000, tom=True, corte=0.0):
    """ruído (e tom) subindo até t1"""
    d = t1 - t0 - corte
    tq = tt(d)
    r = semente(f"sobe{t0:.2f}")
    u = tq / d
    y = varre(r.standard_normal((len(tq), 2)), 0, 0, "bandpass", 1.4, curva=f0 * (f1 / f0) ** u) * (u**2.2)[:, None] * 0.7
    if tom:
        y += onda_serra(110 * 2 ** (u * 2.6), 5, 0.4, r) * (u**2.6)[:, None] * 0.22
    poe(sint["sobe"], rampa(y, 0.01, 0.012), t0, 0.5 * v)


def arp(t, notas, passo, vezes, v=1.0, quad=False, brilho=3800):
    for i in range(vezes):
        q = n(notas[i % len(notas)]) + 12 * 0
        tq = tt(passo * 1.7)
        f = hz(q)
        if quad:
            y = np.sign(np.sin(2 * np.pi * f * tq)) * 0.4 * ad(tq, 0.002, passo * 0.7)
            y = est(filt(y, "lowpass", 7000))
        else:
            y = varre(onda_serra(np.full(len(tq), f), 3, 0.12, semente(f"arp{i}")), 0, 0, "lowpass", 1.6, curva=400 + brilho * (0.4 + 0.6 * i / max(1, vezes - 1)) * np.exp(-tq / 0.07)) * ad(tq, 0.002, passo * 1.1)[:, None]
        poe(sint["arp"], pan(y, 0.55 * np.sin(i * 1.9)), t + i * passo, 0.4 * v * (0.55 + 0.45 * i / max(1, vezes - 1)))


# ------------------------------------------------------------------ tema (nota, colcheias) e harmonia
T1 = [("E5", 3), ("D5", 1), ("E5", 2), ("G5", 2)]
T2 = [("F#5", 3), ("E5", 1), ("D5", 2), ("A4", 2)]
T3 = [("B4", 2), ("D5", 2), ("F#5", 2), ("E5", 1), ("D5", 1)]
T4 = [("E5", 6), ("B4", 1), ("D5", 1)]
T6 = [("A5", 3), ("G5", 1), ("F#5", 2), ("D5", 2)]
T7 = [("G5", 3), ("A5", 1), ("B5", 2), ("D6", 2)]
T8 = [("B5", 4), ("A5", 2), ("F#5", 2)]
AC = {"C": ["C4", "E4", "G4"], "D": ["D4", "F#4", "A4"], "Bm": ["B3", "D4", "F#4"], "Em": ["E4", "G4", "B4"], "G": ["G3", "B3", "D4"], "B7": ["B3", "D#4", "F#4", "A4"], "Am": ["A3", "C4", "E4"], "F": ["F4", "A4", "C5"], "E": ["E4", "G#4", "B4"], "Bb": ["Bb3", "D4", "F4"], "Ddim": ["D4", "F4", "Ab4"], "A": ["A3", "C#4", "E4"]}
RZ = {"C": "C", "D": "D", "Bm": "B", "Em": "E", "G": "G", "B7": "B", "Am": "A", "F": "F", "E": "E", "Bb": "Bb", "A": "A", "Ddim": "D"}


def canta(fx, t, mel, u, v=90, oit=0, lig=0.95, dobra=None):
    for q, d in mel:
        if q:
            fx(t, [n(q) + 12 * oit] + ([n(q) + 12 * oit + dobra] if dobra else []), d * u * lig, v)
        t += d * u
    return t


def mais(ac, o):
    return [n(q) + 12 * o for q in AC[ac]]


def raiz(ac, o):
    return n(RZ[ac] + str(o))


# ------------------------------------------------------------------ 1. São Paulo à noite (0 a 11)
def sao_paulo():
    u, comp = 0.2, 3.2
    vozes = {"C": (48, [55, 59, 64]), "D": (50, [54, 60, 64]), "Bm": (47, [54, 57, 62]), "Em": (40, [55, 59, 62, 66])}
    for i, (ac, mel) in enumerate(zip(("C", "D", "Bm", "Em"), (T1, T2, T3, T4))):
        t = i * comp
        b, ch = vozes[ac]
        for k in (0, 8):
            violao(t + k * u, b if k == 0 else b + (7 if b < 50 else -5), 1.3, 78)
        for k, d, v in ((0, 0.5, 58), (3, 0.5, 66), (6, 0.8, 70), (10, 0.5, 64), (13, 0.6, 68)):
            violao(t + k * u, ch, d, v, arp=0.012)
        rhodes(t, [q + 12 for q in ch], comp * 0.98, 44, arp=0.03)
        baixo_ac(t, b - 12 if b > 45 else b, 1.1, 78)
        baixo_ac(t + 1.5, b - 12 + 7 if b > 45 else b + 7, 0.25, 58)
        baixo_ac(t + 1.6, b - 12 if b > 45 else b, 0.9, 70)
        for k in range(16):
            kit_leve(t + k * u, 82 if k % 2 else 42, 0.1, 30 + 14 * (k % 4 == 2))
        for k in (4, 12):
            kit_leve(t + k * u, 38, 0.2, 44)
        kit_leve(t, 36, 0.2, 52)
        kit_leve(t + 7 * u, 36, 0.2, 40)
        kit_leve(t + 8 * u, 36, 0.2, 50)
        canta(violao, t, mel, 0.4, 88, 0, 1.2)
        if i:
            canta(flauta, t, mel, 0.4, 62, 1, 0.98)


# ------------------------------------------------------------------ 2. plantão (10,95 a 17)
def jornal():
    t = 10.95
    for i, q in enumerate(("E4", "F#4", "G4", "A4", "B4", "D5", "E5", "F#5", "G5")):
        cordas(t + i * 0.05, [q, n(q) + 12], 0.07, 84 + i * 4)
    for k in range(9):
        timpano(t + k * 0.05, "B2", 0.1, 60 + k * 6)
    t = 11.4
    metais(t, ["E4", "B4", "E5", "G5"], 0.28, 112)
    metais(t + 0.3, ["E4", "B4", "E5", "G5"], 0.09, 100)
    metais(t + 0.4, ["F#4", "B4", "F#5", "A5"], 0.5, 112)
    trombone(t, ["E2", "E3"], 0.3, 110)
    trombone(t + 0.4, ["B2", "D3"], 0.5, 106)
    timpano(t, "E2", 0.5, 118)
    timpano(t + 0.4, "B2", 0.5, 112)
    kit_orq(t, 49, 1.5, 92)
    pad = [("Em", 12.2), ("C", 13.8), ("Am", 14.6), ("B7", 15.4)]
    for i, (ac, a) in enumerate(pad):
        b = pad[i + 1][1] if i < 3 else 16.45
        lentas(a, mais(ac, 0), b - a, 58)
        k = 0
        while a + k * 0.1 < b - 1e-6:
            q = mais(ac, 0)
            seq = [q[0], q[0], q[1], q[0], q[2], q[0], q[1], q[0]]
            pizz(a + k * 0.1, seq[k % 8] + 12, 0.08, 62 + 14 * (k % 4 == 0))
            if k % 2 == 0:
                baixo(a + k * 0.1, raiz(ac, 1), 0.13, 0.5 + 0.2 * (k % 4 == 0), 500)
            kit(a + k * 0.1, 76 if k % 4 == 0 else 42, 0.05, 40 if k % 4 else 58)
            k += 1
    sobe(14.4, 16.42, 0.5, 200, 5000)


# ------------------------------------------------------------------ 3. susto e apagão (17 a 22)
def suspense():
    tremolo(17.14, ["E5", "F5", "B5"], 1.42, 104)
    tremolo(17.14, ["E3", "Bb3"], 1.42, 96)
    contrabaixo(17.14, ["E1", "E2"], 1.45, 112)
    timpano(17.14, "E2", 0.7, 120)
    pizz(17.14, ["E4", "Bb4", "E5"], 0.2, 118)
    golpe(17.14, ["E3", "E4"], 0.5, 84)
    for t in (17.5, 17.9, 18.3):
        contrabaixo(t, "E1", 0.12, 96)
    # escuro: quase nada
    t = 19.35
    vidro(t, ["B4", "F5"], 2.7, 56)
    lentas(t + 0.2, ["E2", "Bb2"], 2.6, 48)
    for a, q, v in ((19.6, "E2", 62), (20.35, "F2", 54), (21.1, "E2", 62)):
        piano(a, [q, n(q) + 12], 1.4, v)
    for a, q in ((20.0, "B5"), (20.75, "Bb5"), (21.5, "F6")):
        celesta(a, q, 0.9, 50)
    tremolo(20.9, ["E4", "F4"], 1.62, 78)
    for k in range(3):
        sub808(20.4 + k * 0.72, "E1", 0.3, 0.55)
        sub808(20.4 + k * 0.72 + 0.17, "E1", 0.28, 0.4)
    sobe(21.0, 22.54, 0.8, 120, 3500)


# ------------------------------------------------------------------ 4. riff do vilão
RIFF = [(0, "E2", 1, 1), (2, "E2", 1, 1), (3, "E2", 1, 1), (5, "E2", 1, 1), (6, "E2", 1, 1), (8, "F2", 2, 0), (10, "E2", 1, 1), (11, "E2", 1, 1), (12, "Bb2", 3, 0), (15, "A2", 1, 0)]
RIFF2 = [(0, "E2", 1, 1), (2, "E2", 1, 1), (3, "E2", 1, 1), (5, "E2", 1, 1), (6, "G2", 2, 0), (8, "F2", 2, 0), (10, "E2", 1, 1), (11, "E2", 1, 1), (12, "D#2", 4, 0)]


def riff(t, passos=16, v=1.0, qual=RIFF, bat=True, sub=True):
    for k, q, d, m in qual:
        if k >= passos:
            break
        d = min(d, passos - k)
        guitarra(t + k * 0.1, poder(q) if not m else [n(q), n(q) + 7], d * 0.1 * (0.8 if m else 1.02), bool(m), v)
        if sub and not m or k == 0:
            sub808(t + k * 0.1, n(q) - 12, max(0.2, d * 0.1 + 0.12), 0.75 * v)
    if bat:
        for k in (0, 3, 6, 10):
            if k < passos:
                bumbo(t + k * 0.1, 0.95 * v)
                kit(t + k * 0.1, 36, 0.1, 112 * v)
        if passos > 8:
            caixa(t + 0.8, 1.0 * v)
            kit(t + 0.8, 38, 0.2, 120 * v)
        for k in range(passos):
            kit(t + k * 0.1, 42, 0.05, 52 + 24 * (k % 4 == 0))
        kit(t, 49, 1.0, 100 * v)


def vilao():
    t = 23.12
    golpe(t, ["E2", "E3", "E4"], 0.6, 112)
    coro(t, ["E3", "B3", "E4", "F4"], 1.0, 96)
    trombone(t, ["E2", "B2", "E3"], 1.0, 118)
    timpano(t, "E2", 1.0, 122)
    riff(t, 11, 1.0)
    t = 24.22
    riff(t, 16, 0.72, RIFF2)
    riff(t + 1.6, 10, 0.72, RIFF)
    coro(24.22, ["E3", "B3"], 1.6, 60)
    coro(25.82, ["F3", "C4"], 0.95, 66)
    # a risada pega a música no susto
    t = 26.72
    guitarra(t, poder("E2"), 0.5, False, 1.0)
    golpe(t, ["E3", "Bb3", "E4"], 0.4, 106)
    timpano(t, "E2", 0.5, 116)
    tremolo(t, ["E5", "F5", "Bb5"], 0.5, 90)


# ------------------------------------------------------------------ 5. portal (27,2 a 36)
def portal():
    sobe(27.2, 27.92, 1.0, 200, 8000)
    arp(27.2, ["E4", "G4", "B4", "D5", "E5", "G5", "B5", "E6"], 0.045, 16, 0.8)
    for k in range(9):
        taiko(27.2 + k * 0.08, 48, 0.2, 50 + k * 8)
    mud = [("Em", 27.92, "E"), ("F", 29.2, "F"), ("D", 31.0, "F#"), ("G", 32.2, "G"), ("E", 33.0, "G#")]
    for i, (ac, a, rz) in enumerate(mud):
        b = mud[i + 1][1] if i < 4 else 33.8
        d = b - a
        coro(a, mais(ac, 0) + [mais(ac, 1)[0]], d, 84 + i * 8)
        tremolo(a, mais(ac, 1), d, 80 + i * 8)
        trombone(a, [n(rz + "2"), n(rz + "1")], min(d, 1.1), 116)
        trompas(a, [n(rz + "3"), mais(ac, 0)[1]], min(d, 1.1), 108)
        contrabaixo(a, n(rz + "1"), d, 104)
        golpe(a, mais(ac, 0), 0.3, 86 + i * 5)
        kit_orq(a, 49, 1.2, 84 + i * 6)
        sub808(a, n(rz + "1"), min(1.0, d), 0.9)
        q = mais(ac, 0) + mais(ac, 1) + mais(ac, 2)[:2]
        k = int(round(d / 0.1))
        arp(a, q + q[::-1][1:-1], 0.1, k, 0.55 + 0.1 * i, brilho=2200 + 900 * i)
        for j in range(k):
            q2 = mais(ac, 1)
            cordas(a + j * 0.1, q2[(0, 1, 2, 1)[j % 4]], 0.09, 74 + i * 7 + 10 * (j % 4 == 0))
    t = 27.92
    while t < 33.8:  # tambores acelerando
        dens = 0.4 if t < 31.0 else 0.2 if t < 33.0 else 0.1
        taiko(t, 45 if int(round(t / 0.4)) % 2 else 41, 0.3, 96 if dens > 0.15 else 86)
        if dens < 0.3:
            caixa(t, 0.25)
        t += dens
    sobe(32.6, 33.8, 0.8, 300, 9000)
    # túnel: tudo sobe junto e some
    sobe(33.8, 35.92, 1.25, 160, 11000)
    lentas(33.8, ["E3", "B3", "E4"], 1.05, 92)
    lentas(34.85, ["F#3", "C#4", "F#4"], 1.05, 104)
    coro(33.8, ["B4", "E5"], 1.05, 96)
    coro(34.85, ["C#5", "F#5"], 1.05, 110)
    tremolo(33.8, ["E5", "B5"], 2.1, 104)
    tremolo.desliza(33.8, 2.05, 7)
    k = 0
    t = 33.8
    while t < 35.9:
        p = 0.1 if t < 34.9 else 0.05
        caixa(t, 0.16 + 0.5 * (t - 33.8) / 2.1)
        kit_orq(t, 38, 0.05, 50 + 60 * (t - 33.8) / 2.1)
        t += p
        k += 1


# ------------------------------------------------------------------ 6. pop das arenas
def pop(t, ac, tempos=4, v=1.0, bat=True, guit=True, baixo8=True, pad=True, prato=False):
    """um compasso (ou menos) de levada pop a 150 bpm"""
    d = tempos * B
    if pad:
        for k in range(tempos):  # acordes no contratempo
            super_acorde(t + k * B + 0.2, mais(ac, 0) + [mais(ac, 1)[0]], 0.13, 0.55 * v, 1200, 7000)
        super_acorde(t, mais(ac, 0) + [mais(ac, 1)[0]], 0.16, 0.6 * v, 1200, 7600)
        cordas(t, mais(ac, 1), d * 0.98, 62 * v)
    if baixo8:
        for k in range(tempos * 2):
            baixo(t + k * 0.2, raiz(ac, 1 if k % 2 == 0 else 2), 0.17, 0.95 * v, 1100)
    if guit:
        for k in range(tempos * 2):
            guitarra(t + k * 0.2, poder(n(RZ[ac] + "2")) if k in (0, 3, 6) else [raiz(ac, 2), raiz(ac, 2) + 7], 0.17, k not in (0, 3, 6), 0.62 * v)
    if bat:
        for k in range(tempos):
            bumbo(t + k * B, 0.95 * v)
            kit(t + k * B, 36, 0.1, 100 * v)
            kit(t + k * B + 0.2, 46, 0.15, 74 * v)
            for j in range(4):
                kit(t + k * B + j * 0.1, 70, 0.05, 44 + 16 * (j == 2))
            if k % 2:
                caixa(t + k * B, 0.8 * v)
                palma(t + k * B, 0.9 * v)
                kit(t + k * B, 38, 0.1, 104 * v)
                kit(t + k * B, 54, 0.1, 70 * v)
    if prato:
        kit(t, 49, 1.4, 112 * v)


def tema(t, mel, u=0.2, v=1.0, quem=("lead", "tambor_aco", "metais"), ate=None):
    mel = list(mel)
    if ate is not None:  # corta a melodia
        s, m2 = 0, []
        for q, d in mel:
            if s >= ate:
                break
            m2.append((q, min(d, ate - s)))
            s += d
        mel = m2
    if "lead" in quem:
        lead(t, mel, u, 0.9 * v)
    if "tambor_aco" in quem:
        canta(tambor_aco, t, mel, u, 92 * v, 0, 1.4)
    if "marimba" in quem:
        canta(marimba, t, mel, u, 104 * v, 0, 1.2)
        canta(glock, t, mel, u, 60 * v, 1, 1.5)
    if "metais" in quem:
        canta(metais, t, mel, u, 98 * v, 0, 0.9)
        canta(trompete, t, mel, u, 84 * v, 0, 0.9)
    if "cordas" in quem:
        canta(cordas, t, mel, u, 104 * v, 0, 1.02, 12)


def perdeu(t, grave=False):
    """carimbo de ELIMINADO: pancada e trombone tristonho"""
    golpe(t, ["E2", "Bb2", "E3"], 0.35, 104)
    timpano(t, "E2", 1.0, 124)
    trombone(t, ["E2", "Bb2"], 0.4, 118)
    kit_orq(t, 49, 1.0, 82)
    sub808(t, "E1", 0.55, 0.9, -5)
    if not grave:
        for i, q in enumerate(("G4", "F#4", "F4", "E4")):
            surdina(t + 0.16 + i * 0.13, q, 0.12 if i < 3 else 0.3, 100)
        surdina.desliza(t + 0.6, 0.24, -1.5)


def queda():
    t = 36.0
    kit(t, 57, 2, 118)
    golpe(t, ["C3", "C4", "G4"], 0.4, 92)
    pop(t, "C", 4, 0.9, prato=True)
    pop(t + 1.6, "D", 4, 0.9)
    tema(t, T1, 0.2, 0.95, ("lead", "tambor_aco"))
    tema(t + 1.6, T6, 0.2, 0.95, ("lead", "tambor_aco", "metais"), 7)
    coro(t, mais("C", 1), 1.6, 72)
    coro(t + 1.6, mais("D", 1), 1.5, 80)
    for i in range(12):
        glock(t + i * 0.1, n("C7") - (0, 1, 3, 5, 7, 8, 10, 12, 13, 15, 17, 19)[i], 0.3, 54)


def lobby():
    # passarinhos na cabeça e a banda chegando de mansinho
    for i, q in enumerate(("G4", "E4", "C4")):
        surdina(39.5 + i * 0.12, q, 0.1, 74)
    t = 40.0
    for k in range(8):
        r = (36, 43)[k % 2] if k < 4 else (38, 45)[k % 2]
        baixo(t + k * 0.2, r, 0.1, 0.75, 700)
        if k % 2:
            pizz(t + k * 0.2, mais("C" if k < 4 else "D", 1), 0.1, 80)
        kit(t + k * 0.2, 42, 0.05, 58)
        if k % 4 == 2:
            palma(t + k * 0.2, 0.5)
        if k % 4 == 0:
            bumbo(t + k * 0.2, 0.6)
    canta(marimba, t, [("G5", 1), ("E5", 1), (None, 1), ("G5", 1), ("A5", 1), ("F#5", 1), (None, 1), ("D5", 1)], 0.2, 100)
    pop(41.6, "C", 4, 0.62, guit=False, prato=True)
    pop(43.2, "D", 2, 0.62, guit=False)
    tema(41.6, T1, 0.2, 0.6, ("marimba", "tambor_aco"))
    canta(marimba, 43.2, [("F#5", 1), ("A5", 1), ("D6", 1), (None, 1)], 0.2, 100)
    for i in range(5):  # uma cabeça por nota
        celesta(42.0 + i * 0.4, ("C6", "D6", "E6", "G6", "A6")[i], 0.35, 96)
        glock(42.0 + i * 0.4, ("C6", "D6", "E6", "G6", "A6")[i], 0.35, 84)


def corrida():
    for k in range(12):  # contagem
        t = 44.0 + k * 0.1
        kit(t, 47 if k % 4 else 43, 0.1, 62 + k * 5)
        cordas(t, ["D4", "A4"], 0.08, 60 + k * 5)
    for i in range(3):
        golpe(44.0 + i * B, ["D3", "A3", "D4"], 0.14, 84 + i * 8)
        bumbo(44.0 + i * B, 0.8)
    sobe(44.0, 45.2, 0.8, 300, 9000)
    pop(45.2, "C", 4, 1.0, prato=True)
    pop(46.8, "D", 3, 1.0, prato=True)
    tema(45.2, T1)
    tema(46.8, T6, ate=6)
    coro(45.2, mais("C", 1), 1.55, 70)
    coro(46.8, mais("D", 1), 1.15, 76)
    # AMONGO aparece: riff dele por cima
    riff(48.0, 9, 0.95)
    trombone(48.0, ["E2", "Bb2", "E3"], 0.85, 110)
    golpe(48.92, ["E3", "Bb3", "C#4"], 0.3, 118)
    kit(48.92, 57, 1.0, 118)
    for i, q in enumerate(("Bb5", "A5", "G5", "F5", "E5", "D5", "C5", "Bb4", "A4", "G4")):
        cordas(49.0 + i * 0.055, [q, n(q) - 12], 0.07, 98 - i * 3)
    perdeu(49.6)


def ilha():
    pop(50.4, "Bm", 4, 0.72, guit=False, prato=True)
    tema(50.4, T3, 0.2, 0.85, ("marimba", "tambor_aco"))
    for k in range(20):
        kit(50.4 + k * 0.1, (62, 63, 64, 63)[k % 4], 0.08, 66 + 16 * (k % 3 == 0))
    pop(52.0, "Em", 1, 0.7, guit=False)
    canta(marimba, 52.0, [("E5", 1), ("G5", 1)], 0.2, 100)
    # painel do hacker
    arp(52.4, ["E4", "F4", "E4", "Bb4", "E5", "F5", "E5", "Bb5"], 0.05, 24, 0.7, True)
    trombone(52.4, ["E2", "E3"], 0.5, 100)
    trombone(52.95, ["F2", "F3"], 0.6, 108)
    sub808(52.4, "E1", 0.5, 0.8)
    sub808(52.95, "F1", 0.6, 0.9)
    sobe(52.6, 53.6, 1.0, 250, 9000)
    for k in range(6):
        kit(52.4 + k * 0.2, 42, 0.05, 80)
    # barras em velocidade máxima
    for k in range(12):
        t = 53.6 + k * 0.05
        caixa(t, 0.5 + 0.03 * k)
        cordas(t, ["E5", "F5", "E5", "Bb5"][k % 4], 0.05, 112)
    guitarra(53.6, poder("E2"), 0.55, False, 1.0)
    golpe(53.6, ["E3", "Bb3", "E4"], 0.3, 112)
    kit(53.6, 57, 1, 112)
    glock(54.2, ["E7", "B6"], 0.8, 76)
    celesta(54.2, ["E6", "B6", "E7"], 0.9, 92)
    perdeu(54.6)


def rinoceronte():
    for t, q, v in ((55.3, "E2", 108), (55.75, "F2", 114), (56.1, "E2", 104)):
        trombone(t, [q, n(q) - 12], 0.3, v)
        timpano(t, q, 0.5, v + 6)
        taiko(t, 41, 0.4, 118)
        sub808(t, n(q) - 12, 0.4, 0.8)
    tremolo(55.2, ["B4", "C5"], 1.2, 86)
    trombone(56.4, ["E2", "B2", "E3", "F3"], 0.42, 124)
    trompas(56.4, ["E3", "Bb3", "E4"], 0.42, 120)
    guitarra(56.4, poder("E2"), 0.4, False, 1.0)
    kit(56.4, 57, 1, 116)
    # tourada
    for i, (ac, tp) in enumerate((("E", 2), ("F", 2))):
        t = 56.8 + i * 2 * B
        for k in range(tp):
            bumbo(t + k * B, 0.8)
            for j, v in ((0, 90), (1, 60), (2, 78), (3, 60)):
                kit(t + k * B + j * 0.1, 39 if j == 0 else 75, 0.05, v)
            violao(t + k * B, mais(ac, 0), 0.14, 112, arp=0.008)
            violao(t + k * B + 0.2, mais(ac, 0)[::-1], 0.1, 100, arp=0.006)
            violao(t + k * B + 0.3, mais(ac, 0), 0.1, 104, arp=0.006)
            baixo(t + k * B, raiz(ac, 1), 0.3, 0.9, 800)
    canta(trompete, 56.8, [("B4", 1), ("E5", 1.5), ("F5", 0.5), ("E5", 1), ("C5", 1.5), ("D5", 0.5), ("C5", 1), ("A4", 1)], 0.2, 116, 0, 0.86)
    canta(metais, 56.8, [("G#4", 1), ("B4", 1.5), ("C5", 0.5), ("B4", 1), ("A4", 1.5), ("Bb4", 0.5), ("A4", 1), ("F4", 1)], 0.2, 88, 0, 0.86)
    metais(58.4, ["E4", "G#4", "B4", "E5"], 0.3, 120)
    trompete(58.4, ["B4", "E5"], 0.3, 118)
    violao(58.4, ["E3", "B3", "E4", "G#4", "B4"], 0.4, 118, arp=0.012)
    kit(58.4, 49, 0.8, 100)
    # ih, ferrou
    pizz(58.62, ["F4", "B4"], 0.1, 92)
    pizz(58.74, ["E4", "Bb4"], 0.1, 92)
    for k in range(8):
        t = 58.8 + k * 0.1
        q = 40 + k
        trombone(t, [q, q + 12], 0.09, 100 + k * 3)
        guitarra(t, [q, q + 7], 0.09, True, 0.9)
        caixa(t, 0.4 + 0.06 * k)
        taiko(t, 45, 0.1, 100)
        cordas(t, [q + 36, q + 24], 0.09, 96 + k * 3)
    golpe(59.58, ["C3", "F#3", "C4"], 0.3, 122)
    kit(59.58, 57, 1, 118)
    sub808(59.58, "C1", 0.5, 1.0, -7)
    for i in range(8):
        glock(59.68 + i * 0.04, n("C7") - i * 2, 0.1, 60)
    perdeu(60.8)


def lama():
    seq = [("Am", 61.6, "A"), ("Bb", 62.4, "Bb"), ("C", 63.2, "C"), ("Ddim", 64.0, "C#")]
    mel = [("E5", 1), ("C5", 1), ("E5", 1), ("A5", 1)], [("F5", 1), ("D5", 1), ("F5", 1), ("Bb5", 1)], [("G5", 1), ("E5", 1), ("G5", 1), ("C6", 1)], [("Ab5", 1), ("F5", 1), ("Ab5", 1), ("D6", 1)]
    for i, (ac, t, rz) in enumerate(seq):
        lentas(t, mais(ac, 0), 0.8, 76 + i * 8)
        coro(t, mais(ac, 0), 0.8, 60 + i * 10)
        trompas(t, [mais(ac, 0)[0], mais(ac, 0)[2]], 0.7, 88 + i * 6)
        canta(metais, t, mel[i], 0.2, 90 + i * 5, 0, 0.85)
        lead(t, mel[i], 0.2, 0.6)
        for k in range(8):
            q = mais(ac, 1)
            cordas(t + k * 0.1, q[(0, 1, 2, 1)[k % 4]], 0.09, 90 + i * 5)
            kit(t + k * 0.1, (45, 43, 41, 43)[k % 4], 0.1, 74 + i * 6 + 18 * (k % 4 == 0))
        for k in range(4):
            baixo(t + k * 0.2, n(rz + "1"), 0.16, 0.95, 900)
            guitarra(t + k * 0.2, [n(rz + "2"), n(rz + "2") + 7], 0.16, True, 0.7)
        bumbo(t, 1.0)
        bumbo(t + 0.3, 0.7)
        caixa(t + 0.4, 0.8)
        kit(t, 49, 0.8, 78 + i * 8)
    sobe(62.6, 64.8, 0.8, 200, 8000)
    # AMONGO na beirada
    for t, q in ((64.8, "E1"), (65.48, "E1")):
        trombone(t, [n(q) + 12, n(q) + 24, n(q) + 30], 0.5, 114)
        timpano(t, "E2", 0.6, 118)
        sub808(t, q, 0.55, 0.95)
    guitarra(64.8, poder("E2"), 0.6, False, 0.8)
    golpe(65.48, ["E3", "Bb3", "E4"], 0.3, 116)
    tremolo(64.8, ["Bb4", "E5"], 0.68, 80)
    tremolo(65.5, ["B4", "F5"], 0.9, 92)
    contrabaixo(65.5, "E1", 0.9, 90)
    for t, q in ((66.02, "E6"), (66.16, "D#6")):
        pizz(t, q, 0.1, 84)
    # queda em câmera lenta
    coro2(66.4, ["E4", "B4", "E5"], 0.86, 92)
    lentas(66.4, ["C5", "G5", "B5"], 0.86, 84)
    glock(66.45, ["B6"], 0.8, 60)
    lentas.desliza(66.6, 0.6, -5)
    perdeu(67.44, True)
    piano(67.44, ["E1", "E2", "B2"], 2.0, 112)
    coro2(67.46, ["E3", "G3", "B3"], 0.55, 80)


def placar():
    # os classificados: festa
    t = 68.0
    pop(t, "C", 4, 0.85, prato=True)
    pop(t + 1.6, "D", 2, 0.85)
    tema(t, T1, 0.2, 0.95, ("lead", "tambor_aco", "metais"))
    tema(t + 1.6, T6, 0.2, 0.95, ("lead", "tambor_aco", "metais"), 4)
    # porta de ferro: só o piano
    t, u = 70.72, 0.4
    mao = [("C2", 0), ("G2", 1), ("C3", 2), ("E3", 3), ("G3", 4), ("E3", 5), ("C3", 6), ("G2", 7)]
    for q, k in mao:
        piano(t + k * u, n(q) + 12 * (k > 0), 1.5, 48 if k else 60)
    canta(piano, t, T1, u, 78, 0, 1.7)
    piano(t + 6 * u, ["B4", "D5"], 0.9, 46)
    t2 = t + 8 * u
    mao = [("D2", 0), ("A2", 1), ("D3", 2), ("F#3", 3), ("A3", 4), ("D4", 5), ("F#4", 6), ("A4", 7)]
    for q, k in mao:
        if t2 + k * u < 76.9:
            piano(t2 + k * u, n(q) + 12 * (k > 0), 1.4, 54 + k * 5)
    canta(piano, t2, T6, u, 84, 0, 1.5, None)
    lentas(72.32, ["E3", "G3", "C4"], 1.65, 44)
    lentas(t2, ["D3", "A3", "D4", "F#4"], 77.0 - t2, 66)
    cordas(74.9, ["A4", "D5", "F#5"], 2.08, 84)
    trompas(75.0, ["D3", "A3"], 2.0, 84)
    coro(75.4, ["D4", "F#4", "A4"], 1.58, 84)
    for k in range(20):
        timpano(75.0 + k * 0.1, "D2", 0.1, 40 + k * 4)
    for k in range(16):
        caixa(75.8 + k * 0.075, 0.12 + 0.035 * k)
    sobe(75.0, 77.0, 1.1, 200, 10000, corte=0.02)


def acorde_rock(t, rz, d, v=1.0):
    r = n(rz + "2")
    guitarra(t, [r, r + 7, r + 12], d, False, v)
    baixo(t, r - 12, d, v, 900, 2.2)


def transforma():
    t = 77.0
    kit(t, 57, 1, 120)
    golpe(t, ["E3", "E4", "B4"], 0.4, 112)
    for k in range(12):  # bumbo duplo
        a = t + k * 0.1
        bumbo(a, 0.8)
        guitarra(a, ["E2", "B2"], 0.085, True, 0.95)
        baixo(a, "E1", 0.085, 0.8, 900, 2.2)
        cordas(a, ("E4", "G4", "B4", "E5", "G5", "B5", "E5", "G5", "B5", "E6", "G6", "B6")[k], 0.1, 90 + k * 3)
        kit(a, 42, 0.05, 90)
    trompas(t, ["E3", "B3"], 1.0, 112)
    coro(t, ["E4", "B4"], 1.0, 96)
    caixa(77.4, 0.9)
    caixa(77.8, 0.9)
    sobe(77.2, 78.2, 1.0, 300, 10000)
    # luz: coro e cordas subindo
    coro(78.2, ["C4", "G4", "C5", "E5"], 0.8, 118)
    lentas(78.2, ["C4", "E4", "G4", "C5"], 0.8, 100)
    acorde_rock(78.2, "C", 0.78, 0.8)
    kit(78.2, 49, 1.4, 118)
    timpano(78.2, "C2", 0.8, 120)
    esc = ("C5", "D5", "E5", "F#5", "G5", "A5", "B5", "C6", "D6", "E6", "F#6", "G6", "A6", "B6", "C7", "D7")
    for k, q in enumerate(esc):
        cordas(78.2 + k * 0.05, q, 0.06, 96)
        glock(78.2 + k * 0.05, q, 0.15, 62)
        if k % 2 == 0:
            arp(78.2 + k * 0.05, [q], 0.05, 1, 0.9)
    # cada parte do corpo, um acorde mais alto
    for i, (a, ac, rz) in enumerate(((79.0, "D", "D"), (79.4, "E", "E"), (79.8, "D", "F#"), (80.2, "G", "G"), (80.6, "A", "A"))):
        q = mais(ac, 0)
        metais(a, q + [q[0] + 12], 0.17, 118)
        trompas(a, [q[0] - 12, q[2] - 12], 0.2, 112)
        golpe(a, [q[0], q[0] + 12], 0.2, 108)
        acorde_rock(a, rz, 0.2 if i < 4 else 0.34, 1.0)
        bumbo(a, 1.0)
        caixa(a + 0.2, 0.7)
        kit(a, 55, 0.4, 112)
        for k in range(4):
            cordas(a + k * 0.1, q[k % 3] + 12 * (1 + k // 3), 0.09, 102)
            glock(a + k * 0.1, q[k % 3] + 24 + 12 * (k // 3), 0.2, 66)
        kit(a + 0.3, 47, 0.1, 96)
        kit(a + 0.35, 45, 0.1, 100)
    sobe(80.5, 81.0, 0.9, 400, 11000)
    # pouso de herói
    t = 81.0
    for f, q, v in ((trombone, ["E1", "E2", "B2"], 122), (trompas, ["E3", "B3", "E4"], 118), (metais, ["E4", "G4", "B4", "E5"], 112), (coro, ["E4", "G4", "B4", "E5"], 116), (lentas, ["E3", "B3", "G4"], 104)):
        f(t, q, 1.15, v)
    acorde_rock(t, "E", 1.15, 1.0)
    golpe(t, ["E2", "E3", "E4"], 0.6, 122)
    timpano(t, "E2", 1.1, 126)
    kit(t, 57, 2, 124)
    sub808(t, "E1", 1.1, 1.1)
    bumbo(t, 1.1)
    for k, v in ((3, 0.8), (6, 0.9), (8, 0.9)):
        bumbo(t + k * 0.1, v)
    caixa(t + 0.8, 1.0)
    taiko(t + 1.0, 45, 0.2, 110)
    taiko(t + 1.1, 41, 0.2, 118)
    # uivo: a banda para e o coro segura
    t = 82.2
    coro(t, ["B3", "E4", "F#4", "B4"], 0.6, 96)
    coro(t + 0.6, ["B3", "D#4", "F#4", "B4"], 0.6, 112)
    lentas(t, ["B2", "F#3", "B3"], 1.2, 88)
    tremolo(t, ["B4", "F#5"], 1.2, 88)
    timpano(t, "B2", 0.4, 110)
    for k in range(12):
        timpano(t + 0.4 + k * 0.066, "B2", 0.07, 50 + k * 6)
        kit_orq(t + 0.4 + k * 0.066, 38, 0.05, 36 + k * 6)
    sobe(82.4, 83.4, 1.0, 250, 10000, corte=0.02)


def epico(t, ac, mel, v=1.0, rapido=True, tempos=4, ate=None, lead_=True):
    """compasso da montanha: rock com orquestra, bateria dobrada"""
    d = tempos * B
    r = raiz(ac, 2)
    for k in range(tempos * 2):  # guitarras em galope
        a = t + k * 0.2
        cheio = k in (0, 3, 6)
        guitarra(a, [r, r + 7, r + 12] if cheio else [r, r + 7], 0.2 if cheio else 0.085, not cheio, 0.9 * v)
        if not cheio:
            guitarra(a + 0.1, [r, r + 7], 0.085, True, 0.8 * v)
        baixo(a, r - 12, 0.17, 0.95 * v, 1000, 2.2)
    coro(t, mais(ac, 0) + [mais(ac, 1)[0]], d * 0.98, 88 * v)
    lentas(t, mais(ac, 0), d * 0.98, 82 * v)
    for k in range(tempos * 4):
        q = mais(ac, 1)
        cordas(t + k * 0.1, q[(0, 1, 2, 1)[k % 4]] + (12 if k % 8 > 3 else 0), 0.09, 78 * v)
    if mel:
        m = []
        s = 0
        for q, c in mel:
            if ate is None or s < ate:
                m.append((q, c if ate is None else min(c, ate - s)))
            s += c
        canta(metais, t, m, 0.2, 112 * v, 0, 0.92)
        canta(trompas, t, m, 0.2, 108 * v, -1, 0.95)
        canta(cordas, t, m, 0.2, 112 * v, 1, 1.0)
        if lead_:
            lead(t, m, 0.2, 0.85 * v)
    if rapido:
        for k in range(tempos * 2):
            bumbo(t + k * 0.2, 0.85 * v)
            caixa(t + k * 0.2 + 0.1, 0.62 * v)
            kit(t + k * 0.2, 36, 0.1, 110 * v)
            kit(t + k * 0.2 + 0.1, 38, 0.1, 104 * v)
            kit(t + k * 0.2, 51, 0.1, 82 * v)
    else:
        for k in (0, 3, 6, 7):
            bumbo(t + k * 0.2, 0.95 * v)
        caixa(t + 0.8, 1.0 * v)
        kit(t + 0.8, 38, 0.2, 120 * v)
        for k in range(tempos * 2):
            kit(t + k * 0.2, 42 if k % 2 == 0 else 46, 0.1, 82 * v)
    for k in range(tempos):
        taiko(t + k * B, 41 if k % 2 == 0 else 45, 0.3, 104 * v)


def prato(t, v=116):
    kit(t, 57, 1.6, v)
    kit_orq(t, 49, 1.6, v - 14)


def montanha():
    t = 83.4
    prato(t, 122)
    timpano(t, "C2", 0.8, 124)
    golpe(t, ["C3", "C4", "G4"], 0.4, 108)
    # plano da montanha: coro, tambores e cordas; a bateria só entra no galope
    for i, (ac, a, tp) in enumerate((("C", 83.4, 4), ("D", 85.0, 2))):
        coro(a, mais(ac, 0) + mais(ac, 1), tp * B, 108)
        lentas(a, mais(ac, 0) + [raiz(ac, 2)], tp * B, 96)
        trombone(a, [raiz(ac, 1) + 12, raiz(ac, 2) + 7], tp * B * 0.9, 108)
        baixo(a, raiz(ac, 1), tp * B * 0.95, 0.8, 500)
        for k in range(tp * 4):
            q = mais(ac, 1)
            cordas(a + k * 0.1, q[(0, 1, 2, 1)[k % 4]], 0.09, 88)
        for k in range(tp * 2):
            taiko(a + k * 0.2, (41, 45, 45, 41, 45, 45, 41, 43)[k], 0.3, 112 if k in (0, 3, 6) else 84)
    canta(trompas, 83.4, T1, 0.2, 118, 0, 0.98)
    canta(cordas, 83.4, T1, 0.2, 110, 1)
    canta(trompas, 85.0, T2[:2], 0.2, 118, 0, 0.98)
    canta(cordas, 85.0, T2[:2], 0.2, 110, 1)
    for k in range(4):
        caixa(85.4 + k * 0.1, 0.4 + 0.15 * k)
        kit(85.4 + k * 0.1, (48, 47, 45, 43)[k], 0.1, 100 + k * 6)
    # galope
    prato(85.8)
    epico(85.8, "D", T2[2:], 1.0, True, 2)
    epico(86.6, "Bm", T3)
    prato(88.2)
    epico(88.2, "Em", T4)
    epico(89.8, "C", T1, 1.0, True, 2, 4)
    prato(90.6, 104)
    # AMONGO vem com tudo: só tambores e subida até o choque
    for k in range(4):
        taiko(90.6 + k * 0.1, 41, 0.1, 100 + k * 6)
        caixa(90.6 + k * 0.1, 0.4 + 0.12 * k)
        guitarra(90.6 + k * 0.1, ["C2", "G2"], 0.09, True, 0.9)
    sobe(90.6, 91.0, 1.0, 400, 10000)
    # choque de punhos: pancada e um vazio
    golpe(91.0, ["D3", "F#3", "D4"], 0.4, 122)
    timpano(91.0, "D2", 0.8, 124)
    sub808(91.0, "D1", 0.7, 1.0)
    tremolo(91.02, ["A5", "D6"], 0.24, 76)
    for k in range(10):  # rajada
        a = 91.25 + k * 0.1
        bumbo(a, 0.9)
        caixa(a + 0.05, 0.6)
        guitarra(a, ["D2", "A2"], 0.085, True, 1.0)
        kit(a, 38 if k % 2 else 36, 0.05, 112)
        cordas(a, ("D5", "F#5", "A5", "D6", "C6", "A5", "F#5", "A5", "D6", "F#6")[k], 0.1, 112)
        metais(a, [("D4", "F#4", "A4", "D5", "C5", "A4", "F#4", "A4", "D5", "F#5")[k]], 0.09, 100)
        baixo(a, "D1", 0.085, 0.9, 900, 2.2)
    prato(92.25, 124)
    for f, q in ((metais, ["D4", "A4", "D5", "F#5"]), (trompas, ["D3", "A3", "D4"]), (coro, ["D4", "F#4", "A4", "D5"])):
        f(92.25, q, 0.72, 120)
    acorde_rock(92.25, "D", 0.72, 1.0)
    golpe(92.25, ["D3", "D4", "A4"], 0.4, 122)
    for k in range(6):
        cordas(92.3 + k * 0.09, ("D5", "F#5", "A5", "D6", "F#6", "A6")[k], 0.1, 108)
    # MODO GIGANTE
    trombone(93.0, ["E1", "E2", "Bb2", "E3"], 0.75, 126)
    coro(93.0, ["E3", "F3", "Bb3", "E4"], 0.8, 114)
    riff(93.0, 8, 1.0, RIFF, True, True)
    golpe(93.8, ["E2", "F3", "Bb3"], 0.4, 122)
    timpano(93.8, "E2", 0.6, 126)
    kit(93.8, 57, 1, 120)
    trombone(93.8, ["F1", "F2", "C3"], 0.38, 124)
    guitarra(93.8, poder("F2"), 0.38, False, 1.0)
    sub808(93.8, "F1", 0.6, 1.0)
    # subindo pelo braço
    prato(94.2)
    epico(94.2, "G", [("G5", 1), ("A5", 1), ("B5", 1), ("D6", 1)], 1.0, True, 2)
    epico(95.0, "B7", [("B5", 1), ("D#6", 1)], 1.0, True, 1)
    # lá em cima: o tempo segura a respiração
    t = 95.4
    coro2(t, ["B4", "D#5", "F#5"], 0.7, 104)
    tremolo(t, ["B5", "F#6"], 0.7, 84)
    glock(t, ["B6", "D#7"], 0.7, 72)
    for a in (95.4, 95.7):
        sub808(a, "B1", 0.25, 0.7)
    sobe(95.4, 96.12, 1.1, 300, 12000, corte=0.035)
    # impacto e vitória
    t = 96.12
    prato(t, 127)
    for f, q, v in ((trombone, ["G1", "G2", "D3"], 124), (trompas, ["G3", "B3", "D4", "G4"], 120), (metais, ["G4", "B4", "D5", "G5"], 118), (coro, ["G4", "B4", "D5", "G5"], 120), (lentas, ["G3", "D4", "B4"], 108)):
        f(t, q, 1.45, v)
    acorde_rock(t, "G", 1.4, 1.0)
    golpe(t, ["G2", "G3", "G4"], 0.7, 124)
    timpano(t, "G2", 1.2, 127)
    sub808(t, "G1", 1.2, 1.1)
    bumbo(t, 1.1)
    canta(metais, 96.6, [("B5", 1), ("A5", 1), ("G5", 2)], 0.2, 104)
    glock(97.2, ["G6", "B6", "D7"], 0.9, 72)
    celesta(97.2, ["G6", "D7"], 0.9, 80)


def salto():
    t = 98.1
    lentas(97.8, ["C4", "E4", "G4"], 0.35, 84)
    piano(t, ["C2", "G2", "C3", "E4", "G4", "D5"], 1.6, 92, arp=0.02)
    lentas(t, ["C3", "G3", "D4", "E4"], 1.35, 84)
    coro2(t, ["G4", "D5", "E5"], 1.35, 88)
    mel = [("G5", 2), ("A5", 1), ("B5", 1.5), ("D6", 4.4)]
    a = 98.35
    for q, d in mel:
        piano(a, [q, n(q) - 12], d * 0.27 * 1.5, 92)
        cordas(a, [q, n(q) + 12], d * 0.27, 84)
        a += d * 0.27
    lentas(99.45, ["D3", "A3", "D4", "F#4"], 1.3, 100)
    coro(99.45, ["A4", "D5", "F#5"], 1.3, 108)
    trompas(99.45, ["D3", "A3", "D4"], 1.3, 96)
    for k in range(13):
        piano(99.45 + k * 0.1, ("D4", "F#4", "A4", "D5", "F#5", "A5", "D6", "F#6", "A6", "D7", "F#7", "A7", "D7")[k], 0.4, 66 + k * 3)
        timpano(99.45 + k * 0.1, "D2", 0.1, 44 + k * 5)
    sobe(99.2, 100.75, 1.25, 200, 12000, corte=0.012)


def titulo():
    for i, (t, q) in enumerate(((101.2, "E"), (101.4, "F#"), (101.6, "G"), (101.8, "A"))):
        r = n(q + "2")
        golpe(t, [r, r + 12, r + 24], 0.16, 116)
        metais(t, [r + 12, r + 19, r + 24, r + 31], 0.15, 116)
        guitarra(t, [r, r + 7, r + 12], 0.17, False, 1.0)
        timpano(t, r, 0.2, 124)
        kit(t, 55, 0.3, 110)
        bumbo(t, 1.0)
        baixo(t, r - 12, 0.16, 1.0)
    for i, (t, q) in enumerate(((102.0, "B"), (102.1, "C#"), (102.2, "D"), (102.3, "D#"))):
        r = n(q + "3")
        cordas(t, [r + 12, r + 24], 0.09, 116)
        metais(t, [r, r + 7, r + 12], 0.09, 112)
        caixa(t, 0.8)
        glock(t, r + 36, 0.2, 80)
    for k in range(4):
        caixa(102.4 + k * 0.05, 0.4 + 0.15 * k)
        kit(102.4 + k * 0.05, 45 - k, 0.1, 112)
    t = 102.6
    prato(t, 127)
    golpe(t, ["C3", "C4", "G4"], 0.5, 120)
    timpano(t, "C2", 1.0, 127)
    sub808(t, "C1", 1.0, 1.0)
    epico(t, "C", T1, 0.95, False)
    epico(t + 1.6, "D", T6, 0.95, False)
    tambor_aco_v = 84
    canta(tambor_aco, t, T1, 0.2, tambor_aco_v, 0, 1.4)
    canta(tambor_aco, t + 1.6, T6, 0.2, tambor_aco_v, 0, 1.4)
    for k in range(4):
        palma(t + 0.4 + k * 0.8, 0.8)
    kit(t + 1.6, 49, 1.2, 112)
    t = 105.8
    prato(t, 124)
    epico(t, "G", T7, 1.0, False)
    canta(tambor_aco, t, T7, 0.2, 88, 0, 1.4)
    palma(t + 0.4, 0.8)
    palma(t + 1.2, 0.8)
    t = 107.4
    prato(t, 118)
    for f, q, v in ((trombone, ["G1", "G2", "D3"], 116), (trompas, ["G3", "B3", "D4", "G4"], 114), (metais, ["G4", "B4", "D5", "G5"], 112), (coro, ["G4", "B4", "D5", "G5"], 108), (lentas, ["G3", "D4", "B4"], 100)):
        f(t, q, 0.85, v)
    acorde_rock(t, "G", 0.8, 0.95)
    timpano(t, "G2", 0.8, 122)
    bumbo(t, 1.0)
    canta(glock, t, [("G6", 1), ("B6", 1), ("D7", 2)], 0.2, 80, 0, 2)


def breve():
    for i in range(8):
        marimba(108.58 + i * 0.055, ("G4", "A4", "B4", "D5", "E5", "G5", "A5", "B5")[i], 0.1, 92)
    seq = [("C", 109.0, 4, T1), ("D", 110.6, 4, T6), ("G", 112.2, 2, [("G5", 4)])]
    for ac, t, tp, mel in seq:
        for k in range(tp * 2):
            if k % 2:
                violao(t + k * 0.2, [q + 12 for q in mais(ac, 0)], 0.1, 104, arp=0.006)
            baixo(t + k * 0.2, raiz(ac, 1) + (7 if k % 4 == 2 else 0), 0.12, 0.75, 700)
            kit(t + k * 0.2, 42 if k % 2 == 0 else 46, 0.05, 60)
        for k in range(tp):
            bumbo(t + k * B, 0.75)
            if k % 2:
                palma(t + k * B, 1.0)
                kit(t + k * B, 54, 0.1, 80)
        canta(assovio, t, mel, 0.2, 100, 1, 0.95)
        canta(marimba, t, mel, 0.2, 104, 0, 1.2)
        canta(tambor_aco, t, mel, 0.2, 80, 0, 1.4)
        pizz(t, mais(ac, 1), 0.15, 92)
    prato(109.0, 100)
    golpe(109.0, ["C3", "G3", "C4"], 0.3, 86)
    # última nota: o acorde que faltava
    violao(113.65, ["G2", "D3", "G3", "B3", "D4", "A4", "B4", "G5"], 1.8, 88, arp=0.045)
    caixinha(113.72, ["B5", "G6"], 1.6, 74, arp=0.16)
    coro2(113.65, ["G4", "D5"], 0.8, 40)


# ------------------------------------------------------------------ mesa de som
#  nome: (ganho, reverb, sala em s, grave extra dB, agudo extra dB)
MESA = {
    "violao": (1.45, 0.2, 1.4, 0, 2), "rhodes": (0.75, 0.25, 1.6, -2, 0), "baixo_ac": (1.25, 0.05, 0.8, 1, 0), "flauta": (1.15, 0.35, 2.2, 0, 1),
    "piano": (1.75, 0.32, 2.6, 0, 1), "cordas": (0.95, 0.28, 2.2, -2, 2), "lentas": (0.82, 0.34, 2.6, -1, 1), "tremolo": (0.72, 0.3, 2.4, -2, 2), "pizz": (1.35, 0.22, 1.4, 0, 2),
    "metais": (1.05, 0.22, 1.9, -1, 2), "trompas": (0.86, 0.32, 2.4, 0, 1), "trombone": (0.68, 0.24, 2.0, 1, 1), "trompete": (1.15, 0.22, 1.8, 0, 1), "surdina": (1.35, 0.18, 1.2, 0, 1),
    "coro": (0.74, 0.4, 3.0, -2, 2), "coro2": (0.95, 0.45, 3.2, -2, 1), "golpe": (0.62, 0.25, 2.0, 1, 1), "timpano": (1.0, 0.25, 2.2, 2, 0),
    "marimba": (1.6, 0.15, 1.0, 0, 2), "glock": (0.62, 0.3, 2.0, 0, 0), "tambor_aco": (1.7, 0.18, 1.2, 0, 1), "assovio": (0.7, 0.3, 1.6, 0, 0), "caixinha": (1.0, 0.4, 2.6, 0, 1), "celesta": (1.35, 0.3, 2.2, 0, 1),
    "vidro": (0.7, 0.4, 3.0, 0, 0), "contrabaixo": (0.9, 0.2, 1.8, 2, 0),
    "kit": (0.78, 0.1, 0.7, 0, 2), "kit_leve": (0.8, 0.14, 0.9, 0, 1), "kit_orq": (0.62, 0.3, 2.2, 0, 1), "taiko": (1.15, 0.26, 2.0, 2, 1),
}
SINT = {"guitarra": (0.3, 0.06, 0.6), "super": (0.95, 0.2, 1.4), "lead": (0.78, 0.22, 1.6), "baixo": (0.4, 0.0, 0.5), "bumbo": (0.48, 0.0, 0.5), "caixa": (0.5, 0.06, 0.8), "palma": (0.75, 0.12, 0.7), "sobe": (0.42, 0.25, 1.8), "arp": (0.5, 0.3, 1.8), "sub": (0.5, 0.0, 0.5)}
RESPIRA = ("super", "coro", "lentas", "cordas", "baixo", "sub", "guitarra", "metais")


def para_fita(x, t0, dur, volta=None):
    """a fita para: o tom despenca em dur segundos e fica mudo até 'volta'"""
    a, k = int(t0 * SR), int(dur * SR)
    vel = np.linspace(1, 0.02, k) ** 1.3
    pos = a + np.cumsum(vel)
    i = np.arange(len(x))
    trecho = np.stack([np.interp(pos, i[a:a + k + 10], x[a:a + k + 10, c]) for c in (0, 1)], 1)
    x[a:a + k] = trecho * np.linspace(1, 0.35, k)[:, None]
    b = int(volta * SR) if volta else a + k
    x[a + k:b] = 0
    return x


def corta(x, t0, t1, fade=0.006):
    a, b, f = int(t0 * SR), int(t1 * SR), int(fade * SR)
    x[a - f:a] *= np.linspace(1, 0, f)[:, None]
    x[a:b] = 0
    return x


def main():
    for f in (sao_paulo, jornal, suspense, vilao, portal, queda, lobby, corrida, ilha, rinoceronte, lama, placar, transforma, montanha, salto, titulo, breve):
        f()
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(4) as ex:
        p = pathlib.Path(d)
        fx = [f for f in Faixa.todas.values() if f.ev]
        som = dict(zip([f.nome for f in fx], ex.map(lambda f: f.toca(p), fx)))
    fecha_guitarra()
    # respiro: tudo abaixa um tiquinho quando o bumbo bate
    env = np.ones(N)
    forma = 1 - 0.5 * np.exp(-tt(0.22) / 0.07) * np.minimum(1, tt(0.22) / 0.004)
    for t in BATIDAS:
        i = int(t * SR)
        j = min(N, i + len(forma))
        env[i:j] = np.minimum(env[i:j], forma[: j - i])

    def trata(item):
        nome, x = item
        if nome in MESA:
            g, rv, sala, gr, ag = MESA[nome]
            if gr:
                x = prateleira(x, 180, gr)
            if ag:
                x = prateleira(x, 6000, ag, True)
        else:
            g, rv, sala = SINT[nome]
        if nome in RESPIRA:
            x = x * env[:, None]
        if nome == "guitarra":
            x = comprime(x, -16, 3)
        if rv:
            x = reverb(x, rv, sala, 6500, 0.018, len(nome))[:N]
        return nome, x * g

    itens = list(som.items()) + list(sint.items())
    with ThreadPoolExecutor(4) as ex:
        partes = dict(ex.map(trata, itens))
    bat = sum(partes[k] for k in ("kit", "bumbo", "caixa", "palma", "taiko", "kit_orq", "kit_leve") if k in partes)
    bat = satura(comprime(bat, -14, 2.5, 0.012, 0.1), 1.25)
    mus = bat + sum(v for k, v in partes.items() if k not in ("kit", "bumbo", "caixa", "palma", "taiko", "kit_orq", "kit_leve"))
    # cortes dramáticos
    mus = para_fita(mus, 10.62, 0.3, 10.94)
    mus = para_fita(mus, 18.58, 0.42, 19.3)
    mus = corta(mus, 35.93, 35.995)
    mus = corta(mus, 39.2, 39.45, 0.02)
    mus = corta(mus, 70.38, 70.68, 0.02)
    mus = corta(mus, 100.75, 101.18, 0.004)
    mus = para_fita(mus, 112.36, 0.55, 113.6)
    mus = filt(mus, "highpass", 28)
    mus = comprime(mus, -12, 2.0, 0.02, 0.2)
    pico = np.max(np.abs(mus))
    print(f"pico {pico:.2f}")
    mus = np.tanh(mus / pico * 1.35) / np.tanh(1.35) * 0.89
    f = int(0.5 * SR)
    fim = int(DUR * SR)
    mus[fim - f:fim] *= np.linspace(1, 0, f)[:, None]
    grava(BUILD / "musica.wav", mus[:fim])
    if "--partes" in sys.argv:
        for k, v in partes.items():
            grava(BUILD / "partes" / f"{k}.wav", v[:fim])
    print("build/musica.wav", round(fim / SR, 2), "s")


if __name__ == "__main__":
    main()
