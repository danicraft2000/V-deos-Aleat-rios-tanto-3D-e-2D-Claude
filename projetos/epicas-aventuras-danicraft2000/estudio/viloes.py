"""Vilões da série."""
import math
from dataclasses import dataclass, replace

import numpy as np

from .caras import CARAS, Olho, Rosto, boca, brilho4, cara_de, espiral, menor, olho, palpebras, rosto, simbolos
from .comum import *  # noqa: F401,F403
from .curvas import achatar


TOM_CABELO = (214, 140, 120)  # sombra do cabelo na pele


def _fios(t, lista, c, w=2.8, afina=(0.7, 0.1)):
    for a in lista:
        t.traco(a, w, c, afina=afina)


# ================================================================= PREFEITO FAKE
CIANO, CIANO_L = (40, 226, 240), (0, 130, 158)
NOITE, NOITE_L = (34, 46, 100), (12, 16, 48)
COURO = (92, 56, 30)
CAB_PREF, CAB_PREF_L = (72, 44, 20), (34, 18, 6)
MAD, MAD_L = (166, 88, 34), (92, 40, 10)
WP = 3.8  # espessura da linha dele
BOLA_PREF = elipse(359, 140, 128)
TOPETE_PREF = "326,-6* 330,24 338,46 352,64~2 356,56 361,53* 372,70 388,84~2 392,74 397,69* 412,76 428,75~2 428,64 432,58* 442,54 456,44~2 470,20* 400,-20*"


def _martelo(t):
    """O martelo de prefeito, deitado, com o cabo para a direita."""
    t.forma("-52,-8~3 30,-8~3 30,9~3 -52,9~3", MAD, linha=3.0, sombra=4)
    t.traco("-46,-2.6 -20,-2.8 0,-2.4", 2.4, (220, 146, 84), afina=(0.2, 0.2))
    with t.peca("-84,-45~7 -44,-45~7 -44,46~7 -84,46~7", MAD, linha=3.4, sombra=8):
        for y in (-29, 29):
            t.traco(f"-88,{y} -64,{y + 2.4} -40,{y}", 9.0, LINHA, afina=(1, 1))
            t.traco(f"-88,{y} -64,{y + 2.4} -40,{y}", 5.0, (244, 198, 66), afina=(1, 1))
        for a in ("-74,-14 -72,2 -74,16", "-56,-18 -55,0 -57,18"):
            t.traco(a, 2.0, MAD_L, afina=(0.2, 0.2))
        t.traco("-79,-38 -79.6,-10 -79,20", 3.2, (224, 150, 88), afina=(0.2, 0.2), opac=0.9)


def _calca_noite(t, linha_calca, fundo_=" 570,640* 110,640*"):
    """A calça escura pintada na parte de baixo do barrigão."""
    t.mancha(linha_calca + fundo_, NOITE, grad=("reto", 0, 400, 0, 614, [(0, clarear(NOITE, 0.10)), (1, escurecer(NOITE, 0.06))]))


def _prefeito_corpo(t, costas=False):
    # braço de trás
    with junta(t, "braco_e"):
        with t.peca("256,206* 214,226 168,264 128,314 104,366 97,404 104,426 124,434 146,424 156,392 190,330 236,270", PELE, linha=WP, sombra=8):
            t.traco("112,430 116,416 114,404", 2.6, PELE_LINHA, afina=(1, 0.2))
            t.traco("126,434 131,420 129,408", 2.6, PELE_LINHA, afina=(1, 0.2))
    # pernas e sapatões
    with junta(t, "pernas"):
        sapato(t, 204, 660, -1, COURO, esc=1.44, linha=WP / 1.44)
        sapato(t, 434, 652, +1, COURO, esc=1.88, linha=WP / 1.88)
        t.forma("176,530* 268,560* 256,610 246,656~4 152,654~4 160,600", NOITE, linha=WP, sombra=9)
        with t.peca("352,580* 486,540* 498,590 494,656~4 364,660~4 364,626", NOITE, linha=WP, sombra=9):
            dobrinhas(t, ["496,612 478,622 456,622", "364,630 382,640 404,639"], NOITE_L, 3.2)

    # barrigão: camiseta e calça na mesma peça
    corpo = "343,214 424,226 494,280 538,352 548,420 532,494 486,560 420,602 343,614 266,602 196,556 152,492 138,420 148,346 194,274 262,226"
    linha_calca = "120,352* 142,372 200,428 262,470 326,496 400,508 470,513 526,502 560,484*"
    with t.peca(corpo, CIANO, linha=WP, sombra=26):
        if not costas:
            t.traco("324,474 330,481 340,482", 3.0, CIANO_L, afina=(0.2, 0.2))
        dobrinhas(t, ["166,330 184,350 206,362", "530,344 512,360 490,368", "228,440 246,440 262,432"], CIANO_L, 3.6)
        t.mancha("188,300 214,268 250,250 268,250 236,276 208,312 196,330", (255, 255, 255), 0.45, macio=1.2)
        _calca_noite(t, linha_calca)
        t.traco("130,382 200,446 262,487 326,512 400,524 470,528 540,512", 2.4, NOITE_L, afina=(1, 1))
        t.traco("343,518 350,560 344,612", 2.6, NOITE_L, afina=(1, 1))
        dobrinhas(t, ["346,602 320,584 296,580", "346,602 374,586 398,582"], NOITE_L, 3.2)
        if costas:  # bolsos da calça
            for p in ("214,472* 218,512 256,532 290,524 290,498*", "398,522* 400,556 438,566 474,548 474,528*"):
                t.traco(p, 2.4, NOITE_L, afina=(1, 1))
        t.sombra_projetada(BOLA_PREF, 0, 16, opac=0.5, tom=(120, 150, 190))
        t.traco(linha_calca, WP, LINHA, afina=(1, 1))
    if costas:
        # de costas só aparece o braço até o cotovelo: o resto está na frente, segurando o martelo
        with t.peca("436,250* 452,232 476,238 508,266 532,304 543,342 538,368 520,378 502,366 490,336 470,304 444,282*", PELE, linha=0, sombra=10):
            t.sombra_projetada(BOLA_PREF, 6, 14, opac=0.8, tom=TOM_CABELO)
            t.traco("508,352 518,357 529,354", 2.6, PELE_LINHA, afina=(0.2, 0.2))
        t.traco("444,282 470,304 490,336 502,366 520,378 538,368 543,342 532,304 508,266 476,238 452,232", WP, afina=(0.15, 1))
        return
    t.forma(elipse(343, 511, 6.4), (240, 196, 60), linha=2.4, sombra=1.6)
    with junta(t, "braco_d"):
        with t.em(342, 400, rot=27):
            _martelo(t)

        # braço da frente segurando o martelo
        braco = "440,244* 452,232 474,238 506,268 527,306 522,344 500,392 470,436 456,462 438,482 404,493 368,484 346,460 342,428 356,404 382,394 398,399* 424,366 446,326 452,284"
        with t.peca(braco, PELE, linha=WP, sombra=10):
            t.sombra_projetada(BOLA_PREF, 6, 14, opac=0.8, tom=TOM_CABELO)
            for a in ("345,424 362,426 374,421", "343,447 361,449 374,444", "356,472 370,470 380,464"):
                t.traco(a, 2.8, PELE_LINHA, afina=(1, 0.2))
            t.traco("398,399 390,409 390,422", 3.0, PELE_LINHA, afina=(1, 0.15))
            t.traco("505,330 494,350 480,366", 2.6, PELE_LINHA, afina=(0.1, 0.2), opac=0.7)
        # alça da regata por cima do ombro
        t.forma("352,392 372,384 392,392 398,408 388,422 370,424 354,414", PELE, linha=3.0, sombra=4)


def _prefeito_boca(t):
    t.traco("332,220 346,233 366,236 384,229 396,214", 4.2, LINHA, afina=(0.4, 0.4))
    t.traco("390,211 397,212 402,217", 3.0, LINHA, afina=(0.4, 0.4))


ROSTO_PREF = Rosto(
    olhos=(Olho(elipse(281, 112, 45), (299, 129, 10.6, 11.4), 1, "315,62 300,48 282,49 268,60", sobr_w=7.0, sobr_afina=(0.4, 0.3), linha=3.4, sobe=0.5, desce=0.8),
           Olho(elipse(358, 149, 51), (325, 145, 10.8, 11.8), -1, "338,100 356,89 382,86 410,98", sobr_w=7.6, sobr_afina=(0.9, 0.3), linha=3.4, sobe=0.5, desce=0.5)),
    boca=(362, 230, 0.74, -5), cabeca=BOLA_PREF, marca=(500, 36, 1.4), cor_sobr=CAB_PREF_L, normal=_prefeito_boca, linha=3.8,
    jeito=dict(cima=(0.44, 0.08), outro=dict(cima=(0.09, 0.31))), lagrimas=((250, 172), (404, 206)))


def _topete(t):
    t.sombra_projetada(TOPETE_PREF, 2, 7, opac=0.75, tom=TOM_CABELO)
    with t.peca(TOPETE_PREF, CAB_PREF, linha=3.4, sombra=0):
        _fios(t, ("348,52 346,34 350,18", "382,72 378,48 380,26", "418,68 412,46 410,26"), CAB_PREF_L)
        t.traco("352,24 376,17 402,19", 4.0, (140, 92, 50), afina=(0.1, 0.1), opac=0.9)


def prefeito_cabeca(t, cara="normal", costas=False):
    with t.peca(BOLA_PREF, PELE, linha=WP, sombra=26, grad=False):
        t.mancha(elipse(286, 62, 26, 14, -40), (255, 255, 255), 0.28, macio=6)
        if not costas:
            bochecha(t, 270, 196, 20, 12)
            bochecha(t, 432, 206, 20, 12)
            t.traco("340,252 356,256 372,252", 2.4, PELE_LINHA, afina=(0.2, 0.2))
            simbolos(t, ROSTO_PREF, cara, atras=True)
        else:
            t.traco("330,232 359,240 388,232", 2.6, PELE_LINHA, afina=(0.2, 0.2), opac=0.7)
        with t.em(centro=(359, 12), esc=(1, 0.6 if costas else 1)):  # de costas o topete aparece menos
            _topete(t)
    if costas:
        return
    rosto(t, ROSTO_PREF, cara, sombra=False)
    if CARAS[cara].sobr[0] <= 0:  # testa franzida
        t.traco("345,80 339,88 337,96", 2.8, PELE_LINHA, afina=(0.2, 0.9))


