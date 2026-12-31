from base import *

T25 = ["3vjRIz9HRWI", "WaBAjq3SdSA", "jBrd_efyNks", "CrzqQzE4cQc", "HSy_oawGBNI", "y2VghLjSOA0", "x8MAC2maWoc", "9lWI-3-2IkE", "t96BJIZd4FM", "g1x7X9SxJhY", "QAtPU6K59GI", "aYKFCcmCQ_g", "1vXf8dwfjHs", "j0BJs4yy9v4", "aKhaDx7nrGU", "lprpIoeT0IM", "udlHmSTm3nI", "_HnuD3JR_Nw", "4Jnd7EXNxhs", "PFRWMF0JYZU", "X9j7hsqVM3c", "ygSykzb6KNw"]


def ano2025(q, t, D):
    """O ano em algarismos que se abrem em telas: expansão."""
    a = trilho(t, [(0, ((0, -2.2, 4.6), (0, .2, 1))), (2.6, ((-2.4, -6.6, .55), (0, 0, 1.05)), chega), (D - .8, ((2.2, -7.0, .8), (0, 0, 1.05)), suave), (D, ((2.43, -3.2, 1.1), (2.43, 0, 1.05)), parte)])
    q.camera(a[0], a[1], 40, foco=float(np.linalg.norm(a[0] - a[1])) - .3, abertura=.008)
    q.fundo(1, corA=(.05, .015, .06), corB=(.014, .005, .02), corC=(.6, .15, .5), forca=.8)
    q.estudio(caixaA=(1.4, 1.1, 1.2), caixaB=(1.1, .5, 1.2))
    q.chao(0, rugoso=.18)
    def g(i):
        e = mola(t - .15 - i * .12, 1.5, .5)
        return S(max(e, .01)) @ R("z", 180 * (1 - e))
    ano(q, "2025", T(0, 0, 1.02), k=g, brilho=1.25)
    for i in range(14):
        k = chega(faixa(t, 1.2 + i * .09, 2.6 + i * .09)); g_ = math.tau * i / 14 + t * .12
        n = ["memoria1", "memoria3", "bit_a", "interprog25", "servico_agenda", "com_c", "imaginaria27", "basti_a", "inaug_a", "origem_b", "origem_d", "bit_c", "basti_d", "com_e"][i]
        quadro_foto(q, q.m.video(n, t), T(math.sin(g_) * 6.4 * k, 3.4 + math.cos(g_) * 1.7 * k, 2.75 + .85 * math.sin(i * 2.4)) @ R("z", 12 * math.sin(g_)), (1.7, 1.0), alfa=k, brilho=.8)
    q.luz((-3, -3, 3), (1, .5, .9), 7); q.luz((3, -3, 2), (.5, .6, 1), 6)
    q.poeira((1, .7, 1), .8, .011, arco=.6)
    cortina(q, 1 + faixa(t, 0, .55))
    q.titulo("A EXPANSÃO", 960, 950, 92, 2.0, 6.2, "abre", "leve", esp=.3, sai="some")


