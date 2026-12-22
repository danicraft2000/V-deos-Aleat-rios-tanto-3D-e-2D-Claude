"""Roteiro do filme em código. Cada tomada devolve o quadro i (1920x1080, 0..1).

Tudo cai na grade da música: 90 BPM a 24 q/s = 16 quadros por batida; cortes, amanheceres e apagões caem na batida.

uso: python -m filme.roteiro previa <tomada> <n|0> <saida.jpg> [quadros,...]   folha com n quadros
     python -m filme.roteiro rende  <tomada> [parte/total]                      grava build/quadros/<tomada>/#####.jpg
     python -m filme.roteiro lista
"""
import math
import os
import sys
import time
import numpy as np
import cv2
from scipy.interpolate import PchipInterpolator
from . import tomadas as Q, titulos as T, trans as X, motor as M, ceu as Ceu, noite as N
from .tomadas import suave, passo

QUADROS = os.path.join(M.BUILD, 'quadros')
ID = X.ID
BAT = 16                                                       # quadros por batida


def curva(*pts):
    a = np.array(pts, float)
    f = PchipInterpolator(a[:, 0], a[:, 1])
    return lambda i: float(f(np.clip(i, a[0, 0], a[-1, 0])))


def janela(i, a, b, ent=14, sai=14):
    """opacidade de um letreiro que entra em a e sai em b."""
    return min(passo(i, a, a + ent), 1 - passo(i, b - sai, b))


def sopra(i, x, vx, y, vy):
    """nuvens levadas pelo vento: posição no quadro i (km) e velocidade (km por quadro), que dá o rastro de movimento."""
    return dict(vx=x + vx * i, vy=y + vy * i, bx=vx, by=vy)


class Dias:
    """relógio acelerado: nós (quadro, dia, hora) ligados sem tranco; cada dia tem uma noite curta."""

    def __init__(self, nos, manha=5.9, tarde=18.4, noite=.22):
        self.manha, self.tarde, self.noite = manha, tarde, noite
        n = int(nos[-1][0]) + 1
        self.f = PchipInterpolator([q[0] for q in nos], [q[1] + self._fase(q[2]) for q in nos])(np.arange(n))
        self.v = np.gradient(self.f)

    def _fase(self, h):
        return (h - self.manha) / (self.tarde - self.manha) * (1 - self.noite) if h <= self.tarde else (1 - self.noite) + (h - self.tarde) / (24 - self.tarde + self.manha) * self.noite

    def _f(self, i):
        return float(self.f[int(np.clip(i, 0, len(self.f) - 1))])

    def __call__(self, i):
        f = self._f(i)
        d, q = math.floor(f), f - math.floor(f)
        if q < 1 - self.noite:
            h = self.manha + (self.tarde - self.manha) * q / (1 - self.noite)
        else:
            h = self.tarde + (24 - self.tarde + self.manha) * (q - 1 + self.noite) / self.noite
        return h - 24 if h >= 24 else h

    def nuvens(self, i, lo=.10, hi=.50, s=0, vel=8.0, dirv=(.45, 1.0), **k):
        """o tempo muda de um dia para o outro; as nuvens andam na velocidade do relógio (vel = km por dia)."""
        f = self._f(i)
        a, b = math.floor(f), f - math.floor(f)
        g = float(self.v[int(np.clip(i, 0, len(self.v) - 1))]) * vel
        r = lambda n: float(np.random.default_rng(int(n) * 7 + s + 1000).random())
        c = lo + (hi - lo) * (r(a) * (1 - suave(b)) + r(a + 1) * suave(b))
        return dict(cob=c, cirro=.35 + .5 * (r(a + 50) * (1 - suave(b)) + r(a + 51) * suave(b)), vx=f * vel * dirv[0] + s, vy=f * vel * dirv[1] + s * 2, bx=g * dirv[0], by=g * dirv[1], evo=f * .30, **k)


# ------------------------------------------------------------------ mapas de transição guardados em disco
def mapa(nome, PA, PB, *args, **k):
    f = os.path.join(M.BUILD, 'placas', f'mapa_{nome}.npz')
    fontes = [os.path.join(p.raiz, 'idx.npy') for p in (PA, PB)] + [X.__file__, __file__]       # placa refeita ou regra nova invalida o mapa guardado
    if os.path.exists(f) and os.path.getmtime(f) > max(map(os.path.getmtime, fontes)) and os.environ.get('REFAZ_MAPA') != '1':
        d = np.load(f)
        return d['t'].astype(np.float32), d['s'].astype(np.float32)
    t, s = X.chegada(PA, PB, *args, **k)
    tmp = f'{f}.{os.getpid()}.npz'
    np.savez(tmp, t=t.astype(np.float16), s=s.astype(np.float16))
    os.replace(tmp, f)
    return t, s


def aplica(mp, p):
    out = np.empty(mp[0].shape, np.float32)
    X.mascara(mp[0], mp[1], float(p), out)
    return out


class Tomada:
    n, data, ano = 96, 'ago', 2003

    def __init__(self):
        self.monta()
        if getattr(self, 'P', None):
            self.P.hora = self.hora

    def _pressa(self, i):
        """0 a 1: quanto os dias estão voando neste quadro (1 = um dia em 24 quadros ou menos)."""
        return passo(float(self.dias.v[int(np.clip(i, 0, self.n - 1))]), 1 / 60, 1 / 24)

    def clareia(self, i):
        """noites mais claras quando os dias voam: claro e escuro se alternam sem piscar."""
        return 1.2 * self._pressa(i) * passo(-self.sol(i)[1], 2, 9)

    def funde(self, i):
        """dias voando: o quadro soma um pouco dos vizinhos, como uma exposição longa, e o anoitecer fica suave."""
        c, w = self.__dict__.setdefault('_vizinhos', {}), .25 * self._pressa(i)

        def q(j):
            j = int(np.clip(j, 0, self.n - 1))
            if j not in c:
                c[j] = self._x(j)
            return c[j]
        for j in [j for j in c if j < i - 1]:
            del c[j]
        a = q(i - 1) if w > 0 else None
        x = q(i)
        if w > 0:
            x = x * (1 - 2 * w) + (a + q(i + 1)) * w
        c.pop(i - 1, None)
        return x

    @classmethod
    def sol(cls, i):
        """(azimute, elevação) no quadro i: usado também pela trilha sonora."""
        m, d = Q.DATAS[cls.data]
        return tuple(float(v) for v in M.posicao_sol(cls.ano, m, d, cls.hora(i))[:2])


