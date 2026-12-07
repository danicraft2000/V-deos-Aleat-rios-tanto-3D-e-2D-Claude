"""As tomadas do trailer (1:30, 24 fps, 2160 quadros): câmera, luzes e animação de cada uma."""
import bpy, math, random
from mathutils import Vector, Matrix, Quaternion
from . import base, ambiente, palco, estadio, publico, banda, efeitos, maquinas, mundo
from .base import cena, suave, suave5, lerp, lerpv, FPS, luz, controle, colecao

TOMADAS = [
    ("01_amanhecer", 1, 168), ("02_portoes", 169, 336), ("03_dia", 337, 576), ("04_2125", 577, 720),
    ("05a_trem", 721, 888), ("05b_farol", 889, 960), ("06_explosao", 961, 1104),
    ("07a_bateria", 1105, 1152), ("07b_guitarra", 1153, 1200), ("07c_violinos", 1201, 1248),
    ("07d_vocal", 1249, 1296), ("07e_banda", 1297, 1344),
    ("08_unexpectanse", 1345, 1536), ("09_wars", 1537, 1728),
    ("10a_sinos", 1729, 1800), ("10b_canhoes", 1801, 1920), ("10c_fogos", 1921, 2016),
    ("11a_final", 2017, 2064), ("11b_logo", 2065, 2160),
]
TOTAL = 2160
EST = {}


def faixa(nome):
    for n, a, b in TOMADAS:
        if n == nome:
            return a, b
    raise KeyError(nome)


def tempo(f):
    return (f - 1) / FPS


# ---------------------------------------------------------------- câmera
def olhar(pos, alvo, cima=(0, 0, 1)):
    f = (Vector(alvo) - Vector(pos)).normalized()
    r = f.cross(Vector(cima))
    if r.length < 1e-4:
        r = f.cross(Vector((0, 1, 0)))
    r.normalize()
    u = r.cross(f)
    m = Matrix((r, u, -f)).transposed()
    return m.to_quaternion()


def caminho(cam, f0, f1, fn, passo=1):
    """fn(u, t) -> (pos, alvo, lente[, cima]); grava chaves por quadro."""
    cam.rotation_mode = "QUATERNION"
    q_ant = None
    for f in list(range(f0, f1 + 1, passo)) + [f1]:
        u = (f - f0) / max(1, (f1 - f0))
        r = fn(u, tempo(f))
        pos, alvo, lente = r[0], r[1], r[2]
        cima = r[3] if len(r) > 3 else (0, 0, 1)
        q = olhar(pos, alvo, cima)
        if q_ant is not None and q_ant.dot(q) < 0:
            q.negate()
        q_ant = q
        cam.location = pos
        cam.rotation_quaternion = q
        cam.data.lens = lente
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def tremor(t, amp, freq=11.0, sem=0.0):
    return Vector((amp * math.sin(t * freq + sem) * math.sin(t * freq * 0.37 + 1.3),
                   amp * 0.4 * math.sin(t * freq * 0.83 + 2.1),
                   amp * math.sin(t * freq * 1.21 + 0.7) * math.cos(t * freq * 0.29)))


def impacto(t, t0, amp=0.25, dur=0.8):
    a = t - t0
    if a < 0 or a > dur:
        return Vector((0, 0, 0))
    return tremor(t, amp * (1 - a / dur) ** 2, freq=35.0)


# ---------------------------------------------------------------- iluminação de show
def montar_rig():
    col = colecao("rig")
    mat = efeitos.material_feixe()
    corpo = base.material("corpo_refletor", (0.02, 0.02, 0.02), 0.4, metal=0.5)
    D = palco.DECK
    rs = []
    for i, x in enumerate((-26, -20, -14.5, -9.5, -3.2, 3.2, 9.5, 14.5, 20, 26)):
        rs.append(efeitos.Refletor(f"rig_chao{i}", (x, 7.6 if abs(x) > 12 else 7.2, D + 0.5), mat, corpo, col))
    for i, x in enumerate((-29, -22, -15.5, 15.5, 22, 29)):
        rs.append(efeitos.Refletor(f"rig_ala{i}", (x, 4.5, D + 0.4 + 15.0), mat, corpo, col))
    zp, topo = palco.REF["z_frontao"]
    for i, x in enumerate((-9.5, -4.5, 4.5, 9.5)):
        rs.append(efeitos.Refletor(f"rig_teto{i}", (x, -4.0, zp - 0.2), mat, corpo, col))
    EST["rig"] = rs
    montar_luz_banda()
    return rs


def montar_luz_banda():
    """Luz de frente (da torre de som), canhão seguidor no vocalista e contraluz em cada músico."""
    col = colecao("rig")
    D = palco.DECK
    zp = D + 0.4
    frente = []
    for s in (-1, 1):
        frente.append(luz(f"frente{s}", "SPOT", (s * 14, -44, 17), 9000, (1.0, 0.9, 0.78), alvo=(s * 4.5, -5, D + 1.5),
                          angulo=math.radians(16), mistura=0.7, raio=0.6, col=col))
    seguidor = luz("seguidor", "SPOT", (2, -47, 15), 60000, (1.0, 0.95, 0.9), alvo=(0, -6.4, zp + 1.3),
                   angulo=math.radians(4.5), mistura=0.35, raio=0.3, col=col)
    alvos = [(0, 4.95, D + 1.6), (-6.6, 5.0, D + 1.5), (6.6, 5.0, D + 1.5), (-8.6, -4.6, zp + 1.2), (8.6, -4.6, zp + 1.2),
             (-4.3, -2.4, zp + 1.2), (0, -6.4, zp + 1.2), (-19.0, 0.6, D + 1.4), (19.0, 0.6, D + 1.4)]
    contra = []
    for i, a in enumerate(alvos):
        a = Vector(a)
        p = a + Vector((0.0, 6.5 if a.y < 3 else 3.2, 10.5))
        contra.append(luz(f"contra{i}", "SPOT", p, 17000, (1, 1, 1), alvo=a, angulo=math.radians(24 if abs(a.x) > 15 else 17),
                          mistura=0.4, raio=0.15, col=col))
    EST["luz_banda"] = dict(frente=frente, seguidor=seguidor, contra=contra)


