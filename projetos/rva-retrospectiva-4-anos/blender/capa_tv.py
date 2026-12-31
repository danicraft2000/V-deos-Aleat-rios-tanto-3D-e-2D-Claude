"""Quadro fotorrealista da miniatura B: a TV no quarto escuro com o logo dos 4 anos aceso (Blender/Cycles).

  python blender/capa_tv.py <imagem da tela> <saida.png> [porcentagem] [amostras]
"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from abertura import cena
import bpy
from mathutils import Vector

tela, saida = (str(pathlib.Path(x).resolve()) for x in sys.argv[1:3])
pct, am = int(sys.argv[3]) if len(sys.argv) > 3 else 100, int(sys.argv[4]) if len(sys.argv) > 4 else 64
sc = cena(); c = sc.camera
c.animation_data_clear(); c.data.animation_data_clear()
p, a = Vector((.75, -5.35, 1.62)), Vector((.98, 0, 1.24))              # TV no terço esquerdo; a direita fica livre para o título
c.location = p; c.rotation_euler = (a - p).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 40
c.data.dof.focus_distance = 5.0; c.data.dof.aperture_fstop = 2.0
nt = bpy.data.materials['tela_video'].node_tree
tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); tx.image = bpy.data.images.load(tela); tx.image.source = 'FILE'
next(n for n in nt.nodes if n.type == 'MAP_RANGE').inputs['To Min'].default_value = 16
for n, e in (('luar', 4200), ('contra', 90), ('quente', 0)):
    bpy.data.objects[n].data.energy = e
for pos, cor, e in (((-.9, 1.25, 1.9), (1, .12, .55), 55), ((1.0, 1.25, 1.9), (.35, .2, 1), 70)):      # luz colorida atrás da TV
    l = bpy.data.lights.new('fundo', 'POINT'); l.energy, l.color, l.shadow_soft_size = e, cor, .3
    o = bpy.data.objects.new('fundo', l); o.location = pos; sc.collection.objects.link(o)
l = bpy.data.lights.new('parede_azul', 'SPOT'); l.energy, l.color, l.shadow_soft_size, l.spot_size, l.spot_blend = 420, (.05, .55, 1), .25, 1.5, 1      # acima do quadro: a câmera só vê o clarão
o = bpy.data.objects.new('parede_azul', l); o.location = (2.5, .1, 3.9); sc.collection.objects.link(o)
o.rotation_euler = (Vector((2.4, 1.6, 1.7)) - o.location).to_track_quat('-Z', 'Y').to_euler()
r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, pct; sc.cycles.samples = am; r.filepath = saida
bpy.ops.render.render(write_still=True)
