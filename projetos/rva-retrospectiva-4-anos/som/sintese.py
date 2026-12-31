"""Sintetizadores analógicos virtuais, efeitos sonoros, reverberação e utilitários de áudio (48 kHz, estéreo)."""
import numpy as np
from scipy import signal

SR = 48000
acaso = np.random.default_rng(2027)


def eixo(d): return np.arange(int(d * SR)) / SR
def hz(p): return 440 * 2 ** ((p - 69) / 12)
def filtro(x, tipo, f, ordem=2): return signal.sosfilt(signal.butter(ordem, f, tipo, fs=SR, output="sos"), x, axis=0)


def est(x, pan=0.0):
    """mono -> estéreo com potência constante."""
    if x.ndim == 2:
        return x * np.array([min(1, 1 - pan), min(1, 1 + pan)])
    a = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2


def poe(buf, t, x, g=1.0, pan=0.0):
    x = est(np.asarray(x), pan); i = int(t * SR); j0 = max(-i, 0); n = min(len(x), len(buf) - i)
    if n > j0:
        buf[i + j0:i + n] += (x[j0:n] * g).astype("f4")


def adsr(n, a, r, curva=1.0):
    e = np.ones(n); na, nr = min(int(a * SR), n), min(int(r * SR), n)
    e[:na] = np.linspace(0, 1, na) ** curva; e[n - nr:] *= np.linspace(1, 0, nr) ** 1.6
    return e


# ------------------------------------------------------------------ instrumentos
def pad(notas, d, corte, abre=1.0):
    """Supersaw larga: sete serras desafinadas por nota, filtro que abre devagar."""
    t = eixo(d + 1.4); o = np.zeros((len(t), 2))
    for p in notas:
        f = hz(p)
        for k in range(7):
            det = 2 ** ((k - 3) * .055 / 12 + .02 / 12 * np.sin(.7 * k)); fase = acaso.random()
            s = 2 * ((f * det * t + fase + .0006 * f * np.sin(2 * np.pi * (.11 + .03 * k) * t)) % 1) - 1
            o += est(s, (k - 3) / 3.2)
    a, b = filtro(o, "low", corte, 4), filtro(o, "low", corte * (1 + 1.6 * abre), 4)
    m = np.clip(t / d, 0, 1)[:, None] ** 1.3
    return (a * (1 - m) + b * m) * adsr(len(t), .5, 1.4)[:, None] * .02


def pluck(p, v, brilho=.6, d=.55):
    """Arpejo analógico: harmônicos que se apagam do agudo para o grave."""
    t = eixo(d); f = hz(p); o = np.zeros(len(t))
    for k in range(1, min(int(9000 / f), 26)):
        o += np.sin(2 * np.pi * f * k * t + k) / k * np.exp(-t * (5 + k * (7 - 5 * brilho)))
    return o * v * .34 * np.minimum(t / .002, 1)


def baixo(p, d, v, sub=False):
    t = eixo(d + .08); f = hz(p); e = adsr(len(t), .006, .08)
    s = np.sin(2 * np.pi * f * t + .35 * np.sin(2 * np.pi * f * t))
    if not sub:
        w = 2 * ((f * t) % 1) - 1 + 2 * ((f * 1.004 * t + .3) % 1) - 1
        s = s * .8 + filtro(w, "low", 260 + 520 * v, 2) * (.35 + .4 * np.exp(-t * 7))
    return np.tanh(s * 1.3) * e * v * .5


