"""Estúdio de som em código: instrumentos (FluidSynth), síntese própria, efeitos, reverberação e masterização.

Tudo é medido em segundos. Uma Pista guarda as notas e os sons de uma vinheta e devolve o áudio pronto.
Cada instrumento e cada efeito tem um nível em dB contado a partir da melodia (0): a mesa mede o volume
percebido de cada um e ajusta sozinha, então o equilíbrio não depende do volume de fábrica dos instrumentos.
"""
import hashlib
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import mido
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR = 48000
CAUDA = 1.6                                              # sobra depois do fim, para a reverberação morrer sem corte
SF2 = os.environ.get('ALVA_SF2', '/usr/share/sounds/sf2/FluidR3_GM.sf2')
_SEMI = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def N(n):
    """'F#5' -> número MIDI (também aceita número pronto)."""
    if not isinstance(n, str):
        return n
    a, s, o = re.fullmatch(r'([A-G])([#b]?)(-?\d)', n).groups()
    return _SEMI[a] + (s == '#') - (s == 'b') + 12 * (int(o) + 1)


def hz(n):
    return 440 * 2 ** ((N(n) - 69) / 12)


def tempo(dur):
    return np.arange(int(dur * SR)) / SR


# ------------------------------------------------------------------ síntese
def env(n, ataque=.005, queda=.3, forma=3.0):
    """Envelope de percussão: sobe rápido e cai em curva. queda = tempo até quase sumir."""
    t = np.arange(n) / SR
    return np.minimum(1, t / max(ataque, 1e-4)) * np.exp(-forma * np.maximum(t - ataque, 0) / queda)


def janela(n, entra=.05, sai=.05):
    """Entrada e saída suaves (cosseno)."""
    w = np.ones(n)
    a, b = min(n, int(entra * SR)), min(n, int(sai * SR))
    if a:
        w[:a] *= .5 - .5 * np.cos(np.pi * np.arange(a) / a)
    if b:
        w[-b:] *= .5 + .5 * np.cos(np.pi * np.arange(b) / b)
    return w


def filtro(x, tipo, f, ordem=2):
    return signal.sosfilt(signal.butter(ordem, f, tipo, fs=SR, output='sos'), x, axis=0)


def sino(f, dur=2.5, parciais=((1, 1, 1), (2.0, .35, .7), (2.76, .5, .55), (5.4, .25, .3), (8.9, .1, .16)), ataque=.002):
    """Sino por parciais (razão, força, duração relativa)."""
    t = tempo(dur)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-4.6 * t / (dur * d)) for r, a, d in parciais if f * r < 19000)
    return x * np.minimum(1, t / ataque) / sum(a for _, a, _ in parciais)


def corda(f, dur=2.0, brilho=.5, amort=.996, rng=None, toque=.18):
    """Corda dedilhada (Karplus-Strong). toque = ponto em que a corda é tocada."""
    rng = rng or np.random.default_rng(1)
    p = SR / f
    m = int(p - .5)
    fr = p - .5 - m                                       # afinação fina por atraso fracionário
    x = np.zeros(int(dur * SR))
    r = rng.uniform(-1, 1, m)
    r = signal.lfilter([1 - brilho * .6], [1, -brilho * .6], r[::-1]) if brilho < 1 else r
    k = max(1, int(m * toque))
    r = r - np.roll(r, k)
    x[:m] = r
    a = np.zeros(m + 3)
    a[0] = 1
    a[m], a[m + 1], a[m + 2] = -amort * .5 * (1 - fr), -amort * .5, -amort * .5 * fr
    y = signal.lfilter([1.0], a, x)
    return y / (np.abs(y).max() + 1e-9)


def grave(f0, f1, dur=.6, queda=.35, curva=.05, clique=.0, rng=None):
    """Batida grave: a nota despenca de f0 para f1."""
    t = tempo(dur)
    fase = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / curva)) / SR
    x = np.sin(fase) * env(len(t), .002, queda)
    if clique:
        x += clique * filtro((rng or np.random.default_rng(2)).standard_normal(len(t)), 'high', 1800) * env(len(t), .0005, .02) * .5
    return x


