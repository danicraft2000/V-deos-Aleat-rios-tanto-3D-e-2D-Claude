"""Trilha original da retrospectiva: tema próprio em Ré maior (sobe um tom em 2027), 100 BPM, 132 compassos.

Cada seção segue uma cena da timeline.json. As notas viram MIDI e são tocadas por instrumentos
sampleados (FluidSynth + FluidR3 GM); baixo, pads e arpejos vêm de sintese.py.
"""
import json, os, pathlib, struct, subprocess
import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parent.parent
TL = json.loads((RAIZ / "timeline.json").read_text())
B, C, SR = 60 / TL["bpm"], 240 / TL["bpm"], 48000
INI, _c = {}, 0
for c in TL["cenas"]:
    INI[c["id"]] = _c; _c += c["compassos"]
COMPASSOS = _c
DUR = COMPASSOS * C
SF2 = next((p for p in ("/usr/share/sounds/sf2/FluidR3_GM.sf2", str(RAIZ / "som/FluidR3_GM.sf2")) if os.path.exists(p)), None)

AC = {"D": (50, 0, 4, 7), "A/C#": (49, 0, 3, 8), "Bm": (47, 0, 3, 7), "G": (43, 0, 4, 7), "A": (45, 0, 4, 7), "Em": (52 - 12, 0, 3, 7), "F#m": (42, 0, 3, 7), "D/F#": (42, 0, 3, 8), "C": (48, 0, 4, 7), "Asus": (45, 0, 5, 7), "D9": (50, 0, 4, 7, 14)}
# o tema: uma célula melódica para cada acorde, em duas frases
T1 = {"Bm": [(0, 1, 74), (1, .5, 76), (1.5, 1.5, 78), (3, 1, 81)], "G": [(0, 2, 83), (2, .5, 81), (2.5, .5, 78), (3, 1, 79)], "D": [(0, 1.5, 78), (1.5, .5, 76), (2, 1, 74), (3, 1, 78)], "A": [(0, 3, 76), (3, 1, 73)],
      "Em": [(0, 1, 79), (1, .5, 78), (1.5, 1.5, 76), (3, 1, 71)], "F#m": [(0, 2, 81), (2, 1, 78), (3, 1, 73)], "A/C#": [(0, 1.5, 76), (1.5, .5, 73), (2, 2, 81)], "C": [(0, 2, 79), (2, 1, 76), (3, 1, 72)], "Asus": [(0, 2, 74), (2, 2, 76)]}
T2 = {"Bm": [(0, 1, 74), (1, .5, 76), (1.5, 1.5, 78), (3, 1, 83)], "G": [(0, 2, 86), (2, .5, 85), (2.5, .5, 83), (3, 1, 81)], "D": [(0, 1.5, 81), (1.5, .5, 79), (2, 1, 78), (3, 1, 81)], "A": [(0, 2, 81), (2, 1, 83), (3, 1, 85)],
      "Em": [(0, 2, 83), (2, 1, 79), (3, 1, 76)], "F#m": [(0, 1.5, 81), (1.5, .5, 85), (2, 2, 78)], "A/C#": [(0, 2, 85), (2, 2, 81)], "C": [(0, 1, 84), (1, 1, 83), (2, 2, 79)], "Asus": [(0, 2, 81), (2, 2, 83)]}
for T in (T1, T2):
    T["D/F#"] = T["D9"] = T["D"]

