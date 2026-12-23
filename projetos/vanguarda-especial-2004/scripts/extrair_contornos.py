"""Extrai o desenho das letras usadas na vinheta (contornos TrueType) para dados/contornos.json.

A fonte comercial nao fica no repositorio; o JSON guarda so as letras necessarias.
Uso: python extrair_contornos.py ITCAvantGardeStd-Bold.ttf ITCAvantGardeStd-Demi.ttf [saida.json]
"""
import json, sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

# caracteres pedidos pelo cliente: V = U+E04F (V.alt02), A = U+E000 (A.alt01)
MAPA = {'V': 0xE04F, 'A': 0xE000}
LETRAS = 'VANGURDESPCIL'


def contornos(caminho):
    f = TTFont(caminho)
    gs, cmap = f.getGlyphSet(), f.getBestCmap()
    out = {}
    for ch in dict.fromkeys(LETRAS):
        nome = cmap[MAPA.get(ch, ord(ch))]
        pen = DecomposingRecordingPen(gs)
        gs[nome].draw(pen)
        cs, cur = [], None
        for op, a in pen.value:
            if op == 'moveTo':
                cur = [['M', list(a[0])]]
            elif op == 'lineTo':
                cur.append(['L', list(a[0])])
            elif op == 'qCurveTo':
                pts = [list(p) for p in a]
                for i, c in enumerate(pts[:-1]):
                    fim = pts[-1] if i == len(pts) - 2 else [(c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2]
                    cur.append(['Q', c, fim])
            elif op == 'curveTo':
                cur.append(['C'] + [list(p) for p in a])
            elif op in ('closePath', 'endPath'):
                cs.append(cur)
        out[ch] = {'glifo': nome, 'avanco': gs[nome].width, 'contornos': cs}
    return {'upm': f['head'].unitsPerEm, 'altura_maiuscula': f['OS/2'].sCapHeight, 'letras': out}


if __name__ == '__main__':
    bold, demi = sys.argv[1:3]
    saida = sys.argv[3] if len(sys.argv) > 3 else 'dados/contornos.json'
    json.dump({'bold': contornos(bold), 'demi': contornos(demi)}, open(saida, 'w'), separators=(',', ':'))
    print('ok', saida)
