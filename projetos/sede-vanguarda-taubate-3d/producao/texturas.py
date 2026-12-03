"""Gera as texturas 2D usadas na cena 3D (Pillow + NumPy).

Saída em build/texturas/:
  link_vanguarda.png      logo do Link Vanguarda (telas do estúdio de 2012)
  placa_inauguracao.png   placa de aço escovado da recepção
  led_central.png         faixa de LED vermelho "CENTRAL VANGUARDA" (rolagem)
  relogio_led.png         relógio de LED do estúdio
  relogio_parede.png      relógio analógico da redação
  tela_espelho_*.png      telas dos computadores da redação
  tv_*.png                TVs da redação e da recepção
  quadro_pauta.png        quadro branco da redação
  puxe.png                adesivo "PUXE" da porta de vidro
  bancada_v.png           frente da bancada do estúdio (V arco-íris)

Uso: python3 texturas.py [pasta_saida]
"""
import os
import sys
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(AQUI)
FONTE_AG = os.path.join(PROJ, "material", "fontes", "ITCAvantGardeStd-Bold.ttf")
DEJAVU_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LIB_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
LIB = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# Caracteres especiais da ITC Avant Garde enviados pelo usuário
V_ESP = ""   # V com a haste esquerda reta
A_ESP = ""   # A com a haste direita reta
VANGUARDA = V_ESP + A_ESP + "NGU" + A_ESP + "RD" + A_ESP

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJ, "build", "texturas")
os.makedirs(OUT, exist_ok=True)


def fonte(caminho, tam):
    if not os.path.exists(caminho):
        caminho = LIB_B if os.path.exists(LIB_B) else DEJAVU_B
    return ImageFont.truetype(caminho, tam)


def arco_iris(t):
    """Degradê arco-íris das faixas (t=0 azul no alto ... t=1 magenta embaixo)."""
    pts = [(0.00, (40, 70, 230)), (0.16, (0, 170, 240)), (0.33, (40, 200, 80)),
           (0.50, (250, 230, 30)), (0.66, (255, 150, 20)), (0.83, (240, 40, 40)),
           (1.00, (220, 20, 140))]
    t = np.clip(t, 0, 1)
    out = np.zeros(np.shape(t) + (3,), np.float32)
    for (t0, c0), (t1, c1) in zip(pts[:-1], pts[1:]):
        m = (t >= t0) & (t <= t1)
        k = ((t - t0) / (t1 - t0))[m][..., None]
        out[m] = np.array(c0) * (1 - k) + np.array(c1) * k
    return out


def mascara_texto(texto, fnt, pad=20, espaco=0):
    """Máscara L do texto (com espaçamento extra entre letras opcional)."""
    larg = 0
    for ch in texto:
        larg += fnt.getlength(ch) + espaco
    asc, desc = fnt.getmetrics()
    im = Image.new("L", (int(larg) + 2 * pad, asc + desc + 2 * pad), 0)
    d = ImageDraw.Draw(im)
    x = pad
    for ch in texto:
        d.text((x, pad), ch, font=fnt, fill=255)
        x += fnt.getlength(ch) + espaco
    bb = im.getbbox()
    return im.crop((bb[0] - 2, bb[1] - 2, bb[2] + 2, bb[3] + 2))


def cisalhar(mask, k):
    """Inclina (itálico) a máscara: x' = x + k*(h - y)."""
    w, h = mask.size
    extra = int(abs(k) * h) + 4
    return mask.transform((w + extra, h), Image.AFFINE, (1, k, -k * h, 0, 1, 0),
                          resample=Image.BICUBIC)


def degrade_vertical(w, h, cores):
    ys = np.linspace(0, 1, h)[:, None]
    arr = np.zeros((h, w, 3), np.float32)
    for (t0, c0), (t1, c1) in zip(cores[:-1], cores[1:]):
        m = ((ys >= t0) & (ys <= t1))[:, 0]
        k = ((ys[m] - t0) / (t1 - t0))
        arr[m] = (np.array(c0)[None, None] * (1 - k[..., None]) + np.array(c1)[None, None] * k[..., None])
    return arr


