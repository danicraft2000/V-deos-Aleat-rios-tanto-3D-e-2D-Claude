"""Mansão principal: 4 andares acima do chão + 2 subsolos, estilo contemporâneo (lajes brancas, vidro e madeira).

Níveis (piso):  2º subsolo -9,0 | 1º subsolo -4,5 | térreo 0 | 1º andar 4,5 | 2º andar 9,0 | 3º andar 13,5
Cobertura: 18,0. Frente da casa virada para o sul (-Y), jardim rebaixado e piscina de borda infinita ao norte.
O 1º subsolo abre para o jardim rebaixado com uma vitrine de vidro: a Galeria dos Carros fica ali.
"""
import math
import random

from mathutils import Vector

from . import base, materiais as M, vegetacao as V

PE = 4.5          # pé-direito (piso a piso)
LAJE = 0.55       # espessura da laje
FAIXA = 0.9       # altura da faixa branca na borda das lajes

# (x0, x1, y0, y1) do vidro de cada andar e da laje que cobre esse andar
ANDARES = [
    # nome,       z,    vidro (x0, x1, y0, y1),      laje de cima (x0, x1, y0, y1)
    ('terreo',    0.0, (-35.0, 35.0, -15.5, 16.0), (-39.0, 39.0, -21.0, 19.0)),
    ('andar1',    4.5, (-33.0, 33.0, -13.0, 14.0), (-36.0, 36.0, -17.0, 16.5)),
    ('andar2',    9.0, (-28.0, 28.0, -11.0, 12.0), (-31.0, 31.0, -14.5, 14.5)),
    ('andar3',   13.5, (-20.0, 20.0, -8.5, 9.5),   (-23.5, 23.5, -11.5, 11.5)),
]
VITRINE_Y = 31.0          # fachada de vidro da galeria dos carros (1º subsolo)
TERRACO = (-31.0, 31.0, 19.0, VITRINE_Y)   # terraço do térreo sobre a galeria (com a piscina)


def _vidro_fachada(mm, x0, x1, y0, y1, z0, z1, m_vidro, m_caixilho, modulo=1.6, lados='NSLO', porta_sul=None):
    """Pano de vidro com montantes finos em volta de um retângulo."""
    e = 0.06
    def parede(a, b, eixo):
        comp = (b - a)
        n = max(1, round(comp / modulo))
        for i in range(n + 1):
            t = a + comp * i / n
            if eixo == 'x':
                yield t
            else:
                yield t
    if 'S' in lados:
        mm.caixa((x0, y0 - 0.02, z0), (x1, y0 + 0.02, z1), m_vidro)
        for x in parede(x0, x1, 'x'):
            mm.caixa((x - e, y0 - 0.08, z0), (x + e, y0 + 0.04, z1), m_caixilho)
    if 'N' in lados:
        mm.caixa((x0, y1 - 0.02, z0), (x1, y1 + 0.02, z1), m_vidro)
        for x in parede(x0, x1, 'x'):
            mm.caixa((x - e, y1 - 0.04, z0), (x + e, y1 + 0.08, z1), m_caixilho)
    if 'O' in lados:
        mm.caixa((x0 - 0.02, y0, z0), (x0 + 0.02, y1, z1), m_vidro)
        for y in parede(y0, y1, 'y'):
            mm.caixa((x0 - 0.08, y - e, z0), (x0 + 0.04, y + e, z1), m_caixilho)
    if 'L' in lados:
        mm.caixa((x1 - 0.02, y0, z0), (x1 + 0.02, y1, z1), m_vidro)
        for y in parede(y0, y1, 'y'):
            mm.caixa((x1 - 0.04, y - e, z0), (x1 + 0.08, y + e, z1), m_caixilho)
    # travessa (bandeira) e rodapé
    for (a, b) in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1))):
        pass


