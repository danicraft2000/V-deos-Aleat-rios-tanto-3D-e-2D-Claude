"""Estúdio do Link Vanguarda (2012), numa coleção própria e sem o exterior: cenário branco facetado com cinco
telas do logo e o letreiro de LED vermelho correndo ("CENTRAL VANGUARDA"), sanca azul, bancada branca curva
sobre um tablado redondo com o V arco-íris na frente, três câmeras com teleprompter, grid de iluminação com
fresnéis e softboxes, monitores suspensos e relógio de LED."""
import math

import bmesh
import bpy
from mathutils import Vector, Euler

from base import (colecao, mat_simples, mat_imagem, mat_emissao, objeto_malha, malha_arrays, bm_caixa, bm_tubo,
                  bm_prisma, caixa, chanfro, plano_uv, curva)

C_SET = Vector((0.0, -0.4, 0.0))       # centro do polígono do cenário
R_SET = 4.3                            # apótema (distância do centro à face de cada faceta)
ANG_SET = (-64.0, -32.0, 0.0, 32.0, 64.0)
MEIO = 16.0                            # meia abertura angular de cada faceta
L_FACETA = 2 * R_SET * math.tan(math.radians(MEIO))
H_SET = 3.25
Z_LED0, Z_LED1 = 2.50, 2.92
Z_TELA, L_TELA, A_TELA = 1.72, 1.60, 0.90
D_BANC = Vector((0.0, 3.0, 0.0))       # centro dos arcos da bancada
R_IN, R_OUT = 1.15, 2.05
PHI0, PHI1 = -160.0, -20.0
C_TABLADO, R_TABLADO = Vector((0.0, 1.5, 0.0)), 2.35
Z_TABLADO = 0.16
Z_TAMPO = Z_TABLADO + 0.76
ALVO = Vector((0.0, 1.75, 1.15))       # centro de interesse (bancada)
CAMERAS = [(-2.9, -2.1), (-0.95, -3.0), (2.5, -2.3)]
VEL_LETREIRO = 0.55                    # m/s do texto no letreiro


def faceta(a):
    """Centro da face, tangente (aponta para +x visto de frente) e normal para fora de uma faceta."""
    ar = math.radians(a)
    fora = Vector((math.sin(ar), math.cos(ar), 0.0))
    tg = Vector((math.cos(ar), -math.sin(ar), 0.0))
    return C_SET + fora * R_SET, tg, fora


def pf(a, u, v, z):
    """Ponto no sistema da faceta: u ao longo da face, v para fora (negativo = para o estúdio), z altura."""
    pc, tg, fora = faceta(a)
    return pc + tg * u + fora * v + Vector((0.0, 0.0, z))


