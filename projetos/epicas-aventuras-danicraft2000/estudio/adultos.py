"""Os pais do DANICRAFT2000 e o Chalão, dono do hotel."""
from dataclasses import replace

from .caras import CARAS, Olho, Rosto, boca, rosto, simbolos
from .comum import *  # noqa: F401,F403


CABELO_PAI = ("228,46~12 532,46~12 533.6,131~3 508,128 478,126 452,127* 456,133 464,140~1.5 436,134 402,127 356,122* 361,129 369,136~1.5"
              " 338,130 306,132 274,142* 275,149 279,157~1.5 260,153 243,154 226.6,162~3")
CABELO_MAE = ("774,38~12 1077,38~12 1084,120~2 1050,113 1020,120~2 1008,112 996,102* 976,110 953,122~2 948,113 941,106* 922,114 896,122~2"
              " 890,112 884,101* 864,112 834,123~2 829,112 822,100* 800,116 774,142~2")


# =========================================================================== PAI
LIMA, LIMA_L, TOM_LIMA, SOMBRA_LIMA = (206, 240, 24), (110, 142, 0), (200, 190, 150), (178, 168, 120)
MUSGO, MUSGO_L = (46, 122, 80), (16, 62, 40)
CASTANHO_L = (62, 30, 12)
SAPATO = (84, 82, 94)
VERDE_PAI = (32, 214, 100)
W = 4.0  # espessura da linha dos pais
TOM_CABELO = (214, 140, 120)  # sombra do cabelo na pele


def _fios(t, lista, w=2.6, afina=(0.1, 0.5)):
    for a in lista:
        t.traco(a, w, CASTANHO_L, afina=afina)


def _pai_corpo(t, costas=False):
    with junta(t, "pernas"):
        sapato(t, 336, 676, -1, SAPATO, esc=1.0, linha=W)
        sapato(t, 402, 676, +1, SAPATO, esc=1.0, linha=W)
        with t.peca("308,540* 434,540* 434,600 432,680~4 375,682~4 370,590* 364,682~4 308,680~4 308,600", MUSGO, linha=W, sombra=9):
            t.traco("369.6,556 370,572 370,590", 2.8, MUSGO_L, afina=(1, 1))
            dobrinhas(t, ["308,612 320,620 336,620", "434,608 421,617 405,617", "365,644 353,650 339,648", "374,648 387,654 402,651",
                          "370,590 357,582 343,580.6", "370,590 383,582 397,580.6"], MUSGO_L, 3.0)
            t.traco("308,669 336,672 364,670.6", 2.2, MUSGO_L, afina=(1, 1))
            t.traco("374,670.6 404,672 432,669", 2.2, MUSGO_L, afina=(1, 1))
            t.sombra_projetada("290,530* 450,530* 450,556* 370,562 290,556*", 0, 6)
    with t.peca("304,340* 446,340* 440,440 438,553~6 371,558 303,553~6 306,440", LIMA, linha=W, sombra=11, tom=TOM_LIMA):
        t.traco("303,539 371,544 438,539", 2.6, LIMA_L, afina=(1, 1))
        for x in range(311, 438, 9):
            t.traco(f"{x},543 {x},553", 2.0, LIMA_L, afina=(0.6, 0.6), opac=0.8)
        dobrinhas(t, ["304,490 319,499 338,500", "439,480 424,490 403,492", "439,516 427,522 411,522"], LIMA_L, 3.0)
        t.sombra_projetada("220,330* 545,330* 545,358* 380,366 220,358*", 0, 12, opac=0.55, tom=SOMBRA_LIMA)
        # gola redonda
        t.traco("330,346 350,362 374,367 398,362 418,346", 9.5, LINHA, afina=(1, 1))
        t.traco("330,346 350,362 374,367 398,362 418,346", 4.4, clarear(LIMA, 0.15), afina=(1, 1))
    with junta(t, "braco_e"):
        mao_bloco(t, 283, 514, +1, rot=4, esc=1.36, linha=3.0)
    with junta(t, "braco_d"):
        mao_bloco(t, 461, 511, -1, rot=-4, esc=1.36, linha=3.0)
    for lado in (-1, 1):
        with junta(t, BRACO[lado]), t.em(0, -3 if lado > 0 else 0, centro=(371.6, 0), espelha=lado > 0):
            with t.peca("312,348* 290,346 277,366 268,420 260.6,498~4 260,512~5 305,520~5 308,490 313,440 316,390", LIMA, linha=W, sombra=8, tom=TOM_LIMA):
                t.traco("260.6,496 283,502.6 308,502", 2.6, LIMA_L, afina=(1, 1))
                for x in range(268, 309, 7):
                    t.traco(f"{x},503 {x - 1},517", 2.0, LIMA_L, afina=(0.6, 0.6), opac=0.8)
                dobrinhas(t, ["314,424 301,434 285,434", "313,438 303,448 290,451"], LIMA_L, 3.0)
                t.sombra_projetada("240,330* 340,330* 340,358* 240,358*", 0, 8, opac=0.55, tom=SOMBRA_LIMA)


def _pai_sorriso(t):
    t.traco("318,296 324,316 344,329 368,332 392,324 410,311", 4.6, LINHA, afina=(0.5, 0.35))
    t.traco("310,299 318,292.6 327,293", 3.2, LINHA, afina=(0.4, 0.4))


ROSTO_PAI = Rosto(
    olhos=(Olho(ret(257, 149, 369, 235, 8), (348, 194, 18.6, 20), 1, linha=4.0), Olho(ret(386, 144, 500, 230, 8), (406, 188, 18.6, 20), -1, linha=4.0)),
    boca=(366, 307, 0.86, -3), cabeca="229,55~14 531,55~14 531,353~16 231,353~16", marca=(588, 112, 1.75), iris=VERDE_PAI, pupila_linha=3.2,
    normal=_pai_sorriso, linha=3.8)