def doisanos(q, t, D):
    """O logo dos dois anos: os triângulos se abrem e o 2 arco-íris salta para fora."""
    a = trilho(t, [(0, ((0, -4.2, .6), (0, 0, .1))), (3, ((-2.8, -7.4, .7), (0, 0, 0)), chega), (D, ((2.4, -7.9, .3), (0, 0, -.05)), suave)])
    q.camera(a[0], a[1], 38, foco=float(np.linalg.norm(a[0])) - .3, abertura=.007)
    q.fundo(3, corA=(.03, .03, .07), corB=(.008, .008, .02), corC=(.3, .4, 1), forca=.7)
    q.chao(-1.6, rugoso=.2)
    q.estudio(caixaA=(1.4, 1.35, 1.3), ceu=(.25, .28, .4))
    e = chega(faixa(t, .2, 1.3)); k = mola(t - .6, 1.7, .42)
    q.objeto("dois", pecas={"triE": T(1.75 * (1 - e), 0, 0) @ R("y", -30 * (1 - e)), "triD": T(-1.75 * (1 - e), 0, 0) @ R("y", 30 * (1 - e)), "num2": T(0, -.5 * k + 1.2 * (1 - k), 0) @ R("z", 200 * (1 - min(k, 1.2))) @ S(max(1.08 * k, .01)) if t > .6 else None}, brilho=1.3)
    for i, n in enumerate(("taubate_a", "taubate_b")):
        k2 = chega(faixa(t, 1.8 + i * .3, 3 + i * .3)); s = -1 if i == 0 else 1
        quadro_foto(q, q.m.video(n, t), T(s * (4.9 - 0 * k2), 2.6, .9 + 3 * (1 - k2)) @ R("z", -s * 16), (3.7, 2.08), alfa=k2, brilho=.85)
    q.luz((0, -3.5, 2), (1, 1, 1), 5)
    q.poeira((1, 1, 1), .9, .012, arco=1)
    legenda(q, t, 1.2, D - .2, "30 DE JANEIRO DE 2025", "2 ANOS DE RVA", "especial gravado em frente à emissora, em Taubaté", y=890)


MULTI = [("memoria1", "MEMÓRIA VANGUARDA", "01 FEV 2025"), ("bit_a", "VINHETAS EM 8-BIT", "16 FEV 2025"), ("basti_a", "BASTIDORES DE 2003", "03 JAN 2025"), ("interprog25", "INTERPROGRAMA 2025", "02 JAN 2025")]


def multitela(q, t, D):
    """Parede plana 5x5: zoom sincronizado em uma tela por compasso."""
    pos = [(1, 1), (3, 2), (0, 3), (4, 0)]
    i = min(int(t / C), 3); s = t - i * C
    def alvo(j):
        c, l = pos[j]; return np.array([(c - 2) * 3.35, 0, (l - 2) * 1.95])
    zi, zo = chega(faixa(s, 0, .7)), parte(faixa(s, C - .4, C))
    ab = 11.5
    p0 = np.array([0, 0, 0.]); A = alvo(i)
    k = zi * (1 - zo)
    d = mistura(ab, 2.55 + .25 * (1 - s / C), k)
    c = mistura(p0, A, k)
    q.camera((c[0] + .5 * math.sin(t * .7) * k, -d, c[2] + .1), c, 42, giro=(-7 if i % 2 else 7) * (1 - k), foco=d, abertura=.006)
    q.obt = .8
    q.fundo(0, corA=(.02, .01, .04), corB=(.006, .004, .014), corC=(.3, .1, .4))
    nomes = ["memoria3", "servico_agenda", "com_c", "flip_news", "origem_b", "origem_d", "bit_b", "bit_c", "basti_d", "inaug_a", "com_e", "taubate_a", "ia_f", "central2018", "inst2018", "jv_f"]
    for l in range(-1, 6):
        for co in range(-1, 6):
            j = next((n for n, pp in enumerate(pos) if pp == (co, l)), None)
            n = MULTI[j][0] if j is not None else nomes[(co * 5 + l * 3 + 8) % 16]
            pul = max(0, 1 - (t % B) / .25) * (.5 if (co + l + int(t / B)) % 2 else .15)
            foc = j == i
            quadro_foto(q, q.m.video(n, t, ini=1.6 if n.startswith('bit') else 0), T((co - 2) * 3.35, -.25 * k if foc else .5 * acaso(co * 7 + l), (l - 2) * 1.95), (3.2, 1.8), brilho=mistura(.7 + pul, 1.1 if foc else .35, k), borda=.02 if foc else .008)
    veu(q, .7 * k, alt=380)
    for j, (_, tit, dt) in enumerate(MULTI):
        q.titulo(dt, 960, 888, 40, j * C + .35, j * C + C - .3, "sobe", "bold", OURO, esp=.16, passo=.012)
        q.titulo(tit, 960, 975, 96, j * C + .4, j * C + C - .3, "sobe", "preta", passo=.012)
    q.pos(aberra=.002 + .006 * (1 - k), bloom=.4)


