from base import *


def ano2023(q, t, D):
    """O ano em cromo; a câmera rasteja no chão e atravessa o zero."""
    k = parte(faixa(t, 3.8, D))
    a = trilho(t, [(0, ((-5.2, -4.2, .35), (.6, 0, .95))), (2.6, ((-1.6, -7.2, .8), (0, 0, 1.0)), chega), (3.5, ((-.95, -6.9, .9), (-.7, 0, 1.0)), linear), (D, ((-.81, .5, 1.0), (-.81, 8, 1.0)), lambda u: lim(u) ** 2.7)])
    q.camera(a[0], a[1], 40 + 16 * k, foco=max(np.linalg.norm(a[0]) - .6, 1.2), abertura=.008, giro=-5 * (1 - faixa(t, 0, 2.6)))
    q.fundo(3, corA=(.03, .03, .1), corB=(.01, .008, .025), corC=(.12, .22, .7), forca=.6)
    q.chao(0, rugoso=.25)
    v = q.m.video("primeiro_a", t); cm = q.m.cor_media("primeiro_a")
    def g(i):
        e = mola(t - .1 - i * .15, 1.8, .55)
        return T(0, 0, 3.5 * (1 - e)) @ R("y", 25 * (1 - e)) if t > .1 + i * .15 else None
    ano(q, "2023", T(0, 0, 1.02), k=g, brilho=1.25)
    q.tela(v, T(-.81, 1.6, 1.0), (2.9, 2.18), modo=1, brilho=1.3 * faixa(t, .8, 1.6), raio=.06, chiado=.5 * (1 - faixa(t, 1, 2)))
    q.luz((-.8, .8, 1.2), cm, 9); q.luz((3, -3, 2.5), (.5, .6, 1), 5)
    q.poeira((.8, .85, 1), .6, .011)
    cortina(q, 1 + faixa(t, 0, .55))
    q.titulo("O NASCIMENTO", 960, 950, 92, 1.5, 5.0, "abre", "leve", esp=.3, sai="some")


def primeiro(q, t, D):
    """Sai de dentro da tela do primeiro vídeo e revela a TV, o videocassete e a fita."""
    d0 = dist_cheia(1.2, 38)
    a = trilho(t, [(0, ((-.16, -.5 - d0 * .97, 1.42), (-.16, 0, 1.42))), (3.4, ((1.5, -5.2, 1.9), (.1, 0, 1.2)), rampa), (7.4, ((-2.0, -5.6, 1.3), (0, 0, 1.08)), suave), (D, ((-3.5, -3.7, .75), (.1, -.2, 1.05)), suave)])
    q.camera(a[0], a[1], 38, abertura=.009, foco=float(np.linalg.norm(a[0] - np.array([0, -.4, 1.3]))))
    q.fundo(3, corA=(.03, .025, .05), corB=(.008, .006, .012), corC=(.35, .18, .1), forca=.8)
    q.chao(0, rugoso=.4, cor=(.014, .011, .012))
    nome, ini = ("primeiro_a", 7.2) if t < 4.2 else ("primeiro_c", 0) if t < 7.2 else ("primeiro_b", 0)
    v = q.m.video(nome, t if nome == "primeiro_a" else t - (4.2 if nome == "primeiro_c" else 7.2), ini=0 if ini == 0 else 0)
    cm = q.m.cor_media(nome)
    troca = max(0, 1 - abs(t - 4.2) * 6, 1 - abs(t - 7.2) * 6)
    tv(q, T(0, 0, 1.36), v, cm, chiado=troca, brilho=1.12)
    q.objeto("videocassete", T(0, .15, .26) @ S(1.05))
    q.tela(q.m.branco, T(.82, -.665, .31), (.5, .1), brilho=0.0)
    q.letreiro("30:01:23" if int(t * 2) % 2 else "30 01 23", T(.82, -.69, .31), .13, "osd", (.1, 1, .75), brilho=2.2)
    e = chega(faixa(t, 4.6, 6.6))                       # a fita entra no videocassete
    q.objeto("fita", T(mistura(-3.4, -.42, e), mistura(-3.6, -1.35 + 1.1 * suave(faixa(t, 6.6, 7.4)), e), mistura(1.6, .33, e)) @ R("z", 70 * (1 - e)) @ R("x", -90 + 40 * (1 - e)) @ S(.62))
    for i in range(4):
        q.objeto("fita", T(2.3, .2 - i * .03, .09 + i * .155) @ R("z", -18 + 11 * acaso(i)) @ R("x", -90) @ S(.62))
    q.luz((3.2, -2.5, 3), (1, .62, .35), 7)
    q.feixe((-3.5, 2.5, 5.5), (-.5, 0, 0), .05, 1.5, (1, .7, .45), .12)
    q.poeira((1, .8, .6), .6, .011)
    q.pos(sombra=(.98, .97, 1.04), luz=(1.06, 1.0, .92), aberra=.0025)
    legenda(q, t, 1.9, 6.4, "30 DE JANEIRO DE 2023", "O PRIMEIRO VÍDEO", "Vanguarda TV 2007: Propagandas Clássicas (Intervalo)")
    legenda(q, t, 6.8, D - .15, "REDE VANGUARDA ARQUIVOS", "CRIADO POR DANIEL AVILA", "aos 14 anos, para guardar a memória da TV do Vale do Paraíba")