# ---------------------------------------------------------------- Link Vanguarda
def logo_link(W=1920, H=1080, ss=2):
    w, h = W * ss, H * ss
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.5, h * 1.13
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy) / ss
    phi = np.degrees(np.arctan2(dx, -dy))   # 0 = para cima
    img = np.zeros((h, w, 3), np.float32)
    img[:] = (2, 4, 12)
    # brilho azul ao fundo
    glow = np.exp(-((r - 420) / 520) ** 2) * 0.9
    img += glow[..., None] * np.array([8, 26, 70])
    r0, passo, esp = 175.0, 92.0, 60.0
    q = (r - r0) / passo
    idx = np.floor(q)
    t = (r - r0 - idx * passo) / esp            # 0..1 dentro da faixa
    dentro = (t >= 0) & (t <= 1) & (idx >= 0)
    # cortes (segmentos) em ângulos fixos, com fresta de ~1.6 graus
    # cortes alternados por faixa (como no logo original: segmentos desencontrados)
    jog = (np.mod(idx, 3) - 1) * 7.0
    cortes = np.stack([-64.0 - jog, -36.0 + jog, 36.0 - jog, 64.0 + jog], -1)
    dist_corte = np.min(np.abs(phi[..., None] - cortes), axis=-1)
    fresta = 2.2 * 300.0 / np.maximum(r, 120)
    usa_corte = (idx < 7) | (np.abs(phi) > 50)
    dist_corte = np.where(usa_corte, dist_corte, 99.0)
    dentro &= dist_corte > fresta
    # perfil 3D da barra: bordas escuras, centro claro, filete de brilho em cima
    perfil = np.maximum(np.sin(np.clip(t, 0, 1) * math.pi), 0) ** 0.6
    brilho = np.exp(-((t - 0.82) / 0.07) ** 2) * 0.9 + np.exp(-((t - 0.25) / 0.12) ** 2) * 0.25
    centro = np.cos(np.radians(np.clip(phi, -90, 90))) ** 2   # mais ciano no meio
    base = (np.array([10, 45, 170])[None, None] * (1 - centro[..., None]) +
            np.array([40, 170, 235])[None, None] * centro[..., None])
    perto = np.clip(1.25 - idx / 12.0, 0.45, 1.2)              # faixas internas mais claras
    cor = base * (0.35 + 0.75 * perfil[..., None]) * perto[..., None]
    cor += brilho[..., None] * np.array([150, 205, 255]) * (0.5 + 0.5 * centro[..., None])
    # pontas chanfradas perto das frestas
    ponta = np.clip(1 - (dist_corte - fresta) / 2.5, 0, 1)
    cor += ponta[..., None] * np.array([60, 110, 200]) * 0.6
    img = np.where(dentro[..., None], cor, img)
    # vinheta
    vin = 1 - 0.55 * (((xx / w - 0.5) * 1.6) ** 2 + ((yy / h - 0.5) * 1.3) ** 2)
    img *= np.clip(vin, 0.25, 1)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    # brilho (bloom) das barras
    bl = im.filter(ImageFilter.GaussianBlur(18 * ss))
    im = ImageChops.add(im, bl.point(lambda v: v * 0.35))
    d = ImageDraw.Draw(im)

    # LINK: letras retas, brancas, bem espaçadas, com leve extrusão
    S = 64 * ss
    topo, base_y = 300 * ss, 640 * ss
    def letras(dd, off=(0, 0), cor=(255, 255, 255)):
        ox, oy = off
        L = 392 * ss
        dd.rectangle([L + ox, topo + oy, L + S + ox, base_y + oy], fill=cor)
        dd.rectangle([L + ox, 532 * ss - S + oy, L + 200 * ss + ox, 532 * ss + oy], fill=cor)
        I = 720 * ss
        dd.rectangle([I + ox, topo + oy, I + S + ox, base_y + oy], fill=cor)
        N = 965 * ss
        dd.rectangle([N + ox, topo + oy, N + S + ox, base_y + oy], fill=cor)
        dd.rectangle([N + 214 * ss + ox, topo + oy, N + 214 * ss + S + ox, base_y + oy], fill=cor)
        dd.polygon([(N + ox, topo + oy), (N + S * 1.25 + ox, topo + oy),
                    (N + 214 * ss + S + ox, base_y + oy), (N + 214 * ss - S * 0.25 + ox, base_y + oy)], fill=cor)
        K = 1300 * ss
        dd.rectangle([K + ox, topo + oy, K + S + ox, base_y + oy], fill=cor)
        dd.polygon([(K + S - 4 + ox, 470 * ss + oy), (K + 205 * ss + ox, topo + oy),
                    (K + 205 * ss + S * 1.3 + ox, topo + oy), (K + S + 40 * ss + ox, 520 * ss + oy)], fill=cor)
        dd.polygon([(K + S + 10 * ss + ox, 455 * ss + oy), (K + S + 70 * ss + ox, 430 * ss + oy),
                    (K + 240 * ss + S * 0.6 + ox, base_y + oy), (K + 170 * ss + ox, base_y + oy)], fill=cor)
    sombra = Image.new("L", im.size, 0)
    letras(ImageDraw.Draw(sombra), (14 * ss, 18 * ss), 255)
    sombra = sombra.filter(ImageFilter.GaussianBlur(10 * ss))
    im.paste((0, 0, 0), (0, 0), sombra.point(lambda v: v * 0.8))
    for k in range(10, 0, -1):     # extrusão cinza
        letras(d, (k * ss, k * ss), (120 + k * 5, 128 + k * 5, 145 + k * 5))
    mask_l = Image.new("L", im.size, 0)
    letras(ImageDraw.Draw(mask_l), (0, 0), 255)
    grad = Image.fromarray(degrade_vertical(w, h, [(0, (255, 255, 255)), (0.45, (250, 252, 255)),
                                                   (0.6, (205, 215, 232)), (1, (190, 200, 220))]).astype(np.uint8))
    im.paste(grad, (0, 0), mask_l)

    # faixa branca
    fy0, fy1 = 532 * ss, 728 * ss
    sh = Image.new("L", im.size, 0)
    ImageDraw.Draw(sh).rectangle([0, fy0 + 10 * ss, w, fy1 + 16 * ss], fill=200)
    sh = sh.filter(ImageFilter.GaussianBlur(12 * ss))
    im.paste((0, 0, 0), (0, 0), sh)
    faixa = degrade_vertical(w, fy1 - fy0, [(0, (255, 255, 255)), (0.7, (246, 247, 250)), (1, (226, 230, 238))])
    im.paste(Image.fromarray(faixa.astype(np.uint8)), (0, fy0))

    # VANGUARDA azul em itálico (com o V e o A especiais)
    fnt = fonte(FONTE_AG, 205 * ss)
    m = mascara_texto(VANGUARDA, fnt, espaco=6 * ss)
    m = cisalhar(m, 0.30)
    alvo_w = 1180 * ss
    m = m.resize((alvo_w, int(m.height * alvo_w / m.width)), Image.LANCZOS)
    mw, mh = m.size
    px, py = (w - mw) // 2, (fy0 + fy1) // 2 - mh // 2
    contorno = m.filter(ImageFilter.MaxFilter(9))
    sombra = contorno.filter(ImageFilter.GaussianBlur(6 * ss))
    im.paste((10, 20, 60), (px + 6 * ss, py + 8 * ss), sombra.point(lambda v: v * 0.55))
    im.paste((12, 22, 95), (px, py), contorno)
    g = degrade_vertical(mw, mh, [(0, (150, 200, 255)), (0.18, (70, 130, 255)), (0.5, (25, 70, 225)),
                                  (0.52, (18, 52, 190)), (1, (30, 80, 230))])
    im.paste(Image.fromarray(g.astype(np.uint8)), (px, py), m)
    # brilho no topo das letras
    alto = ImageChops.subtract(m, ImageChops.offset(m, 0, 7 * ss))
    im.paste((215, 235, 255), (px, py), alto.point(lambda v: v * 0.7))
    return im.resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------- Placa de inauguração
