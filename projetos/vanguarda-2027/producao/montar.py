#!/usr/bin/env python3
"""Junta os quadros renderizados com o som e exporta MP4 (H.264 + AAC), um por vinheta e a coleção inteira.

Com Python e ffmpeg:   python montar.py --perfil final
Só com o Blender:      blender -b -P montar.py -- --perfil final

Som (--audio)
  nova      material/trilhas/  as trilhas recriadas. O arquivo é achado pelo número: 05*.wav, 05*.mp3, 05*.flac...
  original  material/referencia/vinhetas-2004.mp4  (guia de sincronia: cada cena sabe onde está o seu trecho)
  auto      usa a nova quando existir, senão a original (padrão)
  nenhum    sem som
"""
import argparse
import ast
import glob
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
MATERIAL = os.path.join(RAIZ, "material")
FPS = 30
PAUSA = 12                                 # quadros pretos entre uma vinheta e outra na coleção
EXT_SOM = (".wav", ".flac", ".aif", ".aiff", ".mp3", ".m4a", ".aac", ".ogg")


for _s in (sys.stdout, sys.stderr):          # console do Windows sem UTF-8: troca o acento em vez de parar o render
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(errors="replace")


def constantes(nome):
    """Lê DUR e AUDIO da cena sem importá-la (não precisa do Blender)."""
    with open(os.path.join(AQUI, "cenas", nome + ".py"), encoding="utf-8") as f:
        arv = ast.parse(f.read())
    d = {}
    for n in arv.body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("DUR", "AUDIO"):
            d[n.targets[0].id] = ast.literal_eval(n.value)
    return d


def cenas(filtro):
    todas, r = sorted(f[:-3] for f in os.listdir(os.path.join(AQUI, "cenas")) if f[0] == "v" and f.endswith(".py")), []
    for n in ([filtro] if isinstance(filtro, str) else filtro):
        n = n.strip(",").lstrip("v")
        n = n.zfill(2) if n.isdigit() else n
        r += [c for c in todas if (n == "todas" or c[1:].startswith(n)) and c not in r]
    return r


def som(nome, modo):
    """Devolve (arquivo, início em segundos) ou None."""
    if modo in ("nova", "auto"):
        for f in sorted(glob.glob(os.path.join(MATERIAL, "trilhas", nome[1:3] + "*"))):
            if f.lower().endswith(EXT_SOM):
                return f, 0.0
    if modo in ("original", "auto"):
        for f in sorted(glob.glob(os.path.join(MATERIAL, "referencia", "*"))):
            if f.lower().endswith((".mp4", ".mov", ".mkv") + EXT_SOM):
                return f, constantes(nome)["AUDIO"][0]
    return None


def aspas(p):
    """Caminho para a lista do ffmpeg: apóstrofo no nome da pasta (D'Ávila) não pode fechar as aspas."""
    return "'" + p.replace("'", "'\\''") + "'"


def quadros(pasta):
    return sorted(f for f in glob.glob(os.path.join(pasta, "[0-9][0-9][0-9][0-9].*")) if f.endswith((".png", ".exr")))


