"""Planos internos (5 a 8): trajetórias de gimbal por pontos de passagem, portas animadas e exposição.

Os planos 5 e 6 são um único movimento contínuo (calçada → portão → escada → porta de vidro → recepção),
dividido em dois arquivos de quadros: o corte entre eles não aparece porque a câmera, as portas e a
exposição seguem a mesma linha do tempo global."""
import bisect
import math

import bpy
from mathutils import Vector

import planos

FPS = 24


# ------------------------------------------------------------------ interpolação
def pchip(xs, ys, inclinacao_pontas=0.0):
    """Interpolação cúbica monótona (Fritsch-Carlson): não ultrapassa as chaves; pontas com inclinação fixa."""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0] = m[-1] = inclinacao_pontas

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = min(bisect.bisect_right(xs, x) - 1, n - 2)
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i] +
                (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])
    return f


class Trajeto:
    """Curva Catmull-Rom centrípeta pelos pontos de passagem, com tabela de comprimento de arco."""

    def __init__(self, pts, amostras=6000):
        P = [Vector(p) for p in pts]
        self.P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
        self.n = len(P) - 1
        self.ss, self.qs = [0.0], [self._ponto(0.0)]
        for k in range(1, amostras + 1):
            q = self._ponto(self.n * k / amostras)
            self.ss.append(self.ss[-1] + (q - self.qs[-1]).length)
            self.qs.append(q)
        self.L = self.ss[-1]
        # comprimento de arco de cada ponto de passagem
        self.s_pts = [self.ss[round(i * amostras / self.n)] for i in range(self.n + 1)]

    def _ponto(self, u):
        i = min(int(u), self.n - 1)
        t = u - i
        p0, p1, p2, p3 = self.P[i:i + 4]
        t0 = 0.0
        t1 = t0 + max((p1 - p0).length, 1e-6) ** 0.5
        t2 = t1 + max((p2 - p1).length, 1e-6) ** 0.5
        t3 = t2 + max((p3 - p2).length, 1e-6) ** 0.5
        tt = t1 + (t2 - t1) * t
        a1 = p0 * ((t1 - tt) / (t1 - t0)) + p1 * ((tt - t0) / (t1 - t0))
        a2 = p1 * ((t2 - tt) / (t2 - t1)) + p2 * ((tt - t1) / (t2 - t1))
        a3 = p2 * ((t3 - tt) / (t3 - t2)) + p3 * ((tt - t2) / (t3 - t2))
        b1 = a1 * ((t2 - tt) / (t2 - t0)) + a2 * ((tt - t0) / (t2 - t0))
        b2 = a2 * ((t3 - tt) / (t3 - t1)) + a3 * ((tt - t1) / (t3 - t1))
        return b1 * ((t2 - tt) / (t2 - t1)) + b2 * ((tt - t1) / (t2 - t1))

    def em(self, s):
        s = min(max(s, 0.0), self.L)
        k = bisect.bisect_left(self.ss, s)
        if k == 0:
            return self.qs[0].copy()
        a, b = self.ss[k - 1], self.ss[k]
        return self.qs[k - 1].lerp(self.qs[k], (s - a) / max(b - a, 1e-12))


def cronometro(L, vchaves, acel, n_quadros, acel_fim=None):
    """s(f) para um perfil de velocidade v(s) com rampas de aceleração constante nas pontas,
    reescalado no tempo para durar exatamente n_quadros. Devolve (função, velocidade de cruzeiro média)."""
    vf = pchip([c[0] for c in vchaves], [c[1] for c in vchaves])
    acel_fim = acel_fim or acel
    N = 6000
    ds = L / N
    ts = [0.0]
    for i in range(N):
        s = (i + 0.5) * ds
        v = min(vf(s), math.sqrt(2 * acel * s), math.sqrt(2 * acel_fim * (L - s)))
        ts.append(ts[-1] + ds / v)
    T = ts[-1]
    duracao = (n_quadros - 1) / FPS
    k = T / duracao                     # >1: o perfil foi acelerado para caber

    def s_de_f(f):
        tt = min(max(f / FPS * k, 0.0), T)
        i = bisect.bisect_left(ts, tt)
        if i == 0:
            return 0.0
        a, b = ts[i - 1], ts[i]
        return ((i - 1) + (tt - a) / max(b - a, 1e-12)) * ds
    return s_de_f, k


def direcao(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return Vector((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)))


def balanco(f, amp_pos=0.006, amp_ang=0.18, seed=0.0):
    """Oscilação leve de gimbal: deslocamento (m) e ângulos (graus) suaves e determinísticos."""
    d = planos.tremor(f, amp_pos, seed)
    a = planos.tremor(f * 0.8, amp_ang, seed + 7.0)
    return d, a.x, a.y