def _prefeito_lado(t):
    """De perfil, olhando para a esquerda (é para lá que ele olha na folha)."""
    with t.em(-24, -8):
        sapato(t, 372, 652, -1, escurecer(COURO, 0.25), esc=1.7, linha=WP / 1.7)
    with t.peca("270,570* 380,560* 384,600 376,650~4 290,650~4 276,610", escurecer(NOITE, 0.3), linha=WP, sombra=0):
        pass
    sapato(t, 372, 652, -1, COURO, esc=1.7, linha=WP / 1.7)
    with t.peca("310,560* 452,530* 446,590 430,656~4 326,660~4 316,610", NOITE, linha=WP, sombra=9):
        dobrinhas(t, ["320,622 340,632 362,631", "440,612 420,622 398,621"], NOITE_L, 3.2)
    corpo = "350,210 416,220 462,262 488,330 494,410 482,490 450,552 396,592 324,602 244,588 178,546 136,484 122,412 136,342 176,284 232,240 292,216"
    linha_calca = "110,470* 150,500 214,524 284,530 354,514 420,478 470,438 510,398*"
    with t.peca(corpo, CIANO, linha=WP, sombra=24):
        dobrinhas(t, ["484,330 466,350 444,358", "150,338 170,352 192,358", "492,404 472,416 452,418"], CIANO_L, 3.6)
        t.traco("152,430 158,438 168,439", 3.0, CIANO_L, afina=(0.2, 0.2))  # umbigo
        t.mancha("172,306 196,272 232,254 250,254 218,280 192,318 180,334", (255, 255, 255), 0.45, macio=1.2)
        _calca_noite(t, linha_calca)
        t.traco("112,486 150,516 214,540 284,546 354,530 424,492 500,424", 2.4, NOITE_L, afina=(1, 1))
        t.traco("360,520 372,560 360,600", 2.6, NOITE_L, afina=(1, 0.6))
        t.sombra_projetada(BOLA_PREF, 0, 16, opac=0.5, tom=(120, 150, 190))
        t.sombra_projetada("330,250* 420,250* 410,360 380,440* 320,440* 310,350", 10, 6, opac=0.4, tom=(120, 150, 190))
        t.traco(linha_calca, WP, LINHA, afina=(1, 1))
    # braço solto
    with t.peca("366,236* 394,236 412,262 414,310 400,362 380,404 372,440 352,454 326,448 316,428 324,402 334,372 334,320 334,268", PELE, linha=WP, sombra=9):
        t.sombra_projetada(BOLA_PREF, 0, 14, opac=0.8, tom=TOM_CABELO)
        t.traco("334,452 336,438 332,426", 2.6, PELE_LINHA, afina=(1, 0.2))
        t.traco("350,454 353,440 349,428", 2.6, PELE_LINHA, afina=(1, 0.2))
        t.traco("324,402 332,410 334,420", 2.8, PELE_LINHA, afina=(1, 0.2))
    # --- cabeça
    with t.peca(BOLA_PREF, PELE, linha=WP, sombra=26, grad=False):
        bochecha(t, 312, 208, 20, 12)
        t.mancha(elipse(286, 62, 26, 14, -40), (255, 255, 255), 0.28, macio=6)
        with t.em(-26, 2):
            _topete(t)
    olho_ = elipse(262, 124, 31, 48)
    palp = "210,40* 226,84 262,98 306,120* 320,40*"
    with t.recorte(BOLA_PREF):
        with t.peca(olho_, BRANCO_OLHO, linha=3.4, sombra=0, vivo=0.12, grad=False):
            t.mancha(ler(palp).mover(0, 8), (190, 194, 222), 0.9, macio=0.8)
            t.mancha(palp, clarear(PELE, 0.05))
            t.traco("224,84 262,98 296,114", 4.4, LINHA, afina=(0.9, 0.9))
        t.traco(olho_, 3.4, LINHA, afina=None, fechado=True)
        t.traco(arco(359, 140, 128, 128, 160, 216), 7.6, LINHA, afina=(1, 1))
    pupila_preta(t, 249, 136, 8.4, 11.6)
    t.traco("244,70 262,60 284,64 300,80", 7.4, CAB_PREF_L, afina=(0.5, 0.3))
    t.traco("253,212 270,222 290,218 304,200", 4.2, LINHA, afina=(0.9, 0.4))
    t.traco("298,197 305,197 310,202", 3.0, LINHA, afina=(0.4, 0.4))


prefeito = boneco(_prefeito_corpo, prefeito_cabeca, _prefeito_lado, 343)


# ==================================================================== XERIFE MAL
MAR, MAR_L = (156, 70, 28), (84, 28, 6)
CHAPEU, CHAPEU_L = (104, 56, 28), (50, 22, 8)
CAB_XER, CAB_XER_L = (168, 72, 22), (96, 34, 6)
VM = (236, 34, 38)
OURO = (255, 206, 58)
CINZA_SAPATO = (100, 100, 114)
WX = 3.2
BOLA_XER = elipse(772, 297, 124)


def _xerife_corpo(t, costas=False):
    with junta(t, "pernas"):
        sapato(t, 734, 682, -1, CINZA_SAPATO, esc=1.08, linha=WX)
        sapato(t, 786, 682, +1, CINZA_SAPATO, esc=1.08, linha=WX)
        with t.peca("710,560* 810,560* 810,620 809,686~3 764,688~3 760,604* 756,688~3 711,686~3 710,620", MAR, linha=WX, sombra=7):
            dobrinhas(t, ["760,604 750,596 738,595", "760,604 770,596 783,595", "711,634 721,641 733,641", "810,630 799,638 787,638"], MAR_L, 2.6)
            t.sombra_projetada("690,550* 840,550* 840,572* 766,588 690,572*", 0, 6)

    # braço na cintura (atrás do tronco)
    with junta(t, "braco_d"):
        with t.peca("838,500* 852,512 850,530 836,542 818,544 806,534 808,514 822,502", PELE, linha=2.8, sombra=4):
            for a in ("810,520 818,522 824,528", "808,530 816,532 820,538"):
                t.traco(a, 2.0, PELE_LINHA, afina=(1, 0.2))
        with t.peca("800,400* 838,398 872,414 889,446 880,488 852,526~3 823,502~3 840,480 844,462 834,449 806,450*", MAR, linha=WX, sombra=8):
            dobrinhas(t, ["844,462 857,456 868,456", "842,472 853,472 863,476"], MAR_L, 2.6)
            t.traco("824,496 838,506 855,521", 2.2, MAR_L, afina=(1, 1))
            t.sombra_projetada(BOLA_XER, 6, 10, opac=0.6)
    # paletó
    with t.peca("712,392* 812,392* 820,440 826,510 818,570~7 768,583 710,574~7 712,500 708,440", MAR, linha=WX, sombra=9):
        dobrinhas(t, ["710,520 722,528 736,529", "825,530 812,539 797,541"], MAR_L, 2.6)
        t.traco("768,470 769,520 767,582", 2.4, MAR_L, afina=(0.2 if costas else 0.8, 1))
        t.sombra_projetada(BOLA_XER, 2, 14, opac=0.6)
        if not costas:
            for y in (496, 530):
                t.forma(elipse(777, y, 3.6), OURO, linha=1.8, sombra=1.2)
            t.traco("788,548 800,546 812,546", 2.6, MAR_L, afina=(0.8, 0.8))
    if not costas:
        # camisa, lapelas e gravata curtinha
        t.forma("742,400* 798,400* 786,440 768,474 752,440", (250, 246, 240), linha=2.4, sombra=0)
        with t.recorte("742,400* 798,400* 786,440 768,474 752,440"):
            t.sombra_projetada(BOLA_XER, 2, 12, opac=0.6)
        for lado in (-1, 1):
            with t.em(centro=(769, 0), espelha=lado > 0):
                t.forma("742,396* 728,404 721,424~2 732,434* 722,440~2 742,462 768,484* 756,446 748,420", clarear(MAR, 0.10), linha=2.6, sombra=3)
        with t.peca("760,424* 778,424* 784,444 770,462~2 755,444", VM, linha=2.6, sombra=4):
            t.traco("765,430 768,440 769,452", 1.8, (150, 6, 24), afina=(0.2, 0.2))
        t.forma("757,414~3 781,414~3 778,429~3 760,429~3", clarear(VM, 0.08), linha=2.6, sombra=3)
        _estrela_xerife(t, 748, 506)
    # braço solto
    with junta(t, "braco_e"):
        mao_redonda(t, 705, 552, +1, esc=1.12, rot=3)
        with t.peca("722,402* 706,410 694,440 687,490 682,541~3 681.6,552~4 727,549~4 730,500 734,450", MAR, linha=WX, sombra=7):
            t.traco("682.6,540 704,544.6 728,538.6", 2.2, MAR_L, afina=(1, 1))
            dobrinhas(t, ["731,470 719,478 706,478", "730,480 721,488 711,490"], MAR_L, 2.6)
            t.sombra_projetada(BOLA_XER, 0, 10, opac=0.6)


def _estrela_xerife(t, x, y, larg=1.0):
    with t.em(x, y, rot=-8, esc=(larg, 1)):
        with t.peca(estrela(0, 0, 14, 6.6, raio=1.4), OURO, linha=2.4, sombra=2.6):
            t.mancha(estrela(0, 0, 7.4, 3.6), clarear(OURO, 0.5), 0.9)


CABELO_XER = ("640,246* 664,240 676,232* 682,244 696,250~1.5 700,238 706,229* 716,238 733,242~1.5 734,230 738,221* 750,226 768,222~1.5 766,210 768,202* 780,202 797,193~1.5"
              " 794,180 790,160* 700,140* 640,190*")
# a sobrancelhona única: em V (de sempre) e arqueada (alegre, triste ou com susto)
MONO_V = ((672, 244), (690, 252), (716, 266), (758, 278), (797, 279), (826, 248), (858, 214), (872, 204),
          (862, 228), (838, 262), (806, 297), (782, 301), (744, 295), (706, 281), (684, 264))
MONO_ARCO = ((662, 262), (686, 242), (716, 232), (758, 226), (797, 221), (830, 216), (862, 222), (882, 236),
             (872, 243), (846, 235), (810, 240), (782, 245), (744, 249), (708, 256), (680, 268))


# um lado levantado e o outro caído
MONO_DUVIDA = ((664, 270), (684, 250), (714, 238), (752, 240), (797, 262), (828, 262), (858, 254), (884, 256),
               (870, 270), (842, 279), (804, 281), (776, 266), (744, 256), (712, 256), (684, 270))


def _sobrancelhona(t, c):
    dentro, fora, _ = c.sobr
    bravo = dentro <= 0 and not c.outro.get("sobr", (0,))[0] > 0
    forma = MONO_V if bravo else MONO_DUVIDA if dentro <= 0 else MONO_ARCO
    pts = []
    for k, (x, y) in enumerate(forma):
        u = min(1.0, (797 - x) / 125 if x < 797 else (x - 797) / 75)
        sobe = 0 if forma is MONO_DUVIDA else (dentro * (1 - u) + fora * u) * (24 if bravo else 46)
        canto = {0: "~2", 7: "~2"} if forma is MONO_DUVIDA else {0: "~2", 4: "*", 7: "~2", 10: "*"}
        pts.append(f"{x},{y - sobe:.1f}" + canto.get(k, ""))
    t.forma(" ".join(pts), (92, 40, 14), linha=2.8, sombra=3)
    if bravo:
        t.traco("797,266 799,272 798,278", 2.6, PELE_LINHA, afina=(0.2, 0.9))
        t.traco("806,254 805,262 803,270", 2.6, PELE_LINHA, afina=(0.2, 0.9))


def _xerife_risada(t):
    boca_ = "706,328~2 717,352 738,374 766,386 794,383 820,369~2 810,392 794,406 772,415 744,412 716,398 699,376 697,350"
    with t.peca(boca_, (255, 255, 255), linha=3.2, sombra=0, grad=False):
        t.mancha("706,320* 717,356 738,380 766,392 794,389 824,369* 824,360* 760,360*", (190, 190, 222), 0.7, macio=0.7)
        t.traco("697,372 716,387 742,398 768,402 794,397 814,384", 2.6, (90, 84, 110), afina=(0.8, 0.8))
        for a in ("711,342 703,368 704,392", "724,362 718,384 720,402", "742,377 738,396 740,413", "764,386 762,402 763,416", "786,385 787,399 788,410", "804,379 807,390 806,400"):
            t.traco(a, 2.0, (120, 114, 142), afina=(0.8, 0.8))
    t.traco("698,328 705,322 713,326", 3.0, LINHA, afina=(0.4, 0.4))
    t.traco("817,362 824,366 825,374", 3.0, LINHA, afina=(0.4, 0.4))


ROSTO_XER = Rosto(
    olhos=(Olho(elipse(840, 287, 40, 51), (822, 294, 10, 14.6), -1), Olho(elipse(756, 308, 48, 52), (785, 312, 10.6, 14.6), 1)),
    boca=(766, 380, 0.70, 10), cabeca=BOLA_XER, marca=(914, 196, 1.4), normal=_xerife_risada, linha=3.4, lagrimas=((722, 366), (864, 342)))


def _xerife_olho_fechado(t, cx, cy, rx, ry):
    with t.peca(elipse(cx, cy, rx, ry), clarear(PELE, 0.12), linha=3.0, sombra=9):
        t.mancha(elipse(cx - rx * .35, cy - ry * .1, rx * .3, ry * .3), (255, 255, 255), 0.35, macio=5)


