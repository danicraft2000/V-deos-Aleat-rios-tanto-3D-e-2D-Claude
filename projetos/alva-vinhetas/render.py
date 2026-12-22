"""Renderiza as vinhetas ALVA no Cycles (Blender como módulo Python).

  python render.py --cena 7                         todos os quadros da vinheta 7 (continua de onde parou)
  python render.py --cena 1-20                      o pacote inteiro
  python render.py --cena 7 --previa 0,50,110       só esses quadros, já com o acabamento, em saida/previas/
  python render.py --cena 7 --res 3840x1632 --spp 64 --gpu --todos     versão 4K na placa de vídeo

Nos trechos calmos de cada vinheta só um quadro sim, um não é renderizado; o montar.py cria o do meio.
Use --todos para renderizar tudo.
"""
import argparse
import contextlib
import importlib
import json
import math
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)


def lista(txt):
    r = []
    for p in str(txt).split(','):
        a, _, b = p.partition('-')
        r += range(int(a), int(b or a) + 1)
    return r


@contextlib.contextmanager
def quieto():
    """Cala as mensagens do Blender (elas saem direto no terminal, fora do Python)."""
    sys.stdout.flush()
    velho = os.dup(1)
    nulo = os.open(os.devnull, os.O_WRONLY)
    os.dup2(nulo, 1)
    try:
        yield
    finally:
        sys.stdout.flush()
        os.dup2(velho, 1)
        os.close(velho)
        os.close(nulo)


def carregar(num):
    nome = next((f[:-3] for f in sorted(os.listdir(os.path.join(AQUI, 'cenas'))) if f.startswith(f'v{num:02d}_')), None)
    if not nome:
        raise SystemExit(f'Não existe a cena {num}.')
    return importlib.import_module('cenas.' + nome)


def pulados(c):
    """Quadros que a montagem consegue criar a partir dos vizinhos (trechos calmos, um sim, um não)."""
    r = set()
    for a, b in c.calmos:
        f0, f1 = math.ceil(a * 24), min(c.n - 1, math.floor(b * 24))
        r |= set(range(f0 + 1, f1 - (f1 - f0) % 2, 2))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cena', required=True)
    ap.add_argument('--res', default='1440x612', help='2.35:1, formato de cinema')
    ap.add_argument('--spp', type=int, default=0, help='amostras por pixel (0 = o padrão da cena)')
    ap.add_argument('--previa', default='')
    ap.add_argument('--gpu', action='store_true')
    ap.add_argument('--fios', type=int, default=0, help='núcleos usados (0 = todos)')
    ap.add_argument('--saida', default=os.path.join(AQUI, 'saida'))
    ap.add_argument('--todos', action='store_true', help='renderiza também os quadros que seriam interpolados')
    ap.add_argument('--limite', type=float, default=0, help='para depois de tantos segundos (o resto fica para a próxima)')
    a = ap.parse_args()
    res = tuple(int(x) for x in a.res.split('x'))
    ini = time.time()
    for num in lista(a.cena):
        t0 = time.time()
        with quieto():
            mod = carregar(num)
            c = mod.montar()
            c.motor(res, a.spp or getattr(c, 'spp', 4), a.gpu, a.fios)
        if a.previa:
            from nucleo import pos
            import cv2
            pasta = os.path.join(a.saida, 'previas')
            os.makedirs(pasta, exist_ok=True)
            tm = time.time() - t0
            for f in [min(int(x), c.n - 1) for x in a.previa.split(',')]:
                t1 = time.time()
                exr = os.path.join(pasta, f'v{num:02d}_{f:04d}.exr')
                with quieto():
                    d = c.renderizar_quadro(f, exr)
                im, nb = pos.ler(exr)
                if c.luzinhas:
                    im = pos.luzes_ao_longe(im, nb, c.luzinhas, d['camera'], f / 24)
                r = pos.acabar(im, c.pos, f / 24, c.dur, f, nb, d.get('centelha'), res)
                cv2.imwrite(exr[:-4] + '.jpg', r[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
                os.remove(exr)
                print(f'v{num:02d} quadro {f}/{c.n - 1}: {time.time() - t1:.1f} s (montagem {tm:.1f} s)', flush=True)
            continue
        pasta = os.path.join(a.saida, 'quadros', f'v{num:02d}')
        os.makedirs(pasta, exist_ok=True)
        arq_dados = os.path.join(pasta, 'dados.json')
        dados = json.load(open(arq_dados)) if os.path.exists(arq_dados) else {}
        fora = set() if a.todos else pulados(c)
        dados.update(pos=c.pos, dur=c.dur, n=c.n, programa=mod.PROGRAMA, pulados=sorted(fora), luzes=c.luzinhas, quadros=dados.get('quadros', {}))
        falta = [f for f in range(c.n) if f not in fora and (str(f) not in dados['quadros'] or not os.path.exists(os.path.join(pasta, f'{f:04d}.exr')))]
        for i, f in enumerate(falta):
            with quieto():
                dados['quadros'][str(f)] = c.renderizar_quadro(f, os.path.join(pasta, f'{f:04d}.exr'))
            if i % 6 == 5 or i == len(falta) - 1:
                with open(arq_dados + '.tmp', 'w') as g:
                    json.dump(dados, g)
                os.replace(arq_dados + '.tmp', arq_dados)
            if a.limite and time.time() - ini > a.limite:
                with open(arq_dados, 'w') as g:
                    json.dump(dados, g)
                print(f'PAUSA v{num:02d}: {len(dados["quadros"])}/{c.n - len(fora)} quadros', flush=True)
                return
        print(f'OK v{num:02d} {mod.PROGRAMA}: {c.n - len(fora)} quadros, {time.time() - t0:.0f} s nesta rodada', flush=True)


if __name__ == '__main__':
    main()
