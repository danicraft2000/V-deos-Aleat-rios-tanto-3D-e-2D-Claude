"""Miniatura comemorativa (3840x2160 e 1280x720), feita com o mesmo motor 3D.   python motor/capa.py a|b|tela"""
import pathlib, sys
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "motor"), str(RAIZ / "cenas")]
from base import *
from PIL import Image

VS = ["agenda", "rva_vinheta", "plantao", "inst2018", "news", "interprog25", "memoria1", "previsao", "q500_f", "flip_news", "imaginaria27", "jv_c"]
TH = ["3vjRIz9HRWI", "H-V5n10yON0", "88B42O7Rz_c", "YXeaIXaw0jY", "prw9VVBHuWU", "vFWYUGFdow0", "9lWI-3-2IkE", "MkxJrbYo9kk"]


def capa(q):
    q.camera((.35, -7.6, .35), (.35, 0, .12), 40, mao=0, foco=7.0, abertura=.006); q.obt = 0
    q.fundo(1, corA=(.03, .02, .09), corB=(.008, .006, .022), corC=(.5, .25, .8), forca=1.25)
    q.estudio(caixaA=(1.6, 1.55, 1.5), caixaB=(.7, .95, 1.5), ceu=(.3, .35, .5)); q.chao(-1.75, rugoso=.14, reflexo=1.0)
    for l in range(4):
        for c in range(9):
            g = math.radians((c - 4) * 13.5); i = l * 9 + c
            tx = q.m.thumb(TH[(i * 3) % 8]) if i % 3 == 1 else q.m.video(VS[(i * 5) % 12], 2.2 + acaso(i) * 2)
            quadro_foto(q, tx, T(11 * math.sin(g) + .3, 11 * math.cos(g) - 5.2, -1.05 + l * 1.42) @ R("z", -math.degrees(g)), (2.35, 1.32), brilho=.40, borda=.008)
    for i in range(10):
        a = math.tau * i / 10 + .15
        q.feixe((-1.95, .6, .1), (-1.95 + 6 * math.sin(a), 1.8, .1 + 6 * math.cos(a)), .05, .7, lin3(ARCO[i]), .42)
    M = T(-1.95, 0, .12) @ S(1.62) @ R("z", 12)
    q.objeto("disco4", M, brilho=1.2); q.objeto("rva", M @ T(0, -.27, -.02) @ S(.50), brilho=1.12)
    q.luz((-2, -5, 3), (1, 1, 1), 7); q.luz((-5, -2, 0), (.4, .6, 1), 6); q.luz((2, -3, -.5), (1, .5, .3), 5)
    q.poeira((1, 1, 1), 1.5, .014, arco=1)
    q.pos(grao=0, vinheta=.5, bloom=.5, aberra=.0008, anamorf=.35)
    q.forma(1475, 540, 1100, 1080, (0, 0, 0, 0), cor2=(0, 0, 0, .72))
    titulo_capa(q, 1372)


def titulo_capa(q, x, k=1.0, sobe=0):
    """Poucas palavras e letras grandes: a miniatura precisa ser lida no tamanho de um selo."""
    y = lambda v: 700 + (v - 700) * k - sobe
    q.titulo("4 ANOS", x, y(560), 240 * k, fonte="preta", arco=1, arcoX=.05, arcoL=.85, sombra=1)
    q.titulo("REDE VANGUARDA", x, y(676), 97 * k, fonte="preta", sombra=1); q.titulo("ARQUIVOS", x, y(780), 97 * k, fonte="preta", sombra=1, esp=.13)
    q.titulo("2023 — 2027", x, y(872), 66 * k, fonte="preta", cor=OURO, sombra=1, esp=.08)


def tela_tv(q):
    """Imagem que aparece acesa na TV da miniatura B."""
    q.camera((0, -6.2, 0), (0, 0, 0), 30, mao=0, foco=6, abertura=0); q.obt = 0
    q.fundo(1, corA=(.02, .015, .08), corB=(.008, .006, .03), corC=(.3, .2, .9), forca=1.6)
    q.estudio(caixaA=(1.6, 1.55, 1.5), caixaB=(.7, .95, 1.5), ceu=(.4, .45, .6))
    for i in range(10):
        a = math.tau * i / 10 + .15
        q.feixe((0, .6, 0), (6 * math.sin(a), 1.8, 6 * math.cos(a)), .05, .8, lin3(ARCO[i]), .9)
    M = S(1.55) @ R("z", 6); q.objeto("disco4", M, brilho=1.25); q.objeto("rva", M @ T(0, -.27, -.02) @ S(.50), brilho=1.15)
    q.luz((-2, -5, 3), (1, 1, 1), 8); q.luz((3, -3, -1), (1, .6, .3), 5); q.pos(grao=0, vinheta=.2, bloom=.4, aberra=0, anamorf=0)


def capa_tv(q):
    """Miniatura B: quadro do Blender como fundo e o título por cima."""
    q.camera((0, -10, 0), (0, 0, 0), 40, mao=0, foco=10, abertura=0); q.obt = 0; q.fundo(0, corA=(0, 0, 0), corB=(0, 0, 0), corC=(0, 0, 0))
    h = 2 * 10 * math.tan(math.radians(20)); q.tela(q.m.imagem("cache/capa_tv.png"), np.eye(4), (h * 16 / 9, h), modo=4, raio=0, borda=0, brilho=1.25)
    q.pos(grao=0, vinheta=.3, bloom=.55, aberra=.0006, anamorf=.2)
    q.forma(1460, 540, 1000, 1080, (0, 0, 0, 0), cor2=(0, 0, 0, .55))
    titulo_capa(q, 1478, .80, 205)


def salva(q, nome):
    """PNG em 4K e em 1280x720, este com menos de 2 MB (limite do YouTube)."""
    im = Image.fromarray(q.render()); d = RAIZ / "entrega"; d.mkdir(exist_ok=True); im.save(d / f"{nome}-4k.png", optimize=True)
    p = d / f"{nome}.png"; im = im.resize((1280, 720), Image.LANCZOS); im.save(p, optimize=True)
    if p.stat().st_size >= 2_000_000:
        im.quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(p, optimize=True)
    print(p, im.size, p.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    o = sys.argv[1] if len(sys.argv) > 1 else "a"
    if o == "tela":                                          # depois: python blender/capa_tv.py cache/tela_capa.png cache/capa_tv.png
        q = Motor(1440, 1080, 1.0, 4).quadro(7.3); q.tl = 99.0; tela_tv(q); Image.fromarray(q.render()).save(RAIZ / "cache/tela_capa.png")
    else:
        q = Motor(3840, 2160, 1.0, 4).quadro(7.3); q.tl = 99.0; (capa if o == "a" else capa_tv)(q); salva(q, "miniatura-4-anos" if o == "a" else "miniatura-4-anos-tv")