def lider(notas, total):
    """Lead macio monofônico com portamento e vibrato: notas = [(t, dur, altura, v)]."""
    n = int(total * SR); f, a = np.zeros(n), np.zeros(n); ult = None
    for t, d, p, v in notas:
        i, j = int(t * SR), min(int((t + d) * SR), n); m = j - i
        if m <= 0:
            continue
        x = np.arange(m) / SR; g = np.exp(-x / .018) if ult and abs(ult[1] - t) < .05 else np.zeros(m)
        f[i:j] = hz(p + (ult[0] - p if ult else 0) * g + .12 * np.sin(2 * np.pi * 5.2 * x) * np.clip((x - .25) * 3, 0, 1)); a[i:j] = v * adsr(m, .02, .05); ult = (p, t + d)
    o = np.zeros((n, 2))
    for det, pan in ((1, 0), (1.006, .6), (.994, -.6)):
        ph = np.cumsum(f * det) / SR; o += est(2 * (ph % 1) - 1, pan)
    return filtro(o * filtro(a, "low", 40, 1)[:, None], "low", 2300, 4) * .16


# ------------------------------------------------------------------ efeitos
def sopro(d, f, larg, amp, largura=.65):
    """Ruído moldado no tempo e na frequência (STFT): base de whooshes, risers e papel."""
    n = int(d * SR); nf, h = 2048, 512; o = []
    base = acaso.standard_normal(n + nf)
    for c in range(2):
        x = base * (1 - largura) + acaso.standard_normal(n + nf) * largura
        fr, tt, Z = signal.stft(x, SR, nperseg=nf, noverlap=nf - h); u = np.clip(tt / d, 0, 1)
        Z *= np.exp(-.5 * ((np.log2(np.maximum(fr, 20))[:, None] - np.log2(f(u))[None]) / larg(u)[None]) ** 2)
        o.append(signal.istft(Z, SR, nperseg=nf, noverlap=nf - h)[1][:n])
    x = np.stack(o, 1); x /= np.sqrt((x ** 2).mean() + 1e-9)
    return x * amp(np.linspace(0, 1, n))[:, None] * .16


def whoosh(d=.9, pico=.6, grave=180, agudo=3200):
    f = lambda u: grave * (agudo / grave) ** np.exp(-((u - pico) / .28) ** 2)
    a = lambda u: np.where(u < pico, (u / pico) ** 2.4, np.maximum((1 - u) / (1 - pico), 0) ** 1.7)
    x = sopro(d, f, lambda u: .75 + 0 * u, a) + sopro(d, lambda u: f(u) * .33, lambda u: .5 + 0 * u, a) * .8
    p = np.linspace(-.7, .7, len(x)); return x * np.stack([np.sqrt(.5 - p / 2), np.sqrt(.5 + p / 2)], 1) * 1.4


def riser(d=2.4):
    x = sopro(d, lambda u: 250 * 28 ** (u ** 1.3), lambda u: .9 - .3 * u, lambda u: u ** 2.6 + .015)
    t = eixo(d); u = t / d; tom = sum(np.sin(2 * np.pi * np.cumsum(hz(50 + 12 * k + 12 * u ** 1.6)) / SR + k) for k in (0, .06, 1, 1.05)) * u ** 3 * .05
    o = x + est(filtro(tom, "low", 5000)); o[-int(.02 * SR):] *= np.linspace(1, 0, int(.02 * SR))[:, None]
    return o


def reverso(d=1.2):
    """Prato ao contrário."""
    return sopro(d, lambda u: 5200 + 0 * u, lambda u: 1.1 + 0 * u, lambda u: np.exp((u - 1) * 5.5))


def impacto(d=2.6, peso=1.0):
    t = eixo(d); f = 38 + 62 * np.exp(-t * 16)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.3) * .85 * peso
    cor = np.exp(-t * 26) * acaso.standard_normal(len(t)); cor = filtro(cor, "low", 1900) * .8
    lat = sum(np.sin(2 * np.pi * fr * t + k) * np.exp(-t * (7 + k * 2)) for k, fr in enumerate((131, 187, 246, 402))) * .07
    o = est(np.tanh((s + cor + lat) * 1.2) * .8) + sopro(d, lambda u: 700 * (1 - u) + 160, lambda u: 1.3 + 0 * u, lambda u: np.exp(-u * 9) * .6)
    return o


