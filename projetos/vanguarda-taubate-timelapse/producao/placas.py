"""Renderiza as placas de uma câmera em uma época.

uso: python placas.py <cena.blend> <camera> <pasta_saida> <etapas> [k=v ...]
etapas (separadas por vírgula, nesta ordem):
  dados   posição no mundo e índice do objeto, em 2x
  direto  luz direta do sol, uma imagem por posição: sombras exatas em cada quadro
  rebote  luz rebatida do sol (suave), em poucas posições
  base    céu em 3 lobos + luzes noturnas em grupos separados + albedo/normal
"""
import json
import math
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import OpenEXR
import bpy
from mathutils import Vector
from cena import estudio as E, torre as T, postes as P
from cena.cameras import CAMS
from cena.nos import No
from cena.terreno import cota

cena, cam, saida, etapas = sys.argv[1:5]
op = dict(a.split('=', 1) for a in sys.argv[5:])
esc = float(op.get('esc', 1))
os.makedirs(saida, exist_ok=True)
saida = os.path.abspath(saida)
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(cena))
s = bpy.context.scene
nome_cena = os.path.basename(cena)[:-6]
ano = int(''.join(ch for ch in nome_cena if ch.isdigit())[:4])
pos, alvo, lente, (W, H) = CAMS[cam]
W, H = int(W * esc), int(H * esc)
E.camera('cam', pos, alvo, lente)
json.dump(dict(pos=pos, alvo=alvo, lente=lente, res=(W, H), cam=cam, cena=nome_cena), open(os.path.join(saida, 'camera.json'), 'w'))
vl = s.view_layers[0]
if op.get('oculta'):
    for o in bpy.data.objects:
        if o.name.startswith(tuple(op['oculta'].split(';'))):
            o.hide_render = True


def prepara(spp, bounces=3):
    E.motor(W, H, spp, denoise=False, bounces=bounces)
    s.render.film_transparent = True
    s.render.use_persistent_data = True
    s.cycles.seed = int(op.get('seed', 7))
    s.cycles.filter_width = 1.5                          # bordas suavizadas (só a etapa 'dados' usa amostra no centro do pixel)
    s.render.resolution_percentage = 100
    for p in ('position', 'object_index', 'emit', 'diffuse_indirect', 'glossy_indirect', 'transmission_indirect', 'diffuse_color', 'glossy_color', 'transmission_color'):
        setattr(vl, 'use_pass_' + p, False)
    vl.cycles.denoising_store_passes = False


def diz(*a):
    print('PLACA', nome_cena, cam, *a, f'| {time.time() - t0:.0f}s', flush=True)


def grava(nome, bits='16', codec='ZIP'):
    im = s.render.image_settings
    im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format, im.color_depth, im.exr_codec = 'OPEN_EXR_MULTILAYER', bits, codec
    s.render.filepath = os.path.join(saida, nome + '.exr')
    bpy.ops.render.render(write_still=True)
    return s.render.filepath


def canais(f):
    d = {}
    for p in OpenEXR.File(f).parts:
        for k, v in p.channels.items():
            d[k.replace('ViewLayer.', '')] = v.pixels
    return d


def mundo_preto():
    w = bpy.data.worlds.new('preto')
    w.use_nodes = True
    w.node_tree.nodes.clear()
    s.world = w


def lista(txt):
    return [tuple(map(float, q.split(','))) for q in txt.split(';')]


def grupo(n):
    if n not in [g.name for g in vl.lightgroups]:
        vl.lightgroups.add(name=n)
    return n


