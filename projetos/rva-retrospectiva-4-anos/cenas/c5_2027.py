from base import *

ANOS5 = [("2023", "rva_vinheta"), ("2024", "plantao"), ("2025", "interprog25"), ("2026", "#H-V5n10yON0"), ("2027", "imaginaria27")]
CHEGADA = [(-6, -2, 4), (0, 4, 7), (7, -1, 3), (-6, 2, -4), (6, 3, -5)]


def montagem4(q, t, D):
    """Os três arcos aceleram até virar um anel de luz; cinco peças, uma por ano, se encaixam no compasso."""
    imp = [2 * C * .5 + i * 2 * B for i in range(5)]          # 2,4 3,6 4,8 6,0 7,2
    final = 9.6
    g = 38 * math.sin((t - 2.4) * .42) * (1 - suave(faixa(t, 8.4, 9.6))) if t > 2.4 else 0
    d = 5.8 + 1.0 * chega(faixa(t, 2.4, 4)) - 2.3 * suave(faixa(t, 7.6, 9.55)) + .7 * chega(faixa(t, 9.6, 10.8)) + .35 * faixa(t, 10.8, D)
    tr = sum(impacto(t, i, .4, .05) for i in imp) + impacto(t, final, .7, .13)
    q.camera((d * math.sin(math.radians(g)) + tr, -d * math.cos(math.radians(g)), .25 + .9 * math.sin(t * .5) * (1 - faixa(t, 8, 9.6)) + tr), (tr * .5, 0, 0), 38, giro=tr * 30, foco=d - .1, abertura=.007)
    q.fundo(1, corA=(.02, .022, .05), corB=(.005, .006, .014), corC=(.2, .3, .7), forca=.35 + .75 * faixa(t, 9.6, 10.0))
    q.estudio(caixaA=(1.5, 1.45, 1.4), caixaB=(.7, .95, 1.5), ceu=(.28, .33, .48))
    q.chao(-1.75, rugoso=.16, reflexo=1.0)
    if t < 2.45:                                             # arcos -> anel
        v = parte(faixa(t, .3, 2.4)); giro = 60 * t + 1500 * v
        e = mistura(1.15, 1.0, v)
        q.objeto("arcos", S(e * max(mola(t + .15, 1.6, .55), .01)) @ R("y", -giro), brilho=1.3, emissao=lambda n: tuple(3.2 * v * c for c in dict(vermelho=(1, .12, .03), azul=(.03, .25, 1), verde=(.03, .8, .15))[n]))
    n = 360; k = faixa(t, 1.5, 2.4) * (1 - .82 * suave(faixa(t, 2.5, 4.5)))
    if k > 0:
        ang = np.linspace(0, math.tau, n, endpoint=False) + t * .6; r = 1.13 + .005 * np.sin(ang * 5 + t * 6)
        pos = np.stack([r * np.sin(ang), np.zeros(n), r * np.cos(ang)], 1)
        cor = np.array([lin3(ARCO[int(i / n * 10)]) for i in range(n)]) * 1.4 * k + .15 * k
        q.pontos(pos, cor, np.full(n, .018 + .02 * k))
    pul = max(0, 1 - (t % B) / .3)
    for i, (an, v) in enumerate(ANOS5):
        e = chega(faixa(t, imp[i] - .55, imp[i])) if t > imp[i] - .55 else None
        if e is None:
            continue
        o = np.array(CHEGADA[i], float) * (1 - e)
        rec = .06 * impacto(t, imp[i], .5, 1, 9)
        fl = 1.5 * math.exp(-max(t - imp[i], 0) * 5) * (t >= imp[i]) + 1.4 * math.exp(-max(t - final, 0) * 3) * (t >= final)
        q.objeto("disco4", T(0, 0, 0), so={f"disco{i}"}, pecas={f"disco{i}": T(*o) @ R("y", 160 * (1 - e)) @ R("x", 200 * (1 - e) * (1 if i % 2 else -1)) @ T(0, rec, 0)}, brilho=1.25, emissao=tuple(c * fl * .35 for c in lin3(ARCO[i * 2])))
    if t > 2.0:                                              # memória do ano atrás de cada encaixe
        for i, (an, v) in enumerate(ANOS5):
            t0 = imp[i] - .3
            a = faixa(t, t0, t0 + .35) * (1 - faixa(t, t0 + 1.35, t0 + 1.8)) if i < 4 else faixa(t, t0, t0 + .35) * (1 - faixa(t, 8.5, 9.2))
            if a > 0:
                tx = q.m.thumb(v[1:]) if v[0] == "#" else q.m.video(v, t - t0, ini=3 if v == "rva_vinheta" else 0)
                s = -1 if i % 2 else 1
                quadro_foto(q, tx, T(s * (2.75 + .5 * (1 - a)), 1.3 + .25 * (t - t0), .25) @ R("z", s * -20), (3.0, 1.69), alfa=a, brilho=1.0, borda=.012)
    if t > 9.0:                                              # o logo pousa
        k = parte(faixa(t, 9.05, 9.6)); y = mistura(-5.5, -.26, k)
        ac = 2.4 * math.exp(-max(t - 9.6, 0) * 1.6) * (t > 9.6)
        on = (t - 10.6) * 2.4
        q.objeto("rva", T(0, y, -.02) @ S(.47) @ R("x", -50 * (1 - k)), brilho=1.0, emissao=lambda n: tuple(c * (ac + .55 * max(0, 1 - abs((int(n[1]) - (on * 10 % 16)) / 1.5))) for c in lin3(ARCO[int(n[1])])) if n[0] == "V" else (0, 0, 0))
        for i in range(10):
            a = math.tau * i / 10 + t * .15
            f = faixa(t, 9.6, 9.9)
            q.feixe((0, .5, 0), (5 * math.sin(a), 1.8, 5 * math.cos(a)), .05, .5, lin3(ARCO[i]), .32 * f)
    q.luz((0, -4, 2.5), (1, 1, 1), 5); q.luz((-3, -2, 0), (.4, .6, 1), 5); q.luz((3, -2, 0), (1, .6, .35), 5)
    q.poeira((1, 1, 1), .8 + faixa(t, 9.6, 9.8), .011, arco=.8)
    for i, (an, _) in enumerate(ANOS5):
        q.titulo(an, 960, 1000, 190, imp[i] - .02, imp[i] + (1.16 if i < 4 else 1.5), "bate", "preta", tuple(mistura(np.array(ARCO[i * 2]), np.ones(3), .25)), sai="some", esp=.02)
    q.pos(clarao=1.0 * math.exp(-max(t - 2.4, 0) * 6) * (t >= 2.4) + 1.0 * math.exp(-max(t - final, 0) * 4) * (t >= final) + parte(faixa(t, 1.9, 2.4)) * .9 * (t < 2.4) + parte(faixa(t, D - .5, D)), aberra=.002 + abs(tr) * .08, bloom=.5)


