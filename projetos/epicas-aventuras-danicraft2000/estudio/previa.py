"""A prévia do plano em vídeo: os 15 quadros parados, com movimento de câmera e cortes na batida da música.

Serve para aprovar o ritmo antes de animar. Os tempos estão em batidas (84,02 por minuto).
"""
import math
import subprocess
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .abertura import FIM, quadro
from .escurecer import BATIDAS
from .motor import RAIZ

FPS, LARG, ALT = 30, 1280, 720
BPM, FASE = 84.02, 0.024
EFEITO = round(84.59 * FPS)  # primeiro quadro do efeito de escurecer
GUARDA = RAIZ / "build" / "previa"
TUDO = (640, 360, 1280)


@dataclass(frozen=True)
class Tomada:
    b0: float  # batida em que começa
    q: int  # qual quadro do plano aparece
    de: tuple  # câmera no começo: meio (x, y) e largura
    ate: tuple  # câmera no fim
    clarao: bool = False
    treme: float = 0.0


def _amigo(i):
    """Três batidas para cada um: a cara normal, o relógio e o mutante."""
    x, b = i * 256 + 128, 39 + i * 3
    n, m = x + 28 + (6 if i == 0 else 0), x - 26 + (20 if i == 0 else 0)
    return (Tomada(b, 5, (n, 142, 330), (n, 142, 296)), Tomada(b + 1, 5, (x, 354, 300), (x, 354, 214), True, 0.5), Tomada(b + 1.75, 5, (m, 548, 420), (m, 548, 350), True, 0.9))


TOMADAS = (
    Tomada(0, 0, (462, 190, 330), (462, 190, 290)), Tomada(3, 0, (1060, 380, 480), (1060, 380, 430)), Tomada(5, 0, (568, 420, 640), TUDO),
    Tomada(10, 1, (190, 190, 380), (190, 190, 330), True), Tomada(13, 1, (1080, 350, 400), (1080, 350, 350)), Tomada(15, 1, TUDO, (540, 330, 760), False, 0.5),
    Tomada(20, 2, (702, 520, 560), (702, 280, 880), True, 0.6), Tomada(24, 2, TUDO, (640, 360, 1180), True, 0.6), Tomada(27, 2, (250, 530, 620), (250, 520, 500)),
    Tomada(30, 3, (640, 360, 1160), TUDO, True, 0.8), Tomada(33, 3, (430, 540, 460), (446, 574, 260), True, 0.5),
    Tomada(35, 4, (550, 420, 640), TUDO, True, 1.0),
    *(t for i in range(5) for t in _amigo(i)), Tomada(54, 5, (640, 360, 1100), TUDO, True, 0.4),
    Tomada(58, 6, (640, 215, 760), TUDO, True, 0.8), Tomada(62, 6, TUDO, (640, 360, 1210)),
    Tomada(67, 7, (640, 300, 520), (640, 340, 900), True, 0.4), Tomada(72, 7, (1070, 490, 520), (1070, 480, 450)), Tomada(76, 7, (290, 560, 560), (800, 560, 560), False, 0.3),
    Tomada(81, 7, (640, 360, 1160), TUDO, False, 0.5),
    Tomada(85, 8, (770, 240, 480), (770, 270, 720), True, 0.6), Tomada(89, 8, (230, 540, 500), (230, 540, 440)), Tomada(92, 8, (1000, 400, 560), (1000, 380, 480), False, 0.4),
    Tomada(95, 8, (430, 560, 520), TUDO, True, 0.8),
    Tomada(100, 9, (640, 590, 460), (640, 580, 400), True, 0.4), Tomada(101.5, 9, (386, 424, 460), (386, 424, 400), True, 0.4), Tomada(103, 9, (484, 172, 460), (484, 172, 400), True, 0.4),
    Tomada(104.5, 9, (796, 172, 460), (796, 172, 400), True, 0.4), Tomada(106, 9, (896, 424, 460), (896, 424, 400), True, 0.4), Tomada(107.5, 9, (640, 356, 640), TUDO, True, 1.0),
    Tomada(112, 10, (640, 200, 720), (640, 520, 720), True), Tomada(118.41, 10, TUDO, TUDO),
    Tomada(120, 11, (470, 400, 680), (490, 380, 560), True, 1.0), Tomada(123, 11, (850, 500, 640), (840, 490, 540), False, 0.6), Tomada(126, 11, (208, 455, 420), (208, 445, 380), False, 0.5),
    Tomada(128, 11, (1090, 486, 560), (1085, 474, 500), False, 0.5), Tomada(130, 11, (290, 220, 560), (300, 220, 500), False, 0.5), Tomada(132, 11, (640, 350, 440), TUDO, True, 1.0),
    Tomada(136, 12, (260, 480, 640), (300, 470, 560), True, 0.7), Tomada(139, 12, (560, 380, 600), (1000, 270, 600), True, 1.0), Tomada(142, 12, (900, 330, 760), TUDO, True, 1.0),
    Tomada(147, 6, (640, 215, 620), TUDO, True, 1.0),
    Tomada(153, 13, (640, 500, 780), TUDO), Tomada(169, 14, TUDO, (640, 360, 1200)),
)