def luz_banda(frente=1.0, seguidor=1.0, contra=1.0, cor=(1.0, 0.8, 0.6)):
    lb = EST.get("luz_banda")
    if not lb:
        return
    for o in lb["frente"]:
        o.data.energy = 9000 * frente
    lb["seguidor"].data.energy = 60000 * seguidor
    c = Vector(cor) * 0.75 + Vector((0.25, 0.25, 0.25))
    for o in lb["contra"]:
        o.data.energy = 17000 * contra
        o.data.color = c


def mirar_rig(t, modo, alvo=None, abertura=1.0):
    for i, r in enumerate(EST.get("rig", [])):
        fase = i * 0.7
        x = r.pos.x
        if modo == "leque":
            d = Vector((x / 30 * 0.8 + 0.35 * math.sin(t * 1.3 + fase) * abertura, -1.0, 0.25 + 0.3 * math.sin(t * 0.9 + fase * 0.5)))
        elif modo == "ceu":
            d = Vector((0.12 * math.sin(t * 0.8 + fase) + x / 120, -0.18 + 0.1 * math.sin(t * 0.6 + fase), 1.0))
        elif modo == "cruzado":
            s = 1 if i % 2 == 0 else -1
            d = Vector((s * (0.55 + 0.25 * math.sin(t * 2.0 + fase)), -1.0, 0.35))
        elif modo == "alvo":
            p = Vector(alvo) + Vector((6 * math.sin(t * 1.7 + fase), 0, 4 * math.sin(t * 1.1 + fase * 2)))
            d = p - r.pos
        else:
            d = Vector((0, -1, 0.3))
        r.apontar(d)


def ligar_rig(nivel, cor, so=None):
    sc = cena()
    sc["feixe_r"], sc["feixe_g"], sc["feixe_b"] = cor
    sc["feixe_forca"] = 0.45 * nivel
    for i, r in enumerate(EST.get("rig", [])):
        on = nivel if (so is None or i in so) else 0.0
        r.ligar(on, cor)
    lb = EST.get("luz_banda")
    if lb and EST.get("contra_auto", True):
        c = Vector(cor) * 0.75 + Vector((0.25, 0.25, 0.25))
        for o in lb["contra"]:
            o.data.color = c


def montar_lasers(n=10):
    col = colecao("lasers")
    mat = efeitos.material_laser((0.15, 1.0, 0.55))
    zp, topo = palco.REF["z_frontao"]
    ls = []
    for i in range(n):
        o = efeitos.cone(f"laser{i}", 180.0, 0.03, 0.03, col, mat, lados=6)
        o.location = (0, -6.8, zp - 0.4)
        ls.append(o)
    EST["lasers"] = ls


def mirar_lasers(t):
    ls = EST.get("lasers", [])
    for i, o in enumerate(ls):
        a = (i / (len(ls) - 1) - 0.5) * math.radians(110) + 0.25 * math.sin(t * 1.1)
        el = math.radians(-2 + 7 * math.sin(t * 2.3 + i * 0.4))
        d = Vector((math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el)))
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()


# ---------------------------------------------------------------- estados comuns
def telas(**kw):
    sc = cena()
    for k in ("tela_azul", "tela_vermelho", "tela_ouro", "tela_dia", "tela_farol"):
        sc[k] = 0.0
    sc["tela_base"] = 1.0
    sc["tela_brilho"] = 2.0
    for k, v in kw.items():
        sc["tela_" + k if not k.startswith("tela_") and k != "farol_tam" else k] = v


def noite_show(arq=0.35, celulares=1.0, refletores=0.0):
    ambiente.definir_hora(22.0)
    estadio.nivel_refletores(refletores)
    palco.nivel_arquitetura(arq)
    sc = cena()
    sc["celulares"] = celulares
    sc["celulares_arq"] = celulares
    sc["lotacao"] = 1.0
    sc["janelas"] = 1.0
    publico.ajustar(lotacao=1.0)


def esconder(*nomes, valor=True):
    for n in nomes:
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = valor
            for c in o.children_recursive:
                c.hide_render = valor


def esconder_banda(valor=True):
    col = bpy.data.collections.get("banda")
    if col:
        col.hide_render = valor


def nivel_sinos_luz(f):
    for o in bpy.data.objects:
        if o.name.startswith("luz_nicho"):
            if "e0" not in o:
                o["e0"] = o.data.energy
            o.data.energy = o["e0"] * f


def balancar_sinos(t, inicio, amp=math.radians(28), ordem=(0, 4, 1, 3, 2), atraso=0.35):
    """Sinos balançam (os menores primeiro)."""
    batidas = []
    for k, i in enumerate(ordem):
        piv = palco.REF["sinos"][i]
        e = palco.SINOS[i][1]
        T = 1.3 + 0.9 * e
        a = t - (inicio + k * atraso)
        if a <= 0:
            piv.rotation_euler.x = 0
            continue
        env = min(1.0, a / 0.6)
        piv.rotation_euler.x = amp * env * math.sin(math.tau * a / T)
    return batidas


