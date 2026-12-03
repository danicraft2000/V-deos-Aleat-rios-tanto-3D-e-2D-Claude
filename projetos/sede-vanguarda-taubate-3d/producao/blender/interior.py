"""Interior da sede (abaixo do nível da rua): fachada de vidro com esquadria preta no fim da escada, recepção
(porcelanato, balcão curvo com tampo de vidro, letras VANGUARDA de aço, placa de inauguração) e, de frente
para o balcão, a redação atrás da divisória de vidro com faixa vermelha e o adesivo PUXE."""
import bpy
import bmesh
import math
import numpy as np
from mathutils import Vector, Euler

from base import (Nos, novo_material, coord_mundo, ruido, mat_simples, mat_pintura, mat_metal, mat_vidro, mat_imagem,
                  mat_emissao, objeto_malha, malha_arrays, bm_caixa, bm_tubo, caixa, chanfro, plano_uv, texto3d,
                  colecao, VANGUARDA, FONTE_AG, _principled)

Z0, Z1 = -3.6, -0.6                      # piso e forro
RE = dict(x0=-16.0, x1=-8.2, y0=9.0, y1=17.5)      # recepção
RD = dict(x0=-8.2, x1=6.0, y0=9.5, y1=21.0)        # redação
VID = dict(x0=-14.1, x1=-11.2)                     # trecho envidraçado da fachada
PORTA = dict(x0=-13.15, x1=-12.15, z_topo=-1.3)    # porta de entrada (dobradiça em x0)
VIT = dict(y0=9.6, y1=12.9, z_topo=-1.0)           # divisória de vidro da redação (parede x = -8.2)
PRD = dict(y0=10.3, y1=11.3)                       # porta da redação (dobradiça em y1, abre para a recepção)
E = 0.05                                           # perfil da esquadria


