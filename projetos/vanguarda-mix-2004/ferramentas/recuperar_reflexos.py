"""Recupera do video original os mapas de reflexo usados na cena (texturas/ambiente_prata, mix_frente e mix_lateral).

Ideia: a cena 3D ja sabe onde esta cada letra em cada quadro. Para cada ponto visivel calcula-se para que direcao ele "olha" (raio espelhado)
e anota-se ali a cor que o video mostra. Juntando todos os pontos nasce, por quadro, um mapa do que as letras refletem.
Primeiro passo (mapas): o que e reflexo REAL de uma letra do MIX na prata fica de fora, porque o render faz esse reflexo com ray tracing.
Segundo passo (refinar): renderiza, compara com o video e soma ao mapa so a diferenca. Assim o conjunto mapa + ray tracing fecha com o original.

    1) blender -b blend/vanguarda_mix_2004.blend -P ferramentas/recuperar_reflexos.py -- amostrar TRAB [q_ini q_fim]
    2) python3 ferramentas/recuperar_reflexos.py mapas ORIGINAL.mp4 TRAB                 (numpy + opencv-python + ffmpeg)
    3) blender -b -P ferramentas/recuperar_reflexos.py -- exr TRAB texturas
    4) renderizar os quadros 1 a 182 em 960 de largura (scripts/vm_render.py) e rodar
       python3 ferramentas/recuperar_reflexos.py refinar ORIGINAL.mp4 TRAB PASTA_DO_RENDER       e de novo o passo 3
As etapas 1 e 3 tambem rodam com o modulo bpy:  python ferramentas/recuperar_reflexos.py --blend arquivo.blend amostrar TRAB
"""
import sys, os, json, time, glob
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FH, FV, CX, CY = 1159.0000011261573, 1175.215893705505, 491.95563603013096, 360.3636230757515; ULT = 182
LETRAS = ['V', 'A1', 'N', 'G', 'U', 'A2', 'R', 'D', 'A3', 'M', 'I', 'X']
PRETO = np.array([7., 11.7, 7.2], np.float32)          # preto da captura (R, G, B). O verde tem +5 niveis em TODOS os tons (medido na prata): por isso se subtrai, nao se multiplica