def materiais():
    S = {}
    S["branco_set"] = mat_simples("Cenário branco", (0.84, 0.85, 0.87), rough=0.30, coat=0.25)
    S["bancada"] = mat_simples("Bancada branca", (0.88, 0.88, 0.89), rough=0.16, coat=0.6)
    S["tablado"] = mat_simples("Tablado", (0.78, 0.79, 0.81), rough=0.22, coat=0.35)
    S["piso"] = mat_simples("Piso estúdio", (0.30, 0.31, 0.33), rough=0.22, coat=0.25)
    S["parede"] = mat_simples("Parede estúdio", (0.60, 0.61, 0.63), rough=0.85)
    S["acustico"] = mat_simples("Parede acústica", (0.03, 0.031, 0.035), rough=0.95)
    S["teto"] = mat_simples("Teto estúdio", (0.015, 0.015, 0.017), rough=0.95)
    S["faixa_led"] = mat_simples("Faixa do letreiro", (0.008, 0.009, 0.014), rough=0.12, coat=0.8)
    S["moldura"] = mat_simples("Moldura tela", (0.012, 0.012, 0.014), rough=0.35)
    S["tela_logo"] = mat_imagem("Tela Link Vanguarda", "link_vanguarda.png", emissao=2.0, ext="EXTEND")
    S["letreiro"] = mat_imagem("Letreiro LED", "led_central.png", emissao=3.2, ext="REPEAT", mapeamento={"loc": (0, 0, 0)})
    S["azul"] = mat_emissao("Sanca azul", (0.30, 0.56, 1.0), 7.0)
    S["azul_base"] = mat_emissao("Luz azul da bancada", (0.22, 0.45, 1.0), 4.0)
    S["azul_piso"] = mat_emissao("Luz azul rodapé", (0.22, 0.45, 1.0), 2.5)
    S["bancada_v"] = mat_imagem("Frente da bancada V", "bancada_v.png", rough=0.2, coat=0.5, ext="EXTEND")
    S["metal"] = mat_simples("Metal grid", (0.28, 0.28, 0.29), rough=0.4, metal=1.0)
    S["preto"] = mat_simples("Preto fosco", (0.016, 0.016, 0.018), rough=0.55)
    S["grafite"] = mat_simples("Corpo câmera", (0.09, 0.095, 0.10), rough=0.42, metal=0.3)
    S["laranja"] = mat_simples("Trava laranja", (0.85, 0.33, 0.04), rough=0.4)
    S["lente"] = mat_simples("Vidro da lente", (0.01, 0.01, 0.014), rough=0.04, coat=1.0)
    S["luz_fresnel"] = mat_emissao("Lente fresnel", (1.0, 0.9, 0.78), 30.0)
    S["luz_soft"] = mat_emissao("Softbox", (0.93, 0.96, 1.0), 12.0)
    S["relogio"] = mat_imagem("Relógio LED do estúdio", "relogio_led.png", emissao=3.0, ext="EXTEND")
    S["tv1"] = mat_imagem("Monitor do estúdio 1", "tv_previsao.png", emissao=1.6, ext="EXTEND")
    S["tv2"] = mat_imagem("Monitor do estúdio 2", "tv_barras.png", emissao=1.6, ext="EXTEND")
    S["visor"] = mat_imagem("Visor da câmera", "link_vanguarda.png", emissao=1.4, ext="EXTEND")
    S["tecido"] = mat_simples("Tecido preto", (0.010, 0.010, 0.010), rough=0.95)
    S["notebook"] = mat_simples("Notebook", (0.07, 0.07, 0.075), rough=0.3, metal=0.6)
    S["papel"] = mat_simples("Papel estúdio", (0.86, 0.86, 0.83), rough=0.8)
    S["cadeira"] = mat_simples("Cadeira branca", (0.86, 0.86, 0.87), rough=0.3, coat=0.3)
    S["borracha"] = mat_simples("Borracha", (0.02, 0.02, 0.02), rough=0.7)
    return S


# ------------------------------------------------------------------ sala
def sala(S, col):
    caixa("Piso estúdio", (20.0, 18.0, 0.1), (0.0, -1.5, -0.05), S["piso"], col)
    caixa("Teto estúdio", (20.0, 18.0, 0.1), (0.0, -1.5, 5.45), S["teto"], col)
    bm = bmesh.new()
    bm_caixa(bm, (0.0, 7.55, 2.7), (20.0, 0.1, 5.4))
    bm_caixa(bm, (0.0, -10.55, 2.7), (20.0, 0.1, 5.4))
    for sx in (-1, 1):
        bm_caixa(bm, (sx * 10.05, -1.5, 3.95), (0.1, 18.0, 2.9))
    objeto_malha("Paredes acústicas", bm, [S["acustico"]], col)
    bm = bmesh.new()
    for sx in (-1, 1):
        bm_caixa(bm, (sx * 10.05, -1.5, 1.25), (0.1, 18.0, 2.5))
    objeto_malha("Paredes estúdio", bm, [S["parede"]], col)


# ------------------------------------------------------------------ cenário facetado
def _anel(r_in, r_out, z0, z1, ang0, ang1, passos):
    """Prisma poligonal (trecho do polígono do cenário) entre os apótemas r_in e r_out."""
    poli_ext, poli_int = [], []
    for k in range(passos + 1):
        b = math.radians(ang0 + (ang1 - ang0) * k / passos)
        poli_ext.append((C_SET.x + r_out / math.cos(math.radians(MEIO)) * math.sin(b),
                         C_SET.y + r_out / math.cos(math.radians(MEIO)) * math.cos(b)))
        poli_int.append((C_SET.x + r_in / math.cos(math.radians(MEIO)) * math.sin(b),
                         C_SET.y + r_in / math.cos(math.radians(MEIO)) * math.cos(b)))
    return poli_ext + list(reversed(poli_int))


