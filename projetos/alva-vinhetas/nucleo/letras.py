"""Tipografia das vinhetas: lê os contornos da fonte e cria letras 3D com chanfro.

As letras V e A usam sempre os caracteres especiais da fonte (U+E04F e U+E000), inclusive com acento (Ã, Á, Â).
"""
import math
import os

import bpy
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

ESPECIAIS = {'V': 'V.alt02', 'A': 'A.alt01', 'Ã': 'Atilde.alt01', 'Á': 'Aacute.alt01', 'Â': 'Acircumflex.alt01'}
BASE_KERN = {'Ã': 'A', 'Á': 'A', 'Â': 'A', 'É': 'E', 'Ê': 'E', 'Ó': 'O', 'Ô': 'O', 'Õ': 'O', 'Í': 'I', 'Ú': 'U', 'Ç': 'C'}


class Fonte:
    def __init__(self, arquivo):
        self.arquivo = arquivo
        self.tt = TTFont(arquivo)
        self.gs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.rev = {}
        for c, g in self.cmap.items():
            self.rev.setdefault(g, chr(c))
        self.cap = max(p[1] for seg in self._pen('H') for p in seg[1])
        self.pil = ImageFont.truetype(arquivo, 1000)
        self.esc = self.tt['head'].unitsPerEm / 1000

    def _pen(self, glifo):
        p = DecomposingRecordingPen(self.gs)
        self.gs[glifo].draw(p)
        return p.value

    def glifo(self, ch):
        g = ESPECIAIS.get(ch)
        return g if g in self.gs else self.cmap.get(ord(ch), 'space')

    def _car(self, ch):
        ch = BASE_KERN.get(ch, ch)
        return self.rev.get(self.glifo(ch), ch)

    def kern(self, a, b):
        a, b = self._car(a), self._car(b)
        f = self.pil.getlength
        return (f(a + b) - f(a) - f(b)) * self.esc / self.cap

    def avanco(self, ch):
        return self.gs[self.glifo(ch)].width / self.cap

    def contornos(self, ch):
        """Contornos fechados em segmentos cúbicos [(p0, c1, c2, p3), ...], na escala maiúscula = 1."""
        k = 1 / self.cap
        saida, atual, p0, ini = [], [], None, None

        def reta(a, b):
            if (a - b).length > 1e-7:
                atual.append((a, a.lerp(b, 1 / 3), a.lerp(b, 2 / 3), b))

        for op, args in self._pen(self.glifo(ch)):
            pts = [Vector((x * k, y * k)) for x, y in (q for q in args if q is not None)]
            if op == 'moveTo':
                p0 = ini = pts[0]
                atual = []
            elif op == 'lineTo':
                reta(p0, pts[0])
                p0 = pts[0]
            elif op == 'curveTo':
                atual.append((p0, pts[0], pts[1], pts[2]))
                p0 = pts[2]
            elif op == 'qCurveTo':
                ctrl, fim = pts[:-1], pts[-1]
                for i, q in enumerate(ctrl):
                    e = fim if i == len(ctrl) - 1 else (q + ctrl[i + 1]) / 2
                    atual.append((p0, p0.lerp(q, 2 / 3), e.lerp(q, 2 / 3), e))
                    p0 = e
            elif op in ('closePath', 'endPath'):
                reta(p0, ini)
                if atual:
                    saida.append(atual)
        return saida

    def dispor(self, texto, altura=1.0, espaco=0.0, largura=None):
        """Posição x de cada letra. Com `largura`, abre o espaço entre letras até preencher essa largura."""
        def montar(esp):
            x, xs, ant = 0.0, [], None
            for ch in texto:
                if ant:
                    x += (self.kern(ant, ch) + esp) * altura
                xs.append(x)
                x += self.avanco(ch) * altura
                ant = ch
            ini = min(xs[i] + self.caixa(c)[0] * altura for i, c in enumerate(texto) if c != ' ')
            fim = max(xs[i] + self.caixa(c)[1] * altura for i, c in enumerate(texto) if c != ' ')
            return [v - ini for v in xs], fim - ini
        xs, l = montar(espaco)
        if largura and len(texto) > 1:
            espaco += (largura - l) / (altura * (len(texto) - 1))
            xs, l = montar(espaco)
        return xs, l

    def caixa(self, ch):
        ps = [p for c in self.contornos(ch) for s in c for p in (s[0], s[3])]
        if not ps:
            return 0, 0, 0, 0
        return min(p.x for p in ps), max(p.x for p in ps), min(p.y for p in ps), max(p.y for p in ps)

    def vale_do_v(self, r):
        """Centro de uma esfera de raio r apoiada nas duas paredes do V (coordenadas do glifo V)."""
        ps = [s[0] for c in self.contornos('V') for s in c]
        topo = sorted(p.x for p in ps if abs(p.y - 1) < 1e-3)
        dentro = [p for p in ps if .05 < p.y < .95]
        xe, xd = topo[1], topo[2]
        ya = min(p.y for p in dentro)
        xa = max(p.x for p in dentro if abs(p.y - ya) < 1e-3)
        teta = math.atan2(xd - xa, 1 - ya)
        return Vector((xe + r, ya + r / math.tan(teta / 2) * 1.0 + 0.002))


