#!/usr/bin/env python3
"""Compara o video original (4:3) com a recriacao (16:9), quadro a quadro.

    python3 ferramentas/comparar.py ORIGINAL.mp4 RECRIACAO [--saida comparacoes] [--folhas 8,18,52,78,104,122,150,182] [--sem-video]

RECRIACAO pode ser um video ou uma pasta com qNNNN.png. Precisa de numpy, opencv-python, pillow e ffmpeg.
Gera: lado_a_lado.mp4, sobreposicao.mp4, folha_*.png, metricas.csv e metricas.json

Alinhamento: a recriacao tem a mesma altura de campo do original. Um ponto (x, y) da recriacao em 1280x720 cai no original em
    x_ref = (x - 640) * (1159 / 1175.216) + 491.956      y_ref = y - 360 + 360.364
"""
import argparse, csv, json, os, subprocess, sys, glob
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

K = 1175.215893705505 / 1159.0; CX, CY = 491.95563603013096, 360.3636230757515; N = 221
PRETO = np.float32([7.2, 11.7, 7.0])      # o preto da captura nao e zero (B, G, R); os campos corrigidos descontam isso


def abrir(fonte):
    """gerador de quadros BGR (video ou pasta)"""
    if os.path.isdir(fonte):
        def g():
            ult = None
            for f in range(1, N + 1):
                a = os.path.join(fonte, 'q%04d.png' % f); im = cv2.imread(a) if os.path.exists(a) else None
                if im is None: im = np.zeros_like(ult) if f > 219 else ult      # pose final repetida; 220-221 pretos
                ult = im; yield im
        return g()
    c = cv2.VideoCapture(fonte)
    def g():
        while True:
            ok, im = c.read()
            if not ok: return
            yield im
    return g()


def recorte(im):
    """recriacao 16:9 -> mesmo enquadramento 960x720 do original"""
    s = im.shape[0] / 720; x, y = np.meshgrid(np.arange(960, dtype=np.float32), np.arange(720, dtype=np.float32))
    if s > 1.2: im = cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA); s = 1.
    return cv2.remap(im, ((x + .5 - CX) * K + 640) * s - .5, (y + .5 - CY + 360) * s - .5, cv2.INTER_LINEAR)      # so a horizontal muda de escala: o original tem pixel 1,4% mais estreito


def ssim(a, b):
    a, b = a.astype(np.float32), b.astype(np.float32); g = lambda x: cv2.GaussianBlur(x, (0, 0), 1.5); ma, mb = g(a), g(b); va, vb, vab = g(a * a) - ma**2, g(b * b) - mb**2, g(a * b) - ma * mb
    return float((((2 * ma * mb + 6.5) * (2 * vab + 58.5)) / ((ma**2 + mb**2 + 6.5) * (va + vb + 58.5))).mean())


def medir(o, r):
    """o, r: 960x720 BGR, no mesmo enquadramento"""
    m = np.s_[12:708, 28:948]; o, r = o[m], r[m]; o2, r2 = (cv2.GaussianBlur(x, (0, 0), 2.) for x in (o, r)); go, gr = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (o2, r2)); go = np.clip((go.astype(np.float32) - 10) * 255 / 245, 0, 255)
    d = np.abs(np.clip((o2.astype(np.float32) - PRETO) * 255 / (255 - PRETO), 0, 255) - r2).mean(2); L = cv2.erode((r.max(2) > 14).astype(np.uint8), np.ones((9, 9))) > 0      # L = miolo das letras, sem o contorno
    bo = cv2.Canny(o2, 18, 45) > 0; br = cv2.Canny(r2, 18, 45) > 0; dt = lambda e: cv2.distanceTransform((~e).astype(np.uint8), cv2.DIST_L2, 5); do, dr = dt(bo), dt(br)
    return dict(ssim=ssim(cv2.resize(go, (460, 348), interpolation=cv2.INTER_AREA), cv2.resize(gr.astype(np.float32), (460, 348), interpolation=cv2.INTER_AREA)), dif_media=float(np.abs(o2.astype(np.float32) - r2).mean()), dif_corrigida=float(d.mean()), dif_letras_mediana=float(np.median(d[L])) if L.any() else float('nan'), correlacao=float(np.corrcoef(go.ravel(), gr.ravel())[0, 1]) if go.std() > 1 and gr.std() > 1 else float('nan'),
                borda_ate_4px=float((do[br] <= 4).mean()) if br.any() else float('nan'), borda_mediana_px=float(np.median(do[br])) if br.any() else float('nan'))