def v_logo(tam, ss=1):
    """V da Vanguarda: duas fitas prateadas com o lado de dentro em arco-íris."""
    W = H = tam
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H
    out = np.zeros((H, W, 4), np.float32)
    for lado in (-1, 1):
        # eixo da fita: do topo (0.5+lado*0.36, 0.05) até o vértice (0.5, 0.95)
        x_top, x_bot = 0.5 + lado * 0.34, 0.5 + lado * 0.035
        k = (v - 0.04) / 0.92
        xc = x_top + (x_bot - x_top) * k
        larg = 0.15 - 0.085 * k
        dist = (u - xc) * lado      # >0 para fora, <0 para dentro
        dentro = (np.abs(dist) <= larg) & (k >= 0) & (k <= 1)
        # parte de fora prateada, faixa de dentro arco-íris
        prata = 150 + 90 * np.cos((dist / np.maximum(larg, 1e-3)) * 1.4) + 30 * (1 - k)
        cor = np.stack([prata, prata + 3, prata + 8], -1)
        ai = arco_iris(k * 0.95 + 0.02)
        mix = np.clip((-dist / np.maximum(larg, 1e-3) + 0.1) * 2.5, 0, 1)[..., None]
        cor = cor * (1 - mix) + ai * mix
        out[dentro, :3] = cor[dentro]
        out[dentro, 3] = 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def escovado(w, h, base=170, amp=22, seed=1):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h, w)).astype(np.float32)
    im = Image.fromarray(np.clip(128 + n * 60, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.BoxBlur(1)).resize((w // 8, h), Image.BILINEAR).resize((w, h), Image.BICUBIC)
    a = (np.asarray(im, np.float32) - 128) / 60
    grad = np.linspace(1.05, 0.9, h)[:, None]
    val = (base + a * amp) * grad
    return np.stack([val, val + 2, val + 6], -1)


def placa(W=1400, H=1000):
    arr = escovado(W, H, 172, 18)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    vl = v_logo(330)
    im.paste(vl, (W // 2 - 165, 60), vl)
    fnt = fonte(FONTE_AG, 120)
    m = mascara_texto(VANGUARDA, fnt, espaco=2)
    m = m.resize((560, int(m.height * 560 / m.width)), Image.LANCZOS)
    x = W // 2 - m.width // 2
    im.paste((70, 72, 78), (x + 2, 420 + 2), m)
    im.paste((92, 95, 102), (x, 420), m)
    f2 = fonte(LIB_B, 40)
    t = "INAUGURADA EM 21 DE AGOSTO DE 2003"
    tw = d.textlength(t, font=f2)
    d.text(((W - tw) / 2, 540), t, font=f2, fill=(80, 82, 88))
    f3 = fonte(LIB, 22)
    colunas = [["REDE VANGUARDA", "Emissora afiliada", "Vale do Paraíba"],
               ["SEDE DE TAUBATÉ", "Jornalismo regional", "Estúdio e redação"],
               ["TAUBATÉ · SP", "Sinal digital", "Desde 2003"]]
    for i, col in enumerate(colunas):
        for j, linha in enumerate(col):
            lw = d.textlength(linha, font=f3)
            d.text((W * (0.2 + 0.3 * i) - lw / 2, 720 + j * 38), linha, font=f3, fill=(95, 97, 104))
    # parafusos
    for (px, py) in [(40, 40), (W - 40, 40), (40, H - 40), (W - 40, H - 40)]:
        d.ellipse([px - 12, py - 12, px + 12, py + 12], fill=(140, 142, 148), outline=(90, 92, 98), width=3)
    return im


# ---------------------------------------------------------------- LED vermelho
def faixa_led(texto="CENTRAL VANGUARDA   •   LINK VANGUARDA   •   ", linhas=12, rep=2, celula=10):
    f = ImageFont.truetype(DEJAVU_B, 11)
    t = texto * rep
    w = int(f.getlength(t)) + 8
    m = Image.new("L", (w, linhas), 0)
    ImageDraw.Draw(m).text((2, -2), t, font=f, fill=255)
    a = (np.asarray(m) > 110)
    H, W = linhas * celula, w * celula
    yy, xx = np.mgrid[0:H, 0:W]
    cy, cx = yy // celula, xx // celula
    fy, fx = (yy % celula) / celula - 0.5, (xx % celula) / celula - 0.5
    disco = np.clip(1 - (np.hypot(fx, fy) / 0.42) ** 4, 0, 1)
    on = a[cy, cx]
    r = np.where(on, 255 * disco, 70 * disco)
    g = np.where(on, 40 * disco, 4 * disco)
    b = np.where(on, 30 * disco, 4 * disco)
    return Image.fromarray(np.stack([r, g, b], -1).astype(np.uint8))


def relogio_led(texto="12:00"):
    W, H = 640, 220
    im = Image.new("RGB", (W, H), (6, 4, 4))
    d = ImageDraw.Draw(im)
    segs = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
            "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcfgd"}
    def digito(x0, ch):
        w, h, e = 100, 170, 16
        pos = {"a": [(x0 + e, 25), (x0 + w - e, 25 + e)], "d": [(x0 + e, 25 + h - e), (x0 + w - e, 25 + h)],
               "g": [(x0 + e, 25 + h / 2 - e / 2), (x0 + w - e, 25 + h / 2 + e / 2)],
               "f": [(x0, 25 + e), (x0 + e, 25 + h / 2 - e / 2)], "b": [(x0 + w - e, 25 + e), (x0 + w, 25 + h / 2 - e / 2)],
               "e": [(x0, 25 + h / 2 + e / 2), (x0 + e, 25 + h - e)], "c": [(x0 + w - e, 25 + h / 2 + e / 2), (x0 + w, 25 + h - e)]}
        for s, ((a, b), (c, dd)) in pos.items():
            cor = (255, 30, 20) if s in segs[ch] else (40, 6, 6)
            d.rounded_rectangle([a, b, c, dd], radius=5, fill=cor)
    x = 40
    for ch in texto:
        if ch == ":":
            d.ellipse([x + 10, 80, x + 30, 100], fill=(255, 30, 20))
            d.ellipse([x + 10, 140, x + 30, 160], fill=(255, 30, 20))
            x += 50
        else:
            digito(x, ch)
            x += 135
    return im


def relogio_parede(hora=11, minuto=58):
    S = 800
    im = Image.new("RGB", (S, S), (245, 245, 242))
    d = ImageDraw.Draw(im)
    c = S / 2
    d.ellipse([10, 10, S - 10, S - 10], fill=(250, 250, 248), outline=(30, 30, 32), width=34)
    for i in range(60):
        a = math.radians(i * 6)
        r1 = c - 60 if i % 5 == 0 else c - 48
        r0 = c - 95 if i % 5 == 0 else c - 62
        wd = 14 if i % 5 == 0 else 5
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))],
               fill=(25, 25, 28), width=wd)
    f = fonte(LIB_B, 64)
    for n in range(1, 13):
        a = math.radians(n * 30)
        t = str(n)
        tw = d.textlength(t, font=f)
        d.text((c + (c - 160) * math.sin(a) - tw / 2, c - (c - 160) * math.cos(a) - 38), t, font=f, fill=(25, 25, 28))
    ah = math.radians((hora % 12 + minuto / 60) * 30)
    am = math.radians(minuto * 6)
    d.line([(c, c), (c + 190 * math.sin(ah), c - 190 * math.cos(ah))], fill=(20, 20, 22), width=26)
    d.line([(c, c), (c + 290 * math.sin(am), c - 290 * math.cos(am))], fill=(20, 20, 22), width=16)
    d.line([(c - 60 * math.sin(am + 0.9), c + 60 * math.cos(am + 0.9)), (c + 310 * math.sin(am + 0.9), c - 310 * math.cos(am + 0.9))],
           fill=(200, 20, 20), width=6)
    d.ellipse([c - 22, c - 22, c + 22, c + 22], fill=(200, 20, 20))
    return im


