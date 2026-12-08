"""Vegetação procedural: palmeiras, árvores (ipê, abacateiro...), arbustos, cerca viva e plantações.

Cada planta é feita uma vez como "modelo" (coleção escondida) e depois instanciada muitas vezes,
o que deixa a cena leve para o Cycles.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from . import base, materiais as M


# ----------------------------------------------------------------------------- folhas

def _folha(mm, centro, direcao, normal, comprimento, largura, mat, curvatura=0.25):
    """Folha simples (losango com nervura levantada), orientada por direção e normal."""
    d = Vector(direcao).normalized()
    n = Vector(normal).normalized()
    lado = d.cross(n).normalized()
    n = lado.cross(d).normalized()
    c = Vector(centro)
    L, W = comprimento, largura
    pts = [
        c,
        c + d * (L * 0.45) + lado * (W * 0.5) - n * (L * 0.04 * curvatura),
        c + d * (L * 0.5) + n * (L * 0.06 * curvatura),
        c + d * (L * 0.45) - lado * (W * 0.5) - n * (L * 0.04 * curvatura),
        c + d * L - n * (L * 0.18 * curvatura),
    ]
    mm.faces([tuple(p) for p in pts], [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)], mat)


# ----------------------------------------------------------------------------- palmeira

def palmeira_modelo(nome, altura=11.0, n_folhas=20, semente=1, curva=0.6, raio_base=0.26, tipo='real',
                    luz_noturna=0.0):
    """Palmeira de folhas compridas (estilo palmeira-real / jerivá), com tronco anelado."""
    rnd = random.Random(semente)
    col = base.colecao_modelo(nome)
    m_tronco = M.tronco('tronco_palmeira')
    m_folha = M.folha('folha_palmeira', (0.06, 0.16, 0.03), (0.16, 0.26, 0.05), 0.4, 0.38)
    m_palmito = M.folha('palmito', (0.16, 0.24, 0.08), (0.22, 0.30, 0.10), 0.1, 0.5)

    # tronco: tubo com leve curva
    tr = base.Malha(nome + '_tronco')
    lados, aneis = 16, 28
    ang = rnd.uniform(0, 2 * math.pi)
    dx, dy = math.cos(ang) * curva, math.sin(ang) * curva
    verts, faces = [], []
    topo = Vector((0, 0, 0))
    for j in range(aneis + 1):
        t = j / aneis
        z = altura * t
        r = raio_base * (1.0 + 0.35 * max(0, 0.12 - t) / 0.12) * (1 - 0.25 * t)
        cx, cy = dx * t * t, dy * t * t
        for k in range(lados):
            a = 2 * math.pi * k / lados
            rr = r * (1 + 0.03 * math.sin(a * 3 + j))
            verts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z))
        topo = Vector((cx, cy, z))
    for j in range(aneis):
        for k in range(lados):
            a = j * lados + k
            b = j * lados + (k + 1) % lados
            faces.append((a, b, b + lados, a + lados))
    tr.faces(verts, faces, m_tronco, suave=True)
    # palmito (parte verde lisa no topo, típica da palmeira-real)
    if tipo == 'real':
        tr.cilindro(tuple(topo), raio_base * 0.82, 1.6, m_palmito, lados=16, raio_topo=raio_base * 0.6)
        topo = topo + Vector((0, 0, 1.6))
    o_tr = tr.criar(col)

    # copa: folhas arqueadas com folíolos dos dois lados
    fo = base.Malha(nome + '_copa')
    for i in range(n_folhas):
        az = 2 * math.pi * i / n_folhas + rnd.uniform(-0.2, 0.2)
        frac = i / n_folhas
        elev0 = math.radians(rnd.uniform(-5, 70) if frac > 0.15 else rnd.uniform(40, 80))
        queda = math.radians(rnd.uniform(55, 95))
        L = rnd.uniform(3.6, 4.8) * (altura / 11.0) ** 0.3
        horiz = Vector((math.cos(az), math.sin(az), 0))
        lado = Vector((-math.sin(az), math.cos(az), 0))
        n_seg = 14
        pontos = []
        for s in range(n_seg + 1):
            u = s / n_seg
            th = elev0 - queda * u ** 1.6
            pontos.append(u)
        # integra a curva da nervura
        p = topo.copy() + Vector((0, 0, -0.1))
        espinha = [p.copy()]
        tang = []
        for s in range(n_seg):
            u = (s + 0.5) / n_seg
            th = elev0 - queda * u ** 1.6
            dirv = horiz * math.cos(th) + Vector((0, 0, math.sin(th)))
            p = p + dirv * (L / n_seg)
            espinha.append(p.copy())
            tang.append(dirv)
        # nervura (fina)
        for s in range(n_seg):
            a, b = espinha[s], espinha[s + 1]
            w = 0.035 * (1 - s / n_seg) + 0.008
            v = [tuple(a - lado * w), tuple(a + lado * w), tuple(b + lado * w * 0.8), tuple(b - lado * w * 0.8)]
            fo.faces(v, [(0, 1, 2, 3)], m_folha)
        # folíolos
        n_fol = int(L / 0.075)
        for q in range(n_fol):
            u = 0.12 + 0.86 * q / n_fol
            idx = min(n_seg - 1, int(u * n_seg))
            fr = u * n_seg - idx
            base_p = espinha[idx].lerp(espinha[idx + 1], fr)
            tg = tang[idx]
            comp = 0.75 * math.sin(math.pi * min(1, u * 1.05)) ** 0.5 * rnd.uniform(0.85, 1.1) + 0.08
            for sinal in (-1, 1):
                caimento = math.radians(rnd.uniform(25, 50))
                dirf = (lado * sinal * math.cos(caimento) + Vector((0, 0, -math.sin(caimento))) +
                        tg * 0.35).normalized()
                nor = tg.cross(dirf).normalized() * sinal
                _folha(fo, base_p, dirf, nor if nor.z > 0 else -nor, comp, 0.045, m_folha, 0.6)
    o_fo = fo.criar(col)
    base.suavizar(o_fo.data, 60)
    if luz_noturna > 0:
        # refletor no pé da palmeira, iluminando o tronco e a copa de baixo para cima
        base.luz_spot(nome + '_refletor', col, (0.9, 0.0, 0.15), (0.0, 0.0, altura), luz_noturna, 38,
                      (1.0, 0.82, 0.6), 0.05, 0.6)
    return col


# ----------------------------------------------------------------------------- árvores de copa

def arvore_modelo(nome, altura=8.0, raio_copa=3.5, semente=1, folhas=5500, cores=None, tam_folha=0.13,
                  galhos=5, achatamento=0.7, mat_tronco=None, flores=None, cor_miolo=(0.02, 0.05, 0.012)):
    """Árvore de copa arredondada (ipê, abacateiro, mangueira, cacaueiro...)."""
    rnd = random.Random(semente)
    col = base.colecao_modelo(nome)
    c1, c2 = cores or ((0.04, 0.13, 0.025), (0.11, 0.22, 0.04))
    m_folha = M.folha('folha_' + nome, c1, c2, 0.35, 0.45)
    m_tr = mat_tronco or M.tronco('casca_arvore', (0.13, 0.10, 0.08), (0.24, 0.19, 0.15), 2.0)

    tr = base.Malha(nome + '_tronco')
    h_tronco = altura - raio_copa * achatamento * 1.2
    tr.cilindro((0, 0, 0), altura * 0.035 + 0.08, h_tronco, m_tr, lados=12, raio_topo=altura * 0.022 + 0.05)
    centro_copa = Vector((0, 0, h_tronco + raio_copa * achatamento * 0.6))
    pontas = []
    for g in range(galhos):
        az = 2 * math.pi * g / galhos + rnd.uniform(-0.3, 0.3)
        incl = math.radians(rnd.uniform(30, 55))
        comp = raio_copa * rnd.uniform(0.7, 1.0)
        ini = Vector((0, 0, h_tronco * rnd.uniform(0.85, 1.0)))
        dirg = Vector((math.cos(az) * math.sin(incl), math.sin(az) * math.sin(incl), math.cos(incl)))
        fim = ini + dirg * comp
        eixo = (fim - ini)
        rot = eixo.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        tr.cilindro((0, 0, 0), altura * 0.018 + 0.03, eixo.length, m_tr, lados=8, raio_topo=0.02,
                    matriz=Matrix.Translation(ini) @ rot)
        pontas.append(fim)
    tr.criar(col)

    # folhas distribuídas em "nuvens" ao redor das pontas dos galhos e no centro da copa
    fo = base.Malha(nome + '_copa')
    nuvens = [(centro_copa, raio_copa * 0.8)] + [(p, raio_copa * rnd.uniform(0.45, 0.6)) for p in pontas]
    for k in range(folhas):
        c, r = nuvens[rnd.randrange(len(nuvens))]
        # ponto perto da superfície da nuvem (folhas ficam por fora, como numa árvore de verdade)
        while True:
            v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
            if 0.05 < v.length <= 1:
                break
        v.normalize()
        prof = rnd.uniform(0.75, 1.0) ** 0.5
        p = c + Vector((v.x * r, v.y * r, v.z * r * achatamento)) * prof
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.3)))
        n = (v + Vector((0, 0, 0.6))).normalized()
        s = tam_folha * rnd.uniform(0.75, 1.25)
        mat = m_folha
        if flores and rnd.random() < flores[1]:
            mat = flores[0]
        _folha(fo, p, d, n, s, s * 0.45, mat)
    # miolo escuro para a copa não ficar transparente de longe
    m_miolo = M.simples('miolo_' + nome, cor_miolo, 0.9)
    for c, r in nuvens:
        fo.esfera(tuple(c), r * 0.62, m_miolo, 10, 6, (1, 1, achatamento))
    fo.criar(col)
    return col


def arbusto_modelo(nome, raio=0.7, altura=0.9, semente=1, folhas=900, cores=None, tam_folha=0.07, flores=None):
    rnd = random.Random(semente)
    col = base.colecao_modelo(nome)
    c1, c2 = cores or ((0.03, 0.11, 0.02), (0.09, 0.2, 0.035))
    m_folha = M.folha('folha_' + nome, c1, c2, 0.3, 0.5)
    fo = base.Malha(nome)
    c = Vector((0, 0, altura * 0.5))
    for k in range(folhas):
        while True:
            v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
            if 0.05 < v.length <= 1:
                break
        v.normalize()
        p = c + Vector((v.x * raio, v.y * raio, v.z * altura * 0.5)) * rnd.uniform(0.85, 1.0)
        if p.z < 0.02:
            continue
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.5)))
        mat = m_folha
        if flores and rnd.random() < flores[1]:
            mat = flores[0]
        _folha(fo, p, d, v + Vector((0, 0, 0.4)), tam_folha * rnd.uniform(0.8, 1.2), tam_folha * 0.5, mat)
    fo.esfera(tuple(c), 1.0, M.simples('miolo_copa', (0.02, 0.05, 0.012), 0.9), 10, 6,
              (raio * 0.85, raio * 0.85, altura * 0.42))
    fo.criar(col)
    return col


def sebe_modulo(nome, comprimento=4.0, altura=1.0, largura=0.7, semente=3, densidade=520, cores=None):
    """Módulo de cerca viva aparada (instanciado em sequência ao longo dos jardins)."""
    rnd = random.Random(semente)
    col = base.colecao_modelo(nome)
    c1, c2 = cores or ((0.025, 0.09, 0.018), (0.07, 0.17, 0.03))
    m_folha = M.folha('folha_' + nome, c1, c2, 0.25, 0.5)
    fo = base.Malha(nome)
    fo.caixa((-comprimento / 2, -largura / 2 + 0.04, 0), (comprimento / 2, largura / 2 - 0.04, altura - 0.04),
             M.sebe('sebe_miolo', (0.015, 0.05, 0.01), (0.03, 0.08, 0.015)))
    faces = [
        ((-comprimento / 2, -largura / 2), (comprimento / 2, -largura / 2), 'y-'),
        ((-comprimento / 2, largura / 2), (comprimento / 2, largura / 2), 'y+'),
    ]
    area_lados = comprimento * altura * 2
    area_topo = comprimento * largura
    n_lado = int(area_lados * densidade / 2)
    n_topo = int(area_topo * densidade)
    for sinal in (-1, 1):
        for k in range(n_lado):
            p = Vector((rnd.uniform(-comprimento / 2, comprimento / 2), sinal * largura / 2 * rnd.uniform(0.97, 1.03),
                        rnd.uniform(0.03, altura)))
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3), rnd.uniform(-1, 1)))
            _folha(fo, p, d, Vector((0, sinal, 0.2)), 0.06 * rnd.uniform(0.8, 1.2), 0.03, m_folha)
    for k in range(n_topo):
        p = Vector((rnd.uniform(-comprimento / 2, comprimento / 2), rnd.uniform(-largura / 2, largura / 2),
                    altura * rnd.uniform(0.98, 1.02)))
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 0.3)))
        _folha(fo, p, d, Vector((0, 0, 1)), 0.06 * rnd.uniform(0.8, 1.2), 0.03, m_folha)
    fo.criar(col)
    return col


# ----------------------------------------------------------------------------- plantio em massa

def plantar(modelo, col, pontos, semente=0, escala=(0.85, 1.15), girar=True, prefixo=None):
    """Instancia um modelo em cada ponto (x, y, z) com giro e escala aleatórios."""
    rnd = random.Random(semente)
    out = []
    for i, p in enumerate(pontos):
        s = rnd.uniform(*escala)
        rz = rnd.uniform(0, 2 * math.pi) if girar else 0.0
        out.append(base.instancia_colecao(f'{prefixo or modelo.name}_{i}', modelo, col, p, rz, s))
    return out


def sebe_linha(modulo, col, a, b, comp_modulo=4.0, z=0.0):
    """Cerca viva do ponto a até b (x, y), em módulos."""
    a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    d = b - a
    n = max(1, round(d.length / comp_modulo))
    ang = math.atan2(d.y, d.x)
    esc = d.length / (n * comp_modulo)
    out = []
    for i in range(n):
        p = a + d * ((i + 0.5) / n)
        e = base.instancia_colecao(f'{modulo.name}_{len(col.objects)}', modulo, col, tuple(p), ang)
        e.scale = (esc, 1, 1)
        out.append(e)
    return out


def pendente_modelo(nome, comprimento=1.6, semente=1, folhas=700, cores=None):
    """Planta pendente (tipo aspargo/hera) que cai pela borda das floreiras."""
    rnd = random.Random(semente)
    col = base.colecao_modelo(nome)
    c1, c2 = cores or ((0.04, 0.14, 0.02), (0.1, 0.24, 0.04))
    m_folha = M.folha('folha_' + nome, c1, c2, 0.35, 0.5)
    fo = base.Malha(nome)
    for k in range(folhas):
        t = rnd.random() ** 0.7
        x = rnd.uniform(-0.45, 0.45)
        y = -0.05 - 0.12 * t + rnd.uniform(-0.05, 0.05)
        z = -comprimento * t * rnd.uniform(0.6, 1.0)
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.5, 0.2), rnd.uniform(-1, 0.3)))
        _folha(fo, Vector((x, y, z)), d, Vector((0, -1, 0.3)), 0.06 * rnd.uniform(0.8, 1.2), 0.03, m_folha)
    fo.criar(col)
    return col
