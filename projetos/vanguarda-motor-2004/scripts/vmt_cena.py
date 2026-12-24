"""Monta a cena completa da Vanguarda Motor 2004 e grava blend/vanguarda_motor_2004.blend

Uso:  python vmt_cena.py [--salvar]        (com o modulo bpy)   ou   blender -b -P vmt_cena.py -- --salvar
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Quaternion
import vmt_base as B
import vmt_geometria as G


def colecao(nome, pai=None):
    c = bpy.data.collections.new(nome); (pai or bpy.context.scene.collection).children.link(c); return c


def chaves(o, caminho, quadros, valores, indice=-1, interp='LINEAR'):
    """grava uma curva de animacao de uma vez so"""
    if o.animation_data is None: o.animation_data_create()
    ad = o.animation_data
    if ad.action is None:
        ad.action = bpy.data.actions.new('A_' + o.name); s = ad.action.slots.new(id_type=o.id_type, name=o.name); ad.action_slot = s
    ac = ad.action
    if not ac.layers: ac.layers.new('Base').strips.new(type='KEYFRAME')
    cb = ac.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    fc = cb.fcurves.new(caminho, index=max(indice, 0)); n = len(quadros); fc.keyframe_points.add(n)
    fc.keyframe_points.foreach_set('co', np.column_stack([quadros, valores]).ravel()); it = {'CONSTANT': 0, 'LINEAR': 1, 'BEZIER': 2}[interp]
    fc.keyframe_points.foreach_set('interpolation', [it] * n); fc.update(); return fc


def visivel(o, ini, fim):
    """aparece no render de ini a fim (inclusive)"""
    f, v = [0], [1.]
    if ini <= 1: f, v = [0], [0.]
    else: f += [ini]; v += [0.]
    if fim < B.QUADROS: f += [fim + 1]; v += [1.]
    chaves(o, 'hide_render', f, v, interp='CONSTANT'); chaves(o, 'hide_viewport', f, v, interp='CONSTANT')


FR = np.arange(1, B.QUADROS + 1)


def montar(mats):
    """geometria + animacao (sem luz e sem fogo)"""
    sc = bpy.context.scene; sc.name = 'VANGUARDA_MOTOR_2004'; C = {}
    for n in ('01_VANGUARDA', '02_MOTOR', '03_PISTOES', '04_MECANICA', '05_CAMERA', '06_LUZ', '07_FOGO', '90_CONSTRUCAO'): C[n] = colecao(n)
    pos = B.D['disposicao']; obj = {}
    for k in B.LETRAS9:
        x, y = pos[k]; z = np.array(B.PT['z_coroa'][k]); t = B.TROCA[k]
        p = G.letra(k, True, C['03_PISTOES'], mats['pistao'])
        if k == 'G': G.furar(p, C['90_CONSTRUCAO'])
        l = G.letra(k, False, C['01_VANGUARDA'], mats['letra'])
        for o in (p, l): o.location = (x, y, 0); chaves(o, 'location', FR, z, 2); o['letra'] = B.GLIFO[k]; o['placa'] = float(B.LETRAS9.index(k))      # placa = luz das laterais desta letra (texturas/luz_laterais.exr)
        visivel(p, 1, t - 1); visivel(l, t, B.QUADROS if k != 'R' else int(B.R_AZUL[0]) - 1); obj['P_' + k], obj['L_' + k] = p, l
    # ---- MOTO + R azul
    m = B.D['moto']; e = m['escala']
    for k in ('M', 'O1', 'T', 'O2'):
        o = G.letra(k, False, C['02_MOTOR'], mats['azul'], escala=e); x, y, z = m['posicao'][k]; o.location = (x, y, z); o['letra'] = B.GLIFO[k]
        chaves(o, 'location', FR, x + np.array(m['dx']), 0); visivel(o, B.MOTO_ENTRA, B.QUADROS); obj['L_' + k] = o
        o.shape_key_add(name='Base'); sk = o.shape_key_add(name='inclinacao'); c = np.empty(len(o.data.vertices) * 3, np.float32); sk.data.foreach_get('co', c); c[0::3] += c[1::3]; sk.data.foreach_set('co', c); sk.slider_min, sk.slider_max = -1., 1.
        chaves(o.data.shape_keys, 'key_blocks["inclinacao"].value', FR, m['inclinacao'])      # as letras chegam deitadas e balancam ate parar, com a base fixa
    o = G.letra('R2', False, C['02_MOTOR'], mats['r_fusao']); visivel(o, int(B.R_AZUL[0]), B.QUADROS); o.location = (*pos['R'], 0); chaves(o, 'location', FR, np.array(B.PT['z_coroa']['R']), 2); o['letra'] = 'R'; obj['L_R2'] = o
    o['brilho_base'], o['brilho_topo'] = [.060, .086, .172], [.015, .018, .061]; obj['L_O2']['brilho_base'], obj['L_O2']['brilho_topo'] = [.014, .018, .068], [.007, .009, .026]
    # ---- mecanica
    vb = G.virabrequim(C['04_MECANICA'], mats['virabrequim'], mats['munhao']); vb.location = (0, B.EIXO_Y, B.EIXO_Z); chaves(vb, 'rotation_euler', FR, [B.teta(f) for f in FR], 0); visivel(vb, 1, B.FIM_MECANICA); obj['VB'] = vb
    base = None
    for k in B.CILINDROS:
        if base is None: b = base = G.biela('BIELA_' + B.NOME[k], C['04_MECANICA'], mats['biela'], mats['parafuso'])
        else: b = base.copy(); b.data = base.data.copy(); b.name = 'BIELA_' + B.NOME[k]; C['04_MECANICA'].objects.link(b); b.animation_data_clear(); b.data.shape_keys.animation_data_clear()
        q = [B.biela(k, f) for f in FR]; b.location = (pos[k][0], 0, 0)
        chaves(b, 'location', FR, [v[0][0] for v in q], 1); chaves(b, 'location', FR, [v[0][1] for v in q], 2); chaves(b, 'rotation_euler', FR, [v[1] for v in q], 0)
        chaves(b.data.shape_keys, 'key_blocks["comprimento"].value', FR, [(v[2] - 1.315) / .1 for v in q]); visivel(b, 1, min(B.FIM_MECANICA, B.TROCA[k] - 1)); obj['B_' + k] = b
        x0, x1 = {'G': (.0745, .62), 'U': (.215, .475), 'A2': (.10, .53), 'R': (.10, .50)}[k]
        pn = G.pino('PINO_' + B.NOME[k], x0, x1, C['04_MECANICA'], mats['pino']); itens = [pn]
        if k == 'G': itens += [G.trava('TRAVA_G_frente', .0705, C['04_MECANICA'], mats['trava']), G.trava('TRAVA_G_fundo', .6245, C['04_MECANICA'], mats['trava'])]
        for o in itens:
            o.location = (pos[k][0], B.PT['pino_y'], 0); chaves(o, 'location', FR, np.array(B.PT['z_coroa'][k]) - B.PINO, 2); visivel(o, 1, B.TROCA[k] - 1)
        obj['PN_' + k] = pn
    # ---- contornos editaveis (fora do render)
    for i, k in enumerate(B.LETRAS9 + ['M', 'O1', 'T', 'O2', 'R2']):
        c = G.curva_editavel(k, C['90_CONSTRUCAO']); x, y = pos[k] if k in pos else (pos['R'] if k == 'R2' else m['posicao'][k][:2]); c.location = (x, y, -2.6)
        if k in ('M', 'O1', 'T', 'O2'): c.scale = (e, e, e)
        c.hide_render = True
    C['90_CONSTRUCAO'].hide_render = True
    # ---- camera
    cd = bpy.data.cameras.new('CAMERA'); cam = bpy.data.objects.new('CAMERA', cd); C['05_CAMERA'].objects.link(cam); sc.camera = cam
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24.; cd.lens = 24. * B.D['optica']['FY'] / 720.; cd.clip_start = .02; cd.clip_end = 60.
    cam.rotation_mode = 'QUATERNION'; Q = []
    for f in FR:
        q = Matrix(B.matriz_camera(f).tolist()).to_quaternion()
        if Q and q.dot(Q[-1]) < 0: q.negate()
        Q.append(q)
    P = np.array([B.camera(f)[:3] for f in FR])
    for j in range(3): chaves(cam, 'location', FR, P[:, j], j)
    for j in range(4): chaves(cam, 'rotation_quaternion', FR, [q[j] for q in Q], j)
    obj['CAM'] = cam; sc.frame_start, sc.frame_end = 1, B.QUADROS; sc.render.fps = B.FPS; sc.render.fps_base = 1.
    return sc, C, obj
