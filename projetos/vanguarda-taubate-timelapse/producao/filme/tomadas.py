"""As tomadas do filme: relógio, nuvens, câmera, transições e letreiros de cada cena."""
import json
import math
import os
import numpy as np
import cv2
from scipy.interpolate import PchipInterpolator
from . import motor as M, ceu as Ceu, noite as N, trans as X, titulos as T
from .placa import Placa
from .plano import DATAS

FPS = 24
PLACAS = os.path.join(M.BUILD, 'placas')
DADOS = os.path.join(M.AQUI, '..', 'dados')
suave = lambda t: (lambda q: q * q * (3 - 2 * q))(float(np.clip(t, 0, 1)))
passo = lambda t, a, b: suave((t - a) / (b - a))
AMAREL = np.array([1.0, .62, .30])

# intensidade das luzes da noite por época (multiplica os grupos das placas)
NOITE = {
    1980: dict(casas=1 / 480),
    1988: dict(poste=1 / 50, sede=1 / 80, torre=1 / 130, baliza=.14, baliza2=.14, casas=1 / 60),
    1998: dict(poste=1 / 64, sede=1 / 85, torre=1 / 120, baliza=.14, baliza2=.14, casas=1 / 60),
    2003: dict(poste=1 / 74, sede=1 / 82, torre=1 / 100, baliza=.14, baliza2=.14, casas=1 / 60),
    2011: dict(poste=1 / 74, sede=1 / 90, torre=1 / 110, baliza=.14, baliza2=.14, casas=1 / 60),
    2026: dict(poste=1 / 80, baliza=.14, baliza2=.14, casas=1 / 75),
}
POLUI = {1980: .25, 1988: .5, 1998: .9, 2003: 1.1, 2011: 1.25, 2026: 1.5}


