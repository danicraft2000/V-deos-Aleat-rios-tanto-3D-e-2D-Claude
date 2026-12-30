"""Procura pixels mortos (pretos ou estourados isolados) em quadros 4K de amostra.

  python motor/pente.py [cena,cena] [quadros por cena] [pasta para gravar os quadros]
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cv2, numpy as np
from render import CENAS, PERFIS, Palco


def mortos(im):
    g = im.astype(np.int16).max(2); m = cv2.medianBlur(im.max(2), 5).astype(np.int16)
    return np.argwhere((m - g > 110) & (g < 25))


if __name__ == "__main__":
    so = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "todas" else None; n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    p = Palco(**PERFIS["final"])
    for c in CENAS:
        if so and c["id"] not in so:
            continue
        for k in range(n):
            f = c["ini"] + int(c["n"] * (k + .6) / n); im = p.quadro(f); r = mortos(im)
            print(f"{c['id']:12} {(f - c['ini']) / 30:5.1f}s  suspeitos: {len(r)} {r[:3].tolist()}", flush=True)
            if len(sys.argv) > 3:
                cv2.imwrite(f"{sys.argv[3]}/{c['id']}_{k}.jpg", im[..., ::-1], [1, 92])