class Abertura(Tomada):
    """1980: a noite estrelada dá lugar à manhã sobre a colina vazia."""
    n, ano = 256, 1980
    hora = staticmethod(curva((0, 4.30), (48, 5.25), (88, 5.95), (120, 6.42), (152, 7.05), (196, 8.9), (256, 13.0)))
    nuv = staticmethod(lambda i: dict(cob=-.34 + .48 * passo(i, 30, 130) + .08 * i / 256, cirro=.15 + .60 * passo(i, 40, 110), **sopra(i, -8.5, .05, -17.3, .085), evo=.0030 * i, base=1.5, topo=3.0))

    def monta(self):
        self.P = Q.Palco('W1980')

    def quadro(self, i):
        x, inf = self.P.quadro(i, self.hora(i), 'ago', 1980, self.nuv(i), tb=2.0, ar=21000, luar=3.4, giro_ceu=302.0)
        t = i / self.n
        x = Q.acaba(Q.enquadra(x, .5, .52 - .02 * t, 1.02 + .035 * suave(t)), i, 1980)
        o = janela(i, 20, 120, 26, 26)
        T.centro(x, [('ALTO DE SÃO PEDRO', 'barlow-condensed-300', 128, 430, 14, 1), ('Taubaté, São Paulo', 'jost-300', 44, 500, 3, 1)], o)
        T.fio(x, T.W / 2 - 260, 534, 520, passo(i, 32, 82), 4, o)
        T.texto(x, 'Projeto de fã · reconstituição imaginada', T.W / 2, 1000, 'jost-300', 27, op=.8 * o, esp=1.5, ancora='c')
        T.ano(x, 1980, 'A colina antes da TV', janela(i, 144, 280, 18, 1), passo(i, 160, 182), passo(i, 150, 180))
        return x * passo(i, 0, 16)


class Cresce(Tomada):
    """1980 -> 1988: dias e noites voam, casas brotam, a torre sobe."""
    n, ano = 224, 1984
    dias = Dias([(0, 0, 13.0), (32, 1, 5.9), (64, 2, 5.9), (96, 3, 5.9), (112, 4, 5.9), (128, 5, 5.9), (144, 6, 5.9), (160, 7, 5.9), (190, 7, 16.4), (224, 7, 18.9)])
    hora = staticmethod(lambda i: Cresce.dias(i))

    def monta(self):
        self.P = Q.Palco('W1980', 'W1988')
        A, B = (self.P.P[k] for k in ('W1980', 'W1988'))

        def esp(I, P, r, t):
            k = I == ID['torre']
            t[k] = .30 + .55 * np.clip((P[k, 2] - 1) / 68, 0, 1)
            for q, a in ((ID['sede'], .22), (ID['base'], .24), (ID['muros'], .30)):
                k = I == q
                t[k] = a + .04 * np.clip(P[k, 2], 0, 4) / 4 + .03 * r[k]
            k = I == ID['carros']
            t[k] = .9
            q = np.clip((P[:, 0] + 60) / 140, 0, 1)                # postes e fios vêm antes da sede: chegando depois, riscariam a parede branca com o pasto antigo
            for n, a in ((ID['postes'], .05), (ID['fios'], .08)):
                k = I == n
                t[k] = a + .11 * q[k]

        def sai(I, P, r, t):
            t[I == ID['bosque']] = .12 + .6 * X.tufo(P[I == ID['bosque']], 9.0, .1)
        muda = lambda I, P, r: (.12 + .76 * X.ruido(P[:, 0], P[:, 1], 90, 3) * .6 + .3 * X.ruido(P[:, 0], P[:, 1], 14, 4), np.full(len(I), .10))
        self.m = mapa('W80_88', A, B, X.r_entra(1980, 1988, esp), X.r_sai(sai), muda)

    def _x(self, i):
        p = np.clip((i - 4) / 160, 0, 1)
        nv = self.dias.nuvens(i, .08, .42, 3)
        k = 1 - passo(i, 0, 16)
        if k > 0:                                                  # emenda com o céu da abertura
            a = Abertura.nuv(255 + i)
            v = a if i < 8 else nv
            if i < 8:
                nv = {q: a.get(q, Ceu.NUV[q]) * (1 if q in ('vx', 'vy', 'evo') else k) + nv.get(q, Ceu.NUV[q]) * (0 if q in ('vx', 'vy', 'evo') else 1 - k) for q in Ceu.NUV}
            else:
                nv = {q: nv.get(q, Ceu.NUV[q]) if q in ('vx', 'vy', 'evo') else a.get(q, Ceu.NUV[q]) * k + nv.get(q, Ceu.NUV[q]) * (1 - k) for q in Ceu.NUV}
            nv.update(bx=v['bx'], by=v['by'])
            f = .5 - abs(i - 7.5) / 16
            nv['cob'] *= 1 - max(0, f) * 1.7                       # o céu limpa por um instante na troca
        ruas = passo(i, 44, 106)                                   # os postes chegam aos poucos; a sede e a torre só acendem depois de prontas
        return self.P.quadro(i, self.hora(i), 'ago', 1984, nv, masc=aplica(self.m, p), ar=20000, passos=80, lamp=ruas, luar=3.4 * (1 - ruas), apaga=dict(poste=ruas, sede=passo(i, 84, 118), torre=passo(i, 112, 150)),
                             topo=passo(i, 158, 160), baliza=N.pisca(i, 16) if i > 190 else 0, vies=self.clareia(i))[0]

    def quadro(self, i):
        x, p, t = self.funde(i), np.clip((i - 4) / 160, 0, 1), i / self.n
        x = Q.acaba(Q.enquadra(x, .5, .50, 1.055 + .03 * t), i, 1980, 1988, p)
        s = 1 - passo(i, 212, 224)
        T.ano(x, 1980 + 8 * p, 'A torre sobe, o bairro cresce', s, passo(i, 32, 48) * s, 1)
        return x