def suave_entre(x, a, b):
    if b <= a:
        return 1.0 if x >= b else 0.0
    return planos.suave((x - a) / (b - a))


# ------------------------------------------------------------------ planos 5 + 6: da calçada até o balcão
Z_OLHO_RUA = 1.50
Z_OLHO_IN = -3.6 + 1.55
PTS_56 = [(-12.50, -3.2, 1.50),        # 0 calçada, de frente para o portão B
          (-12.62, -1.2, 1.52),        # 1
          (-12.65, 0.35, 1.55),        # 2 linha do portão
          (-12.65, 1.15, 1.48),        # 3 topo da escada
          (-12.65, 3.6, -0.25),        # 4 meio da escada
          (-12.65, 6.0, -1.85),        # 5 pé da escada
          (-12.65, 7.2, Z_OLHO_IN),    # 6 pátio
          (-12.65, 8.4, Z_OLHO_IN),    # 7 diante da porta
          (-12.62, 9.5, Z_OLHO_IN),    # 8 atravessando a porta
          (-12.30, 10.5, Z_OLHO_IN),   # 9 recepção
          (-11.90, 11.30, Z_OLHO_IN),  # 10
          (-11.55, 11.85, Z_OLHO_IN)]  # 11 de frente para o balcão (3/4)
YAW_56 = [92, 90, 90, 90, 90, 90, 90, 90, 94, 118, 150, 171]
PITCH_56 = [2, -8, -22, -36, -30, -15, -6, -2, -1, 0.5, 1.5, 2.0]
N5, N6 = 156, 192
TR56 = Trajeto(PTS_56)
_sp = TR56.s_pts
S56, K56 = cronometro(TR56.L, [(0.0, 1.25), (_sp[2], 1.25), (_sp[3], 1.12), (_sp[5], 1.12), (_sp[7], 0.95),
                              (_sp[8], 0.75), (_sp[9], 0.6), (TR56.L, 0.55)], 0.75, N5 + N6, acel_fim=0.30)
YAWF_56 = pchip(_sp, YAW_56)
PITCHF_56 = pchip(_sp, PITCH_56)
# porta de entrada abre enquanto a câmera chega ao pátio; exposição sobe ao entrar (como o automático da câmera)
S_PORTA_0, S_PORTA_1 = _sp[5] - 0.3, _sp[6] + 0.6
S_EXPO_0, S_EXPO_1 = _sp[5], _sp[8] + 0.4
EXPO_IN = 1.0


def _quadro_global_de_s(s_alvo, n=N5 + N6):
    for f in range(n):
        if S56(f) >= s_alvo:
            return f
    return n - 1


def camera_56(fg):
    s = S56(fg)
    pos = TR56.em(s)
    d, ay, ap = balanco(fg, 0.005, 0.15, 11.0)
    alvo = pos + direcao(YAWF_56(s) + ay, PITCHF_56(s) + ap) * 10.0
    return pos + d, alvo, 22.0, None


def p5(t, f):
    return camera_56(f)


def p6(t, f):
    return camera_56(f + N5)


def _chaves_56(sc, ctx, desloc):
    """Portão B aberto, porta de entrada e exposição animadas na linha do tempo global (quadro local = global - desloc)."""
    portao = ctx["portoes"]["B"]
    portao.location.x = -3.4
    porta = ctx["interior"]["porta"]
    vs = sc.view_settings
    for fg in range(desloc - 2, desloc + (N5 if desloc == 0 else N6) + 2):
        fl = fg - desloc + 1
        s = S56(fg)
        porta.rotation_euler = (0.0, 0.0, math.radians(95.0) * suave_entre(s, S_PORTA_0, S_PORTA_1))
        porta.keyframe_insert("rotation_euler", index=2, frame=fl)
        vs.exposure = EXPO_IN * suave_entre(s, S_EXPO_0, S_EXPO_1)
        vs.keyframe_insert("exposure", frame=fl)


def prep5(sc, ctx):
    _chaves_56(sc, ctx, 0)


def prep6(sc, ctx):
    _chaves_56(sc, ctx, N5)


# ------------------------------------------------------------------ plano 7: do balcão para a redação
PTS_7 = [(-12.85, 12.10, Z_OLHO_IN),   # 0 diante do balcão, de frente para a divisória
         (-11.80, 11.75, Z_OLHO_IN),
         (-10.20, 11.05, Z_OLHO_IN),
         (-9.10, 10.82, Z_OLHO_IN),
         (-8.20, 10.80, Z_OLHO_IN),    # 4 plano da porta
         (-7.20, 10.95, Z_OLHO_IN),
         (-6.40, 11.30, Z_OLHO_IN)]    # 6 dentro da redação