def obrigado(q, t, D):
    """Uma TV sozinha no escuro, a câmera se afasta. O vídeo se chamava 'Obrigado Por Tudo!'."""
    a = trilho(t, [(0, ((-.16, -2.7, 1.05), (-.16, 0, .98))), (D, ((1.2, -9.5, 2.3), (0, 0, 1.25)), suave)])
    q.camera(a[0], a[1], 36, foco=float(np.linalg.norm(a[0])) - .3, abertura=.008)
    q.fundo(2, corA=(.006, .009, .024), corB=(.002, .003, .008), corC=(.03, .05, .14), forca=.35)
    q.chao(0, rugoso=.45, reflexo=.7)
    ap = D - 1.2; lg = 1 - faixa(t, ap, ap + .42)
    tv(q, T(0, 0, .93), q.m.preto, (.45, .55, .9), brilho=1.0, chiado=.10 + .25 * faixa(t, 6, ap), ligar=max(lg, 0), luz=2.6)
    if lg >= 1:
        M = T(-.16, -.60, .99)
        for j, (x, z) in enumerate((("OBRIGADO", .13), ("POR TUDO!", -.13))):
            q.letreiro(x, M @ T(0, 0, z), .215, "preta", (.85, .92, 1), brilho=1.5, letra=lambda i, n, j=j: (np.eye(4), faixa(t, .4 + j * .5 + i * .06, .6 + j * .5 + i * .06)))
    q.poeira((.75, .85, 1), 1.3, .016, vento=(.1, .02, -.5), volume=(12, 12, 7))
    q.pos(satura=.7, vinheta=.9, fade=faixa(t, D - .5, D), sombra=(.88, .96, 1.15))
    carimbo(q, t, "16 FEV 2025", 1.0)
    q.titulo("PELA SEGUNDA VEZ, O CANAL PAROU.", 960, 950, 66, 3.6, D - 1.2, "foco", "leve", esp=.08, sai="some", passo=.02)


def marco2025(q, t, D):
    """O sinal volta: ondas de rádio e cortes no pulso da música."""
    seq = ["origem_b", "memoria3", "servico_agenda", "bit_c", "origem_d", "com_c", "interprog25", "memoria1"]
    i = min(int(t / B), 7); s = t % B
    q.camera((0, -6 + .9 * chega(s / B), 0), (0, 0, 0), 40, giro=(1 if i % 2 else -1) * 5 * (1 - chega(s / B)), foco=6, abertura=0, mao=0); q.obt = 0
    q.fundo(1, corA=(.03, .04, .1), corB=(.01, .01, .03), corC=(.2, .4, 1), forca=.8)
    v = q.m.video(seq[i], s + .8)
    q.tela(v, T(0, .6, 0) @ S(1 + .12 * (1 - chega(s / B))), proporcao(v, 3.5), brilho=1.05, borda=.02, chiado=.7 * (1 - faixa(s, 0, .12)))
    for j in range(6):
        k = ((t * .9 + j / 6) % 1.0)
        q.tela(q.m.branco, T(0, .8, 0) @ R("x", 0), (k * 15, k * 15), raio=k * 7.45, alfa=.0 if k < .02 else .10 * (1 - k), tinta=lin3(ARCO[(j * 2 + 1) % 10]), borda=.05)
    q.poeira((.8, .9, 1), 1, .012, arco=.8)
    q.pos(clarao=.5 * (1 - faixa(s, 0, .15)), vhs=1.2 * (1 - faixa(s, 0, .2)), fade=1 - faixa(t, 0, .1))
    veu(q, .72, 0, 330); veu(q, .55, alt=360)
    q.titulo("MARÇO DE 2025", 960, 120, 58, .1, D - .05, "digita", "bold", OURO, esp=.2, passo=.02, sai="some")
    q.titulo("O SINAL VOLTA", 960, 985, 130, .3, D - .05, "bate", "preta", sai="zoom")


