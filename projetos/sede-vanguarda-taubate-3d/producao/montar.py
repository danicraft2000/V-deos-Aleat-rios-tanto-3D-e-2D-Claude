"""Montagem do vídeo: junta os planos renderizados (fusões curtas, corte invisível entre os planos 5 e 6,
abertura e escurecimento finais), aplica granulação e vinheta leves, gera o som ambiente por síntese
(vento, pássaros, trânsito distante, ar-condicionado, estúdio, portas) e codifica em H.264, 24 quadros/s.

Uso:
  python3 montar.py                                     # vídeo final 1920x1080 a partir de build/quadros
  python3 montar.py --quadros DIR --largura 960 --saida rascunho.mp4   # rascunho (aceita quadros faltando)
"""
import argparse
import bisect
import glob
import math
import os
import subprocess
import wave

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(AQUI)
FPS = 24
SR = 48000

# (plano, quadros, transição para o próximo, quadros de sobreposição)
EDICAO = [
    (1, 156, "fusão", 12),
    (2, 192, "corte", 0),
    (3, 168, "corte", 0),
    (4, 216, "corte", 0),
    (5, 156, "corte", 0),      # 5 -> 6: o mesmo movimento contínuo (corte invisível)
    (6, 192, "corte", 0),
    (7, 180, "fusão", 12),
    (8, 252, "fusão", 12),
    (9, 120, "fim", 0),
]
GRAO = 0.005                           # desvio da granulação nos meios-tons (0-1)
ABERTURA, FECHAMENTO = 14, 34          # quadros de entrada do preto e de saída para o preto
# eventos de som (plano, quadro local)
PORTA_VIDRO = (6, 22)                  # a porta de entrada começa a abrir
PORTA_REDACAO = (7, 31)                # a porta da redação começa a abrir
ENTRA_RECEPCAO = (6, 95)               # a câmera passa pela porta de entrada


def linha_do_tempo():
    ini, t = {}, 0
    for i, (p, n, tr, ov) in enumerate(EDICAO):
        ini[p] = t
        t += n - ov
    total = ini[EDICAO[-1][0]] + EDICAO[-1][1]
    return ini, total


# ------------------------------------------------------------------ leitura dos quadros
class Leitor:
    """Lê os PNGs de um plano em sequência (ffmpeg -> rgb48), já na resolução de saída.
    Se faltar quadro (rascunho renderizado de 2 em 2), repete o último disponível."""

    def __init__(self, pasta, largura, altura):
        self.arqs = sorted(glob.glob(os.path.join(pasta, "*.png")))
        if not self.arqs:
            raise SystemExit(f"sem quadros em {pasta}")
        self.nums = [int(os.path.basename(a)[:4]) for a in self.arqs]
        self.w, self.h = largura, altura
        self.proc = subprocess.Popen(
            ["ffmpeg", "-loglevel", "error", "-framerate", str(FPS), "-pattern_type", "glob",
             "-i", os.path.join(pasta, "*.png"), "-vf", f"scale={largura}:{altura}:flags=lanczos",
             "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"],
            stdout=subprocess.PIPE)
        self.idx, self.atual = -1, None

    def quadro(self, k):
        alvo = max(0, bisect.bisect_right(self.nums, k) - 1)
        while self.idx < alvo:
            buf = self.proc.stdout.read(self.w * self.h * 6)
            if len(buf) < self.w * self.h * 6:
                break
            self.atual = np.frombuffer(buf, np.uint16).reshape(self.h, self.w, 3)
            self.idx += 1
        return self.atual.astype(np.float32) / 65535.0

    def fechar(self):
        self.proc.stdout.close()
        self.proc.wait()


def vinheta(w, h, forca=0.16):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    return (1.0 - forca * r ** 2.4)[..., None]


# ------------------------------------------------------------------ som
def ruido(n, rng, ganho):
    """Ruído gaussiano com espectro moldado por ganho(f) (amplitude), normalizado para desvio 1."""
    X = rng.standard_normal(n // 2 + 1) + 1j * rng.standard_normal(n // 2 + 1)
    f = np.maximum(np.fft.rfftfreq(n, 1.0 / SR), 1.0)
    x = np.fft.irfft(X * ganho(f), n)
    return (x / (np.std(x) + 1e-12)).astype(np.float32)


def lfo(n, rng, taxa, prof):
    v = ruido(n, rng, lambda f: np.exp(-(f / taxa) ** 2))
    return np.clip(1.0 + prof * v, 0.05, None)


def banda(lo, hi, ordem=2.0):
    return lambda f: 1.0 / (1.0 + (lo / f) ** (2 * ordem)) / (1.0 + (f / hi) ** (2 * ordem))


def convolver(x, ir):
    n = len(x) + len(ir) - 1
    m = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]
    return y.astype(np.float32)


