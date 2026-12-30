"""Heróis mutantes, fiéis à folha do DANICRAFT2000.

Na folha, os cinco têm o mesmo corpo: mão na cintura, um rolo de papel na outra mão e os pés
em meia-lua. O que muda é a cor, as orelhas, o cabelo do LCJUNIOR2 e, no LÉO, a crista, o bico
e os pés. As linhas foram refeitas do zero em cima das medidas da folha (1 unidade = 1 pixel).
"""
from dataclasses import dataclass
from typing import Callable, Optional

from .caras import CEU_BOCA, LINGUA, Olho, Rosto, rosto
from .comum import *  # noqa: F401,F403

L = 2.6  # espessura da linha

# ----------------------------------------------------------- contorno da cabeça
# sentido do relógio: começa no topete, passa pela testa, pelo focinho, pelo queixo e volta pela orelha
TOPETE = " 62,47.6 70,39.4 81.4,30.4~.4 76.4,38 73,45.2* 80,41.2"
TESTA = " 90,36.6 100,33 110,31.2 120,30.8 130,32 140,34.6 150,39 160,47 168,57 174.4,68 178.6,80 181.4,94 183,118.6*"
QUEIXO = (" 190,117 198,116.8 205,120 210,127 211.4,134 210,142 205.6,150.4 199,157.6 190,165 180,171.6 168,178 155,183 142,186.2 130,187.4"
          " 117,186.8 107,184.4 97,180.6 86,173.6 75,164")
SEM_TOPETE = " 62,56.6 69,48.4 76.6,41.4 82.4,38* 86,38.6"
SEM_ORELHA = " 65.4,153 58,140.4 52.8,126 50.4,111 50.2,96 52,80 56.6,65" + SEM_TOPETE


@dataclass(frozen=True)
class Bicho:
    cor: tuple
    dobra: tuple  # cor das linhas de dentro
    orelha: str = ""  # orelha da esquerda da tela, da junta de baixo até a de cima
    topete: bool = True  # tem os fiozinhos no alto da cabeça?
    juntas: tuple = ()  # risquinhos onde a orelha encontra a cabeça
    atras: Optional[Callable] = None  # o que fica atrás da cabeça: orelha da direita, cabelo, crista
    por_cima: Optional[Callable] = None  # detalhes por cima da cabeça
    barriga: Optional[tuple] = None
    pe: Optional[tuple] = None
    garras: bool = False
    bico: bool = False
    canino: bool = False
    lado: Optional[Callable] = None  # orelha e cabelo de perfil
    lado_atras: Optional[Callable] = None

    @property
    def cabeca(self):
        if not self.orelha:
            return SEM_ORELHA + TESTA + QUEIXO
        return self.orelha + (TOPETE if self.topete else SEM_TOPETE) + TESTA + QUEIXO


def _aberta(t, forma, linha, c, w=L, sombra=6.0, ponta=9.0, afina=(0.25, 0.25), embaixo=False, grad=None):
    """Peça que nasce de outra da mesma cor: pinta tudo, mas a linha não fecha na junta.
    embaixo=True: a sombra fica só na beirada de baixo."""
    with t.peca(forma, c, linha=0, sombra=0 if embaixo else sombra, grad=grad) as m:
        if embaixo:
            sobe = -sombra * t.k
            t.pintar(m.menos(m.desloca(0, sobe).ou(m.desloca(1.5 * t.k, sobe))).desfoca(0.2 * t.k), tom_sombra(c), 0.92, "mult")
    t.traco(linha, w, afina=afina, vivo=0.2, ponta=ponta)


# ----------------------------------------------------------------------- corpo
PERNA_E = ("100,258* 113,258* 113.4,300 115.6,340 117,372.4~1.6 116,375.6~1.6 90,377 60,378 35,378 22,376.6~3 19.4,369 18.6,360 20.6,349 28,336 40,324.4"
           " 54,317.4 69,315.6 84,318.2 95.5,323.2* 96.6,290 98,258*")