class A1988(Tomada):
    """1988: rua de terra, casinha técnica e a torre; o sol se põe atrás do Cristo."""
    n, ano = 160, 1988
    hora = staticmethod(curva((0, 15.2), (40, 16.9), (92, 17.85), (128, 18.35), (160, 19.2)))

    def monta(self):
        self.P = Q.Palco('A1988', trafego=.12)

    def quadro(self, i):
        x, inf = self.P.quadro(i, self.hora(i), 'ago', 1988, dict(cob=.20, cirro=.9, **sopra(i, 23.5, .05, 23, -.07), evo=.004 * i, base=1.6, topo=3.2), tb=2.6, ar=15000, sel='ago', baliza=N.pisca(i, 16))
        t = i / self.n
        x = Q.acaba(Q.enquadra(x, .5 + .012 * t, .5, 1.05 - .045 * suave(t)), i, 1988)
        T.ano(x, 1988, 'A retransmissora no alto do bairro', janela(i, 6, 160, 12, 10), passo(i, 18, 36) * (1 - passo(i, 150, 160)), passo(i, 10, 34))
        return x


class Asfalto(Tomada):
    """1988 -> 1998: chega o asfalto, o muro de chapisco e a placa da TV."""
    n, ano = 160, 1993
    dias = Dias([(0, 0, 5.9), (32, 1, 5.9), (48, 2, 5.9), (64, 3, 5.9), (80, 4, 5.9), (96, 5, 5.9), (112, 6, 5.9), (160, 6, 16.8)])
    hora = staticmethod(lambda i: Asfalto.dias(i))

    def monta(self):
        self.P = Q.Palco('A1988', 'A1998')
        A, B = (self.P.P[k] for k in ('A1988', 'A1998'))

        def esp(I, P, r, t):
            k = I == ID['sede']
            t[k] = .34 + .22 * np.clip(P[k, 2] / 7, 0, 1) + .06 * np.clip((P[k, 0] + 18) / 24, 0, 1)
            k = I == ID['muros']
            t[k] = .30 + .16 * np.clip((P[k, 0] + 40) / 80, 0, 1) + .03 * np.clip(P[k, 2], 0, 3)
            k = I == ID['torre']
            t[k] = .55 + .25 * np.clip(P[k, 2] / 60, 0, 1)
            k = I == ID['rua']
            t[k] = .20 + .18 * np.clip((P[k, 0] + 60) / 120, 0, 1)
            q = np.clip((P[:, 0] + 60) / 140, 0, 1)                    # poste e fio novos vêm antes do que está atrás deles, e os velhos saem depois:
            for a, b in ((ID['postes'], .04), (ID['fios'], .10)):      # assim o recorte fino deles nunca mostra a outra época
                t[I == a] = b + .16 * q[I == a]

        def sai(I, P, r, t):
            t[I == ID['sede']] = .30
            t[I == ID['muros']] = .22 + .1 * r[I == ID['muros']]
            t[I == ID['carros']] = .06

        def muda(I, P, r):
            t = .20 + .5 * X.ruido(P[:, 0], P[:, 1], 30, 3)
            s = np.full(len(I), .12)
            k = I == ID['rua']
            t[k] = .16 + .24 * np.clip((P[k, 0] + 70) / 130, 0, 1) + .012 * X.ruido(P[k, 0], P[k, 1], 1.5, 5)
            s[k] = .015
            k = I == ID['fundo']
            t[k] = .1 + .8 * X.ruido(P[k, 0], P[k, 1], 60, 6)
            return t, s
        self.m = mapa('A88_98', A, B, X.r_entra(1988, 1998, esp), X.r_sai(sai), muda, parede_junto=True)

    def _x(self, i):
        p = np.clip((i - 3) / 122, 0, 1)
        nv = self.dias.nuvens(i, .06, .46, 11, 8, (.9, -.5))
        nv.update(vx=nv['vx'] - 1.4, vy=nv['vy'] + 6.8)              # sol na fachada na maior parte dos dias
        return self.P.quadro(i, self.hora(i), 'ago', 1993, nv, masc=aplica(self.m, p), sel='ago', ar=16000, passos=80, baliza=N.pisca(i, 8), vies=self.clareia(i))[0]

    def quadro(self, i):
        x, p, t = self.funde(i), np.clip((i - 3) / 122, 0, 1), i / self.n
        x = Q.acaba(Q.enquadra(x, .5, .5, 1.0 + .03 * t), i, 1988, 1998, p)
        T.ano(x, 1988 + 10 * p, 'Asfalto, casas e uma nova placa', janela(i, 4, 160, 8, 8), None, 1)
        return x


class Placa98(Tomada):
    """1998: luz da manhã na placa da TV Vanguarda Paulista."""
    n, ano, data = 96, 1998, 'ver'
    hora = staticmethod(curva((0, 5.75), (96, 8.3)))

    def monta(self):
        self.P = Q.Palco('P1998', cidade=False)

    def quadro(self, i):
        x, inf = self.P.quadro(i, self.hora(i), 'ver', 1998, dict(cob=.16, cirro=.6, **sopra(i, 41.7, .05, 28.7, .05), evo=.004 * i), ar=15000)      # nuvens escolhidas para a placa ficar ao sol
        t = i / self.n
        x = Q.acaba(Q.enquadra(x, .47 - .012 * t, .47, 1.02 + .06 * suave(t)), i, 1998)
        T.ano(x, 1998, 'TV Vanguarda Paulista', janela(i, 5, 96, 12, 8), passo(i, 14, 28) * (1 - passo(i, 88, 96)), passo(i, 7, 28), sub='Unidade Taubaté, a retransmissora do Alto de São Pedro')
        return x


