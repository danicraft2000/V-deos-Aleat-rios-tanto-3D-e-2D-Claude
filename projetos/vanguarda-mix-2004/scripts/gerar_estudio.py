"""Estudio refletido pelo cromado das letras VANGUARDA (sala com janelas, no espirito da esfera de referencia enviada pelo cliente).

    blender -b -P scripts/gerar_estudio.py            ou   python scripts/gerar_estudio.py   (modulo bpy)
Gera texturas/estudio_cromado.exr: panorama equiretangular HDR. Ate 1,3 ele MULTIPLICA o reflexo historico; acima disso (janelas, luminarias) ele SOMA luz.
Pode ser trocado por qualquer HDRI. Angulos: az = 0 atras da camera na pose final, + para a direita; el = altura.
"""
import numpy as np, os
W, H = 4096, 2048; R = np.random.default_rng(2004)
u = (np.arange(W) + .5) / W; v = (np.arange(H) + .5) / H; al = (.5 - u) * 2 * np.pi; AZ = np.degrees(np.arctan2(np.cos(al), -np.sin(al)))[None].repeat(H, 0).astype(np.float32); EL = (v * 180 - 90)[:, None].repeat(W, 1).astype(np.float32)          # linha 0 = embaixo


def s(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def d(az): return (AZ - az + 180) % 360 - 180          # distancia em azimute, com volta
def caixa(az, larg, e0, e1, m=.22): c = np.cos(np.radians(np.clip(EL, -80, 80))); x = np.abs(d(az)); return (1 - s(x, larg / 2 - m, larg / 2 + m)) * s(EL, e0 - m, e0 + m) * (1 - s(EL, e1 - m, e1 + m))
def onda(n, sx, sy):
    f = np.fft.fft2(R.normal(size=(256, 512))); fx = np.fft.fftfreq(512)[None]; fy = np.fft.fftfreq(256)[:, None]; a = np.fft.ifft2(f * np.exp(-2 * np.pi**2 * ((fx * sx)**2 + (fy * sy)**2))).real; a = (a - a.mean()) / a.std(); i = np.arange(H) * 256 / H; j = np.arange(W) * 512 / W; i0 = i.astype(int); j0 = j.astype(int); fi = (i - i0)[:, None]; fj = (j - j0)[None]; q = lambda y, x: a[np.minimum(y, 255)[:, None], x[None] % 512]; return ((1 - fi) * ((1 - fj) * q(i0, j0) + fj * q(i0, j0 + 1)) + fi * ((1 - fj) * q(i0 + 1, j0) + fj * q(i0 + 1, j0 + 1))) * n


# ---- sala: chao, parede, teto (multiplicador, media perto de 1)
hz = -2.5 + 1.1 * np.sin(np.radians(AZ * 2 + 40)) + .5 * np.sin(np.radians(AZ * 5)); t0 = 27 + 5 * np.cos(np.radians(AZ * 4))          # horizonte e quina do teto
chao = 1.42 - .62 * s(-EL, 2, 26) + .30 * s(-EL, 40, 80); parede = .60 + .52 * s(EL, 0, 20) + .10 * onda(1, 9, 5); teto = 1.28 - .30 * s(EL, 30, 62) + .25 * s(EL, 66, 80)
b = chao * (1 - s(EL, hz - .25, hz + .25)) + s(EL, hz - .25, hz + .25) * (parede * (1 - s(EL, t0 - .3, t0 + .3)) + teto * s(EL, t0 - .3, t0 + .3)); b *= 1 - .45 * caixa(0, 361, -2.6, .1, .5) * s(EL, hz, hz + .4)          # rodape escuro
for az in (-152, -112, -72, -30, 24, 62, 104, 148): b *= 1 - .42 * caixa(az, 3.2, -1.5, 29, .3)          # pilares
for e in (38, 47, 57): b *= 1 - .30 * caixa(0, 361, e, e + 1.5, .3)          # vigas do teto
for az in range(-180, 180, 30): b *= 1 - .22 * np.exp(-(d(az) / .8)**2) * s(-EL, 6, 14)          # juntas do piso
C = np.dstack([b * (1 + .035 * (EL < hz)), b, b * (1 - .045 * (EL < hz) + .03 * (EL > t0))])

# ---- janelas e luminarias (HDR, soma)
luz = np.zeros((H, W, 3), np.float32); ceu = np.dstack([2.5 + .8 * s(-EL, -26, 0), 2.8 + .55 * s(-EL, -26, 0), 3.3 + .1 * s(-EL, -26, 0)]); fora = np.clip(1. + .45 * onda(1, 3, 3), .3, 2)[:, :, None] * np.array([.65, .68, .66])
def janela(az, larg, e0, e1, col, lin, forca=1.):
    global luz, C
    v = caixa(az, larg, e0, e1); 
    for i in range(1, col): v *= 1 - caixa(az - larg / 2 + larg * i / col, .85, e0 - 1, e1 + 1, .2)
    for j in range(1, lin): v *= 1 - caixa(az, larg + 1, e0 + (e1 - e0) * j / lin - .35, e0 + (e1 - e0) * j / lin + .35, .2)
    k = s(EL + 1.2 * onda(1, 2, 2), e0 + (e1 - e0) * .22, e0 + (e1 - e0) * .22 + 1.2)[:, :, None]; luz = luz * (1 - v[:, :, None]) + v[:, :, None] * forca * (ceu * k + fora * (1 - k)); C = C * (1 - .55 * (caixa(az, larg + 2.6, e0 - 1.3, e1 + 1.3) - caixa(az, larg, e0, e1)).clip(0)[:, :, None])
    q = np.exp(-(d(az) / (larg * .55))**4) * s(-EL, 3, 7) * (1 - s(-EL, 20, 44)); luz += (q * .30 * forca)[:, :, None] * np.array([1.05, 1., .94])          # clarao da janela no piso
for j in ((-12.6, 8.6, -1.2, 22, 2, 3, .72), (14.6, 8.2, -1.2, 21, 2, 3, .75), (43, 26, -1, 25, 3, 2, 1.), (84, 9, 0, 22, 1, 3, .8), (126, 27, -1.5, 25, 4, 2, 1.), (170, 14, 1, 24, 2, 2, .9), (-168, 7, 1, 24, 1, 3, .7), (-132, 24, -1, 25, 3, 2, 1.), (-91, 12, 0, 23, 2, 2, .9), (-51, 22, -1, 25, 3, 2, 1.)): janela(*j)
for az, larg, e0, e1, f in ((-70, 34, 50, 55, 2.), (10, 40, 50, 55.5, 2.), (95, 34, 50, 55, 2.), (175, 38, 50, 55, 2.), (-140, 40, 62, 72, 1.6), (40, 46, 62, 72, 1.6), (130, 40, 62, 72, 1.6), (-50, 46, 62, 72, 1.6)): luz += (caixa(az, larg, e0, e1, .5) * f)[:, :, None] * np.array([1., .99, .97])
S = np.clip(C, .12, 1.3) + luz


if __name__ == '__main__':
    import bpy
    sc = bpy.context.scene; q = sc.render.image_settings; q.file_format = 'OPEN_EXR'; q.color_mode = 'RGB'; q.color_depth = '16'; q.exr_codec = 'DWAA'; q.quality = 90; im = bpy.data.images.new('estudio', W, H, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; px = np.ones((H, W, 4), np.float32); px[:, :, :3] = S; im.pixels.foreach_set(px.ravel()); im.update()
    sai = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'texturas', 'estudio_cromado.exr'); im.save_render(sai, scene=sc); print(sai, os.path.getsize(sai), 'media %.2f' % S.mean())
    if os.environ.get('VER'): x = np.clip(S[::-1][::2, ::2] / 3, 0, 1) ** (1 / 2.2); np.save(os.environ['VER'], (x * 255).astype(np.uint8))