def lampada(tipo, nome, p, energia, cor, grp, alvo=None, **k):
    l = bpy.data.lights.new(nome, tipo)
    l.energy, l.color = energia, cor
    for a, b in k.items():
        setattr(l, a, b)
    o = bpy.data.objects.new(nome, l)
    s.collection.objects.link(o)
    o.location = p
    if alvo is not None:
        o.rotation_euler = (Vector(alvo) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    o.lightgroup = grupo(grp)
    return o


def luzes_noturnas():
    """postes (vapor de mercúrio, sódio ou LED conforme a época), sede, refletores da torre e balizas."""
    cor, e = {1988: ((.72, 1.0, .82), 260), 1998: ((1.0, .50, .13), 420), 2003: ((1.0, .50, .13), 460), 2011: ((1.0, .52, .15), 460), 2026: ((1.0, .90, .74), 520)}.get(ano, ((1, .5, .1), 0))
    if e:
        for x, y in P.A:
            la = -math.pi / 2 + (.25 if x < 0 else -.2)
            d = (math.cos(la), math.sin(la))
            z = float(cota(x, y)) + 9.8 * (.86 if ano <= 1988 else 1) * .70 + 1.33
            q = (x + d[0] * 2.62, y + d[1] * 2.62, z - .06)
            lampada('SPOT', 'poste', q, e * 4, cor, 'poste', (q[0], q[1] + .4, 0), spot_size=math.radians(155), spot_blend=.8, shadow_soft_size=.14)
        for x, y in P.B[1:]:
            z = float(cota(x, y)) + 9.8 * (.86 if ano <= 1988 else 1) * .70 + 1.33
            q = (x + 2.62, y, z - .06)
            lampada('SPOT', 'poste', q, e * 4, cor, 'poste', (q[0] - .3, q[1], z - 8), spot_size=math.radians(155), spot_blend=.8, shadow_soft_size=.14)
    quente = (1.0, .74, .42)
    if ano in (2003, 2011) and 'bloco' not in cena:
        for x in np.linspace(-2.6, 2.6, 6):                    # luz rasante nas letras
            lampada('AREA', 'letra', (x, -4.25, 3.02), 26, (1, .93, .80), 'sede', (x, -3.55, 3.75), shape='RECTANGLE', size=.8, size_y=.06)
        for q, a in (((-8.2, -12.2, .25), (-9.0, -9.0, 1.7)), ((-12.8, -11.8, .3), (-12.6, -9.9, 1.6)), ((-15.6, -10.8, .3), (-15.4, -8.7, 1.6))):
            lampada('SPOT', 'balizador', q, 55, (1, .92, .80), 'sede', a, spot_size=math.radians(70), spot_blend=.9, shadow_soft_size=.05)
        for x, y in ((-7.0, -7.9), (-4.6, -6.9), (-2.0, -6.3), (.8, -5.9)):
            lampada('SPOT', 'balizador', (x, y, .22), 26, quente, 'sede', (x - .1, y + 1.2, 2.2), spot_size=math.radians(80), spot_blend=.9, shadow_soft_size=.05)
        a = 3.62
        for x, y in ((.55, -a - .10), (-a - .1, 1.6), (a + .1, .8), (.4, a + .2)):
            lampada('SPOT', 'refletor', (x, y, 5.6), 5200, (1, .86, .66), 'torre', (x * .15, y * .15, 42), spot_size=math.radians(46), spot_blend=.7, shadow_soft_size=.12)
    if ano == 1998:
        for x in (-15.0, -11.2, -7.4):
            lampada('SPOT', 'placa', (x, -6.0, 5.6), 110, (1, .80, .52), 'sede', (x, -4.1, 3.9), spot_size=math.radians(95), spot_blend=.9, shadow_soft_size=.08)
        lampada('AREA', 'marquise', (-9, -3.8, 2.4), 60, (.86, 1, .92), 'sede', (-9, -3.8, 0), shape='RECTANGLE', size=7, size_y=.2)
        a = 3.6
        for x, y in ((.55, -a), (-a, 1.6), (a, .8)):
            lampada('SPOT', 'refletor', (x, y, 5.4), 3000, (1, .84, .62), 'torre', (x * .15, y * .15, 40), spot_size=math.radians(46), spot_blend=.7, shadow_soft_size=.12)
    if ano == 1988:
        lampada('POINT', 'casinha', (-9.2, 1.4, 2.7), 70, (1, .80, .50), 'sede', shadow_soft_size=.08)
        lampada('SPOT', 'refletor', (2.6, -3.0, 5.3), 2600, (1, .86, .66), 'torre', (.4, -.4, 40), spot_size=math.radians(50), spot_blend=.7, shadow_soft_size=.12)
    if ano >= 1988:
        for i, (x, y, z) in enumerate(T.balizas()[1]):
            lampada('POINT', 'baliza', (x, y, z + .19), 420 if i == 0 else 160, (1, .03, .015), 'baliza' if i == 0 else 'baliza2', shadow_soft_size=.09)
    janelas_acesas()


def janelas_acesas():
    g = No('janela_acesa')
    n = g.ruido(g.pos(), 1.1, 3)
    c = g.mix(g.faixa(n, .35, .65), (1.0, .55, .20), (1.0, .78, .46))
    ac = g.saida(g.soma(g.principled((.02, .02, .02), .1), g.emissao(c, 2.6)))
    rng = np.random.default_rng(9)
    grupo('casas')
    for o in s.objects:
        if o.name.startswith('casa_') and o.type == 'MESH':
            me = o.data
            k = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get('material_index', k)
            v = np.where(k == 4)[0]
            if len(v) % 6 or not len(v):
                continue
            me.materials.append(ac)
            k[v[np.repeat(rng.random(len(v) // 6) < .40, 6)]] = len(me.materials) - 1
            me.polygons.foreach_set('material_index', k)
            o.lightgroup = 'casas'


def feita(etapa):
    """etapa pronta de uma tentativa interrompida: mesma cena e mesmos sóis (não precisa refazer)."""
    arqs = {'dados': ('pos.npy', 'idx.npy'), 'direto': ('direto.npy', 'direto.json'), 'rebote': ('rebote_bruto.npy', 'rebote.json')}.get(etapa)
    fs = [os.path.join(saida, a) for a in arqs or ()]
    if not fs or not all(map(os.path.exists, fs)) or min(map(os.path.getmtime, fs)) < os.path.getmtime(cena):
        return False
    return etapa == 'dados' or [tuple(q) for q in json.load(open(fs[1]))] == lista(op['sois' if etapa == 'direto' else 'rebotes'])


for etapa in etapas.split(','):
    if feita(etapa):
        diz(etapa, 'já estava pronta')
    elif etapa == 'dados':
        prepara(1, 0)
        s.render.resolution_percentage = 200
        s.cycles.filter_width = .01
        s.cycles.transparent_max_bounces = 16
        vl.use_pass_position = vl.use_pass_object_index = True
        mundo_preto()
        c = canais(grava('_dados', '32', 'NONE'))
        np.save(os.path.join(saida, 'pos.npy'), np.stack([c['Position.' + q] for q in 'XYZ'], -1).astype(np.float32))
        np.save(os.path.join(saida, 'idx.npy'), np.round(c['Object Index.X']).astype(np.int32))
        os.remove(os.path.join(saida, '_dados.exr'))
        diz('dados')
    elif etapa == 'direto':
        prepara(int(op.get('spp_direto', 1)), 0)
        mundo_preto()
        L = lista(op['sois'])
        o = E.sol(*L[0], 1.0, (1, 1, 1), .6, 'sol')
        im = s.render.image_settings
        im.media_type = 'IMAGE'
        im.file_format, im.color_depth, im.color_mode, im.exr_codec = 'OPEN_EXR', '16', 'RGBA', 'NONE'
        arq = np.lib.format.open_memmap(os.path.join(saida, 'direto.npy'), 'w+', np.float16, (len(L), H, W, 3))
        s.render.filepath = os.path.join(saida, '_d.exr')
        for i, (az, el) in enumerate(L):
            o.rotation_euler = E.dir_sol(az, el).to_track_quat('Z', 'Y').to_euler()
            bpy.ops.render.render(write_still=True)
            c = OpenEXR.File(s.render.filepath).parts[0].channels
            arq[i] = (c['RGBA'].pixels[..., :3] if 'RGBA' in c else np.stack([c[k].pixels for k in 'RGB'], -1)).astype(np.float16)
            if i in (0, 1):
                diz('direto', i)
        arq.flush()
        os.remove(s.render.filepath)
        bpy.data.objects.remove(o)
        json.dump(L, open(os.path.join(saida, 'direto.json'), 'w'))
        diz('direto', len(L))
    elif etapa == 'rebote':
        prepara(int(op.get('spp_rebote', 4)), 2)
        mundo_preto()
        L = lista(op['rebotes'])
        o = E.sol(*L[0], 1.0, (1, 1, 1), .6, 'sol')
        s.render.resolution_percentage = 50              # luz rebatida é suave: meia resolução, depois guiada pelo albedo
        pares = (('Diffuse', 'diffuse'), ('Glossy', 'glossy'), ('Transmission', 'transmission'))
        for _, p in pares:
            setattr(vl, f'use_pass_{p}_indirect', True)
            setattr(vl, f'use_pass_{p}_color', True)
        arq = []
        for i, (az, el) in enumerate(L):
            o.rotation_euler = E.dir_sol(az, el).to_track_quat('Z', 'Y').to_euler()
            f = grava('_r', '16', 'NONE')
            c = canais(f)
            arq.append(sum(c[f'{a} Indirect'].astype(np.float32) * c[f'{a} Color'].astype(np.float32) for a, _ in pares).astype(np.float16))
            if i == 0:
                diz('rebote', i)
        np.save(os.path.join(saida, 'rebote_bruto.npy'), np.stack(arq))
        os.remove(f)
        bpy.data.objects.remove(o)
        json.dump(L, open(os.path.join(saida, 'rebote.json'), 'w'))
        diz('rebote', len(L))
    elif etapa == 'base':
        prepara(int(op.get('spp', 14)), int(op.get('bounces', 3)))
        E.mundo_domo((1, 1, 1), (1, 1, 1), 1.0, (.16, .15, .13))
        s.world.lightgroup = grupo('ceu')
        for n, az in (('leste', 78), ('oeste', 282)):
            o = E.sol(az, 14, 1.0, (1, 1, 1), 110, n)
            o.lightgroup = grupo(n)
        if op.get('noite', '1') == '1':
            luzes_noturnas()
        vl.cycles.denoising_store_passes = True
        vl.use_pass_emit = True
        grava('base')
        diz('base')
print('TOTAL', nome_cena, cam, etapas, f'{time.time() - t0:.0f}s', flush=True)
