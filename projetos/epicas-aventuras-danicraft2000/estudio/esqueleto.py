"""Esqueleto: o que faz os bonecos se mexerem.

Cada boneco tem juntas (quadril, ombros, cotovelos, joelhos e pescoço). Uma Pose diz onde ficam as
mãos, os pés e a cabeça; o cotovelo e o joelho o esqueleto acha sozinho. Misturando duas poses sai
o movimento entre elas, e as funções de correr, andar e socar são só poses que mudam com o tempo.

As medidas são em "pernas" e "braços" do próprio boneco. Por isso a mesma corrida serve para todos.
"""
import math
from dataclasses import dataclass, fields, replace

import numpy as np

from .comum import *  # noqa: F401,F403
from .curvas import achatar


# ------------------------------------------------------------------ jeito de mexer
def prende(u, a=0.0, b=1.0):
    return a if u < a else b if u > b else u


def suave(u):
    """Começa devagar e termina devagar."""
    u = prende(u)
    return u * u * (3 - 2 * u)


def sai(u, p=3.0):
    """Começa rápido e vai parando."""
    return 1 - (1 - prende(u)) ** p


def entra(u, p=3.0):
    """Começa devagar e vai acelerando."""
    return prende(u) ** p


def passa(u, s=1.7):
    """Passa um pouquinho do lugar e volta."""
    u = prende(u) - 1
    return 1 + (s + 1) * u ** 3 + s * u * u


def mola(u, vezes=2.5, freio=4.5):
    """Chega balançando, como uma mola, até parar em 1."""
    if u <= 0:
        return 0.0
    return 1 - math.exp(-freio * u) * math.cos(2 * math.pi * vezes * u)


def onda(x):
    return math.sin(2 * math.pi * x)


def trecho(x, a, b):
    """Quanto x já andou entre a e b, de 0 a 1."""
    return prende((x - a) / (b - a)) if b != a else float(x >= a)


def entre(a, b, u):
    """Mistura duas coisas: números, listas, poses e caras. O que não dá para misturar troca na metade."""
    if a is b or a == b:
        return a
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * u
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
        return tuple(entre(p, q, u) for p, q in zip(a, b))
    if isinstance(a, Pose) and isinstance(b, Pose):
        return Pose(**{f.name: entre(getattr(a, f.name), getattr(b, f.name), u) for f in fields(Pose)})
    return a if u < 0.5 else b


def caminho(x, *pontos):
    """Valor no instante x de uma lista (instante, valor[, jeito]). O jeito é o de chegar naquele ponto."""
    if x <= pontos[0][0]:
        return pontos[0][1]
    for (t0, a, *_), (t1, b, *j) in zip(pontos, pontos[1:]):
        if x < t1:
            return entre(a, b, (j[0] if j else suave)(trecho(x, t0, t1)))
    return pontos[-1][1]


def ciclo(u, pontos):
    """Curva fechada e lisa que passa pelos pontos (instante, valores), com u de 0 a 1."""
    u %= 1.0
    n = len(pontos)
    i = max((k for k in range(n) if pontos[k][0] <= u), default=n - 1)

    def p(k):
        volta, k = divmod(k, n)
        return pontos[k][0] + volta, np.array(pontos[k][1], float)
    (ta, a), (tb, b), (tc, c), (td, d) = (p(i + j) for j in (-1, 0, 1, 2))
    if u < tb:
        ta, tb, tc, td = ta - 1, tb - 1, tc - 1, td - 1
    f = (u - tb) / (tc - tb)
    m0, m1 = (c - a) / (tc - ta) * (tc - tb), (d - b) / (td - tb) * (tc - tb)
    r = (2 * f**3 - 3 * f**2 + 1) * b + (f**3 - 2 * f**2 + f) * m0 + (-2 * f**3 + 3 * f**2) * c + (f**3 - f**2) * m1
    return tuple(float(v) for v in r)


