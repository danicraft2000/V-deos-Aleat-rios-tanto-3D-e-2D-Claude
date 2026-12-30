"""Heróis normais. As coordenadas são as mesmas do desenho original (folha de 1280x720)."""
from dataclasses import replace

from .caras import CARAS, Olho, Rosto, rosto, simbolos
from .comum import *  # noqa: F401,F403


# ================================================================== DANICRAFT2000
ROXO, ROXO_L = (134, 38, 236), (80, 14, 158)
CHAPEU, CHAPEU_L = (136, 138, 148), (84, 86, 98)
JEANS, JEANS_L = (48, 74, 224), (26, 38, 146)
CASTANHO_L = (62, 30, 12)
AZUL_DANI = (36, 72, 250)


def _la(t, x0, x1, y, passo=7, w=1.5):
    """Barra canelada da blusa (o 'elástico' de lã)."""
    for x in range(x0, x1, passo):
        t.traco(f"{x},{y} {x},{y + 8}", w, ROXO_L, afina=(0.6, 0.6), opac=0.8)


def _la_cachecol(t, p, c):
    """Pedaço liso do cachecol, com os pontinhos do tricô."""
    x0, y0, x1, y1 = ler(p).limites()
    with t.peca(p, c, linha=2.4, sombra=4):
        for x in range(int(x0) - 2, int(x1) + 4, 7):
            t.traco(f"{x},412 {x + 1.4},428 {x - .6},444", 1.2, escurecer(c, 0.35), afina=(1, 1), opac=0.6)
        t.sombra_projetada("240,400* 470,400* 470,418* 240,418*", 0, 5, opac=0.55)


def _dani_manga(t):
    with t.peca("300,417* 286,416 277,430 270,470 261,523~3 259.6,534~4 293.5,540~4 297,520 301,480 304,440", ROXO, sombra=6):
        t.traco("260,522.6 277,527.8 296,527.6", 1.8, ROXO_L, afina=(1, 1))
        for x in range(265, 297, 5):
            t.traco(f"{x},{527} {x - .8},{538}", 1.4, ROXO_L, afina=(0.6, 0.6), opac=0.8)
        dobrinhas(t, ["302,474 293,481 282,481", "301,484 294,491 286,493"], ROXO_L)
        t.sombra_projetada("256,404* 330,404* 330,421* 256,421*", 0, 5, opac=0.6)


def _dani_corpo(t, costas=False):
    # --- tênis e calça
    with junta(t, "pernas"):
        tenis(t, 321, 674, -1)
        tenis(t, 378, 674, +1)
        with t.peca("298,560* 401,560* 402,620 403,676~3 355,678~3 350,608* 345,678~3 296,676~3 297,620", JEANS, sombra=6):
            t.traco("349.6,574 349.8,592 350,610", 2.0, JEANS_L, afina=(1, 1))
            dobrinhas(t, ["296,622 305,628 317,628", "403,618 393,625 381,625", "347,646 338,650 327,648", "353,650 363,654 374,652",
                          "350,606 341,600 329,599", "350,606 360,600 371,600"], JEANS_L)
            t.traco("296,667 322,669.6 346,668", 1.6, JEANS_L, afina=(1, 1))
            t.traco("354,668 378,669.8 404,667", 1.6, JEANS_L, afina=(1, 1))
            t.sombra_projetada("290,560* 410,560* 410,574* 350,578 290,574*", 0, 4)

    # --- blusa
    with t.peca("294,414* 406,414* 404,470 402.5,574~5 350,577 296.5,574~5 295,470", ROXO, sombra=7):
        t.traco("296,562 350,565 403,562", 1.8, ROXO_L, afina=(1, 1))
        _la(t, 302, 402, 565)
        dobrinhas(t, ["295,528 306,535 321,536", "403,520 392,528 376,530", "403,546 394,551 382,551"], ROXO_L)
        t.sombra_projetada("280,404* 434,404* 434,422* 350,428 280,422*", 0, 8, opac=0.6)

    with junta(t, "braco_e"):
        mao_bloco(t, 277.5, 534, +1, rot=5)
    with junta(t, "braco_d"):
        mao_bloco(t, 421.5, 534, -1, rot=-5)
    for lado in (-1, 1):
        with junta(t, BRACO[lado]), t.em(centro=(349.5, 0), espelha=lado > 0):
            _dani_manga(t)

    # --- cachecol arco-íris
    if not costas:
        _dani_ponta(t)
    _la_cachecol(t, "296,408* 342,408* 341.5,443 318,441.6 300,434~6", VERMELHO_LA)
    _la_cachecol(t, "341,408* 379,408* 377,440.5 360,443.6 341.5,443*", LARANJA_LA)
    _la_cachecol(t, "378,408* 404,408* 401,432~7 390,438 377,441*", AMARELO_LA)
    if not costas:
        with t.peca("370,428 379,422 392,424 397,432 393,441 380,444 370,440", AMARELO_LA, linha=2.4, sombra=3.4):
            t.traco("375,430 382,433 391,431", 1.3, (190, 140, 20), afina=(0.4, 0.4))


VERMELHO_LA, LARANJA_LA, AMARELO_LA, VERDE_LA, AGUA_LA = "#ef2f2f", "#ff8a1c", "#ffdf2b", "#7be03a", "#22d3b4"


def _dani_ponta(t):
    """A ponta do cachecol, caída no peito."""
    franja(t, 371, 388, 487, 13, AGUA_LA, abre=5)
    for c, p in [(VERDE_LA, "371,436* 392,433* 393,462* 369.4,464.4*"), (AGUA_LA, "369.4,463.6* 393,461.4* 392,487~2 366.6,488.6~2")]:
        with t.peca(p, c, linha=2.4, sombra=4):
            for y in range(440, 490, 6):
                t.traco(f"364,{y + 2} 381,{y + 4} 396,{y}", 1.2, escurecer(c, 0.35), afina=(1, 1), opac=0.6)


def _fios(t, lista, c=CASTANHO_L, w=1.7):
    for a in lista:
        t.traco(a, w, c, afina=(0.1, 0.5))


def _dani_sorriso(t):
    t.traco("333,376 337.6,387.6 349,395.4 361,396.4 370.6,391.6", 3.0, LINHA, afina=(0.5, 0.35))
    t.traco("329.6,378 333,374.6 337.4,374.4", 2.2, LINHA, afina=(0.4, 0.4))
    t.traco("350,400.4 356,401.2 361,400", 1.6, PELE_LINHA, afina=(0.2, 0.2))


ROSTO_DANI = Rosto(
    olhos=(Olho(ret(296, 317, 362.5, 366.5, 5), (350, 343, 10.4, 14), 1, "354,309 350,300 340,295 328,299.6 321,311", sobr_w=4.6, sobe=0.6),
           Olho(ret(364, 316.5, 431, 366.5, 5), (376.4, 343, 10.4, 14), -1, "364,309.6 369,301.6 377,298.6 383,302.4 385,310", sobr_w=4.6, sobe=0.6)),
    boca=(357, 389, 0.60, 0), cabeca="280,262~9 433,262~9 433,416~11 280,416~11", marca=(470, 298, 1.05), iris=AZUL_DANI, cor_sobr=CASTANHO_L,
    normal=_dani_sorriso, linha=2.6)


def dani_cabeca(t, cara="normal", costas=False, barba=True):
    # --- cabeça em cubo
    with t.peca(ROSTO_DANI.cabeca, PELE, linha=3.0, sombra=9):
        t.mancha("270,250* 296,250* 296.6,420* 270,420*", (255, 255, 255), 0.18)  # lado do cubo
        if not costas:
            bochecha(t, 322, 376, 10, 6)
            bochecha(t, 404, 377, 9, 6)
    if costas:
        with t.peca("279,256* 434,256* 434,396~3 426,403~1.5 418,395* 407,407~1.5 396,397* 384,409~1.5 371,398* 358,410~1.5 345,398* 331,409~1.5 319,397* 306,407~1.5"
                    " 296,395* 287,403~1.5 279,394~2", CABELO_CASTANHO, linha=2.6, sombra=9):
            _fios(t, ("300,300 302,340 299,380", "322,290 324,330 321,372", "345,300 346,346 344,386", "368,292 368,340 370,378", "391,300 390,344 393,384",
                      "412,292 411,330 414,372", "426,310 426,340 427,366", "334,352 335,374 333,394", "380,350 380,376 382,396", "288,320 289,346 288,372"))
            t.sombra_projetada("250,240* 465,240* 465,262* 434,268 355,272 280,267 250,262*", 0, 6, opac=0.6)
    else:
        # cabelo e barba (com a mesma quina de cubo)
        with t.peca("279,256* 434,256* 434,312~2 395,311~3 397.4,283~5 316.5,280~5 318,312~3 279,311~2", CABELO_CASTANHO, linha=2.6, sombra=5):
            t.mancha("270,250* 296,250* 296,316* 270,316*", (255, 255, 255), 0.10)
            _fios(t, ("286,292 287,300 286,310", "302,284 303,296 301,309", "311,288 311,298 310,310",
                      "404,290 404,300 405,310", "414,284 415,298 413,310", "425,290 425,300 426,310"))
            t.sombra_projetada("250,240* 465,240* 465,262* 434,268 355,272 280,267 250,262*", 0, 4, opac=0.6)
        if barba:
            with t.peca("279,369~2 317,371~3 317.4,397~6 335,402.6 357,404.6 380,403.4 396.6,399~6 397,374~3 434,376~2"
                        " 434,408 432,418~7 416,417.4 408,421.4* 398,417.6 386,422* 372,418 357,423* 343,418 328,421.6* 314,417.6 303,421* 294,417 281,417.6~7 279,408",
                        CABELO_CASTANHO, linha=2.6, sombra=5):
                t.mancha("270,350* 296,350* 296,430* 270,430*", (255, 255, 255), 0.10)
                _fios(t, ("287,376 288,388 286,400", "301,378 302,392 300,406", "310,380 311,392 312,404", "328,407 329,412 327,418",
                          "346,409 346,413 345,419", "366,409 367,413 366,419", "386,408 386,413 388,418", "405,382 404,394 402,408",
                          "415,384 415,396 414,410", "425,384 425,396 424,410"))
        t.traco("280.5,330 288,334.6 297,341", 3.4, LINHA, afina=(1, 1))  # haste dos óculos
        rosto(t, ROSTO_DANI, cara, soltos=False)
    _dani_chapeu(t, vinco=not costas)
    if not costas:
        simbolos(t, ROSTO_DANI, cara)