def xerife_cabeca(t, cara="normal", costas=False):
    c = CARAS[cara]
    with t.peca(BOLA_XER, PELE, linha=3.6, sombra=25, grad=False):
        if costas:
            nuca = ("640,330* 660,340 676,356~1.5 684,344 692,334* 708,352 726,368~1.5 734,352 742,342* 760,358 780,372~1.5 788,354 796,340* 812,350 832,358~1.5 838,342 846,330*"
                    " 864,334 884,342~1.5 890,326 900,316* 900,150* 640,150*")
            t.sombra_projetada(nuca, 2, 8, opac=0.75, tom=TOM_CABELO)
            with t.peca(nuca, CAB_XER, linha=3.0, sombra=16):
                _fios(t, ("690,240 684,284 692,326", "736,220 732,284 742,334", "782,216 784,280 794,334", "828,226 838,280 842,322", "866,244 880,280 876,318"), CAB_XER_L, 2.6, (0.2, 0.2))
        else:
            t.sombra_projetada(CABELO_XER, 3, 8, opac=0.75, tom=TOM_CABELO)
            bochecha(t, 672, 330, 15, 10, (240, 80, 70), 0.30)
            bochecha(t, 862, 352, 15, 10, (240, 80, 70), 0.30)
            simbolos(t, ROSTO_XER, cara, atras=True)
            with t.peca(CABELO_XER, CAB_XER, linha=3.0, sombra=0):
                _fios(t, ("696,246 700,226 710,206", "732,238 732,218 738,198", "766,218 762,202 764,186"), CAB_XER_L, 2.4)
    if not costas:
        if cara == "normal":
            # olhos fechados de quem está rindo do mal
            _xerife_olho_fechado(t, 840, 287, 40, 51)
            _xerife_olho_fechado(t, 756, 308, 48, 52)
            with t.recorte(ler(elipse(840, 287, 42, 53)) + elipse(756, 308, 50, 54)):  # testa cobrindo a parte de cima
                t.mancha("640,170* 640,238* 676,252 716,276 760,288 800,291 832,258 872,210 890,170*", PELE)
            t.traco("736,314 744,331 760,338 776,331 784,313", 5.0, LINHA, afina=(0.35, 0.35))
            t.traco("826,294 832,308 843,312.6 855,304 862,284", 5.0, LINHA, afina=(0.35, 0.35))
            for a in ("741,328 734,336", "760,338 760,347", "778,329 786,336", "834,310 830,318", "845,312 848,321", "857,300 866,305"):
                t.traco(a, 3.0, LINHA, afina=(1, 0.2))
        else:
            rosto(t, ROSTO_XER, cara, soltos=False, sombra=False, com_boca=False)
        _sobrancelhona(t, c)
        boca(t, ROSTO_XER, c)
    with t.em(722, 190, rot=-27):
        _chapeu_xerife(t)
    if not costas:
        simbolos(t, ROSTO_XER, cara)


def _chapeu_xerife(t):
    """Chapéu torto."""
    with t.peca("-92,-14~4 -76,-4 -54,-2 0,2 54,-2 78,-6 94,-20~4 90,0 70,16 34,22 0,23 -36,22 -72,16 -90,2", CHAPEU, linha=3.4, sombra=6):
        t.traco("-82,0 -56,11 -10,16 40,15 78,4", 2.2, CHAPEU_L, afina=(0.2, 0.2))
        t.traco("-84,-6 -72,1 -58,3", 3.2, (255, 255, 255), afina=(0.2, 0.2), opac=0.35)
    with t.peca("-54,0* -52,-34 -56,-78~8 -34,-85 -12,-84 2,-78 16,-86 38,-87 58,-80~8 53,-40 55,0* 30,7 0,9 -30,7", CHAPEU, linha=3.4, sombra=9):
        t.mancha("-48,-73 -38,-78 -22,-79 -20,-76 -34,-72 -42,-64 -43,-52 -46,-52 -49,-62", (255, 255, 255), 0.32, macio=0.4)
        t.traco("2,-78 -3,-68 0,-58", 2.6, CHAPEU_L, afina=(0.8, 0.1))
        t.traco("2,-78 10,-70 20,-68", 2.4, CHAPEU_L, afina=(0.8, 0.1))
        with t.peca("-70,-22* -30,-15 0,-13 30,-15 70,-22* 70,-2* 30,5 0,7 -30,5 -70,-2*", (54, 30, 20), linha=2.4, sombra=0):
            t.traco("-46,-13 -20,-8.6 10,-7.6", 2.0, (140, 96, 66), afina=(0.1, 0.1))


def _xerife_lado(t):
    """De perfil, olhando para a direita."""
    with t.em(14, -4):
        sapato(t, 752, 682, +1, escurecer(CINZA_SAPATO, 0.24), esc=1.08, linha=WX)
    sapato(t, 752, 682, +1, CINZA_SAPATO, esc=1.08, linha=WX)
    with t.peca("730,560* 806,560* 808,620 800,686~3 730,688~3 728,620", MAR, linha=WX, sombra=7):
        dobrinhas(t, ["728,630 738,638 751,638", "808,618 798,626 785,626", "802,656 792,662 780,661"], MAR_L, 2.6)
        t.sombra_projetada("690,550* 840,550* 840,572* 766,588 690,572*", 0, 6)
    with t.peca("734,392* 800,392* 812,430 818,500 812,572~7 768,582 722,574~7 722,500 724,430", MAR, linha=WX, sombra=9):
        dobrinhas(t, ["817,516 805,524 791,525", "723,536 733,543 745,543"], MAR_L, 2.6)
        t.traco("804,410 800,440 808,476", 7.0, clarear(MAR, 0.12), afina=(0.6, 0.2))
        t.traco("798,404 793,438 806,480", 2.2, MAR_L, afina=(0.8, 0.4))
        t.sombra_projetada(BOLA_XER, 2, 14, opac=0.6)
        t.sombra_projetada("746,402* 792,402* 796,480 790,556* 744,556* 742,480", 6, 4, opac=0.45)
    _estrela_xerife(t, 806, 506, 0.55)
    with t.peca("792,414* 806,412~3 811,428 803,446~2 794,436", VM, linha=2.6, sombra=3):
        pass
    mao_redonda(t, 768, 554, +1, esc=1.12)
    with t.peca("768,402 784,408 793,436 796,490 791,542~3 790,554~4 746,554~4 745,542~3 741,490 743,436 752,408", MAR, linha=WX, sombra=7):
        t.traco("745,541 768,545.6 791,541", 2.2, MAR_L, afina=(1, 1))
        dobrinhas(t, ["741,470 752,478 765,478", "742,482 751,489 762,491"], MAR_L, 2.6)
        t.sombra_projetada(BOLA_XER, 0, 12, opac=0.6)
    # --- cabeça
    pelo = ("640,372* 664,378 684,392~1.5 688,374 694,362* 712,370 732,382~1.5 732,360 736,344* 750,346 768,352~1.5 762,326 764,302* 774,304 788,308~1.5 782,276 786,250*"
            " 800,248 816,252~1.5 812,236 816,222* 832,222 850,226~1.5 846,206 850,190* 850,150* 640,150*")
    with t.peca(BOLA_XER, PELE, linha=3.6, sombra=25, grad=False):
        t.sombra_projetada(pelo, 3, 8, opac=0.75, tom=TOM_CABELO)
        bochecha(t, 812, 356, 15, 10, (240, 80, 70), 0.30)
        with t.peca(pelo, CAB_XER, linha=3.0, sombra=0):
            _fios(t, ("690,230 676,290 688,350", "724,214 716,280 728,334", "756,206 752,250 758,292", "790,204 786,220 790,238", "824,196 822,206 824,216"), CAB_XER_L, 2.6, (0.2, 0.2))
    with t.recorte(BOLA_XER):
        _xerife_olho_fechado(t, 858, 296, 29, 50)
        with t.recorte(elipse(858, 296, 31, 52)):
            t.mancha("800,170* 800,236* 830,256 860,276 900,300* 910,170*", PELE)
        t.traco(arco(772, 297, 124, 124, -30, 28), 7.2, LINHA, afina=(1, 1))
    t.traco("842,302 849,316 861,320 873,312 878,298", 5.0, LINHA, afina=(0.35, 0.35))
    for a in ("845,312 838,319", "861,320 861,329", "874,311 882,317"):
        t.traco(a, 3.0, LINHA, afina=(1, 0.2))
    t.forma("806,232~2 824,234 848,248 872,268 892,288* 890,301~2 868,290 842,270 820,254", (92, 40, 14), linha=2.8, sombra=3)
    with t.recorte(BOLA_XER):
        riso = "912,352* 884,362 856,358 838,340~2 834,362 842,386 862,402 890,404 920,392*"
        with t.peca(riso, (255, 255, 255), linha=3.2, sombra=0, grad=False):
            t.mancha("920,346* 884,368 854,364 836,340* 850,336* 920,336*", (190, 190, 222), 0.7, macio=0.7)
            t.traco("835,366 856,382 884,386 920,376", 2.6, (90, 84, 110), afina=(0.8, 0.8))
            for a in ("852,354 846,372 850,392", "868,360 865,380 868,402", "884,361 884,382 886,403"):
                t.traco(a, 2.0, (120, 114, 142), afina=(0.8, 0.8))
        t.traco(arco(772, 297, 124, 124, 20, 60), 7.2, LINHA, afina=(1, 1))
    t.traco("830,338 837,334 844,338", 3.0, LINHA, afina=(0.4, 0.4))
    with t.em(738, 184, rot=-19):
        _chapeu_xerife(t)


xerife = boneco(_xerife_corpo, xerife_cabeca, _xerife_lado, 769)


# ================================================================= SAULO E SAULE
HASTE = (30, 28, 38)
PRETO, PRETO_L, BRILHO_TERNO = (58, 56, 74), (24, 22, 34), (112, 110, 138)
CAB_AG, CAB_AG_L = (46, 42, 56), (18, 14, 24)
BR = (250, 250, 253)
SAPATO_AG = (44, 42, 54)
LENTE = (44, 46, 66)
GRAV_SAULO, GRAV_SAULE = (232, 30, 36), (40, 80, 246)
WA = 3.2
BOLA_AG = elipse(382, 147, 132.5)


def _agente_corpo(t, gravata, costas=False):
    with junta(t, "pernas"):
        sapato(t, 322, 574, -1, SAPATO_AG, esc=0.98, linha=WA)
        sapato(t, 382, 574, +1, SAPATO_AG, esc=0.98, linha=WA)
        with t.peca("296,446* 408,446* 407,510 406,578~3 357,580~3 352,492* 347,580~3 298,578~3 297,510", PRETO, linha=WA, sombra=7):
            t.traco("351.6,466 352,480 352,492", 2.4, PRETO_L, afina=(1, 1))
            dobrinhas(t, ["298,522 309,529 322,529", "407,518 395,526 382,526", "352,492 341,485 329,484", "352,492 363,485 375,484"], PRETO_L, 2.6)
            for a in ("322,500 321,540 321,576", "382,500 383,540 383,576"):
                t.traco(a, 1.8, BRILHO_TERNO, afina=(0.1, 0.8), opac=0.55)
            t.sombra_projetada("280,440* 420,440* 420,464* 352,472 280,464*", 0, 5)

    if costas:
        with t.peca("322,262* 306,266 296,290 292,350 292,440 293,461~5 336,468 352,467 368,468 411,461~5 412,440 412,350 408,290 398,266 382,262*", PRETO, linha=WA, sombra=8):
            t.traco("352,280 352.6,380 352,436", 2.2, PRETO_L, afina=(0.3, 1))
            t.traco("352,436 348,452 349,469", 2.4, PRETO_L, afina=(0.8, 1))  # abertura do paletó
            dobrinhas(t, ["330,360 340,366 350,366", "374,360 364,366 354,366", "300,426 314,429 330,428", "404,426 390,429 374,428"], PRETO_L, 2.6)
            t.sombra_projetada(BOLA_AG, 0, 14, opac=0.6)
    else:
        # camisa branca e gravata
        with t.peca("316,262* 388,262* 376,350 352,414 328,350", BR, linha=2.4, sombra=0):
            t.sombra_projetada(BOLA_AG, -4, 14, opac=0.6)
        with t.peca("345,292* 359,292* 367,352 352,384~2 337,352", gravata, linha=2.8, sombra=5):
            for i in range(4):
                y = 308 + i * 17
                t.traco(f"334,{y + 10} 370,{y - 6}", 3.4, escurecer(gravata, 0.35), afina=(1, 1), opac=0.55)
        t.forma("340,276~3 364,276~3 360,295~3 344,295~3", clarear(gravata, 0.08), linha=2.8, sombra=3)
        # paletó
        for lado in (-1, 1):
            with t.em(centro=(352, 0), espelha=lado > 0):
                metade = "322,262* 306,266 296,290 292,350 292,440 293,461~5 336,468 352,466* 352,410* 338,372 328,320"
                with t.peca(metade, PRETO, linha=WA, sombra=0):
                    m = t.m_forma(metade)
                    t.pintar(m.menos(m.desloca(-5 * t.k, -4 * t.k)).desfoca(0.3 * t.k), (178, 160, 205), 0.9, "mult")
                    t.traco("300,426 314,429 330,428", 3.4, PRETO_L, afina=(0.8, 0.8))
                    t.sombra_projetada(BOLA_AG, 0, 12, opac=0.6)
                with t.peca("324,262* 312,274 307,296~2 318,305* 308,313~2 326,360 351,410* 341,360 332,312", clarear(PRETO, 0.12), linha=2.6, sombra=3):
                    t.traco("314,280 311,295 322,306", 1.8, BRILHO_TERNO, afina=(0.2, 0.2), opac=0.8)
        for y in (424, 446):
            t.forma(elipse(357, y, 3.8), (28, 26, 36), linha=1.8, sombra=0)
            t.mancha(elipse(355.8, y - 1.2, 1.2), (255, 255, 255), 0.8)
    # braços
    for lado in (-1, 1):
        with junta(t, BRACO[lado]), t.em(centro=(352, 0), espelha=lado > 0):
            _braco_agente(t)


