"""Vilões da série."""
import math

import numpy as np

from .comum import *  # noqa: F401,F403
from .curvas import achatar


def prefeito(t):
    """Prefeito Fake. Coordenadas do desenho original (1280x720)."""
    CIANO, CIANO_L = (40, 226, 240), (0, 130, 158)
    AZ, AZ_L = (34, 46, 100), (12, 16, 48)
    COURO = (92, 56, 30)
    CAB, CAB_L = (72, 44, 20), (34, 18, 6)
    MAD, MAD_L = (166, 88, 34), (92, 40, 10)
    W = 3.8

    # braço de trás
    with t.peca("256,206* 214,226 168,264 128,314 104,366 97,404 104,426 124,434 146,424 156,392 190,330 236,270", PELE, linha=W, sombra=8):
        t.traco("112,430 116,416 114,404", 2.6, PELE_LINHA, afina=(1, 0.2))
        t.traco("126,434 131,420 129,408", 2.6, PELE_LINHA, afina=(1, 0.2))
    # pernas e sapatões
    sapato(t, 204, 660, -1, COURO, esc=1.44, linha=W / 1.44)
    sapato(t, 434, 652, +1, COURO, esc=1.88, linha=W / 1.88)
    t.forma("176,530* 268,560* 256,610 246,656~4 152,654~4 160,600", AZ, linha=W, sombra=9)
    with t.peca("352,580* 486,540* 498,590 494,656~4 364,660~4 364,626", AZ, linha=W, sombra=9):
        dobrinhas(t, ["496,612 478,622 456,622", "364,630 382,640 404,639"], AZ_L, 3.2)

    # barrigão: camiseta e calça na mesma peça
    corpo = "343,214 424,226 494,280 538,352 548,420 532,494 486,560 420,602 343,614 266,602 196,556 152,492 138,420 148,346 194,274 262,226"
    linha_calca = "120,352* 142,372 200,428 262,470 326,496 400,508 470,513 526,502 560,484*"
    with t.peca(corpo, CIANO, linha=W, sombra=26):
        t.traco("324,474 330,481 340,482", 3.0, CIANO_L, afina=(0.2, 0.2))
        dobrinhas(t, ["166,330 184,350 206,362", "530,344 512,360 490,368", "228,440 246,440 262,432"], CIANO_L, 3.6)
        t.mancha("188,300 214,268 250,250 268,250 236,276 208,312 196,330", (255, 255, 255), 0.45, macio=1.2)
        t.mancha(linha_calca + " 570,640* 110,640*", AZ,
                 grad=("reto", 0, 400, 0, 614, [(0, clarear(AZ, 0.10)), (1, escurecer(AZ, 0.06))]))
        t.traco("130,382 200,446 262,487 326,512 400,524 470,528 540,512", 2.4, AZ_L, afina=(1, 1))
        t.traco("343,518 350,560 344,612", 2.6, AZ_L, afina=(1, 1))
        dobrinhas(t, ["346,602 320,584 296,580", "346,602 374,586 398,582"], AZ_L, 3.2)
        t.sombra_projetada(elipse(359, 140, 128), 0, 16, opac=0.5, tom=(120, 150, 190))
        t.traco(linha_calca, W, LINHA, afina=(1, 1))
    t.forma(elipse(343, 511, 6.4), (240, 196, 60), linha=2.4, sombra=1.6)

    # martelo de prefeito
    with t.em(342, 400, rot=27):
        t.forma("-52,-8~3 30,-8~3 30,9~3 -52,9~3", MAD, linha=3.0, sombra=4)
        t.traco("-46,-2.6 -20,-2.8 0,-2.4", 2.4, (220, 146, 84), afina=(0.2, 0.2))
        with t.peca("-84,-45~7 -44,-45~7 -44,46~7 -84,46~7", MAD, linha=3.4, sombra=8):
            for y in (-29, 29):
                t.traco(f"-88,{y} -64,{y + 2.4} -40,{y}", 9.0, LINHA, afina=(1, 1))
                t.traco(f"-88,{y} -64,{y + 2.4} -40,{y}", 5.0, (244, 198, 66), afina=(1, 1))
            for a in ("-74,-14 -72,2 -74,16", "-56,-18 -55,0 -57,18"):
                t.traco(a, 2.0, MAD_L, afina=(0.2, 0.2))
            t.traco("-79,-38 -79.6,-10 -79,20", 3.2, (224, 150, 88), afina=(0.2, 0.2), opac=0.9)

    # braço da frente segurando o martelo
    braco = "440,244* 452,232 474,238 506,268 527,306 522,344 500,392 470,436 456,462 438,482 404,493 368,484 346,460 342,428 356,404 382,394 398,399* 424,366 446,326 452,284"
    with t.peca(braco, PELE, linha=W, sombra=10):
        t.sombra_projetada(elipse(359, 140, 128), 6, 14, opac=0.8, tom=(214, 140, 120))
        for a in ("345,424 362,426 374,421", "343,447 361,449 374,444", "356,472 370,470 380,464"):
            t.traco(a, 2.8, PELE_LINHA, afina=(1, 0.2))
        t.traco("398,399 390,409 390,422", 3.0, PELE_LINHA, afina=(1, 0.15))
        t.traco("505,330 494,350 480,366", 2.6, PELE_LINHA, afina=(0.1, 0.2), opac=0.7)
    # alça da regata por cima do ombro
    t.forma("352,392 372,384 392,392 398,408 388,422 370,424 354,414", PELE, linha=3.0, sombra=4)

    # --- cabeça
    with t.peca(elipse(359, 140, 128), PELE, linha=W, sombra=26, grad=False):
        bochecha(t, 270, 196, 20, 12)
        bochecha(t, 432, 206, 20, 12)
        t.mancha(elipse(286, 62, 26, 14, -40), (255, 255, 255), 0.28, macio=6)
        topete = "326,-6* 330,24 338,46 352,64~2 356,56 361,53* 372,70 388,84~2 392,74 397,69* 412,76 428,75~2 428,64 432,58* 442,54 456,44~2 470,20* 400,-20*"
        t.sombra_projetada(topete, 2, 7, opac=0.75, tom=(214, 140, 120))
        with t.peca(topete, CAB, linha=3.4, sombra=0):
            for a in ("348,52 346,34 350,18", "382,72 378,48 380,26", "418,68 412,46 410,26"):
                t.traco(a, 2.8, CAB_L, afina=(0.7, 0.1))
            t.traco("352,24 376,17 402,19", 4.0, (140, 92, 50), afina=(0.1, 0.1), opac=0.9)
        t.traco("340,252 356,256 372,252", 2.4, PELE_LINHA, afina=(0.2, 0.2))
    # olhos com pálpebra pesada (olhar de quem está aprontando)
    for cx, cy, r, palp in ((281, 112, 45, "220,40* 246,73 288,91 340,111* 340,40*"), (358, 149, 51, "296,60* 300,104 330,108 366,119 416,130* 420,60*")):
        with t.peca(elipse(cx, cy, r), BRANCO_OLHO, linha=3.4, sombra=0, vivo=0.12, grad=False):
            t.mancha(ler(palp).mover(0, 8), (190, 194, 222), 0.9, macio=0.8)
        with t.recorte(elipse(cx, cy, r)):
            t.mancha(palp, clarear(PELE, 0.05))
            t.mancha(ler(palp).mover(0, -26), (226, 160, 130), 0.35, macio=5)
        pal = {45: "249,75 288,91 324,107", 51: "318,107 330,108 366,119 404,129"}[r]
        t.traco(pal, 4.4, LINHA, afina=(0.9, 0.9))
        t.traco(elipse(cx, cy, r), 3.4, LINHA, afina=None, fechado=True)
    pupila_preta(t, 299, 129, 10.6, 11.4)
    pupila_preta(t, 325, 145, 10.8, 11.8)
    t.traco("268,60 282,49 300,48 315,62", 7.0, CAB_L, afina=(0.3, 0.4))
    t.traco("338,100 356,89 382,86 410,98", 7.6, CAB_L, afina=(0.9, 0.3))
    t.traco("345,80 339,88 337,96", 2.8, PELE_LINHA, afina=(0.2, 0.9))
    t.traco("332,220 346,233 366,236 384,229 396,214", 4.2, LINHA, afina=(0.4, 0.4))
    t.traco("390,211 397,212 402,217", 3.0, LINHA, afina=(0.4, 0.4))


