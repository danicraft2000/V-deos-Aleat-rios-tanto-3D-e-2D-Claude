"""A prévia do plano em vídeo: os 12 quadros parados, com movimento de câmera e cortes na batida da música.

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
    x, b = i * 256 + 128, 39 + i * 3
    return (Tomada(b, 4, (x + 24, 170, 500), (x + 24, 170, 450)), Tomada(b + 1.5, 4, (x - 28, 528, 520), (x - 28, 528, 450), True, 0.7))


TOMADAS = (
    Tomada(0, 0, (462, 190, 330), (462, 190, 290)), Tomada(3, 0, (1060, 380, 480), (1060, 380, 430)), Tomada(5, 0, (568, 420, 640), TUDO),
    Tomada(10, 1, (190, 190, 380), (190, 190, 330), True), Tomada(13, 1, (1080, 350, 400), (1080, 350, 350)), Tomada(15, 1, TUDO, (540, 330, 760), False, 0.5),
    Tomada(20, 2, (702, 520, 560), (702, 280, 880), True, 0.6), Tomada(24, 2, TUDO, (640, 360, 1180), True, 0.6), Tomada(27, 2, (250, 530, 620), (250, 520, 500)),
    Tomada(30, 3, (270, 540, 540), (1010, 540, 540), True, 0.4), Tomada(35, 3, (640, 360, 1160), TUDO, True, 0.8),
    *(t for i in range(5) for t in _amigo(i)), Tomada(54, 4, (640, 360, 1100), TUDO, True, 0.4),
    Tomada(58, 5, (640, 215, 760), TUDO, True, 0.8), Tomada(62, 5, TUDO, (640, 360, 1210)),
    Tomada(67, 6, (640, 300, 520), (640, 340, 900), True, 0.4), Tomada(72, 6, (1070, 490, 520), (1070, 480, 450)), Tomada(76, 6, (290, 560, 560), (800, 560, 560), False, 0.3),
    Tomada(81, 6, (640, 360, 1160), TUDO, False, 0.5),
    Tomada(85, 7, (770, 240, 480), (770, 270, 720), True, 0.6), Tomada(90, 7, (230, 540, 500), (230, 540, 440)), Tomada(94, 7, (1000, 400, 560), (1000, 380, 480), False, 0.4),
    Tomada(98, 7, (430, 560, 560), (430, 580, 480), True, 0.9), Tomada(102, 7, (640, 360, 1000), TUDO, False, 0.4),
    Tomada(112, 8, (640, 200, 720), (640, 520, 720), True), Tomada(118.41, 8, TUDO, TUDO),
    Tomada(120, 9, (470, 400, 680), (490, 380, 560), True, 1.0), Tomada(123, 9, (850, 500, 640), (840, 490, 540), False, 0.6), Tomada(126, 9, (240, 540, 560), (250, 530, 500), False, 0.5),
    Tomada(128, 9, (1090, 520, 560), (1080, 520, 500), False, 0.5), Tomada(130, 9, (290, 220, 560), (300, 220, 500), False, 0.5), Tomada(132, 9, (1000, 230, 560), (990, 230, 500), False, 0.5),
    Tomada(134, 9, (640, 350, 440), (640, 350, 900), True, 1.0), Tomada(138, 9, TUDO, (640, 360, 1120), True, 0.7),
    Tomada(144, 5, (640, 215, 620), TUDO, True, 1.0),
    Tomada(153, 10, (640, 500, 780), TUDO), Tomada(169, 11, TUDO, (640, 360, 1200)),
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
    quadro(q, 2560, 1 if q == 11 else 2).save(GUARDA / f"q{q:02d}.png", compress_level=1)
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
CORTES = ((2, 640, 360, 1240), (9, 965, 400, 620), (8, 640, 360, 1280))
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
        u = u * u * (3 - 2 * u) if t.q not in (10, 11) else u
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
           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-threads", "1", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(destino)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for n in range(a, b):
            p.stdin.write(fazer_quadro(n).tobytes())
        p.stdin.close()
    if p.returncode:
        raise RuntimeError(f"o ffmpeg não conseguiu gravar {destino}")
    return b - a
