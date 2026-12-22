"""Monta a cena completa da vinheta Vanguarda Mix 2004 em 16:9 nativo e salva o .blend.

Uso (Blender 4.5 LTS ou 5.x):
    blender -b --factory-startup -P scripts/vm_cena.py -- [saida.blend]
ou com o modulo bpy:  python scripts/vm_cena.py [saida.blend]
"""
import bpy, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vm_geometria import criar_letras, PRATA
from vm_animacao import animar, FIM
from vm_materiais import aplicar, RAIZ
import vm_luz

CHANFRO = .0095          # largura do chanfro (1.0 = corpo da fonte)
FPS = 30


def configurar(larg=1280, alt=720, amostras=48):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = larg, alt, 100; r.pixel_aspect_x = r.pixel_aspect_y = 1; r.fps = FPS; r.fps_base = 1; sc.frame_start, sc.frame_end = 1, FIM; r.use_motion_blur = False      # o original nao tem desfoque de movimento
    c = sc.cycles; c.samples = amostras; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.adaptive_min_samples = min(12, amostras); c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB'; c.denoising_prefilter = 'NONE'; c.use_auto_tile = False; c.use_light_tree = False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 4, 0, 2, 2, 8; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 0; c.caustics_reflective = c.caustics_refractive = False; c.seed = 2004; c.use_animated_seed = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.display_settings.display_device = 'sRGB'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '8'; r.use_sequencer = False; r.use_persistent_data = True; r.film_transparent = False; r.dither_intensity = 1.
    if hasattr(r, 'compositor_device'): r.compositor_device = 'CPU'          # no Blender 5.x o padrao e GPU, que falha em maquina sem placa de video
    return sc


def audio(sc):
    a = os.path.join(RAIZ, 'audio', 'trilha_original_sincronia.m4a')
    if not os.path.exists(a): return
    ed = sc.sequence_editor_create(); col = ed.strips if hasattr(ed, 'strips') else ed.sequences; col.new_sound('TRILHA ORIGINAL (temporaria)', a, 1, 1); sc.sync_mode = 'AUDIO_SYNC'


def montar(**k):
    bpy.ops.wm.read_factory_settings(use_empty=True); D = lambda n: os.path.join(RAIZ, 'dados', n); prof = json.load(open(D('calibracao.json')))['profundidade']; sc = configurar(**k)
    O = criar_letras(D('contornos.json'), prof, CHANFRO); logo, cam, ctrl = animar(O, D('animacao.json')); aplicar(O, PRATA, logo); vm_luz.mundo(logo); vm_luz.flash(logo, cam, D('flash.json')); vm_luz.compositor(); audio(sc); sc.frame_set(182); return sc, O, cam


if __name__ == '__main__':
    arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [a for a in sys.argv[1:] if a.endswith('.blend')]
    sai = os.path.abspath(arg[0]) if arg else os.path.join(RAIZ, 'blend', 'vanguarda_mix_2004.blend'); montar(); os.makedirs(os.path.dirname(sai), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=sai, relative_remap=True, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True); print('salvo', sai, os.path.getsize(sai))