# ---------------------------------------------------------------- arranjo: cena -> acordes e o que toca
# chaves: piano, cordas, tremolo, metais, coro, pizz, harpa, tema, taiko, bateria, baixo, pad, arpejo; valores são (estilo, intensidade 0..1)
ARR = {
    "abertura": dict(ac="Bm Bm G G A", piano=("gotas", .42), tremolo=(.12, .6), pad=("escuro", .7), baixo=("pedal", .35)),
    "tunel": dict(ac="Bm G D A", ostinato=(.35, .95), taiko=("cresce", .85), cordas=(.4, .9), baixo=("pulso", .8), arpejo=(.25, .7), pad=("medio", .5), metais=("nota", .5, 2)),
    "titulo": dict(ac="Bm G A", tema=[("violinos", 1, .85), ("trompas", 1, .8), ("sinos", 1, .5)], cordas=(.95, .9), metais=("acorde", .75), coro=.7, taiko=("marcha", .9), baixo=("longo", .9), pad=("aberto", .7), pratos=[0, .75]),
    "ano2023": dict(ac="D G A", cordas=(.7, .55), taiko=("marcha", .55), arpejo=(.4, .55), baixo=("longo", .7), pad=("medio", .6), tema=[("piano", 1, .7)], pratos=[0]),
    "primeiro": dict(ac="D A/C# Bm G A", piano=("arpejado", .5), tema=[("piano", 2, .72)], cordas=(.25, .5), pad=("quente", .6), baixo=("longo", .4), harpa=.35, bateria=("macia", .35, 2)),
    "flipaclip": dict(ac="D Bm G A G A", pizz=.8, marimba=.6, tema=[("vibrafone", 1, .7)], cordas=(.2, .45), baixo=("curto", .55), bateria=("macia", .5, 0), pad=("quente", .4), piano=("contra", .4)),
    "vinteanos": dict(ac="Bm G D A", tema=[("trompas", 1, .85), ("violinos", 2, .7)], metais=("acorde", .6), cordas=(.7, .85), coro=.6, taiko=("marcha", .6), baixo=("longo", .8), harpa=.6, pad=("aberto", .5), pratos=[0]),
    "visita": dict(ac="G A Bm", cordas=(.35, .85), ostinato=(.3, .75), piano=("arpejado", .5), baixo=("pulso", .6), pad=("medio", .5), taiko=("cresce", .5)),
    "agenda": dict(ac="G G Bm A", cordas=(.2, .75), pad=("quente", .7), baixo=("longo", .5), piano=("gotas", .55), taiko=("cresce", .4)),
    "ano2024": dict(ac="Bm G A", cordas=(.6, .7), arpejo=(.5, .7), baixo=("sincope", .85), bateria=("cheia", .7, 1), pad=("aberto", .6), taiko=("marcha", .6), tema=[("lider", 2, .5)], pratos=[0]),
    "umano": dict(ac="Em G A", tremolo=(.3, .7), piano=("gotas", .6), baixo=("pedal", .6), pad=("escuro", .7), pizz=.35, coro=.35, relogio=.5),
    "rarissimas": dict(ac="Bm G D A Bm", ostinato=(.7, .95), taiko=("guerra", .95), cordas=(.6, .9), metais=("acorde", .7), baixo=("pulso", .9), arpejo=(.5, .7), tema=[("trompas", 1, .8), ("violinos", 2, .6)], coro=.6, pad=("medio", .5), pratos=[0, 1, 2, 3]),
    "fim2024": dict(ac="G Em Bm", piano=("gotas", .55), cordas=(.45, .2), pad=("escuro", .6), baixo=("pedal", .4), solo=("violoncelo", 1, .6)),
    "volta2024": dict(ac="G A Bm A", cordas=(.35, .9), piano=("arpejado", .6), arpejo=(.3, .8), baixo=("pulso", .7), bateria=("cresce", .7, 1), pad=("aberto", .6), taiko=("cresce", .6), tema=[("piano", 2, .65)]),
    "galeria2024": dict(ac="Bm G D A Bm G A", tema=[("violinos", 2, .8), ("lider", 1, .45), ("trompas", 1, .55)], cordas=(.75, .85), arpejo=(.6, .75), baixo=("sincope", .9), bateria=("cheia", .85, 0), pad=("aberto", .7), taiko=("marcha", .5), sinos_=.4, metais=("acorde", .45), pratos=[0, 4]),
    "ano2025": dict(ac="D G A", arpejo=(.7, .8), cordas=(.6, .6), baixo=("sincope", .85), bateria=("cheia", .75, 0), pad=("aberto", .7), tema=[("lider", 1, .6), ("sinos", 1, .4)], taiko=("marcha", .5), pratos=[0]),
    "doisanos": dict(ac="Bm G A", piano=("arpejado", .6), cordas=(.55, .65), baixo=("longo", .7), bateria=("macia", .6, 0), pad=("quente", .6), harpa=.5, tema=[("violinos", 2, .65), ("sinos", 2, .4)]),
    "multitela": dict(ac="Bm G D A", ostinato=(.6, .85), arpejo=(.6, .85), baixo=("pulso", .95), bateria=("quebrada", .85, 0), taiko=("guerra", .7), cordas=(.5, .8), pad=("medio", .5), metais=("nota", .7, 0)),
    "obrigado": dict(ac="Bm F#m G Em", piano=("gotas", .6), solo=("violoncelo", 1, .75), cordas=(.25, .35), pad=("escuro", .6)),
    "marco2025": dict(ac="G A", ostinato=(.5, 1), taiko=("cresce", .95), bateria=("cresce", .9, 0), cordas=(.5, 1), baixo=("pulso", .8), arpejo=(.4, .9), metais=("nota", .7, 0)),
    "danicraft": dict(ac="Bm C Bm Em", tremolo=(.5, .8), baixo=("pulso", .7), relogio=.6, piano=("gotas", .6), pad=("escuro", .9), taiko=("coracao", .8), coro=.4),
    "junho": dict(ac="D A/C# Bm G D/F# A", tema=[("violinos", 2, .9), ("trompas", 1, .7), ("lider", 1, .4)], cordas=(.8, .95), arpejo=(.6, .8), baixo=("sincope", .95), bateria=("cheia", .95, 0), pad=("aberto", .8), coro=.6, metais=("acorde", .6), taiko=("marcha", .6), pratos=[0, 2, 4], sinos_=.4),
    "ano2026": dict(ac="Bm G A", arpejo=(.7, .85), baixo=("pulso", .9), bateria=("cheia", .8, 0), pad=("aberto", .8), cordas=(.5, .65), tema=[("lider", 2, .6)], taiko=("marcha", .5), pratos=[0]),
    "tresanos": dict(ac="D Bm A", arpejo=(.6, .6), baixo=("sincope", .8), bateria=("cheia", .7, 0), pad=("aberto", .8), tema=[("sinos", 1, .5), ("lider", 1, .5)], piano=("contra", .5), cordas=(.4, .6)),
    "emissora": dict(ac="G A Bm G D", ostinato=(.4, .7), pizz=.4, baixo=("pulso", .75), bateria=("quebrada", .55, 0), pad=("medio", .6), metais=("nota", .5, 0), cordas=(.4, .7), tema=[("trompas", 1, .55)], pratos=[4.25]),
    "projetos": dict(ac="Bm G D A G A", tema=[("lider", 1, .5), ("violinos", 2, .7)], arpejo=(.65, .8), baixo=("sincope", .95), bateria=("cheia", .9, 0), pad=("aberto", .7), cordas=(.65, .8), taiko=("marcha", .5), pratos=[0, 1.5, 2.5, 3.5, 4.5]),
    "mil": dict(ac="G A D D", ostinato=(.3, .8), cordas=(.35, 1), harpa=.6, arpejo=(.3, .8), baixo=("pulso", .7), coro=.8, taiko=("cresce", .8), pad=("aberto", .7), tema=[("sinos", 1, .4), ("violinos", 2, .7)], pratos=[2.25], metais=("acorde", .6)),
    "outubro": dict(ac="G A Asus", piano=("arpejado", .55), cordas=(.4, .8), harpa=.5, baixo=("longo", .6), pad=("quente", .7), tema=[("piano", 2, .7)], tremolo=(.2, .7)),
    "montagem4": dict(tom=2, ac="A Bm|A G|D/F# Em|A D G|A", ostinato=(.5, 1), cordas=(.55, 1), taiko=("guerra", .95), metais=("acorde", .85), coro=.85, baixo=("pulso", .95), arpejo=(.4, .8), pad=("aberto", .6), pratos=[1, 1.5, 2, 2.5, 3, 4], tema=[("trompas", 1, .7)]),
    "quatro": dict(tom=2, ac="D A/C# Bm G A", tema=[("violinos", 2, 1), ("trompas", 2, .9), ("sinos", 1, .5)], cordas=(1, .95), metais=("acorde", .85), coro=.9, taiko=("marcha", .9), bateria=("cheia", 1, 0), baixo=("sincope", 1), arpejo=(.6, .7), pad=("aberto", .8), pratos=[0, 2, 4], sinos_=.5),
    "futuro": dict(tom=2, ac="Bm G D A G|A", tema=[("violinos", 1, .7), ("piano", 1, .6)], cordas=(.5, 1), coro=.7, harpa=.6, baixo=("longo", .8), pad=("aberto", .8), taiko=("cresce", .7), arpejo=(.4, .7), pratos=[4], metais=("acorde", .5)),
    "final": dict(tom=2, ac="G A D9 D9", piano=("arpejado", .5), tema=[("piano", 1, .7)], cordas=(.45, .15), pad=("quente", .6), baixo=("longo", .4), harpa=.3),
}


