"""Os capangas dos vilões: os minis (os pequenos do Amongo) e o robô do mal do laboratório.

Os dois são desenhados com os pés em (0, 0). O mini tem 134 de altura e o robô, 372.
"""
from .comum import *  # noqa: F401,F403
from .viloes import ACO, ACO_L, _garra, _rebites, _tentaculo, sobe_pes

CORES_MINI = {"vermelho": (232, 44, 48), "verde": (46, 178, 74), "roxo": (138, 66, 226), "rosa": (246, 92, 176),
              "amarelo": (250, 204, 40), "branco": (236, 238, 248), "azul": (44, 96, 232), "limão": (140, 226, 62)}
ACO_E = (84, 88, 112)
VERDE_LAB = (70, 236, 130)
CORPO_MINI = ("-44,-58 -41,-86 -24,-106 4,-112 32,-105 48,-84 50,-56 49,-30 46,-10 38,0 22,2 12,-4 9,-15~3 -1,-15~3"
              " -4,-4 -14,2 -30,0 -39,-10 -43,-30")
PES_MINI = (("-4,-4", "-14,2", "-30,0", "-39,-10"), ("46,-10", "38,0", "22,2", "12,-4"))


def _olhinho(t, x, y, lado):
    with t.em(x, y, espelha=lado < 0):
        t.mancha("-10,-13* 10,2* 9,10 2,14 -6,12 -10,4", LINHA)
        t.mancha(elipse(-2, 3, 3.6, 4.4), (255, 60, 50))
        t.mancha(elipse(-3.2, 1, 1.4, 1.7), (255, 255, 255), 0.95)


def mini(t, cor=CORES_MINI["vermelho"], garras=True):
    """Um mini: pequeno, redondo, de antena, e sempre com cara de quem vai aprontar."""
    l_ = escurecer(cor, 0.42)
    # antena de controle do laboratório
    t.traco("4,-108 6,-120 3,-130", 5.4, afina=(1, 1))
    t.traco("4,-108 6,-120 3,-130", 2.2, (170, 174, 192), afina=(1, 1))
    luz_ = elipse(3, -133, 6.4)
    t.forma(luz_, (255, 58, 50), linha=2.6, sombra=2.4, grad=False)
    t.mancha(elipse(1, -135, 1.9), (255, 255, 255), 0.95)
    # mochila
    with t.peca("-60,-76~8 -34,-78 -34,-24 -58,-26~8 -61,-50", cor, linha=3.0, sombra=5):
        t.traco("-60,-58 -46,-57 -34,-57", 2.2, l_, afina=(1, 1))
    if garras:  # bracinho de trás, levantado
        with junta(t, "braco_d"):
            t.forma("40,-66 50,-78 62,-84 70,-78 68,-66 58,-56 46,-50", escurecer(cor, 0.10), linha=3.0, sombra=4)
    with t.peca(sobe_pes(CORPO_MINI, PES_MINI, (t.pose or {}).get("pes", (0, 0))), cor, linha=3.0, sombra=9):
        t.traco("-35,-84 -26,-97 -10,-105", 4.0, clarear(cor, 0.55), afina=(0.2, 0.2), opac=0.9)
        t.traco("-42,-20 -20,-16 -2,-19", 2.0, l_, afina=(1, 0.8))
        t.traco("9,-18 28,-16 48,-20", 2.0, l_, afina=(0.8, 1))
        t.sombra_projetada(elipse(10, -72, 38, 27), 0, 6, opac=0.5)
    if garras:  # bracinho da frente
        with junta(t, "braco_e"):
            with t.peca("-30,-46 -38,-34 -36,-22 -26,-17 -15,-20 -10,-31 -14,-43", cor, linha=2.8, sombra=4):
                t.traco("-22,-19 -22,-25 -19,-29", 2.0, l_, afina=(1, 0.2))
                t.traco("-13,-24 -18,-26 -20,-29", 2.0, l_, afina=(1, 0.2))
    # visor
    visor = elipse(11, -73, 34, 24, 3)
    m = t.m_forma(visor).engorda(4 * t.k)
    t.pintar(m.engorda(2.4 * t.k), LINHA)
    t.pintar(m, escurecer(cor, 0.26))
    with t.peca(visor, (40, 184, 255), linha=2.6, sombra=6, grad=("reto", -10, -96, 24, -48, [(0, (130, 226, 255)), (0.45, (40, 184, 255)), (1, (14, 120, 226))])):
        t.mancha("-18,-74* -13,-86 -2,-93* 3,-91* -8,-83 -13,-72*", (255, 255, 255), 0.75, macio=0.2)
        _olhinho(t, 2, -79, 1)
        _olhinho(t, 27, -79, -1)
        with t.peca("-6,-64* 14,-58 36,-65* 33,-54 16,-48 0,-52", (255, 255, 255), linha=2.4, sombra=0, grad=False):
            t.traco("-6,-64* 0,-52* 6,-61* 12,-50* 18,-60* 24,-51* 29,-62* 34,-54*", 2.0, afina=(1, 1))


