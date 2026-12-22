"""Trilha original do pacote ALVA: uma assinatura de quatro notas, vinte arranjos e os sons de cada mundo, tudo por código.

A assinatura é Lá, Ré, Dó sustenido, Lá: começa e termina em Lá (a letra A das cifras), como a palavra ALVA.
A terceira nota soa no instante em que a centelha toca o vale do V e a quarta no quique. A última sobe uma oitava,
como o sol nascendo; só no Encerramento ela desce, como o sol se pondo.

  python trilha.py --cena 1-20       saida/trilha/NN.wav
  python trilha.py --pacote          saida/trilha/pacote.wav (as vinte em sequência, com a cauda passando pelo preto)
"""
import argparse
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from nucleo.som import (SR, N, Pista, almofada, banda, corda, env, estalo, filtro, gota, graos, grave, hz, janela, nuvem, salvar, sino, tempo, vulto)

AQUI = os.path.dirname(os.path.abspath(__file__))
VAO = 9                                                   # quadros pretos entre as vinhetas (igual ao montar.py)
D = .275                                                  # tempo do quique da centelha: é o passo de todas as músicas
NOTAS = ('A4', 'D5', 'C#5', 'A5')
# número: (duração, pouso da centelha no V)
CLIPES = {1: (7.5, 4.75), 2: (5, 2.55), 3: (5, 2.95), 4: (4.5, 2.42), 5: (4.8, 3.2), 6: (4.8, 3.25), 7: (4.8, 2.62), 8: (4.8, 3.0), 9: (5, 3.0), 10: (5, 2.75),
          11: (5, 3.0), 12: (4.8, 3.1), 13: (4.8, 2.45), 14: (4.8, 2.75), 15: (4.8, 2.95), 16: (4.8, 2.95), 17: (5, 3.2), 18: (5, 3.45), 19: (5.6, 3.15), 20: (7, 3.35)}


# ------------------------------------------------------------------ ferramentas comuns
def assina(v, P, d=D, oitava=0, vel=(90, 94, 106, 110), fim=1.8, so=(0, 1, 2, 3), notas=NOTAS, curta=1.02):
    """Toca a assinatura em um instrumento: a 3ª nota no pouso, a 4ª no quique."""
    v.mono = True
    for k in so:
        v.nota(P + (k - 2) * d, N(notas[k]) + 12 * oitava, d * curta if k < 3 else fim, vel[k])


def trajeto(num):
    """Posição da centelha na tela (de -1 a 1) e tamanho dela, lidos do render. Sem render pronto, fica no centro."""
    try:
        q = json.load(open(os.path.join(SAIDA[0], 'quadros', f'v{num:02d}', 'dados.json')))['quadros']
        fs = sorted((int(f), v['centelha']) for f, v in q.items() if v.get('centelha'))
        t = np.array([f / 24 for f, _ in fs])
        u = np.array([c[0] * 2 - 1 for _, c in fs])
        r = np.array([c[3] for _, c in fs])
        return lambda x: np.clip(np.interp(x, t, u), -1, 1) * .7, lambda x: np.interp(x, t, r)
    except (OSError, KeyError, ValueError, IndexError):
        return lambda x: np.zeros_like(x), lambda x: np.full_like(x, .08)


def centelha(p, num, P, d=D, ini=0.0, nivel=-19, toque=-13):
    """O som da centelha: um brilho de vidro no ar que acompanha a posição dela na tela, e o toque ao pousar no V."""
    lado, _ = trajeto(num)
    t = tempo(max(.3, P + .5 - ini))
    r = p.rng
    x = np.zeros(len(t))
    for f, a in ((1760, 1), (2217.5, .55), (2637, .7), (3520, .45), (4435, .25), (5274, .2)):
        lfo = .5 + .5 * np.sin(2 * np.pi * (r.uniform(4, 9) * t + r.uniform(0, 1)) + 2.5 * np.sin(2 * np.pi * r.uniform(.3, .8) * t))
        x += a * lfo ** 2 * np.sin(2 * np.pi * f * t * (1 + r.uniform(-.0008, .0008)) + r.uniform(0, 6))
    ar = nuvem(len(t) / SR, lambda f, q: banda(f, 7200, .7), r, False)[:, 0]
    x = x / np.abs(x).max() + .5 * ar[:len(x)]
    u = (t + ini) / P
    x *= np.clip(u, 0, 1) ** 1.7 * np.where(u > 1, np.exp(-(u - 1) * P / .12), 1) * janela(len(t), .15, .1)
    p.som(ini, x, nivel, lado, .5)
    p.som(P, sino(1760, 2.2), toque, lado, .55)
    p.som(P, sino(hz('E7'), 1.4), toque - 5, lado, .6)
    p.som(P + d, sino(1760, 1.2), toque - 9, lado, .6)


def vento(p, nivel=-22, centro=480, semi=1.0, ini=0.0, dur=None, rev=.1):
    """Vento: um sopro que muda de altura e de força devagar."""
    dur = dur or p.dur + 1.2 - ini
    r = p.rng
    a, b, c = r.uniform(0, 6, 3)

    def fn(f, t):
        g = .55 + .3 * np.sin(2 * np.pi * .23 * t + a) + .22 * np.sin(2 * np.pi * .61 * t + b)
        return banda(f, centro * 2 ** (semi * (g - .5) + .2 * np.sin(2 * np.pi * .9 * t + c)), .75) * g ** 1.5 + .05 * banda(f, 5200, .8) * g ** 2
    x = nuvem(dur, fn, r)
    p.som(ini, x * janela(len(x), .5, .6)[:, None], nivel, 0, rev)


def passaro(rng, f=3800, silabas=4):
    """Um passarinho: sílabas curtas que escorregam de altura."""
    out = []
    for _ in range(silabas):
        d = rng.uniform(.05, .11)
        t = tempo(d)
        f0, f1 = f * rng.uniform(.85, 1.15), f * rng.uniform(.9, 1.45)
        fr = f0 + (f1 - f0) * (t / d) + f * .05 * np.sin(2 * np.pi * rng.uniform(28, 45) * t)
        out += [np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.sin(np.pi * t / d) ** 1.3, np.zeros(int(rng.uniform(.02, .07) * SR))]
    return np.concatenate(out)


def grilos(p, nivel=-27, f=4300, ini=0.0):
    t = tempo(p.dur + 1.2 - ini)
    y = np.zeros((len(t), 2))
    for k, (ff, r, lado) in enumerate(((f, 2.1, .2), (f * 1.07, 1.7, .8), (f * .94, 2.6, .55))):
        fase = (t * r + k * .37) % 1
        liga = np.clip(np.sin(np.pi * np.clip(fase / .42, 0, 1)), 0, 1) ** .5 * (fase < .42)
        x = np.sin(2 * np.pi * ff * t) * (.5 - .5 * np.cos(2 * np.pi * 52 * t)) * liga
        y += x[:, None] * np.array([1 - lado, lado])
    p.som(ini, y * janela(len(t), .4, .5)[:, None], nivel, 0, .15)


def subida(p, t0, t1, nivel=-13, f0=300, f1=5200, rev=.25):
    """Ar que cresce até um ponto e corta: prepara o pouso."""
    d = t1 - t0
    x = nuvem(d, lambda f, t: banda(f, f0 * (f1 / f0) ** (t / d), .9) * (t / d) ** 2.4, p.rng)
    p.som(t0, x * janela(len(x), .02, .012)[:, None], nivel, 0, rev)


def baque(p, t, nivel=-9, f0=120, f1=48, queda=.45, rev=.12):
    p.som(t, grave(f0, f1, queda * 2.2, queda, .045), nivel, 0, rev)


def prato(p, t, nivel=-14, peca=49, kit='bat48', rev=.3):
    p.voz(kit, nivel, 0, rev).nota(t, peca, 2.5, 92)


def zumbido(dur, f=120, liga=((0, 1),)):
    """Reator ou neon: harmônicos da rede elétrica. liga = [(instante, volume), ...]."""
    t = tempo(dur)
    x = sum(np.sin(2 * np.pi * f * k * t + k) / k ** .8 for k in (1, 2, 3, 5, 8, 13, 21))
    g = np.zeros(len(t))
    for a, v in liga:
        g[t >= a] = v
    return x * filtro(g, 'low', 160, 1)


MACIO = lambda x: filtro(x, 'low', 3400, 1)              # tira o brilho áspero das notas agudas


# ------------------------------------------------------------------ os vinte arranjos
def v01(p, P):
    """Orquestra que amanhece: cordas graves, trompas e um acorde de Lá maior que abre no pouso."""
    g = lambda k: P + k * D
    cordas, baixo = p.voz(49, -8, 0, .4), p.voz(43, -6, 0, .25)
    for k, ns, n in ((-16, 'B2 F#3 D4 A4', 4), (-12, 'G2 D3 B3 F#4 A4', 4), (-8, 'F#2 D3 A3 E4 F#4', 4), (-4, 'E2 E3 A3 D4 E4', 4), (0, 'A2 E3 A3 C#4 E4 B4', 11)):
        cordas.acorde(g(k), ns, n * D + .12, 66 + max(0, k + 16) * 2)
        baixo.nota(g(k), {-16: 'B1', -12: 'G1', -8: 'F#1', -4: 'E1', 0: 'A1'}[k], n * D, 88)
    p.voz(42, -7, -.25, .35).linha((g(-14), 'F#3', 2 * D, 80), (g(-12), 'B3', 3 * D, 84), (g(-9), 'A3', D, 80), (g(-8), 'D4', 2 * D, 88), (g(-6), 'E4', 2 * D, 92), (g(-4), 'F#4', 1.9 * D, 98))
    assina(p.voz(60, 0, -.1, .38), P, oitava=-1, fim=2.3)
    assina(p.voz(48, -2, .1, .38), P, fim=2.3)
    assina(p.voz(56, -4, .2, .4), P, fim=2.0, vel=(80, 84, 100, 104))
    assina(p.voz(9, -10, .25, .5), P)
    p.voz(52, -12, 0, .5).acorde(g(-8), 'A3 D4 F#4', 4 * D, 70).acorde(g(-4), 'A3 D4 E4', 4 * D, 84).acorde(g(0), 'A3 C#4 E4 A4', 2.4, 96)
    harpa = p.voz(46, -9, -.3, .45)
    harpa.acorde(g(-2.6), 'A2 B2 E3 F#3 A3 B3 E4 F#4 A4 B4 E5 F#5 A5 B5 E6'.split(), 1.6, 84, .046)
    harpa.linha(*[(g(-16 + 2 * i), n, .9, 66) for i, n in enumerate(('B3', 'F#4', 'D4', 'B4', 'A3', 'F#4', 'E4', 'B4'))])
    timp = p.voz(47, -8, .15, .35)
    for i in range(22):
        timp.nota(g(-4) + i * .05, 'A2', .06, 26 + i * 3.4)
    timp.nota(P, 'A2', 1.5, 118)
    prato(p, P, -11, 49)
    baque(p, P, -6, 95, 42, .8)
    subida(p, g(-5), P, -15, 400, 6000)
    vento(p, -19, 420, 1.2)
    p.som(0, graos(P, lambda t: 900 * (.4 + .6 * np.sin(1.7 * t + 1) ** 2), p.rng, (3500, 9000)), -30, 0, .05)
    centelha(p, 1, P)


