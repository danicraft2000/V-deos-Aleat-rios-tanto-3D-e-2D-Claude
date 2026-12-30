"""Junta a imagem renderizada com a trilha masterizada e confere o resultado.

  python motor/entregar.py previa|hd|final
"""
import json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from render import FPS, PERFIS, RAIZ, TOTAL, faltando, juntar

SAIDAS = {"previa": "previa.mp4", "hd": "rva-4-anos-1080p.mp4", "final": "rva-4-anos-4k.mp4"}


def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def confere(arq):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(arq)], capture_output=True, text=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = next(s for s in j["streams"] if s["codec_type"] == "audio")
    print(f"{arq.name}: {v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']} | {v['nb_frames']} quadros | {a['codec_name']} {a['sample_rate']} Hz {a['channels']} canais | {float(j['format']['duration']):.2f} s | {int(j['format']['size']) / 1e6:.0f} MB")
    assert int(v["nb_frames"]) == TOTAL and abs(float(j["format"]["duration"]) - TOTAL / FPS) < .1 and a["sample_rate"] == "48000"


if __name__ == "__main__":
    p = sys.argv[1]; f = faltando(p)
    if f:
        sys.exit(f"ainda faltam {len(f)} lotes: {f[:10]}")
    d = RAIZ / "entrega"; d.mkdir(exist_ok=True); juntar(p); im, som = RAIZ / "saida" / p / "imagem.mp4", RAIZ / "trilha/master.wav"
    ff("-i", im, "-i", som, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", TOTAL / FPS, "-movflags", "+faststart", "-metadata", "title=Rede Vanguarda Arquivos: Evolução 2023-2027", d / SAIDAS[p]); confere(d / SAIDAS[p])
    if p == "final":                                         # master com som sem compressão e versão leve em 1080p
        ff("-i", im, "-i", som, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "pcm_s24le", "-t", TOTAL / FPS, d / "rva-4-anos-master.mov"); confere(d / "rva-4-anos-master.mov")
        ff("-i", d / SAIDAS[p], "-vf", "scale=1920:1080:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", d / SAIDAS["hd"]); confere(d / SAIDAS["hd"])