# ------------------------------------------------------------------ materiais
def _mat_porcelanato(nome="Porcelanato", cor=(0.80, 0.78, 0.74), lado=0.6, rough=0.07):
    m, out = novo_material(nome)
    if out is None:
        return m
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    fx = n.math("FRACT", n.math("DIVIDE", n.o(sep, "X"), lado))
    fy = n.math("FRACT", n.math("DIVIDE", n.o(sep, "Y"), lado))
    jx = n.math("MINIMUM", fx, n.math("SUBTRACT", 1.0, fx))
    jy = n.math("MINIMUM", fy, n.math("SUBTRACT", 1.0, fy))
    junta = n.math("LESS_THAN", n.math("MINIMUM", jx, jy), 0.004)
    # cor de cada peça (ruído branco pelo índice da peça) + veios suaves
    ix = n.math("FLOOR", n.math("DIVIDE", n.o(sep, "X"), lado))
    iy = n.math("FLOOR", n.math("DIVIDE", n.o(sep, "Y"), lado))
    cid = n.no("ShaderNodeCombineXYZ", X=ix, Y=iy, Z=0.0)
    wn = n.no("ShaderNodeTexWhiteNoise", Vector=n.o(cid), _a={"noise_dimensions": "3D"})
    r = ruido(n, 2.2, 3.0, 0.6, pos)
    base = n.mix(n.math("MULTIPLY", n.o(wn, "Value"), 0.6), cor, tuple(c * 0.93 for c in cor))
    base = n.mix(n.math("MULTIPLY", n.o(r, "Fac"), 0.35), base, tuple(min(1, c * 1.04) for c in cor))
    base = n.mix(junta, base, (0.42, 0.41, 0.39))
    rr = n.math("ADD", rough, n.math("MULTIPLY", n.o(ruido(n, 6.0, 3.0, 0.6, pos), "Fac"), 0.05))
    rr = n.mix(junta, n.no("ShaderNodeCombineColor", Red=rr, Green=rr, Blue=rr).outputs[0], (0.7, 0.7, 0.7))
    sp = n.no("ShaderNodeSeparateColor", Color=rr)
    bp = n.no("ShaderNodeBump", Strength=0.4, Distance=0.002, Height=n.math("SUBTRACT", 1.0, junta))
    p = _principled(n, Base__Color=base, Roughness=n.o(sp, 0), Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_madeira():
    m, out = novo_material("Moldura madeira")
    if out is None:
        return m
    n = Nos(m.node_tree)
    tc = n.no("ShaderNodeTexCoord")
    wv = n.no("ShaderNodeTexWave", Vector=n.o(tc, "Object"), Scale=18.0, Distortion=6.0, Detail=3.0,
              _a={"wave_type": "BANDS", "bands_direction": "Z"})
    cor = n.mix(n.o(wv, "Fac"), (0.20, 0.09, 0.035), (0.36, 0.18, 0.07))
    p = _principled(n, Base__Color=cor, Roughness=0.38)
    n.i(p, "Coat Weight").default_value = 0.5
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_carpete():
    m, out = novo_material("Piso vinílico redação")
    if out is None:
        return m
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    # placas 0,5 m em sentidos alternados
    ix = n.math("FLOOR", n.math("DIVIDE", n.o(sep, "X"), 0.5))
    iy = n.math("FLOOR", n.math("DIVIDE", n.o(sep, "Y"), 0.5))
    alt = n.math("MODULO", n.math("ADD", ix, iy), 2.0)
    mp = n.no("ShaderNodeMapping", Vector=pos, Scale=(160.0, 6.0, 1.0))
    mp2 = n.no("ShaderNodeMapping", Vector=pos, Scale=(6.0, 160.0, 1.0))
    r1 = ruido(n, 1.0, 3.0, 0.7, n.o(mp))
    r2 = ruido(n, 1.0, 3.0, 0.7, n.o(mp2))
    fio = n.mix(alt, n.o(r1, "Fac"), n.o(r2, "Fac"))
    cor = n.mix(fio, (0.10, 0.105, 0.115), (0.19, 0.195, 0.21))
    bp = n.no("ShaderNodeBump", Strength=0.5, Distance=0.002, Height=fio)
    p = _principled(n, Base__Color=cor, Roughness=0.85, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def materiais(M):
    I = {}
    I["porcelanato"] = _mat_porcelanato()
    I["piso_rd"] = _mat_carpete()
    I["parede"] = mat_pintura("Parede interna", (0.86, 0.86, 0.84), rough=0.85, sujeira=0.1, z_sujeira=-3.1, bump=0.015,
                              var=0.02)
    I["parede_cinza"] = mat_pintura("Painel cinza recepção", (0.50, 0.51, 0.52), rough=0.75, sujeira=0.0, bump=0.01,
                                    var=0.02)
    I["forro"] = mat_pintura("Forro", (0.88, 0.88, 0.87), rough=0.92, sujeira=0.0, bump=0.008, var=0.01)
    I["rodape"] = mat_simples("Rodapé", (0.62, 0.61, 0.59), rough=0.25)
    I["painel_led"] = mat_emissao("Painel LED", (1.0, 0.96, 0.90), 9.0)
    I["painel_led"].cycles.emission_sampling = "FRONT"
    I["moldura_led"] = mat_simples("Moldura LED", (0.85, 0.85, 0.85), rough=0.4)
    I["madeira"] = _mat_madeira()
    I["placa"] = mat_imagem("Placa inauguração", "placa_inauguracao.png", rough=0.22, metal=0.5)
    I["balcao"] = mat_simples("Balcão laminado branco", (0.84, 0.84, 0.82), rough=0.3, coat=0.25)
    I["balcao_cinza"] = mat_simples("Balcão cinza", (0.30, 0.31, 0.32), rough=0.35)
    I["vidro_tampo"] = mat_vidro("Vidro tampo", (0.70, 0.86, 0.80), reflexo=1.1)
    I["vidro"] = M["vidro"]
    I["esquadria"] = M["esquadria"]
    I["letras"] = M["letras"]
    I["plastico"] = mat_simples("Plástico preto", (0.018, 0.018, 0.02), rough=0.32)
    I["mesa"] = mat_simples("Tampo de mesa", (0.82, 0.81, 0.78), rough=0.35)
    I["metal"] = mat_metal("Metal cinza", (0.40, 0.41, 0.43), rough=0.4)
    I["cadeira"] = mat_pintura("Tecido cadeira", (0.035, 0.035, 0.04), rough=0.95, sujeira=0.0, bump=0.25, var=0.1)
    I["vermelho"] = mat_simples("Faixa vermelha", (0.60, 0.015, 0.02), rough=0.35)
    I["puxe"] = mat_imagem("Adesivo PUXE", "puxe.png", rough=0.35)
    I["fosco"] = mat_simples("Adesivo jateado", (0.85, 0.87, 0.88), rough=0.6, alpha=0.85)
    I["telas"] = [mat_imagem(f"Tela redação {k}", f"tela_espelho_{k}.png", emissao=1.4) for k in range(4)]
    I["tvs"] = [mat_imagem(f"TV {k}", f"tv_{k}.png", emissao=1.6) for k in ("previsao", "barras", "v_vanguarda")]
    I["relogio"] = mat_imagem("Relógio de parede", "relogio_parede.png", rough=0.25)
    I["quadro"] = mat_imagem("Quadro de pauta", "quadro_pauta.png", rough=0.12)
    I["papel"] = mat_simples("Papel", (0.86, 0.86, 0.84), rough=0.7)
    I["extintor"] = mat_simples("Extintor", (0.55, 0.02, 0.02), rough=0.25, coat=0.5)
    I["vaso"] = mat_simples("Vaso cerâmica", (0.12, 0.12, 0.13), rough=0.3)
    I["porta_estudio"] = mat_simples("Porta acústica", (0.16, 0.17, 0.19), rough=0.45)
    I["no_ar"] = mat_emissao("Luminoso NO AR", (1.0, 0.07, 0.04), 9.0)
    I["mural"] = mat_imagem("Mural de cortiça", "mural_cortica.png", rough=0.8)
    I["plastico_cinza"] = mat_simples("Plástico cinza claro", (0.60, 0.61, 0.62), rough=0.38)
    I["arquivo"] = mat_simples("Arquivo de aço", (0.56, 0.57, 0.56), rough=0.32, coat=0.25)
    I["papelao"] = mat_simples("Papelão", (0.50, 0.37, 0.23), rough=0.8)
    I["galao"] = mat_vidro("Galão de água", tinta=(0.62, 0.80, 0.97), reflexo=1.2)
    I["pastas"] = [mat_simples(f"Pasta AZ {k}", c, rough=0.45, coat=0.3) for k, c in enumerate(
        ((0.025, 0.06, 0.22), (0.018, 0.018, 0.02), (0.32, 0.02, 0.03), (0.22, 0.23, 0.24), (0.02, 0.15, 0.08)))]
    return I


# ------------------------------------------------------------------ utilidades
def faixa_caminho(bm, pts, larg, z0, z1, desloc=0.0, mat=0):
    """Parede/tampo seguindo uma polilinha 2D (largura 'larg' centrada no caminho deslocado)."""
    P = [Vector((p[0], p[1], 0)) for p in pts]
    nrm = []
    for i in range(len(P)):
        a = P[max(0, i - 1)]
        b = P[min(len(P) - 1, i + 1)]
        d = (b - a).normalized()
        nrm.append(Vector((-d.y, d.x, 0)))
    ext, inn = [], []
    for p, nn in zip(P, nrm):
        ext.append(p + nn * (desloc + larg / 2))
        inn.append(p + nn * (desloc - larg / 2))
    vs = []
    for q in ext + inn:
        vs.append((bm.verts.new((q.x, q.y, z0)), bm.verts.new((q.x, q.y, z1))))
    n = len(P)
    fs = []
    for i in range(n - 1):
        e0, e1, i0, i1 = vs[i], vs[i + 1], vs[n + i], vs[n + i + 1]
        fs.append(bm.faces.new((e0[0], e1[0], e1[1], e0[1])))     # face externa
        fs.append(bm.faces.new((i1[0], i0[0], i0[1], i1[1])))     # face interna
        fs.append(bm.faces.new((e0[1], e1[1], i1[1], i0[1])))     # topo
        fs.append(bm.faces.new((i0[0], i1[0], e1[0], e0[0])))     # base
    fs.append(bm.faces.new((vs[0][0], vs[0][1], vs[n][1], vs[n][0])))
    fs.append(bm.faces.new((vs[n - 1][0], vs[2 * n - 1][0], vs[2 * n - 1][1], vs[n - 1][1])))
    for f in fs:
        f.material_index = mat
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def caminho_balcao():
    """Contorno do balcão da recepção: sai da parede, curva voltada para a porta e corre paralelo à parede."""
    pts = [(-16.0, 10.25), (-15.2, 10.25)]
    cx, cy, r = -15.2, 11.15, 0.9
    for k in range(1, 13):
        a = -math.pi / 2 + (math.pi / 2) * k / 12
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts += [(-14.3, 12.4), (-14.3, 13.9)]
    return pts


def painel_led(bm_luz, bm_mold, cx, cy, z, lado=0.6):
    """Moldura (caixa) + face emissora única voltada para baixo (amostragem só pela frente)."""
    bm_caixa(bm_mold, (cx, cy, z + 0.008), (lado + 0.04, lado + 0.04, 0.02))
    h = (lado - 0.02) / 2
    zz = z - 0.003
    vs = [bm_luz.verts.new((cx - h, cy - h, zz)), bm_luz.verts.new((cx - h, cy + h, zz)),
          bm_luz.verts.new((cx + h, cy + h, zz)), bm_luz.verts.new((cx + h, cy - h, zz))]
    bm_luz.faces.new(vs)          # normal para -z


# ------------------------------------------------------------------ fachada de vidro e porta de entrada
def fachada(I, col):
    y = RE["y0"]
    bm = bmesh.new()
    # paredes cheias dos dois lados do trecho envidraçado e viga acima do forro
    bm_caixa(bm, ((RE["x0"] - 0.24 + VID["x0"]) / 2, y - 0.075, (Z0 + 0.0) / 2), (VID["x0"] - RE["x0"] + 0.24, 0.15, -Z0))
    bm_caixa(bm, ((VID["x1"] + RE["x1"] + 0.24) / 2, y - 0.075, (Z0 + 0.0) / 2), (RE["x1"] + 0.24 - VID["x1"], 0.15, -Z0))
    bm_caixa(bm, ((VID["x0"] + VID["x1"]) / 2, y - 0.075, (Z1 + 0.0) / 2), (VID["x1"] - VID["x0"], 0.15, -Z1))
    objeto_malha("Fachada recepção", bm, [I["parede"]], col)
    # esquadria preta: montantes, travessas e marco
    bm = bmesh.new()
    xs = [VID["x0"], PORTA["x0"], PORTA["x1"], VID["x1"]]
    for x in xs:
        bm_caixa(bm, (x, y - 0.05, (Z0 + Z1) / 2), (E, 0.1, Z1 - Z0))
    for zz in (Z0 + E / 2, PORTA["z_topo"], Z1 - E / 2):
        bm_caixa(bm, ((VID["x0"] + VID["x1"]) / 2, y - 0.05, zz), (VID["x1"] - VID["x0"], 0.1, E))
    for (xa, xb) in ((VID["x0"], PORTA["x0"]), (PORTA["x1"], VID["x1"])):
        bm_caixa(bm, ((xa + xb) / 2, y - 0.05, Z0 + 1.15), (xb - xa, 0.1, E))
    # bandeira dividida acima da porta
    bm_caixa(bm, ((PORTA["x0"] + PORTA["x1"]) / 2, y - 0.05, (PORTA["z_topo"] + Z1) / 2), (E, 0.1, Z1 - PORTA["z_topo"]))
    objeto_malha("Esquadria fachada", bm, [I["esquadria"]], col)
    # vidros fixos
    bm = bmesh.new()
    for (xa, xb) in ((VID["x0"], PORTA["x0"]), (PORTA["x1"], VID["x1"])):
        bm_caixa(bm, ((xa + xb) / 2, y - 0.05, (Z0 + Z1) / 2), (xb - xa - E, 0.008, Z1 - Z0 - E))
    bm_caixa(bm, ((PORTA["x0"] + PORTA["x1"]) / 2, y - 0.05, (PORTA["z_topo"] + Z1) / 2),
             (PORTA["x1"] - PORTA["x0"] - E, 0.008, Z1 - PORTA["z_topo"] - E))
    objeto_malha("Vidros fachada", bm, [I["vidro"]], col)
    # folha da porta (pivô na dobradiça, abre para dentro)
    larg = PORTA["x1"] - PORTA["x0"] - E
    alt = PORTA["z_topo"] - Z0 - E
    bm = bmesh.new()
    for (cx_, cz_, lx, lz) in ((0.035, alt / 2, 0.07, alt), (larg - 0.035, alt / 2, 0.07, alt),
                               (larg / 2, 0.06, larg, 0.12), (larg / 2, alt - 0.035, larg, 0.07)):
        bm_caixa(bm, (cx_, 0, cz_), (lx, 0.06, lz))
    bm_caixa(bm, (larg - 0.1, -0.06, 1.05), (0.03, 0.03, 0.6))     # puxador
    bm_caixa(bm, (larg - 0.1, 0.06, 1.05), (0.03, 0.03, 0.6))
    porta = objeto_malha("Porta entrada", bm, [I["esquadria"]], col)
    bm = bmesh.new()
    bm_caixa(bm, (larg / 2, 0, alt / 2 + 0.03), (larg - 0.12, 0.008, alt - 0.18))
    vidro_p = objeto_malha("Porta entrada vidro", bm, [I["vidro"]], col)
    vidro_p.parent = porta
    porta.location = (PORTA["x0"] + E / 2, y - 0.05, Z0 + E / 2)
    return porta


# ------------------------------------------------------------------ recepção
def recepcao(I, col):
    x0, x1, y0, y1 = RE["x0"], RE["x1"], RE["y0"], RE["y1"]
    # piso, forro e paredes
    caixa("Piso recepção", (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, Z0 - 0.05), I["porcelanato"], col)
    caixa("Forro recepção", (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, Z1 + 0.05), I["forro"], col)
    bm = bmesh.new()
    t = 0.15
    bm_caixa(bm, (x0 - t / 2, (y0 + y1) / 2, (Z0 + Z1) / 2), (t, y1 - y0, Z1 - Z0))                  # esquerda
    # direita (x1): parede com o vão da divisória da redação
    bm_caixa(bm, (x1 + t / 2, (VIT["y1"] + y1) / 2, (Z0 + Z1) / 2), (t, y1 - VIT["y1"], Z1 - Z0))
    bm_caixa(bm, (x1 + t / 2, (y0 + VIT["y0"]) / 2, (Z0 + Z1) / 2), (t, VIT["y0"] - y0, Z1 - Z0))
    bm_caixa(bm, (x1 + t / 2, (VIT["y0"] + VIT["y1"]) / 2, (VIT["z_topo"] + Z1) / 2), (t, VIT["y1"] - VIT["y0"], Z1 - VIT["z_topo"]))
    # fundo (y1): parede com passagem para o corredor dos estúdios
    bm_caixa(bm, ((x0 + (-12.6)) / 2, y1 + t / 2, (Z0 + Z1) / 2), (-12.6 - x0, t, Z1 - Z0))
    bm_caixa(bm, ((-10.4 + x1) / 2, y1 + t / 2, (Z0 + Z1) / 2), (x1 + 0.15 - (-10.4), t, Z1 - Z0))
    bm_caixa(bm, (-11.5, y1 + t / 2, (-1.2 + Z1) / 2), (2.2, t, Z1 + 1.2))
    objeto_malha("Paredes recepção", bm, [I["parede"]], col)
    # corredor atrás da passagem (fecha a vista) com divisória de vidro e faixa vermelha
    caixa("Corredor piso", (2.4, 3.0, 0.1), (-11.5, y1 + 1.6, Z0 - 0.05), I["porcelanato"], col)
    caixa("Corredor fundo", (2.6, 0.15, Z1 - Z0), (-11.5, y1 + 3.1, (Z0 + Z1) / 2), I["parede"], col)
    caixa("Corredor lado", (0.15, 3.0, Z1 - Z0), (-12.7, y1 + 1.6, (Z0 + Z1) / 2), I["parede"], col)
    caixa("Corredor forro", (2.6, 3.2, 0.1), (-11.5, y1 + 1.6, Z1 + 0.05), I["forro"], col)
    caixa("Corredor lado 2", (0.1, 3.0, Z1 - Z0), (-10.3, y1 + 1.6, (Z0 + Z1) / 2), I["parede"], col)
    bm_l, bm_m = bmesh.new(), bmesh.new()
    painel_led(bm_l, bm_m, -11.5, y1 + 1.8, Z1, lado=0.5)
    objeto_malha("Corredor luz", bm_l, [I["painel_led"]], col)
    objeto_malha("Corredor moldura luz", bm_m, [I["moldura_led"]], col)
    # porta acústica do estúdio no fim do corredor, com o luminoso "NO AR" aceso
    yf = y1 + 3.1 - 0.075
    caixa("Porta estúdio batente", (1.14, 0.04, 2.16), (-11.5, yf - 0.02, Z0 + 1.08), I["esquadria"], col)
    caixa("Porta estúdio", (0.98, 0.06, 2.08), (-11.5, yf - 0.05, Z0 + 1.04), I["porta_estudio"], col, bevel=0.006)
    caixa("Porta estúdio barra", (0.62, 0.05, 0.04), (-11.5, yf - 0.11, Z0 + 1.0), I["metal"], col, bevel=0.01)
    caixa("Luminoso NO AR caixa", (0.52, 0.09, 0.18), (-11.5, yf - 0.045, Z0 + 2.42), I["esquadria"], col, bevel=0.006)
    txt = texto3d("Luminoso NO AR", "NO AR", 0.105, 0.002, [I["no_ar"]], col, alinhar="CENTER", espaco=1.1)
    txt.rotation_euler = (math.pi / 2, 0, 0)
    txt.location = (-11.5, yf - 0.091, Z0 + 2.42 - 0.038)
    # rodapé
    bm = bmesh.new()
    for (cx_, cy_, lx, ly) in [(x0 + 0.005, (y0 + y1) / 2, 0.01, y1 - y0), ((x0 + -12.6) / 2, y1 - 0.005, -12.6 - x0, 0.01),
                               ((-10.4 + x1) / 2, y1 - 0.005, x1 - (-10.4), 0.01),
                               (x1 - 0.005, (VIT["y1"] + y1) / 2, 0.01, y1 - VIT["y1"])]:
        bm_caixa(bm, (cx_, cy_, Z0 + 0.05), (lx, ly, 0.1))
    objeto_malha("Rodapé recepção", bm, [I["rodape"]], col)

    # painel cinza e letras VANGUARDA na parede esquerda (atrás do balcão)
    caixa("Painel cinza", (0.03, 5.2, 1.55), (x0 + 0.015, 12.6, Z1 - 0.15 - 0.775), I["parede_cinza"], col)
    let = texto3d("Letras recepção", VANGUARDA, 1.0, 0.02, [I["letras"]], col, bevel=0.003)
    alt_cap = max(v.co.y for v in let.data.vertices) - min(v.co.y for v in let.data.vertices)
    larg = max(v.co.x for v in let.data.vertices) - min(v.co.x for v in let.data.vertices)
    s = 0.40 / alt_cap
    let.scale = (s, s, 1.0)
    let.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    let.location = (x0 + 0.03 + 0.045, 12.6, -1.62)
    print(f"[interior] letras da recepção: {larg * s:.2f} m de largura")

    # balcão curvo com tampo de vidro
    pts = caminho_balcao()
    bm = bmesh.new()
    faixa_caminho(bm, pts, 0.06, Z0 + 0.12, Z0 + 1.08, mat=0)
    faixa_caminho(bm, pts, 0.05, Z0 + 0.0, Z0 + 0.12, desloc=0.04, mat=1)           # rodapé recuado
    faixa_caminho(bm, pts, 0.55, Z0 + 0.72, Z0 + 0.75, desloc=0.32, mat=0)          # mesa de trabalho
    faixa_caminho(bm, pts, 0.24, Z0 + 1.06, Z0 + 1.08, desloc=0.06, mat=1)          # base cinza do tampo
    objeto_malha("Balcão", bm, [I["balcao"], I["balcao_cinza"]], col)
    bm = bmesh.new()
    faixa_caminho(bm, pts, 0.36, Z0 + 1.09, Z0 + 1.105, desloc=0.0)
    objeto_malha("Balcão tampo de vidro", bm, [I["vidro_tampo"]], col)
    bm = bmesh.new()
    for k in range(2, len(pts) - 1, 3):
        p = Vector(pts[k] + (0,))
        bm_tubo(bm, Vector((p.x, p.y, Z0 + 1.08)), Vector((p.x, p.y, Z0 + 1.09)), 0.02, lados=10)
    objeto_malha("Balcão botões", bm, [I["metal"]], col)
    # monitor, teclado e telefone sobre a mesa do balcão
    monitor(I, col, (-14.6, 12.9, Z0 + 0.75), math.radians(-90), I["telas"][1], "Monitor recepção", larg=0.52)
    caixa("Teclado recepção", (0.15, 0.44, 0.02), (-14.82, 12.85, Z0 + 0.76), I["plastico"], col, bevel=0.004)
    caixa("Telefone", (0.18, 0.2, 0.06), (-14.75, 11.75, Z0 + 0.78), I["plastico"], col, bevel=0.01)
    cadeira(I, col, (-15.45, 12.9, Z0), math.radians(90))

    # placa de inauguração na parede direita (moldura de madeira)
    w, h = 0.84, 0.6
    plano_uv("Placa inauguração", w, h, (x1 - 0.028, 14.7, Z0 + 1.55), (0, 0, -math.pi / 2), [I["placa"]], col)
    bm = bmesh.new()
    mf = 0.06
    for (cy_, cz_, ly, lz) in [(14.7, Z0 + 1.55 + h / 2 + mf / 2, w + 2 * mf, mf), (14.7, Z0 + 1.55 - h / 2 - mf / 2, w + 2 * mf, mf),
                               (14.7 - w / 2 - mf / 2, Z0 + 1.55, mf, h), (14.7 + w / 2 + mf / 2, Z0 + 1.55, mf, h)]:
        bm_caixa(bm, (x1 - 0.025, cy_, cz_), (0.05, ly, lz))
    ob = objeto_malha("Moldura placa", bm, [I["madeira"]], col)
    chanfro(ob, 0.008, 2)
    # extintor e sinalização perto da porta da redação
    bm = bmesh.new()
    bm_tubo(bm, (x1 - 0.12, 13.6, Z0 + 0.25), (x1 - 0.12, 13.6, Z0 + 0.82), 0.085, lados=16)
    objeto_malha("Extintor", bm, [I["extintor"]], col)
    caixa("Placa extintor", (0.01, 0.2, 0.28), (x1 - 0.008, 13.6, Z0 + 1.35), I["vermelho"], col)
    # vasos com plantas nos cantos
    import vegetacao
    V = vegetacao.materiais()
    for k, (vx, vy) in enumerate(((x0 + 0.45, y1 - 0.45), (x1 - 0.45, y1 - 0.45))):
        bm = bmesh.new()
        bm_tubo(bm, (vx, vy, Z0), (vx, vy, Z0 + 0.55), 0.22, 0.26, lados=20)
        objeto_malha(f"Vaso recepção {k}", bm, [I["vaso"]], col)
        vegetacao.arbusto(f"Planta recepção {k}", (vx, vy, Z0 + 0.5), 0.42, 0.9, V, col, seed=300 + k, densidade=700,
                          tam=0.09)
    # ar-condicionado split na parede do fundo
    caixa("Split recepção", (1.0, 0.22, 0.3), (-14.3, y1 - 0.11, Z1 - 0.45), I["balcao"], col, bevel=0.04)
    caixa("Split grade", (0.9, 0.01, 0.06), (-14.3, y1 - 0.225, Z1 - 0.56), I["plastico"], col)

    # forro: painéis de LED
    bm_l, bm_m = bmesh.new(), bmesh.new()
    for cx_ in (-14.4, -12.1, -9.8):
        for cy_ in (10.6, 13.0, 15.4):
            painel_led(bm_l, bm_m, cx_, cy_, Z1)
    objeto_malha("Luzes recepção", bm_l, [I["painel_led"]], col)
    objeto_malha("Molduras luzes recepção", bm_m, [I["moldura_led"]], col)


# ------------------------------------------------------------------ divisória da redação (de frente para o balcão)
def divisoria_redacao(I, col):
    x = RE["x1"] + 0.075
    bm = bmesh.new()
    ys = [VIT["y0"], PRD["y0"], PRD["y1"], VIT["y1"]]
    for yy in ys:
        bm_caixa(bm, (x, yy, (Z0 + VIT["z_topo"]) / 2), (0.1, E, VIT["z_topo"] - Z0))
    for zz in (Z0 + E / 2, VIT["z_topo"] - E / 2):
        bm_caixa(bm, (x, (VIT["y0"] + VIT["y1"]) / 2, zz), (0.1, VIT["y1"] - VIT["y0"], E))
    bm_caixa(bm, (x, (PRD["y0"] + PRD["y1"]) / 2, -1.45), (0.1, PRD["y1"] - PRD["y0"], E))
    objeto_malha("Esquadria redação", bm, [I["esquadria"]], col)
    bm = bmesh.new()
    for (ya, yb) in ((VIT["y0"], PRD["y0"]), (PRD["y1"], VIT["y1"])):
        bm_caixa(bm, (x, (ya + yb) / 2, (Z0 + VIT["z_topo"]) / 2), (0.008, yb - ya - E, VIT["z_topo"] - Z0 - E))
    bm_caixa(bm, (x, (PRD["y0"] + PRD["y1"]) / 2, (-1.45 + VIT["z_topo"]) / 2), (0.008, PRD["y1"] - PRD["y0"] - E,
                                                                                VIT["z_topo"] + 1.45 - E))
    objeto_malha("Vidros redação", bm, [I["vidro"]], col)
    # faixa vermelha nos vidros fixos (dos dois lados)
    bm = bmesh.new()
    for (ya, yb) in ((VIT["y0"], PRD["y0"]), (PRD["y1"], VIT["y1"])):
        for s in (-1, 1):
            bm_caixa(bm, (x + s * 0.0055, (ya + yb) / 2, Z0 + 1.05), (0.002, yb - ya - E, 0.10))
    objeto_malha("Faixa vermelha redação", bm, [I["vermelho"]], col)
    # "REDAÇÃO" jateado acima da porta
    txt = texto3d("Texto REDAÇÃO", "REDAÇÃO", 0.16, 0.0015, [I["fosco"]], col, alinhar="CENTER", espaco=1.15)
    txt.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    txt.location = (x - 0.006, (PRD["y0"] + PRD["y1"]) / 2, -1.30)
    # folha da porta (pivô na dobradiça y1; abre para a recepção)
    larg = PRD["y1"] - PRD["y0"] - E
    alt = -1.45 - Z0 - E
    bm = bmesh.new()
    for (cy_, cz_, ly, lz) in ((-0.035, alt / 2, 0.07, alt), (-larg + 0.035, alt / 2, 0.07, alt),
                               (-larg / 2, 0.06, larg, 0.12), (-larg / 2, alt - 0.035, larg, 0.07)):
        bm_caixa(bm, (0, cy_, cz_), (0.06, ly, lz))
    # puxador em U preto (dos dois lados)
    for s in (-1, 1):
        bm_caixa(bm, (s * 0.075, -larg + 0.12, 1.05), (0.025, 0.025, 0.55))
        for dz in (0.79, 1.31):
            bm_caixa(bm, (s * 0.045, -larg + 0.12, dz), (0.06, 0.02, 0.02))
    porta = objeto_malha("Porta redação", bm, [I["esquadria"]], col)
    bm = bmesh.new()
    bm_caixa(bm, (0, -larg / 2, alt / 2 + 0.03), (0.008, larg - 0.12, alt - 0.18))
    objeto_malha("Porta redação vidro", bm, [I["vidro"]], col).parent = porta
    bm = bmesh.new()
    for s in (-1, 1):
        bm_caixa(bm, (s * 0.0055, -larg / 2, 1.05 - Z0 * 0 + 0.0), (0.002, larg - 0.12, 0.10))
    objeto_malha("Porta redação faixa", bm, [I["vermelho"]], col).parent = porta
    puxe = plano_uv("Adesivo PUXE", 0.24, 0.10, (-0.0065, -larg + 0.3, 1.3), (0, 0, -math.pi / 2), [I["puxe"]], col)
    puxe.parent = porta
    porta.location = (x, PRD["y1"] - E / 2, Z0 + E / 2)
    return porta


# ------------------------------------------------------------------ móveis
def cadeira(I, col, pos, giro, nome="Cadeira"):
    proto = bpy.data.objects.get("Proto cadeira")
    if proto is None:
        bm = bmesh.new()
        for k in range(5):
            a = 2 * math.pi * k / 5
            p = Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0.06))
            bm_tubo(bm, Vector((0, 0, 0.09)), p, 0.02, 0.016, lados=6)
            bm_tubo(bm, p + Vector((0, 0, -0.03)), p + Vector((0, 0, -0.065)), 0.028, lados=8)
        bm_tubo(bm, (0, 0, 0.08), (0, 0, 0.42), 0.028, lados=10)
        objeto_malha("Proto cadeira metal", bm, [I["metal"]], None)
        bm = bmesh.new()
        bm_caixa(bm, (0, 0, 0.47), (0.48, 0.48, 0.08))
        bm_caixa(bm, (0.0, 0.25, 0.80), (0.44, 0.06, 0.55))
        bm_caixa(bm, (0.0, 0.2, 0.5), (0.06, 0.12, 0.06))
        for s in (-1, 1):
            bm_caixa(bm, (s * 0.25, 0.02, 0.66), (0.04, 0.3, 0.03))
            bm_caixa(bm, (s * 0.25, 0.02, 0.57), (0.03, 0.03, 0.18))
        proto = objeto_malha("Proto cadeira", bm, [I["cadeira"]], None)
        chanfro(proto, 0.02, 2)
        bpy.data.objects["Proto cadeira metal"].parent = proto
        for ob in (proto, bpy.data.objects["Proto cadeira metal"]):
            bpy.context.scene.collection.objects.unlink(ob)
    c = proto.copy()
    c.name = nome
    c.location = pos
    c.rotation_euler = (0, 0, giro)
    col.objects.link(c)
    m = bpy.data.objects["Proto cadeira metal"].copy()
    m.parent = c
    col.objects.link(m)
    return c