def xerife(t):
    """Xerife Mal. Coordenadas do desenho original (1280x720)."""
    MAR, MAR_L = (156, 70, 28), (84, 28, 6)
    CHA, CHA_L = (104, 56, 28), (50, 22, 8)
    CAB, CAB_L = (168, 72, 22), (96, 34, 6)
    VM = (236, 34, 38)
    OURO = (255, 206, 58)
    W = 3.2

    sapato(t, 734, 682, -1, (100, 100, 114), esc=1.08, linha=W)
    sapato(t, 786, 682, +1, (100, 100, 114), esc=1.08, linha=W)
    with t.peca("710,560* 810,560* 810,620 809,686~3 764,688~3 760,604* 756,688~3 711,686~3 710,620", MAR, linha=W, sombra=7):
        dobrinhas(t, ["760,604 750,596 738,595", "760,604 770,596 783,595", "711,634 721,641 733,641", "810,630 799,638 787,638"], MAR_L, 2.6)
        t.sombra_projetada("690,550* 840,550* 840,572* 766,588 690,572*", 0, 6)

    # braço na cintura (atrás do tronco)
    with t.peca("838,500* 852,512 850,530 836,542 818,544 806,534 808,514 822,502", PELE, linha=2.8, sombra=4):
        for a in ("810,520 818,522 824,528", "808,530 816,532 820,538"):
            t.traco(a, 2.0, PELE_LINHA, afina=(1, 0.2))
    with t.peca("800,400* 838,398 872,414 889,446 880,488 852,526~3 823,502~3 840,480 844,462 834,449 806,450*", MAR, linha=W, sombra=8):
        dobrinhas(t, ["844,462 857,456 868,456", "842,472 853,472 863,476"], MAR_L, 2.6)
        t.traco("824,496 838,506 855,521", 2.2, MAR_L, afina=(1, 1))
        t.sombra_projetada(elipse(772, 297, 124), 6, 10, opac=0.6)
    # paletó
    with t.peca("712,392* 812,392* 820,440 826,510 818,570~7 768,583 710,574~7 712,500 708,440", MAR, linha=W, sombra=9):
        dobrinhas(t, ["710,520 722,528 736,529", "825,530 812,539 797,541"], MAR_L, 2.6)
        t.traco("768,470 769,520 767,582", 2.4, MAR_L, afina=(0.8, 1))
        t.sombra_projetada(elipse(772, 297, 124), 2, 14, opac=0.6)
        for y in (496, 530):
            t.forma(elipse(777, y, 3.6), OURO, linha=1.8, sombra=1.2)
        t.traco("788,548 800,546 812,546", 2.6, MAR_L, afina=(0.8, 0.8))
    # camisa, lapelas e gravata curtinha
    t.forma("742,400* 798,400* 786,440 768,474 752,440", (250, 246, 240), linha=2.4, sombra=0)
    with t.recorte("742,400* 798,400* 786,440 768,474 752,440"):
        t.sombra_projetada(elipse(772, 297, 124), 2, 12, opac=0.6)
    for lado in (-1, 1):
        with t.em(centro=(769, 0), espelha=lado > 0):
            t.forma("742,396* 728,404 721,424~2 732,434* 722,440~2 742,462 768,484* 756,446 748,420", clarear(MAR, 0.10), linha=2.6, sombra=3)
    with t.peca("760,424* 778,424* 784,444 770,462~2 755,444", VM, linha=2.6, sombra=4):
        t.traco("765,430 768,440 769,452", 1.8, (150, 6, 24), afina=(0.2, 0.2))
    t.forma("757,414~3 781,414~3 778,429~3 760,429~3", clarear(VM, 0.08), linha=2.6, sombra=3)
    # estrela de xerife
    with t.em(748, 506, rot=-8):
        with t.peca(estrela(0, 0, 14, 6.6, raio=1.4), OURO, linha=2.4, sombra=2.6):
            t.mancha(estrela(0, 0, 7.4, 3.6), clarear(OURO, 0.5), 0.9)
    # braço solto
    mao_redonda(t, 705, 552, +1, esc=1.12, rot=3)
    with t.peca("722,402* 706,410 694,440 687,490 682,541~3 681.6,552~4 727,549~4 730,500 734,450", MAR, linha=W, sombra=7):
        t.traco("682.6,540 704,544.6 728,538.6", 2.2, MAR_L, afina=(1, 1))
        dobrinhas(t, ["731,470 719,478 706,478", "730,480 721,488 711,490"], MAR_L, 2.6)
        t.sombra_projetada(elipse(772, 297, 124), 0, 10, opac=0.6)

    # --- cabeça
    cab = elipse(772, 297, 124)
    cabelo = "640,246* 664,240 676,232* 682,244 696,250~1.5 700,238 706,229* 716,238 733,242~1.5 734,230 738,221* 750,226 768,222~1.5 766,210 768,202* 780,202 797,193~1.5 794,180 790,160* 700,140* 640,190*"
    with t.peca(cab, PELE, linha=3.6, sombra=25, grad=False):
        t.sombra_projetada(cabelo, 3, 8, opac=0.75, tom=(214, 140, 120))
        bochecha(t, 672, 330, 15, 10, (240, 80, 70), 0.30)
        bochecha(t, 862, 352, 15, 10, (240, 80, 70), 0.30)
        with t.peca(cabelo, CAB, linha=3.0, sombra=0):
            for a in ("696,246 700,226 710,206", "732,238 732,218 738,198", "766,218 762,202 764,186"):
                t.traco(a, 2.4, CAB_L, afina=(0.7, 0.1))
    # olhos fechados de quem está rindo do mal
    for cx, cy, rx, ry in ((840, 287, 40, 51), (756, 308, 48, 52)):
        with t.peca(elipse(cx, cy, rx, ry), clarear(PELE, 0.12), linha=3.0, sombra=9):
            t.mancha(elipse(cx - rx * .35, cy - ry * .1, rx * .3, ry * .3), (255, 255, 255), 0.35, macio=5)
    with t.recorte(ler(elipse(840, 287, 42, 53)) + elipse(756, 308, 50, 54)):  # testa cobrindo a parte de cima
        t.mancha("640,170* 640,238* 676,252 716,276 760,288 800,291 832,258 872,210 890,170*", PELE)
    t.traco("736,314 744,331 760,338 776,331 784,313", 5.0, LINHA, afina=(0.35, 0.35))
    t.traco("826,294 832,308 843,312.6 855,304 862,284", 5.0, LINHA, afina=(0.35, 0.35))
    for a in ("741,328 734,336", "760,338 760,347", "778,329 786,336", "834,310 830,318", "845,312 848,321", "857,300 866,305"):
        t.traco(a, 3.0, LINHA, afina=(1, 0.2))
    # sobrancelhona única em V
    t.forma("672,244~2 690,252 716,266 758,278 797,279* 826,248 858,214 872,204~2 862,228 838,262 806,297* 782,301 744,295 706,281 684,264", (92, 40, 14), linha=2.8, sombra=3)
    t.traco("797,266 799,272 798,278", 2.6, PELE_LINHA, afina=(0.2, 0.9))
    t.traco("806,254 805,262 803,270", 2.6, PELE_LINHA, afina=(0.2, 0.9))
    # risada malvada
    boca = "706,328~2 717,352 738,374 766,386 794,383 820,369~2 810,392 794,406 772,415 744,412 716,398 699,376 697,350"
    with t.peca(boca, (255, 255, 255), linha=3.2, sombra=0, grad=False):
        t.mancha("706,320* 717,356 738,380 766,392 794,389 824,369* 824,360* 760,360*", (190, 190, 222), 0.7, macio=0.7)
        t.traco("697,372 716,387 742,398 768,402 794,397 814,384", 2.6, (90, 84, 110), afina=(0.8, 0.8))
        for a in ("711,342 703,368 704,392", "724,362 718,384 720,402", "742,377 738,396 740,413", "764,386 762,402 763,416", "786,385 787,399 788,410", "804,379 807,390 806,400"):
            t.traco(a, 2.0, (120, 114, 142), afina=(0.8, 0.8))
    t.traco("698,328 705,322 713,326", 3.0, LINHA, afina=(0.4, 0.4))
    t.traco("817,362 824,366 825,374", 3.0, LINHA, afina=(0.4, 0.4))

    # --- chapéu torto
    with t.em(722, 190, rot=-27):
        with t.peca("-92,-14~4 -76,-4 -54,-2 0,2 54,-2 78,-6 94,-20~4 90,0 70,16 34,22 0,23 -36,22 -72,16 -90,2", CHA, linha=3.4, sombra=6):
            t.traco("-82,0 -56,11 -10,16 40,15 78,4", 2.2, CHA_L, afina=(0.2, 0.2))
            t.traco("-84,-6 -72,1 -58,3", 3.2, (255, 255, 255), afina=(0.2, 0.2), opac=0.35)
        with t.peca("-54,0* -52,-34 -56,-78~8 -34,-85 -12,-84 2,-78 16,-86 38,-87 58,-80~8 53,-40 55,0* 30,7 0,9 -30,7", CHA, linha=3.4, sombra=9):
            t.mancha("-48,-73 -38,-78 -22,-79 -20,-76 -34,-72 -42,-64 -43,-52 -46,-52 -49,-62", (255, 255, 255), 0.32, macio=0.4)
            t.traco("2,-78 -3,-68 0,-58", 2.6, CHA_L, afina=(0.8, 0.1))
            t.traco("2,-78 10,-70 20,-68", 2.4, CHA_L, afina=(0.8, 0.1))
            with t.peca("-70,-22* -30,-15 0,-13 30,-15 70,-22* 70,-2* 30,5 0,7 -30,5 -70,-2*", (54, 30, 20), linha=2.4, sombra=0):
                t.traco("-46,-13 -20,-8.6 10,-7.6", 2.0, (140, 96, 66), afina=(0.1, 0.1))


