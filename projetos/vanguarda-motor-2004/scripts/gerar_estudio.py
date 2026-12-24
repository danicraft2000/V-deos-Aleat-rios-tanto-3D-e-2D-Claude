"""Gera texturas/estudio_motor.exr: o estudio (HDRI) que ilumina e se reflete no metal.

Base: ambiente recuperado dos reflexos do video de 2004 (dados/ambiente_recuperado.png, 16 bits, brilho linear refletido).
Por cima: caixas de luz com borda definida, nas mesmas posicoes medidas, para o metal ter reflexo de estudio em 4K.
Convencao: azimute 0 = +X, 90 = +Y; elevacao 90 = +Z.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmt_base as B
L, A = 1024, 512

# nome, azimute, elevacao, largura, altura (graus), giro, borda (graus), brilho, cor
CAIXAS = [
 ('rebatedor lateral direito', -34, -40, 50, 50, -8, 13., .50, (1.00, 1.00, .985)),
 ('rebatedor direito, nucleo',  -36, -37, 27, 38, -8, 6., .84, (1.00, 1.00, .99)),
 ('caixa alta esquerda',       108, -15, 19, 32, 0, 4., .24, (.90, .96, 1.06)),
 ('caixa atras da camera',    -164,   2, 16, 40, 0, 5., .17, (.92, .97, 1.05)),
 ('faixa lateral',             154, -32,  9, 58, 6, 2.5, .43, (.97, 1.0, 1.03)),
 ('caixa baixa do fundo',     -171, -34, 18, 24, 0, 5., .19, (.95, 1.0, 1.04)),
]

# bandeiras (paineis pretos): areas em que o original e quase preto.  azimute, elevacao, largura, altura, borda, quanto sobra da luz
BANDEIRAS = [(-90, -26, 30, 46, 7., .12), (-144, -63, 40, 34, 7., .16)]


def dirs(az, el): az, el = np.radians(az), np.radians(el); return np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1)
def deg(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def recuperado():
    """mapa medido; as laterais (elevacao < 35) sao suavizadas porque foram vistas por superficies curvas, com menos amostras"""
    import bpy
    im = bpy.data.images.load(os.path.join(B.RAIZ, 'dados', 'ambiente_recuperado.png')); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p); r = p.reshape(h, w, 4)[::-1, :, 0].astype(float); bpy.data.images.remove(im)
    k = np.exp(-.5 * (np.arange(-8, 9) / 2.4) ** 2); k /= k.sum(); s = sum(k[i + 8] * np.roll(r, i, 1) for i in range(-8, 9)); e = np.pad(s, ((8, 8), (0, 0)), 'edge'); s = sum(k[i + 8] * e[8 + i:8 + i + h] for i in range(-8, 9))
    t = deg(90 - (np.arange(h) + .5) / h * 180, 28., 48.)[:, None]; return r * t + s * (1 - t)


def gerar(caixas=CAIXAS, base=1.70, l=L, a=A):
    el = 90 - (np.arange(a) + .5) / a * 180; az = (np.arange(l) + .5) / l * 360 - 180; AZ, EL = np.meshgrid(az, el); X = dirs(AZ, EL)
    rec = recuperado(); h, w = rec.shape; fy = np.clip((90 - EL) / 180 * h - .5, 0, h - 1.001); fx = ((AZ + 180) / 360 * w - .5) % w
    y0 = fy.astype(int); x0 = fx.astype(int); ty = fy - y0; tx = fx - x0; x1 = (x0 + 1) % w; y1 = y0 + 1; ty = ty * ty * (3 - 2 * ty); tx = tx * tx * (3 - 2 * tx)
    b = (rec[y0, x0] * (1 - tx) + rec[y0, x1] * tx) * (1 - ty) + (rec[y1, x0] * (1 - tx) + rec[y1, x1] * tx) * ty
    img = (b * base)[..., None] * np.array([.975, 1., 1.03])
    def quadro(a0, e0, lg, at, giro, borda):
        c = dirs(a0, e0); dr = dirs(a0 + 90, 0.); cm = np.cross(c, dr); g = np.radians(giro); u = np.cos(g) * dr + np.sin(g) * cm; v = -np.sin(g) * dr + np.cos(g) * cm
        n = X @ c; ok = n > .05; pu = np.degrees(np.arctan2(X @ u, n)); pv = np.degrees(np.arctan2(X @ v, n)); r = min(lg, at) * .22
        qx, qy = np.abs(pu) - lg / 2 + r, np.abs(pv) - at / 2 + r; sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r; return (1 - deg(sd, -borda, borda)) * ok, pv
    for a0, e0, lg, at, borda, sobra in (BANDEIRAS if caixas else []): img *= (1 - quadro(a0, e0, lg, at, 0., borda)[0] * (1 - sobra))[..., None]
    for nome, a0, e0, lg, at, giro, borda, br, cor in caixas:
        m, pv = quadro(a0, e0, lg, at, giro, borda); img = np.maximum(img, (m * br * (.86 + .14 * np.cos(np.radians(np.clip(pv / at * 180, -90, 90)))))[..., None] * np.array(cor))
    return img.astype(np.float32)


def difundir(img, sigma=22., l=128, a=64):
    """versao bem difusa do estudio, usada no segundo rebote (interior do G, do pino e vaos entre as pecas)"""
    h, w = img.shape[:2]; p = img.reshape(a, h // a, l, w // l, 3).mean((1, 3)); el = 90 - (np.arange(a) + .5) / a * 180; az = (np.arange(l) + .5) / l * 360 - 180
    AZ, EL = np.meshgrid(az, el); X = dirs(AZ, EL).reshape(-1, 3); K = np.exp((X @ X.T - 1) / np.radians(sigma) ** 2) * np.cos(np.radians(EL)).ravel(); return (K @ p.reshape(-1, 3) / K.sum(1)[:, None]).reshape(a, l, 3).astype(np.float32)


def salvar(img, destino):
    import bpy
    a, l = img.shape[:2]; im = bpy.data.images.new('estudio_motor', l, a, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
    p = np.ones((a, l, 4), np.float32); p[..., :3] = img[::-1, ::-1]      # Cycles: u cresce com o azimute negativo; linha 0 embaixo
    im.pixels.foreach_set(p.ravel()); s = bpy.context.scene.render.image_settings; s.file_format = 'OPEN_EXR'; s.color_depth = '16'; s.color_mode = 'RGB'; s.exr_codec = 'DWAA'
    im.save_render(destino, scene=bpy.context.scene); bpy.data.images.remove(im)


if __name__ == '__main__':
    d = os.path.join(B.RAIZ, 'texturas', 'estudio_motor.exr'); i = gerar(); salvar(i, d); salvar(difundir(i), os.path.join(os.path.dirname(d), 'estudio_difuso.exr')); print('estudio', i.shape, 'max %.2f' % i.max(), os.path.getsize(d) // 1024, 'KB')
