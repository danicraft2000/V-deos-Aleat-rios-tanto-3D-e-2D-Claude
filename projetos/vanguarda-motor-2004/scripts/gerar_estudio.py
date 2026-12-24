"""Gera texturas/estudio_motor.exr: o estudio (HDRI) que ilumina e se reflete no metal.

E o ambiente recuperado dos reflexos do video de 2004 (dados/ambiente_recuperado.png, RGB de 16 bits, brilho linear refletido): um
unico mapa por direcao explica o brilho dos pistoes, da biela e do virabrequim na abertura.  Aqui so a borda das manchas de luz fica mais definida.
Convencao: azimute 0 = +X, 90 = +Y; elevacao 90 = +Z.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmt_base as B
L, A = 1024, 512

def dirs(az, el): az, el = np.radians(az), np.radians(el); return np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1)
def deg(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def recuperado():
    """mapa medido (RGB linear, linha 0 = zenite, coluna 0 = azimute -180)"""
    import bpy
    im = bpy.data.images.load(os.path.join(B.RAIZ, 'dados', 'ambiente_recuperado.png')); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p); bpy.data.images.remove(im); return p.reshape(h, w, 4)[::-1, :, :3].astype(float)


def _borra(a, s):
    """desfoque que da a volta no azimute; perto dos polos alarga na horizontal para seguir a esfera"""
    h, w = a.shape[:2]; r = int(3 * s) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); e = np.pad(a, ((r, r), (0, 0)) + ((0, 0),) * (a.ndim - 2), 'edge'); a = sum(k[i] * e[i:i + h] for i in range(2 * r + 1)); F = np.fft.rfft(a, axis=1); f = np.fft.rfftfreq(w)
    c = np.cos(np.radians(90 - (np.arange(h) + .5) / h * 180)).clip(.02); g = np.exp(-2 * (np.pi * f[None] * (s / c)[:, None]) ** 2); return np.fft.irfft(F * g.reshape(h, -1, *(1,) * (a.ndim - 2)), w, axis=1)


def gerar(definicao=.45, base=1.70, l=L, a=A):
    """`definicao`: o video so mostra manchas de luz borradas; para o reflexo ficar nitido em 4K, a passagem entre claro e escuro fica mais curta, no mesmo lugar e com a mesma altura (0 = mapa medido puro)"""
    el = 90 - (np.arange(a) + .5) / a * 180; az = (np.arange(l) + .5) / l * 360 - 180; AZ, EL = np.meshgrid(az, el)
    rec = recuperado(); h, w = rec.shape[:2]; fy = np.clip((90 - EL) / 180 * h - .5, 0, h - 1.001); fx = ((AZ + 180) / 360 * w - .5) % w
    y0 = fy.astype(int); x0 = fx.astype(int); ty = (fy - y0)[..., None]; tx = (fx - x0)[..., None]; x1 = (x0 + 1) % w; y1 = y0 + 1; ty = ty * ty * (3 - 2 * ty); tx = tx * tx * (3 - 2 * tx)
    img = ((rec[y0, x0] * (1 - tx) + rec[y0, x1] * tx) * (1 - ty) + (rec[y1, x0] * (1 - tx) + rec[y1, x1] * tx) * ty) * base
    if definicao > 0:
        v = img.mean(2); m = _borra(v, 26.); d = v - m; s = np.sqrt(_borra(d * d, 26.)) + .012; t = d / s; novo = np.maximum(m + s * 1.12 * np.tanh(2.1 * t) / np.tanh(2.1), .25 * v)      # 26 linhas = 9 graus: realca a borda de cada mancha, nao o miolo
        k = definicao * deg(EL, 66., 52.); img *= (1 + k * (novo / np.maximum(v, 1e-4) - 1))[..., None]          # acima de 60 graus fica o reflexo da marca pronta, que ja foi ajustado letra a letra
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