PERNA_D = ("111.6,258* 122,258* 126,283 130,308 133,329* 142,322 155,315.8 168,313.8 182,315.8 195,322 206,333.6 212.4,347 213.2,359 210.4,369.6 206.6,375.2~3"
           " 190,374.8 150,374 117,373* 115.6,340 113.4,300")
TRONCO = "116,178* 143,178* 144.8,196 146,208 145.6,222 142.8,240 136.4,254 127,263.8 118,269.2 109,272 101,271 93,262 92,246 98,230 104,216 107,204 110,192"
BRACO_E = ("117,191* 113,184 107,181.4 98,181.8 85,186 72,191 65,197 63,203.4 65,209.6 72,216 82,222 91,227.4* 87.6,234 84,243 81.6,253.4* 78,245 71,238.5"
           " 63.5,234.6 57,235.6 53.4,240.6 55,247.4 61,255.5 70,262 83,266.4 93,266 103,262.6 111,256.4 117,248 120.5,239 120.6,230 117.5,223 112,217.6"
           " 105,213.8 93,208 85,203 81,200.2* 92,198.4 101,197 109,196.8 115,198")
DEDOS_E = "53.4,241* 51.2,234 54,228.6 60,225.4 68,223.8 76,226 84,231.6 89.4,235.4* 84,250* 70,244*"
BRACO_D = ("140,181* 146,186.4 150.6,193 155.4,206 160.6,219.8* 172,217 187,212.8* 188.8,204 192.8,195.4 198.6,189.6 204.4,188 209.4,191.4 212,199"
           " 211.4,207.6 208,214.6 202.6,218.2 199.6,224 194,232* 178,235.6 165,238.4 155,238.8 148,236.4 143.6,230.6* 140,200*")
POLEGAR = "198.6,189.6 204.4,188 209.4,191.4 212,199 211.4,207.6 208,214.6 202,218.2 198.6,215 196.4,207.6 196.8,200.6 199.6,194.6"
ROLO = "223,146.6~2 232,145.4 240,148.6 244.6,155~2 227,190 216,216 209.6,234 202,262* 201,267.6 193,270.4 184,269 178.4,264.6 177.8,257.6* 188,239 198.6,219 206,204 211,189"
BARRIGA = "152,196* 144,195.6 138,193 131,194.6 123,199 117,206 114,214 113,226 110,240 109.6,254 111.4,262 118,270* 152,262*"


def _garra(t, p):
    t.forma(p, (255, 255, 255), linha=2.2, sombra=2.2, grad=False)


def _pes(t, b, costas=False):
    """Pernas e pés em meia-lua, sem dedos (o LÉO tem canela amarela e garras)."""
    cp = b.pe or b.cor
    for lado, p in ((-1, PERNA_E), (1, PERNA_D)):
        with t.peca(p, cp, linha=L, sombra=9):
            if b.pe:
                t.mancha("80,250* 150,250* 150,307 114,308.6 80,307.6*", b.cor)
                t.traco("90,307.8 114,308.8 140,306.8", L, afina=(1, 1))
                t.sombra_projetada("80,300* 150,300* 150,308* 80,308*", 0, 4, opac=0.5, tom=(230, 190, 120))
            t.sombra_projetada(TRONCO, 0, 9, opac=0.6)
            if b.garras and not costas:
                for g in (("28.8,382* 29.6,363 36.4,356.4 42,362 43,382*", "39.6,382* 41,364 46.8,357.6 52.6,364 54.4,382*", "55,382* 56,360 64.6,351 72,360 73,382*")
                          if lado < 0 else ("173,380* 178,360 186,350~1 189,360.6* 191,380*", "188.6,380* 189,361* 201,352.4~2 202.6,380*")):
                    _garra(t, g)
    t.traco("95.5,323.2 99.8,327 104,333.4", L, afina=(1, 0.1))
    t.traco("133,329 130.6,331.6 129.4,334.6", L, afina=(1, 0.1))