# --------------------------------------------------------------------------- pose
@dataclass(frozen=True)
class Pose:
    """Uma posição do corpo. x cresce para onde ele olha e y cresce para baixo.
    'e' é o lado da esquerda da tela (o mais perto de quem vê) e 'd' é o da direita."""
    quadril: tuple = (0.0, 0.0)  # quanto o quadril saiu do lugar, em pernas
    rot: float = 0.0  # gira o corpo inteiro em volta do quadril
    tronco: float = 0.0  # inclina o tronco para a frente
    est: float = 1.0  # estica (mais de 1) ou amassa (menos de 1) o tronco
    cab: tuple = (0.0, 0.0, 0.0)  # cabeça: x e y em cabeças, e giro
    cesc: tuple = (1.0, 1.0)  # tamanho da cabeça
    me: tuple = (-0.25, 0.92)  # mão, medida a partir do ombro, em braços
    md: tuple = (0.25, 0.92)
    ce: float = -1.0  # para que lado o cotovelo dobra
    cd: float = 1.0
    maoe: str = "solta"
    maod: str = "solta"
    ge: float = 0.0  # giro a mais da mão
    gd: float = 0.0
    pe: tuple = (-0.24, 1.0, 0.0)  # tornozelo, medido a partir do quadril em pé, em pernas; e giro do pé
    pd: tuple = (0.10, 1.0, 0.0)
    je: float = 1.0  # para que lado o joelho dobra
    jd: float = 1.0
    le: float = -1.0  # para que lado o pé aponta: -1 esquerda, +1 direita
    ld: float = 1.0
    orelha: float = 0.0  # balanço das orelhas, do cabelo e do que mais voa
    frente: str = ""  # braços na frente da cabeça: "e", "d" ou "ed". Atrás do corpo: "E", "D" ou "ED"


def cotovelo(a, b, l1, l2, lado):
    """Cotovelo ou joelho entre a e b. Se a mão foi longe demais, o membro estica como borracha."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    d = max(1e-6, math.hypot(dx, dy))
    if d >= l1 + l2:
        f = l1 / (l1 + l2)
        return ax + dx * f, ay + dy * f
    c = max(d, abs(l1 - l2) + 1e-3)
    p = (l1 * l1 - l2 * l2 + c * c) / (2 * c)
    h = math.sqrt(max(0.0, l1 * l1 - p * p)) * lado
    return ax + dx / d * p - dy / d * h, ay + dy / d * p + dx / d * h


# ---------------------------------------------------------------- mãos (apontam para a direita)
PUNHO = ("-6,-8* 0,-13 11,-17 23,-16.4 30,-11 29.4,-5.6 32.6,-.4 30.8,5 32.2,10 28.6,14.6 26,18.4 16,19.4 4,16.4 -6,8*")
PUNHO_DOBRAS = ("29.4,-5.6 22,-6 16.6,-5", "30.8,5 23,4.4 17.6,4.8", "28.6,14.2 23,12.8 18.4,12.8")
PUNHO_DEDAO = "4,-9.4 12.6,-12.4 20,-9.6 23.6,-1.6 21.8,5.6 17,6.8 13.4,1.4 7,-.4"
ABERTA = ("-6,-8* 3,-10.4 7,-17 6,-27 9.6,-33 15.6,-32.4 18.4,-25 18.6,-14.6* 25,-18.6 35,-24 42,-23.4 43.4,-17.4 38,-11.6 29.6,-6.4* 37,-7.4 48,-6.4 52.6,-1.6 49.6,4 40,4.8"
          " 30.4,3.6* 36,7.6 42.6,14 43,20.4 37.6,23 30,18.6 22,11.6* 14,13.4 5,12 -6,8*")
ABERTA_DOBRAS = ("18.6,-14.6 16.4,-9 12,-5",)
APONTA = ("-6,-8* 0,-13 11,-16.6 20,-15.4* 32,-15 45,-13.4 50.6,-9.6 46,-5 34,-4 27.4,-4.4* 32,-.4 30.6,5 31.6,10 28,14.6 25,18 15,19 4,16.4 -6,8*")
APONTA_DOBRAS = ("30.6,5 23,4.4 17.6,4.8", "28,14.2 22.6,12.8 18,12.8", "27.4,-4.4 22,-4 17,-3")


def _mao_solta():
    """A mão redondinha do estúdio, virada para apontar para a direita."""
    return ler(MAO_REDONDA).mover(0, 0, rot=-90, espelha=False)


MAOS = {
    "punho": (ler(PUNHO), PUNHO_DOBRAS, PUNHO_DEDAO),
    "aberta": (ler(ABERTA), ABERTA_DOBRAS, None),
    "aponta": (ler(APONTA), APONTA_DOBRAS, "4,-8 11,-10 17,-6 19,1 15.6,5.4 11,3.4 7,0"),
    "solta": (_mao_solta(), tuple(ler(d).mover(0, 0, rot=-90) for d in MAO_REDONDA_DEDOS), None),
}


# --------------------------------------------------------------------- mangueiras
def curva(pts, passo=1.6):
    """Linha lisa que passa pelos pontos, já em pontinhos."""
    return achatar(ler(" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)).subs[0], False, passo)


def ao_longo(p, u):
    """Ponto e direção (graus) a uma fração u da linha."""
    d = np.hypot(*np.diff(p, axis=0).T)
    ac = np.concatenate([[0], np.cumsum(d)])
    s = u * ac[-1]
    x, y = np.interp(s, ac, p[:, 0]), np.interp(s, ac, p[:, 1])
    a, b = max(0.0, s - 3), min(ac[-1], s + 3)
    dx, dy = (np.interp(b, ac, p[:, i]) - np.interp(a, ac, p[:, i]) for i in (0, 1))
    return float(x), float(y), math.degrees(math.atan2(dy, dx))


def _meio_plano(x, y, ang, r=400):
    """Tudo o que fica depois de (x, y), na direção do ângulo."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    q = ((0, -r), (r, -r), (r, r), (0, r))
    return " ".join(f"{x + a * c - b * s:.2f},{y + a * s + b * c:.2f}*" for a, b in q)


