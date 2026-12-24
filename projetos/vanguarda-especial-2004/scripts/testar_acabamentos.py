"""Prova dos dois acabamentos: poe o branco acetinado e o ouro cromado em esferas iguais as das fotos de referencia e compara.

    python scripts/testar_acabamentos.py [pasta]        (padrao: comparacoes/, que nao vai para o repositorio)

Usa os mesmos mapas e a mesma paleta das letras (ve_materiais), sem ampliacao, sem exposicao extra e sem as luzes de 2004: assim a esfera
tem de sair igual a foto. Se as fotos estiverem em referencia/, grava tambem esferas.png com foto e render lado a lado."""
import bpy, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ve_materiais as vm
from ve_nos import Nos, material
from extrair_acabamentos import le

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; sai = a[0] if a else os.path.join(vm.RAIZ, 'comparacoes'); os.makedirs(sai, exist_ok=True); C = vm._dados('acabamentos'); fotos = {}
    for nome in ('branco', 'ouro'):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; sc.view_settings.view_transform = 'Raw'; r.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.max_bounces = 0; r.resolution_x = r.resolution_y = 900; r.film_transparent = True; r.image_settings.color_mode = 'RGBA'
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=1.); ob = bpy.context.object; bpy.ops.object.shade_smooth(); cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 900 / 400.5; cam.location = (0, -5, 0); cam.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
        m = material('ESFERA ' + nome); N = Nos(m.node_tree); vm.paleta_do_ouro(C['ouro']); luz = vm._le_esfera(N, C[nome]['mapa'], N.vet('SCALE', vm._na_esfera(N, N.no('ShaderNodeNewGeometry').outputs['Normal']), 1.), borda=None); cor = vm._paleta(N, luz) if nome == 'ouro' else N.junta(luz, luz, luz)
        o = N.no('ShaderNodeOutputMaterial'); m.node_tree.links.new(N.no('ShaderNodeEmission', entradas={0: cor}).outputs[0], o.inputs[0]); ob.data.materials.append(m); r.filepath = os.path.join(sai, 'esfera_%s_render.png' % nome); bpy.ops.render.render(write_still=True); fotos[nome] = [le(r.filepath)]
        f = os.path.join(vm.RAIZ, 'referencia', 'esfera_%s.png' % nome)
        if os.path.exists(f): fotos[nome].insert(0, le(f)); y, x = np.mgrid[:900, :900]; d = np.abs(fotos[nome][0] - fotos[nome][1])[..., :3][np.hypot(x - 449.5, y - 448.5) < .92 * 400]; print('%s: diferenca media para a foto %.1f de 255' % (nome, d.mean() * 255))
    L = [np.hstack([i[..., :3] * i[..., 3:] + .13 * (1 - i[..., 3:]) for i in fotos[n]]) for n in fotos]; q = np.vstack(L); im = bpy.data.images.new('esferas', q.shape[1], q.shape[0], is_data=True); im.pixels[:] = np.dstack([q, np.ones(q.shape[:2])])[::-1].astype(np.float32).ravel(); im.filepath_raw = os.path.join(sai, 'esferas.png'); im.file_format = 'PNG'; im.save()
