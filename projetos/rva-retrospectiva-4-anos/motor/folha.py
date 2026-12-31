"""Folha de revisão: quadros do vídeo já renderizado, em intervalos iguais.
   python motor/folha.py previa cena1,cena2 [passo_s] [saida.jpg]"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cv2, numpy as np
from render import CENAS, FPS, LOTE, RAIZ


def quadros(perfil, fs):
    cap, at, r = None, None, []
    for f in fs:
        l = f // LOTE * LOTE
        if l != at:
            cap, at, pos = cv2.VideoCapture(str(RAIZ / f"saida/{perfil}/lotes/{l:06d}.mp4")), l, l
        while pos < f:
            cap.grab(); pos += 1
        ok, im = cap.read(); pos += 1; r.append(im if ok else np.zeros((360, 640, 3), np.uint8))
    return r


if __name__ == "__main__":
    perfil, nomes = sys.argv[1], sys.argv[2].split(","); passo = float(sys.argv[3]) if len(sys.argv) > 3 else 1.2; saida = sys.argv[4] if len(sys.argv) > 4 else str(RAIZ / "saida/folha.jpg")
    linhas = []
    for c in CENAS:
        if c["id"] in nomes:
            fs = list(range(c["ini"], c["ini"] + c["n"], int(passo * FPS)))
            ims = [cv2.resize(i, (400, 225), interpolation=cv2.INTER_AREA) for i in quadros(perfil, fs)]
            for f, i in zip(fs, ims): cv2.putText(i, f"{c['id']} {(f - c['ini']) / FPS:.1f}", (6, 14), 0, .42, (0, 0, 0), 3); cv2.putText(i, f"{c['id']} {(f - c['ini']) / FPS:.1f}", (6, 14), 0, .42, (0, 255, 255), 1)
            ims += [np.zeros((225, 400, 3), np.uint8)] * (-len(ims) % 6); linhas += [np.hstack(ims[k:k + 6]) for k in range(0, len(ims), 6)]
    cv2.imwrite(saida, np.vstack(linhas)); print(saida, len(linhas), "linhas")
