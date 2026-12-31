from base import *


def ano2024(q, t, D):
    """O último algarismo gira como um contador mecânico: 3 vira 4."""
    a = trilho(t, [(0, ((3.9, -2.6, .7), (2.1, 0, 1.0))), (2.4, ((3.2, -3.4, 1.0), (1.9, 0, 1.02)), suave), (4.4, ((.4, -7.4, 1.25), (0, 0, 1.02)), rampa), (D - .7, ((-.6, -7.0, 1.3), (0, 0, 1.0)), linear), (D, ((-.8, -3.5, 1.3), (-.8, 0, 1.2)), parte)])
    q.camera(a[0], a[1], 38, foco=float(np.linalg.norm(a[0] - a[1])) - .2, abertura=.008)
    q.fundo(4, corA=(.012, .05, .07), corB=(.004, .012, .02), corC=(.05, .55, .6), forca=1.0)
    q.estudio(caixaA=(1.1, 1.25, 1.2), caixaB=(.4, 1.0, 1.1))
    q.chao(0, rugoso=.2, grade=.8, corGrade=(.03, .5, .5))
    e = mola(t - 1.2, 1.2, .5)
    ano(q, "202", T(-.81, 0, 1.02), brilho=1.2)
    for d, ang in (("3", 180 * e), ("4", 180 * e - 180)):
        if abs((ang + 180) % 360 - 180) < 100:
            q.objeto("digitos", T(2.43, 0, 1.02) @ T(0, 1.05, 0) @ R("x", ang) @ T(0, -1.05, 0) @ S(1, 1, 1), so={f"d{d}"}, tinta=(.1, .85, .8), metal=.6, rugoso=.18, brilho=1.3)
    for i in range(7):
        k = chega(faixa(t, 2.6 + i * .1, 3.8 + i * .1))
        n = ["plantao", "previsao", "news", "dvd_a", "q500_b", "jv_c", "site_a"][i]
        v = q.m.video(n, t)
        quadro_foto(q, v, T(-6.6 + i * 2.2, 3.4 + .5 * abs(i - 3), 1.9 + .5 * math.sin(i * 2.1 + t * .6) + 3 * (1 - k)) @ R("z", (3 - i) * -9), (1.9, 1.2), alfa=k * .9, brilho=.8)
    q.luz((2, -3, 3), (.5, 1, .95), 7)
    q.poeira((.5, 1, .95), .7, .011)
    cortina(q, 1 + faixa(t, 0, .55))
    q.titulo("A EVOLUÇÃO", 960, 950, 92, 3.0, 6.3, "abre", "leve", esp=.3, sai="some")


def umano(q, t, D):
    """Um ano de canal e três telas ainda cobertas de chiado."""
    a = trilho(t, [(0, ((0, -3.2, 1.6), (0, 0, 1.6))), (2.4, ((-1.5, -7.4, 1.2), (-.1, 0, 1.3)), chega), (D - .7, ((1.3, -5.6, 1.5), (.05, 0, 1.36)), suave), (D, ((0, -1.2, 1.5), (0, 0, 1.45)), parte)])
    q.camera(a[0], a[1], 42, foco=float(-a[0][1]), abertura=.007)
    q.fundo(0, corA=(.012, .014, .03), corB=(.003, .003, .008), corC=(.06, .08, .2))
    q.chao(0, rugoso=.35)
    for i, x in enumerate((-2.9, 0, 2.9)):
        on = faixa(t, .55 + i * B, .7 + i * B)
        M = T(x, .35 * abs(i - 1), 1.45) @ R("z", (1 - i) * -13)
        q.tela(q.m.preto, M, (2.35, 1.76), modo=1, chiado=.75 * on, semente=i * 9, brilho=.7, raio=.05, borda=.018)
        q.halo(M @ T(0, .1, 0), (4.4, 3.4), (.5, .55, .7), .14 * on)
        q.letreiro("?", M @ T(0, -.12, .02), 1.25, "preta", lin3(ARCO[[1, 5, 8][i]]), brilho=2.4 * on, letra=lambda *_: (R("z", 14 * math.sin(t * 1.4 + i)), 1))
        q.feixe((x, 1.6, 5.4), (x, .2, 0), .05, 1.2, (.5, .6, 1), .2 * on)
    q.poeira((.7, .8, 1), .6, .01)
    legenda(q, t, .5, D - .1, "30 DE JANEIRO DE 2024", "1 ANO DE CANAL", "e a missão de encontrar mais três raridades")