def batida(d=.9):
    t = eixo(d); s = np.sin(2 * np.pi * np.cumsum(52 + 90 * np.exp(-t * 28)) / SR) * np.exp(-t * 6.5)
    n = filtro(acaso.standard_normal(len(t)), "bandpass", (180, 2400)) * np.exp(-t * 34)
    return np.tanh((s * .9 + n * .7) * 1.3) * .6


def modos(fs, dec, d, ataque=.0008):
    t = eixo(d); return sum(a * np.sin(2 * np.pi * f * t + i) * np.exp(-t * k) for i, (f, a, k) in enumerate(zip(fs, 1 / (1 + np.arange(len(fs)) * .45), dec))) * np.minimum(t / ataque, 1)


def encaixe(d=1.4):
    """Peça de metal pesada travando no lugar."""
    m = modos((214, 463, 742, 1187, 1693, 2411, 3307, 4520), (6, 7, 9, 11, 13, 17, 22, 30), d) * .11
    t = eixo(d); c = filtro(acaso.standard_normal(len(t)), "high", 1500) * np.exp(-t * 130) * .35
    b = np.sin(2 * np.pi * np.cumsum(60 + 70 * np.exp(-t * 30)) / SR) * np.exp(-t * 9) * .6
    m2 = np.roll(m, int(.021 * SR)); m2[:int(.021 * SR)] = 0
    return np.tanh((m + m2 * .6 + c + b) * 1.2) * .75


def brilho(d=2.6):
    o = np.zeros((int(d * SR), 2)); esc = [86, 90, 93, 98, 102, 105, 110]
    for i in range(16):
        p = esc[int(acaso.integers(0, 7))]; x = modos((hz(p), hz(p) * 2.76, hz(p) * 5.4), (3.2, 6, 11), 1.6, .003) * .05
        poe(o, i * .05 + acaso.random() * .04, x, .5 + .5 * acaso.random(), acaso.uniform(-.9, .9))
    return o


def clique(d=.12):
    t = eixo(d); return (filtro(acaso.standard_normal(len(t)), "bandpass", (1400, 5200)) * np.exp(-t * 260) + np.sin(2 * np.pi * 240 * t) * np.exp(-t * 90) * .4) * .5


def tecla(d=.08):
    t = eixo(d); return (filtro(acaso.standard_normal(len(t)), "bandpass", (900, 3600)) * np.exp(-t * 190) + np.sin(2 * np.pi * 420 * t) * np.exp(-t * 120) * .3) * .4


def chiado(d=1.0):
    t = eixo(d); x = filtro(acaso.standard_normal((len(t), 2)), "bandpass", (500, 7000)) * (.82 + .18 * np.sign(np.sin(2 * np.pi * 59.94 * t)))[:, None]
    return x * adsr(len(t), .015, min(.06, d / 3))[:, None] * .16


def tv_liga(d=1.6):
    t = eixo(d); b = np.sin(2 * np.pi * np.cumsum(48 + 60 * np.exp(-t * 20)) / SR) * np.exp(-t * 5) * .7
    desm = filtro(acaso.standard_normal(len(t)), "bandpass", (200, 1500)) * np.exp(-t * 9) * np.abs(np.sin(2 * np.pi * 60 * t)) * .28
    apito = np.sin(2 * np.pi * (11800 + 900 * np.minimum(t * 3, 1)) * t) * np.minimum(t * 5, 1) * np.exp(-t * 2.5) * .010
    o = b + desm + apito; c = clique(); o[:len(c)] += c * 1.3
    return o


def tv_desliga(d=2.2):
    t = eixo(d); q = np.sin(2 * np.pi * np.cumsum(90 + 2600 * np.exp(-t * 13)) / SR) * np.exp(-t * 11) * .22
    b = np.sin(2 * np.pi * np.cumsum(44 + 50 * np.exp(-t * 22)) / SR) * np.exp(-t * 4) * .75
    est_ = np.zeros(len(t))
    for i in range(26):                                   # estática do vidro
        k = int((.12 + 1.5 * acaso.random() ** 1.7) * SR); m = min(180, len(t) - k); est_[k:k + m] += acaso.standard_normal(m) * np.exp(-np.arange(m) / 26) * .16 * acaso.random()
    o = q + b + filtro(est_, "high", 1800); c = clique(); o[:len(c)] += c * 1.6
    return o


