"""Exterior da sede: rua, calçada, muro com os 3 portões e as aletas arco-íris, bloco com a placa VANGUARDA,
torre de treliça laranja e branca, prédio, escada de entrada, postes, fiação, vizinhança e céu de meio-dia."""
import bpy
import bmesh
import math
import random
import numpy as np
from mathutils import Vector, Matrix, Euler

from base import (Nos, novo_material, coord_mundo, ruido, mat_simples, mat_pintura, mat_arco_iris, mat_metal,
                  mat_vidro, mat_imagem, mat_emissao, objeto_malha, malha_arrays, bm_caixa, bm_tubo, bm_cantoneira,
                  bm_prisma, caixa, chanfro, plano_uv, curva, curvas_multiplas, catenaria, texto3d, instanciar,
                  colecao, VANGUARDA, _principled)

R = random.Random(55)

# ------------------------------------------------------------------ medidas principais
H_MURO = 3.0          # altura do muro
T_MURO = 0.30         # espessura
CHANFRO = 0.18        # chanfro da aleta arco-íris
X_MURO_INI, X_MURO_FIM = -40.0, 18.0
CURVA_C, CURVA_R = (18.0, 4.0), 4.0
Y_MEIO_FIO = -8.0
# portões: x0 = batente reto (esquerda); x1b/x1t = batente inclinado (direita) embaixo/em cima
PORTOES = [
    dict(nome="A", x0=-31.0, x1b=-26.6, x1t=-25.3),
    dict(nome="B", x0=-13.6, x1b=-11.7, x1t=-10.5),
    dict(nome="C", x0=10.4, x1b=13.6, x1t=14.9),
]
BLOCO = dict(x0=-4.75, x1=8.75, y0=1.0, y1=9.8, z1=6.2)
TORRE = dict(cx=2.0, cy=5.4, z0=6.2, z_afunila=46.0, z_topo=68.0, h0=3.8, h1=0.9, h_mastro=0.72)
ESCADA = dict(x0=-13.45, x1=-11.85, y_topo=0.9, y_base=6.3, z_base=-3.6, y_porta=9.0)
# pátio rebaixado (inglês) em frente à fachada de vidro da recepção
PATIO = dict(x0=-16.0, x1=-8.2, y0=6.3, y1=9.0)


def materiais():
    M = {}
    M["muro"] = mat_pintura("Muro branco", (0.80, 0.79, 0.76), rough=0.82, sujeira=0.55, z_sujeira=0.9,
                            manchas=0.35, cor_mancha=(0.55, 0.40, 0.28), var=0.04)
    _ferrugem(M["muro"])
    M["arco"] = mat_arco_iris("Arco-íris (aletas)", 0.0, H_MURO, rough=0.5)
    M["rufo"] = mat_pintura("Rufo grafite", (0.05, 0.05, 0.055), rough=0.45, sujeira=0.0, bump=0.02)
    M["portao"] = _mat_portao()
    M["bloco"] = mat_pintura("Bloco preto", (0.028, 0.028, 0.03), rough=0.6, sujeira=0.0, bump=0.02, var=0.08)
    M["perfurada"] = _mat_perfurada()
    M["letras"] = mat_metal("Aço escovado", (0.90, 0.90, 0.91), rough=0.28, aniso=0.55, escovado=0.12)
    M["torre"] = _mat_torre()
    M["galv"] = mat_metal("Aço galvanizado", (0.62, 0.64, 0.66), rough=0.42)
    M["metal_escuro"] = mat_pintura("Metal escuro", (0.06, 0.065, 0.07), rough=0.5, sujeira=0.0, bump=0.01, metal=0.4)
    M["branco_antena"] = mat_pintura("Branco antena", (0.82, 0.83, 0.84), rough=0.45, sujeira=0.0, bump=0.01)
    M["pavers"] = _mat_pavers()
    M["asfalto"] = _mat_asfalto()
    M["concreto"] = mat_pintura("Concreto meio-fio", (0.62, 0.61, 0.58), rough=0.88, sujeira=0.6, z_sujeira=0.25,
                                bump=0.12)
    M["poste"] = mat_pintura("Concreto poste", (0.58, 0.58, 0.56), rough=0.85, sujeira=0.5, z_sujeira=1.2,
                             manchas=0.3, cor_mancha=(0.45, 0.42, 0.38), bump=0.1)
    M["fio"] = mat_simples("Fio preto", (0.012, 0.012, 0.013), rough=0.45)
    M["fio_aluminio"] = mat_metal("Fio alumínio", (0.7, 0.71, 0.72), rough=0.5)
    M["arame"] = mat_metal("Arame concertina", (0.75, 0.76, 0.77), rough=0.35)
    M["isolador"] = mat_simples("Isolador", (0.55, 0.42, 0.30), rough=0.2)
    M["terra"] = mat_pintura("Terra jardim", (0.16, 0.11, 0.07), rough=0.95, sujeira=0.0, bump=0.3)
    M["grama"] = _mat_grama()
    M["vidro"] = mat_vidro("Vidro", (0.75, 0.85, 0.82))
    M["vidro_escuro"] = mat_vidro("Vidro escuro", (0.25, 0.3, 0.3), reflexo=1.2)
    M["esquadria"] = mat_pintura("Esquadria preta", (0.02, 0.02, 0.022), rough=0.35, sujeira=0.0, bump=0.0, metal=0.3)
    M["grafiato"] = _mat_grafiato()
    M["degrau"] = mat_pintura("Degrau cimento", (0.66, 0.66, 0.64), rough=0.85, sujeira=0.5, z_sujeira=-3.0,
                              bump=0.15)
    M["antiderrapante"] = mat_simples("Fita antiderrapante", (0.025, 0.025, 0.025), rough=0.95)
    M["corrimao"] = mat_pintura("Corrimão", (0.05, 0.05, 0.055), rough=0.4, sujeira=0.0, metal=0.5, bump=0.0)
    M["predio"] = mat_pintura("Prédio branco", (0.82, 0.82, 0.80), rough=0.8, sujeira=0.35, z_sujeira=1.0,
                              manchas=0.2, cor_mancha=(0.5, 0.48, 0.45))
    M["telha"] = _mat_telha()
    M["laje"] = mat_pintura("Laje", (0.5, 0.5, 0.48), rough=0.9, sujeira=0.4, z_sujeira=7.5, bump=0.1)
    M["amarelo"] = mat_simples("Amarelo placa", (0.9, 0.7, 0.02), rough=0.4)
    M["laranja"] = mat_pintura("Laranja plataforma", (0.85, 0.22, 0.03), rough=0.5, sujeira=0.0, bump=0.01)
    M["lampada_vermelha"] = mat_emissao("Luz balizamento", (1.0, 0.05, 0.02), 6.0)
    M["refletor_vidro"] = mat_simples("Vidro refletor", (0.8, 0.8, 0.75), rough=0.1, metal=0.2)
    M["condensadora"] = mat_pintura("Condensadora", (0.78, 0.78, 0.76), rough=0.5, sujeira=0.3, z_sujeira=4.0)
    M["grelha"] = _mat_grelha()
    M["placa_rua"] = mat_imagem("Placa proibido", "placa_proibido.png", rough=0.4)
    M["aviso_cerca"] = mat_imagem("Aviso cerca", "aviso_cerca.png", rough=0.45)
    M["numero"] = mat_metal("Número 55", (0.30, 0.31, 0.33), rough=0.35)
    M["morro"] = _mat_morro()
    M["chao_longe"] = _mat_chao_longe()
    return M


def _ferrugem(m, zc=0.62):
    """Faixa baixa de ferrugem com escorridos (como no muro real), em trechos ao longo do muro."""
    n = Nos(m.node_tree)
    p = next(nd for nd in m.node_tree.nodes if nd.bl_idname == "ShaderNodeBsdfPrincipled")
    base = p.inputs["Base Color"].links[0].from_socket
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    x, z = n.o(sep, "X"), n.o(sep, "Z")
    # presença em trechos (ruído lento em x)
    rx = n.no("ShaderNodeTexNoise", _a={"noise_dimensions": "1D"}, W=n.math("MULTIPLY", x, 0.12), Scale=1.0, Detail=2.0)
    pres = n.no("ShaderNodeMapRange", Value=n.o(rx, "Fac"), From__Min=0.47, From__Max=0.56)
    # linha principal levemente ondulada
    rw = n.no("ShaderNodeTexNoise", _a={"noise_dimensions": "1D"}, W=n.math("MULTIPLY", x, 0.8), Scale=1.0, Detail=3.0)
    centro = n.math("ADD", zc - 0.04, n.math("MULTIPLY", n.o(rw, "Fac"), 0.08))
    d = n.math("ABSOLUTE", n.math("SUBTRACT", z, centro))
    linha = n.math("SUBTRACT", 1.0, n.math("DIVIDE", d, 0.03, clamp=True))
    # escorridos abaixo da linha
    rd = n.no("ShaderNodeTexNoise", _a={"noise_dimensions": "1D"}, W=n.math("MULTIPLY", x, 35.0), Scale=1.0, Detail=2.0)
    fio = n.no("ShaderNodeMapRange", Value=n.o(rd, "Fac"), From__Min=0.55, From__Max=0.7)
    abaixo = n.math("SUBTRACT", centro, z)
    queda = n.math("MULTIPLY", n.math("GREATER_THAN", abaixo, 0.0), n.math("EXPONENT", n.math("MULTIPLY", abaixo, -6.0)))
    esc = n.math("MULTIPLY", n.o(fio), queda)
    mascara = n.math("MULTIPLY", n.math("MAXIMUM", linha, n.math("MULTIPLY", esc, 0.7)), n.o(pres), clamp=True)
    rr = n.no("ShaderNodeTexNoise", Vector=pos, Scale=60.0, Detail=3.0)
    cor_f = n.mix(n.o(rr, "Fac"), (0.30, 0.13, 0.04), (0.55, 0.30, 0.10))
    nova = n.mix(n.math("MULTIPLY", mascara, 0.9), base, cor_f)
    n.ligar(nova, p.inputs["Base Color"])


