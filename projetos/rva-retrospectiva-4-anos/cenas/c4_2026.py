from base import *

TH = ["H-V5n10yON0", "88B42O7Rz_c", "7F9sKkyHu9A", "prw9VVBHuWU", "MkxJrbYo9kk", "dh0PxLocAgA", "t8vCyPFznso", "hVy_ePoUv7s", "YXeaIXaw0jY", "vFWYUGFdow0", "wdLfxOqSl_I", "hJjCIwHUtW8", "RFHkfd1eCws", "ToKhILnRT7k", "tqrG_iG3ZS4", "kDHAay-MTPA", "VrgGHFqNWOU", "u-XmcgNbarM", "eU09qFEAGqk", "EHFphax2_u8"]


def ano2026(q, t, D):
    """O ano se monta a partir de fatias de luz e vira vidro colorido: transformação."""
    a = trilho(t, [(0, ((3.6, -5.2, .5), (.6, 0, 1.1))), (2.8, ((0, -7.2, .85), (0, 0, 1.05)), chega), (D - .9, ((-1.2, -6.8, 1.2), (0, 0, 1.05)), suave), (D, ((-2.6, -2.4, 1.0), (-2.43, 0, .75)), parte)])
    q.camera(a[0], a[1], 40, foco=float(np.linalg.norm(a[0] - a[1])) - .2, abertura=.008, giro=6 * (1 - chega(faixa(t, 0, 2.6))))
    q.fundo(1, corA=(.01, .05, .07), corB=(.004, .012, .024), corC=(.05, .55, .75), forca=.8)
    q.estudio(caixaA=(1.0, 1.35, 1.4), caixaB=(1.2, .9, .5))
    q.chao(0, rugoso=.12, reflexo=1.0, grade=.25 * faixa(t, .5, 2), corGrade=(.05, .5, .8))
    def g(i):
        e = mola(t - .2 - i * .14, 1.6, .52)
        return T(0, 0, 0) @ R("x", -90 * (1 - e)) @ S(max(e, .01)) if t > .2 + i * .14 else None
    onda = lambda i: .9 * math.exp(-abs(t - 1.8 - i * .3) * 5)
    for i, d in enumerate("2026"):
        L = g(i)
        if L is not None:
            q.objeto("digitos", T((i - 1.5) * 1.62, 0, 1.02) @ L, so={f"d{d}"}, tinta=(.62, .86, .95), metal=.6, rugoso=.14, brilho=1.25, emissao=tuple(v * onda(i) for v in lin3(ARCO[2 + i * 2])))
    for j in range(10):                                      # as dez faixas do V varrem o palco
        k = faixa(t, .7 + j * .09, 2.1 + j * .09)
        if 0 < k < 1:
            x = mistura(-9, 9, rampa(k))
            q.feixe((x, 1.4, -.2), (x + 1.2, 1.4, 4.5), .10, .16, lin3(ARCO[j]), 1.4 * math.sin(k * math.pi))
    for i in range(9):                                       # as publicações de 2026 chegam atrás do número
        k = chega(faixa(t, 1.9 + i * .1, 3.2 + i * .1))
        if k > 0:
            quadro_foto(q, q.m.thumb(TH[(i * 7 + 2) % 20]), T((i - 4) * 2.15, 2.9 + .4 * abs(i - 4), 2.35 + .75 * math.sin(i * 2.4 + t * .5) + 4 * (1 - k)) @ R("z", (4 - i) * -8), (2.0, 1.125), alfa=k * .95, brilho=.85)
    q.luz((3, -3, 3), (.4, .9, 1), 7); q.luz((-3, -2.5, 1.5), (1, .6, .2), 5)
    q.poeira((.7, .95, 1), .8, .011, arco=.4)
    cortina(q, 1 + faixa(t, 0, .55))
    veu(q, .6 * faixa(t, 1.8, 2.4) * (1 - faixa(t, 5.9, 6.3)), alt=360)
    q.titulo("A TRANSFORMAÇÃO", 960, 950, 92, 2.0, 6.3, "abre", "leve", esp=.3, sai="some")