# ---------------------------------------------------------------- montagem por tomada
def preparar(nome):
    """Constrói a cena da tomada e devolve (f0, f1)."""
    f0, f1 = faixa(nome)
    grupo = nome.split("_")[0]
    precisa_publico = nome not in ("05a_trem", "11b_logo")
    dens = 2.0
    if nome in ("01_amanhecer",):
        dens = 1.0
    cam = mundo.construir(publico_campo=precisa_publico, densidade=dens)
    EST.clear()
    EST["cam"] = cam
    EST["nome"] = nome
    controle("tempo", 0.0)
    for c in ("fogo_e", "fogo_d"):
        controle(c, 0.0)
    if nome not in ("05a_trem", "11b_logo", "01_amanhecer", "02_portoes", "03_dia"):
        banda.construir()
        montar_rig()
        zp, topo = palco.REF["z_frontao"]
        for s, p in zip(("e", "d"), palco.REF["torres"]):
            efeitos.chama(f"chama_{s}", p, 9.0, 1.8, f"fogo_{s}")
    if nome in ("01_amanhecer", "02_portoes", "03_dia", "05a_trem", "10c_fogos"):
        estadio.construir_cidade()
    telas()
    chave = nome.split("_")[0]
    fn = globals().get("_" + chave) or globals()["_" + chave[:2]]
    fn(cam, f0, f1)
    sc = cena()
    sc.frame_start, sc.frame_end = f0, f1
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(_por_quadro)
    sc.frame_set(f0)
    return f0, f1


def _por_quadro(sc, *args):
    f = sc.frame_current + sc.frame_subframe
    t = (f - 1) / FPS
    sc["tempo"] = t
    if "quadro" in EST:
        EST["quadro"](f, t)
    efeitos.atualizar(t)


# ================================================================ 01 amanhecer
def _01(cam, f0, f1):
    ambiente.definir_hora(6.3)
    estadio.nivel_refletores(0.0)
    palco.nivel_arquitetura(0.55)
    sc = cena()
    sc["lotacao"] = 0.0
    sc["janelas"] = 0.12
    publico.ajustar(lotacao=0.0)
    telas(base=1.0)

    def fn(u, t):
        e = suave(u)
        pos = lerpv((-110, -520, 8), (-35, -300, 118), e)
        alvo = lerpv((-10, -60, 26), (0, -2, 26), suave5(u))
        return pos, alvo, lerp(30, 36, e)
    caminho(cam, f0, f1, fn)


# ================================================================ 02 portões
def _02(cam, f0, f1):
    ambiente.definir_hora(9.95)
    estadio.nivel_refletores(0.0)
    palco.nivel_arquitetura(0.0)
    sc = cena()
    sc["lotacao"] = 0.05
    publico.ajustar(lotacao=0.02)
    telas(dia=0.6)
    gp = estadio.REF["portao_centro"]
    # fila de gente correndo para dentro (pontos fora do portão)
    M = publico.REF["M"]
    colv, _ = publico.variantes(M, "variantes_corrida", poses=("corre_a", "corre_b"))
    random.seed(5)
    pts = []
    for i in range(420):
        x = random.gauss(0, 4.2)
        y = gp.y - random.uniform(2, 55)
        pts.append(dict(co=(x, y, 0.02), variante=0, ordem=0.0, fase=random.random(), escala=random.uniform(0.92, 1.06),
                        rot=math.radians(random.uniform(-12, 12)), ))
    col = colecao("fila")
    fila = publico.nuvem_de_pontos("fila", pts, col)
    mod = fila.modifiers.new("corrida", "NODES")
    mod.node_group = publico.arvore_multidao("corrida", colv, freq=2.0, alterna=True)
    publico.ajustar(lotacao=1.0, pulo=0.35, mod=mod)
    t0 = tempo(f0)
    for f in range(f0, f1 + 1, 2):
        t = tempo(f) - t0
        andar = max(0.0, t - 1.2)
        fila.location = (0, 4.2 * andar - 1.0 * min(andar, 0.6) ** 2, 0)
        fila.keyframe_insert("location", frame=f)
    EST["quadro"] = lambda f, t: estadio.abrir_portao(suave((t - t0 - 0.3) / 1.6))

    def fn(u, t):
        pos = Vector((1.5, gp.y - 52 + 9 * suave(u), 1.75))
        return pos, (0, gp.y + 40, 4.0), 30
    caminho(cam, f0, f1, fn)


# ================================================================ 03 o dia inteiro (time-lapse)
def _03(cam, f0, f1):
    sc = cena()
    t0 = tempo(f0)
    dur = tempo(f1) - t0

    def quadro(f, t):
        u = (t - t0) / dur
        hora = 11.0 + (20.5 - 11.0) * suave(u * 1.04)
        e = ambiente.definir_hora(hora)
        lot = suave(u / 0.7)
        sc["lotacao"] = 0.1 + 0.88 * lot
        publico.ajustar(lotacao=0.05 + 0.95 * lot, pulo=0.25 * suave((u - 0.3) / 0.3))
        noite = sc["noite"]
        estadio.nivel_refletores(suave((hora - 18.0) / 0.8))
        palco.nivel_arquitetura(suave((hora - 18.3) / 1.2) * 0.6)
        sc["janelas"] = suave((hora - 17.5) / 1.5)
        sc["celulares"] = 0.4 * suave((hora - 19.0) / 1.0)
        sc["celulares_arq"] = sc["celulares"]
        telas(dia=1.0)
        sc["tela_brilho"] = 2.0 + 2.0 * noite
    EST["quadro"] = quadro

    def fn(u, t):
        pos = lerpv((72, -118, 44), (58, -112, 40), suave(u))
        alvo = lerpv((0, -10, 8), (0, -4, 12), suave(u))
        return pos, alvo, 24
    caminho(cam, f0, f1, fn)


