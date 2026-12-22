"""Letreiros: ano correndo, legenda, fio arco-íris e linha do tempo. Tudo em espaço de tela, com sombra suave."""
import functools
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
CORES = ['#2f86dc', '#2fa87a', '#8fc241', '#f3d53c', '#f08a2c', '#e8482f', '#e0357a']
ANOS = (1980, 1988, 1998, 2003, 2011, 2026)


@functools.lru_cache(64)
def fonte(nome, tam):
    return ImageFont.truetype(os.path.join(AQUI, 'fontes', nome + '.ttf'), tam)


def _hex(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def arco(n):
    x = np.linspace(0, len(CORES) - 1, n)
    C = np.array([_hex(c) for c in CORES])
    return np.stack([np.interp(x, np.arange(len(CORES)), C[:, k]) for k in range(3)], 1)


def largura(txt, f, esp=0.0):
    return sum(f.getlength(ch) for ch in txt) + esp * max(0, len(txt) - 1)


@functools.lru_cache(512)
def _masc(txt, nome, tam, esp, larg_fixa):
    """máscara 8 bits de um texto com espaçamento entre letras (2x para borda limpa)."""
    f = fonte(nome, tam * 2)
    w = int(larg_fixa * 2 * len(txt) if larg_fixa else largura(txt, f, esp * 2)) + 24
    a, d = f.getmetrics()
    im = Image.new('L', (w, a + d + 16), 0)
    dr = ImageDraw.Draw(im)
    x = 12.0
    for ch in txt:
        if larg_fixa:
            dr.text((x + (larg_fixa * 2 - f.getlength(ch)) / 2, 8), ch, font=f, fill=255)
            x += larg_fixa * 2
        else:
            dr.text((x, 8), ch, font=f, fill=255)
            x += f.getlength(ch) + esp * 2
    m = np.asarray(im, np.float32) / 255
    m = m[:m.shape[0] // 2 * 2, :m.shape[1] // 2 * 2]
    return (m[::2, ::2] + m[1::2, ::2] + m[::2, 1::2] + m[1::2, 1::2]) / 4, (a + 8) / 2


def cola(img, m, x, y, cor, op):
    """mistura uma máscara na imagem na posição (x, y) subpixel."""
    h, w = m.shape
    M = np.float32([[1, 0, x - np.floor(x)], [0, 1, y - np.floor(y)]])
    m = cv2.warpAffine(m, M, (w + 1, h + 1), flags=cv2.INTER_LINEAR)
    x0, y0 = int(np.floor(x)), int(np.floor(y))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(img.shape[1], x0 + w + 1), min(img.shape[0], y0 + h + 1)
    if xa >= xb or ya >= yb:
        return
    q = (m[ya - y0:yb - y0, xa - x0:xb - x0] * op)[..., None]
    c = cor if isinstance(cor, np.ndarray) and cor.ndim == 2 else np.asarray(cor, np.float32)
    if c.ndim == 2:
        c = c[None, xa - x0:xb - x0]
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - q) + c * q


def texto(img, txt, x, y, nome='barlow-condensed-500', tam=40, cor=(1, 1, 1), op=1.0, esp=0.0, ancora='e', sombra=.55, fixa=0):
    """y = linha de base; âncora e/c/d."""
    if op <= .003 or not txt:
        return
    m, a = _masc(txt, nome, tam, esp, fixa)
    x = x - 6 - (0 if ancora == 'e' else (m.shape[1] - 12) / (2 if ancora == 'c' else 1))
    y = y - a
    if sombra:
        r = max(3, tam // 9)
        s = cv2.GaussianBlur(cv2.copyMakeBorder(m, 3 * r, 3 * r, 3 * r, 3 * r, cv2.BORDER_CONSTANT), (0, 0), r)
        cola(img, s, x - 3 * r, y - 3 * r + 2, (0, 0, 0), op * sombra)
    cola(img, m, x, y, cor, op)


def fio(img, x, y, larg, prog=1.0, esp=3, op=1.0):
    """fio com as cores da faixa do portão, crescendo da esquerda para a direita."""
    n = int(larg * np.clip(prog, 0, 1))
    if n < 2 or op <= 0:
        return
    m = np.ones((esp, n), np.float32)
    cola(img, m, x, y, arco(int(larg))[:n + 1] if n + 1 <= int(larg) else np.vstack([arco(int(larg)), arco(int(larg))[-1:]])[:n + 1], op)


@functools.lru_cache(4)
def _penumbra(h=620, w=1250, cx=250, cy=375):
    """escurecido suave atrás do letreiro, para ler bem sobre telhado, parede branca ou janela acesa."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    borda = np.clip(y / 160, 0, 1) * np.clip((w - x) / 260, 0, 1)
    q = np.exp(-(np.maximum(0, x - cx) / 330) ** 2 - ((y - cy) / 210) ** 2) * borda * borda * (3 - 2 * borda)
    return q[..., None]


def penumbra(img, op=1.0, forca=.46):
    if op > .003:
        m = _penumbra()
        img[H - m.shape[0]:, :m.shape[1]] *= 1 - forca * op * m


def ano(img, valor, legenda='', op=1.0, op_leg=None, prog=1.0, x=118, y=930, sub=''):
    """bloco do canto: ano grande + fio + legenda."""
    penumbra(img, op)
    texto(img, str(int(valor)), x, y, 'barlow-condensed-300', 176, op=op, sombra=.5, fixa=80)
    fio(img, x + 4, y + 26, 316, prog, 4, op)
    ol = op if op_leg is None else op_leg
    texto(img, legenda, x + 2, y + 76, 'jost-400', 32, op=ol, esp=.6)
    if sub:
        texto(img, sub, x + 2, y + 114, 'jost-300', 24, op=ol * .85, esp=.5)


def centro(img, linhas, op=1.0):
    """linhas = [(texto, fonte, tamanho, y, espaçamento, opacidade)]."""
    for t, f, tam, y, e, o in linhas:
        texto(img, t, W / 2, y, f, tam, op=op * o, esp=e, ancora='c')
