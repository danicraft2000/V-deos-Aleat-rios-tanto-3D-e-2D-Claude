"""O efeito de escurecer: três batidas de luz que caem no preto, em 34 quadros (1,13 segundo).

A curva é a mesma do vídeo de referência, medida quadro a quadro. Em cada batida entra um corte
novo, como nas aberturas de anime: nos vilões, corpo inteiro, rosto do mal e olhos; nos cenários,
o lugar todo, mais perto e um detalhe.
"""
import math
import subprocess

import numpy as np
from PIL import Image

from . import cenarios, viloes
from .caras import brilho4
from .comum import *  # noqa: F401,F403
from .elenco import ELENCO
from .modelos import MODELOS
from .motor import Tela

FPS, LARG, ALT = 30, 1920, 1080
SR = 48000
# quanto sobra de luz em cada quadro (1 = normal, 0 = preto)
QUEDA = (0.993, 0.718, 0.510, 0.239)
BATIDAS = ((1, 1, 1, *QUEDA, 0, 0, 0, 0, 0), (1, 1, 1, *QUEDA, 0, 0, 0, 0), (1, 1, 1, *QUEDA, 0, 0, 0, 0))
FOLGA = 1.16  # os planos são pintados um pouco maiores, para a câmera poder chegar perto


# ---------------------------------------------------------------------- câmera
def _aproxima(img, z, dx=0.0, dy=0.0):
    """Corta o plano com a câmera chegando perto (z = 1 mostra tudo o que cabe)."""
    w, h = img.width / z, img.height / z
    x, y = (img.width - w) / 2 + dx * img.width, (img.height - h) / 2 + dy * img.height
    x, y = min(max(x, 0), img.width - w), min(max(y, 0), img.height - h)
    return img.resize((LARG, ALT), Image.LANCZOS, box=(x, y, x + w, y + h))


def quadros(planos):
    """Os 34 quadros. Cada plano é (fundo, personagem ou None)."""
    for (fundo_, frente), luz in zip(planos, BATIDAS):
        for i, k in enumerate(luz):
            if k == 0:
                yield np.zeros((ALT, LARG, 3), np.uint8)
                continue
            u = i / 6
            tranco = (0.004, -0.003, 0.0015, 0, 0, 0, 0)[i]  # tremidinha do impacto
            img = _aproxima(fundo_, 1.0 + 0.045 * u, tranco, -tranco).convert("RGB")
            if frente is not None:
                p = _aproxima(frente, 1.0 + 0.105 * u, -tranco, tranco)
                img.paste(p, (0, 0), p)
            yield np.rint(np.asarray(img, np.float32) * k).astype(np.uint8)


# ------------------------------------------------------------------------ som
def som():
    """Três batidas graves, uma em cada corte, feitas aqui mesmo (nenhum som de outra pessoa)."""
    n = round(sum(map(len, BATIDAS)) / FPS * SR)
    r, saida, t0 = np.random.default_rng(7), np.zeros(n), 0
    for b, luz in enumerate(BATIDAS):
        a = round(t0 / FPS * SR)
        t = np.arange(n - a) / SR
        forte = 1.0 + 0.12 * b
        grave = np.sin(2 * math.pi * (44 * t + 110 / 26 * (1 - np.exp(-26 * t)))) * np.exp(-t * 7.5)
        pele = np.sin(2 * math.pi * (150 * t + 190 / 60 * (1 - np.exp(-60 * t)))) * np.exp(-t * 26)
        ruido = np.convolve(r.standard_normal(len(t)), np.ones(9) / 9, "same") * np.exp(-t * 46)
        ar = np.convolve(r.standard_normal(len(t)), np.ones(60) / 60, "same") * np.exp(-t * 9) * 1.6
        saida[a:] += forte * (0.95 * grave + 0.42 * pele + 0.55 * ruido + 0.30 * ar)
        t0 += len(luz)
    saida = np.tanh(saida * 1.15)
    fim = round(0.05 * SR)
    saida[-fim:] *= np.linspace(1, 0, fim)
    return (saida / np.abs(saida).max() * 0.92 * 32767).astype(np.int16)


