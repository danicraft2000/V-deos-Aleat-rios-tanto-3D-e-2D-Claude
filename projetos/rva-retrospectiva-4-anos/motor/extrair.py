"""Extrai os trechos de fontes/trechos.json para cache/trechos/<id>.npy (BGR, 30 fps) e o áudio de arquivo em WAV."""
import concurrent.futures as cf, json, pathlib, subprocess
import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DEST = RAIZ / "cache" / "trechos"
DEST.mkdir(parents=True, exist_ok=True)
CAT = json.loads((RAIZ / "fontes" / "catalogo_drive.json").read_text())
T = {k: v for k, v in json.loads((RAIZ / "fontes" / "trechos.json").read_text()).items() if k[0] != "_"}


def um(item):
    nome, (n, ini, dur, *rec) = item
    alvo = DEST / f"{nome}.npy"
    c = CAT[n]
    w, h = c["w"], c["h"]
    vf = []
    if rec and w / h > 1.4:
        w = int(h * 4 / 3) // 2 * 2
        vf.append(f"crop={w}:{h}")
    ah = min(h, 540)
    aw = round(w * ah / h / 2) * 2
    ah = ah // 2 * 2
    if not alvo.exists():
        vf += ["yadif=deint=interlaced", "fps=30", f"scale={aw}:{ah}:flags=lanczos"]
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ini), "-t", str(dur), "-i", str(RAIZ / "fontes/drive" / f"{c['id']}.mp4"),
                            "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "bgr24", "-threads", "1", "-"], capture_output=True).stdout
        q = np.frombuffer(r, np.uint8).reshape(-1, ah, aw, 3)
        np.save(alvo, q)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ini), "-t", str(dur), "-i", str(RAIZ / "fontes/drive" / f"{c['id']}.mp4"),
                        "-vn", "-ac", "2", "-ar", "48000", str(DEST / f"{nome}.wav")])
    q = np.load(alvo, mmap_mode="r")
    return nome, q.shape, float(q[len(q) // 2].mean())


with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(um, T.items()))
(DEST / "indice.json").write_text(json.dumps({n: list(s) for n, s, _ in res}))
print(len(res), "trechos,", sum(s[0] for _, s, _ in res), "quadros;", "vazios/escuros:", [n for n, s, m in res if s[0] < 5 or m < 4])