# ---------------------------------------------------------------- Telas da redação
def tela_espelho(variante=0, W=1280, H=800):
    im = Image.new("RGB", (W, H), (236, 239, 244))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 42], fill=(30, 60, 140))
    ft = fonte(LIB_B, 22)
    fr = fonte(LIB, 21)
    fm = fonte(MONO, 19)
    titulos = ["ESPELHO · LINK VANGUARDA · TAUBATÉ", "TEXTO · VT · LAUDA", "AGENDA DE PAUTAS", "CHAT DA REDAÇÃO"]
    d.text((16, 9), titulos[variante % 4], font=ft, fill=(255, 255, 255))
    d.rectangle([0, 42, W, 80], fill=(214, 220, 232))
    if variante % 2 == 0:
        cols = [("PÁG", 20), ("RETRANCA", 110), ("TIPO", 640), ("REPÓRTER", 790), ("TEMPO", 1010), ("OK", 1170)]
        for c, x in cols:
            d.text((x, 50), c, font=ft, fill=(40, 50, 70))
        itens = ["ABERTURA", "ESCALADA", "TRÂNSITO NA VIA DUTRA", "CHUVA NO VALE DO PARAÍBA", "VACINAÇÃO EM TAUBATÉ",
                 "FEIRA DE ARTESANATO", "PREVISÃO DO TEMPO", "ESPORTE REGIONAL", "AGENDA CULTURAL",
                 "BLOCO 2: SAÚDE", "ENTREVISTA AO VIVO", "LINK SÃO JOSÉ", "ENCERRAMENTO"]
        tipos = ["CAB", "VIVO", "VT", "NOTA", "VT", "NC", "ARTE", "VT", "NOTA", "CAB", "VIVO", "LINK", "CAB"]
        for i, (it, tp) in enumerate(zip(itens, tipos)):
            y = 92 + i * 52
            if i % 2:
                d.rectangle([0, y - 8, W, y + 44], fill=(226, 231, 240))
            if i == 4 + variante:
                d.rectangle([0, y - 8, W, y + 44], fill=(255, 236, 150))
            d.text((24, y), f"{i + 1:02d}", font=fr, fill=(40, 40, 50))
            d.text((110, y), it, font=fr, fill=(20, 20, 30))
            d.text((640, y), tp, font=fr, fill=(30, 70, 150))
            d.text((790, y), "—", font=fr, fill=(80, 80, 90))
            d.text((1010, y), f"0{(i * 7) % 3}:{(i * 23) % 60:02d}", font=fm, fill=(20, 20, 30))
            d.ellipse([1176, y + 4, 1194, y + 22], fill=(40, 170, 70) if i < 7 else (200, 200, 205))
    else:
        import random
        rnd = random.Random(variante)
        y = 100
        palavras = ("o a de que em para com na no do da prefeitura cidade moradores taubaté vale rua trânsito "
                    "obras chuva previsão saúde escola feira evento região rodovia dutra centro bairro").split()
        while y < H - 40:
            n = rnd.randint(8, 14)
            linha = " ".join(rnd.choice(palavras) for _ in range(n)).upper()
            d.text((40, y), linha, font=fm, fill=(30, 30, 40))
            y += 34 if rnd.random() > 0.15 else 60
        d.rectangle([W - 300, 100, W - 30, 360], fill=(255, 255, 255), outline=(160, 170, 190))
        d.text((W - 285, 112), "TEMPO: 01:42", font=ft, fill=(30, 60, 140))
    return im