HASTE = (30, 28, 38)


def _agente(t, gravata, feliz):
    """Saulo e Saule: a mesma dupla de terno, um bravo e outro rindo."""
    PRETO, PRETO_L, BRILHO = (58, 56, 74), (24, 22, 34), (112, 110, 138)
    CAB, CAB_L = (46, 42, 56), (18, 14, 24)
    BR = (250, 250, 253)
    W = 3.2

    sapato(t, 322, 574, -1, (44, 42, 54), esc=0.98, linha=W)
    sapato(t, 382, 574, +1, (44, 42, 54), esc=0.98, linha=W)
    with t.peca("296,446* 408,446* 407,510 406,578~3 357,580~3 352,492* 347,580~3 298,578~3 297,510", PRETO, linha=W, sombra=7):
        t.traco("351.6,466 352,480 352,492", 2.4, PRETO_L, afina=(1, 1))
        dobrinhas(t, ["298,522 309,529 322,529", "407,518 395,526 382,526", "352,492 341,485 329,484", "352,492 363,485 375,484"], PRETO_L, 2.6)
        for a in ("322,500 321,540 321,576", "382,500 383,540 383,576"):
            t.traco(a, 1.8, BRILHO, afina=(0.1, 0.8), opac=0.55)
        t.sombra_projetada("280,440* 420,440* 420,464* 352,472 280,464*", 0, 5)

    # camisa branca e gravata
    with t.peca("316,262* 388,262* 376,350 352,414 328,350", BR, linha=2.4, sombra=0):
        t.sombra_projetada(elipse(382, 147, 132.5), -4, 14, opac=0.6)
    with t.peca("345,292* 359,292* 367,352 352,384~2 337,352", gravata, linha=2.8, sombra=5):
        for i in range(4):
            y = 308 + i * 17
            t.traco(f"334,{y + 10} 370,{y - 6}", 3.4, escurecer(gravata, 0.35), afina=(1, 1), opac=0.55)
    t.forma("340,276~3 364,276~3 360,295~3 344,295~3", clarear(gravata, 0.08), linha=2.8, sombra=3)
    # paletó
    for lado in (-1, 1):
        with t.em(centro=(352, 0), espelha=lado > 0):
            with t.peca("322,262* 306,266 296,290 292,350 292,440 293,461~5 336,468 352,466* 352,410* 338,372 328,320", PRETO, linha=W, sombra=0):
                m = t.m_forma("322,262* 306,266 296,290 292,350 292,440 293,461~5 336,468 352,466* 352,410* 338,372 328,320")
                t.pintar(m.menos(m.desloca(-5 * t.k, -4 * t.k)).desfoca(0.3 * t.k), (178, 160, 205), 0.9, "mult")
                t.traco("300,426 314,429 330,428", 3.4, PRETO_L, afina=(0.8, 0.8))
                t.sombra_projetada(elipse(382, 147, 132.5), 0, 12, opac=0.6)
            with t.peca("324,262* 312,274 307,296~2 318,305* 308,313~2 326,360 351,410* 341,360 332,312", clarear(PRETO, 0.12), linha=2.6, sombra=3):
                t.traco("314,280 311,295 322,306", 1.8, BRILHO, afina=(0.2, 0.2), opac=0.8)
    for y in (424, 446):
        t.forma(elipse(357, y, 3.8), (28, 26, 36), linha=1.8, sombra=0)
        t.mancha(elipse(355.8, y - 1.2, 1.2), (255, 255, 255), 0.8)
    # braços
    for lado in (-1, 1):
        with t.em(centro=(352, 0), espelha=lado > 0):
            mao_redonda(t, 288, 420, +1, esc=1.06, rot=3)
            t.forma("270,406* 309,410* 309,420~2 269,417~2", BR, linha=2.4, sombra=2)
            with t.peca("310,264* 294,272 283,300 275,350 267,402~3 266.6,411~4 311,415~4 313,370 317,330 318,300", PRETO, linha=W, sombra=7):
                dobrinhas(t, ["316,338 304,346 292,346", "315,348 306,355 297,357"], PRETO_L, 2.6)
                t.traco("290,290 284,320 280,356", 2.4, BRILHO, afina=(0.1, 0.1), opac=0.7)
                t.sombra_projetada(elipse(382, 147, 132.5), 0, 10, opac=0.6)
                for i in range(3):
                    t.forma(elipse(302 - i * .3, 405 - i * 7.6, 2.4), (28, 26, 36), linha=1.2, sombra=0)

    # --- cabeça
    cab = elipse(382, 147, 132.5)
    franja = "240,30* 262,54 281,62* 286,82 299,106~2 316,88 338,70 362,53* 364,72 373,90~2 392,80 412,72 437,61* 432,90 435,121~2 450,110 475,101* 472,130 476,163~2 494,148 530,130* 540,20* 380,-10*"
    with t.peca(cab, PELE, linha=3.6, sombra=26, grad=False):
        t.sombra_projetada(franja, 2, 8, opac=0.75, tom=(214, 140, 120))
        if feliz:
            bochecha(t, 286, 212, 17, 10)
        with t.peca(franja, CAB, linha=3.2, sombra=0):
            m = t.m_forma(cab)
            for a in ("290,86 292,66 304,46", "370,78 370,58 378,38", "432,104 430,80 424,56", "473,146 468,120 456,92"):
                t.traco(a, 2.8, CAB_L, afina=(0.7, 0.1))
            t.mancha("300,56* 318,40 342,28 366,22.6* 368,29 346,36 326,48 312,62*", (150, 150, 186), 0.6, macio=0.3)
            t.mancha("374,21.6* 388,20.6 400,21.4* 399,27 388,27 376,28*", (150, 150, 186), 0.6, macio=0.3)
    # sobrancelhas bravas
    t.traco("316,94 332,100 344,110 351,121", 7.0, CAB_L, afina=(0.3, 0.95))
    t.traco("365,118 382,104 404,97 434,101", 7.6, CAB_L, afina=(0.95, 0.3))
    t.traco("352,92 350.6,102 352,112", 2.6, PELE_LINHA, afina=(0.2, 0.9))
    t.traco("361,91 361.6,101 364.6,110", 2.6, PELE_LINHA, afina=(0.2, 0.9))
    # óculos escuros com reflexo
    t.traco("440,176 460,172 482,165", 5.0, HASTE, afina=(1, 0.8))
    for cx, cy, r in ((320.5, 151.5, 40), (396, 162, 49)):
        with t.peca(elipse(cx, cy, r), (40, 40, 56), linha=4.2, sombra=0, cor_linha=(16, 12, 20),
                    grad=("reto", cx - r * .5, cy - r, cx + r * .4, cy + r, [(0, (28, 28, 40)), (0.55, (44, 46, 66)), (1, (96, 102, 140))])):
            t.mancha(f"{cx - r * .72},{cy - r * .05}* {cx - r * .18},{cy - r * .82}* {cx + r * .16},{cy - r * .84}* {cx - r * .56},{cy + r * .36}*", (255, 255, 255), 0.42, macio=0.2)
            t.mancha(f"{cx - r * .42},{cy + r * .52}* {cx + r * .36},{cy - r * .78}* {cx + r * .48},{cy - r * .70}* {cx - r * .28},{cy + r * .66}*", (255, 255, 255), 0.30, macio=0.2)
    # boca
    if feliz:
        with t.peca("441,204~2 453,226 449,250 424,268 396,266 370,247~2 398,249 424,234", (96, 14, 34), linha=3.4, sombra=0, grad=False):
            t.mancha("441,200* 424,238 398,254 366,246* 372,256 400,264 428,248 446,224*", (255, 255, 255))
            t.mancha("400,272 412,256 432,250 452,256 440,276 418,282", (240, 78, 92))
            t.traco("424,256 420,262 418,268", 2.0, (180, 34, 56), afina=(0.3, 0.8))
        t.traco("433,203 441,198 449,203", 3.2, LINHA, afina=(0.4, 0.4))
        t.traco("364,243 366,250 372,253", 3.2, LINHA, afina=(0.4, 0.4))
    else:
        t.traco("394,250 409,252 420,240 430,221 445,211 458,217 465,230", 4.6, LINHA, afina=(0.4, 0.4))
        t.traco("424,252 436,250 446,244", 2.2, PELE_LINHA, afina=(0.2, 0.2))