def secoes():
    for c in TL["cenas"]:
        a = ARR[c["id"]]; ac = a["ac"].split()
        assert len(ac) == c["compassos"], c["id"]
        pares = []                                            # (batida inicial, duração em batidas, acorde)
        for i, x in enumerate(ac):
            p = x.split("|"); pares += [(i * 4 + j * 4 / len(p), 4 / len(p), y) for j, y in enumerate(p)]
        yield c["id"], INI[c["id"]] * 4, c["compassos"] * 4, a, pares, a.get("tom", 0)


class Pauta:
    """Notas de um instrumento: (batida, duração, altura, intensidade 0..1)."""

    def __init__(s): s.n, s.exp = [], []

    def nota(s, b, d, p, v): s.n.append((b, d, int(p), float(np.clip(v, 0, 1))))

    def expressao(s, b0, b1, v0, v1): s.exp.append((b0, b1, v0, v1))


def vozes(ac, tom, ant=None, centro=62):
    """Abertura em bloco com condução de vozes: escolhe a inversão mais próxima do acorde anterior."""
    r, *iv = AC[ac]; pcs = [(r + i + tom) % 12 for i in iv]
    op = []
    for inv in range(len(pcs)):
        o, p = [], centro - 7
        for pc in pcs[inv:] + pcs[:inv]:
            while p % 12 != pc:
                p += 1
            o.append(p); p += 1
        op.append(o)
    alvo = ant or [centro - 4, centro, centro + 5]
    return min(op, key=lambda o: sum(abs(a - b) for a, b in zip(o, alvo)) + abs(np.mean(o) - centro) * .5)