def v02(p, P):
    """Violão, contrabaixo e vibrafone de café da manhã."""
    g = lambda k: P + k * D
    vio, bx = p.voz(24, -5, -.25, .2), p.voz(32, -7, 0, .1)
    for k0, ns in ((-9, 'B3 G3 D4 G3'), (-5, 'A3 E3 D4 G3 B3')):
        for i, n in enumerate(ns.split()):
            vio.nota(g(k0 + i), n, .5, 82 - 10 * (i % 2))
    vio.nota(g(-9), 'G2', 1.1, 88).nota(g(-5), 'A2', 1.2, 88)
    vio.acorde(P, 'D3 A3 C#4 F#4', 1.9, 88, .016)
    vio.linha(*[(g(k), n, .8, 66) for k, n in ((2, 'E4'), (3, 'A3'), (4, 'C#4'), (5, 'F#4'), (6, 'E4'), (7, 'A3'))])
    bx.linha((g(-9), 'G2', 1.0), (g(-6), 'D2', .25), (g(-5), 'A2', .8), (g(-2), 'E2', .5), (P, 'D2', 1.9, 100))
    mar = p.voz(12, -10, .35, .25)
    mar.linha(*[(g(k), n, .2, 74) for k, n in ((-8, 'D5'), (-6.5, 'B4'), (-5.5, 'D5'), (-4, 'E5'), (-2.5, 'D5'), (-1.5, 'B4'), (1.5, 'E5'), (2, 'F#5'))])
    assina(p.voz(11, 0, .05, .3), P)
    assina(p.voz(73, -5, .2, .35), P, so=(2, 3), fim=1.5, vel=(0, 0, 78, 84))
    p.voz(49, -14, 0, .35).acorde(g(-5), 'G3 B3 E4', 5 * D, 60).acorde(P, 'A3 C#4 F#4', 2.2, 70)
    ch = p.voz('bat40', -17, .3, .1)
    for k in range(-18, 13):
        ch.nota(g(k / 2), 70, .05, 78 if k % 4 == 2 else 48)
    p.som(.34, gota(430, .3), -11, .3, .25)
    p.som(.50, gota(620, .2), -17, .4, .25)
    for t, f, s, l, n in ((.12, 3900, 5, -.7, -20), (1.15, 4600, 3, .75, -23), (1.95, 3600, 4, -.5, -22), (3.55, 4300, 5, .6, -22)):
        p.som(t, passaro(p.rng, f, s), n, l, .5)
    centelha(p, 2, P, ini=.3)


def v03(p, P):
    """Pulso de redação: cordas em semicolcheias, tambores e metais, com os tipos de chumbo batendo em onda."""
    g = lambda k: P + k * D
    cel, pz, pia = p.voz(48, -7, -.2, .18), p.voz(45, -9, .25, .18), p.voz(0, -7, 0, .15)
    des = {-10: 'F#3 C#4 A3 C#4', -6: 'D3 A3 F#3 A3', -2: 'E3 B3 A3 B3'}
    for k in range(-20, 0):
        ac = 'F#3 C#4 A3 C#4' if k < -12 else 'D3 A3 F#3 A3' if k < -4 else 'E3 B3 A3 B3'
        n = ac.split()[k % 4]
        cel.nota(g(k / 2), n, .09, 74 + 16 * (k % 4 == 0) + max(0, k + 12))
        pz.nota(g(k / 2), N(n) + 12, .1, 70 + 14 * (k % 4 == 0))
    for k, n in ((-10, 'F#1'), (-8, 'F#1'), (-6, 'D1'), (-4, 'D1'), (-2, 'E1'), (-1, 'E1')):
        pia.nota(g(k), n, .45, 104).nota(g(k), N(n) + 12, .45, 96)
    pia.acorde(P, 'A1 A2 E3 A3', 1.7, 116)
    tb = p.voz(116, -5, 0, .25)
    for k, v in ((-10, 96), (-8.5, 70), (-8, 96), (-6, 104), (-4.5, 74), (-4, 104), (-2, 112), (-1, 90), (-.5, 100), (0, 124), (1, 104)):
        tb.nota(g(k), 'E2' if k != 1 else 'A1', .5, v)
    assina(p.voz(61, 0, 0, .28), P, fim=1.3, vel=(100, 104, 118, 114), curta=.8)
    assina(p.voz(56, -4, .2, .3), P, fim=1.3, vel=(96, 100, 114, 110), curta=.8)
    assina(p.voz(13, -10, -.2, .3), P)
    p.voz(57, -6, -.15, .28).acorde(P, 'A2 E3 A3 C#4', D * .9, 112).acorde(g(1), 'A2 E3 A3 B3 E4', 1.25, 112)
    prato(p, P, -11, 57)
    p.voz(49, -10, 0, .35).acorde(P, 'A2 E3 A3 E4', D, 92).acorde(g(1), 'A2 E3 A3 E4 B4', 1.9, 92)
    baque(p, P, -5, 130, 46, .6)
    maq = p.voz('bat48', -14, .3, .12)
    for k in range(-20, 0):
        maq.nota(g(k / 2), 42, .04, 80 if k % 2 == 0 else 52)
    r = p.rng
    for t in np.sort(np.concatenate([r.uniform(0, 1.5, 16), 1.62 + r.triangular(0, .25, 1.0, 46)])):      # os tipos sobem e batem em onda
        p.som(t, sino(r.uniform(1700, 4200), .16, ((1, 1, 1), (2.32, .7, .6), (4.1, .4, .35))) + .6 * np.pad(estalo(r, 2600, .02), (0, 1 << 14))[:int(.16 * SR)], r.uniform(-27, -20), r.uniform(-.8, .8), .2)
    p.som(1.5, vulto(r, .75, 160, 900, .7), -13, 0, .2)
    p.som(2.02, sino(310, 1.3, ((1, 1, 1), (1.58, .8, .7), (2.41, .7, .5), (3.77, .5, .35), (5.9, .3, .2))), -13, 0, .3)
    subida(p, g(-3), P, -14)
    centelha(p, 3, P)


def v04(p, P):
    """Batida de arquibancada nos quiques da centelha, refletores ligando e guitarras em quintas."""
    r, g = p.rng, lambda k: P + k * D
    q = (0, .52, 1.04, 1.58)
    bumbo, pal = p.voz('bat16', -2, 0, .28), p.voz('bat16', -7, 0, .4)
    tom = p.voz(116, -4, 0, .3)
    for i, t in enumerate(q):
        bumbo.nota(t, 36, .4, 112).nota(t, 41, .4, 100)
        tom.nota(t, 'A1', .5, 104)
        baque(p, t, -7, 150, 50, .28)
        for s in range(3):
            pal.nota(t + .26 + s * .011, 39, .2, 96 - 8 * s)
    for i in range(6):
        bumbo.nota(P - (6 - i) * D / 2, (38, 38, 45, 45, 41, 41)[i], .2, 84 + 6 * i)
    bumbo.nota(P, 36, .6, 124).nota(g(1), 36, .6, 116).nota(g(1), 38, .5, 108)
    prato(p, P, -8, 49, 'bat16')
    prato(p, g(1), -11, 57, 'bat16')
    gt, gt2, bx = p.voz(30, -8, -.45, .2), p.voz(29, -8, .45, .2), p.voz(34 if False else 33, -7, 0, .1)
    for v in (gt, gt2):
        for t, ns, d in ((q[0], 'D2 A2 D3', .42), (q[1], 'D2 A2 D3', .42), (q[2], 'B1 F#2 B2', .42), (q[3], 'G2 D3 G3', .38), (g(-1.5), 'E2 B2 E3', .36), (P, 'A2 E3 A3', D * .85), (g(1), 'A2 E3 A3', 1.35)):
            v.acorde(t, ns, d, 100)
    for t, n, d in ((q[0], 'D2', .4), (q[1], 'D2', .4), (q[2], 'B1', .4), (q[3], 'G1', .35), (g(-1.5), 'E1', .35), (P, 'A1', D * .8), (g(1), 'A1', 1.35)):
        bx.nota(t, n, d, 108)
    assina(p.voz(61, 0, 0, .28), P, fim=1.35, vel=(104, 108, 120, 118), curta=.85)
    assina(p.voz(56, -4, .15, .3), P, fim=1.35, vel=(100, 104, 118, 116), curta=.85)
    assina(p.voz(29, -5, -.1, .25), P, fim=1.35)
    for t, l in ((.25, -.7), (.55, .7), (.85, -.5), (1.1, .5)):                                       # refletores: contator e reator
        p.som(t, np.pad(estalo(r, 1300, .05), (0, 2000)) + .9 * grave(190, 72, .5, .10)[:len(estalo(r, 1300, .05)) + 2000], -11, l, .5)
        p.som(t + .02, zumbido(.55, 120, ((0, .4), (.06, .1), (.12, 1))) * janela(int(.55 * SR), .001, .4), -22, l, .3)
    a, b = r.uniform(0, 6, 2)

    def torcida(f, t):
        g_ = .30 + .70 * np.clip(t / P, 0, 1) ** 2.2 + 1.1 * np.exp(-np.clip(t - P, 0, 9) / 1.1) * (t > P)
        g_ = g_ * (1 + .16 * np.sin(2 * np.pi * .9 * t + a) + .10 * np.sin(2 * np.pi * 2.3 * t + b))
        return (banda(f, 560, .45) + .7 * banda(f, 1150, .35) + .35 * banda(f, 2600, .5) + .10 * banda(f, 6000, .8)) * g_
    p.som(0, nuvem(p.dur + 1.2, torcida, r), -13, 0, .3)
    subida(p, g(-3), P, -15)
    centelha(p, 4, P, toque=-14)