# --------------------------------------------------------------------- planos
def _tela(x, y, w, reforco=2, sobra=0.0):
    """Uma tela 16:9 com o meio em (x, y) e w de largura, já com a folga da câmera.
    sobra: beirada a mais, para a sombra de quem sai da tela não errar (depois ela é cortada)."""
    esc = LARG / w * reforco
    w, h = w * FOLGA, w * FOLGA * 9 / 16
    return Tela(x - w / 2 - sobra, y - h / 2 - sobra, x + w / 2 + sobra, y + h / 2 + sobra, escala=esc)


def _foto(t, reforco=2, sobra=0.0):
    img = t.imagem(reforco)
    m = round(sobra * t.esc / reforco)
    img = img.crop((m, m, img.width - m, img.height - m)) if m else img
    tam = (round(LARG * FOLGA), round(ALT * FOLGA))
    return img if img.size == tam else img.resize(tam, Image.LANCZOS)


def _raios(cor, semente, brilho=1.0):
    """Fundo de impacto: raios de velocidade saindo do meio."""
    t = _tela(640, 360, 1280, 1)
    noite = misturar(escurecer(cor, 0.80), (14, 8, 30), 0.45)
    t.mancha("-400,-400* 1680,-400* 1680,1120* -400,1120*", noite,
             grad=("redondo", 640, 380, 60, 800, [(0, clarear(cor, 0.30 * brilho)), (0.38, cor), (1, noite)]))
    r = np.random.default_rng(semente)
    a = 0.0
    while a < 2 * math.pi:
        larg, d = r.uniform(0.012, 0.055), r.uniform(230, 420)
        x, y = 640 + d * 1.25 * math.cos(a), 370 + d * math.sin(a)
        p, q = (640 + 1300 * math.cos(a + s * larg) for s in (-1, 1)), (370 + 1300 * math.sin(a + s * larg) for s in (-1, 1))
        (x0, x1), (y0, y1) = p, q
        c, o = ((255, 255, 255), r.uniform(0.10, 0.34)) if r.random() < 0.6 else (noite, r.uniform(0.35, 0.75))
        t.mancha(f"{x},{y}* {x0},{y0}* {x1},{y1}*", c, o)
        a += larg * 2 + r.uniform(0.01, 0.10)
    return _foto(t, 1).convert("RGB")


def _desenha(nome, x, y, w, cara, antes=None, reforco=2, sobra=0.0):
    p = ELENCO[nome]
    t = _tela(x, y, w, reforco, sobra)
    if antes:
        antes(t)
    p.desenho(t, "frente", cara)
    t.contorno_geral(p.contorno)
    return _foto(t, reforco, sobra)


def _olhos(nome):
    """Meio e largura do par de olhos, nas coordenadas do desenho."""
    r = ROSTOS[nome]
    caixas = [ler(o.forma).limites() for o in r.olhos]
    x0, y0, x1, y1 = min(c[0] for c in caixas), min(c[1] for c in caixas), max(c[2] for c in caixas), max(c[3] for c in caixas)
    x = (x0 + x1) / 2
    return (704 - x if nome == "saule" else x), (y0 + y1) / 2, x1 - x0, y1 - y0


ROSTOS = {"prefeito_fake": viloes.ROSTO_PREF, "xerife_mal": viloes.ROSTO_XER, "saulo": viloes.ROSTO_SAULO, "saule": viloes.ROSTO_SAULE,
          "amongo": viloes.ROSTO_AMONGO, "dona_iguilda": viloes.ROSTO_IG, "dona_iguilda_robo": viloes.ROSTO_IG}


