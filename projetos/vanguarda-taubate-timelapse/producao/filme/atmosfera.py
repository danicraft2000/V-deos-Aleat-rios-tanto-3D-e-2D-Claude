"""Atmosfera física (Rayleigh + aerossol + ozônio, com espalhamento múltiplo aproximado).
Fornece: cor do sol, céu em qualquer direção e irradiâncias para reiluminar as placas."""
import math
import os
import numpy as np
import numba as nb

RT, RA = 6371.0e3, 6471.0e3
BR = np.array([5.802e-6, 13.558e-6, 33.1e-6])
BMS, BMA = 3.996e-6, 1.1e-6
BO = np.array([.650e-6, 1.881e-6, .085e-6])
HR, HM = 8000.0, 1200.0
GIRO = 20.2


@nb.njit(cache=True, fastmath=True)
def _dens(h):
    return math.exp(-h / HR), math.exp(-h / HM), max(0.0, 1 - abs(h - 25000.0) / 15000.0)


@nb.njit(cache=True, fastmath=True)
def _topo(r, mu):
    d = r * r * (mu * mu - 1) + RA * RA
    return max(0.0, -r * mu + math.sqrt(max(d, 0.0)))


@nb.njit(cache=True, fastmath=True)
def _bate_chao(r, mu):
    return mu < 0 and r * r * (mu * mu - 1) + RT * RT >= 0


@nb.njit(cache=True, fastmath=True)
def _trans(r, mu, tb, out):
    """transmitância até o topo da atmosfera."""
    n = 40
    L = _topo(r, mu)
    dt = L / n
    a = b = c = 0.0
    for i in range(n):
        t = (i + .5) * dt
        h = max(0.0, math.sqrt(r * r + t * t + 2 * r * mu * t) - RT)
        x, y, z = _dens(h)
        a += x * dt
        b += y * dt
        c += z * dt
    for k in range(3):
        out[k] = math.exp(-(BR[k] * a + (BMS + BMA) * tb * b + BO[k] * c))


@nb.njit(cache=True, fastmath=True, parallel=True)
def _lut_trans(tb, nr=48, nm=192):
    T = np.zeros((nr, nm, 3))
    for i in nb.prange(nr):
        r = RT + 1.0 + (RA - RT - 2) * (i / (nr - 1)) ** 2
        for j in range(nm):
            x = j / (nm - 1) * 2 - 1
            mu = x * x * (1 if x > 0 else -1)
            if _bate_chao(r, mu):
                continue
            _trans(r, mu, tb, T[i, j])
    return T


@nb.njit(cache=True, fastmath=True)
def _pega_T(T, r, mu, k):
    nr, nm = T.shape[0], T.shape[1]
    u = math.sqrt(max(0.0, min(1.0, (r - RT - 1) / (RA - RT - 2)))) * (nr - 1)
    x = math.sqrt(abs(mu)) * (1 if mu > 0 else -1)
    v = (x + 1) * .5 * (nm - 1)
    i, j = min(int(u), nr - 2), min(int(v), nm - 2)
    a, b = u - i, v - j
    return T[i, j, k] * (1 - a) * (1 - b) + T[i + 1, j, k] * a * (1 - b) + T[i, j + 1, k] * (1 - a) * b + T[i + 1, j + 1, k] * a * b


@nb.njit(cache=True, fastmath=True, parallel=True)
def _lut_ms(T, tb, alb=.28, nr=24, nm=48):
    """fator de espalhamento múltiplo (Hillaire 2020)."""
    M = np.zeros((nr, nm, 3))
    for i in nb.prange(nr):
        r = RT + 5 + (RA - RT - 10) * (i / (nr - 1))
        for j in range(nm):
            ms = j / (nm - 1) * 1.3 - .3
            L2, F = np.zeros(3), np.zeros(3)
            nd = 8
            for a in range(nd):
                for b in range(nd):
                    mu = 1 - 2 * (a + .5) / nd
                    ph = 2 * math.pi * (b + .5) / nd
                    ground = _bate_chao(r, mu)
                    L = -r * mu - math.sqrt(max(0.0, r * r * (mu * mu - 1) + RT * RT)) if ground else _topo(r, mu)
                    n = 20
                    dt = L / n
                    tr = np.ones(3)
                    ss = math.sqrt(max(0.0, 1 - ms * ms))
                    cs = mu * ms + math.sqrt(max(0.0, 1 - mu * mu)) * ss * math.cos(ph)
                    for q in range(n):
                        t = (q + .5) * dt
                        rq = math.sqrt(r * r + t * t + 2 * r * mu * t)
                        x, y, z = _dens(max(0.0, rq - RT))
                        mq = (r * ms + t * cs) / rq
                        vis = 0.0 if _bate_chao(rq, mq) else 1.0
                        for k in range(3):
                            sc = BR[k] * x + BMS * tb * y
                            ex = sc + BMA * tb * y + BO[k] * z
                            st = math.exp(-ex * dt)
                            inte = (1 - st) / max(ex, 1e-12)
                            L2[k] += tr[k] * sc * vis * _pega_T(T, rq, mq, k) * inte / (4 * math.pi) / (nd * nd)
                            F[k] += tr[k] * sc * inte / (nd * nd)
                            tr[k] *= st
                    if ground:
                        mq = (r * ms + L * cs) / RT
                        if mq > 0:
                            for k in range(3):
                                L2[k] += tr[k] * alb / math.pi * mq * _pega_T(T, RT + 2, mq, k) / (nd * nd)
            for k in range(3):
                M[i, j, k] = L2[k] / (1 - F[k])
    return M