def pai_cabeca(t, cara="normal", costas=False):
    with t.peca(ROSTO_PAI.cabeca, PELE, linha=4.4, sombra=15):
        if not costas:
            bochecha(t, 292, 276, 22, 13)
            bochecha(t, 470, 274, 22, 13)
            t.traco("350,340 372,346 396,341", 2.4, PELE_LINHA, afina=(0.2, 0.2))
            t.sombra_projetada(CABELO_PAI, 0, 9, opac=0.75, tom=TOM_CABELO)
            simbolos(t, ROSTO_PAI, cara, atras=True)
    if costas:
        with t.peca("228,46~12 532,46~12 533,286~3 520,304~1.5 504,284* 482,312~1.5 460,286* 436,314~1.5 412,287* 388,315~1.5 364,287* 340,313~1.5 316,286*"
                    " 292,310~1.5 272,284* 250,303~1.5 228,282~3", CABELO_CASTANHO, linha=4.0, sombra=15):
            _fios(t, ("262,90 268,170 260,250", "306,76 312,160 306,262", "350,72 352,180 348,262", "394,72 394,150 398,256", "438,76 434,170 440,258",
                      "482,82 480,170 486,250", "512,110 511,180 514,240", "330,190 332,230 328,282", "416,200 416,240 420,280"), 3.0, (0.2, 0.2))
        t.traco("252,66 320,59 400,58", 6.0, (176, 108, 56), afina=(0.1, 0.1), opac=0.9)
        return
    with t.peca(CABELO_PAI, CABELO_CASTANHO, linha=4.0, sombra=9):
        _fios(t, ("250,82 252,108 246,136", "282,74 288,100 284,126", "318,70 326,92 324,114", "356,70 366,92 368,110", "396,70 408,92 412,112",
                  "438,72 448,94 452,118", "476,76 486,96 490,116", "508,82 514,102 516,120"))
        t.traco("252,66 320,59 400,58", 6.0, (176, 108, 56), afina=(0.1, 0.1), opac=0.9)
    rosto(t, ROSTO_PAI, cara, sombra=False)
    # nariz
    t.traco("336,256 349,247 364,247 378,251 396,246 417,237", 4.4, LINHA, afina=(0.5, 0.3))
    t.mancha("352,256 368,259 386,257 398,251 384,263 366,265", (236, 150, 120), 0.7, macio=1.2)


def _pai_lado(t):
    """De perfil, olhando para a direita."""
    with t.em(14, -4):
        sapato(t, 358, 676, +1, escurecer(SAPATO, 0.22), linha=W)
    sapato(t, 358, 676, +1, SAPATO, linha=W)
    with t.peca("330,540* 412,540* 413,606 409,680~4 334,682~4 329,606", MUSGO, linha=W, sombra=9):
        dobrinhas(t, ["329,612 341,620 356,620", "413,604 400,612 385,612", "410,646 398,652 384,651"], MUSGO_L, 3.0)
        t.traco("371,558 373,612 371,668", 2.0, MUSGO_L, afina=(0.3, 1), opac=0.7)
        t.traco("333,669 371,672 410,668.6", 2.2, MUSGO_L, afina=(1, 1))
        t.sombra_projetada("290,530* 450,530* 450,556* 370,562 290,556*", 0, 6)
    with t.peca("328,340* 414,340* 424,400 427,470 420,553~6 371,558 321,553~6 314,470 318,400", LIMA, linha=W, sombra=11, tom=TOM_LIMA):
        t.traco("321,539 371,544 421,539", 2.6, LIMA_L, afina=(1, 1))
        for x in range(328, 420, 9):
            t.traco(f"{x},543 {x},553", 2.0, LIMA_L, afina=(0.6, 0.6), opac=0.8)
        dobrinhas(t, ["426,492 413,501 397,502", "316,512 328,520 341,520"], LIMA_L, 3.0)
        t.sombra_projetada("220,330* 545,330* 545,358* 380,366 220,358*", 0, 12, opac=0.55, tom=SOMBRA_LIMA)
        t.sombra_projetada("344,356* 397,356* 401,430 396,520* 346,520* 341,430", 7, 4, opac=0.45, tom=SOMBRA_LIMA)
    mao_bloco(t, 369, 513, +1, esc=1.36, linha=3.0)
    with t.peca("370,347 386,352 396,372 400,424 396,500~4 395,514~5 347,514~5 346,500~4 342,424 346,372 355,352", LIMA, linha=W, sombra=8, tom=TOM_LIMA):
        t.traco("346,499 371,504 396,499", 2.6, LIMA_L, afina=(1, 1))
        for x in range(354, 394, 7):
            t.traco(f"{x},503 {x},513", 2.0, LIMA_L, afina=(0.6, 0.6), opac=0.8)
        dobrinhas(t, ["342,424 355,434 371,434", "343,438 353,447 366,449"], LIMA_L, 3.0)
        t.sombra_projetada("240,330* 460,330* 460,358* 240,358*", 0, 8, opac=0.55, tom=SOMBRA_LIMA)

    cabelo = ("228,46~12 532,46~12 534,124~3 516,126 498,121* 500,130 507,141~1.5 482,135 456,133 430,128* 434,136 442,148~1.5 418,143 400,142* 398,180 393,212~2 382,202"
              " 372,188* 368,236 356,282~1.5 344,270 334,254* 322,282 306,304~1.5 296,288 288,272* 274,290 258,304~1.5 250,290 244,274* 236,284 228,290~2")
    with t.peca("229,55~14 531,55~14 531,232* 543,239 550,250 545,260 531,264* 531,353~16 231,353~16", PELE, linha=4.4, sombra=15):
        bochecha(t, 446, 278, 22, 13)
        t.sombra_projetada(cabelo, 0, 9, opac=0.75, tom=TOM_CABELO)
    with t.peca(cabelo, CABELO_CASTANHO, linha=4.0, sombra=9):
        _fios(t, ("262,90 268,170 258,256", "300,80 308,170 300,252", "338,76 346,160 338,236", "372,72 378,120 376,170", "410,72 420,96 420,122",
                  "450,72 460,96 462,120", "492,74 502,96 504,112"), 2.8, (0.2, 0.3))
        t.traco("252,66 320,59 400,58", 6.0, (176, 108, 56), afina=(0.1, 0.1), opac=0.9)
    olho_quadrado(t, 444, 146, 527, 232, linha=4.0, raio=8, tam_sombra=10)
    pupila(t, 500, 191, 16.4, 20, VERDE_PAI, linha=3.2)
    t.traco("531,264 520,262 512,256", 3.4, LINHA, afina=(1, 0.1))
    t.traco("529,318 508,326 486,318 474,300", 4.6, LINHA, afina=(0.9, 0.5))
    t.traco("466,302.6 473,296 482,296", 3.2, LINHA, afina=(0.4, 0.4))


