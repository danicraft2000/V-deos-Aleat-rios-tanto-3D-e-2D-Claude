"""Planos do vídeo: trajetória da câmera (posição, alvo, lente e foco) quadro a quadro, como funções de t em [0, 1].
Cada plano tem a duração do roteiro mais as sobras usadas nas fusões."""
import math

import bpy
from mathutils import Vector, Quaternion


def suave(t):
    """Aceleração e frenagem suaves (smootherstep)."""
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def saida_suave(t):
    """Começa já em movimento e freia no fim."""
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 2.2


def entrada_saida(t, k=0.35):
    """Velocidade constante no meio e rampas de aceleração/frenagem nas pontas (k = fração de rampa)."""
    t = min(1.0, max(0.0, t))
    if t < k:
        return t * t / (2 * k * (1 - k))
    if t > 1 - k:
        return 1 - (1 - t) ** 2 / (2 * k * (1 - k))
    return (t - k / 2) / (1 - k)


def lerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def tremor(f, amp=0.012, seed=0.0):
    """Pequena oscilação de gimbal/drone (determinística)."""
    s = seed
    return Vector((amp * (math.sin(f * 0.071 + s) + 0.5 * math.sin(f * 0.193 + 2.1 * s)),
                   amp * (math.sin(f * 0.057 + 1.7 + s) + 0.5 * math.sin(f * 0.211 + s)),
                   amp * 0.6 * (math.sin(f * 0.083 + 0.4 + s) + 0.5 * math.sin(f * 0.167 + 3 * s))))


# ------------------------------------------------------------------ planos externos
def p1(t, f):
    """Céu de meio-dia; a câmera inclina para baixo até o topo da torre."""
    e = suave(min(1.0, t * 1.04))
    pos = lerp((-12.0, -18.0, 1.6), (-11.2, -17.2, 2.1), e)
    alvo = lerp((-1.0, 9.0, 900.0), (2.0, 5.4, 52.0), e)
    return pos + tremor(f, 0.006), alvo + tremor(f, 0.05, 1.3), 24.0, None


def p2(t, f):
    """Drone em arco ao redor da torre, descendo até ficar de frente para a fachada."""
    e = saida_suave(t)
    th = math.radians(-147.0 + (-95.0 + 147.0) * e)
    r = 78.0 + (36.0 - 78.0) * e
    z = 60.0 + (11.5 - 60.0) * e
    pos = Vector((2.0 + r * math.cos(th), 5.4 + r * math.sin(th), z))
    alvo = lerp((2.0, 5.4, 30.0), (1.5, 2.5, 5.2), suave(t))
    lente = 22.0 + 4.0 * e
    return pos + tremor(f, 0.03, 2.0), alvo, lente, None


def p3(t, f):
    """Travelling lateral pela placa VANGUARDA, de baixo para cima."""
    e = entrada_saida(t, 0.3)
    pos = lerp((-6.5, -11.5, 1.25), (8.5, -11.5, 1.55), e)
    alvo = lerp((-1.6, 1.0, 4.5), (5.2, 1.0, 4.65), e)
    return pos + tremor(f, 0.008, 3.0), alvo, 40.0, (alvo - pos).length


def p4(t, f):
    """Travelling paralelo ao muro, passando pelas três aletas arco-íris."""
    e = entrada_saida(t, 0.25)
    x = -35.0 + (10.0 + 35.0) * e
    pos = Vector((x, -12.4, 2.1))
    ang = math.radians(36.0)
    alvo = pos + Vector((math.sin(ang), math.cos(ang), 0.02)) * 14.0
    return pos + tremor(f, 0.01, 4.0), alvo, 24.0, None


def p9(t, f):
    """Encerramento: a câmera recua e sobe revelando a fachada e a torre."""
    e = suave(t)
    pos = lerp((2.0, -11.0, 1.9), (2.0, -16.4, 11.5), e)
    alvo = lerp((2.0, 3.0, 5.0), (2.0, 4.0, 13.5), e)
    return pos + tremor(f, 0.015, 5.0), alvo, 20.0, None


PLANOS = {
    1: dict(nome="ceu_torre", dur=156, func=p1, partes=("exterior",), fstop=None),
    2: dict(nome="aerea", dur=192, func=p2, partes=("exterior",), fstop=None),
    3: dict(nome="placa", dur=168, func=p3, partes=("exterior",), fstop=4.0),
    4: dict(nome="muro_faixas", dur=216, func=p4, partes=("exterior",), fstop=None),
    9: dict(nome="encerramento", dur=120, func=p9, partes=("exterior",), fstop=None),
}


def registrar(n, func, dur, partes, fstop=None, nome=None):
    PLANOS[n] = dict(nome=nome or f"plano{n}", dur=dur, func=func, partes=partes, fstop=fstop)


def fcurves(idblock):
    """F-curves de um datablock (API antiga ou de ações em camadas)."""
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    res = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                res.extend(cb.fcurves)
    return res


def preparar(sc, n):
    """Cria a câmera do plano com uma chave por quadro (posição, rotação em quatérnio, lente e foco)."""
    pl = PLANOS[n]
    cd = bpy.data.cameras.new(f"Câmera {n}")
    cd.sensor_width = 36.0
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.03
    cd.clip_end = 80000.0
    cam = bpy.data.objects.new(f"Câmera {n}", cd)
    sc.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    sc.camera = cam
    if pl["fstop"]:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = pl["fstop"]
    q_ant = None
    margem = 1 if pl.get("margem") else 0     # chaves extras antes/depois (desfoque de movimento nas pontas)
    for f in range(-margem, pl["dur"] + margem):
        t = f / max(1, pl["dur"] - 1)
        pos, alvo, lente, foco = pl["func"](t, f)
        d = Vector(alvo) - Vector(pos)
        q = d.to_track_quat("-Z", "Y")
        if q_ant is not None and q.dot(q_ant) < 0:
            q = Quaternion((-q.w, -q.x, -q.y, -q.z))
        q_ant = q
        cam.location = pos
        cam.rotation_quaternion = q
        cd.lens = lente
        cam.keyframe_insert("location", frame=f + 1)
        cam.keyframe_insert("rotation_quaternion", frame=f + 1)
        cd.keyframe_insert("lens", frame=f + 1)
        if pl["fstop"]:
            cd.dof.focus_distance = foco if foco else d.length
            cd.dof.keyframe_insert("focus_distance", frame=f + 1)
    for idb in (cam, cd):
        for fc in fcurves(idb):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    sc.frame_start = 1
    sc.frame_end = pl["dur"]
    return cam
