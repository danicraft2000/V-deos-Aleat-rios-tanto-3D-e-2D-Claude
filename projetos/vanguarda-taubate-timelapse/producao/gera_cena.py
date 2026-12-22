"""Gera e guarda (build/cenas/) o arquivo .blend de uma época. uso: python gera_cena.py <ano> <fase> <torre 0|1> <saida.blend>"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from cena import estudio as E, cenario as CN

ano, fase, torre, saida = int(sys.argv[1]), sys.argv[2], sys.argv[3] == '1', os.path.abspath(sys.argv[4])
t = time.time()
E.limpa()
E.motor(1920, 1080, 16)
os.makedirs(os.path.dirname(saida), exist_ok=True)
info = CN.monta(ano, fase, torre=torre, tex=os.path.dirname(saida), com_carros=fase == 'pronto')
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=saida, compress=False)
print('CENA', ano, fase, torre, 'objs', len(bpy.data.objects), 'faces', sum(len(m.polygons) for m in bpy.data.meshes), round(time.time() - t, 1), 's', round(os.path.getsize(saida) / 1e6), 'MB')