def saulo(t):
    _agente(t, (232, 30, 36), False)


def saule(t):
    with t.em(centro=(352, 0), espelha=True):
        _agente(t, (40, 80, 246), True)


def _visor_amongo(t, LAR, AZUL):
    visor = "326,372 342,342 372,326 404,322 440,330 468,352 483,386 478,424 456,446 420,458 382,456 348,440 328,412"
    m = t.m_forma(visor).engorda(6 * t.k)
    t.pintar(m.engorda(2.6 * t.k), LINHA)
    t.pintar(m, escurecer(LAR, 0.22))
    t.traco("324,362 342,336 372,320 402,316", 2.4, (255, 216, 160), afina=(0.2, 0.2), opac=0.8)
    with t.peca(visor, AZUL, linha=3.0, sombra=13,
                grad=("reto", 350, 322, 440, 458, [(0, (120, 222, 255)), (0.45, AZUL), (1, (14, 120, 226))])):
        # sorrisão de tubarão: dentes brancos encaixados, como no desenho original
        boca = "367,375~2 355,392 346,414 349,438 366,453 392,456 415,447 433,436~3 436,430 429,426~3 410,429 391,419 377,401"
        dentro = [(368, 384), (373, 396), (381, 408), (392, 418), (405, 425), (418, 427), (430, 429)]
        fora = [(358, 392), (350, 409), (349, 428), (358, 445), (377, 453), (399, 452), (418, 443)]
        with t.peca(boca, (255, 255, 255), linha=3.4, sombra=0, grad=False):
            t.mancha(ler(boca) + ler(boca).mover(3.4, -5), (190, 196, 224), 0.9, macio=0.4, regra=1)
            zig = [p for par in zip(dentro, fora) for p in par]
            t.traco(" ".join(f"{x},{y}*" for x, y in zig), 3.0, LINHA, afina=(1, 1))
        t.traco("430,424 437,427 438,434", 3.0, LINHA, afina=(0.4, 0.4))
        for cx, esp in ((390, 1), (429, -1)):
            with t.em(cx, 385, espelha=esp < 0):
                t.mancha("-11,-14* 12,4* 10,14 2,18 -7,15 -12,4", LINHA)
                t.mancha(elipse(-3, 3, 3.4, 4.2), (255, 60, 50), 1.0)
                t.mancha(elipse(-4.4, 0.6, 1.5, 1.8), (255, 255, 255), 0.95)
        t.traco("358,366 370,361 386,370 402,386", 6.6, LINHA, afina=(0.3, 0.95))
        t.traco("416,386 430,373 446,366 464,362", 6.6, LINHA, afina=(0.95, 0.3))
        # reflexos do vidro
        t.mancha("338,372* 350,350 370,336* 378,340* 358,356 346,378*", (255, 255, 255), 0.75, macio=0.3)
        t.mancha(elipse(341, 390, 3.4, 5, 12), (255, 255, 255), 0.75, macio=0.2)
        t.mancha("470,404* 478,404* 460,440* 448,448*", (255, 255, 255), 0.30, macio=0.4)