def _faces_internas(nome, z0, z1, mat, col, recuo=0.003, raio=R_SET):
    """Faixa (emissiva) colada na face interna do cenário, de z0 a z1, em todas as facetas."""
    verts, faces = [], []
    for a in ANG_SET:
        base = len(verts)
        L = 2 * raio * math.tan(math.radians(MEIO))
        pc, tg, fora = faceta(a)
        pc = C_SET + fora * (raio - recuo)
        for (u, z) in ((-L / 2, z0), (L / 2, z0), (L / 2, z1), (-L / 2, z1)):
            verts.append(tuple(pc + tg * u + Vector((0, 0, z))))
        faces.append((base, base + 1, base + 2, base + 3))
    return malha_arrays(nome, verts, faces, [mat], col)


def cenario(S, col):
    ang0, ang1 = ANG_SET[0] - MEIO, ANG_SET[-1] + MEIO
    bm = bmesh.new()
    bm_prisma(bm, _anel(R_SET, R_SET + 0.12, 0, H_SET, ang0, ang1, len(ANG_SET)), 0.0, H_SET, plano="XY")
    objeto_malha("Cenário facetas", bm, [S["branco_set"]], col)
    # coroa (sanca) no alto, avançando 0,56 m, com a frente em azul luminoso
    bm = bmesh.new()
    bm_prisma(bm, _anel(R_SET - 0.56, R_SET + 0.12, 0, 0, ang0, ang1, len(ANG_SET)), H_SET, H_SET + 0.16, plano="XY")
    objeto_malha("Cenário coroa", bm, [S["branco_set"]], col)
    _faces_internas("Sanca azul", H_SET + 0.02, H_SET + 0.14, S["azul"], col, raio=R_SET - 0.56)
    # filete azul por baixo da coroa (lava a faixa do letreiro) e rodapé luminoso
    verts, faces = [], []
    for a in ANG_SET:
        b = len(verts)
        L = 2 * (R_SET - 0.5) * math.tan(math.radians(MEIO)) - 0.04
        for (u, v) in ((-L / 2, -0.50), (L / 2, -0.50), (L / 2, -0.44), (-L / 2, -0.44)):
            verts.append(tuple(pf(a, u, v, H_SET - 0.002)))
        faces.append((b, b + 3, b + 2, b + 1))
    malha_arrays("Filete azul da coroa", verts, faces, [S["azul"]], col)
    _faces_internas("Rodapé azul", 0.0, 0.035, S["azul_piso"], col)

    # telas com o logo (moldura preta levemente saliente) nas cinco facetas
    for i, a in enumerate(ANG_SET):
        rot = Euler((0.0, 0.0, -math.radians(a)))
        bm = bmesh.new()
        bm_caixa(bm, tuple(pf(a, 0, -0.014, Z_TELA)), (L_TELA + 0.07, 0.028, A_TELA + 0.07), rot)
        objeto_malha(f"Moldura tela {i}", bm, [S["moldura"]], col)
        plano_uv(f"Tela cenário {i}", L_TELA, A_TELA, tuple(pf(a, 0, -0.0285, Z_TELA)), rot, [S["tela_logo"]], col)

    # letreiro de LED nas três facetas centrais (UV contínuo de uma faceta para a outra)
    h = Z_LED1 - Z_LED0
    bm = bmesh.new()
    for a in ANG_SET[1:4]:
        bm_caixa(bm, tuple(pf(a, 0, -0.03, (Z_LED0 + Z_LED1) / 2)), (L_FACETA - 0.02, 0.06, h + 0.08),
                 Euler((0.0, 0.0, -math.radians(a))))
    objeto_malha("Faixa do letreiro", bm, [S["faixa_led"]], col)
    verts, faces, uvs = [], [], []
    hl = h - 0.03
    per = 52.0 * hl                       # a textura tem proporção 52:1
    for j, a in enumerate(ANG_SET[1:4]):
        b = len(verts)
        L = L_FACETA - 0.04
        for (u, z) in ((-L / 2, Z_LED0 + 0.015), (L / 2, Z_LED0 + 0.015), (L / 2, Z_LED1 - 0.015), (-L / 2, Z_LED1 - 0.015)):
            verts.append(tuple(pf(a, u, -0.0605, z)))
        u0, u1 = j * L_FACETA / per, (j * L_FACETA + L) / per
        uvs += [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]
        faces.append((b, b + 1, b + 2, b + 3))
    malha_arrays("Letreiro LED", verts, faces, [S["letreiro"]], col, uvs=uvs)
    # o texto corre da direita para a esquerda (deslocamento do UV em x)
    mp = [nd for nd in S["letreiro"].node_tree.nodes if nd.bl_idname == "ShaderNodeMapping"][0]
    loc = mp.inputs["Location"]
    for f, val in ((1, 0.0), (601, VEL_LETREIRO * 600 / 24.0 / per)):
        loc.default_value[0] = val
        loc.keyframe_insert("default_value", index=0, frame=f)
    import planos
    for fc in planos.fcurves(S["letreiro"].node_tree):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
        fc.extrapolation = "LINEAR"