def _papel(t):
    """O rolo de papel que eles seguram."""
    with t.peca(ROLO, (250, 250, 255), linha=2.0, sombra=0,
                grad=("reto", 190, 205, 216, 216, [(0, (198, 198, 232)), (0.42, (226, 226, 246)), (0.62, (255, 255, 255)), (1, (240, 240, 252))])):
        t.traco("178,258 187,257 196,260.4 202,265.6", 1.5, (120, 116, 160), afina=(0.9, 0.9))
        t.traco("182.6,263 189,262 196,265 193.4,267.6 187,266.6", 1.2, (120, 116, 160), afina=(0.6, 0.3))
        t.sombra_projetada("188,186* 240,190* 236,216* 226,232* 200,226* 188,220*", -1, 5, opac=0.5)


def _corpo(t, b):
    """A pose da folha: mão na cintura e o rolo de papel na outra mão."""
    c = b.cor
    _pes(t, b)
    # braço da direita, dobrado para cima (sai de trás do tronco)
    with t.peca(BRACO_D, c, linha=L, sombra=5):
        t.sombra_projetada(SEM_ORELHA + TESTA + QUEIXO, 0, 7, opac=0.55)
    t.traco("160.6,219.8 157,221.9 152.6,222.6", L, afina=(1, 0.1))
    t.traco("187,212.8 187.6,215 189,217", L * 0.9, afina=(1, 0.2))
    # tronco
    with t.peca(TRONCO, c, linha=L, sombra=7):
        if b.barriga:
            t.mancha(BARRIGA, b.barriga)
            t.traco(BARRIGA.replace("152,196* ", "").replace(" 152,262*", ""), 1.5, afina=(0.6, 0.8), opac=0.9)
        t.sombra_projetada(SEM_ORELHA + TESTA + QUEIXO, 0, 9, opac=0.55)
        t.sombra_projetada(BRACO_E, 4, 4, opac=0.5)
    # mão na cintura: primeiro os dedos de trás, depois o braço inteiro
    with t.peca(DEDOS_E, c, linha=L, sombra=0):
        t.mancha("60,225.8 68,224 78,227 90,236* 88,241 80,234.6 72,229.6", (178, 160, 205), 0.5, modo="mult")
        t.traco("62,225.4 71,227.6 79,233.4 85.4,240.6", L * 0.9, afina=(0.5, 0.8))
    _aberta(t, BRACO_E, BRACO_E, c, sombra=6)
    t.traco("91,227.4 95.4,224.4 103,222", L * 0.9, afina=(1, 0.1))
    # mão que segura o papel
    _papel(t)
    t.traco("188.8,225 190.4,229 193.6,232", L, afina=(0.2, 0.9))
    for p in ("209,194* 217,191.8 225,192.8 233,197.4 237.2,204.6 235.6,211 231.6,215* 222,214 209,206*",
              "209,200.6* 219,202 226.4,206.8 232,214 234.2,221 231.8,227 225,230.8* 214,226 207,214*",
              "200.4,219* 204,214.8 208.4,212.8* 216,215.4 222,221.4 225,229 222.6,235.6 216.6,239.4 208.8,239.4* 209.6,231.6* 204.6,227.4"):
        t.forma(p, c, linha=L, sombra=4)
    t.traco("209.6,231.6 213,232.6 217.4,232.6", L * 0.9, afina=(1, 0.1))
    with t.peca(POLEGAR, c, linha=0, sombra=3.6):
        pass
    t.traco("196,191.6 200,188.8 204.4,188 209.4,191.4 212,199 211.4,207.6 208,214.6 202,218.2* 198.6,215 196.4,207.6 196.8,200.6 200.6,193.6", L, afina=(0.8, 0.2), ponta=10)


# ---------------------------------------------------------------------- cabeça
OLHO_E = elipse(118, 103, 23.5, 39, -20)
OLHO_D = elipse(151, 94, 21.5, 37.5, -16)
NARIZ = elipse(162.5, 140, 26, 15.8, -14)
SORRISO = "97.6,138* 108,149.6 122,158 136,162.4 147,164.4* 137,166.6 125,168.2 112,168 101,165 93,158.6 89,152 88,145.6 90,139*"


