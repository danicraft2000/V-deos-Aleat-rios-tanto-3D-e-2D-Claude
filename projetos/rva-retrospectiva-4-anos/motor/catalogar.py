"""Cataloga fontes/drive: duração, formato, data gravada no arquivo e folha de contato (6 quadros por vídeo)."""
import concurrent.futures as cf, json, pathlib, subprocess
import cv2, numpy as np

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DRIVE, CACHE = RAIZ / "fontes" / "drive", RAIZ / "cache" / "folhas"
CACHE.mkdir(parents=True, exist_ok=True)
lista = json.loads((RAIZ / "fontes" / "drive_lista.json").read_text())


def um(par):
    n, f = par
    arq = DRIVE / f"{f['id']}.mp4"
    p = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(arq)], capture_output=True, text=True)
    if p.returncode or not arq.exists():
        return {**f, "n": n, "erro": p.stderr[:200] or "ausente"}
    j = json.loads(p.stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), {})
    dur = float(j["format"]["duration"])
    quadros = []
    for k in range(6):
        t = dur * (k + .5) / 6
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(arq), "-frames:v", "1", "-vf",
                            "scale=256:144:force_original_aspect_ratio=decrease,pad=256:144:(ow-iw)/2:(oh-ih)/2", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        quadros.append(np.frombuffer(r, np.uint8).reshape(144, 256, 3) if len(r) == 256 * 144 * 3 else np.zeros((144, 256, 3), np.uint8))
    img = np.hstack(quadros)
    img = cv2.copyMakeBorder(img, 20, 0, 0, 0, cv2.BORDER_CONSTANT, value=(40, 25, 10))
    cv2.putText(img, f"#{n:02d} {dur:.0f}s {v.get('width')}x{v.get('height')}  {f['nome'][:110]}".encode("ascii", "ignore").decode(), (4, 15), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(CACHE / f"{n:02d}.png"), img)
    return {**f, "n": n, "dur": round(dur, 2), "w": v.get("width"), "h": v.get("height"), "fps": v.get("r_frame_rate"), "sar": v.get("sample_aspect_ratio"),
            "audio": any(s["codec_type"] == "audio" for s in j["streams"]), "criado": j["format"].get("tags", {}).get("creation_time")}


with cf.ThreadPoolExecutor(4) as ex:
    cat = list(ex.map(um, enumerate(lista)))
(RAIZ / "fontes" / "catalogo_drive.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1))
print(len(cat), "vídeos;", sum("erro" in c for c in cat), "com erro;", round(sum(c.get("dur", 0) for c in cat) / 60, 1), "min no total")
for i in range(0, len(cat), 11):
    fs = [cv2.imread(str(CACHE / f"{c['n']:02d}.png")) for c in cat[i:i + 11] if "erro" not in c]
    cv2.imwrite(str(CACHE / f"pagina_{i // 11}.jpg"), np.vstack(fs), [1, 85])