RARAS = [("plantao", "PLANTÃO VANGUARDA", "2012–2019", (.9, .5, .1)), ("previsao", "PREVISÃO VANGUARDA", "2004–2005", (.2, .8, .4)), ("news", "VANGUARDA NEWS", "2006–2010", (1, .1, .3))]


def rarissimas(q, t, D):
    """Três pedestais em volta da câmera: whip pan de um para o outro no tempo forte."""
    n = min(int(t / 2.4), 2) if t < 7.2 else 3
    k = rampa(faixa(t, 2.4 * n - .4, 2.4 * n + .22)) if 0 < n < 3 else 1
    ang = mistura((n - 1) * 62, n * 62, k) if n < 3 else 62
    q.obt = .8
    if t >= 7.2 - .4:                                     # abre para as três juntas
        e = rampa(faixa(t, 6.8, 7.9)); ang = mistura(124, 62, e); rec = 5.6 * e
    else:
        rec = .5 * faixa(t - 2.4 * n, 0, 2.4)
    a = math.radians(ang - 62)
    f = np.array([math.sin(a), math.cos(a), 0])
    o = -f * rec + np.array([0, 0, 1.55])
    q.camera(o, o + f * 5 + np.array([0, 0, .02]), 44 + 14 * faixa(t, 6.8, 7.9), foco=4.6 + rec, abertura=.007)
    q.fundo(2, corA=(.02, .012, .05), corB=(.006, .004, .014), corC=(.3, .1, .5), forca=.5)
    q.chao(0, rugoso=.22, reflexo=.95)
    for i, (nome, tit, anos, cor) in enumerate(RARAS):
        b = math.radians((i - 1) * 62); t0 = 2.4 * i
        on = chega(faixa(t, max(t0 - .3, 0), t0 + .5))
        v = q.m.video(nome, max(t - t0, 0), laco=t > 7.2)
        M = T(4.7 * math.sin(b), 4.7 * math.cos(b), 1.72 + .05 * math.sin(t + i)) @ R("z", -math.degrees(b))
        q.tela(v, M @ S(.9 + .1 * on), proporcao(v, 2.05), brilho=1.12 * on, raio=.03, borda=.016)
        q.halo(M @ T(0, .15, 0), (6, 4.4), cor, .35 * on)
        q.luz((M @ np.array([0, -1.3, 0, 1]))[:3], cor, 6 * on)
        q.feixe((M @ np.array([0, .3, 4.2, 1]))[:3], (M @ np.array([0, 0, -1.7, 1]))[:3], .06, 1.9, cor, .35 * on)
        for s in (-1, 1):
            q.feixe((M @ np.array([s * 2.4, .4, -1.7, 1]))[:3], (M @ np.array([s * (1.2 + .5 * math.sin(t * 1.3)), .4, 3.5, 1]))[:3], .03, .5, cor, .2 * on)
        if t < 7.2:
            q.titulo(tit, 960, 900, 92, t0 + .2, t0 + 2.12, "bate", "preta", sai="zoom")
            q.titulo(anos, 960, 966, 46, t0 + .45, t0 + 2.12, "abre", "media", OURO, esp=.2, sai="some")
    q.poeira((1, .8, .9), .9, .012, arco=.8)
    q.pos(clarao=max(.55 * (1 - faixa(t - 2.4 * i, 0, .4)) if 0 <= t - 2.4 * i < .4 else 0 for i in range(4)), aberra=.0025)
    q.titulo("16 DE FEVEREIRO DE 2024", 960, 860, 40, 7.7, D - .1, "sobe", "bold", OURO, esp=.16, passo=.012)
    q.titulo("EVENTO DAS RARÍSSIMAS", 960, 960, 104, 7.8, D - .1, "sobe", "preta", passo=.016)