def _sorriso(t, b):
    """O sorrisinho de lado da folha, com os dentes aparecendo."""
    with t.peca(SORRISO, (255, 255, 255), linha=1.9, sombra=0, grad=False):
        t.mancha("84,134* 98,134* 98.4,139* 97,149.6 95,152* 91.4,159* 84,160*", CEU_DA_BOCA)
        t.mancha("98,137* 108,148 122,156.4 147,163.4* 147,166 122,160.4 107,153 98.6,143*", (186, 186, 220), 0.7, macio=0.4)
        t.traco("95.4,151.4 105,156.6 118,161 132,163.4 147,164.4", 1.7, afina=(0.8, 0.5))
        if b.canino:
            t.traco("97.8,163.4 102.4,155.8* 106,167.8", 1.7, afina=(0.9, 0.9))
    t.traco("143,164.2 151,164.6 160.6,163", 2.0, afina=(0.9, 0.1))
    t.traco("85.6,140.4 90,137.6 97,136.6 102,138 106,140.8", 2.2, afina=(0.2, 0.2))


CEU_DA_BOCA = (22, 12, 20)


def _nariz(t, x=0.0, y=0.0):
    with t.em(x, y):
        with t.peca(NARIZ, (18, 14, 20), linha=1.8, sombra=0, grad=False):
            t.mancha("143,137.6 148,131 159,126 171,123.8 179.6,125 178.6,130.4 170,136.4 158,140.6 147,141.6", (255, 255, 255))


def _bico(t, risca="114.6,157.2 122,158.6 134,157.6 144,155.4 152.6,152.8"):
    """Bico amarelo do LÉO, com a risca da boca."""
    AM = (255, 225, 3)
    with t.peca("118,141.4~3 135,141 155,143.6 170,147 183,151.6* 170,158.8 155,165 140,169.6 125,172 112.6,172.8~1.5 115,157", AM, linha=2.2, sombra=6):
        t.traco(risca, 2.0, afina=(0.9, 0.3))


def _bico_aberto(t, abre, lingua=True, treme=False):
    """Bico aberto para falar, rir ou gritar."""
    AM = (255, 225, 3)
    with t.em(rot=abre, centro=(117, 157)):
        baixo = t.m_forma("113.4,156* 134,159 152,158.4 168,156.4~2 154,166 138,171 124,173 111.6,173.4~2")
        t.pintar(baixo.engorda(1.1 * t.k), LINHA)
        t.pintar(baixo, AM)
        t.pintar(baixo.menos(baixo.desloca(-4 * t.k, -4 * t.k)), tom_sombra(AM), 0.9, "mult")
    with t.em(rot=abre, centro=(117, 157)):
        fundo = "115,150* 172,152* 168,157* 152,159.6 134,160.4 114,158*"
        t.mancha(fundo, CEU_DA_BOCA)
    with t.recorte("115,149* 178,150* 176,190* 108,190*"):
        with t.em(rot=abre, centro=(117, 157)):
            t.mancha("116,157* 134,160.4 152,159.6 166,157* 176,120* 116,120*", CEU_BOCA)
            if lingua:
                t.mancha(elipse(136, 156, 16, 5.4), LINGUA)
    borda = "118,141.4~3 135,141 155,143.6 170,147 183,151.6* 160,155.4 138,156.4 115,154~1.5"
    t.forma(borda, AM, linha=2.2, sombra=5)


ACIMA_DO_FOCINHO = "100,20* 200,20* 200,122* 182,122* 171,123 163,126 156,127.8 149.6,125 143.6,120.4* 100,120*"
BICOS = {
    "aberta": lambda t, w, r: _bico_aberto(t, 14), "rindo": lambda t, w, r: _bico_aberto(t, 24), "grito": lambda t, w, r: _bico_aberto(t, 30),
    "tremida": lambda t, w, r: _bico_aberto(t, 9, lingua=False),
    "sorriso": lambda t, w, r: _bico(t), "confiante": lambda t, w, r: _bico(t, "114.6,155 122,160.4 134,161 146,157 156,150.6"),
    "triste": lambda t, w, r: _bico(t, "113.4,163 120,157.6 130,155 142,154.6 153,156.6"),
    "dentes": lambda t, w, r: _bico(t, "113.8,160 121,155.4* 127,160.6* 134,154.6* 141,159* 148,153* 156,155*"),
    "torta": lambda t, w, r: _bico(t, "114.4,158 120,154.6 127,159 134,154.4 141,157.4 149,152.6"),
}