def v05(p, P):
    """Chuva no vidro: cada letra escrita com o dedo toca uma nota; quando o sol é desenhado, a frase volta aberta."""
    r = p.rng
    ep, cel = p.voz(4, -3, -.1, .35), p.voz(8, -7, .2, .45)
    letras = [.85 + .30 * i + .10 for i in range(4)]
    for t, n in zip(letras, NOTAS):
        ep.nota(t, n, .32 if n != 'A5' else 1.0, 82)
        cel.nota(t, N(n) + 12, .3, 60)
    p.voz(89, -9, 0, .4).acorde(.02, 'G2 D3 F#3 B3', 2.6, 70).acorde(P - 2 * D, 'E3 G3 B3 D4', 2 * D, 74).acorde(P, 'D3 A3 E4 F#4', 1.9, 88)
    p.voz(32, -8, 0, .15).linha((letras[0], 'G1', 1.1, 80), (P - 2 * D, 'A1', .5, 84), (P, 'D2', 1.8, 96))
    harpa = p.voz(46, -9, -.3, .4)
    harpa.linha(*[(t, n, .9, 64) for t, n in ((.12, 'D4'), (.38, 'F#4'), (.62, 'B4'), (2.15, 'E4'), (2.28, 'A4'), (2.41, 'B4'), (2.54, 'D5'))])
    harpa.acorde(P, 'D3 A3 E4 F#4 A4 E5', 1.7, 84, .03)
    assina(p.voz(11, 0, .05, .35), P)
    assina(p.voz(48, -6, 0, .4), P, fim=1.5)
    assina(cel, P, oitava=1, vel=(56, 60, 80, 78))
    # chuva, trovão distante e pingos
    p.som(0, nuvem(p.dur + 1.2, lambda f, t: (banda(f, 5200, .9) + .5 * banda(f, 1100, .7)) * (1 - .55 * np.clip((t - 2.6) / 1.4, 0, 1)), r), -19, 0, .1)
    p.som(0, graos(p.dur, lambda t: 70 * (1 - .7 * np.clip((t - 2.6) / 1.4, 0, 1)), r, (1500, 5200), .003), -21, 0, .2)
    for t in r.uniform(0, p.dur - .4, 13):
        p.som(t, gota(r.uniform(700, 1700), r.uniform(.09, .2)), r.uniform(-27, -21), r.uniform(-.8, .8), .35)
    p.som(0, nuvem(2.6, lambda f, t: (banda(f, 62, .6) + .35 * banda(f, 170, .7)) * (np.exp(-t / .8) * (1 + .7 * np.sin(2 * np.pi * 3.1 * t) * np.sin(2 * np.pi * 1.3 * t))), r) * janela(int(2.6 * SR), .12, .5)[:, None], -13, -.2, .3)

    def dedo(d, f0, f1):                                  # atrito do dedo no vidro molhado
        t = tempo(d)
        f = f0 + (f1 - f0) * np.sin(np.pi * t / d) + 60 * np.sin(2 * np.pi * 31 * t)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (.35 + .65 * np.sin(2 * np.pi * 47 * t) ** 2) + .55 * filtro(r.standard_normal(len(t)), 'band', (900, 4200))
        return x * janela(len(t), .03, .05)
    for i in range(4):
        p.som(.85 + .30 * i, dedo(.25, 640 + 40 * i, 900 + 60 * i), -23, -.4 + .27 * i, .2)
    p.som(2.15, dedo(.5, 760, 1000), -24, lambda t: np.interp(t, (2.15, 2.65), (-.5, .5)), .2)
    p.som(2.72, dedo(.3, 900, 1250), -23, .1, .2)
    subida(p, 2.6, P, -17, 500, 7000)
    centelha(p, 5, P, ini=2.6)


def v06(p, P):
    """Cantina: contrabaixo andando, vassourinha, sanfona em acordes curtos e clarinete."""
    r = p.rng
    g = lambda k: P + k * D
    sw = lambda k: P + (math.floor(k) + (k % 1) * 1.28) * D          # balanço: a metade do tempo atrasa um pouco
    bx, snf, pz = p.voz(32, -4, 0, .1), p.voz(21, -9, .3, .2), p.voz(45, -6, -.3, .22)
    bx.linha(*[(g(k), n, .42, 100) for k, n in ((-11, 'E2'), (-10, 'G2'), (-8, 'A2'), (-6, 'C#3'), (-4, 'B2'), (-3, 'G2'), (-2, 'E2'), (-1, 'A1'))], (P, 'D2', 1.5, 108))
    for k, ns in ((-11, 'G3 B3 D4'), (-9, 'G3 B3 D4'), (-7, 'G3 C#4 E4'), (-5, 'G3 C#4 F#4'), (-3, 'G3 B3 D4')):
        snf.acorde(g(k), ns, .13, 86)
    snf.acorde(P, 'F#3 C#4 E4', D * .8, 92).acorde(g(1), 'F#3 B3 E4', 1.2, 90)
    pz.linha(*[(sw(k), n, .15, v) for k, n, v in ((-11, 'B4', 88), (-10, 'D5', 80), (-9, 'E5', 88), (-8, 'C#5', 92), (-7, 'E5', 80), (-6, 'G5', 90), (-5, 'F#5', 84), (-4, 'D5', 90), (-3, 'B4', 84))])
    pz.acorde(g(1), 'D4 A4 F#5', .2, 104)
    assina(p.voz(71, 0, 0, .25, MACIO), P, fim=1.25)
    assina(p.voz(11, -2, .2, .3), P)
    esc = p.voz('bat40', -11, .1, .15)
    for k in range(-11, 6):
        esc.nota(g(k), 51 if k % 2 else 42, .1, 84 if k % 2 else 64)
        if k % 2:
            esc.nota(sw(k + .5), 51, .1, 58)
        if k in (-9, -5, -1, 1):
            esc.nota(g(k), 38, .1, 84)
    p.som(0, graos(1.9, lambda t: 2600 * np.clip(1 - t / 1.85, 0, 1) ** .7, r, (2600, 9000)), -20, -.2, .1)        # farinha peneirada
    p.som(0, nuvem(1.9, lambda f, t: banda(f, 6800, .8) * np.clip(1 - t / 1.8, 0, 1), r), -25, -.2, .1)
    p.som(1.88, vulto(r, .5, 350, 1500, .45), -17, .2, .2)
    p.som(2.55, np.pad(estalo(r, 700, .05), (0, 9000)) * .7 + grave(170, 80, .3, .10)[:len(estalo(r, 700, .05)) + 9000], -9, .4, .2)
    p.som(2.56, nuvem(.5, lambda f, t: banda(f, 4200, .9) * np.exp(-t / .12), r), -19, .4, .15)
    p.som(2.62, filtro(nuvem(.66, lambda f, t: banda(f, 420, .7) * (1 - t / .66), r), 'low', 1400), -20, .2, .1)
    for t, f, l in ((.30, 2350, .7), (1.42, 1870, -.7)):
        p.som(t, sino(f, .9, ((1, 1, 1), (2.7, .5, .5), (5.1, .3, .3))), -21, l, .35)
    centelha(p, 6, P, ini=.9)


def v07(p, P):
    """Noite de estreia: lâmpadas subindo em escala, cordas, harpa e uma cadência de cinema."""
    r = p.rng
    g = lambda k: P + k * D
    cor = p.voz(49, -5, 0, .42)
    for k, ns, n, v in ((-9, 'G2 D3 B3 F#4', 3, 74), (-6, 'G2 D3 A#3 E4', 3, 82), (-3, 'A2 D3 A3 F#4', 2.9, 92), (0, 'A2 E3 G3 C#4 E4', .95, 104), (1, 'D2 A2 F#3 D4 F#4 A4', 7, 104)):
        cor.acorde(g(k), ns, n * D + .06, v)
    p.voz(43, -5, 0, .25).linha((g(-9), 'G1', 3 * D), (g(-6), 'G1', 3 * D), (g(-3), 'A1', 3 * D), (P, 'A1', D), (g(1), 'D2', 1.9, 108))
    p.voz(44, -11, .2, .35).acorde(g(-6), 'E4 A#4', 3 * D, 70).acorde(g(-3), 'F#4 A4 D5', 3 * D, 92)
    p.voz(40, -6, -.2, .4).linha((g(-9), 'D5', 2 * D, 84), (g(-7), 'B4', D, 80), (g(-6), 'A#4', 2 * D, 88), (g(-4), 'G4', D, 82), (g(-3), 'F#4', .95 * D, 92))
    assina(p.voz(48, 0, 0, .4), P, fim=1.6, vel=(100, 106, 120, 118))
    assina(p.voz(61, -3, .1, .35), P, fim=1.6, vel=(92, 98, 114, 112))
    assina(p.voz(9, -10, .3, .5), P)
    p.voz(57, -9, -.2, .3).acorde(P, 'A2 E3 G3', D * .9, 106).acorde(g(1), 'D3 A3 D4 F#4', 1.5, 108)
    p.voz(46, -7, -.35, .45).acorde(g(-2), 'A2 B2 E3 A3 B3 E4 A4 B4 E5 A5 B5 E6'.split(), 1.4, 90, .046)
    esc = 'D5 E5 F#5 G5 A5 A#5 C#6 D6 E6 F#6 A6 A6'.split()
    lam = p.voz(8, -10, .25, .45)
    for i in range(23):                                     # uma nota a cada punhado de lâmpadas
        lam.nota(.25 + 1.9 * i / 22, esc[int(i / 22 * 11)], .08, 62 + i)
    for i in range(60):
        p.som(.25 + 1.9 * i / 59, estalo(r, r.uniform(3200, 5200), .008), -27, -.6 + 1.2 * i / 59, .15)
    p.som(1.5, zumbido(1.3, 120, ((0, 1), (.16, .15), (.25, 1))) * janela(int(1.3 * SR), .002, .7), -21, 0, .2)
    p.som(1.5, estalo(r, 1900, .04), -14, 0, .3)
    timp = p.voz(47, -7, 0, .35)
    for i in range(12):
        timp.nota(g(-2) + i * .046, 'A2', .06, 40 + 5 * i)
    timp.nota(P, 'A2', .4, 112).nota(g(1), 'D2', 1.4, 122)
    prato(p, P, -9, 49)
    prato(p, g(1), -13, 57)
    baque(p, g(1), -7, 100, 44, .7)
    subida(p, g(-4), P, -15)
    centelha(p, 7, P)


