"""Locomotiva a vapor (com rodas e bielas animadas), trilhos e os 6 canhões de campanha."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
from .base import (cena, colecao, caixa, cilindro, esfera, torno, malha_bm, material, ruido_rugosidade,
                   material_emissivo, luz, bsdf, so_visivel_para_camera)

REF = {}


def materiais_trem():
    M = {}
    M["preto"] = ruido_rugosidade(material("loco_preto", (0.012, 0.012, 0.013), 0.18, metal=0.3, coat=0.6), escala=3, var=0.1, relevo=0.01)
    M["grafite"] = ruido_rugosidade(material("loco_grafite", (0.03, 0.03, 0.03), 0.45, metal=0.6), escala=5, var=0.15, relevo=0.03)
    M["vermelho"] = ruido_rugosidade(material("loco_vermelho", (0.32, 0.02, 0.015), 0.3, coat=0.4), escala=6, var=0.1, relevo=0.01)
    M["latao"] = ruido_rugosidade(material("loco_latao", (0.85, 0.62, 0.25), 0.22, metal=1.0), escala=8, var=0.08, relevo=0.0)
    M["aco"] = material("loco_aco", (0.6, 0.6, 0.62), 0.25, metal=1.0)
    M["janela"] = material("loco_janela", (0.01, 0.01, 0.012), 0.05)
    M["farol"] = material_emissivo("farol_lente", (1.0, 0.92, 0.75), 300.0)
    M["fornalha"] = material_emissivo("fornalha", (1.0, 0.4, 0.08), 25.0)
    M["carvao"] = ruido_rugosidade(material("carvao", (0.015, 0.015, 0.015), 0.6), escala=6, var=0.2, relevo=0.6)
    return M


def roda(nome, raio, M, col, raios=12, contrapeso=True):
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    larg = 0.14
    aro = torno(nome + "_aro", [(raio * 0.86, -larg / 2), (raio, -larg / 2), (raio, larg / 2), (raio * 1.06, larg / 2 + 0.02),
                                 (raio * 1.06, larg / 2 + 0.05), (raio * 0.86, larg / 2 + 0.05)], M["vermelho"], col, passos=48)
    aro.rotation_euler = (0, math.pi / 2, 0)
    aro.parent = pai
    cubo = cilindro(nome + "_cubo", (0, 0, 0), raio * 0.18, larg * 1.3, M["vermelho"], col, lados=24, rot=(0, math.pi / 2, 0))
    cubo.parent = pai
    for i in range(raios):
        a = math.tau * i / raios
        r = caixa(f"{nome}_raio{i}", (0, math.cos(a) * raio * 0.52, math.sin(a) * raio * 0.52), (0.05, raio * 0.7, 0.07),
                  M["vermelho"], col, rot=(a, 0, 0), chanfro=0.01, seg=1)
        r.parent = pai
    if contrapeso:
        c = caixa(nome + "_contrapeso", (0, 0, -raio * 0.6), (0.09, raio * 0.75, raio * 0.3), M["vermelho"], col, chanfro=0.03)
        c.parent = pai
    return pai


def locomotiva(nome="loco", escala=1.0, col=None):
    """Origem no trilho, no meio do eixo motor do meio; frente para -Y."""
    col = col or colecao("trem")
    M = materiais_trem()
    raiz = bpy.data.objects.new(nome, None)
    col.objects.link(raiz)
    partes = []

    def p(o):
        o.parent = raiz
        partes.append(o)
        return o
    zc = 2.35
    p(caixa("quadro", (0, -0.5, 1.15), (1.9, 11.0, 0.5), M["vermelho"], col))
    p(caixa("estribo_e", (1.25, -0.5, 1.55), (0.6, 9.0, 0.06), M["preto"], col, chanfro=0.01))
    p(caixa("estribo_d", (-1.25, -0.5, 1.55), (0.6, 9.0, 0.06), M["preto"], col, chanfro=0.01))
    cald = p(cilindro("caldeira", (0, -1.2, zc), 0.86, 7.4, M["preto"], col, lados=64, rot=(math.pi / 2, 0, 0)))
    for k in range(5):
        p(cilindro(f"anel{k}", (0, -4.6 + k * 1.7, zc), 0.875, 0.07, M["latao"], col, lados=64, rot=(math.pi / 2, 0, 0)))
    p(cilindro("caixa_fumaca", (0, -5.3, zc), 0.92, 1.3, M["grafite"], col, lados=64, rot=(math.pi / 2, 0, 0)))
    porta = p(torno("porta", [(0, 0.12), (0.3, 0.1), (0.62, 0.05), (0.8, 0.0)], M["grafite"], col, passos=64))
    porta.rotation_euler = (math.pi / 2, 0, 0)
    porta.location = (0, -5.95, zc)
    p(cilindro("macaneta", (0, -6.1, zc), 0.07, 0.16, M["latao"], col, lados=16, rot=(math.pi / 2, 0, 0)))
    for k in (-1, 1):
        p(caixa(f"dobradica{k}", (0.1, -6.02, zc + k * 0.38), (1.2, 0.04, 0.07), M["latao"], col, chanfro=0.01))
    cham = p(torno("chamine", [(0.0, 0.0), (0.32, 0.0), (0.28, 0.4), (0.27, 0.8), (0.36, 1.05), (0.42, 1.15), (0.4, 1.2), (0.0, 1.2)],
                   M["grafite"], col, passos=48))
    cham.location = (0, -5.1, zc + 0.78)
    REF["chamine_local"] = Vector((0, -5.1, zc + 2.0))
    for y, alt, mat in ((-2.4, 0.55, M["latao"]), (-0.2, 0.42, M["preto"])):
        d = p(torno(f"domo{y}", [(0.0, 0.0), (0.42, 0.0), (0.4, alt * 0.6), (0.3, alt * 0.9), (0.0, alt)], mat, col, passos=48))
        d.location = (0, y, zc + 0.8)
    p(cilindro("apito", (0.3, 1.9, zc + 1.1), 0.05, 0.4, M["latao"], col, lados=12))
    # farol
    p(cilindro("farol", (0, -5.75, zc + 1.12), 0.24, 0.5, M["preto"], col, lados=32, rot=(math.pi / 2, 0, 0)))
    lente = p(cilindro("farol_lente", (0, -6.02, zc + 1.12), 0.2, 0.03, M["farol"], col, lados=32, rot=(math.pi / 2, 0, 0)))
    fl = luz("farol_luz", "SPOT", (0, -6.1, zc + 1.12), 1.2e5, (1.0, 0.9, 0.72), angulo=math.radians(32), mistura=0.5, raio=0.15, col=col)
    fl.rotation_euler = (math.radians(-86), 0, 0)
    fl.parent = raiz
    REF["farol_luz"] = fl
    # cabine
    p(caixa("cabine", (0, 3.9, 2.9), (2.8, 2.6, 3.0), M["preto"], col, chanfro=0.04))
    teto = p(cilindro("cabine_teto", (0, 3.9, 4.25), 1.7, 2.9, M["grafite"], col, lados=48, rot=(math.pi / 2, 0, 0)))
    teto.scale = (1.0, 0.22, 1.0)
    for s in (-1, 1):
        p(caixa(f"janela{s}", (s * 1.41, 3.9, 3.4), (0.02, 1.3, 0.9), M["janela"], col, chanfro=0.02))
        p(caixa(f"janela_frente{s}", (s * 0.85, 2.58, 3.55), (0.7, 0.02, 0.6), M["janela"], col, chanfro=0.02))
    p(caixa("fornalha_brilho", (0, 4.6, 2.2), (1.0, 0.05, 0.6), M["fornalha"], col, chanfro=0.0))
    fz = luz("fornalha_luz", "POINT", (0, 4.4, 2.6), 3000, (1.0, 0.4, 0.1), raio=0.5, col=col)
    fz.parent = raiz
    # limpa-trilhos e para-choque
    pts = [(-1.0, 0.25), (1.0, 0.25), (0.0, 0.25)]
    lt = p(caixa("viga_frente", (0, -6.15, 1.25), (2.6, 0.3, 0.45), M["vermelho"], col))
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((-1.2, -6.3, 1.05), (1.2, -6.3, 1.05), (0.0, -7.4, 0.12), (-1.2, -6.3, 0.12), (1.2, -6.3, 0.12))]
    bm.faces.new((vs[0], vs[2], vs[1]))
    bm.faces.new((vs[0], vs[3], vs[2]))
    bm.faces.new((vs[1], vs[2], vs[4]))
    p(malha_bm("limpa_trilhos", bm, col, M["vermelho"]))
    for s in (-1, 1):
        p(cilindro(f"amortecedor{s}", (s * 0.85, -6.45, 1.25), 0.17, 0.35, M["aco"], col, lados=20, rot=(math.pi / 2, 0, 0)))
        p(cilindro(f"cilindro_vapor{s}", (s * 1.12, -4.2, 1.05), 0.33, 1.3, M["grafite"], col, lados=32, rot=(math.pi / 2, 0, 0)))
        p(caixa(f"guia_cruzeta{s}", (s * 1.12, -3.1, 1.05), (0.08, 1.3, 0.06), M["aco"], col, chanfro=0.01))
    # rodas
    REF["rodas"] = []
    REF["rodas_peq"] = []
    for s in (-1, 1):
        for k, y in enumerate((-2.0, 0.0, 2.0)):
            r = roda(f"roda{s}{k}", 0.86, M, col)
            r.location = (s * 0.8, y, 0.86)
            r.parent = raiz
            REF["rodas"].append((r, s))
        for k, y in enumerate((-4.6, -3.7)):
            r = roda(f"rodinha{s}{k}", 0.44, M, col, raios=8, contrapeso=False)
            r.location = (s * 0.8, y, 0.44)
            r.parent = raiz
            REF["rodas_peq"].append((r, s))
        r = roda(f"roda_tras{s}", 0.5, M, col, raios=8, contrapeso=False)
        r.location = (s * 0.8, 4.0, 0.5)
        r.parent = raiz
        REF["rodas_peq"].append((r, s))
    # bielas (barra de acoplamento + biela principal)
    REF["bielas"] = []
    for s in (-1, 1):
        ac = caixa(f"barra{s}", (0, 0, 0), (0.06, 4.3, 0.12), M["aco"], col, chanfro=0.02)
        ac.parent = raiz
        bp = caixa(f"biela{s}", (0, 0, 0), (0.06, 2.9, 0.15), M["aco"], col, chanfro=0.02)
        bp.parent = raiz
        REF["bielas"].append((s, ac, bp))
    # tênder
    tender = bpy.data.objects.new(nome + "_tender", None)
    col.objects.link(tender)
    tender.parent = raiz
    tender.location = (0, 8.4, 0)
    caixa("tender_caixa", (0, 0, 2.45), (2.8, 5.6, 2.3), M["preto"], col).parent = tender
    caixa("tender_base", (0, 0, 1.15), (2.2, 6.0, 0.4), M["vermelho"], col).parent = tender
    carvao = caixa("tender_carvao", (0, -0.9, 3.65), (2.5, 3.4, 0.5), M["carvao"], col, chanfro=0.0)
    sub = carvao.modifiers.new("sub", "SUBSURF")
    sub.levels = 3
    sub.render_levels = 3
    tx = bpy.data.textures.new("carvao_tex", "VORONOI")
    tx.noise_scale = 0.18
    dp = carvao.modifiers.new("desloc", "DISPLACE")
    dp.texture = tx
    dp.strength = 0.25
    carvao.parent = tender
    for s in (-1, 1):
        for k, y in enumerate((-1.9, -0.7, 0.7, 1.9)):
            r = roda(f"roda_tender{s}{k}", 0.5, M, col, raios=8, contrapeso=False)
            r.location = (s * 0.8, y, 0.5)
            r.parent = tender
            REF["rodas_peq"].append((r, s))
    raiz.scale = (escala, escala, escala)
    REF["raiz"] = raiz
    REF["escala"] = escala
    REF["M"] = M
    return raiz


def pose_rodas(dist):
    """Gira as rodas para a distância percorrida (m, no tamanho do modelo) e posiciona as bielas."""
    ang = dist / 0.86
    for r, s in REF["rodas"]:
        r.rotation_euler = (ang, 0, 0)
    for r, s in REF["rodas_peq"]:
        raio = 0.44 if "rodinha" in r.name else 0.5
        r.rotation_euler = (dist / raio, 0, 0)
    rp = 0.4
    for s, ac, bp in REF["bielas"]:
        a = ang + (math.pi / 2 if s > 0 else 0.0)
        dy, dz = -rp * math.sin(a), rp * math.cos(a)
        ac.location = (s * 0.97, 0.0 + dy, 0.86 + dz)
        pino = Vector((s * 1.04, 0.0 + dy, 0.86 + dz))
        cz = 1.05
        dzp = pino.z - cz
        L = 2.9
        cy = pino.y - math.sqrt(max(0.0, L * L - dzp * dzp))
        cruz = Vector((s * 1.04, cy, cz))
        meio = (pino + cruz) / 2
        bp.location = meio
        bp.rotation_euler = (math.atan2(pino.z - cruz.z, pino.y - cruz.y), 0, 0)


def trilhos(y0, y1, col=None, x=0.0):
    col = col or colecao("trilhos")
    M = {}
    M["trilho"] = material("trilho", (0.45, 0.42, 0.4), 0.3, metal=1.0)
    M["dormente"] = ruido_rugosidade(material("dormente", (0.12, 0.08, 0.05), 0.85), escala=10, var=0.1, relevo=0.2, cor_var=0.3)
    M["brita"] = ruido_rugosidade(material("brita", (0.22, 0.21, 0.2), 0.9), escala=30, var=0.1, relevo=0.6, cor_var=0.4)
    comp = abs(y1 - y0)
    yc = (y0 + y1) / 2
    for s in (-1, 1):
        caixa("trilho", (x + s * 0.72, yc, 0.38), (0.07, comp, 0.15), M["trilho"], col, chanfro=0.01, seg=1)
    d = caixa("dormente", (x, y0, 0.22), (2.6, 0.24, 0.16), M["dormente"], col, chanfro=0.01, seg=1)
    arr = d.modifiers.new("arr", "ARRAY")
    arr.count = int(comp / 0.65)
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displacement = (0, 0.65 * (1 if y1 > y0 else -1), 0)
    bm = bmesh.new()
    pts = [(-2.6, 0.0), (-1.6, 0.25), (1.6, 0.25), (2.6, 0.0)]
    a = [bm.verts.new((x + px, y0, pz)) for px, pz in pts]
    b = [bm.verts.new((x + px, y1, pz)) for px, pz in pts]
    for i in range(3):
        bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    malha_bm("lastro", bm, col, M["brita"])
    return col


# ======================= canhões =======================
def canhao(nome, M, col):
    """Canhão de campanha estilo anos 1940 (genérico, sem marcas). Origem no chão, cano para -Y."""
    raiz = bpy.data.objects.new(nome, None)
    col.objects.link(raiz)

    def p(o, pai=raiz):
        o.parent = pai
        return o
    for s in (-1, 1):
        r = torno(f"{nome}_pneu{s}", [(0.5, -0.09), (0.66, -0.09), (0.7, -0.05), (0.7, 0.05), (0.66, 0.09), (0.5, 0.09)], M["borracha"], col, passos=40)
        r.rotation_euler = (0, math.pi / 2, 0)
        r.location = (s * 0.95, 0, 0.7)
        p(r)
        d = cilindro(f"{nome}_disco{s}", (s * 0.95, 0, 0.7), 0.52, 0.12, M["pintura"], col, lados=32, rot=(0, math.pi / 2, 0))
        p(d)
        p(cilindro(f"{nome}_cubo{s}", (s * 1.02, 0, 0.7), 0.13, 0.12, M["pintura"], col, lados=16, rot=(0, math.pi / 2, 0)))
        # pernas da conteira (abertas para trás)
        perna = caixa(f"{nome}_perna{s}", (s * 0.55, 1.6, 0.42), (0.18, 3.0, 0.22), M["pintura"], col,
                      rot=(math.radians(-9), 0, math.radians(-s * 12)), chanfro=0.03)
        p(perna)
        p(caixa(f"{nome}_pa{s}", (s * 0.9, 3.0, 0.12), (0.35, 0.12, 0.3), M["pintura"], col, chanfro=0.02))
    p(cilindro(f"{nome}_eixo", (0, 0, 0.7), 0.07, 1.9, M["pintura"], col, lados=16, rot=(0, math.pi / 2, 0)))
    p(caixa(f"{nome}_escudo", (0, -0.25, 1.35), (1.75, 0.04, 1.0), M["pintura"], col, rot=(math.radians(-10), 0, 0), chanfro=0.02))
    berco = bpy.data.objects.new(nome + "_berco", None)
    col.objects.link(berco)
    berco.parent = raiz
    berco.location = (0, 0.15, 1.05)
    berco.rotation_euler = (math.radians(24), 0, 0)
    p(caixa(f"{nome}_berco_caixa", (0, 0.1, 0), (0.34, 1.2, 0.3), M["pintura"], col, chanfro=0.03), berco)
    cano_pai = bpy.data.objects.new(nome + "_cano", None)
    col.objects.link(cano_pai)
    cano_pai.parent = berco
    p(cilindro(f"{nome}_luva", (0, -0.35, 0.05), 0.14, 1.1, M["pintura"], col, lados=24, rot=(math.pi / 2, 0, 0)), cano_pai)
    p(cilindro(f"{nome}_tubo", (0, -1.75, 0.05), 0.085, 2.6, M["pintura"], col, lados=24, rot=(math.pi / 2, 0, 0)), cano_pai)
    p(cilindro(f"{nome}_freio", (0, -3.1, 0.05), 0.13, 0.32, M["pintura"], col, lados=24, rot=(math.pi / 2, 0, 0)), cano_pai)
    boca = bpy.data.objects.new(nome + "_boca", None)
    col.objects.link(boca)
    boca.parent = cano_pai
    boca.location = (0, -3.3, 0.05)
    return raiz, berco, cano_pai, boca


def construir_canhoes(col_nome="canhoes"):
    col = colecao(col_nome)
    M = {"pintura": ruido_rugosidade(material("canhao_cinza_azul", (0.17, 0.21, 0.28), 0.55, metal=0.35), escala=5, var=0.15, relevo=0.04, cor_var=0.12),
         "borracha": material("borracha", (0.02, 0.02, 0.02), 0.8)}
    REF["canhoes"] = []
    for i in range(6):
        c = canhao(f"canhao{i}", M, col)
        REF["canhoes"].append(c)
    return col