def _braco_agente(t):
    mao_redonda(t, 288, 420, +1, esc=1.06, rot=3)
    t.forma("270,406* 309,410* 309,420~2 269,417~2", BR, linha=2.4, sombra=2)
    with t.peca("310,264* 294,272 283,300 275,350 267,402~3 266.6,411~4 311,415~4 313,370 317,330 318,300", PRETO, linha=WA, sombra=7):
        dobrinhas(t, ["316,338 304,346 292,346", "315,348 306,355 297,357"], PRETO_L, 2.6)
        t.traco("290,290 284,320 280,356", 2.4, BRILHO_TERNO, afina=(0.1, 0.1), opac=0.7)
        t.sombra_projetada(BOLA_AG, 0, 10, opac=0.6)
        for i in range(3):
            t.forma(elipse(302 - i * .3, 405 - i * 7.6, 2.4), (28, 26, 36), linha=1.2, sombra=0)


def _reflexos_lente(t, cx, cy, rx, ry, opac=1.0):
    for q, o in ((((-.72, -.05), (-.18, -.82), (.16, -.84), (-.56, .36)), 0.42), (((-.42, .52), (.36, -.78), (.48, -.70), (-.28, .66)), 0.30)):
        t.mancha(" ".join(f"{cx + a * rx},{cy + b * ry}*" for a, b in q), (255, 255, 255), o * opac, macio=0.2)


def _lente(t, o, r, c):
    """Óculos escuros. Conforme a expressão, a lente brilha ou deixa ver os olhos atrás dela."""
    cx, cy, rx, ry = o.pupila
    acesa = c.boca == "malvada"  # o velho truque de anime: a lente fica toda branca
    tons = [(0, (255, 255, 255)), (0.5, (214, 232, 255)), (1, (150, 186, 236))] if acesa else [(0, (28, 28, 40)), (0.55, LENTE), (1, (96, 102, 140))]
    with t.peca(elipse(cx, cy, rx, ry), (40, 40, 56), linha=4.2, sombra=0, cor_linha=(16, 12, 20),
                grad=("reto", cx - rx * .5, cy - ry, cx + rx * .4, cy + ry, tons)):
        if acesa:
            t.mancha(f"{cx - rx * .2},{cy + ry * .9}* {cx + rx * .7},{cy - ry * .8}* {cx + rx * .95},{cy - ry * .5}* {cx + rx * .2},{cy + ry * 1.0}*", (255, 255, 255), 0.8)
        elif c.nome in ("NORMAL", "TRAMANDO"):
            _reflexos_lente(t, cx, cy, rx, ry)
        else:
            d = o.dentro * rx
            forma = elipse(cx + d * .04, cy + ry * .05, rx * .66, ry * .62)
            olho(t, replace(o, forma=forma, pupila=(cx + d * .22, cy + ry * .10, rx * .17, ry * .21), linha=2.2), replace(r, palpebra=LENTE), c)
            _reflexos_lente(t, cx, cy, rx, ry, 0.45)
    if c.nome == "TRAMANDO" and o.dentro < 0:
        brilho4(t, cx + rx * .62, cy - ry * .66, ry * .42, (255, 255, 255), 1.8)


def _boca_saulo(t):
    t.traco("394,250 409,252 420,240 430,221 445,211 458,217 465,230", 4.6, LINHA, afina=(0.4, 0.4))
    t.traco("424,252 436,250 446,244", 2.2, PELE_LINHA, afina=(0.2, 0.2))


def _boca_saule(t):
    with t.peca("441,204~2 453,226 449,250 424,268 396,266 370,247~2 398,249 424,234", (96, 14, 34), linha=3.4, sombra=0, grad=False):
        t.mancha("441,200* 424,238 398,254 366,246* 372,256 400,264 428,248 446,224*", (255, 255, 255))
        t.mancha("400,272 412,256 432,250 452,256 440,276 418,282", (240, 78, 92))
        t.traco("424,256 420,262 418,268", 2.0, (180, 34, 56), afina=(0.3, 0.8))
    t.traco("433,203 441,198 449,203", 3.2, LINHA, afina=(0.4, 0.4))
    t.traco("364,243 366,250 372,253", 3.2, LINHA, afina=(0.4, 0.4))


ROSTO_SAULO = Rosto(
    olhos=(Olho(elipse(320.5, 151.5, 40), (320.5, 151.5, 40, 40), 1, "351,121 344,110 332,100 316,94", sobr_w=7.0, sobr_afina=(0.95, 0.3), sobe=0.7, desce=0.15,
                mansa="352,104 344,95 330,92 312,100"),
           Olho(elipse(396, 162, 49), (396, 162, 49, 49), -1, "365,118 382,104 404,97 434,101", sobr_w=7.6, sobr_afina=(0.95, 0.3), sobe=0.7, desce=0.15,
                mansa="364,104 380,94 404,94 434,106")),
    boca=(417, 236, 0.80, -25), cabeca=BOLA_AG, marca=(520, 44, 1.4), cor_sobr=CAB_AG_L, normal=_boca_saulo, linha=3.6, olho=_lente,
    lagrimas=((302, 202), (374, 222)))
ROSTO_SAULE = replace(ROSTO_SAULO, normal=_boca_saule)


def _brilho_cabelo_agente(t):
    t.mancha("300,56* 318,40 342,28 366,22.6* 368,29 346,36 326,48 312,62*", (150, 150, 186), 0.6, macio=0.3)
    t.mancha("374,21.6* 388,20.6 400,21.4* 399,27 388,27 376,28*", (150, 150, 186), 0.6, macio=0.3)


def _agente_cabeca(t, r, cara="normal", costas=False):
    with t.peca(BOLA_AG, PELE, linha=3.6, sombra=26, grad=False):
        if costas:
            nuca = ("236,176* 258,192 278,214~2 292,198 306,186* 322,212 342,236~2 354,216 368,200* 386,222 406,242~2 416,218 428,202* 446,218 468,228~2 478,206 490,190*"
                    " 506,192 530,186* 530,-20* 230,-20*")
            t.sombra_projetada(nuca, 2, 8, opac=0.75, tom=TOM_CABELO)
            with t.peca(nuca, CAB_AG, linha=WA, sombra=14):
                _fios(t, ("290,86 282,140 294,192", "336,58 330,150 340,216", "392,50 398,150 402,222", "440,72 456,140 458,206"), CAB_AG_L, 2.8, (0.2, 0.2))
                _brilho_cabelo_agente(t)
        else:
            franja_ = "240,30* 262,54 281,62* 286,82 299,106~2 316,88 338,70 362,53* 364,72 373,90~2 392,80 412,72 437,61* 432,90 435,121~2 450,110 475,101* 472,130 476,163~2 494,148 530,130* 540,20* 380,-10*"
            t.sombra_projetada(franja_, 2, 8, opac=0.75, tom=TOM_CABELO)
            if r is ROSTO_SAULE:
                bochecha(t, 286, 212, 17, 10)
            simbolos(t, r, cara, atras=True)
            with t.peca(franja_, CAB_AG, linha=WA, sombra=0):
                _fios(t, ("290,86 292,66 304,46", "370,78 370,58 378,38", "432,104 430,80 424,56", "473,146 468,120 456,92"), CAB_AG_L)
                _brilho_cabelo_agente(t)
    if costas:
        return
    t.traco("440,176 460,172 482,165", 5.0, HASTE, afina=(1, 0.8))
    rosto(t, r, cara, sombra=False)
    if CARAS[cara].sobr[0] <= 0 and cara != "confuso":  # testa franzida
        t.traco("352,92 350.6,102 352,112", 2.6, PELE_LINHA, afina=(0.2, 0.9))
        t.traco("361,91 361.6,101 364.6,110", 2.6, PELE_LINHA, afina=(0.2, 0.9))


def _agente_lado(t, gravata, feliz):
    """De perfil, olhando para a esquerda."""
    with t.em(-13, -4):
        sapato(t, 356, 574, -1, escurecer(SAPATO_AG, 0.3), esc=0.98, linha=WA)
    sapato(t, 356, 574, -1, SAPATO_AG, esc=0.98, linha=WA)
    with t.peca("314,446* 392,446* 393,510 386,578~3 330,580~3 320,510", PRETO, linha=WA, sombra=7):
        dobrinhas(t, ["321,520 332,528 345,528", "392,512 380,520 367,520", "386,550 376,556 364,555"], PRETO_L, 2.6)
        t.traco("352,480 354,530 354,576", 1.8, BRILHO_TERNO, afina=(0.1, 0.8), opac=0.55)
        t.sombra_projetada("280,440* 420,440* 420,464* 352,472 280,464*", 0, 5)
    # a frente: camisa e gravata aparecendo na beirada
    t.forma("328,262* 352,262* 346,330 330,398 320,372 318,300", BR, linha=2.4, sombra=0)
    with t.peca("326,284* 344,286* 344,344 328,392~2 318,350 319,304", gravata, linha=2.8, sombra=3):
        for i in range(5):
            y = 304 + i * 18
            t.traco(f"310,{y + 8} 346,{y - 4}", 3.4, escurecer(gravata, 0.35), afina=(1, 1), opac=0.55)
    with t.peca("342,262* 380,262* 396,296 400,360 398,461~5 360,470 318,463~5 313,436 314,408 324,384* 340,350 336,300", PRETO, linha=WA, sombra=8):
        dobrinhas(t, ["399,400 388,408 376,409", "314,440 326,444 338,443"], PRETO_L, 2.6)
        t.sombra_projetada(BOLA_AG, -30, 13, opac=0.6)
        t.sombra_projetada("346,268* 388,268* 394,340 390,420* 336,420* 336,340", -5, 5, opac=0.45)
    with t.peca("342,262* 330,274 326,298~2 336,306* 327,314~2 330,350 325,382* 338,340 350,300 352,276", clarear(PRETO, 0.12), linha=2.6, sombra=3):
        t.traco("332,281 330,296 340,306", 1.8, BRILHO_TERNO, afina=(0.2, 0.2), opac=0.8)
    # braço
    mao_redonda(t, 362, 420, -1, esc=1.06)
    t.forma("342,408* 383,408* 384,418~2 341,418~2", BR, linha=2.4, sombra=2)
    with t.peca("360,264 380,272 388,304 389,350 386,404~3 386,413~4 339,413~4 339,404~3 336,350 337,304 344,272", PRETO, linha=WA, sombra=7):
        dobrinhas(t, ["388,340 376,348 364,348", "387,351 377,357 367,358"], PRETO_L, 2.6)
        t.traco("346,296 343,326 343,360", 2.4, BRILHO_TERNO, afina=(0.1, 0.1), opac=0.7)
        t.sombra_projetada(BOLA_AG, -30, 11, opac=0.6)
        for i in range(3):
            t.forma(elipse(377, 404 - i * 7.6, 2.4), (28, 26, 36), linha=1.2, sombra=0)
    # --- cabeça
    with t.em(-26, 0):
        pelo = ("232,88* 254,82 274,66* 280,90 296,112~2 312,94 332,80* 336,106 350,130~2 364,114 380,104* 384,136 396,166~2 408,150 422,138* 426,172 440,204~2 454,188 468,178*"
                " 474,202 488,224~2 500,206 524,190* 540,20* 380,-20* 236,-10*")
        with t.peca(BOLA_AG, PELE, linha=3.6, sombra=26, grad=False):
            t.sombra_projetada(pelo, -2, 8, opac=0.75, tom=TOM_CABELO)
            if feliz:
                bochecha(t, 330, 214, 17, 10)
            t.traco("300,158 350,154 410,146", 5.4, HASTE, afina=(1, 1))
            with t.peca(pelo, CAB_AG, linha=WA, sombra=0):
                _fios(t, ("288,96 288,74 298,54", "342,112 340,84 350,58", "390,146 386,110 392,76", "436,184 430,140 430,100", "482,206 474,160 466,120"), CAB_AG_L)
                _brilho_cabelo_agente(t)
        with t.peca(elipse(282, 160, 28, 46), (40, 40, 56), linha=4.2, sombra=0, cor_linha=(16, 12, 20),
                    grad=("reto", 268, 114, 293, 206, [(0, (28, 28, 40)), (0.55, LENTE), (1, (96, 102, 140))])):
            _reflexos_lente(t, 282, 160, 28, 46)
        t.traco("262,122 276,108 294,101 318,104", 7.6, CAB_AG_L, afina=(0.95, 0.3))
        if feliz:
            with t.recorte(BOLA_AG):
                with t.peca("250,222* 276,232 304,226 326,206~2 330,232 316,254 290,266 262,262*", (96, 14, 34), linha=3.4, sombra=0, grad=False):
                    t.mancha("240,216* 276,226 304,220 326,200* 334,214* 308,238 276,244 240,236*", (255, 255, 255))
                    t.mancha("268,272 282,256 302,252 318,262 304,280 284,282", (240, 78, 92))
                t.traco(arco(382, 147, 132.5, 132.5, 100, 160), 7.2, LINHA, afina=(1, 1))
            t.traco("319,203 327,199 334,205", 3.2, LINHA, afina=(0.4, 0.4))
        else:
            t.traco("266,214 284,208 302,214 318,236", 4.6, LINHA, afina=(0.9, 0.4))
            t.traco("296,249 306,249 315,244", 2.2, PELE_LINHA, afina=(0.2, 0.2))


