"""Camera da vinheta: movimento medido nos 361 quadros do original.

dados/camera.json guarda a curva (B-spline cubica) de cada canal: posicao, giro, inclinacao e distancia focal.
Aqui ela vira poucos keyframes com alcas Bezier que reproduzem a curva exatamente (da para editar no Graph Editor).
Quadro do Blender = quadro do video + 1 (o video comeca no 0, o Blender no 1)."""
import bpy, json, math, os
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILME = 24.                               # altura do sensor em mm (campo vertical = 720 linhas do original)


class Curvas:
    """B-spline cubica com nos simples; avalia valor e derivada (sem scipy, para rodar dentro do Blender)"""
    def __init__(s, nos, co):
        s.nos = np.array(nos, float); s.co = np.array(co, float); s.t = np.r_[[s.nos[0]] * 3, s.nos, [s.nos[-1]] * 3]

    def _deboor(s, x, t, c, k):
        x = min(max(x, t[k]), t[-k - 1] - 1e-9); i = int(np.searchsorted(t, x, 'right') - 1); d = [c[j + i - k].copy() for j in range(k + 1)]
        for r in range(1, k + 1):
            for j in range(k, r - 1, -1): a = (x - t[j + i - k]) / (t[j + 1 + i - r] - t[j + i - k]); d[j] = (1 - a) * d[j - 1] + a * d[j]
        return d[k]

    def valor(s, x): return s._deboor(x, s.t, s.co, 3)

    def deriv(s, x): c = 3 * np.diff(s.co, axis=0) / (s.t[4:-1] - s.t[1:-4])[:, None]; return s._deboor(x, s.t[1:-1], c, 2)


def carregar(arq=None): J = json.load(open(arq or os.path.join(RAIZ, 'dados', 'camera.json'), encoding='utf-8')); return Curvas(J['nos'], J['coeficientes']), J


def fcurvas(ob):
    a = ob.animation_data.action
    if hasattr(a, 'layers') and len(a.layers):
        sl = ob.animation_data.action_slot
        for l in a.layers:
            for st in l.strips:
                cb = st.channelbag(sl)
                if cb: return cb.fcurves
    return a.fcurves


def _bezier(ob, caminho, indice, X, V, D):
    """keyframes em X com valor V e derivada D: alcas a 1/3 do intervalo = cubica exata"""
    ob.keyframe_insert(caminho, index=indice, frame=X[0]); fc = [f for f in fcurvas(ob) if f.data_path == caminho and f.array_index == max(indice, 0)][0]; fc.keyframe_points.clear(); fc.keyframe_points.add(len(X))
    for i, k in enumerate(fc.keyframe_points):
        a = (X[i] - X[i - 1]) / 3 if i else (X[1] - X[0]) / 3; b = (X[i + 1] - X[i]) / 3 if i < len(X) - 1 else a; k.co = (X[i], V[i]); k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'FREE'; k.handle_left = (X[i] - a, V[i] - a * D[i]); k.handle_right = (X[i] + b, V[i] + b * D[i])
    fc.extrapolation = 'CONSTANT'; fc.update()


def criar(arq=None):
    cv, J = carregar(arq); cam = bpy.data.cameras.new('CAMERA'); ob = bpy.data.objects.new('CAMERA', cam); bpy.context.scene.collection.objects.link(ob); bpy.context.scene.camera = ob
    cam.sensor_fit = 'VERTICAL'; cam.sensor_height = FILME; cam.clip_start = .005; cam.clip_end = 200; ob.rotation_mode = 'XYZ'
    X = [n + 1 for n in cv.nos]; V = np.array([cv.valor(n) for n in cv.nos]); D = np.array([cv.deriv(n) for n in cv.nos]); rad = math.pi / 180
    # logo (x, y, z) -> mundo (x, -z, y)
    for c, s, i in ((0, 1, 0), (2, -1, 1), (1, 1, 2)): _bezier(ob, 'location', i, X, V[:, c] * s, D[:, c] * s)
    _bezier(ob, 'rotation_euler', 0, X, math.pi / 2 + V[:, 4] * rad, D[:, 4] * rad); _bezier(ob, 'rotation_euler', 1, X, V[:, 3] * 0, V[:, 3] * 0); _bezier(ob, 'rotation_euler', 2, X, -V[:, 3] * rad, -D[:, 3] * rad)
    F = np.exp(V[:, 5]) / 720. * FILME; _bezier(cam, 'lens', -1, X, F, F * D[:, 5]); return ob


def pose(cv, i):
    """(R 3x3 mundo->camera em eixos do video, C, f em px/720 linhas) no quadro i do video, eixos do logo"""
    v = cv.valor(i); y, p = np.radians(v[3]), np.radians(v[4]); d = np.array([np.sin(y) * np.cos(p), np.sin(p), -np.cos(y) * np.cos(p)]); h = np.array([-d[2], 0, d[0]]); h /= np.linalg.norm(h); u = np.cross(h, d); return np.array([h, -u, d]), v[:3], float(np.exp(v[5]))


def projeta(cv, ponto, i):
    """ponto do logo (x, y, z) -> posicao na tela 16:9 no quadro i do video: x, y de 0 a 1, com y para baixo"""
    R, C, f = pose(cv, i); X = (np.array(ponto, float) - C) @ R.T; return float((X[0] / X[2] * f + 640.) / 1280.), float((X[1] / X[2] * f + 360.) / 720.)
