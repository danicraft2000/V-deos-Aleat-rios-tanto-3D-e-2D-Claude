"""Renderiza a Vanguarda Motor 2004 no Cycles (retomavel: pula os quadros que ja existem).

Uso:   python renderizar.py --saida quadros/4k --tamanho 3840x2160 --quadros 1-313 [--amostras 8] [--nucleos 4] [--parte 0/2] [--gpu]
       python renderizar.py --salvar --fogo-leve           grava blend/vanguarda_motor_2004.blend com o fogo de cache_leve/
Tambem funciona com o programa:   blender -b -P renderizar.py -- --saida ...
Antes do render mestre:  python simular_fogo.py logo | rajada1 | rajada2 | rajada3   (sem isso, usa a versao leve de cache_leve/)
"""
import argparse, os, sys, time, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import vmt_base as B


def construir(fogo_leve=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import vmt_cena as S, vmt_materiais as M, vmt_luz as L, vmt_fogo as F
    if fogo_leve: F.CACHE = F.LEVE
    print('fogo:', os.path.relpath(F.CACHE, B.RAIZ), flush=True)
    sc, C, o = S.montar(M.criar()); L.ambiente(sc); F.montar(sc, C, o); F.frente(sc, o); F.camadas(sc, C); F.compositor(sc); L.lente(sc, o['CAM']); configurar(sc); return sc, C, o


def configurar(sc, tamanho=(3840, 2160), n_amostras=8, nucleos=0):
    r, c = sc.render, sc.cycles; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = tamanho; r.resolution_percentage = 100; r.pixel_aspect_x = r.pixel_aspect_y = 1.
    c.device = 'CPU'; c.samples = n_amostras; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.adaptive_min_samples = 5; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB'; c.denoising_prefilter = 'NONE'
    c.max_bounces = 8; c.glossy_bounces = 6; c.diffuse_bounces = 2; c.volume_bounces = 0; c.sample_clamp_indirect = 6.; c.caustics_reflective = True; c.volume_biased = True; c.volume_step_rate = 1.5; c.volume_max_steps = 160
    r.use_motion_blur = True; r.motion_blur_shutter = .25; r.motion_blur_position = 'CENTER'; r.film_transparent = False; r.dither_intensity = 1.; r.use_persistent_data = True; r.compositor_device = 'CPU'; r.compositor_denoise_device = 'CPU'; r.compositor_precision = 'FULL'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.display_settings.display_device = 'sRGB'; i = r.image_settings; i.file_format = 'PNG'; i.color_mode = 'RGB'; i.color_depth = '8'; i.compression = 15
    r.threads_mode = 'FIXED' if nucleos else 'AUTO'
    if nucleos: r.threads = nucleos


def placa(sc):
    """usa a placa de video (OptiX ou CUDA na NVIDIA, HIP na AMD, Metal no Mac); sem placa, continua no processador"""
    pf = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try: pf.compute_device_type = t
        except TypeError: continue
        pf.get_devices_for_type(t); ds = [d for d in pf.devices if d.type == t]
        if ds:
            for d in pf.devices: d.use = d.type == t
            sc.cycles.device = 'GPU'; print('placa de video:', ', '.join(d.name for d in ds)); return True
    print('nenhuma placa de video encontrada; usando o processador'); return False


def lista(t):
    q = []
    for p in t.split(','):
        if '-' in p: a, b = p.split('-'); q += range(int(a), int(b) + 1)
        else: q.append(int(p))
    return q


def amostras(f, base):
    """50% a mais nos trechos com desfoque de movimento: pistoes em marcha (ate 116) e entrada de MOTO (178 a 214)"""
    return int(round(base * (1.5 if f <= 116 or 178 <= f <= 214 else 1.)))


def apagar_fogo(sc):
    """so o metal, sem fogo nem luz do fogo (usado por ferramentas/medir_fogo.py)"""
    g = bpy.data.node_groups['LUZ_DO_FOGO']; g.animation_data_clear(); sc.view_layers['METAL'].layer_collection.children['08_LUZ_DO_FOGO'].exclude = True
    for n in g.nodes:
        if n.name.startswith('FORCA_'): n.outputs[0].default_value = 0.


F_MARCA = 178      # o fogo da marca comeca aqui


def preto(f): return f < B.PRETO_INICIO or f >= B.PRETO_FIM


def gravar_preto(destino, tamanho):
    im = bpy.data.images.new('preto', *tamanho); im.filepath_raw = destino; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--saida'); a.add_argument('--tamanho', default='1280x720'); a.add_argument('--quadros', default='1-313'); a.add_argument('--amostras', type=int, default=8); a.add_argument('--nucleos', type=int, default=0); a.add_argument('--parte', default='0/1'); a.add_argument('--salvar', action='store_true'); a.add_argument('--cores-2004', action='store_true', help='sem a curva de cinema: cores como no video, para comparar'); a.add_argument('--sem-lente', action='store_true'); a.add_argument('--gpu', action='store_true'); a.add_argument('--sem-fogo', action='store_true'); a.add_argument('--fogo-leve', action='store_true')
    p = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None); sc, C, o = construir(p.fogo_leve)
    if p.salvar:
        d = os.path.join(B.RAIZ, 'blend', 'vanguarda_motor_2004.blend'); os.makedirs(os.path.dirname(d), exist_ok=True); sc.render.filepath = '//../quadros/4k/q####.png'; sc.frame_set(260); bpy.ops.wm.save_as_mainfile(filepath=d, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(); print('gravado', d, os.path.getsize(d))
    if p.saida:
        T = tuple(int(x) for x in p.tamanho.split('x')); configurar(sc, T, p.amostras, p.nucleos); p.gpu and placa(sc); os.makedirs(p.saida, exist_ok=True); i, n = [int(x) for x in p.parte.split('/')]; q = [f for k, f in enumerate(lista(p.quadros)) if k % n == i]; t0 = time.time(); feitos = 0
        if p.cores_2004: sc.compositing_node_group.nodes['ACABAMENTO'].inputs[0].default_value = 0.
        if p.sem_lente: sc.camera.data.dof.use_dof = False; sc.render.use_motion_blur = False
        if p.sem_fogo: apagar_fogo(sc)
        for f in q:
            d = os.path.abspath(os.path.join(p.saida, 'q%04d.png' % f)); tmp = d[:-4] + '_parcial.png'
            if os.path.exists(d): continue
            if preto(f): gravar_preto(tmp, T)
            else: sc.view_layers['FOGO'].use = not p.sem_fogo and (93 <= f <= 108 or 123 <= f <= 148 or 163 <= f < B.PRETO_FIM); sc.view_layers['DETALHE'].use = not p.sem_fogo and F_MARCA <= f < B.PRETO_FIM; sc.cycles.samples = amostras(f, p.amostras); sc.cycles.seed = min(f, 246); sc.frame_set(f); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
            os.replace(tmp, d); feitos += 1; print('QUADRO %d  %.1f s/quadro' % (f, (time.time() - t0) / feitos), flush=True)