def barra(d=1.4): return np.sin(2 * np.pi * 1000 * eixo(d)) * adsr(int(d * SR), .004, .01) * .09


def fita(d=1.9):
    """Fita entrando no videocassete: trilho, trava e motor."""
    t = eixo(d); o = np.zeros(len(t)); r = filtro(acaso.standard_normal(len(t)), "bandpass", (350, 2600))
    o += r * np.exp(-((t - .28) / .16) ** 2) * .22
    for k, g in ((.52, .9), (.60, .5), (.98, .8), (1.06, .35)):
        i = int(k * SR); x = modos((168, 395, 912, 1630), (26, 34, 60, 90), .3) * .5 + filtro(acaso.standard_normal(int(.3 * SR)), "bandpass", (700, 3800)) * np.exp(-eixo(.3) * 80) * .5; o[i:i + len(x)] += x * g
    mot = (2 * ((117 * t) % 1) - 1) * .05 + r * .025; o += filtro(mot, "low", 1400) * np.clip((t - .62) * 9, 0, 1) * np.clip((d - t) * 3, 0, 1)
    return o


def rebobina(d=2.2):
    u = lambda x: x
    x = sopro(d, lambda u: 900 * 4 ** u, lambda u: .35 + 0 * u, lambda u: np.sin(np.pi * u) ** .5); t = eixo(d)
    return x * (.55 + .45 * np.sin(2 * np.pi * np.cumsum(14 + 40 * t / d) / SR))[:, None]


def papel(d=.7): return sopro(d, lambda u: 2600 + 2400 * u, lambda u: .8 + 0 * u, lambda u: np.sin(np.pi * np.clip(u * 1.1, 0, 1)) ** 2 * (.6 + .4 * np.sin(u * 57)))


def lapis(d=.9):
    t = eixo(d); r = filtro(acaso.standard_normal(len(t)), "bandpass", (1900, 6200)); return r * np.maximum(np.sin(2 * np.pi * 5.1 * t + .6 * np.sin(9 * t)), 0) ** .7 * .10 * adsr(len(t), .02, .1)


def glitch(d=1.0):
    n = int(d * SR); o = np.zeros((n, 2)); i = 0
    while i < n:
        m = int(acaso.uniform(.02, .09) * SR); t = np.arange(min(m, n - i)) / SR; k = acaso.integers(0, 4)
        x = [np.sign(np.sin(2 * np.pi * acaso.choice([110, 220, 330, 880]) * t)) * .22, acaso.standard_normal(len(t)) * .22, np.sin(2 * np.pi * acaso.uniform(300, 2600) * t) * .3, t * 0][k]
        o[i:i + len(t)] += est(x * adsr(len(t), .001, .003), acaso.uniform(-.8, .8)); i += m
    return filtro(o, "low", 6500) * .7


def contador(d=2.4):
    n = int((d + .2) * SR); o = np.zeros((n, 2)); u = 0.0; i = 0
    while u < 1:
        p = 86 + [0, 4, 7, 12][i % 4]; poe(o, u * d, modos((hz(p), hz(p) * 2.0), (55, 90), .09) * .16, .5 + .5 * u, acaso.uniform(-.6, .6)); i += 1; u += .055 * (1.05 - np.sin(np.pi * min(u, 1)) * .72)
    return o


def energia(d=1.4):
    """Queda de energia: transformadores perdendo rotação."""
    t = eixo(d); f = 165 * np.exp(-t * 1.9) + 22; s = 2 * (np.cumsum(f) / SR % 1) - 1 + 2 * (np.cumsum(f * 1.507) / SR % 1) - 1
    return filtro(s, "low", 900) * np.exp(-t * 1.2) * .3 * adsr(len(t), .01, .3)