def v08(p, P):
    """A chapa ressoa: dois tons puros desenham a areia, a batida quebra e os grãos formam o nome."""
    r, g, TQ = p.rng, lambda k: P + k * D, 2.05
    t = tempo(TQ + .25)
    f = np.where(t < .75, 110.0, 110 * 2 ** (np.clip((t - .75) / .16, 0, 1) * 7 / 12))
    f = np.where(t > 1.55, f * 2 ** (np.clip((t - 1.55) / .5, 0, 1) * 5 / 12), f)
    fase = 2 * np.pi * np.cumsum(f) / SR
    tom = (np.sin(fase) + .45 * np.sin(2 * fase + .3) + .22 * np.sin(3 * fase) + .12 * np.sin(5 * fase)) * (.62 + .38 * np.sin(2 * np.pi * np.cumsum(9 + 9 * np.clip((t - 1.2) / .8, 0, 1)) / SR))
    p.som(0, tom * janela(len(t), .12, .22) * (.55 + .45 * np.clip(t / TQ, 0, 1)), -6, 0, .15)
    p.som(0, np.sin(fase * 4) * janela(len(t), .3, .2) * np.clip(t / TQ, 0, 1) ** 2, -17, 0, .3)
    bat, est = p.voz('bat25', -3, 0, .12), p.voz('bat25', -8, .1, .2)
    for i, tt in enumerate((0, .55, 1.10, 1.60)):
        bat.nota(tt, 36, .3, 108)
    tt, dt = 1.10, .1375
    while tt < TQ - .03:                                   # rufo que acelera até a pancada
        est.nota(tt, 38, .06, 52 + 58 * (tt - 1.1) / .95)
        tt += dt
        dt = max(.045, dt * .87)
    for k in range(int(TQ / .1375)):
        est.nota(k * .1375, 42, .04, 74 if k % 4 == 2 else 44)
    bat.nota(TQ, 36, .6, 127)
    p.som(TQ, grave(170, 41, 1.5, .85, .06), -2, 0, .15)
    prato(p, TQ, -11, 49, 'bat25')
    sint, plk, sub = p.voz(62, 0, 0, .25), p.voz(98, -7, .2, .4), p.voz(38, -3, 0, .05)
    assina(sint, P, fim=1.1, vel=(100, 104, 118, 114), curta=.8)
    assina(plk, P, oitava=1)
    p.voz(63, -7, -.2, .3).acorde(P, 'E3 G#3 D4 F#4', D * .8, 108).acorde(g(1), 'A3 C#4 E4 F#4 B4', 1.2, 108)
    sub.linha((g(-2), 'E1', D * .8, 104), (g(-1), 'E1', D * .8, 104), (P, 'E1', D * .8, 116), (g(1), 'A1', 1.2, 118))
    for k in (-2, 0, 1):
        bat.nota(g(k), 36, .3, 118)
    est.nota(g(-1), 39, .2, 108)
    est.nota(g(1), 39, .3, 112)
    for k in (2, 2.5, 3, 4, 4.5, 5):
        est.nota(g(k), 42, .05, 60)
    p.som(.75, graos(.75, lambda t: 5200 * np.sin(np.pi * t / .75) ** .7, r, (2200, 9500), .003), -15, 0, .1)      # a areia corre na chapa
    p.som(TQ, graos(1.3, lambda t: 7000 * np.exp(-t / .5), r, (2000, 9500), .003), -13, 0, .1)
    centelha(p, 8, P, ini=TQ)


def v09(p, P):
    """Viola caipira de dez cordas (síntese de corda dedilhada), sanfona em terças, triângulo e vento no trigal."""
    r = p.rng
    g = lambda k: P + k * D

    def viola(t, n, d=1.6, forca_=1.0, pan=-.15):          # cada ordem tem duas cordas, as graves em oitava
        f = hz(n)
        for k, (ff, a) in enumerate(((f * 1.0012, 1), (f * (2 if f < 200 else 1) * .9988, .8))):
            x = corda(ff, d, .85, .9965 if f > 220 else .998, r, .16)
            violas.append((t + k * .007, x * forca_ * a, pan))
    violas = []
    for k, n, v in ((-10, 'A2', 1), (-9.5, 'E4', .6), (-9, 'C#4', .7), (-8.5, 'E4', .6), (-8, 'A3', .8), (-7.5, 'E4', .6), (-7, 'C#4', .7), (-6.5, 'B3', .6), (-6, 'D3', 1), (-5.5, 'F#4', .6), (-5, 'D4', .7),
                    (-4.5, 'F#4', .6), (-4, 'E3', 1), (-3.5, 'G#4', .6), (-3, 'E4', .7), (-2.5, 'B3', .6)):
        viola(g(k), n, 1.3, v)
    for i, n in enumerate(('A2', 'E3', 'A3', 'C#4', 'E4', 'A4')):
        viola(g(1) + i * .017, n, 2.6, .8)
    for i, n in enumerate(('A2', 'E3', 'A3', 'C#4')):
        viola(P + i * .014, n, .5, .75)
    x = np.zeros((p.n, 2))
    for t, y, pan in violas:
        i = int(max(0, t) * SR)
        y = y[:p.n - i]
        x[i:i + len(y)] += y[:, None] * np.array([1 - max(0, pan), 1 + min(0, pan)])
    p.som(0, filtro(x, 'high', 75), -3, 0, .16)
    mel = np.zeros((p.n, 2))
    for k, n in enumerate(NOTAS):
        for ff, a, l in ((hz(n) * 1.0012, 1, .9), (hz(n) * .9988, .85, 1)):
            y = corda(ff, 2.4 if k == 3 else D + .03, .9, .997, r, .14)
            y *= janela(len(y), 0, .04)
            i = int((P + (k - 2) * D) * SR)
            y = y[:p.n - i]
            mel[i:i + len(y)] += y[:, None] * a * np.array([l, 1])
    p.som(0, mel, 0, 0, .25)
    snf = p.voz(21, -4, .25, .25)
    assina(snf, P, fim=1.5)
    for (k, n) in zip((-2, -1, 0, 1), ('F#4', 'B4', 'A4', 'C#5')):
        snf.nota(g(k), n, D if k < 1 else 1.5, 84)
    p.voz(21, -11, .3, .25).acorde(g(-6), 'A3 D4 F#4', 2 * D * .97, 76).acorde(g(-4), 'G#3 B3 E4', 2 * D * .97, 80)
    p.voz(32, -6, 0, .1).linha((g(-10), 'A1', .5), (g(-8.5), 'E2', .3), (g(-8), 'A1', .5), (g(-6), 'D2', .5), (g(-4.5), 'D2', .2), (g(-4), 'E2', .5), (g(-2), 'E1', .45), (P, 'A1', .25, 104), (g(1), 'A1', 1.4, 108))
    tri, zab = p.voz('bat', -14, .45, .3), p.voz('bat48', -7, 0, .2)
    for k in range(-20, 6):
        tri.nota(g(k / 2), 81 if k % 4 == 2 else 80, .2, 84 if k % 4 == 2 else 58)
    for k, v in ((-10, 104), (-8.5, 80), (-8, 96), (-6, 104), (-4.5, 80), (-4, 96), (-2, 108), (-.5, 92), (0, 118), (1, 108)):
        zab.nota(g(k), 36, .4, v)
    vento(p, -20, 900, .9)
    p.som(0, nuvem(p.dur + 1.2, lambda f, t: banda(f, 4600, .8) * (.45 + .4 * np.sin(2 * np.pi * .34 * t + 1) + .2 * np.sin(2 * np.pi * .9 * t)) ** 2, r), -24, 0, .1)
    p.som(.35, passaro(r, 2900, 3), -23, .7, .5)
    p.som(3.7, passaro(r, 3100, 4), -24, -.7, .5)
    centelha(p, 9, P)


