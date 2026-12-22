"""Mixagem: vozes + efeitos + música -> build/mix.wav

Uso: python3 audio/mixar.py   (depois de vozes.py, efeitos.py e musica.py)
A música e os efeitos abaixam sozinhos quando alguém fala, e um limitador segura os picos.
"""
import json

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import lfilter

from comum import BUILD, SR, comprime, est, filt, grava, le, poe, prateleira, reverb, sino, tempo

# volume de cada barramento, em dB
MUSICA, EFEITOS, VOZES = -3.5, -2.5, 0.0
# ajuste de cada fala (dB). O resto fica em 0
FALA = {
    "narrador_chances": 1.5, "narrador_inicio": -1.5, "narrador_titulo": 1.5, "narrador_breve": 2,
    "narrador_rapido": 2, "narrador_forte": 1,
    "dani_oque": 1, "dani_casa": -0.5, "dani_luz": -2, "dani_grito": 0.5,
    "dani_ole": 2.5, "dani_ativar": 2.5, "dani_nao": 1.5, "dani_nao2": 1.5,
    "dani_volta": 1.5, "dani_bora": 1.5,
    "amongo_tchau": 1.5, "amongo_risada2": -4, "amongo_final": -1, "amongo_ha": 1.5,
    "amongo_impossivel": 1.5, "amongo_facil": 1,
}
# ambiente onde a fala acontece: (quanto de sala, tamanho em segundos)
SALA = {
    "dani_casa": (0.3, 2.4), "dani_vez": (0.22, 2.2), "dani_luz": (0.12, 0.7),
    "dani_oque": (0.1, 0.6), "dani_volta": (0.3, 2.6), "dani_grito": (0.2, 1.8),
    "dani_nao2": (0.25, 1.6),
    "amongo_meu": (0.12, 1.0),
}

# respiros antes das pancadas: (início, fim, quanto sobra do som)
SILENCIO = ((35.93, 35.998, 0.0), (100.84, 101.195, 0.35))

_b1, _a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
_b2, _a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]


def lufs(x):
    """volume percebido (só dos trechos que têm som)"""
    y = lfilter(_b2, _a2, lfilter(_b1, _a1, est(x), axis=0), axis=0)
    b = int(0.1 * SR)
    p = np.array([np.sum(np.mean(y[i:i + b] ** 2, 0)) for i in range(0, max(1, len(y) - b), b // 2)])
    p = p[p > p.max() * 0.02]
    return -0.691 + 10 * np.log10(np.mean(p) + 1e-12)


def db(v):
    return 10 ** (v / 20)


def abaixa(chave, quanto, ataque=0.05, solta=0.3, limiar=-38):
    """curva de volume que desce 'quanto' dB enquanto a chave toca"""
    e = np.sqrt(np.maximum(0, uniform_filter1d(np.mean(est(chave) ** 2, 1), int(0.03 * SR))))
    liga = np.clip((20 * np.log10(e + 1e-9) - limiar) / 14, 0, 1)
    liga = maximum_filter1d(liga, int(0.16 * SR))  # segura entre as sílabas
    k = 48
    v = liga[::k]
    a, s = np.exp(-k / (ataque * SR)), np.exp(-k / (solta * SR))
    y = np.empty(len(v))
    q = 0.0
    for i, z in enumerate(v):
        q = a * q + (1 - a) * z if z > q else s * q + (1 - s) * z
        y[i] = q
    g = np.interp(np.arange(len(liga)), np.arange(len(v)) * k, y)
    return db(-quanto * g)[:, None]


def limita(x, teto=0.84, olha=0.004, solta=0.09):
    """limitador que olha um pouquinho para a frente"""
    n = int(olha * SR)
    p = np.maximum(maximum_filter1d(np.abs(x).max(1), 2 * n + 1), 1e-9)
    alvo = np.minimum(1, teto / p)
    k = 24
    v = np.array([alvo[i:i + k].min() for i in range(0, len(alvo), k)])
    s = np.exp(-k / (solta * SR))
    y = np.empty(len(v))
    q = 1.0
    for i, z in enumerate(v):
        q = z if z < q else s * q + (1 - s) * z
        y[i] = q
    g = np.interp(np.arange(len(alvo)), np.arange(len(v)) * k, y)
    g = np.minimum(uniform_filter1d(g, n), 1)
    return np.clip(x * g[:, None], -teto, teto), 20 * np.log10(g.min())


def main():
    T = tempo()
    n = int(T["duracao"] * SR)
    voz = np.zeros((n, 2))
    falas = []
    for v in T["vozes"]:
        x = est(le(BUILD / "vozes" / f"{v['nome']}.wav"))
        x = filt(x, "highpass", 85)
        x = prateleira(sino(x, 3000, 2.0, 0.8), 7500, 1.5, True)  # presença, para entender no alto-falante do tablet
        x = comprime(x, -20, 2.6, 0.006, 0.12)
        x = x * db(-14.5 + FALA.get(v["nome"], 0) - lufs(x))
        falas.append((v, len(x) / SR))
        if v["nome"] in SALA:
            m, d = SALA[v["nome"]]
            x = reverb(x, m, d, 5000, 0.02, 4)
        poe(voz, x, v["t"])
    mus = le(BUILD / "musica.wav")[:n]
    efe = le(BUILD / "efeitos.wav")[:n]
    voz, mus, efe = voz * db(VOZES), mus * db(MUSICA), efe * db(EFEITOS)
    # abre espaço para a voz: a música desce inteira e mais ainda na região das palavras
    g = abaixa(voz, 7.5)
    meio = filt(mus, "bandpass", [900, 4500], 1)
    mus = (mus - meio * (1 - abaixa(voz, 7.0))) * g
    meio = filt(efe, "bandpass", [700, 4500], 1)
    efe = (efe - meio * (1 - abaixa(voz, 5.0))) * abaixa(voz, 4.0)
    # pancadas grandes empurram a música para trás por um instante
    mus = mus * abaixa(efe, 3.5, 0.004, 0.14, -20)
    mix = comprime(mus + efe + voz, -11, 1.8, 0.015, 0.18)
    mix = filt(mix, "highpass", 28)
    # nivela antes do limitador
    mix = mix * db(-13.2 - lufs(mix))
    mix, red = limita(mix)
    for t0, t1, piso in SILENCIO:  # respiros antes das pancadas
        i, j, k = int(t0 * SR), int(t1 * SR), int(0.012 * SR)
        g = np.full(j - i, piso)
        g[:k] = np.linspace(1, piso, k)
        mix[i:j] *= g[:, None]
    f = int(0.35 * SR)
    mix[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5
    for nome, x in (("mix", mix), ("mix_voz", voz), ("mix_musica", mus), ("mix_efeitos", efe)):
        grava(BUILD / f"{nome}.wav", x)
    print(f"build/mix.wav  {lufs(mix):.1f} LUFS  pico {np.abs(mix).max():.2f}  limitador até {red:.1f} dB")
    # relatório: quanto cada fala fica acima do resto, na região das palavras
    fundo = filt(mus + efe, "bandpass", [500, 4500])
    fala = filt(voz, "bandpass", [500, 4500])
    rel = {}
    for v, d in falas:
        a, b = int(v["t"] * SR), min(n, int((v["t"] + d) * SR))
        rel[v["nome"]] = round(float(lufs(fala[a:b]) - lufs(fundo[a:b])), 1)
    print("fala acima do fundo (dB):", " ".join(f"{k} {q}" for k, q in rel.items()))
    (BUILD / "mix.json").write_text(json.dumps(rel, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