def canto(rng, dur_total):
    """Uma frase de pássaro: 2 a 7 piados (varreduras de frequência com harmônico)."""
    partes = []
    f_base = rng.uniform(2600, 5200)
    for _ in range(rng.integers(2, 8)):
        d = rng.uniform(0.04, 0.13)
        t = np.arange(int(d * SR)) / SR
        f0, f1 = f_base * rng.uniform(0.8, 1.25), f_base * rng.uniform(0.7, 1.35)
        fase = 2 * np.pi * np.cumsum(f0 + (f1 - f0) * (t / d) ** rng.uniform(0.6, 1.8)) / SR
        env = np.sin(np.pi * t / d) ** 2 * np.exp(-t / (d * 1.4))
        s = env * (np.sin(fase) + 0.25 * np.sin(2 * fase + 0.3))
        partes.append(s)
        partes.append(np.zeros(int(rng.uniform(0.03, 0.12) * SR)))
    return np.concatenate(partes).astype(np.float32)


def envelope(n, chaves):
    """Envelope por chaves (tempo em s, ganho) com interpolação suave (cosseno)."""
    t = np.arange(n) / SR
    ts = np.array([c[0] for c in chaves])
    gs = np.array([c[1] for c in chaves])
    i = np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)
    u = np.clip((t - ts[i]) / np.maximum(ts[i + 1] - ts[i], 1e-6), 0, 1)
    u = 0.5 - 0.5 * np.cos(np.pi * u)
    return (gs[i] + (gs[i + 1] - gs[i]) * u).astype(np.float32)


def porta(n, rng, t0, tipo):
    """Trinco + sopro de ar da porta abrindo."""
    y = np.zeros(n, np.float32)
    i0 = int(t0 * SR)
    clique = ruido(int(0.03 * SR), rng, banda(1500, 7000)) * np.exp(-np.arange(int(0.03 * SR)) / (0.004 * SR))
    j = min(n, i0 + len(clique))
    y[i0:j] += 0.25 * clique[:j - i0]
    d = 1.6 if tipo == "vidro" else 1.2
    m = int(d * SR)
    sopro = ruido(m, rng, banda(120, 1800)) * np.sin(np.pi * np.arange(m) / m) ** 2
    j = min(n, i0 + int(0.05 * SR) + m)
    y[i0 + int(0.05 * SR):j] += 0.10 * sopro[:j - i0 - int(0.05 * SR)]
    return y


