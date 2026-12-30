"""Grava a prévia da abertura (o plano em movimento) em videos/previa-da-abertura.mp4.

    python3 previa_abertura.py                          sem som
    python3 previa_abertura.py --musica trilha.mp4      com a sua trilha
    python3 previa_abertura.py --musica gravacao.mp4 --pular 7.4
                                                        pula o começo da gravação, até a música tocar

Precisa do ffmpeg instalado.
"""
import argparse
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from estudio.abertura import FIM, QUADROS
from estudio.motor import RAIZ
from estudio.previa import FPS, GUARDA, gravar_pedaco, pintar_folha


def main():
    ap = argparse.ArgumentParser(description="Grava a prévia da abertura.")
    ap.add_argument("--musica", help="arquivo de som ou de vídeo com a trilha")
    ap.add_argument("--pular", type=float, default=0.0, help="segundos do arquivo antes de a música começar")
    ap.add_argument("--saida", default=str(RAIZ / "videos" / "previa-da-abertura.mp4"))
    op = ap.parse_args()
    t0, total, n = time.time(), round(FIM * FPS), 16
    cortes = [round(total * i / n) for i in range(n + 1)]
    pedacos = [(a, b, GUARDA / f"pedaco{i:02d}.mp4") for i, (a, b) in enumerate(zip(cortes, cortes[1:]))]
    with ProcessPoolExecutor(max_workers=4) as equipe:
        list(equipe.map(pintar_folha, range(len(QUADROS))))
        print(f"[ 20% pronto] {len(QUADROS)} quadros pintados", flush=True)
        feitos = 0
        for f in as_completed([equipe.submit(gravar_pedaco, p) for p in pedacos]):
            feitos += f.result()
            print(f"[{20 + 78 * feitos // total:3d}% pronto] {feitos} de {total} imagens do vídeo", flush=True)
    lista = GUARDA / "lista.txt"
    lista.write_text("".join(f"file '{p[2].name}'\n" for p in pedacos))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista)]
    if op.musica:
        cmd += ["-ss", str(op.pular), "-t", str(FIM), "-i", op.musica, "-map", "0:v", "-map", "1:a", "-af", f"afade=t=out:st={FIM - 1.5}:d=1.5", "-c:a", "aac", "-b:a", "192k"]
    subprocess.run([*cmd, "-c:v", "copy", "-movflags", "+faststart", op.saida], check=True)
    print(f"Pronto em {time.time() - t0:.0f} s: {op.saida}")


if __name__ == "__main__":
    main()
