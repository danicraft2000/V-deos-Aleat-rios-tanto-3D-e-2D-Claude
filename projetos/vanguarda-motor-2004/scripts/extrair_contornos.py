"""Le a fonte ITC Avant Garde Gothic Bold fornecida pelo cliente e grava dados/contornos.json.

Uso:  python extrair_contornos.py /caminho/ITCAvantGardeStd-Bold.ttf

So os dez desenhos usados na marca sao gravados. A fonte (comercial) nao entra no repositorio.
  V -> U+E04F e A -> U+E000 (desenhos alternativos indicados pelo cliente)
  A de 2004: a haste direita e 22 unidades mais estreita que a da fonte (medido no video original,
  por sobreposicao no quadro final).
  V de 2004: a diagonal tambem e 22 unidades mais estreita e o vao entre as hastes termina mais alto
  (y = 316 em vez de 257).  Todas as outras letras coincidem com o Bold sem ajuste.
Cada contorno e uma lista de trechos suaves; entre um trecho e outro existe um canto vivo.
"""
import json, os, sys
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

AQUI = os.path.dirname(os.path.abspath(__file__))
MAPA = {'V': 0xE04F, 'A': 0xE000}
LETRAS = 'VANGURDMOT'
SEG = 18            # divisoes por curva quadratica: erro < 0,2 pixel em 4K no close do G
ANG_CANTO = 9.0     # graus: acima disso o no e um canto vivo
DX_A = 22.0         # ajuste da haste direita do A de 2004
V_2004 = {(799, 740): (777, 740), (291, 0): (269, 0), (256, 257): (256, 316), (258, 257): (258, 316), (572, 740): (579, 740)}      # ponto da fonte -> ponto medido


def segmentos(fonte, cp):
    gs = fonte.getGlyphSet(); pen = DecomposingRecordingPen(gs); gs[fonte.getBestCmap()[cp]].draw(pen)
    contornos, atual, p0, ini = [], [], None, None
    for op, a in pen.value:
        if op == 'moveTo':
            p0 = ini = np.array(a[0], float); atual = []
        elif op == 'lineTo':
            p = np.array(a[0], float)
            if np.hypot(*(p - p0)) > 1e-6: atual.append(('L', p0, p))
            p0 = p
        elif op == 'qCurveTo':
            pts = [np.array(p, float) for p in a]
            for i in range(len(pts) - 1):
                c = pts[i]; e = pts[i + 1] if i == len(pts) - 2 else (pts[i] + pts[i + 1]) / 2
                atual.append(('Q', p0, c, e)); p0 = e
        elif op == 'curveTo':
            c1, c2, e = [np.array(p, float) for p in a]; atual.append(('C', p0, c1, c2, e)); p0 = e
        elif op in ('closePath', 'endPath'):
            if np.hypot(*(ini - p0)) > 1e-6: atual.append(('L', p0, ini))
            contornos.append(atual)
    return contornos


def ajustar_A(cs):
    """haste direita do A mais estreita, como na marca de 2004"""
    def m(p):
        p = p.copy()
        if abs(p[0] - 466) < 1e-3: p[0] += DX_A
        return p
    fora = [(s[0],) + tuple(m(p) for p in s[1:]) for s in cs[0]]
    k = [np.array(p, float) for p in ((466 + DX_A, 257), (466 + DX_A, 462 + DX_A * 1.68), (464 + DX_A, 462 + DX_A * 1.68), (342, 257))]
    dentro = [('L', k[i], k[(i + 1) % 4]) for i in range(4)]
    return [fora, dentro]


def ajustar_V(cs):
    """diagonal do V mais estreita e vao mais curto, como na marca de 2004"""
    m = lambda p: np.array(V_2004.get(tuple(int(round(c)) for c in p), p), float)
    return [[(s[0],) + tuple(m(p) for p in s[1:]) for s in c] for c in cs]