def robo(t, dy=0.0):
    """O robô do mal: montado no laboratório, com o frasco verde no peito e a cúpula na cabeça."""
    # escapamentos nas costas
    for s in (-1, 1):
        with t.em(centro=(0, 0), espelha=s < 0):
            t.forma("52,-286~4 78,-290~4 82,-214* 54,-214*", ACO_E, linha=3.2, sombra=6)
            t.forma("48,-296~4 82,-300~4 83,-284~4 49,-281~4", (236, 66, 60), linha=3.2, sombra=4)
    # braços de mangueira
    with junta(t, "braco_e"):
        _tentaculo(t, "-84,-214 -128,-222 -160,-196 -164,-150", 30, 23)
    with junta(t, "braco_d"):
        _tentaculo(t, "84,-214 128,-226 164,-254 174,-304", 30, 23)
    # pernas: pistão, joelho e bota
    for s in (-1, 1):
        with junta(t, PERNA[s]), t.em(espelha=s < 0):
            t.forma(ret(27, -104, 51, -28, 4), ACO_E, linha=3.2, sombra=5)
            t.traco("33,-92 33,-66", 3.0, (214, 220, 236), afina=(0.4, 0.4), opac=0.7)
            t.forma(elipse(40, -66, 18), ACO, linha=3.2, sombra=6)
            t.forma(elipse(40, -66, 7), ACO_E, linha=2.4, sombra=0)
            with t.peca("16,0* 14,-22 24,-40 44,-44 66,-36 82,-18 84,0*", ACO, linha=3.4, sombra=8):
                t.mancha("8,-9* 92,-9* 92,2* 8,2*", ACO_E)
                t.traco("8,-9 92,-9", 2.6, afina=(1, 1))
                t.traco("26,-32 40,-37 54,-34", 3.0, (232, 236, 246), afina=(0.2, 0.2), opac=0.8)
    # quadril com as listras de perigo
    with t.peca("-58,-124~6 58,-124~6 48,-92~8 -48,-92~8", (255, 206, 40), linha=3.4, sombra=5):
        for x in range(-84, 90, 26):
            t.mancha(f"{x + 12},-126* {x + 25},-126* {x + 9},-90* {x - 4},-90*", (46, 42, 62))
    # tronco
    tronco = "-104,-244~18 104,-244~18 92,-190 66,-118~10 -66,-118~10 -92,-190"
    with t.peca(tronco, ACO, linha=3.8, sombra=15):
        t.traco("-92,-222 -84,-234 -56,-236", 4.6, (232, 236, 246), afina=(0.2, 0.2), opac=0.85)
        for a in ("-58,-250 -52,-190 -40,-112", "58,-250 52,-190 40,-112"):
            t.traco(a, 2.4, ACO_L, afina=(1, 1))
        t.traco("-110,-214 -76,-211 -55,-211", 2.4, ACO_L, afina=(1, 1))
        t.traco("110,-214 76,-211 55,-211", 2.4, ACO_L, afina=(1, 1))
        _rebites(t, [(s * x, y) for s in (-1, 1) for x, y in ((74, -228), (90, -228), (66, -196), (59, -160), (50, -132))])
        t.sombra_projetada("-84,-300* 84,-300* 72,-250* -72,-250*", 0, 14, opac=0.6)
    # vidro do peito, com o líquido verde do laboratório
    cx, cy, rr = 0, -180, 37
    luz_ = t.m_forma(elipse(cx, cy, 74))
    t.pintar(luz_, (120, 255, 170), 0.55, "tela", grad=("redondo", cx, cy, 30, 74, [(0, (120, 255, 170, 1)), (1, (120, 255, 170, 0))]))
    t.forma(elipse(cx, cy, rr + 9), ACO_E, linha=3.2, sombra=6)
    for i in range(8):
        a = i * 45 + 22.5
        with t.em(cx, cy, rot=a):
            t.mancha(elipse(rr + 4.4, 0, 2.2), (206, 212, 228))
    with t.peca(elipse(cx, cy, rr), (26, 34, 54), linha=2.8, sombra=0):
        t.mancha(f"-60,{cy - 4}* -26,{cy - 9} 0,{cy - 2} 26,{cy - 8} 60,{cy - 4}* 60,-120* -60,-120*", VERDE_LAB,
                 grad=("reto", 0, cy - 8, 0, cy + rr, [(0, (170, 255, 190)), (1, (24, 196, 100))]))
        for x, y, r in ((-14, 10, 4.4), (8, 4, 3.0), (17, 17, 4.0), (-2, 22, 3.2)):
            t.mancha(elipse(cx + x, cy + y, r), (224, 255, 232), 0.95)
        t.mancha(f"-27,{cy - 8}* -22,{cy - 22} -10,{cy - 29}* -5,{cy - 26}* -16,{cy - 18} -20,{cy - 6}*", (255, 255, 255), 0.8, macio=0.2)
    # ombreiras
    for s in (-1, 1):
        with t.em(espelha=s < 0):
            with t.peca("70,-216* 66,-240 80,-262 104,-266 126,-250 132,-222 124,-204*", ACO, linha=3.6, sombra=9):
                t.traco("80,-246 92,-257 106,-258", 3.6, (232, 236, 246), afina=(0.2, 0.2), opac=0.85)
                _rebites(t, ((82, -224), (100, -219), (117, -219)))
    # garras
    with junta(t, "braco_e"):
        _garra(t, -164, -132, 96, 0.92)
    with junta(t, "braco_d"):
        _garra(t, 176, -322, -80, 0.92)
    # pescoço
    t.forma(ret(-24, -268, 24, -238, 5), ACO_E, linha=3.2, sombra=4)
    # cabeça: a cúpula do laboratório, com cara de poucos amigos
    with junta(t, "cabeca"):
        t.traco("0,-352 0,-372", 6.4, afina=(1, 1))
        t.traco("0,-352 0,-372", 2.8, (190, 196, 214), afina=(1, 1))
        t.forma(elipse(0, -378, 8.4), (255, 58, 50), linha=3.0, sombra=3, grad=False)
        t.mancha(elipse(-2.6, -381, 2.4), (255, 255, 255), 0.95)
        cabeca = "-66,-262~10 -72,-296 -62,-332 -34,-354 0,-360 34,-354 62,-332 72,-296 66,-262~10 40,-252 0,-249 -40,-252"
        with t.peca(cabeca, ACO, linha=3.8, sombra=13):
            t.traco("-56,-318 -44,-338 -20,-349", 5.0, (232, 236, 246), afina=(0.2, 0.2), opac=0.9)
            t.traco("0,-366 0,-340 0,-326", 2.4, ACO_L, afina=(1, 1))
            _rebites(t, [(s * x, y) for s in (-1, 1) for x, y in ((60, -272), (52, -334))])
            visor = "-60,-320~6 -30,-322 0,-306* 30,-322 60,-320~6 58,-290~8 30,-285 0,-287 -30,-285 -58,-290~8"
            with t.peca(visor, (36, 24, 44), linha=3.0, sombra=0):
                for s in (-1, 1):
                    with t.em(espelha=s < 0):
                        olho = "10,-300* 46,-315* 47,-298 38,-291 20,-291"
                        m = t.m_forma(olho)
                        t.pintar(m.engorda(4 * t.k).desfoca(5 * t.k), (255, 40, 30), 0.9, "tela")
                        t.pintar(m, (255, 52, 44), grad=("reto", 0, -314, 0, -290, [(0, (255, 40, 40)), (1, (255, 170, 90))]))
                        t.mancha(elipse(34, -304, 4.6, 3.4), (255, 246, 220), 0.95)
            # boca de grade, em zigue-zague
            with t.peca("-40,-279~4 40,-279~4 34,-258~5 -34,-258~5", (236, 240, 250), linha=2.8, sombra=0, grad=False):
                t.traco("-42,-272* -32,-262* -22,-275* -11,-261* 0,-275* 11,-261* 22,-275* 32,-262* 42,-272*", 2.6, afina=(1, 1))