def amongo(t):
    """Amongo. Metade da escala do desenho original."""
    LAR, LAR_L = (255, 142, 22), (166, 70, 0)
    AZUL = (40, 184, 255)
    AMA, AMA_L = (255, 222, 36), (190, 132, 0)
    W = 3.4

    # chapeuzinho amarelo
    with t.peca("270,302~10 292,276 326,264 343,264~10 362,280 378,312 340,352 304,360~6 284,332", AMA, linha=W, sombra=9):
        t.traco("281,300 300,283 330,274", 4.0, (255, 252, 210), afina=(0.2, 0.2), opac=0.9)
        t.traco("290,336 316,318 348,304 372,300", 2.4, AMA_L, afina=(0.8, 0.8))
        t.traco("296,345 322,327 352,313 376,309", 2.4, AMA_L, afina=(0.8, 0.8))
    # mochila
    with t.peca("240,418~12 268,411 300,414* 300,552* 266,551 238,547~12 235,480", LAR, linha=W, sombra=9):
        t.traco("236,452 266,455 300,455", 2.6, LAR_L, afina=(1, 1))
        t.traco("246,428 258,424 276,424", 3.6, (255, 226, 176), afina=(0.2, 0.2), opac=0.9)
        with t.peca("248,472~5 284,474~5 284,524~5 247,522~5", escurecer(LAR, 0.10), linha=2.6, sombra=3):
            for y in (486, 498, 510):
                t.traco(f"254,{y} 266,{y + .6} 278,{y + .8}", 2.6, LAR_L, afina=(0.8, 0.8))
    # corpo
    corpo = ("299,358 318,322 356,299 400,293 440,301 468,326 483,360 487,410 484,476 479,548 474,590 462,613 438,622 412,616 398,594 393,566 386,549~4 371,547~4"
             " 368,574 362,604 348,620 324,617 303,598 296,566 299,500 293,420")
    with t.peca(corpo, LAR, linha=W, sombra=15):
        t.traco("312,344 328,322 354,308", 5.0, (255, 226, 176), afina=(0.2, 0.2), opac=0.9)
        t.traco("297,560 322,568 368,562", 2.6, LAR_L, afina=(1, 0.8))
        t.traco("393,564 430,571 478,560", 2.6, LAR_L, afina=(0.8, 1))
        dobrinhas(t, ["483,488 470,496 456,497", "482,502 473,508 463,509", "386,549 402,538 420,535"], LAR_L, 3.0)
        t.sombra_projetada(elipse(398, 390, 82, 71), 0, 10, opac=0.45)
    # visor de vidro (um tico menor, para não encostar na beirada do corpo)
    with t.em(centro=(322, 390), esc=(0.955, 0.975)):
        _visor_amongo(t, LAR, AZUL)
    # punho
    with t.peca("300,508 312,486 336,476 356,480~3 364,488* 376,494 380,505 372,513* 380,520 379,536 368,544* 366,552 352,556 342,549* 334,556 316,556 304,545 298,528", LAR, linha=W, sombra=7):
        for a in ("364,488 356,492 352,500", "372,513 361,513 354,517", "368,544 358,538 354,531", "342,549 341,541 343,534"):
            t.traco(a, 2.6, LAR_L, afina=(1, 0.15))
        t.traco("311,500 320,490 334,485", 3.6, (255, 226, 176), afina=(0.2, 0.2), opac=0.9)