FOLHAS = [("flip_agenda", 0, 0, -4), ("flip_news", 3.4, .5, 5), ("flip_servico", 6.7, -.4, -3), ("flip_previsao", 10.1, .35, 6), ("flip_comunidade", 13.5, -.2, -5), ("flip_20anos", 16.9, .3, 3)]


def flipaclip(q, t, D):
    """Mesa de desenho vista de cima: as recriações quadro a quadro, uma por compasso."""
    i = min(int(t / 1.8), 5); f = rampa(faixa(t - i * 1.8, 1.25, 1.8)) if i < 5 else 0
    x = mistura(FOLHAS[i][1], FOLHAS[min(i + 1, 5)][1], f); y = mistura(FOLHAS[i][2], FOLHAS[min(i + 1, 5)][2], f); g = mistura(FOLHAS[i][3], FOLHAS[min(i + 1, 5)][3], f)
    fin = suave(faixa(t, 10.6, 12.2))
    h = mistura(3.0 - .25 * faixa(t % 1.8, 0, 1.3) + .9 * math.sin(f * math.pi), 8.6, fin)
    x, y = mistura(x, 8.4, fin), mistura(y, 0, fin)
    q.camera((x + .15, y - .9 - fin * 2.5, h), (x, y, 0), 40 + 6 * fin, giro=-g * .7 * (1 - fin), abertura=.006, foco=h)
    q.fundo(0, corA=(.05, .1, .1), corB=(.03, .06, .06), corC=(0, 0, 0))
    q.estudio(ceu=(.9, .85, .75), solo=(.3, .25, .2), caixaA=(1, .9, .7))
    q.tela(q.m.imagem("fontes/base_corte.jpg"), T(8.4, 0, -.05) @ R("x", -90), (32, 18), modo=3, brilho=.9, raio=0, res=(900, 500))
    for n, (nome, px, py, gi) in enumerate(FOLHAS):
        k = mola(t - max(n * 1.8 - .5, -9), 1.7, .6) if n else 1
        if k <= 0:
            continue
        M = T(px, py, .02 + 1.6 * (1 - k)) @ R("z", gi + 30 * (1 - k)) @ R("x", -90 + 50 * (1 - k))
        q.tela(q.m.preto, T(px + .06, py - .07, .0) @ R("z", gi) @ R("x", -90), (2.86, 1.92), alfa=.35 * lim(k), raio=.1)
        q.tela(q.m.branco, M, (2.8, 1.86), modo=3, brilho=.86, tinta=(1, .985, .95), raio=.02, res=(700, 460))
        v = q.m.video(nome, t - n * 1.8 + .3, vel=1.5, ini=2.6 if n == 3 else 0)
        q.tela(v, M @ T(0, -.012, .06), proporcao(v, 1.44), raio=.01, brilho=.95)
        for j in range(9):
            q.tela(q.m.preto, M @ T(-1.25 + j * .3125, -.01, .87), (.06, .06), raio=.03, brilho=0)
    q.pos(vinheta=.5, bloom=.25, anamorf=0, satura=1.12, grao=.022, aberra=.0012, sombra=(1.0, .97, .93))
    veu(q, .7 * faixa(t, .3, .9) * (1 - faixa(t, 10.1, 10.6)), alt=380)
    q.titulo("FEVEREIRO A ABRIL DE 2023", 960, 850, 40, .5, 10.4, "sobe", "bold", OURO, esp=.16, passo=.012)
    q.titulo("VINHETAS REDESENHADAS", 960, 935, 96, .7, 10.4, "sobe", "preta", passo=.015)
    q.titulo("quadro a quadro, no FlipaClip", 960, 1010, 64, 1.7, 10.4, "sobe", "mao", (1, .9, .55), passo=.014)
    q.titulo("2023", 960, 600, 330, 11.4, D - .1, "bate", "preta", sai="zoom", esp=.02)
    q.pos(clarao=chega(faixa(t, D - .35, D)) * .9, corClarao=(1, .8, .4))


