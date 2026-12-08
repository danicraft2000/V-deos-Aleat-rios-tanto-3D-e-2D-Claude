"""Prévia: a mansão vista do jardim rebaixado (fundos), no fim da tarde, com as luzes acesas.

Uso: python previa_mansao.py [largura] [amostras] [saida.png]
Variáveis opcionais: EXPO (exposição), ELEV (altura do sol em graus), ROT (direção do sol em graus).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

from cena import ambiente, base, galeria, mansao, materiais as M, terreno, vegetacao as V  # noqa: E402

LARG = int(sys.argv[1]) if len(sys.argv) > 1 else 960
AMOSTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 32
SAIDA = sys.argv[3] if len(sys.argv) > 3 else os.path.abspath('previa_mansao.png')
EXPO = float(os.environ.get('EXPO', '-2.0'))
ELEV = float(os.environ.get('ELEV', '4.0'))
ROT = float(os.environ.get('ROT', '295.0'))

t0 = time.time()
base.limpar()
sc = ambiente.configurar_render(LARG, int(LARG * 9 / 16), AMOSTRAS, 0.02, exposicao=EXPO)
ambiente.ceu(ELEV, ROT, forca=1.0)
NEVOA = (0.75, 0.62, 0.55)

col = base.colecao('Cena')
ambiente.chao_regiao(col, cor_nevoa=NEVOA)
ambiente.serras(col, cor_nevoa=NEVOA)
terreno.construir(col)
mansao.construir(col)
galeria.construir(col)

# vegetação
CAM = os.environ.get('CAM', 'baixa')
CAM_IPE = CAM != 'alta'
LUZ = float(os.environ.get('LUZ_PALMEIRA', '900'))
palm = V.palmeira_modelo('palmeira_a', 11.0, 22, 1, luz_noturna=LUZ)
palm2 = V.palmeira_modelo('palmeira_b', 13.0, 20, 2, curva=1.0, luz_noturna=LUZ)
palm3 = V.palmeira_modelo('palmeira_c', 9.5, 22, 3, curva=0.4, luz_noturna=LUZ)
arb = V.arbusto_modelo('arbusto_a', 0.6, 0.8, 1)
topi = V.arbusto_modelo('topiaria', 0.75, 1.5, 4, folhas=2600, tam_folha=0.05,
                        cores=((0.02, 0.08, 0.015), (0.05, 0.14, 0.025)))
flor_bug = M.folha('flor_buganvilia', (0.55, 0.02, 0.22), (0.8, 0.06, 0.38), 0.45, 0.5)
bug = V.arbusto_modelo('buganvilia', 1.0, 2.4, 5, folhas=2200, tam_folha=0.07, flores=(flor_bug, 0.55))
flor_ipe = M.folha('flor_ipe', (0.85, 0.55, 0.02), (0.98, 0.78, 0.06), 0.45, 0.5)
ipe = V.arvore_modelo('ipe_amarelo', 9.0, 4.2, 6, 14000, tam_folha=0.13, flores=(flor_ipe, 0.94), achatamento=0.6,
                      cor_miolo=(0.35, 0.22, 0.01))
mata1 = V.arvore_modelo('mata_a', 12.0, 5.0, 11, 2200, tam_folha=0.35)
mata2 = V.arvore_modelo('mata_b', 9.0, 4.0, 12, 1800, tam_folha=0.35,
                        cores=((0.05, 0.12, 0.03), (0.13, 0.2, 0.05)))
pend = V.pendente_modelo('pendente', 1.4, 2)
mansao.paisagismo_terracos(col, palm3, arb, pend)
sebe = V.sebe_modulo('sebe_buxinho', 4.0, 1.1, 0.8)
terreno.paisagismo_jardim(col, [palm, palm2, palm3], topi, bug, ipe if CAM_IPE else None, sebe=sebe)
ambiente.matas(col, [mata1, mata2], terreno.LOTE)
print('cena montada em %.1f s' % (time.time() - t0))

if CAM == 'baixa':
    cam = base.camera('Camera', col, (0.0, 57.5, -2.9), (0.0, 18.0, 6.5), lente=18)
else:
    cam = base.camera('Camera', col, (47.0, 79.0, 10.5), (-6.0, 15.0, 4.0), lente=24)
sc.camera = cam
OTIM = os.environ.get('OTIM', '')
cy = sc.cycles
if 'b' in OTIM:   # menos rebatidas de luz
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 6, 2, 3
    cy.transmission_bounces, cy.transparent_max_bounces = 6, 8
if 'g' in OTIM:   # GI rápida (aproximação por AO depois de 1 rebatida)
    cy.use_fast_gi = True
    cy.fast_gi_method = 'ADD'
    cy.ao_bounces_render = 1
if 'a' in OTIM:   # amostragem adaptativa mais agressiva
    cy.adaptive_threshold = 0.05
if 'l' in OTIM:   # sem as luzes de área internas (só para medir o custo delas)
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT' and o.name.startswith('luz_teto'):
            bpy.data.objects.remove(o)
if 's' in OTIM:   # sem remoção de ruído (só para medir)
    cy.use_denoising = False
if 'f' in OTIM:   # remoção de ruído mais rápida
    cy.denoising_prefilter = 'FAST'
    cy.denoising_quality = 'BALANCED'
if 'F' in OTIM:
    cy.denoising_prefilter = 'NONE'
    cy.denoising_quality = 'FAST'
if 'd' in OTIM:   # texturas de ruído com menos detalhe
    for m in bpy.data.materials:
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.bl_idname == 'ShaderNodeTexNoise':
                    n.inputs['Detail'].default_value = min(n.inputs['Detail'].default_value, 2.0)
OCULTAR = os.environ.get('OCULTAR', '').split(',')
for o in list(bpy.data.objects):
    nome = o.name
    if 'veg' in OCULTAR and o.instance_type == 'COLLECTION':
        o.hide_render = True
    if 'vidro' in OCULTAR and nome in ('Mansao_vidros',):
        o.hide_render = True
    if 'interior' in OCULTAR and (nome.startswith('Mansao_interior') or nome.startswith('luz_teto') or nome.startswith('abajur')):
        o.hide_render = True
    if 'serra' in OCULTAR and (nome.startswith('Serra') or nome.startswith('mata_')):
        o.hide_render = True
if 'luzes' in OCULTAR:
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            o.hide_render = True
QUADROS = int(os.environ.get('QUADROS', '0'))
if QUADROS:
    # teste de velocidade em animação: câmera andando devagar, dados persistentes entre quadros
    sc.render.use_persistent_data = True
    p0 = cam.location.copy()
    for f in range(1, QUADROS + 1):
        sc.frame_set(f)
        cam.location = p0 + (cam.matrix_world.to_3x3() @ base.Vector((0.15 * f, 0, 0)))
        sc.render.filepath = SAIDA.replace('.png', '_%03d.png' % f)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print('quadro %d em %.1f s' % (f, time.time() - t1))
else:
    sc.render.filepath = SAIDA
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print('render em %.1f s -> %s' % (time.time() - t1, SAIDA))
