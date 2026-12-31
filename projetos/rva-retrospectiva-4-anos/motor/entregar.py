"""Junta a imagem renderizada com a trilha masterizada e confere o resultado.

  python motor/entregar.py previa|hd|final
  python motor/entregar.py compacto      4K em H.265 num arquivo só de menos de 400 MB, para mandar pela internet
  python motor/entregar.py partes        divide o 4K em H.264 em partes de 350 MB; o JUNTAR-4K.bat devolve o arquivo idêntico
"""
import hashlib, json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from render import FPS, RAIZ, TOTAL, faltando, lista

SAIDAS = {"previa": "previa.mp4", "hd": "rva-4-anos-1080p.mp4", "final": "rva-4-anos-4k.mp4", "compacto": "rva-4-anos-4k-compacto.mp4"}
PARTE = 350 * 2 ** 20


def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def confere(arq):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(arq)], capture_output=True, text=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = next(s for s in j["streams"] if s["codec_type"] == "audio")
    print(f"{arq.name}: {v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']} | {v['nb_frames']} quadros | {a['codec_name']} {a['sample_rate']} Hz {a['channels']} canais | {float(j['format']['duration']):.2f} s | {int(j['format']['size']) / 1e6:.0f} MB")
    assert int(v["nb_frames"]) == TOTAL and abs(float(j["format"]["duration"]) - TOTAL / FPS) < .1 and a["sample_rate"] == "48000"


def partes():
    """Corta o arquivo em pedaços de bytes: nada é recomprimido, e a junção é conferida aqui mesmo."""
    d = RAIZ / "entrega/4k-em-partes"; d.mkdir(parents=True, exist_ok=True); inteiro, soma, nomes = hashlib.sha256(), hashlib.sha256(), []
    for v in d.iterdir():
        v.unlink()
    with open(RAIZ / "entrega" / SAIDAS["final"], "rb") as a:
        while b := a.read(PARTE):
            inteiro.update(b); nomes.append(f"rva-4k-parte-{len(nomes) + 1}.bin"); (d / nomes[-1]).write_bytes(b)
    for n in nomes:
        soma.update((d / n).read_bytes())
    assert soma.digest() == inteiro.digest()
    linhas = ["@echo off", 'cd /d "%~dp0"', "echo Juntando as partes do video em 4K...", f'copy /b {"+".join(nomes)} {SAIDAS["final"]}', "echo Pronto: " + SAIDAS["final"], "pause", ""]
    (d / "JUNTAR-4K.bat").write_bytes("\r\n".join(linhas).encode("ascii")); print(len(nomes), "partes conferidas, sha256", soma.hexdigest())


if __name__ == "__main__":
    p = sys.argv[1]
    if p == "partes":
        sys.exit(partes())
    f = faltando("final" if p == "compacto" else p)
    if f:
        sys.exit(f"ainda faltam {len(f)} lotes: {f[:10]}")
    d = RAIZ / "entrega"; d.mkdir(exist_ok=True); im, som = ["-f", "concat", "-safe", "0", "-i", lista("final" if p == "compacto" else p)], RAIZ / "trilha/master.wav"
    meta = ["-metadata", "title=Rede Vanguarda Arquivos: Evolução 2023-2027", "-movflags", "+faststart"]
    som_aac = ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", TOTAL / FPS]
    if p == "compacto":
        ff("-progress", RAIZ / "saida/progresso.txt", *im, "-i", som, "-map", "0:v", "-map", "1:a", "-c:v", "libx265", "-preset", "fast", "-b:v", "9900k", "-tag:v", "hvc1", "-x265-params", "log-level=error:keyint=60",
           "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", *som_aac, *meta, d / SAIDAS[p]); confere(d / SAIDAS[p]); sys.exit()
    if p != "final":
        ff(*im, "-i", som, "-map", "0:v", "-map", "1:a", "-c:v", "copy", *som_aac, *meta, d / SAIDAS[p]); confere(d / SAIDAS[p]); sys.exit()
    # master: imagem como saiu do render (cerca de 150 Mbps) e som sem compressão
    ff(*im, "-i", som, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "pcm_s24le", "-t", TOTAL / FPS, d / "rva-4-anos-master.mov"); confere(d / "rva-4-anos-master.mov")
    # YouTube em 4K (até 45 Mbps, o recomendado para 2160p30) e versão leve em 1080p, numa leitura só
    bt = ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-profile:v", "high", "-g", "60"]
    ff("-progress", RAIZ / "saida/progresso.txt", *im, "-i", som, "-filter_complex", "[0:v]split[a][b];[b]scale=1920:1080:flags=lanczos[c]",
       "-map", "[a]", "-map", "1:a", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-maxrate", "45M", "-bufsize", "90M", *bt, *som_aac, *meta, d / SAIDAS["final"],
       "-map", "[c]", "-map", "1:a", "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-maxrate", "14M", "-bufsize", "28M", *bt, *som_aac, *meta, d / SAIDAS["hd"])
    confere(d / SAIDAS["final"]); confere(d / SAIDAS["hd"])