class Noite98(Tomada):
    """1998: anoitece, a placa acende, a cidade acende no vale."""
    n, ano = 128, 1998
    hora = staticmethod(curva((0, 17.15), (50, 17.95), (80, 18.4), (128, 19.8)))

    def monta(self):
        self.P = Q.Palco('A1998', trafego=.30)

    def quadro(self, i):
        x, inf = self.P.quadro(i, self.hora(i), 'ago', 1998, dict(cob=.26, cirro=.8, **sopra(i, 60, .06, 30, -.07), evo=.004 * i), tb=2.4, ar=15000, sel='ago', baliza=N.pisca(i, 16))
        t = i / self.n
        return Q.acaba(Q.enquadra(x, .5 - .01 * t, .5 + .005 * t, 1.0 + .05 * suave(t)), i, 1998)


class Obra(Tomada):
    """2003: 150 dias de obra em poucos segundos."""
    n = 288
    dias = Dias([(16 * k, k, 5.9) for k in range(16)] + [(288, 15, 17.0)], noite=.18)
    hora = staticmethod(lambda i: Obra.dias(i))
    fim_obra = 248

    def monta(self):
        self.ns = ('A1998', 'A2003bloco', 'A2003reboco', 'A2003')
        self.lim = (0, .40, .64, 1.0)
        self.atual = None

    def _par(self, k):
        if self.atual != k:
            a, b = self.ns[k], self.ns[k + 1]
            self.P = None
            self.P = Q.Palco(a, b)
            self.P.hora = self.hora
            self.m = getattr(self, f'_m{k}')(self.P.P[a], self.P.P[b])
            self.atual = k

    def _m0(self, A, B):
        def esp(I, P, r, t):
            x, y, z = P.T
            k = np.isin(I, (ID['sede'], ID['base'], ID['portao']))
            t[k] = .34 + .50 * np.clip(z[k] / 5.2, 0, 1) + .06 * np.clip((x[k] + 18) / 24, 0, 1)
            k = I == ID['obra']
            t[k] = .10 + .2 * r[k]
            t[I == ID['rua']] = .5
            t[I == ID['carros']] = .15
            for a, b in ((ID['postes'], .02), (ID['fios'], .03)):      # antes da demolição: na frente da placa acesa, o fio que falta chegar brilharia
                k = I == a
                t[k] = b + .05 * np.clip((x[k] + 60) / 140, 0, 1)

        def sai(I, P, r, t):
            x, y, z = P.T
            k = np.isin(I, (ID['sede'], ID['muros']))
            t[k] = .06 + .26 * (1 - np.clip(z[k] / 7, 0, 1)) + .05 * np.clip((x[k] + 18) / 24, 0, 1)
            t[I == ID['carros']] = .03
            t[I == ID['veg']] = .08 + .1 * X.tufo(P[I == ID['veg']])
        def muda(I, P, r):                                       # o chão suja aos poucos, no passo da luz em volta; mais rápido, viraria um remendo de sol no meio da sombra
            k = I == ID['rua']
            return np.where(k, .5, .12 + .5 * X.ruido(P[:, 0], P[:, 1], 8, 3)), np.where(k, .9, .08)
        return mapa('A98_bloco', A, B, X.r_entra(1998, 2003, esp), X.r_sai(sai), muda)

    def _m1(self, A, B):
        def muda(I, P, r):                                       # reboco sobe pela parede da esquerda para a direita
            t = .10 + .55 * np.clip((P[:, 0] + 19) / 26, 0, 1) + .20 * np.clip(P[:, 2] / 4, 0, 1) + .10 * X.ruido(P[:, 0] + P[:, 1], P[:, 2] * 1.6, 1.1, 2)
            k = I == ID['rua']
            return np.where(k, .5, t), np.where(k, .9, .012)
        return mapa('bloco_reboco', A, B, X.r_entra(2003, 2003), X.r_sai(), muda)

    def _m2(self, A, B):
        def esp(I, P, r, t):
            x, y, z = P.T
            k = (I >= 30) & (I < 60)
            t[k] = .52 + .22 * (I[k] - 30) / 9
            t[I == ID['letras']] = .52 + .22 * np.clip((x[I == ID['letras']] + 3) / 6, 0, 1)
            k = I == ID['faixa']
            t[k] = .60 + .26 * np.clip(z[k] / 3.6, 0, 1)
            t[I == ID['portao']] = .40 + .06 * r[I == ID['portao']]
            t[np.isin(I, (ID['sede'], ID['base']))] = .20 + .2 * r[np.isin(I, (ID['sede'], ID['base']))]
            t[I == ID['veg']] = .74 + .16 * X.tufo(P[I == ID['veg']])
            t[I == ID['carros']] = .93 + .06 * np.clip((x[I == ID['carros']] + 9) / 12, 0, 1)

        def sai(I, P, r, t):
            t[I == ID['obra']] = .62 + .2 * r[I == ID['obra']]

        def muda(I, P, r):                                       # pintura branca em demãos e a faixa colorida de baixo para cima
            t = .06 + .34 * np.clip((P[:, 0] + 19) / 26, 0, 1) + .05 * X.ruido(P[:, 0] + P[:, 1], P[:, 2] * 2, .8, 2)
            s = np.full(len(I), .012)
            k = I == ID['faixa']
            t[k] = .60 + .26 * np.clip(P[k, 2] / 3.6, 0, 1)
            k = I == ID['rua']
            t[k] = .60 + .2 * np.clip((P[k, 0] + 20) / 30, 0, 1)
            k = np.isin(I, (ID['torre'],))
            t[k] = .30 + .4 * (1 - np.clip(P[k, 2] / 60, 0, 1))
            return t, s
        return mapa('reboco_2003', A, B, X.r_entra(2003, 2003, esp), X.r_sai(sai), muda)

    def _x(self, i):
        p = float(np.clip((i - 4) / (self.fim_obra - 4), 0, 1))
        k = 0 if p < self.lim[1] else 1 if p < self.lim[2] else 2
        self._par(k)
        q = (p - self.lim[k]) / (self.lim[k + 1] - self.lim[k])
        luz = 1 - passo(i, 17, 27) if k == 0 else passo(i, self.fim_obra - 6, self.fim_obra + 2)      # o prédio velho apaga na primeira noite da obra; o novo só acende depois de pronto
        return self.P.quadro(i, self.hora(i), 'ago', 2003, self.dias.nuvens(i, .06, .48, 23, 8, (.8, -.6)), masc=aplica(self.m, q), sel='ago', ar=17000, passos=80, baliza=N.pisca(i, 8), vies=self.clareia(i),
                             apaga=dict(sede=luz, torre=luz))[0]

    def quadro(self, i):
        x, p, t = self.funde(i), float(np.clip((i - 4) / (self.fim_obra - 4), 0, 1)), i / self.n
        x = Q.acaba(Q.enquadra(x, .5 - .035 * suave(t), .5 + .045 * suave(t), 1.0 + .14 * suave(t)), i, 1998, 2003, p)
        o = janela(i, 5, self.n, 10, 8)
        dia = int(np.clip(round(1 + 149 * p), 1, 150))
        sai, f = 1 - passo(i, self.fim_obra, self.fim_obra + 7), passo(i, self.fim_obra + 7, self.fim_obra + 17)      # uma legenda sai antes de a outra entrar
        T.ano(x, 2003, '', o, None, dia / 150)
        T.texto(x, '150 dias de obra', 120, 1006, 'jost-400', 32, op=o * sai, esp=.6)
        T.texto(x, f'dia {dia}', 120, 1046, 'jost-500', 28, op=o * sai, esp=.6)
        T.texto(x, '21 de agosto de 2003', 120, 1006, 'jost-500', 32, op=o * f, esp=.6)
        return x


