"""Foto de chamas do cliente -> mapa de filamentos (so o detalhe fino, sem a cor e sem o gradiente geral).
Uso: python preparar_filamentos.py foto.jpg     grava texturas/filamentos_foto.png (cinza; media 127,5 e desvio 42)"""
import cv2, os, sys
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = cv2.imread(sys.argv[1]).astype(np.float32) / 255.; y = np.log(.02 + (.6 * a[..., 2] + .35 * a[..., 1] + .05 * a[..., 0]) ** 2.2)
d = y - cv2.GaussianBlur(y, (0, 0), 34, borderType=cv2.BORDER_REFLECT); d /= np.sqrt(cv2.GaussianBlur(d * d, (0, 0), 48, borderType=cv2.BORDER_REFLECT)) + .05; d = (d - d.mean()) / d.std(); d = np.tanh(d / 2.4) * 2.4; d /= d.std()
cv2.imwrite(os.path.join(RAIZ, 'texturas', 'filamentos_foto.png'), np.clip(127.5 + 42 * d, 0, 255).astype(np.uint8)); print(d.shape, 'ok')