def mapa(b):
    """Rosto do mutante, para as expressões."""
    comum = dict(linha=1.9, incl=-18, sobr_w=2.7, sobr_afina=(0.3, 0.2), sobe=0.22)
    bocas = BICOS if b.bico else {}
    return Rosto(
        olhos=(Olho(OLHO_D, (151.4, 102.4, 8.6, 15.4, -13), -1, "121.4,51 124,45 129,40.4 135,38.2 142,40 152,48.6", corta=ACIMA_DO_FOCINHO, **comum),
               Olho(OLHO_E, (131, 108, 8.8, 15.4, -14), 1, "109,54 100,51.6 93,53 86,58.4 81,67 79,78", **comum)),
        boca=(0, 0, 1.0, 0) if b.bico else (124, 161, 0.52, 6), cabeca=b.cabeca, marca=(208, 26, 1.0), pele=b.cor, pele_linha=b.dobra,
        normal=_bico if b.bico else (lambda t: _sorriso(t, b)), bocas=bocas, linha=2.1, brilho=False, lagrimas=((96, 124),))


def cabeca(t, b, cara="normal"):
    """Cabeça de três quartos, como na folha."""
    if b.atras:
        b.atras(t, b)
    t.forma(b.cabeca, b.cor, linha=L, sombra=12)
    liso = not b.orelha or not b.topete
    t.traco("82.4,38 73,46.4 63,60" if liso else "73,45.2 66.4,52.4 59.4,62", L * 0.85, afina=(1, 0.1))
    for j in b.juntas:
        t.traco(j, L * 0.9, afina=(1, 0.1))
    # pelinhos da bochecha
    t.traco("205,143.4 200,153.4 193.6,164.4", 2.2, afina=(0.2, 0.7))
    t.traco("208,146 203,155.6 195,163.6", 2.0, afina=(0.2, 0.6))
    if b.por_cima:
        b.por_cima(t, b)
    # olho de trás, focinho por cima dele e olho da frente
    rosto(t, mapa(b), cara)
    t.traco("143.8,120.4 149.6,125 156,127.8" + (" 163,126 170.6,122.4" if b.bico else ""), 1.7, afina=(0.6, 0.6))
    if not b.bico:
        _nariz(t)


# ---------------------------------------------------------- o que muda em cada um
def _orelha_dani(t, b, costas=False):
    with t.peca("139,36* 146,27 153,21.4~1.5 163,20.8 173,23.8 183,30.4 190,37.6 194.8,42.8* 188.8,39.8* 194,48 198.6,58 201.6,67 203.8,77.4~.6 176,76.4* 150,60*",
                b.cor, linha=L, sombra=7):
        t.traco("188.8,39.8 180,32.8 168,26.8", L * 0.8, afina=(0.9, 0.1))


def _orelha_samu(t, b, costas=False):
    t.forma("139.5,36* 145,26.6 153,21.4 164,19.6 178,22 191,30.6 202,44.6 211,62 217,80 220.6,98 219.6,108.6 214.6,113.8 208,114.6 200,110 192,100.6 186,88.6 178,70* 150,56*",
            b.cor, linha=L, sombra=8)


ROSA = (255, 143, 143)


def _orelha_rafa(t, b, costas=False):
    with t.peca("139,36* 150,25 163,13.6 176,5.2 186,1.6~2.4 189.4,11 191.2,24 191.8,40 191.2,58 190,72 188.4,86~.8 185.4,81* 181.6,94* 170,80* 150,60*",
                b.cor, linha=L, sombra=7):
        if not costas:
            t.forma("179.4,17.4~1 168.6,28.6 161.6,41.6 156,56* 178,66* 176.4,40", ROSA, linha=2.2, sombra=4)


