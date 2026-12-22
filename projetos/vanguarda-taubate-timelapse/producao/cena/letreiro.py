"""Letras do letreiro VANGUARDA (V e A inclinados, como nas fotos) e placa da TV Vanguarda Paulista."""
import os
import numpy as np
import bpy
from .malha import Malha, area2

FONTE = '/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreadventor-bold.otf'
# contornos em altura de caixa = 1
V = ([(0, 0), (.245, 0), (.80, 1), (.545, 1), (.255, .47), (.255, 1), (0, 1)], [])
A = ([(0, 0), (.262, 0), (.352, .165), (.545, .165), (.545, 0), (.80, 0), (.80, 1), (.545, 1)],
     [[(.452, .345), (.545, .345), (.545, .515)]])
LARG = {'V': .80, 'A': .80}


def _contorno_fonte(ch):
    """contornos (poligonais) de uma letra da fonte, altura de caixa = 1."""
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import RecordingPen
    f = TTFont(FONTE)
    gs = f.getGlyphSet()
    cap = f['OS/2'].sCapHeight or 740
    pen = RecordingPen()
    gs[f.getBestCmap()[ord(ch)]].draw(pen)
    cs, p = [], None
    for op, a in pen.value:
        if op == 'moveTo':
            cs.append([a[0]])
            p = np.array(a[0], float)
        elif op == 'lineTo':
            cs[-1].append(a[0])
            p = np.array(a[0], float)
        elif op == 'curveTo':
            p1, p2, p3 = (np.array(x, float) for x in a)
            for t in np.linspace(0, 1, 11)[1:]:
                cs[-1].append(tuple((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3))
            p = p3
    cs = [np.array(c, float) / cap for c in cs]
    x0 = min(c[:, 0].min() for c in cs)
    for c in cs:
        c[:, 0] -= x0
    y1 = max(c[:, 1].max() for c in cs)
    return cs, max(c[:, 0].max() for c in cs), y1


def letra_mesh(ch, alt, prof, nome, mats):
    """letra extrudada com chanfro; X = largura, Y = altura, Z = frente."""
    if ch in 'VA':
        ext, furos = (V, A)[ch == 'A']
        cs, w = [np.array(ext, float)] + [np.array(h, float) for h in furos], LARG[ch]
    else:
        cs, w, _ = _contorno_fonte(ch)
        k = {'N': .72, 'G': .84, 'U': .64, 'R': .66, 'D': .68}.get(ch, w) / w      # larguras medidas na foto
        for c in cs:
            c[:, 0] *= k
        w *= k
    cu = bpy.data.curves.new(nome, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    for c in cs:
        d = np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1)
        c = c[d > 1e-6]
        s = cu.splines.new('POLY')
        s.points.add(len(c) - 1)
        s.points.foreach_set('co', np.c_[c * alt, np.zeros(len(c)), np.ones(len(c))].astype(np.float32).ravel())
        s.use_cyclic_u = True
    cu.extrude = prof / 2 - .006
    cu.bevel_depth = .006
    cu.bevel_resolution = 1
    cu.offset = -.006
    o = bpy.data.objects.new(nome + '_c', cu)
    bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    me.name = nome
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    return me, w * alt


ESP = {'VA': -.215, 'AN': .09, 'NG': .065, 'GU': .085, 'UA': -.10, 'AR': .09, 'RD': .06, 'DA': -.20}


def vanguarda(alt, prof, mats, col, origem, dirx, nome='letra'):
    """9 objetos de letra apoiados em 'origem' (canto inferior esquerdo), correndo em dirx, frente = dirx x Z."""
    txt = 'VANGUARDA'
    dx = np.asarray(dirx, float) / np.linalg.norm(dirx)
    from mathutils import Matrix
    fr = np.cross(dx, [0, 0, 1])
    M = Matrix(((dx[0], 0, fr[0], 0), (dx[1], 0, fr[1], 0), (dx[2], 1, fr[2], 0), (0, 0, 0, 1)))
    x, out = 0.0, []
    for i, ch in enumerate(txt):
        me, w = letra_mesh(ch, alt, prof, f'{nome}_{i}{ch}', mats)
        o = bpy.data.objects.new(f'{nome}_{i}{ch}', me)
        col.objects.link(o)
        p = np.asarray(origem, float) + dx * x + fr * prof / 2
        o.matrix_world = Matrix.Translation(p) @ M
        out.append(o)
        x += w + ESP.get(txt[i:i + 2], 0) * alt
    return out, x


def placa_paulista(caminho, w=2700, h=660, completa=True):
    """arte da placa 'TV VANGUARDA PAULISTA' com o cone cromado (redesenhada a partir das fotos)."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    s = 2
    W, Hh = w * s, h * s
    rng = np.random.default_rng(5)
    im = Image.new('RGB', (W, Hh), (190, 194, 176))
    d = ImageDraw.Draw(im)
    for x in range(0, W, W // 6):                                   # emendas das chapas
        d.line([(x, 0), (x, Hh)], fill=(160, 164, 146), width=3 * s)
    f1 = ImageFont.truetype(FONTE, int(205 * s))
    f2 = ImageFont.truetype(FONTE, int(118 * s))
    f3 = ImageFont.truetype(FONTE, int(132 * s))

    def texto(t, f, cx, cy, cor, larg=None, contorno=0):
        b = d.textbbox((0, 0), t, font=f, stroke_width=contorno)
        tw, th = b[2] - b[0], b[3] - b[1]
        lay = Image.new('L', (tw + 8, th + 8), 0)
        dl = ImageDraw.Draw(lay)
        if contorno:
            dl.text((4 - b[0], 4 - b[1]), t, font=f, fill=255, stroke_width=contorno, stroke_fill=255)
            dl.text((4 - b[0], 4 - b[1]), t, font=f, fill=0)
        else:
            dl.text((4 - b[0], 4 - b[1]), t, font=f, fill=255)
        if larg:
            lay = lay.resize((int(larg), lay.height), Image.LANCZOS)
        im.paste(cor, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)
    ty = Hh * (.27 if completa else .5)
    texto('TV VANGUARDA PAULISTA', f1, W * .60, ty, (30, 26, 26), W * .70)
    if completa:
        texto('REDE GLOBO', f2, W * .60, Hh * .54, (228, 230, 214), W * .235, contorno=3 * s)
        texto('UNIDADE TAUBATÉ', f3, W * .60, Hh * .78, (30, 26, 26), W * .315)
    # cone cromado: folha enrolada em forma de V/P
    n = 900
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1.0)
    lay = np.zeros((n, n, 4), np.float32)
    # corpo do cone: topo elíptico, ponta embaixo em (.50,.98)
    ponta = np.array([.50, .98])
    esq, dirr = np.array([.13, .10]), np.array([.86, .30])
    t = np.clip((yy - .05) / .93, 0, 1)
    xe = esq[0] + (ponta[0] - esq[0]) * np.clip((yy - esq[1]) / (ponta[1] - esq[1]), 0, 1)
    xd = dirr[0] + (ponta[0] - dirr[0]) * np.clip((yy - dirr[1]) / (ponta[1] - dirr[1]), 0, 1)
    topo = .055 + .27 * np.clip((xx - .13) / .73, 0, 1) ** 2.1
    dentro = (xx > xe) & (xx < xd) & (yy > topo)
    u = np.clip((xx - xe) / np.maximum(xd - xe, 1e-3), 0, 1)
    tom = np.interp(u, [0, .06, .16, .30, .42, .50, .58, .70, .84, 1], [.25, .18, .50, .92, .80, .35, .95, .55, .30, .62])
    lay[..., :3] = tom[..., None] * np.array([1, 1, .98])
    lay[..., 3] = dentro
    # boca do cone (interior escuro) à direita, em cima
    boca = ((xx - .60) / .27) ** 2 + ((yy - .245) / .165) ** 2 < 1
    boca &= (xx > .46) & (yy > topo - .01)
    ti = np.interp(np.clip((xx - .46) / .40, 0, 1), [0, .25, .4, .6, 1], [.18, .30, .52, .28, .10])
    lay[boca, :3] = (ti[..., None] * np.array([1, 1, .9]))[boca]
    lay[boca, 3] = 1
    L = Image.fromarray((lay * 255).astype(np.uint8), 'RGBA').resize((int(Hh * .92), int(Hh * .92)), Image.LANCZOS)
    al = L.split()[3].filter(ImageFilter.GaussianBlur(1.2 * s))
    borda = al.filter(ImageFilter.MaxFilter(9))
    im.paste((226, 228, 214), (int(W * .045), int(Hh * .04)), borda)
    im.paste(L, (int(W * .045), int(Hh * .04)), al)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    from scipy.ndimage import gaussian_filter
    suj = gaussian_filter(rng.normal(size=(h, w)), (70, 6)) * 90 + gaussian_filter(rng.normal(size=(h, w)), 40) * 160
    a = a * (1 - np.clip(suj * .10 + .03, 0, .22))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(caminho)
    return caminho