def monitor(I, col, pos, giro, tela_mat, nome="Monitor", larg=0.55):
    alt = larg * 0.625
    raiz = bpy.data.objects.new(nome, None)
    raiz.location = pos
    raiz.rotation_euler = (0, 0, giro)
    col.objects.link(raiz)
    bm = bmesh.new()
    bm_caixa(bm, (0, 0.08, 0.01), (0.22, 0.18, 0.02))
    bm_caixa(bm, (0, 0.1, 0.2), (0.05, 0.03, 0.36))
    bm_caixa(bm, (0, 0.04, 0.12 + alt / 2), (larg + 0.02, 0.035, alt + 0.02))
    ob = objeto_malha(nome + " corpo", bm, [I["plastico"]], col)
    ob.parent = raiz
    tela = plano_uv(nome + " tela", larg, alt, (0, 0.021, 0.12 + alt / 2), (0, 0, 0), [tela_mat], col)
    tela.parent = raiz
    return raiz


def mesa(I, col, cx, cy, giro, telas, idx, nome):
    """Posição de trabalho: tampo, pés, gaveteiro, dois monitores, teclado, mouse e cadeira."""
    raiz = bpy.data.objects.new(nome, None)
    raiz.location = (cx, cy, Z0)
    raiz.rotation_euler = (0, 0, giro)
    col.objects.link(raiz)
    bm = bmesh.new()
    bm_caixa(bm, (0, 0, 0.735), (1.4, 0.75, 0.03))
    objeto_malha(nome + " tampo", bm, [I["mesa"]], col).parent = raiz
    bm = bmesh.new()
    for sx in (-0.66, 0.66):
        bm_caixa(bm, (sx, 0, 0.36), (0.05, 0.65, 0.72))
    bm_caixa(bm, (0, 0.33, 0.45), (1.3, 0.02, 0.4))
    objeto_malha(nome + " estrutura", bm, [I["metal"]], col).parent = raiz
    caixa(nome + " gaveteiro", (0.4, 0.5, 0.58), (0.4, -0.05, 0.29), I["mesa"], col, bevel=0.005).parent = raiz
    for k, dx in enumerate((-0.3, 0.3)):
        mon = monitor(I, col, (dx, 0.12, 0.75), math.radians(12 if dx < 0 else -12), telas[(idx + k) % len(telas)],
                      f"{nome} monitor {k}", larg=0.5)
        mon.parent = raiz
    caixa(nome + " teclado", (0.44, 0.14, 0.02), (0, -0.15, 0.76), I["plastico"], col, bevel=0.004).parent = raiz
    caixa(nome + " mouse", (0.06, 0.1, 0.03), (0.33, -0.15, 0.765), I["plastico"], col, bevel=0.012).parent = raiz
    caixa(nome + " papéis", (0.21, 0.3, 0.012), (-0.5, -0.12, 0.756), I["papel"], col).parent = raiz
    cad = cadeira(I, col, (0.05, -0.62, 0), math.radians(180 + (idx * 37) % 40 - 20), nome + " cadeira")
    cad.parent = raiz
    return raiz


