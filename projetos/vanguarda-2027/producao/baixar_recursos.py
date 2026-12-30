#!/usr/bin/env python3
"""Baixa os HDRIs (Poly Haven) e materiais PBR (ambientCG) usados pela coleção. Tudo CC0: livre até para TV.

  python baixar_recursos.py              HDRIs em 4K e materiais em 2K
  python baixar_recursos.py --res 2k     mais leve
  blender -b -P baixar_recursos.py       sem ter Python instalado

Vai para material/recursos/. Sem isso as cenas funcionam do mesmo jeito, com os HDRIs que já vêm no Blender.
"""
import argparse
import io
import json
import os
import sys
import urllib.request
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.environ.get("VG_RECURSOS", os.path.join(RAIZ, "material", "recursos"))
UA = {"User-Agent": "Mozilla/5.0 (vinhetas; baixador de texturas CC0)"}
# HDRI -> onde aparece
HDRI = {
    "studio_small_01": "estúdio padrão dos metais (Contagem, News, Esporte, Serviço, Papo, Motor, Mix, Viola...)",
    "spruit_sunrise": "Bom Dia: amanhecer refletido no espelho preto",
    "venice_sunset": "Comunidade: crepúsculo refletido nas peças",
}
# material -> uso
PBR = {
    "SurfaceImperfections007": "marcas de manuseio nos metais",
    "Fingerprints001": "digitais no cromo e na laca",
    "Metal009": "escovado fino das faces",
    "Metal032": "metal polido com microrriscos",
}


for _s in (sys.stdout, sys.stderr):          # console do Windows sem UTF-8: troca o acento em vez de parar o render
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")


def pega(url, limite=400 * 2**20):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        d = r.read(limite + 1)
    if len(d) > limite:
        raise ValueError("arquivo maior que o esperado")
    return d


def hdri(ident, res):
    alvo = os.path.join(PASTA, "hdri", f"{ident}_{res}.exr")
    if os.path.exists(alvo):
        return "já existe"
    d = json.loads(pega(f"https://api.polyhaven.com/files/{ident}"))["hdri"]
    f = (d.get(res) or d["2k"])["exr"]
    dados = pega(f["url"])
    import hashlib
    if f.get("md5") and hashlib.md5(dados).hexdigest() != f["md5"]:
        raise ValueError("md5 não confere")
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    with open(alvo, "wb") as s:
        s.write(dados)
    return f"{len(dados) / 2**20:.1f} MB"


def pbr(ident, res):
    alvo = os.path.join(PASTA, "pbr", ident)
    if os.path.isdir(alvo) and os.listdir(alvo):
        return "já existe"
    dados = pega(f"https://ambientcg.com/get?file={ident}_{res.upper()}-JPG.zip")
    os.makedirs(alvo, exist_ok=True)
    n = 0
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        for i in z.infolist():
            b = os.path.basename(i.filename)                 # só o nome: nada sai da pasta do material
            if b.lower().endswith((".jpg", ".png")) and i.file_size < 200 * 2**20:
                with open(os.path.join(alvo, b), "wb") as s:
                    s.write(z.read(i))
                n += 1
    return f"{n} mapas"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else (sys.argv[1:] if "blender" not in sys.argv[0].lower() else [])
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--res", default="4k", choices=["1k", "2k", "4k"])
    g = a.parse_args(argv)
    falhou = 0
    for lista, f, res in ((HDRI, hdri, g.res), (PBR, pbr, "2k" if g.res == "4k" else g.res)):
        for ident, uso in lista.items():
            try:
                print(f"{ident:26s} {f(ident, res):>12s}   {uso}", flush=True)
            except Exception as e:
                falhou += 1
                print(f"{ident:26s} falhou: {e}", flush=True)
    print(f"pasta: {PASTA}")
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    main()