def _dani_chapeu(t, vinco=True):
    with t.peca("252,238~4 266,243 284,245 356,249 430,243 446,241 465,233~4 459,252 443,266 402,271 356,272.6 310,271 280,266 261,256",
                CHAPEU, linha=3.0, sombra=6):
        t.traco("262,250 284,259 320,263.6 356,265 402,263 440,257.6 456,245", 1.8, CHAPEU_L, afina=(0.2, 0.2))
        t.traco("260,246 270,250.6 283,252.6", 3.0, (255, 255, 255), afina=(0.2, 0.2), opac=0.45)
    with t.peca("286,247* 287.6,224 283.6,203~8 306,197 332,197.4 357,203.4 384,196.6 408,197.6 430,202~8 426.6,224 428,245* 392,252.6 356,254 320,253",
                CHAPEU, linha=3.0, sombra=9):
        t.mancha("291,207 298,203.4 314,201.6 318,203.4 304,207 297.6,213 296.4,223 293.6,224.4 292,216", (255, 255, 255), 0.45, macio=0.25)
        if vinco:
            t.traco("357,204 352,212 354.6,221", 2.0, CHAPEU_L, afina=(0.8, 0.1))
            t.traco("357,204 364,211 372,213", 1.8, CHAPEU_L, afina=(0.8, 0.1))
        with t.peca("280,229* 318,234.4 356,235.6 394,234.4 434,228* 434,246* 394,252 356,254 318,252 280,246*", (58, 58, 72), linha=2.2, sombra=0):
            t.traco("290,235.6 322,239.6 356,240.6", 1.8, (120, 120, 140), afina=(0.1, 0.1))


def _dani_lado(t):
    """De perfil, olhando para a direita."""
    with t.em(13, -3):
        tenis(t, 338, 674, +1, c=(44, 42, 50), sola=(196, 194, 206))
    tenis(t, 338, 674, +1)
    with t.peca("316,560* 386,560* 387,620 385,676~3 319,678~3 315,620", JEANS, sombra=7):
        dobrinhas(t, ["315,620 325,627 338,627", "387,612 377,619 364,619", "385,646 375,651 363,650", "319,652 328,656 338,655"], JEANS_L)
        t.traco("352,574 353.6,620 352,668", 1.5, JEANS_L, afina=(0.3, 1), opac=0.7)
        t.traco("319,667 350,669.8 386,667", 1.6, JEANS_L, afina=(1, 1))
        t.sombra_projetada("300,560* 400,560* 400,574* 350,578 300,574*", 0, 4)
    with t.peca("316,414* 386,414* 391,450 392,520 389,574~5 350,577 313,574~5 310,510 312,450", ROXO, sombra=7):
        t.traco("312,562 350,565 390,562", 1.8, ROXO_L, afina=(1, 1))
        _la(t, 318, 390, 565)
        dobrinhas(t, ["391,524 381,531 370,532", "391,546 383,551 373,551", "311,540 320,546 330,546"], ROXO_L)
        t.sombra_projetada("280,404* 434,404* 434,422* 350,428 280,422*", 0, 8, opac=0.6)
        t.sombra_projetada("331,424* 370,424* 371,480 367,538* 333,538* 330,480", 5, 3, opac=0.45)
    # a ponta do cachecol, vista de lado, encostada no peito
    franja(t, 389, 398, 486, 12, AGUA_LA, n=3, abre=3)
    for c, p in [(VERDE_LA, "386,434* 400,434* 401,461.6* 387,463*"), (AGUA_LA, "387,462.4* 401,461* 400.6,486~2 386,488~2")]:
        with t.peca(p, c, linha=2.4, sombra=4):
            for y in range(440, 490, 6):
                t.traco(f"380,{y + 2} 392,{y + 3} 404,{y}", 1.2, escurecer(c, 0.35), afina=(1, 1), opac=0.6)
    mao_bloco(t, 349, 534, +1)
    with t.peca("349,416 361,421 368,440 370,480 367,526~3 366,537~4 333,537~4 332,526~3 330,480 331,440 338,421", ROXO, sombra=6):
        t.traco("331,526 349,529.6 368,526", 1.8, ROXO_L, afina=(1, 1))
        for x in range(338, 366, 5):
            t.traco(f"{x},529 {x},537", 1.4, ROXO_L, afina=(0.6, 0.6), opac=0.8)
        dobrinhas(t, ["330,478 339,485 350,485", "331,489 339,495 347,496"], ROXO_L)
        t.sombra_projetada("300,404* 400,404* 400,426* 300,426*", 0, 5, opac=0.6)
    _la_cachecol(t, "305,408* 372,408* 371,443 340,443.6 309,434~7", VERMELHO_LA)
    _la_cachecol(t, "371,408* 398,408* 401,431~7 390,440 371,443*", LARANJA_LA)
    with t.peca("383,428 391,423 401,425 405,433 402,442 392,445 384,440", AMARELO_LA, linha=2.4, sombra=3.4):
        t.traco("388,431 394,433.6 401,432", 1.3, (190, 140, 20), afina=(0.4, 0.4))

    # --- cabeça: cabelo atrás, costeleta que vira barba, e o rosto na frente
    with t.peca("278,262~9 434,262~9 434,416~11 278,416~11", PELE, linha=3.0, sombra=9):
        bochecha(t, 388, 376, 9, 6)
    with t.peca("277,256* 435,256* 435,283~2 411,283~4 409,311~2 384,311~3 381,318 380,369~3 402,371~3 403,392~5 413,400 435,402* 435,410 433,419~7 420,417.6 411,421.6* 400,417.6 388,422*"
                " 376,417.6 364,421.4* 354,416 345,409* 336,398 330,386* 321,397~1.5 313,386* 303,398~1.5 294,387* 285,396~1.5 277,386~2",
                CABELO_CASTANHO, linha=2.6, sombra=6):
        _fios(t, ("292,300 294,336 291,372", "311,292 313,330 310,370", "330,300 331,340 328,376", "349,294 350,340 349,390", "366,300 367,340 366,396",
                  "393,284 394,296 392,309", "403,288 403,298 402,310", "376,384 376,396 374,410", "390,380 390,394 388,410",
                  "404,402 404,410 402,416", "420,404 420,411 421,416"))
        t.sombra_projetada("250,240* 465,240* 465,262* 434,268 355,272 280,267 250,262*", 0, 4, opac=0.6)
    t.traco("281,333 330,337 372,340 398,341", 3.4, LINHA, afina=(1, 1))  # haste dos óculos
    olho_quadrado(t, 396, 317, 437, 366.5)
    pupila(t, 421, 343, 9.4, 14, AZUL_DANI)
    t.traco("404,311 409,302 417,298.4 425,301 431,309", 4.6, CASTANHO_L, afina=(0.35, 0.35))
    t.traco("435,392 424,391.6 414,387 408.6,377", 3.0, LINHA, afina=(0.9, 0.4))
    t.traco("404.6,378.6 408.6,374.6 413,374.6", 2.2, LINHA, afina=(0.4, 0.4))
    _dani_chapeu(t)


danicraft = boneco(_dani_corpo, dani_cabeca, _dani_lado, 349.5)


# ==================================================================== SAMU_GAMER
PANO, PANO_L = (74, 74, 88), (36, 34, 48)
VERM, VERM_L = (232, 30, 34), (140, 8, 24)
BR, BR_L = (250, 250, 253), (150, 146, 178)
TOM_PELE = (214, 130, 108)
VERMELHO_OLHO = (238, 34, 30)