def membro(t, p, w0, w1, c, linha=2.6, pontas=(), corta=False, solda=None, sombra=4.2, tom=None):
    """Braço ou perna de mangueira, com a mão ou o pé na mesma peça, sem risco na emenda.

    p: linha do membro. pontas: [(forma, x, y, giro, tamanho, espelha)].
    corta: a ponta termina reta (barra da manga ou da calça).
    solda: (máscara do corpo, x, y, raio): perto da junta não desenha a linha, e ele nasce do corpo."""
    k = t.k
    m = t.m_traco(p, 1, None, perfil=(w0, w1))
    fora = t.m_traco(p, 1, None, perfil=(w0 + 2 * linha, w1 + 2 * linha))
    if corta:
        x, y, a = ao_longo(p, 1.0)
        dx, dy = linha * math.cos(math.radians(a)), linha * math.sin(math.radians(a))
        m, fora = m.menos(t.m_forma(_meio_plano(x, y, a))), fora.menos(t.m_forma(_meio_plano(x + dx, y + dy, a)))
    for forma, x, y, rot, esc, esp in pontas:
        with t.em(x, y, rot=rot, esc=esc, espelha=esp):
            f, beira = t.m_forma(forma), t.m_traco(forma, linha * k / t.k, fechado=True)
        m, fora = m.ou(f.menos(beira)), fora.ou(f).ou(beira)
    s = m.menos(m.desloca(-sombra * 0.8 * k, -sombra * 0.62 * k)).desfoca(0.2 * k)
    if solda:
        corpo, x, y, r = solda
        q = t.m_forma(elipse(x, y, r)).desfoca(r * 0.12 * k).e(corpo)
        fora, s = fora.menos(q), s.menos(q)
    t.pintar(fora, t.cor_linha)
    t.pintar(m, c)
    t.pintar(s, tom or tom_sombra(c), 0.92, "mult")
    return m


def braco(t, ombro, mao, l1, l2, w0, w1, c, lado, forma="solta", giro=0.0, esc=1.0, linha=2.6, dobra=None, solda=None, polegar=1, relogio=None, vira=False):
    """Braço inteiro com a mão. mao: onde fica o pulso. Devolve a máscara do braço."""
    p = curva((ombro, cotovelo(ombro, mao, l1, l2, lado), mao))
    x, y, ang = ao_longo(p, 1.0)
    desenho, dobras, dedao = MAOS[forma]
    ang += giro
    ponta = (desenho, x, y, ang, (esc, esc * polegar), vira)
    m = membro(t, p, w0, w1, c, linha, [ponta], solda=solda)
    with t.em(x, y, rot=ang, esc=(esc, esc * polegar), espelha=vira):
        if dedao:
            t.forma(dedao, c, linha=linha * 0.8, sombra=2.4)
        for d in dobras:
            t.traco(d, 1.9, dobra or PELE_LINHA, afina=(1, 0.25))
    if relogio:
        rx, ry, ra = ao_longo(p, 0.90)
        relogio(t, rx, ry, ra)
    return m


# ------------------------------------------------------------------------- ciclos
# caminho do pé na corrida, medido a partir do quadril: x, y (em pernas) e giro do pé
PE_CORRE = ((0.00, (0.92, 0.80, -20)), (0.12, (0.46, 0.96, 0)), (0.26, (-0.22, 1.00, 4)), (0.40, (-0.98, 0.84, 38)), (0.54, (-1.16, 0.34, 84)),
            (0.70, (-0.26, 0.28, 58)), (0.84, (0.66, 0.26, 12)), (0.93, (1.06, 0.52, -12)))