# ----------------------------------------------------------------- Dona Iguilda
CABECA_IG = ("708,90 746,97 772,122 782,158 781,186* 793,195 797,213 787,229* 778,256 754,276 722,285 692,283 664,268"
             " 648,236* 636,224 636,204 648,190* 647,158 654,124 676,99")
CABELO_IG = ("630,212~2 625,166 636,116 666,84 704,72 736,71 756,60~2 754,76 744,88* 776,102 799,136 808,178 804,216~2 794,200 787,172*"
             " 784,182 780,190~1.5 772,160 758,138* 757,144 752,150~1.5 742,134 729,122* 725,128 718,134~1.5 712,124 708,115* 701,126 691,135~1.5"
             " 690,126 690,120* 676,132 664,150~1.5 658,166 650,190 640,204")


def _sapatilha(t, x, y, lado, pe, c, linha=3.0):
    """Sapato de boneca com alcinha. Chão em y+40."""
    with t.em(x, y, espelha=lado < 0):
        t.forma("-10,-6* 10,-6* 14,6 28,8 44,12 50,24 40,34* -14,34* -15,12", pe, linha=linha, sombra=4)
        with t.peca("-15,6* -13,16 -4,21 10,20 22,14 34,7 48,9 58,19 60,32 56,39~4 -12,39~4 -18,32 -18,18", c, linha=linha, sombra=5):
            t.mancha("38,11 47,12.6 53,19 48,17.4 42,15.4", (255, 255, 255), 0.6, macio=0.3)
            t.traco("-17,33.6 20,34.6 59,33", 2.0, escurecer(c, 0.55), afina=(0.8, 0.8))
        t.traco("-14,8 -2,9 12,4", 7.0, LINHA, afina=(1, 1))
        t.traco("-14,8 -2,9 12,4", 3.4, c, afina=(1, 1))


