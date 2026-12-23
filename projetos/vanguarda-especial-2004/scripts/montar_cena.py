"""Monta a cena completa e salva o arquivo .blend editavel.

    blender -b -P scripts/montar_cena.py               (ou: python scripts/montar_cena.py, com o modulo bpy instalado)
    opcoes depois de "--":  --saida caminho.blend
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ve_geometria, ve_camera, ve_materiais, ve_compositor, ve_animacao

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUADROS, FPS = 361, 30


def camadas(cena, M):
    """cinco camadas de render: letras, ESPECIAL em ouro, o ultimo A em ouro e as duas fontes de raios. LETRAS e FONTE_RAIOS usam as mesmas amostras, porque a
    montagem divide o alfa de uma pelo da outra no contorno"""
    vl = cena.view_layers[0]; vl.name = 'LETRAS'; V, E, A = 'LETRAS_VANGUARDA', 'LETRAS_ESPECIAL', 'ULTIMO_A_OURO'
    for nome, fora, mat, am in (('LETRAS', (E, A), None, 0), ('OURO', (V, A), None, 0), ('OURO_A', (V, E), None, 0), ('FONTE_RAIOS', (E, A), M['RAIOS'], 0), ('FONTE_OURO', (V,), M['OURO_FONTE'], 4)):
        vl = cena.view_layers.get(nome) or cena.view_layers.new(nome); vl.material_override = mat; vl.samples = am
        for c in vl.layer_collection.children: c.exclude = c.name in fora or c.name.startswith('CURVAS_FONTE')
    a = cena.view_layers['FONTE_RAIOS'].aovs.add(); a.name = 'LETRA_OPACA'; a.type = 'COLOR'   # a letra solida que aparece atras do vidro


def montar(compositor=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = 'VANGUARDA ESPECIAL 2004'; logo, L = ve_geometria.criar(); ve_camera.criar(); M = ve_materiais.criar(L); camadas(sc, M); ve_animacao.criar(L)
    sc.frame_start, sc.frame_end = 1, QUADROS; r = sc.render; r.fps = FPS; r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 100; r.film_transparent = True; r.use_persistent_data = True; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; r.engine = 'CYCLES'; c = sc.cycles; c.samples = 16; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 48; c.min_transparent_bounces = 48; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.5
    if compositor: ve_compositor.criar(sc); r.use_compositing = True; r.compositor_device = 'CPU'
    return sc, L, M


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; s = a[a.index('--saida') + 1] if '--saida' in a else os.path.join(RAIZ, 'blend', 'vanguarda_especial_2004.blend'); montar(); os.makedirs(os.path.dirname(s), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=s, compress=True); print('salvo:', s, '%.1f MB' % (os.path.getsize(s) / 1e6))
