"""Monta os vídeos: limpa a cintilação, cria os quadros interpolados, faz o acabamento de filme e junta a trilha.

  python montar.py --cena 7          saida/videos/07_sessao.mp4
  python montar.py --cena 1-20       todas, quatro ao mesmo tempo
  python montar.py --pacote          junta as vinhetas prontas em saida/videos/alva_pacote_completo.mp4
"""
import argparse
import json
import os
import re
import subprocess
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import cv2
import numpy as np

from nucleo import pos

AQUI = os.path.dirname(os.path.abspath(__file__))
TELA = (1920, 1080)
IMAGEM = (1920, 816)                                      # 2.35:1 dentro do 16:9
VAO = 9                                                   # quadros pretos entre as vinhetas no pacote
X264 = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-tune', 'film', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-video_track_timescale', '24000']


def lista(txt):
    r = []
    for p in str(txt).split(','):
        a, _, b = p.partition('-')
        r += range(int(a), int(b or a) + 1)
    return r


def apelido(txt):
    t = unicodedata.normalize('NFKD', txt).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', t).strip('_')


class Quadros:
    """Entrega cada quadro já limpo: soma os vizinhos alinhados pelo movimento e cria os que não foram renderizados."""

    def __init__(self, pasta, dados):
        self.pasta, self.d = pasta, dados
        self.feitos = sorted(int(f) for f in dados['quadros'])
        self.fluxo = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.ler = lru_cache(8)(self._ler)
        self.cinza = lru_cache(10)(self._cinza)
        self.mov = lru_cache(12)(self._mov)
        self.limpo = lru_cache(4)(self._limpo)

    def _ler(self, f):
        im, nb = pos.ler(os.path.join(self.pasta, f'{f:04d}.exr'))
        im = np.log2(1 + 8 * np.clip(np.nan_to_num(im), 0, 90))           # em luz logarítmica, um ponto muito claro não domina a média
        return im if nb is None else np.concatenate([im, nb[..., None]], -1)

    def _cinza(self, f):
        g = self.ler(f)[..., :3] @ pos.LUMA
        return (np.clip(cv2.GaussianBlur(g, (0, 0), .8) / 5.2, 0, 1) * 255).astype(np.uint8)

    def _mov(self, a, b):
        return self.fluxo.calc(self.cinza(a), self.cinza(b), None)

    @staticmethod
    def leva(im, campo):
        h, w = campo.shape[:2]
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        return cv2.remap(im, x + campo[..., 0], y + campo[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def _limpo(self, f):
        cur = self.ler(f)
        soma, peso = cur.copy(), np.ones(cur.shape[:2] + (1,), np.float32)
        i = self.feitos.index(f)
        for j in (i - 1, i + 1):
            if 0 <= j < len(self.feitos) and abs(self.feitos[j] - f) <= 2:
                n = self.feitos[j]
                viz = self.leva(self.ler(n), self.mov(f, n))
                dif = cv2.GaussianBlur(np.abs(viz[..., :3] - cur[..., :3]).mean(-1), (0, 0), 1.6)
                k = (.62 * np.exp(-(dif / .085) ** 2))[..., None]        # só soma onde os dois quadros concordam
                soma += viz * k
                peso += k
        return soma / peso

    @staticmethod
    def _detalhe(im, a, b):
        """A média de dois quadros sai um pouco macia. Devolve o detalhe fino, na medida do que os vizinhos têm em cada região."""
        def fino(x):
            d = x[..., :3] - cv2.GaussianBlur(x[..., :3], (0, 0), 1.1)
            return d, cv2.GaussianBlur((d * d).mean(-1), (0, 0), 10)
        d, e = fino(im)
        ganho = np.sqrt(.5 * (fino(a)[1] + fino(b)[1]) / (e + 1e-7))
        im = im.copy()
        im[..., :3] += d * (np.clip(ganho, 1, 1.7) - 1)[..., None]
        return im

    def quadro(self, f):
        """Devolve (imagem linear, neblina, dados da centelha), já com as luzes distantes, se a cena tiver."""
        q = self.d['quadros']
        if str(f) in q:
            im, ce, cam = self.limpo(f), q[str(f)].get('centelha'), q[str(f)].get('camera')
        else:
            a = max(x for x in self.feitos if x < f)
            b = min(x for x in self.feitos if x > f)
            ab, ba = self.mov(a, b), self.mov(b, a)
            im = self._detalhe(.5 * (self.leva(self.limpo(a), .25 * (ba - ab)) + self.leva(self.limpo(b), .25 * (ab - ba))), self.limpo(a), self.limpo(b))
            ca, cb = q[str(a)].get('centelha'), q[str(b)].get('centelha')
            ce = [(x + y) / 2 for x, y in zip(ca, cb)] if ca and cb else None
            ka, kb = q[str(a)].get('camera'), q[str(b)].get('camera')
            cam = [(x + y) / 2 for x, y in zip(ka, kb)] if ka and kb else None
        lin = np.maximum((np.exp2(im[..., :3]) - 1) / 8, 0)
        nb = im[..., 3] if im.shape[2] > 3 else None
        if self.d.get('luzes') and cam:
            lin = pos.luzes_ao_longe(lin, nb, self.d['luzes'], cam, f / 24)
        return lin, nb, ce


def montar(num, saida, so=None):
    cv2.setNumThreads(1)
    pasta = os.path.join(saida, 'quadros', f'v{num:02d}')
    dados = json.load(open(os.path.join(pasta, 'dados.json')))
    fonte = Quadros(pasta, dados)
    os.makedirs(os.path.join(saida, 'videos'), exist_ok=True)
    arq = os.path.join(saida, 'videos', f'{num:02d}_{apelido(dados["programa"])}.mp4')
    som = os.path.join(saida, 'trilha', f'{num:02d}.wav')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{TELA[0]}x{TELA[1]}', '-r', '24', '-i', '-']
    if os.path.exists(som):
        cmd += ['-i', som, '-c:a', 'aac', '-b:a', '256k', '-t', f'{dados["n"] / 24:.5f}']
    cmd += [*X264, '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', arq]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    quadro = np.zeros((TELA[1], TELA[0], 3), np.uint8)
    y0 = (TELA[1] - IMAGEM[1]) // 2
    for f in range(dados['n']) if so is None else so:
        im, nb, ce = fonte.quadro(f)
        quadro[y0:y0 + IMAGEM[1]] = pos.acabar(im, dados['pos'], f / 24, dados['dur'], f, nb, ce, IMAGEM)
        p.stdin.write(quadro.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f'O ffmpeg falhou na vinheta {num}.')
    return arq


def pacote(saida):
    """Junta as vinhetas prontas, com um respiro preto entre elas e a trilha contínua."""
    pasta = os.path.join(saida, 'videos')
    vs = sorted(f for f in os.listdir(pasta) if re.match(r'\d\d_', f))
    preto = os.path.join(pasta, 'preto.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', f'color=black:s={TELA[0]}x{TELA[1]}:r=24', '-frames:v', str(VAO), *X264, preto], check=True)
    lst = os.path.join(pasta, 'lista.txt')
    mudos = [os.path.join(pasta, 'mudo_' + v) for v in vs]          # sem o som, que começa um tico antes da imagem e atrasaria tudo
    for v, m in zip(vs, mudos):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(pasta, v), '-map', '0:v', '-c', 'copy', m], check=True)
    with open(lst, 'w') as g:
        g.write(''.join(f"file '{os.path.basename(m)}'\nfile 'preto.mp4'\n" for m in mudos))
    arq = os.path.join(pasta, 'alva_pacote_completo.mp4')
    som = os.path.join(saida, 'trilha', 'pacote.wav')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-i', lst]
    cmd += ['-i', som, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k'] if os.path.exists(som) else ['-an']
    subprocess.run([*cmd, '-c:v', 'copy', '-movflags', '+faststart', arq], check=True)
    for x in (preto, lst, *mudos):
        os.remove(x)
    return arq


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--cena', default='')
    ap.add_argument('--pacote', action='store_true')
    ap.add_argument('--saida', default=os.path.join(AQUI, 'saida'))
    ap.add_argument('--processos', type=int, default=4)
    a = ap.parse_args()
    if a.cena:
        with ProcessPoolExecutor(a.processos) as ex:
            for r in ex.map(montar, lista(a.cena), [a.saida] * 99):
                print('pronto:', r, flush=True)
    if a.pacote:
        print('pronto:', pacote(a.saida))