def balao(d=.35): t = eixo(d); return np.sin(2 * np.pi * np.cumsum(380 + 460 * np.minimum(t * 14, 1)) / SR) * np.exp(-t * 17) * .32
def passo(d=.3): t = eixo(d); return (np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-t * 60)) / SR) * np.exp(-t * 30) + filtro(acaso.standard_normal(len(t)), "bandpass", (300, 1800)) * np.exp(-t * 55) * .35) * .4
def badalada(d=3.2): return modos((146.8, 293.7, 349, 440, 587, 784, 1175), (1.0, 1.2, 1.8, 2.2, 3, 4.5, 7), d) * .13


def fogo(d=4.0):
    n = int(d * SR); x = sopro(d, lambda u: 420 + 0 * u, lambda u: 1.2 + 0 * u, lambda u: np.sin(np.pi * u) ** .6 * .7)
    for _ in range(int(d * 26)):
        i = int(acaso.random() * (n - 400)); m = 300; x[i:i + m] += (acaso.standard_normal(m) * np.exp(-np.arange(m) / 40) * .25 * acaso.random())[:, None] * np.array([acaso.random(), acaso.random()])
    return x


def ambiente(d=12.0):
    """Ar do quarto à noite."""
    x = filtro(acaso.standard_normal((int(d * SR), 2)), "low", 190, 2) * .10 + filtro(acaso.standard_normal((int(d * SR), 2)), "bandpass", (1800, 5200)) * .0035
    return x * adsr(len(x), 1.0, 1.2)[:, None]


def vento(d=12.0): return sopro(d, lambda u: 340 * (1 + .5 * np.sin(u * 17) + .25 * np.sin(u * 41)), lambda u: .7 + 0 * u, lambda u: np.sin(np.pi * u) ** .5 * (.7 + .3 * np.sin(u * 23)))


# ------------------------------------------------------------------ espaço
def sala(rt=2.4, pre=.02, brilho_=1.0, semente=1):
    """Resposta de impulso de um salão: cauda difusa com agudos que morrem antes."""
    g = np.random.default_rng(semente); n = int(rt * 1.25 * SR); t = np.arange(n) / SR; ir = np.zeros((n, 2))
    for (a, b), m in (((60, 300), 1.05), ((300, 1200), 1.0), ((1200, 4200), .72 * brilho_), ((4200, 11000), .42 * brilho_)):
        ir += filtro(g.standard_normal((n, 2)), "bandpass", (a, b)) * np.exp(-6.91 * t / (rt * m))[:, None]
    ir *= np.minimum(t / .018, 1)[:, None]
    for _ in range(14):
        i = int(g.uniform(.006, .07) * SR); ir[i, g.integers(0, 2)] += g.uniform(.4, 1.2) * (1 if g.random() > .5 else -1) * 2.2
    ir = np.concatenate([np.zeros((int(pre * SR), 2)), ir]); return ir / np.sqrt((ir ** 2).sum(0).mean())


def reverbera(x, ir): return signal.oaconvolve(x, ir, axes=0)[:len(x)].astype("f4")


def tape_stop(x, t0, d, ate, volta=.03):
    """Freia a fita em t0 durante d segundos e deixa mudo até 'ate'."""
    i, n, j = int(t0 * SR), int(d * SR), int(ate * SR); u = np.arange(n) / n
    pos = i + np.cumsum((1 - u) ** 1.4)
    y = np.stack([np.interp(pos, np.arange(i, i + n + 2), x[i:i + n + 2, c]) for c in (0, 1)], 1) * (1 - u ** 3)[:, None]
    x[i:i + n] = y; x[i + n:j] = 0; m = int(volta * SR); x[j:j + m] *= np.linspace(0, 1, m)[:, None]
    return x