def _faixa_dos_olhos(nome, cor):
    """O corte dos olhos: uma faixa inclinada, com o resto da tela no escuro."""
    x, y, w, h = _olhos(nome)
    largura = max(w * 1.55, h * 2.94)
    rosto_ = _desenha(nome, x, y, largura, "mal", reforco=1, sobra=30)
    u = largura / 1280  # quantas unidades do desenho cabem numa unidade da folha
    t = _tela(640, 360, 1280)
    faixa = "-500,218* 1780,118* 1780,502* -500,602*"
    t.mancha("-400,-400* 1680,-400* 1680,1120* -400,1120*", (10, 6, 20))
    r = np.random.default_rng(len(nome))
    for i in range(46):  # riscos de velocidade no escuro
        yy, x0 = r.uniform(-60, 780), r.uniform(-300, 1200)
        c = r.uniform(200, 760)
        t.traco(f"{x0},{yy} {x0 + c},{yy - c * 100 / 2280}", r.uniform(1.5, 5), misturar(cor, (255, 255, 255), 0.35), afina=(0.0, 0.0), opac=r.uniform(0.15, 0.55))
    fundo_ = _foto(t).convert("RGB")
    t = _tela(640, 360, 1280)
    m = t.m_forma(faixa)
    t.pintar(m, escurecer(cor, 0.25), grad=("reto", 0, 160, 0, 560, [(0, escurecer(cor, 0.55)), (0.5, cor), (1, escurecer(cor, 0.55))]))
    base = _foto(t)
    mascara = Image.fromarray((np.asarray(base)[:, :, 3])).convert("L")
    base.alpha_composite(Image.composite(rosto_, Image.new("RGBA", rosto_.size), mascara))
    t = _tela(640, 360, 1280)
    for y0, y1, s in ((218, 118, -1), (602, 502, 1)):
        t.traco(f"-500,{y0} 1780,{y1}", 17, (12, 8, 22), afina=(1, 1))
        t.traco(f"-500,{y0 + s * 5} 1780,{y1 + s * 5}", 5, misturar(cor, (255, 255, 255), 0.45), afina=(1, 1))
    brilho4(t, 640 + (w * 0.42) / u, 360 - (h * 0.34) / u, 74, (255, 255, 255), 3)
    base.alpha_composite(_foto(t))
    return fundo_, base


def planos_vilao(nome):
    p, cor = ELENCO[nome], ELENCO[nome].cor
    x0, y0, x1, y1 = p.caixa
    alt = max((y1 - y0) / 0.86, (x1 - x0) / 0.86 * 9 / 16)
    chao = y1 - (y1 - y0) * 0.012

    def sombra(t):
        for k, o in ((1.0, 0.30), (0.75, 0.35)):
            t.mancha(elipse((x0 + x1) / 2, chao, (x1 - x0) * 0.62 * k, alt * 0.035 * k), (10, 4, 24), o, macio=alt * 0.006)

    a, b, c, d = MODELOS[nome].caixa_cabeca
    r = ler(ROSTOS[nome].cabeca).limites()
    meio = (r[0] + r[2]) / 2
    return ((_raios(cor, 3), _desenha(nome, (x0 + x1) / 2, (y0 + y1) / 2, alt * 16 / 9, "normal", sombra)),
            (_raios(cor, 11, 0.4), _desenha(nome, 704 - meio if nome == "saule" else meio, (b + d) / 2 + (d - b) * 0.13, (d - b) * 1.12 * 16 / 9, "mal", sobra=30)),
            _faixa_dos_olhos(nome, cor))


# onde a câmera olha em cada cenário: (x, y, largura)
CORTES = {"laboratorio": ((640, 360, 1280), (640, 330, 720), (640, 396, 340)),
          "cidade": ((640, 360, 1280), (640, 300, 720), (640, 150, 330))}


def planos_cenario(nome):
    planos = []
    for x, y, w in CORTES[nome]:
        w = min(w, 1280 / FOLGA)
        mx, my = w * FOLGA / 2, w * FOLGA * 9 / 32
        x, y = min(max(x, mx), 1280 - mx), min(max(y, my), 720 - my)
        t = _tela(x, y, w, sobra=40)
        getattr(cenarios, nome)(t)
        planos.append((_foto(t, sobra=40).convert("RGB"), None))
    return planos


NOMES = (*CORTES, *ROSTOS)


def clipe(nome, destino):
    """Pinta e grava o MP4 de um cenário ou de um vilão."""
    planos = planos_cenario(nome) if nome in CORTES else planos_vilao(nome)
    destino.parent.mkdir(parents=True, exist_ok=True)
    audio = destino.with_suffix(".s16")
    som().tofile(audio)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{LARG}x{ALT}", "-r", str(FPS), "-i", "-",
           "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", str(audio), "-vf", "scale=out_color_matrix=bt709:out_range=tv",
           "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-movflags", "+faststart", str(destino)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for q in quadros(planos):
            p.stdin.write(q.tobytes())
        p.stdin.close()
    audio.unlink()
    if p.returncode:
        raise RuntimeError(f"o ffmpeg não conseguiu gravar {destino}")
    return destino