def tv_previsao(W=1280, H=720):
    im = Image.fromarray(degrade_vertical(W, H, [(0, (20, 70, 160)), (1, (8, 30, 90))]).astype(np.uint8))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(5)
    # mancha do "mapa" do Vale
    pts = [(220, 470), (380, 330), (560, 300), (760, 250), (980, 230), (1110, 300), (1080, 430),
           (860, 470), (640, 520), (420, 560)]
    d.polygon(pts, fill=(60, 150, 80), outline=(200, 230, 200))
    f = fonte(LIB_B, 34)
    fb = fonte(LIB_B, 54)
    d.text((60, 40), "PREVISÃO DO TEMPO", font=fb, fill=(255, 255, 255))
    for (x, y, nome, t) in [(420, 420, "TAUBATÉ", "31°"), (700, 330, "S. J. CAMPOS", "30°"),
                            (930, 280, "JACAREÍ", "29°"), (300, 500, "GUARATINGUETÁ", "32°")]:
        d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=(255, 210, 40))
        d.text((x + 22, y - 40), nome, font=f, fill=(255, 255, 255))
        d.text((x + 22, y), t, font=fb, fill=(255, 230, 80))
    d.ellipse([1040, 520, 1200, 680], fill=(255, 200, 30))
    return im


def tv_barras(W=1280, H=720):
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    cores = [(192, 192, 192), (192, 192, 0), (0, 192, 192), (0, 192, 0), (192, 0, 192), (192, 0, 0), (0, 0, 192)]
    bw = W / 7
    for i, c in enumerate(cores):
        d.rectangle([i * bw, 0, (i + 1) * bw, H * 0.67], fill=c)
    inv = [(0, 0, 192), (19, 19, 19), (192, 0, 192), (19, 19, 19), (0, 192, 192), (19, 19, 19), (192, 192, 192)]
    for i, c in enumerate(inv):
        d.rectangle([i * bw, H * 0.67, (i + 1) * bw, H * 0.75], fill=c)
    d.rectangle([0, H * 0.75, W, H], fill=(16, 16, 16))
    d.rectangle([0, H * 0.75, W * 0.18, H], fill=(0, 33, 76))
    d.rectangle([W * 0.18, H * 0.75, W * 0.36, H], fill=(255, 255, 255))
    return im