def _agente(gravata, r):
    def cabeca(t, cara="normal", costas=False):
        _agente_cabeca(t, r, cara, costas)

    def corpo(t, costas=False):
        _agente_corpo(t, gravata, costas)

    return cabeca, boneco(corpo, cabeca, lambda t: _agente_lado(t, gravata, r is ROSTO_SAULE), 352)


def _virado(fn):
    """O mesmo desenho, olhando para o outro lado."""
    def desenha(t, *a, **k):
        with t.em(centro=(352, 0), espelha=True):
            fn(t, *a, **k)
    return desenha


# a mesma dupla de terno, um bravo e outro rindo
saulo_cabeca, saulo = _agente(GRAV_SAULO, ROSTO_SAULO)
saule_cabeca, saule = map(_virado, _agente(GRAV_SAULE, ROSTO_SAULE))


# ======================================================================== AMONGO
LARANJA, LARANJA_L, LARANJA_C = (255, 142, 22), (166, 70, 0), (255, 226, 176)
AZUL_VISOR = (40, 184, 255)
AMARELO, AMARELO_L = (255, 222, 36), (190, 132, 0)
WM = 3.4
VISOR = "326,372 342,342 372,326 404,322 440,330 468,352 483,386 478,424 456,446 420,458 382,456 348,440 328,412"
OLHO_AMONGO = "-11,-14* 12,4* 10,14 2,18 -7,15 -12,4"
CORPO_AMONGO = ("299,358 318,322 356,299 400,293 440,301 468,326 483,360 487,410 484,476 479,548 474,590 462,613 438,622 412,616 398,594 393,566 386,549~4 371,547~4"
                " 368,574 362,604 348,620 324,617 303,598 296,566 299,500 293,420")


def _boca_amongo(t):
    """Sorrisão de tubarão: dentes brancos encaixados, como no desenho original."""
    boca_ = "367,375~2 355,392 346,414 349,438 366,453 392,456 415,447 433,436~3 436,430 429,426~3 410,429 391,419 377,401"
    dentro = [(368, 384), (373, 396), (381, 408), (392, 418), (405, 425), (418, 427), (430, 429)]
    fora = [(358, 392), (350, 409), (349, 428), (358, 445), (377, 453), (399, 452), (418, 443)]
    with t.peca(boca_, (255, 255, 255), linha=3.4, sombra=0, grad=False):
        t.mancha(ler(boca_) + ler(boca_).mover(3.4, -5), (190, 196, 224), 0.9, macio=0.4, regra=1)
        zig = [p for par in zip(dentro, fora) for p in par]
        t.traco(" ".join(f"{x},{y}*" for x, y in zig), 3.0, LINHA, afina=(1, 1))
    t.traco("430,424 437,427 438,434", 3.0, LINHA, afina=(0.4, 0.4))


def _olho_amongo(t, o, r, c):
    """Olho preto e bravo, com a luz vermelha acesa lá dentro."""
    cx, cy, rx, ry = o.pupila
    with t.em(cx, cy, espelha=o.dentro < 0):  # daqui em diante, "para dentro" é sempre à direita
        if c.nome == "NORMAL":
            t.mancha(OLHO_AMONGO, LINHA)
            t.mancha(elipse(-3, 3, 3.4, 4.2), (255, 60, 50))
            t.mancha(elipse(-4.4, 0.6, 1.5, 1.8), (255, 255, 255), 0.95)
        elif c.fecha == "tonto":
            t.traco(espiral(0, 2, 14, 2.3), 3.2, LINHA, afina=(0.5, 0.7))
        else:
            olhao = c.pupila < 0.5
            lx, ly = (14, 19) if olhao else (12.5, 17)
            m = t.m_forma(elipse(0, 2, lx, ly))
            for (a, b), topo in ((c.cima, True), (c.baixo, False)):
                if a > 0 or b > 0:
                    y = (2 - ly) if topo else (2 + ly)
                    s_ = 2 * ly if topo else -2 * ly
                    fora = y - s_
                    m = m.menos(t.m_forma(f"-30,{y + s_ * (b * 1.9 - a * 0.6)}* 30,{y + s_ * (a * 1.9 - b * 0.6)}* 30,{fora}* -30,{fora}*"))
            t.pintar(m, LINHA)
            with t.recorte(m):
                px, py = c.olhar[0] * 24 * (1 if o.dentro > 0 else -1), 3 + c.olhar[1] * 30 + (c.cima[0] + c.cima[1]) * 9
                k = max(0.5, c.pupila)
                t.mancha(elipse(px - 1, py, 4.4 * k, 5.4 * k), (255, 60, 50))
                t.mancha(elipse(px - 2.6 * k, py - 2.6 * k, 1.7 * k, 2.0 * k), (255, 255, 255), 0.95)


ROSTO_AMONGO = Rosto(
    olhos=(Olho(elipse(390, 386, 12, 17), (390, 385, 12, 17), 1, "402,386 386,370 370,361 358,366", sobr_w=6.6, sobr_afina=(0.95, 0.3), sobe=0.55, desce=0.10,
                mansa="401,361 392,352 379,349 366,356"),
           Olho(elipse(429, 386, 12, 17), (429, 385, 12, 17), -1, "416,386 430,373 446,366 464,362", sobr_w=6.6, sobr_afina=(0.95, 0.3), sobe=0.55, desce=0.10,
                mansa="419,359 429,349 443,347 456,355")),
    boca=(405, 430, 0.62, 4), cabeca=CORPO_AMONGO.split(" 484,476")[0] + " 486,470* 294,470*", marca=(500, 306, 1.15), normal=_boca_amongo, olho=_olho_amongo, linha=3.4,
    lagrimas=((374, 412), (448, 410)))


def _vidro_amongo(t, visor):
    """O aro e o vidro do visor (o rosto vai dentro)."""
    m = t.m_forma(visor).engorda(6 * t.k)
    t.pintar(m.engorda(2.6 * t.k), LINHA)
    t.pintar(m, escurecer(LARANJA, 0.22))
    return t.peca(visor, AZUL_VISOR, linha=3.0, sombra=13,
                  grad=("reto", 350, 322, 440, 458, [(0, (120, 222, 255)), (0.45, AZUL_VISOR), (1, (14, 120, 226))]))


def _visor_amongo(t, cara="normal"):
    with _vidro_amongo(t, VISOR):
        pass
    t.traco("324,362 342,336 372,320 402,316", 2.4, (255, 216, 160), afina=(0.2, 0.2), opac=0.8)
    with t.recorte(VISOR):
        # reflexos do vidro
        t.mancha("338,372* 350,350 370,336* 378,340* 358,356 346,378*", (255, 255, 255), 0.75, macio=0.3)
        t.mancha(elipse(341, 390, 3.4, 5, 12), (255, 255, 255), 0.75, macio=0.2)
        t.mancha("470,404* 478,404* 460,440* 448,448*", (255, 255, 255), 0.30, macio=0.4)
        c = cara_de(ROSTO_AMONGO, cara)
        simbolos(t, ROSTO_AMONGO, cara, atras=True)
        boca(t, ROSTO_AMONGO, c)
        rosto(t, ROSTO_AMONGO, cara, soltos=False, sombra=False, com_boca=False)


def _chapeuzinho(t):
    """Chapeuzinho amarelo."""
    with t.peca("270,302~10 292,276 326,264 343,264~10 362,280 378,312 340,352 304,360~6 284,332", AMARELO, linha=WM, sombra=9):
        t.traco("281,300 300,283 330,274", 4.0, (255, 252, 210), afina=(0.2, 0.2), opac=0.9)
        t.traco("290,336 316,318 348,304 372,300", 2.4, AMARELO_L, afina=(0.8, 0.8))
        t.traco("296,345 322,327 352,313 376,309", 2.4, AMARELO_L, afina=(0.8, 0.8))


def _mochila(t):
    with t.peca("240,418~12 268,411 300,414* 300,552* 266,551 238,547~12 235,480", LARANJA, linha=WM, sombra=9):
        t.traco("236,452 266,455 300,455", 2.6, LARANJA_L, afina=(1, 1))
        t.traco("246,428 258,424 276,424", 3.6, LARANJA_C, afina=(0.2, 0.2), opac=0.9)
        with t.peca("248,472~5 284,474~5 284,524~5 247,522~5", escurecer(LARANJA, 0.10), linha=2.6, sombra=3):
            for y in (486, 498, 510):
                t.traco(f"254,{y} 266,{y + .6} 278,{y + .8}", 2.6, LARANJA_L, afina=(0.8, 0.8))


def _mochila_costas(t):
    """A mochila vista por trás, com o bolso e a grade de ar."""
    with t.peca("316,414~16 352,407 388,406 424,408 460,417~16 465,480 460,546~16 424,554 388,555 352,553 316,544~16 311,480", LARANJA, linha=WM, sombra=13):
        t.traco("313,452 350,457 388,458 426,457 464,453", 2.6, LARANJA_L, afina=(1, 1))
        t.traco("324,428 340,421 364,418", 4.0, LARANJA_C, afina=(0.2, 0.2), opac=0.9)
        with t.peca("338,474~8 438,474~8 436,532~8 340,532~8", escurecer(LARANJA, 0.10), linha=2.6, sombra=4):
            for y in (488, 503, 518):
                t.traco(f"352,{y} 388,{y + 1} 424,{y}", 3.0, LARANJA_L, afina=(0.8, 0.8))


def _punho_amongo(t):
    with t.peca("300,508 312,486 336,476 356,480~3 364,488* 376,494 380,505 372,513* 380,520 379,536 368,544* 366,552 352,556 342,549* 334,556 316,556 304,545 298,528", LARANJA, linha=WM, sombra=7):
        for a in ("364,488 356,492 352,500", "372,513 361,513 354,517", "368,544 358,538 354,531", "342,549 341,541 343,534"):
            t.traco(a, 2.6, LARANJA_L, afina=(1, 0.15))
        t.traco("311,500 320,490 334,485", 3.6, LARANJA_C, afina=(0.2, 0.2), opac=0.9)


PES_AMONGO = (("362,604", "348,620", "324,617", "303,598"), ("462,613", "438,622", "412,616", "398,594"))


def sobe_pes(corpo, pes, quanto):
    """Levanta os pezinhos de um corpo que é uma peça só. quanto: quantas unidades sobe cada pé."""
    for pontos, dy in zip(pes, quanto):
        for p in pontos if dy else ():
            x, y = p.split(",")
            corpo = corpo.replace(p, f"{x},{float(y) - dy:.2f}")
    return corpo