def nuvem(dur, fn, rng, estereo=True):
    """Ruído esculpido no tempo e na frequência: fn(f, t) devolve a força de cada banda (vento, onda, papel, plateia...)."""
    nps, hop = 1024, 256
    q = int(np.ceil(dur * SR / hop)) + 5
    f = np.fft.rfftfreq(nps, 1 / SR)[:, None]
    t = (np.arange(q) * hop / SR)[None]
    m = np.maximum(fn(np.maximum(f, 20), t), 0) * np.ones((len(f), q))
    out = []
    for _ in range(2 if estereo else 1):
        z = m * (rng.standard_normal(m.shape) + 1j * rng.standard_normal(m.shape))
        y = signal.istft(z, SR, nperseg=nps, noverlap=nps - hop)[1]
        out.append(y[:int(dur * SR)])
    x = np.stack(out, -1)
    return x / (np.abs(x).max() + 1e-9)


def banda(f, centro, larg=.6):
    """Morro suave em volta de uma frequência (larg em oitavas)."""
    return np.exp(-.5 * (np.log2(f / centro) / larg) ** 2)


def vulto(rng, dur=.8, f0=300, f1=2200, pico=.6, larg=.7):
    """Passagem de ar (whoosh): sobe até o pico e some."""
    def fn(f, t):
        u = t / dur
        c = f0 * (f1 / f0) ** np.sin(np.pi * np.clip(u, 0, 1) ** (np.log(.5) / np.log(pico)))
        a = np.where(u < pico, (u / pico) ** 2.2, np.clip((1 - u) / (1 - pico), 0, 1) ** 1.6)
        return banda(f, c, larg) * a
    return nuvem(dur, fn, rng)


def gota(f=900, dur=.22):
    """Pingo d'água: a bolha encolhe e a nota sobe."""
    t = tempo(dur)
    fase = 2 * np.pi * np.cumsum(f * (1 + 1.1 * (t / dur) ** 1.5)) / SR
    return np.sin(fase) * env(len(t), .003, .10)


def estalo(rng, f=3000, dur=.03, larg=.8):
    x = rng.standard_normal(int(dur * SR))
    lo, hi = max(60, f * 2 ** -larg), min(20000, f * 2 ** larg)
    return filtro(x, 'band', (lo, hi)) * env(len(x), .0004, dur * .6)