def v10(p, P):
    """Bossa que começa debaixo d'água: tudo abafado até a centelha saltar em 0,95 s."""
    r, g, TS = p.rng, lambda k: P + k * D, .95

    def emerge(x):                                         # filtro que abre quando a câmera e a centelha saem da água
        t = np.arange(len(x)) / SR
        k = np.clip((t - TS + .06) / .22, 0, 1)[:, None] ** 1.5
        return filtro(x, 'low', 420, 4) * 1.5 * (1 - k) + x * k
    vio = p.voz(24, -4, -.2, .2, emerge)
    for k0, ns, b in ((-10, 'F#3 B3 C#4 E4', 'D2'), (-6, 'E3 A3 C#4 E4', 'F#2'), (-4, 'F#3 A3 D4 F#4', 'B1')):
        for k, v in ((0, 84), (1.5, 74), (3, 80)):
            if k0 + k < -2 and (k0 != -6 or k < 2) and (k0 != -4 or k < 2):
                vio.acorde(g(k0 + k), ns, .30, v, .008)
        vio.nota(g(k0), b, .7, 84)
    vio.acorde(g(-2), 'E2 A3 B3 D4 F#4', .5, 84, .01).acorde(P, 'E2 D3 G#3 C#4 F#4', D, 92, .012).acorde(g(1), 'A2 G#3 C#4 E4 B4', 1.7, 94, .02)
    p.voz(35, -6, 0, .1, emerge).linha((g(-10), 'D2', .9), (g(-6), 'F#2', .45), (g(-4), 'B1', .5), (g(-2), 'E2', .5), (g(-.5), 'B1', .12), (P, 'E2', .25, 104), (g(1), 'A1', 1.6, 106))
    assina(p.voz(73, 0, .1, .35), P, fim=1.5)
    assina(p.voz(11, -3, -.05, .35), P)
    p.voz(89, -11, 0, .4, emerge).acorde(0, 'D3 A3 C#4 F#4', 1.1, 84).acorde(g(-6), 'E3 A3 C#4', 1.8 * D, 70).acorde(g(-4), 'D3 F#3 A3', 1.8 * D, 72).acorde(g(-2), 'D3 F#3 B3', 2 * D, 74).acorde(g(1), 'E3 G#3 C#4 E4', 1.8, 82)
    gan, aro = p.voz('bat', -16, .35, .1, emerge), p.voz('bat40', -12, -.1, .2, emerge)
    for k in range(-14, 11):
        gan.nota(g(k / 2), 69, .05, 80 if k % 2 else 52)
    for k in (-6, -4.5, -3, -1.5, 0):
        aro.nota(g(k), 37, .1, 84)
    onda = lambda c, l: nuvem(p.dur + 1.2, lambda f, t: (banda(f, c, 1.0) + .5 * banda(f, 3800, 1.0)) * (.35 + .65 * np.exp(-(((t - 1.05) / .5) ** 2)) + .8 * np.exp(-(((t - l) / .8) ** 2))) * (t > .75), r)
    p.som(0, onda(700, 3.6), -17, 0, .15, emerge)
    p.som(0, nuvem(1.2, lambda f, t: banda(f, 190, .9) * np.clip(1.15 - t, 0, 1), r) * janela(int(1.2 * SR), .1, .3)[:, None], -14, 0, .2)          # o mundo abafado do fundo
    for t in r.uniform(.03, .85, 14):
        p.som(t, gota(r.uniform(260, 700), r.uniform(.08, .2)), r.uniform(-22, -15), r.uniform(-.2, .8), .4)
    p.som(TS - .02, nuvem(1.0, lambda f, t: (banda(f, 1500, 1.2) + .8 * banda(f, 5200, .9)) * np.where(t < .02, t / .02, np.exp(-(t - .02) / .17)), r), -8, .45, .25)
    baque(p, TS, -14, 160, 70, .18)
    for t in TS + .35 + r.exponential(.28, 22):
        p.som(t, gota(r.uniform(900, 2400), r.uniform(.05, .12)), r.uniform(-27, -20), r.uniform(.0, .9), .3)
    centelha(p, 10, P, ini=TS)