@nb.njit(cache=True, fastmath=True, parallel=True)
def _ceu(T, M, tb, sel, els, azs, h0, g=.78):
    """radiância do céu (sol = 1) para sol na elevação sel (rad); els/azs em rad (az relativo ao sol)."""
    ne, na = len(els), len(azs)
    S = np.zeros((ne, na, 3))
    r = RT + h0
    ms = math.sin(sel)
    for i in nb.prange(ne):
        mu = math.sin(els[i])
        gr = _bate_chao(r, mu)
        L = -r * mu - math.sqrt(max(0.0, r * r * (mu * mu - 1) + RT * RT)) if gr else _topo(r, mu)
        n = 48
        for j in range(na):
            cs = mu * ms + math.cos(els[i]) * math.cos(sel) * math.cos(azs[j])
            pr = 3 / (16 * math.pi) * (1 + cs * cs)
            pm = 3 / (8 * math.pi) * (1 - g * g) * (1 + cs * cs) / ((2 + g * g) * max(1e-4, 1 + g * g - 2 * g * cs) ** 1.5)
            tr = np.ones(3)
            for q in range(n):
                t0, t1 = L * (q / n) ** 2, L * ((q + 1) / n) ** 2
                dt = t1 - t0
                t = (t0 + t1) / 2
                rq = math.sqrt(r * r + t * t + 2 * r * mu * t)
                x, y, z = _dens(max(0.0, rq - RT))
                mq = (r * ms + t * cs) / rq
                vis = 0.0 if _bate_chao(rq, mq) else 1.0
                u = min(max((rq - RT - 5) / (RA - RT - 10), 0.0), 1.0) * (M.shape[0] - 1)
                v = min(max((mq + .3) / 1.3, 0.0), 1.0) * (M.shape[1] - 1)
                a, b = min(int(u), M.shape[0] - 2), min(int(v), M.shape[1] - 2)
                fu, fv = u - a, v - b
                for k in range(3):
                    ml = M[a, b, k] * (1 - fu) * (1 - fv) + M[a + 1, b, k] * fu * (1 - fv) + M[a, b + 1, k] * (1 - fu) * fv + M[a + 1, b + 1, k] * fu * fv
                    sr, sm = BR[k] * x, BMS * tb * y
                    ex = sr + sm + BMA * tb * y + BO[k] * z
                    st = math.exp(-ex * dt)
                    fonte = vis * _pega_T(T, rq, mq, k) * (sr * pr + sm * pm) + (sr + sm) * ml
                    S[i, j, k] += tr[k] * fonte * (1 - st) / max(ex, 1e-12)
                    tr[k] *= st
    return S


ELS_SOL = np.array([-18, -14, -11, -9, -7.5, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3.5, 5, 7, 10, 14, 19, 25, 32, 40, 50, 62, 78], float)


