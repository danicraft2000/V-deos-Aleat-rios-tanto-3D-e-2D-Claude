"""Textos na tela do vídeo (camada transparente, um PNG por quadro em build/textos/NNNN.png).

Os textos seguem o roteiro aprovado: português, com o nome da turnê em inglês.
Uso: python textos.py            -> gera os 2160 quadros
     python textos.py 165 700    -> gera só esses quadros (para conferir)
"""
import math, os, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, TOTAL = 1280, 720, 24, 2160
FONTES = "/usr/share/fonts/opentype/inter/InterDisplay-{}.otf"
BRANCO = (246, 242, 234)
OURO = (232, 186, 106)
OURO2 = (244, 200, 120)
CINZA = (205, 203, 198)
M = 70  # margem


@lru_cache(None)
def fonte(peso, tam):
    return ImageFont.truetype(FONTES.format(peso), tam)


def largura(txt, f, esp):
    return sum(f.getlength(c) for c in txt) + esp * f.size * max(0, len(txt) - 1)


@lru_cache(None)
def camada(txt, peso, tam, cor, esp=0.0, sombra=0.55):
    """Texto com espaçamento entre letras e sombra difusa, recortado no tamanho certo."""
    f = fonte(peso, tam)
    lw = int(largura(txt, f, esp)) + 2
    asc, desc = f.getmetrics()
    pad = int(tam * 0.45) + 4
    img = Image.new("RGBA", (lw + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    txtl = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(txtl)
    x = pad
    for c in txt:
        d.text((x, pad), c, font=f, fill=255)
        x += f.getlength(c) + esp * tam
    if sombra:
        s = txtl.filter(ImageFilter.GaussianBlur(tam * 0.16 + 2))
        s = s.point(lambda v: int(v * sombra))
        img.paste((0, 0, 0, 255), (0, 0), s)
    cor_img = Image.new("RGBA", img.size, (*cor, 255))
    img = Image.alpha_composite(img, Image.composite(cor_img, Image.new("RGBA", img.size, (0, 0, 0, 0)), txtl))
    return img, pad, asc


def colar(base, item, x, y, alfa, ancora="esq"):
    """Cola a camada com opacidade 'alfa'. (x, y) é o início da linha de base superior do texto."""
    if alfa <= 0.003:
        return
    img, pad, asc = item
    if ancora == "centro":
        x = x - (img.width - 2 * pad) / 2
    elif ancora == "dir":
        x = x - (img.width - 2 * pad)
    if alfa < 0.999:
        a = img.getchannel("A").point(lambda v: int(v * alfa))
        img = img.copy()
        img.putalpha(a)
    base.alpha_composite(img, (int(round(x - pad)), int(round(y - pad))))


def linha_ouro(base, x0, x1, y, alfa, esp=2):
    if alfa <= 0.003:
        return
    d = ImageDraw.Draw(base)
    d.rectangle((int(x0), int(y), int(x1), int(y + esp - 1)), fill=(*OURO, int(220 * alfa)))


@lru_cache(None)
def veu(nome):
    """Escurecimento suave atrás dos textos (elipse), para ler bem sobre fundos claros."""
    import numpy as np
    cx, cy, rx, ry, amax = {"baixo": (0, H, 900, 380, 0.74), "centro": (W / 2, H / 2 - 50, 700, 190, 0.5),
                            "cima": (0, 0, 640, 320, 0.55)}[nome]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    a = np.clip(1 - d, 0, 1) ** 1.6 * amax
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def aplicar_veu(base, nome, alfa):
    if alfa <= 0.003:
        return
    v = veu(nome)
    if alfa < 0.999:
        v = v.copy()
        v.putalpha(v.getchannel("A").point(lambda x: int(x * alfa)))
    base.alpha_composite(v)


def suave(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def janela(t, a, b, ent=0.45, sai=0.45):
    """Opacidade de um texto visível entre a e b segundos, com entrada e saída suaves."""
    return suave((t - a) / ent) * (1 - suave((t - (b - sai)) / sai))


def subida(t, a, dist=14, dur=0.6):
    """Deslocamento vertical da entrada (o texto sobe um pouco enquanto aparece)."""
    return dist * (1 - suave((t - a) / dur))


def tempo(f):
    return (f - 1) / FPS


def hora_do_dia(f):
    # mesma curva da tomada 03 (quadros 337 a 576): 11:00 -> 20:30
    t0, t1 = tempo(337), tempo(576)
    u = (tempo(f) - t0) / (t1 - t0)
    return 11.0 + 9.5 * suave(u * 1.04)


def bloco_ranking(img, t, a, b, pos, nome, extra=None):
    al = janela(t, a, b)
    aplicar_veu(img, "baixo", al)
    dy = subida(t, a)
    x, y = M, H - M - (150 if extra else 118)
    colar(img, camada(pos, "Black", 96, OURO, 0.0), x, y - 22 + dy, al)
    xx = x + 130 if pos != "1º" else x + 112
    colar(img, camada("MAIS TOCADA", "Bold", 22, OURO2, 0.32), xx, y + 2 + dy, al)
    colar(img, camada(nome, "ExtraBold", 50, BRANCO, 0.04), xx, y + 32 + dy, al)
    if extra:
        al2 = janela(t, a + 0.7, b)
        colar(img, camada(extra, "Medium", 26, OURO, 0.22), xx, y + 98 + subida(t, a + 0.7), al2)


CORTES_BANDA = [(1105, "1 BATERIA  ·  2 SINTETIZADORES"), (1153, "2 GUITARRAS  ·  1 BAIXO"), (1201, "3 VIOLINOS"),
                (1249, "1 VOCALISTA  ·  3 BACKING VOCALS"), (1297, "13 MÚSICOS NO PALCO")]
CIDADES = ["LONDRES", "NOVA YORK", "LAS VEGAS", "MÉXICO", "URUGUAI", "ARGENTINA",
           "BRASIL", "CHILE", "FRANÇA", "ALEMANHA", "ESPANHA"]


def quadro(f):
    t = tempo(f)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 1. abertura: 2034, depois o nome e a turnê
    al = janela(t, 0.5, 2.7, 0.6, 0.5)
    aplicar_veu(img, "centro", max(al, janela(t, 3.0, 6.75, 0.6, 0.5)))
    if al > 0:
        colar(img, camada("2034", "Black", 190, BRANCO, 0.06, 0.45), W / 2, H / 2 - 118 - 6 * suave(t / 2.7), al, "centro")
    al = janela(t, 3.0, 6.75, 0.6, 0.5)
    if al > 0:
        colar(img, camada("THE MEGA BORGES", "ExtraBold", 74, BRANCO, 0.16, 0.5), W / 2, H / 2 - 80 + subida(t, 3.0), al, "centro")
        wl = largura("WORLD TOUR", fonte("Bold", 30), 0.6)
        al2 = janela(t, 3.5, 6.75, 0.6, 0.5)
        colar(img, camada("WORLD TOUR", "Bold", 30, OURO2, 0.6, 0.7), W / 2, H / 2 + 14 + subida(t, 3.5), al2, "centro")
        linha_ouro(img, W / 2 - wl / 2 - 150, W / 2 - wl / 2 - 26, H / 2 + 34, al2)
        linha_ouro(img, W / 2 + wl / 2 + 26, W / 2 + wl / 2 + 150, H / 2 + 34, al2)
    # 2. portões
    al = janela(t, 7.6, 13.6)
    aplicar_veu(img, "baixo", al)
    if al > 0:
        dy = subida(t, 7.6)
        colar(img, camada("10:00", "Bold", 86, BRANCO, 0.02), M, H - M - 132 + dy, al)
        linha_ouro(img, M, M + 64, H - M - 34 + dy, al, 3)
        colar(img, camada("PORTÕES ABERTOS", "SemiBold", 28, BRANCO, 0.3), M, H - M - 22 + dy, al)
    # 3. relógio do dia inteiro
    al = janela(t, 14.4, 23.7)
    aplicar_veu(img, "baixo", al)
    if al > 0:
        dy = subida(t, 14.4)
        h = hora_do_dia(f)
        hh, mm = int(h), int((h - int(h)) * 60)
        mm -= mm % 5
        x = M
        for c in f"{hh:02d}:{mm:02d}":  # dígitos em largura fixa, para o relógio não "pular"
            cw = 54 if c != ":" else 26
            colar(img, camada(c, "Bold", 86, BRANCO, 0.0), x + cw / 2, H - M - 132 + dy, al, "centro")
            x += cw
        linha_ouro(img, M, M + 64, H - M - 34 + dy, al, 3)
        colar(img, camada("4 A 5 SHOWS DE ABERTURA", "SemiBold", 28, BRANCO, 0.3), M, H - M - 22 + dy, al)
        colar(img, camada("11:00 → 20:30", "SemiBold", 22, OURO2, 0.3), M, H - M - 160 + dy, al)
    # 4. 21:25
    al = janela(t, 24.7, 29.6, 0.6, 0.5)
    aplicar_veu(img, "cima", al)
    if al > 0:
        colar(img, camada("21:25", "Bold", 96, BRANCO, 0.03), M, 44 + subida(t, 24.7), al)
        linha_ouro(img, M, M + 64, 160 + subida(t, 24.7), al, 3)
        colar(img, camada("HORA DO SHOW", "SemiBold", 24, OURO2, 0.32), M, 172 + subida(t, 25.1), janela(t, 25.1, 29.6))
    # 5. música de abertura
    al = janela(t, 31.2, 39.3)
    aplicar_veu(img, "baixo", al)
    if al > 0:
        dy = subida(t, 31.2)
        colar(img, camada("MÚSICA DE ABERTURA", "SemiBold", 22, OURO, 0.34), M, H - M - 100 + dy, al)
        colar(img, camada("ROCK OF IN TRAIN", "ExtraBold", 62, BRANCO, 0.06), M, H - M - 70 + dy, al)
    # 7. a banda: um rótulo por corte
    for k, (f0, txt) in enumerate(CORTES_BANDA):
        a, b = tempo(f0) + 0.15, tempo(f0 + 48) - 0.05
        al = janela(t, a, b, 0.25, 0.2)
        aplicar_veu(img, "baixo", al * 0.8)
        if al > 0:
            dy = subida(t, a, 10, 0.35)
            linha_ouro(img, M, M + 48, H - M - 52 + dy, al, 3)
            colar(img, camada(txt, "Bold", 36, BRANCO, 0.1), M, H - M - 40 + dy, al)
    # 8, 9, 10: as mais tocadas
    bloco_ranking(img, t, 56.5, 63.6, "3º", "UNEXPECTANSE PART FINAL")
    bloco_ranking(img, t, 64.5, 71.6, "2º", "WARS")
    bloco_ranking(img, t, 72.5, 79.6, "1º", "IT'S MY MIND", "10:25 DE MÚSICA")
    # 11. encerramento: turnê, cidades e o serviço
    if t >= 86.0:
        al = janela(t, 86.3, 90.4, 0.5, 0.5)
        wl = largura("WORLD TOUR 2034", fonte("SemiBold", 30), 0.55)
        colar(img, camada("WORLD TOUR 2034", "SemiBold", 30, OURO, 0.55), W / 2, 448 + subida(t, 86.3, 10), al, "centro")
        linha_ouro(img, W / 2 - wl / 2 - 120, W / 2 - wl / 2 - 24, 467, al)
        linha_ouro(img, W / 2 + wl / 2 + 24, W / 2 + wl / 2 + 120, 467, al)
        for li, grupo in enumerate((CIDADES[:6], CIDADES[6:])):
            txts = [camada(c, "SemiBold", 21, BRANCO, 0.16) for c in grupo]
            sep = camada("·", "SemiBold", 21, OURO, 0.0)
            ws = [it[0].width - 2 * it[1] for it in txts]
            gap = 34
            tot = sum(ws) + gap * (len(ws) - 1)
            x = W / 2 - tot / 2
            for k, (it, wk) in enumerate(zip(txts, ws)):
                n = li * 6 + k
                a = 86.8 + 0.09 * n
                colar(img, it, x, 512 + 34 * li + subida(t, a, 8, 0.35), janela(t, a, 90.4, 0.3, 0.5))
                if k < len(ws) - 1:
                    colar(img, sep, x + wk + gap / 2, 512 + 34 * li, janela(t, a, 90.4, 0.3, 0.5), "centro")
                x += wk + gap
        colar(img, camada("PORTÕES 10H  ·  SHOW 21H25  ·  2H40 DE SHOW", "Bold", 25, BRANCO, 0.2), W / 2, 610 + subida(t, 88.0, 8),
              janela(t, 88.0, 90.4, 0.4, 0.5), "centro")
    return img


def main():
    pasta = os.path.join(AQUI, "build", "textos")
    os.makedirs(pasta, exist_ok=True)
    args = [int(a) for a in sys.argv[1:]]
    quadros = args or range(1, TOTAL + 1)
    for f in quadros:
        quadro(f).save(os.path.join(pasta, f"{f:04d}.png"), compress_level=3)
    print(f"{len(quadros)} quadros de texto em {pasta}")


if __name__ == "__main__":
    main()