def vinteanos(q, t, D):
    """Praça Santa Terezinha, Taubaté: bokeh dourado, o '20' em ouro e a arte da festa."""
    u = t / D
    a = trilho(t, [(0, ((-3.4, -3.4, .7), (-1.2, 0, 1.3))), (3.4, ((-.2, -6.5, 1.5), (.1, 0, 1.32)), chega), (D - 1.0, ((2.5, -5.4, 1.15), (.45, 0, 1.35)), suave), (D, ((2.05, .2, 1.45), (2.0, 6, 1.45)), parte)])
    q.camera(a[0], a[1], 38, abertura=.011, foco=max(1.5, float(np.linalg.norm(a[0]) - .2)))
    q.fundo(3, corA=(.12, .06, .015), corB=(.05, .02, .006), corC=(1, .55, .15), forca=1.6)
    q.estudio(ceu=(.6, .4, .18), solo=(.08, .04, .01), caixaA=(1.7, 1.3, .8), caixaB=(1.4, .85, .4))
    q.chao(0, cor=(.03, .016, .006), rugoso=.3)
    for i, d in enumerate("20"):
        k = mola(t - .1 - i * .3, 1.6, .5)
        q.objeto("digitos", T(-2.35 + i * 1.55, -.3 + i * .15, 1.02 + 2.6 * (1 - k)) @ R("z", 18 - 90 * (1 - k) + 10 * math.sin(t * .7 + i)), so={f"d{d}"}, tinta=(1.0, .62, .16), metal=1, rugoso=.16)
    im = q.m.imagem("../rva-4-anos/referencias/imagens/vanguarda-20-anos.jpg")
    k = chega(faixa(t, .9, 2.1))
    vira = rampa(faixa(t, 4.8, 5.8)); Mq = T(2.0, 1.3, 1.55 - 2 * (1 - k)) @ R("z", -8 + 180 * vira)
    if vira < .5:
        quadro_foto(q, im, Mq, (4.3, 2.42), alfa=k, brilho=.95)
    else:                                                    # verso: a vinheta de 20 anos recriada por ele no FlipaClip
        quadro_foto(q, q.m.video("flip_20anos", t - 5.0), Mq @ R("z", 180), (4.3, 2.42), alfa=k, brilho=.95)
    for i in range(6):
        x = -5 + i * 2.1
        q.feixe((x, 3, 5.8), (x + 1.6 * math.sin(t * .9 + i * 1.7), .6, 0), .03, .7, (1, .62, .25), .22)
    q.luz((-1, -3, 3), (1, .7, .35), 10); q.luz((3.5, -1, .8), (1, .5, .2), 5)
    q.poeira((1, .75, .35), 1.6, .017, vento=(.05, .02, -.12))
    q.pos(clarao=(1 - chega(faixa(t, 0, .7))) * .9 + parte(faixa(t, D - .5, D)), corClarao=(1, .85, .5), sombra=(1.0, .96, .92), luz=(1.06, 1, .9))
    carimbo(q, t, "21 AGO 2023", .6, 5.0)
    legenda(q, t, 1.0, 5.2, "LINK VANGUARDA ESPECIAL", "PRAÇA SANTA TEREZINHA, TAUBATÉ", "a emissora completava 20 anos no ar")
    legenda(q, t, 5.5, D - .4, "21 DE AGOSTO DE 2023", "E ELE ESTAVA LÁ", None)