def _dentro_rafa(t, b):
    t.forma("8,55.4~1 24,61 38,67 47.6,72~1 38,80.6 27.6,89.6~1 18,73", ROSA, linha=2.2, sombra=4)


CABELO_LC = ("75,43* 87,29.6 96,19 100.8,13.4~.4 99.4,20.6 99,26.6* 107.6,18.6 115,12 122,8~.4 121.2,14.6 120.6,20* 128,17.4 135,15 142,12.2~.4 137,16"
             " 133.4,18.8* 142,16.4 150.4,15~.6 145,24 137,35* 120,46* 90,50*")


def _cabelo_lc(t, b):
    # orelha redonda da direita
    t.forma("145,40* 154,31.6 163,27.4 172,25.8 181,28 187,34.6 187.8,44 184,54 177,63 168,71* 150,70*", b.cor, linha=L, sombra=6)
    t.forma(CABELO_LC, (62, 251, 32), linha=L, sombra=5)


def _crista_leo(t, b):
    t.forma("72,46* 80,35.6 85,29.6 89,22.6 94,16.6 101,13.6 106.6,15.4 108,21 107,25.6* 115,18 126,9.4 138,2.4 146.6,-.6~2 149.4,3.4 146.4,9.4 141.4,15.8*"
            " 150,11 158,8 163.4,9.2 164.4,14.6 160.4,20.6 154,26.2* 161,23 168,22.4 170.8,26.6 169,33.4 162.4,38.6 152,40.6* 130,52* 90,52*",
            (255, 0, 0), linha=L, sombra=6)


# ------------------------------------------------------------- de lado e de costas
CABECA_LADO = ("84,50* 88,41 96,31 107,23.4~.4 104,30.6 102.6,36.4* 114,32.4 128,30.8 142,32.6 156,38.6 168,48.6 176,61 181,76 183.6,92 185,109*"
               " 196,107 207,108.6 215.6,114.6 219.6,123.6 218.6,134 213,143.6 203,153 190,161.6 175,169.6 158,177.6 142,183.4 126,186.8 110,186 94,181"
               " 80,171.6 69.6,158 63.4,141 61,122 61.6,102 65.4,82 73,64")
PERNA_LADO = ("114,256* 130,256* 130.6,300 131.6,321.4* 142,316.4 156,314.4 172,317.6 186,327.6 195.6,342.6 198.6,358 196.6,369 193,375.8~3 160,376.6 120,377"
              " 100,376.6~3 97,368 99,356 105,342 112.4,329 113.8,300")
TRONCO_LADO = "114,178* 140,178* 144,194 150,212 152,232 147,250 136,264 122,271 108,268 100,256 98,238 101,218 107,198"
OLHO_LADO = Olho(elipse(163, 97, 16.4, 36, -9), (170, 103, 7.6, 15.2, -9), 1, "161,49.6 155,44 147,43.4 139,48 134,57", sobr_w=2.7, sobr_afina=(0.3, 0.2), linha=1.9)


def _braco(t, cam, x, y, b, lado=1, rot=4.0):
    braco_com_mao(t, cam, 16.4, 15, x, y, lado, b.cor, esc=1.02, rot=rot, linha=L, dobra=LINHA)


def _orelha_solta(t, b, dx, dy):
    """A orelha da frente, desenhada por cima da cabeça."""
    q = b.orelha.split()
    juntas = [i for i, a in enumerate(q) if a.endswith("*")]
    orelha = ler(" ".join(q[juntas[0]:juntas[-1] + 1])).mover(dx, dy)
    with t.recorte(CABECA_LADO):
        t.sombra_projetada(orelha, -2, 7, opac=0.45)
    _aberta(t, orelha, orelha, b.cor, sombra=5, ponta=12, afina=(0.3, 0.3), embaixo=True, grad=degrade(CABECA_LADO, b.cor))


