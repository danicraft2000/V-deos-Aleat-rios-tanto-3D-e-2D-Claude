#!/usr/bin/env python3
"""Compara o video original (4:3) com a recriacao (16:9), quadro a quadro.

    python ferramentas/comparar.py ORIGINAL.mp4 RECRIACAO [--saida comparacoes] [--folhas 46,62,97,...] [--sem-video]

RECRIACAO pode ser um video ou uma pasta com qNNNN.png.  Precisa de numpy, opencv-python, pillow e ffmpeg.
Gera lado_a_lado.mp4, sobreposicao.mp4, folha_qNNNN.jpg, metricas.csv e metricas.json.
Os videos e as folhas mostram o original: servem para revisao e nao vao para o repositorio, que e publico.

Alinhamento: a recriacao tem a mesma altura de campo do original (veja vmt_base.para_referencia).
"""
import argparse, csv, json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import vmt_base as B

N = B.QUADROS; PRETO = np.float32([4., 8., 5.]); AUDIO = os.path.join(B.RAIZ, 'audio', 'trilha_original_sincronia.m4a')      # o preto da captura nao e zero (B, G, R)
O = B.D['optica']; K = O['FY'] / O['FX']; CX, CY = O['CX'], O['CY']
TRECHOS = {'revelacao inicial': (3, 16), 'close das pecas': (17, 49), 'pistoes': (50, 82), 'primeira combustao': (83, 99), 'mecanica e letras': (100, 131), 'VANGUARDA se forma': (132, 164), 'afastamento e letras azuis': (165, 197), 'formacao de MOTOR': (198, 213), 'marca com chamas': (214, 302)}


def abrir(fonte):
    """gerador de quadros BGR (video ou pasta)"""
    if os.path.isdir(fonte):
        for f in range(1, N + 1): yield cv2.imread(os.path.join(fonte, 'q%04d.png' % f))
        return
    c = cv2.VideoCapture(fonte)
    while True:
        ok, im = c.read()
        if not ok: return
        yield im


X_, Y_ = np.meshgrid(np.arange(960, dtype=np.float32), np.arange(720, dtype=np.float32))


def recorte(im):
    """recriacao 16:9 -> mesmo enquadramento 960x720 do original"""
    if im.shape[0] != 720: im = cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA)
    return cv2.remap(im, ((X_ - CX) * K + 640).astype(np.float32), (Y_ - (CY - 360)).astype(np.float32), cv2.INTER_LINEAR)      # so a horizontal muda de escala: o pixel do original e 1,4% mais estreito


def ssim(a, b):
    a, b = a.astype(np.float32), b.astype(np.float32); g = lambda x: cv2.GaussianBlur(x, (0, 0), 1.5); ma, mb = g(a), g(b); va, vb, vab = g(a * a) - ma ** 2, g(b * b) - mb ** 2, g(a * b) - ma * mb
    return float((((2 * ma * mb + 6.5) * (2 * vab + 58.5)) / ((ma ** 2 + mb ** 2 + 6.5) * (va + vb + 58.5))).mean())


def medir(o, r):
    """o, r: 960x720 BGR no mesmo enquadramento.  O original e uma captura borrada, entao os dois sao suavizados antes de medir"""
    m = np.s_[12:708, 28:948]; o, r = [cv2.GaussianBlur(x[m].astype(np.float32), (0, 0), 2.) for x in (o, r)]; o = np.clip((o - PRETO) * 255 / (255 - 2 * PRETO), 0, 255); go, gr = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (o, r)]; red = lambda x: cv2.resize(x, (460, 348), interpolation=cv2.INTER_AREA)
    bo, br = [cv2.Canny(x.astype(np.uint8), 14, 36) > 0 for x in (go, gr)]; dist = lambda e: cv2.distanceTransform((~e).astype(np.uint8), cv2.DIST_L2, 5)
    return dict(ssim=ssim(red(go), red(gr)), correlacao=float(np.corrcoef(go.ravel(), gr.ravel())[0, 1]) if go.std() > 1 and gr.std() > 1 else float('nan'), dif_media=float(np.abs(o - r).mean()), brilho_original=float(go.mean()), brilho_recriacao=float(gr.mean()),
                borda_mediana_px=float(np.median(dist(br)[bo])) if bo.any() and br.any() else float('nan'), borda_ate_4px=float((dist(br)[bo] <= 4).mean()) if bo.any() and br.any() else float('nan'))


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
    p = argparse.ArgumentParser(); p.add_argument('original'); p.add_argument('recriacao'); p.add_argument('--saida', default='comparacoes'); p.add_argument('--folhas', default='10,34,46,62,76,97,112,130,142,158,186,206,222,240,266,295'); p.add_argument('--sem-video', action='store_true'); a = p.parse_args(); os.makedirs(a.saida, exist_ok=True)
    folhas = [int(x) for x in a.folhas.split(',')]; M = []; base = moldura(); V = S = None
    if not a.sem_video: V = gravador(os.path.join(a.saida, 'lado_a_lado.mp4'), 1920, 1080); S = gravador(os.path.join(a.saida, 'sobreposicao.mp4'), 960, 720)
    for f, (o, r) in enumerate(zip(abrir(a.original), abrir(a.recriacao)), 1):
        if o.shape[:2] != (720, 960): o = cv2.resize(o, (960, 720), interpolation=cv2.INTER_CUBIC)
        c = recorte(r); M.append(dict(quadro=f, **medir(o, c)))
        if f in folhas:
            im = np.hstack([cv2.resize(o, (800, 600), interpolation=cv2.INTER_AREA), np.full((600, 12, 3), 40, np.uint8), cv2.resize(r, (1067, 600), interpolation=cv2.INTER_AREA)]); cv2.putText(im, 'quadro %d' % f, (12, 34), cv2.FONT_HERSHEY_SIMPLEX, .9, (0, 255, 255), 2, cv2.LINE_AA); cv2.imwrite(os.path.join(a.saida, 'folha_q%04d.jpg' % f), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if V:
            q = base.copy(); q[PY:PY + PH, X1:X1 + W1] = cv2.resize(o, (W1, PH), interpolation=cv2.INTER_AREA); q[PY:PY + PH, X2:X2 + W2] = cv2.resize(r, (W2, PH), interpolation=cv2.INTER_AREA); cv2.putText(q, 'quadro %03d / %d   %.2f s' % (f, N, (f - 1) / 30), (X1, PY + PH + 50), cv2.FONT_HERSHEY_SIMPLEX, .9, (170, 170, 170), 2, cv2.LINE_AA); V.stdin.write(q.tobytes()); S.stdin.write(cv2.addWeighted(o, .5, c, .5, 0).tobytes())
    for g in (V, S):
        if g: g.stdin.close(); g.wait()
    with open(os.path.join(a.saida, 'metricas.csv'), 'w', newline='') as h: w = csv.DictWriter(h, M[0].keys()); w.writeheader(); w.writerows([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()} for m in M])
    media = lambda q: {k: round(float(np.nanmean([m[k] for m in q])), 4) for k in M[0] if k != 'quadro'}; vis = [m for m in M if 3 <= m['quadro'] <= 302]
    R = dict(quadros=len(M), geral=media(vis), trechos={n: dict(quadros='%d a %d' % t, **media([m for m in M if t[0] <= m['quadro'] <= t[1]])) for n, t in TRECHOS.items()}, piores_ssim=sorted(((m['quadro'], round(m['ssim'], 3)) for m in vis), key=lambda t: t[1])[:10]); json.dump(R, open(os.path.join(a.saida, 'metricas.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print(json.dumps(R, indent=1, ensure_ascii=False))