def _samu_pontas(t):
    """Pontas da faixa de ninja, voando para trás."""
    with t.peca("120,322 124,306 106,289 76,279.6 46,284 25,300 13,325~2 33,312.6 58,304.6 82,308 98,320", PANO, sombra=6):
        dobrinhas(t, ["118,310 96,295 68,291", "112,316 92,303 72,300"], PANO_L, 2.2)
        t.mancha("40,291 60,283.4 80,284 62,287.4 46,293.6", (255, 255, 255), 0.28, macio=0.3)
    with t.peca("112,330 104,312 86,306.6 64,316 51,334 45.6,352~2 61,350.6 76,338.4 90,333", PANO, sombra=5):
        dobrinhas(t, ["104,322 86,318 70,328"], PANO_L, 2.2)


def _samu_no(t):
    with t.peca("82,322 90,314 101,317 105,328 100,340 88,342 80,334", PANO, linha=2.6, sombra=4):
        dobrinhas(t, ["84,322 91,326 95,334", "103,324 96,326 92,331"], PANO_L, 2.0)


def _samu_perna(t, x, lado, pele=PELE):
    perna_descalca(t, x, 674, lado, pele=pele)
    with t.recorte(ret(x - 40, 628, x + 40, 646)):
        t.mancha(f"{x - 20},628* {x + 20},628* {x + 20},640* {x},642.6 {x - 20},640*", TOM_PELE, 0.75, macio=0.4, modo="mult")
    t.traco(f"{x - 9},656 {x},660 {x + 9},656.4", 1.8, PELE_LINHA, afina=(0.1, 0.1), opac=0.7)


def _faixa_x(t, cam, brilho, dobra=None):
    """Uma das faixas vermelhas do peito."""
    with t.peca(cam, VERM, linha=2.4, sombra=3.4):
        t.traco(brilho, 1.3, clarear(VERM, 0.4), afina=(0.1, 0.1), opac=0.7)
        if dobra:
            t.traco(dobra, 1.5, VERM_L, afina=(0.2, 0.2))


def _samu_corpo(t, costas=False):
    if not costas:
        with junta(t, "cabeca"), junta(t, "pontas"):
            _samu_pontas(t)
    # --- pernas e pés descalços (uma peça só)
    with junta(t, "pernas"):
        for x, lado in ((126, -1), (176.5, 1)):
            _samu_perna(t, x, lado)
        # --- bermuda
        with t.peca("104,574* 197,574* 199.6,634~3 154,637~3 150.6,612* 148,637~3 102,634~3", VERM, sombra=6):
            t.traco("150.6,590 150.8,602 150.6,612", 2.0, VERM_L, afina=(1, 1))
            t.traco("103,627.6 126,630 148,629.4", 1.5, VERM_L, afina=(1, 1))
            t.traco("154,629.4 176,630 199,627.6", 1.5, VERM_L, afina=(1, 1))
            dobrinhas(t, ["151,612 143,606.6 133,606", "151,612 159,606.6 169,606", "103,604 111,609 119,609"], VERM_L)
            t.sombra_projetada("90,570* 210,570* 210,588* 150,591 90,588*", 0, 4)

    # --- camiseta branca com o X vermelho
    with t.peca("103,440* 200,440* 197,500 198,586~4 150,589 104,586~4 105,500", BR, sombra=7):
        dobrinhas(t, ["104,540 113,546 124,547", "197,528 187,535 176,536", "197,556 188,561 178,561"], BR_L)
        t.traco("104,579.6 150,582.6 198,579.6", 1.6, BR_L, afina=(1, 1))
        # as duas faixas cruzadas (viraram tecido de verdade, com contorno e dobra)
        _faixa_x(t, "186,436* 206,444* 172,473 150,503 131,540 124,566~3 104,563~3 112,536 131,499 154,466", "189,447 158,474 136,508 116,554")
        _faixa_x(t, "116,436* 97,445* 128,474 150,503 170,538 178,567~3 198,563~3 189,534 169,498 146,465", "108,447 134,470 158,502 181,552",
                 "137,477 146,470.6 155,468")
        t.sombra_projetada("80,430* 235,430* 235,450* 150,455 80,450*", 0, 7, opac=0.55)
    with junta(t, "braco_e"):
        mao_bloco(t, 85.5, 552, +1, rot=5, esc=0.96)
    with junta(t, "braco_d"):
        mao_bloco(t, 216.5, 552, -1, rot=-5, esc=0.96)
    for lado in (-1, 1):
        with junta(t, BRACO[lado]), t.em(centro=(151, 0), espelha=lado > 0):
            with t.peca("108,443* 93,443 85,460 77,500 69.6,549~3 101,556~3 105,528 109,490 111,460", BR, sombra=6):
                t.traco("70.6,542.6 86,547.4 102,548.6", 1.6, BR_L, afina=(1, 1))
                dobrinhas(t, ["110,498 101,504 91,504", "109,508 102,513 95,514"], BR_L)
                t.sombra_projetada("60,430* 130,430* 130,448* 60,448*", 0, 5, opac=0.55)
    if costas:
        with junta(t, "cabeca"), junta(t, "pontas"):
            _samu_pontas(t)


def _costura(t, y, x0=110):
    for i in range(16):
        x = x0 + i * 7.4
        t.traco(f"{x},{y} {x + 4},{y}", 1.3, (170, 170, 190), afina=(1, 1), opac=0.75)


def _samu_faixa(t, beirada="228.6,354~2 190,351 158,350 120,350.6 86.4,353~2"):
    """Faixa da testa. A beirada de baixo faz o papel da sobrancelha."""
    with t.peca("87,310~10 228,310~10 " + beirada, PANO, linha=3.0, sombra=7):
        t.mancha("80,300* 104,300* 104,360* 80,360*", (255, 255, 255), 0.10)
        for y in (316.6, 345.4):
            _costura(t, y)
        dobrinhas(t, ["96,322 116,326 136,324", "96,332 122,338 150,335"], PANO_L, 2.4)
        t.traco("126,322 160,319.6 196,321", 2.6, (150, 150, 172), afina=(0.1, 0.1), opac=0.55)


def _beirada(cara):
    """A faixa desce ou sobe em cada olho, conforme a expressão."""
    c = CARAS[cara]
    if c.sobr == (0.0, 0.0, 0.0):
        return "228.6,354~2 190,351 158,350 120,350.6 86.4,353~2"
    d = c.outro.get("sobr", c.sobr)
    y = lambda v: 351.5 - v * (34 if v > 0 else 44)
    return (f"228.6,{y(d[1]):.1f}~2 200,{y((d[0] + d[1]) / 2 + d[2]):.1f} 173,{y(d[0]):.1f} 163,{y((d[0] + c.sobr[0]) / 2) + 1.4:.1f} 153,{y(c.sobr[0]):.1f}"
            f" 124,{y((c.sobr[0] + c.sobr[1]) / 2 + c.sobr[2]):.1f} 86.4,{y(c.sobr[1]):.1f}~2")


def _samu_mascara(t, boca=None):
    """Máscara de pano. A boca aparece só no jeito em que o pano estica."""
    grande = boca in ("grito", "rindo")
    base = "228.6,436 225,451~8 158,456 91,451~8 86.4,436" if grande else "228.6,436 226,448~8 158,451 90,448~8 86.4,436"
    with t.peca("86.4,404~2 120,407.4 158,409 190,408.6 228.6,406~2 " + base, PANO, linha=3.0, sombra=7):
        t.mancha("80,400* 104,400* 104,460* 80,460*", (255, 255, 255), 0.10)
        _costura(t, 414.4)
        if boca in PANOS:
            with t.em(158, 432):
                PANOS[boca](t)
        else:
            dobrinhas(t, ["228,424 206,430 184,428", "104,422 122,429 140,429"], PANO_L, 2.4)
            t.traco("150,421 170,418.6 190,420", 2.4, (150, 150, 172), afina=(0.1, 0.1), opac=0.5)


def _pano(linhas=(), funda=None, claras=(), w=3.0):
    """Boca por baixo do pano: 'funda' é o buraco da boca aberta; as linhas são as dobras."""
    def pinta(t):
        if funda:
            t.mancha(funda, (34, 30, 46), 0.75, macio=1.6)
            t.mancha(ler(funda) + ler(funda).mover(0, 3.4), (140, 140, 164), 0.55, macio=0.7, regra=1)
        for a in linhas:
            t.traco(a, w, PANO_L, afina=(0.25, 0.25))
        for a in claras:
            t.traco(a, 1.9, (150, 150, 172), afina=(0.1, 0.1), opac=0.7)
    return pinta