def lado(t, b):
    """De perfil, olhando para a direita."""
    c = b.cor
    cp = b.pe or c
    for dx, dy, escuro in ((15, -2.4, 0.16), (0, 0, 0.0)):
        with t.em(dx, dy):
            with t.peca(PERNA_LADO, escurecer(cp, escuro), linha=L, sombra=9):
                if b.pe:
                    t.mancha("90,250* 150,250* 150,307.4 122,308.8 90,307.4*", escurecer(c, escuro))
                    t.traco("100,307.4 122,309 144,307", L, afina=(1, 1))
                t.sombra_projetada(TRONCO_LADO, 0, 9, opac=0.6)
                if b.garras:
                    for g in ("160,382* 161.4,364 168,357 173.6,364 175,382*", "174,382* 176,362 184.6,352 191,362 192,382*"):
                        _garra(t, g)
            t.traco("131.6,321.4 129,324.4 127.6,328", L, afina=(1, 0.1))
    with t.peca(TRONCO_LADO, c, linha=L, sombra=7):
        if b.barriga:
            t.mancha("142,190* 134,200 131.6,216 133.6,236 136.6,250 131,272* 170,266* 170,190*", b.barriga)
            t.traco("142,190 134,200 131.6,216 133.6,236 136.6,250 131,272", 1.5, afina=(0.5, 0.8), opac=0.9)
        t.sombra_projetada(CABECA_LADO, 0, 9, opac=0.55)
    _braco(t, "124,204 117,226 121,250", 122, 246, b)
    if b.lado_atras:
        b.lado_atras(t, b)
    t.forma(CABECA_LADO if b.topete else CABECA_LADO.replace("84,50* 88,41 96,31 107,23.4~.4 104,30.6 102.6,36.4*", "82,52 91,42 102,35"), c, linha=L, sombra=12)
    if b.topete:
        t.traco("102.6,36.4 97,43 90.6,52", L * 0.85, afina=(1, 0.1))
    r = Rosto((OLHO_LADO,), (170, 158, 0.5, -12), CABECA_LADO, (214, 60, 1.0), pele=c, pele_linha=b.dobra, brilho=False, normal=lambda t: None)
    rosto(t, r)
    if b.bico:
        with t.em(47, -4):
            _bico(t)
    else:
        with t.em(30, -3):
            _sorriso(t, b)
        with t.peca(elipse(210, 129, 18.6, 15.6, -10), (18, 14, 20), linha=1.8, sombra=0, grad=False):
            t.mancha("193,124 199,116.6 208,113.4 217,115 221,119.6 216,124 206,127 197,127.6", (255, 255, 255))
    if b.lado:
        b.lado(t, b)


def costas(t, b):
    """De costas: a mesma silhueta da frente, espelhada, sem o rosto."""
    c = b.cor
    with t.em(centro=(128, 0), espelha=True):
        _pes(t, b, costas=True)
        t.forma("112,178* 143,178* 147,196 151,214 151,234 145,252 134,265 121,271 108,268 98,254 95,236 97,214 105,194", c, linha=L, sombra=7)
        with t.recorte("90,170* 170,170* 170,275* 90,275*"):
            t.traco("121,262 122,267 121,272", 2.0, afina=(0.1, 0.8))
        with junta(t, "braco_d"):
            _braco(t, "106,204 88,224 81,248", 80, 244, b, rot=8)
        with junta(t, "braco_e"):
            _braco(t, "140,204 160,224 168,248", 169, 244, b, lado=-1, rot=-8)
        t.mancha("104,200 112,196 122,200 122,214 108,216", c)
        t.mancha("142,200 134,196 124,200 124,214 138,216", c)
        solta = b.atras in (_orelha_dani, _orelha_samu, _orelha_rafa)
        with junta(t, "cabeca"):
            if b.atras and not solta:
                b.atras(t, b)
            with t.peca(b.cabeca, c, linha=L, sombra=12):
                pass
            t.traco("82.4,38 73,46.4 63,60" if not (b.orelha and b.topete) else "73,45.2 66.4,52.4 59.4,62", L * 0.85, afina=(1, 0.1))
            for j in b.juntas:
                t.traco(j, L * 0.9, afina=(1, 0.1))
            if solta:
                b.atras(t, b, costas=True)


def _lado_dani(t, b):
    _orelha_solta(t, b, 54, -6)