# ------------------------------------------------------------------ redação
def redacao(I, col):
    x0, x1, y0, y1 = RD["x0"], RD["x1"], RD["y0"], RD["y1"]
    caixa("Piso redação", (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, Z0 - 0.05), I["piso_rd"], col)
    caixa("Forro redação", (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, Z1 + 0.05), I["forro"], col)
    bm = bmesh.new()
    t = 0.15
    bm_caixa(bm, (x1 + t / 2, (y0 + y1) / 2, (Z0 + Z1) / 2), (t, y1 - y0 + 2 * t, Z1 - Z0))
    bm_caixa(bm, ((x0 + x1) / 2, y0 - t / 2, (Z0 + Z1) / 2), (x1 - x0, t, Z1 - Z0))
    bm_caixa(bm, ((x0 + x1) / 2, y1 + t / 2, (Z0 + Z1) / 2), (x1 - x0, t, Z1 - Z0))
    bm_caixa(bm, (x0 + t / 2 + 0.0, (RE["y1"] + y1) / 2, (Z0 + Z1) / 2), (t, y1 - RE["y1"], Z1 - Z0))
    objeto_malha("Paredes redação", bm, [I["parede"]], col)
    # mesas em ilhas (duas fileiras de ilhas, posições frente a frente)
    k = 0
    for ilha_x in (-4.6, 1.6):
        for ilha_y in (13.4, 17.4):
            for lado in (-1, 1):
                for j in range(3):
                    cx = ilha_x + (j - 1) * 1.42
                    cy = ilha_y + lado * 0.385
                    mesa(I, col, cx, cy, 0.0 if lado < 0 else math.pi, I["telas"], k, f"Mesa {k}")
                    k += 1
            # divisória baixa entre as fileiras da ilha
            caixa(f"Divisória ilha {ilha_x} {ilha_y}", (4.3, 0.03, 0.35), (ilha_x, ilha_y, Z0 + 0.92), I["parede_cinza"], col)
    # TVs na parede do fundo, relógio e quadro de pauta
    yv = y1 - 0.02
    for i, (cx, mt) in enumerate(((-4.2, I["tvs"][0]), (-2.4, I["tvs"][2]), (-0.6, I["tvs"][1]), (1.2, I["tvs"][0]))):
        caixa(f"TV redação {i} corpo", (1.32, 0.06, 0.76), (cx, yv - 0.03, -1.75), I["plastico"], col, bevel=0.006)
        plano_uv(f"TV redação {i} tela", 1.26, 0.71, (cx, yv - 0.061, -1.75), (0, 0, 0), [mt], col)
    relogio = bpy.data.meshes.new("Relógio")
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=0.2)
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x / 0.4 + 0.5, l.vert.co.y / 0.4 + 0.5)
    bm.to_mesh(relogio)
    bm.free()
    ob = bpy.data.objects.new("Relógio redação", relogio)
    relogio.materials.append(I["relogio"])
    ob.location = (3.2, yv - 0.02, -1.55)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    col.objects.link(ob)
    bm = bmesh.new()
    bm_tubo(bm, (0, 0, -0.02), (0, 0, 0.02), 0.215, lados=48)
    aro = objeto_malha("Relógio aro", bm, [I["plastico"]], col)
    aro.location = (3.2, yv - 0.01, -1.55)
    aro.rotation_euler = (math.pi / 2, 0, 0)
    plano_uv("Quadro de pauta", 2.0, 1.25, (x1 - 0.02, 15.5, -2.0), (0, 0, -math.pi / 2), [I["quadro"]], col)
    caixa("Quadro moldura", (0.03, 2.06, 1.31), (x1 - 0.012, 15.5, -2.0), I["metal"], col)
    # forro com painéis de LED
    bm_l, bm_m = bmesh.new(), bmesh.new()
    for cx_ in np.arange(x0 + 1.4, x1 - 0.8, 2.4):
        for cy_ in np.arange(y0 + 1.2, y1 - 0.6, 2.4):
            painel_led(bm_l, bm_m, cx_, cy_, Z1)
    objeto_malha("Luzes redação", bm_l, [I["painel_led"]], col)
    objeto_malha("Molduras luzes redação", bm_m, [I["moldura_led"]], col)


