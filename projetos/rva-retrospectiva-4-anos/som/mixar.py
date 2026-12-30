"""Junta orquestra sampleada, sintetizadores, vinheta original e efeitos; exporta faixas separadas e o master.

  python som/mixar.py      -> trilha/faixas/*.flac, trilha/trilha.flac, trilha/efeitos.flac, trilha/master.wav
"""
import json, pathlib, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, soundfile as sf
from scipy import signal, ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from partitura import *
import sintese as Z

N = int(DUR * SR); SOM, SAI = RAIZ / "cache/som", RAIZ / "trilha"
db = lambda x: 10 ** (x / 20)
S = lambda cena, t=0.0: INI[cena] * C + t


def curva(pts):
    """Automação de volume: [(tempo, ganho)] -> vetor."""
    x, y = zip(*pts); return np.interp(np.arange(N) / SR, x, y).astype("f4")[:, None]


def le(n):
    x, _ = sf.read(SOM / f"{n}.wav", dtype="float32", frames=N); y = np.zeros((N, 2), "f4"); y[:len(x)] = x; return y


def sintetizadores():
    pad, arp, bx, ld = (np.zeros((N, 2), "f4") for _ in range(4)); lider = []; ant = None; g = np.random.default_rng(5)
    for nome, b0, nb, a, pares, tom in secoes():
        for bi, d, ac in pares:
            t = (b0 + bi) * B; r = AC[ac][0] + tom; vz = vozes(ac, tom, ant); ant = vz; u = bi / nb
            if "pad" in a:
                est, v = a["pad"]; Z.poe(pad, t, Z.pad([r + 12] + vz, d * B, dict(escuro=420, quente=750, medio=1200, aberto=2100)[est], .7), v)
            if "arpejo" in a:
                v = a["arpejo"][0] + (a["arpejo"][1] - a["arpejo"][0]) * u; cel = [vz[0], vz[1], vz[2], vz[1] + 12, vz[2], vz[0] + 12, vz[1] + 12, vz[2]]
                for i in range(int(d * 4)):
                    p = cel[(i + int(bi * 4)) % 8] + (12 if (i // 8) % 2 else 0); f = v * (1 if i % 4 == 0 else .72) * (.9 + .2 * g.random()); pn = .55 * (-1) ** i
                    x = Z.pluck(p, f, .25 + .7 * v); Z.poe(arp, t + i * B / 4, x, 1, pn); Z.poe(arp, t + i * B / 4 + B * .75, x, .26, -pn)
            if "baixo" in a:
                est, v = a["baixo"]; r0 = r if r <= 45 else r - 12
                cel = dict(longo=[(0, d)], pedal=[(0, d)], pulso=[(i * .5, .42) for i in range(int(d * 2))], sincope=[(o, l) for o, l in ((0, .7), (.75, .6), (1.5, .9), (2.5, .45), (3, .4), (3.5, .45)) if o < d], curto=[(o, .5) for o in (0, 1.5, 2) if o < d])[est]
                for o, l in cel: Z.poe(bx, t + o * B, Z.baixo(r0 if est != "sincope" or o != 2.5 else r0 + 12, l * B, v * (1 if o == 0 else .82), est == "pedal"))
            for inst, fr, v in a.get("tema", []):
                if inst == "lider":
                    lider += [(t + o * B, min(du, d - o) * B, p + tom, v) for o, du, p in (T1 if (fr == 1) ^ (int(bi // 16) % 2 == 1) else T2)[ac] if o < d]
    ld[:] = Z.lider(lider, DUR)[:N]
    e = np.zeros_like(ld); k = int(B * .75 * SR); e[k:] += ld[:-k][:, ::-1] * .3; e[2 * k:] += ld[:-2 * k] * .14
    return dict(pad=pad, arpejo=arp, baixo=bx, lider=ld + e)


def efeitos():
    fx = np.zeros((N, 2), "f4"); com_dur = {"ambiente", "chiado", "barra", "glitch", "riser", "whoosh", "rebobina", "lapis", "reverso", "fogo", "contador", "energia", "vento"}
    for c in TL["cenas"]:
        for nome, t, v, *r in c["sons"]:
            x = getattr(Z, nome)(r[1]) if nome in com_dur and len(r) > 1 else getattr(Z, nome)()
            Z.poe(fx, S(c["id"], t), x, v, r[0] if r else 0)
    return fx


def nivela(x, alvo):
    """Ganho para que os trechos fortes (percentil 90 do RMS de 400 ms) fiquem em 'alvo' dBFS."""
    p = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(1), "same")[:N // 19200 * 19200].reshape(-1, 19200).mean(1)); p = p[p > p.max() * .05]
    return x * float(db(alvo) / np.percentile(p, 90))


def lufs(arq):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(arq), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    f = lambda k: float(r[r.rindex("Summary"):].split(k)[1].split()[0]); return f("I:"), f("Peak:"), f("LRA:")


def master(x, alvo=-14.0, teto=-1.2):
    """Compressor de cola, saturação leve e limitador com antecipação."""
    x = Z.filtro(x, "high", 28).astype("f4")
    env = np.sqrt(ndimage.uniform_filter1d((x ** 2).mean(1), int(.12 * SR))); lim = db(-17); g = np.where(env > lim, (np.maximum(env, 1e-6) / lim) ** (-.32), 1); x = x * ndimage.uniform_filter1d(g, int(.05 * SR))[:, None].astype("f4")
    ganho = 1.0
    for _ in range(4):
        y = np.tanh(x * ganho * .8) / .8
        up = np.abs(signal.resample_poly(y, 2, 1, axis=0)).max(1).reshape(-1, 2).max(1)[:N]
        jan = int(.006 * SR); red = np.minimum(1, db(teto) / np.maximum(up, 1e-6)); red = ndimage.minimum_filter1d(red, jan * 2 + 1); red = ndimage.uniform_filter1d(red, jan * 2 + 1)
        y = (y * red[:, None]).astype("f4"); sf.write(SOM / "_m.wav", y, SR, subtype="FLOAT"); i, pk, lra = lufs(SOM / "_m.wav")
        if abs(i - alvo) < .15:
            break
        ganho *= db(alvo - i)
    print(f"master: {i:.1f} LUFS, pico real {pk:.1f} dBTP, faixa dinâmica {lra:.1f} LU")
    return y


def main():
    P = tocar(SOM)
    with ThreadPoolExecutor(4) as ex:
        fs, fe = ex.submit(sintetizadores), ex.submit(efeitos); F = dict(zip(P, ex.map(le, P))); F.update(fs.result()); fx = fe.result()
    # automação: crescendos escritos na partitura já estão nas intensidades; aqui o realce de cordas longas
    alvo = dict(piano=-20.5, cordas=-22.5, graves=-22, tremolo=-28, violinos=-21.5, trompas=-21.5, metais=-22.5, coro=-25, pizz=-25, marimba=-29, harpa=-28, sinos=-29.5, vibrafone=-26, violoncelo=-22, taiko=-17.5, timpano=-22.5, orquestra=-23.5, bateria=-19, pad=-25.5, arpejo=-27, baixo=-21, lider=-27)
    F = {k: nivela(x, alvo[k]).astype("f4") for k, x in F.items()}
    # bombeamento: bumbo abre espaço no pad, arpejo e baixo
    d = np.zeros(N, "f4"); cauda = np.exp(-np.arange(int(.32 * SR)) / (.10 * SR))
    for b, _, p, v in P["bateria"].n:
        if p == 36:
            i = int(b * B * SR); m = min(len(cauda), N - i); d[i:i + m] = np.maximum(d[i:i + m], cauda[:m] * v)
    d = ndimage.uniform_filter1d(d, 200)[:, None]
    for k, q in (("pad", .55), ("arpejo", .3), ("baixo", .45), ("cordas", .16)): F[k] *= 1 - q * d
    G = dict(cordas=["cordas", "graves", "tremolo", "violinos", "violoncelo", "pizz", "harpa"], piano_e_sinos=["piano", "sinos", "vibrafone", "marimba"], metais_e_coro=["trompas", "metais", "coro"], percussao=["taiko", "timpano", "orquestra", "bateria"], sintetizadores=["pad", "arpejo", "lider"], baixo=["baixo"])
    envio = dict(cordas=.34, piano_e_sinos=.28, metais_e_coro=.42, percussao=.22, sintetizadores=.20, baixo=.03, efeitos=.24)
    ir = Z.sala(2.7); ag0 = S("agenda")
    pausa = curva([(0, 1), (ag0 - .05, 1), (ag0 + .1, 0), (ag0 + 5.6, 0), (ag0 + 6.9, 1), (DUR, 1)])
    fim = curva([(0, 1), (DUR - 1.6, 1), (DUR - .02, 0), (DUR, 0)])

    def faixa(nome):
        x = sum(F[k] for k in G[nome]).astype("f4") if nome != "efeitos" else nivela(fx, -19).astype("f4")
        if nome != "efeitos":
            x *= pausa
            for c, t0, dd, ate in (("fim2024", 4.86, .6, 7.2), ("obrigado", 7.9, .55, 9.6), ("emissora", 8.42, .95, 10.2), ("danicraft", 7.75, .7, 8.4)): x = Z.tape_stop(x, S(c, t0), dd, S(c, ate))
        return nome, ((x + Z.reverbera(x, ir) * envio[nome]) * fim).astype("f4")
    with ThreadPoolExecutor(4) as ex:
        T = dict(ex.map(faixa, [*G, "efeitos"]))
    v, sr = sf.read(RAIZ / "cache/trechos/agenda.wav", dtype="float32", always_2d=True); v = v[:, [0, -1]] if v.shape[1] > 1 else np.repeat(v, 2, 1)
    v = signal.resample_poly(v, SR, sr, axis=0) if sr != SR else v; v = v[:int(8.0 * SR)]; v = v * Z.adsr(len(v), .01, .5)[:, None]; v = v / np.sqrt((v ** 2).mean()) * db(-19)
    vin = np.zeros((N, 2), "f4"); Z.poe(vin, ag0 + .15, v); T["vinheta_original"] = vin
    (SAI / "faixas").mkdir(parents=True, exist_ok=True)
    mus = sum(x for k, x in T.items() if k not in ("efeitos", "vinheta_original")); mix = mus + T["efeitos"] + vin
    m = master(mix); esc = float(db(-3) / np.abs(mix).max())
    def grava(a): sf.write(*a, SR, subtype="PCM_24")
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(grava, [(SAI / "faixas" / f"{k}.flac", np.clip(x * esc, -1, 1)) for k, x in T.items()] + [(SAI / "trilha.flac", np.clip(mus * esc, -1, 1)), (SAI / "master.wav", m)]))
    print({k: round(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), 1) for k, x in T.items()})


if __name__ == "__main__":
    main()