def visita(q, t, D):
    """Corredor do arquivo: monitores com chiado até a única tela que vai acender."""
    y = 24 * (.35 * t / D + .65 * parte(t / D)) - 4
    q.camera((.12 * math.sin(t * 1.3), y, 1.45), (0, y + 5, 1.5), 50 + 14 * parte(t / D), foco=4.5, abertura=.008)
    q.fundo(0, corA=(.01, .015, .03), corB=(.004, .005, .01), corC=(.05, .1, .2))
    q.neblina(.07, (.012, .02, .045))
    q.chao(0, rugoso=.28, reflexo=1.0, cor=(.006, .008, .012))
    q.obt = .7
    nomes = ["espaco", "madrugada", "comunidade", "servico05", "arte", "central19", "prisma", "telejornais"]
    for i in range(14):
        for s in (-1, 1):
            for h in range(2):
                yy = i * 2.0
                if yy < y - .5 or yy > y + 20:
                    continue
                n = i * 4 + h * 2 + (s > 0)
                acende = 1 - faixa(yy - y, 5.5, 9.0)      # cada monitor acende quando a câmera chega perto
                vivo = acaso(n, 3) > .22
                tex = q.m.video(nomes[n % 8], t)
                M = T(s * (1.95 + .05 * h), yy, .85 + h * 1.28) @ R("z", -s * 62) @ S(.72)
                q.objeto("tv", M)
                ch = mistura(1.0, .06, acende) if vivo else 1.0
                q.tela(tex, M @ TV_TELA, (1.66, 1.26), modo=1, bojo=.08, raio=.1, chiado=ch, semente=n, brilho=mistura(.8, 1.25, acende if vivo else 0))
                if vivo and acende > .1 and yy < y + 6:
                    q.halo(M @ T(-.16, -.5, .06), (3.2, 2.5), (.45, .55, .9), .10 * acende)
    q.tela(q.m.branco, T(0, 26, 1.6), (3.4, 2.1), brilho=1.5 + 5 * parte(t / D), raio=.05)
    q.halo(T(0, 25.9, 1.6), (13, 9), (.8, .9, 1), .5)
    q.luz((0, y + 2.5, 2.4), (.5, .65, 1), 15); q.luz((0, y + 6.5, 1.5), (.6, .75, 1), 16)
    q.poeira((.7, .8, 1), .8, .01)
    q.pos(clarao=parte(faixa(t, D - .5, D)), aberra=.003, vhs=.25)
    legenda(q, t, .6, D - .5, "2 DE SETEMBRO DE 2023", "PRIMEIRA VISITA À EMISSORA", "TV Vanguarda, São José dos Campos")


def agenda(q, t, D):
    """A raridade: a tela explode em janelas coloridas, como na própria vinheta."""
    v = q.m.video("agenda", t - .15, laco=False); cm = q.m.cor_media("agenda")
    z = trilho(t, [(0, ((0, -dist_cheia(2.7, 40) * 1.0, 1.7), (0, 0, 1.7))), (.5, ((0, -3.9, 1.7), (0, 0, 1.7)), chega), (6.2, ((-1.5, -5.6, 1.75), (0, 0, 1.62)), suave), (D, ((-1.9, -6.4, 1.9), (0, 0, 1.45)), linear)])
    q.camera(z[0], z[1], 40, abertura=.006, foco=float(np.linalg.norm(z[0] - np.array([0, 0, 1.7]))))
    q.fundo(0, corA=(.10, .12, .2), corB=(.03, .03, .06), corC=(.4, .2, .5))
    q.chao(0, rugoso=.2, reflexo=1.0, cor=(.02, .02, .03))
    q.tela(v, T(0, 0, 1.7), (4.8, 2.7), brilho=1.08, raio=.03, borda=.02)
    q.halo(T(0, .1, 1.7), (10, 6.5), tuple(cm), .5)
    pal = [(1, .1, .45), (0, .65, .95), (1, .5, 0), (.2, .8, .15), (.55, .2, 1), (1, .8, 0)]
    for i in range(46):
        a, r = acaso(i) * math.tau, 3.2 + 4.2 * acaso(i, 1)
        k = chega(faixa(t, .1 + .5 * acaso(i, 2), 1.7))
        p = (math.cos(a) * r * k * 1.35, 1.4 + 3 * acaso(i, 3), 1.7 + math.sin(a) * r * k * .7)
        if p[2] < .2:
            continue
        g = t * 14 * (acaso(i, 4) - .5)
        q.tela(q.m.branco, T(*p) @ R("z", g + 40 * (acaso(i, 5) - .5)) @ R("x", g), (.75, .5), tinta=lin3(pal[i % 6]), brilho=.75, alfa=k * .9, raio=.03, borda=.02)
    q.luz((0, -1.5, 1.8), cm, 10)
    q.poeira((1, 1, 1), .7, .011, arco=1)
    q.pos(clarao=1 - chega(faixa(t, 0, .6)), bloom=.4)
    legenda(q, t, 5.6, D - .55, "A RARIDADE", "AGENDA VANGUARDA  2011–2019", "uma vinheta que não estava no YouTube", y=900, corpo=74)
    cortina(q, faixa(t, D - .5, D))
