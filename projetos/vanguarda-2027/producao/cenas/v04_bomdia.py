"""04 · VANGUARDA TV BOM DIA — "Heliostatos"

Um campo de 160 espelhos de verdade diante do nascer do sol. O logotipo arco-íris NÃO está na
parede: está atrás da câmera, e só existe como reflexo. Com os espelhos desalinhados ele vira
caleidoscópio; a cada batida um grupo trava no ângulo certo e a imagem se monta sozinha,
flutuando num espaço virtual atrás da parede. "TV" e "BOM DIA" são metal maciço na frente, e
só se encaixam no reflexo vistos de um único ponto: a posição final da câmera (anamorfose).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from vg import anim as A
from vg import geo, luz, tipos
from vg import materiais as M
from vg.bloco import Bloco, texto
from vg.cena import Cena

DUR = 9.0
AUDIO = (18.35, 8.98)
STORY = [.5, 1.6, 2.7, 3.8, 4.8, 5.9, 6.7, 7.6, 8.7]
NX, NZ = 17, 10
FUNDO = 15.0                              # o letreiro fica 15 unidades atrás do plano dos espelhos
ESC = 3.35
CAM = Vector((0, -14.5, .15))             # único ponto do espaço em que tudo se alinha


def monta():
    c = Cena("04_bomdia", "Vanguarda TV Bom Dia", DUR, exposicao=.15)
    c.pos.update(bloom=.40, limiar=1.15, tam=.6, vinheta=.30, dispersao=.010)

    # ------------------------------------------------ amanhecer (só existe nos reflexos)
    c.mundo("spruit_sunrise", .5, rot=math.radians(48 - 13), tinta=(1, 1, 1), corte=2.2)
    c.anima_mundo(forca=lambda t: (.03 + .12 * A.suave(A.faixa(t, .8, 4.2))) * (1 - A.suave(A.faixa(t, 4.3, 5.9))),
                  tinta=lambda t: A.mix((.22, .38, 1.0), (1, .96, .90), A.suave(A.faixa(t, 2.0, 7.0))))

    # ------------------------------------------------ letreiro de luz atrás da câmera (espelhado)
    ident = [k for k in ("A", "N", "G", "U", "A2", "R", "D", "A3")]
    m, nt, out = M.novo("letreiro_espectro")
    co = nt.no("ShaderNodeSeparateXYZ", {0: nt.no("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    cor = nt.rampa(nt.faixa(co, 1.62 * ESC, -1.62 * ESC, 0, 1), M.ESPECTRO)
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": 1.25})
    nt.t.links.new(e.outputs[0], out.inputs[0])
    b = Bloco(c, "bomdia", [m, m, M.fosco("corpo", (.02, .02, .02))], prof=.12, borda="chanfro")
    # reflexo de um ponto (x, y, z) no plano y=0 é (x, -y, z): basta pôr o letreiro em y=-FUNDO virado para o espelho
    b.raiz.location = (0, -FUNDO, 0)
    b.raiz.scale = (ESC, ESC, ESC)
    b.raiz.rotation_mode = "QUATERNION"
    g = math.radians(b.P["giro"])
    for k, o in b.o.items():
        me = o.data
        me.transform(Matrix.Scale(-1, 4, Vector((0, 1, 0))))     # frente vira para +Y (para os espelhos)
        me.flip_normals()
        if k == "V":
            o.hide_render = True
        o.visible_camera = False
        o.visible_shadow = False
        m.cycles.emission_sampling = "NONE"
    b.raiz.rotation_quaternion = Matrix.Rotation(-g, 3, "Y").to_quaternion()
    # enquanto os espelhos estão soltos há mais seis letreiros em volta: o caleidoscópio de 2004
    m2 = m.copy()
    m2.name = "letreiro_extra"
    e2 = next(n for n in m2.node_tree.nodes if n.type == "EMISSION")
    A.anima(m2.node_tree, e2.inputs["Strength"].path_from_id("default_value"),
            lambda t: 1.3 * (1 - A.suave(A.faixa(t, 3.7, 5.2))), DUR)
    # cada letreiro extra carrega o arco-íris inteiro (pela altura dele mesmo): em todo espelho há várias cores e preto entre elas
    nt2 = M.NT(m2.node_tree)
    fx = next(n for n in m2.node_tree.nodes if n.type == "MAP_RANGE")
    z2 = nt2.no("ShaderNodeSeparateXYZ", {0: nt2.no("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    m2.node_tree.links.new(nt2.conta("ADD", z2, nt2.atrib("bz", "OBJECT").outputs["Fac"]), fx.inputs["Value"])
    fx.inputs["From Min"].default_value, fx.inputs["From Max"].default_value = 1.62, -1.62
    malhas = {}
    for i, (az, el, d, es) in enumerate(((-58, 6, 13, 3.6), (52, -8, 12, 3.4), (-22, 48, 14, 4.0), (28, -46, 13, 3.8), (74, 34, 13, 3.6), (-78, -28, 13, 3.6), (8, 78, 12, 3.4))):
        v = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
        rz = c.vazio(f"Extra {i}", tuple(v * d))
        rz.rotation_mode = "QUATERNION"
        rz.rotation_quaternion = (-v).to_track_quat("Y", "Z") @ Matrix.Rotation(-g + i * 1.3, 3, "Y").to_quaternion()
        rz.scale = (es,) * 3
        for k, o in b.o.items():
            if k not in malhas:
                malhas[k] = o.data.copy()
                malhas[k].materials[0] = malhas[k].materials[1] = m2
            import bpy
            q = c.add(bpy.data.objects.new(f"x{i}_{k}", malhas[k]), "Letreiros")
            q.location, q.parent = b.base[k], rz
            q["bz"] = b.base[k].z
            q.visible_camera = q.visible_shadow = False
            A.visivel(q, [(0, True), (5.25, False)])

    # ------------------------------------------------ espelhos
    pos, at = [], {k: [] for k in ("rx", "rz", "tq", "rnd", "dist", "col")}
    r = np.random.default_rng(21)
    trava = [4.17, 4.43, 4.65, 5.0, 5.35, 5.83, 6.06, 6.36]
    for j in range(NZ):
        for i in range(NX):
            x, z = (i - NX / 2 + .5), (j - NZ / 2 + .5)
            pos.append((x, 0, z))
            d = math.hypot(x / 6.5, z / 3.6)
            at["rx"].append(r.uniform(-1, 1)); at["rz"].append(r.uniform(-1, 1)); at["rnd"].append(r.random())
            q = min(7, max(0, int(d * 5.2 + r.uniform(-1.3, 1.3))))
            at["tq"].append(trava[q] + r.uniform(0, .10)); at["dist"].append(d); at["col"].append((x + NX / 2) / NX)
    pts = geo.nuvem_pontos(c, "Heliostatos", pos, at)
    esp = M.metal("espelho", "prata", rug=.012, marcas=.012, escala=1.5)
    mold = M.metal("moldura", "aluminio", rug=.22, marcas=.05)
    # quando a imagem trava, as molduras escurecem: fora do letreiro não sobra grade, só preto
    M.escurece(mold, lambda t: A.suave(A.faixa(t, 5.5, 6.75)), DUR)
    corpo = M.fosco("atras", (.004, .004, .005), .5)
    w = .484
    vs = [(-w, 0, -w), (w, 0, -w), (w, 0, w), (-w, 0, w), (-w, .07, -w), (w, .07, -w), (w, .07, w), (-w, .07, w)]
    pc = geo.peca(c, "Espelho", vs, [(0, 1, 2, 3), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4), (5, 4, 7, 6)],
                  [esp, mold, corpo], chanfro=.012, seg=2)
    for p in pc.data.polygons:
        p.material_index = 0 if p.index == 0 else (2 if p.index == 5 else 1)
    pc.modifiers["Chanfro"].material = 1
    G = geo.GN("GN Heliostatos")
    t = G.tempo
    s = G.mola(G.conta("SUBTRACT", t, G.atr("tq")), 2.4, .38)
    solto = G.conta("SUBTRACT", 1.0, s)
    n1, nv = G.ruido(G.posicao(), .22, 1.0, w=G.conta("MULTIPLY", t, .55))
    nx, _, nz = G.sep(G.vet("SUBTRACT", nv, (.5, .5, .5)))
    amp = G.faixa(t, 0, 2.2, .30, .72, "SMOOTHSTEP")
    rx = G.conta("MULTIPLY", G.conta("MULTIPLY", G.conta("ADD", G.conta("MULTIPLY", nx, 2.6), G.conta("MULTIPLY", G.atr("rx"), .45)), amp), solto)
    rz = G.conta("MULTIPLY", G.conta("MULTIPLY", G.conta("ADD", G.conta("MULTIPLY", nz, 3.0), G.conta("MULTIPLY", G.atr("rz"), .55)), amp), solto)
    # onda: cada coluna dá uma volta completa (o verso escuro passa, como persianas ao amanhecer)
    v = G.conta("SUBTRACT", G.conta("SUBTRACT", t, 1.75), G.conta("MULTIPLY", G.atr("col"), 1.1))
    volta = G.conta("MULTIPLY", G.degrau(v, 1.15), 2 * math.pi)
    rz = G.conta("ADD", rz, volta)
    # os três toques finais atravessam os espelhos como uma onda: o reflexo treme do centro para fora e volta ao lugar
    px, _, pz = G.sep(G.posicao())
    onda = 0.0
    for h, forca in ((7.53, .050), (7.75, .038), (8.10, .056)):
        u = G.conta("MAXIMUM", G.conta("SUBTRACT", G.conta("SUBTRACT", t, h - .02), G.conta("MULTIPLY", G.atr("dist"), .13)), 0.0)
        onda = G.conta("ADD", onda, G.conta("MULTIPLY", G.conta("MULTIPLY", G.conta("SINE", G.conta("MULTIPLY", u, 2 * math.pi * 3.6)), G.conta("EXPONENT", G.conta("MULTIPLY", u, -8.0))), forca))
    rx = G.conta("ADD", rx, G.conta("MULTIPLY", onda, G.conta("MULTIPLY", pz, 1 / 3.0)))
    rz = G.conta("SUBTRACT", rz, G.conta("MULTIPLY", onda, G.conta("MULTIPLY", px, 1 / 4.5)))
    y = G.conta("MULTIPLY", G.conta("MULTIPLY", G.conta("SUBTRACT", G.atr("rnd"), .5), 1.5), G.conta("MULTIPLY", solto, G.faixa(t, 1.0, 2.6)))
    ge = G.move(G.ent, desl=G.xyz(0, y, 0))
    G.fim(G.instancia(ge, G.objeto(pc), rot=G.rotor(G.xyz(rx, 0, rz))), pts)

    # ------------------------------------------------ TV + BOM DIA: metal na frente, alinhado por anamorfose
    face = M.aluminio("face", rug=.22, aniso=.55, escova="x", riscos=.22)
    mats = [face, M.cromo("bisel", rug=.05), M.aluminio("lado", rug=.2, aniso=0, escova=None)]
    PLANO = -.17                       # quase encostado: o espelho vira a espessura da letra, sem fantasma
    k = (PLANO - CAM.y) / (FUNDO - CAM.y)
    R = Matrix.Rotation(-g, 3, "Y")

    def ancora(x, z):                      # ponto do bloco (desinclinado) -> posição na frente dos espelhos
        P = R @ Vector((x * ESC, 0, z * ESC)) + Vector((0, FUNDO, 0))
        return CAM + (P - CAM) * k
    esc = ESC * k
    peças = []
    V = b.base["V"]
    tl = tipos.letra("T", "T", mats, c.colecao("Tipografia"), prof=.15, b=.020)
    lt = tl["larg"]; tipos.centraliza(tl, "xyz")
    vl = tipos.letra("V", "V_metal", mats, c.colecao("Tipografia"), prof=.15, b=.020)
    lv = vl["larg"]; tipos.centraliza(vl, "xyz")
    peças += [(tl, V.x - lv / 2 - lt / 2 + .12, V.z, esc, 6.60), (vl, V.x, V.z, esc, 6.72)]
    x, HB = .98, .56
    cx = b.centro.x
    for i, (ch, dx) in enumerate(zip("BOMDIA", (0, 0, 0, .16, 0, 0))):
        o = tipos.letra(ch, f"bd{i}_{ch}", mats, c.colecao("Tipografia"), peso="Demi", prof=.17, b=.026)
        l = o["larg"] * HB
        tipos.centraliza(o, "xyz")
        x += dx + (-.02 if ch == "A" else 0)
        peças.append((o, x + l / 2, -.50, esc * HB, 6.83 + i * .06))
        x += l + .022
    r2 = np.random.default_rng(5)
    for o, px, pz, es, t0 in peças:
        fim = ancora(px, pz)
        ini = fim + Vector((r2.uniform(-3, 3), -13, r2.uniform(-2.5, 2.5)))
        q1 = R.to_quaternion()
        gx = r2.uniform(-1, 1)
        o.scale = (es, es, es)
        o.rotation_mode = "QUATERNION"
        A.anima(o, "location", lambda t, a=ini, b_=fim, t0=t0: tuple(a.lerp(b_, A.sai(A.faixa(t, t0 - .55, t0), 2.2))
                                                                    + Vector((0, .10 * A.pulso(t - t0, 5, .2), 0))), DUR)
        A.anima(o, "rotation_quaternion", lambda t, t0=t0, gx=gx: tuple(
            (Matrix.Rotation(3.4 * gx * (1 - A.sai(A.faixa(t, t0 - .55, t0 + .1), 3)), 3, "Z")
             @ Matrix.Rotation(-2.6 * (1 - A.sai(A.faixa(t, t0 - .55, t0 + .1), 3)), 3, "X") @ R).to_quaternion()), DUR)
        A.visivel(o, [(0, False), (t0 - .55, True)])
        o.visible_glossy = False                       # sem imagem dupla no espelho: o nome lê limpo
    # o sol nasce DENTRO do espelho preto: um disco de fogo atrás da câmera, sobe por trás do letreiro refletido
    sm, snt, sout = M.novo("sol_no_espelho")
    uv = snt.vet("SUBTRACT", snt.no("ShaderNodeTexCoord").outputs["UV"], (.5, .5, 0))
    r_ = snt.conta("MULTIPLY", snt.vet("LENGTH", uv), 2.0)
    disco, aura = snt.faixa(r_, .30, .315, 1, 0), snt.conta("POWER", snt.faixa(r_, .30, 1.0, 1, 0), 3.2)
    se = snt.no("ShaderNodeEmission", {"Color": snt.mistura(disco, (1, .20, .02, 1), (1, .52, .13, 1)), "Strength": snt.conta("ADD", snt.conta("MULTIPLY", disco, 9.0), snt.conta("MULTIPLY", aura, .42))})
    sa = snt.no("ShaderNodeAddShader")
    snt.t.links.new(se.outputs[0], sa.inputs[0]); snt.t.links.new(snt.no("ShaderNodeBsdfTransparent").outputs[0], sa.inputs[1]); snt.t.links.new(sa.outputs[0], sout.inputs[0])
    sm.cycles.emission_sampling = "NONE"
    sol = c.plano("Sol", (15, 15), (0, -46, 0), (math.radians(-90), 0, 0), sm)
    sol.visible_camera = sol.visible_shadow = False
    A.anima(sol, "location", lambda t: (11.6, -46, -26 + 33.4 * A.sai(A.faixa(t, 4.4, 7.4), 2.4)), DUR)
    A.visivel(sol, [(0, False), (4.4, True)])
    # estúdio das peças de metal (não aparece nos espelhos)
    PN = [c.painel("Rebatedor", (-4, -15, 3), (0, 0, 0), (13, 11), .42, (1, .93, .84), borda=.5),
          c.painel("Rebatedor nome", (6.4, -15, .2), (3.2, 0, .3), (10, 6), .95, (1, .95, .88), borda=.4),       # é ele que o nome reflete c.painel("Topo", (0, -4, 8), (0, 0, 0), (11, 2), 5, (1, .92, .80)),
          c.painel("Recorte D", (8, .6, 0), (0, 0, 0), (1.2, 8), 9, (1, .62, .30)), c.painel("Recorte E", (-8, .6, 0), (0, 0, 0), (1.2, 8), 7, (.62, .78, 1))]
    c.so_ilumina(PN, [p[0] for p in peças], "Pecas")
    luz.acende(c, PN, lambda t: A.suave(A.faixa(t, 5.6, 6.6)))
    L = luz.degrade(c, 1.5, cores=((1, .84, .66), (.74, .84, 1), (1, .95, .9)), centro=(-1.0, -1.4, .8), esc=1.2)
    L.append(c.area("Bom dia", (2.2, -4.6, -1.6), tuple(ancora(1.75, -.5)), (1.6, .8), 190, (1, .93, .84)))
    L.append(c.area("Bom dia alto", (4.6, -4.2, 3.4), tuple(ancora(2.5, -.5)), (1.8, .8), 260, (1, .90, .76)))
    # os três toques finais da trilha: a luz responde
    toque = lambda t: 1.1 * A.queda(t - 7.53, .11) + 1.1 * A.queda(t - 7.75, .13) + 1.3 * A.queda(t - 8.10, .26)
    luz.acende(c, L, lambda t: A.suave(A.faixa(t, 5.6, 6.8)) * (1 + toque(t)))
    c.so_ilumina(L, [p[0] for p in peças])               # não aparecem dentro dos espelhos

    # ------------------------------------------------ câmera: rente ao vidro -> recuo -> ponto exato
    c.camera(33, f=.22)
    kp = [(0, (-4.6, -1.9, -1.5)), (1.4, (-2.6, -2.3, -.9)), (2.6, (1.8, -4.8, .8)), (3.9, (6.4, -10.2, 2.9)), (5.4, (2.6, -13.8, 1.3)),
          (6.7, tuple(CAM)), (9.0, tuple(CAM + Vector((0, .55, 0))))]
    ka = [(0, (-2.9, .2, -.7)), (1.4, (-.6, .2, -.1)), (2.6, (1.2, 0, .2)), (3.9, (.4, 0, 0)), (5.4, (0, 0, .1)), (6.7, (0, 0, .15)), (9.0, (0, 0, .15))]
    c.anima_camera(lambda t: A.spline(t, kp), lambda t: A.spline(t, ka),
                   lambda t: A.trilha(t, [(0, 24), (1.6, 14), (3.9, -9), (6.0, 0)]),
                   foco=lambda t: A.mix((-3.4, 0, -1.0), (0, -.3, 0), A.suave(A.faixa(t, .4, 2.4))),
                   fstop=lambda t: A.trilha(t, [(0, .55), (2.0, .60), (4.5, 1.2)]))
    c.recentra(5.2, 6.7, dx=-.10, dy=-.05)
    return c