def _guarda_corpo(mm, pts, z, m_vidro, m_metal, altura=1.1):
    """Guarda-corpo de vidro com corrimão fino ao longo de uma polilinha."""
    for a, b in zip(pts[:-1], pts[1:]):
        a3 = Vector((a[0], a[1], z))
        b3 = Vector((b[0], b[1], z))
        d = b3 - a3
        if d.length < 0.01:
            continue
        if abs(d.x) > abs(d.y):
            mm.caixa((min(a[0], b[0]), a[1] - 0.012, z), (max(a[0], b[0]), a[1] + 0.012, z + altura), m_vidro)
            mm.caixa((min(a[0], b[0]), a[1] - 0.03, z + altura), (max(a[0], b[0]), a[1] + 0.03, z + altura + 0.04),
                     m_metal)
        else:
            mm.caixa((a[0] - 0.012, min(a[1], b[1]), z), (a[0] + 0.012, max(a[1], b[1]), z + altura), m_vidro)
            mm.caixa((a[0] - 0.03, min(a[1], b[1]), z + altura), (a[0] + 0.03, max(a[1], b[1]), z + altura + 0.04),
                     m_metal)


def _brise(mm, x0, x1, y, z0, z1, mat, lado=1, ripa=0.07, vao=0.07, prof=0.14):
    """Painel de ripas verticais de madeira na frente do vidro (lado=+1 norte, -1 sul)."""
    x = x0
    while x + ripa <= x1:
        mm.caixa((x, y + lado * 0.05, z0), (x + ripa, y + lado * (0.05 + prof), z1), mat)
        x += ripa + vao
    mm.caixa((x0 - 0.05, y + lado * 0.04, z1 - 0.08), (x1 + 0.05, y + lado * (0.06 + prof), z1), mat)


def _floreira(mm, x0, x1, y0, y1, z, m_borda, m_terra, altura=0.6):
    mm.caixa((x0, y0, z), (x1, y1, z + altura), m_borda)
    mm.caixa((x0 + 0.12, y0 + 0.12, z + altura - 0.08), (x1 - 0.12, y1 - 0.12, z + altura - 0.02), m_terra)