def _reto(s):
    d = Vector(s[3]) - Vector(s[0])
    fora = lambda q: abs(d.x * (q[1] - s[0][1]) - d.y * (q[0] - s[0][0]))
    return max(fora(s[1]), fora(s[2])) < 1e-5 * max(d.length, 1e-9)


def _malha(cont, prof, chanfro, seg=3, res=10, desloc=0.0):
    """Contornos -> malha com frente, lados e chanfro, já em pé e virada para -Y."""
    cu = bpy.data.curves.new('g', 'CURVE')
    cu.dimensions, cu.fill_mode = '2D', 'BOTH'
    cu.extrude = max(prof / 2 - chanfro, 0)
    cu.bevel_depth, cu.bevel_resolution, cu.offset = chanfro, seg, desloc - chanfro
    for c in cont:
        sp = cu.splines.new('BEZIER')
        n = len(c)
        sp.bezier_points.add(n - 1)
        for i, s in enumerate(c):
            b = sp.bezier_points[i]
            b.handle_left_type = b.handle_right_type = 'FREE'
            b.co = (*s[0], 0)
            b.handle_right = (*s[1], 0)
            b.handle_left = (*c[i - 1][2], 0)
            # trecho reto não ganha pontos no meio: perto da quina eles dobrariam o chanfro sobre ele mesmo
            if _reto(s):
                b.handle_right_type = 'VECTOR'
            if _reto(c[i - 1]):
                b.handle_left_type = 'VECTOR'
        sp.use_cyclic_u, sp.resolution_u = True, res
    o = bpy.data.objects.new('g', cu)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(cu)
    # costura as bordas para o chanfro refletir de forma contínua
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
    return me


def _normais(o):
    """Sombreamento suave no chanfro, sem deformar o reflexo das faces planas."""
    me = o.data
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(40))
    m = o.modifiers.new('normais', 'WEIGHTED_NORMAL')
    m.keep_sharp, m.weight, m.mode = True, 80, 'FACE_AREA'