PANOS = {
    "aberta": _pano(("-43,-9 -28,5 0,11 28,5 43,-9", "-51,-6 -45,-12 -37,-13", "37,-13 45,-12 51,-6"), claras=("-24,10 0,15 24,10",)),
    "rindo": _pano(("-48,-10 -56,-4", "48,-10 56,-4", "-52,4 -62,8", "52,4 62,8"), "-45,-10~4 0,-6 45,-10~4 36,10 0,17 -36,10"),
    "triste": _pano(("-32,12 -18,0 0,-4 18,0 32,12", "-40,4 -34,14", "40,4 34,14"), claras=("-14,-5 0,-9 14,-5",)),
    "dentes": _pano(("-38,9 -20,-3 0,-6 20,-3 38,9", "-30,-9 -26,1", "30,-9 26,1", "-12,-13 -11,-6", "12,-13 11,-6", "-34,14 -20,7 0,5 20,7 34,14")),
    "tremida": _pano(("-32,-6 -40,-10", "32,-6 40,-10", "-32,8 -41,12", "32,8 41,12"), "-24,0 -14,-9 0,-7 14,-9 24,0 14,10 0,8 -14,10"),
    "torta": _pano(("-32,5 -20,-4 -8,4 4,-5 16,3 30,-5",), w=2.8),
    "confiante": _pano(("-26,5 -4,8 20,1 38,-11", "31,-15 39,-13 44,-6"), claras=("-14,13 4,14 20,9",)),
    "grito": _pano(("-34,-10 -46,-16", "34,-10 46,-16", "-37,2 -52,2", "37,2 52,2", "-32,14 -42,20", "32,14 42,20"), "-27,-9~7 0,-13 27,-9~7 31,6 20,18 0,21 -20,18 -31,6"),
}

ROSTO_SAMU = Rosto(
    olhos=(Olho(ret(104, 357.5, 161.5, 403, 5), (150.6, 381, 9.4, 13), 1), Olho(ret(163, 357.5, 225, 403, 5), (174.4, 381, 9.4, 13), -1)),
    boca=(0, 0, 1, 0), cabeca="88,311~9 227,311~9 227,447~11 88,447~11", marca=(258, 324, 1.0), iris=VERMELHO_OLHO, normal=lambda t: None)


def samu_cabeca(t, cara="normal", costas=False, pontas=True):
    """Cabeça em cubo: pele no meio, faixa em cima e máscara embaixo."""
    if pontas:
        _samu_pontas(t)
    c = CARAS[cara]
    with t.peca(ROSTO_SAMU.cabeca, PELE, linha=3.0, sombra=8):
        t.mancha("80,300* 104,300* 104,450* 80,450*", (255, 255, 255), 0.18)
        t.sombra_projetada("80,300* 235,300* 235,356* 158,352 80,352*", 0, 4, tom=TOM_PELE, opac=0.8)
    if costas:
        _samu_faixa(t)
        _samu_mascara(t)
        _samu_no(t)
        return
    t.traco("88,370 95,373 104,377", 3.4, LINHA, afina=(1, 1))
    rosto(t, replace(ROSTO_SAMU, bocas={c.boca: lambda t, w, r: None}), cara, soltos=False)
    _samu_faixa(t, _beirada(cara))
    _samu_mascara(t, c.boca)
    _samu_no(t)
    simbolos(t, ROSTO_SAMU, cara)


def _samu_lado(t):
    """De perfil, olhando para a direita."""
    _samu_pontas(t)
    with t.em(13, -3):
        _samu_perna(t, 147, 1, escurecer(PELE, 0.12))
    _samu_perna(t, 147, 1)
    with t.peca("117,574* 185,574* 188,634~3 116,636~3 114,604", VERM, sombra=6):
        t.traco("116,628 150,631 188,627.6", 1.5, VERM_L, afina=(1, 1))
        dobrinhas(t, ["188,600 178,606 166,606", "115,606 124,611 134,611"], VERM_L)
        t.sombra_projetada("90,570* 210,570* 210,588* 150,591 90,588*", 0, 4)
    with t.peca("119,440* 184,440* 190,474 191,530 188,586~4 150,589 114,586~4 111,530 113,474", BR, sombra=7):
        dobrinhas(t, ["190,534 180,541 169,542", "112,548 121,554 131,554"], BR_L)
        t.traco("114,579.6 150,582.6 188,579.6", 1.6, BR_L, afina=(1, 1))
        # as faixas passam pelo ombro e pelo quadril
        _faixa_x(t, "138,436* 163,436* 180,452 197,478* 197,500* 176,476 150,456 126,476 105,500* 105,478* 122,452", "158,444 176,462 190,480")
        _faixa_x(t, "197,512* 197,534* 174,556 162,567~2 140,567~2 128,556 105,534* 105,512* 126,536 151,549 176,536", "190,526 172,546 158,556")
        t.sombra_projetada("80,430* 235,430* 235,450* 150,455 80,450*", 0, 7, opac=0.55)
        t.sombra_projetada("131,450* 170,450* 171,506 167,556* 133,556* 130,506", 5, 3, opac=0.45)
    mao_bloco(t, 149, 552, +1, esc=0.96)
    with t.peca("149,443 161,447 168,464 170,504 167,543~3 166,553~3 133,553~3 132,543~3 130,504 131,464 138,447", BR, sombra=6):
        t.traco("132,543 149,546.6 167,543", 1.6, BR_L, afina=(1, 1))
        dobrinhas(t, ["130,502 139,508 149,508", "131,512 138,517 145,518"], BR_L)
        t.sombra_projetada("100,430* 200,430* 200,450* 100,450*", 0, 5, opac=0.55)
    with t.peca(ROSTO_SAMU.cabeca, PELE, linha=3.0, sombra=8):
        t.sombra_projetada("80,300* 235,300* 235,356* 158,352 80,352*", 0, 4, tom=TOM_PELE, opac=0.8)
    t.traco("90,372 130,376 191,381", 3.4, LINHA, afina=(1, 1))
    olho_quadrado(t, 190, 357.5, 231, 403)
    pupila(t, 215, 381, 8.6, 13, VERMELHO_OLHO)
    _samu_faixa(t)
    _samu_mascara(t)
    with t.em(-5, 0):
        _samu_no(t)


samu = boneco(_samu_corpo, lambda t, cara, costas: samu_cabeca(t, cara, costas, pontas=False), _samu_lado, 151)


# ================================================================== RAFA_PRO_REI
MAG, MAG_L = (242, 38, 214), (150, 8, 140)
CIANO, CIANO_L = (34, 208, 250), (10, 130, 190)
MARINHO, MARINHO_L = (44, 60, 146), (22, 30, 88)
OURO, OURO_L = (255, 212, 32), (186, 116, 6)


def _rafa_manga(t):
    with t.peca("520,404* 506,403 497,418 490,460 481,516~3 479.6,527~4 513.5,533~4 517,506 521,466 524,430", MAG, sombra=6):
        t.traco("480.6,514.6 497,520 516,520.6", 1.8, MAG_L, afina=(1, 1))
        dobrinhas(t, ["522,464 513,471 502,471", "521,474 514,481 506,482"], MAG_L)
        t.sombra_projetada("470,392* 550,392* 550,408* 470,408*", 0, 5, opac=0.55)


def _rafa_corpo(t, costas=False):
    with junta(t, "pernas"):
        tenis(t, 542, 658, -1)
        tenis(t, 595, 658, +1)
        with t.peca("518,548* 621,548* 621,606 622,661~3 573,663~3 569.6,596* 564,663~3 515,661~3 517,606", MARINHO, sombra=6):
            t.traco("569.4,564 569.6,580 569.6,597", 2.0, MARINHO_L, afina=(1, 1))
            dobrinhas(t, ["516,608 525,614 537,614", "621,604 611,611 599,611", "566,632 557,636 546,634", "572,636 582,640 593,638",
                          "569.6,596 560,590 549,589", "569.6,596 579,590 590,590"], MARINHO_L)
            t.traco("515,652 540,654.6 565,653", 1.6, MARINHO_L, afina=(1, 1))
            t.traco("572,653 596,654.6 622,652", 1.6, MARINHO_L, afina=(1, 1))
            t.sombra_projetada("500,540* 640,540* 640,562* 568,566 500,562*", 0, 4)

    # --- camiseta ciano
    if not costas:
        with t.peca("530,396* 616,396* 604,470 596,566* 545,566* 548,470", CIANO, sombra=0):
            t.traco("541,408 556,424 570,428 586,423 602,407", 2.0, CIANO_L, afina=(0.5, 0.5))
            t.traco("541,413 556,429.6 570,433.6 586,428.6 602,412", 1.4, CIANO_L, afina=(0.3, 0.3))
            dobrinhas(t, ["556,520 563,526 573,526.4"], CIANO_L, 2.0)
            t.sombra_projetada("480,396* 645,396* 645,408* 562,414 480,408*", 0, 8, tom=(140, 150, 210), opac=0.8)

    # --- jaqueta aberta
    with junta(t, "braco_e"):
        mao_bloco(t, 498, 526, +1, rot=5)
    with junta(t, "braco_d"):
        mao_bloco(t, 641, 526, -1, rot=-5)
    if costas:
        with t.peca("512,398* 626,398* 622,480 622.6,563~4 569,567.6 515.6,563~4 516,480", MAG, sombra=7):
            t.traco("515,556 569,560.6 623,556", 1.6, MAG_L, afina=(1, 1))
            t.traco("569.4,436 570,500 569.4,556", 1.5, MAG_L, afina=(0.2, 0.8), opac=0.7)
            dobrinhas(t, ["516,488 525,494 536,493", "516,536 524,540.6 534,540", "622,484 613,491 602,491", "622,534 614,539.6 604,540"], MAG_L)
            t.sombra_projetada("480,396* 645,396* 645,408* 562,414 480,408*", 0, 7, opac=0.55)
        t.forma("522,398* 617,398* 612,420~4 590,428 569,430 549,428 527,420~4", clarear(MAG, 0.10), linha=2.4, sombra=4)
    else:
        _rafa_jaqueta(t)
    for lado in (-1, 1):
        with junta(t, BRACO[lado]), t.em(centro=(569.5, 0), espelha=lado > 0):
            _rafa_manga(t)