def trilha(total_quadros, ini, destino):
    n = int(total_quadros / FPS * SR)
    rng = np.random.default_rng(2003)
    seg = lambda p, q=1: (ini[p] + q - 1) / FPS
    t_porta = seg(*ENTRA_RECEPCAO)
    t_ext_fim = t_porta + 1.2
    t_int_ini = t_porta - 2.0
    t_78 = seg(8) + 0.25
    t_89 = seg(9) + 0.25
    T = n / SR
    g_ext = envelope(n, [(0, 1.0), (t_int_ini, 1.0), (t_ext_fim, 0.0), (t_89 - 0.6, 0.0), (t_89 + 0.6, 1.0), (T, 1.0)])
    g_int = envelope(n, [(0, 0.0), (t_int_ini, 0.0), (t_porta + 0.5, 1.0), (t_78 - 0.6, 1.0), (t_78 + 0.6, 0.0), (T, 0.0)])
    g_est = envelope(n, [(0, 0.0), (t_78 - 0.6, 0.0), (t_78 + 0.6, 1.0), (t_89 - 0.6, 1.0), (t_89 + 0.6, 0.0), (T, 0.0)])
    # vento um pouco mais forte no céu e no plano aéreo
    g_vento = envelope(n, [(0, 1.4), (seg(3), 1.2), (seg(3) + 1.0, 0.8), (T, 0.9)])
    canais = []
    for lado in range(2):
        r = np.random.default_rng(55 + lado)
        vento = ruido(n, r, lambda f: (1.0 / f) * banda(30, 650)(f)) * lfo(n, r, 0.18, 0.55)
        assobio = ruido(n, r, banda(700, 1700, 3)) * lfo(n, r, 0.12, 0.8) * 0.08
        folhas = ruido(n, r, banda(2200, 7500)) * lfo(n, r, 0.25, 0.9) ** 2 * 0.05
        transito = ruido(n, r, lambda f: banda(25, 180)(f) / np.sqrt(f)) * lfo(n, r, 0.05, 0.5) * 0.35
        externo = (0.10 * vento * g_vento + assobio * g_vento + folhas + 0.06 * transito) * g_ext
        # ar-condicionado e luminárias: zumbido de 60 Hz com harmônicos + fluxo de ar
        t = np.arange(n) / SR
        zumbido = (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t + 0.4) +
                   0.25 * np.sin(2 * np.pi * 180 * t + 1.1)).astype(np.float32)
        ar = ruido(n, r, lambda f: banda(90, 2500)(f) / np.sqrt(f / 100.0))
        interno = (0.008 * zumbido + 0.060 * ar) * g_int
        sala = ruido(n, r, lambda f: banda(60, 1400)(f) / np.sqrt(f / 60.0))
        estudio = (0.045 * sala + 0.004 * zumbido) * g_est
        canais.append(externo + interno + estudio)
    L, R = canais
    # pássaros: frases espalhadas, mais no começo e no fim (exterior), com um pouco de reverberação
    ir = (rng.standard_normal(int(0.45 * SR)) * np.exp(-np.arange(int(0.45 * SR)) / (0.09 * SR))).astype(np.float32)
    ir[0] = 6.0
    passaros = [np.zeros(n, np.float32), np.zeros(n, np.float32)]
    t = 0.4
    while t < T - 1.0:
        c = canto(rng, T) * rng.uniform(0.02, 0.07)
        i0 = int(t * SR)
        j = min(n, i0 + len(c))
        pan = rng.uniform(0.15, 0.85)
        passaros[0][i0:j] += c[:j - i0] * math.sqrt(1 - pan)
        passaros[1][i0:j] += c[:j - i0] * math.sqrt(pan)
        t += rng.uniform(0.6, 2.4)
    for k in range(2):
        passaros[k] = convolver(passaros[k], ir) * 0.25 * g_ext
    L, R = L + passaros[0], R + passaros[1]
    for (p, q), tipo in ((PORTA_VIDRO, "vidro"), (PORTA_REDACAO, "redacao")):
        y = porta(n, rng, seg(p, q), tipo)
        L, R = L + y * 0.9, R + y * 1.1
    # abertura e fechamento acompanham a imagem
    fade = envelope(n, [(0, 0.0), (ABERTURA / FPS + 0.3, 1.0), (T - FECHAMENTO / FPS - 0.2, 1.0), (T, 0.0)])
    est = np.stack([L * fade, R * fade], 1)
    est *= 0.5 / max(1e-6, np.abs(est).max())          # pico em -6 dBFS
    with wave.open(destino, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((est * 32767).astype("<i2").tobytes())


# ------------------------------------------------------------------ vídeo
def montar(pasta_quadros, saida, largura, crf):
    altura = round(largura * 9 / 16 / 2) * 2
    ini, total = linha_do_tempo()
    print(f"[montagem] {total} quadros ({total / FPS:.1f} s), {largura}x{altura}")
    wav = os.path.splitext(saida)[0] + ".wav"
    trilha(total, ini, wav)
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{largura}x{altura}",
         "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
         "-pix_fmt", "yuv420p", "-profile:v", "high", "-tune", "film", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", "-shortest", saida], stdin=subprocess.PIPE)
    vin = vinheta(largura, altura)
    rng = np.random.default_rng(7)
    leitores = {}
    durs = {p: n for p, n, _, _ in EDICAO}
    ov = {p: o for p, n, tr, o in EDICAO}
    ordem = [e[0] for e in EDICAO]
    for g in range(total):
        ativos = [p for p in ordem if ini[p] <= g < ini[p] + durs[p]]
        img = None
        for p in ativos:
            if p not in leitores:
                leitores[p] = Leitor(os.path.join(pasta_quadros, f"p{p}"), largura, altura)
            q = leitores[p].quadro(g - ini[p] + 1)
            if img is None:
                img = q
            else:
                # fusão: o plano anterior é o primeiro da lista
                ant = ativos[0]
                w = (g - ini[p] + 0.5) / ov[ant]
                w = w * w * (3 - 2 * w)
                img = img * (1 - w) + q * w
        for p in list(leitores):
            if g >= ini[p] + durs[p]:
                leitores.pop(p).fechar()
        # abertura e fechamento
        k = min(1.0, (g + 0.5) / ABERTURA, (total - g - 0.5) / FECHAMENTO)
        img = img * vin * max(0.0, k)
        # granulação fina só de luminância, mais visível nos meios-tons. Também serve de dither: sem ela o
        # degradê do céu vira faixas no H.264 de 8 bits. Mais forte que isso (ou com grão de cor) o ruído
        # novo a cada quadro domina o bitrate: 0,011 + cor dava ~42 Mbps; 0,005 dá ~11,5 Mbps no CRF 18.
        lum = img.mean(2, keepdims=True)
        gr = rng.standard_normal((altura, largura, 1), np.float32) * GRAO
        img = img + gr * (0.35 + 2.6 * lum * (1 - lum))
        enc.stdin.write((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        if g % 120 == 0:
            print(f"[montagem] quadro {g}/{total}", flush=True)
    for le in leitores.values():
        le.fechar()
    enc.stdin.close()
    enc.wait()
    print(f"[montagem] pronto: {saida}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quadros", default=os.path.join(PROJ, "build", "quadros"))
    ap.add_argument("--saida", default=os.path.join(PROJ, "build", "sede_vanguarda_taubate_3d.mp4"))
    ap.add_argument("--largura", type=int, default=1920)
    ap.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()
    montar(a.quadros, a.saida, a.largura, a.crf)