def _amongo_corpo(t, costas=False):
    with junta(t, "cabeca"):
        _chapeuzinho(t)
    if not costas:
        _mochila(t)
    with t.peca(sobe_pes(CORPO_AMONGO, PES_AMONGO, (t.pose or {}).get("pes", (0, 0))), LARANJA, linha=WM, sombra=15):
        t.traco("312,344 328,322 354,308", 5.0, LARANJA_C, afina=(0.2, 0.2), opac=0.9)
        t.traco("297,560 322,568 368,562", 2.6, LARANJA_L, afina=(1, 0.8))
        t.traco("393,564 430,571 478,560", 2.6, LARANJA_L, afina=(0.8, 1))
        dobrinhas(t, ["483,488 470,496 456,497", "482,502 473,508 463,509", "386,549 402,538 420,535"], LARANJA_L, 3.0)
        if not costas:
            t.sombra_projetada(elipse(398, 390, 82, 71), 0, 10, opac=0.45)
    if costas:
        _mochila_costas(t)


def amongo_cabeca(t, cara="normal", costas=False):
    if costas:
        return
    # visor de vidro (um tico menor, para não encostar na beirada do corpo)
    with t.em(centro=(322, 390), esc=(0.955, 0.975)):
        _visor_amongo(t, cara)
        simbolos(t, ROSTO_AMONGO, cara)
    with junta(t, "punho"):
        _punho_amongo(t)


def amongo_busto(t, cara="normal"):
    """Para a folha de expressões: o Amongo não tem pescoço, a cabeça é o corpo."""
    _amongo_corpo(t)
    amongo_cabeca(t, cara)


def _amongo_lado(t):
    """De perfil, olhando para a direita: a mochila aparece inteira."""
    with t.em(-10, 0):
        _chapeuzinho(t)
    with t.peca("222,414~16 256,405 300,408* 300,560* 256,558 222,548~16 217,480", LARANJA, linha=WM, sombra=12):
        t.traco("218,452 256,456 300,456", 2.6, LARANJA_L, afina=(1, 1))
        t.traco("230,428 246,421 268,419", 4.0, LARANJA_C, afina=(0.2, 0.2), opac=0.9)
        with t.peca("234,474~7 282,476~7 282,532~7 233,530~7", escurecer(LARANJA, 0.10), linha=2.6, sombra=3):
            for y in (488, 503, 518):
                t.traco(f"242,{y} 258,{y + .8} 274,{y + 1}", 2.8, LARANJA_L, afina=(0.8, 0.8))
    # perna de trás
    t.forma("380,530* 457,530* 455,586 445,606 420,614 394,606 380,586", escurecer(LARANJA, 0.22), linha=WM, sombra=6)
    corpo = ("290,358 308,322 342,299 382,293 418,301 444,326 457,360 461,410 460,476 458,530 455,558~9 411,560~4"
             " 408,582 402,604 388,620 340,622 312,616 296,598 289,566 291,500 285,420")
    with t.peca(corpo, LARANJA, linha=WM, sombra=15):
        t.traco("303,344 318,322 342,308", 5.0, LARANJA_C, afina=(0.2, 0.2), opac=0.9)
        t.traco("290,560 330,571 408,564", 2.6, LARANJA_L, afina=(1, 0.8))
        dobrinhas(t, ["458,488 445,496 431,497", "457,502 448,508 438,509", "411,560 397,549 381,546"], LARANJA_L, 3.0)
        t.sombra_projetada(elipse(424, 390, 60, 66), 0, 10, opac=0.45)
    visor = "372,374 384,346 408,330 436,326 462,336 480,358 487,388 482,420 464,442 436,452 406,448 384,432 372,406"
    with _vidro_amongo(t, visor):
        pass
    t.traco("369,364 381,341 404,325 428,321", 2.4, (255, 216, 160), afina=(0.2, 0.2), opac=0.8)
    with t.recorte(visor):
        t.mancha("383,372* 392,354 408,342* 416,345* 400,358 391,376*", (255, 255, 255), 0.75, macio=0.3)
        t.mancha(elipse(384, 388, 3.0, 4.6, 12), (255, 255, 255), 0.75, macio=0.2)
        riso = "418,392~2 408,406 402,424 408,440 424,449 448,446 480,430* 492,404* 470,416 446,420 430,410"
        with t.peca(riso, (255, 255, 255), linha=3.4, sombra=0, grad=False):
            t.traco("419,400* 410,410* 426,412* 406,428* 437,420* 418,445* 452,422* 440,447* 466,418* 462,440* 484,410*", 3.0, LINHA, afina=(1, 1))
        with t.em(453, 384, espelha=True):
            t.mancha(OLHO_AMONGO, LINHA)
            t.mancha(elipse(-3, 3, 3.4, 4.2), (255, 60, 50))
            t.mancha(elipse(-4.4, 0.6, 1.5, 1.8), (255, 255, 255), 0.95)
        t.traco("426,364 444,364 460,374 472,388", 6.6, LINHA, afina=(0.3, 0.95))
    t.traco(visor, 3.0, LINHA, afina=None, fechado=True)
    with t.em(6, 0):
        _punho_amongo(t)


amongo = boneco(_amongo_corpo, amongo_cabeca, _amongo_lado, 388)


# ================================================================== DONA IGUILDA
CABECA_IG = ("708,90 746,97 772,122 782,158 781,186* 793,195 797,213 787,229* 778,256 754,276 722,285 692,283 664,268"
             " 648,236* 636,224 636,204 648,190* 647,158 654,124 676,99")
CABELO_IG = ("630,212~2 625,166 636,116 666,84 704,72 736,71 756,60~2 754,76 744,88* 776,102 799,136 808,178 804,216~2 794,200 787,172*"
             " 784,182 780,190~1.5 772,160 758,138* 757,144 752,150~1.5 742,134 729,122* 725,128 718,134~1.5 712,124 708,115* 701,126 691,135~1.5"
             " 690,126 690,120* 676,132 664,150~1.5 658,166 650,190 640,204")
CAB_IG, CAB_IG_L, CAB_IG_C = (92, 52, 24), (46, 22, 8), (160, 100, 54)
SAPATILHA = (84, 82, 96)
BATOM_IG = (226, 24, 44)
IRIS_LATA = (236, 24, 30)
WI = 3.2


@dataclass(frozen=True)
class Pano:
    """As cores dela: de gente ou de lata."""
    pelo: tuple
    pelo_l: tuple
    blusa: tuple
    blusa_l: tuple
    saia: tuple
    saia_l: tuple
    sobr: tuple
    metal: bool = False


GENTE = Pano((246, 242, 248), (160, 150, 184), (202, 116, 250), (110, 34, 164), (94, 94, 108), (44, 42, 56), CAB_IG_L)
LATA = Pano((150, 153, 168), (74, 76, 92), (134, 137, 154), (66, 68, 84), (112, 115, 131), (52, 54, 68), (54, 40, 40), True)


def _rebites(t, pts):
    for x, y in pts:
        t.mancha(elipse(x, y, 2.5), (62, 64, 78))
        t.mancha(elipse(x - .7, y - .8, 1.0), (226, 230, 240))


def _sapatilha(t, x, y, lado, pe, c, linha=3.0):
    """Sapato de boneca com alcinha. Chão em y+40."""
    with t.em(x, y, espelha=lado < 0):
        t.forma("-10,-6* 10,-6* 14,6 28,8 44,12 50,24 40,34* -14,34* -15,12", pe, linha=linha, sombra=4)
        with t.peca("-15,6* -13,16 -4,21 10,20 22,14 34,7 48,9 58,19 60,32 56,39~4 -12,39~4 -18,32 -18,18", c, linha=linha, sombra=5):
            t.mancha("38,11 47,12.6 53,19 48,17.4 42,15.4", (255, 255, 255), 0.6, macio=0.3)
            t.traco("-17,33.6 20,34.6 59,33", 2.0, escurecer(c, 0.55), afina=(0.8, 0.8))
        t.traco("-14,8 -2,9 12,4", 7.0, LINHA, afina=(1, 1))
        t.traco("-14,8 -2,9 12,4", 3.4, c, afina=(1, 1))


def _perna_ig(t, x, y, lado, cam, pelo=GENTE.pelo, sapato_=SAPATILHA):
    """Perna com a sapatilha e a alcinha por cima. Ela já vem com o sapato."""
    tubo(t, cam, 17, 15, pelo, WI)
    fx = float(cam.split()[2].split(",")[0])
    t.mancha(f"{fx - 7},576* {fx + 7},576* {fx + 8},592 {fx},596 {fx - 8},592", pelo)
    with t.em(x, y, espelha=lado < 0):
        t.traco("-13,11 -2,12.6 13,7", 6.6, LINHA, afina=(1, 1))
        t.traco("-13,11 -2,12.6 13,7", 3.0, sapato_, afina=(1, 1))
        t.forma(elipse(11, 7.4, 2.6), (240, 200, 70), linha=1.6, sombra=0)


def _braco_lata(t):
    tubo(t, "678,314 660,352 652,398", 19, 17, LATA.pelo, WI)
    for x, y, r in ((671, 328, 62), (664, 343, 64), (658.6, 359, 70), (655, 375, 76)):
        with t.em(x, y, rot=r - 90):
            t.traco("-9,0 0,2.4 9,0", 2.4, LATA.pelo_l, afina=(1, 1))
    t.forma("642,392* 660,392* 664,404 660,420 652,434~2 648,420 646,416* 640,424 634,434~2 632,418 634,404", LATA.pelo, linha=WI, sombra=4)
    t.forma(elipse(651, 398, 8.6), clarear(LATA.pelo, 0.15), linha=2.6, sombra=3)


def _iguilda_corpo(t, costas=False, p=GENTE):
    if not costas:  # cabelo de trás, em pontas
        t.forma("652,196* 640,226 632,262 628,296~2 641,284 650,266* 653,288 661,310~2 673,286 682,256 700,216*", CAB_IG, linha=WI, sombra=5)
        t.forma("716,216* 744,256 758,290 770,312~2 778,290 782,268* 790,288 803,304~2 806,268 802,232 786,196*", CAB_IG, linha=WI, sombra=5)
    # pernas
    if not p.metal:
        _sapatilha(t, 669, 582, -1, p.pelo, SAPATILHA, WI)
        _sapatilha(t, 734, 582, +1, p.pelo, SAPATILHA, WI)
        _perna_ig(t, 669, 582, -1, "678,486 672,530 669,584")
        _perna_ig(t, 734, 582, +1, "725,486 731,530 734,584")
    # braços
    for lado in (-1, 1):
        with t.em(centro=(708, 0), espelha=lado > 0):
            if p.metal:
                _braco_lata(t)
            else:
                braco_com_mao(t, "678,312 660,352 654,402", 18, 15, 652, 396, +1, p.pelo, esc=1.06, rot=5, linha=WI, dobra=p.pelo_l)
    # saia
    with t.peca("686,372* 730,372* 740,404 753,452 762,494~7 738,502 707,504 676,502 652,494~7 662,452 676,404", p.saia, linha=WI, sombra=9):
        t.traco("682,384 708,387 734,384", 2.4, p.saia_l, afina=(1, 1))
        if p.metal:
            t.traco("728,390 736,440 744,500", 2.4, p.saia_l, afina=(1, 1))
            t.traco("707,440 730,442 756,438", 2.4, p.saia_l, afina=(1, 1))
            _rebites(t, ((716, 398), (724, 420), (716, 456), (732, 458), (747, 454), (720, 486), (736, 488), (752, 484)))
        else:
            for a in ("690,392 682,440 674,498", "702,392 700,440 698,500", "716,392 720,440 726,500"):
                t.traco(a, 2.2, p.saia_l, afina=(0.2, 1), opac=0.8)
    # pescoço e blusa
    with t.peca("697,268* 719,268* 722,320* 694,320*", p.pelo, linha=WI, sombra=4):
        t.sombra_projetada(CABECA_IG, 0, 8, opac=0.8)
    gola = "692,290* 708,295 724,290*" if costas else "692,290* 700,301 708,304 717,301 724,290*"
    with t.peca(gola + " 744,297 757,310 762,322~3 742,330~3 735,318* 733,346 732,380~3 708,383 684,380~3 683,346 681,318* 674,330~3 654,322~3 659,310 672,297",
                p.blusa, linha=WI, sombra=6):
        t.sombra_projetada(CABECA_IG, 0, 14, opac=0.45)
        if p.metal:
            t.traco("733,306 726,340 727,382", 2.4, p.blusa_l, afina=(1, 1))
            t.traco("708,346 720,347 734,345", 2.4, p.blusa_l, afina=(1, 1))
            _rebites(t, ((716, 316), (726, 312), (716, 334), (716, 360), (722, 372), (748, 314)))
        else:
            dobrinhas(t, ["682,344 692,350 703,350", "733,350 724,357 713,358", "683,366 692,371 702,371"], p.blusa_l, 2.4)
            t.traco("692,295 708,300 724,295" if costas else "692,293 700,305 708,308 717,305 724,293", 1.8, p.blusa_l, afina=(0.8, 0.8))