def _rafa_jaqueta(t):
    for lado, p in ((-1, "512,398* 540,398* 552,426 558,470 558.6,520 556.6,566~3 536,567 515.6,563~4 516,480"),
                    (1, "626,398* 606,398* 590,426 583,470 581.6,520 582.6,566~3 602,567 622.6,563~4 622,480")):
        with t.peca(p, MAG, sombra=6):
            if lado < 0:
                t.traco("548,404 557.4,430 562.4,470 563,520 561,568", 12, (200, 20, 176), afina=(1, 1), opac=0.55)
                t.traco("515,556 536,559.6 557,558", 1.6, MAG_L, afina=(1, 1))
                t.traco("523,520 531,517 543,516", 2.4, MAG_L, afina=(0.6, 0.6))
                dobrinhas(t, ["516,488 525,494 536,493", "516,536 524,540.6 534,540"], MAG_L)
            else:
                t.traco("581,558 602,559.6 623,556", 1.6, MAG_L, afina=(1, 1))
                t.traco("595,516 606,517 615,520", 2.4, MAG_L, afina=(0.6, 0.6))
                dobrinhas(t, ["622,484 613,491 602,491", "622,534 614,539.6 604,540"], MAG_L)
            t.sombra_projetada("480,396* 645,396* 645,408* 562,414 480,408*", 0, 7, opac=0.55)
    # zíper
    t.traco("550.6,428 556,470 556.4,520 554.6,562", 1.4, (255, 236, 250), afina=(0.6, 1), opac=0.9)
    t.traco("591.6,428 585.4,470 584,520 585,562", 1.4, (255, 236, 250), afina=(0.6, 1), opac=0.9)
    # golas
    t.forma("518,398* 541,398* 553,426~2 545,440~2 529,424 517,410", clarear(MAG, 0.10), linha=2.4, sombra=3)
    t.forma("622,398* 605,398* 590,426~2 598,440~2 612,424 622,410", clarear(MAG, 0.10), linha=2.4, sombra=3)


def _rafa_sorriso(t):
    t.traco("556,376 568,384.6 584,387 601,381.6 613,370", 3.0, LINHA, afina=(0.35, 0.5))
    t.traco("608.6,368 613.6,369 616.6,373.6", 2.2, LINHA, afina=(0.4, 0.4))
    t.traco("576,392.4 583,393.4 590,391.6", 1.6, PELE_LINHA, afina=(0.2, 0.2))


ROSTO_RAFA = Rosto(
    olhos=(Olho(ret(486, 303.5, 552.5, 353, 5), (540.6, 330, 10.4, 14), 1, "531,300 524,291.6 512,288.6 499,291.4 491,300", sobr_w=4.4, sobe=0.6),
           Olho(ret(554, 303.5, 621, 353, 5), (567, 330, 10.4, 14), -1, "555,300 561,292.6 569,290 577,293 582,301", sobr_w=4.4, sobe=0.6)),
    boca=(570, 378, 0.60, 0), cabeca="484,250~9 640,250~9 640,405~11 484,405~11", marca=(670, 278, 1.05), iris=VERMELHO_OLHO, cor_sobr=CASTANHO_L,
    normal=_rafa_sorriso, linha=2.6)


def rafa_cabeca(t, cara="normal", costas=False):
    # --- cabeça em cubo olhando para a esquerda
    with t.peca(ROSTO_RAFA.cabeca, PELE, linha=3.0, sombra=8):
        t.mancha("622,240* 650,240* 650,410* 622,410*", (206, 120, 100), 0.30, modo="mult")
        if not costas:
            bochecha(t, 536, 373, 11, 6.5)
            bochecha(t, 625, 366, 7, 6)
    if costas:
        with t.peca("483,244* 641,244* 641,380~2 634,389~1.5 626,379* 614,393~1.5 602,380* 590,395~1.5 577,381* 563,396~1.5 550,381* 537,394~1.5 524,380*"
                    " 512,392~1.5 500,379* 490,388~1.5 483,378~2", CABELO_CASTANHO, linha=2.6, sombra=9):
            _fios(t, ("500,268 502,320 499,362", "522,262 524,310 521,356", "546,262 547,330 545,372", "569,258 569,320 571,364", "592,262 591,330 594,370",
                      "614,262 613,316 616,360", "628,290 628,330 629,354", "534,330 535,354 533,378", "582,330 582,358 584,380"))
            t.sombra_projetada("470,240* 650,240* 650,250* 470,252*", 0, 6, opac=0.6)
    else:
        with t.peca("483,244* 641,244* 641.6,296~2 634,291* 629,295.6~2 617,287.6 604,285.6* 598,289.6~2 582,282.6 562,281* 552,286~2 536,281 520,282.4*"
                    " 512,287~2 500,284 482.4,288~2", CABELO_CASTANHO, linha=2.6, sombra=4):
            t.mancha("622,240* 650,240* 650,300* 622,300*", (20, 8, 40), 0.18)
            _fios(t, ("494,258 496,270 494,280", "512,262 512,272 510,281", "534,258 536,268 534,278", "556,262 556,270 555,279", "578,258 580,270 580,279",
                      "600,262 602,272 602,283", "616,264 618,274 618,284", "632,262 633,274 632,288"))
            t.sombra_projetada("470,240* 650,240* 650,250* 470,252*", 0, 4, opac=0.6)
        t.traco("621,326 630,322 640,318.6", 3.4, LINHA, afina=(1, 1))
        rosto(t, ROSTO_RAFA, cara, soltos=False)
    _rafa_coroa(t)
    if not costas:
        simbolos(t, ROSTO_RAFA, cara)


def _rafa_coroa(t):
    with t.peca("483,250~3 488,226 494,206 505,192~2.5 517,203 529,216 541,229* 553,218 565,206 577,195~2.5 584,208 588,219 592,232*"
                " 604,219 619,204 635,191~2.5 638,210 638.6,230 636.6,249~3 600,253.6 560,254.6 520,253.6",
                OURO, linha=3.0, sombra=5.5,
                grad=("reto", 0, 192, 0, 254, [(0, (255, 236, 110)), (0.5, OURO), (1, (250, 170, 20))])):
        t.traco("484,240.6 520,244 560,245 600,244 638,239.6", 2.0, OURO_L, afina=(1, 1))
        t.traco("488,246.6 520,249.4 556,250", 1.8, (255, 246, 180), afina=(0.2, 0.1))
        for a in ("503,200 497,212 493.6,227", "575,203 566,211 558,220", "631,199 621,209 611,219"):
            t.traco(a, 3.0, (255, 252, 214), afina=(0.2, 0.2), opac=0.9)
    joia(t, 510, 224.6, 9.4, 9.4, (236, 32, 40))
    joia(t, 571, 226, 9.4, 9, (52, 206, 62))
    joia(t, 619.6, 226.4, 9.4, 9.4, (236, 32, 40))