def tresanos(q, t, D):
    """As cinco camadas do logo de 3 anos se desdobram como um eco no tempo."""
    a = trilho(t, [(0, ((3.8, -3.2, .4), (.2, 0, 0))), (2.4, ((-3.6, -5.2, .9), (.1, .3, -.05)), chega), (D - .8, ((2.6, -5.4, .35), (0, 0, -.12)), suave), (D, ((.3, -2.2, .1), (0, 0, 0)), parte)])
    q.camera(a[0], a[1], 38, foco=float(np.linalg.norm(a[0])) - .3, abertura=.007)
    q.fundo(5, corA=(.05, .10, .45), corB=(.02, .015, .10), corC=(.95, .25, .08), forca=.75)
    q.estudio(caixaA=(1.4, 1.4, 1.5), ceu=(.25, .35, .7))
    q.chao(-1.75, rugoso=.2)
    p = {}
    for i in range(5):
        k = mola(t - .3 - i * .16, 1.4, .5); res = .35 * impacto(t, 2.4 + i * .08, 1.2, 1, 3) + .16 * max(0, math.sin((t - 2.4) * math.pi / C)) * (t > 2.4)
        p[f"tres{i}"] = T(0, (1 - k) * (2.5 + i) + i * .12 * faixa(t, 2.2, 2.6) * (1 - faixa(t, 3.4, 4.4)) + res * i * .3, 0) if t > .3 + i * .16 else None
    q.objeto("tres", S(1.15) @ R("z", 10 * math.sin(t * .6)), pecas=p, brilho=.92)
    q.luz((0, -3.5, 2.5), (1, 1, 1), 5); q.luz((-3, -1, 0), (.3, .5, 1), 7); q.luz((3, -1, 0), (1, .4, .2), 7)
    q.poeira((1, 1, 1), .9, .012, arco=1)
    legenda(q, t, 1.0, D - .1, "30 DE JANEIRO DE 2026", "3 ANOS DE RVA", "uma identidade nova para uma fase nova", y=900)


SALA = [("viUQ5C74d5o", -2.75, 2.35), ("PqILt1E_xqQ", 0, 2.35), ("sh_CSUbXDng", 2.75, 2.35), ("cf8iN8dp3nU", -2.75, .82), ("teGPa7Jm6gY", 0, .82), ("prw9VVBHuWU", 2.75, .82)]