def quatro(q, t, D):
    """Um '4' monumental feito de telas do acervo; a câmera sai de dentro de uma delas e recua."""
    vs = ["primeiro_a", "flip_news", "rva_vinheta", "agenda", "plantao", "previsao", "news", "dvd_a", "q500_b", "inst2018", "interprog25", "telejornais", "memoria1", "taubate_a", "bit_b", "jv_d", "site_novo", "madrugada"]
    th = ["3vjRIz9HRWI", "9lWI-3-2IkE", "YXeaIXaw0jY", "H-V5n10yON0", "88B42O7Rz_c", "prw9VVBHuWU", "RFHkfd1eCws", "EHFphax2_u8", "M6gVY8WvtUw", "vFWYUGFdow0", "MkxJrbYo9kk", "HqxcpVhpnM8"]
    pts = _tijolos()
    c0 = min(pts, key=lambda p: abs(p[0] - .9) + abs(p[1]))
    a = trilho(t, [(0, ((c0[0], -.40, c0[1]), (c0[0], 0, c0[1]))), (4.6, ((-2.6, -9.6, .6), (0, 0, .75)), rampa), (9.4, ((2.8, -10.4, 1.0), (0, 0, .55)), suave), (D, ((0, -11.2, .7), (0, 0, .5)), suave)])
    q.camera(a[0], a[1], 42, foco=float(np.linalg.norm(a[0] - a[1])), abertura=.006, giro=8 * math.sin(math.pi * faixa(t, 0, 4.6)))
    q.fundo(1, corA=(.03, .02, .05), corB=(.008, .006, .016), corC=(.5, .3, .6), forca=.85)
    q.chao(-3.1, rugoso=.16, reflexo=1.0)
    for i, (x, z) in enumerate(pts):
        tx = q.m.thumb(th[(i * 5) % 12]) if i % 3 == 1 else q.m.video(vs[(i * 7) % 18], t, ini=acaso(i) * 2)
        on = .85 + .35 * max(0, 1 - ((t + .06 * (x + z)) % (2 * B)) / .4)
        y = .16 * math.sin(t * 1.1 + i * 1.7) + 1.6 * acaso(i) * math.sin(math.pi * faixa(t, .4, 4.2))
        quadro_foto(q, tx, T(x, y, z), (.57, .325), brilho=on, borda=.008, raio=.02)
    q.luz((0, -4, 3), (1, .9, 1), 5)
    for i in range(10):
        q.feixe(((i - 4.5) * 1.1, 3, 6), ((i - 4.5) * 1.6 + .5 * math.sin(t * .5 + i), 2, -3), .05, .7, lin3(ARCO[i]), .16 * faixa(t, 2, 4))
    q.poeira((1, 1, 1), 1.2, .012, arco=1, vento=(.05, 0, -.25), volume=(12, 14, 8))
    veu(q, .78 * faixa(t, 4.4, 5) * (1 - .6 * faixa(t, D - .4, D)), alt=520)
    q.titulo("4 ANOS", 960, 890, 230, 4.8, 9.3, "bate", "preta", arco=1, arcoX=t * .1, arcoL=.6, sai="some")
    q.titulo("30 DE JANEIRO DE 2023  —  30 DE JANEIRO DE 2027", 960, 985, 50, 5.4, 9.3, "sobe", "bold", passo=.008, esp=.08, sai="some")
    for i, (n, r) in enumerate((("+1.000", "INSCRITOS"), ("+130 MIL", "VISUALIZAÇÕES"), ("158", "PUBLICAÇÕES NO CANAL"))):
        x = 960 + (i - 1) * 610
        q.titulo(n, x, 900, 112, 9.6 + i * .3, D - .05, "mola", "preta", tuple(mistura(np.array(ARCO[[2, 4, 6][i]]), np.ones(3), .3)), sai="some")
        q.titulo(r, x, 965, 36, 9.8 + i * .3, D - .05, "sobe", "bold", passo=.012, esp=.1, sai="some")
    q.pos(clarao=1 - chega(faixa(t, 0, .6)), bloom=.45)


