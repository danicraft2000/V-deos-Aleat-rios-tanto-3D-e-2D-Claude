"""Montagem final: quadros renderizados + textos + trilha -> MP4 (H.264 + AAC).

Uso: python montagem.py                      -> vídeo inteiro (precisa dos 2160 quadros)
     python montagem.py --ate 168 --saida x.mp4 -> prévia só até o quadro 168
A fonte dos quadros é build/quadros (PNG). Se eles não existirem mais (ex.: máquina nova),
usa os vídeos por cena de ../cenas/*.mp4 que ficam guardados no GitHub.
"""
import argparse, glob, os, subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(AQUI, "build")
TOTAL, FPS = 2160, 24

ap = argparse.ArgumentParser()
ap.add_argument("--ate", type=int, default=TOTAL)
ap.add_argument("--saida", default=os.path.join(B, "the-mega-borges-world-tour-2034.mp4"))
a = ap.parse_args()

n = a.ate
dur = n / FPS
quadros = os.path.join(B, "quadros")
faltando = [f for f in range(1, n + 1) if not os.path.exists(os.path.join(quadros, f"{f:04d}.png"))]
if not faltando:
    entrada_video = ["-framerate", str(FPS), "-i", os.path.join(quadros, "%04d.png")]
else:
    cenas = sorted(glob.glob(os.path.join(AQUI, "..", "cenas", "*.mp4")))
    if not cenas:
        raise SystemExit(f"faltam {len(faltando)} quadros (o primeiro é {faltando[0]}) e não há vídeos de cena")
    lista = os.path.join(B, "cenas.txt")
    with open(lista, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(c)}'\n" for c in cenas)
    entrada_video = ["-f", "concat", "-safe", "0", "-i", lista]

filtro = (f"[0:v][1:v]overlay=format=auto,fade=t=in:st=0:d=0.5,"
          + (f"fade=t=out:st={dur - 1.0:.3f}:d=1.0," if n == TOTAL else "")
          # áudio: ganho fixo + limitador (≈ -14,6 LUFS, pico -1,7 dBTP) preserva a dinâmica da trilha melhor
          # que o loudnorm dinâmico; o AAC a 256k criava um estalo aos 63 s que não existe na trilha, a 320k some
          + f"format=yuv420p[v];[2:a]atrim=0:{dur:.3f},volume=2dB,"
          + "alimiter=limit=0.63:attack=1:release=80:level=false[a]")
cmd = (["ffmpeg", "-y", "-loglevel", "error"] + entrada_video
       + ["-framerate", str(FPS), "-i", os.path.join(B, "textos", "%04d.png"), "-i", os.path.join(B, "trilha_bruta.wav"),
          "-filter_complex", filtro, "-map", "[v]", "-map", "[a]", "-frames:v", str(n),
          "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-movflags", "+faststart",
          "-c:a", "aac", "-b:a", "320k", "-ar", "48000", a.saida])
subprocess.run(cmd, check=True)
print("vídeo:", a.saida)