def _interior(mm, luzes, nome, x0, x1, y0, y1, z, rnd, m):
    """Sugere o interior visto pelo vidro: piso, forro com spots, paredes, cortinas e móveis."""
    teto = z + PE - LAJE
    mm.caixa((x0 + 0.1, y0 + 0.1, z), (x1 - 0.1, y1 - 0.1, z + 0.05), m['piso'])
    mm.caixa((x0 + 0.1, y0 + 0.1, teto - 0.25), (x1 - 0.1, y1 - 0.1, teto), m['forro'])
    # faixa de luz embutida perto do vidro (sanca) e spots
    for y in (y0 + 0.9, y1 - 0.9):
        mm.caixa((x0 + 0.6, y - 0.06, teto - 0.27), (x1 - 0.6, y + 0.06, teto - 0.25), m['led'])
    passo = 3.2
    x = x0 + 2.0
    while x < x1 - 1.5:
        for y in (y0 + 2.6, (y0 + y1) / 2, y1 - 2.6):
            mm.cilindro((x, y, teto - 0.27), 0.07, 0.02, m['spot'], lados=10)
        x += passo
    # paredes internas a 4–7 m do vidro (dão profundidade e recebem a luz)
    for (yy, sinal) in ((y0 + rnd.uniform(5.5, 7.5), 1), (y1 - rnd.uniform(5.5, 7.5), -1)):
        x = x0 + 1
        while x < x1 - 2:
            w = rnd.uniform(5, 11)
            mat = rnd.choice([m['parede'], m['parede'], m['madeira'], m['marmore']])
            mm.caixa((x, yy - 0.12, z + 0.05), (min(x + w, x1 - 1), yy + 0.12, teto - 0.25), mat)
            # quadro / painel iluminado na parede
            if rnd.random() < 0.5 and w > 3:
                cx = x + w / 2
                mm.caixa((cx - 0.9, yy - 0.15 * sinal - 0.02, z + 1.3), (cx + 0.9, yy - 0.15 * sinal + 0.02, z + 2.5),
                         rnd.choice([m['quadro1'], m['quadro2'], m['quadro3']]))
            x += w + rnd.uniform(2.5, 5)
    # móveis perto do vidro: sofás, mesas, luminárias de pé
    x = x0 + 2.5
    while x < x1 - 3:
        tipo = rnd.random()
        for (yy, s) in ((y0 + rnd.uniform(2.2, 3.4), 1), (y1 - rnd.uniform(2.2, 3.4), -1)):
            if tipo < 0.45:
                mm.caixa((x, yy - 0.45, z + 0.05), (x + 2.6, yy + 0.45, z + 0.45), m['sofa'])
                mm.caixa((x, yy + 0.3 * s - 0.15, z + 0.45), (x + 2.6, yy + 0.3 * s + 0.15, z + 0.85), m['sofa'])
                mm.caixa((x + 0.6, yy - 1.6 * s - 0.35, z + 0.05), (x + 2.0, yy - 1.6 * s + 0.35, z + 0.42),
                         m['mesa'])
            elif tipo < 0.75:
                mm.caixa((x, yy - 0.6, z + 0.72), (x + 2.4, yy + 0.6, z + 0.77), m['mesa'])
                mm.caixa((x + 1.1, yy - 0.1, z + 0.05), (x + 1.3, yy + 0.1, z + 0.72), m['metal'])
                for cx in (x + 0.4, x + 1.2, x + 2.0):
                    for cy in (yy - 0.85, yy + 0.85):
                        mm.caixa((cx - 0.22, cy - 0.22, z + 0.05), (cx + 0.22, cy + 0.22, z + 0.48), m['sofa'])
            else:
                mm.cilindro((x + 0.5, yy, z + 0.05), 0.02, 1.6, m['metal'], lados=8)
                mm.cilindro((x + 0.5, yy, z + 1.5), 0.25, 0.35, m['abajur'], lados=16, raio_topo=0.18)
                luzes.append(((x + 0.5, yy, z + 1.62), 25))
        x += rnd.uniform(6, 10)
    # cortinas de voil em algumas janelas (meio abertas)
    for (yy, s) in ((y0 + 0.35, 1), (y1 - 0.35, -1)):
        x = x0 + 0.5
        while x < x1 - 1:
            if rnd.random() < 0.35:
                w = rnd.uniform(1.5, 4.0)
                _cortina(mm, x, min(x + w, x1 - 0.5), yy, z + 0.05, teto - 0.3, m['cortina'])
                x += w
            x += rnd.uniform(3, 7)


def _cortina(mm, x0, x1, y, z0, z1, mat):
    """Cortina com pregas (onda senoidal)."""
    n = max(4, int((x1 - x0) / 0.12))
    verts, faces = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        dy = 0.05 * math.sin(i * math.pi / 1.5)
        verts.append((x, y + dy, z0))
        verts.append((x, y + dy, z1))
    for i in range(n):
        a = 2 * i
        faces.append((a, a + 2, a + 3, a + 1))
    mm.faces(verts, faces, mat, suave=True)


def _trechos_floreira(ax0, ax1, comp=14.0, vao=4.0):
    """Floreiras em trechos de 'comp' metros com passagens de 'vao' metros."""
    out = []
    x = ax0 + 1.0
    while x < ax1 - 2.0:
        out.append((x, min(x + comp, ax1 - 1.0)))
        x += comp + vao
    return out


