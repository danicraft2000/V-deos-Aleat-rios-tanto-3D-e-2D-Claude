"""Aplica dados/animacao.json na cena: poucas chaves Bezier por curva, todas editaveis no Graph Editor.

Hierarquia montada aqui
  LOGO (Empty, rotacao X = 90 graus: o plano XY do logotipo vira o plano XZ do Blender)
   |- V, A1, N, G, U, A2, R, D, A3      delta_location = posicao final no logotipo
   |                                     location       = deslocamento animado (0,0,0 a partir do quadro 141)
   |                                     rotation_euler = giro em torno do proprio centro (0,0,0 a partir do quadro 141)
   |- CAMERA                             trajetoria recuperada do video original
       |- CTRL_M, CTRL_I, CTRL_X         controladores: posicao e giro animados no espaco da camera
           |- M, I, X                    letra com a orientacao final fixa
"""
import bpy, json, math
from mathutils import Matrix, Vector

FIM_PRATA, FIM_MIX, FIM_LOGO, FIM = 141, 182, 219, 221      # camera e prata param em 141; MIX para em 182; preto em 220-221


def fcurvas(bloco):
    """colecao de F-curves do bloco (compativel com Blender 4.5 e 5.x)"""
    ad = bloco.animation_data; a = ad.action
    if hasattr(a, 'fcurves'): return a.fcurves
    from bpy_extras import anim_utils
    return anim_utils.action_get_channelbag_for_slot(a, ad.action_slot).fcurves


def aplicar_curva(bloco, caminho, indice, chaves, escala=1.0, grupo=None):
    """chaves = [[quadro, valor, inclinacao_antes, inclinacao_depois], ...]; trechos cubicos exatos (alcas a 1/3)"""
    def grava(v):
        if indice < 0: exec_set(bloco, caminho, v)
        else: getattr(bloco, caminho)[indice] = v
    for q, v, _, _ in chaves:
        grava(v * escala); bloco.keyframe_insert(caminho, index=indice, frame=q, group=grupo or caminho)
    fc = fcurvas(bloco).find(caminho, index=max(indice, 0)); n = len(chaves)
    for i, (q, v, a, b) in enumerate(chaves):
        k = fc.keyframe_points[i]; k.interpolation = 'BEZIER'; tipo = 'ALIGNED' if abs(a - b) < 1e-9 else 'FREE'; k.handle_left_type = k.handle_right_type = tipo
        ha = (q - chaves[i - 1][0]) / 3 if i else 1.; hb = (chaves[i + 1][0] - q) / 3 if i < n - 1 else 1.
        k.handle_left = (q - ha, (v - a * ha) * escala); k.handle_right = (q + hb, (v + b * hb) * escala)
    fc.extrapolation = 'CONSTANT'; fc.update(); return fc


def exec_set(bloco, caminho, v):
    alvo = bloco; partes = caminho.split('.')
    for p in partes[:-1]: alvo = getattr(alvo, p)
    if partes[-1].startswith('["'): alvo[partes[-1][2:-2]] = v
    else: setattr(alvo, partes[-1], v)


def vazio(nome, pai=None, tam=.2, tipo='PLAIN_AXES', col=None):
    o = bpy.data.objects.new(nome, None); o.empty_display_size = tam; o.empty_display_type = tipo; (col or bpy.context.scene.collection).objects.link(o); o.parent = pai; return o


def animar(objs, arq, larg=1280):
    """objs: dict letra -> objeto (vm_geometria.criar_letras). Devolve (logo, camera, controladores)"""
    A = json.load(open(arq, encoding='utf-8')); G = math.radians(1); logo = vazio('LOGO', tam=.5, tipo='ARROWS'); logo.rotation_euler = (math.pi / 2, 0, 0)
    for L, d in A['prata'].items():
        o = objs[L]; o.parent = logo; o.delta_location = d['pivo']; o.rotation_mode = 'XYZ'
        for i, e in enumerate('xyz'): aplicar_curva(o, 'location', i, d['desl_' + e], grupo='Deslocamento'); aplicar_curva(o, 'rotation_euler', i, d['giro_' + e], G, grupo='Giro')
        if 'escala' in d:
            for i in range(3): aplicar_curva(o, 'scale', i, d['escala'], grupo='Escala (profundidade)')
    c = A['camera']; cam = bpy.data.cameras.new('CAMERA'); co = bpy.data.objects.new('CAMERA', cam); bpy.context.scene.collection.objects.link(co); co.parent = logo; co.rotation_mode = 'XYZ'
    for i, e in enumerate('xyz'): aplicar_curva(co, 'location', i, c['loc_' + e], grupo='Posicao'); aplicar_curva(co, 'rotation_euler', i, c['rot_' + e], G, grupo='Rotacao')
    f720 = c['f'] * c['ay']                                   # distancia focal em pixels para 720 linhas -> mesmo campo VERTICAL do original
    cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 36 * f720 / 1280; cam.clip_start = .02; cam.clip_end = 200; ctrl = {}
    for L, d in A['mix'].items():
        k = vazio('CTRL_' + L, co, .15, 'SPHERE'); k.scale = (d.get('escala', 1.),) * 3; ctrl[L] = k; o = objs[L]; o.parent = k; Rf = Matrix(d['final']); giro, fixo = (k, o) if d['lado'] == 'esq' else (o, k)
        fixo.rotation_mode = 'QUATERNION'; fixo.rotation_quaternion = Rf.to_quaternion(); giro.rotation_mode = d['ordem'].upper()
        for i, e in enumerate('xyz'): aplicar_curva(k, 'location', i, d['loc_' + e], grupo='Posicao'); aplicar_curva(giro, 'rotation_euler', i, d['giro_' + e], G, grupo='Giro')
    bpy.context.scene.camera = co; return logo, co, ctrl
