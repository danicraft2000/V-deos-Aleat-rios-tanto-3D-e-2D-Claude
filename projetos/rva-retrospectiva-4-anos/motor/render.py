"""Renderizador da retrospectiva: lotes independentes, retomada automática e detecção de hardware.

  python motor/render.py info                         mostra o computador e o perfil escolhido
  python motor/render.py storyboard                   folha com um quadro por cena
  python motor/render.py quadros 3.5,12 [--cena id]   quadros soltos em PNG
  python motor/render.py video --perfil previa|hd|final [--cena id]
  python motor/render.py verificar --perfil final     procura lotes e quadros ausentes
"""
import argparse, importlib, json, os, pathlib, shutil, subprocess, sys, time

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "motor"), str(RAIZ / "cenas")]
TL = json.loads((RAIZ / "timeline.json").read_text())
FPS, QC, LOTE = TL["fps"], TL["quadros_compasso"], 72
CENAS, _f = [], 0
for c in TL["cenas"]:
    CENAS.append({**c, "ini": _f, "n": c["compassos"] * QC})
    _f += CENAS[-1]["n"]
TOTAL = _f
PERFIS = {"previa": dict(W=640, H=360, escala=1.0, msaa=0, crf=24, preset="veryfast"),
          "hd": dict(W=1920, H=1080, escala=1.0, msaa=4, crf=15, preset="veryfast"),
          "final": dict(W=3840, H=2160, escala=2 / 3, msaa=4, crf=14, preset="veryfast")}


