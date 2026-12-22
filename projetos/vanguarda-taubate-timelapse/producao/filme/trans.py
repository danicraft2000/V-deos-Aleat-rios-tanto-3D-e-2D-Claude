"""Transições entre épocas: mapa com o instante em que cada ponto da imagem passa da placa A para a placa B.
Construções sobem, casas aparecem no ano certo, letras entram uma a uma, a tinta corre pela parede."""
import os
import numpy as np
from scipy import ndimage as nd
import numba as nb

ID = dict(torre=1, sede=2, letras=3, faixa=4, portao=5, base=6, rua=7, veg=8, postes=9, fios=10, cristo=11, vizinho=12, carros=13, fundo=14, bosque=15, muros=16, obra=17)


def _hash(a, b, s=0):
    q = np.sin(np.asarray(a, float) * 127.1 + np.asarray(b, float) * 311.7 + s * 74.7) * 43758.5453
    return q - np.floor(q)


def ruido(x, y, esc, s=0):
    """ruído de valor suave em coordenadas do mundo."""
    x, y = np.asarray(x, float) / esc, np.asarray(y, float) / esc
    i, j = np.floor(x), np.floor(y)
    a, b = x - i, y - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    return (_hash(i, j, s) * (1 - a) + _hash(i + 1, j, s) * a) * (1 - b) + (_hash(i, j + 1, s) * (1 - a) + _hash(i + 1, j + 1, s) * a) * b


def sorteio(I, masc, s=0):
    """um número por objeto visível (componente conexo de mesmo índice)."""
    out = np.zeros(I.shape, np.float32)
    rng = np.random.default_rng(s)
    for k in np.unique(I[masc]):
        m = masc & (I == k)
        L, n = nd.label(m)
        out[m] = rng.random(n + 1)[L[m]]
    return out


@nb.njit(parallel=True, cache=True)
def _reduz(T, tipo, h, w, t, suj):
    """de 2x para 1x com margem de um pixel. Pixel de borda mistura dois objetos: só troca quando o último deles
    chegou (ou assim que o primeiro saiu), para nunca aparecer o contorno de algo que não está em cena."""
    H, W = T.shape
    for y in nb.prange(h):
        for x in range(w):
            mx, mn, cn, cs = -9.0, 9.0, 0, 0
            for j in range(max(0, 2 * y - 2), min(H, 2 * y + 4)):
                for i in range(max(0, 2 * x - 2), min(W, 2 * x + 4)):
                    k = tipo[j, i]
                    if k == 1:
                        cn += 1
                        mx = max(mx, T[j, i])
                    elif k == 2:
                        cs += 1
                        mn = min(mn, T[j, i])
            if cn and cn >= cs:
                t[y, x], suj[y, x] = mx, 1
            elif cs:
                t[y, x], suj[y, x] = mn, 1