pai = boneco(_pai_corpo, pai_cabeca, _pai_lado, 371.6)


# =========================================================================== MÃE
ROSA, ROSA_L = (250, 32, 166), (156, 0, 96)
LILAS, LILAS_L = (204, 156, 252), (122, 74, 184)
CAB_MAE, CAB_MAE_B = (116, 62, 26), (182, 112, 58)
BATOM = (150, 16, 60)
ROXO_MAE = (214, 30, 250)


def _mae_cabelo(t):
    """Cabelo comprido, atrás de tudo."""
    for p in ("780,300* 770,340 772,390 781,436 787,455~3 800,440 815,404* 818,424 822,440~2 832,404 836,330*",
              "1016,300* 1018,360 1028,398 1041,416~2 1052,404 1059,388* 1064,400 1068,409~2 1082,384 1090,330 1090,300*"):
        t.forma(p, escurecer(CAB_MAE, 0.16), linha=W, sombra=8)
    with t.peca("786,44 770,60 756,120 740,200 721,292~3 748,284 772,258* 762,300 747,369~3 772,364 800,336* 830,300 830,60", CAB_MAE, linha=W, sombra=9):
        _fios(t, ("772,92 762,160 748,226", "768,196 756,246 738,276", "782,268 772,312 760,350"), 3.0, (0.1, 0.4))
        t.traco("770,86 758,138 750,180", 6.0, CAB_MAE_B, afina=(0.1, 0.1), opac=0.8)
    with t.peca("1062,42 1082,62 1104,122 1122,172* 1140,158 1169,134~3 1160,176 1144,226 1124,268 1100,272 1088,256* 1102,312 1113,378~3 1092,370 1064,338* 1030,300 1030,60",
                CAB_MAE, linha=W, sombra=9):
        _fios(t, ("1086,88 1102,140 1112,190", "1152,162 1138,204 1120,244", "1084,226 1094,250 1104,262", "1080,272 1092,316 1102,352"), 3.0, (0.1, 0.4))


def _sapatilha(t, x, lado, c=SAPATO, pele=PELE):
    with t.em(x, 684, espelha=lado < 0):
        with t.peca("-24,-12* 24,-12* 30,2 44,-6 60,-8 76,2 82,14 80,31~4 30,33 -26,31~4 -29,8", pele, linha=W, sombra=6):
            t.traco("50,-2 56,1 60,7", 2.4, PELE_LINHA, afina=(0.2, 0.2), opac=0.6)
        with t.peca("-29,2* -26,8 -12,15 8,17 28,14 40,6 52,-8 66,-8 78,1 83,14 80,31~5 30,33 -26,31~5 -30,16", c, linha=W, sombra=6):
            t.mancha("58,-4 68,-3 75,4 70,3 62,0", (255, 255, 255), 0.55, macio=0.4)
            t.traco("-28,25 24,27 81,24.6", 2.4, (44, 40, 54), afina=(0.8, 0.8))


def _mae_corpo(t, costas=False):
    if not costas:
        with junta(t, "cabeca"):
            _mae_cabelo(t)
    # --- pernas e sapatilhas
    with junta(t, "pernas"):
        for x, lado in ((911, -1), (967, 1)):
            _sapatilha(t, x, lado)
        with t.peca("882,520* 996,520* 994,600 996,684~4 944,688~4 937,590* 933,688~4 884,686~4 886,600", LILAS, linha=W, sombra=9):
            t.traco("936,540 936.6,566 937,590", 2.8, LILAS_L, afina=(1, 1))
            dobrinhas(t, ["885,614 897,622 911,622", "994,610 982,619 968,619", "934,650 923,656 911,654", "943,652 955,658 969,655",
                          "937,590 925,582 911,580.6", "937,590 949,582 964,580.6"], LILAS_L, 3.0)
            t.traco("884,675 909,678 933,676.6", 2.2, LILAS_L, afina=(1, 1))
            t.traco("943,676.6 970,677.6 996,674", 2.2, LILAS_L, afina=(1, 1))
            t.sombra_projetada("860,510* 1010,510* 1010,540* 938,546 860,540*", 0, 6)
    # --- blusa
    with t.peca("862,330* 988,330* 982,430 992,532~6 937,540 879,538~6 873,430", ROSA, linha=W, sombra=11):
        t.traco("878,526 937,528 991,521", 2.6, ROSA_L, afina=(1, 1))
        dobrinhas(t, ["873,470 888,479 906,480", "985,462 970,472 950,474", "988,498 976,505 960,506"], ROSA_L, 3.0)
        t.sombra_projetada("760,320* 1090,320* 1090,344* 930,352 760,344*", 0, 12, opac=0.55)
        t.traco("890,334 906,350 930,356 954,350 970,334", 9.0, LINHA, afina=(1, 1))
        t.traco("890,334 906,350 930,356 954,350 970,334", 4.0, clarear(ROSA, 0.25), afina=(1, 1))
    with junta(t, "braco_e"):
        mao_bloco(t, 850, 498, +1, rot=4, esc=1.24, linha=3.0)
    with junta(t, "braco_d"):
        mao_bloco(t, 1012, 492, -1, rot=-4, esc=1.24, linha=3.0)
    for lado in (-1, 1):
        with junta(t, BRACO[lado]), t.em(0, -5 if lado > 0 else 0, centro=(931, 0), espelha=lado > 0):
            with t.peca("872,336* 850,336 840,356 834,410 829.6,482~4 829,496~5 872,502~5 874,470 877,424 878,376", ROSA, linha=W, sombra=8):
                t.traco("830,483 850,488 874,487.4", 2.6, ROSA_L, afina=(1, 1))
                dobrinhas(t, ["877,410 865,420 850,420", "876,424 867,433 856,436"], ROSA_L, 3.0)
                t.sombra_projetada("810,320* 900,320* 900,344* 810,344*", 0, 8, opac=0.55)
    if costas:
        with junta(t, "cabeca"):
            _mae_cabelo(t)


