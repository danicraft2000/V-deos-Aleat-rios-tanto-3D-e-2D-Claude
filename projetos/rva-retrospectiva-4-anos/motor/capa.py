"""Miniatura comemorativa (3840x2160 e 1280x720), feita com o mesmo motor 3D.   python motor/capa.py"""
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
            quadro_foto(q, tx, T(11 * math.sin(g) + .3, 11 * math.cos(g) - 5.2, -1.05 + l * 1.42) @ R("z", -math.degrees(g)), (2.35, 1.32), brilho=.62, borda=.008)
    for i in range(10):
        a = math.tau * i / 10 + .15
        q.feixe((-1.95, .6, .1), (-1.95 + 6 * math.sin(a), 1.8, .1 + 6 * math.cos(a)), .05, .7, lin3(ARCO[i]), .42)
    M = T(-1.95, 0, .12) @ S(1.62) @ R("z", 12)
    q.objeto("disco4", M, brilho=1.2); q.objeto("rva", M @ T(0, -.27, -.02) @ S(.50), brilho=1.12)
    q.luz((-2, -5, 3), (1, 1, 1), 7); q.luz((-5, -2, 0), (.4, .6, 1), 6); q.luz((2, -3, -.5), (1, .5, .3), 5)
    q.poeira((1, 1, 1), 1.5, .014, arco=1)
    q.pos(grao=.008, vinheta=.5, bloom=.5, aberra=.0008, anamorf=.35)
    q.forma(1475, 540, 1100, 1080, (0, 0, 0, 0), cor2=(0, 0, 0, .62))
    q.titulo("4 ANOS", 1410, 552, 226, fonte="preta", arco=1, arcoX=.05, arcoL=.85, sombra=.9)
    q.titulo("REDE VANGUARDA", 1410, 662, 84, fonte="preta", sombra=.9); q.titulo("ARQUIVOS", 1410, 752, 84, fonte="preta", sombra=.9, esp=.12)
    q.titulo("A EVOLUÇÃO  •  2023 — 2027", 1410, 835, 46, fonte="bold", cor=OURO, sombra=.9, esp=.06)


if __name__ == "__main__":
    m = Motor(3840, 2160, 1.0, 4); q = m.quadro(7.3); q.tl = 99.0; capa(q)
    im = Image.fromarray(q.render()); d = RAIZ / "entrega"; d.mkdir(exist_ok=True)
    im.save(d / "miniatura-4-anos-4k.png"); im.resize((1280, 720), Image.LANCZOS).save(d / "miniatura-4-anos.jpg", quality=93)
    print(d / "miniatura-4-anos.jpg")