def quadro_da_batida(b):
    return 0 if b == 0 else EFEITO if b == 118.41 else round((FASE + b * 60 / BPM) * FPS)


INICIOS = [quadro_da_batida(t.b0) for t in TOMADAS] + [round(FIM * FPS)]


@lru_cache(4)
def _folha(q):
    """O quadro grande, para a câmera poder chegar perto sem perder qualidade."""
    return Image.open(GUARDA / f"q{q:02d}.png").convert("RGB")


def pintar_folha(q):
    GUARDA.mkdir(parents=True, exist_ok=True)
    quadro(q, 3840 if q == 5 else 2560, 1 if q in (5, 14) else 2).save(GUARDA / f"q{q:02d}.png", compress_level=1)
    return q


def _corta(q, x, y, w):
    img = _folha(q)
    k = img.width / 1280
    w = min(w, 1280)
    h = w * 9 / 16
    x, y = min(max(x, w / 2), 1280 - w / 2), min(max(y, h / 2), 720 - h / 2)
    return img.resize((LARG, ALT), Image.BILINEAR, box=((x - w / 2) * k, (y - h / 2) * k, (x + w / 2) * k, (y + h / 2) * k))


@lru_cache(64)
def _etiqueta(q, s):
    """Número do quadro e tempo, para o autor poder dizer 'muda em 0:23'."""
    f = ImageFont.truetype(str(RAIZ / "estudio" / "fontes" / "LilitaOne.woff2"), 24)
    txt = f"PRÉVIA    QUADRO {q}    {s // 60}:{s % 60:02d}"
    w = round(f.getlength(txt)) + 32
    img = Image.new("RGBA", (w, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, 39), 12, (20, 12, 44, 190))
    d.text((16, 20), txt, (255, 255, 255, 255), f, anchor="lm")
    return img


# os três cortes do efeito de escurecer: o laboratório, os vilões e os olhos
CORTES = ((2, 640, 360, 1240), (11, 965, 400, 620), (10, 640, 360, 1280))
CLARAO = (0.92, 0.62, 0.36, 0.18, 0.08)


def fazer_quadro(n):
    i = next(k for k in range(len(TOMADAS)) if INICIOS[k] <= n < INICIOS[k + 1])
    t, j, total = TOMADAS[i], n - INICIOS[i], INICIOS[i + 1] - INICIOS[i]
    numero = t.q + 1
    if t.b0 == 118.41:
        for (q, x, y, w), luzes in zip(CORTES, BATIDAS):
            if j < len(luzes):
                if luzes[j] == 0:
                    img = Image.new("RGB", (LARG, ALT))
                else:
                    img = _corta(q, x, y, w * (1 - 0.012 * j)).point([round(v * luzes[j]) for v in range(256)] * 3)
                break
            j -= len(luzes)
        else:
            img = Image.new("RGB", (LARG, ALT))
    else:
        u = j / max(1, total - 1)
        u = u * u * (3 - 2 * u) if t.q not in (13, 14) else u
        x, y, w = (a + (b - a) * u for a, b in zip(t.de, t.ate))
        if t.treme:
            forca = t.treme * w / 1280 * (3 + 15 * math.exp(-j / 6))
            g = np.random.default_rng(n)
            w = min(w, 1280 - 2 * forca)
            x, y = x + g.uniform(-forca, forca), y + g.uniform(-forca, forca)
        img = _corta(t.q, x, y, w)
        if t.clarao and j < len(CLARAO):
            img = Image.blend(img, Image.new("RGB", img.size, (236, 250, 255)), CLARAO[j])
    falta = INICIOS[-1] - n
    if falta < 60:
        img = img.point([round(v * falta / 60) for v in range(256)] * 3)
    e = _etiqueta(numero, n // FPS)
    img.paste(e, (20, ALT - 60), e)
    return img


def gravar_pedaco(trabalho):
    """Grava os quadros de a até b num arquivo só dele."""
    a, b, destino = trabalho
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{LARG}x{ALT}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-threads", "1", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(destino)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for n in range(a, b):
            p.stdin.write(fazer_quadro(n).tobytes())
        p.stdin.close()
    if p.returncode:
        raise RuntimeError(f"o ffmpeg não conseguiu gravar {destino}")
    return b - a