def _boca_ig(t, r=None):
    """Bocão com batom e dentes de tubarão."""
    metal = r is not None and r.olho is not None
    boca_ = "655,229~3 672,243 704,250 744,241~3 736,262 712,274 686,270 666,254"
    t.traco(boca_, 9.0, LINHA, afina=None, fechado=True)
    t.traco(boca_, 5.6, (112, 114, 130) if metal else BATOM_IG, afina=None, fechado=True)
    with t.recorte(boca_):
        t.mancha(boca_, (80, 8, 30))
        dente = (206, 210, 224) if metal else (255, 255, 255)
        t.forma("640,216* 662,236* 668,253~.6 676,243* 684,262~.6 692,246* 700,266~.6 707,248* 716,265~.6 723,246* 731,258~.6 737,243* 756,236* 700,226*", dente, linha=2.0, sombra=0, grad=False)
        t.forma("650,262* 676,262* 681,252~.6 687,269* 694,255~.6 702,274* 710,257~.6 717,273* 725,253~.6 730,266* 760,266* 710,292*", dente, linha=2.0, sombra=0, grad=False)
    t.traco("664,239 682,246 704,248", 1.8, (200, 204, 216) if metal else (255, 150, 160), afina=(0.1, 0.1), opac=0.85)
    t.traco("648,231 652,224 660,223", 3.0, LINHA, afina=(0.4, 0.4))
    t.traco("740,236 747,236 750,243", 3.0, LINHA, afina=(0.4, 0.4))


BOCA_IG = (701, 252, 0.82, 0)


def _boca_ig_mal(t, w, r):
    """O mesmo bocão, dentro das coordenadas das outras bocas."""
    x, y, e, _ = BOCA_IG
    with t.em(-x / e, -y / e, esc=1 / e):
        _boca_ig(t, r)


def _olho_lata(t, o, r, c):
    """Olho de robô: vidro escuro e uma íris vermelha acesa."""
    x, y, rx, ry = o.pupila
    larg, alt = 48.8, 74
    x, y = x + c.olhar[0] * larg, y + c.olhar[1] * alt
    k = 0.55 + 0.45 * min(1.15, c.pupila)
    with t.peca(o.forma, (96, 98, 114), linha=3.0, sombra=0, vivo=0.12, grad=False):
        t.mancha(ler(o.forma) + ler(o.forma).mover(1, 8), (50, 50, 66), 0.85, macio=0.6, regra=1)
        if c.fecha == "tonto":
            x0, y0, x1, y1 = ler(o.forma).limites()
            t.traco(espiral((x0 + x1) / 2, (y0 + y1) / 2, 20, gira=2.0), 3.4, (255, 60, 44), afina=(0.5, 0.6))
        else:
            m = t.m_forma(elipse(x + 1, y, 17))
            t.pintar(m.desfoca(5 * t.k), (255, 40, 30), 0.9, "soma")
            with t.peca(elipse(x, y, rx * k, ry * k), IRIS_LATA, linha=2.4, sombra=0,
                        grad=("redondo", x - 1, y - 2, 0, ry * k, [(0, (255, 236, 200)), (0.28, (255, 120, 84)), (0.7, IRIS_LATA), (1, (140, 0, 12))])):
                t.traco(elipse(x, y, rx * k * .6, ry * k * .61), 1.5, (120, 0, 10), afina=None, fechado=True, opac=0.8)
            t.mancha(elipse(x - 3.4 * k, y - 6 * k, 3 * k, 3.6 * k), (255, 255, 255), 0.95)
            palpebras(t, o, c, LATA.pelo)
    t.traco(o.forma, 3.0, LINHA, afina=None, fechado=True, vivo=0.12)


ROSTO_IG = Rosto(
    olhos=(Olho(elipse(684, 177, 24.4, 37), (695, 184, 9.6, 14), 1), Olho(elipse(732, 177, 24.4, 37), (721, 184, 9.6, 14), -1)),
    boca=BOCA_IG, cabeca=CABECA_IG, marca=(832, 100, 1.25), pele=GENTE.pelo, pele_linha=GENTE.pelo_l, normal=_boca_ig, linha=3.0,
    labio=BATOM_IG, labio_preto=True, bocas=dict(malvada=_boca_ig_mal, gargalhada=menor("gargalhada", 0.80, -5)), lagrimas=((668, 224), (750, 224)), topo=66)
ROSTO_LATA = replace(ROSTO_IG, olhos=(ROSTO_IG.olhos[0], replace(ROSTO_IG.olhos[1], pupila=(721, 184, 11, 14))), pele=LATA.pelo, pele_linha=LATA.pelo_l,
                     labio=(112, 114, 130), dente=(206, 210, 224), olho=_olho_lata, normal=lambda t: _boca_ig(t, ROSTO_LATA))

SOBR_IG = ((652, 139), (668, 139), (688, 147), (704, 163), (700, 172), (684, 160), (666, 150))  # em V
SOBR_IG_MANSA = ((650, 141), (664, 128), (682, 122), (703, 125), (703, 134), (684, 132), (668, 138))


def _sobrancelhas_ig(t, c, cor):
    for lado, cc in ((-1, c), (1, replace(c, **c.outro) if c.outro else c)):
        dentro, fora, _ = cc.sobr
        mansa = dentro > 0
        pts = []
        for k, (x, y) in enumerate(SOBR_IG_MANSA if mansa else SOBR_IG):
            u = (x - 650) / 54
            sobe = (dentro * u + fora * (1 - u)) * (34 if mansa else 14)
            pts.append(f"{x},{y - sobe:.2f}" + {0: "~2", 3: "~1.5", 4: "~1.5"}.get(k, ""))
        with t.em(centro=(708, 0), espelha=lado > 0):
            t.forma(" ".join(pts), cor, linha=2.0, sombra=0)


NUCA_IG = ("630,212 625,166 636,116 666,84 704,72 736,71 756,60~2 754,76 744,88* 776,102 799,136 808,178 808,232 806,268 803,306~2 790,290 782,270* 780,292 770,316~2 754,302 742,284*"
           " 738,306 726,326~2 712,308 704,288* 698,308 686,324~2 672,306 666,286* 662,300 652,314~2 642,298 638,280* 634,290 626,300~2 624,262")


def _iguilda_cabeca(t, cara="normal", costas=False, p=GENTE, r=ROSTO_IG):
    c = cara_de(r, cara)
    if costas:
        with t.peca(NUCA_IG, CAB_IG, linha=WI, sombra=13):
            _fios(t, ("660,110 648,180 646,260", "690,92 682,180 684,280", "720,90 722,190 722,284", "752,104 762,190 760,276", "780,130 792,200 790,266"), CAB_IG_L, 2.6, (0.2, 0.2))
            t.traco("644,136 658,108 684,90", 4.2, CAB_IG_C, afina=(0.1, 0.1), opac=0.9)
            t.traco("762,108 780,124 790,146", 3.4, CAB_IG_C, afina=(0.1, 0.1), opac=0.8)
        return
    with t.peca(CABECA_IG, p.pelo, linha=3.4, sombra=11):
        t.sombra_projetada(CABELO_IG, 2, 7, opac=0.6)
        for a in ("641,216 648,220 655,218", "791,219 784,223 777,221"):
            t.traco(a, 2.2, p.pelo_l, afina=(0.2, 0.2))
        if p.metal:
            t.traco("712,238 744,232 784,232", 2.4, p.pelo_l, afina=(1, 1))
            t.traco("760,128 766,140 780,146", 2.4, p.pelo_l, afina=(1, 1))
            t.traco("764,234 760,252 766,268", 2.4, p.pelo_l, afina=(1, 1))
            _rebites(t, ((772, 134), (788, 206), (772, 244), (752, 270), (728, 276), (776, 218)))
        simbolos(t, r, cara, atras=True)
    rosto(t, r, cara, soltos=False, sombra=False, com_boca=False)
    # focinho e nariz
    with t.peca(elipse(708, 219, 27, 13), (44, 38, 50), linha=2.6, sombra=0):
        t.mancha(elipse(704, 213, 17, 5), (255, 255, 255), 0.92)
        t.mancha(elipse(726, 223, 3, 2), (255, 255, 255), 0.5)
    boca(t, r, c)
    # cílios
    for a in ("664,199 657,205 648,206", "668,206 662,214 654,219", "675,211 671,218 666,223"):
        t.traco(a, 3.6, LINHA, afina=(1, 0.1))
        with t.em(centro=(708, 0), espelha=True):
            t.traco(a, 3.6, LINHA, afina=(1, 0.1))
    # cabelo da frente e sobrancelhas em V
    with t.peca(CABELO_IG, CAB_IG, linha=WI, sombra=6):
        _fios(t, ("642,190 644,160 654,134", "664,142 670,120 684,104", "692,128 698,110 712,98", "730,118 724,104 714,94", "754,142 750,122 740,106", "790,190 786,150 772,120"), CAB_IG_L, 2.4, (0.6, 0.1))
        t.traco("644,136 658,108 684,90", 4.2, CAB_IG_C, afina=(0.1, 0.1), opac=0.9)
        t.traco("762,108 780,124 790,146", 3.4, CAB_IG_C, afina=(0.1, 0.1), opac=0.8)
    _sobrancelhas_ig(t, c, p.sobr)
    if c.sobr[0] <= 0:
        t.traco("704,140 703,148 705,155", 2.4, p.pelo_l, afina=(0.2, 0.9))
        t.traco("712,140 713,148 711,155", 2.4, p.pelo_l, afina=(0.2, 0.9))


def iguilda_cabeca(t, cara="normal", costas=False):
    _iguilda_cabeca(t, cara, costas)
    if not costas:
        simbolos(t, ROSTO_IG, cara)


def _pe_de_garra(t):
    """Perna de lata com pé de garra, na posição da perna direita da folha."""
    with t.em(732, 0):
        for p, tom in (("-8,596* -30,602 -50,616 -58,628~1.5 -30,625 -6,622*", 0.0), ("8,596* 32,600 54,612 66,628~1.5 34,625 6,622*", 0.0),
                       ("-10,592* -20,604 -22,618 -16,630~1.5 -2,622 4,606*", 0.06), ("10,592* 22,604 26,618 22,630~1.5 6,622 -2,606*", 0.06)):
            t.forma(p, clarear(ACO, tom), linha=3.0, sombra=4)
    tubo(t, "724,486 729,540 732,590", 19, 17, ACO, 3.2)
    t.forma(elipse(728.6, 540, 13.4, 12), clarear(ACO, 0.12), linha=3.0, sombra=4)
    t.mancha(elipse(728.6, 540, 5), ACO_L)
    for y in (512, 522, 562, 572):
        t.traco(f"{718 + (y - 500) * .06},{y} {727 + (y - 500) * .06},{y + 2.4} {737 + (y - 500) * .06},{y}", 2.4, ACO_L, afina=(1, 1))
    t.forma(elipse(732, 597, 15, 11), clarear(ACO, 0.08), linha=3.2, sombra=5)