# ------------------------------------------------------------------ tablado e bancada
def _contorno_bancada(n=56, nc=12):
    pts = []
    rm, rr = (R_IN + R_OUT) / 2, (R_OUT - R_IN) / 2
    p0, p1 = math.radians(PHI0), math.radians(PHI1)
    for k in range(n + 1):
        ph = p0 + (p1 - p0) * k / n
        pts.append((D_BANC.x + R_OUT * math.cos(ph), D_BANC.y + R_OUT * math.sin(ph)))
    cx, cy = D_BANC.x + rm * math.cos(p1), D_BANC.y + rm * math.sin(p1)
    for k in range(1, nc):
        ps = p1 + math.pi * k / nc
        pts.append((cx + rr * math.cos(ps), cy + rr * math.sin(ps)))
    for k in range(n + 1):
        ph = p1 + (p0 - p1) * k / n
        pts.append((D_BANC.x + R_IN * math.cos(ph), D_BANC.y + R_IN * math.sin(ph)))
    cx, cy = D_BANC.x + rm * math.cos(p0), D_BANC.y + rm * math.sin(p0)
    for k in range(1, nc):
        ps = p0 + math.pi + math.pi * k / nc
        pts.append((cx + rr * math.cos(ps), cy + rr * math.sin(ps)))
    return pts


def _pol(r, phi_graus, z=0.0):
    ph = math.radians(phi_graus)
    return Vector((D_BANC.x + r * math.cos(ph), D_BANC.y + r * math.sin(ph), z))