def fim2024(q, t, D):
    """20 horas. As telas se apagam uma a uma e a TV encolhe até virar um ponto."""
    ap = 5.4
    q.camera((mistura(1.0, .16, suave(t / D)) - .16, mistura(-5.6, -4.3, suave(t / D)), 1.75), (-.16 if t > 0 else 0, 0, 1.0), 36, foco=4.4, abertura=.008)
    q.fundo(0, corA=(.006, .007, .016), corB=(.002, .002, .005), corC=(.02, .02, .05))
    q.chao(0, rugoso=.4)
    lg = 1 - faixa(t, ap, ap + .42)
    v = q.m.video("news", 3 + t * .4)
    tv(q, T(0, 0, .93), v, (.5, .5, .6), brilho=1.0 if lg >= 1 else 1.4, ligar=lg if lg > 0 else 0, chiado=.12 + .5 * faixa(t, 3.6, ap), luz=3)
    nomes = ["plantao", "previsao", "dvd_a", "agenda", "telejornais", "madrugada"]
    for i in range(6):
        x = (-4.6, -3.0, -1.9, 1.9, 3.0, 4.6)[i]
        on = 1 - faixa(t, 1.2 + i * B, 1.32 + i * B)
        vv = q.m.video(nomes[i], t)
        if on > 0:
            quadro_foto(q, vv, T(x, 2.6 + .4 * (i % 2), 1.2 + .7 * (i % 3)) @ R("z", -x * 5), (1.7, 1.1), brilho=.55 * on, alfa=1)
    q.pos(satura=mistura(1, .25, faixa(t, 0, 4)), fade=faixa(t, ap + .7, ap + 1.5), vinheta=.8, vhs=.35)
    h = 20 if t >= 2.4 else 19; mi = 0 if t >= 2.4 else 59
    q.titulo(f"{h:02d}:{mi:02d}", 1800, 150, 96, .2, ap + .3, "digita", "osd", (1, .3, .25), alinha="d", esp=.04)
    q.titulo("“E ESSE É O FIM DA RVA.”", 960, 950, 78, 2.5, ap + .2, "foco", "leve", esp=.06, sai="some", passo=.02)


DVD = ["dvd_a", "dvd_b", "dvd_c", "dvd_d", "dvd_e", "dvd_f"]


def volta2024(q, t, D):
    """Do ponto de luz nasce uma parede curva de telas com as vinhetas de 2004."""
    a = trilho(t, [(0, ((0, 1.5, 2.2), (0, 6, 2.2))), (3.0, ((0, -3.6, 2.0), (0, 6, 2.15)), chega), (D - .6, ((1.8, -4.2, 1.7), (.5, 6, 2.1)), suave), (D, ((2.2, -3.4, 5.5), (.5, 6, 6)), parte)])
    q.camera(a[0], a[1], 50, foco=float(6 - a[0][1]) - .3, abertura=.006)
    q.fundo(4, corA=(.01, .012, .03), corB=(.004, .004, .01), corC=(.1, .25, .6), forca=.8)
    q.chao(0, rugoso=.18, reflexo=1.0)
    Rr = 7.5
    for l in range(4):
        for c in range(9):
            r = math.hypot(c - 4, (l - 1.5) * 1.2)
            on = chega(faixa(t, .25 + r * .22, .6 + r * .22))
            if on <= 0:
                continue
            n = DVD[(c * 2 + l * 3) % 6]
            g = math.radians((c - 4) * 14.5)
            M = T(Rr * math.sin(g), Rr * math.cos(g) - 1.5, .62 + l * 1.12) @ R("z", -math.degrees(g)) @ R("x", 90 * (1 - on))
            bat = .22 * max(0, 1 - ((t + r * .1) % B) / .3)
            q.tela(q.m.video(n, t), M, (1.76, 1.02), brilho=(.85 + bat) * on, raio=.025, encaixar="cobre", modo=2)
    q.luz((0, 2, 3), (.6, .8, 1), 8)
    q.poeira((.7, .85, 1), .8, .011)
    q.pos(fade=1 - faixa(t, 0, .25), clarao=.8 * (1 - chega(faixa(t, 0, .9))))
    q.titulo("VOLTAMOS!", 960, 600, 250, 1.2, 4.0, "mola", "preta", sai="zoom", sombra=.8, passo=.05)
    legenda(q, t, 4.4, D - .3, "11 DE MARÇO DE 2024", "AS VINHETAS DE 2004", "agora em cópia limpa, sem VHS")