def chegada(PA, PB, entra, sai=None, muda=None, luz=(.5, 1.0), tol=.25, seg=70, suave=.03, parede_junto=False):
    """PA, PB: placas. entra(I, P, r) / sai(I, P, r) / muda(I, P, r) -> instantes 0..1.
    devolve (t, s): instante central e largura da troca por pixel (float32, 1x)."""
    c = lambda P, n: np.load(os.path.join(P.raiz, n + '.npy'), mmap_mode='r')
    IA, IB = np.asarray(c(PA, 'idx')), np.asarray(c(PB, 'idx'))
    QA, QB = np.asarray(c(PA, 'pos')), np.asarray(c(PB, 'pos'))
    cam = np.asarray(PA.cam)
    dA, dB = np.linalg.norm(QA - cam, axis=-1), np.linalg.norm(QB - cam, axis=-1)
    dA[IA == 0] = 1e6
    dB[IB == 0] = 1e6
    lim = tol + dA * .004
    dif = (IA != IB) & ((np.abs(dA - dB) > .02) | (IA != 0))
    mesmo = (IA == IB) & (IA != 0)
    longe = mesmo & (IA == ID['fundo'])
    desl = mesmo & ~longe & (np.abs(dA - dB) > lim) & (IA != ID['rua'])
    novo = (dif | desl) & (dB <= dA)
    some = (dif | desl) & ~novo
    T = np.zeros(IA.shape, np.float32)
    tipo = np.zeros(IA.shape, np.uint8)
    rn = sorteio(np.where(novo, IB, -1), novo, 1)
    T[novo] = entra(IB[novo], QB[novo], rn[novo])
    tipo[novo] = 1
    if some.any():
        rs = sorteio(np.where(some, IA, -1), some, 2)
        T[some] = (sai or (lambda I, P, r: np.full(len(I), .5)))(IA[some], QA[some], rs[some])
        tipo[some] = 2
    # fios mais finos que um pixel: as amostras acertam só pedaços, então emenda as falhas para o fio surgir inteiro
    for I, q in ((IB, 1), (IA, 2)):
        f = (I == ID['fios']) & (tipo == q)
        if f.any():
            g = nd.binary_closing(f, np.ones((5, 25), bool)) & ~f & (tipo == 0)
            _, (iy, ix) = nd.distance_transform_edt(~f, return_indices=True)
            T[g], tipo[g] = T[iy[g], ix[g]], q
    h, w = PB.H, PB.W
    t, s = np.full((h, w), luz[0], np.float32), np.full((h, w), luz[1], np.float32)
    suj = np.zeros((h, w), np.uint8)
    _reduz(T, tipo, h, w, t, suj)
    # superfícies que só mudaram de material
    I1, P1 = PB.idx, PB.pos
    fio = (IA == ID['fios']) | (IB == ID['fios'])
    fio = fio.reshape(h, 2, w, 2).any((1, 3))
    alt = (suj == 0) & (I1 != 0) & ~fio & (np.abs(PA.albedo - PB.albedo).max(-1) > .035)
    alt = nd.binary_opening(alt, iterations=1)
    mud = np.zeros((h, w), bool)
    if muda is not None and alt.any():
        v = muda(I1[alt], P1[alt], np.zeros(int(alt.sum())))
        t[alt], s[alt] = v[0], v[1]
        mud |= alt
    # carro: troca junto com o chão em volta, senão a silhueta dele mostraria o chão da outra época.
    # quem chega aparece um pouco antes de o chão mudar; quem vai embora sai um pouco depois
    def silhueta(I):
        L, n = nd.label(nd.binary_dilation(I == ID['carros'], iterations=2))
        q = np.bincount(L.ravel(), (suj > 0).ravel(), n + 1) > .1 * np.bincount(L.ravel(), minlength=n + 1)
        q[0] = False
        return q[L]
    velhos, novos = silhueta(PA.idx), silhueta(I1)
    grupos = []
    for C, pct in ((velhos, 80), (novos, 20)):
        L, n = nd.label(C)
        quando, lado = np.zeros(n + 1, np.float32), np.zeros(n + 1, np.float32)
        for k, (ys, xs) in enumerate(nd.find_objects(L), 1):
            q = (slice(max(0, ys.start - 14), ys.stop + 14), slice(max(0, xs.start - 14), xs.stop + 14))
            m = L[q] == k
            anel = nd.binary_dilation(m, iterations=12) & ~m & ~velhos[q] & ~novos[q]
            muda_ = anel & (mud[q] | (suj[q] > 0))
            v = t[q][muda_] + np.minimum(s[q][muda_], .4) * (.5 if pct > 50 else -.5) * (suj[q][muda_] == 0)
            quando[k] = np.clip(np.percentile(v, pct), .02, .97) if muda_.sum() > .25 * anel.sum() else np.median(t[q][m & (suj[q] > 0)])
            lado[k] = np.clip(.28 * min(xs.stop - xs.start, 2.2 * (ys.stop - ys.start)), 8, 45)
        grupos.append((C, L, quando, lado))
    (_, LA, qa, _), (_, LB, qb, _) = grupos
    par, n = np.unique(np.stack([LA[(LA > 0) & (LB > 0)], LB[(LA > 0) & (LB > 0)]]), axis=1, return_counts=True)
    for (i, j), v in zip(par.T, n):
        if v > .25 * min((LA == i).sum(), (LB == j).sum()):        # mesma vaga: um dá lugar ao outro
            qa[i] = qb[j] = (qa[i] + qb[j]) / 2
    for C, L, quando, _ in grupos:
        t[C] = quando[L[C]]
    # luz e sombra em volta do que muda: acompanha o vizinho mais próximo e depois se dilui
    fixo = (suj == 0) & ~mud & ~novos & ~velhos
    if (suj > 0).any():
        d, (iy, ix) = nd.distance_transform_edt(suj == 0, return_indices=True)
        if parede_junto:                                           # parede repintada atrás de arame ou grade nova muda junto com eles, senão o contorno deles aparece antes
            k = mud & np.isin(I1, (ID['sede'], ID['base'], ID['muros']))
            q = np.clip(d[k] / 24 - .4, 0, 1)
            t[k] = t[iy[k], ix[k]] * (1 - q) + t[k] * q
        k = np.clip(d / seg, 0, 1)[fixo]
        tv = t[iy[fixo], ix[fixo]]
        t[fixo] = tv * (1 - k) + luz[0] * k
        s[fixo] = .16 * (1 - k) + luz[1] * k
    s[(suj > 0) | novos | velhos] = suave
    # chão junto do carro: a sombra de contato sai ou chega com ele
    piso = np.isin(I1, (ID['rua'], ID['veg'])) & np.isin(PA.idx, (ID['rua'], ID['veg'])) & ~novos & ~velhos
    for C, L, quando, lado in grupos:
        if C.any():
            d, (iy, ix) = nd.distance_transform_edt(~C, return_indices=True)
            c = L[iy, ix]
            k = piso & (d < lado[c])
            q = np.clip(d[k] / lado[c[k]] * 2 - 1, 0, 1)
            q = q * q * (3 - 2 * q)
            t[k] = quando[c[k]] * (1 - q) + t[k] * q
            s[k] = np.minimum(s[k], .05) * (1 - q) + s[k] * q
    # o pixel de um fio é metade fio, metade o que está atrás dele: na frente de construção nunca troca depois dela, senão sobra um tracejado da outra época.
    # contra céu e folhas não vale: elas mudam aos pedaços e o fio se partiria
    if fio.any():
        _, (iy, ix) = nd.distance_transform_edt(fio, return_indices=True)
        iy, ix = iy[fio], ix[fio]
        tv, sv, igual, viz = t[iy, ix], s[iy, ix], suj[fio] == 0, (suj[iy, ix] > 0) | mud[iy, ix]
        viz &= np.isin(PA.idx[iy, ix], (2, 3, 4, 5, 6, 16)) | np.isin(I1[iy, ix], (2, 3, 4, 5, 6, 16))
        s[fio] = np.where(igual, sv, s[fio])
        t[fio] = np.where(igual, tv, np.where(viz, np.minimum(t[fio], tv), t[fio]))
    return t, np.maximum(s, 1e-3)