def _iguilda_corpo(t, metal=False):
    """O corpo dela. Com metal=True sai a versão de lata (usada na metade robô)."""
    PELO, PELO_L = ((246, 242, 248), (160, 150, 184)) if not metal else ((150, 153, 168), (74, 76, 92))
    BLUSA, BLUSA_L = ((202, 116, 250), (110, 34, 164)) if not metal else ((134, 137, 154), (66, 68, 84))
    SAIA, SAIA_L = ((94, 94, 108), (44, 42, 56)) if not metal else ((112, 115, 131), (52, 54, 68))
    SAP = (84, 82, 96)
    CAB, CAB_L, CAB_C = (92, 52, 24), (46, 22, 8), (160, 100, 54)
    W = 3.2

    def rebites(pts):
        for x, y in pts:
            t.mancha(elipse(x, y, 2.5), (62, 64, 78))
            t.mancha(elipse(x - .7, y - .8, 1.0), (226, 230, 240))

    # cabelo de trás, em pontas
    t.forma("652,196* 640,226 632,262 628,296~2 641,284 650,266* 653,288 661,310~2 673,286 682,256 700,216*", CAB, linha=W, sombra=5)
    t.forma("716,216* 744,256 758,290 770,312~2 778,290 782,268* 790,288 803,304~2 806,268 802,232 786,196*", CAB, linha=W, sombra=5)

    # pernas
    if not metal:
        _sapatilha(t, 669, 582, -1, PELO, SAP, W)
        _sapatilha(t, 734, 582, +1, PELO, SAP, W)
        for cam in ("678,486 672,530 669,584", "725,486 731,530 734,584"):
            tubo(t, cam, 17, 15, PELO, W)
            x = float(cam.split()[2].split(",")[0])
            t.mancha(f"{x - 7},576* {x + 7},576* {x + 8},592 {x},596 {x - 8},592", PELO)
        for x, lado in ((669, -1), (734, 1)):  # alcinha por cima
            with t.em(x, 582, espelha=lado < 0):
                t.traco("-13,11 -2,12.6 13,7", 6.6, LINHA, afina=(1, 1))
                t.traco("-13,11 -2,12.6 13,7", 3.0, SAP, afina=(1, 1))
                t.forma(elipse(11, 7.4, 2.6), (240, 200, 70), linha=1.6, sombra=0)
    # braços
    for lado, x0 in ((-1, 0), (1, 0)):
        with t.em(centro=(708, 0), espelha=lado > 0):
            if metal:
                tubo(t, "678,314 660,352 652,398", 19, 17, PELO, W)
                for i, (x, y, r) in enumerate(((671, 328, 62), (664, 343, 64), (658.6, 359, 70), (655, 375, 76))):
                    with t.em(x, y, rot=r - 90):
                        t.traco("-9,0 0,2.4 9,0", 2.4, PELO_L, afina=(1, 1))
                with t.peca("642,392* 660,392* 664,404 660,420 652,434~2 648,420 646,416* 640,424 634,434~2 632,418 634,404", PELO, linha=W, sombra=4):
                    pass
                t.forma(elipse(651, 398, 8.6), clarear(PELO, 0.15), linha=2.6, sombra=3)
            else:
                braco_com_mao(t, "678,312 660,352 654,402", 18, 15, 652, 396, +1, PELO, esc=1.06, rot=5, linha=W, dobra=PELO_L)
    # saia
    with t.peca("686,372* 730,372* 740,404 753,452 762,494~7 738,502 707,504 676,502 652,494~7 662,452 676,404", SAIA, linha=W, sombra=9):
        t.traco("682,384 708,387 734,384", 2.4, SAIA_L, afina=(1, 1))
        if metal:
            t.traco("728,390 736,440 744,500", 2.4, SAIA_L, afina=(1, 1))
            t.traco("707,440 730,442 756,438", 2.4, SAIA_L, afina=(1, 1))
            rebites(((716, 398), (724, 420), (716, 456), (732, 458), (747, 454), (720, 486), (736, 488), (752, 484)))
        else:
            for a in ("690,392 682,440 674,498", "702,392 700,440 698,500", "716,392 720,440 726,500"):
                t.traco(a, 2.2, SAIA_L, afina=(0.2, 1), opac=0.8)
    # pescoço e blusa
    with t.peca("697,268* 719,268* 722,320* 694,320*", PELO, linha=W, sombra=4):
        t.sombra_projetada(CABECA_IG, 0, 8, opac=0.8)
    with t.peca("692,290* 700,301 708,304 717,301 724,290* 744,297 757,310 762,322~3 742,330~3 735,318* 733,346 732,380~3 708,383 684,380~3 683,346 681,318* 674,330~3 654,322~3 659,310 672,297",
                BLUSA, linha=W, sombra=6):
        t.sombra_projetada(CABECA_IG, 0, 14, opac=0.45)
        if metal:
            t.traco("733,306 726,340 727,382", 2.4, BLUSA_L, afina=(1, 1))
            t.traco("708,346 720,347 734,345", 2.4, BLUSA_L, afina=(1, 1))
            rebites(((716, 316), (726, 312), (716, 334), (716, 360), (722, 372), (748, 314)))
        else:
            dobrinhas(t, ["682,344 692,350 703,350", "733,350 724,357 713,358", "683,366 692,371 702,371"], BLUSA_L, 2.4)
            t.traco("692,293 700,305 708,308 717,305 724,293", 1.8, BLUSA_L, afina=(0.8, 0.8))

    # --- cabeça
    with t.peca(CABECA_IG, PELO, linha=3.4, sombra=11):
        t.sombra_projetada(CABELO_IG, 2, 7, opac=0.6)
        for a in ("641,216 648,220 655,218", "791,219 784,223 777,221"):
            t.traco(a, 2.2, PELO_L, afina=(0.2, 0.2))
        if metal:
            t.traco("712,238 744,232 784,232", 2.4, PELO_L, afina=(1, 1))
            t.traco("760,128 766,140 780,146", 2.4, PELO_L, afina=(1, 1))
            t.traco("764,234 760,252 766,268", 2.4, PELO_L, afina=(1, 1))
            rebites(((772, 134), (788, 206), (772, 244), (752, 270), (728, 276), (776, 218)))
    # olhos furiosos
    IR = (236, 24, 30)
    for cx in (684, 732):
        base = (255, 255, 255) if not metal else (96, 98, 114)
        with t.peca(elipse(cx, 177, 24.4, 37), base, linha=3.0, sombra=0, vivo=0.12, grad=False):
            t.mancha(ler(elipse(cx, 177, 28, 42)) + elipse(cx + 1, 185, 25, 37.6), (196, 200, 226) if not metal else (50, 50, 66), 0.85, macio=0.6, regra=1)
            if metal:
                m = t.m_forma(elipse(722, 184, 17))
                t.pintar(m.desfoca(5 * t.k), (255, 40, 30), 0.9, "soma")
    if metal:
        with t.peca(elipse(721, 184, 11, 14), IR, linha=2.4, sombra=0,
                    grad=("redondo", 720, 182, 0, 14, [(0, (255, 236, 200)), (0.28, (255, 120, 84)), (0.7, IR), (1, (140, 0, 12))])):
            t.traco(elipse(721, 184, 6.6, 8.6), 1.5, (120, 0, 10), afina=None, fechado=True, opac=0.8)
        t.mancha(elipse(717.6, 178, 3, 3.6), (255, 255, 255), 0.95)
    else:
        for x, k in ((695, 0), (721, 0)):
            pupila_preta(t, x, 184, 9.6, 14)
    # focinho e nariz
    with t.peca(elipse(708, 219, 27, 13), (44, 38, 50), linha=2.6, sombra=0):
        t.mancha(elipse(704, 213, 17, 5), (255, 255, 255), 0.92)
        t.mancha(elipse(726, 223, 3, 2), (255, 255, 255), 0.5)
    # bocão com batom e dentes de tubarão
    boca = "655,229~3 672,243 704,250 744,241~3 736,262 712,274 686,270 666,254"
    t.traco(boca, 9.0, LINHA, afina=None, fechado=True)
    t.traco(boca, 5.6, (226, 24, 44) if not metal else (112, 114, 130), afina=None, fechado=True)
    with t.recorte(boca):
        t.mancha(boca, (80, 8, 30))
        DENTE = (255, 255, 255) if not metal else (206, 210, 224)
        t.forma("640,216* 662,236* 668,253~.6 676,243* 684,262~.6 692,246* 700,266~.6 707,248* 716,265~.6 723,246* 731,258~.6 737,243* 756,236* 700,226*", DENTE, linha=2.0, sombra=0, grad=False)
        t.forma("650,262* 676,262* 681,252~.6 687,269* 694,255~.6 702,274* 710,257~.6 717,273* 725,253~.6 730,266* 760,266* 710,292*", DENTE, linha=2.0, sombra=0, grad=False)
    t.traco("664,239 682,246 704,248", 1.8, (255, 150, 160) if not metal else (200, 204, 216), afina=(0.1, 0.1), opac=0.85)
    t.traco("648,231 652,224 660,223", 3.0, LINHA, afina=(0.4, 0.4))
    t.traco("740,236 747,236 750,243", 3.0, LINHA, afina=(0.4, 0.4))
    # cílios
    for a in ("664,199 657,205 648,206", "668,206 662,214 654,219", "675,211 671,218 666,223"):
        t.traco(a, 3.6, LINHA, afina=(1, 0.1))
        with t.em(centro=(708, 0), espelha=True):
            t.traco(a, 3.6, LINHA, afina=(1, 0.1))
    # cabelo da frente e sobrancelhas em V
    with t.peca(CABELO_IG, CAB, linha=3.2, sombra=6):
        for a in ("642,190 644,160 654,134", "664,142 670,120 684,104", "692,128 698,110 712,98", "730,118 724,104 714,94", "754,142 750,122 740,106", "790,190 786,150 772,120"):
            t.traco(a, 2.4, CAB_L, afina=(0.6, 0.1))
        t.traco("644,136 658,108 684,90", 4.2, CAB_C, afina=(0.1, 0.1), opac=0.9)
        t.traco("762,108 780,124 790,146", 3.4, CAB_C, afina=(0.1, 0.1), opac=0.8)
    for lado in (-1, 1):
        with t.em(centro=(708, 0), espelha=lado > 0):
            t.forma("652,139~2 668,139 688,147 704,163~1.5 700,172~1.5 684,160 666,150", CAB_L if not metal else (54, 40, 40), linha=2.0, sombra=0)
    t.traco("704,140 703,148 705,155", 2.4, PELO_L, afina=(0.2, 0.9))
    t.traco("712,140 713,148 711,155", 2.4, PELO_L, afina=(0.2, 0.9))


