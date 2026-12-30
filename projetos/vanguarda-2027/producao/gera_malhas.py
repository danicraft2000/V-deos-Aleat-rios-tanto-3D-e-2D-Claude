"""Gera as malhas 'gota -> letra' da vinheta MIX (rodar uma vez; o resultado já está em texturas/).

Fluxo de curvatura média conformalizado (Kazhdan, Solomon e Ben-Chen, 2012): a letra, submetida só à
tensão superficial, relaxa até virar uma esfera sem nunca se dobrar. Guardamos alguns instantes do
fluxo; tocados de trás para a frente, são uma gota de ferrofluido virando letra.
Precisa de scipy (não é necessário para renderizar).
"""
import os
import sys

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bpy                                                        # noqa: E402  (precisa vir antes do bmesh)
import bmesh                                                      # noqa: E402

from vg import tipos                                              # noqa: E402

PASSOS = 7


def malha(ch, prof=.36):
    o = tipos.letra(ch, ch, None, prof=prof, borda="macio", b=.022, passo=5, max_seg=.034, grade=.036, seg_prof=10)
    tipos.centraliza(o, "xyz")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # lascas de área zero descartadas na tampa deixam a topologia aberta: fecha antes de triangular
    soltas = [e for e in bm.edges if len(e.link_faces) != 2]
    if soltas:
        bmesh.ops.holes_fill(bm, edges=soltas, sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    aberto = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    V = np.array([v.co[:] for v in bm.verts])
    F = np.array([[v.index for v in f.verts] for f in bm.faces])
    m = np.array([f.material_index for f in bm.faces])
    print(ch, V.shape, F.shape, "arestas abertas:", aberto, "euler:", len(V) - len(bm.edges) + len(F))
    return V, F, m


def cotan(V, F):
    I, J, W = [], [], []
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        u, v = V[F[:, b]] - V[F[:, a]], V[F[:, c]] - V[F[:, a]]
        cr = np.linalg.norm(np.cross(u, v), axis=1)
        w = np.clip((u * v).sum(1) / np.maximum(cr, 1e-12), .02, 40) / 2
        I += [F[:, b], F[:, c]]; J += [F[:, c], F[:, b]]; W += [w, w]
    n = len(V)
    A = sp.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), (n, n)).tocsr()
    return sp.diags(np.asarray(A.sum(1)).ravel()) - A


def area(V, F):
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    return a


def volume(V, F):
    return (V[F[:, 0]] * np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6


def fluxo(V0, F):
    n = len(V0)
    L = cotan(V0, F)
    v0 = volume(V0, F)
    X = V0.copy()
    lista, ti = [V0.copy()], 2.5e-4
    for it in range(220):
        a = area(X, F)
        m = np.zeros(n)
        for k in range(3):
            np.add.at(m, F[:, k], a / 3)
        m = np.maximum(m, m.mean() * 1e-3)
        X = splu((sp.diags(m) + ti * L).tocsc()).solve(m[:, None] * X)
        # volume constante e centro parado
        a = area(X, F)
        c = ((X[F].mean(1)) * a[:, None]).sum(0) / a.sum()
        X -= c
        X *= abs(v0 / volume(X, F)) ** (1 / 3)
        lista.append(X.copy())
        r = np.linalg.norm(X, axis=1)
        esf = r.std() / r.mean()
        ti = min(ti * 1.10, 1.5)
        if esf < .012:
            break
    print("   iterações", it, "esfericidade", round(esf, 4), "raio", round(r.mean(), 3))
    R = r.mean()
    esfera = X / r[:, None] * R
    # instantes igualmente espaçados pela distância percorrida
    d = [0.0]
    for A, B in zip(lista, lista[1:]):
        d.append(d[-1] + np.sqrt(((A - B) ** 2).sum(1).mean()))
    alvo = np.linspace(0, d[-1], PASSOS)
    K = [lista[int(np.argmin(np.abs(np.array(d) - q)))] for q in alvo]
    K[-1] = esfera
    return K[::-1], R                                            # [esfera, ..., letra]


def refina(K, F, mat, lim):
    """Divide arestas longas na esfera para os espinhos terem resolução em toda parte."""
    K = [k.copy() for k in K]
    R = np.linalg.norm(K[0], axis=1).mean()
    for _ in range(7):
        E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        u, inv = np.unique(E, axis=0, return_inverse=True)
        inv = inv.reshape(3, -1).T
        comp = np.linalg.norm(K[0][u[:, 0]] - K[0][u[:, 1]], axis=1)
        div = comp > lim
        if not div.any():
            break
        novo = np.full(len(u), -1)
        novo[div] = len(K[0]) + np.arange(div.sum())
        for i in range(len(K)):
            q = (K[i][u[div, 0]] + K[i][u[div, 1]]) / 2
            if i == 0:
                q *= R / np.linalg.norm(q, axis=1)[:, None]
            K[i] = np.vstack([K[i], q])
        F2, M2 = [], []
        for f, e, mm in zip(F, inv, mat):
            a, b, c = f
            x, y, z = novo[e[0]], novo[e[1]], novo[e[2]]          # ab, bc, ca
            k = int(x >= 0) + int(y >= 0) + int(z >= 0)
            if k == 0:
                t = [(a, b, c)]
            elif k == 3:
                t = [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
            elif k == 1:
                t = [(a, x, c), (x, b, c)] if x >= 0 else [(b, y, a), (y, c, a)] if y >= 0 else [(c, z, b), (z, a, b)]
            else:
                if x < 0:
                    t = [(c, z, y), (z, a, y), (a, b, y)]
                elif y < 0:
                    t = [(a, x, z), (x, b, z), (b, c, z)]
                else:
                    t = [(b, y, x), (y, c, x), (c, a, x)]
            F2 += t
            M2 += [mm] * len(t)
        F, mat = np.array(F2), np.array(M2)
    return K, F, mat


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = {}
    for ch in "MIX":
        V, F, m = malha(ch)
        K, R = fluxo(V, F)
        K, F, m = refina(K, F, m, R * .05)
        S = K[0] / np.linalg.norm(K[0], axis=1)[:, None]
        # triângulos virados na esfera? (deve ser ~0)
        nn = np.cross(S[F[:, 1]] - S[F[:, 0]], S[F[:, 2]] - S[F[:, 0]])
        print("   final:", len(S), "vértices", len(F), "faces; virados:", int(((nn * S[F[:, 0]]).sum(1) < 0).sum()))
        esc = max(np.abs(k).max() for k in K)
        d[ch + "_k"] = np.round(np.array(K) / esc * 32767).astype(np.int16)
        d[ch + "_esc"] = np.float32(esc)
        d[ch + "_f"], d[ch + "_m"], d[ch + "_r"] = F.astype(np.int32), m.astype(np.uint8), np.float32(R)
    p = os.path.join(AQUI, "texturas", "mix_fluido.npz")
    np.savez_compressed(p, **d)
    print("gravado", p, round(os.path.getsize(p) / 1e6, 2), "MB")
