"""Vetoriza as formas dos logos '2' (arco-íris) e '3' (camadas azuis) a partir das imagens originais.

Uso: python tracar_logos.py  -> escreve ../blender/contornos.json (coordenadas normalizadas, y para cima)
"""
import json, pathlib
import cv2, numpy as np
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LOGOS = RAIZ / "fontes" / "logos"


def ler(nome):
    return np.asarray(Image.open(LOGOS / nome).convert("RGB")).astype(np.float32)


def contorno(mascara, escala=4, eps=1.6):
    """Maior contorno externo, com suavização subpixel, centrado e com altura 2."""
    m = cv2.resize(mascara.astype(np.float32), None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)
    m = (cv2.GaussianBlur(m, (0, 0), escala * 2.2) > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    c = cv2.approxPolyDP(c, eps, True)[:, 0, :].astype(float)
    x0, y0, x1, y1 = c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max()
    s = 2 / (y1 - y0)
    return [[round((x - (x0 + x1) / 2) * s, 5), round(-(y - (y0 + y1) / 2) * s, 5)] for x, y in c]


dois = ler("rva-2-anos.webp")
sat = dois.max(2) - dois.min(2)
m2 = sat > 70
tres = ler("rva-3-anos.webp")
alvo = np.array([220, 232, 251], np.float32)
m3 = np.abs(tres - alvo).max(2) < 10
m3[1190:] = False
m3 = cv2.morphologyEx(m3.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
saida = {"dois": contorno(m2), "tres": contorno(m3)}
(RAIZ / "blender" / "contornos.json").write_text(json.dumps(saida))
for k, v in saida.items():
    a = np.array(v)
    print(k, len(v), "pontos, largura", round(float(np.ptp(a[:, 0])), 3), "altura", round(float(np.ptp(a[:, 1])), 3))