def bancada(S, col):
    # tablado redondo com filete azul no pé
    bm = bmesh.new()
    bm_tubo(bm, tuple(C_TABLADO), tuple(C_TABLADO + Vector((0, 0, Z_TABLADO))), R_TABLADO, lados=128)
    ob = objeto_malha("Tablado", bm, [S["tablado"]], col)
    chanfro(ob, 0.012, 2)
    bm = bmesh.new()
    bm_tubo(bm, tuple(C_TABLADO), tuple(C_TABLADO + Vector((0, 0, 0.022))), R_TABLADO + 0.006, lados=128)
    objeto_malha("Tablado filete azul", bm, [S["azul_piso"]], col)
    # tampo curvo com pontas arredondadas
    bm = bmesh.new()
    bm_prisma(bm, _contorno_bancada(), Z_TAMPO - 0.075, Z_TAMPO, plano="XY")
    ob = objeto_malha("Bancada tampo", bm, [S["bancada"]], col, suave=False)
    chanfro(ob, 0.028, 4)
    zb0, zb1 = Z_TABLADO, Z_TAMPO - 0.075
    # núcleo azul luminoso atrás das aletas
    bm = bmesh.new()
    n = 40
    vs = []
    for k in range(n + 1):
        ph = PHI0 + 4 + (PHI1 - PHI0 - 8) * k / n
        vs.append((bm.verts.new(_pol(1.34, ph, zb0)), bm.verts.new(_pol(1.34, ph, zb1))))
    for k in range(n):
        bm.faces.new((vs[k][0], vs[k + 1][0], vs[k + 1][1], vs[k][1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    objeto_malha("Bancada núcleo azul", bm, [S["azul_base"]], col)
    # aletas brancas radiais
    bm = bmesh.new()
    for ph in (-156.0, -136.0, -116.0, -64.0, -44.0, -24.0):
        a, b = _pol(1.30, ph), _pol(1.95, ph)
        c = (a + b) / 2
        ang = math.atan2(b.y - a.y, b.x - a.x)
        bm_caixa(bm, (c.x, c.y, (zb0 + zb1) / 2), ((b - a).length, 0.05, zb1 - zb0), Euler((0, 0, ang)))
    ob = objeto_malha("Bancada aletas", bm, [S["bancada"]], col)
    chanfro(ob, 0.008, 2)
    # painel frontal com o V arco-íris (recorte central da textura 3:1)
    y_v = D_BANC.y - R_OUT + 0.15
    lv, hv = 1.36, zb1 - zb0
    rel = (lv / hv) / 3.0
    u0, u1 = 0.5 - rel / 2, 0.5 + rel / 2
    malha_arrays("Bancada painel V", [(-lv / 2, y_v, zb0), (lv / 2, y_v, zb0), (lv / 2, y_v, zb1), (-lv / 2, y_v, zb1)],
                 [(0, 1, 2, 3)], [S["bancada_v"]], col, uvs=[(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
    caixa("Bancada painel V fundo", (lv + 0.04, 0.05, hv), (0.0, y_v + 0.027, (zb0 + zb1) / 2), S["bancada"], col)
    # notebook, papéis, caneca e cadeira da apresentadora
    zt = Z_TAMPO
    caixa("Notebook base", (0.34, 0.24, 0.018), (0.32, 1.56, zt + 0.009), S["notebook"], col, bevel=0.004)
    tampa = caixa("Notebook tampa", (0.34, 0.01, 0.23), (0.0, 0.0, 0.115), S["notebook"], col, bevel=0.003)
    tampa.location = (0.32, 1.44, zt + 0.018)
    tampa.rotation_euler = (math.radians(-14.0), 0.0, 0.0)
    plano_uv("Notebook tela", 0.31, 0.19, (0.0, 0.0056, 0.12), (0.0, 0.0, math.pi), [S["visor"]], col).parent = tampa
    caixa("Papéis bancada", (0.21, 0.297, 0.004), (-0.42, 1.52, zt + 0.002), S["papel"], col,
          rot=Euler((0, 0, math.radians(7))))
    caixa("Papéis bancada 2", (0.21, 0.297, 0.004), (-0.40, 1.50, zt + 0.006), S["papel"], col,
          rot=Euler((0, 0, math.radians(-4))))
    bm = bmesh.new()
    bm_tubo(bm, (0.78, 1.62, zt), (0.78, 1.62, zt + 0.1), 0.04, lados=20)
    objeto_malha("Caneca", bm, [S["cadeira"]], col)
    cadeira_alta(S, col, (0.0, 2.35, Z_TABLADO))


def cadeira_alta(S, col, pos):
    x, y, z = pos
    bm = bmesh.new()
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        bm_tubo(bm, (x, y, z + 0.08), (x + 0.32 * math.cos(a), y + 0.32 * math.sin(a), z + 0.05), 0.02, lados=6)
    bm_tubo(bm, (x, y, z + 0.08), (x, y, z + 0.52), 0.03, lados=12)
    objeto_malha("Cadeira estúdio base", bm, [S["metal"]], col)
    bm = bmesh.new()
    bm_caixa(bm, (x, y, z + 0.57), (0.52, 0.5, 0.09))
    bm_caixa(bm, (x, y + 0.27, z + 0.90), (0.5, 0.08, 0.56), Euler((math.radians(-8), 0, 0)))
    ob = objeto_malha("Cadeira estúdio", bm, [S["cadeira"]], col)
    chanfro(ob, 0.03, 3)


# ------------------------------------------------------------------ câmeras de estúdio com teleprompter
def camera_estudio(S, col, nome, base_xy, alvo):
    raiz = bpy.data.objects.new(nome, None)
    raiz.location = (base_xy[0], base_xy[1], 0.0)
    raiz.rotation_euler = (0.0, 0.0, math.atan2(alvo.y - base_xy[1], alvo.x - base_xy[0]))
    col.objects.link(raiz)

    def parte(nm, bm, mat):
        ob = objeto_malha(f"{nome} {nm}", bm, [S[mat]], col)
        ob.parent = raiz
        return ob

    # carrinho e tripé
    bm = bmesh.new()
    pes = []
    for k in range(3):
        a = 2 * math.pi * k / 3 + math.pi / 3
        p = Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 0.12))
        pes.append(p)
        bm_tubo(bm, (0, 0, 0.12), p, 0.022, lados=8)
        bm_tubo(bm, p, p + Vector((0, 0, -0.045)), 0.012, lados=6)
    for p in pes:
        bm_tubo(bm, p + Vector((0, 0, 0.02)), (0.0, 0.0, 0.98), 0.016, lados=8)
        bm_tubo(bm, p * 0.45 + Vector((0, 0, 0.5)), (0.0, 0.0, 0.55), 0.01, lados=6)
    bm_tubo(bm, (0, 0, 0.12), (0, 0, 1.0), 0.03, lados=10)
    bm_tubo(bm, (0, 0, 0.96), (0, 0, 1.06), 0.09, lados=16)
    parte("tripé", bm, "preto")
    bm = bmesh.new()
    for p in pes:
        bm_tubo(bm, p + Vector((-0.04, 0, -0.07)), p + Vector((0.04, 0, -0.07)), 0.045, lados=12)
    parte("rodízios", bm, "borracha")
    bm = bmesh.new()
    for p in pes[:2]:
        bm_caixa(bm, tuple(p * 0.5 + Vector((0, 0, 0.55))), (0.08, 0.05, 0.05))
    parte("travas", bm, "laranja")
    # cabeça, braços de pan, corpo, lente, visor
    bm = bmesh.new()
    bm_caixa(bm, (0.0, 0.0, 1.12), (0.26, 0.22, 0.12))
    for s in (-1, 1):
        bm_tubo(bm, (-0.08, s * 0.1, 1.12), (-0.78, s * 0.24, 1.02), 0.016, lados=8)
        bm_tubo(bm, (-0.78, s * 0.24, 1.02), (-0.9, s * 0.25, 1.0), 0.022, lados=8)
    parte("cabeça", bm, "preto")
    bm = bmesh.new()
    bm_caixa(bm, (-0.02, 0.0, 1.33), (0.46, 0.17, 0.27))
    bm_tubo(bm, (-0.16, 0.0, 1.49), (0.12, 0.0, 1.49), 0.02, lados=8)
    bm_tubo(bm, (-0.16, 0.0, 1.47), (-0.16, 0.0, 1.49), 0.02, lados=8)
    bm_tubo(bm, (0.12, 0.0, 1.47), (0.12, 0.0, 1.49), 0.02, lados=8)
    ob = parte("corpo", bm, "grafite")
    chanfro(ob, 0.015, 2)
    bm = bmesh.new()
    bm_tubo(bm, (0.21, 0.0, 1.31), (0.40, 0.0, 1.31), 0.07, 0.075, lados=20)
    parte("lente", bm, "preto")
    bm = bmesh.new()
    bm_caixa(bm, (-0.2, 0.02, 1.58), (0.14, 0.2, 0.14))
    parte("visor", bm, "grafite")
    visor = plano_uv(f"{nome} tela visor", 0.17, 0.096, (-0.2701, 0.02, 1.58), (0, 0, -math.pi / 2), [S["visor"]], col)
    visor.parent = raiz
    # teleprompter: capuz preto, monitor de baixo, sanfona de tecido e suporte
    bm = bmesh.new()
    bm_caixa(bm, (0.66, 0.0, 1.31), (0.44, 0.50, 0.42))
    ob = parte("teleprompter", bm, "preto")
    chanfro(ob, 0.01, 2)
    bm = bmesh.new()
    bm_caixa(bm, (0.66, 0.0, 1.07), (0.40, 0.46, 0.05))
    bm_tubo(bm, (0.30, -0.2, 1.08), (0.30, -0.2, 1.24), 0.012, lados=6)
    bm_tubo(bm, (0.30, 0.2, 1.08), (0.30, 0.2, 1.24), 0.012, lados=6)
    bm_tubo(bm, (0.15, -0.2, 1.08), (0.90, -0.2, 1.08), 0.012, lados=6)
    bm_tubo(bm, (0.15, 0.2, 1.08), (0.90, 0.2, 1.08), 0.012, lados=6)
    parte("teleprompter monitor", bm, "grafite")
    bm = bmesh.new()
    bm_caixa(bm, (0.38, 0.0, 1.31), (0.14, 0.30, 0.30))
    parte("sanfona", bm, "tecido")
    # cabo até o chão
    cabo = [(-0.25, -0.05, 1.25), (-0.35, -0.12, 0.9), (-0.30, -0.18, 0.4), (-0.4, -0.2, 0.02), (-1.2, -0.5, 0.01),
            (-2.4, -0.4, 0.01)]
    cb = curva(f"{nome} cabo", cabo, 0.009, [S["borracha"]], col, tipo="POLY")
    cb.parent = raiz
    return raiz


# ------------------------------------------------------------------ grid de iluminação e luzes
def _luz(nome, tipo, pos, alvo, cor, potencia, col, tamanho=(0.5, 0.5), cone=40.0):
    ld = bpy.data.lights.new(nome, tipo)
    ld.energy = potencia
    ld.color = cor
    if tipo == "AREA":
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y = tamanho
    elif tipo == "SPOT":
        ld.spot_size = math.radians(cone)
        ld.spot_blend = 0.6
        ld.shadow_soft_size = 0.15
    ob = bpy.data.objects.new(nome, ld)
    ob.location = pos
    d = Vector(alvo) - Vector(pos)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if hasattr(ob, "visible_camera"):
        ob.visible_camera = False
    col.objects.link(ob)
    return ob


def fresnel(S, col, nome, pos, alvo, potencia, cone=36.0, acesa=True):
    pos, alvo = Vector(pos), Vector(alvo)
    d = (alvo - pos).normalized()
    bm = bmesh.new()
    bm_tubo(bm, tuple(pos - d * 0.2), tuple(pos + d * 0.12), 0.15, 0.16, lados=20)
    # garra e haste até o grid
    bm_tubo(bm, tuple(pos), (pos.x, pos.y, 4.45), 0.015, lados=6)
    bm_caixa(bm, (pos.x, pos.y, 4.45), (0.08, 0.08, 0.06))
    objeto_malha(f"{nome} corpo", bm, [S["preto"]], col)
    # portas (bandeiras) e lente
    q = d.to_track_quat("Z", "Y")
    bm = bmesh.new()
    for k in range(4):
        r = q @ Euler((0, 0, k * math.pi / 2)).to_quaternion()
        c = pos + d * 0.2 + (r @ Vector((0.17, 0, 0)))
        bm_caixa(bm, tuple(c), (0.005, 0.3, 0.14), (r @ Euler((0, math.radians(20), 0)).to_quaternion()).to_euler())
    objeto_malha(f"{nome} bandeiras", bm, [S["preto"]], col)
    bm = bmesh.new()
    bm_tubo(bm, tuple(pos + d * 0.12), tuple(pos + d * 0.125), 0.13, lados=24)
    objeto_malha(f"{nome} lente", bm, [S["luz_fresnel"] if acesa else S["lente"]], col)
    if acesa:
        _luz(nome, "SPOT", tuple(pos + d * 0.15), tuple(alvo), (1.0, 0.92, 0.82), potencia, col, cone=cone)


def softbox(S, col, nome, pos, alvo, potencia, tam=(1.25, 0.62)):
    pos, alvo = Vector(pos), Vector(alvo)
    q = (alvo - pos).to_track_quat("Z", "Y")
    e = q.to_euler()
    caixa(f"{nome} caixa", (tam[0] + 0.08, tam[1] + 0.08, 0.16), tuple(pos - (q @ Vector((0, 0, 0.09)))), S["grafite"], col,
          rot=e)
    ob = plano_uv(f"{nome} face", tam[0], tam[1], (0, 0, 0), (0, 0, 0), [S["luz_soft"]], col)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q @ Euler((-math.pi / 2, 0, 0)).to_quaternion()
    ob.location = pos
    bm = bmesh.new()
    bm_tubo(bm, tuple(pos), (pos.x, pos.y, 4.45), 0.012, lados=6)
    objeto_malha(f"{nome} cabos", bm, [S["metal"]], col)
    _luz(nome, "AREA", tuple(pos + (q @ Vector((0, 0, 0.02)))), tuple(alvo), (0.95, 0.97, 1.0), potencia, col, tamanho=tam)


def iluminacao(S, col):
    bm = bmesh.new()
    for y in (-3.5, -1.5, 0.5, 2.5):
        bm_tubo(bm, (-7.0, y, 4.5), (7.0, y, 4.5), 0.024, lados=8)
    for x in (-5.0, -2.0, 1.0, 4.0):
        bm_tubo(bm, (x, -4.5, 4.55), (x, 3.0, 4.55), 0.024, lados=8)
    objeto_malha("Grid de iluminação", bm, [S["metal"]], col)
    alvo = ALVO + Vector((0, 0.2, 0.25))
    # luz principal da bancada (softboxes à frente, no alto) e fresnéis de recorte/contra
    softbox(S, col, "Softbox esquerda", (-1.7, -1.6, 3.7), alvo, 70.0)
    softbox(S, col, "Softbox direita", (1.9, -1.4, 3.7), alvo, 60.0)
    fresnel(S, col, "Fresnel frente 1", (-3.2, -3.4, 4.1), alvo, 200.0)
    fresnel(S, col, "Fresnel frente 2", (3.0, -3.5, 4.1), alvo, 180.0)
    fresnel(S, col, "Fresnel contra 1", (-1.2, 3.0, 4.2), alvo + Vector((0, -0.6, -0.2)), 180.0, cone=30)
    fresnel(S, col, "Fresnel contra 2", (1.4, 3.0, 4.2), alvo + Vector((0, -0.6, -0.2)), 160.0, cone=30)
    fresnel(S, col, "Fresnel cenário 1", (-2.2, -0.6, 4.2), (-2.6, 3.0, 1.6), 110.0, cone=50)
    fresnel(S, col, "Fresnel cenário 2", (2.2, -0.6, 4.2), (2.6, 3.0, 1.6), 110.0, cone=50)
    fresnel(S, col, "Fresnel apagado 1", (-5.0, -1.5, 4.15), (-5.0, 1.0, 0.5), 0.0, acesa=False)
    fresnel(S, col, "Fresnel apagado 2", (4.0, 2.5, 4.15), (4.0, 4.0, 0.5), 0.0, acesa=False)
    fresnel(S, col, "Fresnel apagado 3", (-2.0, 2.5, 4.15), (-3.0, 4.0, 0.5), 0.0, acesa=False)
    # preenchimento geral suave (reflexo do piso e paredes)
    _luz("Preenchimento", "AREA", (0.0, -6.5, 3.2), (0.0, 1.5, 1.0), (1.0, 1.0, 1.0), 110.0, col, tamanho=(4.0, 1.5))


def acessorios(S, col):
    # monitores suspensos à esquerda e relógio de LED
    for k, (x, y, mt) in enumerate(((-4.7, -0.9, S["tv1"]), (-3.9, -2.0, S["tv2"]))):
        ang = math.atan2(ALVO.y - 1.5 - y, ALVO.x - x) + math.pi / 2
        rot = Euler((math.radians(-8), 0, ang))
        caixa(f"Monitor estúdio {k}", (0.98, 0.07, 0.58), (x, y, 3.35), S["preto"], col, rot=rot, bevel=0.01)
        fr = rot.to_matrix() @ Vector((0, -0.0351, 0))
        plano_uv(f"Monitor estúdio {k} tela", 0.92, 0.52, (x + fr.x, y + fr.y, 3.35 + fr.z), rot, [mt], col)
        bm = bmesh.new()
        bm_tubo(bm, (x, y, 3.64), (x, y, 4.5), 0.02, lados=8)
        objeto_malha(f"Monitor estúdio {k} haste", bm, [S["metal"]], col)
    pc = Vector((-4.9, 3.4, 3.55))
    ang = math.atan2(ALVO.y - pc.y, ALVO.x - pc.x) - math.pi / 2 + math.pi
    rot = Euler((0, 0, ang))
    caixa("Relógio LED caixa", (0.56, 0.08, 0.22), tuple(pc), S["preto"], col, rot=rot)
    fr = rot.to_matrix() @ Vector((0, -0.041, 0))
    plano_uv("Relógio LED", 0.5, 0.17, tuple(pc + fr), rot, [S["relogio"]], col)


def mundo(sc):
    w = bpy.data.worlds.get("Estúdio") or bpy.data.worlds.new("Estúdio")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.004, 0.004, 0.005, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    sc.world = w


def construir(sc):
    col = colecao("ESTUDIO")
    S = materiais()
    sala(S, col)
    cenario(S, col)
    bancada(S, col)
    for i, xy in enumerate(CAMERAS):
        camera_estudio(S, col, f"Câmera estúdio {i}", xy, ALVO)
    iluminacao(S, col)
    acessorios(S, col)
    mundo(sc)
    return dict(S=S)
