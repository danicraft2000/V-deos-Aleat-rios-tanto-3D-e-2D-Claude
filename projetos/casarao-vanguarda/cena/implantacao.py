"""Onde fica cada área do complexo (planta de implantação). Só dados: usado na planta 2D e no 3D.

Coordenadas em metros. X = leste, Y = norte. A mansão fica no centro (0, 0) com a frente para o sul.
Retângulos: (x0, x1, y0, y1). Círculos: (x, y, raio).
"""

LOTE = (-220.0, 220.0, -190.0, 150.0)   # 440 m x 340 m = 14,96 hectares

AREAS = [
    # chave,            nome na planta,                         forma, geometria,                  cor (r,g,b 0-255)
    ('portal',          'Portal monumental + guarita 24h',       'ret', (-22.0, 22.0, -190.0, -176.0), (196, 160, 90)),
    ('fontes_portal',   'Fontes',                                'circ', (0.0, -160.0, 9.0),           (90, 170, 220)),
    ('alameda',         'Alameda das Palmeiras',                 'ret', (-8.0, 8.0, -176.0, -78.0),    (150, 150, 150)),
    ('fonte_central',   'Fonte central',                         'circ', (0.0, -62.0, 16.0),           (90, 170, 220)),
    ('estacionamento',  'Estacionamento exclusivo',              'ret', (-120.0, -40.0, -180.0, -128.0), (110, 110, 118)),
    ('capela',          'Capela N. Sra. Aparecida',              'ret', (66.0, 104.0, -168.0, -122.0), (70, 110, 190)),
    ('mansao',          'Mansão (4 andares + 2 subsolos)',       'ret', (-41.0, 41.0, -33.0, 31.0),    (235, 235, 230)),
    ('jardim_rebaixado', 'Jardim rebaixado + Galeria dos Carros', 'ret', (-46.0, 46.0, 31.0, 60.0),    (120, 175, 95)),
    ('emissora_sjc',    'Emissora Vanguarda SJC (réplica)',      'ret', (-178.0, -122.0, -92.0, -48.0), (200, 60, 70)),
    ('emissora_tte',    'Emissora Vanguarda Taubaté (réplica)',  'ret', (-178.0, -122.0, -22.0, 22.0), (200, 60, 70)),
    ('festas',          'Salão de Festas Francês',               'ret', (128.0, 182.0, -22.0, 26.0),   (215, 195, 150)),
    ('jardim_frances',  'Jardim francês',                        'ret', (80.0, 124.0, -30.0, 34.0),    (95, 150, 80)),
    ('treino',          'Área de Treino temática (Fortnite)',    'ret', (150.0, 212.0, -120.0, -60.0), (150, 80, 210)),
    ('piscina_adulto',  'Piscina 2 (raia)',                      'ret', (-62.0, -14.0, 82.0, 100.0),   (60, 170, 225)),
    ('piscina_infantil', 'Piscina 3 (infantil)',                 'ret', (-6.0, 10.0, 88.0, 98.0),      (60, 170, 225)),
    ('churrasqueira',   'Churrasqueira moderna',                 'ret', (22.0, 46.0, 84.0, 100.0),     (190, 120, 70)),
    ('playground',      'Playground',                            'ret', (16.0, 44.0, 112.0, 132.0),    (240, 190, 60)),
    ('mirante',         'Mirante',                               'circ', (-30.0, 128.0, 7.0),          (160, 130, 100)),
    ('parque_aquatico', 'Parque aquático coberto (galpão)',      'ret', (-130.0, -72.0, 82.0, 122.0),  (80, 140, 200)),
    ('esportes',        '4 quadras + bebedouros e bancos',       'ret', (84.0, 214.0, 50.0, 146.0),    (200, 110, 70)),
    ('plantacao',       'Plantação',                             'ret', (-214.0, -142.0, 44.0, 146.0), (130, 100, 50)),
]

QUADRAS = [
    ('Futebol society', (92.0, 136.0, 54.0, 78.0)),
    ('Tênis', (150.0, 186.0, 56.0, 76.0)),
    ('Basquete', (94.0, 124.0, 104.0, 122.0)),
    ('Vôlei', (150.0, 176.0, 106.0, 122.0)),
]

PLANTACAO = [
    ('Milho', (-214.0, -190.0, 44.0, 92.0)),
    ('Banana', (-186.0, -164.0, 44.0, 92.0)),
    ('Abacate', (-160.0, -142.0, 44.0, 92.0)),
    ('Cacau (estufa)', (-214.0, -184.0, 98.0, 146.0)),
    ('Amora', (-180.0, -166.0, 98.0, 146.0)),
    ('Pimenta', (-162.0, -152.0, 98.0, 146.0)),
    ('Cenoura', (-150.0, -142.0, 98.0, 146.0)),
]