# ================================================================ 04 21:25
def _04(cam, f0, f1):
    sc = cena()
    t0 = tempo(f0)
    esconder_banda(True)
    noite_show(arq=0.25, celulares=0.0, refletores=1.0)
    telas(base=1.0)
    sc["tela_brilho"] = 1.0

    def quadro(f, t):
        a = t - t0
        apaga = suave((a - 1.0) / 0.25)
        estadio.nivel_refletores(1.0 - apaga)
        palco.nivel_arquitetura(0.25 * (1 - apaga) + 0.0)
        nivel_sinos_luz(0.6 + 0.8 * apaga)
        cel = suave((a - 1.4) / 1.6)
        sc["celulares"] = cel
        sc["celulares_arq"] = cel
        sc["tela_base"] = 1.0 - apaga * 0.8
        publico.ajustar(pulo=0.3 * apaga * (1 - suave((a - 4.0) / 1.0)))
        ligar_rig(0.0, (1, 1, 1))
    EST["quadro"] = quadro

    def fn(u, t):
        pos = lerpv((5.0, -70, 3.5), (3.5, -61, 3.7), suave(u)) + tremor(t, 0.02, 3)
        return pos, (0, 0, 13.5), 32
    caminho(cam, f0, f1, fn)


# ================================================================ 05a trem lá fora
def _05a(cam, f0, f1):
    sc = cena()
    ambiente.definir_hora(22.0)
    estadio.nivel_refletores(0.35)
    palco.nivel_arquitetura(0.6)
    sc["janelas"] = 1.0
    sol = ambiente.REF["sol"]
    sol.hide_render = False
    sol.data.energy = 0.35
    sol.data.color = (0.55, 0.65, 1.0)
    sol.rotation_euler = (math.radians(35), 0, math.radians(200))
    loco = maquinas.locomotiva("loco", 1.0)
    maquinas.trilhos(1500, 96)
    # postes ao lado da linha (dão noção de velocidade)
    colp = colecao("postes")
    madeira = base.ruido_rugosidade(base.material("poste", (0.1, 0.07, 0.05), 0.8), escala=8, var=0.1, relevo=0.2)
    for y in range(100, 1500, 38):
        base.cilindro("poste", (6.5, y, 4.5), 0.13, 9.0, madeira, colp, lados=10)
        base.caixa("travessa", (6.5, y, 8.4), (1.8, 0.12, 0.12), madeira, colp, chanfro=0)
    # fumaça e faíscas
    mat_f = efeitos.material_fumaca("fumaca_trem", densidade=0.9, cor=(0.5, 0.5, 0.52))
    fum = efeitos.Fumaca("fumaca", 34, mat_f)
    mat_v = efeitos.material_fumaca("vapor_trem", densidade=0.6, cor=(0.9, 0.9, 0.92))
    vap = efeitos.Fumaca("vapor", 10, mat_v)
    fs = efeitos.Particulas("faiscas_trem", forca=40.0)
    V = 32.0
    t0 = tempo(f0)
    y0 = 520.0

    def ytrem(t):
        return y0 - V * (t - t0)
    m = loco.matrix_world.copy()
    ch = maquinas.REF["chamine_local"]
    t = t0 - 1.5
    while t < tempo(f1) + 0.1:
        py = ytrem(t)
        fum.add(t, (ch.x, py + ch.y, ch.z), (random.uniform(-0.5, 0.5), V * 0.25, 3.5), 1.6, 0.6, 3.8, dens=1.0, subida=1.4)
        t += 0.07
    t = t0 - 0.5
    while t < tempo(f1):
        py = ytrem(t)
        for s in (-1, 1):
            vap.add(t, (s * 1.5, py - 4.6, 0.9), (s * 3.0, V * 0.3, 0.4), 0.6, 0.3, 1.4, dens=0.6, subida=0.3)
        t += 0.45
    for s in (-1, 1):
        efeitos.faiscas(fs, t0 - 0.5, tempo(f1), lambda tt, s=s: Vector((s * 0.75, ytrem(tt) + random.choice((-2.0, 0.0, 2.0)) + 0.6, 0.35)),
                        taxa=50, vel=(3, 8), vida=(0.15, 0.45), dirb=Vector((s * 0.6, 1.0, 0.5)), abertura=0.5, raio=0.018)
    efeitos.faiscas(fs, t0 - 0.5, tempo(f1), lambda tt: Vector((0, ytrem(tt) + ch.y, ch.z + 0.2)), taxa=20,
                    cor=(1.0, 0.45, 0.1), vel=(3, 7), vida=(0.5, 1.2), dirb=Vector((0, 1.0, 1.0)), abertura=0.6, raio=0.03, gravidade=0.3)
    # feixe do farol
    mf = base.material_aditivo("feixe_farol", (1.0, 0.9, 0.7), 1.2, ao_longo=1.5, ruido=0.4)
    fx = efeitos.cone("farol_feixe", 60.0, 9.0, 0.2, colecao("trem"), mf)
    fx.parent = loco
    fx.location = (0, -6.1, 3.47)
    fx.rotation_euler = (math.radians(92), 0, 0)
    for f in range(f0 - 2, f1 + 3):
        t = tempo(f)
        loco.location = (0, ytrem(t), 0)
        loco.keyframe_insert("location", frame=f)
        maquinas.pose_rodas(y0 - ytrem(t))
        for r, s in maquinas.REF["rodas"] + maquinas.REF["rodas_peq"]:
            r.keyframe_insert("rotation_euler", frame=f)
        for s, ac, bp in maquinas.REF["bielas"]:
            ac.keyframe_insert("location", frame=f)
            bp.keyframe_insert("location", frame=f)
            bp.keyframe_insert("rotation_euler", frame=f)

    def fn(u, t):
        yt = ytrem(t)
        e = suave(u)
        rel = lerpv((3.6, 1.0, 1.05), (9.5, 13.0, 4.2), e)
        alvo_rel = lerpv((0.2, -6.5, 1.6), (0.0, -40.0, 3.0), suave(u * 1.2))
        pos = Vector((rel.x, yt + rel.y, rel.z)) + tremor(t, 0.035, 18)
        alvo = Vector((alvo_rel.x, yt + alvo_rel.y, alvo_rel.z))
        return pos, alvo, lerp(26, 30, e)
    caminho(cam, f0, f1, fn)
    sc.render.use_motion_blur = True


