"""Grava o efeito de escurecer (1,13 segundo) dos 2 cenários e dos 7 vilões, na pasta videos/efeito-escurecer/.

    python3 efeito_escurecer.py              todos, e mais um vídeo com todos em sequência
    python3 efeito_escurecer.py amongo saulo só estes

Precisa do ffmpeg instalado.
"""
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from estudio.escurecer import NOMES, clipe
from estudio.motor import RAIZ

PASTA = RAIZ / "videos" / "efeito-escurecer"


def main():
    pedidos = sys.argv[1:] or list(NOMES)
    errados = [n for n in pedidos if n not in NOMES]
    if errados:
        sys.exit(f"Não conheço {', '.join(errados)}. Os nomes são: {', '.join(NOMES)}")
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=3) as equipe:
        feitos = [equipe.submit(clipe, n, PASTA / f"{n}.mp4") for n in pedidos]
        for i, f in enumerate(as_completed(feitos), 1):
            print(f"[{100 * i // len(pedidos):3d}% pronto] {f.result().name}", flush=True)
    if len(sys.argv) == 1:  # todos em sequência
        lista = PASTA / "lista.txt"
        lista.write_text("".join(f"file '{n}.mp4'\n" for n in NOMES))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(PASTA / "todos-em-sequencia.mp4")], check=True)
        lista.unlink()
    print(f"Pronto! {len(pedidos)} vídeos em {time.time() - t0:.0f} s, na pasta {PASTA}")


if __name__ == "__main__":
    main()