def hardware():
    h = dict(nucleos=os.cpu_count(), ram_gb=round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30) if hasattr(os, "sysconf") else 8, nvidia=None)
    if shutil.which("nvidia-smi"):
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True)
        h["nvidia"] = r.stdout.strip() or None
    h["processos"] = 2 if h["nvidia"] else max(1, min(h["nucleos"], int(h["ram_gb"] // 2.5)))
    h["codificador"] = "libx264"
    return h


def cena_de(f):
    return next(c for c in reversed(CENAS) if f >= c["ini"])


class Palco:
    def __init__(s, W, H, escala, msaa, **_):
        from motor import Motor
        s.m = Motor(W, H, escala, msaa)
        s.fn = {}
        for a in sorted((RAIZ / "cenas").glob("c[0-9]*.py")):
            s.fn.update({k: v for k, v in vars(importlib.import_module(a.stem)).items() if callable(v)})
        s.ult = None

    def monta(s, f):
        c = cena_de(f); q = s.m.quadro(f / FPS); q.tl = (f - c["ini"]) / FPS
        s.fn[c["id"]](q, (f - c["ini"]) / FPS, c["n"] / FPS)
        return c, q

    def quadro(s, f):
        c = cena_de(f)
        if s.ult != f - 1 or f == c["ini"]:                     # começo de lote ou corte: câmera anterior correta
            s.m.vp_ant = s.monta(f - 1)[1].VP if f > c["ini"] else None
        _, q = s.monta(f); s.ult = f
        return q.render()


def quadros_do(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(arq)], capture_output=True, text=True).stdout.strip().strip(",")
    return int(r) if r.isdigit() else 0


def lotes(cena=None):
    return [f for f in range(0, TOTAL, LOTE) if not cena or cena_de(f)["id"] in cena.split(",")]


def faltando(perfil, cena=None):
    d = RAIZ / "saida" / perfil / "lotes"
    return [f for f in lotes(cena) if not (d / f"{f:06d}.mp4").exists() or quadros_do(d / f"{f:06d}.mp4") != min(LOTE, TOTAL - f)]


def trabalhador(perfil, fila):
    p = PERFIS[perfil]; d = RAIZ / "saida" / perfil / "lotes"; d.mkdir(parents=True, exist_ok=True)
    palco = Palco(**p)
    for f0 in fila:
        trava, alvo = d / f"{f0:06d}.trava", d / f"{f0:06d}.mp4"
        try:
            os.close(os.open(trava, os.O_CREAT | os.O_EXCL))    # outro processo já pegou este lote?
        except FileExistsError:
            continue
        if alvo.exists():                                       # outro processo terminou este lote enquanto este trabalhava
            trava.unlink(missing_ok=True); continue
        tmp = d / f"{f0:06d}.tmp.mp4"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{p['W']}x{p['H']}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                               "-c:v", "libx264", "-preset", p["preset"], "-crf", str(p["crf"]), "-pix_fmt", "yuv420p", "-g", "30", "-threads", "1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(tmp)], stdin=subprocess.PIPE)
        for f in range(f0, min(f0 + LOTE, TOTAL)):
            ff.stdin.write(palco.quadro(f).tobytes())
        ff.stdin.close()
        if ff.wait() == 0:
            tmp.rename(alvo)
        trava.unlink(missing_ok=True)


def video(perfil, cena, procs):
    d = RAIZ / "saida" / perfil / "lotes"; d.mkdir(parents=True, exist_ok=True)
    for t in d.glob("*.tr*"):
        t.unlink()
    alvo = len(lotes(cena)); falta = faltando(perfil, cena); t0 = time.time(); n0 = len(falta)
    print(f"{perfil}: {alvo} lotes, faltam {n0}, {procs} processos", flush=True)
    amb = {**os.environ, "LP_NUM_THREADS": str(max(1, os.cpu_count() // procs))}
    ps = [subprocess.Popen([sys.executable, __file__, "_trab", "--perfil", perfil, "--fila", ",".join(map(str, falta))], env=amb) for _ in range(procs)] if falta else []
    ult = -1
    while any(p.poll() is None for p in ps):
        time.sleep(3)
        feitos = sum((d / f"{f:06d}.mp4").exists() for f in falta)
        if feitos != ult and feitos:
            ult = feitos; pct = (alvo - n0 + feitos) * 100 / alvo
            print(f"{pct:5.1f}% pronto | {(alvo - n0 + feitos) * LOTE}/{alvo * LOTE} quadros | restam {(time.time() - t0) / feitos * (n0 - feitos) / 60:.0f} min", flush=True)
    f = faltando(perfil, cena)
    print("COMPLETO: nenhum quadro ausente" if not f else f"AUSENTES: lotes {f}", flush=True)
    return not f


def lista(perfil):
    """Lista de lotes para o ffmpeg ler como um vídeo só, sem precisar de cópia intermediária."""
    a = RAIZ / "saida" / perfil / "lista.txt"
    a.write_text("".join(f"file 'lotes/{f:06d}.mp4'\n" for f in lotes())); return a


def juntar(perfil, saida=None):
    d = RAIZ / "saida" / perfil; lista(perfil)
    saida = saida or d / "imagem.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(d / "lista.txt"), "-c", "copy", str(saida)], check=True)
    print(saida, quadros_do(saida), "de", TOTAL, "quadros")


def folha(itens, nome, W=640, H=360, col=4):
    from PIL import Image, ImageDraw, ImageFont
    p = Palco(W, H, 1.0, 4); ims = []
    ft = ImageFont.truetype(str(RAIZ / "fontes/tipografia/Jost-Bold.ttf"), 20)
    for f, rot in itens:
        t0 = time.time(); im = Image.new("RGB", (W, H + 30), (16, 18, 26)); im.paste(Image.fromarray(p.quadro(f)), (0, 30))
        ImageDraw.Draw(im).text((8, 1), f"{rot}", (255, 214, 90), ft); ims.append(im)
    from math import ceil
    fo = Image.new("RGB", (W * min(col, len(ims)), (H + 30) * ceil(len(ims) / col)))
    for i, im in enumerate(ims):
        fo.paste(im, (i % col * W, i // col * (H + 30)))
    (RAIZ / "saida").mkdir(exist_ok=True); fo.save(RAIZ / "saida" / nome, quality=90); print(RAIZ / "saida" / nome, fo.size)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("cmd"); a.add_argument("tempos", nargs="?"); a.add_argument("--perfil", default="previa"); a.add_argument("--cena"); a.add_argument("--fila"); a.add_argument("--procs", type=int); a.add_argument("--nome", default="quadros.jpg"); a.add_argument("--col", type=int, default=4); a.add_argument("--larg", type=int, default=640)
    o = a.parse_args(); hw = hardware()
    tc = lambda f: f"{f // 1800}:{f / 30 % 60:04.1f}"
    if o.cmd == "info":
        print(json.dumps(hw, indent=1)); print(len(CENAS), "cenas,", TOTAL, "quadros,", tc(TOTAL))
    elif o.cmd == "_trab":
        trabalhador(o.perfil, [int(x) for x in o.fila.split(",")])
    elif o.cmd == "video":
        ok = video(o.perfil, o.cena, o.procs or hw["processos"]); ok and not o.cena and o.perfil != "final" and juntar(o.perfil)
    elif o.cmd == "verificar":
        print("ausentes:", faltando(o.perfil, o.cena) or "nenhum")
    elif o.cmd == "juntar":
        juntar(o.perfil)
    elif o.cmd == "storyboard":
        folha([(c["ini"] + int(c["n"] * .55), f"{tc(c['ini'])}  {c['cap']} · {c['id']}") for c in CENAS], "storyboard.jpg")
    elif o.cmd == "quadros":
        fs = []
        for c in CENAS:
            if o.cena and c["id"] in o.cena.split(","):
                for x in o.tempos.split(","):
                    k = float(x[:-1]) / 100 * c["n"] if x.endswith("%") else float(x) * FPS
                    if k < c["n"]:
                        fs.append((c["ini"] + int(k), f"{c['id']} {k / FPS:.1f}s"))
        folha(fs, o.nome, o.larg, o.larg * 9 // 16, o.col)