def tv_v_vanguarda(W=1280, H=720):
    im = Image.fromarray(degrade_vertical(W, H, [(0, (235, 238, 245)), (1, (175, 185, 205))]).astype(np.uint8))
    vl = v_logo(430)
    im.paste(vl, (W // 2 - 215, 60), vl)
    fnt = fonte(FONTE_AG, 120)
    m = mascara_texto(VANGUARDA, fnt, espaco=2)
    m = m.resize((620, int(m.height * 620 / m.width)), Image.LANCZOS)
    im.paste((60, 64, 75), (W // 2 - 310, 520), m)
    return im


def quadro_pauta(W=1600, H=1000):
    im = Image.new("RGB", (W, H), (246, 247, 248))
    d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf", 64) \
        if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf") else fonte(DEJAVU_B, 64)
    f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf", 44) \
        if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf") else fonte(DEJAVU, 44)
    d.text((70, 50), "PAUTA DO DIA", font=f1, fill=(200, 30, 40))
    linhas = ["• Trânsito na Via Dutra", "• Chuva no Vale do Paraíba", "• Vacinação nos postos",
              "• Feira de artesanato", "• Esporte: rodada do fim de semana", "• Link ao vivo: 12h"]
    for i, l in enumerate(linhas):
        d.text((90, 180 + i * 110), l, font=f2, fill=(30, 50, 150))
    d.line([(70, 145), (720, 140)], fill=(200, 30, 40), width=6)
    d.rectangle([1050, 180, 1500, 640], outline=(30, 120, 60), width=5)
    d.text((1080, 200), "PLANTÃO", font=f2, fill=(30, 120, 60))
    d.text((1080, 290), "Equipe 1: Taubaté", font=fonte(DEJAVU, 34), fill=(30, 50, 150))
    d.text((1080, 350), "Equipe 2: Tremembé", font=fonte(DEJAVU, 34), fill=(30, 50, 150))
    d.text((1080, 410), "Equipe 3: Pinda", font=fonte(DEJAVU, 34), fill=(30, 50, 150))
    return im


def puxe(W=360, H=150):
    im = Image.new("RGB", (W, H), (250, 250, 250))
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, W - 6, H - 6], outline=(210, 30, 30), width=8)
    f = fonte(LIB_B, 92)
    tw = d.textlength("PUXE", font=f)
    d.text(((W - tw) / 2, 18), "PUXE", font=f, fill=(210, 30, 30))
    return im


