"""Tubos de vidro e neon a partir do contorno das letras (curvas suavizadas como vidro dobrado a fogo)."""
import numpy as np

from . import materiais as M
from . import tipos


def reamostra(P, passo=.02, fechado=True):
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if fechado else P
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n = max(8, int(round(d[-1] / passo)))
    s = np.linspace(0, d[-1], n, endpoint=not fechado)
    return np.stack([np.interp(s, d, Q[:, k]) for k in range(Q.shape[1])], 1), d[-1]


def dobra(P, raio=.05, passo=.02, fechado=True):
    """Arredonda as quinas: o vidro não faz canto vivo."""
    Q, L = reamostra(P, passo, fechado)
    s = max(1.0, raio / passo)
    m = int(3 * s)
    k = np.exp(-.5 * (np.arange(-m, m + 1) / s) ** 2)
    k /= k.sum()
    n = len(Q)
    if fechado:
        idx = (np.arange(n)[:, None] + np.arange(-m, m + 1)[None]) % n
    else:
        idx = np.clip(np.arange(n)[:, None] + np.arange(-m, m + 1)[None], 0, n - 1)
    out = np.einsum("ijk,j->ik", Q[idx], k)
    if not fechado:
        out[0], out[-1] = Q[0], Q[-1]
    return out


def contorno_letra(ch, peso="Bold", recuo=.05, raio=.045, passo=.02):
    """Linhas de centro do tubo (uma por contorno do glifo), em (x, z) com x0=0."""
    cs = tipos.contornos(tipos.ESPECIAIS.get(ch, ch), peso, 6.0)
    x0 = min(c["p"][:, 0].min() for c in cs)
    out = []
    for c in cs:
        P, _, _ = tipos._desloca(c["p"], recuo)
        out.append(dobra(P - (x0, 0), raio, passo))
    return out


def malha_tubo(P, raio=.03, seg=10, fechado=True, tampas=True):
    """Varre um círculo pelo caminho 3D (transporte paralelo). Devolve verts, faces, arco 0..1 por vértice."""
    P = np.asarray(P, float)
    if P.shape[1] == 2:
        P = np.stack([P[:, 0], np.zeros(len(P)), P[:, 1]], 1)
    n = len(P)
    if fechado:
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    a = np.array([0, 1, 0.0]) if abs(T[0][1]) < .9 else np.array([1, 0, 0.0])
    N = np.zeros_like(P)
    N[0] = a - T[0] * a.dot(T[0])
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, n):
        v = N[i - 1] - T[i] * N[i - 1].dot(T[i])
        N[i] = v / max(np.linalg.norm(v), 1e-9)
    B = np.cross(T, N)
    an = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = P[:, None] + raio * (np.cos(an)[None, :, None] * N[:, None] + np.sin(an)[None, :, None] * B[:, None])
    fs = []
    for i in range(n if fechado else n - 1):
        k = (i + 1) % n
        for j in range(seg):
            q = (j + 1) % seg
            fs.append((i * seg + j, i * seg + q, k * seg + q, k * seg + j))
    if not fechado and tampas:
        fs += [tuple(range(seg))[::-1], tuple((n - 1) * seg + j for j in range(seg))]
    L = np.linalg.norm(np.diff(P, axis=0), axis=1)
    arco = np.r_[0, np.cumsum(L)] / max(L.sum(), 1e-9)
    return V.reshape(-1, 3), fs, np.repeat(arco, seg)


def objeto_tubo(c, nome, caminhos, raio, mat, seg=10, fechado=True, col="Neon"):
    vs, fs, ar = [], [], []
    k = 0
    for P in caminhos:
        v, f, a = malha_tubo(P, raio, seg, fechado)
        vs.append(v)
        fs += [tuple(q + k for q in t) for t in f]
        ar.append(a)
        k += len(v)
    o = c.malha(nome, np.vstack(vs).tolist(), fs, mat, col=col)
    at = o.data.attributes.new("arco", "FLOAT", "POINT")
    at.data.foreach_set("value", np.concatenate(ar).astype(np.float32))
    return o


def mat_plasma(nome, cor=(1, .06, .03), forca=30.0):
    """Gás ionizado: propriedades do objeto `liga` (brilho) e `frente` (até onde a descarga já correu)."""
    m, nt, out = M.novo(nome)
    ar = nt.atrib("arco").outputs["Fac"]
    liga = nt.atrib("liga", "OBJECT").outputs["Fac"]
    fr = nt.atrib("frente", "OBJECT").outputs["Fac"]
    d = nt.conta("SUBTRACT", fr, ar)
    corpo = nt.faixa(d, 0, .012, 0, 1, "SMOOTHSTEP")
    cabeca = nt.conta("MULTIPLY", corpo, nt.conta("EXPONENT", nt.conta("MULTIPLY", nt.conta("MAXIMUM", d, 0), -38)))
    s = nt.conta("MULTIPLY", nt.conta("ADD", corpo, nt.conta("MULTIPLY", cabeca, 5.0)), nt.conta("MULTIPLY", liga, forca))
    tc = nt.no("ShaderNodeTexCoord").outputs["Object"]
    r = nt.no("ShaderNodeTexNoise", {"Vector": tc, "Scale": 9.0, "Detail": 2})
    s = nt.conta("MULTIPLY", s, nt.faixa(r.outputs[0], .3, .7, .82, 1.12))
    e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": s})
    # apagado, o tubo é vidro leitoso cinza
    p = nt.no("ShaderNodeBsdfPrincipled", {"Base Color": (.10, .10, .11), "Roughness": .35})
    ad = nt.no("ShaderNodeAddShader")
    nt.t.links.new(e.outputs[0], ad.inputs[0])
    nt.t.links.new(p.outputs[0], ad.inputs[1])
    nt.t.links.new(ad.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"
    m["bsdf"] = e.name
    return m


def mat_bulbo(nome="vidro_tubo", tinta=(1, 1, 1)):
    """Parede de vidro fina: transparente de frente, especular no contorno (sem custo de refração)."""
    m, nt, out = M.novo(nome)
    fr = nt.no("ShaderNodeFresnel", {"IOR": 1.5}).outputs[0]
    g = nt.no("ShaderNodeBsdfGlossy", {"Roughness": .02})
    t = nt.no("ShaderNodeBsdfTransparent", {"Color": tinta})
    mx = nt.no("ShaderNodeMixShader", {0: nt.conta("MULTIPLY", fr, 1.3, clamp=True)})
    nt.t.links.new(t.outputs[0], mx.inputs[1])
    nt.t.links.new(g.outputs[0], mx.inputs[2])
    nt.t.links.new(mx.outputs[0], out.inputs[0])
    return m


def neon(c, nome, caminhos, plasma, bulbo, raio=.030, seg=10, fechado=True, pai=None):
    """Par núcleo + bulbo; devolve o núcleo (anime nucleo['liga'] e nucleo['frente'])."""
    n = objeto_tubo(c, nome, caminhos, raio * .62, plasma, seg, fechado)
    n["liga"], n["frente"] = 1.0, 1.2
    b = objeto_tubo(c, nome + "_bulbo", caminhos, raio, bulbo, seg + 2, fechado)
    b.parent = n
    b.visible_shadow = False
    n.visible_shadow = False
    if pai:
        n.parent = pai
    return n