def v11(p, P):
    """Relojoaria: o balanço marca três tiques por segundo e a música inteira anda nessa engrenagem."""
    r, d = p.rng, 1 / 3
    g = lambda k: P + k * d
    for k in range(-9, 6):                                 # tique e taque da roda do balanço
        for f, a, dt in ((3600 if k % 2 else 2700, 0, 0), (5200, -5, .013)):
            p.som(g(k) + dt, estalo(r, f, .012), -13 + a, -.35 if k % 2 else .35, .25)
        p.som(g(k), sino(2093 if k % 2 else 1661, .18, ((1, 1, 1), (2.9, .5, .4))), -23, 0, .3)
    cx, mar, pz, bx = p.voz(10, -5, .25, .35), p.voz(12, -6, -.3, .2), p.voz(45, -7, .1, .22), p.voz(0, -7, 0, .15)
    har = {-9: 'F#3 C#4 E4 A4', -6: 'D3 A3 C#4 F#4', -3: 'E3 B3 D4 G#4'}
    for k0, ns in har.items():
        ns = ns.split()
        for i in range(12):                                # engrenagem de quatro dentes contra a de três
            t = g(k0 + i / 4)
            if t < P - .02:
                mar.nota(t, ns[(i * 3) % 4], .12, 90 if i % 4 == 0 else 66)
                if i % 3 == 0:
                    cx.nota(t, N(ns[(i // 3 + 1) % 4]) + 12, .3, 82)
        bx.nota(g(k0), N(ns[0]) - 24, .5, 98).nota(g(k0), N(ns[0]) - 12, .5, 92).nota(g(k0 + 1.5), N(ns[0]) - 12, .25, 76)
        pz.nota(g(k0 + 1), N(ns[1]) - 12, .1, 90).nota(g(k0 + 2), N(ns[2]) - 12, .1, 90)
    cx.acorde(P, 'E5 A5', .5, 84).acorde(g(1), 'B4 E5 C#6', 1.4, 86, .03)
    bx.acorde(P, 'A1 A2 E3', .3, 112).acorde(g(1), 'A1 A2 E3 A3', 1.5, 112)
    assina(p.voz(11, 0, 0, .3), P, d, fim=1.4)
    assina(p.voz(9, -8, .15, .4), P, d)
    assina(p.voz(48, -5, 0, .3), P, d, fim=1.3, curta=.5)
    p.voz(49, -10, 0, .4).acorde(g(-3), 'E3 B3 D4', 3 * d, 74).acorde(P, 'A2 E3 A3 C#4', d, 88).acorde(g(1), 'A2 E3 B3 C#4 E4', 1.5, 90)
    for t in np.arange(.05, P - .1, d / 4):                # catraca
        p.som(t, estalo(r, 1700, .006), -26, -.6, .1)
    metal_ = ((1, 1, 1), (1.47, .8, .8), (2.09, .7, .6), (2.56, .5, .5), (3.9, .4, .3), (6.3, .3, .2))
    p.som(P, sino(440, 2.0, metal_), -9, 0, .35)
    baque(p, P, -7, 140, 55, .4)
    p.som(P, estalo(r, 1100, .06), -13, 0, .25)
    tb = p.voz(116, -8, 0, .25)
    for k in (-9, -6, -3, 0):
        tb.nota(g(k), 'A1' if k == 0 else 'D2', .5, 104 if k == 0 else 84)
    subida(p, g(-2), P, -17)
    centelha(p, 11, P, d)


def v12(p, P):
    """Folhas que brotam em kalimba e marimba; cada flor abre com um sininho."""
    r = p.rng
    g = lambda k: P + k * D
    kal, mar, fl = p.voz(108, -4, -.3, .3), p.voz(12, -7, .3, .25), p.voz(73, -5, .1, .4)
    seq = {-11: 'D4 A4 F#4 A4', -7: 'G3 D4 B3 D4', -3: 'A3 E4 C#4 E4'}
    for k0, ns in seq.items():
        for i in range(8 if k0 > -11 else 8):
            t = g(k0 + i / 2)
            if t < P - .02 and t >= 0:
                n = ns.split()[i % 4]
                kal.nota(t, n, .13, 88 if i % 4 == 0 else 68)
                if i % 2:
                    mar.nota(t, N(n) + 12, .12, 60 + 2 * max(0, k0 + 11))
    p.voz(32, -4, 0, .12).linha((g(-11), 'D2', .9), (g(-7), 'G1', .9), (g(-3), 'A1', .75), (P, 'A1', .25, 100), (g(1), 'D2', 1.4, 106))
    p.voz(49, -8, 0, .4).acorde(g(-7), 'G2 D3 B3 F#4', 4 * D, 62).acorde(g(-3), 'A2 E3 C#4 F#4', 3 * D, 78).acorde(P, 'A2 E3 A3 C#4', D, 92).acorde(g(1), 'D3 A3 E4 F#4', 1.6, 94)
    fl.linha((g(-7), 'B4', 1.4 * D, 76), (g(-5.5), 'D5', 1.4 * D, 80), (g(-4), 'F#5', .9 * D, 84), (g(-3), 'E5', .95 * D, 86))
    assina(fl, P, fim=1.4)
    assina(p.voz(11, -1, 0, .35), P)
    assina(p.voz(48, -5, 0, .4), P, fim=1.4)
    kal.acorde(g(1), 'D4 A4 E5 F#5', .5, 92, .03)
    p.voz(46, -9, -.3, .45).acorde(g(-1.6), 'A3 B3 E4 F#4 A4 B4 E5 F#5 A5'.split(), 1.2, 78, .048)
    sin_ = p.voz(9, -14, .1, .5)
    pent = ('F#5', 'A5', 'B5', 'D6', 'E6', 'F#6')
    for t in np.sort(1.55 + 1.45 * r.beta(1.4, 1.0, 17)):  # flores, encaixadas na grade da música
        sin_.nota(P + round((t - P) / (D / 2)) * D / 2, pent[r.integers(6)], .4, r.integers(52, 84))
    p.som(.6, graos(2.2, lambda t: 1500 * np.sin(np.pi * np.clip(t / 2.1, 0, 1)) ** 1.2, r, (1800, 7500), .006), -20, lambda t: np.interp(t, (.7, 2.6), (-.6, .4)), .15)
    p.som(.6, nuvem(2.3, lambda f, t: banda(f, 4200, .9) * np.sin(np.pi * np.clip(t / 2.3, 0, 1)) ** 1.5 * (.7 + .3 * np.sin(2 * np.pi * 7 * t)), r), -23, 0, .15)
    for t, f, s, l, n in ((.15, 3300, 4, .7, -23), (1.35, 4400, 3, -.8, -25), (3.65, 3700, 5, .6, -23)):
        p.som(t, passaro(r, f, s), n, l, .6)
    vento(p, -27, 700, .8)
    centelha(p, 12, P)


def v13(p, P):
    """Brinquedo: as quatro letras de madeira caem no vagão tocando a assinatura e a centelha fecha a cadência."""
    r = p.rng
    cai = [.95 + .27 * i + .262 for i in range(4)]         # instante em que cada letra encosta no vagão
    h = .27
    g = lambda k: cai[0] + k * h
    tuba, uk, pno, pn2 = p.voz(58, -4, -.1, .15), p.voz(24, -8, .35, .15), p.voz(10, -2, .1, .3), p.voz(10, -4, .1, .35)
    pno.mono = True
    tuba.linha(*[(g(k), n, .17, 96) for k, n in ((-4, 'A1'), (-2, 'E2'), (0, 'D2'), (2, 'E2'), (4, 'E1'))], (P, 'E2', .2, 112), (P + D, 'A1', .55, 116))
    for k, ns in ((-3, 'E4 A4 C#5'), (-1, 'E4 A4 C#5'), (1, 'F#4 A4 D5'), (3, 'E4 G#4 B4'), (3.6, 'E4 G#4 B4')):
        uk.acorde(g(k), ns, .12, 88, .008)
    uk.acorde(P, 'E4 G#4 D5', .2, 100, .01).acorde(P + D, 'E4 A4 C#5 A5', .9, 104, .016)
    for t, n in zip(cai, NOTAS):
        pno.nota(t, n, .35, 104)
    pn2.acorde(P, 'G#5 B5', .25, 100).acorde(P + D, 'A5 C#6 E6', 1.2, 106)
    pn2.linha(*[(P + D + h * k, n, .5, v) for k, n, v in ((2, 'E5', 84), (3, 'A5', 80), (4, 'C#6', 78), (5, 'E6', 74), (6, 'A6', 66))])
    p.voz(49, -10, 0, .35).acorde(P, 'E3 G#3 D4', D, 84).acorde(P + D, 'A2 E3 A3 C#4 B4', 1.9, 88)
    cel = p.voz(8, 0, -.05, .3)
    cel.mono = True
    for t, n in zip(cai, NOTAS):
        cel.nota(t, n, .3, 104)
    cel.linha((P, 'B5', .25, 100), (P + D, 'A5', 1.1, 108))
    oca = p.voz(79, -5, .2, .3)
    oca.linha((g(-4), 'E5', h * .8, 78), (g(-3), 'C#5', h * .4, 74), (g(-2.5), 'D5', h * .4, 74), (g(-2), 'E5', h * .8, 80), (g(-1), 'A5', h * .7, 84), (P, 'B5', D * .8, 92), (P + D, 'A5', 1.5, 96))
    pal = p.voz('bat', -8, .2, .2)
    for k in range(-4, 5):
        pal.nota(g(k), 77 if k % 2 == 0 else 76, .1, 84 if k % 2 == 0 else 66)
    pal.nota(P, 76, .1, 100).nota(P + D, 76, .1, 104)
    cx = p.voz('bat40', -13, 0, .15)
    for k in (-3, -1, 1, 3):
        cx.nota(g(k), 38, .1, 84)
    for i, t in enumerate(cai):                            # madeira batendo em madeira
        for dt, a in ((0, 0), (.262, -9), (.393, -15)):
            x = sum(np.sin(2 * np.pi * f_ * tempo(.16)) * env(int(.16 * SR), .001, q) * w for f_, w, q in ((250 + 30 * i, 1, .07), (610 + 60 * i, .6, .04), (1340, .35, .02)))
            p.som(t + dt, x + .35 * np.pad(estalo(r, 1500, .02), (0, 1 << 14))[:len(x)], -8 + a, -.45 + .3 * i, .2)
    n = int(1.9 * SR)                                       # rodinhas de madeira
    t = np.arange(n) / SR
    v = np.clip(1 - t / 1.75, 0, 1) ** 1.3
    rod = nuvem(1.9, lambda f, q: banda(f, 210, .9) + .4 * banda(f, 900, .8), r)[:n] * (v * (.6 + .4 * np.sin(2 * np.pi * np.cumsum(3 + 11 * v) / SR)))[:, None]
    p.som(0, rod, -13, -.3, .1)
    for tt in (.55, 1.15, 1.75):
        q = tempo(.22)
        p.som(tt, np.sin(2 * np.pi * np.cumsum(330 + 240 * q / .22) / SR) * env(len(q), .003, .13), -13, lambda s: np.interp(s, (.5, 1.8), (-.4, .3)), .3)
    for tt in np.sort(r.uniform(.4, 3.4, 11)):               # bolinhas de gude
        p.som(tt, sino(r.uniform(2700, 4300), .12, ((1, 1, 1), (2.3, .5, .5))), r.uniform(-27, -21), r.uniform(-.8, .8), .25)
    centelha(p, 13, P, toque=-15)


def v14(p, P):
    """Ateliê: papel deslizando, jazz de câmara com clarinete, pizzicato e vassourinha."""
    r = p.rng
    g = lambda k: P + k * D
    bx, vib, pz = p.voz(32, -5, 0, .1), p.voz(11, -7, .25, .3), p.voz(45, -6, -.3, .2)
    ac = ((-10, 'A1', 'G#3 C#4 E4'), (-8, 'F#1', 'A#3 E4 G4'), (-6, 'B1', 'A3 D4 F#4'), (-4, 'E2', 'G#3 D4 F#4'), (-2, 'E2', 'A3 D4 F#4'), (0, 'E1', 'G#3 D4 F#4'), (1, 'A1', 'F#3 B3 C#4 E4'))
    for k, b, ns in ac:
        bx.nota(g(k), b, .4 if k < 1 else 1.7, 100)
        if k < 0:
            bx.nota(g(k + 1), N(b) + 7, .3, 84)
            vib.acorde(g(k + .5), ns, .24, 78)
        else:
            vib.acorde(g(k), ns, .3 if k < 1 else 1.8, 88)
    cl = p.voz(71, 0, -.05, .28, MACIO)
    cl.linha((g(-9.5), 'E4', .4 * D, 78), (g(-9), 'G#4', .9 * D, 84), (g(-8), 'G4', .9 * D, 82), (g(-7), 'E4', .45 * D, 78), (g(-6.5), 'C#4', .45 * D, 78), (g(-6), 'D4', 1.4 * D, 84), (g(-4.5), 'F#4', .45 * D, 76), (g(-4), 'G#4', 1.6 * D, 82))
    assina(cl, P, fim=1.6)
    assina(p.voz(48, -6, .1, .35), P, fim=1.7)
    for i, n in enumerate(('E4', 'A4', 'C#5', 'E5')):       # as letras se levantam
        pz.nota(.95 + .16 * i + .19, n, .15, 100)
        p.som(.95 + .16 * i, nuvem(.30, lambda f, t: banda(f, 2600, 1.1) * np.sin(np.pi * np.clip(t / .3, 0, 1)) ** 2 * (1 + .6 * np.sin(2 * np.pi * 38 * t)), r), -16, -.4 + .27 * i, .15)
        p.som(.95 + .16 * i + .20, estalo(r, 1200, .04), -17, -.4 + .27 * i, .2)
    pz.acorde(g(1), 'A3 E4 C#5', .2, 104)
    esc = p.voz('bat40', -12, .1, .15)
    for k in range(-10, 7):
        esc.nota(g(k), 42 if k % 2 == 0 else 51, .1, 60 if k % 2 == 0 else 80)
        if k % 2 and k < 2:
            esc.nota(g(k), 38, .1, 74).nota(g(k + .64), 51, .1, 56)
    for i, (t, l) in enumerate(((0, .7), (.05, -.7), (.10, .6), (.15, -.6), (.20, .5))):                                       # folhas entrando pelos lados
        p.som(t, nuvem(.85, lambda f, q: banda(f, 3400 - 350 * i, 1.0) * np.exp(-q / .28) * (1 + .5 * np.sin(2 * np.pi * (23 + 5 * i) * q)), r) * janela(int(.85 * SR), .04, .2)[:, None], -17 - i, l, .12)
    p.som(1.55, vulto(r, .35, 900, 3800, .5), -20, 0, .2)
    for t in np.arange(.3, 3.6, .285):                       # asas de papel
        p.som(t, estalo(r, 2400, .03, 1.2), -27, r.uniform(-.6, .6), .2)
    centelha(p, 14, P)


def v15(p, P):
    """A TV velha esquenta e toca uma orquestra pequena e abafada; quando a luz sai do vidro, o som abre inteiro."""
    r, g, TS = p.rng, lambda k: P + k * D, 1.85

    def tv(x):                                             # alto-falante antigo até a centelha atravessar o vidro
        t = np.arange(len(x)) / SR
        m = x.mean(1)
        pos_ = np.arange(len(x)) + SR * (.0011 * np.sin(2 * np.pi * .9 * t) + .00010 * np.sin(2 * np.pi * 7.3 * t))
        m = np.interp(pos_, np.arange(len(x)), m)
        m = np.tanh(filtro(filtro(m, 'high', 380, 2), 'low', 2900, 3) * 5) / 4
        liga = np.clip((t - .42) / .35, 0, 1)
        k = np.clip((t - TS) / .30, 0, 1)[:, None] ** 1.4
        return (m * liga)[:, None] * 1.15 * (1 - k) + x * k
    cor, org, pno = p.voz(49, -6, 0, .35, tv), p.voz(17, -14, -.2, .25, tv), p.voz(0, -7, .2, .2, tv)
    for k, ns, n in ((-10, 'D3 A3 B3 F#4', 2), (-8, 'D#3 A3 C4 F#4', 2), (-6, 'E3 G3 B3 D4', 3), (-3, 'A2 E3 G3 B3', 2.9), (0, 'A2 G3 C#4 F#4', 1), (1, 'D3 A3 B3 E4 F#4', 6)):
        cor.acorde(g(k), ns, n * D + .05, 80 + 3 * max(0, k + 6))
        org.acorde(g(k), ns.split()[1:], n * D, 74)
        pno.acorde(g(k), ns, .5, 78, .012)
    p.voz(32, -7, 0, .1, tv).linha((g(-10), 'D2', .5), (g(-8), 'D#2', .5), (g(-6), 'E2', .5), (g(-4), 'B1', .25), (g(-3), 'A1', .5), (g(-1), 'E2', .25), (P, 'A1', .25, 104), (g(1), 'D2', 1.4, 106))
    p.voz(71, -5, -.1, .3, tv).linha((g(-9), 'F#5', .9 * D, 84), (g(-8), 'F#5', D, 84), (g(-7), 'A5', .9 * D, 88), (g(-6), 'G5', 1.4 * D, 88), (g(-4.5), 'E5', .45 * D, 80), (g(-4), 'D5', .9 * D, 82), (g(-3), 'B4', .9 * D, 84))
    assina(p.voz(48, 0, 0, .4), P, fim=1.5, vel=(98, 102, 116, 112))
    assina(p.voz(11, -4, .15, .35), P)
    assina(p.voz(60, -6, -.15, .35), P, oitava=-1, fim=1.4)
    p.voz(46, -11, .3, .45).acorde(TS, 'E3 G3 B3 D4 E4 G4 B4 D5'.split(), .45, 84, .032)
    esc = p.voz('bat40', -13, 0, .15, tv)
    for k in range(-10, 7):
        esc.nota(g(k), 42 if k % 2 == 0 else 38, .1, 70)
    # ligar o aparelho: chave, pancada do transformador, estalo da estática e chuvisco
    p.som(.08, estalo(r, 1500, .03), -8, 0, .15)
    baque(p, .10, -10, 100, 55, .22)
    p.som(.10, nuvem(2.1, lambda f, t: (banda(f, 3000, 1.0) + .4 * banda(f, 900, .8)) * (1.6 * np.exp(-t / .12) + .5 * np.clip(1.95 - t, 0, 1.5) / 1.5), r).mean(1) * janela(int(2.1 * SR), .002, .2), -17, 0, .1)
    t = tempo(1.7)
    p.som(.12, np.sin(2 * np.pi * np.cumsum(7800 * (1 - .5 * np.exp(-t / .09))) / SR) * janela(len(t), .05, .4), -34, 0, .05)
    p.som(.15, zumbido(1.8, 60) * janela(int(1.8 * SR), .2, .4), -23, 0, .05)
    p.som(TS - .05, vulto(r, .7, 500, 4200, .25), -15, 0, .4)
    centelha(p, 15, P, ini=TS)


def v16(p, P):
    """Estúdio de rádio: piano elétrico, contrabaixo acústico e vassourinha, com o letreiro de néon acendendo."""
    r = p.rng
    g = lambda k: P + k * D
    ep, bx = p.voz(4, -4, -.15, .25), p.voz(32, -4, 0, .1)
    for k, ns, n in ((-10, 'F#3 A3 C#4 E4', 3.6), (-6, 'E3 G#3 B3 E4', 1.9), (-4, 'D3 F#3 A3 C#4', 1.9), (-2, 'D3 F#3 A3 B3', 1.8), (0, 'D3 G#3 C#4 F#4', .9), (1, 'C#3 G#3 B3 E4', 6)):
        ep.acorde(g(k), ns, n * D, 84, .009)
    ep.acorde(g(-8.5), 'A3 C#4 E4', .2, 66).nota(g(-7), 'A4', .2, 72).nota(g(-6.5), 'G#4', .25, 70)
    bx.linha((g(-10), 'D2', .75), (g(-7.5), 'A2', .2, 80), (g(-7), 'D2', .25), (g(-6), 'C#2', .5), (g(-4), 'B1', .5), (g(-2), 'E2', .45), (g(-.5), 'D2', .12, 76), (P, 'E2', .24, 108), (g(1), 'A1', 1.5, 108))
    assina(p.voz(26, 0, .15, .28), P, fim=1.4)
    assina(p.voz(11, -4, .3, .35), P)
    assina(p.voz(73, -8, -.1, .4), P, fim=1.2)
    p.voz(49, -13, 0, .4).acorde(g(-6), 'E3 B3 E4', 2 * D, 64).acorde(g(-4), 'F#3 A3 B3', 4 * D, 70).acorde(g(1), 'E3 G#3 C#4', 1.6, 78)
    esc = p.voz('bat40', -9, .1, .15)
    for k in range(-10, 7):
        esc.nota(g(k), 42, .08, 74 if k % 2 == 0 else 56)
        if k % 4 == 0 and k < 1:
            esc.nota(g(k), 38, .1, 90)
        if k % 4 == 2 or k in (-3, 0, 1):
            esc.nota(g(k), 36, .2, 90)
        esc.nota(g(k + .6), 42, .05, 40)
    p.som(1.55, estalo(r, 2600, .02), -14, .55, .3)          # o letreiro NO AR
    p.som(1.55, zumbido(2.6, 120, ((0, 1), (.05, .1), (.10, .8), (.14, .2), (.19, 1))) * janela(int(2.6 * SR), .001, 1.4), -23, .55, .2)
    p.som(.42, sino(2480, .7, ((1, 1, 1), (2.6, .5, .5), (4.9, .3, .3))), -20, .7, .35)
    p.som(0, nuvem(p.dur + 1, lambda f, t: banda(f, 420, 1.2) + 0 * t, r), -32, 0, .05)
    centelha(p, 16, P)


def v17(p, P):
    """Cidade de madrugada: batida lenta, piano elétrico, trompete com surdina e janelas que acendem em sininhos."""
    r, d = p.rng, .35
    g = lambda k: P + k * d
    ep, bx = p.voz(5, -5, -.2, .35), p.voz(35, -4, 0, .1)
    ep.acorde(g(-9), 'F#3 A3 C#4 E4 G#4', 3.8 * d, 78, .014).acorde(g(-5), 'D3 A3 C#4 E4 F#4', 2.9 * d, 82, .014).acorde(g(-2), 'E3 A3 B3 F#4', 1.9 * d, 82, .012)
    ep.acorde(P, 'D3 A3 E4 F#4', .95 * d, 90, .012).acorde(g(1), 'F#3 A3 C#4 E4 B4', 1.5, 88, .02)
    bx.linha((g(-9), 'F#1', 1.0), (g(-6), 'E2', .28), (g(-5), 'D2', .8), (g(-2), 'E1', .6), (P, 'D2', .32, 106), (g(1), 'F#1', 1.4, 108))
    assina(p.voz(59, 0, .05, .42), P, d, fim=1.3, vel=(88, 92, 104, 100))
    assina(p.voz(11, -6, .25, .45), P, d)
    p.voz(89, -11, 0, .45).acorde(.02, 'F#2 C#3 A3', 1.4, 70).acorde(g(-5), 'D3 A3 F#4', 2.9 * d, 70).acorde(g(-2), 'E3 B3 F#4', 1.9 * d, 74).acorde(P, 'D3 A3 F#4', .8 * d, 80).acorde(g(1), 'F#2 C#3 A3 E4', 1.5, 84)
    bat = p.voz('bat8', -6, 0, .18)
    for k, pc, v in ((-9, 36, 104), (-7, 38, 92), (-6.5, 36, 76), (-5, 36, 104), (-3, 38, 94), (-2.5, 36, 80), (-2, 36, 96), (-1, 38, 84), (0, 36, 112), (1, 38, 100), (1, 36, 100)):
        bat.nota(g(k), pc, .2, v)
    hh = p.voz('bat8', -15, .25, .12)
    for k in range(-18, 10):
        hh.nota(g(k / 2 + (.09 if k % 2 else 0)), 42, .05, 74 if k % 2 == 0 else 50)
    jan, esc = p.voz(98, -13, .1, .55), ('F#5', 'A5', 'B5', 'C#6', 'E6', 'F#6', 'A6')
    for t in 1.0 + 2.0 * r.beta(1.7, 1.6, 26):               # janelas acendendo
        jan.nota(P + round((t - P) / (d / 4)) * d / 4, esc[r.integers(7)], .3, r.integers(44, 78))
    p.som(2.3, estalo(r, 2300, .02), -17, 0, .3)
    p.som(2.3, zumbido(1.8, 120, ((0, 1), (.18, .2), (.26, 1))) * janela(int(1.8 * SR), .001, 1.0), -26, 0, .25)
    p.som(0, nuvem(p.dur + 1.2, lambda f, t: banda(f, 130, .9) + .12 * banda(f, 900, .9) * (1 + .6 * np.sin(2 * np.pi * .4 * t)), r), -20, 0, .15)          # a cidade ao longe
    for t, l0, l1 in ((.1, -.9, .6), (1.9, .9, -.6)):
        p.som(t, vulto(r, 1.8, 220, 620, .5), -24, lambda s, t=t, l0=l0, l1=l1: np.interp(s, (t, t + 1.8), (l0, l1)), .3)
    p.som(0, graos(p.dur + .8, 16, r, (900, 5200), .002), -26, 0, .05)
    centelha(p, 17, P, d)


def v18(p, P):
    """Relógio de sol: a sombra passa pelas treze horas tocando uma escala na harpa; no pouso, o sino."""
    r = p.rng
    g = lambda k: P + k * D
    suave = lambda x: x * x * (3 - 2 * x)
    xs = np.linspace(0, 1, 2001)
    esc = 'D4 E4 F#4 A4 B4 D5 E5 F#5 E5 D5 B4 A4 F#4'.split()
    harpa, cel = p.voz(46, -4, -.1, .45), p.voz(8, -12, .2, .5)
    for i, n in enumerate(esc):                               # a hora em que a sombra cruza cada número
        t = 2.7 * np.interp((i + .35) / 13, suave(xs), xs)
        harpa.nota(t, n, .9, 92 - 2 * abs(i - 6))
        cel.nota(t, N(n) + 12, .5, 62)
        p.som(t, estalo(r, 2100, .012), -20, -.7 + 1.4 * i / 12, .35)
    cor = p.voz(49, -7, 0, .42)
    for k, ns, n, v in ((-12, 'D3 A3 F#4', 4, 66), (-8, 'D3 G3 B3', 3, 74), (-5, 'D3 A3 E4', 3, 82), (-2, 'D3 G3 B3 E4', 2, 90), (0, 'D3 A3 C#4 E4', 1, 100), (1, 'D3 A3 D4 F#4', 6, 102)):
        cor.acorde(g(k), ns, n * D + .08, v)
    p.voz(42, -10, 0, .35).acorde(g(-12), 'D2 A2 D3', 9.9 * D, 70).acorde(g(-2), 'D2 G2 D3', 1.9 * D, 84).acorde(P, 'D2 A2 D3', 1.8, 96)
    p.voz(43, -6, 0, .25).linha((g(-12), 'D2', 4 * D), (g(-8), 'D2', 3 * D), (g(-5), 'D2', 3 * D), (g(-2), 'D2', 2 * D), (P, 'D2', 1.9, 108))
    assina(p.voz(60, 0, -.1, .4), P, oitava=-1, fim=1.5, vel=(96, 100, 114, 110))
    assina(p.voz(48, -3, .1, .4), P, fim=1.5)
    assina(p.voz(14, -5, 0, .5), P, vel=(84, 88, 104, 100))
    timp = p.voz(47, -8, 0, .35)
    for i in range(12):
        timp.nota(g(-2) + i * .046, 'D2', .06, 34 + 5 * i)
    timp.nota(P, 'D2', 1.4, 116)
    sinao = ((.5, .6, 1.2), (1, 1, 1), (1.19, .7, .8), (1.5, .45, .6), (2.0, .6, .5), (2.52, .35, .35), (3.01, .3, .25), (4.17, .2, .15))
    p.som(P, sino(hz('D4'), 3.0, sinao, .004), -6, 0, .4)
    prato(p, P, -16, 49)
    vento(p, -22, 420, 1.0)
    subida(p, g(-4), P, -17)
    centelha(p, 18, P)


def v19(p, P):
    """Festa em família: guizos, celesta, coro e sinos, sem citar nenhuma canção conhecida."""
    r = p.rng
    g = lambda k: P + k * D
    ac = ((-11, 'D3 A3 D4 F#4', 3), (-8, 'B2 F#3 B3 D4', 2), (-6, 'G2 D3 G3 B3', 2), (-4, 'E3 G3 B3 D4', 2), (-2, 'A2 E3 G3 D4', 1.95), (0, 'A2 E3 G3 C#4', .95), (1, 'D3 A3 D4 E4 F#4', 7))
    cor, coro, cel = p.voz(48, -9, 0, .4), p.voz(52, -13, 0, .5), p.voz(8, -8, .25, .4)
    for k, ns, n in ac:
        v = 74 + 2 * max(0, k + 11)
        cor.acorde(g(k), ns, n * D + .05, v)
        if k >= -6:
            coro.acorde(g(k), [N(x) + (12 if N(x) < 55 else 0) for x in ns.split()], n * D + .08, v)
        t2 = [N(x) + 24 for x in ns.split()]
        for i in range(int(round(n * 2)) if k < 0 else 0):
            cel.nota(g(k + i / 2), t2[(i * 2 + i // 2) % len(t2)], .10, 82 if i % 2 == 0 else 66)
    p.voz(43, -7, 0, .2).linha((g(-11), 'D2', 3 * D), (g(-8), 'B1', 2 * D), (g(-6), 'G1', 2 * D), (g(-4), 'E1', 2 * D), (g(-2), 'A1', 2 * D), (P, 'A1', D), (g(1), 'D2', 1.9, 106))
    assina(p.voz(48, 0, 0, .4), P, fim=1.8, vel=(100, 104, 118, 116))
    assina(p.voz(60, -4, -.15, .4), P, oitava=-1, fim=1.8)
    assina(p.voz(9, -5, .2, .45), P)
    assina(p.voz(56, -4, .15, .4), P, fim=1.7, vel=(90, 94, 106, 106))
    assina(p.voz(14, -6, 0, .5), P, vel=(80, 84, 104, 104))
    gl = p.voz(9, -12, -.3, .5)
    for i, n in enumerate('D5 E5 F#5 A5 B5 D6 E6 F#6 A6 B6'.split()):          # o pisca-pisca acende atrás da centelha
        gl.nota(.10 + .19 * i, n, .4, 66)

    def guizo():                                             # um punhado de sininhos
        t = tempo(.16)
        x = sum(np.sin(2 * np.pi * r.uniform(5200, 9800) * t + r.uniform(0, 6)) * env(len(t), .0008, r.uniform(.03, .09)) for _ in range(14))
        return x + .5 * filtro(r.standard_normal(len(t)), 'high', 7000) * env(len(t), .0008, .03) * 3
    for k in range(-22, 17):
        if g(k / 2) > 0:
            p.som(g(k / 2), guizo(), (-17 if k % 2 == 0 else -22) - max(0, k - 2) * .8, .3, .15)
    esc = p.voz('bat40', -14, 0, .15)
    for k in range(-11, 1):
        esc.nota(g(k), 38, .1, 80 if k % 2 == 0 else 50)
    timp = p.voz(47, -9, 0, .35)
    for i in range(12):
        timp.nota(g(-2) + i * .046, 'A2', .06, 34 + 5 * i)
    timp.nota(P, 'A2', .3, 108).nota(g(1), 'D2', 1.4, 118)
    sinao = ((.5, .5, 1.2), (1, 1, 1), (1.19, .5, .8), (1.5, .4, .6), (2.0, .6, .5), (2.52, .3, .35), (3.01, .25, .25))
    for k, n in ((1, 'D5'), (2, 'A4'), (3, 'F#4'), (4, 'D4'), (5, 'A4'), (6, 'D5')):
        p.som(g(k), sino(hz(n), 2.2, sinao, .003), -13 - .7 * k, .4 if k % 2 else -.4, .5)
    prato(p, P, -12, 49)
    p.voz(46, -9, -.35, .45).acorde(g(-2), 'A3 B3 E4 A4 B4 E5 A5 B5 E6 A6'.split(), 1.2, 84, .05)
    centelha(p, 19, P)


def v20(p, P):
    """Despedida: piano e cordas; a mesma assinatura, mais lenta, e a última nota desce para casa enquanto a luz afunda."""
    r, d = p.rng, .42
    pno = p.voz(0, 0, 0, .4)
    pno.acorde(.12, 'G2 D3 B3 F#4', 1.5, 70, .05).linha((.62, 'A4', .5, 66), (.92, 'B4', .8, 70), (1.50, 'F#4', .35, 62))
    pno.acorde(1.75, 'F#2 D3 A3 E4', .75, 74, .035).linha((2.12, 'F#4', .35, 66))
    pno.acorde(P - 2 * d, 'E2 B2 G3', 2 * d, 74, .02)
    fim = ('A4', 'D5', 'C#5', 'A4')
    for k, n in enumerate(fim):
        pno.nota(P + (k - 2) * d if k < 3 else P + 1.5 * d, n, d * 1.05 if k < 2 else 1.4 * d if k == 2 else 3.0, (90, 94, 98, 86)[k])
    pno.acorde(P, 'A2 E3 G3', 1.4 * d, 78, .02).acorde(P + 1.5 * d, 'D2 A2 F#3 D4', 3.2, 78, .06).linha((P + 3.4 * d, 'E4', 1.2, 58), (P + 4.4 * d, 'F#4', 2.0, 54))
    cor = p.voz(49, -7, 0, .5)
    cor.acorde(.2, 'G2 D3 B3', 1.5, 60).acorde(1.75, 'F#2 D3 A3', .75, 66).acorde(P - 2 * d, 'E3 G3 B3', 2 * d, 74).acorde(P, 'A2 E3 G3 C#4', 1.45 * d, 84).acorde(P + 1.5 * d, 'D3 A3 D4 F#4', 3.0, 78)
    assina(p.voz(42, -4, -.2, .45), P, d, oitava=-1, so=(0, 1, 2), notas=fim, vel=(78, 84, 92, 0))
    p.voz(42, -5, -.2, .45).nota(P + 1.5 * d, 'A3', 2.6, 82)
    p.voz(52, -14, 0, .6).acorde(P + 1.5 * d, 'A3 D4 F#4', 2.6, 74)
    p.som(1.15, sino(1760, .9), -20, .1, .6)
    p.som(1.45, sino(2217.5, .9), -22, .1, .6)
    # a água recebe a luz
    p.som(P - .01, nuvem(.9, lambda f, t: (banda(f, 1100, 1.2) + .4 * banda(f, 4600, .9)) * np.where(t < .02, t / .02, np.exp(-(t - .02) / .14)), r), -13, .2, .5)
    p.som(P, gota(300, .42), -11, .2, .5)
    p.som(P + .16, gota(420, .3), -16, .25, .5)
    for t in P + .3 + r.exponential(.45, 12):
        p.som(t, gota(r.uniform(700, 1700), r.uniform(.06, .14)), r.uniform(-28, -22), r.uniform(-.2, .6), .5)
    p.som(0, nuvem(p.dur + 1.2, lambda f, t: banda(f, 520, .9) * (.4 + .35 * np.sin(2 * np.pi * .31 * t + 2) + .2 * np.sin(2 * np.pi * .83 * t)) ** 2, r), -22, 0, .2)
    grilos(p, -29)
    centelha(p, 20, P, ini=1.7, toque=-15)


# ------------------------------------------------------------------ mixagem e pacote
SALA = {1: 2.6, 2: 1.2, 3: 1.5, 4: 2.8, 5: 2.0, 6: .9, 7: 2.3, 8: 1.8, 9: 1.3, 10: 1.6, 11: 1.4, 12: 1.7, 13: .8, 14: 1.0, 15: 1.8, 16: .9, 17: 2.2, 18: 2.8, 19: 2.4, 20: 3.0}
FADES = {1: (.5, .35), 20: (.12, 1.3)}
SAIDA = [os.path.join(AQUI, 'saida')]


def quadros(num):
    return int(round(CLIPES[num][0] * 24))


def compor(num):
    """Monta a pista da vinheta (sem mixar)."""
    dur, P = CLIPES[num]
    p = Pista(quadros(num) / 24, SALA[num], num)
    globals()[f'v{num:02d}'](p, P)
    return p


def gravar(num, saida):
    SAIDA[0] = saida
    p = compor(num)
    ent, sai = FADES.get(num, (.01, .35))
    x = p.mixar(entra=ent, sai=sai)
    n = int(round(quadros(num) / 24 * SR))
    salvar(os.path.join(saida, 'trilha', f'{num:02d}.wav'), x[:n])
    # para o pacote: a cauda continua sobre o preto e morre antes da próxima
    m = int(round((quadros(num) + VAO) / 24 * SR))
    y = x[:m] if num in FADES and FADES[num][1] > 1 else p.cheio[:m] * np.interp(np.arange(m) / SR, (0, n / SR - .15, m / SR), (1, 1, 0))[:, None] ** 1.4
    salvar(os.path.join(saida, 'trilha', 'cauda', f'{num:02d}.wav'), y)
    return num


def pacote(saida):
    from scipy.io import wavfile
    x = [wavfile.read(os.path.join(saida, 'trilha', 'cauda', f'{n:02d}.wav'))[1] for n in sorted(CLIPES)]
    arq = os.path.join(saida, 'trilha', 'pacote.wav')
    wavfile.write(arq, SR, np.concatenate(x))
    return arq


def lista(txt):
    r = []
    for q in str(txt).split(','):
        a, _, b = q.partition('-')
        r += range(int(a), int(b or a) + 1)
    return r


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--cena', default='')
    ap.add_argument('--pacote', action='store_true')
    ap.add_argument('--saida', default=os.path.join(AQUI, 'saida'))
    ap.add_argument('--processos', type=int, default=4)
    a = ap.parse_args()
    if a.cena:
        with ProcessPoolExecutor(a.processos) as ex:
            for n in ex.map(gravar, lista(a.cena), [a.saida] * 99):
                print(f'trilha {n:02d} pronta', flush=True)
    if a.pacote:
        print('pronto:', pacote(a.saida))