def _mae_sorriso(t):
    t.traco("868,291 880,309 902,322 926,321 948,309", 4.6, BATOM, afina=(0.5, 0.4))
    t.traco("861,295 868,288 876,287", 3.2, BATOM, afina=(0.4, 0.4))


ROSTO_MAE = Rosto(
    olhos=(Olho(ret(787, 159, 929, 266, 8), (904, 213, 17.6, 22), 1, "884,146 866,134 846,137 828,149", sobr_w=6.6, sobr_afina=(0.3, 0.3), linha=4.0, sobe=0.4),
           Olho(ret(932, 156, 1068, 262, 8), (954, 211, 17.6, 22), -1, "942,147 958,131 978,128 996,142", sobr_w=6.6, sobr_afina=(0.3, 0.3), linha=4.0, sobe=0.4)),
    boca=(910, 304, 0.72, 0), cabeca="775,44~14 1076,44~14 1076,340~16 778,342~16", marca=(1128, 82, 1.9), iris=ROXO_MAE, pupila_linha=3.2,
    cor_sobr=CASTANHO_L, labio=BATOM, lagrimas=((854, 294), (1003, 290)), normal=_mae_sorriso, linha=3.8)
CILIOS = ("790,262 778,268 766,266", "806,266 796,280 784,288", "826,266 818,282 806,294",
          "1064,258 1076,265 1088,264", "1048,262 1057,276 1068,284", "1028,262 1035,278 1046,290")


def mae_cabeca(t, cara="normal", costas=False, cabelo=True):
    if cabelo:
        _mae_cabelo(t)
    with t.peca(ROSTO_MAE.cabeca, PELE, linha=4.4, sombra=15):
        if not costas:
            bochecha(t, 834, 300, 24, 13, (255, 90, 120), 0.36)
            bochecha(t, 1022, 296, 24, 13, (255, 90, 120), 0.36)
            t.traco("890,333 910,337.4 930,333", 2.4, PELE_LINHA, afina=(0.2, 0.2))
            t.sombra_projetada(CABELO_MAE, 0, 9, opac=0.75, tom=TOM_CABELO)
            simbolos(t, ROSTO_MAE, cara, atras=True)
    if costas:
        # de costas o cabelo comprido cai por cima da blusa
        with t.peca("774,38~12 1077,38~12 1079,340 1072,412~2 1054,384 1040,356* 1026,412 1004,458~2 986,424 974,394* 958,440 934,472~2 914,436 902,402* 884,436 858,460~2"
                    " 842,424 832,388* 816,412 790,424~2 776,380 772,300", CAB_MAE, linha=4.0, sombra=15):
            _fios(t, ("810,90 806,220 800,370", "850,76 850,200 846,360", "892,70 890,240 898,372", "934,68 936,200 934,430", "976,72 980,220 970,362",
                      "1018,78 1022,200 1018,380", "1050,96 1056,210 1056,340", "870,300 864,370 858,432", "1000,300 1006,370 1004,430"), 3.0, (0.2, 0.2))
            t.traco("798,54 866,48 946,47", 6.0, CAB_MAE_B, afina=(0.1, 0.1), opac=0.9)
        return
    with t.peca(CABELO_MAE, CAB_MAE, linha=4.0, sombra=9):
        _fios(t, ("798,70 796,96 786,120", "834,62 838,90 834,112", "872,60 880,84 884,98", "912,60 912,88 902,112", "950,60 954,86 954,112",
                  "990,60 996,82 998,100", "1026,64 1026,92 1022,110", "1056,68 1062,92 1066,112"))
        t.traco("798,54 866,48 946,47", 6.0, CAB_MAE_B, afina=(0.1, 0.1), opac=0.9)
    # --- olhos com cílios e sorriso com batom
    rosto(t, ROSTO_MAE, cara, sombra=False)
    for a in CILIOS:
        t.traco(a, 5.2, LINHA, afina=(1, 0.1))


def _mae_lado(t):
    """De perfil, olhando para a direita."""
    with t.em(14, -4):
        _sapatilha(t, 926, 1, escurecer(SAPATO, 0.22), escurecer(PELE, 0.12))
    _sapatilha(t, 926, 1)
    with t.peca("895,520* 971,520* 972,604 968,684~4 903,687~4 896,604", LILAS, linha=W, sombra=9):
        dobrinhas(t, ["896,612 907,620 921,620", "972,602 960,610 946,610", "969,648 958,654 945,653"], LILAS_L, 3.0)
        t.traco("934,540 936,610 934,672", 2.0, LILAS_L, afina=(0.3, 1), opac=0.7)
        t.traco("902,675 936,678 969,673", 2.2, LILAS_L, afina=(1, 1))
        t.sombra_projetada("860,510* 1010,510* 1010,540* 938,546 860,540*", 0, 6)
    with t.peca("890,330* 966,330* 978,392 974,450 984,532~6 936,540 884,536~6 886,450 880,392", ROSA, linha=W, sombra=11):
        t.traco("884,524 936,528 983,521", 2.6, ROSA_L, afina=(1, 1))
        dobrinhas(t, ["977,474 964,483 948,484", "981,500 969,508 954,508"], ROSA_L, 3.0)
        t.sombra_projetada("760,320* 1090,320* 1090,344* 930,352 760,344*", 0, 12, opac=0.55)
        t.sombra_projetada("908,340* 956,340* 960,420 955,500* 910,500* 905,420", 7, 4, opac=0.45)
    mao_bloco(t, 930, 496, +1, esc=1.24, linha=3.0)
    with t.peca("931,338 946,343 955,362 958,412 955,482~4 954,496~5 909,496~5 908,482~4 905,412 908,362 917,343", ROSA, linha=W, sombra=8):
        t.traco("908,482 931,486.6 955,482", 2.6, ROSA_L, afina=(1, 1))
        dobrinhas(t, ["905,410 917,420 932,420", "906,424 915,433 926,436"], ROSA_L, 3.0)
        t.sombra_projetada("810,320* 1010,320* 1010,344* 810,344*", 0, 8, opac=0.55)

    cabelo = ("784,38~14 1077,38~12 1079,116~2 1062,110 1046,101* 1026,112 1003,123~2 997,112 990,101* 972,113 952,126~2 944,118 938,108* 931,160 932,222 944,280~2"
              " 928,274 915,260* 914,316 902,374~2 889,360 880,340* 874,396 853,448~3 841,426 834,400* 822,428 797,455~3 791,416 790,372* 774,373 747,369~3 760,326 766,288*"
              " 746,294 721,292~3 741,200 754,110 768,56")
    with t.peca("778,44~14 1076,44~14 1076,340~16 780,342~16", PELE, linha=4.4, sombra=15):
        bochecha(t, 1004, 298, 24, 13, (255, 90, 120), 0.36)
        t.sombra_projetada(cabelo, 5, 9, opac=0.75, tom=TOM_CABELO)
    with t.peca(cabelo, CAB_MAE, linha=4.0, sombra=11, grad=degrade(CABELO_MAE, CAB_MAE)):
        _fios(t, ("776,92 764,180 744,262", "806,80 792,200 770,330", "840,70 832,210 812,404", "876,64 876,200 856,396", "912,62 910,170 896,330",
                  "950,60 954,86 954,108", "990,60 996,80 998,98", "1026,64 1026,92 1020,108", "1056,68 1060,90 1062,106"), 3.0, (0.2, 0.3))
        t.traco("798,54 866,48 946,47", 6.0, CAB_MAE_B, afina=(0.1, 0.1), opac=0.9)
    olho_quadrado(t, 984, 158, 1072, 264, linha=4.0, raio=8, tam_sombra=11)
    pupila(t, 1043, 212, 16.4, 22, ROXO_MAE, linha=3.2)
    for a in ("988,260 976,266 964,264", "1002,264 992,278 980,286", "1020,264 1012,280 1001,292"):
        t.traco(a, 5.2, LINHA, afina=(1, 0.1))
    t.traco("1002,147 1016,133 1036,130 1056,142", 6.6, CASTANHO_L, afina=(0.3, 0.3))
    t.traco("1074,311 1056,319 1038,312 1026,295", 4.6, BATOM, afina=(0.9, 0.5))
    t.traco("1018,297 1025,290.6 1034,290.6", 3.2, BATOM, afina=(0.4, 0.4))