def graos(dur, taxa, rng, f=(2500, 7000), tam=.004):
    """Muitos cliques miúdos (areia, papel, disco de vinil). taxa: número ou função(t) de grãos por segundo."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    p = (taxa(t) if callable(taxa) else np.full(n, float(taxa))) / SR
    x = (rng.random((n, 2)) < p[:, None]) * rng.exponential(1, (n, 2)) * rng.choice([-1, 1], (n, 2))
    k = rng.standard_normal(max(8, int(tam * SR * 4))) * env(max(8, int(tam * SR * 4)), .0002, tam * 2)
    y = np.stack([signal.fftconvolve(x[:, i], k)[:n] for i in range(2)], -1)
    y = filtro(y, 'band', f)
    return y / (np.abs(y).max() + 1e-9)


def almofada(notas, dur, corte=(500, 2400), entra=.8, sai=.8, rng=None, desafina=.10, vozes=5):
    """Acorde sustentado de osciladores quase iguais, com filtro que abre devagar."""
    rng = rng or np.random.default_rng(3)
    t = tempo(dur)
    y = np.zeros((len(t), 2))
    for n in notas:
        for v in range(vozes):
            f = hz(n) * 2 ** (rng.uniform(-desafina, desafina) / 12) * (1 + .0009 * np.sin(2 * np.pi * rng.uniform(.2, .6) * t + rng.uniform(0, 6)))
            x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 6.28))
            pan = .5 + .42 * np.linspace(-1, 1, vozes)[v]
            y += x[:, None] * np.array([np.cos(pan * np.pi / 2), np.sin(pan * np.pi / 2)])
    a, b = filtro(y, 'low', corte[0], 2), filtro(y, 'low', corte[1], 2)
    k = np.linspace(0, 1, len(t))[:, None] ** 1.4
    y = (a * (1 - k) + b * k) * janela(len(t), entra, sai)[:, None]
    return y / (np.abs(y).max() + 1e-9)


# ------------------------------------------------------------------ mesa de som
def _k(x):
    """Curva K (ITU-R BS.1770): pesa as frequências como o ouvido, a 48 kHz."""
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    return signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y, axis=0)


def forca(x, jan=.10):
    """Volume percebido do trecho mais forte de um som, em dB."""
    y = _k(x if x.ndim == 2 else x[:, None] * .7071 * np.ones((1, 2)))
    j = max(1, int(jan * SR))
    e = signal.fftconvolve((y ** 2).sum(1), np.ones(j) / j)
    return 10 * np.log10(e.max() + 1e-12)


# instrumentos que demoram a soar (medido em cada um): entram um pouco antes para cair no tempo certo
ADIANTA = {10: .026, 19: .07, 21: .04, 22: .03, 40: .09, 41: .14, 42: .14, 44: .08, 45: .07, 48: .07, 49: .14, 50: .04, 51: .05, 52: .14, 53: .05,
           57: .04, 60: .03, 61: .02, 68: .07, 70: .05, 71: .06, 72: .08, 73: .045, 74: .04, 75: .05, 77: .07, 79: .03, 89: .16, 91: .04, 94: .12, 95: .14, 99: .14}
REF = -20.0                                              # volume da melodia dentro da mesa, antes da masterização


class Voz:
    """Um instrumento da pista: guarda as notas até a hora de tocar."""

    def __init__(self, pista, prog, nivel, pan, rev, trato):
        self.pista, self.prog, self.nivel, self.pan, self.rev, self.trato = pista, prog, nivel, pan, rev, trato
        self.notas = []
        self.mono = False                                             # melodia: cada nota abafa a anterior (sinos e vibrafone não embolam)

    def nota(self, t, n, dur=.4, vel=88):
        """t em segundos; n = nota ('A4', 69) ou peça da bateria (número)."""
        r = self.pista.rng
        t = max(0, t - ADIANTA.get(self.prog, 0) + r.normal(0, .003))   # mãos de gente não são um relógio
        self.notas.append((t, N(n), max(.03, dur), int(np.clip(vel + r.normal(0, 3), 1, 127))))
        return self

    def acorde(self, t, ns, dur=1.0, vel=80, rasgo=0.0):
        """Notas juntas; rasgo = atraso entre elas (violão, harpa)."""
        for i, n in enumerate(ns.split() if isinstance(ns, str) else ns):
            self.nota(t + i * rasgo, n, dur - i * rasgo, vel)
        return self

    def linha(self, *eventos):
        """Cada evento: (t, nota, duração[, força])."""
        for e in eventos:
            self.nota(*e)
        return self

    def midi(self, dur, notas):
        c = 9 if isinstance(self.prog, str) else 0
        prog = int(self.prog[3:] or 0) if c else self.prog              # 'bat' = bateria comum, 'bat40' = vassourinha, 'bat25' = eletrônica
        ev = [(0, 0, mido.MetaMessage('set_tempo', tempo=1000000)), (0, 0, mido.Message('program_change', channel=c, program=prog)),
              (0, 0, mido.Message('control_change', channel=c, control=7, value=100))]
        for t, n, d, v in notas:
            ev += [(int(t * 960), 2, mido.Message('note_on', channel=c, note=n, velocity=v)), (int((t + d) * 960), 1, mido.Message('note_off', channel=c, note=n))]
        ev.sort(key=lambda e: e[:2])
        arq, tr, ant = mido.MidiFile(ticks_per_beat=960), mido.MidiTrack(), 0       # a 60 bpm, uma batida é um segundo
        for t, _, m in ev:
            tr.append(m.copy(time=t - ant))
            ant = t
        tr.append(mido.MetaMessage('end_of_track', time=max(0, int(dur * 960) - ant)))
        arq.tracks.append(tr)
        return arq

    def tocar(self):
        """Áudio estéreo do instrumento."""
        n, vao = self.pista.n, 3.4
        if not self.mono:
            return self._sintetizar(self.notas, n)
        ns = sorted(self.notas)
        x = self._sintetizar([(i * vao, nt, min(d, vao - .4), v) for i, (_, nt, d, v) in enumerate(ns)], int(len(ns) * vao * SR))
        y = np.zeros((n, 2))
        for i, (t, *_) in enumerate(ns):
            fim = min(vao, ns[i + 1][0] - t + .05) if i + 1 < len(ns) else vao
            z = x[int(i * vao * SR):int((i * vao + fim) * SR)]
            a = int(t * SR)
            z = (z * janela(len(z), 0, .05)[:, None])[:n - a]
            y[a:a + len(z)] += z
        return y

    def _sintetizar(self, notas, n):
        """Chama o FluidSynth (só de novo se alguma nota mudar)."""
        dur = n / SR
        guarda = os.path.join(tempfile.gettempdir(), 'alva_som')
        os.makedirs(guarda, exist_ok=True)
        chave = hashlib.sha1(repr((self.prog, round(dur, 3), SF2, sorted(notas))).encode()).hexdigest()[:20]
        arq = os.path.join(guarda, chave + '.npy')
        if os.path.exists(arq):
            return np.load(arq).astype(float)
        with tempfile.TemporaryDirectory() as d:
            self.midi(dur, notas).save(f'{d}/m.mid')
            subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '.6', '-r', str(SR), '-O', 'float', '-T', 'wav', '-F', f'{d}/m.wav', SF2, f'{d}/m.mid'],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x = wavfile.read(f'{d}/m.wav')[1].astype(np.float32)[:n]
        x = np.pad(x, ((0, n - len(x)), (0, 0)))
        np.save(arq, x)
        return x.astype(float)


class Pista:
    """Mesa de som de uma vinheta. dur em segundos; sala = tempo de reverberação; semente fixa o acaso."""

    def __init__(self, dur, sala=1.6, semente=1, claro=.55):
        self.dur, self.n = dur, int((dur + CAUDA) * SR)
        self.rng = np.random.default_rng(1000 + semente)
        self.sala, self.claro = sala, claro
        self.vozes, self.sons = [], []

    def voz(self, prog, nivel=0.0, pan=0.0, rev=.20, trato=None):
        """Cria um instrumento General MIDI. nivel em dB abaixo da melodia; trato = função que transforma o áudio dele."""
        v = Voz(self, prog, nivel, pan, rev, trato)
        self.vozes.append(v)
        return v

    def som(self, t, x, nivel=-10.0, pan=0.0, rev=.15, trato=None):
        """Soma um som pronto (mono ou estéreo) no instante t. pan: -1 esquerda, 1 direita, ou função do tempo da vinheta."""
        x = np.asarray(x, float)
        if t < 0:
            x, t = x[int(-t * SR):], 0
        i = int(t * SR)
        x = x[:max(0, self.n - i)]
        if len(x):
            self.sons.append((i, x, nivel, pan, rev, trato))

    def _abrir(self, x, pan, i):
        """Coloca o som no lugar entre as caixas."""
        if x.ndim == 1:
            p = np.clip(pan(np.arange(len(x)) / SR + i / SR) if callable(pan) else np.full(len(x), float(pan)), -1, 1)
            return np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], -1)
        if callable(pan) or not pan:
            return x
        return x * np.array([min(1, 1 - pan), min(1, 1 + pan)])

    def _reverberar(self, manda):
        """Resposta de sala sintética: o agudo morre antes do grave, como numa sala de verdade."""
        rng = np.random.default_rng(77)
        n = int(self.sala * 1.25 * SR)
        t = np.arange(n) / SR
        ir = np.zeros((n, 2))
        for lo, hi, k, g in ((110, 400, .9, .8), (400, 1800, 1.0, 1.0), (1800, 5500, .72, .9), (5500, 13000, .42, self.claro)):
            ir += filtro(rng.standard_normal((n, 2)), 'band', (lo, hi)) * np.exp(-6.9 * t / (self.sala * k))[:, None] * g
        ir *= np.clip((t - .012) / .03, 0, 1)[:, None]                 # pequeno atraso: a fonte fica à frente da sala
        for ms, g, lado in ((17, .7, 0), (23, .6, 1), (29, -.5, 1), (41, .45, 0), (58, .35, 1), (67, -.3, 0)):
            ir[int(ms / 1000 * SR), lado] += g * 9                     # primeiras reflexões
        ir /= np.sqrt((ir ** 2).sum(0)).mean()
        return np.stack([signal.fftconvolve(manda[:, i], ir[:, i])[:self.n] for i in range(2)], -1)

    def partes(self):
        """Cada instrumento e cada som já no lugar e no volume certo: [(rótulo, áudio, envio de reverberação)]."""
        with ThreadPoolExecutor(4) as ex:
            audios = list(ex.map(lambda v: v.tocar() if v.notas else None, self.vozes))
        r = []
        for v, x in zip(self.vozes, audios):
            if x is None:
                continue
            x = x * np.array([min(1, 1 - v.pan), min(1, 1 + v.pan)])
            x = x * 10 ** ((REF + v.nivel - forca(x)) / 20)
            r.append((f'inst {v.prog}', v.trato(x) if v.trato else x, v.rev))
        for i, x, nivel, pan, rev, trato in self.sons:
            y = np.zeros((self.n, 2))
            z = self._abrir(x, pan, i)
            y[i:i + len(z)] = z
            y *= 10 ** ((REF + nivel - forca(y)) / 20)
            r.append(('som', trato(y) if trato else y, rev))
        return r

    def mixar(self, alvo=-16.0, entra=0.0, sai=.30):
        """Áudio estéreo pronto, com volume de transmissão (alvo em LUFS) e pico controlado. entra/sai = fades da vinheta."""
        seco, manda = np.zeros((self.n, 2)), np.zeros((self.n, 2))
        for _, x, rev in self.partes():
            seco += x
            manda += x * rev
        x = filtro(seco + self._reverberar(manda), 'high', 30)
        meio, lado = x.mean(1), (x[:, 0] - x[:, 1]) / 2                # graves no centro e abertura moderada: soa inteiro também em mono
        lado = filtro(lado, 'high', 160) * .82
        x = np.stack([meio + lado, meio - lado], -1)
        t = np.arange(self.n) / SR
        if entra:
            x *= (np.clip(t / entra, 0, 1) ** 1.3)[:, None]
        x = masterizar(x, alvo, int(self.dur * SR))
        self.cheio = x                                                 # com a cauda inteira, para o pacote contínuo
        return x * (.5 + .5 * np.cos(np.pi * np.clip((t - self.dur + sai) / sai, 0, 1)))[:, None]


def volume(x):
    """Volume percebido (LUFS, ITU-R BS.1770, sem contar os silêncios)."""
    y = _k(x)
    b, h = int(.4 * SR), int(.1 * SR)
    p = np.array([(y[i:i + b] ** 2).mean(0).sum() for i in range(0, max(1, len(y) - b), h)]) + 1e-12
    l = -.691 + 10 * np.log10(p)
    p = p[l > -70]
    if not len(p):
        return -70.0
    corte = -.691 + 10 * np.log10(p.mean()) - 10
    return -.691 + 10 * np.log10(p[-.691 + 10 * np.log10(p) > corte].mean())


def limitar(x, teto=.87, volta=.10):
    """Limitador com antecipação: abaixa o volume um pouco antes do pico e volta devagar, sem distorcer."""
    b = 48                                                             # blocos de 1 ms
    q = len(x) // b + 1
    y = np.pad(x, ((0, q * b - len(x)), (0, 0)))
    pico = np.abs(signal.resample_poly(y, 4, 1, axis=0)).reshape(q, -1).max(1)
    g = minimum_filter1d(np.minimum(1, teto / np.maximum(pico, 1e-9)), 7)
    k = np.exp(-b / (volta * SR))
    for i in range(1, q):
        g[i] = min(g[i], 1 - (1 - g[i - 1]) * k)
    g = uniform_filter1d(g, 5)
    return x * np.interp(np.arange(len(x)), (np.arange(q) + .5) * b, g)[:, None]


def masterizar(x, alvo, n):
    """Compressão leve, volume no alvo e teto de pico. n = amostras que valem para a medida."""
    a = np.exp(-1 / (.03 * SR))
    e = np.sqrt(signal.lfilter([1 - a], [1, -a], (_k(x) ** 2).mean(1))) + 1e-9
    ref = np.percentile(e[:n], 90) * .5
    g = np.where(e > ref, (e / ref) ** -.28, 1.0)                      # segura só as partes fortes
    x = x * signal.lfilter([1 - a], [1, -a], g)[:, None]
    for _ in range(3):
        x = limitar(x * 10 ** ((alvo - volume(x[:n])) / 20))
    return x


def salvar(arq, x):
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    r = np.random.default_rng(5)
    d = (r.random(x.shape) - r.random(x.shape)) / 32768                # ruído mínimo que evita degraus no silêncio
    wavfile.write(arq, SR, (np.clip(x + d * (np.abs(x) > 0), -1, 1) * 32767).astype(np.int16))