def texto3d(cena, fonte, texto, mat, altura=1.0, prof=.3, chanfro=.02, espaco=0.0, largura=None,
            origem='base', seg=3, deitado=False, desloc=0.0):
    """Cria um objeto por letra. Devolve (raiz, [letras], largura). A raiz fica no centro da base do texto."""
    xs, l = fonte.dispor(texto, altura, espaco, largura)
    raiz = cena.vazio(f'txt_{texto}')
    objs, cache = [], {}
    for ch, x in zip(texto, xs):
        if ch == ' ':
            continue
        x0, x1, _, y1 = fonte.caixa(ch)
        cx = (x0 + x1) / 2
        if ch not in cache:
            cont = [[tuple((p - Vector((cx, 0))) * altura for p in s) for s in c] for c in fonte.contornos(ch)]
            me = _malha(cont, prof, chanfro, seg, desloc=desloc)
            if origem == 'centro':
                me.transform(Matrix.Translation((0, 0, -altura / 2)))
            me.materials.append(mat)
            cache[ch] = me
        o = cena.ligar(cache[ch], f'letra_{ch}')
        _normais(o)
        o.parent = raiz
        o.location = (x + cx * altura - l / 2, 0, altura / 2 if origem == 'centro' else 0)
        objs.append(o)
    if deitado:
        raiz.rotation_euler = (-math.pi / 2, 0, 0)
    return raiz, objs, l


def mascara(fonte_marca, fonte_prog, marca, programa, larg_px, larg_u, alt_u, alt_prog=.24, vao=.20, desf=0.0, centro_y=None):
    """Imagem (float 0-1) com o título ALVA + programa, para cenas em que ele é escrito em uma superfície.

    Devolve (matriz, função que converte ponto da letra -> coordenada no plano). Plano: larg_u x alt_u, centrado em 0.
    """
    esc = larg_px / larg_u
    H = int(round(alt_u * esc))
    ss = 3
    im = Image.new('L', (larg_px * ss, H * ss), 0)
    dr = ImageDraw.Draw(im)
    xs, l = fonte_marca.dispor(marca)
    total = 1 + (vao + alt_prog if programa else 0)
    base = (centro_y if centro_y is not None else 0) + total / 2 - 1       # linha de base de ALVA
    ox = -l / 2

    def desenhar(fonte, texto, xs, x0, y0, alt):
        for ch, x in zip(texto, xs):
            # pinta cada contorno alternando cheio/vazado (furos do A, R, O...)
            conts = []
            for c in fonte.contornos(ch):
                pts = []
                for a, b, d, e in c:
                    for i in range(8):
                        u = i / 8
                        pts.append(a * (1 - u) ** 3 + b * 3 * u * (1 - u) ** 2 + d * 3 * u * u * (1 - u) + e * u ** 3)
                area = sum(p.x * q.y - q.x * p.y for p, q in zip(pts, pts[1:] + pts[:1])) / 2
                conts.append((area, pts))
            if not conts:
                continue
            sinal = max(conts, key=lambda k: abs(k[0]))[0]
            for area, pts in sorted(conts, key=lambda k: -abs(k[0])):
                px = [((x0 + x + p.x * alt + larg_u / 2) * esc * ss, (alt_u / 2 - (y0 + p.y * alt)) * esc * ss) for p in pts]
                dr.polygon(px, fill=255 if area * sinal > 0 else 0)
    desenhar(fonte_marca, marca, xs, ox, base, 1.0)
    if programa:
        xp, lp = fonte_prog.dispor(programa, alt_prog, largura=l if len(programa) > 3 else l * .6)
        desenhar(fonte_prog, programa, xp, -lp / 2, base - vao - alt_prog, alt_prog)
    im = im.resize((larg_px, H), Image.LANCZOS)
    iv = marca.index('V')

    def ponto_v(r):
        q = fonte_marca.vale_do_v(r)
        return Vector((ox + xs[iv] + q.x, base + q.y))
    return np.asarray(im, dtype=np.float32) / 255, ponto_v, base


def imagem(nome, matriz, linear=True):
    """Matriz float (H, W) ou (H, W, 3) -> imagem do Blender."""
    m = np.asarray(matriz, dtype=np.float32)
    if m.ndim == 2:
        m = np.repeat(m[..., None], 3, axis=2)
    h, w = m.shape[:2]
    im = bpy.data.images.new(nome, w, h, float_buffer=True, alpha=False)
    if linear:
        im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = m[::-1]
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    return im