# ------------------------------------------------------------------ motores
def com_ffmpeg(fr, passo, s, dur, saida, crf):
    lista = saida + ".txt"
    with open(lista, "w", encoding="utf-8") as f:
        for q in fr:
            f.write(f"file {aspas(q)}\nduration {passo / FPS:.6f}\n")
        f.write(f"file {aspas(fr[-1])}\n")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista]
    if s:
        cmd += ["-ss", f"{s[1]:.4f}", "-t", f"{dur:.4f}", "-i", s[0]]
    cmd += ["-map", "0:v", "-r", str(FPS), "-frames:v", str(int(round(dur * FPS))), "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
            "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration=1,scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    if s:
        cmd += ["-map", "1:a", "-af", f"apad=whole_dur={dur:.4f},afade=t=out:st={max(0, dur - .08):.3f}:d=0.08", "-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    try:
        subprocess.run(cmd + [saida], check=True)
    finally:
        os.remove(lista)


def une_ffmpeg(videos, blocos, saida, crf):
    """Coleção em sequência: imagem copiada sem recompressão e som montado em PCM, para não acumular atraso."""
    ff = ["ffmpeg", "-y", "-loglevel", "error"]
    px = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", videos[0]], capture_output=True, text=True, check=True).stdout.strip()
    preto, lv, la = saida + ".preto.mp4", saida + ".v.txt", saida + ".a.txt"
    tmp = [preto, lv, la]
    subprocess.run([*ff, "-f", "lavfi", "-i", f"color=black:s={px}:r={FPS}", "-frames:v", str(PAUSA), "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", preto], check=True)
    com_som = any(b[2] for b in blocos)
    with open(lv, "w", encoding="utf-8") as v, open(la, "w", encoding="utf-8") as a:
        for i, (arq, (_, _, s, dur)) in enumerate(zip(videos, blocos)):
            ult = i == len(videos) - 1
            v.write(f"file {aspas(arq)}\n" + ("" if ult else f"file {aspas(preto)}\n"))
            if com_som:
                n = int(round((int(round(dur * FPS)) + (0 if ult else PAUSA)) * 48000 / FPS))
                w = f"{saida}.{i:02d}.wav"
                fonte = ["-ss", f"{s[1]:.4f}", "-t", f"{dur:.4f}", "-i", s[0]] if s else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
                subprocess.run([*ff, *fonte, "-vn", "-ar", "48000", "-ac", "2", "-af", f"aresample=48000,afade=t=out:st={max(0, dur - .08):.3f}:d=0.08,apad=whole_len={n},atrim=end_sample={n}", w], check=True)
                a.write(f"file {aspas(w)}\n")
                tmp.append(w)
    try:
        subprocess.run([*ff, "-f", "concat", "-safe", "0", "-i", lv] + (["-f", "concat", "-safe", "0", "-i", la, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "320k"] if com_som else ["-map", "0:v"])
                       + ["-c:v", "copy", "-movflags", "+faststart", saida], check=True)
    finally:
        for t in tmp:
            if os.path.exists(t):
                os.remove(t)


def com_blender(blocos, saida, crf):
    """blocos = [(quadros, passo, som, dur)]: monta tudo no editor de vídeo do próprio Blender."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS                     # antes de entrar qualquer som: o corte do áudio é calculado com ele
    ed = s.sequence_editor_create()
    ini = 1
    for fr, passo, sm, dur in blocos:
        n = int(round(dur * FPS))
        for i, q in enumerate(fr):
            t = ed.strips.new_image(name=os.path.basename(q), filepath=q, channel=1, frame_start=ini + i * passo)
            t.frame_final_duration = passo if i < len(fr) - 1 else max(1, n - i * passo)
        if sm:
            a = ed.strips.new_sound(name="som", filepath=sm[0], channel=2, frame_start=ini - int(round(sm[1] * FPS)))
            a.frame_offset_start = int(round(sm[1] * FPS))
            a.frame_final_duration = n
        ini += n + (PAUSA if len(blocos) > 1 else 0)
    im = bpy.data.images.load(blocos[0][0][0])
    r = s.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = im.size[0], im.size[1], 100
    s.frame_start, s.frame_end = 1, ini - 1
    if len(blocos) > 1:                    # a pausa e as trocas ficam sobre preto absoluto
        k = ed.strips.new_effect(name="preto", type="COLOR", channel=3, frame_start=1, length=ini)
        k.color = (0, 0, 0)
        k.blend_type = "ALPHA_UNDER"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.sequencer_colorspace_settings.name = "sRGB"
    if "media_type" in r.image_settings.bl_rna.properties:
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    f = r.ffmpeg
    f.format, f.codec = "MPEG4", "H264"
    f.constant_rate_factor = "PERC_LOSSLESS" if crf <= 15 else "HIGH"
    f.ffmpeg_preset = "GOOD"
    f.audio_codec, f.audio_bitrate, f.audio_mixrate = "AAC", 320, 48000
    r.filepath = saida
    r.use_file_extension = False
    r.use_sequencer = True
    bpy.ops.render.render(animation=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [a for a in sys.argv[1:]]
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--cena", nargs="+", default="todas")
    a.add_argument("--perfil", default="final")
    a.add_argument("--audio", default="auto", choices=["auto", "nova", "original", "nenhum"])
    a.add_argument("--entrada", help="pasta com uma subpasta de quadros por cena (padrão: build/<perfil>)")
    a.add_argument("--saida", help="pasta dos MP4 (padrão: build/videos/<perfil>)")
    a.add_argument("--crf", type=int, default=14, help="qualidade do H.264: menor é melhor")
    a.add_argument("--motor", default="auto", choices=["auto", "ffmpeg", "blender"])
    a.add_argument("--sem-colecao", action="store_true", help="não gera o vídeo com todas em sequência")
    g = a.parse_args(argv)
    ent = os.path.abspath(g.entrada or os.path.join(RAIZ, "build", g.perfil))
    sai = os.path.abspath(g.saida or os.path.join(RAIZ, "build", "videos", g.perfil))
    os.makedirs(sai, exist_ok=True)
    motor = g.motor if g.motor != "auto" else ("ffmpeg" if shutil.which("ffmpeg") else "blender")
    prontos, blocos = [], []
    for nome in cenas(g.cena):
        fr = quadros(os.path.join(ent, nome[1:]))
        if not fr:
            print(f"[{nome}] sem quadros em {os.path.join(ent, nome[1:])}", flush=True)
            continue
        num = [int(os.path.basename(q)[:4]) for q in fr]
        passo = num[1] - num[0] if len(num) > 1 else 1
        dur = constantes(nome)["DUR"]
        esperado = len(range(1, int(round(dur * FPS)) + 1, passo))
        if len(fr) < esperado:
            print(f"[{nome}] atenção: {len(fr)} de {esperado} quadros; o vídeo sai incompleto", flush=True)
        s = None if g.audio == "nenhum" else som(nome, g.audio)
        arq = os.path.join(sai, f"{nome[1:]}.mp4")
        if motor == "ffmpeg":
            com_ffmpeg(fr, passo, s, dur, arq, g.crf)
        else:
            com_blender([(fr, passo, s, dur)], arq, g.crf)
        prontos.append(arq)
        blocos.append((fr, passo, s, dur))
        print(f"[{nome}] {arq} · {dur:.2f}s · som: {os.path.basename(s[0]) if s else 'nenhum'}", flush=True)
    if len(prontos) > 1 and not g.sem_colecao:
        tudo = os.path.join(sai, "colecao_completa.mp4")
        if motor == "ffmpeg":
            une_ffmpeg(prontos, blocos, tudo, g.crf)
        else:
            com_blender(blocos, tudo, g.crf)
        print(f"coleção -> {tudo}", flush=True)


if __name__ == "__main__":
    main()