class Palco:
    """uma câmera com as placas de uma ou mais épocas."""

    def __init__(self, *nomes, esc_ceu=.70, trafego=0.0, cidade=True):
        self.P = {n: Placa(os.path.join(PLACAS, n)) for n in nomes}
        self.nomes = nomes
        p0 = self.P[nomes[0]]
        c = p0.cj
        self.cam = M.Camera(c['pos'], c['alvo'], c['lente'], c['res'])
        self.fundo = M.Fundo(self.cam, esc_ceu, np.minimum.reduce([p.alfa for p in self.P.values()]))
        self.ano = {n: int(''.join(ch for ch in n if ch.isdigit())) for n in nomes}
        self.cid = {n: N.Cidade(self.cam, self.P[n], self.ano[n]) for n in nomes} if cidade else {}
        for n, p in self.P.items():                                 # luz do letreiro: as letras brilham e a chapa preta continua preta
            if self.ano[n] in (2003, 2011) and 'sede' in p.grupos:
                x, y, z = np.moveaxis(p.pos, -1, 0)
                k = np.where((p.idx == 6) & (z > 2.6) & (z < 4.9) & (y < -3.2), .26, 1.0).astype(np.float32)
                p.G[p.grupos.index('sede')] *= cv2.GaussianBlur(k, (0, 0), .7)[..., None]
        self.empresta = self._empresta() if len(nomes) > 1 else {}
        self.troca = None
        self.traf = N.Trafego(self.cam, p0, trafego, amarelo=0 if max(self.ano.values()) >= 2026 else 1) if trafego else None
        v = np.maximum.reduce([np.isin(p.idx, (8, 15)).astype(np.float32) * np.clip(1.6 - p.dist / 220, .25, 1) for p in self.P.values()])
        self.veg = cv2.GaussianBlur(v, (0, 0), 1.5)
        self.lamp = {int(k): np.array(v) for k, v in json.load(open(os.path.join(DADOS, 'lampadas.json'))).items()}
        self.vidro = {n: self._vidros(n) for n in nomes}
        h, w = self.cam.H, self.cam.W
        self.gx, self.gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        self.D6 = self.cam.raios(w // 6, h // 6)
        self.hora, self._sm = None, {}                              # hora(i): relógio da tomada, para a sombra das nuvens olhar os quadros vizinhos

    def _lampada(self, n):
        a = self.ano[n]
        return np.array(N.LED if a >= 2026 else N.SOD if a >= 1998 else N.MERC, np.float32)

    def _mesma(self, A, B):
        """onde a superfície é a mesma nas duas épocas (0 a 1), e a razão entre as cores dela."""
        chao = np.isin(A.idx, (7, 8)) & np.isin(B.idx, (7, 8))      # capim alto e o chão atrás dele: mesma luz, mesmo a alguns metros um do outro
        mesma = np.clip(1.5 - np.abs(A.dist - B.dist) / (.3 + .015 * A.dist + 5.0 * chao), 0, 1) * A.alfa * B.alfa
        return mesma[..., None], np.clip(np.maximum(A.albedo, .02) / np.maximum(B.albedo, .02), .25, 4)

    def troca_lampadas(self):
        """luz dos postes de cada época vista na outra, para a rua inteira trocar de lâmpada de um dia para o outro.
        Sem isso, a cor da noite mudaria aos pedaços, junto com a sujeira de cada parede."""
        A, B = (self.P[n] for n in self.nomes[:2])
        a, b = (P.G[P.grupos.index('poste')] for P in (A, B))
        ca, cb = (self._lampada(n) for n in self.nomes[:2])
        m, cor = self._mesma(A, B)
        self.troca = (b * cor * m + a * np.clip(cb / ca, .2, 5) * (1 - m)).astype(np.float32), (a / cor * m + b * np.clip(ca / cb, .2, 5) * (1 - m)).astype(np.float32)

    def _empresta(self):
        """luzes da noite que só a época nova tem, levadas à época antiga onde a superfície é a mesma.
        Sem isso, na troca, cada tufo de mato e pedaço de muro acenderia no instante em que o material dele muda."""
        A, B = (self.P[n] for n in self.nomes[:2])
        falta = [g for g in B.grupos if g in NOITE[self.ano[self.nomes[1]]] and g not in A.grupos and not g.startswith(('baliza', 'casas'))]
        if not falta:
            return {}
        m, cor = self._mesma(A, B)
        return {g: (B.G[B.grupos.index(g)] * cor * m).astype(np.float32) for g in falta}

    def _vidros(self, n):
        """vidro das luminárias visto de baixo: (recorte, máscara, centro, raio em pixels) de cada uma."""
        P, cam, s = self.P[n], self.cam, []
        L = self.lamp.get(self.ano[n])
        if L is None:
            return s
        x, y, z = cam.proj(L)
        for q, a, b, c in zip(L, x, y, z):
            if c < 2 or c > 170 or q[2] < cam.pos[2]:
                continue
            r = int(cam.f * .55 / c) + 5
            ys, xs = slice(max(0, int(b) - r), max(0, int(b) + r)), slice(max(0, int(a) - r), max(0, int(a) + r))
            d = P.pos[ys, xs] - q
            m = ((P.idx[ys, xs] == 9) & (np.hypot(d[..., 0], d[..., 1]) < .25) & (np.abs(d[..., 2] - .04) < .09)).astype(np.float32)
            if m.sum() >= 2:
                yy, xx = np.nonzero(m)
                s.append((ys, xs, cv2.GaussianBlur(m, (0, 0), .7)[..., None], (xs.start + xx.mean() + .5, ys.start + yy.mean() + .5), math.sqrt(m.sum() / math.pi)))
        return s

    def _sombra(self, A, i, dia, az, el, nuv):
        """sombra das nuvens no chão, média dos quadros vizinhos: com o sol baixo ela anda quilômetros por quadro, e sem a média o chão piscaria."""
        P = self.P[A]
        if self.hora is None or nuv is None or el <= 0:
            return M.sombra_nuvens(P, az, el, nuv)
        bx, by = nuv.get('bx', 0), nuv.get('by', 0)

        def sol(j):
            return [float(q) for q in M.posicao_sol(*dia, self.hora(j))[:2]]

        def pe(j):                                                   # onde o raio de sol cruza a camada de nuvens (km)
            a, e = sol(j)
            v = M.dir_local(a, max(e, 2.0))
            return v[:2] / v[2] * 1.5 + np.array([bx, by]) * j
        n = int(np.clip(round(4 + 3 * float(np.hypot(*(pe(i + 1) - pe(i - 1)))) / 2), 4, 10))
        s, t = 0.0, 0.0
        for j in range(i - n, i + n + 1):
            if (A, j) not in self._sm:
                a, e = sol(j)
                self._sm[A, j] = M.mapa_sombra(P, a, e, dict(nuv, vx=nuv['vx'] + bx * (j - i), vy=nuv['vy'] + by * (j - i))) if e > 0 else None
            q = self._sm[A, j]
            if q is not None:
                w = math.cos(math.pi * (j - i) / (2 * (n + 1))) ** 2
                s, t = s + q * w, t + w
        for k in [k for k in self._sm if abs(k[1] - i) > 24]:
            del self._sm[k]
        return M.amplia_sombra(P, s / t)

    def balanca(self, L, a, i, amp):
        """folhas nunca param: deslocamento aleatório a cada quadro, só na vegetação."""
        r = np.random.default_rng(1000 + i)
        h, w = a.shape
        q = [cv2.resize(r.normal(size=(h // 22, w // 22)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR) * self.veg * amp for _ in range(2)]
        k = dict(interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.remap(L, self.gx + q[0], self.gy + q[1], **k), cv2.remap(a, self.gx + q[0], self.gy + q[1], **k)

    def quadro(self, i, h, data='ago', ano=2003, nuv=None, tb=2.0, cob=None, luz=1.0, apaga=None, masc=None, sel=None, baliza=None, topo=1.0, vies=0.0,
               ar=17000.0, nev=None, vento=.8, ganho_nuv=1.0, escuro=False, brilho=.055, estrelas=1.0, sol=None, passos=100, acende=(-.8, -4.2), forca_sol=1.0, trafego=1.0, luar=0.0, giro_ceu=0.0, lamp=None, novas=None):
        """compõe um quadro HDR revelado (placa inteira, espaço de tela)."""
        cam, F = self.cam, self.fundo
        m, d = DATAS[data]
        az, el, lst = (float(q) for q in M.posicao_sol(ano, m, d, h))
        if sol:
            az, el = sol
        nuv = None if nuv is None else dict(Ceu.NUV, **nuv)
        cob = (np.clip(nuv['cob'] * 1.15, 0, .85) if nuv else 0) if cob is None else cob
        noi = float(np.clip((acende[0] - el) / (acende[0] - acende[1]), 0, 1))
        A = self.nomes[0]
        pas = [(A, 1.0)] if masc is None else [(A, None), (self.nomes[1], None)]
        anoB = self.ano[self.nomes[-1]] if masc is not None else self.ano[A]
        ev_e = 2.0 ** min(math.log2(M.exposicao(el)), 11.6)
        lamp = float(any('poste' in NOITE[self.ano[n]] for n, _ in pas) and not escuro) if lamp is None else lamp
        lampadas = lamp > .5
        if lamp > 0:                                                              # com luz artificial a exposição para antes
            a1 = math.log2(ev_e)
            ev_e = 2.0 ** (a1 * (1 - lamp) + lamp * -math.log2(2 ** -a1 + 2 ** -8.45))
        ev = ev_e * 2.0 ** vies
        pol = AMAREL * 1.5e-5 * POLUI[anoB] * float(np.clip((-el) / 7, 0, 1)) + (np.array([.55, .85, 1.55]) * 7.5e-5 * noi * lamp if lamp > 0 else 0)
        sh, shm = self._sombra(A, i, (ano, m, d), az, el, nuv)
        bal = baliza if baliza is not None else N.pisca(i)
        Ls, nts, poste = [], [], []
        for n, _ in pas:
            P = self.P[n]
            nt = None
            if noi > 0 and NOITE[self.ano[n]]:
                nt = {k: np.array([v] * 3) * noi * luz * (1.0 if not apaga else apaga.get(k, 1.0)) for k, v in NOITE[self.ano[n]].items()}
                for k in ('baliza', 'baliza2'):
                    if k in nt:
                        nt[k] = np.array([NOITE[self.ano[n]][k]] * 3) * bal * max(noi, .0)
            nts.append(nt)
            if self.troca and nt:
                poste.append(nt['poste'])
                if len(poste) - 1 == (0 if novas else 1):
                    nt = dict(nt, poste=nt['poste'] * 0)
            Ls.append(P.desonda(M.ilumina(P, az, el, tb, cob, nt, sh, shm, sel, pol, forca_sol, luar)))
        if self.troca and nts[0] and nts[-1]:                                     # as duas épocas sob as mesmas lâmpadas: as antigas (0) ou as novas (1)
            k = 0 if novas else 1
            Ls[k] += self.troca[k] * poste[1 - k].astype(np.float32)
        for g, E in self.empresta.items() if nts[-1] else ():
            Ls[0] += E * nts[-1][g].astype(np.float32)
        P = self.P[A]
        if masc is None:
            L, a, dist = Ls[0], P.alfa, P.dist
        else:
            Q = self.P[self.nomes[1]]
            L = np.empty_like(Ls[0])
            M._mistura(Ls[0], Ls[1], masc, L)
            a = P.alfa * (1 - masc) + Q.alfa * masc
            dist = np.where(masc > .5, Q.dist, P.dist)
        ex = np.zeros_like(L)
        if self.cid and noi > 0:
            c = self.cid[A].luz(i)
            if masc is not None:
                c = c * (1 - masc[..., None]) + self.cid[self.nomes[1]].luz(i) * masc[..., None]
            ex += c * noi * (1.0 if lampadas else .85)
        if self.traf and noi > .05 and trafego > 0:
            ex += self.traf.quadro(i, trafego) * noi
        L *= M.realce(el)
        if vento:
            L, a = self.balanca(L, a, i, vento)
        hz = F.horizonte(el, az, tb) * (1 - .25 * cob) + (pol * .95 + np.array([4.0e-6, 7.0e-6, 1.5e-5])).astype(np.float32)
        if cob > 0 and el > -4:
            g = hz.mean(1, keepdims=True)
            hz = hz * (1 - .35 * cob) + g * .35 * cob
        M._ar(L, a, dist, hz.astype(np.float32), np.array([.62, .82, 1.22]), float(ar))
        S, Tg, disco = F.desenha(az, el, nuv, tb=tb, lst=lst, estrelas=0, poluicao=pol, sem=i, passos=passos, ganho_nuv=ganho_nuv)
        if estrelas > 0 and el < -6:
            k = float(np.clip((-6.5 - el) / 7.5, 0, 1)) ** 1.4 * estrelas / ev
            e = F.est.desenha(cam.proj_dir, cam.W, cam.H, lst + giro_ceu) * 2.3 + F.est.fracas(cam.proj_dir, cam.W, cam.H, lst + giro_ceu) * 2.6
            mw = F.est.via_lactea(F.D, lst + giro_ceu) * .17
            mw = cv2.resize(mw.astype(np.float32) * np.clip(F.el / 14, 0, 1)[..., None].astype(np.float32), (cam.W, cam.H), interpolation=cv2.INTER_LINEAR)
            S += (e + mw) * k * Tg[..., None] ** 2
        a = np.minimum(a * 1.013, 1)                                              # parede com 99,8% de opacidade é parede: o resto deixaria o disco do sol aparecer através dela
        I = np.empty_like(L)
        M._compoe(L + ex / ev, a, S, I)
        if nev:
            I = self._neblina(I, a, dist, nev, az, el, tb, cob, pol, noi, anoB, ev, i, masc)
        if noi > 0 and lampadas:
            n = self.nomes[-1] if masc is not None and (masc.mean() > .5 if novas is None else novas) else A
            f = noi * luz * (1.0 if not apaga else apaga.get('poste', 1.0)) / ev
            cor = self._lampada(n)
            f0 = f
            for ys, xs, m, (x, y), r in self.vidro[n] if f > 0 else ():
                if novas is not None:                                             # a lâmpada só aparece onde a época dela já está na tela
                    v = float(masc[min(int(y), cam.H - 1), min(int(x), cam.W - 1)])
                    f = f0 * (v if novas else 1 - v)
                I[ys, xs] += m * (.25 + .75 * cor) * 16 * f
                for s, p in ((1.6, .30), (5.0, .085), (14.0, .020)):          # clarão em volta do vidro
                    M.ponto(I, x, y, cor * p * f * 2 * math.pi * (r * s + 1.5) ** 2, r * s + 1.5)
                M.estrela(I, x, y, cor * .55 * f, comp=20 + 5.0 * r, pontas=8, ang=.32, esp=.75 + r * .015)
        if bal > 0 and noi > 0 and anoB >= 1988 and topo > 0:
            v = topo if np.isscalar(topo) else 1.0
            I += N.luz_balizas(cam, P, bal * noi * .020 * v, nev=1.0 if nev else 0.0) / ev * 1.0
        if disco and el > -.5:
            x, y, c = disco
            r = int(cam.f * math.radians(.35)) + 1
            xa, ya = int(np.clip(x, 0, cam.W - 1)), int(np.clip(y, 0, cam.H - 1))
            vis = float((1 - a[max(0, ya - r):ya + r + 1, max(0, xa - r):xa + r + 1]).mean())
            if vis > .02:
                M.estrela(I, x, y, c * 6 * vis / ev, comp=190, pontas=14, ang=.21, esp=1.5)
        I *= M.branco(el)
        I = M.brilho(I, ev, brilho)
        return np.clip(M.revela(I, ev), 0, 1), dict(az=az, el=el, noi=noi, ev=ev)

    def _neblina(self, I, a, dist, nev, az, el, tb, cob, pol, noi, ano, ev, i, masc=None):
        """neblina rasteira iluminada pelo céu, pelo sol e pelas lâmpadas."""
        cam = self.cam
        h, w = cam.H // 4, cam.W // 4
        q = Ceu.neblina_fatias(cam.pos, self.D6, nev['ro'], nev.get('z0', -4.0), nev.get('H', 22.0), nev.get('esc', 380.0), nev.get('vx', 0), nev.get('vy', 0), nev.get('evo', 0), nev.get('contraste', .7), sem=i)
        q = np.ascontiguousarray(np.stack([cv2.GaussianBlur(q[..., k], (0, 0), .9) for k in range(q.shape[-1])], -1))
        t = np.empty(dist.shape, np.float32)
        d = self.P[self.nomes[0]].camadas()
        if masc is not None:
            d = [np.where(masc > .5, y, x) for x, y in zip(d, self.P[self.nomes[1]].camadas())]
        M.fatia_neblina(q, Ceu.FATIAS, *d, np.ascontiguousarray(a, np.float32), t)
        t = t[..., None]
        lob = M.atm(tb).lobos(el, az)
        E = M.sol_alto(max(el, -1.5), 900.0, tb) * max(0.0, math.sin(math.radians(max(el, 0))) + .03)
        amb = lob[0] + (lob[1] + lob[2]) * .30 + (.10 + .30 * cob) * E + pol * .8 + np.array([1.2e-5, 1.6e-5, 2.4e-5]) * noi
        s = M.dir_local(az, el)
        c = (cam.raios(w, h) @ s.astype(np.float32))
        fase = cv2.resize((.09 + .55 * np.clip(c, 0, 1) ** 12).astype(np.float32), (cam.W, cam.H))[..., None]
        cor = (amb + M.atm(tb).sol(el) * fase * (1 - .75 * cob)).astype(np.float32)
        I = I * t + cor * (1 - t)
        if noi > 0 and ano in self.lamp:                       # halos das lâmpadas dentro da neblina
            tom = np.array(N.LED if ano >= 2026 else N.SOD)
            L = self.lamp[ano]
            x, y, z = cam.proj(L)
            dd = np.linalg.norm(L - cam.pos, axis=1)
            g = np.zeros((h, w, 3), np.float32)
            for k in np.where((z > 1) & (dd < 160))[0]:
                xi, yi = int(np.clip(x[k], 0, cam.W - 1)), int(np.clip(y[k], 0, cam.H - 1))
                if dist[yi, xi] > dd[k] - 1.5 or a[yi, xi] < .5:
                    r = cam.f / dd[k] / 4
                    for s_, p in ((.5, 1.0), (1.6, 1.1), (4.5, .9)):
                        M.ponto(g, x[k] / 4, y[k] / 4, tom * p * 2 * math.pi * (r * s_) ** 2 * .42 / (1 + s_ * 2.2), r * s_)
            I += cv2.resize(g, (cam.W, cam.H), interpolation=cv2.INTER_CUBIC) * nev.get('halo', 1.0) * noi / ev * float(1 - np.exp(-nev['ro'] * 90))
        return I.astype(np.float32)


# ------------------------------------------------------------------ acabamento
_graos = None


def enquadra(x, cx=.5, cy=.5, zoom=1.0, w=1920, h=1080, borda=4):
    """recorta/aproxima a placa: zoom 1 = largura inteira.
    Perto do fim da placa a câmera desacelera (borda = quão tarde) em vez de parar de repente."""
    H, W = x.shape[:2]
    e = max(w / W * zoom, h / H)
    folga = lambda c, m: float(.5 + (c - .5) / (1 + (abs(c - .5) / max(.5 - m, 1e-6)) ** borda) ** (1 / borda))
    cx, cy = folga(cx, w / (2 * W * e)), folga(cy, h / (2 * H * e))
    M_ = np.float32([[e, 0, w / 2 - cx * W * e], [0, e, h / 2 - cy * H * e]])
    if e < .80:
        x = cv2.GaussianBlur(x, (0, 0), .35 / e)
    return np.clip(cv2.warpAffine(x, M_, (w, h), flags=cv2.INTER_CUBIC if e > .97 else cv2.INTER_LINEAR if e < .6 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)


PELICULA = {   # (sombras rgb, altas rgb, saturação, contraste)
    1980: ((.020, .012, .004), (1.0, .985, .930), .93, .97),
    1988: ((.014, .010, .006), (1.0, .990, .950), .96, .98),
    1998: ((.004, .008, .010), (1.0, 1.0, .985), 1.0, 1.0),
    2003: ((0, 0, 0), (1.0, 1.0, 1.0), 1.06, 1.02),
    2011: ((0, 0, 0), (1.0, 1.0, 1.0), 1.03, 1.02),
    2026: ((.004, .008, .012), (.975, .995, 1.0), .84, .98),
}


# curva final (entrada -> saída): pretos um pouco mais fundos e brancos perto do máximo, sem estourar
_CURVA = PchipInterpolator([0, .10, .30, .55, .80, .92, 1], [0, .085, .285, .575, .885, .972, 1])(np.linspace(0, 1, 4097)).astype(np.float32)


def curva(x):
    """contraste final, parte por canal e parte só na luminância para a cor não saturar demais."""
    y = np.clip(x @ np.array([.2126, .7152, .0722], np.float32), 0, 1)
    r = _CURVA[(y * 4096).astype(np.int32)] / np.maximum(y, 1e-3)
    return .6 * _CURVA[(x * 4096).astype(np.int32)] + .4 * x * r[..., None]


def acaba(x, i, ano=2003, anoB=None, mix=0.0, grao=.010, vinheta=.20):
    """cor de época, vinheta e grão."""
    global _graos
    a, b = PELICULA[ano], PELICULA[anoB or ano]
    lo, hi = (np.array(a[k]) * (1 - mix) + np.array(b[k]) * mix for k in (0, 1))
    sat, con = (a[k] * (1 - mix) + b[k] * mix for k in (2, 3))
    x = np.clip(x + .32 * (x - cv2.GaussianBlur(x, (0, 0), .9)), 0, 1)              # nitidez leve
    x = curva(x)
    y = x @ np.array([.2126, .7152, .0722], np.float32)
    x = y[..., None] + (x - y[..., None]) * sat
    x = (x - .42) * con + .42
    x = lo + x * (hi - lo)
    h, w = x.shape[:2]
    if _graos is None or _graos[0].shape[:2] != (h, w):
        r = np.random.default_rng(77)
        _graos = []
        for _ in range(6):
            g = cv2.GaussianBlur(r.normal(size=(h, w)).astype(np.float32), (0, 0), .62)
            _graos.append(g / g.std())
        yy, xx = np.mgrid[0:h, 0:w]
        q = ((xx / w - .5) / .5) ** 2 * .62 + ((yy / h - .5) / .5) ** 2 * .46
        _graos.append((q ** 1.35).astype(np.float32))
    x = x * (1 - vinheta * _graos[6])[..., None]
    g = np.roll(_graos[i % 6], (i * 131 % h, i * 277 % w), (0, 1))
    x = x + (g * grao * (.35 + .65 * np.clip(1 - np.abs(y * 2 - .7), 0, 1)))[..., None]
    return np.clip(x, 0, 1).astype(np.float32)
