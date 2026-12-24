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
    a = cena.view_layers['LETRAS'].aovs.add(); a.name = 'BRANCO'; a.type = 'VALUE'             # onde o branco fica livre do veu laranja


def montar(compositor=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = 'VANGUARDA ESPECIAL 2004'; logo, L = ve_geometria.criar(); ve_camera.criar(); M = ve_materiais.criar(L); camadas(sc, M); ve_animacao.criar(L)
    sc.frame_start, sc.frame_end = 1, QUADROS; r = sc.render; r.fps = FPS; r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 100; r.film_transparent = True; r.use_persistent_data = True; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; r.engine = 'CYCLES'; c = sc.cycles; c.samples = 16; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 48; c.min_transparent_bounces = 48; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.5
    c.sampling_pattern = 'TABULATED_SOBOL'   # no automatico o sorteio muda quando uma camada usa mais amostras que outra, e o contorno das letras sai serrilhado no primeiro quadro com ouro
    r.compositor_device = 'GPU'   # o mesmo do render final; em CPU a imagem muda no maximo 0,3% (a escala de cor dos raios e calculada de outro jeito)
    if compositor: ve_compositor.criar(sc); r.use_compositing = True
    return sc, L, M


AJUDA = """VANGUARDA ESPECIAL 2004 - como usar este arquivo

O arquivo abre na camada EDICAO, que mostra as 17 letras juntas. Ela so serve para editar: nao entra no render.
Render: aba Output, escolha a pasta e use Render > Render Animation. O compositor ja monta tudo. 361 quadros, 3840 x 2160.
Quadro do Blender = quadro do video original + 1.
Se faltar memoria de video na montagem: aba Render, Performance, Compositor, Device: CPU. A imagem e a mesma, so demora mais.

Letras: colecoes LETRAS_VANGUARDA, LETRAS_ESPECIAL e ULTIMO_A_OURO. Os chanfros sao dois modificadores Bevel em cada letra.
Luzes: colecao LUZES. Cada Empty e uma luz; arrastar o Empty muda o brilho. LUZ_FRENTE acende o que se ve pela frente,
    LUZ_VERSO o que se ve por tras, LUZ_OURO as quinas do ouro, LUZ_DENTRO o metal visto atraves do vidro.
Branco de VANGUARDA: grupo de nos BRANCO ACETINADO, nos materiais METAL e METAL_CHANFRO. Em cada letra, Custom Properties, a
    propriedade "branco" vai de 0 (metal claro de 2004) a 1 (branco acetinado).
Ouro de ESPECIAL: grupos OURO CROMADO: face, OURO CROMADO: quina e PALETA DO OURO (as cores e a exposicao).
Camera: objeto CAMERA, com a curva medida no video de 2004 (Graph Editor).
Raios, fundo e clarao: aba Compositing, em molduras numeradas de 1 a 5.
Desenho das letras: colecao CURVAS_FONTE (desligada; ligue no Outliner).
Cor: a cena usa a transformacao Raw, na escala de video. Trocar para AgX ou Standard muda todas as cores.
"""
CORES = dict(METAL=(.8, .8, .8), METAL_CHANFRO=(.55, .55, .57), LATERAL=(.95, .33, .06), LATERAL_OURO=(.45, .25, .06))   # so para a tela de edicao


def para_editar(cena, quadro=331):
    """deixa o .blend pronto para abrir e mexer: camada EDICAO com tudo a vista (fora do render), camera na tela e um texto de ajuda"""
    vl = cena.view_layers.new('EDICAO (nao renderiza)'); vl.use = False
    for c in vl.layer_collection.children: c.exclude = c.name.startswith('CURVAS_FONTE')
    for nome, cor in CORES.items(): bpy.data.materials[nome].diffuse_color = cor + (1,)
    bpy.data.texts.new('LEIA-ME').write(AJUDA); cena.frame_set(quadro)
    for w in bpy.context.window_manager.windows: w.scene = cena; w.view_layer = vl
    for tela in bpy.data.screens:
        for area in tela.areas:
            for e in area.spaces:
                if e.type == 'VIEW_3D': e.region_3d.view_perspective = 'CAMERA'; e.shading.type = 'SOLID'; e.shading.color_type = 'MATERIAL'; e.overlay.show_relationship_lines = False
                if e.type == 'TEXT_EDITOR': e.text = bpy.data.texts['LEIA-ME']
    return vl


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; s = a[a.index('--saida') + 1] if '--saida' in a else os.path.join(RAIZ, 'blend', 'vanguarda_especial_2004.blend'); sc, _, _ = montar(); para_editar(sc); os.makedirs(os.path.dirname(s), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=s, compress=True); print('salvo:', s, '%.1f MB' % (os.path.getsize(s) / 1e6))
