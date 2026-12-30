"""Grava a abertura animada, com o encerramento, em videos/abertura-animada.mp4.

    python3 abertura_animada.py                            o filme inteiro, em 1920 x 1080, sem som
    python3 abertura_animada.py --musica trilha.mp4        com a sua trilha
    python3 abertura_animada.py --musica gravacao.mp4 --pular 7.4
                                                           pula o começo da gravação, até a música tocar
    python3 abertura_animada.py --rascunho                 pequeno e rápido, só para conferir
    python3 abertura_animada.py --de 85 --ate 100          só um pedaço (em segundos)

Se parar no meio, é só rodar de novo: ele continua de onde estava. Quando mudar algum desenho,
use --recomecar para gravar tudo outra vez.

Precisa do ffmpeg instalado.
"""
import argparse
import shutil
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from estudio.animacao import FPS, GUARDA, TOTAL, gravar_pedaco, juntar, pedacos
from estudio.motor import RAIZ


def relogio(s):
    return f"{int(s) // 60} min {int(s) % 60:02d} s" if s >= 60 else f"{s:.0f} s"


def main():
    ap = argparse.ArgumentParser(description="Grava a abertura animada.")
    ap.add_argument("--musica", help="arquivo de som ou de vídeo com a trilha")
    ap.add_argument("--pular", type=float, default=0.0, help="segundos do arquivo antes de a música começar")
    ap.add_argument("--de", type=float, default=0.0, help="começa neste segundo do filme")
    ap.add_argument("--ate", type=float, help="para neste segundo do filme")
    ap.add_argument("--rascunho", action="store_true", help="640 x 360, para conferir rápido")
    ap.add_argument("--qualidade", type=int, default=19, help="menor = melhor e mais pesado (o normal é 19)")
    ap.add_argument("--nucleos", type=int, default=4, help="quantos quadros são desenhados ao mesmo tempo")
    ap.add_argument("--recomecar", action="store_true", help="apaga o que já foi gravado antes")
    ap.add_argument("--saida", type=Path)
    op = ap.parse_args()

    escala, a, b = 0.5 if op.rascunho else 1.5, round(op.de * FPS), TOTAL if op.ate is None else min(TOTAL, round(op.ate * FPS))
    saida = op.saida or RAIZ / "videos" / ("abertura-rascunho.mp4" if op.rascunho else "abertura-animada.mp4")
    pasta = GUARDA / f"{escala}-{op.qualidade}"
    if op.recomecar and pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    lista = [(x, y, escala, op.qualidade, pasta / f"{x:05d}-{y:05d}.mp4") for x, y in pedacos(a, b)]
    prontos = sum(y - x for x, y, *_, p in lista if p.exists())
    falta, feitos, t0 = [p for p in lista if not p[-1].exists()], prontos, time.time()
    if prontos:
        print(f"[{100 * prontos // (b - a):3d}% pronto] {prontos} quadros já estavam gravados", flush=True)
    with ProcessPoolExecutor(max_workers=op.nucleos) as equipe:
        for f in as_completed([equipe.submit(gravar_pedaco, p) for p in falta]):
            feitos += f.result()
            passou, resta = time.time() - t0, b - a - feitos
            print(f"[{100 * feitos // (b - a):3d}% pronto] {feitos} de {b - a} quadros, faltam {resta} (mais ou menos {relogio(passou / (feitos - prontos) * resta)})", flush=True)
    juntar([p[-1] for p in lista], saida, op.musica, op.pular, a, b)
    print(f"Pronto em {relogio(time.time() - t0)}: {saida}")


if __name__ == "__main__":
    main()