def _iguilda_lado(t, p=GENTE):
    """De perfil, olhando para a direita."""
    # cabelo de trás
    pernas_x = 704
    if p.metal:
        with t.em(pernas_x - 732 + 14, -4):
            _sapatilha(t, 734, 582, +1, escurecer(GENTE.pelo, 0.18), escurecer(SAPATILHA, 0.2), WI)
            _perna_ig(t, 734, 582, +1, "725,486 731,530 734,584", escurecer(GENTE.pelo, 0.18), escurecer(SAPATILHA, 0.2))
        with t.em(pernas_x - 732, 0):
            _pe_de_garra(t)
    else:
        with t.em(pernas_x - 732 + 13, -4):
            _sapatilha(t, 734, 582, +1, escurecer(p.pelo, 0.18), escurecer(SAPATILHA, 0.2), WI)
            _perna_ig(t, 734, 582, +1, "728,486 731,530 734,584", escurecer(p.pelo, 0.18), escurecer(SAPATILHA, 0.2))
        with t.em(pernas_x - 732, 0):
            _sapatilha(t, 734, 582, +1, p.pelo, SAPATILHA, WI)
            _perna_ig(t, 734, 582, +1, "730,486 732,530 734,584")
    # saia
    with t.peca("688,372* 730,372* 739,404 750,452 757,494~7 734,501 708,503 684,500 664,494~7 670,452 679,404", p.saia, linha=WI, sombra=9):
        t.traco("684,384 708,387 734,384", 2.4, p.saia_l, afina=(1, 1))
        if p.metal:
            t.traco("706,390 706,440 704,502", 2.4, p.saia_l, afina=(1, 1))
            t.traco("668,440 706,443 750,438", 2.4, p.saia_l, afina=(1, 1))
            _rebites(t, ((692, 400), (718, 400), (686, 426), (724, 426), (680, 458), (732, 456), (676, 486), (740, 484), (694, 488), (716, 488)))
        else:
            for a in ("696,392 688,440 680,498", "712,392 712,440 711,500", "726,392 734,440 741,498"):
                t.traco(a, 2.2, p.saia_l, afina=(0.2, 1), opac=0.8)
    # pescoço e blusa
    with t.peca("696,268* 722,268* 724,320* 694,320*", p.pelo, linha=WI, sombra=4):
        t.sombra_projetada(PERFIL_IG, 0, 8, opac=0.8)
    with t.peca("694,290* 708,296 722,298 726,293* 736,304 742,326 737,350 734,380~3 708,383 686,380~3 684,346 680,320 684,302", p.blusa, linha=WI, sombra=6):
        t.sombra_projetada(PERFIL_IG, 0, 14, opac=0.45)
        if p.metal:
            t.traco("684,346 710,348 738,344", 2.4, p.blusa_l, afina=(1, 1))
            _rebites(t, ((728, 312), (732, 332), (728, 360), (692, 360), (692, 372), (726, 372)))
        else:
            dobrinhas(t, ["737,348 728,354 718,354", "685,364 694,370 704,370"], p.blusa_l, 2.4)
    # braço e manga
    if p.metal:
        with t.em(704, 312, rot=-20):
            with t.em(-678, -314):
                _braco_lata(t)
        with t.peca(elipse(706, 314, 17, 16), clarear(p.blusa, 0.08), linha=WI, sombra=4):
            _rebites(t, ((698, 308), (714, 308), (706, 324)))
    else:
        braco_com_mao(t, "706,314 703,356 708,404", 18, 15, 708, 398, +1, p.pelo, esc=1.06, rot=-3, linha=WI, dobra=p.pelo_l)
        with t.peca("694,300 708,296 720,304 724,324 722,333~3 692,334~3 689,318", p.blusa, linha=WI, sombra=4):
            t.sombra_projetada(PERFIL_IG, 0, 10, opac=0.45)
    # --- cabeça
    with t.peca(PERFIL_IG, p.pelo, linha=3.4, sombra=11):
        t.sombra_projetada(CABELO_IG_LADO, 3, 7, opac=0.6)
        if p.metal:
            t.traco("726,238 748,232 772,234", 2.4, p.pelo_l, afina=(1, 1))
            t.traco("742,256 746,268 744,282", 2.4, p.pelo_l, afina=(1, 1))
            _rebites(t, ((738, 246), (752, 276), (774, 270), (736, 224)))
        olho_ = Olho(elipse(765, 178, 17.5, 36), (772, 185, 8.6 if p.metal else 7.6, 14), 1)
        r = ROSTO_LATA if p.metal else ROSTO_IG
        (r.olho or olho)(t, olho_, r, CARAS["normal"])
        # boca de tubarão, de lado
        boca_ = "734,227~3 750,241 778,246 812,236* 806,256 790,270 768,272 748,256"
        t.traco(boca_, 9.0, LINHA, afina=None, fechado=True)
        t.traco(boca_, 5.6, (112, 114, 130) if p.metal else BATOM_IG, afina=None, fechado=True)
        with t.recorte(boca_):
            t.mancha(boca_, (80, 8, 30))
            dente = (206, 210, 224) if p.metal else (255, 255, 255)
            t.forma("724,214* 742,234* 748,250~.6 756,240* 764,260~.6 772,243* 780,262~.6 788,243* 796,258~.6 803,240* 824,230*", dente, linha=2.0, sombra=0, grad=False)
            t.forma("728,262* 752,262* 758,252~.6 764,269* 772,254~.6 780,273* 788,254~.6 794,266* 822,262* 780,292*", dente, linha=2.0, sombra=0, grad=False)
    t.traco("727,229 731,222 739,221", 3.0, LINHA, afina=(0.4, 0.4))
    t.traco(PERFIL_IG, 3.4, LINHA, afina=None, fechado=True)
    with t.peca(elipse(803, 210, 19, 12.4, 8), (44, 38, 50), linha=2.6, sombra=0):
        t.mancha(elipse(801, 204.6, 11, 4.4, 8), (255, 255, 255), 0.92)
        t.mancha(elipse(814, 215, 2.6, 1.8), (255, 255, 255), 0.5)
    for a in ("753,203 746,209 737,210", "756,210 750,218 742,223", "762,214 758,221 753,226"):
        t.traco(a, 3.6, LINHA, afina=(1, 0.1))
    with t.peca(CABELO_IG_LADO, CAB_IG, linha=WI, sombra=6):
        _fios(t, ("782,122 768,104 748,94", "760,126 746,106 726,96", "734,132 722,112 706,102", "700,120 688,180 700,250", "672,130 662,200 672,270", "648,170 646,230 652,280"), CAB_IG_L, 2.4, (0.4, 0.1))
        t.traco("656,136 670,108 696,90", 4.2, CAB_IG_C, afina=(0.1, 0.1), opac=0.9)
    t.forma("790,158~1.5 784,168~1.5 770,156 754,146 740,142~2 752,134 772,140", p.sobr, linha=2.0, sombra=0)


PERFIL_IG = ("712,90 748,94 776,112 790,140 794,168 793,192* 810,200 820,212 818,226 806,236* 804,252 792,270 766,283 728,285 694,277 670,256 657,226 652,186 658,140 680,106")
CABELO_IG_LADO = ("795,150~1.5 792,132 782,118* 780,132 774,146~1.5 768,132 760,120* 752,136 742,150~1.5 738,138 735,126* 728,152 725,184 728,216 734,246~2 720,234 713,218*"
                  " 713,254 722,296~2 704,280 696,258* 692,288 694,316~2 676,294 669,268* 662,286 650,306~2 641,262 637,216 639,160 651,112 677,84 713,71 744,70 766,59~2 764,75 755,87* 778,98 792,118")


iguilda = boneco(_iguilda_corpo, iguilda_cabeca, _iguilda_lado, 708)


# ============================================================= DONA IGUILDA ROBÔ
ACO, ACO_L = (138, 141, 158), (62, 64, 80)
# por onde passa a emenda: de um lado gente, do outro lata
CORTE = "709,40* 712,96* 707,130* 710,170* 706,200* 711,240* 707,280* 712,312* 706,344* 711,380* 706,420* 712,460* 708,506*"
LADO_GENTE = f"560,40* {CORTE} 708,512* 709.6,512* 709.6,700* 560,700*"
LADO_LATA = f"{CORTE} 900,506* 900,40*"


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


BRACOS_IG = (("700,330 640,296 560,284 490,300 432,336", 414, 350, 146), ("700,352 640,374 570,398 500,440 456,480", 438, 498, 132),
             ("716,330 776,296 856,278 930,288 990,320", 1008, 332, 28), ("716,352 780,366 850,396 924,430 984,472", 1002, 486, 40))


def balanca(cam, fase, forca):
    """Faz um braço mecânico ondular: a raiz fica parada e a ponta é o que mais mexe."""
    pts = [tuple(map(float, p.split(","))) for p in cam.split()]
    n = len(pts) - 1
    return [(x + forca * 0.5 * (i / n) ** 1.6 * math.cos(fase - i * 0.55), y + forca * (i / n) ** 1.4 * math.sin(fase - i * 0.55)) for i, (x, y) in enumerate(pts)]


def _bracos_mecanicos(t):
    """Os quatro braços que saem das costas dela."""
    fase, forca = (t.pose or {}).get("onda", (0, 0))
    garras = []
    for i, (cam, x, y, rot) in enumerate(BRACOS_IG):
        if forca:
            p = balanca(cam, fase + i * 1.7, forca)
            (xa, ya), (xd, yd) = (tuple(map(float, q.split(","))) for q in cam.split()[-2:])
            (xb, yb), (xc, yc) = p[-2:]
            gira = math.degrees(math.atan2(yc - yb, xc - xb) - math.atan2(yd - ya, xd - xa))
            c, s = math.cos(math.radians(gira)), math.sin(math.radians(gira))
            dx, dy = x - xd, y - yd
            garras.append((xc + dx * c - dy * s, yc + dx * s + dy * c, rot + gira))
            cam = " ".join(f"{a:.2f},{b:.2f}" for a, b in p)
        else:
            garras.append((x, y, rot))
        _tentaculo(t, cam, 33, 22)
    for x, y, rot in garras:
        _garra(t, x, y, rot)


def _placa_costas(t):
    """A placa de aço onde os braços ficam presos."""
    with t.peca("672,310~12 744,310~12 750,341 744,374~12 672,374~12 666,341", clarear(ACO, 0.06), linha=3.4, sombra=8):
        _rebites(t, ((679, 318), (737, 318), (679, 366), (737, 366)))
        t.traco("686,317 706,314 726,316", 2.6, (232, 236, 246), afina=(0.2, 0.2), opac=0.8)
    with t.peca(elipse(708, 341, 14), (240, 30, 34), linha=3.0, sombra=0,
                grad=("redondo", 705, 338, 0, 16, [(0, (255, 220, 190)), (0.35, (255, 90, 70)), (1, (150, 0, 14))])):
        t.mancha(elipse(703.4, 335.6, 3.6, 2.8), (255, 255, 255), 0.95)


def _robo_corpo(t, costas=False):
    if not costas:
        _bracos_mecanicos(t)
    _pe_de_garra(t)  # fica atrás da saia
    for lado, p in ((LADO_GENTE, GENTE), (LADO_LATA, LATA)):
        with t.recorte(lado):
            _iguilda_corpo(t, costas, p)
    with t.recorte("686,290* 730,290* 732,380* 762,494* 652,494* 684,380*"):
        t.traco(CORTE, 3.0, LINHA, afina=(1, 1))
    if costas:
        _bracos_mecanicos(t)
        _placa_costas(t)


def iguilda_robo_cabeca(t, cara="normal", costas=False):
    if costas:
        return _iguilda_cabeca(t, cara, True)
    for lado, p, r in ((LADO_GENTE, GENTE, ROSTO_IG), (LADO_LATA, LATA, ROSTO_LATA)):
        with t.recorte(lado):
            _iguilda_cabeca(t, cara, False, p, r)
    with t.recorte(t.m_forma(CABECA_IG).menos(t.m_forma(CABELO_IG))):
        with t.recorte("560,132* 900,132* 900,206* 560,206* | 560,232* 900,232* 900,520* 560,520*"):
            t.traco(CORTE, 3.0, LINHA, afina=(1, 1))
    simbolos(t, ROSTO_IG, cara)


def _robo_lado(t):
    """De perfil, do lado de lata: por isso ela olha para a esquerda."""
    with t.em(centro=(708, 0), espelha=True):
        _tentaculo(t, "700,336 656,306 620,262 606,214 622,168", 33, 22)
        _garra(t, 632, 150, -60)
        _tentaculo(t, "700,346 652,384 612,430 590,480 594,520", 33, 22)
        _garra(t, 598, 538, 74)
        _tentaculo(t, "700,334 636,322 562,290 514,236 508,184", 33, 22)
        _garra(t, 507, 163, -92)
        _tentaculo(t, "700,350 630,366 556,392 504,432 484,478", 33, 22)
        _garra(t, 474, 498, 116)
        t.forma("668,308~8 694,306~8 696,376~8 668,374~8 662,341", clarear(ACO, 0.06), linha=3.4, sombra=6)
        _iguilda_lado(t, LATA)


iguilda_robo = boneco(_robo_corpo, iguilda_robo_cabeca, _robo_lado, 708)