def materiais_interiores():
    return {
        'piso': M.porcelanato('porcelanato_bege', (0.72, 0.68, 0.62), 1.2, 0.15),
        'forro': M.tinta('forro_branco', (0.85, 0.85, 0.83), 0.8),
        'led': M.emissao('led_sanca', (1.0, 0.78, 0.52), 14.0),
        'spot': M.emissao('spot_teto', (1.0, 0.8, 0.58), 40.0),
        'parede': M.tinta('parede_off_white', (0.78, 0.74, 0.68), 0.7),
        'madeira': M.madeira('madeira_painel', (0.14, 0.07, 0.03), (0.34, 0.18, 0.08), 0.5, 'Z', 1.0),
        'marmore': M.marmore('marmore_calacatta', (0.85, 0.83, 0.8), (0.45, 0.4, 0.36), 0.1),
        'sofa': M.tecido('sofa_linho', (0.62, 0.57, 0.5)),
        'mesa': M.madeira('madeira_nogueira', (0.07, 0.035, 0.015), (0.2, 0.1, 0.045), 0.3, 'X', 1.0, 0.4),
        'metal': M.metal_bronze(),
        'abajur': M.emissao('abajur', (1.0, 0.75, 0.48), 6.0),
        'cortina': M.cortina(),
        'quadro1': M.simples('quadro_azul', (0.05, 0.12, 0.3), 0.4),
        'quadro2': M.simples('quadro_terracota', (0.45, 0.16, 0.06), 0.4),
        'quadro3': M.simples('quadro_ouro', (0.6, 0.45, 0.15), 0.3, 0.6),
    }