def fonte(t):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf', '/System/Library/Fonts/Helvetica.ttc'):
        if os.path.exists(f): return ImageFont.truetype(f, t)
    return ImageFont.load_default()


PY, PH, X1, W1, X2, W2 = 254, 586, 36, 781, 842, 1042      # paineis do lado a lado: topo, altura, e posicao e largura de cada um


def moldura():
    im = Image.new('RGB', (1920, 1080), (14, 14, 16)); d = ImageDraw.Draw(im)
    for x, t in ((X1, 'Original 2004 (4:3)'), (X2, 'Recriação 16:9 em Blender')): d.text((x, PY - 60), t, font=fonte(34), fill=(235, 235, 235))
    return np.array(im)[:, :, ::-1].copy()


def gravador(arq, w, h):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (w, h), '-r', '30', '-i', '-', '-i', AUDIO, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', arq], stdin=subprocess.PIPE)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('original'); p.add_argument('recriacao'); p.add_argument('--saida', default='comparacoes'); p.add_argument('--folhas', default='3,18,52,78,96,122,140,182'); p.add_argument('--sem-video', action='store_true'); a = p.parse_args(); os.makedirs(a.saida, exist_ok=True)
    AUDIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'trilha_original_sincronia.m4a'); folhas = [int(x) for x in a.folhas.split(',')]; M = []; F = {}; base = moldura(); A = B = None
    if not a.sem_video: A = gravador(os.path.join(a.saida, 'lado_a_lado.mp4'), 1920, 1080); B = gravador(os.path.join(a.saida, 'sobreposicao.mp4'), 960, 720)
    for f, (o, r) in enumerate(zip(abrir(a.original), abrir(a.recriacao)), 1):
        if o.shape[:2] != (720, 960): o = cv2.resize(o, (960, 720), interpolation=cv2.INTER_CUBIC)
        c = recorte(r); M.append(dict(quadro=f, **medir(o, c)))
        if f in folhas: F[f] = np.hstack([cv2.resize(o, (800, 600), interpolation=cv2.INTER_AREA), np.full((600, 12, 3), 40, np.uint8), cv2.resize(r, (1067, 600), interpolation=cv2.INTER_AREA)])
        if A:
            q = base.copy(); q[PY:PY + PH, X1:X1 + W1] = cv2.resize(o, (W1, PH), interpolation=cv2.INTER_AREA); q[PY:PY + PH, X2:X2 + W2] = cv2.resize(r, (W2, PH), interpolation=cv2.INTER_AREA); cv2.putText(q, 'quadro %03d / 221' % f, (X1, PY + PH + 50), cv2.FONT_HERSHEY_SIMPLEX, .9, (170, 170, 170), 2, cv2.LINE_AA); A.stdin.write(q.tobytes())
            B.stdin.write(cv2.addWeighted(o, .5, c, .5, 0).tobytes())
    for g in (A, B):
        if g: g.stdin.close(); g.wait()
    for f, im in F.items(): cv2.putText(im, 'quadro %d' % f, (12, 34), cv2.FONT_HERSHEY_SIMPLEX, .9, (0, 255, 255), 2, cv2.LINE_AA); cv2.imwrite(os.path.join(a.saida, 'folha_q%04d.jpg' % f), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
    with open(os.path.join(a.saida, 'metricas.csv'), 'w', newline='') as h: w = csv.DictWriter(h, M[0].keys()); w.writeheader(); w.writerows([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()} for m in M])
    R = {k: round(float(np.nanmean([m[k] for m in M if m['quadro'] <= 219])), 4) for k in M[0] if k != 'quadro'}; R['quadros'] = len(M); R['piores_ssim'] = sorted(((m['quadro'], round(m['ssim'], 3)) for m in M if m['quadro'] <= 219), key=lambda t: t[1])[:10]; json.dump(R, open(os.path.join(a.saida, 'metricas.json'), 'w'), indent=1); print(json.dumps(R, indent=1))
