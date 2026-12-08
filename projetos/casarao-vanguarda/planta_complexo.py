"""Desenha a planta de implantação (vista de cima) do complexo, com legenda numerada.

Uso: python3 planta_complexo.py [saida.png]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cena.implantacao import AREAS, LOTE, PLANTACAO, QUADRAS  # noqa: E402

SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'previas/planta_complexo.png'
ESC = 3.0                      # pixels por metro
MX, MY = 70, 150               # margem da planta
W, H = 1960, 1240
F = '/usr/share/fonts/opentype/inter/'


def fonte(tam, peso='SemiBold'):
    return ImageFont.truetype(F + 'Inter-%s.otf' % peso, tam)


x0, x1, y0, y1 = LOTE


def px(x, y):
    return (MX + (x - x0) * ESC, MY + (y1 - y) * ESC)


def ret(d, r, cor, borda=None, largura=2):
    a = px(r[0], r[3])
    b = px(r[1], r[2])
    d.rounded_rectangle([a, b], radius=6, fill=cor, outline=borda, width=largura)


img = Image.new('RGB', (W, H), (246, 243, 236))
d = ImageDraw.Draw(img)

# terreno (gramado) e muro
ret(d, LOTE, (176, 208, 150), (120, 110, 95), 6)
# caminhos internos
cinza = (205, 200, 190)
for r in [(-8, 8, -176, -33), (-70, 70, -46, -36), (-140, -8, -60, -52), (8, 128, 0, 8), (-8, 8, 60, 140),
          (-70, 84, 70, 78), (46, 84, 70, 140), (-142, -70, 96, 104), (-150, -122, -48, -22)]:
    ret(d, r, cinza)

# áreas (retângulos primeiro, círculos por cima)
for i, (chave, nome, forma, g, cor) in sorted(enumerate(AREAS, start=1), key=lambda t: t[1][2] == 'circ'):
    if forma == 'ret':
        ret(d, g, cor, (60, 60, 60), 2)
        cx, cy = px((g[0] + g[1]) / 2, (g[2] + g[3]) / 2)
    else:
        cx, cy = px(g[0], g[1])
        r = g[2] * ESC
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cor, outline=(60, 60, 60), width=2)

# quadras e canteiros
for nome, r in QUADRAS:
    ret(d, r, (70, 140, 110), (255, 255, 255), 2)
    cx, cy = px((r[0] + r[1]) / 2, (r[2] + r[3]) / 2)
    d.text((cx, cy), nome, font=fonte(15), fill=(255, 255, 255), anchor='mm')
for nome, r in PLANTACAO:
    ret(d, r, (150, 120, 70) if 'estufa' not in nome else (205, 225, 215), (90, 70, 40), 2)
    cx, cy = px((r[0] + r[1]) / 2, (r[2] + r[3]) / 2)
    rotulo = nome.split(' ')[0]
    f = fonte(13)
    larg = d.textlength(rotulo, font=f)
    if larg + 8 > (r[1] - r[0]) * ESC:
        # canteiro estreito: texto na vertical
        tmp = Image.new('RGBA', (int(larg) + 6, 20), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((3, 2), rotulo, font=f, fill=(40, 30, 15))
        tmp = tmp.rotate(90, expand=True)
        img.paste(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)), tmp)
    else:
        d.text((cx, cy), rotulo, font=f, fill=(40, 30, 15), anchor='mm')

# palmeiras da alameda
for y in range(-172, -80, 12):
    for x in (-11, 11):
        cx, cy = px(x, y)
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(60, 120, 50))

# números das áreas
for i, (chave, nome, forma, g, cor) in enumerate(AREAS, start=1):
    if forma == 'ret':
        cx, cy = px((g[0] + g[1]) / 2, (g[2] + g[3]) / 2)
        if chave in ('esportes', 'plantacao'):
            cx, cy = px(g[0] + 6, g[3] - 6)
    else:
        cx, cy = px(g[0], g[1])
    r = 15
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(25, 35, 60), outline=(255, 255, 255), width=2)
    d.text((cx, cy), str(i), font=fonte(16, 'Bold'), fill=(255, 255, 255), anchor='mm')

# título
d.text((MX, 40), 'CASARÃO DA REDE VANGUARDA DE FÃS', font=fonte(44, 'Bold'), fill=(25, 35, 60))
d.text((MX, 96), 'Planta do complexo (vista de cima)  ·  terreno de 440 m × 340 m ≈ 15 hectares  ·  orçamento R$ 350 milhões',
       font=fonte(22, 'Medium'), fill=(80, 80, 90))
# faixa arco-íris
cores = [(225, 30, 120), (240, 60, 30), (250, 150, 20), (245, 215, 30), (50, 180, 60), (20, 140, 220), (60, 70, 210)]
for k, c in enumerate(cores):
    d.rectangle([MX + k * 60, 132, MX + (k + 1) * 60, 138], fill=c)

# rosa dos ventos e escala
nx, ny = px(x1 - 18, y1 - 22)
d.polygon([(nx, ny - 26), (nx - 12, ny + 12), (nx, ny + 4), (nx + 12, ny + 12)], fill=(25, 35, 60))
d.text((nx, ny + 30), 'N', font=fonte(20, 'Bold'), fill=(25, 35, 60), anchor='mm')
ex, ey = px(x0 + 10, y0 + 8)
d.rectangle([ex, ey - 8, ex + 50 * ESC, ey], fill=(25, 35, 60))
d.text((ex + 25 * ESC, ey - 22), '50 m', font=fonte(16), fill=(25, 35, 60), anchor='mm')
d.text(px(0, y0 - 4), 'ENTRADA', font=fonte(18, 'Bold'), fill=(120, 90, 40), anchor='mt')

# legenda
lx = MX + (x1 - x0) * ESC + 50
ly = MY
d.text((lx, ly - 4), 'LEGENDA', font=fonte(24, 'Bold'), fill=(25, 35, 60))
ly += 40
for i, (chave, nome, forma, g, cor) in enumerate(AREAS, start=1):
    d.ellipse([lx, ly, lx + 26, ly + 26], fill=(25, 35, 60))
    d.text((lx + 13, ly + 13), str(i), font=fonte(14, 'Bold'), fill=(255, 255, 255), anchor='mm')
    d.rectangle([lx + 34, ly + 5, lx + 50, ly + 21], fill=cor, outline=(60, 60, 60))
    d.text((lx + 58, ly + 13), nome, font=fonte(17, 'Medium'), fill=(40, 40, 50), anchor='lm')
    ly += 41
d.text((lx, ly + 10), 'A mansão tem Museu da Rede Vanguarda,\npraças de alimentação com McDonald\'s,\ncinema, boliche, salões de jogos,\ncafeteria e a coleção de carros.',
       font=fonte(16, 'Medium'), fill=(80, 80, 90), spacing=6)

os.makedirs(os.path.dirname(SAIDA) or '.', exist_ok=True)
img.save(SAIDA, optimize=True)
print('planta salva em', SAIDA)