def construir(col, com_interior=True, semente=11):
    rnd = random.Random(semente)
    m_branco = M.reboco_branco()
    m_vidro = M.vidro('vidro_fachada', (0.58, 0.66, 0.66), 1.65)
    m_caix = M.metal_escuro()
    m_madeira = M.madeira()
    m_trav = M.travertino_parede()
    m_terra = M.terra()
    m_deck = M.piso_pedra('piso_terraco', (0.70, 0.66, 0.58), (0.64, 0.60, 0.52), (0.45, 0.42, 0.37), (1.0, 0.5))
    m_guarda = M.vidro('vidro_guarda_corpo', (0.82, 0.9, 0.9), 1.5)
    mi = materiais_interiores()

    est = base.Malha('Mansao_estrutura')
    vid = base.Malha('Mansao_vidros')
    inte = base.Malha('Mansao_interior')
    luzes = []
    areas = []

    # ---------------------------------------------------------------- 1º subsolo à vista (galeria dos carros)
    zb = -PE
    x0, x1, y0, y1 = TERRACO
    # piso da galeria e paredes laterais em travertino
    est.caixa((x0, y0 - 2, zb - 0.3), (x1, y1, zb), m_branco)
    est.caixa((x0 - 1.2, y0 - 2, zb), (x0, y1, 0), m_trav)
    est.caixa((x1, y0 - 2, zb), (x1 + 1.2, y1, 0), m_trav)
    # laje do terraço (por cima da galeria), com faixa branca grossa
    est.caixa((x0 - 1.2, y0 - 2, -LAJE), (x1 + 1.2, y1 + 0.6, 0), m_branco)
    # faixa branca da borda: mais baixa no trecho da piscina (a água transborda por cima)
    est.caixa((x0 - 1.2, y1, -FAIXA), (-24.0, y1 + 0.6, 0.05), m_branco)
    est.caixa((24.0, y1, -FAIXA), (x1 + 1.2, y1 + 0.6, 0.05), m_branco)
    est.caixa((-24.0, y1, -FAIXA), (24.0, y1 + 0.6, -0.07), m_branco)
    # vitrine de vidro
    _vidro_fachada(vid, x0 + 0.2, x1 - 0.2, y0, y1 - 0.4, zb, -FAIXA, m_vidro, m_caix, 3.0, 'N')
    # colunas brancas
    for x in (x0 + 0.5, -10.5, 10.5, x1 - 0.5):
        est.caixa((x - 0.3, y1 - 1.2, zb), (x + 0.3, y1 - 0.6, -FAIXA), m_branco)

    # ---------------------------------------------------------------- lajes e fachadas dos andares
    for i, (nome, z, (gx0, gx1, gy0, gy1), (lx0, lx1, ly0, ly1)) in enumerate(ANDARES):
        # piso do andar (o do térreo é a plataforma)
        if i == 0:
            est.caixa((-41, -23, -1.2), (41, 19, 0.0), m_branco)
            est.caixa((-41, -23, -0.02), (41, 19, 0.0), m_deck)
        topo = z + PE
        # laje de cima com faixa branca e forro embutido de madeira no beiral
        est.caixa((lx0, ly0, topo - LAJE), (lx1, ly1, topo), m_branco)
        est.caixa((lx0, ly0, topo - FAIXA), (lx1, ly0 + 0.35, topo - LAJE), m_branco)
        est.caixa((lx0, ly1 - 0.35, topo - FAIXA), (lx1, ly1, topo - LAJE), m_branco)
        est.caixa((lx0, ly0, topo - FAIXA), (lx0 + 0.35, ly1, topo - LAJE), m_branco)
        est.caixa((lx1 - 0.35, ly0, topo - FAIXA), (lx1, ly1, topo - LAJE), m_branco)
        est.caixa((lx0 + 0.35, ly0 + 0.35, topo - LAJE - 0.04), (lx1 - 0.35, ly1 - 0.35, topo - LAJE), m_madeira)
        # luzes embutidas no beiral (spots acesos ao entardecer)
        x = lx0 + 1.5
        while x < lx1 - 1:
            for y in (ly0 + 1.0, ly1 - 1.0):
                inte.cilindro((x, y, topo - LAJE - 0.06), 0.06, 0.02, mi['spot'], lados=10)
            x += 3.0
        # vidro
        _vidro_fachada(vid, gx0, gx1, gy0, gy1, z, topo - LAJE - 0.04, m_vidro, m_caix, 1.6)
        # ritmo de casa: painéis de pedra e brises de madeira em alguns vãos (diferente em cada andar)
        padroes = [
            [(-26.0, -22.4, 'pedra'), (-9.0, -5.4, 'brise'), (5.4, 9.0, 'brise'), (22.4, 26.0, 'pedra')],
            [(-30.0, -25.0, 'brise'), (-14.0, -11.5, 'pedra'), (11.5, 14.0, 'pedra'), (25.0, 30.0, 'brise')],
            [(-22.0, -17.0, 'brise'), (-3.0, 3.0, 'brise'), (17.0, 22.0, 'brise')],
            [(-16.0, -12.0, 'pedra'), (12.0, 16.0, 'pedra')],
        ][i]
        for (bx0, bx1, tipo) in padroes:
            for (yy, lado) in ((gy0, -1), (gy1, 1)):
                if tipo == 'brise':
                    _brise(est, bx0, bx1, yy, z, topo - LAJE - 0.04, m_madeira, lado)
                else:
                    est.caixa((bx0, yy - 0.05 if lado > 0 else yy - 0.35, z),
                              (bx1, yy + 0.35 if lado > 0 else yy + 0.05, topo - LAJE - 0.04), m_trav)
        # pilares redondos brancos na borda
        for x in (lx0 + 1.2, lx1 - 1.2):
            for y in (ly0 + 1.2, ly1 - 1.2):
                est.cilindro((x, y, z), 0.22, PE - LAJE, m_branco, lados=20)
        # guarda-corpo de vidro nos terraços (andares de cima)
        if i > 0:
            ax0, ax1, ay0, ay1 = ANDARES[i - 1][3]
            pts = [(ax0 + 0.4, ay0 + 0.4), (ax1 - 0.4, ay0 + 0.4), (ax1 - 0.4, ay1 - 0.4), (ax0 + 0.4, ay1 - 0.4),
                   (ax0 + 0.4, ay0 + 0.4)]
            _guarda_corpo(vid, pts, z, m_guarda, m_caix)
            # floreiras corridas nas bordas dos terraços (verde caindo pela fachada)
            for (fx0, fx1) in _trechos_floreira(ax0, ax1):
                _floreira(est, fx0, fx1, ay0 + 0.6, ay0 + 1.6, z, m_branco, m_terra)
                _floreira(est, fx0, fx1, ay1 - 1.6, ay1 - 0.6, z, m_branco, m_terra)
        # interior
        if com_interior:
            _interior(inte, luzes, nome, gx0, gx1, gy0, gy1, z, rnd, mi)
            teto = z + PE - LAJE - 0.3
            x = gx0 + 3.5
            while x < gx1 - 2:
                for y in (gy0 + 3.0, gy1 - 3.0):
                    areas.append(((x, y, teto), 2.2, 320))
                x += 6.5

    # ---------------------------------------------------------------- volumes de destaque
    # torre de circulação em travertino (escadas e elevador), atravessa todos os andares
    est.caixa((22.0, -9.0, -1.2), (29.0, -1.0, 18.0 + 3.2), m_trav)
    # caixa revestida de madeira no 2º andar (lado oeste)
    est.caixa((-31.0, -14.6, 9.0), (-19.0, -11.2, 13.5 - LAJE), m_madeira)
    est.caixa((-31.0, 11.2, 9.0), (-19.0, 14.6, 13.5 - LAJE), m_madeira)
    # cobertura: pergolado, floreiras e casa de máquinas
    zt = 18.0
    for k in range(14):
        x = -12 + k * 1.2
        est.caixa((x, -6.0, zt + 2.6), (x + 0.12, 6.0, zt + 2.85), m_madeira)
    for x in (-12.0, 3.6):
        for y in (-6.0, 5.8):
            est.caixa((x, y, zt), (x + 0.25, y + 0.25, zt + 2.6), m_caix)
    _floreira(est, -22.5, -14.0, -10.8, -9.0, zt, m_branco, m_terra)
    _floreira(est, 14.0, 22.5, -10.8, -9.0, zt, m_branco, m_terra)
    _guarda_corpo(vid, [(-23.1, -11.1), (23.1, -11.1), (23.1, 11.1), (-23.1, 11.1), (-23.1, -11.1)], zt, m_guarda,
                  m_caix)

    # ---------------------------------------------------------------- entrada (sul): pórtico e portas
    # marquise em balanço sobre a área de embarque
    est.caixa((-12.0, -33.0, 5.2), (12.0, -21.0, 5.9), m_branco)
    est.caixa((-11.6, -32.6, 5.16), (11.6, -21.4, 5.2), m_madeira)
    for x in (-10.5, 10.5):
        est.cilindro((x, -31.5, 0), 0.3, 5.2, m_branco, lados=24)
    x = -10
    while x <= 10:
        inte.cilindro((x, -27.0, 5.14), 0.07, 0.02, mi['spot'], lados=10)
        x += 2.5
    # parede de travertino com porta pivotante de madeira (pé-direito duplo)
    est.caixa((-8.0, -16.2, 0), (8.0, -15.6, 8.9), m_trav)
    est.caixa((-2.4, -16.35, 0), (2.4, -16.15, 6.0), m_madeira)
    est.caixa((2.6, -16.4, 2.8), (2.7, -16.3, 3.4), M.dourado())
    # degraus
    for k in range(3):
        est.caixa((-9.0 - k * 0.0, -22.0 - k * 0.45, -0.18 * (k + 1)), (9.0, -21.0, -0.18 * k), m_deck)

    # ---------------------------------------------------------------- piscina de borda infinita no terraço
    px0, px1, py0, py1 = -24.0, 24.0, 21.0, VITRINE_Y - 0.4
    est.caixa((px0 - 0.3, py0 - 0.3, -1.6), (px1 + 0.3, py0, 0.0), m_deck)
    est.caixa((px0 - 0.3, py0, -1.6), (px0, py1, 0.0), m_deck)
    est.caixa((px1, py0, -1.6), (px1 + 0.3, py1, 0.0), m_deck)
    pas = M.pastilha_piscina()
    est.caixa((px0, py0, -1.6), (px1, py1, -1.45), pas)
    est.caixa((px0, py0, -1.45), (px0 + 0.05, py1, -0.05), pas)
    est.caixa((px1 - 0.05, py0, -1.45), (px1, py1, -0.05), pas)
    est.caixa((px0, py0, -1.45), (px1, py0 + 0.05, -0.05), pas)
    agua = base.Malha('Mansao_agua')
    m_agua = M.agua_piscina()
    agua.caixa((px0 + 0.05, py0 + 0.05, -1.45), (px1 - 0.05, py1 + 0.35, -0.04), m_agua)
    # lâmina d'água escorrendo pela borda infinita (película fina sobre a faixa branca)
    agua.caixa((px0, py1 + 0.35, -0.065), (px1, VITRINE_Y + 0.62, -0.045), m_agua)
    agua.caixa((px0, VITRINE_Y + 0.6, -FAIXA + 0.05), (px1, VITRINE_Y + 0.64, -0.05), m_agua)
    # luzes subaquáticas da piscina
    for k in range(9):
        x = px0 + 3 + k * (px1 - px0 - 6) / 8
        inte.cilindro((x, py0 + 0.06, -0.9), 0.12, 0.02, M.emissao('luz_piscina', (0.75, 0.92, 1.0), 150.0),
                      lados=12, eixo='Y')
    # deck de madeira e espreguiçadeiras ao redor
    m_deck_mad = M.madeira('deck_ipe', (0.2, 0.1, 0.05), (0.38, 0.22, 0.12), 0.55, 'Y')
    est.caixa((-31.0, 19.0, -0.02), (px0 - 0.3, py1, 0.03), m_deck_mad)
    est.caixa((px1 + 0.3, 19.0, -0.02), (31.0, py1, 0.03), m_deck_mad)
    m_espreg = M.tecido('tecido_espreguicadeira', (0.92, 0.9, 0.86))
    for x in (-29.5, -27.3, 27.3, 29.5):
        for y in (21.5, 24.0, 26.5):
            est.caixa((x - 0.35, y - 0.95, 0.03), (x + 0.35, y + 0.95, 0.33), m_espreg)
            est.caixa((x - 0.35, y + 0.5, 0.33), (x + 0.35, y + 0.95, 0.8), m_espreg)

    # ---------------------------------------------------------------- criar objetos
    o_est = est.criar(col, chanfrar=0.012, suave_ang=30)
    o_vid = vid.criar(col)
    o_int = inte.criar(col)
    o_agua = agua.criar(col)
    for (p, w) in luzes:
        base.luz_ponto('abajur', col, p, w, (1.0, 0.72, 0.45), 0.08)
    for (p, tam, w) in areas:
        base.luz_area('luz_teto', col, p, tam, w, (1.0, 0.78, 0.55))
    return {'estrutura': o_est, 'vidros': o_vid, 'interior': o_int, 'agua': o_agua}