def _rafa_lado(t):
    """De perfil, olhando para a esquerda (é para lá que ele olha na folha)."""
    with t.em(-13, -3):
        tenis(t, 582, 658, -1, c=(44, 42, 50), sola=(196, 194, 206))
    tenis(t, 582, 658, -1)
    with t.peca("543,548* 603,548* 604,606 602,661~3 536,663~3 533,606 536,572", MARINHO, sombra=7):
        dobrinhas(t, ["534,600 544,607 557,607", "604,606 594,613 581,613", "535,632 545,637 557,636"], MARINHO_L)
        t.traco("568,562 566.6,606 568,652", 1.5, MARINHO_L, afina=(0.3, 1), opac=0.7)
        t.traco("535,652 568,654.6 603,652", 1.6, MARINHO_L, afina=(1, 1))
        t.sombra_projetada("500,540* 640,540* 640,562* 568,566 500,562*", 0, 4)
    with t.peca("536,398* 566,398* 562,470 564,565* 538,565* 535,520 530,470", CIANO, sombra=0):
        t.traco("535,412 546,424 556,428", 2.0, CIANO_L, afina=(0.8, 0.2))
        t.sombra_projetada("480,396* 645,396* 645,408* 562,414 480,408*", 0, 8, tom=(140, 150, 210), opac=0.8)
    with t.peca("548,398* 604,398* 609,450 610,520 606,563~4 580,567 546,565~3 543,520 541,470 543,428", MAG, sombra=6):
        t.traco("545.6,556 580,559.6 607,556", 1.6, MAG_L, afina=(1, 1))
        t.traco("556,517 551,528 551,540", 2.4, MAG_L, afina=(0.6, 0.6))
        dobrinhas(t, ["610,530 601,537 590,537", "544,498 553,504 562,504"], MAG_L)
        t.sombra_projetada("480,396* 645,396* 645,408* 562,414 480,408*", 0, 7, opac=0.55)
        t.sombra_projetada("557,412* 592,412* 593,470 590,530* 556,530* 555,470", 5, 3, opac=0.45)
    t.traco("549.6,428 547.4,470 549,520 551.6,562", 1.4, (255, 236, 250), afina=(0.6, 1), opac=0.9)
    mao_bloco(t, 573, 526, -1)
    with t.peca("574,406 586,411 592,430 594,470 591,518~3 590,529~4 557,529~4 556,518~3 554,470 555,430 562,411", MAG, sombra=6):
        t.traco("556,518 573,521.6 591,518", 1.8, MAG_L, afina=(1, 1))
        dobrinhas(t, ["594,466 585,473 574,473", "593,477 585,483 577,484"], MAG_L)
        t.sombra_projetada("520,392* 620,392* 620,414* 520,414*", 0, 5, opac=0.55)
    t.forma("542,398* 602,398* 603,414~4 588,420 566,421 556,436~2 546,420 541,408", clarear(MAG, 0.10), linha=2.4, sombra=3)

    # --- cabeça em cubo, com o cabelo descendo atrás
    with t.peca(ROSTO_RAFA.cabeca, PELE, linha=3.0, sombra=8):
        bochecha(t, 528, 372, 10, 6)
    with t.peca("483,244* 641,244* 641,378~2 633,388~1.5 624,378* 613,391~1.5 602,378* 592,388~1.5 584,372* 580,350 580,330 576,309~2 568,296 560,287* 552,291~2"
                " 536,283 520,283.4* 512,288~2 500,285 482.4,289~2", CABELO_CASTANHO, linha=2.6, sombra=6):
        _fios(t, ("494,258 496,270 494,280", "512,262 512,272 510,281", "534,258 536,268 534,278", "556,262 556,270 555,279", "580,262 582,300 586,340",
                  "598,262 599,320 597,362", "614,266 615,330 612,372", "629,262 630,320 632,366", "590,330 592,352 590,372"))
        t.sombra_projetada("470,240* 650,240* 650,250* 470,252*", 0, 4, opac=0.6)
    t.traco("639,320 590,325 540,328 521,328.6", 3.4, LINHA, afina=(1, 1))
    olho_quadrado(t, 481, 303.5, 522, 353)
    pupila(t, 497, 330, 9.4, 14, VERMELHO_OLHO)
    t.traco("487,298 493,290.6 502,288 511,291 517,299", 4.4, CASTANHO_L, afina=(0.35, 0.35))
    t.traco("483,381 494,381 504,376 510,366", 3.0, LINHA, afina=(0.9, 0.4))
    t.traco("505.6,364 510,363.6 514,367.6", 2.2, LINHA, afina=(0.4, 0.4))
    _rafa_coroa(t)


rafa = boneco(_rafa_corpo, rafa_cabeca, _rafa_lado, 569.5)


# ===================================================================== LCJUNIOR2
CABELO_LC = ("730,484 706,488 684,480 666,462 662,442 672,420 667,406* 654,400 640,388~2 660,385 680,379* 664,358 648,338 633,315~2 660,316 684,320*"
             " 675,298 668,280 660,258~2 690,262 722,276* 728,258 734,244 742,226~2 768,240 800,262* 812,246 826,234 838,216~2 850,238 862,262*"
             " 872,254 884,250 898,246~2 900,266 912,292* 922,288 934,284 948,278~2 946,300 942,330* 956,334 966,337 982,338~2 966,364 940,398*"
             " 950,402 958,405 972,410~2 954,424 930,434 900,430 820,440")
FRANJA_LC_LINHA = ("697,392 700,376 707,360* 712,357 722,352 731,343~1.5 729,334 731,325* 742,329 754,330 765,326~1.5 762,316 764,308*"
                   " 777,315 792,318 806,317~1.5 802,307 803,300* 818,308 834,312 849,312~1.5 845,303 846,298* 862,308 876,316 889,325~1.5"
                   " 889,316 891,310* 904,324 914,338 921,358")
FRANJA_LC = FRANJA_LC_LINHA + " 940,350* 930,280* 813,262* 700,280* 680,392*"


FRANJA_LC_CORTE = elipse(813.5, 404, 114.5, 114.5)
VERDE, VERDE_L = (74, 214, 58), (18, 118, 34)
TEAL, TEAL_L = (14, 136, 150), (6, 74, 92)
CAB_LC, CAB_LC_L, CAB_LC_B = (112, 56, 24), (58, 24, 8), (176, 104, 54)
CINZA_TENIS = (112, 112, 126)
GRAD_LC = ("reto", 0, 216, 0, 488, [(0, clarear(CAB_LC, 0.08)), (0.5, CAB_LC), (1, escurecer(CAB_LC, 0.10))])


def _riscos(t, lista, c, w=2.4, afina=(0.1, 0.7), opac=1.0):
    for a in lista:
        t.traco(a, w, c, afina=afina, opac=opac)


CABELO_LC_LADO = CABELO_LC[:CABELO_LC.index("922,288")] + "926,288 942,290 962,298~2 948,308 936,322 926,342* 900,400* 820,440"


def _lc_cabelo(t, forma=CABELO_LC):
    """Cabelo espetado atrás da cabeça (completei as pontas que estavam cortadas)."""
    with t.peca(forma, CAB_LC, linha=3.0, sombra=7, grad=GRAD_LC):
        _riscos(t, ("652,392 676,392 700,402", "646,322 676,336 704,362", "672,270 690,290 718,318", "748,238 758,262 772,290", "840,228 838,252 842,284",
                    "896,256 890,274 884,296", "676,446 690,458 712,466", "668,428 684,436 704,440"), CAB_LC_L)
        _riscos(t, ("940,288 924,306 912,322", "970,344 948,356 930,366") if forma is CABELO_LC else ("954,299 936,306 918,318",), CAB_LC_L)
        _riscos(t, ("690,268 706,276 722,292", "652,318 672,320 692,332", "750,236 772,250 790,270", "846,232 852,248 860,266"), CAB_LC_B, 3.0, (0.1, 0.1), 0.8)


def _bola_calca(t, dx=0.0, dy=0.0):
    """Pernas da família 'cabeça de bola' (LC e Léo usam a mesma calça e o mesmo tênis)."""
    with junta(t, "pernas"), t.em(dx, dy):
        tenis(t, 797, 666, -1, CINZA_TENIS, esc=0.80, linha=2.6)
        tenis(t, 843, 666, +1, CINZA_TENIS, esc=0.80, linha=2.6)
        with t.peca("773,570* 862,570* 862,600 864,668~3 825,670~3 821,626* 815,670~3 776,668~3 775,600", TEAL, linha=2.8, sombra=5):
            t.traco("820.4,592 820.8,608 821,627", 2.0, TEAL_L, afina=(1, 1))
            dobrinhas(t, ["821,626 811,620 799,619.6", "821,626 831,620 843,619.6", "815,646 806,650 795,648", "825,650 834,654 845,652"], TEAL_L)
            t.traco("776,660.6 796,662.4 815,661.4", 1.5, TEAL_L, afina=(1, 1))
            t.traco("825,661.4 844,662.6 864,660.6", 1.5, TEAL_L, afina=(1, 1))
            t.sombra_projetada("760,570* 880,570* 880,583* 818,588 760,583*", 0, 4)


def _bola_blusa(t, c, cl, dx=0.0, dy=0.0, pele=PELE, dobra=None):
    """Blusa de barra canelada com as duas mangas."""
    with t.em(dx, dy):
        with t.peca("777,496* 859,496* 862,540 862,581~4 818,587 773,581~4 775,540", c, linha=2.8, sombra=6):
            t.traco("773,572.4 818,577.4 862,572.4", 1.7, cl, afina=(1, 1))
            for x in range(780, 862, 7):
                t.traco(f"{x},575.6 {x},583.6", 1.4, cl, afina=(0.6, 0.6), opac=0.8)
            dobrinhas(t, ["862,548 851,555 838,556", "774,552 784,558 797,558.6"], cl)
            t.sombra_projetada("760,480* 880,480* 868,504 846,517 814,522.6 786,517 766,504", 0, 8, opac=0.6)
        with junta(t, "braco_e"):
            mao_redonda(t, 759.5, 600, +1, pele, rot=5, esc=0.92, dobra=dobra)
        with junta(t, "braco_d"):
            mao_redonda(t, 877, 600, -1, pele, rot=-5, esc=0.92, dobra=dobra)
        for lado in (-1, 1):
            with junta(t, BRACO[lado]), t.em(centro=(818, 0), espelha=lado > 0):
                with t.peca("781,498* 766,506 756,526 748,560 744.6,592~3 744.4,601~4 773,605~4 776,588 781,556 784,528", c, linha=2.8, sombra=5):
                    t.traco("745,592.6 758,597 775,597", 1.7, cl, afina=(1, 1))
                    for x in range(750, 776, 5):
                        t.traco(f"{x},596 {x - .6},604", 1.3, cl, afina=(0.6, 0.6), opac=0.8)
                    dobrinhas(t, ["782,548 773,555 763,555", "781,558 774,564 767,565"], cl)
                    t.sombra_projetada("740,488* 800,488* 800,506* 770,512 740,500*", 0, 6, opac=0.55)
        t.traco("786,513 800,521 818,524 836,521 850,513", 5.6, LINHA, afina=(1, 1))
        t.traco("786,513 800,521 818,524 836,521 850,513", 2.8, c, afina=(1, 1))


