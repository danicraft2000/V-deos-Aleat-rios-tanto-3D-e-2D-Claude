"""Prepara o entorno REAL (dados abertos) no referencial da cena.
Entrada (pasta passada como argumento): Copernicus DEM, Overture Maps (construções) e Sentinel-2.
Saída: relevo_local.npz, fundo_polar.npz, entorno.npz, cidade.npz
"""
import sys, os, math, json
import numpy as np
import rasterio, shapely
import pyarrow.parquet as pq
from pyproj import Transformer
from scipy.ndimage import gaussian_filter, map_coordinates

E = sys.argv[1]
S = os.path.dirname(os.path.abspath(__file__))
LAT0, LON0 = -23.036121, -45.545781
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110750.0
TH = math.radians(20.2)
T0 = np.array([-10.2, 8.9])                 # torre em metros leste/norte do ponto do mapa
R = np.array([[math.cos(TH), math.sin(TH)], [-math.sin(TH), math.cos(TH)]])
Z0 = 671.3                                  # cota do lote (DSM menos altura do prédio)


def local2ll(x, y):
    p = np.stack([np.ravel(x), np.ravel(y)], 1) @ R + T0
    return LON0 + p[:, 0] / KX, LAT0 + p[:, 1] / KY


def ll2local(a):
    return (np.c_[(a[:, 0] - LON0) * KX, (a[:, 1] - LAT0) * KY] - T0) @ R.T


# mosaico do relevo -47..-44, -24..-22
M = np.zeros((7200, 10800), np.float32)
for i, la in enumerate(('S23', 'S24')):
    for j, lo in enumerate(('W047', 'W046', 'W045')):
        with rasterio.open(f'{E}/{la}_00_{lo}.tif') as d:
            a = d.read(1)
            assert a.shape == (3600, 3600), a.shape
            M[i * 3600:(i + 1) * 3600, j * 3600:(j + 1) * 3600] = a
Mf = gaussian_filter(M, 2.2)


def dem(x, y, liso):
    lon, lat = local2ll(x, y)
    c, r = (lon + 47) * 3600 - .5, (-22 - lat) * 3600 - .5
    A = Mf if liso else M
    return map_coordinates(A, [r, c], order=1, mode='nearest').reshape(np.shape(x)) - Z0


# 1) relevo local
g = np.arange(-1500, 1501, 15.0)
X, Y = np.meshgrid(g, g)
z = dem(X, Y, True) - 2.3
np.savez_compressed(f'{S}/relevo_local.npz', z=z.astype(np.float32), x0=-1500.0, y0=-1500.0, res=15.0)

# 2) fundo polar (do bairro até a serra)
az = np.radians(np.arange(232.0, 402.0, .06))           # azimute geográfico
ang = np.pi / 2 - az - TH
rr = 140 * (82000 / 140) ** (np.linspace(0, 1, 470))
AA, RR = np.meshgrid(ang, rr, indexing='ij')
X, Y = RR * np.cos(AA), RR * np.sin(AA)
zl, zf = dem(X, Y, True) - 2.3, dem(X, Y, False)
w = np.clip((RR - 5000) / 5000, 0, 1)
Z = zl * (1 - w) + zf * w - RR ** 2 / (2 * 6371000 / .87)  # curvatura + refração
lon, lat = local2ll(X, Y)
ux, uy = Transformer.from_crs(4326, 32723, always_xy=True).transform(lon, lat)
cor = np.zeros((len(ux), 3), np.float32)
for f in ('s2_lr', 's2_lq', 's2_mr', 's2_mq', 's2_perto'):
    d = np.load(f'{E}/{f}.npz')
    a, b, res = d['a'].astype(np.float32), d['b'], float(d['res'])
    c, r = (ux - b[0]) / res - .5, (b[3] - uy) / res - .5
    ok = (c >= 0) & (r >= 0) & (c < a.shape[2] - 1) & (r < a.shape[1] - 1)
    v = np.stack([map_coordinates(a[k], [r[ok], c[ok]], order=1) for k in range(3)], 1)
    bom = v.sum(1) > 6
    ii = np.where(ok)[0][bom]
    cor[ii] = v[bom]
cor = (cor / 255 * .3558).reshape(*X.shape, 3)
np.savez_compressed(f'{S}/fundo_polar.npz', z=Z.astype(np.float32), az=az.astype(np.float32), r=rr.astype(np.float32), cor=(np.clip(cor, 0, 1) * 65535).astype(np.uint16))
el = np.degrees(np.arctan2(Z - 8, RR)).max(1)
print('horizonte (az: elev):', [(int(np.degrees(az[i])) % 360, round(float(el[i]), 2)) for i in range(0, len(az), 166)])

# 3) construções
T = pq.read_table(f'{E}/buildings.parquet', columns=['geometry', 'bbox', 'height', 'num_floors'])
G = shapely.from_wkb(T['geometry'].to_numpy(zero_copy_only=False))
hh = T['height'].to_pylist(); nf = T['num_floors'].to_pylist()
perto, longe = [], []
for k, geo in enumerate(G):
    p = max(geo.geoms, key=lambda q: q.area) if geo.geom_type == 'MultiPolygon' else geo
    c = ll2local(np.array(p.exterior.coords)[:, :2])
    m = c.mean(0); d = math.hypot(*m)
    h = hh[k] or (nf[k] * 3.0 if nf[k] else 0)
    if d < 330:
        s = shapely.Polygon(c).simplify(.35)
        q = np.array(s.minimum_rotated_rectangle.exterior.coords)[:4]
        perto.append(dict(poly=np.round(np.array(s.exterior.coords)[:-1], 2).tolist(), ret=np.round(q, 2).tolist(), area=round(s.area, 1), h=h))
    else:
        s = shapely.Polygon(c)
        q = np.array(s.minimum_rotated_rectangle.exterior.coords)
        if len(q) < 5: continue
        e0, e1 = q[1] - q[0], q[2] - q[1]
        longe.append((*q[:4].mean(0), np.linalg.norm(e0), np.linalg.norm(e1), math.atan2(e0[1], e0[0]), h, s.area))
json.dump(perto, open(f'{S}/entorno.json', 'w'), separators=(',', ':'))
L = np.array(longe, np.float32)
np.savez_compressed(f'{S}/cidade.npz', b=L)
print('perto', len(perto), 'longe', len(L), 'com altura', int((L[:, 5] > 0).sum()))

# 4) ruas do bairro (eixo, largura, classe)
LARG = dict(primary=11, secondary=10, tertiary=8.5, residential=7, unclassified=7, service=4.5, living_street=5)
ruas = []
for r in pq.read_table(f'{E}/segments.parquet').to_pylist():
    if r.get('class') not in LARG:
        continue
    c = ll2local(np.array(shapely.from_wkb(r['geometry']).coords)[:, :2])
    if np.hypot(*c.T).min() > 420:
        continue
    ruas.append(dict(p=np.round(c, 2).tolist(), l=LARG[r['class']], n=(r['names'] or {}).get('primary') or '', c=r['class']))
json.dump(ruas, open(f'{S}/ruas.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('ruas', len(ruas))
