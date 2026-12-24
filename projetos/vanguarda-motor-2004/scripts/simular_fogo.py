"""Simulador de combustao 3D da Vanguarda Motor 2004.  Grava volumes OpenVDB em cache_fogo/ para o Cycles renderizar.

Fluido incompressivel com expansao no ponto de queima, empuxo, vorticidade e "vida" da chama (1 = nasceu agora, 0 = apagou).
Dois campos por quadro:  chama (brilho da vida)  e  fumaca (resto frio, amarelo-oliva, que sobe).
Os filamentos finos da foto de chamas do cliente sao arrastados pelo proprio fluido e viram uma textura animada
(cache_fogo/filamentos_NNNN.png) que o material do Cycles usa para modular o volume.

Uso:   python simular_fogo.py logo|rajada1|rajada2|rajada3 [escala_da_malha] [pasta_de_previa]
       escala 1.0 = final; 0.5 = teste rapido.   Precisa de numpy, scipy, numba e opencv.
"""
import json, os, sys, time
import numpy as np
import numba as nb
from scipy import fft
from scipy.ndimage import gaussian_filter, zoom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmt_base as B

CACHE = os.path.join(B.RAIZ, 'cache_fogo')
NT = int(os.environ.get('NUMBA_NUM_THREADS', min(4, os.cpu_count() or 1)))


# ------------------------------------------------------------------ nucleo do fluido (malha periodica, projecao espectral)
@nb.njit(parallel=True, fastmath=True, cache=True)
def _advectar(F, V, dt, G, Mn, Mx, lim):
    nf, nx, ny, nz = F.shape
    for i in nb.prange(nx):
        c = np.empty(3, np.float32)
        for j in range(ny):
            for k in range(nz):
                x = i - .5 * dt * V[0, i, j, k]; y = j - .5 * dt * V[1, i, j, k]; z = k - .5 * dt * V[2, i, j, k]
                a = np.floor(x); b = np.floor(y); d = np.floor(z); fx = x - a; fy = y - b; fz = z - d
                i0 = int(a) % nx; j0 = int(b) % ny; k0 = int(d) % nz; i1 = (i0 + 1) % nx; j1 = (j0 + 1) % ny; k1 = (k0 + 1) % nz
                for q in range(3):
                    c[q] = (((V[q, i0, j0, k0] * (1 - fz) + V[q, i0, j0, k1] * fz) * (1 - fy) + (V[q, i0, j1, k0] * (1 - fz) + V[q, i0, j1, k1] * fz) * fy) * (1 - fx)
                            + ((V[q, i1, j0, k0] * (1 - fz) + V[q, i1, j0, k1] * fz) * (1 - fy) + (V[q, i1, j1, k0] * (1 - fz) + V[q, i1, j1, k1] * fz) * fy) * fx)
                x = i - dt * c[0]; y = j - dt * c[1]; z = k - dt * c[2]
                a = np.floor(x); b = np.floor(y); d = np.floor(z); fx = x - a; fy = y - b; fz = z - d
                i0 = int(a) % nx; j0 = int(b) % ny; k0 = int(d) % nz; i1 = (i0 + 1) % nx; j1 = (j0 + 1) % ny; k1 = (k0 + 1) % nz
                for q in range(nf):
                    p000 = F[q, i0, j0, k0]; p001 = F[q, i0, j0, k1]; p010 = F[q, i0, j1, k0]; p011 = F[q, i0, j1, k1]; p100 = F[q, i1, j0, k0]; p101 = F[q, i1, j0, k1]; p110 = F[q, i1, j1, k0]; p111 = F[q, i1, j1, k1]
                    G[q, i, j, k] = ((p000 * (1 - fz) + p001 * fz) * (1 - fy) + (p010 * (1 - fz) + p011 * fz) * fy) * (1 - fx) + ((p100 * (1 - fz) + p101 * fz) * (1 - fy) + (p110 * (1 - fz) + p111 * fz) * fy) * fx
                    if lim: Mn[q, i, j, k] = min(p000, p001, p010, p011, p100, p101, p110, p111); Mx[q, i, j, k] = max(p000, p001, p010, p011, p100, p101, p110, p111)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _corrigir(F, G, H, Mn, Mx):
    nf, nx, ny, nz = F.shape
    for i in nb.prange(nx):
        for q in range(nf):
            for j in range(ny):
                for k in range(nz):
                    v = G[q, i, j, k] + .5 * (F[q, i, j, k] - H[q, i, j, k]); F[q, i, j, k] = min(max(v, Mn[q, i, j, k]), Mx[q, i, j, k])