FALAS = [("“manoooo pq fez isso”", -1.72, 2.05, 1.5), ("“Oxe, mas eu gostava dos arquivos da tv vanguarda....”", .1, .52, 2.5), ("“Por que trocou de canal?”", 1.82, 1.08, 3.4)]


def danicraft(q, t, D):
    """Maio: o nome se embaralha, os vídeos queimam e os comentários perguntam por quê."""
    q.camera((1.3 * math.sin(t * .28), -8.0 + .22 * t, 1.75), (0, 0, 1.6), 42, foco=7.2 - .22 * t, abertura=.008)
    q.fundo(3, corA=(.06, .022, .008), corB=(.016, .006, .004), corC=(.9, .3, .05), forca=.7)
    q.estudio(ceu=(.4, .2, .12), caixaA=(1.4, .9, .6))
    q.chao(0, rugoso=.3)
    nomes = ["primeiro_a", "agenda", "plantao", "previsao", "news", "dvd_a", "q500_f", "mega_c", "flip_news", "jv_c", "espaco", "madrugada", "comunidade", "bit_a", "site_a"]
    for i in range(15):
        c, l = i % 5, i // 5
        dz = faixa(t, 1.6 + acaso(i) * 3.2, 2.9 + acaso(i) * 3.2)
        if dz < 1:
            quadro_foto(q, q.m.video(nomes[i], t), T((c - 2) * 2.5, 2.2 + .3 * acaso(i, 2), .75 + l * 1.32 + .5 * dz) @ R("y", 10 * dz * (acaso(i, 1) - .5)), (2.2, 1.18), brilho=.75, dissolve=dz * 1.02, semente=i * 3.7)
    A, Z = "REDE VANGUARDA ARQUIVOS", "DANICRAFT2000"
    k = faixa(t, .9, 2.5)
    base = A if k < .5 else Z
    n = int(round(mistura(len(A), len(Z), k)))
    alf = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    if 0 < k < 1:
        base = "".join(Z[i] if i < len(Z) and i / len(Z) < (k - .35) * 1.7 else alf[int(acaso(i, int(t * 22)) * 36)] for i in range(n))
    if t < 5.5:
        q.titulo(base, 960, 235, mistura(104, 122, k), 0 if t > .3 else t - 1, 5.5, "digita", "preta", passo=0, sai="some", cor=(1, 1, 1) if k < 1 else (1, .82, .45))
    ca = mola(t - 2.6, 1.8, .5)
    if t > 2.6:
        q.tela(q.m.imagem("fontes/avatar_danicraft.jpg"), T(0, .4, 2.0 - .05 * math.sin(t * 2)) @ R("z", 60 * (1 - ca) + 8 * math.sin(t)) @ S(max(ca, .01) * (1 - faixa(t, D - 1.9, D - 1.5) * .98)), (1.7, 1.7), raio=.85, borda=.03, brilho=1.05)
    for i, (f, x, z, t0) in enumerate(FALAS):
        e = mola(t - t0 - 1.0, 1.8, .6); s = 1 - faixa(t, D - 2.0, D - 1.6)
        if t > t0 + 1.0 and s > 0:
            w = q.m.medir("media", f)[1] * .25 + .45
            M = T(x, -1.7 + .35 * i, z + .06 * math.sin(t * 1.3 + i * 2)) @ R("z", -x * 3) @ S(max(e, .01) * .82)
            q.tela(q.m.branco, M, (w, .5), tinta=(.05, .05, .065), brilho=1, raio=.25, alfa=.93 * s, borda=.008)
            q.letreiro(f, M @ T(0, -.02, -.0), .25, "media", (1, 1, 1), brilho=1.1, alfa=s)
    q.luz((0, -3, 2), (1, .6, .3), 7)
    q.poeira((1, .55, .2), 1.5, .013, vento=(.1, 0, .35))
    carimbo(q, t, "MAI 2025", .2, 5.5, y=1010)
    q.titulo("...E VEIO O ARREPENDIMENTO.", 960, 600, 96, D - 1.75, D, "foco", "preta", passo=.012, sai="some")
    q.pos(fade=.62 * faixa(t, D - 2.0, D - 1.5), sombra=(1.02, .97, .93))