def tang(s, t):
    if s[0] == 'L': v = s[2] - s[1]
    elif s[0] == 'Q':
        v = (2 * (1 - t) * (s[2] - s[1]) + 2 * t * (s[3] - s[2]))
    else:
        v = 3 * (1 - t) ** 2 * (s[2] - s[1]) + 6 * (1 - t) * t * (s[3] - s[2]) + 3 * t * t * (s[4] - s[3])
    return v / np.hypot(*v)


def ponto(s, t):
    if s[0] == 'L': return s[1] * (1 - t) + s[2] * t
    if s[0] == 'Q': return (1 - t) ** 2 * s[1] + 2 * (1 - t) * t * s[2] + t * t * s[3]
    return (1 - t) ** 3 * s[1] + 3 * (1 - t) ** 2 * t * s[2] + 3 * (1 - t) * t * t * s[3] + t ** 3 * s[4]


def trechos(cont):
    """divide o contorno em trechos suaves separados por cantos vivos; pontos + normais externas"""
    n = len(cont)
    canto = [np.degrees(np.arccos(np.clip(tang(cont[i - 1], 1.) @ tang(cont[i], 0.), -1, 1))) > ANG_CANTO for i in range(n)]
    ini = canto.index(True) if any(canto) else 0
    ordem = [(ini + k) % n for k in range(n)]; blocos, cur = [], []
    for k, i in enumerate(ordem):
        if k and canto[i]: blocos.append(cur); cur = []
        cur.append(i)
    blocos.append(cur); fechado = not any(canto); out = []
    for b in blocos:
        P, N = [], []
        for j, i in enumerate(b):
            s = cont[i]; q = SEG if s[0] != 'L' else 1
            for t in np.linspace(0, 1, q + 1)[(1 if j else 0):]:
                v = tang(s, t); P.append(ponto(s, t)); N.append((-v[1], v[0]))
        if fechado: P.pop(); N.pop()
        out.append({'p': np.round(np.array(P) / 1000., 6).tolist(), 'n': np.round(np.array(N), 6).tolist()})
    return {'fechado': fechado, 'trechos': out}


def bezier(cont):
    """nos cubicos (para as curvas Bezier editaveis do .blend): [alca esq, ponto, alca dir]"""
    nos = []
    for s in cont:
        a, b = s[1], s[-1]
        if s[0] == 'L': c1, c2 = a + (b - a) / 3, b - (b - a) / 3
        elif s[0] == 'Q': c1, c2 = a + 2 / 3 * (s[2] - a), b + 2 / 3 * (s[2] - b)
        else: c1, c2 = s[2], s[3]
        nos.append((a, c1, c2, b))
    n = len(nos)
    return [[np.round(nos[i - 1][2] / 1000, 6).tolist(), np.round(nos[i][0] / 1000, 6).tolist(), np.round(nos[i][1] / 1000, 6).tolist()] for i in range(n)]


if __name__ == '__main__':
    fonte = TTFont(sys.argv[1]); nome = fonte['name'].getDebugName(4); out = {}
    for ch in LETRAS:
        cs = segmentos(fonte, MAPA.get(ch, ord(ch)))
        if ch == 'A': cs = ajustar_A(cs)
        if ch == 'V': cs = ajustar_V(cs)
        out[ch] = {'codigo': 'U+%04X' % MAPA.get(ch, ord(ch)), 'contornos': [trechos(c) for c in cs], 'bezier': [bezier(c) for c in cs]}
        print(ch, out[ch]['codigo'], [(c['fechado'], len(c['trechos']), sum(len(t['p']) for t in c['trechos'])) for c in out[ch]['contornos']])
    destino = os.path.join(AQUI, '..', 'dados', 'contornos.json')
    json.dump({'fonte': nome, 'unidade': '1 = 1000 unidades da fonte (altura da maiuscula 0,740)', 'letras': out}, open(destino, 'w'), separators=(',', ':'))
    print('ok', os.path.getsize(destino) // 1024, 'KB')