mae = boneco(_mae_corpo, lambda t, cara, costas: mae_cabeca(t, cara, costas, cabelo=False), _mae_lado, 931)


# ======================================================================== CHALÃO
# Empresário e dono do hotel. O original veio do CapCut AI; aqui ele entra no traço da série.
VD, VD_L = (34, 124, 82), (8, 58, 40)
OURO, OURO_L = (250, 200, 52), (170, 104, 6)
AZ, AZ_L = (52, 54, 86), (22, 22, 44)
COURO = (134, 66, 34)
BR, BR_L = (250, 250, 253), (156, 152, 184)
PE = (255, 202, 158)
BORDO, BORDO_L = (156, 22, 58), (84, 4, 28)
AVELA, ARO = (206, 98, 26), (62, 34, 56)


def _dragona(t):
    with t.peca("112,170~3 92,172 72,186 66,196~4 74,202~4 94,192 114,186~3", OURO, linha=2.6, sombra=3):
        t.traco("108,175.6 92,178 76,190", 1.6, (255, 244, 176), afina=(0.2, 0.2))
        for i in range(4):
            x, y = 74 + i * 9.6, 194.6 - i * 4.4
            t.traco(f"{x},{y - 7} {x + 3.4},{y + 1}", 1.6, OURO_L, afina=(0.8, 0.8))
    t.forma(elipse(100, 180, 4.4), clarear(OURO, 0.2), linha=2.0, sombra=1.4)


def _chave(t):
    """A chave do hotel, pendurada no botão do paletó."""
    t.forma(elipse(173, 279, 5.4), OURO, linha=2.2, sombra=1.6)
    t.traco(elipse(173, 291, 8.4, 9.4), 5.4, LINHA, afina=None, fechado=True)
    t.traco(elipse(173, 291, 8.4, 9.4), 2.4, (212, 214, 226), afina=None, fechado=True)
    with t.peca("169.6,318* 176.4,318* 176.4,345~1 184.6,345~1 184.6,350.6~1 180.6,350.6* 180.6,353~1 184.6,353* 184.6,359~1 169.6,359~2", OURO, linha=2.2, sombra=1.8):
        pass
    with t.peca(elipse(173, 309, 12.4), OURO, linha=2.4, sombra=3):
        t.traco(elipse(173, 309, 9), 1.3, OURO_L, afina=None, fechado=True)
        t.pintar(t.m_texto("H", 173, 309.2, 13.5), OURO_L)
        t.mancha(elipse(166.6, 302.6, 2.8, 1.7, -35), (255, 255, 255), 0.85)