# ================================================================ 05b telões com o farol chegando
def _05b(cam, f0, f1):
    sc = cena()
    esconder_banda(True)
    noite_show(arq=0.08, celulares=1.0)
    nivel_sinos_luz(1.2)
    t0 = tempo(f0)

    def quadro(f, t):
        a = (t - t0) / (tempo(f1) - t0)
        telas(farol=1.0, base=0.0)
        sc["farol_tam"] = 0.4 + 7.5 * a ** 2.2
        sc["tela_brilho"] = 2.0 + 6 * a
        ligar_rig(0.0, (1, 1, 1))
        publico.ajustar(pulo=0.15)
    EST["quadro"] = quadro

    def fn(u, t):
        pos = lerpv((2.5, -50, 3.3), (2.0, -44, 3.4), suave(u)) + tremor(t, 0.03 + 0.06 * u, 22)
        return pos, (0, 8.9, palco.TELA_Z - 0.5), 42
    caminho(cam, f0, f1, fn)


# ================================================================ 06 o trem atravessa os telões
def _06(cam, f0, f1):
    sc = cena()
    esconder_banda(True)
    esconder("bast_fundo", "base_fogos0.0")
    for n in [o.name for o in bpy.data.objects if o.name.startswith("morteiro0.0")]:
        esconder(n)
    noite_show(arq=0.15, celulares=1.0)
    nivel_sinos_luz(1.2)
    D = palco.DECK
    loco = maquinas.locomotiva("loco_palco", 2.0)
    for o in [o for o in bpy.data.objects if o.name.startswith("tender_carvao")]:
        o.modifiers["sub"].render_levels = 2
    # rampa de madeira (desenho 3)
    rampa = base.prisma("rampa", [(-3.4, D), (3.4, D), (3.4, D + 1.9), (-3.4, D + 1.9)], -2.5, 8.2, palco.REF["M"]["madeira"], colecao("palco"))
    me = rampa.data
    for v in me.vertices:
        if v.co.z > D + 1 and v.co.y < 2:
            v.co.z = D + 0.05
    rampa.rotation_euler.z = math.radians(-14)
    rampa.location = (-0.8, 0.0, 0)
    t0 = tempo(f0)
    ti = t0 + 0.75  # impacto
    EST["ti"] = ti

    def pose_trem(t):
        a = (t - t0 - 0.39) / 1.05
        e = 1 - (1 - min(max(a, 0), 1)) ** 2.4
        y = lerp(44.0, 12.0, e)
        sobe = suave((17.0 - y) / 5.0)
        return Vector((lerp(0.0, -0.9, sobe), y, D + 0.05 + 1.6 * sobe)), (math.radians(-9.0) * sobe, 0, math.radians(-14) * sobe)
    for f in range(f0, f1 + 1):
        t = tempo(f)
        p, r = pose_trem(t)
        loco.location = p
        loco.rotation_euler = r
        loco.keyframe_insert("location", frame=f)
        loco.keyframe_insert("rotation_euler", frame=f)
        maquinas.pose_rodas((44.0 - p.y) / 2.0)
        for rr, s in maquinas.REF["rodas"] + maquinas.REF["rodas_peq"]:
            rr.keyframe_insert("rotation_euler", frame=f)
        for s, ac, bp in maquinas.REF["bielas"]:
            ac.keyframe_insert("location", frame=f)
            bp.keyframe_insert("location", frame=f)
            bp.keyframe_insert("rotation_euler", frame=f)
    # placas do telão voando
    random.seed(9)
    placas = []
    for o in palco.REF["placas"]:
        c = o.location.copy()
        dx = c.x / 2.6
        dz = (c.z - palco.TELA_Z) / 5.3
        v = Vector((dx * random.uniform(4, 9), -random.uniform(7, 15), dz * 4 + random.uniform(1, 6)))
        w = Vector((random.uniform(-9, 9), random.uniform(-9, 9), random.uniform(-9, 9)))
        placas.append((o, c, o.rotation_euler.copy(), v, w, ti + random.uniform(0.0, 0.08) + max(0, abs(dx)) * 0.04))
    # fumaça/poeira do rompimento, fumaça da chaminé, faíscas
    mat_p = efeitos.material_fumaca("poeira", densidade=0.7, cor=(0.35, 0.33, 0.32))
    po = efeitos.Fumaca("poeira", 14, mat_p)
    for k in range(14):
        ang = random.uniform(-1, 1)
        po.add(ti + k * 0.03, (random.uniform(-2.5, 2.5), 7.5, D + random.uniform(2, 9)),
               (ang * 6, -random.uniform(4, 9), random.uniform(-0.5, 2.0)), 3.2, 1.2, 4.5, dens=0.9, subida=0.4)
    mat_c = efeitos.material_fumaca("fumaca_loco", densidade=0.8, cor=(0.45, 0.45, 0.47))
    ch = efeitos.Fumaca("chamine", 12, mat_c)
    tt = ti - 0.2
    while tt < tempo(f1):
        ch.add(tt, (0, 0, 0), (0, 0, 2.5), 2.2, 0.7, 3.5, dens=1.0, subida=1.6)
        tt += 0.22
    fs = efeitos.Particulas("faiscas_telao", forca=55.0, luzes=1, energia_luz=0)
    for k in range(260):
        d = Vector((random.uniform(-1, 1), -random.uniform(0.3, 1.2), random.uniform(-0.2, 1.2))).normalized()
        fs.add(ti + random.uniform(0, 0.25), (random.uniform(-2.4, 2.4), 8.6, D + random.uniform(1.5, 10)), d * random.uniform(6, 16),
               random.uniform(0.4, 1.3), (1.0, 0.62, 0.25), raio=0.03, arrasto=0.5, gravidade=1.0, rastro=0.08)
    fs.explosoes.append((ti, Vector((0, 6.0, D + 6)), (1.0, 0.7, 0.4), 6.0e6, 0.6))
    ch_loc = maquinas.REF["chamine_local"]
    luz_trem = [luz("luz_trem_e", "SPOT", (-22, -30, 22), 0, (1.0, 0.9, 0.8), alvo=(-1, 2, 7), angulo=math.radians(18), mistura=0.5, raio=0.5),
                luz("luz_trem_d", "SPOT", (24, -26, 18), 0, (0.8, 0.85, 1.0), alvo=(-1, 2, 6), angulo=math.radians(18), mistura=0.5, raio=0.5),
                luz("luz_trem_baixo", "SPOT", (0, -16, 3.0), 0, (1.0, 0.55, 0.25), alvo=(-1, 2, 5), angulo=math.radians(30), mistura=0.6, raio=0.5)]
    placa_escura = base.material("placa_quebrada", (0.01, 0.01, 0.012), 0.35)

    def quadro(f, t):
        a_imp = t - ti
        for l, e in zip(luz_trem, (4.5e5, 3.0e5, 6e4)):
            l.data.energy = 0.0 if a_imp < 0.05 else e
            l.hide_render = a_imp < 0.05
        # placas
        for o, c, r0, v, w, tq in placas:
            a = t - tq
            if a <= 0:
                o.location, o.rotation_euler = c, r0
                o.material_slots[0].material = palco.REF["M"]["tela"]
                continue
            o.material_slots[0].material = placa_escura
            p = c + v * a + Vector((0, 0, -4.9 * a * a))
            if p.z < D + 0.15:
                p.z = D + 0.15
            o.location = p
            o.rotation_euler = (r0.x + w.x * a, r0.y + w.y * a, r0.z + w.z * a)
        # chaminé acompanha o trem
        mw = loco.matrix_world
        cw = mw @ ch_loc
        for e in ch.eventos:
            if "fixo" not in e and t >= e["t0"]:
                e["p"] = cw.copy()
                e["fixo"] = True
        a = t - ti
        nivel = 0.0 if a < 0 else max(0.55, 1.0 - 0.45 * a / 3.0)
        sc["fogo_e"] = sc["fogo_d"] = nivel
        sc["tela_base"] = 1.0 if a < 0 else 0.0
        telas(base=1.0 if a < 0 else 0.0, vermelho=0.0 if a < 0 else 0.6)
        ligar_rig(0.0 if a < 0.15 else 1.0, (1.0, 0.85, 0.7))
        mirar_rig(t, "leque")
        palco.nivel_arquitetura(0.15 + (0.9 if a > 0 else 0))
        publico.ajustar(pulo=0.2 if a < 0 else 1.0)
    EST["quadro"] = quadro

    def fn(u, t):
        pos = lerpv((-17, -50, 4.8), (-15, -46, 5.0), suave(u)) + impacto(t, ti, 0.35, 1.2) + tremor(t, 0.03, 16)
        return pos, (-0.8, 4, 11.5), 26
    caminho(cam, f0, f1, fn)
    sc.render.use_motion_blur = True