def compor():
    g = np.random.default_rng(30012023); P = {k: Pauta() for k in ("piano", "cordas", "graves", "tremolo", "violinos", "trompas", "metais", "coro", "pizz", "marimba", "harpa", "sinos", "vibrafone", "violoncelo", "taiko", "timpano", "orquestra", "bateria")}
    ant = None
    for nome, b0, nb, a, pares, tom in secoes():
        ult = nome == "final"
        for bi, d, ac in pares:
            b = b0 + bi; r = AC[ac][0] + tom; vz = vozes(ac, tom, ant); ant = vz; u = bi / nb
            lin = lambda t: t[0] + (t[1] - t[0]) * u
            if "cordas" in a:
                v = .55 + .45 * lin(a["cordas"])
                for p in vz: P["cordas"].nota(b, d * 1.02, p, v)
                P["cordas"].nota(b, d * 1.02, vz[-1] + (12 if vz[0] + 12 > vz[-1] else 0) if lin(a["cordas"]) > .7 else vz[0], v * .9)
                for p in (r, r + 12): P["graves"].nota(b, d * 1.02, p, v)
            if "tremolo" in a:
                for p in vz[:3]: P["tremolo"].nota(b, d, p + 12, .4 + .5 * lin(a["tremolo"]))
            if "coro" in a:
                for p in vz: P["coro"].nota(b, d, p + 5 * 0, .5 + .5 * a["coro"])
                P["coro"].nota(b, d, vz[0] + 12, .5 + .45 * a["coro"])
            if "ostinato" in a:                               # semicolcheias: tônica, quinta, oitava, terça
                v = lin(a["ostinato"]); q5, q3 = r + (AC[ac][3]), r + AC[ac][2]
                cel = [r, q5, r + 12, q5, q3 + 12, r + 12, q5, r + 12]
                for i in range(int(d * 4)):
                    p = cel[(int(bi * 4) + i) % 8] + 12
                    ac_ = 1 if i % 4 == 0 else .62 if i % 2 == 0 else .5
                    P["pizz"].nota(b + i * .25, .22, p, v * ac_ * .9); P["cordas"].nota(b + i * .25, .17, p, v * ac_)
            if "pizz" in a:
                for i, (o, s) in enumerate([(0, 0), (.75, 1), (1.5, 2), (2, 0), (2.75, 1), (3.5, 2)]):
                    if o < d: P["pizz"].nota(b + o, .3, vz[s % len(vz)] + 12 * (i % 3 == 2), a["pizz"] * (.8 if i % 3 else 1))
            if "marimba" in a:
                for i in range(int(d * 2)):
                    P["marimba"].nota(b + i * .5, .4, vz[[0, 2, 1, 2][i % 4]] + 12, a["marimba"] * (.9 if i % 2 == 0 else .6))
            if "harpa" in a:
                esc = [r + 12 * o + i for o in (1, 2, 3) for i in AC[ac][1:4]]
                for i, p in enumerate(esc[:9 if d == 4 else 5]): P["harpa"].nota(b + i * .167, 1.5, p, a["harpa"] * (.5 + .05 * i))
            if "metais" in a:
                est, v = a["metais"][:2]
                if est == "acorde":
                    for p in vz: P["metais"].nota(b, d * .97, p - 0, .45 + .5 * v)
                    P["metais"].nota(b, d * .97, r, .45 + .5 * v)
                elif bi >= 4 * a["metais"][2]:                # nota grave longa em crescendo
                    for p in (r, r + 7 if AC[ac][3] == 7 else r + AC[ac][3]): P["metais"].nota(b, d * .8, p, .4 + .6 * v)
            if "sinos_" in a:
                for i in (0, 1.5, 2.5): P["sinos"].nota(b + i, 1, vz[int(i) % 3] + 24, a["sinos_"])
            for inst, fr, v in a.get("tema", []):
                if inst == "lider":
                    continue
                T = (T1 if (fr == 1) ^ (int(bi // 16) % 2 == 1) else T2)[ac]; ot = dict(violinos=0, trompas=-12, sinos=12, piano=0, vibrafone=0)[inst]
                for o, du, p in T:
                    if o < d:
                        P[inst].nota(b + o + g.normal(0, .008), min(du, d - o) * 1.03, p + tom + ot, .5 + .5 * v * (1 if o == 0 else .92))
                        if inst == "piano": P[inst].nota(b + o + .01, min(du, d - o), p + tom - 12, .32 + .4 * v)
            if "solo" in a:
                inst, fr, v = a["solo"]
                for o, du, p in (T1 if fr == 1 else T2)[ac]: P[inst].nota(b + o, du * 1.05, p + tom - 24, .5 + .5 * v)
            if "piano" in a:
                est, v = a["piano"]
                if est == "arpejado":
                    mv = [r, r + AC[ac][3], r + 12, r + 12 + AC[ac][2], r + 12 + AC[ac][3], r + 12 + AC[ac][2], r + 12, r + AC[ac][3]]
                    for i in range(int(d * 2)): P["piano"].nota(b + i * .5 + g.normal(0, .010), 1.1, mv[i % 8], v * (.85 if i % 4 == 0 else .6) + g.normal(0, .02))
                elif est == "gotas":
                    for p in (r, r + 12): P["piano"].nota(b, d, p, v * .8)
                    for o, i in ((0.02, 2), (1.5, 0), (2.5, 1)): P["piano"].nota(b + o + g.normal(0, .012), 2.4, vz[i % len(vz)] + 12, v * (1 if o < 1 else .72))
                elif est == "contra":
                    for o in (.5, 1.5, 2.5, 3.5):
                        for p in vz: P["piano"].nota(b + o, .3, p + 12, v * .7)
        # percussão
        if "taiko" in a:
            est, v = a["taiko"]
            for c in range(nb // 4):
                b, u = b0 + c * 4, c / max(nb // 4 - 1, 1); vv = v * (.45 + .55 * u if est == "cresce" else 1)
                pad = dict(marcha=[(0, 1), (2.5, .5), (3, .7)], guerra=[(0, 1), (.75, .6), (1.5, .8), (2, .55), (2.75, .7), (3.25, .6), (3.5, .85)], coracao=[(0, .9), (.45, .6)], cresce=[(0, 1), (1.5, .6), (2, .8), (3, .7), (3.5, .75)] + ([(3.25, .6), (3.75, .9)] if u > .6 else []))[est]
                for o, f in pad:
                    P["taiko"].nota(b + o, .9, 45 if o else 41, vv * f); P["taiko"].nota(b + o + .012, .9, 52, vv * f * .7)
                    if f >= .8: P["orquestra"].nota(b + o, 1, 36, vv * f)
                if est in ("guerra", "marcha") and c % 2 == 0: P["timpano"].nota(b, 2, 38 + tom + (-3 if est == "guerra" else 0), vv)
            if est == "cresce":                              # rufo final
                for i in range(16): P["timpano"].nota(b0 + nb - 2 + i * .125, .15, 45 + tom, v * (.3 + .7 * i / 16)); P["orquestra"].nota(b0 + nb - 2 + i * .125, .1, 38, v * (.12 + .6 * (i / 16) ** 1.5))
        for x in a.get("pratos", []): P["orquestra"].nota(b0 + x * 4, 4, 49 if int(x) % 2 == 0 else 57, .85)
        if "bateria" in a:
            est, v, c0 = a["bateria"]
            for c in range(c0, nb // 4):
                b, u = b0 + c * 4, c / max(nb // 4 - 1, 1)
                if est == "cheia":
                    cx, ch = [0, 1.75, 2.5] if c % 2 else [0, 1, 2, 3], [i * .5 + .5 * 0 for i in range(8)]; pal = [1, 3]
                elif est == "quebrada": cx, pal, ch = [0, .75, 2.25, 2.5], [1, 3], [i * .25 for i in range(16)]
                elif est == "macia": cx, pal, ch = [0, 2.5], [2], [.5, 1.5, 2.5, 3.5]
                else: cx, pal, ch = [0, 1, 2, 3], ([i * .5 for i in range(8)] if u > .5 else [1, 3]) if u < .99 else [i * .25 for i in range(16)], [i * .5 for i in range(8)]
                vv = v * (.6 + .4 * u) if est == "cresce" else v
                for o in cx: P["bateria"].nota(b + o, .2, 36, vv)
                for o in pal: P["bateria"].nota(b + o, .2, 40 if est != "macia" else 37, vv * (.95 if est != "cresce" else .4 + .5 * o / 4)); est == "cheia" and P["bateria"].nota(b + o + .008, .2, 39, vv * .55)
                for i, o in enumerate(ch): P["bateria"].nota(b + o + (.012 if i % 2 else 0), .1, 42 if not (est == "cheia" and o == 3.5) else 46, vv * (.5 if i % 2 else .34) + g.uniform(-.04, .04))
                if est in ("cheia", "quebrada") and c == nb // 4 - 1:
                    for i, p in enumerate((50, 50, 47, 45, 43, 41)): P["bateria"].nota(b + 2.5 + i * .25, .2, p, vv * (.6 + .06 * i))
        if "relogio" in a:
            for i in range(nb * 2): P["orquestra"].nota(b0 + i * .5, .1, 75 if i % 2 else 76, a["relogio"] * (.55 if i % 2 else .75))
    return P


PROG = dict(piano=(0, 0), cordas=(48, 0), graves=(43, 0), tremolo=(44, 0), violinos=(48, 0), trompas=(60, 0), metais=(61, 0), coro=(52, 0), pizz=(45, 0), marimba=(12, 0), harpa=(46, 0), sinos=(9, 0), vibrafone=(11, 0), violoncelo=(42, 0), taiko=(116, 0), timpano=(47, 0), orquestra=(48, 9), bateria=(16, 9))


ADIANTA = dict(violinos=.036, trompas=.016, cordas=.008, violoncelo=.03, coro=.05)


def _vlq(n):
    o = [n & 127]
    while n > 127:
        n >>= 7; o.append((n & 127) | 128)
    return bytes(o[::-1])


def midi(nome, pauta, arq):
    """Escreve um arquivo MIDI padrão de uma pista."""
    pr, canal = PROG[nome]; ev = [(0, 0, bytes([0xC0 | canal, pr])), (0, 0, bytes([0xB0 | canal, 91, 0])), (0, 0, bytes([0xB0 | canal, 11, 118]))]
    for b, d, p, v in pauta.n:
        b = max(b - ADIANTA.get(nome, 0) / B, 0)              # instrumentos de ataque lento entram um pouco antes para soar no tempo
        t0, t1 = max(int(b * 480), 0), int((b + d) * 480)
        ev += [(t0, 2, bytes([0x90 | canal, p, max(int(12 + 112 * v), 1)])), (max(t1, t0 + 20), 1, bytes([0x80 | canal, p, 0]))]
    ev.sort(key=lambda e: (e[0], e[1])); tr = b"\0\xff\x51\x03" + int(60e6 / TL["bpm"]).to_bytes(3, "big"); ult = 0
    for t, _, m in ev:
        tr += _vlq(t - ult) + m; ult = t
    tr += _vlq(max(int(COMPASSOS * 4 * 480) - ult, 0) + 1920) + b"\xff\x2f\0"
    arq.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + struct.pack(">I", len(tr)) + tr)


def tocar(pasta):
    """Renderiza todas as pistas em paralelo com o FluidSynth (seco, sem reverb)."""
    pasta.mkdir(parents=True, exist_ok=True); P = compor(); ps = []
    for n, p in P.items():
        if p.n:
            midi(n, p, pasta / f"{n}.mid")
            ps.append((n, subprocess.Popen(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.6", "-r", str(SR), "-O", "float", "-T", "wav", "-F", str(pasta / f"{n}.wav"), SF2, str(pasta / f"{n}.mid")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)))
    for n, x in ps:
        assert x.wait() == 0, n
    return P


if __name__ == "__main__":
    P = tocar(RAIZ / "cache/som")
    print({k: len(v.n) for k, v in P.items()}, "|", DUR, "s")
