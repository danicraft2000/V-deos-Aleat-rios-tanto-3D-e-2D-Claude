"""Grava em cache_leve/ uma versao pequena do fogo simulado, para o .blend abrir ja com as chamas.

Sao as mesmas chamas de cache_fogo/, com metade (ou um terco) da resolucao da malha.  O render mestre usa cache_fogo/.

Uso:  python aliviar_cache.py [reducao_da_malha] [largura_da_textura]        (padrao: 2 e 990)
"""
import glob, os, shutil, sys
from multiprocessing import Pool
import bpy
import cv2
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import vmt_base as B
import simular_fogo as SF

CHEIO, LEVE = os.path.join(B.RAIZ, 'cache_fogo'), os.path.join(B.RAIZ, 'cache_leve')
REDUZ = int(sys.argv[1]) if len(sys.argv) > 1 else 2; LARGURA = int(sys.argv[2]) if len(sys.argv) > 2 else 990


def malha(a):
    vdb = SF.openvdb(); gs = []
    for g in vdb.readAllGridMetadata(a):
        g = vdb.read(a, g.name); r = REDUZ if not os.path.basename(a).startswith('luz') else 1; lo, hi = g.evalActiveVoxelBoundingBox()
        if g.activeVoxelCount() == 0: continue
        lo = [(p // r) * r for p in lo]; n = [((q - p) // r + 1) * r for p, q in zip(lo, hi)]; c = np.zeros(n, np.float32); g.copyToArray(c, ijk=lo); m = c.reshape(n[0] // r, r, n[1] // r, r, n[2] // r, r).mean((1, 3, 5)); m[m < .002] = 0
        h = vdb.FloatGrid(); h.copyFromArray(m, ijk=[p // r for p in lo], tolerance=.002); h.name = g.name; h.gridClass = vdb.GridClass.FOG_VOLUME; h.saveFloatAsHalf = True; dx = g.transform.voxelSize()[0]; o = g.transform.indexToWorld((0, 0, 0)); t = vdb.createLinearTransform(voxelSize=dx * r); t.postTranslate(tuple(q + (r - 1) * .5 * dx for q in o)); h.transform = t; gs.append(h)
    if not gs: h = vdb.FloatGrid(); h.name = 'chama'; gs = [h]
    vdb.write(os.path.join(LEVE, os.path.basename(a)), grids=gs)


def textura(a):
    im = cv2.imread(a); h = round(im.shape[0] * LARGURA / im.shape[1]); cv2.imwrite(os.path.join(LEVE, os.path.basename(a)), cv2.resize(im, (LARGURA, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_PNG_COMPRESSION, 9])


if __name__ == '__main__':
    shutil.rmtree(LEVE, ignore_errors=True); os.makedirs(LEVE)
    with Pool(os.cpu_count()) as p: p.map(malha, sorted(glob.glob(os.path.join(CHEIO, '*.vdb'))), chunksize=8); p.map(textura, sorted(glob.glob(os.path.join(CHEIO, 'filamentos_*.png'))), chunksize=8)
    for a in glob.glob(os.path.join(CHEIO, '*.json')): shutil.copy(a, LEVE)
    t = {}
    for a in glob.glob(os.path.join(LEVE, '*')): k = os.path.basename(a).split('_')[0]; t[k] = t.get(k, 0) + os.path.getsize(a) / 1e6
    print('cache_leve: %.1f MB ' % sum(t.values()), {k: round(v, 1) for k, v in t.items()})