def _mat_portao():
    m, out = novo_material("Portão grafite")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    # frisos verticais a cada 0,5 m (chapas)
    fr = n.math("FRACT", n.math("MULTIPLY", n.o(sep, "X"), 2.0))
    friso = n.math("LESS_THAN", fr, 0.012)
    r = ruido(n, 6.0, 4.0, 0.6, pos)
    cor = n.mix(n.o(r, "Fac"), (0.040, 0.043, 0.047), (0.062, 0.066, 0.070))
    cor = n.mix(n.math("MULTIPLY", friso, 0.6), cor, (0.01, 0.01, 0.012))
    rr = n.math("ADD", 0.48, n.math("MULTIPLY", n.o(r, "Fac"), 0.15))
    bp = n.no("ShaderNodeBump", Strength=0.5, Distance=0.004, Height=n.math("SUBTRACT", 1.0, friso))
    p = _principled(n, Base__Color=cor, Roughness=rr, Normal=n.o(bp, "Normal"), Metallic=0.25)
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_perfurada():
    """Chapa preta perfurada atrás das letras (furos com leve brilho)."""
    m, out = novo_material("Chapa perfurada")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    k = 16.0
    fx = n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", n.o(sep, "X"), k)), 0.5)
    # deslocamento de meia célula em linhas alternadas
    lin = n.math("FLOOR", n.math("MULTIPLY", n.o(sep, "Z"), k))
    off = n.math("MULTIPLY", n.math("MODULO", lin, 2.0), 0.5)
    fx = n.math("SUBTRACT", n.math("FRACT", n.math("ADD", n.math("MULTIPLY", n.o(sep, "X"), k), off)), 0.5)
    fz = n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", n.o(sep, "Z"), k)), 0.5)
    d = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", fx, fx), n.math("MULTIPLY", fz, fz)))
    furo = n.math("LESS_THAN", d, 0.28)
    cor = n.mix(furo, (0.035, 0.035, 0.038), (0.10, 0.105, 0.11))
    p = _principled(n, Base__Color=cor, Roughness=0.5, Metallic=0.5)
    bp = n.no("ShaderNodeBump", Strength=0.6, Distance=0.003, Height=n.math("SUBTRACT", 1.0, furo))
    n.ligar(n.o(bp, "Normal"), n.i(p, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_torre():
    """Faixas laranja e brancas pela altura (pintura de balizamento)."""
    m, out = novo_material("Torre laranja e branca")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    z0, z1, nb = TORRE["z0"], TORRE["z_topo"] + 0.5, 7
    t = n.math("DIVIDE", n.math("SUBTRACT", n.o(sep, "Z"), z0), (z1 - z0) / nb)
    faixa = n.math("MODULO", n.math("FLOOR", t), 2.0)
    r = ruido(n, 3.0, 4.0, 0.6, pos)
    laranja = n.mix(n.o(r, "Fac"), (0.78, 0.16, 0.025), (0.88, 0.27, 0.05))
    branco = n.mix(n.o(r, "Fac"), (0.70, 0.70, 0.68), (0.84, 0.84, 0.82))
    cor = n.mix(faixa, laranja, branco)
    p = _principled(n, Base__Color=cor, Roughness=0.5, Metallic=0.1)
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_pavers():
    """Pavers de concreto em xadrez (como no pátio), com juntas e sujeira."""
    m, out = novo_material("Pavers xadrez")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sp = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    pxy = n.no("ShaderNodeCombineXYZ", X=n.o(sp, "X"), Y=n.o(sp, "Y"), Z=0.37)
    ck = n.no("ShaderNodeTexChecker", Vector=n.o(pxy), Scale=1.0 / 0.9, Color1=(0.50, 0.49, 0.47, 1),
              Color2=(0.21, 0.20, 0.19, 1))
    br = n.no("ShaderNodeTexBrick", Vector=pos, Scale=1.0, Mortar__Size=0.006, Mortar__Smooth=0.3, Bias=0.0,
              Color1=(1, 1, 1, 1), Color2=(0.86, 0.86, 0.86, 1), Mortar=(0.0, 0.0, 0.0, 1),
              _a={"offset": 0.5, "squash": 1.0})
    n.i(br, "Brick Width").default_value = 0.2
    n.i(br, "Row Height").default_value = 0.1
    r = ruido(n, 1.5, 5.0, 0.6, pos)
    r2 = ruido(n, 25.0, 3.0, 0.6, pos)
    cor = n.mix(1.0, n.o(ck, "Color"), n.o(br, "Color"), "MULTIPLY")
    cor = n.mix(n.math("MULTIPLY", n.o(r, "Fac"), 0.5), cor, (0.18, 0.16, 0.14), "MULTIPLY")
    cor = n.mix(n.math("MULTIPLY", n.o(r2, "Fac"), 0.25), cor, (0.5, 0.5, 0.5), "OVERLAY")
    junta = n.o(br, "Fac")
    bp = n.no("ShaderNodeBump", Strength=0.7, Distance=0.004, Height=n.math("SUBTRACT", 1.0, junta))
    rr = n.math("ADD", 0.78, n.math("MULTIPLY", n.o(r2, "Fac"), 0.15))
    p = _principled(n, Base__Color=cor, Roughness=rr, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_asfalto():
    m, out = novo_material("Asfalto")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    r = ruido(n, 0.6, 4.0, 0.6, pos)
    r2 = ruido(n, 60.0, 2.0, 0.7, pos)
    vo = n.no("ShaderNodeTexVoronoi", Vector=pos, Scale=90.0)
    cor = n.mix(n.o(r, "Fac"), (0.045, 0.045, 0.048), (0.085, 0.084, 0.082))
    cor = n.mix(n.math("MULTIPLY", n.o(vo, "Distance"), 0.35), cor, (0.16, 0.155, 0.15))
    bp = n.no("ShaderNodeBump", Strength=0.35, Distance=0.004, Height=n.o(r2, "Fac"))
    rr = n.math("ADD", 0.75, n.math("MULTIPLY", n.o(r, "Fac"), 0.2))
    p = _principled(n, Base__Color=cor, Roughness=rr, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_grama():
    m, out = novo_material("Grama")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    r = ruido(n, 2.0, 5.0, 0.6, pos)
    r2 = ruido(n, 120.0, 3.0, 0.8, pos)
    cor = n.mix(n.o(r, "Fac"), (0.05, 0.12, 0.02), (0.16, 0.20, 0.05))
    cor = n.mix(n.math("MULTIPLY", n.o(r2, "Fac"), 0.5), cor, (0.25, 0.22, 0.1))
    bp = n.no("ShaderNodeBump", Strength=0.8, Distance=0.01, Height=n.o(r2, "Fac"))
    p = _principled(n, Base__Color=cor, Roughness=0.9, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_grafiato():
    """Reboco texturizado (grafiato) das paredes da escada."""
    m, out = novo_material("Grafiato")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    mp = n.no("ShaderNodeMapping", Vector=pos, Scale=(1.0, 1.0, 6.0))
    r = ruido(n, 40.0, 6.0, 0.75, n.o(mp))
    r2 = ruido(n, 1.0, 3.0, 0.5, pos)
    cor = n.mix(n.o(r2, "Fac"), (0.62, 0.61, 0.58), (0.78, 0.77, 0.74))
    cor = n.mix(n.math("MULTIPLY", n.o(r, "Fac"), 0.35), cor, (0.3, 0.3, 0.29), "MULTIPLY")
    bp = n.no("ShaderNodeBump", Strength=0.6, Distance=0.006, Height=n.o(r, "Fac"))
    p = _principled(n, Base__Color=cor, Roughness=0.92, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_telha():
    m, out = novo_material("Telha cerâmica")
    n = Nos(m.node_tree)
    tc = n.no("ShaderNodeTexCoord")
    pos = coord_mundo(n)
    obj = n.o(tc, "Object")
    sep = n.no("ShaderNodeSeparateXYZ", Vector=obj)
    onda = n.math("SINE", n.math("MULTIPLY", n.o(sep, "X"), 2 * math.pi / 0.22))
    r = ruido(n, 0.8, 4.0, 0.6, pos)
    r2 = ruido(n, 8.0, 3.0, 0.6, pos)
    cor = n.mix(n.o(r, "Fac"), (0.36, 0.11, 0.04), (0.55, 0.22, 0.09))
    cor = n.mix(n.math("MULTIPLY", n.o(r2, "Fac"), 0.6), cor, (0.15, 0.12, 0.1), "MULTIPLY")
    bp = n.no("ShaderNodeBump", Strength=0.9, Distance=0.03, Height=onda)
    p = _principled(n, Base__Color=cor, Roughness=0.75, Normal=n.o(bp, "Normal"))
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _mat_grelha():
    m, out = novo_material("Grelha piso")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    sep = n.no("ShaderNodeSeparateXYZ", Vector=pos)
    gx = n.math("LESS_THAN", n.math("FRACT", n.math("MULTIPLY", n.o(sep, "X"), 30.0)), 0.25)
    gy = n.math("LESS_THAN", n.math("FRACT", n.math("MULTIPLY", n.o(sep, "Y"), 10.0)), 0.15)
    g = n.math("MAXIMUM", gx, gy)
    cor = n.mix(g, (0.02, 0.02, 0.02), (0.5, 0.5, 0.52))
    p = _principled(n, Base__Color=cor, Roughness=0.5, Metallic=0.6)
    n.ligar(p.outputs[0], out.inputs[0])
    return m


def _neblina(n, shader_socket, out, cor=(0.20, 0.26, 0.36), d0=250.0, d1=5000.0, maximo=0.85):
    """Perspectiva aérea: mistura o shader com a cor do céu conforme a distância da câmera."""
    cam = n.no("ShaderNodeCameraData")
    dist = n.o(cam, "View Distance")
    f = n.math("DIVIDE", n.math("SUBTRACT", dist, d0), (d1 - d0), clamp=True)
    f = n.math("MULTIPLY", n.math("POWER", f, 0.7), maximo)
    em = n.no("ShaderNodeEmission", Color=tuple(cor) + (1,), Strength=1.0)
    mx = n.no("ShaderNodeMixShader", Fac=f)
    n.ligar(shader_socket, mx.inputs[1])
    n.ligar(em.outputs[0], mx.inputs[2])
    n.ligar(mx.outputs[0], out.inputs[0])


def _mat_morro():
    m, out = novo_material("Morros distantes")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    r = ruido(n, 0.004, 6.0, 0.6, pos)
    cor = n.mix(n.o(r, "Fac"), (0.05, 0.09, 0.04), (0.14, 0.16, 0.08))
    p = _principled(n, Base__Color=cor, Roughness=0.95)
    _neblina(n, p.outputs[0], out, d0=2000.0, d1=45000.0, maximo=0.82)
    return m


def _mat_chao_longe():
    m, out = novo_material("Chão distante")
    n = Nos(m.node_tree)
    pos = coord_mundo(n)
    r = ruido(n, 0.02, 6.0, 0.65, pos)
    r2 = ruido(n, 0.25, 4.0, 0.6, pos)
    cor = n.mix(n.o(r, "Fac"), (0.10, 0.13, 0.06), (0.30, 0.26, 0.20))
    cor = n.mix(n.math("MULTIPLY", n.o(r2, "Fac"), 0.5), cor, (0.45, 0.42, 0.38))
    p = _principled(n, Base__Color=cor, Roughness=0.95)
    _neblina(n, p.outputs[0], out, d0=150.0, d1=4000.0, maximo=0.85)
    return m


# ------------------------------------------------------------------ chão e rua
def chao_e_rua(M, col):
    bm = bmesh.new()
    # pátio + calçada (pavers) na frente do muro
    bm_caixa(bm, ((X_MURO_INI - 30 + 24.5) / 2 + 0, (Y_MEIO_FIO + 0.0) / 2, -0.05), (24.5 - X_MURO_INI + 30, -Y_MEIO_FIO, 0.1))
    ob = objeto_malha("Pátio pavers", bm, [M["pavers"]], col)
    # meio-fio
    bm = bmesh.new()
    bm_caixa(bm, (-12.5, Y_MEIO_FIO - 0.07, -0.075), (149.0, 0.14, 0.15))
    bm_caixa(bm, (24.5 + 0.07, 40.0, -0.075), (0.14, 96.0, 0.15))
    bm_caixa(bm, (0.0, -16.5 + 0.07, -0.075), (300.0, 0.14, 0.15))
    objeto_malha("Meio-fio", bm, [M["concreto"]], col)
    # rua principal e rua lateral (asfalto)
    bm = bmesh.new()
    bm_caixa(bm, (0.0, -12.25, -0.2), (300.0, 8.5, 0.1))
    bm_caixa(bm, (28.6, 50.0, -0.2), (8.0, 116.0, 0.1))
    objeto_malha("Asfalto", bm, [M["asfalto"]], col)
    # calçada do outro lado
    bm = bmesh.new()
    bm_caixa(bm, (0.0, -18.0, -0.05), (300.0, 3.0, 0.1))
    bm_caixa(bm, (34.0, 50.0, -0.05), (2.8, 116.0, 0.1))
    objeto_malha("Calçada oposta", bm, [M["pavers"]], col)
    # faixa de grama junto ao meio-fio (trechos)
    bm = bmesh.new()
    for x0, x1 in [(-58, -42), (19.0, 24.3)]:
        bm_caixa(bm, ((x0 + x1) / 2, Y_MEIO_FIO + 0.6, 0.0), (x1 - x0, 1.0, 0.04))
    bm_caixa(bm, (23.4, 20.0, 0.0), (1.6, 32.0, 0.04))
    objeto_malha("Grama calçada", bm, [M["grama"]], col)
    # dentro do terreno: piso atrás do muro, com os vãos da escada e do pátio rebaixado
    bm = bmesh.new()
    for (xa, xb, ya, yb) in [(-40.0, -16.24, 0.3, 45.5), (-16.24, -13.69, 0.3, 6.06), (-11.61, -7.96, 0.3, 6.06),
                             (-16.24, -7.96, 9.0, 45.5), (-7.96, 18.0, 0.3, 45.5)]:
        bm_caixa(bm, ((xa + xb) / 2, (ya + yb) / 2, -0.06), (xb - xa, yb - ya, 0.12))
    objeto_malha("Piso interno", bm, [M["laje"]], col)
    # chão distante
    bm = bmesh.new()
    # com um furo sobre a escada e o pátio rebaixado
    L = 90000.0
    hx0, hx1, hy0, hy1 = -16.3, -7.9, 0.25, 9.05
    bm_caixa(bm, ((-L / 2 + hx0) / 2, 0, -0.32), (hx0 + L / 2, L, 0.2))
    bm_caixa(bm, ((hx1 + L / 2) / 2, 0, -0.32), (L / 2 - hx1, L, 0.2))
    bm_caixa(bm, ((hx0 + hx1) / 2, (-L / 2 + hy0) / 2, -0.32), (hx1 - hx0, hy0 + L / 2, 0.2))
    bm_caixa(bm, ((hx0 + hx1) / 2, (hy1 + L / 2) / 2, -0.32), (hx1 - hx0, L / 2 - hy1, 0.2))
    objeto_malha("Chão distante", bm, [M["chao_longe"]], col)
    # faixas amarelas de vaga no pátio
    bm = bmesh.new()
    for x in [-6.0, -1.0, 4.0]:
        bm_caixa(bm, (x, -2.6, 0.003), (0.1, 4.6, 0.006))
    m_amarelo = mat_pintura("Tinta amarela piso", (0.75, 0.55, 0.05), rough=0.7, sujeira=0.3, z_sujeira=0.1)
    objeto_malha("Faixas vagas", bm, [m_amarelo], col)


# ------------------------------------------------------------------ muro, portões e aletas
def _seg_reto(bm, xa, xb, mat=0):
    bm_caixa(bm, ((xa + xb) / 2, T_MURO / 2, H_MURO / 2), (xb - xa, T_MURO, H_MURO), mat=mat)


def _seg_inclinado(bm, x1b, x1t, xR):
    """Trecho de muro cujo lado esquerdo é o batente inclinado com chanfro (faces 1 = arco-íris)."""
    c, T, H = CHANFRO, T_MURO, H_MURO
    v = bm.verts.new
    F0, F1, F2, F3 = v((x1b + c, 0, 0)), v((xR, 0, 0)), v((xR, 0, H)), v((x1t + c, 0, H))
    C0, C3 = v((x1b, c, 0)), v((x1t, c, H))
    B0, B1, B2, B3 = v((x1b, T, 0)), v((xR, T, 0)), v((xR, T, H)), v((x1t, T, H))
    faces = [
        ((F0, F1, F2, F3), 0), ((F0, F3, C3, C0), 1), ((C0, C3, B3, B0), 1), ((B0, B3, B2, B1), 0),
        ((F3, F2, B2, B3, C3), 0), ((F0, C0, B0, B1, F1), 0), ((F1, B1, B2, F2), 0),
    ]
    fs = []
    for vs, mi in faces:
        f = bm.faces.new(vs)
        f.material_index = mi
        fs.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def muro(M, col):
    bm = bmesh.new()
    xs = [X_MURO_INI]
    # trecho inicial reto até o portão A
    _seg_reto(bm, X_MURO_INI, PORTOES[0]["x0"])
    for i, p in enumerate(PORTOES):
        x_dir = PORTOES[i + 1]["x0"] if i + 1 < len(PORTOES) else X_MURO_FIM
        _seg_inclinado(bm, p["x1b"], p["x1t"], x_dir)
    # curva (esquina arredondada) e muro lateral
    cx, cy = CURVA_C
    n = 28
    for k in range(n):
        a0 = -math.pi / 2 + (math.pi / 2) * k / n
        a1 = -math.pi / 2 + (math.pi / 2) * (k + 1) / n
        ro, ri = CURVA_R, CURVA_R - T_MURO
        pts = [(cx + ro * math.cos(a0), cy + ro * math.sin(a0)), (cx + ro * math.cos(a1), cy + ro * math.sin(a1)),
               (cx + ri * math.cos(a1), cy + ri * math.sin(a1)), (cx + ri * math.cos(a0), cy + ri * math.sin(a0))]
        bm_prisma(bm, pts, 0.0, H_MURO, plano="XY")
    bm_caixa(bm, (cx + CURVA_R - T_MURO / 2, (cy + 45.0) / 2, H_MURO / 2), (T_MURO, 45.0 - cy, H_MURO))
    # muro do fundo/lateral esquerda
    bm_caixa(bm, (X_MURO_INI + T_MURO / 2, 22.5, H_MURO / 2), (T_MURO, 45.0, H_MURO))
    ob = objeto_malha("Muro", bm, [M["muro"], M["arco"]], col)
    chanfro(ob, 0.008, 1)

    # rufo (capa escura) acompanhando o muro
    bm = bmesh.new()
    bm_caixa(bm, ((X_MURO_INI + X_MURO_FIM) / 2, T_MURO / 2, H_MURO + 0.03), (X_MURO_FIM - X_MURO_INI, T_MURO + 0.08, 0.06))
    for k in range(n):
        a0 = -math.pi / 2 + (math.pi / 2) * k / n
        a1 = -math.pi / 2 + (math.pi / 2) * (k + 1) / n
        ro, ri = CURVA_R + 0.04, CURVA_R - T_MURO - 0.04
        pts = [(cx + ro * math.cos(a0), cy + ro * math.sin(a0)), (cx + ro * math.cos(a1), cy + ro * math.sin(a1)),
               (cx + ri * math.cos(a1), cy + ri * math.sin(a1)), (cx + ri * math.cos(a0), cy + ri * math.sin(a0))]
        bm_prisma(bm, pts, H_MURO, H_MURO + 0.06, plano="XY")
    bm_caixa(bm, (cx + CURVA_R - T_MURO / 2, (cy + 45.0) / 2, H_MURO + 0.03), (T_MURO + 0.08, 45.0 - cy, 0.06))
    bm_caixa(bm, (X_MURO_INI + T_MURO / 2, 22.5, H_MURO + 0.03), (T_MURO + 0.08, 45.0, 0.06))
    objeto_malha("Rufo", bm, [M["rufo"]], col)

    # portões (trapézios recuados)
    portoes = {}
    for p in PORTOES:
        bm = bmesh.new()
        y0, y1 = 0.33, 0.38
        poly = [(p["x0"] + 0.01, 0.02), (p["x1b"] - 0.01, 0.02), (p["x1t"] - 0.01, H_MURO - 0.02), (p["x0"] + 0.01, H_MURO - 0.02)]
        bm_prisma(bm, poly, y0, y1, plano="XZ")
        ob = objeto_malha(f"Portão {p['nome']}", bm, [M["portao"]], col)
        chanfro(ob, 0.004, 1)
        portoes[p["nome"]] = ob
        # trilho no chão
        caixa(f"Trilho {p['nome']}", (p["x1t"] - p["x0"] + 2.5, 0.08, 0.03), ((p["x0"] + p["x1t"]) / 2 - 1.0, 0.355, 0.015),
              M["metal_escuro"], col)

    # interfone ao lado do portão B (como no Street View)
    pb = PORTOES[1]
    caixa("Interfone", (0.16, 0.05, 0.24), (pb["x0"] - 0.45, -0.025, 1.45), M["branco_antena"], col, bevel=0.01)
    caixa("Interfone botão", (0.06, 0.012, 0.06), (pb["x0"] - 0.45, -0.052, 1.40), M["metal_escuro"], col)

    # número 55 na curva
    a = math.radians(-50)
    num = texto3d("Número 55", "55", 0.42, 0.012, [M["numero"]], col)
    num.location = (cx + (CURVA_R + 0.015) * math.cos(a), cy + (CURVA_R + 0.015) * math.sin(a), 2.05)
    num.rotation_euler = (math.pi / 2, 0, a + math.pi / 2)

    # jardineira em frente ao muro (sob o bloco)
    bm = bmesh.new()
    x0, x1, prof, alt = -7.6, 9.8, 0.85, 0.34
    bm_caixa(bm, ((x0 + x1) / 2, -prof + 0.06, alt / 2), (x1 - x0, 0.12, alt))
    bm_caixa(bm, (x0 + 0.06, -prof / 2, alt / 2), (0.12, prof, alt))
    bm_caixa(bm, (x1 - 0.06, -prof / 2, alt / 2), (0.12, prof, alt))
    objeto_malha("Jardineira", bm, [M["muro"]], col)
    caixa("Terra jardineira", (x1 - x0 - 0.2, prof - 0.12, 0.05), ((x0 + x1) / 2, -prof / 2 + 0.03, alt - 0.06),
          M["terra"], col)
    bm = bmesh.new()
    x0b, x1b_ = 15.4, 17.6
    bm_caixa(bm, ((x0b + x1b_) / 2, -0.9 + 0.06, 0.17), (x1b_ - x0b, 0.12, 0.34))
    bm_caixa(bm, (x0b + 0.06, -0.45, 0.17), (0.12, 0.9, 0.34))
    objeto_malha("Jardineira 2", bm, [M["muro"]], col)
    caixa("Terra jardineira 2", (x1b_ - x0b - 0.1, 0.78, 0.05), ((x0b + x1b_) / 2, -0.42, 0.28), M["terra"], col)

    _concertina_e_cerca(M, col)
    return portoes


def _linha_topo_muro(passo):
    """Pontos (x,y) ao longo do eixo do topo do muro: frente, curva e lateral."""
    pts = []
    x = X_MURO_INI
    while x < X_MURO_FIM:
        pts.append((x, T_MURO / 2))
        x += passo
    cx, cy = CURVA_C
    r = CURVA_R - T_MURO / 2
    arco = r * math.pi / 2
    na = max(2, int(arco / passo))
    for k in range(na):
        a = -math.pi / 2 + (math.pi / 2) * k / na
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    y = cy
    while y < 45.0:
        pts.append((cx + r, y))
        y += passo
    return pts


def _concertina_e_cerca(M, col):
    # concertina: duas hélices sobre o eixo do muro
    eixo = _linha_topo_muro(0.03)
    hel = []
    for fase, rad in ((0.0, 0.23), (math.pi, 0.21)):
        pts = []
        for i, (x, y) in enumerate(eixo):
            if i + 1 < len(eixo):
                dx, dy = eixo[i + 1][0] - x, eixo[i + 1][1] - y
            l = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / l, dx / l
            th = fase + i * 0.03 / 0.17 * 2 * math.pi
            off = rad * math.cos(th)
            pts.append((x + nx * off, y + ny * off, H_MURO + 0.06 + rad + rad * math.sin(th)))
        hel.append(pts)
    curvas_multiplas("Concertina", hel, 0.0022, [M["arame"]], col, bevel_res=0)
    # cerca elétrica: hastes a cada 2,5 m e 6 fios
    bm = bmesh.new()
    hastes = _linha_topo_muro(2.5)
    for (x, y) in hastes:
        bm_caixa(bm, (x, y - 0.05, H_MURO + 0.45), (0.03, 0.006, 0.8))
    objeto_malha("Cerca hastes", bm, [M["metal_escuro"]], col)
    fios = []
    for k in range(6):
        z = H_MURO + 0.18 + k * 0.13
        fios.append([(x, y - 0.06, z) for (x, y) in _linha_topo_muro(0.5)])
    curvas_multiplas("Cerca fios", fios, 0.0011, [M["galv"]], col, bevel_res=0)
    # placas amarelas de aviso
    for i, (x, y) in enumerate(hastes):
        if i % 5 == 2 and y < 1.0:
            plano_uv(f"Aviso cerca {i}", 0.24, 0.16, (x + 1.25, y - 0.075, H_MURO + 0.5), (math.pi / 2, 0, 0),
                     [M["aviso_cerca"]], col)


# ------------------------------------------------------------------ bloco preto e placa
def bloco_e_placa(M, col):
    b = BLOCO
    x0, x1, y0, y1, zt = b["x0"], b["x1"], b["y0"], b["y1"], b["z1"]
    ob = caixa("Bloco", (x1 - x0, y1 - y0, zt), ((x0 + x1) / 2, (y0 + y1) / 2, zt / 2), M["bloco"], col, bevel=0.01)
    # moldura e chapa perfurada na frente
    bm = bmesh.new()
    borda = 0.32
    bm_caixa(bm, ((x0 + x1) / 2, y0 - 0.04, zt - borda / 2), (x1 - x0 + 0.06, 0.08, borda))       # topo
    bm_caixa(bm, (x0 + borda / 2, y0 - 0.04, zt / 2), (borda, 0.08, zt))                         # esq
    bm_caixa(bm, (x1 - borda / 2, y0 - 0.04, zt / 2), (borda, 0.08, zt))                         # dir
    bm_caixa(bm, ((x0 + x1) / 2, y0 - 0.04, 3.2), (x1 - x0, 0.08, 0.12))                        # base visível
    for xx in np.linspace(x0 + borda, x1 - borda, 6)[1:-1]:
        bm_caixa(bm, (xx, y0 - 0.03, (3.2 + zt - borda) / 2), (0.06, 0.06, zt - borda - 3.2))     # montantes
    objeto_malha("Moldura bloco", bm, [M["bloco"]], col)
    caixa("Chapa perfurada", (x1 - x0 - 2 * borda, 0.02, zt - borda - 3.26), ((x0 + x1) / 2, y0 - 0.015,
          (3.26 + zt - borda) / 2), M["perfurada"], col)

    # letras VANGUARDA (ITC Avant Garde Gothic Bold com o V e o A especiais)
    let = texto3d("Placa VANGUARDA", VANGUARDA, 1.0, 0.05, [M["letras"]], col, bevel=0.006, espaco=1.0)
    alt_cap = let.dimensions.y
    s = 1.18 / alt_cap
    let.scale = (s, s, 1.0)
    let.rotation_euler = (math.pi / 2, 0, 0)
    let.location = ((x0 + x1) / 2, y0 - 0.17, 3.72)
    # afastadores (pinos) atrás das letras
    bm = bmesh.new()
    larg = let.dimensions.x * s
    for xx in np.linspace((x0 + x1) / 2 - larg / 2 + 0.3, (x0 + x1) / 2 + larg / 2 - 0.3, 14):
        for zz in (3.95, 4.6):
            bm_tubo(bm, (xx, y0 - 0.03, zz), (xx, y0 - 0.13, zz), 0.012, lados=6)
    objeto_malha("Afastadores", bm, [M["galv"]], col)

    # guarda-corpo no topo
    bm = bmesh.new()
    gc = 1.1
    cantos = [(x0 + 0.1, y0 + 0.1), (x1 - 0.1, y0 + 0.1), (x1 - 0.1, y1 - 0.1), (x0 + 0.1, y1 - 0.1)]
    for i in range(4):
        a, c = Vector(cantos[i] + (zt,)), Vector(cantos[(i + 1) % 4] + (zt,))
        L = (c - a).length
        nposts = max(2, int(L / 1.6) + 1)
        for k in range(nposts):
            p = a.lerp(c, k / (nposts - 1))
            bm_tubo(bm, p, p + Vector((0, 0, gc)), 0.022, lados=8)
        for h in (gc, gc * 0.52):
            bm_tubo(bm, a + Vector((0, 0, h)), c + Vector((0, 0, h)), 0.022, lados=8)
        bm_caixa(bm, ((a + c) / 2 + Vector((0, 0, 0.06))), (abs(c.x - a.x) + 0.02, abs(c.y - a.y) + 0.02, 0.12))
    objeto_malha("Guarda-corpo bloco", bm, [M["galv"]], col)

    # refletor em cone (frente, no meio), apontando para a placa
    bm = bmesh.new()
    xm = (x0 + x1) / 2 + 0.4
    bm_tubo(bm, (xm, y0 + 0.2, zt), (xm, y0 - 0.25, zt + 0.55), 0.03)
    bm_tubo(bm, (xm, y0 - 0.25, zt + 0.55), (xm, y0 - 0.55, zt + 0.25), 0.03)
    objeto_malha("Haste refletor", bm, [M["galv"]], col)
    cone = bpy.data.meshes.new("Cone refletor")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.26, radius2=0.08, depth=0.36)
    bm.to_mesh(cone)
    bm.free()
    oc = bpy.data.objects.new("Refletor", cone)
    oc.data.materials.append(M["branco_antena"])
    oc.location = (xm, y0 - 0.55, zt + 0.08)
    col.objects.link(oc)

    # parábola grande sobre o bloco
    parabola("Parábola bloco", 1.25, (x0 + 4.6, y0 + 2.6, zt + 1.55), Euler((math.radians(70), 0, math.radians(15))),
             M, col, pe=zt)
    # escada-gaiola e plataforma à esquerda (como no Street View)
    escada_marinheiro("Escada gaiola", (x0 - 0.55, y0 + 0.7, 0.0), zt + 1.2, M, col)
    bm = bmesh.new()
    bm_caixa(bm, (x0 - 0.75, y0 + 1.5, zt - 0.05), (1.5, 2.6, 0.08))
    for (px, py) in [(x0 - 1.45, y0 + 0.3), (x0 - 1.45, y0 + 2.7)]:
        bm_tubo(bm, (px, py, zt), (px, py, zt + 1.1), 0.022)
    bm_tubo(bm, (x0 - 1.45, y0 + 0.3, zt + 1.1), (x0 - 1.45, y0 + 2.7, zt + 1.1), 0.022)
    bm_tubo(bm, (x0 - 1.45, y0 + 0.3, zt + 1.1), (x0, y0 + 0.3, zt + 1.1), 0.022)
    objeto_malha("Plataforma lateral", bm, [M["galv"]], col)
    # armários de equipamento sobre o bloco
    for i, (xx, yy) in enumerate([(x1 - 1.4, y1 - 1.2), (x1 - 2.4, y1 - 1.2), (x0 + 1.2, y1 - 1.0)]):
        caixa(f"Armário {i}", (0.8, 0.6, 1.6), (xx, yy, zt + 0.8), M["condensadora"], col, bevel=0.01)

    # telhado baixo à esquerda com as condensadoras de ar
    caixa("Casa de máquinas", (5.0, 4.0, 3.3), (x0 - 3.4, 3.2, 1.65), M["predio"], col, bevel=0.01)
    for i, xx in enumerate([x0 - 4.6, x0 - 3.2]):
        condensadora(f"Condensadora {i}", (xx, 1.7, 3.3), M, col)


def condensadora(nome, base, M, col):
    x, y, z = base
    caixa(nome, (1.15, 0.45, 0.75), (x, y, z + 0.375), M["condensadora"], col, bevel=0.015)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=0.27)
    for v in bm.verts:
        v.co = Vector((v.co.x + x, y - 0.231, v.co.y + z + 0.39))
    ob = objeto_malha(nome + " grade", bm, [M["grelha"]], col)
    bm = bmesh.new()
    for k in range(8):
        a = k * math.pi / 4
        bm_caixa(bm, (x + 0.12 * math.cos(a), y - 0.2, z + 0.39 + 0.12 * math.sin(a)), (0.2, 0.01, 0.06),
                 rot=Euler((0, -a, 0)))
    objeto_malha(nome + " hélice", bm, [M["metal_escuro"]], col)


def parabola(nome, raio, centro, rot, M, col, pe=None, prof=0.35):
    """Antena parabólica: prato paraboloide + braço do LNB + pedestal."""
    n_r, n_a = 10, 40
    verts, faces = [], []
    for i in range(n_r + 1):
        r = raio * i / n_r
        z = prof * (r / raio) ** 2
        for k in range(n_a):
            a = 2 * math.pi * k / n_a
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(n_r):
        for k in range(n_a):
            a, b = i * n_a + k, i * n_a + (k + 1) % n_a
            faces.append((a, b, b + n_a, a + n_a))
    ob = malha_arrays(nome, verts, faces, [M["branco_antena"]], col, suave=True)
    sol = ob.modifiers.new("Espessura", "SOLIDIFY")
    sol.thickness = 0.02
    ob.location = centro
    ob.rotation_euler = rot
    # braço e LNB
    bm = bmesh.new()
    f = raio * raio / (4 * prof)
    bm_tubo(bm, (0, -raio * 0.95, prof * 0.9), (0, 0, f), 0.015)
    bm_caixa(bm, (0, 0, f), (0.12, 0.12, 0.18))
    lnb = objeto_malha(nome + " LNB", bm, [M["galv"]], col)
    lnb.parent = ob
    if pe is not None:
        bm = bmesh.new()
        c = Vector(centro)
        bm_tubo(bm, (c.x, c.y + 0.25, pe), (c.x, c.y + 0.25, c.z - 0.2), 0.06)
        bm_caixa(bm, (c.x, c.y + 0.25, pe + 0.05), (0.5, 0.5, 0.1))
        objeto_malha(nome + " pedestal", bm, [M["galv"]], col)
    return ob


def escada_marinheiro(nome, base, altura, M, col, gaiola=True):
    x, y, z = base
    bm = bmesh.new()
    for dx in (-0.22, 0.22):
        bm_tubo(bm, (x + dx, y, z), (x + dx, y, z + altura), 0.02, lados=6)
    k = 0.3
    while k < altura:
        bm_tubo(bm, (x - 0.22, y, z + k), (x + 0.22, y, z + k), 0.012, lados=6)
        k += 0.3
    if gaiola:
        h = 2.4
        while h < altura:
            pts = []
            for a in np.linspace(0, math.pi, 9):
                pts.append((x + 0.36 * math.cos(a), y - 0.36 * math.sin(a) - 0.05, z + h))
            for i in range(len(pts) - 1):
                bm_tubo(bm, pts[i], pts[i + 1], 0.012, lados=5)
            h += 0.9
        for a in np.linspace(0, math.pi, 5):
            px, py = x + 0.36 * math.cos(a), y - 0.36 * math.sin(a) - 0.05
            bm_tubo(bm, (px, py, z + 2.4), (px, py, z + altura), 0.01, lados=5)
    return objeto_malha(nome, bm, [M["galv"]], col)


# ------------------------------------------------------------------ torre
def _meia_largura(z):
    t = TORRE
    if z <= t["z_afunila"]:
        k = (z - t["z0"]) / (t["z_afunila"] - t["z0"])
        return t["h0"] + (t["h1"] - t["h0"]) * k
    if z <= t["z_afunila"] + 2.0:
        k = (z - t["z_afunila"]) / 2.0
        return t["h1"] + (t["h_mastro"] - t["h1"]) * k
    return t["h_mastro"]


def torre(M, col):
    t = TORRE
    cx, cy = t["cx"], t["cy"]
    niveis = list(np.linspace(t["z0"], t["z_afunila"], 12)) + [t["z_afunila"] + 2.0] + \
        list(np.linspace(t["z_afunila"] + 2.0, t["z_topo"], 6))[1:]
    cantos = [(-1, -1), (1, -1), (1, 1), (-1, 1)]

    def canto(i, z):
        h = _meia_largura(z)
        sx, sy = cantos[i % 4]
        return Vector((cx + sx * h, cy + sy * h, z))

    bm = bmesh.new()
    for k in range(len(niveis) - 1):
        za, zb = niveis[k], niveis[k + 1]
        fr = k / (len(niveis) - 1)
        r_perna = 0.11 - 0.06 * fr
        aba = 0.075 - 0.035 * fr
        for i in range(4):
            bm_tubo(bm, canto(i, za), canto(i, zb), r_perna, r_perna * 0.97, lados=10, tampa=False)
        for i in range(4):
            a0, a1 = canto(i, za), canto(i + 1, za)
            b0, b1 = canto(i, zb), canto(i + 1, zb)
            bm_cantoneira(bm, a0, a1, aba, 0.008)
            # X duplo nos painéis grandes de baixo, X simples em cima
            if zb - za > 3.0 and k < 6:
                m0, m1 = a0.lerp(b0, 0.5), a1.lerp(b1, 0.5)
                bm_cantoneira(bm, m0, m1, aba * 0.8, 0.007)
                for (p, q) in ((a0, m1), (a1, m0), (m0, b1), (m1, b0)):
                    bm_cantoneira(bm, p, q, aba * 0.85, 0.007)
            else:
                bm_cantoneira(bm, a0, b1, aba * 0.85, 0.007)
                bm_cantoneira(bm, a1, b0, aba * 0.85, 0.007)
        if k % 2 == 0:
            # contraventamento horizontal (planta)
            for i in range(4):
                bm_cantoneira(bm, canto(i, za), canto(i, za).lerp(canto(i + 2, za), 0.3), aba * 0.7, 0.006)
    # topo
    zt = niveis[-1]
    for i in range(4):
        bm_cantoneira(bm, canto(i, zt), canto(i + 1, zt), 0.05, 0.007)
    # placas de base das pernas
    for i in range(4):
        p = canto(i, t["z0"])
        bm_caixa(bm, (p.x, p.y, p.z + 0.03), (0.5, 0.5, 0.06))
    ob = objeto_malha("Torre", bm, [M["torre"]], col)

    # escada central e cabos
    bm = bmesh.new()
    ex, ey = cx, cy - 0.25
    for dx in (-0.2, 0.2):
        bm_tubo(bm, (ex + dx, ey, t["z0"]), (ex + dx, ey, zt), 0.018, lados=6, tampa=False)
    z = t["z0"] + 0.3
    while z < zt:
        bm_tubo(bm, (ex - 0.2, ey, z), (ex + 0.2, ey, z), 0.011, lados=5, tampa=False)
        z += 0.3
    objeto_malha("Escada torre", bm, [M["galv"]], col)
    bm = bmesh.new()
    for k in range(7):
        dx = -0.45 + k * 0.08
        r = 0.018 + 0.01 * (k % 3)
        topo = 44.0 + (k * 3.1) % 18
        bm_tubo(bm, (ex + dx, ey + 0.18, t["z0"] - 0.2), (ex + dx, ey + 0.18, topo), r, lados=6, tampa=False)
    objeto_malha("Cabos torre", bm, [M["fio"]], col)

    # plataformas laranja (como caixas em volta do mastro)
    for zp in (t["z_afunila"] + 0.2, 60.0):
        h = _meia_largura(zp) + 0.15
        e = h + 0.9
        bm = bmesh.new()
        bm_caixa(bm, (cx, cy, zp), (2 * e, 2 * e, 0.06))
        objeto_malha(f"Piso plataforma {zp:.0f}", bm, [M["grelha"]], col)
        bm = bmesh.new()
        quina = [Vector((cx + sx * e, cy + sy * e, zp)) for (sx, sy) in cantos]
        for i in range(4):
            a, b = quina[i], quina[(i + 1) % 4]
            for hz in (0.12, 0.6, 1.1):
                bm_tubo(bm, a + Vector((0, 0, hz)), b + Vector((0, 0, hz)), 0.022 if hz > 0.2 else 0.035, lados=6,
                        tampa=False)
            n_m = 5
            for k in range(1, n_m):
                pm = a.lerp(b, k / n_m)
                bm_tubo(bm, pm, pm + Vector((0, 0, 1.1)), 0.018, lados=6, tampa=False)
        for p_ in quina:
            bm_tubo(bm, p_, p_ + Vector((0, 0, 1.15)), 0.03, lados=8)
        objeto_malha(f"Plataforma {zp:.0f}", bm, [M["laranja"]], col)

    # antenas de micro-ondas (tambores) e parábolas grandes
    tambores = [(52.0, -1, -1, 205), (54.5, 1, -1, 320), (57.0, -1, 1, 140), (50.5, 1, 1, 30), (63.0, -1, -1, 250)]
    for i, (zz, sx, sy, az) in enumerate(tambores):
        h = _meia_largura(zz)
        antena_tambor(f"Tambor {i}", (cx + sx * (h + 0.75), cy + sy * (h + 0.75), zz), math.radians(az), 0.62, M, col)
    parabola("Parábola torre 1", 0.95, (cx - 2.4, cy - 1.4, 40.5), Euler((math.radians(95), 0, math.radians(200))), M, col)
    parabola("Parábola torre 2", 0.75, (cx - 2.0, cy - 0.9, 43.0), Euler((math.radians(92), 0, math.radians(215))), M, col)
    # antena de TV no topo: painéis brancos + para-raios + luz vermelha
    bm = bmesh.new()
    bm_tubo(bm, (cx, cy, zt), (cx, cy, zt + 7.0), 0.16, 0.12, lados=12)
    for nv in range(3):
        zc = zt + 1.3 + nv * 1.9
        for i in range(4):
            a = i * math.pi / 2
            bm_caixa(bm, (cx + 0.32 * math.cos(a), cy + 0.32 * math.sin(a), zc), (0.12 if i % 2 == 0 else 0.55,
                     0.55 if i % 2 == 0 else 0.12, 1.5))
    bm_tubo(bm, (cx, cy, zt + 7.0), (cx, cy, zt + 9.0), 0.02)
    objeto_malha("Antena TV", bm, [M["branco_antena"]], col)
    for zz, raio in ((zt + 7.1, 0.12), (zt + 0.3, 0.09), (36.0, 0.09)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, location=(cx + (0 if zz > zt else _meia_largura(zz)),
                                                                    cy - (0 if zz > zt else _meia_largura(zz)), zz))
        lu = bpy.context.active_object
        lu.data.materials.append(M["lampada_vermelha"])
        for c in lu.users_collection:
            c.objects.unlink(lu)
        col.objects.link(lu)
    return ob


def antena_tambor(nome, centro, azimute, raio, M, col):
    """Antena de micro-ondas com radome (tambor branco) e suporte."""
    bm = bmesh.new()
    bm_tubo(bm, (0, 0, 0), (0, -0.45, 0), raio, raio, lados=32)
    ob = objeto_malha(nome, bm, [M["branco_antena"]], col)
    ob.location = centro
    ob.rotation_euler = (0, 0, azimute)
    bm = bmesh.new()
    bm_caixa(bm, (0, 0.2, 0), (0.12, 0.4, 0.12))
    sup = objeto_malha(nome + " suporte", bm, [M["galv"]], col)
    sup.parent = ob
    return ob


# ------------------------------------------------------------------ prédio e escada de entrada
def predio_e_escada(M, col):
    e, pt = ESCADA, PATIO
    # prédio principal acima da rua (2 andares), branco com brises verticais; o térreo (recepção) fica abaixo
    x0, x1, y0, y1 = -36.5, -6.3, pt["y1"], 26.0
    caixa("Prédio", (x1 - x0, y1 - y0, 7.2), ((x0 + x1) / 2, (y0 + y1) / 2, 3.6), M["predio"], col, bevel=0.02)
    caixa("Platibanda", (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.6), ((x0 + x1) / 2, (y0 + y1) / 2, 7.5), M["predio"], col, bevel=0.01)
    bm = bmesh.new()
    for xx in np.arange(x0 + 0.8, x1 - 0.5, 1.2):
        bm_caixa(bm, (xx, y0 - 0.35, 3.75), (0.18, 0.7, 6.9))
    objeto_malha("Brises", bm, [M["predio"]], col)
    bm = bmesh.new()
    for zz in (1.8, 5.2):
        bm_caixa(bm, ((x0 + x1) / 2, y0 - 0.02, zz), (x1 - x0 - 0.6, 0.04, 1.6))
    objeto_malha("Janelas prédio", bm, [M["vidro_escuro"]], col)

    # pátio rebaixado: piso e muros de arrimo em grafiato, com guarda-corpo no nível da rua
    zb = e["z_base"]
    caixa("Pátio baixo piso", (pt["x1"] - pt["x0"], pt["y1"] - pt["y0"] + 0.2, 0.2),
          ((pt["x0"] + pt["x1"]) / 2, (pt["y0"] + pt["y1"]) / 2 + 0.1, zb - 0.1), M["degrau"], col)
    bm = bmesh.new()
    hz = -zb + 0.9
    zc = (zb + 0.9) / 2
    bm_caixa(bm, (pt["x0"] - 0.12, (pt["y0"] + pt["y1"]) / 2 - 0.12, zc), (0.24, pt["y1"] - pt["y0"] + 0.24, hz))
    bm_caixa(bm, (pt["x1"] + 0.12, (pt["y0"] + pt["y1"]) / 2 - 0.12, zc), (0.24, pt["y1"] - pt["y0"] + 0.24, hz))
    bm_caixa(bm, ((pt["x0"] - 0.24 + e["x0"] - 0.24) / 2, pt["y0"] - 0.12, zc), (e["x0"] - 0.24 - pt["x0"] + 0.24, 0.24, hz))
    bm_caixa(bm, ((e["x1"] + 0.24 + pt["x1"] + 0.24) / 2, pt["y0"] - 0.12, zc), (pt["x1"] + 0.24 - e["x1"] - 0.24, 0.24, hz))
    for xw in (e["x0"] - 0.12, e["x1"] + 0.12):
        # começam em y=0,5 para deixar a folga por onde o portão desliza
        bm_caixa(bm, (xw, (0.5 + pt["y0"]) / 2, zc), (0.24, pt["y0"] - 0.5, hz))
    objeto_malha("Paredes escada e pátio", bm, [M["grafiato"]], col)

    # escada: 20 espelhos de 18 cm descendo em +y, alinhada com a porta
    nd = 20
    alt = -zb / nd
    passo = (e["y_base"] - e["y_topo"]) / nd
    bm = bmesh.new()
    bm2 = bmesh.new()
    for k in range(nd):
        ztopo = -alt * (k + 1)
        yy0 = e["y_topo"] + k * passo
        bm_caixa(bm, ((e["x0"] + e["x1"]) / 2, yy0 + passo / 2 + 0.01, ztopo - 0.3), (e["x1"] - e["x0"], passo + 0.02, 0.6))
        bm_caixa(bm2, ((e["x0"] + e["x1"]) / 2, yy0 + 0.06, ztopo + 0.002), (e["x1"] - e["x0"] - 0.3, 0.05, 0.004))
    bm_caixa(bm, ((e["x0"] + e["x1"]) / 2, (T_MURO + e["y_topo"]) / 2, -0.1), (e["x1"] - e["x0"], e["y_topo"] - T_MURO + 0.02, 0.2))
    objeto_malha("Escada degraus", bm, [M["degrau"]], col)
    objeto_malha("Escada antiderrapante", bm2, [M["antiderrapante"]], col)

    # guarda-corpos no nível da rua (escada e pátio)
    bm = bmesh.new()
    lin = [((e["x0"] - 0.12, T_MURO + 0.3), (e["x0"] - 0.12, pt["y0"] - 0.12)),
           ((e["x1"] + 0.12, T_MURO + 0.3), (e["x1"] + 0.12, pt["y0"] - 0.12)),
           ((pt["x0"] - 0.12, pt["y0"] - 0.12), (e["x0"] - 0.12, pt["y0"] - 0.12)),
           ((e["x1"] + 0.12, pt["y0"] - 0.12), (pt["x1"] + 0.12, pt["y0"] - 0.12)),
           ((pt["x0"] - 0.12, pt["y0"] - 0.12), (pt["x0"] - 0.12, pt["y1"])),
           ((pt["x1"] + 0.12, pt["y0"] - 0.12), (pt["x1"] + 0.12, pt["y1"]))]
    for (a, b) in lin:
        pa, pb = Vector((a[0], a[1], 0.9 + 1.0)), Vector((b[0], b[1], 0.9 + 1.0))
        bm_tubo(bm, pa, pb, 0.024)
        L = (pb - pa).length
        for k in range(int(L / 1.3) + 2):
            p = pa.lerp(pb, min(1.0, k * 1.3 / max(L, 0.01)))
            bm_tubo(bm, Vector((p.x, p.y, 0.9)), p, 0.02)
    objeto_malha("Guarda-corpo escada", bm, [M["corrimao"]], col)
    # corrimãos inclinados dos dois lados
    bm = bmesh.new()
    for xr, lado in ((e["x0"] + 0.05, 1), (e["x1"] - 0.05, -1)):
        p0 = Vector((xr, e["y_topo"] - 0.35, 0.9))
        p1 = Vector((xr, e["y_base"] + 0.25, zb + 0.9))
        bm_tubo(bm, p0, p1, 0.021, lados=10)
        for k in np.linspace(0.04, 0.96, 6):
            p = p0.lerp(p1, k)
            bm_tubo(bm, p, Vector((p.x - lado * 0.05, p.y, p.z - 0.06)), 0.01)
    objeto_malha("Corrimãos", bm, [M["corrimao"]], col)
    # marquise sobre a porta da recepção
    caixa("Marquise entrada", (3.4, 1.5, 0.16), ((e["x0"] + e["x1"]) / 2, pt["y1"] - 0.75, -0.62), M["predio"], col, bevel=0.01)


# ------------------------------------------------------------------ postes e fiação
def poste(nome, pos, M, col, transformador=False, luminaria=True, giro=0.0):
    x, y = pos
    bm = bmesh.new()
    bm_tubo(bm, (x, y, -0.2), (x, y, 11.0), 0.17, 0.10, lados=12)
    obp = objeto_malha(nome, bm, [M["poste"]], col)
    bm = bmesh.new()
    # cruzeta (perpendicular à rua, eixo y) e isoladores
    bm_caixa(bm, (x, y, 10.55), (0.1, 2.0, 0.1))
    for dy in (-0.85, 0.0, 0.85):
        bm_tubo(bm, (x, y + dy, 10.6), (x, y + dy, 10.78), 0.04, 0.03, lados=8)
    # armação secundária
    bm_caixa(bm, (x, y - 0.14, 8.0), (0.05, 0.05, 1.1))
    for k in range(4):
        bm_tubo(bm, (x - 0.06, y - 0.16, 7.6 + k * 0.27), (x + 0.06, y - 0.16, 7.6 + k * 0.27), 0.03, lados=8)
    # caixas de telecom
    bm_caixa(bm, (x, y - 0.2, 5.6), (0.28, 0.16, 0.42))
    bm_caixa(bm, (x + 0.05, y + 0.18, 6.4), (0.22, 0.14, 0.3))
    objeto_malha(nome + " ferragens", bm, [M["galv"]], col)
    if transformador:
        bm = bmesh.new()
        bm_tubo(bm, (x, y + 0.55, 8.6), (x, y + 0.55, 9.6), 0.36, lados=20)
        for k in range(3):
            bm_tubo(bm, (x - 0.2 + k * 0.2, y + 0.55, 9.6), (x - 0.2 + k * 0.2, y + 0.55, 9.85), 0.04)
        bm_caixa(bm, (x, y + 0.2, 9.0), (0.1, 0.4, 0.1))
        objeto_malha(nome + " transformador", bm, [M["galv"]], col)
    if luminaria:
        bm = bmesh.new()
        pts = [(x, y, 8.6), (x, y - 0.6, 9.0), (x, y - 1.8, 9.15), (x, y - 2.6, 9.15)]
        for a, b in zip(pts[:-1], pts[1:]):
            bm_tubo(bm, a, b, 0.03, lados=8)
        bm_caixa(bm, (x, y - 2.85, 9.12), (0.32, 0.65, 0.14))
        objeto_malha(nome + " braço", bm, [M["galv"]], col)
    return obp


def postes_e_fiacao(M, col):
    xs = [-150.0, -118.0, -86.0, -55.0, -22.5, 14.3, 44.0, 74.0, 104.0, 134.0]
    yp = Y_MEIO_FIO + 0.35
    for i, x in enumerate(xs):
        poste(f"Poste {i}", (x, yp), M, col, transformador=(i == 4), luminaria=(i % 2 == 0))
    # postes do outro lado (iluminação)
    for i, x in enumerate([-100.0, -40.0, 20.0, 80.0]):
        p = poste(f"Poste oposto {i}", (x, -16.85), M, col, luminaria=False)
    # fios ao longo da rua
    fios_pretos, fios_al = [], []
    for a, b in zip(xs[:-1], xs[1:]):
        for dy, z, fl in ((-0.85, 10.78, 0.35), (0.0, 10.78, 0.35), (0.85, 10.78, 0.35)):
            fios_al.append(catenaria((a, yp + dy, z), (b, yp + dy, z), fl, 20))
        for k in range(4):
            z = 7.6 + k * 0.27
            fios_pretos.append(catenaria((a, yp - 0.2, z), (b, yp - 0.2, z), 0.45 + 0.05 * k, 20))
        for k, (dz, fl) in enumerate(((5.95, 0.6), (6.1, 0.75), (6.25, 0.55), (6.4, 0.9), (5.8, 1.0), (6.55, 0.7))):
            fios_pretos.append(catenaria((a, yp - 0.12 + 0.04 * k, dz), (b, yp - 0.12 + 0.04 * k, dz), fl, 20))
    curvas_multiplas("Fios média tensão", fios_al, 0.007, [M["fio_aluminio"]], col)
    curvas_multiplas("Fios baixa tensão", fios_pretos, 0.009, [M["fio"]], col)
    # cabos grossos de telecom com "rolos" de reserva
    grossos = []
    for a, b in zip(xs[:-1], xs[1:]):
        grossos.append(catenaria((a, yp - 0.05, 6.0), (b, yp - 0.05, 6.0), 0.8, 24))
    curvas_multiplas("Cabos telecom", grossos, 0.016, [M["fio"]], col)
    bm = bmesh.new()
    for x in xs[3:7]:
        for k in range(10):
            a = 2 * math.pi * k / 10
            b = 2 * math.pi * (k + 1) / 10
            bm_tubo(bm, (x + 1.2 + 0.35 * math.cos(a), yp - 0.05, 5.6 + 0.35 * math.sin(a)),
                    (x + 1.2 + 0.35 * math.cos(b), yp - 0.05, 5.6 + 0.35 * math.sin(b)), 0.03, lados=6)
    objeto_malha("Reserva de cabo", bm, [M["fio"]], col)
    # ramais atravessando a rua para as casas
    ramais = []
    for x in xs[2:8]:
        for dx in (-6.0, 5.0):
            ramais.append(catenaria((x, yp - 0.2, 7.8), (x + dx, -21.0, 4.6), 0.5, 16))
    curvas_multiplas("Ramais", ramais, 0.006, [M["fio"]], col)
    # placa de proibido estacionar (como no Street View)
    plano_uv("Placa proibido estacionar", 0.5, 0.5, (-22.5, yp - 0.2, 2.7), (math.pi / 2, 0, 0), [M["placa_rua"]], col)
    caixa("Placa abraçadeira", (0.06, 0.04, 0.3), (-22.5, yp - 0.15, 2.7), M["galv"], col)


# ------------------------------------------------------------------ vizinhança
CORES_CASA = [(0.85, 0.83, 0.76), (0.86, 0.76, 0.55), (0.80, 0.62, 0.50), (0.70, 0.78, 0.70), (0.65, 0.72, 0.80),
              (0.88, 0.86, 0.82), (0.75, 0.73, 0.70), (0.90, 0.80, 0.62), (0.62, 0.42, 0.36)]


def casa(nome, x, y, larg, prof, andares, cor_mat, M, col, frente=-1, muro_frente=True, rot=0.0):
    """Casa simples: corpo, telhado de 4 águas em cerâmica, janelas, muro e portão na frente."""
    h = 2.9 * andares
    bm = bmesh.new()
    bm_caixa(bm, (x, y, h / 2), (larg, prof, h))
    ob = objeto_malha(nome, bm, [cor_mat], col)
    chanfro(ob, 0.01, 1)
    # telhado
    beiral = 0.5
    lx, ly = larg / 2 + beiral, prof / 2 + beiral
    alt_t = min(larg, prof) * 0.22
    cume = max(0.0, (larg - prof) / 2) if larg > prof else 0.0
    verts = [(x - lx, y - ly, h), (x + lx, y - ly, h), (x + lx, y + ly, h), (x - lx, y + ly, h),
             (x - cume, y, h + alt_t), (x + cume, y, h + alt_t)]
    if larg <= prof:
        cume = (prof - larg) / 2
        verts[4] = (x, y - cume, h + alt_t)
        verts[5] = (x, y + cume, h + alt_t)
        faces = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    else:
        faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
    tel = malha_arrays(nome + " telhado", verts, faces, [M["telha"]], col)
    sol = tel.modifiers.new("Esp", "SOLIDIFY")
    sol.thickness = 0.08
    # janelas na fachada
    bm = bmesh.new()
    yf = y + frente * (prof / 2 + 0.01)
    for a in range(andares):
        for k in range(max(1, int(larg / 3.2))):
            xx = x - larg / 2 + (k + 0.5) * larg / max(1, int(larg / 3.2))
            bm_caixa(bm, (xx, yf, 1.5 + a * 2.9), (1.3, 0.04, 1.1))
    objeto_malha(nome + " janelas", bm, [M["vidro_escuro"]], col)
    if muro_frente:
        ym = y + frente * (prof / 2 + 3.5)
        bm = bmesh.new()
        bm_caixa(bm, (x - larg * 0.25 - 0.6, ym, 0.95), (larg * 0.5 + 1.0, 0.18, 1.9))
        bm_caixa(bm, (x + larg * 0.25 + 1.6, ym, 0.95), (larg * 0.5 - 1.0, 0.18, 1.9))
        objeto_malha(nome + " muro", bm, [cor_mat], col)
        bm = bmesh.new()
        bm_caixa(bm, (x + 0.9, ym, 0.95), (2.6, 0.06, 1.85))
        objeto_malha(nome + " portão", bm, [M["metal_escuro"]], col)
    return ob


def vizinhanca(M, col):
    mats = [mat_pintura(f"Casa cor {i}", c, rough=0.85, sujeira=0.4, z_sujeira=0.8, manchas=0.2,
                        cor_mancha=(0.5, 0.45, 0.4)) for i, c in enumerate(CORES_CASA)]
    r = random.Random(7)
    # fileira do outro lado da rua
    x = -140.0
    i = 0
    while x < 140.0:
        larg = r.uniform(8.0, 12.0)
        prof = r.uniform(9.0, 14.0)
        if abs(x) < 400:
            casa(f"Casa frente {i}", x + larg / 2, -19.5 - 3.5 - prof / 2, larg, prof, r.choice([1, 1, 2]),
                 r.choice(mats), M, col, frente=1)
        x += larg + r.uniform(1.0, 3.0)
        i += 1
    # as quadras de trás ficam com o bairro procedural (cidade.py)
    # rua lateral (direita) e fundos do terreno
    y = 6.0
    while y < 110.0:
        larg = r.uniform(9.0, 12.0)
        prof = r.uniform(10.0, 13.0)
        casa(f"Casa lateral {i}", 35.5 + 3.5 + prof / 2, y + larg / 2, prof, larg, r.choice([1, 2]), r.choice(mats), M, col,
             frente=-1, muro_frente=False)
        y += larg + r.uniform(1.5, 3.0)
        i += 1
    for fila, yb in enumerate([52.0, 80.0]):
        x = -70.0
        while x < 20.0:
            larg = r.uniform(9.0, 13.0)
            prof = r.uniform(9.0, 12.0)
            casa(f"Casa fundos {i}", x + larg / 2, yb + prof / 2, larg, prof, r.choice([1, 2]), r.choice(mats), M, col,
                 frente=-1, muro_frente=False)
            x += larg + r.uniform(2.0, 5.0)
            i += 1
    # prédios altos ao longe (centro de Taubaté)
    m_ap = mat_pintura("Prédio apto", (0.78, 0.76, 0.72), rough=0.8, sujeira=0.2, z_sujeira=3.0)
    for k in range(14):
        ang = r.uniform(-2.6, 0.4)
        dist = r.uniform(350.0, 1400.0)
        x, y = dist * math.cos(ang), dist * math.sin(ang)
        alt = r.uniform(20.0, 55.0)
        caixa(f"Prédio longe {k}", (r.uniform(14, 24), r.uniform(12, 20), alt), (x, y, alt / 2), m_ap, col)
    # morros em volta do vale
    morros(M, col)


def morros(M, col):
    """Serras no horizonte do Vale do Paraíba: a Mantiqueira (atrás da sede, +y) mais alta e recortada,
    a serra do Mar (do outro lado) mais baixa. Ficam a 14-40 km e somem na névoa."""
    n_a, n_r = 720, 14
    verts, faces = [], []
    rng = np.random.default_rng(3)
    fases = rng.uniform(0, 2 * np.pi, 24)
    for i in range(n_r + 1):
        fr = i / n_r
        rr = 14000.0 + 26000.0 * fr
        for k in range(n_a):
            a = 2 * math.pi * k / n_a
            h = 0.0
            for j in range(24):
                h += math.sin(a * (j * 1.7 + 3) + fases[j] + fr * (j % 5)) / (j + 1) ** 0.9
            norte = max(0.0, math.sin(a))
            alto = (380.0 + 300.0 * h) * (0.55 + 1.35 * norte ** 1.5)
            perfil = math.sin(math.pi * min(1.0, fr * 1.25)) ** 0.6
            alt = max(0.0, alto * perfil)
            verts.append((rr * math.cos(a), rr * math.sin(a), alt - 40.0))
    for i in range(n_r):
        for k in range(n_a):
            a, b = i * n_a + k, i * n_a + (k + 1) % n_a
            faces.append((a, b, b + n_a, a + n_a))
    malha_arrays("Morros", verts, faces, [M["morro"]], col, suave=True)


# ------------------------------------------------------------------ céu e sol
def ceu(sc, elevacao=74.0, azimute=-130.0, forca_ceu=0.06, forca_sol=4.6):
    """Céu de meio-dia (Sky Texture física) + Sol (luz direta) + nuvens procedurais no fundo.
    A textura de céu tem radiância ~4,5 com força 1; forca_ceu=0,06 deixa a luz do céu ~1/5 da luz do sol
    num plano horizontal, como num dia limpo. O sol da textura fica em azimute-90° (convenção do Blender)."""
    w = bpy.data.worlds.get("Céu meio-dia") or bpy.data.worlds.new("Céu meio-dia")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    n = Nos(nt)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    sky = n.no("ShaderNodeTexSky", _a={"sky_type": "MULTIPLE_SCATTERING", "sun_disc": False,
                                       "sun_elevation": math.radians(elevacao), "sun_rotation": math.radians(azimute - 90.0),
                                       "altitude": 600.0, "air_density": 1.0, "aerosol_density": 1.3,
                                       "ozone_density": 1.0})
    # nuvens: projeção no plano das nuvens, ruído fBm com limiar
    tc = n.no("ShaderNodeTexCoord")
    d = n.o(tc, "Generated")
    sep = n.no("ShaderNodeSeparateXYZ", Vector=d)
    dz = n.math("MAXIMUM", n.o(sep, "Z"), 0.02)
    px = n.math("DIVIDE", n.o(sep, "X"), dz)
    py = n.math("DIVIDE", n.o(sep, "Y"), dz)
    comb = n.no("ShaderNodeCombineXYZ", X=px, Y=py, Z=0.0)
    mp = n.no("ShaderNodeMapping", Vector=n.o(comb), Scale=(0.55, 0.55, 0.55), Location=(3.0, 1.0, 0))
    r1 = ruido(n, 1.3, 8.0, 0.58, n.o(mp))
    r2 = ruido(n, 6.0, 4.0, 0.5, n.o(mp))
    cob = n.math("ADD", n.o(r1, "Fac"), n.math("MULTIPLY", n.math("SUBTRACT", n.o(r2, "Fac"), 0.5), 0.25))
    nuv = n.rampa(cob, [(0.0, (0, 0, 0)), (0.56, (0, 0, 0)), (0.68, (0.75, 0.75, 0.75)), (0.80, (1, 1, 1))])
    hor = n.math("SMOOTH_MIN" if False else "MULTIPLY", n.math("DIVIDE", n.math("SUBTRACT", n.o(sep, "Z"), 0.03), 0.25, clamp=True), 1.0)
    fn = n.math("MULTIPLY", n.o(nuv), hor)
    bg = n.no("ShaderNodeBackground", Color=n.o(sky), Strength=forca_ceu)
    # cor das nuvens: branco iluminado com base levemente acinzentada
    base_n = n.mix(n.math("MULTIPLY", n.o(r2, "Fac"), 1.0), (0.80, 0.82, 0.86), (1.0, 1.0, 1.0))
    # nuvem iluminada pelo sol: radiância de uma superfície branca difusa sob o sol
    bgn = n.no("ShaderNodeBackground", Color=base_n, Strength=forca_sol * 0.8 / math.pi)
    mx = n.no("ShaderNodeMixShader", Fac=n.math("MULTIPLY", fn, 0.92))
    n.ligar(bg.outputs[0], mx.inputs[1])
    n.ligar(bgn.outputs[0], mx.inputs[2])
    n.ligar(mx.outputs[0], out.inputs[0])

    # sol
    sol = bpy.data.lights.get("Sol") or bpy.data.lights.new("Sol", "SUN")
    sol.energy = forca_sol
    sol.angle = math.radians(0.6)
    sol.color = (1.0, 0.97, 0.93)
    ob = bpy.data.objects.get("Sol") or bpy.data.objects.new("Sol", sol)
    if ob.name not in sc.collection.objects:
        sc.collection.objects.link(ob)
    el, az = math.radians(elevacao), math.radians(azimute)
    dirv = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    ob.rotation_euler = dirv.to_track_quat("Z", "Y").to_euler()
    return w, ob


def construir(sc):
    col = colecao("EXTERIOR")
    M = materiais()
    chao_e_rua(M, col)
    portoes = muro(M, col)
    bloco_e_placa(M, col)
    torre(M, col)
    predio_e_escada(M, col)
    postes_e_fiacao(M, col)
    vizinhanca(M, col)
    return M, portoes
