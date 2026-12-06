"""Os 13 músicos (em silhueta/contraluz) com instrumentos, tablados, amplificadores e monitores."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from .base import cena, colecao, caixa, cilindro, esfera, torno, malha_bm, material, ruido_rugosidade, bsdf
from .publico import boneco, juntas
from . import palco

REF = {"musicos": []}
D = palco.DECK


def materiais():
    M = {}
    M["couro"] = material("couro", (0.012, 0.011, 0.011), 0.32, coat=0.2)
    M["jeans"] = ruido_rugosidade(material("roupa_banda", (0.02, 0.02, 0.025), 0.7), escala=40, var=0.1, relevo=0.02)
    m = material("pele_banda", (0.45, 0.28, 0.2), 0.5)
    bsdf(m).inputs["Subsurface Weight"].default_value = 0.15
    bsdf(m).inputs["Subsurface Radius"].default_value = (0.8, 0.35, 0.2)
    M["pele"] = m
    M["cabelo"] = material("cabelo", (0.012, 0.008, 0.006), 0.38)
    M["cromo"] = material("cromo", (0.9, 0.9, 0.92), 0.12, metal=1.0)
    M["prato"] = ruido_rugosidade(material("prato_bronze", (0.95, 0.68, 0.32), 0.22, metal=1.0), escala=30, var=0.08, relevo=0.01)
    M["guitarra_preta"] = material("guitarra_preta", (0.01, 0.01, 0.012), 0.12, coat=1.0)
    M["guitarra_verm"] = material("guitarra_vermelha", (0.35, 0.01, 0.01), 0.15, coat=1.0)
    M["guitarra_branca"] = material("guitarra_branca", (0.75, 0.74, 0.7), 0.15, coat=1.0)
    M["madeira_violino"] = ruido_rugosidade(material("violino", (0.28, 0.08, 0.02), 0.22, coat=0.8), escala=40, var=0.05, relevo=0.0, cor_var=0.2)
    M["braco"] = material("braco_inst", (0.08, 0.04, 0.015), 0.4)
    M["tambor"] = material("casco_bateria", (0.02, 0.02, 0.025), 0.15, coat=1.0)
    M["pele_tambor"] = material("pele_tambor", (0.8, 0.79, 0.75), 0.5)
    M["tecido_amp"] = ruido_rugosidade(material("tela_amp", (0.025, 0.025, 0.025), 0.9), escala=120, var=0.05, relevo=0.1)
    M["teclas"] = material_teclas()
    M["preto"] = material("preto_fosco", (0.015, 0.015, 0.016), 0.8)
    M["tablado"] = ruido_rugosidade(material("tablado", (0.03, 0.03, 0.032), 0.45), escala=4, var=0.1, relevo=0.01)
    return M


def material_teclas():
    m = bpy.data.materials.new("teclas")
    m.use_nodes = True
    nt = m.node_tree
    b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 0.022
    br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.002
    br.inputs["Color1"].default_value = (0.8, 0.8, 0.78, 1)
    br.inputs["Color2"].default_value = (0.8, 0.8, 0.78, 1)
    br.inputs["Mortar"].default_value = (0.02, 0.02, 0.02, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.3
    return m


def _vincular(o, pai):
    o.parent = pai
    return o


def corpo_guitarra(nome, M, mat, col, braco_comp=0.62, baixo=False):
    """Guitarra/baixo genérico: corpo de duas curvas, braço e mão (tarraxas)."""
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    s = 1.08 if baixo else 1.0
    b1 = cilindro(nome + "_corpo1", (0, 0.0, 0), 0.2 * s, 0.045, mat, col, lados=40, rot=(math.pi / 2, 0, 0))
    b1.scale = (1.0, 0.82, 1)
    b2 = cilindro(nome + "_corpo2", (0.19 * s, 0.0, 0.02), 0.155 * s, 0.045, mat, col, lados=40, rot=(math.pi / 2, 0, 0))
    b2.scale = (1.0, 0.85, 1)
    br = caixa(nome + "_braco", (0.25 * s + braco_comp / 2, 0.0, 0.03), (braco_comp, 0.028, 0.055), M["braco"], col, chanfro=0.008)
    cb = caixa(nome + "_cabeca", (0.25 * s + braco_comp + 0.09, 0.0, 0.035), (0.18, 0.02, 0.085), mat, col, chanfro=0.01)
    pt = caixa(nome + "_ponte", (-0.06, -0.026, 0), (0.06, 0.012, 0.09), M["cromo"], col, chanfro=0.004)
    for o in (b1, b2, br, cb, pt):
        o.parent = pai
    return pai


def violino(nome, M, col):
    pai = bpy.data.objects.new(nome, None)
    col.objects.link(pai)
    c1 = cilindro(nome + "_c1", (0, 0, 0), 0.1, 0.045, M["madeira_violino"], col, lados=32)
    c1.scale = (0.85, 1.0, 1.0)
    c2 = cilindro(nome + "_c2", (0, 0.16, 0), 0.085, 0.045, M["madeira_violino"], col, lados=32)
    c2.scale = (0.85, 1.0, 1.0)
    br = caixa(nome + "_br", (0, 0.34, 0.03), (0.026, 0.26, 0.02), M["braco"], col, chanfro=0.005)
    vo = esfera(nome + "_voluta", (0, 0.49, 0.03), 0.022, M["madeira_violino"], col)
    for o in (c1, c2, br, vo):
        o.parent = pai
    arco = cilindro(nome + "_arco", (0, 0, 0), 0.005, 0.74, M["braco"], col, lados=6)
    return pai, arco


def pedestal_mic(nome, M, col, x, y, z, alt=1.5, alvo=None):
    cilindro(nome + "_base", (x, y, z + 0.015), 0.16, 0.03, M["preto"], col, lados=24)
    cilindro(nome + "_poste", (x, y, z + alt / 2), 0.012, alt, M["cromo"], col, lados=8)
    m = cilindro(nome + "_mic", (x, y - 0.12, z + alt + 0.02), 0.025, 0.18, M["preto"], col, lados=12, rot=(math.radians(70), 0, 0))
    esfera(nome + "_grelha", (x, y - 0.2, z + alt + 0.05), 0.03, M["cromo"], col)


def kit_bateria(M, col, x, y, z):
    """Bateria virada para a plateia (-Y)."""
    k = {}
    bumbo = cilindro("bumbo", (x, y - 0.55, z + 0.32), 0.32, 0.5, M["tambor"], col, lados=48, rot=(math.pi / 2, 0, 0))
    cilindro("bumbo_pele", (x, y - 0.81, z + 0.32), 0.3, 0.01, M["pele_tambor"], col, lados=48, rot=(math.pi / 2, 0, 0))
    cilindro("caixa_tambor", (x + 0.32, y - 0.3, z + 0.68), 0.18, 0.14, M["tambor"], col, lados=32, rot=(math.radians(8), 0, 0))
    for i, dx in enumerate((-0.17, 0.17)):
        cilindro(f"tom{i}", (x + dx, y - 0.55, z + 0.9), 0.15, 0.22, M["tambor"], col, lados=32, rot=(math.radians(25), 0, 0))
    cilindro("surdo", (x - 0.5, y - 0.25, z + 0.48), 0.21, 0.42, M["tambor"], col, lados=32)
    k["pratos"] = []
    for i, (dx, dy, h, r) in enumerate(((0.62, -0.62, 1.45, 0.28), (-0.62, -0.62, 1.55, 0.3), (-0.82, -0.15, 1.2, 0.33),
                                        (0.58, -0.2, 0.98, 0.18))):
        cilindro(f"prato_haste{i}", (x + dx, y + dy, z + h / 2), 0.012, h, M["cromo"], col, lados=8)
        piv = bpy.data.objects.new(f"prato_pivo{i}", None)
        col.objects.link(piv)
        piv.location = (x + dx, y + dy, z + h)
        p = torno(f"prato{i}", [(0.0, 0.03), (0.04, 0.03), (0.06, 0.012), (r, 0.0)], M["prato"], col, passos=48, espessura=0.004)
        p.parent = piv
        piv.rotation_euler = (math.radians(-14), math.radians(6 * (1 if dx > 0 else -1)), 0)
        k["pratos"].append(piv)
    return k


def amplificador(nome, M, col, x, y, z):
    caixa(nome + "_cab", (x, y, z + 0.75), (0.78, 0.38, 1.5), M["tecido_amp"], col, chanfro=0.02)
    caixa(nome + "_cabeca", (x, y, z + 1.66), (0.78, 0.3, 0.3), M["preto"], col, chanfro=0.02)


def monitor_chao(nome, M, col, x, y, z, rot=0.0):
    me = caixa(nome, (x, y, z + 0.2), (0.7, 0.5, 0.4), M["preto"], col, rot=(math.radians(-35), 0, rot), chanfro=0.03)


def teclado(nome, M, col, x, y, z):
    for k, (h, a) in enumerate(((0.92, -8), (1.12, -18))):
        caixa(f"{nome}_corpo{k}", (x, y - 0.42 - 0.05 * k, z + h), (1.25, 0.36, 0.09), M["preto"], col,
              rot=(math.radians(a), 0, 0), chanfro=0.01)
        caixa(f"{nome}_teclas{k}", (x, y - 0.48 - 0.05 * k, z + h + 0.05), (1.15, 0.16, 0.02), M["teclas"], col,
              rot=(math.radians(a), 0, 0), chanfro=0.002)
    for s in (-1, 1):
        cilindro(f"{nome}_perna{s}", (x + s * 0.45, y - 0.45, z + 0.5), 0.018, 1.1, M["cromo"], col, lados=8,
                 rot=(math.radians(18) * s, 0, 0))


def musico(nome, pose, x, y, z, M, col, cabelo_longo=False, roupa="couro"):
    o = boneco(nome, pose, col, M[roupa], M["pele"], sub=2)
    o.location = (x, y, z)
    o.rotation_euler = (0, 0, math.pi)  # vira para a plateia (-Y)
    J = juntas(pose)
    if cabelo_longo:
        c = Vector(J["cabeca_base"]) + Vector((0, -0.04, 0.02))
        cab = esfera(nome + "_cabelo", c, 0.13, M["cabelo"], col, escala=(0.95, 0.7, 1.7))
        cab.location = c - Vector((0, 0, 0.05))
        cab.parent = o
    REF["musicos"].append(o)
    return o


POSE_GUITARRA = {"cotovelo_e": (0.26, 0.08, 1.13), "mao_e": (0.07, 0.24, 1.02),
                 "cotovelo_d": (-0.33, 0.16, 1.18), "mao_d": (-0.52, 0.3, 1.2),
                 "joelho_e": (0.2, 0.05, 0.52), "pe_e": (0.26, 0.0, 0.07), "ponta_e": (0.28, 0.14, 0.03),
                 "joelho_d": (-0.2, 0.05, 0.52), "pe_d": (-0.26, 0.0, 0.07), "ponta_d": (-0.28, 0.14, 0.03)}
POSE_VIOLINO = {"cotovelo_d": (-0.33, 0.25, 1.28), "mao_d": (-0.3, 0.58, 1.44),
                "cotovelo_e": (0.38, 0.06, 1.2), "mao_e": (0.22, 0.32, 1.36)}
POSE_TECLADO = {"cotovelo_e": (0.27, 0.2, 1.18), "mao_e": (0.24, 0.46, 1.07),
                "cotovelo_d": (-0.27, 0.2, 1.18), "mao_d": (-0.24, 0.46, 1.07)}
POSE_CANTOR = {"cotovelo_e": (0.22, 0.2, 1.32), "mao_e": (0.05, 0.14, 1.56),
               "cotovelo_d": (-0.38, 0.06, 1.75), "mao_d": (-0.48, 0.12, 2.06),
               "joelho_e": (0.16, 0.08, 0.52), "pe_e": (0.22, 0.05, 0.07), "ponta_e": (0.24, 0.19, 0.03),
               "joelho_d": (-0.14, -0.05, 0.52), "pe_d": (-0.18, -0.12, 0.07), "ponta_d": (-0.2, 0.02, 0.03)}
POSE_BACKING = {"cotovelo_e": (0.22, 0.18, 1.3), "mao_e": (0.05, 0.28, 1.5)}
POSE_BATERIA = {"pelve": (0, 0, 0.66), "cintura": (0, 0.0, 0.8), "peito": (0, 0.02, 1.03), "pescoco": (0, 0.03, 1.2),
                "cabeca_base": (0, 0.03, 1.25), "ombro_e": (0.2, 0.02, 1.12), "ombro_d": (-0.2, 0.02, 1.12),
                "quadril_e": (0.11, 0.05, 0.64), "quadril_d": (-0.11, 0.05, 0.64),
                "joelho_e": (0.2, 0.45, 0.6), "pe_e": (0.22, 0.5, 0.07), "ponta_e": (0.22, 0.62, 0.03),
                "joelho_d": (-0.2, 0.45, 0.6), "pe_d": (-0.22, 0.5, 0.07), "ponta_d": (-0.22, 0.62, 0.03),
                "cotovelo_e": (0.33, 0.25, 1.0), "mao_e": (0.3, 0.5, 1.15), "cotovelo_d": (-0.33, 0.25, 1.0), "mao_d": (-0.3, 0.5, 1.2)}


def construir():
    col = colecao("banda")
    M = materiais()
    REF["M"] = M
    zp = D + 0.4  # degrau do pórtico
    # tablados
    caixa("tablado_bateria", (0, 4.2, D + 0.6), (5.0, 3.6, 1.2), M["tablado"], col, chanfro=0.03)
    for s in (-1, 1):
        caixa(f"tablado_teclado{s}", (s * 6.6, 4.6, D + 0.3), (3.2, 2.6, 0.6), M["tablado"], col, chanfro=0.03)
        caixa(f"tablado_lado{s}", (s * 19.0, 0.6, D + 0.25), (8.0, 3.2, 0.5), M["tablado"], col, chanfro=0.03)
    # bateria
    zb = D + 1.2
    REF["bateria"] = kit_bateria(M, col, 0, 4.4, zb)
    cilindro("banco_bateria", (0, 4.95, zb + 0.28), 0.2, 0.56, M["preto"], col, lados=20)
    REF["baterista"] = musico("baterista", POSE_BATERIA, 0, 4.95, zb, M, col, cabelo_longo=True)
    # teclados
    for s in (-1, 1):
        teclado(f"teclado{s}", M, col, s * 6.6, 4.9, D + 0.6)
        REF[f"tecladista{s}"] = musico(f"tecladista{s}", POSE_TECLADO, s * 6.6, 5.0, D + 0.6, M, col, roupa="jeans")
    # violinos (lado esquerdo da plateia)
    REF["violinistas"] = []
    for i, x in enumerate((-21.2, -19.0, -16.8)):
        m = musico(f"violinista{i}", POSE_VIOLINO, x, 0.6, D + 0.5, M, col, roupa="jeans", cabelo_longo=(i == 1))
        v, arco = violino(f"violino{i}", M, col)
        v.parent = m
        v.location = (-0.12, 0.2, 1.43)
        v.rotation_euler = (math.radians(-8), math.radians(-35), math.radians(-25))
        arco.parent = m
        arco.location = (0.12, 0.3, 1.38)
        arco.rotation_euler = (0, math.radians(80), math.radians(20))
        pedestal_mic(f"mic_violino{i}", M, col, x, -0.2, D + 0.5, alt=1.1)
        REF["violinistas"].append(m)
    # backing vocals (lado direito)
    REF["backings"] = []
    for i, x in enumerate((16.8, 19.0, 21.2)):
        m = musico(f"backing{i}", POSE_BACKING, x, 0.6, D + 0.5, M, col, roupa="couro" if i != 1 else "jeans", cabelo_longo=(i != 1))
        pedestal_mic(f"mic_backing{i}", M, col, x, 0.25, D + 0.5)
        REF["backings"].append(m)
    # guitarras e baixo
    REF["cordas"] = []
    for nome, x, y, mat, baixo in (("guitarra1", -8.6, -4.6, M["guitarra_preta"], False),
                                    ("guitarra2", 8.6, -4.6, M["guitarra_branca"], False),
                                    ("baixo", -4.3, -2.4, M["guitarra_verm"], True)):
        m = musico(nome + "_musico", POSE_GUITARRA, x, y, zp, M, col, cabelo_longo=True)
        g = corpo_guitarra(nome, M, mat, col, braco_comp=0.82 if baixo else 0.62, baixo=baixo)
        g.parent = m
        g.location = (0.02, 0.2, 1.02)
        g.rotation_euler = (math.radians(-6), math.radians(-22), math.pi)
        amplificador(nome + "_amp", M, col, x + (0.9 if x < 0 else -0.9), y + 4.6, zp)
        amplificador(nome + "_amp2", M, col, x + (1.75 if x < 0 else -1.75), y + 4.6, zp)
        monitor_chao(nome + "_mon", M, col, x, y - 1.3, zp)
        pedestal_mic(nome + "_mic", M, col, x, y - 0.55, zp, alt=1.55)
        REF["cordas"].append(m)
    # vocalista
    REF["vocalista"] = musico("vocalista", POSE_CANTOR, 0, -6.4, zp, M, col, cabelo_longo=True)
    pedestal_mic("mic_vocal", M, col, 0.6, -6.9, zp, alt=1.5)
    for dx in (-1.2, 1.2):
        monitor_chao(f"mon_vocal{dx}", M, col, dx, -7.5, zp)
    REF["col"] = col
    return col


def animar(f0, f1, bpm=132, intensidade=1.0):
    """Movimento de show: balanço no tempo da música, cabeça e pratos."""
    fps = 24
    for o in REF["musicos"]:
        base_loc = o.location.copy()
        base_rot = o.rotation_euler.copy()
        fase = random.random()
        amp = (0.07 if "musico" in o.name or "vocal" in o.name else 0.035) * intensidade
        for f in range(f0, f1 + 1, 2):
            t = f / fps
            b = (t * bpm / 60.0 + fase)
            pulso = abs(math.sin(math.pi * b)) ** 2
            o.rotation_euler = (base_rot.x - amp * pulso, base_rot.y + 0.02 * math.sin(math.pi * b * 0.5), base_rot.z)
            o.location = (base_loc.x, base_loc.y, base_loc.z + 0.02 * pulso * intensidade)
            o.keyframe_insert("rotation_euler", frame=f)
            o.keyframe_insert("location", frame=f)
    for i, p in enumerate(REF["bateria"]["pratos"]):
        r0 = p.rotation_euler.copy()
        for f in range(f0, f1 + 1):
            t = f / fps
            batida = (t * bpm / 60.0 * (1 if i < 2 else 2)) % (2 if i < 2 else 1)
            ang = math.radians(10) * math.exp(-batida * 3) * math.cos(batida * 18)
            p.rotation_euler = (r0.x + ang, r0.y, r0.z)
            p.keyframe_insert("rotation_euler", frame=f)