# ================================================================ 07 a banda (5 cortes)
def _07(cam, f0, f1):
    sc = cena()
    nome = EST["nome"]
    noite_show(arq=0.25, celulares=0.5)
    nivel_sinos_luz(1.0)
    banda.animar(f0 - 2, f1 + 2, bpm=132)
    t0 = tempo(f0)
    D = palco.DECK
    zp = D + 0.4
    cortes = {
        "07a": dict(pos=((2.4, -0.5, D + 2.0), (2.0, -0.1, D + 2.1)), alvo=(0, 4.9, D + 2.35), lente=32, modo="cruzado"),
        "07b": dict(pos=((-6.4, -9.8, 3.0), (-6.9, -9.3, 3.05)), alvo=(-8.6, -4.6, zp + 1.4), lente=42, modo="alvo", alvo_rig=(-4.0, -22, 14)),
        # 07c: feixes para o céu, senão um deles passa colado na câmera e vira um "tubo" sólido
        "07c": dict(pos=((-14.6, -7.7, 3.9), (-15.3, -7.1, 4.0)), alvo=(-19.0, 0.6, D + 1.9), lente=48, modo="ceu"),
        "07d": dict(pos=((0.9, -17.5, 2.9), (0.7, -16.3, 2.95)), alvo=(0, -6.4, zp + 1.6), lente=45, modo="leque"),
        "07e": dict(pos=((0, -45, 7.0), (0, -38, 6.6)), alvo=(0, 1, 9), lente=28, modo="leque"),
    }
    c = cortes[nome[:3]]
    cores = {"07a": (1.0, 0.75, 0.45), "07b": (1.0, 0.25, 0.1), "07c": (0.9, 0.7, 1.0), "07d": (1.0, 0.85, 0.7), "07e": (1.0, 0.6, 0.25)}
    # luz de chave própria nos cortes em que o músico ficava escuro demais (baterista e violinos)
    chaves = {
        "07a": dict(local=(3.0, 0.4, D + 5.5), alvo=(0, 4.95, D + 2.0), energia=2500, cor=(1.0, 0.82, 0.62), angulo=32),
        "07c": dict(local=(-13.2, -5.2, D + 6.5), alvo=(-19.0, 0.6, D + 1.7), energia=3000, cor=(0.95, 0.88, 1.0), angulo=38),
    }
    if nome[:3] in chaves:
        k = chaves[nome[:3]]
        lk = luz(f"chave_{nome[:3]}", "SPOT", k["local"], k["energia"], k["cor"], alvo=k["alvo"],
                 angulo=math.radians(k["angulo"]), mistura=0.6, raio=0.5, col=colecao("rig"))
        lk.visible_camera = False

    def quadro(f, t):
        a = t - t0
        ligar_rig(1.0, cores[nome[:3]])
        if nome[:3] == "07c":
            luz_banda(frente=1.0, seguidor=0.0, contra=2.5)
        mirar_rig(t, c["modo"], c.get("alvo_rig"))
        telas(vermelho=0.45, base=0.0)
        pulso = ((t - 40.75) * 132 / 60) % 4  # labareda no 1º tempo de cada compasso da música (impacto do trem = 40,75 s)
        fogo = 0.9 * math.exp(-pulso * 2.5) if nome[:3] in ("07b", "07e") else 0.0
        sc["fogo_e"] = sc["fogo_d"] = fogo
        palco.nivel_arquitetura(0.15)
        publico.ajustar(pulo=1.0)
    EST["quadro"] = quadro

    def fn(u, t):
        pos = lerpv(c["pos"][0], c["pos"][1], suave(u)) + tremor(t, 0.025, 7)
        return pos, c["alvo"], c["lente"]
    caminho(cam, f0, f1, fn)


