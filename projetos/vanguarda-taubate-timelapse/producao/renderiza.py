"""Renderiza todos os quadros do filme em paralelo, informa a % pronta e monta o vídeo final.

uso: python renderiza.py [processos] [tomada ...]      # continua de onde parou; quadros prontos não são refeitos
     python renderiza.py monta                         # só junta quadros + trilha em ../build/*.mp4
     python renderiza.py adianta                       # enquanto as placas renderizam: faz as tomadas que já têm todas as placas
                                                       # (se existir ../build/aprovadas.txt, só as tomadas listadas ali)
"""
import os
import subprocess
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
os.chdir(AQUI)
sys.path.insert(0, AQUI)
from filme import roteiro as R

BUILD = os.path.join(AQUI, '..', 'build')
SAIDA = os.path.join(BUILD, 'alto-de-sao-pedro-1080p.mp4')


def prontos(nome):
    d = os.path.join(R.QUADROS, nome)
    return len([f for f in os.listdir(d) if f.endswith('.jpg') and not f.endswith('.tmp.jpg')]) if os.path.isdir(d) else 0


def rende(n, nomes):
    ts = [(q, c) for q, c in R.FILME if not nomes or any(x in q for x in nomes)]
    fila = []
    for q, c in ts:
        k = max(1, round(c.n / 64)) if q != '15_recapitula' else 6
        fila += [(q, f'{a + 1}/{k}') for a in range(k)]
    tot = sum(c.n for _, c in ts)
    ini, t0, tr, erros, vezes = sum(prontos(q) for q, _ in ts), time.time(), threading.Lock(), [], {}

    def trab():
        while True:
            with tr:
                if not fila:
                    return
                q, p = fila.pop(0)
            r = subprocess.run([sys.executable, '-m', 'filme.roteiro', 'rende', q, p], capture_output=True, text=True, env=dict(os.environ, NUCLEOS='1', OMP_NUM_THREADS='1'))
            if r.returncode:
                vezes[q, p] = vezes.get((q, p), 0) + 1
                print(f'ERRO {q} {p} (código {r.returncode}): {r.stderr[-700:]}', flush=True)
                with tr:                                             # falta de memória é passageira: tenta de novo, até 4 vezes
                    (fila if vezes[q, p] < 4 else erros).append((q, p))
                continue
            f = sum(prontos(a) for a, _ in ts)
            v = (f - ini) / (time.time() - t0)
            print(f'{100 * f // tot}% pronto: {f} de {tot} quadros, faltam {tot - f} (~{(tot - f) / max(v, 1e-6) / 60:.0f} min) | {q} {p}', flush=True)
    th = [threading.Thread(target=trab) for _ in range(n)]
    [t.start() for t in th]
    [t.join() for t in th]
    print('RENDER TERMINADO', 'com erros: ' + str(erros) if erros else 'sem erros', flush=True)
    return not erros


def livre():
    """memória disponível em MB."""
    return int(next(q for q in open('/proc/meminfo') if q.startswith('MemAvailable')).split()[1]) // 1024


def adianta():
    """uma tomada por vez, em prioridade baixa; larga e tenta depois se a memória ficar curta."""
    tot, espera, lista = sum(c.n for _, c in R.FILME), {}, os.path.join(BUILD, 'aprovadas.txt')
    while True:
        falta = [(q, c) for q, c in R.FILME if prontos(q) < c.n]
        if not falta:
            break
        aprovadas = open(lista).read().split() if os.path.exists(lista) else [q for q, _ in falta]
        pode = [q for q, _ in falta if q in aprovadas and all(os.path.exists(os.path.join(BUILD, 'placas', a, 'pronta')) for a in R.PLACAS_DE[q]) and espera.get(q, 0) < time.time()]
        if not pode or livre() < 3000:
            time.sleep(10)
            continue
        q = pode[0]
        p = subprocess.Popen(['nice', '-n', '15', sys.executable, '-m', 'filme.roteiro', 'rende', q], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, NUCLEOS='1', OMP_NUM_THREADS='1'))
        while p.poll() is None:
            time.sleep(.5)
            if livre() < 1000:
                p.kill()
                p.wait()
                espera[q] = time.time() + 45
                print(f'PAUSA {q}: memória curta', flush=True)
        if p.returncode not in (0, -9):
            print(f'ERRO {q}: {p.stdout.read()[-600:]}', flush=True)
            espera[q] = time.time() + 900
        elif p.returncode == 0:
            f = sum(prontos(a) for a, _ in R.FILME)
            print(f'TOMADA {q} pronta | {100 * f // tot}% dos quadros ({f} de {tot})', flush=True)
    print('ADIANTA TERMINADO', flush=True)


def monta():
    seq = os.path.join(BUILD, 'sequencia')
    os.makedirs(seq, exist_ok=True)
    for f in os.listdir(seq):
        os.unlink(os.path.join(seq, f))
    k = 0
    for q, c in R.FILME:
        for i in range(c.n):
            f = os.path.join(R.QUADROS, q, f'{i:05d}.jpg')
            if not os.path.exists(f):
                raise SystemExit(f'falta o quadro {i} de {q}')
            os.symlink(os.path.abspath(f), os.path.join(seq, f'{k:05d}.jpg'))
            k += 1
    som = os.path.join(BUILD, 'trilha.wav')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', som, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    lufs = float(r[r.rindex('I:') + 2:].split()[0])
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-framerate', '24', '-i', os.path.join(seq, '%05d.jpg'), '-i', som, '-map', '0:v', '-map', '1:a',
                    '-vf', 'scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', '26M', '-bufsize', '52M', '-tune', 'film', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-af', f'volume={-14 - lufs:.2f}dB,alimiter=limit=.88:attack=4:release=60:level=false', '-ar', '48000', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', SAIDA], check=True)      # -14 LUFS, o volume do YouTube
    print('VIDEO', SAIDA, k, 'quadros', f'{os.path.getsize(SAIDA) / 1e6:.0f} MB, trilha de {lufs} para -14 LUFS')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'monta':
        monta()
    elif a and a[0] == 'adianta':
        adianta()
    else:
        n = int(a.pop(0)) if a and a[0].isdigit() else os.cpu_count()
        if rende(n, a) and not a:
            monta()