# ------------------------------------------------------------------ 1) amostras (dentro do Blender)
def amostrar(trab, a, b):
    import bpy
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; sc.frame_set(1); dg = bpy.context.evaluated_depsgraph_get(); G = []; os.makedirs(trab, exist_ok=True); t0 = time.time()
    for L in LETRAS:
        ob = bpy.data.objects[L]; me = ob.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); Lp = np.empty_like(T); me.loop_triangles.foreach_get('loops', Lp)
        mt = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('material_index', mt); cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); G.append((ob, v.reshape(-1, 3).astype(float), T.reshape(-1, 3), cn.reshape(-1, 3)[Lp].reshape(-1, 3, 3), mt)); ob.evaluated_get(dg).to_mesh_clear()
    own = np.concatenate([np.full(len(g[2]), i) for i, g in enumerate(G)]); mat = np.concatenate([g[4] for g in G]); st = 2; X, Y = np.meshgrid(np.arange(0, 960, st), np.arange(0, 720, st)); D = np.stack([(X + .5 - CX) / FH, -(Y + .5 - CY) / FV, -np.ones(X.shape)], -1); D /= np.linalg.norm(D, axis=2)[:, :, None]; out = []
    for f in range(a, b + 1):
        sc.frame_set(f); V = []; T = []; NC = []; o = 0
        for ob, v, t, cn, mt in G: M = np.array(ob.matrix_world); V.append(v @ M[:3, :3].T + M[:3, 3]); T.append(t + o); o += len(v); NC.append(cn @ np.linalg.inv(M[:3, :3]))
        V = np.vstack(V); T = np.vstack(T); NC = np.concatenate(NC); tree = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True); C = np.array(sc.camera.matrix_world); org = C[:3, 3]; d = (D @ C[:3, :3].T); H, W = X.shape; idx = np.full(H * W, -1); P = np.zeros((H * W, 3)); fl = d.reshape(-1, 3).tolist(); og = org.tolist(); rc = tree.ray_cast
        for q in range(H * W):
            r = rc(og, fl[q])
            if r[2] is not None: idx[q] = r[2]; P[q] = r[0]
        ok = idx >= 0; i = idx[ok]; tri = V[T[i]]; e0, e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], P[ok] - tri[:, 0]; d00, d01, d11, d20, d21 = [(x * y).sum(1) for x, y in ((e0, e0), (e0, e1), (e1, e1), (e2, e0), (e2, e1))]; dn = d00 * d11 - d01 * d01 + 1e-30; bv = (d11 * d20 - d01 * d21) / dn; bw = (d00 * d21 - d01 * d20) / dn
        n = NC[i, 0] * (1 - bv - bw)[:, None] + NC[i, 1] * bv[:, None] + NC[i, 2] * bw[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]; Nn = np.zeros((H * W, 3)); Nn[ok] = n; dd = d.reshape(-1, 3); s = (Nn * dd).sum(1); R = dd - 2 * s[:, None] * Nn; R = R.reshape(H, W, 3); lab = np.where(ok, own[idx] * 4 + mat[idx], -1).reshape(H, W)
        bom = lab >= 0; bom &= (lab % 4) != 2; bom &= (s < -.02).reshape(H, W)
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, 1), (1, -1), (-1, -1), (3, 0), (-3, 0), (0, 3), (0, -3)): bom &= np.roll(lab, (dy, dx), (0, 1)) == lab
        bom[:4] = bom[-3:] = False; bom[:, :12] = bom[:, -5:] = False; g = np.zeros((H, W))
        for ax in (0, 1): g = np.maximum(g, np.linalg.norm(np.roll(R, -1, ax) - np.roll(R, 1, ax), axis=2) / 2)
        q = np.flatnonzero(bom.ravel()); Pq, Nq, Rq = P[q], Nn[q], R.reshape(-1, 3)[q]; hit = np.full(len(q), -1, np.int8); po = (Pq + Nq * 2e-3).tolist(); rl = Rq.tolist()
        for j in range(len(q)):
            r = rc(po[j], rl[j])
            if r[2] is not None: hit[j] = own[r[2]]
        out.append(dict(f=np.full(len(q), f, np.int16), L=(lab.ravel()[q] // 4).astype(np.int8), lado=(lab.ravel()[q] % 4 == 1), x=X.ravel()[q].astype(np.int16), y=Y.ravel()[q].astype(np.int16), P=Pq.astype(np.float32), n=Nq.astype(np.float32), r=Rq.astype(np.float32), fp=np.degrees(g).ravel()[q].astype(np.float32), hit=hit))
    np.savez(os.path.join(trab, 'amostras_%03d.npz' % a), **{k: np.concatenate([o[k] for o in out]) for k in out[0]}); print('AMOSTRAS %d-%d: %d em %.0fs' % (a, b, sum(len(o['f']) for o in out), time.time() - t0), flush=True)


# ------------------------------------------------------------------ 2) mapas (python comum)
lin = lambda c: np.where(np.asarray(c) / 255 <= .04045, np.asarray(c) / 255 / 12.92, ((np.asarray(c) / 255 + .055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= .0031308, 12.92 * np.clip(x, 0, None), 1.055 * np.clip(x, 1e-9, None) ** (1 / 2.4) - .055) * 255
def neutro(x):
    """prata e cinza: tons quase sem cor viram cinza puro (tira o esverdeado e o ruido de cor da captura); reflexo colorido de verdade fica como esta"""
    y = (x * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True); s = np.ptp(x, axis=-1, keepdims=True) / (x.max(-1, keepdims=True) + .01); w = np.clip((s - .10) / .18, 0, 1); w = w * w * (3 - 2 * w); return y + (x - y) * w


W0, H0 = 256, 128; NIVEIS = ((.9, .9, .25, 0), (1.8, 1.8, .3, 1), (4, 3.6, .35, 2), (8, 7.5, .4, 3), (16, 15, .4, 3), (40, 32, .3, 3)); PASSO = (2.6, 5.5, 11., 1e9)          # (sigma no tempo, sigma no angulo em pixels de 1,4 grau, peso do nivel anterior, classe de amostra)
FINOS = {'ambiente_prata': ((512, 1.6, .5, .3), (1024, 1.3, .35, .15), (2048, 1.05, .25, .06)), 'mix_frente': ((512, 1.6, .5, .35), (1024, 1.1, .3, .12)), 'mix_lateral': ((512, 1.6, .5, .35), (1024, 1.1, .3, .12))}          # (largura do mapa, sigma em pixels, peso do nivel anterior, peso dos quadros vizinhos)
G = {}


def uv(v, w, h): return np.clip(((.5 - np.arctan2(v[:, 1], v[:, 0]) / (2 * np.pi)) * w).astype(np.int32), 0, w - 1), np.clip(((1 - np.arccos(np.clip(v[:, 2], -1, 1)) / np.pi) * h).astype(np.int32), 0, h - 1)


def borrar(a, s):
    import cv2
    p = min(int(3 * s) + 2, a.shape[1]); b = np.concatenate([a[:, -p:], a, a[:, :p]], 1); r = [cv2.GaussianBlur(b[..., k], (0, 0), float(s), borderType=cv2.BORDER_REPLICATE) for k in range(b.shape[2])] if b.ndim == 3 else cv2.GaussianBlur(b, (0, 0), float(s), borderType=cv2.BORDER_REPLICATE); return (np.dstack(r) if b.ndim == 3 else r)[:, p:-p]


def ampliar(e, w):
    import cv2
    k = w // e.shape[1]
    if k == 1: return e
    b = np.concatenate([e[:, -4:], e, e[:, :4]], 1); return cv2.resize(b, (b.shape[1] * k, b.shape[0] * k), interpolation=cv2.INTER_CUBIC)[:, 4 * k:-4 * k]


def grosso(f):
    t = np.arange(ULT + 1); on, br = G['on'], G['disparo']; fw = np.where(br == br[f], 1., np.where(on == on[f], .35, .06)); e = np.broadcast_to(G['media'], (H0, W0, len(G['media']))).astype(np.float32).copy()
    for st, sa, lam, c in reversed(NIVEIS): w = np.exp(-(t - f) ** 2 / (2 * st ** 2)) * (fw if st < 10 else 1); w[0] = 0; k = np.flatnonzero(w > 2e-3); wk = w[k].astype(np.float32); n = borrar(np.tensordot(wk, G['N'][c][k], 1), sa); d = borrar(np.tensordot(wk, G['W'][c][k], 1), sa); e = (n + lam * e) / (d + lam)[:, :, None]
    return e


def fino(f):
    e = G['E0'][f]; br = G['disparo']; fr = G['fr']
    for w, sig, lam, ts in G['finos']:
        h = w // 2; e = ampliar(e, w); e = e if G['sinal'] else np.maximum(e, 0); n = np.zeros((h * w, 3), np.float32); d = np.zeros(h * w, np.float32)
        for g in (f - 1, f, f + 1):
            p = 1. if g == f else ts * (1. if 1 <= g <= ULT and br[g] == br[f] else .25)
            if g < 1 or g > ULT or p < .02: continue
            t = slice(fr[g], fr[g + 1]); m = G['fp'][t] <= 2.2 * sig * 360 / w; u, v = uv(G['r'][t][m], w, h); b = v * w + u; x = G['v'][t][m]
            if len(b) == 0: continue
            c = np.bincount(b, minlength=h * w).astype(np.float32); ww = np.minimum(c, 3.) * p / np.maximum(c, 1); d += c * ww
            for q in range(3): n[:, q] += np.bincount(b, x[:, q], minlength=h * w).astype(np.float32) * ww
        e = (borrar(n.reshape(h, w, 3), sig) + lam * e) / (borrar(d.reshape(h, w), sig) + lam)[:, :, None]
    M = np.load(G['saida'], mmap_mode='r+'); M[f] = np.maximum(ampliar(np.asarray(G['base'][f], np.float32), G['finos'][-1][0]) + e, 0) if G['sinal'] else np.maximum(e, 0); return f


def construir(D, val, sel, nome, trab, cor=None, base=None, so_fino=False):
    """base=None: mapa novo. base=mapa: 'val' e a diferenca (com sinal) a somar nele"""
    from multiprocessing import Pool
    t0 = time.time(); s = np.flatnonzero(sel); s = s[np.argsort(D['f'][s], kind='stable')]; f = D['f'][s].astype(int); fp = D['fp'][s]; x = val[s].astype(np.float32); r = D['r'][s]; sinal = base is not None; finos = FINOS[nome]
    if so_fino: E0 = np.zeros((ULT + 1, H0, W0, 3), np.float32)
    else:
        u, v = uv(r, W0, H0); b = v * W0 + u; cz = np.zeros(len(s), bool) if cor is None else cor[s]; AN = AW = GN = GW = 0; NN = []; WW = []
        for c in range(4):              # niveis largos (>= 5 graus) nunca usam amostras coloridas: a cor nao pode vazar para direcoes que o video nao mostrou
            for cl in (0, 1):
                q = np.flatnonzero((fp <= PASSO[c]) & (fp > (PASSO[c - 1] if c else -1)) & (cz == bool(cl)))
                if len(q) == 0: continue
                st = np.searchsorted(f[q], np.arange(ULT + 2)); N = np.zeros((ULT + 1, H0, W0, 3), np.float32); W = np.zeros((ULT + 1, H0, W0), np.float32)
                for k in range(1, ULT + 1):
                    t = q[st[k]:st[k + 1]]
                    if len(t): n = np.bincount(b[t], minlength=H0 * W0); w = np.minimum(n, 5.); N[k] = np.stack([np.bincount(b[t], x[t, j], minlength=H0 * W0) / np.maximum(n, 1) * w for j in range(3)], 1).reshape(H0, W0, 3); W[k] = w.reshape(H0, W0)
                AN = AN + N; AW = AW + W
                if cl == 0: GN = GN + N; GW = GW + W
            NN.append(AN if c < 2 else GN); WW.append(AW if c < 2 else GW)
        G.update(N=NN, W=WW, media=np.zeros(3) if sinal else NN[-1].sum((0, 1, 2)) / WW[-1].sum())
        with Pool(4) as p: E0 = np.array([np.zeros((H0, W0, 3), np.float32)] + p.map(grosso, range(1, ULT + 1)))
    w = finos[-1][0]; saida = os.path.join(trab, nome + '_novo.npy'); np.lib.format.open_memmap(saida, 'w+', np.float16, (ULT + 1, w // 2, w, 3)).flush()
    G.update(E0=E0, finos=finos, sinal=sinal, base=base, saida=saida, r=r, v=x, fp=fp, fr=np.searchsorted(f, np.arange(ULT + 2)), N=None, W=None)
    with Pool(4) as p: p.map(fino, range(1, ULT + 1), chunksize=4)
    os.replace(saida, os.path.join(trab, nome + '.npy')); print('%-15s %8d amostras  %.0fs' % (nome, len(s), time.time() - t0), flush=True)


def bilinear(im, x, y):
    x = np.clip(x, 0, im.shape[1] - 1.001); y = np.clip(y, 0, im.shape[0] - 1.001); i, j = x.astype(int), y.astype(int); a, b = (x - i)[:, None].astype(np.float32), (y - j)[:, None].astype(np.float32); f = im.astype(np.float32); return (f[j, i] * (1 - a) + f[j, i + 1] * a) * (1 - b) + (f[j + 1, i] * (1 - a) + f[j + 1, i + 1] * a) * b


def ler(E, D, s):
    """valor do mapa na direcao de cada amostra s"""
    h, w = E.shape[1:3]; out = np.zeros((len(s), 3), np.float32); f = D['f'][s].astype(int); o = np.argsort(f, kind='stable'); st = np.searchsorted(f[o], np.arange(ULT + 2))
    for k in range(1, ULT + 1):
        q = o[st[k]:st[k + 1]]
        if len(q): u, v = uv(D['r'][s[q]], w, h); out[q] = E[k][v, u]
    return out


def nota(nome, V, R):
    a, b = srgb(np.maximum(V, 0)), srgb(np.maximum(R, 0)); print('%-34s erro mediano %.1f niveis   R2 %.3f' % (nome, np.median(np.abs(a - b)), 1 - ((a - b) ** 2).mean() / a.var()), flush=True)


def carregar(video, trab):
    import cv2, subprocess
    A = [np.load(a) for a in sorted(glob.glob(os.path.join(trab, 'amostras_*.npz')))]; D = {k: np.concatenate([a[k] for a in A]) for k in A[0].files}; raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-frames:v', str(ULT), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '960x720', '-'], stdout=subprocess.PIPE, check=True).stdout; FR = np.frombuffer(raw, np.uint8).reshape(ULT, 720, 960, 3); f = D['f'].astype(int); c = np.zeros((len(f), 3), np.float32)
    for k in range(1, ULT + 1): q = np.flatnonzero(f == k); im = cv2.GaussianBlur(FR[k - 1], (0, 0), .8); c[q] = im[D['y'][q], D['x'][q]][:, ::-1]
    J = json.load(open(os.path.join(RAIZ, 'dados', 'flash.json'), encoding='utf-8')); I = np.zeros(ULT + 2); PF = np.full((ULT + 2, 3), np.nan); br = np.zeros(ULT + 1, int)
    for d in J['disparos']:
        for k in range(d['inicio'], d['fim'] + 1): t = 0 if d['fim'] == d['inicio'] else (k - d['inicio']) / (d['fim'] - d['inicio']); p = np.array(d['pos_inicio']) * (1 - t) + np.array(d['pos_fim']) * t; I[k] = d['intensidade'][k - d['inicio']]; PF[k] = p[0], -p[2], p[1]
    ini = {d['inicio'] for d in J['disparos']} | {d['fim'] + 1 for d in J['disparos']}
    for k in range(1, ULT + 1): br[k] = br[k - 1] + (k in ini)
    G.update(on=(I[:ULT + 1] > 0).astype(int), disparo=br); cc = np.clip((c - PRETO) * (255 / (255 - PRETO)), 0, 255); V = lin(cc).astype(np.float32); pr = D['L'] < 9; V[pr] = neutro(V[pr]); return D, cc, V, I, PF


def mapas(video, trab):
    import cv2
    D, c, V, I, PF = carregar(video, trab); f = D['f'].astype(int); L = D['L'].astype(int); lado = D['lado']; hit = D['hit']; sat = c.max(1) - c.min(1); pr = L < 9; RGB = V.copy()
    q = np.flatnonzero(pr & (I[f] > 0)); l = PF[f[q]] - D['P'][q]; dd = np.linalg.norm(l, axis=1); fl = .02 * I[f[q]] * np.maximum((D['n'][q] * l).sum(1) / dd, 0) / (dd ** 2 + .06); m = RGB[q].mean(1); RGB[q] *= np.maximum(1 - fl / np.maximum(m, 1e-4), .4)[:, None].astype(np.float32)      # o flash e uma luz de verdade no render: tira a parte dele
    u, v = uv(D['r'], W0, H0); b = v * W0 + u; ruim = np.zeros(len(L), bool); K = np.ones((9, 9), np.uint8)
    for k in range(1, ULT + 1):
        q = np.flatnonzero((f == k) & pr)
        for l in range(9):
            t = q[L[q] == l]; h = t[hit[t] >= 9]
            if len(h): g = np.zeros(H0 * W0, np.uint8); g[b[h]] = 1; g = cv2.dilate(g.reshape(H0, W0), K).ravel(); ruim[t] = (hit[t] >= 9) | ((g[b[t]] > 0) & (sat[t] > 26))
    cr = c / np.maximum(c.sum(1), 30)[:, None]; cls = lado.astype(int); med = np.full((ULT + 1, 2, 3), np.nan)
    for k in range(1, ULT + 1):
        for j in (0, 1):
            t = ~pr & (cls == j) & (np.abs(f - k) <= 3)
            if t.sum() > 200: med[k, j] = np.median(cr[t], 0)
    a, z = (np.linalg.norm(cr - med[f, w], axis=1) for w in (cls, 1 - cls)); bom = ~pr & ~((z < a) & (a > .09) & (f <= 62))
    for nm, s, cz in (('ambiente_prata', pr & (hit < 0) & ~ruim, sat > 30), ('mix_frente', bom & ~lado, None), ('mix_lateral', bom & lado, None)):
        construir(D, RGB, s, nm, trab, cz); i = np.flatnonzero(s)[::7]; nota(nm + ' (mapa x video)', RGB[i], ler(np.load(os.path.join(trab, nm + '.npy'), mmap_mode='r'), D, i))


def refinar(video, trab, pasta, voltas=2):
    """analise por sintese: soma aos mapas a diferenca (video - render), direcao por direcao"""
    import cv2
    D, c, V, I, PF = carregar(video, trab); f = D['f'].astype(int); L = D['L'].astype(int); lado = D['lado']; pr = L < 9; R = np.full((len(f), 3), np.nan, np.float32); K = FV / FH; o = np.argsort(f, kind='stable'); st = np.searchsorted(f[o], np.arange(ULT + 2))
    for k in range(1, ULT + 1):
        a = os.path.join(pasta, 'q%04d.png' % k); q = o[st[k]:st[k + 1]]
        if not os.path.exists(a) or len(q) == 0: continue
        im = cv2.GaussianBlur(cv2.imread(a), (0, 0), .5); s = im.shape[0] / 720; R[q] = lin(bilinear(im, ((D['x'][q] + .5 - CX) * K + 640) * s - .5, (D['y'][q] + .5 - CY + 360) * s - .5)[:, ::-1])
    ok = np.isfinite(R[:, 0]); R = np.nan_to_num(R)
    for nm, s, ganho in (('ambiente_prata', pr & ok, .90), ('mix_frente', ~pr & ~lado & ok, .92), ('mix_lateral', ~pr & lado & ok, .92)):
        i = np.flatnonzero(s); nota(nm + ' render atual x video', V[i], R[i])
        for v in range(voltas):
            E = np.load(os.path.join(trab, nm + '.npy'), mmap_mode='r'); antes = ler(E, D, i); rho = np.zeros((len(f), 3), np.float32); rho[i] = np.clip((V[i] - R[i]) / ganho, -.6, .9); cz = np.ptp(rho, axis=1) > .05
            construir(D, rho, s, nm, trab, cz if nm == 'ambiente_prata' else None, base=E, so_fino=v > 0); R[i] += ganho * (ler(np.load(os.path.join(trab, nm + '.npy'), mmap_mode='r'), D, i) - antes); nota(nm + ' previsto, volta %d' % (v + 1), V[i], R[i])


# ------------------------------------------------------------------ 3) EXR (dentro do Blender)
def sem_azul(x, f):
    """quadros 22 a 124: o MIX so tem vermelho, laranja, amarelo e verde, entao nao existe azul para refletir. O azul que sobra no mapa da prata e a compensacao
    de um reflexo amarelo visto por uma letra; outra letra, olhando para a mesma direcao de outro lugar, mostrava so a mancha azul. Vira cinza de mesma luz."""
    p = min(max((f - 18) / 4, 0), 1) * min(max((128 - f) / 4, 0), 1)
    if p == 0: return x
    s = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1); mx, mn, R, B = x.max(-1), x.min(-1), x[..., 0], x[..., 2]; w = s((B - mn) / (mx - mn + 1e-4), .35, .7) * s((mx - mn) / (mx + .003), .08, .25)
    if f < 40: w = w * s(B / (R + 1e-3), 1., 1.3)          # ate o quadro 40 ainda ha rosa e magenta no MIX
    y = (x * np.array([.2126, .7152, .0722], np.float32)).sum(-1, keepdims=True); return x + (y - x) * (w * p)[..., None]


def exr(trab, destino, a=1, b=ULT, nomes=('ambiente_prata', 'mix_frente', 'mix_lateral'), qualidade=60):
    import bpy
    sc = bpy.context.scene; s = sc.render.image_settings; s.file_format = 'OPEN_EXR'; s.color_mode = 'RGB'; s.color_depth = '16'; s.exr_codec = 'DWAA'; s.quality = qualidade
    for nm in nomes:
        A = np.load(os.path.join(trab, nm + '.npy'), mmap_mode='r'); H, W = A.shape[1:3]; im = bpy.data.images.new(nm, W, H, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; px = np.ones((H, W, 4), np.float32); os.makedirs(os.path.join(destino, nm), exist_ok=True)
        for f in range(a, b + 1): px[:, :, :3] = sem_azul(neutro(A[f].astype(np.float32)), f) if nm == 'ambiente_prata' else A[f]; im.pixels.foreach_set(px.ravel()); im.update(); im.save_render(os.path.join(destino, nm, '%s_%04d.exr' % (nm, f)), scene=sc)
        print('EXR', nm, a, b, 'ok', flush=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == '--blend': import bpy; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); a = a[2:]
    n = [int(x) for x in a[2:4]] if a[0] == 'amostrar' else [int(x) for x in a[3:5]] if a[0] == 'exr' else []
    if a[0] == 'amostrar': amostrar(a[1], *(n or (1, ULT)))
    elif a[0] == 'mapas': mapas(a[1], a[2])
    elif a[0] == 'refinar': refinar(a[1], a[2], a[3])
    elif a[0] == 'exr': exr(a[1], a[2], *(n or (1, ULT)), *([a[5:]] if len(a) > 5 else []))
