"""Relevo: cota local do lote/ruas (ajustada às fotos) emendada no relevo real (Copernicus DEM)."""
import os
import numpy as np

DADOS = os.path.join(os.path.dirname(__file__), '..', 'dados')
_fy = np.array([[-400, 6.5], [-250, 6.2], [-120, 5.0], [-90, 4.2], [-60, 2.8], [-45, 2.0], [-30, 1.05], [-24, .62], [-22, .42],
                [-18, .36], [-14, .18], [-12, .10], [-4, 0.0], [5, -.45], [17, -1.35], [30, -2.5], [50, -4.6], [70, -7.0],
                [100, -10.5], [130, -14.0], [170, -18.5], [250, -27], [400, -40]], float)
_dem = None


def _carrega():
    global _dem
    if _dem is None:
        d = np.load(os.path.join(DADOS, 'relevo_local.npz'))
        _dem = (d['z'].astype(float), float(d['x0']), float(d['y0']), float(d['res']))
    return _dem


def dem(x, y):
    z, x0, y0, r = _carrega()
    fx = np.clip((np.asarray(x, float) - x0) / r, 0, z.shape[1] - 1.001)
    fy = np.clip((np.asarray(y, float) - y0) / r, 0, z.shape[0] - 1.001)
    i, j = fy.astype(int), fx.astype(int)
    a, b = fy - i, fx - j
    return z[i, j] * (1 - a) * (1 - b) + z[i + 1, j] * a * (1 - b) + z[i, j + 1] * (1 - a) * b + z[i + 1, j + 1] * a * b


def _sua(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def cota(x, y):
    """altura do terreno (m) no referencial do lote."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = np.interp(y, _fy[:, 0], _fy[:, 1])
    z = z - .022 * np.maximum(0, -x - 34) - .012 * np.maximum(0, x - 60)
    r = np.hypot(x, y)
    w = _sua((r - 120) / 160)
    return z * (1 - w) + dem(x, y) * w if np.any(w > 0) else z


# lote plano (dentro dos muros)
LOTE = np.array([(-17.8, 16.0), (-17.6, -5.5), (-14.5, -9.4), (-9.0, -9.4), (6.1, -4.7), (5.9, 16.9)])