def _chalao_corpo(t, costas=False):
    with junta(t, "pernas"):
        sapato(t, 132, 410, -1, COURO, linha=3.0)
        sapato(t, 212, 410, +1, COURO, linha=3.0)
        with t.peca("96,290* 248,290* 252,340 246,414~4 178,416~4 173,344* 166,416~4 98,414~4 92,340", AZ, linha=3.0, sombra=8):
            dobrinhas(t, ["173,344 160,336 146,335", "173,344 186,336 200,335", "93,356 106,364 121,364", "251,354 238,362 223,362",
                          "98,398 112,403 126,401", "246,398 232,403 218,401"], AZ_L, 2.6)
            t.traco("132,350 131,376 131,412", 1.8, AZ_L, afina=(0.2, 1), opac=0.8)
            t.traco("212,350 213,376 213,412", 1.8, AZ_L, afina=(0.2, 1), opac=0.8)
            t.sombra_projetada("70,280* 270,280* 262,324 190,334 172,314 154,334 82,324 70,300*", 0, 7)

    # --- camisa branca
    if not costas:
        with t.peca("128,168* 216,168* 206,230 173,284 140,230", BR, linha=2.4, sombra=0):
            t.traco("173,204 173.4,240 173,280", 1.6, BR_L, afina=(1, 1))
            for y in (222, 244):
                t.forma(elipse(178.6, y, 3.4), OURO, linha=1.6, sombra=1)
            t.sombra_projetada("90,160* 250,160* 250,178* 172,192 90,178*", 0, 9, opac=0.6)

    # --- paletó
    abas = "79,300 86,326~7 122,336 158,340~4 173,312* 188,340~4 224,336 260,326~7 267,300 270,250 264,206 246,178 218,172*"
    jaq = "128,172* 100,178 82,206 76,250 " + abas + " 206,226 173,272 140,226"
    if costas:  # inteiro atrás, com a fenda no meio
        jaq = "128,170* 100,178 82,206 76,250 " + abas.replace("173,312*", "173,300*")
    with t.peca(jaq, VD, linha=3.0, sombra=11):
        for lado in (-1, 1):
            with t.em(centro=(173, 0), espelha=lado > 0):
                if not costas:
                    t.traco("96,292 112,295 130,294.4", 4.2, VD_L, afina=(0.9, 0.9))
                dobrinhas(t, ["78,262 92,270 108,270", "80,276 92,283 104,284"], VD_L, 2.6)
        if costas:
            t.traco("173,196 173.4,250 173,302", 2.0, VD_L, afina=(0.2, 1), opac=0.9)
        t.sombra_projetada("60,160* 290,160* 290,176* 172,190 60,176*", 0, 9, opac=0.55)
    if not costas:
        # lapelas com friso dourado
        for lado in (-1, 1):
            with t.em(centro=(173, 0), espelha=lado > 0):
                lap = "128,170* 113,180 107,196~2 118,209* 104,217~2 130,248 171,279* 173,270* 152,232 137,196"
                with t.peca(lap, clarear(VD, 0.06), linha=2.8, sombra=4):
                    friso = "121,180 114.6,187 111.4,196* 123.4,209.4* 110,217.6* 133,244 170.6,272.4"
                    t.traco(friso, 4.6, OURO, afina=(1, 1))
                    t.traco(friso, 1.4, (255, 240, 160), afina=(0.6, 0.6), opac=0.8)
        # bolso com lencinho
        with t.em(222, 224):
            t.forma("-12,1* -11,-8* -5,-3* -1,-13* 4,-4* 9,-9* 12,1*", BR, linha=1.8, sombra=2)
            t.forma("-15,-1~1 16,-1~1 16,6~1 -15,6~1", OURO, linha=2.0, sombra=1.6)
        _chave(t)

    # --- braços
    for lado in (-1, 1):
        with junta(t, BRACO[lado]), t.em(centro=(173, 0), espelha=lado > 0):
            mao_redonda(t, 58.6, 321, +1, PE, esc=1.10, rot=9)
            t.forma("40,306* 80,314* 79,325~2 39,317~2", BR, linha=2.4, sombra=3)
            with t.peca("106,177* 84,180 66,202 52,240 42,280 36.6,304~4 82,314.6~4 90,284 98,250 106,218", VD, linha=3.0, sombra=8):
                for y in (0, -10):
                    f = f"{40 + (-y) * .24},{294 + y} 62,{300.6 + y} {86 + (-y) * .2},{302.6 + y}"
                    t.traco(f, 5.4, LINHA, afina=(1, 1))
                    t.traco(f, 3.4, OURO, afina=(1, 1))
                dobrinhas(t, ["104,232 90,241 74,240", "101,244 90,252 78,252", "55,234 64,241 75,243"], VD_L, 2.6)
            _dragona(t)
    if costas:  # gola virada, com o friso dourado
        with t.peca("124,166* 222,166* 226,184~4 200,193 173,195 146,193 120,184~4", clarear(VD, 0.06), linha=2.8, sombra=4):
            t.traco("120,179 146,187.4 173,189 200,187.4 226,179", 4.6, OURO, afina=(1, 1))
            t.traco("120,179 146,187.4 173,189 200,187.4 226,179", 1.4, (255, 240, 160), afina=(0.6, 0.6), opac=0.8)
        return
    _gravata(t)


def _gravata(t):
    for lado in (-1, 1):
        with t.em(centro=(173, 0), espelha=lado > 0):
            with t.peca("171,190* 152,176 136,174~3 132,192 137,212~3 153,208 171,198*", BORDO, linha=2.8, sombra=4):
                t.traco("166,193 154,188 144,187", 2.0, BORDO_L, afina=(1, 0.1))
                t.traco("166,196 155,199 146,201", 2.0, BORDO_L, afina=(1, 0.1))
    t.forma("165,184~4 181,184~4 182,204~4 164,204~4", clarear(BORDO, 0.08), linha=2.6, sombra=3)


def _chalao_sorriso(t):
    """O sorriso que aparece embaixo do bigode."""
    with t.peca("142,150* 158,156 173,157.6 188,156 204,150* 198,166 173,172.6 148,166", (255, 255, 255), linha=2.6, sombra=0, grad=False):
        t.mancha("138,146* 158,160 173,161.6 188,160 208,146*", (190, 190, 222), 0.8, macio=0.5)
        for x in (158, 173, 188):
            t.traco(f"{x},156 {x},172", 1.3, (150, 150, 180), afina=(0.8, 0.6))


CABECA_CHALAO = "96,92 102,48 136,22 174,18 212,24 242,50 248,92 247,130 230,164 196,182 172,184 146,182 114,164 97,130"
ROSTO_CHALAO = Rosto(
    olhos=(Olho(elipse(139, 101, 17.6, 19), (142, 103, 9.4, 11), 1, linha=1.8), Olho(elipse(207, 101, 17.6, 19), (210, 103, 9.4, 11), -1, linha=1.8)),
    boca=(173, 163, 0.44, 0), cabeca=CABECA_CHALAO, marca=(284, 34, 1.0), pele=PE, iris=AVELA, pupila_linha=2.0, normal=_chalao_sorriso, linha=2.4,
    lagrimas=((112, 134), (234, 134)))


def _oculos(t, x, larg=25.0):
    t.pintar(t.m_forma(elipse(x, 102, larg, 25)), (190, 226, 255), 0.16)
    t.traco(elipse(x, 102, larg, 25), 4.4, ARO, afina=None, fechado=True)
    t.traco(arco(x, 102, larg * 0.816, 20.4, 196, 246), 2.8, (255, 255, 255), afina=(0.2, 0.2), opac=0.85)