class Inaugura(Tomada):
    """2003: um dia inteiro na fachada nova, do sol de frente às luzes acesas."""
    n, data = 160, 'ver'
    hora = staticmethod(curva((0, 7.1), (44, 9.6), (80, 14.8), (112, 18.35), (136, 19.15), (160, 19.65)))

    def monta(self):
        self.P = Q.Palco('B2003', trafego=.22)

    def quadro(self, i):
        x, inf = self.P.quadro(i, self.hora(i), 'ver', 2003, dict(cob=.20, cirro=.6, **sopra(i, 85.3, .11, 36, .16), evo=.006 * i), ar=17000, baliza=N.pisca(i, 16), acende=(.8, -3.0))
        t = i / self.n
        x = Q.acaba(Q.enquadra(x, .5 - .02 * suave(t), .52, 1.06 - .05 * suave(t)), i, 2003)
        T.ano(x, 2003, 'A sede nova', janela(i, 5, 160, 12, 8), passo(i, 16, 32) * (1 - passo(i, 150, 160)), passo(i, 8, 32), sub='Obra concluída em 21 de agosto')
        return x


class ArcoIris(Tomada):
    """2003: o sol da manhã na faixa colorida do portão; em seguida os anos levam as cores."""
    n, data, ano = 192, 'ver', 2007
    dias = Dias([(0, 0, 5.75), (80, 0, 8.3), (96, 1, 5.6), (112, 2, 5.6), (128, 3, 5.6), (144, 4, 5.6), (160, 5, 5.6), (192, 5, 9.0)], manha=5.6, tarde=17.0, noite=.14)
    hora = staticmethod(lambda i: ArcoIris.dias(i))

    def monta(self):
        self.P = Q.Palco('G2003', 'G2011', cidade=False, esc_ceu=.9)
        A, B = (self.P.P[k] for k in ('G2003', 'G2011'))

        def esp(I, P, r, t):
            t[I == ID['veg']] = .15 + .65 * X.tufo(P[I == ID['veg']], 1.4, .45)

        def muda(I, P, r):
            t = .30 + .4 * X.ruido(P[:, 0] + P[:, 1], P[:, 2], 1.6, 3)
            s = np.full(len(I), .45)
            k = I == ID['faixa']
            t[k] = .30 + .42 * (1 - np.clip(P[k, 2] / 3.6, 0, 1)) + .10 * X.ruido(P[k, 0] * 3 + P[k, 1], P[k, 2] * .6, .5, 4)
            s[k] = .16
            return t, s
        self.m = mapa('G03_11', A, B, X.r_entra(2003, 2011, esp), X.r_sai(), muda)

    def _x(self, i):
        p = float(np.clip((i - 82) / 86, 0, 1))
        nv = self.dias.nuvens(i, .08, .36, 31, 7)
        nv.update(vx=nv['vx'] - 13.4, vy=nv['vy'] - 10)            # deslocamento escolhido para a faixa ficar ao sol
        return self.P.quadro(i, self.hora(i), 'ver', 2003, nv, masc=aplica(self.m, p), ar=15000, passos=80, vies=self.clareia(i))[0]

    def quadro(self, i):
        x, p, t = self.funde(i), float(np.clip((i - 82) / 86, 0, 1)), i / self.n
        x = Q.acaba(Q.enquadra(x, .455, .50, 1.02 + .10 * suave(t)), i, 2003, 2011, p)
        T.ano(x, 2003 + 8 * p, 'O arco-íris no portão' if i < 92 else 'E as cores se apagam', janela(i, 4, 192, 10, 8), passo(i, 12, 28) * (1 - passo(i, 82, 91)) if i < 92 else passo(i, 93, 104) * (1 - passo(i, 184, 192)), 1)
        return x


