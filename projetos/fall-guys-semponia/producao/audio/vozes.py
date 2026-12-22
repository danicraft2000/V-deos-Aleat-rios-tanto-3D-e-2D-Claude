"""Gera as falas com voz sintética (Kokoro, offline) e dá a cada personagem o seu timbre.

Uso: python3 audio/vozes.py PASTA_DO_MODELO [nome_da_fala ...]
A pasta precisa ter kokoro-v1.0.onnx e voices-v1.0.bin
(https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0).
Saída: build/vozes/NOME.wav (48 kHz) e build/vozes/duracoes.json.
As palavras estranhas ("Fól Gáis", "raqueado", "Amôngo") são de propósito: é assim que a voz pronuncia certo.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

from comum import BUILD, SR, comprime, eco, est, filt, le, norm, prateleira, rampa, reverb, satura, sino, tt

# nome: (personagem, texto, velocidade, opções)
#   estica: fator de alongamento da vogal mais forte | tom: semitons a mais | molho: ajuste do efeito
FALAS = {
    "narrador_inicio": ("narrador", "Era só mais uma noite... em São Paulo.", 0.92, {}),
    "jornal": ("jornal", "Atenção! Plantão urgente! O jogo Fól Gáis está sendo raqueado, agora mesmo!", 1.05, {}),
    "dani_oque": ("dani", "O quê?!", 1.0, {"tom": 1.5}),
    "dani_luz": ("dani", "Ué... acabou a luz?", 1.0, {}),
    "amongo_meu": ("amongo", "O jogo agora é meu! E você vem comigo!", 1.0, {}),
    "amongo_risada": ("amongo", "Rá! Rá! Rá! Rá! Rá! Rá!", 1.1, {}),
    "amongo_risada2": ("amongo", "Rá! Rá! Rá! Rá! Rá! Rá!", 1.3, {"tom": 1}),
    "dani_nao": ("dani", "Não!", 0.9, {"estica": 3.4, "tom": 5, "longe": 0.4, "grito": True}),
    "dani_grito": ("dani", "Aaaaaaaaah!", 0.8, {"estica": 1.5, "tom": 7, "longe": 0.35, "queda": 4, "grito": True}),
    "narrador_chances": ("narrador", "Cinco chances... para voltar pra casa.", 1.02, {}),
    "dani_bora": ("dani", "Bora, gente!", 1.05, {"tom": 1.5}),
    "amongo_ha": ("amongo", "Rá! Rá!", 1.2, {}),
    "amongo_facil": ("amongo", "Muito fácil!", 1.0, {}),
    "dani_ole": ("dani", "Olé!", 0.95, {"tom": 1.5}),
    "dani_ih": ("dani", "Ih, ferrou!", 1.15, {"tom": 1.5}),
    "amongo_tchau": ("amongo", "Tchau, tchau!", 0.95, {}),
    "dani_nao2": ("dani", "Não!", 0.9, {"estica": 2.6, "tom": 4, "longe": 0.45, "grito": True}),
    "dani_casa": ("dani", "Eu só quero voltar pra casa.", 0.86, {"triste": True}),
    "dani_vez": ("dani", "Agora, é a minha vez!", 1.05, {}),
    "dani_modo": ("dani", "Modo cachorro!", 1.08, {"tom": 1, "forte": True}),
    "dani_ativar": ("dani", "Ativar!", 0.95, {"tom": 1, "forte": True, "longe": 0.5}),
    "narrador_ultima": ("narrador", "A última chance.", 0.95, {}),
    "narrador_rapido": ("narrador", "Mais rápido.", 0.92, {}),
    "amongo_impossivel": ("amongo", "Impossível!", 1.05, {"tom": 1}),
    "narrador_forte": ("narrador", "Mais forte!", 0.95, {}),
    "amongo_ei": ("amongo", "Ei! Sai daqui!", 1.05, {"tom": -1}),
    "dani_acabou": ("dani", "Acabou!", 1.0, {"tom": 1, "forte": True, "longe": 0.3}),
    "amongo_nao": ("amongo", "Não!", 0.95, {"estica": 2.6, "tom": 6, "longe": 0.5, "queda": -4}),
    "dani_volta": ("dani", "Eu vou voltar pra casa!", 0.96, {"tom": 1, "forte": True, "longe": 0.3}),
    "narrador_titulo": ("narrador", "Fól Gáis! A Semponía da Temporada! O Filme.", 0.95, {}),
    "narrador_breve": ("narrador", "Em breve!", 0.88, {}),
    "amongo_final": ("amongo", "Rá! Rá! Rá! Rá!", 1.2, {}),
}
VOZ = {"narrador": "pm_santa", "dani": "pm_alex", "amongo": "pm_santa", "jornal": "pf_dora"}


def rubber(x, tempo=1.0, tom=0.0, formante=False):
    if abs(tempo - 1) < 1e-3 and abs(tom) < 1e-3:
        return x
    with tempfile.TemporaryDirectory() as d:
        a, b = pathlib.Path(d) / "a.wav", pathlib.Path(d) / "b.wav"
        sf.write(str(a), x, SR, subtype="FLOAT")
        subprocess.run(["rubberband", "-q", "--fine", "-t", f"{tempo:.4f}", "-p", f"{tom:.4f}", *(["--formant"] if formante else []), str(a), str(b)], check=True, stderr=subprocess.DEVNULL)
        return le(b)


def apara(x, lim=0.012):
    i = np.nonzero(np.abs(x) > lim * np.max(np.abs(x)) / 0.5)[0]
    return rampa(x[max(0, i[0] - int(0.012 * SR)): i[-1] + int(0.05 * SR)], 0.004, 0.03) if len(i) else x


def estica_vogal(x, fator, queda=0.0):
    """alonga só o miolo da vogal mais forte (vira grito) e, se pedir, o tom cai/sobe no fim"""
    e = np.convolve(np.abs(x), np.ones(1200) / 1200, "same")
    c = int(np.argmax(e))
    a = c
    b = c
    while a > 0 and e[a] > 0.72 * e[c]:
        a -= 1
    while b < len(x) - 1 and e[b] > 0.62 * e[c]:
        b += 1
    partes = [x[:a], rubber(x[a:b], fator), x[b:]]
    n = int(0.01 * SR)
    y = partes[0]
    for p in partes[1:]:
        k = min(n, len(y), len(p))
        if k > 1:
            f = np.linspace(0, 1, k)
            y = np.concatenate([y[:-k], y[-k:] * (1 - f) + p[:k] * f, p[k:]])
        else:
            y = np.concatenate([y, p])
    if queda:  # tom desliza (reamostragem com velocidade variável) + tremido de grito
        n = len(y)
        u = np.arange(n) / n
        st = -queda * np.clip((u - 0.25) / 0.75, 0, 1) ** 1.4 + 0.35 * np.sin(2 * np.pi * 6.5 * np.arange(n) / SR)
        pos = np.cumsum(2 ** (st / 12))
        y = np.interp(np.arange(0, pos[-1]), pos, y)
    return y


def limpa(x):
    x = filt(x, "highpass", 75)
    return comprime(norm(x, 0.8), -20, 3.0, 0.004, 0.09)


def timbre(quem, x, o):
    if quem == "narrador":  # voz de trailer: grave, perto do microfone, com sala grande atrás
        x = rubber(x, 1.0, -2.2 + o.get("tom", 0))
        x = limpa(x)
        x = prateleira(x, 150, 5.5)
        x = sino(x, 380, -2.5, 1.1)
        x = sino(x, 3300, 4.0, 0.9)
        x = prateleira(x, 8000, 3.0, True)
        sub = filt(rubber(x, 1.0, -12), "lowpass", 260)
        n = min(len(x), len(sub))
        x = x[:n] + sub[:n] * 0.22
        x = satura(norm(x, 0.8), 1.7)
        return reverb(norm(x, 0.85), 0.2, 2.2, 5200, 0.03, 11)
    if quem == "dani":
        x = rubber(x, 1.0, 1.6 + o.get("tom", 0), o.get("grito", False))
        x = limpa(x)
        x = prateleira(x, 180, 1.5)
        x = sino(x, 2800, 3.5 if o.get("forte") else 2.5, 0.9)
        x = prateleira(x, 8000, 2.5, True)
        if o.get("forte") or o.get("estica"):
            x = satura(norm(x, 0.85), 2.4)
        if o.get("triste"):
            return reverb(norm(x, 0.7), 0.3, 2.8, 4200, 0.02, 12)
        lo = o.get("longe", 0.0)
        y = reverb(norm(x, 0.85), 0.1 + lo * 0.5, 0.9 + lo * 3.2, 6000, 0.012, 13)
        return eco(y, 0.19, 3, 0.4 * lo * 2) if lo > 0.25 else y
    if quem == "amongo":  # grave, com oitava de baixo, metal e um tiquinho de computador
        tom = -3.5 + o.get("tom", 0)
        a = limpa(rubber(x, 1.0, tom))
        b = limpa(rubber(x, 1.0, tom - 12))
        c = limpa(rubber(x, 1.0, tom + 0.35))
        n = min(len(a), len(b), len(c))
        t = np.arange(n) / SR
        anel = a[:n] * np.sin(2 * np.pi * 62 * t)
        m = a[:n] + b[:n] * 0.34 + c[:n] * 0.34 + anel * 0.26
        m = sino(prateleira(m, 160, 3), 2600, 5.5, 0.9)
        m = satura(norm(m, 0.9), 2.2)
        passo = 3  # leve trituração digital
        tri = np.repeat(m[::passo], passo)[:n]
        m = m * 0.86 + np.round(tri * 40) / 40 * 0.14
        e = np.zeros((n, 2))
        k = int(0.011 * SR)
        e[:, 0] = m
        e[k:, 1] = m[: n - k] if n > k else 0
        m2 = est(m) * 0.75 + e * 0.35
        lo = o.get("longe", 0.0)
        y = reverb(norm(m2, 0.85), 0.16 + lo * 0.5, 1.6 + lo * 2, 4600, 0.015, 14)
        return eco(y, 0.17, 3, 0.4 * lo * 2) if lo > 0.25 else y
    if quem == "jornal":  # som de alto-falante de TV
        x = limpa(x)
        x = filt(filt(x, "highpass", 230), "lowpass", 6800)
        x = satura(norm(sino(x, 1700, 5, 0.8), 0.85), 2.0)
        return reverb(norm(x, 0.85), 0.1, 0.45, 5000, 0.006, 15)
    raise KeyError(quem)


def main():
    from kokoro_onnx import Kokoro
    m = pathlib.Path(sys.argv[1])
    so = sys.argv[2:]
    k = Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))
    pasta = BUILD / "vozes"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / "duracoes.json"
    dur = json.loads(arq.read_text()) if arq.exists() else {}
    for nome, (quem, texto, vel, o) in FALAS.items():
        if so and nome not in so:
            continue
        a, sr = k.create(texto, voice=VOZ[quem], speed=vel, lang="pt-br")
        tmp = pasta / "_cru.wav"
        sf.write(str(tmp), a, sr)
        x = apara(le(tmp))
        tmp.unlink()
        if o.get("estica"):
            x = estica_vogal(x, o["estica"], o.get("queda", 0))
        fala = len(x) / SR
        y = norm(timbre(quem, x, o), 0.9)
        sf.write(str(pasta / f"{nome}.wav"), y.astype(np.float32), SR, subtype="FLOAT")
        dur[nome] = {"fala": round(fala, 3), "total": round(len(y) / SR, 3), "quem": quem, "texto": texto}
        print(f"{nome:<18} {fala:5.2f}s  {texto}")
    arq.write_text(json.dumps(dur, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
