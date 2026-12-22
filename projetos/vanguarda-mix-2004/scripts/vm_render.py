"""Renderiza quadros do .blend em PNG (retoma de onde parou: quadros prontos sao pulados).

    blender -b blend/vanguarda_mix_2004.blend -P scripts/vm_render.py -- --saida pasta --inicio 1 --fim 182 --largura 3840 --amostras 24
    versao historica (para comparar com o original): acrescente  --cromado 0 --metal-mix 0
"""
import bpy, os, sys, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = argparse.ArgumentParser(); a.add_argument('--blend'); a.add_argument('--saida', required=True); a.add_argument('--inicio', type=int, default=1); a.add_argument('--fim', type=int, default=182); a.add_argument('--passo', type=int, default=1); a.add_argument('--quadros'); a.add_argument('--largura', type=int, default=1280); a.add_argument('--amostras', type=int, default=32); a.add_argument('--limiar', type=float, default=.02); a.add_argument('--threads', type=int, default=0); a.add_argument('--cromado', type=float, help='0 = reflexo historico de 2004, 1 = cromado'); a.add_argument('--metal-mix', type=float, help='0 = cor de 2004, 1 = metal puro')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
if a.blend: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = a.largura, a.largura * 9 // 16, 100; sc.cycles.samples = a.amostras; sc.cycles.adaptive_threshold = a.limiar; sc.cycles.use_adaptive_sampling = a.limiar > 0; sc.cycles.adaptive_min_samples = min(sc.cycles.adaptive_min_samples, a.amostras); os.makedirs(a.saida, exist_ok=True)
if a.threads: r.threads_mode = 'FIXED'; r.threads = a.threads
for p, v in (('cromado', a.cromado), ('metal_mix', a.metal_mix)):
    if v is not None: bpy.data.objects['LOGO'][p] = v; bpy.data.objects['LOGO'].update_tag()
L = [int(x) for x in a.quadros.split(',')] if a.quadros else range(a.inicio, a.fim + 1, a.passo)
for n, f in enumerate(L):
    fn = os.path.join(a.saida, 'q%04d.png' % f)
    if os.path.exists(fn) and os.path.getsize(fn) > 1000: continue
    t = time.time(); sc.frame_set(f); r.filepath = fn[:-4] + '_tmp.png'; bpy.ops.render.render(write_still=True); os.replace(fn[:-4] + '_tmp.png', fn); print('QUADRO %d OK %.1fs' % (f, time.time() - t), flush=True)