def parede_frente_redacao(I, col):
    """Parede y0 da redação (à direita de quem entra pela porta): armário baixo com pastas AZ, impressora e resmas,
    mural de cortiça, arquivo de aço de 4 gavetas, bebedouro de galão e ar-condicionado split."""
    yp = RD["y0"]
    # armário baixo (4 m) com portas, puxadores e rodapé recuado
    xa0, xa1, prof, alt = -7.70, -3.70, 0.45, 0.74
    cxa = (xa0 + xa1) / 2
    caixa("Armário redação corpo", (xa1 - xa0 - 0.02, prof - 0.03, alt - 0.09), (cxa, yp + (prof - 0.03) / 2,
          Z0 + 0.06 + (alt - 0.09) / 2), I["mesa"], col)
    caixa("Armário redação rodapé", (xa1 - xa0 - 0.06, prof - 0.08, 0.06), (cxa, yp + (prof - 0.08) / 2, Z0 + 0.03),
          I["plastico"], col)
    caixa("Armário redação tampo", (xa1 - xa0, prof, 0.03), (cxa, yp + prof / 2, Z0 + alt - 0.015), I["mesa"], col,
          bevel=0.004)
    bm, bmp = bmesh.new(), bmesh.new()
    n_portas = 10
    lp = (xa1 - xa0 - 0.02) / n_portas
    for i in range(n_portas):
        cx = xa0 + 0.01 + lp * (i + 0.5)
        bm_caixa(bm, (cx, yp + prof - 0.03 + 0.009, Z0 + 0.06 + (alt - 0.09) / 2), (lp - 0.006, 0.018, alt - 0.10))
        lado = 1 if i % 2 == 0 else -1
        bm_caixa(bmp, (cx + lado * (lp / 2 - 0.05), yp + prof - 0.03 + 0.03, Z0 + alt - 0.16), (0.012, 0.02, 0.12))
    ob = objeto_malha("Armário redação portas", bm, [I["mesa"]], col)
    chanfro(ob, 0.003, 1)
    objeto_malha("Armário redação puxadores", bmp, [I["metal"]], col)
    zt = Z0 + alt
    # pastas AZ em pé, lombada para a sala; a da ponta de cada grupo tomba e se apoia na vizinha
    bm, bme = bmesh.new(), bmesh.new()
    rng = np.random.default_rng(12)
    wp, passo, yc = 0.072, 0.078, yp + 0.03 + 0.14
    for (x_ini, n, lado) in ((-7.58, 11, 1), (-5.02, 7, -1)):
        for i in range(n - 1):
            mat = int(rng.integers(0, len(I["pastas"])))
            h = 0.32 if rng.random() > 0.25 else 0.285
            cx = x_ini + i * passo
            bm_caixa(bm, (cx, yc, zt + h / 2), (wp, 0.28, h), mat=mat)
            bm_caixa(bme, (cx, yp + 0.03 + 0.281, zt + h - 0.10), (0.05, 0.003, 0.085))
            bm_tubo(bme, (cx, yp + 0.03 + 0.279, zt + h * 0.42), (cx, yp + 0.03 + 0.283, zt + h * 0.42), 0.014,
                    lados=12)
        # pasta tombada: canto de baixo afastado h*sen(t) da face da vizinha, topo encostado nela
        h, t = 0.32, math.radians(16)
        face = x_ini + (n - 2) * passo + wp / 2 if lado > 0 else x_ini - wp / 2
        canto = face + lado * h * math.sin(t)
        cx = canto + lado * (wp / 2) * math.cos(t) - lado * (h / 2) * math.sin(t)
        cz = zt + (wp / 2) * math.sin(t) + (h / 2) * math.cos(t)
        bm_caixa(bm, (cx, yc, cz), (wp, 0.28, h), rot=Euler((0, -lado * t, 0)),
                 mat=int(rng.integers(0, len(I["pastas"]))))
    ob = objeto_malha("Pastas AZ", bm, I["pastas"], col)
    chanfro(ob, 0.004, 1)
    objeto_malha("Etiquetas pastas", bme, [I["papel"]], col)
    # impressora a laser com papel na bandeja de saída
    xi = -6.35
    caixa("Impressora corpo", (0.40, 0.36, 0.22), (xi, yp + 0.05 + 0.18, zt + 0.11), I["plastico_cinza"], col,
          bevel=0.012)
    caixa("Impressora tampa", (0.30, 0.20, 0.02), (xi - 0.02, yp + 0.05 + 0.15, zt + 0.225), I["plastico"], col,
          bevel=0.006)
    caixa("Impressora painel", (0.08, 0.06, 0.012), (xi + 0.14, yp + 0.05 + 0.30, zt + 0.222), I["plastico"], col)
    caixa("Impressora bandeja", (0.32, 0.06, 0.05), (xi, yp + 0.05 + 0.375, zt + 0.04), I["plastico_cinza"], col,
          bevel=0.006)
    caixa("Impressora papel", (0.21, 0.24, 0.012), (xi - 0.02, yp + 0.05 + 0.16, zt + 0.242), I["papel"], col)
    # resmas e jornais
    caixa("Caixa de papel", (0.30, 0.22, 0.25), (-4.10, yp + 0.14, zt + 0.125), I["papelao"], col, bevel=0.006)
    for k in range(5):
        caixa(f"Jornais {k}", (0.30, 0.38, 0.012), (-4.50 + 0.006 * (k % 2), yp + 0.22 + 0.004 * k, zt + 0.006 + 0.012 * k),
              I["papel"], col)
    # mural de cortiça com moldura de alumínio
    cxm, czm, wm, hm = -5.70, Z0 + 1.72, 1.8, 1.0
    plano_uv("Mural cortiça", wm, hm, (cxm, yp + 0.021, czm), (0, 0, math.pi), [I["mural"]], col)
    caixa("Mural fundo", (wm, 0.018, hm), (cxm, yp + 0.009, czm), I["papelao"], col)
    bm = bmesh.new()
    mf = 0.03
    for (cx_, cz_, lx, lz) in ((cxm, czm + hm / 2 + mf / 2, wm + 2 * mf, mf), (cxm, czm - hm / 2 - mf / 2, wm + 2 * mf, mf),
                               (cxm - wm / 2 - mf / 2, czm, mf, hm), (cxm + wm / 2 + mf / 2, czm, mf, hm)):
        bm_caixa(bm, (cx_, yp + 0.016, cz_), (lx, 0.032, lz))
    ob = objeto_malha("Mural moldura", bm, [I["metal"]], col)
    chanfro(ob, 0.004, 1)
    # arquivo de aço de 4 gavetas
    xq, lq, pq, hq = -3.20, 0.47, 0.62, 1.33
    caixa("Arquivo corpo", (lq, pq - 0.02, hq), (xq, yp + (pq - 0.02) / 2, Z0 + hq / 2), I["arquivo"], col, bevel=0.006)
    bm, bmd = bmesh.new(), bmesh.new()
    for g in range(4):
        zg = Z0 + 0.05 + (hq - 0.08) / 4 * (g + 0.5)
        bm_caixa(bm, (xq, yp + pq - 0.02 + 0.008, zg), (lq - 0.03, 0.016, (hq - 0.08) / 4 - 0.012))
        bm_caixa(bmd, (xq, yp + pq + 0.004, zg + 0.04), (0.17, 0.03, 0.025))
        bm_caixa(bmd, (xq, yp + pq - 0.002, zg + 0.10), (0.08, 0.004, 0.045))
    ob = objeto_malha("Arquivo gavetas", bm, [I["arquivo"]], col)
    chanfro(ob, 0.004, 1)
    objeto_malha("Arquivo puxadores", bmd, [I["metal"]], col)
    # bebedouro com galão de 20 L
    xb, yb = -2.45, yp + 0.22
    caixa("Bebedouro corpo", (0.31, 0.31, 0.95), (xb, yb, Z0 + 0.475), I["balcao"], col, bevel=0.02)
    caixa("Bebedouro nicho", (0.24, 0.02, 0.22), (xb, yb + 0.15, Z0 + 0.72), I["plastico_cinza"], col)
    caixa("Bebedouro bandeja", (0.22, 0.06, 0.02), (xb, yb + 0.18, Z0 + 0.62), I["plastico"], col)
    for k, (dx, mt) in enumerate(((-0.05, I["pastas"][0]), (0.05, I["vermelho"]))):
        caixa(f"Bebedouro torneira {k}", (0.035, 0.05, 0.035), (xb + dx, yb + 0.175, Z0 + 0.80), mt, col, bevel=0.008)
    bm = bmesh.new()
    zb = Z0 + 0.95
    perfil = ((0.045, 0.0), (0.045, 0.06), (0.13, 0.13), (0.135, 0.16), (0.135, 0.44), (0.125, 0.47), (0.06, 0.49))
    for (r0, z0_), (r1, z1_) in zip(perfil[:-1], perfil[1:]):
        bm_tubo(bm, (xb, yb, zb + z0_), (xb, yb, zb + z1_ + 1e-4), r0, r1, lados=32, tampa=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    ob = objeto_malha("Galão", bm, [I["galao"]], col)
    for f in ob.data.polygons:
        f.use_smooth = True
    # ar-condicionado split no alto da parede
    caixa("Split redação", (1.0, 0.22, 0.3), (-0.9, yp + 0.11, Z1 - 0.45), I["balcao"], col, bevel=0.04)
    caixa("Split redação grade", (0.9, 0.01, 0.06), (-0.9, yp + 0.225, Z1 - 0.56), I["plastico"], col)


def construir(sc, M):
    col = colecao("INTERIOR")
    I = materiais(M)
    porta = fachada(I, col)
    recepcao(I, col)
    porta_rd = divisoria_redacao(I, col)
    redacao(I, col)
    parede_frente_redacao(I, col)
    return dict(I=I, porta=porta, porta_rd=porta_rd)