# ================================================================ 08 Unexpectanse Part Final (azul, lasers)
def _08(cam, f0, f1):
    sc = cena()
    noite_show(arq=0.15, celulares=1.0)
    nivel_sinos_luz(0.6)
    banda.animar(f0 - 2, f1 + 2, bpm=140)
    montar_lasers(12)
    D = palco.DECK

    def quadro(f, t):
        ligar_rig(1.0, (0.12, 0.42, 1.0))
        mirar_rig(t, "cruzado")
        telas(azul=1.0, base=0.0)
        sc["tela_brilho"] = 3.0
        sc["laser"] = 1.0
        mirar_lasers(t)
        publico.ajustar(pulo=1.0)
    EST["quadro"] = quadro

    def fn(u, t):
        pos = lerpv((0, -13, D + 2.4), (0, -42, D + 2.9), suave(u)) + tremor(t, 0.02, 5)
        return pos, (0, 2, 11.5), 24
    caminho(cam, f0, f1, fn)


# ================================================================ 09 Wars (vermelho, fogo, vista de cima)
def _09(cam, f0, f1):
    sc = cena()
    noite_show(arq=0.3, celulares=1.0)
    nivel_sinos_luz(0.8)
    banda.animar(f0 - 2, f1 + 2, bpm=120, intensidade=1.3)

    def quadro(f, t):
        ligar_rig(1.0, (1.0, 0.06, 0.02))
        mirar_rig(t, "ceu")
        telas(vermelho=1.0, base=0.0)
        sc["tela_brilho"] = 3.0
        b = (t * 2.0) % 2.0
        fogo = 1.0 * math.exp(-b * 2.2)
        sc["fogo_e"] = fogo if int(t * 2.0) % 2 == 0 else fogo * 0.4
        sc["fogo_d"] = fogo if int(t * 2.0) % 2 == 1 else fogo * 0.4
        publico.ajustar(pulo=1.0)
    EST["quadro"] = quadro

    def fn(u, t):
        e = suave(u)
        pos = lerpv((0, -98, 22), (0, -27, 150), e)
        alvo = lerpv((0, 0, 12), (0, -21, 0), suave(min(1, u * 1.15)))
        cima = lerpv((0, 0, 1), (0, 1, 0), suave((u - 0.35) / 0.6))
        return pos, alvo, lerp(26, 22, e), cima
    caminho(cam, f0, f1, fn)