class B2011(Tomada):
    """2011: dia de sol, fachada sem as cores."""
    n, data, ano = 128, 'ver', 2011
    hora = staticmethod(curva((0, 6.6), (128, 11.4)))

    def monta(self):
        self.P = Q.Palco('B2011', cidade=False)

    def quadro(self, i):
        x, inf = self.P.quadro(i, self.hora(i), 'ver', 2011, dict(cob=.24, cirro=.45, **sopra(i, 117.4, .07, 73.9, .11), evo=.005 * i), ar=17000, sel='ver')
        t = i / self.n
        x = Q.acaba(Q.enquadra(x, .5 + .02 * suave(t), .52, 1.01 + .05 * suave(t)), i, 2011)
        T.ano(x, 2011, 'As cores sumiram da fachada', janela(i, 5, 128, 12, 8), passo(i, 16, 32) * (1 - passo(i, 118, 128)), passo(i, 8, 32))
        return x


class Despedida(Tomada):
    """2019: último pôr do sol com a emissora na casa; as luzes se apagam uma a uma."""
    n, ano = 160, 2019
    hora = staticmethod(curva((0, 15.9), (48, 17.4), (84, 18.05), (120, 18.7), (160, 19.5)))
    apagoes = (112, 128, 144)

    def monta(self):
        self.P = Q.Palco('A2011', trafego=.34)

    def quadro(self, i):
        a, b, c = self.apagoes
        ap = dict(sede=1 - (i >= a) * .55 - (i >= b) * .45, torre=float(i < c))
        x, inf = self.P.quadro(i, self.hora(i), 'ago', 2019, dict(cob=.30, cirro=.9, **sopra(i, 130.8, .05, 9.8, -.07), evo=.004 * i), tb=2.6, ar=15000, sel='ago', apaga=ap, baliza=N.pisca(i, 16))
        t = i / self.n
        x = Q.acaba(Q.enquadra(x, .5 - .02 * suave(t), .5 + .02 * suave(t), 1.0 + .07 * suave(t)), i, 2011)
        T.ano(x, 2019, 'A emissora muda de endereço', janela(i, 6, 160, 12, 10), passo(i, 18, 36) * (1 - passo(i, 150, 160)), passo(i, 10, 36))
        return x


class Abandono(Tomada):
    """2019 -> 2026: o tempo passa pela fachada vazia."""
    n, data, ano = 160, 'ver', 2022
    dias = Dias([(0, 0, 5.6), (32, 1, 5.6), (48, 2, 5.6), (64, 3, 5.6), (80, 4, 5.6), (96, 5, 5.6), (160, 5, 7.9)], manha=5.6, tarde=18.7, noite=.20)
    hora = staticmethod(lambda i: Abandono.dias(i))

    def monta(self):
        self.P = Q.Palco('B2011', 'B2026')
        self.P.troca_lampadas()
        A, B = (self.P.P[k] for k in ('B2011', 'B2026'))

        def esp(I, P, r, t):
            t[I == ID['veg']] = .22 + .55 * X.tufo(P[I == ID['veg']], 2.2)
            t[I == ID['carros']] = .85
            t[I == ID['obra']] = .7
            t[np.isin(I, (ID['sede'], ID['muros']))] = .55
            for a, b in ((ID['postes'], .08), (ID['fios'], .10)):      # os cabos novos vêm antes de a touceira sair, senão sobram riscos de folha no céu
                k = I == a
                t[k] = b + .10 * np.clip((P[k, 0] + 40) / 80, 0, 1)

        def sai(I, P, r, t):
            t[I == ID['carros']] = .04 + .08 * r[I == ID['carros']]
            k = I == ID['veg']
            z = np.clip((P[k, 2] - .8) / 5.5, 0, 1)                # a touceira grande sai de cima para baixo; por tufos sorteados, sobrariam folhas soltas no ar
            t[k] = np.where(z > 0, .60 - .26 * z + .03 * X.tufo(P[k], 1.1), .30 + .45 * X.tufo(P[k], 2.2))

        def muda(I, P, r):
            q = P[:, 0] + P[:, 1]
            return .10 + .34 * (.5 * X.ruido(q, P[:, 2] * .3, .7, 3) + .5 * X.ruido(q, P[:, 2] * .5, 3.0, 5)), np.full(len(I), .24)      # a sujeira vem antes de as plantas saírem: depois, a silhueta delas ficaria no muro
        self.m = mapa('B11_26', A, B, X.r_entra(2011, 2026, esp), X.r_sai(sai), muda)

    def _x(self, i):
        p = float(np.clip((i - 4) / 124, 0, 1))
        nv = self.dias.nuvens(i, .10, .60, 41, 8)
        f = passo(i, 84, 152)
        nev = dict(ro=.0035 * f, H=30, z0=-3, vx=i * 2.2, vy=i * .9, evo=i * .006, contraste=.75) if f > .01 else None
        nv['cob'] = nv['cob'] * (1 - f) + .60 * f
        return self.P.quadro(i, self.hora(i), 'ver', 2020, nv, masc=aplica(self.m, p), ar=17000 - 5000 * f, passos=80, sel='ver', nev=nev, baliza=N.pisca(i, 8), luz=1.0, apaga=dict(sede=0, torre=0), vies=self.clareia(i), novas=i >= 40)[0]

    def quadro(self, i):
        x, p, t = self.funde(i), float(np.clip((i - 4) / 124, 0, 1)), i / self.n
        x = Q.acaba(Q.enquadra(x, .52 - .03 * suave(t), .52, 1.06 + .03 * suave(t)), i, 2011, 2026, p)
        T.ano(x, 2019 + 7 * p, 'Portões fechados', janela(i, 4, 160, 10, 8), None, 1)
        return x