PE_ANDA = ((0.00, (0.72, 0.96, -16)), (0.10, (0.52, 1.00, 0)), (0.30, (-0.04, 1.00, 0)), (0.50, (-0.64, 0.98, 18)), (0.60, (-0.72, 0.82, 44)),
           (0.75, (-0.08, 0.74, 22)), (0.90, (0.60, 0.80, -10)))


def corre(u, forca=1.0, inclina=16.0, punhos=True):
    """Corrida. u: quantas passadas duplas já deu (um número inteiro volta ao mesmo desenho)."""
    pe, pd = (ciclo(u + f, PE_CORRE) for f in (0.0, 0.5))
    pula = -0.16 * forca * (0.5 - 0.5 * math.cos(4 * math.pi * (u - 0.14)))  # sobe duas vezes por ciclo
    a = math.cos(2 * math.pi * (u - 0.02))  # +1 quando o pé 'e' está na frente

    def mao(s):  # os braços vão ao contrário das pernas: na frente, o punho sobe; atrás, fica perto da cintura
        v = (s + 1) / 2
        return -0.22 + 0.84 * v, 0.60 - 0.08 * v - 0.40 * v * v
    m = "punho" if punhos else "aberta"
    return Pose(quadril=(0.0, pula + 0.05), tronco=inclina, est=1 - 0.05 * math.cos(4 * math.pi * (u - 0.12)),
                cab=(0.02 * onda(2 * u), 0.03 * math.cos(4 * math.pi * (u - 0.22)), -inclina * 0.35 + 3 * onda(2 * u)),
                me=mao(-a), md=mao(a), ce=-1.0, cd=-1.0, maoe=m, maod=m, ge=-18 * max(0, -a), gd=-18 * max(0, a),
                pe=pe, pd=pd, je=1.0, jd=1.0, le=1.0, ld=1.0, orelha=26 + 16 * math.cos(4 * math.pi * (u - 0.30)))


def anda(u, inclina=3.0, balanca=1.0):
    """Caminhada tranquila."""
    pe, pd = (ciclo(u + f, PE_ANDA) for f in (0.0, 0.5))
    a = math.cos(2 * math.pi * u)
    return Pose(quadril=(0.0, -0.045 * (0.5 - 0.5 * math.cos(4 * math.pi * (u - 0.05)))), tronco=inclina,
                cab=(0.0, 0.016 * math.cos(4 * math.pi * (u - 0.12)), 2.4 * onda(u)), me=(-0.42 * a * balanca, 0.90 - 0.06 * abs(a)), md=(0.42 * a * balanca, 0.90 - 0.06 * abs(a)),
                ce=-1.0, cd=-1.0, pe=pe, pd=pd, le=1.0, ld=1.0, orelha=4 + 7 * math.cos(4 * math.pi * (u - 0.2)))


def respira(p, tempo, forca=1.0, ritmo=0.45):
    """A mesma pose, só que viva: o peito sobe e desce e a cabeça acompanha."""
    s = onda(tempo * ritmo)
    return replace(p, est=p.est * (1 + 0.018 * s * forca), cab=(p.cab[0], p.cab[1] - 0.012 * onda(tempo * ritmo - 0.10) * forca, p.cab[2] + 0.8 * onda(tempo * ritmo * 0.5) * forca),
                   orelha=p.orelha + 3 * onda(tempo * ritmo - 0.25) * forca)


# ----------------------------------------------------------------- poses de ação
EM_PE = Pose()
PARADO = Pose(me=None, md=None, pe=None, pd=None)  # os braços e as pernas do jeito que estão na folha
GUARDA = Pose(quadril=(0.0, 0.16), tronco=8, cab=(0.02, 0.02, -2), me=(0.30, 0.20), md=(0.66, 0.04), ce=-1, cd=-1, maoe="punho", maod="punho", ge=-20, gd=-20,
              pe=(-0.72, 1.0, 0), pd=(0.62, 1.0, 0), le=1.0, ld=1.0, je=1, jd=1, orelha=4)
ARMA_SOCO = Pose(quadril=(-0.34, 0.26), tronco=-14, est=0.94, cab=(-0.04, 0.02, -10), me=(-0.34, 0.10), md=(0.68, 0.04), ce=-1, cd=-1, maoe="punho", maod="punho", ge=0, gd=-20,
                 pe=(-0.90, 1.0, 0), pd=(0.52, 0.94, -10), le=1, ld=1, orelha=-14)