# ================================================================ 10 It's My Mind (sinos, canhões, fogos)
def _10(cam, f0, f1):
    sc = cena()
    nome = EST["nome"]
    noite_show(arq=0.9, celulares=1.0)
    nivel_sinos_luz(1.4)
    if nome.startswith("10c"):
        sc["janelas"] = 0.45
    D = palco.DECK
    zp = D + 0.4
    banda.animar(f0 - 2, f1 + 2, bpm=100)
    t10 = tempo(1729)  # início da música nos sinos
    fogos = efeitos.Particulas("fogos", forca=70.0, luzes=6)
    random.seed(21)
    bases = palco.REF["fogos_bases"]
    ouro, branco, verm, azul = (1.0, 0.62, 0.18), (1.0, 0.95, 0.85), (1.0, 0.12, 0.05), (0.35, 0.45, 1.0)
    tf = tempo(1801) + 2.6
    while tf < tempo(2160):
        b = random.choice(bases)
        if tf < tempo(1921):
            alt, n = random.uniform(30, 48), 120
        else:
            alt, n = random.uniform(65, 130), 200
        cor = random.choice((ouro, ouro, branco, verm, ouro, azul))
        tipo = random.choice(("peonia", "salgueiro", "peonia", "anel"))
        efeitos.fogo_de_artificio(fogos, tf, b + Vector((random.uniform(-2, 2), 0, 0)), alt, cor, n=n, tipo=tipo,
                                  luz_energia=3.5e5 if alt > 60 else 6e4)
        tf += random.uniform(0.18, 0.45) if tf > tempo(1921) else random.uniform(0.35, 0.7)
    # canhões
    maquinas.construir_canhoes()
    can = maquinas.REF["canhoes"]
    tiros = []
    mat_s = efeitos.material_fumaca("fumaca_canhao", densidade=1.1, cor=(0.78, 0.77, 0.75))
    fum = efeitos.Fumaca("fumaca_canhao", 30, mat_s)
    clarao_mat = base.material_emissivo("clarao", (1.0, 0.55, 0.2), 35.0)
    faisc = efeitos.Particulas("faiscas_canhao", forca=50.0, luzes=2)
    t_entra = tempo(1801)
    for i, (raiz, berco, cano, boca) in enumerate(can):
        x = -6.25 + 2.5 * i
        tt = t_entra + 2.0 + 0.5 * i
        cl = base.esfera(f"clarao{i}", (0, 0, 0), 1.0, clarao_mat, colecao("efeitos"))
        base.so_visivel_para_camera(cl)
        cl.hide_render = True
        tiros.append((i, x, tt, cl))
    for f in range(1801 - 2, 2160 + 1):
        t = tempo(f)
        for i, (raiz, berco, cano, boca) in enumerate(can):
            x = -6.25 + 2.5 * i
            e = suave((t - t_entra - 0.1 * i) / 1.5)
            raiz.location = (x, lerp(6.5, 1.2, e), zp)
            raiz.keyframe_insert("location", frame=f)
            tt = tiros[i][2]
            a = t - tt
            rec = 0.0 if a < 0 else 0.5 * math.exp(-a * 5.0)
            cano.location = (0, rec, 0)
            cano.keyframe_insert("location", frame=f)
    EST["tiros"] = tiros
    for i, x, tt, cl in tiros:
        bw = Vector((x, 1.2 - 3.3 * math.cos(math.radians(24)), zp + 1.05 + 3.3 * math.sin(math.radians(24))))
        dirc = Vector((0, -math.cos(math.radians(24)), math.sin(math.radians(24))))
        for k in range(3):
            fum.add(tt + k * 0.05, bw + dirc * (0.6 + k * 1.2), dirc * (10 - k * 3) + Vector((random.uniform(-1, 1), 0, 1)), 5.0,
                    0.6, 3.6 + k * 0.9, dens=1.0, subida=0.7)
        for k in range(70):
            d = (dirc + Vector((random.gauss(0, 0.25), random.gauss(0, 0.25), random.gauss(0, 0.25)))).normalized()
            faisc.add(tt + random.uniform(0, 0.05), bw, d * random.uniform(12, 30), random.uniform(0.3, 0.9), (1.0, 0.6, 0.2),
                      raio=0.03, arrasto=0.8, gravidade=0.8, rastro=0.07)
        faisc.explosoes.append((tt, bw + dirc * 0.8, (1.0, 0.62, 0.3), 1.5e4, 0.09))
    t_tiros = [tt for i, x, tt, cl in tiros]

    def quadro(f, t):
        sinos_t = t10 + 0.2
        balancar_sinos(t, sinos_t)
        for i, x, tt, cl in tiros:
            a = t - tt
            if 0 <= a < 0.1:
                bw = Vector((x, 1.2 - 3.4 * math.cos(math.radians(24)), zp + 1.05 + 3.4 * math.sin(math.radians(24))))
                s = 0.4 * (1 - a / 0.1) + 0.15
                cl.location = bw
                cl.scale = (s, s * 2.2, s)
                cl.hide_render = False
            else:
                cl.hide_render = True
        ligar_rig(1.0, (1.0, 0.62, 0.2))
        mirar_rig(t, "ceu" if t > tempo(1921) else "leque")
        telas(ouro=1.0, base=0.0)
        sc["tela_brilho"] = 2.5
        fogo = 0.0
        if t > tempo(1801) + 2.0:
            fogo = 0.7 + 0.3 * math.sin(t * 3)
        sc["fogo_e"] = sc["fogo_d"] = fogo
        publico.ajustar(pulo=1.0 if t > tempo(1801) + 2 else 0.4)
    EST["quadro"] = quadro

    if nome.startswith("10a"):
        def fn(u, t):
            pos = lerpv((-4.5, -25, 19.0), (-3.0, -21.5, 20.8), suave(u)) + tremor(t, 0.015, 5)
            return pos, (0, -6.8, 23.6), 50
    elif nome.startswith("10b"):
        def fn(u, t):
            sh = sum((impacto(t, tt, 0.12, 0.5) for tt in t_tiros), Vector((0, 0, 0)))
            pos = lerpv((10.5, -15.5, 3.4), (9.0, -13.8, 3.3), suave(u)) + sh + tremor(t, 0.015, 6)
            return pos, (-0.5, 1.0, 6.5), 26
    else:
        def fn(u, t):
            pos = lerpv((0, -215, 122), (0, -200, 114), suave(u)) + tremor(t, 0.02, 3)
            return pos, (0, -10, 58), 24
    caminho(cam, f0, f1, fn)


# ================================================================ 11 encerramento
def _11(cam, f0, f1):
    sc = cena()
    nome = EST["nome"]
    if nome.startswith("11b"):
        from . import logo
        logo.cena_logo(cam, f0, f1)
        return
    noite_show(arq=0.8, celulares=1.0)
    nivel_sinos_luz(1.3)
    banda.animar(f0 - 2, f1 + 2, bpm=60, intensidade=0.4)
    mat_s = efeitos.material_fumaca("fumaca_baixa", densidade=0.35, cor=(0.7, 0.7, 0.72))
    fum = efeitos.Fumaca("fumaca_baixa", 16, mat_s)
    random.seed(4)
    for k in range(16):
        fum.add(tempo(f0) - 3 + random.uniform(0, 0.5), (random.uniform(-14, 14), random.uniform(-8, 2), palco.DECK + 0.6),
                (random.uniform(-1, 1), -random.uniform(0.5, 1.5), 0.0), 12.0, 2.5, 4.0, dens=0.8, subida=0.05)

    def quadro(f, t):
        balancar_sinos(t, tempo(f0) - 6.0, amp=math.radians(14))
        ligar_rig(0.6, (1.0, 0.75, 0.4))
        mirar_rig(t, "ceu")
        telas(ouro=0.5, base=0.0)
        sc["fogo_e"] = sc["fogo_d"] = 0.35
        publico.ajustar(pulo=0.2)
    EST["quadro"] = quadro

    def fn(u, t):
        pos = lerpv((0, -27, 5.5), (0, -40, 8.0), suave(u))
        return pos, (0, 0, 14), 30
    caminho(cam, f0, f1, fn)