def emissora(q, t, D):
    """Sala de controle: a RVA vira emissora, os três arcos se encaixam e as telas entram no ar."""
    a = trilho(t, [(0, ((0, -3.6, 1.7), (0, 0, 1.6))), (3.0, ((1.9, -6.0, 1.9), (0, 0, 1.55)), chega), (6.6, ((-2.3, -5.8, 1.35), (0, 0, 1.6)), suave), (8.6, ((0, -5.2, 1.6), (0, 0, 1.6)), rampa), (D, ((0, -7.8, 1.75), (0, 0, 1.6)), linear)])
    q.camera(a[0], a[1], 44, foco=float(np.linalg.norm(a[0] - a[1])) - .5, abertura=.007)
    des = faixa(t, 8.4, 9.3)                                 # as telas feitas em IA se apagam
    q.fundo(0, corA=(.02, .035, .07), corB=(.005, .007, .016), corC=(.08, .2, .5))
    q.estudio(caixaA=(1.2, 1.3, 1.5), ceu=(.15, .2, .35))
    q.chao(0, rugoso=.22, reflexo=.95)
    for i, (th, x, z) in enumerate(SALA):
        on = faixa(t, 1.6 + i * .3, 1.75 + i * .3); fora = faixa(t, 8.4 + acaso(i) * .5, 8.7 + acaso(i) * .5)
        M = T(x, 1.55 - abs(x) * .22, z) @ R("z", -x * 7.5)
        q.tela(q.m.thumb(th), M, (2.55, 1.434), modo=0, brilho=1.0 * on * (1 - .93 * fora), chiado=max(1 - faixa(t, 1.6 + i * .3, 2.1 + i * .3), .9 * math.sin(fora * math.pi)), borda=.012, raio=.03)
        q.halo(M @ T(0, .1, 0), (3.6, 2.6), (.4, .6, 1), .09 * on * (1 - fora))
    for i in range(9):                                       # luzes da mesa de corte
        for j in range(3):
            c = lin3(ARCO[(i * 3 + j * 4) % 10]); l = .25 + .9 * max(0, 1 - ((t + acaso(i, j)) % B) / .3)
            q.tela(q.m.branco, T((i - 4) * .34, -1.55 - j * .16, .36 + j * .10) @ R("x", -52), (.24, .09), tinta=c, brilho=l * (1 - .8 * des) + .1, raio=.02, borda=0)
    q.tela(q.m.branco, T(0, -1.75, .42) @ R("x", -52), (3.4, .7), tinta=(.012, .014, .02), raio=.05, borda=.01)
    p = {}
    for i, n in enumerate(("vermelho", "azul", "verde")):
        k = mola(t - .25 - i * .2, 1.6, .5)
        p[n] = T(0, 0, 0) @ R("y", (1 - k) * (220 + 60 * i)) @ S(max(k, .01)) if t > .25 + i * .2 else None
    sub = suave(faixa(t, 1.7, 2.9))
    if sub < 1:
        q.objeto("arcos", T(0, -.4, 1.62 + 2.2 * sub) @ S(max(1.15 * (1 - .4 * sub), .01)) @ R("z", 30 * math.sin(t)), pecas=p, brilho=1.3)
    q.luz((0, -4, 3.5), (.7, .85, 1), 6); q.luz((-3.5, -1, 2), (1, .25, .1), 4 * (1 - des)); q.luz((3.5, -1, 2), (.1, .9, .3), 4 * (1 - des))
    q.poeira((.7, .85, 1), .7, .011)
    legenda(q, t, 1.9, 6.0, "ESTREIA: 30 DE JANEIRO DE 2026", "A RVA VIRA EMISSORA", "um canal de TV no YouTube, com vinhetas feitas no Sora 2", y=895)
    if t > 6.2:
        veu(q, .8 * faixa(t, 6.2, 6.7) * (1 - faixa(t, D - .3, D)))
    q.titulo("MARÇO DE 2026", 960, 868, 38, 6.4, 9.1, "sobe", "bold", OURO, esp=.2, passo=.01)
    q.titulo("A OPENAI ANUNCIA O FIM DO SORA", 960, 950, 84, 6.5, 9.1, "sobe", "preta", passo=.012)
    q.titulo("A EMISSORA SAIU DO AR.", 960, 845, 48, 9.3, D - .1, "foco", "media", CINZA, esp=.1, sai="some")
    q.titulo("A RVA NÃO.", 960, 975, 130, 10.2, D - .1, "bate", "preta", sai="zoom", arco=1, arcoX=t * .12, arcoL=.7)
    q.pos(satura=1.08 - .5 * des * (1 - faixa(t, 10.1, 10.25)), clarao=.5 * (1 - chega(faixa(t, 10.2, 10.8))) * (t >= 10.2))


PROJ = [("H-V5n10yON0", "28 MAR 2026", "REMAKE DA GLOBO VALE DO PARAÍBA"), ("88B42O7Rz_c", "24 MAI 2026", "LINK VANGUARDA 2012, RECRIADA"), ("wdLfxOqSl_I", "FEV 2026", "MINECRAFT × TV VANGUARDA"), ("RFHkfd1eCws", "JUL 2026", "MUSEU DA VANGUARDA NO FORTNITE"), ("ToKhILnRT7k", "11 ABR 2026", "GRUPO RVA DE PRODUÇÕES")]
CAM_P = [(0, -9, 1.4), (-1.0, 0, 1.55), (1.2, 7.5, 1.5), (-1.2, 15, 1.7), (1.0, 22.5, 1.5), (-.6, 30, 1.6), (0, 40, 1.8)]