SOCO = Pose(quadril=(0.50, 0.22), tronco=26, est=1.10, cab=(0.05, 0.02, -14), me=(1.32, -0.18), md=(-0.16, 0.54), ce=1, cd=-1, maoe="punho", maod="punho",
            pe=(-1.16, 0.94, 30), pd=(0.98, 1.0, 0), le=1, ld=1, orelha=34, frente="e")
ARMA_CHUTE = Pose(quadril=(-0.10, 0.0), tronco=-10, cab=(0, 0, 4), me=(-0.42, 0.16), md=(0.50, 0.10), ce=1, cd=-1, maoe="punho", maod="punho",
                  pe=(-0.10, 1.0, 0), pd=(0.62, 0.36, 6), le=1, ld=1, orelha=-10)
CHUTE = Pose(quadril=(0.16, -0.10), tronco=-30, est=1.04, cab=(0.02, 0.0, 18), me=(-0.74, 0.10), md=(0.10, 0.62), ce=1, cd=1, maoe="punho", maod="punho",
             pe=(-0.30, 1.04, 0), pd=(1.60, 0.06, -58), le=1, ld=1, orelha=30)
SALTO = Pose(quadril=(0.0, 0.0), rot=8, tronco=16, est=1.12, cab=(0.02, -0.02, -14), me=(-0.92, 0.02), md=(1.06, -0.30), ce=-1, cd=1, maoe="punho", maod="punho",
             pe=(-0.92, 0.66, 56), pd=(0.52, 0.30, 6), le=1, ld=1, orelha=30)
POUSO = Pose(quadril=(-0.02, 0.46), tronco=22, est=0.82, cab=(0.02, 0.04, -4), me=(0.46, 1.22), md=(-0.62, 0.42), ce=1, cd=-1, maoe="punho", maod="punho",
             pe=(-1.02, 0.98, 22), pd=(0.78, 1.0, 0), le=1, ld=1, orelha=-26, frente="")
CARREGA = Pose(quadril=(0.0, 0.22), tronco=-4, est=0.98, cab=(0.0, -0.02, -6), me=(-0.62, 0.52), md=(0.66, 0.50), ce=-1, cd=1, maoe="punho", maod="punho", ge=-20, gd=20,
               pe=(-0.86, 1.0, 0), pd=(0.76, 1.0, 0), le=-1, ld=1, je=-1, jd=1, orelha=-22)
EXPLODE = Pose(quadril=(0.0, -0.12), tronco=-8, est=1.10, cab=(0.0, -0.05, -12), me=(-0.96, -0.40), md=(0.98, -0.44), ce=-1, cd=1, maoe="aberta", maod="aberta",
               pe=(-0.80, 0.94, 16), pd=(0.72, 0.94, -16), le=-1, ld=1, je=-1, jd=1, orelha=-34)
VITORIA = Pose(quadril=(0.0, -0.02), tronco=-8, est=1.05, cab=(-0.03, -0.02, -12), me=(-0.42, 0.44), md=(1.06, -1.12), ce=-1, cd=1, maoe="punho", maod="punho", ge=30,
               pe=(-0.44, 1.0, 0), pd=(0.36, 1.0, 0), le=-1, ld=1, orelha=-8)
DISPARA = Pose(quadril=(-0.14, 0.20), tronco=4, est=1.0, cab=(-0.02, 0.0, -6), me=(0.76, 0.12), md=(1.24, -0.16), ce=-1, cd=1, maoe="solta", maod="punho", ge=-24,
               pe=(-0.98, 0.98, 8), pd=(0.76, 1.0, 0), le=1, ld=1, orelha=24)
VOA = Pose(rot=62, tronco=4, est=1.08, cab=(0.02, 0.0, -50), me=(-0.30, 0.86), md=(0.62, -1.02), ce=1, cd=1, maoe="punho", maod="punho",
           pe=(-0.42, 1.16, 58), pd=(0.30, 0.92, 50), le=1, ld=1, orelha=34)
CAMBALEIA = Pose(quadril=(-0.24, 0.10), rot=-10, tronco=-18, cab=(-0.05, 0.02, -12), me=(-0.84, 0.02), md=(0.84, -0.20), ce=-1, cd=1, maoe="aberta", maod="aberta",
                 pe=(-0.46, 1.0, 0), pd=(0.76, 0.80, -26), le=1, ld=1, orelha=-20)