def _bola_lado(t, c, cl, pele=PELE, dobra=None):
    """Corpo de perfil da família 'cabeça de bola', olhando para a direita. O eixo é x = 818."""
    with t.em(10, -2.4):
        tenis(t, 806, 666, +1, escurecer(CINZA_TENIS, 0.22), (196, 194, 206), esc=0.80, linha=2.6)
    tenis(t, 806, 666, +1, CINZA_TENIS, esc=0.80, linha=2.6)
    with t.peca("788,570* 847,570* 848,612 846,668~3 790,670~3 787,612", TEAL, linha=2.8, sombra=6):
        dobrinhas(t, ["788,618 797,624 808,624", "848,612 839,618 827,618", "846,642 837,647 826,646"], TEAL_L)
        t.traco("818,584 819,622 817,660", 1.5, TEAL_L, afina=(0.3, 1), opac=0.7)
        t.traco("790,660.4 818,662.4 846,659.6", 1.5, TEAL_L, afina=(1, 1))
        t.sombra_projetada("760,570* 880,570* 880,583* 818,588 760,583*", 0, 4)
    with t.peca("792,496* 846,496* 851,530 852,581~4 818,587 784,581~4 785,530", c, linha=2.8, sombra=6):
        t.traco("784,572.4 818,577.4 852,572.4", 1.7, cl, afina=(1, 1))
        for x in range(790, 852, 7):
            t.traco(f"{x},575.6 {x},583.6", 1.4, cl, afina=(0.6, 0.6), opac=0.8)
        dobrinhas(t, ["852,546 842,553 831,554"], cl)
        t.sombra_projetada("740,480* 900,480* 880,506 850,518 814,522.6 780,518 750,504", 0, 8, opac=0.6)
        t.sombra_projetada("801,500* 834,500* 834,560 831,604* 804,604* 801,560", 5, 3, opac=0.45)
    mao_redonda(t, 817, 600, +1, pele, esc=0.92, dobra=dobra)
    with t.peca("817,502 828,508 833,528 834,560 831.6,592~3 831,602~4 803,602~4 802.4,592~3 800,560 801,528 806,508", c, linha=2.8, sombra=5):
        t.traco("802,592 817,595.6 832,592", 1.7, cl, afina=(1, 1))
        for x in range(807, 832, 5):
            t.traco(f"{x},595 {x},602", 1.3, cl, afina=(0.6, 0.6), opac=0.8)
        dobrinhas(t, ["800,552 808,558 818,558", "801,562 808,567 815,568"], cl)
        t.sombra_projetada("760,480* 880,480* 880,506 850,516 814,520 780,516 760,506", 0, 6, opac=0.55)
    t.traco("795,513 806,520 819,522.6 832,520 844,513", 5.6, LINHA, afina=(1, 1))
    t.traco("795,513 806,520 819,522.6 832,520 844,513", 2.8, c, afina=(1, 1))


def _olho_bola(t, cx, cy, rx, ry, sobra=9):
    """Branco do olho redondo, com a sombra da testa."""
    with t.peca(elipse(cx, cy, rx, ry), BRANCO_OLHO, linha=3.0, sombra=0, vivo=0.12, grad=False):
        t.mancha(ler(elipse(cx, cy, rx * 1.1, ry * 1.1)) + elipse(cx + 1, cy + sobra, rx * 1.02, ry * 1.02), (196, 200, 226), 0.85, macio=0.6, regra=1)


def _lc_sorriso(t):
    t.traco("760,458 770,474 787,485 806,487.6 824,482", 3.4, LINHA, afina=(0.5, 0.3))
    t.traco("754.6,461 759.6,456.6 765.6,456.6", 2.4, LINHA, afina=(0.4, 0.4))
    t.traco("786,494.6 795,496.4 804,495.4", 1.8, PELE_LINHA, afina=(0.2, 0.2))


ROSTO_LC = Rosto(
    olhos=(Olho(elipse(886, 389, 38.4, 56.6), (868.6, 392, 9.6, 18, -4), -1, "858,328 865,320.6 875,319.4 887,326", sobr_w=5.0, sobr_afina=(0.3, 0.3), sobe=0.3, desce=0.75),
           Olho(elipse(813, 397, 42, 57), (840, 394, 10.6, 17.6, -6), 1, "836,347 816,334 798,328 782,331", sobr_w=6.0, sobr_afina=(0.9, 0.2), sobe=0.3,
                desce=0.35, mansa="836,336 820,327 803,326 786,333")),
    boca=(806, 478, 0.68, 4), cabeca=FRANJA_LC_CORTE, marca=(994, 300, 1.35), cor_sobr=CAB_LC_L, lagrimas=((770, 456), (908, 452)), normal=_lc_sorriso)


def lc_cabeca(t, cara="normal", costas=False, cabelo=True):
    if cabelo:
        _lc_cabelo(t)
    if costas:
        # a bola inteira coberta de cabelo; só a nuca aparece
        with t.peca(FRANJA_LC_CORTE, PELE, linha=3.2, sombra=24, grad=False):
            pass
        nuca = ("700,436* 715,456 730,471~1.5 738,465 746,457* 754,474 765,490~1.5 772,481 780,470* 789,487 802,501~1.5 810,489 817,477* 827,491 841,502~1.5"
                " 847,489 853,477* 862,485 876,489~1.5 881,476 886,464* 893,466 902,466~1.5 907,454 911,444* 918,440 926,434")
        with t.recorte(t.m_forma(CABELO_LC).ou(t.m_forma(FRANJA_LC_CORTE))):
            t.mancha(nuca + " 960,400* 940,300* 820,262* 690,300* 660,420*", CAB_LC, grad=GRAD_LC)
            _riscos(t, ("740,320 730,372 744,440", "776,306 768,370 776,446", "812,300 812,372 810,450", "850,308 858,372 850,440", "886,324 896,372 884,430",
                        "758,420 760,450 768,474", "830,420 830,452 834,472"), CAB_LC_L, afina=(0.2, 0.2))
            _riscos(t, ("722,338 744,308 776,292", "744,360 762,334 786,320"), CAB_LC_B, 3.0, (0.1, 0.1), 0.8)
        with t.recorte(FRANJA_LC_CORTE):
            t.traco(nuca, 2.8, LINHA, afina=(1, 1))
        return
    # --- cabeça de bola
    with t.peca(FRANJA_LC_CORTE, PELE, linha=3.2, sombra=24, grad=False):
        bochecha(t, 758, 444, 17, 10)
        t.mancha(elipse(752, 352, 24, 15, -40), (255, 255, 255), 0.25, macio=6)
        t.sombra_projetada(FRANJA_LC, 2, 6, opac=0.8, tom=(214, 140, 120))
        simbolos(t, ROSTO_LC, cara, atras=True)
    # franja que nasce do cabelo de trás (sem linha separando os dois)
    with t.recorte(t.m_forma(CABELO_LC).ou(t.m_forma(FRANJA_LC_CORTE))):
        t.mancha(FRANJA_LC, CAB_LC, grad=GRAD_LC)
        _riscos(t, ("722,322 736,306 756,292", "766,312 776,296 792,284", "812,304 814,290 820,278", "854,302 850,288 850,276", "892,306 884,292 878,280"),
                CAB_LC_L, afina=(0.8, 0.1))
        t.traco("722,300 744,284 772,274", 3.0, CAB_LC_B, afina=(0.1, 0.1), opac=0.8)
    t.traco(FRANJA_LC_LINHA, 2.8, LINHA, afina=(0.8, 0.8))
    # --- olhos (o da frente encosta no de trás, como no original), sobrancelhas e sorriso
    rosto(t, ROSTO_LC, cara, sombra=False)
    if CARAS[cara].sobr[0] <= 0:  # testa franzida
        t.traco("838.6,331 837,338 838,345", 2.0, PELE_LINHA, afina=(0.2, 0.8))


def _lc_corpo(t, costas=False):
    if not costas:
        with junta(t, "cabeca"):
            _lc_cabelo(t)
    _bola_calca(t)
    _bola_blusa(t, VERDE, VERDE_L)
    if costas:
        with junta(t, "cabeca"):
            _lc_cabelo(t)