def bancada_v(W=2400, H=800):
    """Frente da bancada: branco com o V em faixas horizontais arco-íris."""
    im = Image.new("RGB", (W, H), (240, 241, 243))
    arr = np.asarray(im, np.float32).copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = yy / H
    meia = 0.24 - 0.17 * v                  # meia-largura do V (frac da largura)
    dentro = np.abs(xx / W - 0.5) < meia
    n = 14
    faixa = np.floor(v * n)
    gap = ((v * n) - faixa) > 0.82
    cor = arco_iris(1 - (faixa + 0.5) / n)
    m = dentro & ~gap
    arr[m] = cor[m] * 1.0
    arr[dentro & gap] = (250, 250, 252)
    return Image.fromarray(arr.astype(np.uint8))


def placa_proibido(S=600):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, S - 4, S - 4], fill=(245, 245, 240, 255))
    d.ellipse([4, 4, S - 4, S - 4], outline=(205, 25, 30, 255), width=58)
    f = fonte(LIB_B, 330)
    tw = d.textlength("E", font=f)
    d.text(((S - tw) / 2, S / 2 - 200), "E", font=f, fill=(15, 15, 15, 255))
    a = math.radians(45)
    c = S / 2
    r = S / 2 - 40
    d.line([(c - r * math.cos(a), c - r * math.sin(a)), (c + r * math.cos(a), c + r * math.sin(a))], fill=(205, 25, 30, 255), width=52)
    fundo = Image.new("RGB", (S, S), (120, 120, 120))
    fundo.paste(im, (0, 0), im)
    return fundo