class Neblina(Tomada):
    """2026: neblina da manhã, abandono."""
    n, ano = 128, 2026
    hora = staticmethod(curva((0, 6.15), (128, 8.6)))

    def monta(self):
        self.P = Q.Palco('A2026')

    def quadro(self, i):
        t = i / self.n
        f = 1 - .55 * suave(t)
        x, inf = self.P.quadro(i, self.hora(i), 'ago', 2026, dict(cob=.45, cirro=.5, estrato=.5, **sopra(i, 170, .04, 90, -.05), evo=.003 * i), tb=3.0, ar=9000, sel='ago', baliza=N.pisca(i, 16),
                               nev=dict(ro=.0075 * f, H=20, z0=-6, vx=i * 1.5, vy=i * .5, evo=i * .005, contraste=.95, esc=300, halo=.7), apaga=dict(sede=0, torre=0))
        x = Q.acaba(Q.enquadra(x, .5 + .02 * t, .5, 1.07 - .06 * suave(t)), i, 2026)
        T.ano(x, 2026, 'Abandono total', janela(i, 5, 128, 12, 8), passo(i, 16, 32) * (1 - passo(i, 118, 128)), passo(i, 8, 32))
        return x


class Torre(Tomada):
    """2026: a câmera sobe da fachada morta até a torre viva, com o céu girando."""
    n, data, ano = 256, 'inv', 2026
    hora = staticmethod(curva((0, 16.9), (60, 17.65), (110, 18.3), (150, 19.2), (256, 21.4)))
    LUAR = 100.0                                                   # luar suave: a torre continua visível depois que a sede apaga

    def monta(self):
        self.P = Q.Palco('T2026', trafego=.10, esc_ceu=.6)

    def quadro(self, i):
        t = i / self.n
        x, inf = self.P.quadro(i, self.hora(i), 'inv', 2026, dict(cob=.06 - .40 * passo(i, 58, 112), cirro=.55 * (1 - passo(i, 80, 150)), **sopra(i, 210, .05, 120, .05), evo=.004 * i), tb=2.2, ar=15000, luar=self.LUAR * passo(i, 70, 130),
                               nev=dict(ro=.0022, H=12, z0=-3, vx=i * 1.2, vy=i * .4, evo=i * .004, contraste=.9, esc=260, halo=.6), baliza=N.pisca(i, 32, .36), apaga=dict(sede=0, torre=0), vies=.35 * passo(i, 110, 190), estrelas=1.0, giro_ceu=80.0)
        cy = .7187 - .4387 * suave((i - 36) / 184)                 # parte da borda de baixo da placa, já parada
        if i > 150:
            self._satelite(x, i)
        x = Q.acaba(Q.enquadra(x, .5, cy, 1.0 + .06 * suave(t), borda=40), i, 2026)
        o = janela(i, 160, 256, 20, 12)
        T.penumbra(x, max(janela(i, 64, 152, 16, 16), o), .40)
        T.texto(x, 'A sede parou.', 118, 890, 'jost-300', 54, op=janela(i, 64, 152, 16, 16), esp=.5)
        T.texto(x, 'A torre continua no ar.', 118, 890, 'jost-300', 54, op=o, esp=.5)
        T.fio(x, 122, 918, 316, passo(i, 168, 198), 4, o)
        return x

    def _satelite(self, x, i):
        """dois satélites cruzando devagar."""
        for a, b, v, b0 in (((420, 260), (1650, 90), 88, 160), ((1900, 700), (900, 40), 100, 152)):
            q = (i - b0) / v
            if 0 < q < 1:
                px, py = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
                al = self.P.P['T2026'].alfa[int(np.clip(py, 0, x.shape[0] - 1)), int(np.clip(px, 0, x.shape[1] - 1))]
                if al < .3:
                    M.ponto(x, px, py, np.array([1, 1, 1]) * 9 * math.sin(math.pi * q) ** .5, 1.15)