def _bigode(t, abre=0.0):
    """Metade de cada lado; abre > 0 levanta as pontas, < 0 derruba."""
    for lado in (-1, 1):
        with t.em(centro=(173, 0), espelha=lado > 0), t.em(rot=abre, centro=(173, 148)):
            with t.peca("174,141* 160,134 140,136 126,146 114,146 105,137~2 104,152 116,162 134,164 152,160 174,152.6*", BR, linha=0, sombra=5):
                for a in ("168,144 152,146 136,154", "150,140 134,146 122,154"):
                    t.traco(a, 2.0, BR_L, afina=(0.6, 0.1))
            t.traco("173.4,141 160,134 140,136 126,146 114,146 105,137~2 104,152 116,162 134,164 152,160 173.4,152.6", 3.0, LINHA, afina=(1, 1))


def _sobrancelhas(t, c):
    """Sobrancelhas fofas: sobem, descem e viram com a expressão."""
    d = replace(c, **c.outro) if c.outro else c
    for lado, q in ((-1, c), (1, d)):
        dentro, fora, meio = q.sobr
        sobe = (dentro * 0.6 + fora * 0.4) * 30 + meio * 26
        with t.em(centro=(173, 0), espelha=lado > 0), t.em(0, -max(-7, min(7, sobe)), rot=-(dentro - fora) * 62, centro=(138, 68)):
            t.forma("116,76 122,64 138,59 154,64 160,73~2 146,70 130,72", BR, linha=2.6, sombra=3)


CABELO_CHALAO = ("92,118~2 84,100 84,74 78,62~2 88,54 90,42 86,28~2 102,26 120,10 146,0 172,2 188,-6~2 194,2 214,4 236,18 248,34 262,36~2 258,48 262,62 258,84 262,96~2 254,104 252,118~2"
                 " 246,98 243,76 236,58* 224,52 208,44 196,38* 176,46 150,46 132,42* 122,54 108,62* 104,80 100,100")


def _riscos_brancos(t, lista):
    for a in lista:
        t.traco(a, 2.2, BR_L, afina=(0.8, 0.1))


def chalao_cabeca(t, cara="normal", costas=False):
    c = CARAS[cara]
    for x, lado in ((93, -1), (250, 1)):
        with t.peca(elipse(x, 112, 14, 19, 8 * lado), PE, linha=3.0, sombra=4):
            if not costas:
                t.traco(f"{x + 3 * lado},102 {x - 5 * lado},108 {x - 2 * lado},118 {x + 3 * lado},120", 2.2, PELE_LINHA, afina=(0.3, 0.3))
    with t.peca(CABECA_CHALAO, PE, linha=3.2, sombra=13):
        if not costas:
            bochecha(t, 118, 138, 17, 11, (255, 96, 84), 0.42)
            bochecha(t, 226, 138, 17, 11, (255, 96, 84), 0.42)
            simbolos(t, ROSTO_CHALAO, cara, atras=True)
            t.traco("146,60 160,56.6 176,57.6", 1.8, PELE_LINHA, afina=(0.1, 0.1), opac=0.8)
            t.traco("186,57.6 196,57 206,60", 1.8, PELE_LINHA, afina=(0.1, 0.1), opac=0.8)
            t.traco("152,174 172,177.4 192,174", 2.0, PELE_LINHA, afina=(0.1, 0.1))
    if costas:
        nuca = CABELO_CHALAO[:CABELO_CHALAO.index(" 246,98")] + " 244,134 234,150 222,146 212,160~2 196,152 184,164~2 173,154 160,165~2 148,152 134,160~2 124,146 112,150 102,134"
        with t.peca(nuca, BR, linha=3.2, sombra=10):
            _riscos_brancos(t, ("173,20 171,60 173,100", "140,28 128,64 126,104", "206,28 218,64 220,104", "112,44 104,74 106,100", "236,46 242,74 240,100",
                                "150,96 146,122 148,146", "196,96 200,122 197,146", "173,112 172,134 173,150"))
        return
    with t.peca(CABELO_CHALAO, BR, linha=3.2, sombra=6):
        _riscos_brancos(t, ("132,42 146,26 170,16", "150,45 168,34 190,26", "108,62 108,44 122,26", "196,38 214,32 230,34", "98,84 92,72 92,58", "250,82 252,68 248,54", "236,58 240,48 246,44"))
    # sorriso, bigode e nariz
    boca(t, ROSTO_CHALAO, c)
    _bigode(t, {"feliz": 4, "rindo": 7, "emocionado": 4, "triste": -11, "assustado": -5, "bravo": -5}.get(cara, 0))
    # olhos, óculos redondos e o nariz por cima da ponte
    rosto(t, ROSTO_CHALAO, cara, soltos=False, sombra=False, com_boca=False)
    for x in (139, 207):
        _oculos(t, x)
    t.traco("163.6,100 173,95.6 182.4,100", 4.2, ARO, afina=(1, 1))
    t.traco("114,98 104,96 96,96", 4.0, ARO, afina=(1, 1))
    t.traco("232,98 242,96 249,96", 4.0, ARO, afina=(1, 1))
    with t.peca("173,112 186,117 191,128 184,138 173,140 162,138 155,128 160,117", (252, 176, 140), linha=2.8, sombra=4):
        t.mancha(elipse(167.6, 122, 5, 3.2, -30), (255, 255, 255), 0.7, macio=0.5)
    _sobrancelhas(t, c)
    simbolos(t, ROSTO_CHALAO, cara)