def aviso_cerca(W=480, H=320):
    im = Image.new("RGB", (W, H), (245, 200, 10))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, W - 8, H - 8], outline=(20, 20, 20), width=8)
    f = fonte(LIB_B, 64)
    f2 = fonte(LIB_B, 46)
    for t, y, ff in (("CUIDADO", 30, f), ("CERCA", 130, f2), ("ELÉTRICA", 200, f2)):
        tw = d.textlength(t, font=ff)
        d.text(((W - tw) / 2, y), t, font=ff, fill=(20, 20, 20))
    return im


def main():
    logo_link().save(os.path.join(OUT, "link_vanguarda.png"))
    placa().save(os.path.join(OUT, "placa_inauguracao.png"))
    faixa_led().save(os.path.join(OUT, "led_central.png"))
    relogio_led("12:00").save(os.path.join(OUT, "relogio_led.png"))
    relogio_parede().save(os.path.join(OUT, "relogio_parede.png"))
    for i in range(4):
        tela_espelho(i).save(os.path.join(OUT, f"tela_espelho_{i}.png"))
    tv_previsao().save(os.path.join(OUT, "tv_previsao.png"))
    tv_barras().save(os.path.join(OUT, "tv_barras.png"))
    tv_v_vanguarda().save(os.path.join(OUT, "tv_v_vanguarda.png"))
    quadro_pauta().save(os.path.join(OUT, "quadro_pauta.png"))
    puxe().save(os.path.join(OUT, "puxe.png"))
    bancada_v().save(os.path.join(OUT, "bancada_v.png"))
    placa_proibido().save(os.path.join(OUT, "placa_proibido.png"))
    aviso_cerca().save(os.path.join(OUT, "aviso_cerca.png"))
    print("texturas em", OUT)


if __name__ == "__main__":
    main()