_TJ = []


def _tijolos():
    """Centros de telas 16:9 que cabem no desenho do algarismo 4 (Jost Black)."""
    if not _TJ:
        from PIL import Image, ImageDraw, ImageFont
        ft = ImageFont.truetype("fontes/tipografia/Jost-Black.ttf", 600); b = ft.getbbox("4", anchor="ls")
        im = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(im).text((-b[0], -b[1]), "4", 255, ft, anchor="ls")
        a = np.asarray(im) / 255; h, w = a.shape; e = 5.7 / h; px, pz = .60 / e, .355 / e
        for j in range(int(h / pz) + 1):
            for i in range(-1, int(w / px) + 2):
                cx, cy = i * px + px * .5 + (px * .0), j * pz + pz * .5
                r = a[int(max(cy - pz / 2, 0)):int(max(cy + pz / 2, 0)), int(max(cx - px / 2, 0)):int(max(cx + px / 2, 0))]
                if r.size and r.sum() / (px * pz) > .52:
                    _TJ.append(((cx - w / 2) * e, (h / 2 - cy) * e + .95))
    return _TJ


def futuro(q, t, D):
    """Horizonte sem fim: fileiras de telas até onde a vista alcança, e o sol das dez cores nascendo."""
    u = t / D
    q.camera((.6 * math.sin(t * .3), -9 + 13 * suave(u) + 3 * u, 1.1 + 2.7 * suave(faixa(t, 3, D))), (0, 24, 2.3 - .4 * suave(faixa(t, 3, D))), 46, foco=12, abertura=.004)
    q.fundo(0, corA=(.03, .022, .10), corB=(.05, .02, .08), corC=(1.0, .42, .25), forca=1)
    q.neblina(.022, (.055, .026, .07))
    q.chao(0, rugoso=.1, reflexo=1.1, ondas=.25)
    cr = math.sin(math.pi * .5 * suave(faixa(t, 0, 7)))
    for i in range(10):                                      # sol listrado, como o V
        h = .95; z0 = -5.5 + 10.5 * cr; z = z0 + (4.5 - i) * h * 1.12; r = 5.6; yy = z - z0
        w = 2 * math.sqrt(max(r * r - yy * yy, 0))
        if z > -.3:
            q.tela(q.m.branco, T(0, 46, z), (w * 1.35, h * .92), tinta=lin3(ARCO[i]), brilho=1.7, raio=.1, borda=0)
    q.halo(T(0, 47, 1.5 + 3 * cr), (54, 32), (1, .5, .35), .32 * cr)
    vs = ["rva_vinheta", "agenda", "plantao", "inst2018", "interprog25", "news", "previsao", "taubate_a", "memoria1", "jv_d"]
    for j in range(15):
        y = j * 2.7 - 2
        for s in (-1, 1):
            for c in range(3):
                i = j * 6 + c * 2 + (s > 0)
                on = faixa(t, .2 + j * .16 + c * .1, .7 + j * .16 + c * .1)
                tx = q.m.video(vs[i % 10], t, ini=acaso(i) * 2) if i % 2 else q.m.thumb(["H-V5n10yON0", "88B42O7Rz_c", "YXeaIXaw0jY", "EHFphax2_u8", "3vjRIz9HRWI", "MkxJrbYo9kk"][(i // 2) % 6])
                quadro_foto(q, tx, T(s * (2.9 + c * 2.5), y + .5 * c, .95 + .55 * c) @ R("z", -s * (22 + 5 * c)), (2.1, 1.18), brilho=.85 * on, borda=.008)
    if t > 4.5:
        k = chega(faixa(t, 4.6, 6.2))
        q.tela(q.m.video("imaginaria27", t - 4.6), T(0, 20, 2.9 + 3 * (1 - k)), (7.1, 4.0), brilho=1.05, alfa=k * (1 - faixa(t, 9.6, 10.6)), borda=.02, raio=.05)
    q.poeira((1, .75, .6), 1.3, .013, vento=(.1, 0, .3), arco=.4)
    q.pos(clarao=parte(faixa(t, D - .6, D)) * .0, fade=faixa(t, D - .7, D), bloom=.55)
    veu(q, .72 * faixa(t, .6, 1.2) * (1 - faixa(t, D - .6, D)), alt=420)
    q.titulo("O QUE VAI AO AR DURA SEGUNDOS.", 960, 950, 84, .9, 4.5, "foco", "leve", esp=.05, sai="some")
    q.titulo("O QUE SE GUARDA DURA PARA SEMPRE.", 960, 950, 80, 4.9, 9.2, "foco", "preta", sai="some")
    q.titulo("2027: UMA NOVA ERA", 960, 950, 120, 9.6, D - .1, "bate", "preta", arco=1, arcoX=t * .1, arcoL=.6, sai="some")


def final(q, t, D):
    """De volta ao quarto do começo: a câmera se afasta, a TV agradece e se apaga sozinha."""
    fb = int(np.clip(288 - t * 30, 0, 359))
    q.pos(grao=.034, vinheta=.4, aberra=.002, bloom=.55, fade=max(1 - faixa(t, 0, .6), suave(faixa(t, D - 1.1, D - .15))))
    ap = 7.2; lg = 1 - faixa(t, ap, ap + .42)
    v = q.m.video("rva_vinheta", 7.6 + t, laco=False)
    Mt = quarto(q, fb, q.m.cor_media("rva_vinheta") * lg * (1 + 2.5 * math.sin(math.pi * faixa(t, ap, ap + .42))))
    if lg > 0:
        q.tela(v, Mt, (1.61, 1.21), modo=1, bojo=.03, raio=.10, brilho=1.12, chiado=.55 * max(1 - faixa(t, 0, .5), faixa(t, ap - .25, ap)) + .03, ligar=lg)
        q.halo(Mt @ T(0, -.1, 0), (4.2, 3.2), (.6, .7, 1), .05 * lg)
    veu(q, .8 * faixa(t, .5, 1.2) * (1 - faixa(t, ap - .1, ap + .5)), alt=420)
    q.titulo("OBRIGADO POR TUDO.", 960, 910, 110, .9, 6.9, "foco", "preta", sai="some")
    q.titulo("ATÉ O PRÓXIMO SINAL", 960, 990, 54, 2.7, 6.9, "abre", "leve", esp=.3, sai="some")
    q.titulo("REDE VANGUARDA ARQUIVOS  ·  2023 — 2027", 960, 985, 40, 7.7, D - .5, "foco", "media", GELO, esp=.26, sai="some")