YAW_7 = [-16, -14, -8, -3, 5, 30, 52]
PITCH_7 = [0, 0, -0.5, -1, -1.5, -2, -3]
N7 = 180
TR7 = Trajeto(PTS_7)
_s7 = TR7.s_pts
S7, K7 = cronometro(TR7.L, [(0.0, 1.0), (_s7[2], 1.0), (_s7[3], 0.85), (_s7[5], 0.85), (TR7.L, 0.8)],
                    0.45, N7, acel_fim=0.40)
YAWF_7 = pchip(_s7, YAW_7)
PITCHF_7 = pchip(_s7, PITCH_7)
S_PRD_0, S_PRD_1 = _s7[1] - 0.5, _s7[2] + 0.1


def p7(t, f):
    s = S7(f)
    pos = TR7.em(s)
    d, ay, ap = balanco(f, 0.005, 0.15, 21.0)
    alvo = pos + direcao(YAWF_7(s) + ay, PITCHF_7(s) + ap) * 10.0
    return pos + d, alvo, 24.0, None


def prep7(sc, ctx):
    porta = ctx["interior"]["porta_rd"]
    for f in range(-1, N7 + 1):
        porta.rotation_euler = (0.0, 0.0, math.radians(-100.0) * suave_entre(S7(f), S_PRD_0, S_PRD_1))
        porta.keyframe_insert("rotation_euler", index=2, frame=f + 1)
    sc.view_settings.exposure = EXPO_IN


# ------------------------------------------------------------------ plano 8: estúdio do Link Vanguarda (2012)
N8 = 252


def p8(t, f):
    """Entra por trás das câmeras de estúdio e faz um arco lento até o plano frontal da bancada."""
    e = planos.entrada_saida(t, 0.32)
    c = Vector((0.0, 1.6, 0.0))
    ang = math.radians(-122.0 + (-86.0 + 122.0) * e)
    r = 8.4 + (6.55 - 8.4) * e
    z = 2.2 + (1.55 - 2.2) * e
    pos = c + Vector((r * math.cos(ang), r * math.sin(ang), z))
    alvo = planos.lerp((0.5, 2.0, 1.35), (0.0, 1.9, 1.22), planos.suave(t))
    pos = pos + planos.tremor(f, 0.004, 31.0)
    alvo = alvo + planos.tremor(f, 0.012, 37.0)
    return pos, alvo, 30.0, (Vector((0.0, 1.75, 1.15)) - pos).length


RENDER_INT = dict(fastgi=True, ao=2, bounces=4)
planos.PLANOS[5] = dict(nome="entrada_escada", dur=N5, func=p5, partes=("exterior", "interior"), fstop=None,
                        prep=prep5, render=dict(RENDER_INT), margem=True)
planos.PLANOS[6] = dict(nome="recepcao", dur=N6, func=p6, partes=("exterior", "interior"), fstop=None,
                        prep=prep6, render=dict(RENDER_INT, exposicao=EXPO_IN), margem=True)
planos.PLANOS[7] = dict(nome="redacao", dur=N7, func=p7, partes=("exterior", "interior"), fstop=None,
                        prep=prep7, render=dict(RENDER_INT, exposicao=EXPO_IN), margem=True)


planos.PLANOS[8] = dict(nome="estudio_link", dur=N8, func=p8, partes=("estudio",), fstop=2.8,
                        render=dict(RENDER_INT, exposicao=0.0), margem=True)


def resumo():
    """Velocidades e marcos (para conferir a trajetória sem renderizar)."""
    linhas = []
    for nome, S, n, tr in (("5+6", S56, N5 + N6, TR56), ("7", S7, N7, TR7)):
        vmax = max((tr.em(S(f + 1)) - tr.em(S(f))).length * FPS for f in range(n - 1))
        linhas.append(f"plano {nome}: {tr.L:.2f} m em {n / FPS:.1f} s, velocidade máx. {vmax:.2f} m/s")
    for i, s in enumerate(_sp):
        linhas.append(f"  ponto {i}: s={s:.2f} m, quadro global {_quadro_global_de_s(s)}")
    linhas.append(f"  porta: quadros {_quadro_global_de_s(S_PORTA_0)}-{_quadro_global_de_s(S_PORTA_1)}; "
                  f"exposição: {_quadro_global_de_s(S_EXPO_0)}-{_quadro_global_de_s(S_EXPO_1)}")
    return "\n".join(linhas)
