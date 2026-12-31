"""Peças reutilizadas pelas cenas: legendas, cortina do V, TV ligada, anos em 3D."""
import math
from motor import *

B = 0.6            # uma batida (100 BPM)
C = 2.4            # um compasso
ARCO = [(116, 19, 255), (81, 143, 254), (51, 212, 241), (0, 242, 160), (123, 252, 45), (254, 233, 18), (255, 161, 1), (255, 83, 1), (255, 0, 22), (253, 0, 125)]
ARCO = [tuple(v / 255 for v in c) for c in ARCO]
OURO, GELO, CINZA = (1.0, .82, .30), (.72, .84, 1.0), (.78, .82, .90)
TV_TELA = T(-.16, -.455, .06)


def lin3(c):
    return tuple(v ** 2.2 for v in c)


def legenda(q, t, ini, fim, data, titulo, sub=None, x=140, y=880, corpo=80, lado="e"):
    """Terço inferior com a barra das dez faixas do V."""
    if t < ini or t > fim:
        return
    s = 1 if lado == "e" else -1
    alt = corpo * 1.0 + 48 + (46 if sub else 0)
    topo, some = y - corpo * .8 - 52, 1 - faixa(t, fim - .3, fim)
    veu(q, .72 * faixa(t, ini, ini + .5) * some)
    for i, c in enumerate(ARCO):
        k = chega(faixa(t, ini + i * .03, ini + i * .03 + .4)) * some
        q.forma(x - s * 26, topo + (i + .5) * alt / 10, 9 * k, alt / 10 - 2.5, (*c, k))
    al = lado
    q.titulo(data, x, y - corpo * .8 - 12, 34, ini + .08, fim, "sobe", "bold", OURO, esp=.14, alinha=al, passo=.012)
    q.titulo(titulo, x, y, corpo, ini + .16, fim, "sobe", "preta", alinha=al, passo=.014)
    if sub:
        q.titulo(sub, x, y + 50, 36, ini + .34, fim, "sobe", "media", CINZA, alinha=al, passo=.008, esp=.015)


def veu(q, k, y=1080, alt=460):
    """Sombra suave atrás do texto, crescendo até a borda."""
    q.forma(960, y - alt / 2 if y > 540 else alt / 2, 1920, alt, (0, 0, 0, k if y <= 540 else 0), cor2=(0, 0, 0, k if y > 540 else 0), eixo=1)


def cortina(q, k):
    """Transição das dez faixas: k 0->1 cobre, 1->2 descobre."""
    if k <= 0 or k >= 2:
        return
    for i, c in enumerate(ARCO):
        a = lim(k * 1.45 - (i * .05)) if k < 1 else 1
        b = 0 if k <= 1 else lim((k - 1) * 1.45 - (i * .05))
        a, b = rampa(a), rampa(b)
        w = (a - b) * 1960
        if w > 0:
            esc = tuple(v * .82 for v in c)
            q.forma(-20 + b * 1960 + w / 2, 54 + i * 108, w, 109, (*esc, 1), cor2=(*c, 1))


def tv(q, M, tex, cor=(1, 1, 1), brilho=1.15, luz=4.0, **k):
    """TV de tubo com a tela acesa iluminando em volta."""
    q.objeto("tv", M)
    lg = k.get("ligar", 1.0)
    q.tela(tex, M @ TV_TELA, (1.66, 1.26), modo=1, bojo=.08, raio=.1, brilho=brilho, **k)
    if lg > .3 and luz:
        q.luz((M @ np.array([-.16, -1.5, .1, 1]))[:3], cor, luz * brilho * min(lg, 1))
        q.halo(M @ T(-.16, -.6, .06), (4.6, 3.6), tuple(np.asarray(cor) * 1.0), .055 * lg)


def ano(q, txt, M, esp=1.62, k=None, **o):
    """Ano em algarismos 3D cromados; k(i) devolve a matriz local de cada dígito."""
    for i, d in enumerate(txt):
        L = k(i) if k else np.eye(4)
        if L is not None:
            q.objeto("digitos", M @ T((i - (len(txt) - 1) / 2) * esp, 0, 0) @ L, so={f"d{d}"}, **{**dict(tinta=(.80, .84, .92), metal=.55, rugoso=.2), **o})


def quadro_foto(q, tex, M, tam, alfa=1.0, brilho=1.0, borda=.012, **k):
    q.tela(tex, M, tam, alfa=alfa, brilho=brilho, borda=borda, encaixar="cobre", **k)


def proporcao(tex, altura):
    return (altura * tex.width / tex.height, altura)


def dist_cheia(h, fov):
    """Distância em que uma tela de altura h preenche o quadro."""
    return h / 2 / math.tan(math.radians(fov) / 2)


def carimbo(q, t, txt, ini=0.0, fim=1e9, x=1800, y=130):
    """Data no estilo de filmadora."""
    if ini <= t <= fim and (t - ini > .5 or int(t * 12) % 2):
        q.titulo(txt, x, y, 62, ini, fim, "digita", "osd", (1, .93, .75), alinha="d", esp=.03, sombra=.8)


_ZC, _DC = 1.41, .63 / (18 / 42 * 9 / 16)
QUARTO = [(0, ((2.6, -6.6, 1.15), (.5, 0, .75))), (4.6, ((1.5, -6.0, 1.5), (.05, 0, 1.05)), suave), (9.4, ((.5, -4.2, 1.52), (-.1, 0, 1.33)), suave), (12.0, ((-.16, -.43 - _DC * .80, _ZC), (-.16, 0, _ZC)), parte)]


def quarto(q, f, luz=(0, 0, 0)):
    """Placa do quarto renderizada no Cycles (quadro f), com a câmera do motor casada com a do Blender. luz: cor média da imagem na TV. Devolve a matriz da tela da TV."""
    olho, alvo = trilho(f / 30, QUARTO); fov = math.degrees(2 * math.atan(18 / 42 * 9 / 16))
    q.camera(olho, alvo, fov, mao=0, foco=float(np.linalg.norm(olho - alvo)), abertura=0); q.obt = 0
    q.fundo(0, corA=(0, 0, 0), corB=(0, 0, 0), corC=(0, 0, 0))
    if "placa_abertura" in q.m.indice:
        h = 2 * 60 * math.tan(math.radians(fov) / 2); M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = q.lado, q.dir, q.cima, q.olho + q.dir * 60
        c = q.VP @ np.array([-.16, -.455, 1.41, 1]); centro = (c[0] / c[3] * .5 + .5, c[1] / c[3] * .5 + .5)
        q.tela(q.m.video("placa_abertura", f / 30, laco=False), M, (h * 16 / 9, h), modo=4, raio=0, borda=0, brilho=2.5, tinta=tuple(np.asarray(luz) + 1e-4), semente=1.5, res=centro)
    return T(-.16, -.455, 1.41)