@nb.njit(parallel=True, fastmath=True, cache=True)
def _reagir(F, D, fonte, ruido, contraste, gera, dt, taxa, tau, empuxo, expansao, turb, N, si, sj, sk, amort, jato, pega, fumo, pf, roi):
    """fonte, queima, fumaca, empuxo, turbulencia e amortecimento nas bordas"""
    nf, nx, ny, nz = F.shape; ex = np.exp(-dt / tau)
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                n = ruido[(i + si) % nx, (j + sj) % ny, (k + sk) % nz]; s = fonte[i, j, k] * (1. + contraste * n) - roi * contraste * (1. - fonte[i, j, k]) * (fonte[i, j, k] > .001); y = F[3, i, j, k]
                a = y - taxa * dt * (1. + .45 * n)
                if a < 0: a = 0.
                fr = (y - a) if y < .45 else 0.
                F[4, i, j, k] = F[4, i, j, k] * ex + gera * fr * max(0., -.18 - 2.6 * n)
                if pf > 0: F[4, i, j, k] += pf * dt * (max(0., fumo[i, j] * (1. + 1.3 * ruido[(i + si + nx // 3) % nx, (j + sj + ny // 2) % ny, (k + sk + nz // 2) % nz])) - F[4, i, j, k])      # a fumaca acompanha a medida no video
                if s > a: a = min(s, 1.)
                F[3, i, j, k] = a; D[i, j, k] = expansao * min(max(s, 0.), 1.)
                m = min(1., a * 1.6 + F[4, i, j, k]); t = turb * m * dt
                if s > .05: F[0, i, j, k] += min(s, 1.) * pega * dt * (jato * (1. + .5 * n) - F[0, i, j, k])
                F[0, i, j, k] += t * N[0, (i + si) % nx, (j + sj) % ny, (k + sk) % nz]
                F[1, i, j, k] += empuxo * (a + .22 * min(F[4, i, j, k], 1.)) * dt + t * N[1, (i + si) % nx, (j + sj) % ny, (k + sk) % nz]
                F[2, i, j, k] += t * N[2, (i + si) % nx, (j + sj) % ny, (k + sk) % nz]
                q = amort[i, j, k]
                for c in range(nf): F[c, i, j, k] *= q


@nb.njit(parallel=True, fastmath=True, cache=True)
def _vorticidade(F, W, M, eps, dt):
    nf, nx, ny, nz = F.shape
    for i in nb.prange(nx):
        a, b = (i - 1) % nx, (i + 1) % nx
        for j in range(ny):
            c, d = (j - 1) % ny, (j + 1) % ny
            for k in range(nz):
                e, f = (k - 1) % nz, (k + 1) % nz
                wx = .5 * (F[2, i, d, k] - F[2, i, c, k] - F[1, i, j, f] + F[1, i, j, e]); wy = .5 * (F[0, i, j, f] - F[0, i, j, e] - F[2, b, j, k] + F[2, a, j, k]); wz = .5 * (F[1, b, j, k] - F[1, a, j, k] - F[0, i, d, k] + F[0, i, c, k])
                W[0, i, j, k] = wx; W[1, i, j, k] = wy; W[2, i, j, k] = wz; M[i, j, k] = np.sqrt(wx * wx + wy * wy + wz * wz)
    for i in nb.prange(nx):
        a, b = (i - 1) % nx, (i + 1) % nx
        for j in range(ny):
            c, d = (j - 1) % ny, (j + 1) % ny
            for k in range(nz):
                e, f = (k - 1) % nz, (k + 1) % nz; gx = M[b, j, k] - M[a, j, k]; gy = M[i, d, k] - M[i, c, k]; gz = M[i, j, f] - M[i, j, e]; g = 1. / (np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-5); gx *= g; gy *= g; gz *= g
                F[0, i, j, k] += eps * dt * (gy * W[2, i, j, k] - gz * W[1, i, j, k]); F[1, i, j, k] += eps * dt * (gz * W[0, i, j, k] - gx * W[2, i, j, k]); F[2, i, j, k] += eps * dt * (gx * W[1, i, j, k] - gy * W[0, i, j, k])


class Fluido:
    """unidades: mundo e segundos.  F = [vx, vy, vz, chama, fumaca]"""
    def __init__(s, origem, n, dx, semente=1, laje=False):
        s.o = np.array(origem, float); s.n = tuple(n); s.dx = dx; s.F = np.zeros((5,) + s.n, np.float32); s.G = np.zeros_like(s.F); s.H = np.zeros_like(s.F); s.Mn = np.zeros_like(s.F); s.Mx = np.zeros_like(s.F); s.D = np.zeros(s.n, np.float32); s.W = np.zeros((3,) + s.n, np.float32); s.M = np.zeros(s.n, np.float32)
        k = [2 * np.pi * fft.fftfreq(s.n[0]), 2 * np.pi * fft.fftfreq(s.n[1]), 2 * np.pi * fft.rfftfreq(s.n[2])]; s.K = [k[0][:, None, None].astype(np.float32), k[1][None, :, None].astype(np.float32), k[2][None, None, :].astype(np.float32)]
        k2 = s.K[0] ** 2 + s.K[1] ** 2 + s.K[2] ** 2; k2[0, 0, 0] = 1.; s.ik2 = (1. / k2).astype(np.float32); s.filtro = np.exp(-6. * (np.sqrt(k2) / np.pi) ** 8).astype(np.float32)
        s.grandes = (1 - .16 * np.exp(-(np.sqrt(k2) / dx / (2 * np.pi / 1.7)) ** 4)).astype(np.float32) if laje else np.float32(1.)      # freia o redemoinho do tamanho da caixa (artefato da malha fechada)
        s.rng = np.random.RandomState(semente); s.t = s.fase = 0.; s.X = [s.o[i] + (np.arange(s.n[i]) + .5) * dx for i in range(3)]
        a = np.ones(s.n, np.float32)
        for i in range(2 if laje else 3):       # laje: a profundidade e periodica e so a gravacao recorta
            q = np.arange(s.n[i]); b = np.minimum(q, s.n[i] - 1 - q); m = max(3, int(round(s.n[i] * (.045 if i < 2 else .08)))); r = np.clip(b / m, 0, 1); a *= (.55 + .45 * r * r * (3 - 2 * r)).reshape([-1 if j == i else 1 for j in range(3)]).astype(np.float32)
        s.amort = a; s.ruido = s._ruido(((.20, 1.), (.10, .75), (.05, .5), (.026, .32))); p = np.stack([s._ruido(((.24, 1.), (.12, .55), (.06, .30))) for _ in range(3)]); g = lambda v, e: .5 * (np.roll(v, -1, e) - np.roll(v, 1, e))
        N = np.stack([g(p[2], 1) - g(p[1], 2), g(p[0], 2) - g(p[2], 0), g(p[1], 0) - g(p[0], 1)]); s.N = (N / N.std()).astype(np.float32)

    def _ruido(s, faixas):
        k = np.sqrt(s.K[0] ** 2 + s.K[1] ** 2 + s.K[2] ** 2) / (2 * np.pi * s.dx); out = np.zeros(s.n, np.float32); w = fft.rfftn(s.rng.standard_normal(s.n).astype(np.float32), workers=NT)
        for lam, p in faixas: a = fft.irfftn(w * np.exp(-(np.log(np.maximum(k, 1e-3) * lam) / .45) ** 2), s.n, workers=NT); out += (p * a / a.std()).astype(np.float32)
        return np.clip(out / out.std() / 2.2, -1, 1).astype(np.float32)

    def passo(s, fonte, dt, taxa=6., tau=.4, gera=1.2, empuxo=4., expansao=3., turb=2., eps=.2, sobe=1., contraste=.6, vento=0., jato=0., pega=0., fumo=None, pf=0., roi=.25):
        """um passo de dt segundos; fonte = campo 0..1 de onde a chama nasce"""
        si, sj, sk = int(.13 * s.t / s.dx), int(-s.fase / s.dx), int(.21 * s.t / s.dx)
        _reagir(s.F, s.D, fonte, s.ruido, contraste, gera, dt, taxa, tau, empuxo, expansao, turb, s.N, si, sj, sk, s.amort, jato, pega, np.zeros(s.n[:2], np.float32) if fumo is None else fumo.astype(np.float32), pf, roi)
        if eps > 0: _vorticidade(s.F, s.W, s.M, eps * 60., dt)
        V = s.F[:3] * np.float32(1. / s.dx); V[1] += np.float32(vento / s.dx); _advectar(s.F, V, dt, s.G, s.Mn, s.Mx, True); _advectar(s.G, V, -dt, s.H, s.Mn, s.Mx, False); _corrigir(s.F, s.G, s.H, s.Mn, s.Mx)
        U = [fft.rfftn(s.F[i], workers=NT) for i in range(3)]; d = fft.rfftn(s.D, workers=NT) * np.float32(s.dx); q = (s.K[0] * U[0] + s.K[1] * U[1] + s.K[2] * U[2] + 1j * d) * s.ik2
        for i in range(3): a = (U[i] - s.K[i] * q) * s.filtro * s.grandes; a[0, 0, 0] = 0; s.F[i] = fft.irfftn(a, s.n, workers=NT)
        s.t += dt; s.fase += sobe * dt


# ------------------------------------------------------------------ gravacao
def openvdb():
    import bpy
    sys.path.append(os.path.join(bpy.utils.resource_path('LOCAL'), 'python', 'lib', 'python%d.%d' % sys.version_info[:2], 'site-packages')); import openvdb as v; return v


def gravar(vdb, fl, destino, Y=None, S=None, reduz=1, C=None, corte=.012, gs_fumo=1.):
    gs = []; jz = fl.janela[None, None, :] if hasattr(fl, 'janela') else 1.
    for nome, a in (('chama', (emissao(np.clip(fl.F[3] if Y is None else Y, 0, 1)) if C is None else C) * jz), ('fumaca', fiapos(fl.F[4] if S is None else S) * gs_fumo * jz)):
        if reduz > 1: k = [q // reduz for q in fl.n]; a = a[:k[0] * reduz, :k[1] * reduz, :k[2] * reduz].reshape(k[0], reduz, k[1], reduz, k[2], reduz).mean((1, 3, 5))      # versao leve, so para os reflexos no metal
        dx = fl.dx * reduz; a = np.where(a < corte / reduz, 0, np.clip(a, 0, 3)).astype(np.float32); g = vdb.FloatGrid(); g.copyFromArray(a, tolerance=.001); g.name = nome; g.gridClass = vdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True; t = vdb.createLinearTransform(voxelSize=dx); t.postTranslate(tuple(fl.o + .5 * dx)); g.transform = t; gs.append(g)
    vdb.write(destino, grids=gs)


# ------------------------------------------------------------------ cor (as mesmas constantes do material do Cycles e da composicao)
COR_MORNA, COR_QUENTE = (1.0, .118, .0085), (1.0, .315, .024)      # emissao da chama velha (laranja-avermelhada) e da recem-nascida (amarela)
COR_FUMACA = (1.0, .86, .27)                  # resto frio amarelo-oliva (medido nos quadros 250 a 300)
FORCA_CHAMA, FORCA_FUMACA = 27., .55          # por unidade de comprimento
OPACO_CHAMA, OPACO_FUMACA = .42, .55          # quanto do brilho vira opacidade (so na previa das explosoes)

# fogo da marca: tudo medido no video.  Fogo = laranja + amarelo-oliva (o miolo quente e a fumaca tem a mesma cor); o original foi
# composto em valores de video, com a mesma opacidade nos tres canais: por isso as letras atras ficam claras e alaranjadas
LARANJA, AMARELO, FUMACA_MARCA, GANHO_MARCA = (1.0, .115, .022), (1.0, .97, .022), (1.0, .95, .20), .66
PASSA = 3.089, .10, 1.035, .002                # lei de transparencia (erro medio 0,02 nas nove faixas medidas)
AZUL_MAX = .35                                # o azul do amarelo cresce com a densidade (quanto mais quente, mais claro); vai no canal azul da textura


def azul(La, Am): return LARANJA[2] * La + .10 * Am + .07 * Am ** 2


def passa(E):
    """quanto do metal atravessa um fogo de profundidade optica E (medido entre a face das letras e o vao preto ao lado)"""
    E = np.maximum(E, 0); a, p, b, e0 = PASSA; return np.exp(-a * ((E + e0) ** p - e0 ** p) - b * E)


def emissao(y): return .06 * y + .94 * y ** 3                    # vida -> brilho (fuligem quente brilha muito mais que a morna)


GANHO = .72                                   # branco maximo da chama (o original nao estoura)


def fiapos(s): return np.clip(np.maximum(s - .10, 0) * 1.45, 0, 2)          # tira a nevoa uniforme e deixa os fiapos


def pelicula(E): return GANHO * (1 - np.exp(-E))


def previa(fl, Y=None, S=None, fio=None, C=None):
    Y = fl.F[3] if Y is None else Y; S = fl.F[4] if S is None else S; jz = fl.janela[None, None, :] if hasattr(fl, 'janela') else 1.
    C = emissao(np.clip(Y, 0, 1)) if C is None else C; e = (C * jz).sum(2) * fl.dx * FORCA_CHAMA; h = (C ** 2 * jz).sum(2) * fl.dx * FORCA_CHAMA; f = (fiapos(S) * jz).sum(2) * fl.dx * FORCA_FUMACA
    if fio is not None:
        import cv2
        k = 2; m = np.ascontiguousarray(fio[::-1].T); up = lambda a: cv2.resize(a.astype(np.float32), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_CUBIC); e, h, f = np.maximum(up(e), 0) * m, np.maximum(up(h), 0) * m, np.maximum(up(f), 0)
    E = (e - h)[..., None] * np.array(COR_MORNA) + h[..., None] * np.array(COR_QUENTE) + f[..., None] * np.array(COR_FUMACA)
    a = 1 - np.exp(-OPACO_CHAMA * e - OPACO_FUMACA * f); return np.concatenate([pelicula(E), a[..., None]], -1).transpose(1, 0, 2)[::-1]


def salvar_previa(im, destino, fundo=0.):
    import cv2
    a = im[..., :3] + (1 - im[..., 3:]) * fundo; cv2.imwrite(destino, (np.clip(a, 0, 1)[..., ::-1] ** (1 / 2.2) * 255).astype(np.uint8))


# ------------------------------------------------------------------ textura animada: filamentos da foto arrastados pelo fluido
def _filamentos():
    """mapa de filamentos (media 0, desvio 1): o da foto do cliente ou, sem ela, um desenho proprio com a mesma estatistica"""
    import cv2
    a = cv2.imread(os.path.join(B.RAIZ, 'texturas', 'filamentos_foto.png'), cv2.IMREAD_GRAYSCALE)
    if a is not None: return (a.astype(np.float32) - 127.5) / 42.
    print('texturas/filamentos_foto.png nao existe: usando filamentos proprios (para usar a foto do cliente, rode ferramentas/preparar_filamentos.py)')
    r = np.random.RandomState(11); h, w = 330, 626; ruido = lambda s: (lambda q: q / q.std())(cv2.GaussianBlur(r.randn(h, w).astype(np.float32), (0, 0), s, borderType=cv2.BORDER_REFLECT)); x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); d = sum(p * (1.2 - np.abs(ruido(s))) for s, p in ((26., .8), (13., 1.), (6.5, .9), (3.2, .6), (1.6, .35)))
    d = cv2.remap(d.astype(np.float32), x + 9 * ruido(22.), y + 9 * ruido(22.), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); d = np.tanh((d - d.mean()) / d.std() / 2.4) * 2.4; return ((d - d.mean()) / d.std()).astype(np.float32)


class Filamentos:
    """tres camadas da foto, cada uma arrastada por ate VIDA quadros e trocada quando esta invisivel (assim o detalhe nunca borra)"""
    VIDA = 24

    def __init__(s, fl, px_por_unidade=1040, foto_por_unidade=330., forca=.36, fino=(2.7, .45), semente=3):
        import cv2
        s.foto = _filamentos()
        s.fl, s.e, s.forca, s.fino = fl, foto_por_unidade, forca, fino; s.w, s.h = int(fl.n[0] * fl.dx * px_por_unidade), int(fl.n[1] * fl.dx * px_por_unidade); s.D = [np.zeros((2, fl.n[1], fl.n[0]), np.float32) for _ in range(3)]; s.rng = np.random.RandomState(semente); s.o = [s.rng.uniform(0, 600, 2) for _ in range(3)]; s.idade = [0, s.VIDA // 3, 2 * s.VIDA // 3]
        s.X, s.Y = np.meshgrid(np.arange(fl.n[0], dtype=np.float32), np.arange(fl.n[1], dtype=np.float32))

    def passo(s, dt, vento):
        """arrasta as coordenadas com a velocidade media do miolo da chama"""
        import cv2
        F = s.fl.F; k = s.fl.n[2]; a = slice(k // 4, 3 * k // 4); p = F[3][..., a] + .5 * F[4][..., a] + .02; q = p.sum(2); u = ((F[0][..., a] * p).sum(2) / q).T; v = ((F[1][..., a] * p).sum(2) / q).T + vento; c = np.float32(dt / s.fl.dx); mx, my = (s.X - u * c).astype(np.float32), (s.Y - v * c).astype(np.float32)
        for i in range(3): s.D[i] = np.stack([cv2.remap(s.D[i][j], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - np.float32(dt) * (u, v)[j] for j in range(2)])

    def quadro(s):
        """mapa multiplicador (media ~1), com a linha 0 na base"""
        import cv2
        espelho = lambda c, n: (n - 3 - np.abs(np.mod(c, 2 * (n - 5)) - (n - 5))).astype(np.float32)      # a foto se repete espelhada, sem emenda
        ler = lambda x, y, e, o: cv2.remap(s.foto, espelho(x * e + o[0], s.foto.shape[1]), espelho(y * e + o[1], s.foto.shape[0]), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        tot = 0.; soma = 0.; X, Y = [a.astype(np.float32) for a in np.meshgrid((np.arange(s.w) + .5) / s.w * s.fl.n[0] * s.fl.dx, (np.arange(s.h) + .5) / s.h * s.fl.n[1] * s.fl.dx)]; vezes, peso = s.fino
        for i in range(3):
            w = np.sin(np.pi * (s.idade[i] + .5) / s.VIDA) ** 2; d = [cv2.resize(cv2.GaussianBlur(s.D[i][j], (0, 0), .050 / s.fl.dx), (s.w, s.h), interpolation=cv2.INTER_CUBIC) for j in range(2)]
            tot = tot + np.float32(w) * ler(X + d[0], Y + d[1], s.e, s.o[i]); soma += w * w
            if s.w > 1500: tot = tot + np.float32(w * peso) * ler(X + d[0], Y + d[1], s.e * vezes, s.o[i][::-1] * 1.7); soma += (w * peso) ** 2      # o mesmo desenho em escala menor: fios de 2 a 4 pixels em 4K
            s.idade[i] += 1
            if s.idade[i] >= s.VIDA: s.idade[i] = 0; s.D[i][:] = 0; s.o[i] = s.rng.uniform(0, 600, 2)
        return np.clip(np.exp(s.forca * np.clip(tot / np.float32(np.sqrt(soma)), -2.6, 2.6) - .5 * s.forca ** 2), .12, 4.)

    @staticmethod
    def gravar(m, destino, amarelo, azul):
        """vermelho = multiplicador do brilho (255 = 4x);  verde = fracao amarela (0 a 1);  azul = azul da emissao acima do laranja (255 = AZUL_MAX)"""
        import cv2
        cv2.imwrite(destino, np.dstack([(azul[::-1] - LARANJA[2]) / AZUL_MAX * 255, amarelo[::-1] * 255, m[::-1] * 63.75]).clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------ fogo da marca (quadros 178 a 303)
def _mascara(fl, letras, f, inchar):
    """silhueta das letras (em x, y) na malha, inchada e suavizada; f = quadro (MOTO desliza e balanca)"""
    import cv2
    C = json.load(open(os.path.join(B.RAIZ, 'dados', 'contornos.json')))['letras']; im = np.zeros((fl.n[1] * 4, fl.n[0] * 4), np.uint8); m = B.D['moto']
    for k in letras:
        if k in ('M', 'O1', 'T', 'O2'): x, y, _ = m['posicao'][k]; e = m['escala']; x += B.dx_moto(f); i = B.inclina_moto(f)
        else: x, y = B.D['disposicao'][k]; e = 1.; i = 0.
        P = [np.array([p for t in c['trechos'] for p in t['p']])[:, :2] @ np.array([[e, 0.], [i * e, e]]) + [x, y] for c in C[B.GLIFO[k]]['contornos']]
        cv2.fillPoly(im, [np.round((p - fl.o[:2]) / fl.dx * 4).astype(np.int32) for p in P], 255)
    a = cv2.resize(im, (fl.n[0], fl.n[1]), interpolation=cv2.INTER_AREA).astype(np.float32).T / 255.; r = inchar / fl.dx; a = gaussian_filter(a, r); return np.clip(a * 2.4, 0, 1)


def _elipse(fl, x0, x1, y0, y1, p=3.2, borda=.10):
    X, Y = np.meshgrid(fl.X[0], fl.X[1], indexing='ij'); d = (np.abs((X - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** p + np.abs((Y - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** p) ** (1 / p); return 1 - B.suave(d, 1 - borda * 2, 1 + borda)


class Medido:
    """fogo do video original no plano das letras (dados/fogo_medido.npz): profundidade optica da parte laranja e da amarela"""
    def __init__(s, fl):
        z = np.load(os.path.join(B.RAIZ, 'dados', 'fogo_medido.npz')); q = lambda n: (z[n].astype(np.float32) / 255.) ** 2 * float(z['maximo']); s.C = [q('laranja'), q('amarelo'), z['visivel'].astype(np.float32) / 255.]; s.f0, s.f1 = [int(a) for a in z['quadros']]
        X, Y = np.meshgrid((fl.X[0] - z['origem'][0]) / z['passo'] - .5, (fl.X[1] - z['origem'][1]) / z['passo'] - .5); s.X, s.Y = X.astype(np.float32), Y.astype(np.float32); s.passo = np.float32(z['passo'])

    def __call__(s, f, dx=0., dy=0.):
        """chama (E), fracao amarela da chama, fumaca (E), visivel no 4:3.  dx, dy = desvio em unidades, para a borda da fonte nao copiar as manchas largas do mapa"""
        import cv2
        f = float(np.clip(f, s.f0, s.f1)) - s.f0; i = int(f); j = min(i + 1, len(s.C[0]) - 1); t = f - i; La, Am, V = [cv2.remap(a[i] * (1 - t) + a[j] * t, s.X + np.asarray(dx, np.float32).T / s.passo, s.Y + np.asarray(dy, np.float32).T / s.passo, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT).T.clip(0) for a in s.C]
        w = B.suave(La + Am, .30, .80); Q = La + w * Am; return Q, w * Am / np.maximum(Q, 1e-4), (1 - w) * Am, V      # amarelo forte = miolo quente;  amarelo fraco = fumaca


def _visto(x, dx):
    """profundidade optica como a medicao a ve: o video faz a media em valores de video; o mapa, em profundidade optica"""
    v = gaussian_filter((1 - np.exp(-np.minimum(x, 8.))) ** (1 / 2.2), .012 / dx); return gaussian_filter(-np.log(1 - np.minimum(v, .9997) ** 2.2), .031 / dx)


def casar(alvo, sim, w, dx, voltas=5):
    """fator que faz a chama simulada, borrada como a medicao borra (0,031 unidade), dar o mapa medido.  Correcao multiplicativa repetida
    (Richardson-Lucy): as manchas largas ficam as do video de 2004 e o desenho fino continua sendo o da simulacao"""
    s = np.asarray(sim, np.float32) + 1e-4; x = s; w = w.astype(np.float32)
    for _ in range(voltas): x = x * (1 + (np.clip(gaussian_filter((alvo + .004) / (_visto(x, dx) + .004), .031 / dx), .1, 5.) - 1) * w)
    return np.clip(gaussian_filter(x, 1.2) / gaussian_filter(s, 1.2), 0, 8.)


def logo(esc=1., pasta=None, fim=303, ini=177):
    dx = .0095 / esc; n = [fft.next_fast_len(int(round(a / dx)), real=True) for a in (3.80, 2.90, .46)]; fl = Fluido((.0, -.80, -.42), n, dx, 5, laje=True); u = (np.arange(n[2]) + .5) / n[2]; fl.janela = (np.sin(np.pi * u) ** .8).astype(np.float32)
    import cv2
    os.makedirs(CACHE, exist_ok=True); vdb = None if pasta else openvdb(); subs = 3; t0 = time.time(); R = _mascara(fl, ['R'], 0., .050); M = None; fios = Filamentos(fl, 260 if pasta else 1040); X, Y0 = np.meshgrid(fl.X[0], fl.X[1], indexing='ij'); energia = {}; guia = guia_f = 1.
    cheia = float(fl.janela.sum()) * dx; medido = Medido(fl); vida = np.linspace(0, 1, 256); nasce = lambda C: np.interp(C, emissao(vida), vida); amplia = lambda a, m: cv2.resize(a.T.astype(np.float32), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_CUBIC)      # nasce = inverso de emissao()
    for f in range(ini, fim + 1):
        g = lambda *p: float(np.interp(f, [a for a, _ in p], [b for _, b in p])); d = B.dx_moto(f)
        # a) hipotese do 16:9 (so vale fora do quadro 4:3): brasa atras do R e massa de fogo que acompanha a entrada de M O T O
        halo = g((183, 0.), (187, .25), (194, .40), (198, .60), (229, .70), (241, .50)); xe = .632 + d - .13; xd = max(g((214, 3.42), (222, 3.12), (229, 2.88), (236, 2.78)), 2.283 + d + .30); massa = g((190, 0.), (195, .8), (199, 1.)); S = R * halo
        if massa > 0:
            alt = g((195, .24), (203, .30), (212, .37), (231, .37), (241, .35), (303, .35)); yc = g((195, .36), (212, .29), (232, .28), (241, .26)); alt = alt * (.86 + g((200, .25), (214, .36), (229, .30), (241, .10)) * B.suave(X, .9, 2.7)); E = _elipse(fl, xe, max(xd, xe + .5), yc - alt, yc + alt, p=2.4, borda=g((229, .36), (242, .46)))
            quente = 1 - g((205, .10), (214, .30), (303, .30)) * B.suave(X, 1.75, 2.45)
            if f <= 233 or M is None: M = _mascara(fl, ['M', 'O1', 'T', 'O2'], f, .06)
            S = np.maximum(S, np.maximum(E * quente, M * .9 * quente) * massa)
        # b) dentro do 4:3 a chama nasce onde nascia no original (mapa medido, 1,5 quadro adiantado porque ela leva um tempo para crescer);
        #    logo a direita da borda ela continua com o valor da borda e some aos poucos
        fora = B.suave(X, 2.75, 2.85) * (1 - B.suave(X, g((188, 2.84), (196, 2.90), (203, 3.05), (214, 3.05), (226, 2.86)), g((188, 2.96), (196, 3.10), (203, 3.50), (214, 3.50), (226, 2.98)))); peso = g((181, 0.), (186, 1.)); sj = int(fl.fase / dx); lento = g((206, 1.), (222, .40))      # medido no video: depois da entrada a chama sobe devagar (~0,2 unidade por segundo)
        Ef, _, Es, vi = medido(f + 1.5, *[.040 * np.roll(fl.ruido[..., k], sj, 1) for k in (n[2] // 4, n[2] // 2)]); ve = np.maximum(B.suave(vi, .3, .9), fora); S = S * (1 - peso * ve) + peso * ve * np.minimum(nasce(Ef / (cheia * FORCA_CHAMA)) * 1.12, 1.); fonte = np.repeat(S[..., None], n[2], 2).astype(np.float32)
        fumo = peso * ve * np.where(Es > .004, .10 + np.minimum(Es / (cheia * FORCA_FUMACA), 2.2) / 1.45, 0.)
        p = dict(taxa=g((177, 6.5), (200, 5.0), (229, 5.0), (241, 4.2)), tau=g((177, .14), (229, .18), (243, .27)), gera=.5, empuxo=g((177, 5.), (200, 4.), (229, 4.), (240, 8.)), expansao=g((177, 2.), (196, 7.), (229, 7.), (241, 2.5)), turb=g((177, 7.), (200, 11.), (229, 11.), (244, 11.)), eps=.18, sobe=g((177, 1.2), (206, 1.2), (222, .5)), contraste=g((177, .6), (200, .50), (230, .42), (242, .48)), vento=.25, jato=g((190, 0.), (196, -3.4), (206, -3.0), (213, -1.8), (228, -.9), (240, 0.)), pega=g((190, 0.), (195, 14.), (228, 9.), (240, 0.)), fumo=fumo, pf=12. * peso / lento, roi=.25 - .19 * peso)
        Y = 0.; Q = 0.
        for q in range(subs):
            fl.passo(fonte, lento / 30. / subs, **p); fios.passo(lento / 30. / subs, p['vento'])
            if q > 0: Y = Y + fl.F[3] / (subs - 1); Q = Q + fl.F[4] / (subs - 1)      # obturador: media dos dois ultimos passos
        # c) acerta so a distribuicao larga (manchas de ~0,1 unidade) do brilho, da fumaca e do amarelo; o desenho fino continua da simulacao
        m = fios.quadro(); mf = cv2.resize(m, (n[0], n[1]), interpolation=cv2.INTER_AREA).T; C = emissao(np.clip(Y, 0, 1)); es = (C * fl.janela).sum(2) * dx * FORCA_CHAMA; Ef, qf, Es, vi = medido(f); w = peso * np.maximum(np.maximum(B.suave(vi, .3, .9), fora), g((222, 0.), (230, 1.))); novo = g((206, .8), (216, .5))
        bo = lambda a: gaussian_filter(a, .05 / dx); q = casar(Ef, es * mf, w, dx); guia = q if np.isscalar(guia) else (1 - novo) * guia + novo * q; C = C * guia[..., None].astype(np.float32); es = es * guia
        falta = gaussian_filter(np.clip(Ef - _visto(es * mf, dx), 0, 1.5) * w, .031 / dx).astype(np.float32); C = C + falta[..., None] / (cheia * FORCA_CHAMA) * np.clip(1 + .9 * np.roll(fl.ruido, sj, 1), 0, 2); es = es + falta      # brilho macio onde a simulacao ficou sem chama
        su = (fiapos(Q) * fl.janela).sum(2) * dx * FORCA_FUMACA; q = casar(Es, su, w, dx, 3); guia_f = q if np.isscalar(guia_f) else (1 - novo) * guia_f + novo * q; su = su * guia_f; some = ((es + su) / (es + su + .006)).astype(np.float32); C = C * some[..., None]; gf = (guia_f * some)[..., None].astype(np.float32); es, su = es * some, su * some      # fogo quase nulo some em rampa suave: a lei de transparencia e muito sensivel perto do zero
        qf = qf * w + (1 - w) * .40 * B.suave(es, .8, 3.5); vd = lambda a: LARANJA[1] * (1 - a) + AMARELO[1] * a; q = 1 + (np.clip((bo(Ef * vd(qf) + Es * FUMACA_MARCA[1]) + .01) / (bo(es * mf * vd(qf) + su * FUMACA_MARCA[1]) + .01), .5, 2.) - 1) * w; qf = np.clip((vd(qf) * q - LARANJA[1]) / (AMARELO[1] - LARANJA[1]), 0, 1)
        brilho = np.maximum(amplia(es, m), 0) * m; k = .05 * m.shape[1] / (n[0] * dx); r_ = max(int(k / 12), 1); fundo = cv2.GaussianBlur(cv2.resize(brilho, None, fx=1 / r_, fy=1 / r_, interpolation=cv2.INTER_AREA), (0, 0), k / r_); fundo = cv2.resize(fundo, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR); rel = np.clip(brilho / (fundo + .02), 0, 2.5); am = np.clip(np.clip(amplia(qf, m), 0, 1) * (.45 + .55 * rel), 0, 1)      # dentro do miolo, os filamentos mais quentes puxam para o amarelo e os mais frios para o laranja (media igual)
        az = azul(brilho * (1 - am), brilho * am) / np.maximum(brilho, .01)
        energia[f] = float((1 - np.exp(-es)).sum() * dx ** 2)
        if f < 178 or f < ini + 12 and ini > 177: continue
        if pasta: salvar_previa(sobrepor(fl, previa_marca(fl, C, fiapos(Q) * gf, m, am, az), f), os.path.join(pasta, 'l%04d.png' % f))
        else: gravar(vdb, fl, os.path.join(CACHE, 'logo_%04d.vdb' % f), C=C, S=Q, gs_fumo=gf, corte=.0008); gravar(vdb, fl, os.path.join(CACHE, 'luz_%04d.vdb' % f), C=C, S=Q, gs_fumo=gf, reduz=4); fios.gravar(m, os.path.join(CACHE, 'filamentos_%04d.png' % f), am, az)
        if f % 10 == 0: print('logo quadro %d  %.0f s' % (f, time.time() - t0), flush=True)
    if not pasta: json.dump(dict(origem=list(fl.o), tamanho=[a * dx for a in n], quadros=[178, 303], energia=energia), open(os.path.join(CACHE, 'logo.json'), 'w'))


def previa_marca(fl, C, S, m, am, az):
    """vista de frente do fogo da marca com a mesma conta do Cycles: cor (filme) e quanto do metal passa"""
    import cv2
    up = lambda a: np.maximum(cv2.resize(a.T[::-1].astype(np.float32), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_CUBIC), 0); e = up((C * fl.janela).sum(2) * fl.dx * FORCA_CHAMA) * m[::-1]; s = up((S * fl.janela).sum(2) * fl.dx * FORCA_FUMACA); am, az = am[::-1], az[::-1]
    E = (e * (1 - am))[..., None] * np.array(LARANJA) + (e * am)[..., None] * np.array(AMARELO) + s[..., None] * np.array(FUMACA_MARCA); E[..., 2] += e * (az - LARANJA[2]); return np.concatenate([GANHO_MARCA * (1 - np.exp(-E)), 1 - passa(e + s)[..., None]], -1)


def sobrepor(fl, im, f):
    """previa: letras de aco atras, azuis na frente (vista de frente, sem perspectiva), composta em valores de video"""
    import cv2
    up = lambda a: cv2.resize(a.T[::-1], (im.shape[1], im.shape[0]))[..., None]; a = up(_mascara(fl, ['V', 'A1', 'N', 'G', 'U', 'A2', 'D', 'A3'], 0., .004)); b = np.maximum(up(_mascara(fl, ['M', 'O1', 'T', 'O2'], f, .004)), up(_mascara(fl, ['R'], 0., .004))); v = 1 / 2.2; c = ((a * .30) ** v * (1 - im[..., 3:]) + im[..., :3] ** v) ** 2.2; return np.concatenate([c * (1 - b) + b * np.array([.03, .04, .16]), np.ones(im.shape[:2] + (1,))], -1)


# ------------------------------------------------------------------ as tres explosoes (bolas de fogo)
RAJADAS = {'rajada1': (92, 108, 11), 'rajada2': (132, 148, 23), 'rajada3': (162, 178, 37)}


def rajada(nome, esc=1., pasta=None):
    """malha local de 0,80 unidade centrada em 0; a posicao e o tamanho por quadro vem de vmt_fogo.py (medidos no video)"""
    f0, f1, sem = RAJADAS[nome]; dx = .0040 / esc; n = [fft.next_fast_len(int(round(.80 / dx)), real=True)] * 3; fl = Fluido((-.40,) * 3, n, dx, sem); X, Y, Z = np.meshgrid(*fl.X, indexing='ij'); os.makedirs(CACHE, exist_ok=True); vdb = None if pasta else openvdb(); t0 = time.time()
    raio, brilho = {}, {}; pico = 0.; dur = f1 - f0; fim = dur - 5                    # a queima para 5 quadros antes do fim; o resto e o brilho que se dissolve
    for f in range(f0, f1 + 1):
        u = f - f0; forca = np.interp(u, [0, 1, fim - 3, fim], [.8, 1., .85, .45]) * (u <= fim); r = np.interp(u, [0, 4, fim], [.054, .098, .128]); d = np.sqrt((X * 1.05) ** 2 + (Y * .95) ** 2 + Z ** 2) + .034 * fl.ruido; S = ((1 - B.suave(d, r * .45, r * 1.2)) * forca).astype(np.float32)
        ex = np.interp(u, [0, 1, 3, 6, fim, fim + 1], [34., 44., 24., 9., 5., 0.])
        for _ in range(3): fl.passo(S, 1 / 90., taxa=np.interp(u, [0, fim, dur], [2.0, 2.3, 4.2]), tau=.10, gera=.7, empuxo=.6, expansao=ex, turb=3.2, eps=.12, sobe=.4, contraste=.45)
        # a bola de 2004 e densa e macia por dentro: metade da luz vem de um miolo suave, metade das labaredas simuladas
        lab = emissao(np.clip(fl.F[3], 0, 1)); pico = max(pico, float(lab.sum())); sg = np.interp(u, [0, 2, 6, fim, dur], [.036, .050, .062, .076, .090]); mi = np.exp(-(X ** 2 + Y ** 2 + Z ** 2) / (2 * sg ** 2)) * (1 + .42 * fl.ruido); C = (.55 * lab + mi * (max(float(lab.sum()), .45 * pico) * .62 / float(mi.sum()))).astype(np.float32)
        w = previa(fl, C=C)[..., 0]; yy, xx = np.mgrid[:w.shape[0], :w.shape[1]]; q = w.sum() + 1e-9; raio[f] = float(np.sqrt((w * ((xx - (w * xx).sum() / q) ** 2 + (yy - (w * yy).sum() / q) ** 2)).sum() / q / 2) * dx); E = -np.log(np.maximum(1 - w / GANHO, 1e-6)); brilho[f] = float((E * E).sum() / (E.sum() + 1e-9))      # tamanho e brilho simulados, para casar com os medidos
        if pasta: salvar_previa(previa(fl, C=C), os.path.join(pasta, '%s_%04d.png' % (nome, f)))
        else: gravar(vdb, fl, os.path.join(CACHE, '%s_%04d.vdb' % (nome, f)), C=C)
    if not pasta: json.dump(dict(raio=raio, brilho=brilho), open(os.path.join(CACHE, nome + '.json'), 'w'))
    print(nome, '%.0f s' % (time.time() - t0), flush=True)


if __name__ == '__main__':
    q = sys.argv[1]; e = float(sys.argv[2]) if len(sys.argv) > 2 else 1.; p = sys.argv[3] if len(sys.argv) > 3 else None
    nb.set_num_threads(NT)
    if p: os.makedirs(p, exist_ok=True)
    logo(e, p, *[int(a) for a in sys.argv[4:6]]) if q == 'logo' else rajada(q, e, p)          # teste: fim e inicio opcionais
