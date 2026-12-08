"""Galeria dos Carros (1º subsolo): vitrine de vidro aberta para o jardim rebaixado."""
import math

from . import base, carros, materiais as M
from .mansao import PE, TERRACO, VITRINE_Y

# nome no letreiro, tipo de carroceria, cor principal, cor secundária, opções
COLECAO = [
    ('Rolls-Royce La Rose Noire Droptail', 'rolls_conversivel', (0.16, 0.004, 0.012), (0.012, 0.01, 0.012),
     dict(aro_cor='cromo')),
    ('Rolls-Royce Boat Tail', 'rolls_conversivel', (0.52, 0.40, 0.27), None,
     dict(aro_cor='cromo', madeira_traseira=True, escala=1.03)),
    ('Bugatti La Voiture Noire', 'hiper', (0.008, 0.008, 0.01), None, dict(aro_cor='escuro', metal=0.3)),
    ('Pagani Zonda HP Barchetta', 'hiper_barchetta', (0.10, 0.025, 0.17), (0.02, 0.02, 0.025),
     dict(aro_cor='prata')),
    ('SP Automotive Chaos', 'hiper', (0.16, 0.17, 0.18), None,
     dict(aro_cor='escuro', asa=True, cor_pinca=(0.9, 0.7, 0.02))),
    ('Ferrari 458 Italia', 'esportivo', (0.42, 0.012, 0.006), None,
     dict(aro_cor='prata', cor_pinca=(0.9, 0.72, 0.03))),
    ('Rolls-Royce Sweptail', 'rolls_cupe', (0.05, 0.075, 0.13), (0.55, 0.56, 0.58), dict(aro_cor='cromo')),
    ('Bugatti Centodieci', 'hiper', (0.82, 0.82, 0.8), (0.015, 0.015, 0.02), dict(aro_cor='escuro', metal=0.2)),
]


def construir(col):
    x0, x1, y0, y1 = TERRACO
    zb = -PE
    piso = M.simples('epoxi_grafite', (0.02, 0.02, 0.022), 0.08, 0.0, verniz=0.6, verniz_aspereza=0.03)
    parede = M.madeira('painel_galeria', (0.05, 0.025, 0.012), (0.13, 0.065, 0.03), 0.45, 'Z')
    led = M.emissao('led_galeria', (1.0, 0.92, 0.82), 40.0)
    est = base.Malha('Galeria_interior')
    est.caixa((x0, y0 - 2.0, zb), (x1, y1 - 0.5, zb + 0.02), piso)
    # parede do fundo com painel de madeira e letreiro iluminado
    est.caixa((x0, y0 - 2.3, zb), (x1, y0 - 2.0, -0.55), parede)
    for k in range(9):
        x = x0 + 3 + k * (x1 - x0 - 6) / 8
        est.caixa((x - 0.02, y0 - 1.98, zb + 0.3), (x + 0.02, y0 - 1.95, -0.9), led)
    # trilhos de luz no forro
    for y in (y0 + 1.0, y0 + 4.5, y0 + 8.0):
        est.caixa((x0 + 1, y - 0.04, -0.62), (x1 - 1, y + 0.04, -0.58), led)
    est.criar(col)
    base.texto('Galeria_letreiro', 'COLEÇÃO DOS SONHOS', col, 'sans_bold', 0.55, 0.03,
               M.emissao('letreiro_quente', (1.0, 0.85, 0.6), 8.0), loc=(0, y0 - 1.97, -1.75))

    # carros em leque, virados para a vitrine
    n = len(COLECAO)
    vao = (x1 - x0 - 4) / n
    for i, (nome, tipo, cor, cor2, op) in enumerate(COLECAO):
        modelo = carros.carro_modelo('carro_%d' % i, tipo, cor, cor2, **op)
        x = x0 + 2 + vao * (i + 0.5)
        ang = math.radians(90 + (18 if i % 2 else -18))
        base.instancia_colecao('Carro_%d' % i, modelo, col, (x, y0 + 5.2, zb + 0.02), ang)
        # base giratória iluminada
        base_mm = base.Malha('Plataforma_%d' % i)
        base_mm.cilindro((x, y0 + 5.2, zb), 3.0, 0.06, M.simples('plataforma', (0.05, 0.05, 0.055), 0.15, 0.8),
                         lados=64)
        base_mm.cilindro((x, y0 + 5.2, zb + 0.005), 3.04, 0.05, led, lados=64, tampa=False)
        base_mm.criar(col)
        base.luz_area('Luz_carro_%d' % i, col, (x, y0 + 5.2, -0.7), 3.0, 900, (1.0, 0.95, 0.88))
    return col