def iguilda(t):
    """Dona Iguilda. Metade da escala do desenho original."""
    _iguilda_corpo(t)


ACO, ACO_L = (138, 141, 158), (62, 64, 80)


def _tentaculo(t, cam, w0, w1, passo=13.0):
    """Braço mecânico: mangueira de aço com anéis."""
    tubo(t, cam, w0, w1, ACO, 3.4, sombra=(w0 + w1) * 0.13)
    p = achatar(ler(cam).subs[0], False, 1.0)
    ac = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    s = passo
    while s < ac[-1] - 4:
        x, y = np.interp(s, ac, p[:, 0]), np.interp(s, ac, p[:, 1])
        xa, ya = np.interp(s - 2, ac, p[:, 0]), np.interp(s - 2, ac, p[:, 1])
        ang = math.degrees(math.atan2(y - ya, x - xa))
        w = w0 + (w1 - w0) * s / ac[-1]
        with t.em(x, y, rot=ang):
            t.traco(f"0,{-w / 2} {w * .16},0 0,{w / 2}", 2.6, ACO_L, afina=(1, 1))
            t.traco(f"4,{-w / 2 + 2.6} {4 + w * .05},{-w * .28} {4 + w * .09},{-w * .1}", 2.4, (228, 232, 244), afina=(0.4, 0.1), opac=0.75)
        s += passo


def _garra(t, x, y, rot, esc=1.0):
    """Garra de aço com cinco lâminas e uma luz vermelha no meio."""
    with t.em(x, y, rot=rot, esc=esc):
        for a, k, vira in ((-104, 0.80, 1), (104, 0.80, -1), (-58, 0.98, 1), (58, 0.98, -1), (0, 1.06, 1)):
            with t.em(rot=a, esc=(k, k * vira)):
                with t.peca("8,-13* 28,-20 50,-15 76,6~1.5 52,3 30,9 8,13*", ACO, linha=3.2, sombra=5):
                    t.traco("16,-9 34,-12 54,-6", 2.6, (232, 236, 246), afina=(0.2, 0.1), opac=0.8)
                    t.traco("20,3 36,-1 52,-1", 2.0, ACO_L, afina=(0.6, 0.1))
        t.forma(elipse(0, 0, 21), clarear(ACO, 0.10), linha=3.4, sombra=6)
        for i in range(6):
            a = math.radians(30 + i * 60)
            t.mancha(elipse(15.4 * math.cos(a), 15.4 * math.sin(a), 2.0), ACO_L)
        with t.peca(elipse(0, 0, 9), (240, 30, 34), linha=2.6, sombra=0,
                    grad=("redondo", -2, -2, 0, 11, [(0, (255, 220, 190)), (0.35, (255, 90, 70)), (1, (150, 0, 14))])):
            t.mancha(elipse(-3, -3.4, 2.4, 1.8), (255, 255, 255), 0.95)


def iguilda_robo(t):
    """Dona Iguilda Robô: metade gente, metade lata, com quatro braços mecânicos nas costas."""
    _tentaculo(t, "700,330 640,296 560,284 490,300 432,336", 33, 22)
    _tentaculo(t, "700,352 640,374 570,398 500,440 456,480", 33, 22)
    _tentaculo(t, "716,330 776,296 856,278 930,288 990,320", 33, 22)
    _tentaculo(t, "716,352 780,366 850,396 924,430 984,472", 33, 22)
    _garra(t, 414, 350, 146)
    _garra(t, 438, 498, 132)
    _garra(t, 1008, 332, 28)
    _garra(t, 1002, 486, 40)

    # perna de lata com pé de garra (fica atrás da saia)
    with t.em(732, 0):
        for p, tom in (("-8,596* -30,602 -50,616 -58,628~1.5 -30,625 -6,622*", 0.0), ("8,596* 32,600 54,612 66,628~1.5 34,625 6,622*", 0.0),
                       ("-10,592* -20,604 -22,618 -16,630~1.5 -2,622 4,606*", 0.06), ("10,592* 22,604 26,618 22,630~1.5 6,622 -2,606*", 0.06)):
            with t.peca(p, clarear(ACO, tom), linha=3.0, sombra=4):
                pass
    tubo(t, "724,486 729,540 732,590", 19, 17, ACO, 3.2)
    t.forma(elipse(728.6, 540, 13.4, 12), clarear(ACO, 0.12), linha=3.0, sombra=4)
    t.mancha(elipse(728.6, 540, 5), ACO_L)
    for y in (512, 522, 562, 572):
        t.traco(f"{718 + (y - 500) * .06},{y} {727 + (y - 500) * .06},{y + 2.4} {737 + (y - 500) * .06},{y}", 2.4, ACO_L, afina=(1, 1))
    t.forma(elipse(732, 597, 15, 11), clarear(ACO, 0.08), linha=3.2, sombra=5)

    # metade gente, metade robô
    corte = "709,40* 712,96* 707,130* 710,170* 706,200* 711,240* 707,280* 712,312* 706,344* 711,380* 706,420* 712,460* 708,506*"
    with t.recorte("560,40* " + " ".join(corte.split()) + " 708,512* 709.6,512* 709.6,700* 560,700*"):
        _iguilda_corpo(t)
    with t.recorte(" ".join(corte.split()) + " 900,506* 900,40*"):
        _iguilda_corpo(t, metal=True)
    with t.recorte(t.m_forma(CABECA_IG).ou(t.m_forma("686,290* 730,290* 732,380* 762,494* 652,494* 684,380*")).menos(t.m_forma(CABELO_IG))):
        with t.recorte("560,132* 900,132* 900,206* 560,206* | 560,232* 900,232* 900,520* 560,520*"):
            t.traco(corte, 3.0, LINHA, afina=(1, 1))
