"""Baixa a pasta do Drive para fontes/drive/ (fora do git). Pode ser interrompido e retomado."""
import concurrent.futures as cf, json, os, pathlib, sys, time
import gdown

PASTA = os.environ.get("RVA_DRIVE") or sys.exit("Defina RVA_DRIVE com o id da pasta do Drive")
RAIZ = pathlib.Path(__file__).resolve().parent.parent
DEST = RAIZ / "fontes" / "drive"
DEST.mkdir(parents=True, exist_ok=True)
lista = [{"id": f.id, "nome": f.path} for f in gdown.download_folder(id=PASTA, skip_download=True, quiet=True)]
(RAIZ / "fontes" / "drive_lista.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1))


def baixar(f):
    alvo = DEST / f"{f['id']}.mp4"
    if alvo.exists():
        return f, "já existia"
    for tentativa in range(3):
        try:
            parcial = DEST / f"{f['id']}.parcial"
            if gdown.download(id=f["id"], output=str(parcial), quiet=True):
                parcial.rename(alvo)
                return f, f"{alvo.stat().st_size / 1e6:.1f} MB"
        except Exception as e:
            erro = f"{type(e).__name__}: {str(e)[:120]}"
        time.sleep(4 * (tentativa + 1))
    return f, "FALHOU " + erro


with cf.ThreadPoolExecutor(3) as ex:
    for n, (f, r) in enumerate(ex.map(baixar, lista), 1):
        print(f"{n}/{len(lista)} {n * 100 // len(lista)}% {r} | {f['nome'][:70]}", flush=True)
