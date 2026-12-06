"""O palco dos desenhos: pórtico grego com 5 sinos, telões, alas, torres de fogo e passarelas."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from .base import (cena, colecao, caixa, cilindro, esfera, torno, prisma, malha_bm, objeto_de_malha,
                   material, ruido_rugosidade, material_emissivo, no_controle, controle, luz, bsdf)

DECK = 2.2          # altura do piso do palco
FRENTE = -8.0       # borda da frente do palco
COL_Y = -5.6        # linha das colunas
FUNDO = 9.5         # parede do fundo do pórtico
TELA_Y = 8.9
TELA_Z = DECK + 9.2
TELAS_X = (-6.2, 0.0, 6.2)
TELA_L, TELA_A = 5.2, 10.6
SINOS = ((-7.4, 0.62), (-3.95, 0.82), (0.0, 1.0), (3.95, 0.82), (7.4, 0.62))
REF = {}

PERFIL_SINO = [(0.0, 1.26), (0.16, 1.26), (0.27, 1.23), (0.34, 1.15), (0.38, 1.0), (0.405, 0.82),
               (0.43, 0.62), (0.47, 0.45), (0.54, 0.3), (0.64, 0.18), (0.74, 0.09), (0.8, 0.035),
               (0.81, 0.0), (0.77, 0.0), (0.72, 0.04), (0.62, 0.12), (0.52, 0.22), (0.45, 0.36),
               (0.405, 0.55), (0.38, 0.8), (0.355, 1.0), (0.3, 1.13), (0.2, 1.19), (0.0, 1.2)]


def materiais():
    M = {}
    M["marmore"] = ruido_rugosidade(material("marmore", (0.80, 0.79, 0.76), 0.32), escala=2.5, var=0.12, relevo=0.04, cor_var=0.06)
    _veios(M["marmore"])
    M["pedra"] = ruido_rugosidade(material("pedra_cinza", (0.40, 0.40, 0.41), 0.5), escala=3, var=0.12, relevo=0.06, cor_var=0.08)
    M["pedra_fundo"] = ruido_rugosidade(material("pedra_fundo", (0.30, 0.30, 0.31), 0.55), escala=3, var=0.1, relevo=0.05)
    M["piso"] = ruido_rugosidade(material("piso_palco", (0.035, 0.035, 0.04), 0.5), escala=6, var=0.15, relevo=0.02)
    M["preto"] = material("preto_fosco", (0.015, 0.015, 0.016), 0.8)
    M["metal_escuro"] = ruido_rugosidade(material("metal_escuro", (0.09, 0.09, 0.1), 0.42, metal=0.85), escala=8, var=0.12, relevo=0.02)
    M["ouro"] = ruido_rugosidade(material("bronze_dourado", (1.0, 0.70, 0.30), 0.2, metal=1.0), escala=9, var=0.08, relevo=0.015, cor_var=0.05)
    M["nicho"] = material("nicho", (0.025, 0.022, 0.02), 0.75)
    M["madeira"] = ruido_rugosidade(material("madeira_rampa", (0.22, 0.12, 0.05), 0.65), escala=14, var=0.1, relevo=0.08, cor_var=0.2)
    M["led_borda"] = material_emissivo("led_borda", (1.0, 0.82, 0.55), 6.0, "borda_palco")
    M["tela"] = material_telao()
    controle("borda_palco", 1.0)
    return M


def _veios(m):
    """Veios suaves de mármore misturados na cor base."""
    nt = m.node_tree
    b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 0.18
    wv.inputs["Distortion"].default_value = 12.0
    wv.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.74, 0.73, 0.71, 1)
    ramp.color_ramp.elements[1].position = 0.06
    ramp.color_ramp.elements[1].color = (0.82, 0.81, 0.78, 1)
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    entrada = b.inputs["Base Color"]
    if entrada.links:
        anterior = entrada.links[0].from_socket
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(anterior, mix.inputs["A"])
        nt.links.new(ramp.outputs[0], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], entrada)
    else:
        nt.links.new(ramp.outputs[0], entrada)


def material_telao():
    """Telão de LED. O conteúdo é um 'canvas' único em coordenadas do mundo, misturado por controles."""
    m = bpy.data.materials.new("telao_led")
    m.use_nodes = True
    nt = m.node_tree
    b = bsdf(m)
    b.inputs["Base Color"].default_value = (0.008, 0.008, 0.009, 1)
    b.inputs["Roughness"].default_value = 0.38
    L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    sepw = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sepw.inputs[0])
    tempo = no_controle(nt, "tempo")

    def math(op, a, bb=None, v1=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        if isinstance(a, (int, float)):
            n.inputs[0].default_value = a
        else:
            L.new(a, n.inputs[0])
        if bb is not None:
            if isinstance(bb, (int, float)):
                n.inputs[1].default_value = bb
            else:
                L.new(bb, n.inputs[1])
        return n.outputs[0]

    def mixcor(fac, a, bcor):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = "ADD"
        L.new(fac, n.inputs["Factor"])
        if isinstance(a, tuple):
            n.inputs["A"].default_value = (*a, 1)
        else:
            L.new(a, n.inputs["A"])
        if isinstance(bcor, tuple):
            n.inputs["B"].default_value = (*bcor, 1)
        else:
            L.new(bcor, n.inputs["B"])
        return n.outputs["Result"]

    # coordenadas de mundo vindas do objeto de referência (definido depois)
    REF["tela_coord"] = tc
    # 1) azul (Unexpectanse): ondas que sobem
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "Z"
    w1.inputs["Scale"].default_value = 0.08
    w1.inputs["Distortion"].default_value = 4.0
    w1.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], w1.inputs["Vector"])
    L.new(math("MULTIPLY", tempo, -3.0), w1.inputs["Phase Offset"])
    azul = nt.nodes.new("ShaderNodeValToRGB")
    azul.color_ramp.elements[0].color = (0.0, 0.01, 0.06, 1)
    azul.color_ramp.elements[1].color = (0.1, 0.55, 1.0, 1)
    azul.color_ramp.elements[1].position = 0.85
    L.new(w1.outputs["Fac"], azul.inputs["Fac"])
    # 2) vermelho (Wars): fogo de ruído subindo
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.noise_dimensions = "4D"
    n2.inputs["Scale"].default_value = 0.22
    n2.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    L.new(math("MULTIPLY", tempo, 0.8), n2.inputs["W"])
    verm = nt.nodes.new("ShaderNodeValToRGB")
    verm.color_ramp.elements[0].position = 0.42
    verm.color_ramp.elements[0].color = (0.02, 0.0, 0.0, 1)
    verm.color_ramp.elements[1].position = 0.72
    verm.color_ramp.elements[1].color = (1.0, 0.18, 0.02, 1)
    L.new(n2.outputs["Fac"], verm.inputs["Fac"])
    # 3) ouro (It's My Mind): anéis que pulsam do centro
    cz = math("SUBTRACT", sep.outputs["Z"], TELA_Z)
    r = math("SQRT", math("ADD", math("MULTIPLY", sep.outputs["X"], sep.outputs["X"]), math("MULTIPLY", cz, cz)))
    an = math("SINE", math("SUBTRACT", math("MULTIPLY", r, 0.9), math("MULTIPLY", tempo, 5.0)))
    an = math("POWER", math("MULTIPLY", math("ADD", an, 1.0), 0.5), 6.0)
    ouro_cor = nt.nodes.new("ShaderNodeMix")
    ouro_cor.data_type = "RGBA"
    L.new(an, ouro_cor.inputs["Factor"])
    ouro_cor.inputs["A"].default_value = (0.03, 0.012, 0.0, 1)
    ouro_cor.inputs["B"].default_value = (1.0, 0.62, 0.12, 1)
    # 4) farol do trem: luz que cresce no centro com fumaça
    tam = no_controle(nt, "farol_tam")
    fz = math("SUBTRACT", sep.outputs["Z"], TELA_Z - 1.0)
    rf = math("SQRT", math("ADD", math("MULTIPLY", sep.outputs["X"], sep.outputs["X"]), math("MULTIPLY", fz, fz)))
    farol = math("POWER", math("MAXIMUM", math("SUBTRACT", 1.0, math("DIVIDE", rf, math("ADD", tam, 0.01))), 0.0), 1.6)
    n4 = nt.nodes.new("ShaderNodeTexNoise")
    n4.noise_dimensions = "4D"
    n4.inputs["Scale"].default_value = 0.4
    n4.inputs["Detail"].default_value = 5
    L.new(tc.outputs["Object"], n4.inputs["Vector"])
    L.new(math("MULTIPLY", tempo, 1.4), n4.inputs["W"])
    fumo = math("MULTIPLY", math("POWER", n4.outputs["Fac"], 2.0), math("MINIMUM", math("MULTIPLY", tam, 0.25), 1.0))
    farol = math("ADD", math("MULTIPLY", farol, 3.0), math("MULTIPLY", fumo, 0.5))
    # 5) dia (shows de abertura): cores suaves que andam
    n5 = nt.nodes.new("ShaderNodeTexNoise")
    n5.noise_dimensions = "4D"
    n5.inputs["Scale"].default_value = 0.12
    L.new(tc.outputs["Object"], n5.inputs["Vector"])
    L.new(math("MULTIPLY", tempo, 0.5), n5.inputs["W"])
    dia = nt.nodes.new("ShaderNodeValToRGB")
    dia.color_ramp.elements[0].color = (0.9, 0.2, 0.6, 1)
    dia.color_ramp.elements[1].color = (0.1, 0.6, 1.0, 1)
    L.new(n5.outputs["Fac"], dia.inputs["Fac"])

    cor = mixcor(no_controle(nt, "tela_azul"), (0.0, 0.0, 0.0), azul.outputs[0])
    cor = mixcor(no_controle(nt, "tela_vermelho"), cor, verm.outputs[0])
    cor = mixcor(no_controle(nt, "tela_ouro"), cor, ouro_cor.outputs["Result"])
    cor = mixcor(no_controle(nt, "tela_dia"), cor, dia.outputs[0])
    farolc = nt.nodes.new("ShaderNodeMix")
    farolc.data_type = "RGBA"
    farolc.blend_type = "ADD"
    L.new(math("MULTIPLY", farol, no_controle(nt, "tela_farol")), farolc.inputs["Factor"])
    L.new(cor, farolc.inputs["A"])
    farolc.inputs["B"].default_value = (1.0, 0.85, 0.6, 1)
    cor = mixcor(math("MULTIPLY", no_controle(nt, "tela_base"), 1.0), farolc.outputs["Result"], (0.012, 0.02, 0.05))
    # grade de pixels de LED (aparece de perto)
    px = nt.nodes.new("ShaderNodeTexBrick")
    px.inputs["Scale"].default_value = 60.0
    px.inputs["Mortar Size"].default_value = 0.12
    px.inputs["Color1"].default_value = (1, 1, 1, 1)
    px.inputs["Color2"].default_value = (1, 1, 1, 1)
    px.inputs["Mortar"].default_value = (0.25, 0.25, 0.25, 1)
    px.offset = 0.0
    xz = nt.nodes.new("ShaderNodeCombineXYZ")
    L.new(sepw.outputs["X"], xz.inputs["X"])
    L.new(sepw.outputs["Z"], xz.inputs["Y"])
    L.new(xz.outputs[0], px.inputs["Vector"])
    grade = nt.nodes.new("ShaderNodeMix")
    grade.data_type = "RGBA"
    grade.blend_type = "MULTIPLY"
    grade.inputs["Factor"].default_value = 1.0
    L.new(cor, grade.inputs["A"])
    L.new(px.outputs["Color"], grade.inputs["B"])
    L.new(grade.outputs["Result"], b.inputs["Emission Color"])
    L.new(math("MULTIPLY", no_controle(nt, "tela_brilho"), 1.0), b.inputs["Emission Strength"])
    for c, v in (("tela_azul", 0), ("tela_vermelho", 0), ("tela_ouro", 0), ("tela_dia", 0), ("tela_farol", 0),
                 ("tela_base", 1), ("tela_brilho", 2.0), ("farol_tam", 0.0)):
        controle(c, v)
    return m


def poligono_arco(larg, alt, n=16):
    """Retângulo com topo em semicírculo (para os nichos dos sinos)."""
    r = larg / 2
    pts = [(-r, 0.0), (r, 0.0)]
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((r * math.cos(a), alt - r + r * math.sin(a)))
    return pts


def coluna(nome, x, y, base_z, altura, M, col):
    """Coluna dórica com caneluras e êntase leve."""
    bm = bmesh.new()
    seg, aneis = 80, 28
    R = 0.86
    aneis_v = []
    for k in range(aneis + 1):
        t = k / aneis
        z = t * altura
        rr = R * (1.0 - 0.13 * t ** 1.4) * (1 + 0.025 * math.sin(math.pi * t))
        anel = []
        for i in range(seg):
            a = math.tau * i / seg
            flaute = 1.0 - 0.035 * (abs(math.sin(a * 10)) ** 0.5)
            anel.append(bm.verts.new((rr * flaute * math.cos(a), rr * flaute * math.sin(a), z)))
        aneis_v.append(anel)
    for k in range(aneis):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((aneis_v[k][i], aneis_v[k][j], aneis_v[k + 1][j], aneis_v[k + 1][i]))
    o = malha_bm(nome, bm, col, M["marmore"], True)
    o.location = (x, y, base_z + 1.25)
    o.scale = (1, 1, (altura - 1.25 - 1.15) / altura)
    # base (plinto + toro) e capitel (equino + ábaco)
    caixa(nome + "_plinto", (x, y, base_z + 0.3), (2.5, 2.5, 0.6), M["marmore"], col, chanfro=0.05)
    torno(nome + "_toro", [(0.0, 0.6), (1.0, 0.6), (1.18, 0.72), (1.22, 0.9), (1.12, 1.08), (0.95, 1.18), (0.88, 1.25), (0.0, 1.25)],
          M["marmore"], col).location = (x, y, base_z)
    zc = base_z + altura - 1.15
    torno(nome + "_equino", [(0.0, 0.0), (0.76, 0.0), (0.8, 0.12), (1.05, 0.38), (1.2, 0.55), (0.0, 0.55)],
          M["marmore"], col).location = (x, y, zc)
    caixa(nome + "_abaco", (x, y, zc + 0.85), (2.6, 2.6, 0.6), M["marmore"], col, chanfro=0.04)


def sino(nome, x, escala, z_topo, y, M, col):
    """Sino de igreja pendurado num eixo; o 'pivo' é o empty que balança."""
    piv = bpy.data.objects.new(nome + "_pivo", None)
    col.objects.link(piv)
    piv.location = (x, y, z_topo)
    s = 2.3 * escala
    b = torno(nome, PERFIL_SINO, M["ouro"], col, passos=72)
    b.scale = (s, s, s)
    b.location = (0, 0, -1.26 * s - 0.12)
    b.parent = piv
    sub = b.modifiers.new("sub", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    # badalo
    bd = esfera(nome + "_badalo", (0, 0, -1.05 * s), 0.12 * s, M["metal_escuro"], col)
    bd.parent = piv
    hs = cilindro(nome + "_haste", (0, 0, -0.55 * s), 0.025 * s, 0.9 * s, M["metal_escuro"], col, lados=12)
    hs.parent = piv
    # eixo (canga) de madeira escura e mancais
    cg = caixa(nome + "_canga", (0, 0, 0.0), (1.4 * s, 0.32 * s, 0.32 * s), M["metal_escuro"], col)
    cg.parent = piv
    return piv


def construir(col_nome="palco"):
    col = colecao(col_nome)
    M = materiais()
    REF["M"] = M
    D = DECK
    # ---------------- piso / deck ----------------
    caixa("deck", (0, 3.0, D / 2), (65, 22, D), M["piso"], col, chanfro=0.03)
    caixa("saia_frente", (0, FRENTE - 0.02, D / 2 - 0.05), (65.2, 0.08, D - 0.1), M["preto"], col, chanfro=0)
    caixa("borda_led", (0, FRENTE - 0.08, D - 0.08), (64.8, 0.06, 0.05), M["led_borda"], col, chanfro=0)
    # degrau do pórtico (como no desenho: plataforma central um pouco mais alta e à frente)
    caixa("degrau_portico", (0, -3.0, D + 0.2), (24.6, 10, 0.4), M["marmore"], col, chanfro=0.03)
    caixa("degrau_frente", (0, -7.6, D + 0.1), (24.6, 0.8, 0.2), M["marmore"], col, chanfro=0.02)
    # ---------------- fundo do pórtico (com abertura atrás do telão central) ----------------
    zb = D + 0.4
    caixa("fundo_esq", (-8.3, FUNDO, zb + 8.6), (8.6, 1.0, 17.2), M["pedra_fundo"], col)
    caixa("fundo_dir", (8.3, FUNDO, zb + 8.6), (8.6, 1.0, 17.2), M["pedra_fundo"], col)
    caixa("fundo_topo", (0, FUNDO, zb + 14.6), (8.0, 1.0, 5.2), M["pedra_fundo"], col)
    caixa("fundo_base", (0, FUNDO, zb + 0.6), (8.0, 1.0, 1.2), M["pedra_fundo"], col)
    # paredes laterais internas do pórtico
    for s in (-1, 1):
        caixa(f"lateral_portico{s}", (s * 12.0, 2.0, zb + 8.6), (0.8, 15.0, 17.2), M["pedra"], col)
    # ---------------- telões centrais (o do meio em placas, para o trem quebrar) ----------------
    telas = []
    for i, x in enumerate(TELAS_X):
        moldura = caixa(f"moldura_tela{i}", (x, TELA_Y + 0.25, TELA_Z), (TELA_L + 0.5, 0.3, TELA_A + 0.5), M["metal_escuro"], col, chanfro=0.3, seg=4)
        if i == 1:
            REF["moldura_central"] = moldura
            pl = []
            nx, nz = 5, 9
            for a in range(nx):
                for c in range(nz):
                    w, h = TELA_L / nx, TELA_A / nz
                    px = x - TELA_L / 2 + w * (a + 0.5)
                    pz = TELA_Z - TELA_A / 2 + h * (c + 0.5)
                    t = caixa(f"placa_{a}_{c}", (px, TELA_Y, pz), (w - 0.006, 0.18, h - 0.006), M["tela"], col, chanfro=0.002, seg=1)
                    pl.append(t)
            REF["placas"] = pl
        else:
            t = caixa(f"tela{i}", (x, TELA_Y, TELA_Z), (TELA_L, 0.2, TELA_A), M["tela"], col, chanfro=0.02, seg=1)
            telas.append(t)
    REF["telas"] = telas
    # ---------------- colunas, entablamento, teto e frontão ----------------
    for s in (-1, 1):
        coluna(f"coluna{s}", s * 10.6, COL_Y, zb, 16.4, M, col)
    ze = zb + 16.4
    caixa("arquitrave", (0, COL_Y, ze + 0.55), (25.6, 2.6, 1.1), M["marmore"], col)
    caixa("friso", (0, COL_Y + 0.1, ze + 1.4), (25.4, 2.4, 0.6), M["marmore"], col)
    for k in range(-6, 7):  # tríglifos
        caixa(f"triglifo{k}", (k * 1.95, COL_Y - 1.32, ze + 1.4), (0.55, 0.1, 0.56), M["pedra"], col, chanfro=0.01)
    caixa("cornija", (0, COL_Y - 0.15, ze + 1.95), (26.6, 3.2, 0.5), M["marmore"], col)
    caixa("teto_portico", (0, 2.0, ze + 1.2), (24.8, 14.6, 1.4), M["pedra"], col)
    zp = ze + 2.2
    topo = zp + 6.6
    pts = [(-13.0, zp), (13.0, zp), (0.0, topo)]
    fr = prisma("fronton", pts, COL_Y - 1.05, COL_Y + 1.6, M["marmore"], col)
    bv = fr.modifiers.new("chanfro", "BEVEL")
    bv.width = 0.06
    # cornijas inclinadas
    ang = math.atan2(topo - zp, 13.0)
    comp = math.hypot(13.0, topo - zp) + 0.6
    for s in (-1, 1):
        caixa(f"cornija_incl{s}", (s * 6.5, COL_Y - 0.95, (zp + topo) / 2 + 0.22), (comp, 0.9, 0.42), M["marmore"], col,
              rot=(0, s * ang, 0))
    # nichos em arco + sinos
    REF["sinos"] = []
    for i, (x, e) in enumerate(SINOS):
        larg, alt = 2.7 * e, 3.6 * e
        zb_n = zp + 0.45
        poly = [(x + px, zb_n + pz) for px, pz in poligono_arco(larg, alt)]
        prisma(f"nicho{i}", poly, COL_Y - 1.12, COL_Y - 0.7, M["nicho"], col)
        moldura = [(x + px, zb_n + pz) for px, pz in poligono_arco(larg + 0.5, alt + 0.25)]
        prisma(f"nicho_moldura{i}", moldura, COL_Y - 1.08, COL_Y - 0.6, M["marmore"], col)
        piv = sino(f"sino{i}", x, e * 0.78, zb_n + alt - 0.42 * e, COL_Y - 1.75, M, col)
        REF["sinos"].append(piv)
        luz(f"luz_nicho{i}", "POINT", (x, COL_Y - 2.9, zb_n + alt * 0.62), 260 * e, (1.0, 0.72, 0.38), raio=0.4, col=col)
    REF["z_frontao"] = (zp, topo)
    # ---------------- alas laterais ----------------
    REF["alas"] = []
    for s in (-1, 1):
        ala = bpy.data.objects.new(f"ala{s}", None)
        col.objects.link(ala)
        ala.location = (s * 22.0, 5.2, zb)
        ala.rotation_euler = (0, 0, s * math.radians(9))
        REF["alas"].append(ala)

        def filho(o):
            o.parent = ala
            return o
        H = 14.2
        filho(caixa(f"ala_parede{s}", (0, 0.4, H / 2), (19.4, 1.2, H), M["marmore"], col))
        filho(caixa(f"ala_topo{s}", (0, 0.2, H + 0.3), (19.8, 1.8, 0.6), M["marmore"], col))
        for k, u in enumerate((-4.75, 4.75)):
            filho(caixa(f"ala_moldura{s}{k}", (u, -0.25, H * 0.48), (5.6, 0.3, 10.3), M["metal_escuro"], col, chanfro=0.3, seg=4))
            t = filho(caixa(f"ala_tela{s}{k}", (u, -0.45, H * 0.48), (5.0, 0.2, 9.7), M["tela"], col, chanfro=0.02, seg=1))
            REF["telas"].append(t)
        for k, u in enumerate((-9.2, 0.0, 9.2)):
            w0, w1 = (2.2, 1.0) if k == 1 else (1.5, 0.7)
            perf = [(u - w0, 0), (u + w0, 0), (u + w1, H * 0.22), (u + w1, H * 0.78), (u + w0, H), (u - w0, H),
                    (u - w1, H * 0.78), (u - w1, H * 0.22)]
            pil = prisma(f"ala_pilastra{s}{k}", perf, -0.55, -0.2, M["pedra"], col)
            pil.parent = ala
        # caixa de som pendurada (line array) na ponta de fora
        for k in range(12):
            filho(caixa(f"pa{s}_{k}", (s * 10.9, -1.2 - 0.03 * k * k, H - 1.2 - k * 0.46), (1.2, 0.95, 0.44), M["preto"], col,
                        rot=(math.radians(-1.2 * k), 0, 0), chanfro=0.02))
    # ---------------- torres de fogo (cantos de cima) ----------------
    REF["torres"] = []
    for s in (-1, 1):
        x = s * 13.9
        caixa(f"torre{s}", (x, -1.0, zp + 1.6), (3.4, 3.4, 3.6), M["metal_escuro"], col, chanfro=0.08)
        caixa(f"torre_topo{s}", (x, -1.0, zp + 3.5), (3.8, 3.8, 0.3), M["metal_escuro"], col, chanfro=0.05)
        for k in range(4):
            cilindro(f"bico{s}{k}", (x + (k % 2 - 0.5) * 1.4, -1.0 + (k // 2 - 0.5) * 1.4, zp + 3.9), 0.22, 0.6, M["metal_escuro"], col, lados=16)
        REF["torres"].append(Vector((x, -1.0, zp + 4.2)))
    # ---------------- bastidores (atrás) ----------------
    caixa("bast_teto", (0, 14.0, D + 18.0), (64, 9, 0.5), M["preto"], col, chanfro=0)
    caixa("bast_fundo", (0, 18.5, D + 9.0), (64, 0.5, 18), M["preto"], col, chanfro=0)
    # ---------------- passarelas ----------------
    construir_passarelas(col, M)
    # ---------------- plataformas de fogos de artifício (atrás do palco) ----------------
    REF["fogos_bases"] = []
    for x in (-17.0, 0.0, 17.0):
        caixa(f"base_fogos{x}", (x, 24.0, 0.8), (7.5, 3.6, 1.6), M["metal_escuro"], col, chanfro=0.15)
        for k in range(8):
            cilindro(f"morteiro{x}_{k}", (x - 2.8 + k * 0.8, 24.0, 1.9), 0.2, 0.7, M["preto"], col, lados=12)
        REF["fogos_bases"].append(Vector((x, 24.0, 2.3)))
    # ---------------- iluminação arquitetônica (sempre presente, controlada) ----------------
    luzes_arquitetura(col)
    return col


def tira_curva(nome, p0, p1, p2, larg, alt, mat, col, n=40):
    """Passarela curva (bezier quadrática) com laterais."""
    bm = bmesh.new()
    pts = []
    for i in range(n + 1):
        t = i / n
        p = (1 - t) ** 2 * Vector(p0) + 2 * (1 - t) * t * Vector(p1) + t * t * Vector(p2)
        d = 2 * (1 - t) * (Vector(p1) - Vector(p0)) + 2 * t * (Vector(p2) - Vector(p1))
        d.normalize()
        nrm = Vector((-d.y, d.x))
        pts.append((p, nrm))
    lados = []
    for p, nrm in pts:
        a = p + nrm * larg / 2
        b = p - nrm * larg / 2
        lados.append([bm.verts.new((a.x, a.y, alt)), bm.verts.new((b.x, b.y, alt)),
                      bm.verts.new((b.x, b.y, 0)), bm.verts.new((a.x, a.y, 0))])
    for i in range(n):
        A, B = lados[i], lados[i + 1]
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(lados[0][::-1])
    bm.faces.new(lados[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return malha_bm(nome, bm, col, mat)


def construir_passarelas(col, M):
    D = DECK
    caixa("pista_central", (0, -27.0, D / 2), (4.6, 38.4, D), M["piso"], col, chanfro=0.03)
    cilindro("palco_redondo", (0, -51.5, D / 2), 6.5, D, M["piso"], col, lados=96)
    cilindro("palco_redondo_led", (0, -51.5, D - 0.04), 6.56, 0.06, M["led_borda"], col, lados=96)
    REF["centro_b"] = Vector((0, -51.5, D))
    REF["plat_alas"] = []
    for s in (-1, 1):
        tira_curva(f"pista_ala{s}", (s * 19.0, FRENTE + 0.5), (s * 26.0, -15.0), (s * 31.5, -27.5), 4.2, D, M["piso"], col)
        cilindro(f"plat_ala{s}", (s * 32.5, -31.0, D / 2), 4.6, D, M["piso"], col, lados=72)
        cilindro(f"plat_ala_led{s}", (s * 32.5, -31.0, D - 0.04), 4.66, 0.06, M["led_borda"], col, lados=72)
        REF["plat_alas"].append(Vector((s * 32.5, -31.0, D)))


def luzes_arquitetura(col):
    D = DECK
    zp, topo = REF["z_frontao"]
    # luzes rasantes nas colunas e no frontão (âmbar), controladas por 'arq_luz'
    REF["luz_arq"] = []
    for s in (-1, 1):
        l = luz(f"uplight_col{s}", "SPOT", (s * 10.6, COL_Y - 2.6, D + 0.6), 9000, (1.0, 0.78, 0.5),
                alvo=(s * 10.6, COL_Y, D + 15), angulo=math.radians(28), mistura=0.6, col=col)
        REF["luz_arq"].append((l, 9000))
    for x in (-8, 0, 8):
        l = luz(f"luz_frontao{x}", "SPOT", (x, COL_Y - 16, D + 8), 26000, (1.0, 0.86, 0.66),
                alvo=(x * 0.6, COL_Y, zp + 3), angulo=math.radians(22), mistura=0.5, col=col)
        REF["luz_arq"].append((l, 26000))
    for s in (-1, 1):
        l = luz(f"luz_ala{s}", "SPOT", (s * 22, -14, D + 3), 18000, (0.9, 0.85, 1.0),
                alvo=(s * 22, 6, D + 8), angulo=math.radians(38), mistura=0.6, col=col)
        REF["luz_arq"].append((l, 18000))


def nivel_arquitetura(f):
    for l, e in REF.get("luz_arq", []):
        l.data.energy = e * f
        l.hide_render = f <= 0.001