def _lado_samu(t, b):
    _orelha_solta(t, b, 62, -4)


def _lado_rafa_atras(t, b):
    t.forma("112,46* 113,22 119,2~2 132,14 146,34 150,50*", escurecer(b.cor, 0.12), linha=L, sombra=5)


def _lado_rafa(t, b):
    with t.peca("78,70* 74,48 74,24 78,-1~2.2 92,12 106,26 118,42*", b.cor, linha=0, sombra=6):
        t.forma("88,58* 83,38 83,16~1 96,28 109,44*", ROSA, linha=2.2, sombra=4)
    t.traco("78,70 74,48 74,24 78,-1~2.2 92,12 106,26 118,42", L, afina=(0.3, 0.3), ponta=10)


def _lado_lc_atras(t, b):
    with t.em(8, 0.6):
        t.forma(CABELO_LC, (62, 251, 32), linha=L, sombra=5)


def _lado_lc(t, b):
    o = "108,100* 95,101.6 82,94 76,80 80,65 91,56 104,57 112.6,67 113.6,78*"
    with t.recorte(CABECA_LADO):
        t.sombra_projetada(o, -1, 7, opac=0.5)
    _aberta(t, o, o, b.cor, sombra=0, ponta=9, afina=(0.3, 0.3), grad=degrade(CABECA_LADO, b.cor))


def _lado_leo_atras(t, b):
    with t.em(6, 1):
        _crista_leo(t, b)


DANI = Bicho((255, 255, 255), (150, 146, 178),
             orelha="65,152.6 57,140.6 51.4,129.6* 34.6,142~.6 27,130 22.4,117 20.6,104 20.8,97* 17.4,104.6 15,111.4* 14.4,101 16.6,89.6 20.6,79 26.6,69.8 32,65.6~2 50.5,68*"
                    " 55,58",
             juntas=("50.5,68 57,69.6 64.6,72.2", "51.4,129.6 58,125 64.8,119.4", "20.8,97 23,88 26.4,79"), atras=_orelha_dani, lado=_lado_dani)
SAMU = Bicho((206, 0, 0), (104, 0, 8),
             orelha="65,152.6 56,139.6 50.4,126 48.2,116.6* 46.6,128 45.2,144 44.6,158 42.6,169.6 39,176 34,176.4 28,170.6 22,159.6 18,145.6 16.6,130 17.6,114 21,98 27,83.6"
                    " 35,72.6 44,65 52,60.4* 56,55",
             juntas=("52,60.4 50.2,66 49.4,72.4",), atras=_orelha_samu, lado=_lado_samu)
RAFA = Bicho((254, 197, 85), (150, 92, 10),
             orelha="65,152.6 58,141.6 51.6,133.4* 42,127.6 32,114.6 22,98 12,78 3,58 -3.6,42 -6.6,31.4~1.2 10,39.4 28,48 42,55.6 51,61.4* 56,55",
             atras=_orelha_rafa, por_cima=_dentro_rafa, barriga=(255, 218, 147), canino=True, lado=_lado_rafa, lado_atras=_lado_rafa_atras)
LC = Bicho((174, 174, 174), (92, 92, 100),
           orelha="65,152.6 59,140 55.4,126 54.6,108.4* 51,113.4 45.6,116 37,117.2 30,114.4 26.8,107.4 27.6,97.6 31.6,86 39,76 48,69 56,65*",
           topete=False, atras=_cabelo_lc, lado=_lado_lc, lado_atras=_lado_lc_atras)
LEO = Bicho((212, 212, 212), (120, 120, 130), topete=False, atras=_crista_leo, pe=(255, 225, 3), garras=True, bico=True, lado_atras=_lado_leo_atras)


def _boneco(b):
    def desenha(t, vista="frente", cara="normal"):
        if vista == "lado":
            return lado(t, b)
        if vista == "costas":
            return costas(t, b)
        _corpo(t, b)
        cabeca(t, b, cara)
    return desenha


dani, samu, rafa, lc, leo = (_boneco(b) for b in (DANI, SAMU, RAFA, LC, LEO))