GAL = [("mega_c", "31 MAI 2024", "MEGACRONOLOGIA", "1988–2024 · especial de 400 inscritos"), ("q500_f", "23 SET 2024", "500 INSCRITOS", "todas as vinhetas de 2010–2011 · 1.248 visualizações"), ("jv_c", "20 OUT 2024", "CRONOLOGIAS", "Jornal Vanguarda e Bom Dia Vanguarda, ano a ano")]


def galeria2024(q, t, D):
    """Galeria em hélice: a câmera sobe em órbita e para nos marcos do ano."""
    pas = 4.8; i = min(int(t / pas), 2); f = rampa(faixa(t - i * pas, pas - 1.0, pas)) if i < 2 else 0
    p = i + f; fim = suave(faixa(t, 14.0, D))
    ang = -40 + p * 118 + 5 * math.sin(t * .5) + fim * 70
    z = 1.7 + p * 2.3 + fim * 1.0
    r = mistura(7.7 - .5 * faixa(t % pas, 0, pas - 1) + 1.8 * math.sin(f * math.pi), 11.5, fim)
    a = math.radians(ang)
    q.camera((r * math.sin(a), -r * math.cos(a), z + .15 + fim * 1.6), (0, 0, z - fim * .6), 40, foco=r - 3.5, abertura=.012, giro=6 * math.sin(f * math.pi))
    q.fundo(1, corA=(.015, .02, .05), corB=(.005, .006, .016), corC=(.08, .2, .5), forca=.5)
    q.chao(-1.2, rugoso=.25)
    q.obt = .7
    extras = ["q500_a", "q500_b", "q500_c", "q500_d", "jv_a", "jv_b", "jv_d", "jv_e", "jv_f", "bdv_a", "bdv_d", "bdv_e", "site_a", "site_c", "site_novo", "prev4k", "remast_a", "remast_b", "ia_f", "inst2018", "central2018", "mega_b", "mega_e", "dvd_c"]
    for j in range(36):
        aj = math.radians(-40 + j * 118 / 6.0 + 9); zj = .35 + j * 2.3 / 6.0 * .92 + (1.35 if j % 2 else -.55)
        dif = (math.degrees(aj) - ang + 180) % 360 - 180
        if abs(zj - z) > 5.5:
            continue
        v = q.m.video(extras[j % 24], t, ini=j * .3 % 2)
        quadro_foto(q, v, T(3.1 * math.sin(aj), -3.1 * math.cos(aj), zj) @ R("z", math.degrees(aj)), (1.35, .82), brilho=.8, alfa=.95)
    for j, (n, *_r) in enumerate(GAL):
        aj = math.radians(-40 + j * 118); v = q.m.video(n, max(t - j * pas, 0) + .5)
        q.tela(v, T(3.75 * math.sin(aj), -3.75 * math.cos(aj), 1.75 + j * 2.3) @ R("z", math.degrees(aj)), (3.0, 1.69), brilho=1.12, borda=.018, raio=.03, encaixar="cobre")
    q.luz((r * .8 * math.sin(a), -r * .8 * math.cos(a), z + 2), (.8, .9, 1), 6)
    for j in range(5):
        g = j / 5 * math.tau + t * .1
        q.feixe((.8 * math.sin(g), .8 * math.cos(g), -1.2), (1.4 * math.sin(g + .3), 1.4 * math.cos(g + .3), 10), .12, .7, lin3(ARCO[j * 2]), .3)
    q.poeira((.8, .9, 1), .8, .012, arco=.7)
    for j, (_, d, a_, b_) in enumerate(GAL):
        legenda(q, t, j * pas + .3, j * pas + pas - .75 if j < 2 else 14.0, d, a_, b_)
    veu(q, .75 * faixa(t, 14.3, 14.8), alt=420)
    q.titulo("RUMO AOS 700 INSCRITOS", 960, 940, 96, 14.4, D - .1, "sobe", "preta", arco=1, arcoL=.9, arcoX=t * .1, passo=.018)
    cortina(q, faixa(t, D - .5, D))