def junho(q, t, D):
    """A volta: mosaico curvo gigante montado com as publicações reais de 2025."""
    a = trilho(t, [(0, ((0, 2.6, 2.6), (0, 7, 2.6))), (4.2, ((-2.6, -4.2, 2.2), (-.4, 7, 2.7)), chega), (9.4, ((3.0, -3.2, 3.2), (1.1, 7, 2.7)), suave), (D - .9, ((.6, -5.6, 2.3), (0, 7, 2.8)), rampa), (D, ((0, 3.4, 2.75), (0, 8, 2.75)), parte)])
    q.camera(a[0], a[1], 50, foco=float(6.4 - a[0][1]), abertura=.007)
    q.fundo(1, corA=(.015, .03, .07), corB=(.005, .008, .02), corC=(.1, .35, .9), forca=.8)
    q.chao(0, rugoso=.15, reflexo=1.0)
    for l in range(5):
        for c in range(11):
            n = l * 11 + c; r = math.hypot(c - 5, l - 2)
            k = chega(faixa(t, .2 + r * .17 + .2 * acaso(n), 1.5 + r * .17 + .2 * acaso(n)))
            if k <= 0:
                continue
            g = math.radians((c - 5) * 12.2)
            M0 = np.array([8.5 * math.sin(g), 8.5 * math.cos(g) - 1.6, .7 + l * 1.05])
            f = np.array([(acaso(n, 1) - .5) * 16, -6 + 5 * acaso(n, 2), 5 * acaso(n, 3)])
            p = mistura(f, M0, k)
            on = .16 * max(0, 1 - ((t + c * .07) % C) / .5)
            quadro_foto(q, q.m.thumb(T25[(c * 4 + l * 7) % 22]), T(*p) @ R("z", -math.degrees(g) + 200 * (1 - k)) @ R("x", 120 * (1 - k)), (1.74, .98), brilho=.82 + on, borda=.006)
    q.luz((0, 1, 4), (.7, .85, 1), 8)
    q.poeira((.8, .9, 1), .9, .012, arco=.8)
    legenda(q, t, .8, 4.6, "JUNHO DE 2025", "A RVA DE NOVO NO AR", "vídeos novos e o acervo sendo repostado aos poucos")
    q.forma(960, 540, 1920, 1080, (.004, .008, .02, .62 * faixa(t, 4.6, 5.1) * (1 - faixa(t, D - .5, D - .2))))   # escurece o mosaico atrás do número
    n1 = int(13822 * chega(faixa(t, 4.9, 7.2)))
    q.titulo(f"{n1:,}".replace(",", "."), 960, 590, 250, 4.8 if t > 4.8 else 99, 9.2, "digita", "preta", passo=0, sai="zoom", arco=1, arcoX=t * .08, arcoL=.6, sombra=.9)
    q.titulo("VISUALIZAÇÕES EM “TODAS AS VINHETAS COMEMORATIVAS”", 960, 680, 46, 5.3, 9.2, "sobe", "bold", passo=.006, sai="some", sombra=.9)
    for i, p in enumerate(("REPOSTAR.", "RESTAURAR.", "RECRIAR.")):
        q.titulo(p, 960, 620, 210, 9.6 + i * B * 2, 9.6 + i * B * 2 + B * 2 - .03 if i < 2 else D - .3, "bate", "preta", sai="some" if i < 2 else "zoom", sombra=.8)
    q.pos(clarao=.7 * (1 - chega(faixa(t, 0, .7))))
    cortina(q, faixa(t, D - .5, D))
