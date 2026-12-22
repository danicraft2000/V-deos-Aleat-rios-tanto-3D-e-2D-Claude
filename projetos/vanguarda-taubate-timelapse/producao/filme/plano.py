"""Plano de renderização: quais placas, com que sol, e a fila que executa tudo com relatório de andamento.

uso: python -m filme.plano lista | fila <python> [trabalhadores] [nomes...]
"""
import json
import os
import subprocess
import sys
import threading
import time
import numpy as np
from .atmosfera import posicao_sol

AQUI = os.path.dirname(os.path.abspath(__file__))
PROD = os.path.abspath(os.path.join(AQUI, '..'))
BUILD = os.path.abspath(os.path.join(PROD, '..', 'build'))
DATAS = {'ago': (8, 21), 'ver': (1, 15), 'inv': (7, 5)}


def caminho(data, *trechos, elmin=.9):
    """posições do sol ao longo de um dia; trechos = (h0, h1, n) com passo próprio (None = nascer/pôr do sol)."""
    m, d = DATAS[data]
    h = np.linspace(4, 20, 4000)
    _, el, _ = posicao_sol(2003, m, d, h)
    ok = h[el > elmin]
    t = np.concatenate([np.linspace(max(ok[0], h0 or 0), min(ok[-1], h1 or 24), n) for h0, h1, n in trechos])
    az, el, _ = posicao_sol(2003, m, d, t)
    return [(round(float(a), 2), round(float(e), 2)) for a, e in zip(az, el)]


DIA = ('ago', (None, 15.6, 16), (15.9, None, 14))       # dia de agosto, com passo mais fino no fim da tarde
HEROI = ('ver', (None, 7.4, 4))                         # manhã de verão: sol de frente para a fachada
# nome: (cena, câmera, [(data, trechos...)...], rebotes, opções)
PLACAS = {
    'W1980': ('c1980', 'W', [('ago', (None, None, 40))], 6, {}),
    'A2003': ('c2003', 'A', [DIA, HEROI], 6, {}),
    'B2003': ('c2003', 'B', [('ver', (None, 16.5, 18)), ('ago', (15.0, None, 8))], 5, {}),
    'A1998': ('c1998', 'A', [DIA, HEROI], 6, {}),
    'A1988': ('c1988', 'A', [DIA, HEROI], 6, {}),
    'W1988': ('c1988', 'W', [('ago', (None, None, 32))], 6, {}),
    'B2011': ('c2011', 'B', [('ver', (None, 16.5, 22)), ('ago', (15.0, None, 5))], 5, {}),
    'A2011': ('c2011', 'A', [DIA, HEROI], 6, {}),
    'B2026': ('c2026', 'B', [('ver', (None, 16.5, 12))], 4, {}),
    'A2026': ('c2026', 'A', [('ago', (None, None, 20)), HEROI], 5, {}),
    'P1998': ('c1998', 'P', [('ver', (None, 9.5, 12))], 3, {'oculta': 'carro_'}),
    'G2003': ('c2003', 'G', [('ver', (None, 10.0, 12))], 3, {'oculta': 'carro_'}),
    'G2011': ('c2011', 'G', [('ver', (None, 10.0, 12))], 3, {'oculta': 'carro_'}),
    'T2026': ('c2026', 'T', [('inv', (14.5, None, 12))], 3, {}),
    'A2003bloco': ('c2003bloco', 'A', [('ago', (None, None, 20))], 4, {}),
    'A2003reboco': ('c2003reboco', 'A', [('ago', (None, None, 20))], 4, {}),
    'W2026': ('c2026', 'W', [('ago', (None, None, 16))], 4, {}),
    'A1980': ('c1980', 'A', [('ago', (None, None, 16)), HEROI], 4, {}),
    'W1998': ('c1998', 'W', [('ago', (None, None, 14))], 4, {}),
    'W2003': ('c2003', 'W', [('ago', (None, None, 14))], 4, {}),
    'W2011': ('c2011', 'W', [('ago', (None, None, 14))], 4, {}),
}


def sois(nome):
    L, fx = [], {}
    for data, *trechos in PLACAS[nome][2]:
        c = caminho(data, *trechos)
        fx[data if data not in fx else data + '2'] = (len(L), len(L) + len(c))
        L += c
    return L, fx


def rebotes(nome):
    L, fx = sois(nome)
    n = PLACAS[nome][3]
    a, b = list(fx.values())[0]
    r = [L[int(round(i))] for i in np.linspace(a, b - 1, n)]
    for a, b in list(fx.values())[1:]:
        r += [L[a], L[b - 1]]
    return r


def comando(nome, py, extra=()):
    cena, cam, _, _, op = PLACAS[nome]
    pasta = os.path.join(BUILD, 'placas', nome)
    os.makedirs(pasta, exist_ok=True)
    L, fx = sois(nome)
    json.dump(fx, open(os.path.join(pasta, 'faixas.json'), 'w'))
    tx = lambda q: ';'.join(f'{a},{e}' for a, e in q)
    return [py, 'placas.py', os.path.join(BUILD, 'cenas', cena + '.blend'), cam, pasta, 'dados,direto,rebote,base', 'sois=' + tx(L), 'rebotes=' + tx(rebotes(nome))] + [f'{k}={v}' for k, v in op.items()] + list(extra), pasta


def fila(py, n, nomes):
    log = open(os.path.join(BUILD, 'placas', 'fila.log'), 'a')
    nomes = [q for q in nomes if not os.path.exists(os.path.join(BUILD, 'placas', q, 'pronta'))]
    tot, feitas, t0, tr, tentou = len(nomes), [], time.time(), threading.Lock(), {}

    def diz(m):
        print(m, flush=True)
        log.write(m + '\n')
        log.flush()

    def trab():
        while True:
            with tr:
                if not nomes:
                    return
                q = nomes.pop(0)
            t = time.time()
            c, pasta = comando(q, py)
            r = subprocess.run(c, cwd=PROD, capture_output=True, text=True)
            if r.returncode == 0:
                r = subprocess.run([py, '-m', 'filme.placa', pasta], cwd=PROD, capture_output=True, text=True)
            if r.returncode:
                diz(f'ERRO {q} (código {r.returncode}): ' + (r.stderr or r.stdout)[-600:])
                with tr:
                    tentou[q] = tentou.get(q, 0) + 1
                    if tentou[q] < 3:
                        nomes.append(q)
                continue
            open(os.path.join(pasta, 'pronta'), 'w').write('ok')
            with tr:
                feitas.append(q)
                f = len(feitas)
            resta = (time.time() - t0) / f * (tot - f)
            diz(f'PRONTA {q} em {time.time() - t:.0f}s | {100 * f // tot}% ({f}/{tot}), faltam ~{resta / 60:.0f} min')
    ts = [threading.Thread(target=trab) for _ in range(n)]
    [q.start() for q in ts]
    [q.join() for q in ts]
    diz('FILA TERMINADA')


if __name__ == '__main__':
    if sys.argv[1] == 'lista':
        for q in PLACAS:
            L, fx = sois(q)
            print(q, len(L), fx, 'rebotes', len(rebotes(q)))
    else:
        fila(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2, sys.argv[4:] or list(PLACAS))