@nb.njit(parallel=True, fastmath=True, cache=True)
def mascara(t, s, p, out):
    H, W = t.shape
    for y in nb.prange(H):
        for x in range(W):
            v = (p - t[y, x]) / s[y, x] + .5
            v = min(max(v, 0.0), 1.0)
            out[y, x] = v * v * (3 - 2 * v)


# ------------------------------------------------------------------ regras por obra
def tufo(P, esc=3.2, sobe=.30):
    """0..1 para folhagem: plantas vizinhas mudam juntas e crescem do chão para cima (sem folhas soltas no ar)."""
    n = .65 * ruido(P[:, 0], P[:, 1], esc, 9) + .35 * ruido(P[:, 0], P[:, 1], esc * .4, 10)
    return np.clip(n * (1 - sobe) + sobe * np.clip(P[:, 2] / 7.0, 0, 1), 0, 1)


def r_casas(ya, yb, a=.03, b=.97):
    """instante de cada casa pelo ano de construção, com desencontro por casa e crescendo do chão ao telhado."""
    def f(I, P, r):
        ano = I - 1000 + 1950 + (r - .5) * .9
        q = a + (b - a) * np.clip((ano - ya) / (yb - ya), 0, 1)
        return q + np.clip(P[:, 2] - (P[:, 2].min() if len(P) else 0), 0, 0) * 0
    return f


def r_entra(ya, yb, especial=None, casas=(.03, .95)):
    fc = r_casas(ya, yb, *casas)

    def f(I, P, r):
        x, y, z = P.T
        t = .15 + .65 * r + .0 * z
        k = I >= 1000
        t[k] = fc(I[k], P[k], r[k])
        for q, (a, b) in ((ID['veg'], (.10, .80)), (ID['bosque'], (.10, .85))):
            k = I == q
            t[k] = a + (b - a) * tufo(P[k])
        k = I == ID['postes']
        t[k] = .22 + .30 * np.clip((x[k] + 60) / 140, 0, 1) + .012 * np.clip(z[k], 0, 10) / 10
        k = I == ID['fios']
        t[k] = .40 + .30 * np.clip((x[k] + 60) / 140, 0, 1)
        if especial:
            especial(I, P, r, t)
        return np.clip(t, .005, .995)
    return f


def r_sai(especial=None):
    def f(I, P, r):
        t = .10 + .75 * r
        q = np.clip((P[:, 0] + 60) / 140, 0, 1)                    # o sorteio é por pedaço visível: fio fino sumiria tracejado, então sai por posição
        for a, b in ((ID['postes'], .62), (ID['fios'], .58)):
            t[I == a] = b + .16 * q[I == a]
        if especial:
            especial(I, P, r, t)
        return np.clip(t, .005, .995)
    return f