def paisagismo_terracos(col, palmeira, arbusto, pendente=None):
    """Arbustos (e plantas pendentes) nas floreiras dos terraços e palmeiras no terraço da piscina."""
    pts, pend = [], []
    for i in range(1, len(ANDARES)):
        z = ANDARES[i][1]
        ax0, ax1, ay0, ay1 = ANDARES[i - 1][3]
        for (fx0, fx1) in _trechos_floreira(ax0, ax1):
            x = fx0 + 0.5
            while x < fx1 - 0.3:
                pts.append((x, ay0 + 1.1, z + 0.55))
                pts.append((x + 0.45, ay1 - 1.1, z + 0.55))
                if pendente is not None:
                    pend.append((x + 0.2, ay0 + 0.62, z + 0.6))
                    pend.append((x + 0.6, ay1 - 0.62, z + 0.6))
                x += 1.0
    for (fx0, fx1) in ((-22.5, -14.0), (14.0, 22.5)):
        x = fx0 + 0.6
        while x < fx1 - 0.4:
            pts.append((x, -9.9, 18.55))
            x += 1.1
    V.plantar(arbusto, col, pts, 5, (0.7, 1.0))
    if pendente is not None:
        V.plantar(pendente, col, pend, 6, (0.8, 1.1))
    V.plantar(palmeira, col, [(-33.5, 29.5, 0.0), (33.5, 29.5, 0.0), (-33.5, 22.0, 0.0), (33.5, 22.0, 0.0)], 9,
              (0.8, 0.95))
