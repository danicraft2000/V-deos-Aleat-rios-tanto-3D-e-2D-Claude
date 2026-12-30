"""Baixa as thumbnails do canal listadas em fontes/catalogo_canal.json."""
import concurrent.futures as cf, io, json, pathlib
import requests
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DEST = RAIZ / "fontes" / "thumbs"
DEST.mkdir(exist_ok=True)


def um(v):
    alvo = DEST / f"{v['id']}.jpg"
    if alvo.exists():
        return 1
    for q in ("maxresdefault", "sddefault", "hqdefault"):
        r = requests.get(f"https://i.ytimg.com/vi/{v['id']}/{q}.jpg", timeout=20)
        if r.ok and len(r.content) > 3000:
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            w, h = im.size
            if abs(w / h - 4 / 3) < .02:      # sd/hq vêm com barras: volta ao 16:9 original
                im = im.crop((0, int(h * .125), w, int(h * .875)))
            im.thumbnail((1280, 720))
            im.save(alvo, quality=92)
            return 1
    return 0


cat = json.loads((RAIZ / "fontes" / "catalogo_canal.json").read_text())
with cf.ThreadPoolExecutor(4) as ex:
    print(sum(ex.map(um, cat)), "de", len(cat), "thumbnails")
