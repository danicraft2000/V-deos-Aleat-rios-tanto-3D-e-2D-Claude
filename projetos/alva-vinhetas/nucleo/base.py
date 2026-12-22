"""Núcleo das vinhetas ALVA: cena, mundo, luzes, câmera e animação (Blender/bpy + Cycles).

Unidade de medida: 1.0 = altura da letra maiúscula da marca.
Eixos: X para a direita, Y para o fundo, Z para cima. O título olha para -Y (para a câmera).
"""
import math
import os
import random

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils import noise as _ruido

FPS = 24
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDRIS = bpy.utils.system_resource('DATAFILES', path='studiolights/world')


# ------------------------------------------------------------------ cores
def cor(hexa, a=1.0):
    """'#RRGGBB' (sRGB) -> cor linear RGBA, que é o que o Cycles espera."""
    h = hexa.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c], a)


NOITE, PETROLEO = cor('#071318'), cor('#0F3440')
AMBAR, CORAL, COBRE, MARFIM = cor('#FFB347'), cor('#F0563F'), cor('#D98250'), cor('#F3E9D8')
LUZ_AMBAR = (1.0, .60, .26)      # cor da centelha
LUZ_FRIA = (.42, .68, 1.0)       # contraluz da noite


# ------------------------------------------------------------------ curvas de tempo
def limita(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def suave(x):
    x = limita(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def passo(t, a, b):
    """0 antes de a, 1 depois de b, com aceleração e freio suaves."""
    return suave((t - a) / (b - a))


def freia(x, p=3):
    return 1 - (1 - limita(x)) ** p


def acelera(x, p=3):
    return limita(x) ** p


def mola(x, voltas=2.2, amort=5.0):
    """Vai de 0 a 1 passando um pouco do ponto, como um objeto preso a uma mola."""
    if x <= 0:
        return 0.0
    return 1 - math.exp(-amort * x) * math.cos(2 * math.pi * voltas * x)


def quica(x):
    """Queda com quique (0 = no alto, 1 = no chão)."""
    x = limita(x)
    n, d = 7.5625, 2.75
    if x < 1 / d:
        return n * x * x
    if x < 2 / d:
        x -= 1.5 / d
        return n * x * x + .75
    if x < 2.5 / d:
        x -= 2.25 / d
        return n * x * x + .9375
    x -= 2.625 / d
    return n * x * x + .984375


def mix(a, b, k):
    return a + (b - a) * k


def vmix(a, b, k):
    return Vector(a).lerp(Vector(b), k)


def caminho(pontos, t):
    """Curva suave (Catmull-Rom com tempo) por pontos [(tempo, (x, y, z)), ...]."""
    ts = [p[0] for p in pontos]
    ps = [Vector(p[1]) for p in pontos]
    if t <= ts[0]:
        return ps[0].copy()
    if t >= ts[-1]:
        return ps[-1].copy()
    i = max(k for k in range(len(ts) - 1) if ts[k] <= t)
    t0, t1 = ts[i], ts[i + 1]
    h = t1 - t0
    u = (t - t0) / h

    def tang(k):
        if k in (0, len(ts) - 1):
            return Vector((0,) * len(ps[0]))
        return (ps[k + 1] - ps[k - 1]) / (ts[k + 1] - ts[k - 1])
    m0, m1 = tang(i) * h, tang(i + 1) * h
    u2, u3 = u * u, u * u * u
    return ps[i] * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + ps[i + 1] * (3 * u2 - 2 * u3) + m1 * (u3 - u2)


def ruido1(t, semente=0.0):
    return _ruido.noise(Vector((t, semente * 7.31, semente * 3.17)))


# ------------------------------------------------------------------ animação "assada" (uma chave por quadro)
def gravar(bloco, caminho_dado, valores, f0=-1):
    """Grava uma curva de animação de uma vez só. valores: (n,) ou (n, componentes)."""
    arr = np.asarray(valores, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr[:, None]
    ad = bloco.animation_data or bloco.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f'{bloco.name}_acao')
    n = len(arr)
    for i in range(arr.shape[1]):
        fc = ad.action.fcurve_ensure_for_datablock(bloco, caminho_dado, index=i)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(n)
        co = np.empty(2 * n)
        co[0::2] = np.arange(f0, f0 + n)
        co[1::2] = arr[:, i]
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', [1] * n)  # linear entre quadros
        fc.update()


class Cena:
    """Uma vinheta: cria a cena vazia, guarda duração, câmera, dados de pós e rotina por quadro."""

    def __init__(self, dur, semente=1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.sc = bpy.context.scene
        self.dur, self.n = dur, int(round(dur * FPS))
        self.sc.render.fps = FPS
        self.sc.frame_start, self.sc.frame_end = 0, self.n - 1
        self.rng = np.random.default_rng(semente)
        random.seed(semente)
        self.por_quadro = []        # funções f(t) chamadas antes de cada quadro
        self.centelha = None
        self.usa_neblina = False
        self.luzinhas = None        # luzes distantes desenhadas no acabamento (ver luzes_ao_longe)
        self.calmos = []            # trechos [(início, fim)] em que basta renderizar um quadro sim, um não
        # ajustes padrão do pós (cada cena muda o que quiser)
        self.pos = dict(exposicao=0.0, bloom=.05, halo=.03, risco=.02, vinheta=.30, contraste=1.24,
                        saturacao=1.28, grao=.0085, neblina=None, raios=0.0, tinta_sombra=(.96, 1.0, 1.05),
                        tinta_luz=(1.03, 1.0, .96), entra=.0, sai=.0)

    # ---- objetos
    def ligar(self, dado, nome=None):
        o = bpy.data.objects.new(nome or dado.name, dado)
        self.sc.collection.objects.link(o)
        return o

    def vazio(self, nome='grupo'):
        o = bpy.data.objects.new(nome, None)
        self.sc.collection.objects.link(o)
        return o

    def tempos(self):
        """Tempo (s) de cada chave: um quadro a mais em cada ponta para o borrão de movimento."""
        return [f / FPS for f in range(-1, self.n + 2)]

    def animar(self, obj, fn):
        """fn(t) -> dict(loc=, rot=, esc=) (o que vier). Grava uma chave por quadro."""
        am = [fn(t) for t in self.tempos()]
        for chave, dado in (('loc', 'location'), ('rot', 'rotation_euler'), ('esc', 'scale')):
            if chave in am[0]:
                v = [a[chave] for a in am]
                if chave == 'esc' and np.ndim(v[0]) == 0:
                    v = [(x, x, x) for x in v]
                gravar(obj, dado, [tuple(x) for x in v])
        return obj

    def animar_valor(self, bloco, dado, fn):
        gravar(bloco, dado, [fn(t) for t in self.tempos()])

    # ---- câmera
    def camera(self, fn, tremor=.10, pas=7, oval=1.35):
        """fn(t) -> dict(pos=, alvo=, giro=graus, foco=distância|ponto, lente=mm, f=fstop)."""
        dado = bpy.data.cameras.new('camera')
        cam = self.ligar(dado, 'camera')
        self.sc.camera = cam
        dado.sensor_width = 36
        dado.clip_start, dado.clip_end = .01, 500
        dado.dof.use_dof = True
        dado.dof.aperture_blades = pas
        dado.dof.aperture_ratio = oval       # bokeh levemente oval, de lente anamórfica
        if self.luzinhas:
            self.luzinhas['oval'] = oval
        cam.rotation_mode = 'QUATERNION'
        locs, quats, focos, lentes, fs = [], [], [], [], []
        ant = None
        for t in self.tempos():
            c = fn(t)
            p, a = Vector(c['pos']), Vector(c['alvo'])
            q = (a - p).to_track_quat('-Z', 'Y')
            tr = math.radians(tremor)
            q = q @ Euler((tr * (ruido1(t * .9, 1) + .4 * ruido1(t * 2.7, 2)),
                           tr * (ruido1(t * .8, 3) + .4 * ruido1(t * 2.4, 4)),
                           math.radians(c.get('giro', 0)) + tr * .5 * ruido1(t * .7, 5))).to_quaternion()
            if ant is not None and q.dot(ant) < 0:
                q.negate()
            ant = q
            foco = c.get('foco', a)
            if not isinstance(foco, (int, float)):
                # distância até o plano de foco (e não em linha reta)
                foco = max(.02, (Vector(foco) - p).dot(q @ Vector((0, 0, -1))))
            locs.append(tuple(p))
            quats.append(tuple(q))
            focos.append(foco)
            lentes.append(c.get('lente', 50))
            fs.append(c.get('f', 2.8) * .1)     # cena em miniatura (1:10): desfoque de lente macro
        gravar(cam, 'location', locs)
        gravar(cam, 'rotation_quaternion', quats)
        gravar(dado, 'lens', lentes)
        gravar(dado, 'dof.focus_distance', focos)
        gravar(dado, 'dof.aperture_fstop', fs)
        self.cam = cam
        return cam

    # ---- luzes
    def luzes_ao_longe(self, pos, cor_, forca, raio, atras, clarao=None, apaga=None, **mais):
        """Pontos de luz pequenos e muito fora de foco. Eles não entram no render, que precisaria de amostras demais:
        o acabamento desenha para cada um o disco exato que esta lente faria.

        atras: neblina de quem tapa as luzes e neblina do fundo; entre as duas, a luz aparece aos poucos.
        clarao, apaga: instante (s) em que cada ponto dispara um flash ou se apaga, ou -1.
        mais: balanco (quanto oscila para os lados, como um celular na mão), cintila (0 a 1, como estrela),
        desfoque (1 = o desta lente) e nevoa (início e alcance da neblina da cena: a luz some se algo mais perto a cobre)."""
        n = len(pos)
        col = [np.asarray(pos, float), np.broadcast_to(np.asarray(cor_, float), (n, 3))]
        col += [np.broadcast_to(np.asarray(-1 if v is None else v, float), n)[:, None] for v in (forca, raio, clarao, apaga)]
        self.luzinhas = dict(pontos=np.round(np.concatenate(col, 1), 4).tolist(), atras=list(atras), oval=1.35, **mais)

    def _luz(self, tipo, pos, alvo, energia, cor_, nome):
        l = bpy.data.lights.new(nome or tipo.lower(), tipo)
        l.energy, l.color = energia, tuple(cor_)[:3]
        o = self.ligar(l)
        o.location = pos
        if alvo is not None:
            o.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        return o

    def area(self, pos, alvo, energia, tam=2.0, cor=(1, 1, 1), tam_y=None, abertura=180, visivel=False, nome=None):
        o = self._luz('AREA', pos, alvo, energia, cor, nome)
        l = o.data
        l.size = tam
        if tam_y:
            l.shape, l.size_y = 'RECTANGLE', tam_y
        l.spread = math.radians(abertura)
        o.visible_camera = visivel
        return o

    def ponto(self, pos, energia, raio=.1, cor=(1, 1, 1), nome=None):
        o = self._luz('POINT', pos, None, energia, cor, nome)
        o.data.shadow_soft_size = raio
        o.visible_camera = False
        return o

    def facho(self, pos, alvo, energia, graus=30, borda=.4, raio=.1, cor=(1, 1, 1), nome=None):
        o = self._luz('SPOT', pos, alvo, energia, cor, nome)
        o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = math.radians(graus), borda, raio
        o.visible_camera = False
        return o

    def so_em(self, luz, objetos):
        """Faz uma luz iluminar só esses objetos (por exemplo, sem aparecer refletida na água)."""
        col = bpy.data.collections.new('so_' + luz.name)
        for o in objetos:
            col.objects.link(o)
        luz.light_linking.receiver_collection = col
        return luz

    def sol(self, direcao, energia, graus=.6, cor=(1, 1, 1), nome=None):
        """direcao: para onde a luz viaja."""
        o = self._luz('SUN', (0, 0, 10), None, energia, cor, nome)
        o.rotation_euler = Vector(direcao).to_track_quat('-Z', 'Y').to_euler()
        o.data.angle = math.radians(graus)
        return o

    # ---- mundo
    def _mundo(self):
        w = bpy.data.worlds.new('mundo')
        self.sc.world = w
        w.cycles.sampling_method, w.cycles.sample_map_resolution = 'MANUAL', 256   # refazer o mapa a cada quadro custa caro
        w.node_tree.nodes.clear()
        from .materiais import Nos
        n = Nos(w.node_tree)
        return w, n

    def mundo_cor(self, c, forca=1.0):
        w, n = self._mundo()
        f = n('Background', Color=tuple(c)[:3] + (1,), Strength=forca)
        n.liga(f, n('OutputWorld').inputs[0])
        return w

    def mundo_degrade(self, paradas, forca=1.0, estrelas=0.0, nuvens=0.0, cor_nuvem=None, pintar=None, larg=1536, semente=0, pintar_camera=None):
        """Céu pintado em uma imagem panorâmica. paradas: [(altura de -1 a 1, cor linear), ...] do nadir ao zênite.
        pintar(img, x, y, z) recebe as direções e pode mudar a imagem (sol, softbox, montanhas...).
        pintar_camera: outra pintura, só para o que a câmera vê direto (a primeira fica na luz e nos reflexos)."""
        import cv2
        from .letras import imagem
        from .texturas import GERADORES
        H, W = larg // 2, larg
        teta = (.5 - (np.arange(H) + .5) / H) * np.pi
        fi = -((np.arange(W) + .5) / W - .5) * 2 * np.pi
        z = np.repeat(np.sin(teta)[:, None], W, 1).astype(np.float32)
        x, y = (np.cos(teta)[:, None] * np.cos(fi)[None]).astype(np.float32), (np.cos(teta)[:, None] * np.sin(fi)[None]).astype(np.float32)
        hs = np.array([p[0] for p in paradas])
        im = np.stack([np.interp(z, hs, [p[1][k] for p in paradas]) for k in range(3)], -1).astype(np.float32)
        if nuvens:
            t = GERADORES['medio']()
            k = 210 / (np.maximum(z, 0) + .16)                           # nuvens em perspectiva, mais juntas no horizonte
            m = cv2.remap(t, ((x * k * .8 + 300 + semente * 97) % 1023).astype(np.float32), ((y * k * 1.5 + 500) % 1023).astype(np.float32), cv2.INTER_LINEAR)
            m = np.clip((m - .47) / .24, 0, 1)
            m = (m * m * (3 - 2 * m) * np.clip(z / .10, 0, 1) * nuvens)[..., None]
            c = np.array((cor_nuvem or (1, .55, .35))[:3], np.float32)
            im = im * (1 - m) + c * m * (.35 + .65 * np.clip(1 - z * 1.3, 0, 1))[..., None]
        base = im
        if pintar:
            im = pintar(base, x, y, z)
        w, n = self._mundo()
        d = n('TexCoord').outputs['Generated']
        e = n('TexEnvironment', Vector=d)
        e.image = imagem('ceu', im)
        c = ce = e.outputs[0]
        if pintar_camera:
            e2 = n('TexEnvironment', Vector=d)
            e2.image = imagem('ceu_camera', pintar_camera(base, x, y, z))
            ce = e2.outputs[0]
        if estrelas:                                                     # estrelas nítidas, só para a câmera
            zz = n('SeparateXYZ', Vector=d).outputs['Z']
            v = n('TexVoronoi', Vector=d, Scale=170.0, _feature='F1')
            s = n.faixa(v.outputs['Distance'], .075, .0)
            br = n.conta('POWER', n('SeparateColor', Color=v.outputs['Color']).outputs[0], 7.0)
            s = n.conta('MULTIPLY', n.conta('MULTIPLY', s, br), n.faixa(zz, .02, .35))
            ce = n.mistura(1.0, ce, n.cinza(n.conta('MULTIPLY', s, estrelas)), 'ADD')
        f = n('Background', Color=c, Strength=forca)
        self.no_mundo = f
        if estrelas or pintar_camera:
            g = n('Background', Color=ce, Strength=forca)
            self.no_mundo2 = g
            m = n('MixShader', Fac=n('LightPath').outputs['Is Camera Ray'])
            n.liga(f, m.inputs[1])
            n.liga(g, m.inputs[2])
            f = m
        n.liga(f, n('OutputWorld').inputs[0])
        return w

    def forca_mundo(self, fn):
        """Anima a intensidade do céu: fn(t) -> multiplicador."""
        for no in (self.no_mundo, getattr(self, 'no_mundo2', None)):
            if no:
                self.animar_valor(self.sc.world.node_tree, f'nodes["{no.name}"].inputs[1].default_value', fn)

    def mundo_hdri(self, nome, forca=1.0, giro=0.0, tinta=(1, 1, 1), fundo=None):
        """HDRI de estúdio que já vem no Blender (city, courtyard, forest, interior, night, studio, sunrise, sunset)."""
        w, n = self._mundo()
        v = n('Mapping', Vector=n('TexCoord').outputs['Generated'], Rotation=(0, 0, math.radians(giro)))
        e = n('TexEnvironment', Vector=v)
        e.image = bpy.data.images.load(os.path.join(HDRIS, nome + '.exr'), check_existing=True)
        c = n.mistura(1.0, e.outputs[0], tuple(tinta)[:3] + (1,), 'MULTIPLY')
        f = n('Background', Color=c, Strength=forca)
        self.no_mundo = f
        if fundo is not None:
            g = n('Background', Color=tuple(fundo)[:3] + (1,), Strength=1.0)
            m = n('MixShader', Fac=n('LightPath').outputs['Is Camera Ray'])
            n.liga(f, m.inputs[1])
            n.liga(g, m.inputs[2])
            f = m
        n.liga(f, n('OutputWorld').inputs[0])
        return w

    # ---- render
    def motor(self, res=(1280, 720), spp=12, gpu=False, fios=0, limiar=.09):
        r, c = self.sc.render, self.sc.cycles
        r.engine = 'CYCLES'
        r.resolution_x, r.resolution_y = res
        r.resolution_percentage = 100
        r.use_persistent_data = True
        r.use_motion_blur, r.motion_blur_shutter = True, .5
        if fios:
            r.threads_mode, r.threads = 'FIXED', fios
        c.device = 'CPU'
        if gpu:
            pref = bpy.context.preferences.addons['cycles'].preferences
            for tipo in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
                try:
                    pref.compute_device_type = tipo
                    pref.get_devices()
                    if any(d.type == tipo for d in pref.devices):
                        for d in pref.devices:
                            d.use = d.type == tipo
                        c.device = 'GPU'
                        break
                except TypeError:
                    continue
        c.samples = spp
        c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = True, limiar, min(4, spp)
        c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
        c.denoising_input_passes, c.denoising_prefilter, c.denoising_quality = 'RGB_ALBEDO_NORMAL', 'ACCURATE', 'BALANCED'
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 6, 1, 3
        c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = 6, 10, 0
        c.min_light_bounces = c.min_transparent_bounces = 0
        c.light_sampling_threshold = .02
        c.sample_clamp_indirect, c.blur_glossy = 4.0, .8
        c.caustics_reflective = c.caustics_refractive = False
        c.use_animated_seed = True
        im = r.image_settings
        im.media_type = 'IMAGE'
        im.file_format, im.color_mode, im.color_depth, im.exr_codec = 'OPEN_EXR', 'RGB', '16', 'ZIP'
        if self.usa_neblina:
            self.sc.view_layers[0].use_pass_mist = True
            im.media_type = 'MULTI_LAYER_IMAGE'
            im.file_format, im.color_depth, im.exr_codec = 'OPEN_EXR_MULTILAYER', '16', 'ZIP'
            m = self.sc.world.mist_settings
            m.start, m.depth, m.falloff = self.usa_neblina
        for a, v in getattr(self, 'ciclos', {}).items():
            setattr(c, a, v)

    def renderizar_quadro(self, f, arquivo):
        """Renderiza o quadro f em EXR e devolve os dados que o pós usa (posição da centelha na tela)."""
        self.sc.frame_set(f)
        for fn in self.por_quadro:
            fn(f / FPS)
        self.sc.render.filepath = arquivo
        bpy.ops.render.render(write_still=True)
        d = self.cam.data
        M = self.cam.matrix_world.normalized().inverted()
        dados = dict(camera=[round(v, 6) for linha in M[:3] for v in linha] + [round(d.lens, 4), round(d.dof.focus_distance, 5), round(d.dof.aperture_fstop, 5)])
        if self.centelha:
            p = self.centelha.raiz.matrix_world.translation
            uv = world_to_camera_view(self.sc, self.cam, p)
            dados['centelha'] = [uv.x, 1 - uv.y, uv.z, self.centelha.raio * d.lens / (36 * max(uv.z, .05)),
                                 self.centelha.luz.data.energy / self.centelha.energia]
        return dados


__all__ = [k for k in globals() if not k.startswith('_')]