def projetos(q, t, D):
    """Voo por um corredor de monitores; em cada um a câmera freia, mira e acelera de novo."""
    ini_ = [0, 3.6, 6.0, 8.4, 10.8, D]; i = max(j for j in range(5) if t >= ini_[j]); s = t - ini_[i]; pas = ini_[i + 1] - ini_[i]
    lad = -1 if i % 2 == 0 else 1
    alvo = lambda j: np.array([(-1 if j % 2 == 0 else 1) * 1.75, 2.2 + j * 7.0, 1.55])
    A = alvo(i); prox = alvo(min(i + 1, 4))
    f = rampa(faixa(s, pas - .8, pas + .1)) if i < 4 else 0
    e = chega(faixa(s, 0, 1.2)) if i == 0 else 1
    pa = A + np.array([-lad * 1.15, -4.9 + .5 * faixa(s, 0, pas), .05])
    pb = prox + np.array([lad * 1.15, -4.9, .05])
    olho, mira = mistura(pa, pb, f), mistura(A, prox, suave(f))
    if i == 0:
        olho = mistura(np.array([0, -11, 2.4]), pa, e)
    fim = parte(faixa(t, D - .9, D))
    olho = olho + np.array([0, 3.4 * fim, 0])
    q.camera(olho, mira, 42 + 12 * math.sin(f * math.pi), giro=lad * 11 * math.sin(f * math.pi), foco=float(np.linalg.norm(mira - olho)), abertura=.009)
    q.obt = .8
    q.fundo(1, corA=(.02, .025, .06), corB=(.005, .006, .018), corC=(.15, .25, .8), forca=.6)
    q.neblina(.028, (.012, .016, .04))
    q.estudio(caixaA=(1.3, 1.35, 1.5))
    q.chao(0, rugoso=.14, reflexo=1.0)
    outros = [x for x in TH if x not in [p[0] for p in PROJ]]
    for j, (th, _, _) in enumerate(PROJ):
        P = alvo(j); ld = -1 if j % 2 == 0 else 1
        M = T(*P) @ R("z", -ld * 13)
        tx = q.m.thumb(th if j != 2 or int((t - 6.0) / 1.2) % 2 == 0 else "hJjCIwHUtW8")
        pr = 1 + .02 * max(0, 1 - (t % B) / .2) * (j == i)
        q.tela(tx, M @ S(pr), (3.3, 1.856), brilho=1.08 if j == i else .7, borda=.014, raio=.035)
        q.halo(M @ T(0, .15, 0), (5.2, 3.6), (.4, .55, 1), .10)
        for k in range(8):                                   # telas satélites, nas laterais, sem cobrir as principais
            x = outros[(j * 5 + k * 3) % len(outros)]; sx = -1 if k % 2 else 1
            quadro_foto(q, q.m.thumb(x), T(sx * (3.75 + 1.3 * acaso(j, k)), P[1] + .4 + (k // 2) * 1.7, .8 + 1.35 * ((k // 2 + j) % 3) + .3 * acaso(j * 3 + k, 2) + .05 * math.sin(t + k)) @ R("z", -sx * 30), (1.9, 1.07), brilho=.72)
    for j in range(12):
        y = j * 3.6 - 4
        for sx in (-1, 1):
            q.feixe((sx * 4.4, y, 0), (sx * 4.4, y, 4.5), .02, .05, lin3(ARCO[j % 10]), .5)
    q.luz(tuple(A + np.array([-lad * 1.5, -3, 1.8])), (.8, .9, 1), 6)
    q.poeira((.8, .9, 1), .8, .011, (8, 12, 5), arco=.4)
    for j, (_, d, n) in enumerate(PROJ):
        ini, fi = ini_[j] + (.6 if j == 0 else .08), ini_[j + 1] - (.42 if j < 4 else .75)
        if ini < t < fi:
            veu(q, .75 * faixa(t, ini, ini + .3) * (1 - faixa(t, fi - .3, fi)), alt=380)
        q.titulo(d, 960, 895, 38, ini, fi, "sobe", "bold", OURO, esp=.18, passo=.01)
        q.titulo(n, 960, 975, 84, ini + .08, fi, "sobe", "preta", passo=.009)
    q.pos(clarao=.9 * fim)


def mil(q, t, D):
    """Mil pontos de luz, um por inscrito, formam o número 1.000."""
    n = int(round(1000 * suave(faixa(t, .3, 5.25))))
    im = q.m.pontos("1.000", 1000)
    a = trilho(t, [(0, ((-2.4, -5.4, .7), (-.8, 0, .2))), (5.4, ((1.5, -8.0, .4), (0, 0, .1)), suave), (D, ((0, -8.8, .1), (0, 0, .1)), chega)])
    q.camera(a[0], a[1], 40, foco=float(np.linalg.norm(a[0])), abertura=0)
    q.fundo(2, corA=(.02, .012, .05), corB=(.006, .003, .016), corC=(.25, .1, .5), forca=.8)
    q.chao(-1.9, rugoso=.18, reflexo=1.0)
    est = t - 5.4
    pul = .35 * max(0, 1 - (t % B) / .3) + (1.8 * math.exp(-max(est, 0) * 2.2) if est > 0 else 0)
    pos, cor, tam = [], [], []
    for i in range(1000):
        t0 = .3 + 4.95 * _inv_suave(i / 1000)
        k = chega(faixa(t, t0 - .25, t0 + .8))
        if k <= 0:
            continue
        x, z = im[i]; g = acaso(i) * math.tau; r = 5 + 6 * acaso(i, 1)
        o = np.array([r * math.cos(g), -4 + 9 * acaso(i, 2), r * .55 * math.sin(g) + .5])
        p = mistura(o, np.array([x, .25 * (acaso(i, 3) - .5), z]), k) + (.02 * np.array([math.sin(t * 2 + i), math.sin(t * 1.7 + i * 2), math.cos(t * 2.2 + i)]))
        pos.append(p); c = ARCO[min(int((x + 3.4) / 6.8 * 10), 9) if x > -3.4 else 0]
        cor.append(np.array(lin3(c)) * (1.1 + pul) + .12 + .5 * (1 - k)); tam.append(.055 * (1 + .5 * math.sin(k * math.pi)))
    q.pontos(pos, cor, tam)
    q.poeira((.9, .8, 1), .5, .010, arco=.6)
    txt = f"{n:,}".replace(",", ".")
    if est < 0:
        q.titulo(txt, 1790, 1000, 120, 0, 99, "digita", "preta", passo=0, alinha="d", sai="some")
        q.titulo("INSCRITOS", 1790, 1040, 34, .4, 5.4, "sobe", "bold", OURO, esp=.22, alinha="d")
    veu(q, .7 * faixa(t, 5.4, 5.8))
    q.titulo("1.000 INSCRITOS", 960, 930, 128, 5.4, D - .05, "bate", "preta", arco=1, arcoX=t * .1, arcoL=.7, sai="some")
    q.titulo("AGOSTO DE 2026", 960, 1000, 44, 6.0, D - .05, "sobe", "bold", (1, 1, 1), esp=.24, sai="some")
    q.pos(clarao=.65 * (1 - chega(faixa(est, 0, .7))) if est > 0 else 0, bloom=.6)


def _inv_suave(y):
    a, b = 0.0, 1.0
    for _ in range(12):
        m = (a + b) / 2
        a, b = (m, b) if suave(m) < y else (a, m)
    return (a + b) / 2


def outubro(q, t, D):
    """Cartazes da comemoração giram e se abrem; o disco dos 4 anos aparece ao fundo."""
    a = trilho(t, [(0, ((0, -10, 1.4), (0, 0, 1.2))), (2.4, ((-1.4, -7.0, 1.3), (0, 0, 1.25)), chega), (D - .8, ((1.4, -6.7, 1.5), (0, 0, 1.25)), suave), (D, ((0, -2.2, 1.25), (0, 2, 1.25)), parte)])
    q.camera(a[0], a[1], 42, foco=float(np.linalg.norm(a[0] - a[1])) - .3, abertura=.008)
    q.fundo(3, corA=(.05, .035, .012), corB=(.016, .010, .004), corC=(1, .62, .15), forca=.8)
    q.estudio(caixaA=(1.4, 1.2, .8))
    q.chao(0, rugoso=.2, reflexo=.95)
    ids = ["YXeaIXaw0jY", "EHFphax2_u8", "pjMmELzY-LU"]
    for i, x in enumerate((-2.85, 0, 2.85)):
        k = mola(t - .3 - i * .3, 1.3, .55)
        M = T(x, .3 * abs(i - 1) * -1 + .3, 1.45) @ R("z", (1 - i) * -16 + 180 * (1 - k)) @ S(max(k, .01))
        q.tela(q.m.thumb(ids[i]), M, (2.75, 1.547), brilho=1.05, borda=.014, raio=.03)
        q.feixe((x, 1.8, 5.4), (x, .3, 0), .05, 1.1, (1, .75, .3), .22 * faixa(t, .3 + i * .3, 1 + i * .3))
    q.luz((0, -4, 3.5), (1, .85, .6), 7)
    q.poeira((1, .8, .4), 1.2, .013, vento=(.1, 0, .2), arco=.5)
    legenda(q, t, .9, D - .5, "OUTUBRO DE 2026", "COMEÇA A FESTA DOS 4 ANOS", "e a retrospectiva encontra o presente", y=895)
    q.pos(clarao=parte(faixa(t, D - .6, D)))