def _lc_lado(t):
    """De perfil, olhando para a direita."""
    _bola_lado(t, VERDE, VERDE_L)
    _lc_cabelo(t, CABELO_LC_LADO)
    with t.peca(FRANJA_LC_CORTE, PELE, linha=3.2, sombra=24, grad=False):
        bochecha(t, 850, 450, 16, 10)
    linha = ("742,494* 752,478 758,470~1.5 768,476 776,484~1.5 782,464 790,452~1.5 800,458 808,466~1.5 806,444 808,424~1.5 818,426 828,430~1.5 820,404 816,380 820,360"
             " 830,364 840,371~1.5 838,352 842,338* 856,346 868,356~1.5 868,342 872,330* 886,338 898,349~1.5 898,336 902,326* 912,334 922,346*")
    pelo = linha + " 960,350* 930,270* 813,262* 690,290* 670,420* 700,500*"
    with t.recorte(FRANJA_LC_CORTE):
        t.sombra_projetada(pelo, 3, 6, opac=0.8, tom=(214, 140, 120))
    with t.recorte(t.m_forma(CABELO_LC_LADO).ou(t.m_forma(FRANJA_LC_CORTE))):
        t.mancha(pelo, CAB_LC, grad=GRAD_LC)
        _riscos(t, ("728,330 744,308 768,292", "772,322 784,302 802,288", "816,316 820,298 828,284", "858,312 856,296 856,282", "892,312 884,296 878,282"),
                CAB_LC_L, afina=(0.8, 0.1))
        _riscos(t, ("712,360 716,410 740,456", "744,346 742,400 762,446", "776,350 774,396 786,430"), CAB_LC_L, afina=(0.2, 0.2))
        t.traco("722,300 744,284 772,274", 3.0, CAB_LC_B, afina=(0.1, 0.1), opac=0.8)
    with t.recorte(FRANJA_LC_CORTE):
        t.traco(linha, 2.8, LINHA, afina=(1, 0.8))
        _olho_bola(t, 894, 394, 27, 54)
        t.traco(arco(813.5, 404, 114.5, 114.5, -36, 30), 6.4, LINHA, afina=(1, 1))
    pupila_preta(t, 903, 394, 8.6, 17.4, -4)
    t.traco("872,336 881,327 892,325.6 902,331", 5.6, CAB_LC_L, afina=(0.3, 0.3))
    t.traco("907,470 893,475.6 878,472.6 866,461", 3.4, LINHA, afina=(0.9, 0.4))
    t.traco("861,463.6 865.6,458.6 871.6,458.6", 2.4, LINHA, afina=(0.4, 0.4))


lcjunior = boneco(_lc_corpo, lambda t, cara, costas: lc_cabeca(t, cara, costas, cabelo=False), _lc_lado, 818)


# =========================================================================== LÉO
CINZA, CINZA_L = (142, 144, 156), (74, 74, 90)
CAB_LEO, CAB_LEO_L, CAB_LEO_B = (52, 48, 60), (22, 18, 28), (176, 178, 220)
BOLA_LEO = elipse(1111, 404, 115, 115)
TOM_LEO = (196, 146, 150)


def _leo_boca(t):
    t.traco("1100,482 1114,496 1132,502 1150,496.6 1164,483 1171,468", 3.4, LINHA, afina=(0.3, 0.5))
    t.traco("1165,467 1171.4,466.4 1177,470.4", 2.4, LINHA, afina=(0.4, 0.4))
    t.traco("1124,509 1133,510.6 1142,508.4", 1.8, PELE_ESCURA_LINHA, afina=(0.2, 0.2))


ROSTO_LEO = Rosto(
    olhos=(Olho(elipse(1050, 424.6, 38), (1070, 425, 9.6, 11.6), 1, "1080,387 1068,378 1055,378.6 1046,386", sobr_w=5.4, sobr_afina=(0.4, 0.3), sobe=0.4),
           Olho(elipse(1118.4, 421.6, 38.6), (1092.4, 424, 9.2, 11.2), -1, "1091,394 1106,385 1121,379 1138,374.6", sobr_w=6.2, sobr_afina=(0.9, 0.2), sobe=0.4,
                desce=0.35, mansa="1096,383 1108,376 1122,375 1138,381")),
    boca=(1118, 486, 0.62, -4), cabeca=BOLA_LEO, marca=(1246, 324, 1.3), pele=PELE_ESCURA, pele_linha=PELE_ESCURA_LINHA, cor_sobr=CAB_LEO_L, normal=_leo_boca)


def _leo_brilho(t):
    """Reflexo do cabelo."""
    t.mancha("1028,336* 1040,318 1060,304.6 1086,297.6* 1088,304 1072,310 1054,322 1041,340*", CAB_LEO_B, 0.55, macio=0.2)
    t.mancha("1093,296* 1106,295 1118,295.6* 1117,301 1105,301.4 1095,302.4*", CAB_LEO_B, 0.55, macio=0.2)


def leo_cabeca(t, cara="normal", costas=False):
    # --- cabeça de bola com franja em zigue-zague
    if costas:
        with t.peca(BOLA_LEO, PELE_ESCURA, linha=3.2, sombra=24, grad=False, tom=TOM_LEO):
            with t.peca("980,440* 1000,448 1012,464~2 1022,456 1030,452* 1042,470 1052,488~2 1062,478 1072,472* 1084,486 1096,500~2 1106,488 1114,480* 1126,488 1140,500~2"
                        " 1148,486 1154,474* 1168,478 1182,486~2 1188,468 1194,454* 1206,456 1220,462~2 1240,440* 1240,270* 980,270*", CAB_LEO, linha=2.8, sombra=0):
                _riscos(t, ("1030,340 1020,390 1032,436", "1066,316 1056,390 1066,456", "1110,306 1110,390 1108,464", "1152,316 1162,390 1150,456", "1188,342 1200,390 1188,436"),
                        CAB_LEO_L, 2.6, (0.2, 0.2))
                _leo_brilho(t)
        return
    with t.peca(BOLA_LEO, PELE_ESCURA, linha=3.2, sombra=24, grad=False, tom=TOM_LEO):
        bochecha(t, 1178, 452, 16, 10, (210, 70, 50), 0.32)
        t.sombra_projetada("990,280* 1230,280* 1230,386* 1211,397* 1182,356* 1165,373* 1136,345* 1125,367* 1085,345* 1078,372* 1043,357* 1036,379* 990,356*",
                           2, 7, opac=0.75, tom=(190, 140, 140))
        with t.peca("980,352* 1003,363 1022,373 1037,380~2 1039,369 1043,357* 1060,363 1079,373~2 1081,358 1085,345* 1104,355 1126,368~2 1129,357 1136,345*"
                    " 1150,358 1165,374~2 1171,364 1182,356* 1195,377 1211,398~2 1220,390 1240,378* 1240,270* 980,270*", CAB_LEO, linha=2.8, sombra=0):
            _riscos(t, ("1012,356 1024,346 1036,332", "1050,350 1056,336 1066,322", "1096,340 1098,326 1104,312", "1146,344 1144,330 1138,316", "1190,354 1184,338 1174,324"),
                    CAB_LEO_L, 2.6, (0.8, 0.1))
            _leo_brilho(t)
    rosto(t, ROSTO_LEO, cara)
    if CARAS[cara].sobr[0] <= 0:  # testa franzida
        t.traco("1090,379 1088.6,386 1089.6,393", 2.0, PELE_ESCURA_LINHA, afina=(0.2, 0.8))


def _leo_corpo(t, costas=False):
    _bola_calca(t, 306, -2)
    _bola_blusa(t, CINZA, CINZA_L, 306, 2, PELE_ESCURA, PELE_ESCURA_LINHA)


def _leo_lado(t):
    """De perfil, olhando para a esquerda (é para lá que ele olha na folha)."""
    with t.em(306, 0, centro=(818, 0), espelha=True):
        _bola_lado(t, CINZA, CINZA_L, PELE_ESCURA, PELE_ESCURA_LINHA)
    with t.peca(BOLA_LEO, PELE_ESCURA, linha=3.2, sombra=24, grad=False, tom=TOM_LEO):
        bochecha(t, 1076, 462, 15, 9, (210, 70, 50), 0.32)
        pelo = ("980,352* 1003,363 1020,375~2 1024,364 1030,354* 1046,362 1064,374~2 1067,360 1072,348* 1090,360 1108,376~2 1110,392 1108,412~2 1119,409 1130,404*"
                " 1130,424 1134,446~2 1144,440 1154,432* 1160,450 1170,470~2 1178,461 1186,450* 1194,462 1204,472~2 1240,440* 1240,270* 980,270*")
        t.sombra_projetada(pelo, -1, 7, opac=0.75, tom=(190, 140, 140))
        with t.peca(pelo, CAB_LEO, linha=2.8, sombra=0):
            _riscos(t, ("1006,354 1018,344 1030,330", "1044,350 1050,336 1060,322", "1086,346 1088,330 1094,314"), CAB_LEO_L, 2.6, (0.8, 0.1))
            _riscos(t, ("1128,330 1134,370 1130,398", "1158,330 1166,380 1156,424", "1186,346 1194,390 1186,436"), CAB_LEO_L, 2.6, (0.2, 0.2))
            _leo_brilho(t)
    with t.recorte(BOLA_LEO):
        _olho_bola(t, 1026, 424, 25, 37, 7)
        t.traco(arco(1111, 404, 115, 115, 150, 200), 6.4, LINHA, afina=(1, 1))
    pupila_preta(t, 1015, 425, 8.0, 11.4)
    t.traco("1012,386 1020,378.6 1031,377.4 1043,384", 5.6, CAB_LEO_L, afina=(0.3, 0.3))
    t.traco("1021,474 1036,480 1051,477 1063,464", 3.4, LINHA, afina=(0.9, 0.4))
    t.traco("1058,461.6 1063.6,461.6 1068,466.6", 2.4, LINHA, afina=(0.4, 0.4))


leo = boneco(_leo_corpo, leo_cabeca, _leo_lado, 1124)
