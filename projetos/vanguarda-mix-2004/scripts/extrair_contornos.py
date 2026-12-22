#!/usr/bin/env python3
"""Etapa 0 - Extrai os contornos EXATOS das 12 letras do arquivo de fonte fornecido pelo cliente.

Uso:  python3 extrair_contornos.py /caminho/ITCAvantGardeStd-Bold.ttf  [saida.json]

A fonte NAO e distribuida neste repositorio (fonte comercial). O resultado, dados/contornos.json,
guarda so o desenho das letras usadas no logotipo, em curvas de Bezier cubicas (1 em = 1.0),
centradas na caixa de cada letra. As letras V e A usam os caracteres especiais informados:
V = U+E04F (V.alt02)   A = U+E000 (A.alt01)
"""
import json, os, sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

GLIFOS = {'V': '\ue04f', 'A': '\ue000', 'N': 'N', 'G': 'G', 'U': 'U', 'R': 'R', 'D': 'D', 'M': 'M', 'I': 'I', 'X': 'X'}


def contornos(fonte, ch):
    gs, cmap, upem = fonte.getGlyphSet(), fonte.getBestCmap(), fonte['head'].unitsPerEm
    nome = cmap[ord(GLIFOS[ch])]
    pen = DecomposingRecordingPen(gs); gs[nome].draw(pen)
    todos, atual, p0 = [], None, None
    for op, a in pen.value:
        if op == 'moveTo':
            atual, p0 = [], a[0]; ini = a[0]
        elif op == 'lineTo':
            if a[0] != p0: atual.append(('L', p0, a[0]))
            p0 = a[0]
        elif op == 'curveTo':
            atual.append(('C', p0, a[0], a[1], a[2])); p0 = a[2]
        elif op == 'qCurveTo':                       # TrueType: quadratica -> cubica exata
            for i in range(len(a) - 1):
                c = a[i]; e = a[i + 1] if i == len(a) - 2 else ((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2)
                h1 = (p0[0] + 2 / 3 * (c[0] - p0[0]), p0[1] + 2 / 3 * (c[1] - p0[1])); h2 = (e[0] + 2 / 3 * (c[0] - e[0]), e[1] + 2 / 3 * (c[1] - e[1]))
                atual.append(('C', p0, h1, h2, e)); p0 = e
        elif op in ('closePath', 'endPath'):
            if p0 != ini: atual.append(('L', p0, ini))
            todos.append(atual)
    return nome, [[[s[0]] + [[x / upem, y / upem] for x, y in s[1:]] for s in c] for c in todos]


def main():
    arq = sys.argv[1]; saida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dados', 'contornos.json')
    f = TTFont(arq); out = {'unidade': 'em', 'fonte': f['name'].getDebugName(4), 'altura_maiuscula': f['OS/2'].sCapHeight / f['head'].unitsPerEm if hasattr(f['OS/2'], 'sCapHeight') else None, 'letras': {}}
    for ch in GLIFOS:
        nome, C = contornos(f, ch); pts = [p for c in C for s in c for p in (s[1], s[-1])]
        # caixa pelos pontos da curva achatada (extremos reais)
        flat = []
        for c in C:
            for s in c:
                if s[0] == 'L': flat += [s[1], s[2]]
                else:
                    for k in range(33):
                        t = k / 32; flat.append([(1 - t) ** 3 * s[1][j] + 3 * t * (1 - t) ** 2 * s[2][j] + 3 * t * t * (1 - t) * s[3][j] + t ** 3 * s[4][j] for j in (0, 1)])
        x0, x1 = min(p[0] for p in flat), max(p[0] for p in flat); y0, y1 = min(p[1] for p in flat), max(p[1] for p in flat); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        out['letras'][ch] = {'glifo': nome, 'unicode': 'U+%04X' % ord(GLIFOS[ch]), 'centro_original': [cx, cy], 'largura': x1 - x0, 'altura': y1 - y0,
                             'contornos': [[[s[0]] + [[round(p[0] - cx, 7), round(p[1] - cy, 7)] for p in s[1:]] for s in c] for c in C]}
        print(ch, nome, 'larg %.4f alt %.4f' % (x1 - x0, y1 - y0), 'contornos', len(C), 'segmentos', sum(len(c) for c in C))
    json.dump(out, open(saida, 'w'), indent=0); print('->', os.path.abspath(saida))


if __name__ == '__main__': main()