class Atmosfera:
    """tabelas pré-calculadas do céu para todas as elevações do sol. tb = turbidez do aerossol (1 limpo, 4 úmido)."""

    def __init__(self, tb=2.0, h0=690.0, cache=None):
        self.tb = tb
        f = cache and os.path.join(cache, f'ceu_{tb:.2f}.npz')
        if f and os.path.exists(f):
            d = np.load(f)
            self.S, self.Ts = d['S'], d['Ts']
        else:
            T = _lut_trans(tb)
            M = _lut_ms(T, tb)
            self.els = np.radians(self._grade_el())
            self.S = np.stack([_ceu(T, M, tb, math.radians(e), self.els, np.radians(np.linspace(0, 180, 73)), h0) for e in ELS_SOL]).astype(np.float32)
            Ts = []
            for e in np.linspace(-3, 90, 187):
                o = np.zeros(3)
                mu = math.sin(math.radians(e))
                if not _bate_chao(RT + h0, mu):
                    _trans(RT + h0, mu, tb, o)
                Ts.append(o)
            self.Ts = np.array(Ts)
            if f:
                os.makedirs(cache, exist_ok=True)
                np.savez(f, S=self.S, Ts=self.Ts)
        self.els = np.radians(self._grade_el())

    @staticmethod
    def _grade_el():
        q = np.linspace(-1, 1, 97)
        return np.sign(q) * np.abs(q) ** 1.8 * 90

    def sol(self, el):
        """cor/intensidade do sol direto ao nível do lote (1 = fora da atmosfera)."""
        e = np.linspace(-3, 90, 187)
        c = np.array([np.interp(el, e, self.Ts[:, k]) for k in range(3)])
        return c * float(np.clip((el + .35) / .7, 0, 1))        # disco nascendo

    def _tab(self, el):
        i = int(np.clip(np.searchsorted(ELS_SOL, el) - 1, 0, len(ELS_SOL) - 2))
        f = float(np.clip((el - ELS_SOL[i]) / (ELS_SOL[i + 1] - ELS_SOL[i]), 0, 1))
        a, b = np.maximum(self.S[i], 1e-9), np.maximum(self.S[i + 1], 1e-9)
        return np.exp(np.log(a) * (1 - f) + np.log(b) * f)

    def ceu(self, el, az, dirs_el, dirs_az):
        """radiância (…,3) para direções (elevação e azimute geográfico, graus)."""
        S = self._tab(el)
        d = np.abs((np.asarray(dirs_az) - az + 180) % 360 - 180)
        q = np.asarray(dirs_el) / 90
        u = (np.sign(q) * np.abs(q) ** (1 / 1.8) + 1) / 2 * 96
        v = d / 2.5
        i, j = np.clip(u.astype(int), 0, 95), np.clip(v.astype(int), 0, 71)
        a, b = (u - i)[..., None].astype(np.float32), (v - j)[..., None].astype(np.float32)
        return S[i, j] * (1 - a) * (1 - b) + S[i + 1, j] * a * (1 - b) + S[i, j + 1] * (1 - a) * b + S[i + 1, j + 1] * a * b

    def lobos(self, el, az):
        """decompõe o céu em domo uniforme + lobo leste + lobo oeste (as três luzes das placas 'base')."""
        E = np.radians(np.arange(2.5, 90, 5))
        A = np.radians(np.arange(5, 360, 10))
        EE, AA = np.meshgrid(E, A, indexing='ij')
        L = self.ceu(el, az, np.degrees(EE), np.degrees(AA)).reshape(-1, 3).astype(float)
        w = np.cos(EE).ravel()

        def lobo(az0, el0=14, ab=55):
            c = np.sin(EE) * math.sin(math.radians(el0)) + np.cos(EE) * math.cos(math.radians(el0)) * np.cos(AA - math.radians(az0))
            om = 2 * math.pi * (1 - math.cos(math.radians(ab)))
            return (np.degrees(np.arccos(np.clip(c, -1, 1))) < ab).ravel() / (om * .75)
        B = np.stack([np.ones(len(w)), lobo(78), lobo(282)], 1)
        from scipy.optimize import nnls
        sw = np.sqrt(w)
        return np.stack([nnls(B * sw[:, None], L[:, k] * sw)[0] for k in range(3)], 1)      # (3 lobos, rgb)


# ------------------------------------------------------------------ sol real
def posicao_sol(ano, mes, dia, hora, lat=-23.0361, lon=-45.5458, fuso=-3.0):
    """azimute (N->L) e elevação do sol em graus. hora local decimal."""
    a = (14 - mes) // 12
    y, m = ano + 4800 - a, mes + 12 * a - 3
    jd = dia + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045 - .5 + (np.asarray(hora, float) - fuso) / 24
    n = jd - 2451545.0
    L = np.radians((280.460 + .9856474 * n) % 360)
    g = np.radians((357.528 + .9856003 * n) % 360)
    lam = L + np.radians(1.915 * np.sin(g) + .020 * np.sin(2 * g))
    ob = np.radians(23.439 - .0000004 * n)
    ra, de = np.arctan2(np.cos(ob) * np.sin(lam), np.cos(lam)), np.arcsin(np.sin(ob) * np.sin(lam))
    lst = np.radians((280.46061837 + 360.98564736629 * n + lon) % 360)
    H = lst - ra
    la = math.radians(lat)
    el = np.arcsin(np.sin(la) * np.sin(de) + np.cos(la) * np.cos(de) * np.cos(H))
    az = np.arctan2(-np.sin(H), np.tan(de) * np.cos(la) - np.sin(la) * np.cos(H))
    return np.degrees(az) % 360, np.degrees(el), np.degrees(lst) % 360


def ang_local(az):
    return np.radians(90 - np.asarray(az) - GIRO)


def dir_local(az, el):
    a, e = ang_local(az), np.radians(el)
    return np.stack([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)], -1)