class Recapitula(Tomada):
    """as seis épocas do mesmo ponto: do último sol de 1980 à noite de 2026, em que só a torre está acesa."""
    n = 192
    NS = ('W1980', 'W1988', 'W1998', 'W2003', 'W2011', 'W2026')
    hora = staticmethod(curva((0, 17.10), (32, 17.45), (64, 17.80), (96, 18.10), (128, 18.35), (160, 18.65), (192, 19.4)))

    def monta(self):
        self.k = None

    def quadro(self, i):
        j = min(i // 32, 5)
        q = (i - 32 * j) / 9
        if self.k != j:
            self.ant = getattr(self, 'P', None) if self.k == j - 1 else (Q.Palco(self.NS[j - 1]) if j else None)
            self.P = Q.Palco(self.NS[j])
            for p in (self.P, self.ant):
                if p:
                    p.hora = self.hora
            self.k = j
        kw = dict(nuv=dict(cob=.18, cirro=1.0, **sopra(i, 250, .05, 50, .10), evo=.004 * i), ar=17000, baliza=N.pisca(i, 16), acende=(-.8, -3.4), vies=.8 * passo(i, 76, 116), luar=60.0 * passo(i, 84, 130))
        h = self.hora(i)
        x, inf = self.P.quadro(i, h, 'ago', 2003, **kw, apaga=dict(sede=0, torre=0) if j == 5 else None)
        if q < 1 and self.ant is not None:
            y, _ = self.ant.quadro(i, h, 'ago', 2003, **kw)
            x = y * (1 - suave(q)) + x * suave(q)
        elif self.ant is not None:
            self.ant = None
        t = i / self.n
        x = Q.acaba(Q.enquadra(x, .5, .51, 1.0 + .07 * suave(t)), i, 2003)
        T.ano(x, self.P.ano[self.NS[j]], '', janela(i, 0, 192, 8, 10), None, (j + suave(q + .2)) / 6)
        return x


class Fim(Tomada):
    """créditos."""
    n, data, ano = 128, 'inv', 2026
    hora = staticmethod(lambda i: 21.4 + i * .012)

    def monta(self):
        self.P = Q.Palco('T2026', cidade=False, esc_ceu=.6)

    def quadro(self, i):
        x, inf = self.P.quadro(i, self.hora(i), 'inv', 2026, None, tb=2.2, luar=Torre.LUAR, baliza=N.pisca(i, 32, .36), apaga=dict(sede=0, torre=0, poste=1 - passo(i, 0, 22)), vies=.35, estrelas=1.0, giro_ceu=80.0)      # o poste apaga: só a torre fica
        x = Q.acaba(Q.enquadra(x, .5, .28, 1.06, borda=40), i, 2026) * (1 - .62 * passo(i, 0, 26))
        o = janela(i, 6, 124, 18, 18)
        T.centro(x, [('ALTO DE SÃO PEDRO', 'barlow-condensed-300', 96, 420, 11, 1), ('1980 · 1988 · 1998 · 2003 · 2011 · 2026', 'jost-300', 34, 478, 3, .95)], o)
        T.fio(x, T.W / 2 - 260, 512, 520, passo(i, 10, 44), 4, o)
        T.centro(x, [('Projeto de fã, sem vínculo com a Rede Vanguarda ou a TV Globo.', 'jost-400', 30, 640, .6, 1), ('As cenas de 1980 a 2026 são uma reconstituição imaginada em 3D.', 'jost-300', 28, 684, .6, .9),
                     ('Ruas e construções: © colaboradores do OpenStreetMap, Overture Maps   ·   Relevo: Copernicus DEM © DLR / Airbus, ESA', 'jost-300', 22, 940, .5, .75),
                     ('Contém dados Copernicus Sentinel-2 modificados (2024)', 'jost-300', 22, 974, .5, .75)], o)
        return x * (1 - passo(i, 110, 127))


FILME = [('01_abertura', Abertura), ('02_cresce', Cresce), ('03_1988', A1988), ('04_asfalto', Asfalto), ('05_placa', Placa98), ('06_noite98', Noite98), ('07_obra', Obra), ('08_inaugura', Inaugura),
         ('09_arcoiris', ArcoIris), ('10_2011', B2011), ('11_despedida', Despedida), ('12_abandono', Abandono), ('13_neblina', Neblina), ('14_torre', Torre), ('15_recapitula', Recapitula), ('16_fim', Fim)]

# placas que cada tomada usa
PLACAS_DE = {'01_abertura': ('W1980',), '02_cresce': ('W1980', 'W1988'), '03_1988': ('A1988',), '04_asfalto': ('A1988', 'A1998'), '05_placa': ('P1998',), '06_noite98': ('A1998',),
             '07_obra': ('A1998', 'A2003bloco', 'A2003reboco', 'A2003'), '08_inaugura': ('B2003',), '09_arcoiris': ('G2003', 'G2011'), '10_2011': ('B2011',), '11_despedida': ('A2011',),
             '12_abandono': ('B2011', 'B2026'), '13_neblina': ('A2026',), '14_torre': ('T2026',), '15_recapitula': Recapitula.NS, '16_fim': ('T2026',)}


def inicio(nome):
    """quadro em que a tomada começa no filme."""
    t = 0
    for n, c in FILME:
        if nome in n:
            return t
        t += c.n
    raise KeyError(nome)


def acha(nome):
    return next((n, c) for n, c in FILME if nome in n)


def cede_memoria():
    """se a memória acabar, o sistema encerra este processo (que retoma de onde parou) em vez de uma placa em render."""
    try:
        open('/proc/self/oom_score_adj', 'w').write('900')
    except OSError:
        pass


def reserva(f):
    """marca o quadro como em andamento, para duas filas não fazerem o mesmo; marca com mais de 3 minutos é de um processo que caiu."""
    try:
        open(f, 'x').close()
    except FileExistsError:
        try:
            if time.time() - os.path.getmtime(f) < 180:
                return False
            os.utime(f)
        except FileNotFoundError:                                  # o outro acabou de entregar
            return False
    return True


if __name__ == '__main__':
    import numba
    cede_memoria()
    if os.environ.get('NUCLEOS'):
        numba.set_num_threads(int(os.environ['NUCLEOS']))
        cv2.setNumThreads(int(os.environ['NUCLEOS']))
    if sys.argv[1] == 'lista':
        t = 0
        for n, c in FILME:
            print(f'{t / 24:6.2f}s  {n:14s} {c.n:4d} quadros = {c.n / BAT:4.1f} batidas  {c.__doc__.strip()}')
            t += c.n
        print(f'total {t} quadros = {t / 24:.1f}s')
    elif sys.argv[1] == 'previa':
        n, c = acha(sys.argv[2])
        s, k = c(), int(sys.argv[3])
        qs = [int(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else [int(v) for v in np.linspace(0, c.n - 1, k)]
        R = []
        for i in qs:
            t = time.time()
            R.append(cv2.resize(s.quadro(i), (960, 540), interpolation=cv2.INTER_AREA))
            print(n, i, round(time.time() - t, 2), 's', flush=True)
        nc = 2 if len(R) <= 8 else 3
        while len(R) % nc:
            R.append(np.zeros_like(R[0]))
        im = np.concatenate([np.concatenate(R[a:a + nc], 1) for a in range(0, len(R), nc)])
        cv2.imwrite(sys.argv[4], (im[..., ::-1] * 255 + .5).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    else:
        n, c = acha(sys.argv[2])
        a, b = (int(v) for v in (sys.argv[3] if len(sys.argv) > 3 else '1/1').split('/'))
        ini, fim = c.n * (a - 1) // b, c.n * a // b
        d = os.path.join(QUADROS, n)
        os.makedirs(d, exist_ok=True)
        s = c()
        t0 = time.time()
        for i in range(ini, fim):
            f = os.path.join(d, f'{i:05d}.jpg')
            if os.path.exists(f) and os.environ.get('REFAZ') != '1' or not reserva(f + '.tmp.jpg'):
                continue
            x = s.quadro(i)
            cv2.imwrite(f + '.tmp.jpg', (x[..., ::-1] * 255 + .5).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
            os.replace(f + '.tmp.jpg', f)
        print('TOMADA', n, f'{a}/{b}', f'{time.time() - t0:.0f}s', flush=True)