def _chalao_lado(t):
    """De perfil, olhando para a direita."""
    with t.em(14, -3):
        sapato(t, 158, 410, +1, escurecer(COURO, 0.24), linha=3.0)
    sapato(t, 158, 410, +1, COURO, linha=3.0)
    with t.peca("116,290* 224,290* 226,336 208,414~4 132,416~4 118,340", AZ, linha=3.0, sombra=8):
        dobrinhas(t, ["118,350 132,358 147,358", "222,346 208,354 193,354", "210,398 196,403 182,401"], AZ_L, 2.6)
        t.traco("170,330 171,372 169,412", 1.8, AZ_L, afina=(0.2, 1), opac=0.8)
        t.sombra_projetada("80,280* 260,280* 252,326 170,338 98,326 80,300*", 0, 7)
    with t.peca("132,172* 110,184 98,214 93,258 95,300 101,325~7 150,337 206,336 238,322~5 246,294 247,262 238,220 222,188 206,172*", VD, linha=3.0, sombra=11):
        dobrinhas(t, ["246,270 232,277 217,276", "246,284 234,291 222,291", "94,270 107,278 120,278"], VD_L, 2.6)
        t.traco("186,296 200,298.6 216,297", 4.2, VD_L, afina=(0.9, 0.9))
        # friso da lapela, na beirada da frente
        friso = "206,172 216,196 228,222* 220,228* 236,252 243,276"
        t.traco(friso, 8.0, VD_L, afina=(1, 1), opac=0.5)
        t.traco(friso, 4.6, OURO, afina=(1, 1))
        t.traco(friso, 1.4, (255, 240, 160), afina=(0.6, 0.6), opac=0.8)
        t.sombra_projetada("60,160* 290,160* 290,176* 172,190 60,176*", 0, 9, opac=0.55)
        t.sombra_projetada("134,184* 194,184* 198,250 190,316* 142,316* 134,250", 6, 4, opac=0.45)
    with t.em(73, 5, esc=(0.62, 1), centro=(173, 0)):  # a chave de lado fica estreita
        _chave(t)
    # --- braço
    mao_redonda(t, 163, 323, +1, PE, esc=1.10)
    t.forma("142,311* 185,311* 185,322~2 142,322~2", BR, linha=2.4, sombra=3)
    with t.peca("164,178 184,184 194,206 194,250 188,310~4 140,310~4 133,250 134,206 146,184", VD, linha=3.0, sombra=8):
        for y in (0, -10):
            f = f"{134},{297 + y} 164,{301 + y} {194},{297 + y}"
            t.traco(f, 5.4, LINHA, afina=(1, 1))
            t.traco(f, 3.4, OURO, afina=(1, 1))
        dobrinhas(t, ["134,238 148,247 163,246", "134,250 146,258 158,259"], VD_L, 2.6)
    with t.peca("142,170~4 186,170~4 199,190~4 192,199 164,203 136,199 129,190~4", OURO, linha=2.6, sombra=3):
        t.traco("137,186 150,178 176,177", 1.6, (255, 244, 176), afina=(0.2, 0.2))
        for i in range(6):
            t.traco(f"{138 + i * 10.4},190 {137 + i * 10.8},201", 1.6, OURO_L, afina=(0.8, 0.8))
    t.forma(elipse(164, 180, 4.4), clarear(OURO, 0.2), linha=2.0, sombra=1.4)
    # --- gravata, só a metade da frente
    with t.em(40, 0):
        with t.peca("171,190* 186,178 199,176~3 203,192 199,209~3 186,206 171,198*", BORDO, linha=2.8, sombra=4):
            t.traco("174,193 184,189 193,188", 2.0, BORDO_L, afina=(1, 0.1))
        t.forma("162,184~4 176,184~4 177,204~4 161,204~4", clarear(BORDO, 0.08), linha=2.6, sombra=3)
    # --- cabeça
    with t.peca("104,92 110,48 142,22 176,18 212,25 236,48 241,80 242,110 246,140 240,162~8 214,180 178,185 142,181 116,164 104,130", PE, linha=3.2, sombra=13):
        bochecha(t, 196, 140, 17, 11, (255, 96, 84), 0.42)
        t.traco("206,60 218,57 230,59", 1.8, PELE_LINHA, afina=(0.1, 0.1), opac=0.8)
    with t.peca("240,56~1 250,42 246,26~2 230,20 210,8 192,-6~2 178,3 152,1 126,10 104,28 86,30~2 92,44 90,58 78,68~2 87,80 84,102 76,114~2 88,122 90,140 86,156~2 102,154 112,164~2"
                " 122,152 132,142* 136,124 140,104* 150,94 164,92* 166,100 172,112~2 178,96 180,76 182,62* 196,56 208,46* 224,50", BR, linha=3.2, sombra=8):
        _riscos_brancos(t, ("196,18 170,24 150,40", "222,28 200,30 180,42", "140,22 118,42 108,70", "124,66 112,92 110,120", "176,52 164,62 156,80", "104,130 106,142 102,150", "126,100 122,122 120,140"))
    with t.peca(elipse(153, 114, 14, 19, -6), PE, linha=3.0, sombra=4):
        t.traco("156,103 147,108 149,118 155,121", 2.2, PELE_LINHA, afina=(0.3, 0.3))
    # sorriso, bigode, olho, óculos e nariz
    with t.peca("243,152* 226,157 206,150* 212,166 228,171 240,168*", (255, 255, 255), linha=2.6, sombra=0, grad=False):
        t.traco("226,154 226,172", 1.3, (150, 150, 180), afina=(0.8, 0.6))
    with t.peca("254,142* 238,134 220,136 206,146 194,147 184,138~2 184,152 196,162 214,164 234,160 252,153~4", BR, linha=3.0, sombra=5):
        for a in ("248,146 232,147 216,154", "230,140 214,146 202,154"):
            t.traco(a, 2.0, BR_L, afina=(0.6, 0.1))
    with t.peca(elipse(224, 101, 12, 19), BRANCO_OLHO, linha=1.8, sombra=0, vivo=0.1, grad=False):
        t.mancha(ler(elipse(224, 101, 14, 22)) + elipse(224.5, 105.4, 12.4, 19.4), (196, 200, 226), 0.85, macio=0.5, regra=1)
    pupila(t, 229, 103, 6.8, 11, AVELA, linha=2.0)
    _oculos(t, 226, 17)
    t.traco("209,99 184,97 160,98", 4.0, ARO, afina=(1, 1))
    with t.peca("240,113 253,116 260,126 255,137 243,140 233,136 229,126 232,117", (252, 176, 140), linha=2.8, sombra=4):
        t.mancha(elipse(238.6, 122, 5, 3.2, -30), (255, 255, 255), 0.7, macio=0.5)
    t.forma("204,75 209,64 222,59 237,63 244,72~2 232,70 217,72", BR, linha=2.6, sombra=3)


chalao = boneco(_chalao_corpo, chalao_cabeca, _chalao_lado, 173)
