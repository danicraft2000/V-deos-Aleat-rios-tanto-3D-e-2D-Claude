from base import *

THUMBS = ["3vjRIz9HRWI", "9lWI-3-2IkE", "YXeaIXaw0jY", "WaBAjq3SdSA", "HSy_oawGBNI", "M6gVY8WvtUw", "CrzqQzE4cQc", "x8MAC2maWoc", "LK8epmFC35c", "H-V5n10yON0", "prw9VVBHuWU", "cf8iN8dp3nU"]
VIDEOS = ["primeiro_a", "flip_news", "rva_vinheta", "agenda", "plantao", "previsao", "news", "dvd_a", "q500_b", "inst2018", "bit_a", "interprog25", "telejornais", "central19", "madrugada", "jv_d"]


def abertura(q, t, D):
    """Quarto escuro (Blender/Cycles). A TV acende sozinha e a câmera mergulha no vidro."""
    acesa = t > 4.68 and "placa_tela" in q.m.indice
    v = q.m.video("placa_tela", t, laco=False) if acesa else None
    M = quarto(q, min(int(round(t * 30)), 359), q.m.cor_media("placa_tela") if acesa else (0, 0, 0))
    if acesa:
        q.tela(v, M, (1.61, 1.21), modo=4, bojo=.03, raio=.10, brilho=1.25)
        q.halo(M @ T(0, -.1, 0), (4.2, 3.2), (.6, .7, 1), .05)
    q.pos(grao=.034, vinheta=.35, fade=1 - suave(faixa(t, .1, 2.2)), aberra=.002, bloom=.6, vhs=1.2 * faixa(t, D - .5, D))
    q.titulo("TUDO COMEÇOU", 960, 520, 92, 1.0, 4.4, "foco", "leve", esp=.16, sai="some")
    q.titulo("COM UM SINAL", 960, 632, 112, 1.9, 4.4, "foco", "preta", esp=.06, sai="some")


def tunel(q, t, D):
    """Túnel do tempo: anéis de telas com o acervo real; a câmera acelera de 2023 a 2027."""
    u = t / D
    z = 46 * (.55 * u + .45 * parte(u)) - 1.5
    q.camera((.35 * math.sin(t * .8), z, .3 * math.cos(t * .7)), (.25 * math.sin(t * .8 + .6), z + 6, .2 * math.cos(t * .7 + .5)), 62 + 26 * parte(u), giro=-60 * suave(u), foco=5, abertura=.006)
    q.fundo(1, corA=(.01, .01, .03), corB=(.004, .004, .012), corC=(.1, .15, .4), forca=.55)
    q.neblina(.045, (.01, .012, .035))
    q.obt = .75
    n = 11
    for a in range(24):
        y = a * 2.1 + 2
        if y < z - 1 or y > z + 26:
            continue
        for i in range(n):
            ang = math.tau * (i + (a % 2) * .5) / n + a * .06 + t * .07 * (1 if a % 2 else -1)
            s = a * 5 + i * 3
            tex = q.m.thumb(THUMBS[s % 12]) if (a + i) % 3 == 0 and a > 9 else q.m.video(VIDEOS[s % 16], t, ini=s * .37 % 3)
            r = 2.75 + .18 * acaso(s)
            M = T(math.sin(ang) * r, y, math.cos(ang) * r) @ R("y", math.degrees(ang)) @ R("x", 78)
            quadro_foto(q, tex, M, (1.42, .94), brilho=.95, borda=0, raio=.05, alfa=lim((z + 24 - y) * .3))
    q.poeira((.8, .9, 1), 1.0, .012, (7, 14, 7), arco=.6)
    q.luz((0, z + 3, 0), (.6, .7, 1), 3)
    q.pos(clarao=parte(faixa(t, D - .7, D)), aberra=.002 + .01 * parte(u), bloom=.5)
    for i, a in enumerate(("2023", "2024", "2025", "2026", "2027")):
        ini = [0.3, 3.0, 5.1, 6.8, 8.1][i]; fim = [2.9, 5.0, 6.7, 8.0, 9.4][i]
        q.titulo(a, 960, 620, 250, ini, fim, "bate", "preta", sai="zoom", esp=.02, sombra=.7)


def titulo(q, t, D):
    """O logo se monta peça por peça sobre um palco espelhado."""
    u = t / D
    ang = mistura(-34, 4, chega(faixa(t, 0, 4.6))) + 15 * suave(faixa(t, 2.6, D + 1.5)) * (1 if t < 99 else 0)
    d = mistura(5.2, 7.6, chega(faixa(t, 0, 4))) - .9 * suave(faixa(t, 2.4, D))
    q.camera((d * math.sin(math.radians(ang)), -d * math.cos(math.radians(ang)), 1.15 + .5 * (1 - u)), (0, 0, 1.18 - .32 * suave(faixa(t, 1.6, 3.2))), 34, abertura=.007, foco=d)
    q.fundo(1, corA=(.018, .02, .06), corB=(.006, .006, .016), corC=(.12, .2, .6), forca=.9)
    q.chao(0, rugoso=.22, reflexo=.95)
    q.estudio(caixaA=(1.5, 1.45, 1.4), caixaB=(.8, 1.0, 1.5), ceu=(.3, .34, .5))
    p = {}
    p["R"] = T(-7 * (1 - chega(faixa(t, .0, .75))), 0, 0) @ R("y", -40 * (1 - chega(faixa(t, 0, .9))))
    p["A"] = T(7 * (1 - chega(faixa(t, .3, 1.05))), 0, 0) @ R("y", 40 * (1 - chega(faixa(t, .3, 1.2))))
    for i in range(10):
        k = mola(t - 1.05 - (9 - i) * .075, 2.0, .5)
        p[f"V{i}"] = None if t < 1.05 + (9 - i) * .075 else T(0, -3.2 * (1 - k), .5 * (1 - k)) @ S(max(k, .01))
    ac = 1.6 * math.exp(-max(t - 1.9, 0) * 1.7) if t > 1.9 else 0
    q.objeto("rva", T(0, 0, 1.14) @ S(1 + .03 * impacto(t, 1.8, .6)), pecas=p, brilho=1.35, emissao=lambda n: tuple(v * (ac + 1.1 * max(0, 1 - abs(int(n[1]) - (6.0 - t) * 9) / 1.8)) for v in lin3(ARCO[int(n[1])])) if n[0] == "V" else (0, 0, 0))
    for i in range(5):
        x = (i - 2) * 1.7
        q.feixe((x, 2.6, 5.4), (x * .5 + math.sin(t * .5 + i) * .6, 1.4, 0), .04, .75, lin3(ARCO[i * 2]), .2 * faixa(t, 1.6, 2.6))
    q.poeira((1, 1, 1), .7, .011, arco=.7)
    q.pos(clarao=1 - chega(faixa(t, 0, .8)), bloom=.5)
    q.titulo("REDE VANGUARDA ARQUIVOS", 960, 905, 104, 2.4, D - .05, "sobe", "preta", passo=.022, esp=.02, sai="some")
    q.titulo("EVOLUÇÃO  2023 — 2027", 960, 978, 50, 3.1, D - .05, "abre", "media", OURO, esp=.24, sai="some")
    cortina(q, faixa(t, D - .5, D))
