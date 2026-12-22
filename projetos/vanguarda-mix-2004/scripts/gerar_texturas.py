"""Textura de micro-riscos do metal (sem emenda), gerada por codigo: python3 gerar_texturas.py"""
import numpy as np, cv2, os
N = 2048; R = np.random.default_rng(2004)


def faixa(sx, sy):
    f = np.fft.fft2(R.normal(size=(N, N))); u = np.fft.fftfreq(N)[None]; v = np.fft.fftfreq(N)[:, None]; g = np.exp(-2 * np.pi**2 * ((u * sx)**2 + (v * sy)**2)); a = np.fft.ifft2(f * g).real; return (a - a.mean()) / a.std()


a = .55 * faixa(90, .7) + .30 * faixa(22, 1.1) + .35 * faixa(60, 14) + .12 * faixa(.8, .8)          # escovado fino + manchas largas + grao
im = np.zeros((N, N), np.float32)
for _ in range(260):                                                                                  # riscos soltos
    x, y = R.uniform(0, N, 2); an = R.normal(0, .22); L = R.uniform(60, 420); p = (int(x), int(y)); q = (int(x + L * np.cos(an)), int(y + L * np.sin(an))); c = float(R.uniform(.25, 1))
    for dx in (-N, 0, N):
        for dy in (-N, 0, N): cv2.line(im, (p[0] + dx, p[1] + dy), (q[0] + dx, q[1] + dy), c, 1, cv2.LINE_AA)
a = a / a.std() * .16 + .5 + .22 * cv2.GaussianBlur(im, (0, 0), .6)
sai = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'texturas', 'metal_riscos.png'); cv2.imwrite(sai, (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(sai, os.path.getsize(sai))
