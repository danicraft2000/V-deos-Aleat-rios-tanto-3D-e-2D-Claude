"""Render longo: todas as tomadas em sequência, retomando de onde parou.

Cada tomada roda num processo próprio (render.py). Quando uma tomada fica completa,
vira um vídeo em build/cenas/NN_nome.mp4. O andamento fica em build/progresso.log
(um quadro por linha) e build/render_tudo.log. Rode: python render_tudo.py
"""
import json, os, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
def ler_tomadas():
    """Lê a lista TOMADAS de cena/tomadas.py sem importar o Blender."""
    import ast
    arv = ast.parse(open(os.path.join(AQUI, "cena", "tomadas.py"), encoding="utf-8").read())
    for no in arv.body:
        if isinstance(no, ast.Assign) and getattr(no.targets[0], "id", "") == "TOMADAS":
            return ast.literal_eval(no.value)
    raise RuntimeError("TOMADAS não encontrado")


TOMADAS = ler_tomadas()

PY = sys.executable
QUADROS = os.path.join(AQUI, "build", "quadros")
CENAS = os.path.join(AQUI, "build", "cenas")
LOG = os.path.join(AQUI, "build", "render_tudo.log")
os.makedirs(QUADROS, exist_ok=True)
os.makedirs(CENAS, exist_ok=True)


def log(msg):
    with open(LOG, "a") as fh:
        fh.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")


def faltam(a, b):
    return [f for f in range(a, b + 1) if not os.path.exists(os.path.join(QUADROS, f"{f:04d}.png"))]


def video_da_cena(nome, a, b):
    saida = os.path.join(CENAS, f"{nome}.mp4")
    if os.path.exists(saida):
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-start_number", str(a),
           "-i", os.path.join(QUADROS, "%04d.png"), "-frames:v", str(b - a + 1),
           "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", saida + ".tmp.mp4"]
    subprocess.run(cmd, check=True)
    os.replace(saida + ".tmp.mp4", saida)
    log(f"cena {nome}: vídeo pronto")


log("início do render longo")
for nome, a, b in TOMADAS:
    for tentativa in range(3):
        if not faltam(a, b):
            break
        log(f"cena {nome}: renderizando ({len(faltam(a, b))} quadros pendentes, tentativa {tentativa + 1})")
        r = subprocess.run([PY, os.path.join(AQUI, "render.py"), "--", "--tomada", nome, "--res", "1280x720", "--amostras", "16"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:
            log(f"cena {nome}: ERRO {r.returncode}: {r.stderr[-800:]}")
    if faltam(a, b):
        log(f"cena {nome}: FALHOU, seguindo para a próxima")
        continue
    try:
        video_da_cena(nome, a, b)
    except subprocess.CalledProcessError as e:
        log(f"cena {nome}: erro no ffmpeg {e}")
log("fim do render longo")
