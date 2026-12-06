"""Logo da The Mega Borges como imagem: PNG com fundo transparente (e uma versão em fundo escuro).

Uso: python logo_png.py   -> ../logo/the-mega-borges-logo.png e ../logo/the-mega-borges-logo-fundo-escuro.png
"""
import os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bpy  # noqa: E402
from cena import tomadas, ambiente  # noqa: E402

PASTA = os.path.join(AQUI, "..", "logo")
os.makedirs(PASTA, exist_ok=True)
tomadas.preparar("11b_logo")
sc = bpy.context.scene
ambiente.configurar_render(2400, 1350, 48, borrao=False)
sc.frame_set(2160)
bpy.app.handlers.frame_change_pre.clear()
sc.render.filepath = os.path.join(PASTA, "the-mega-borges-logo-fundo-escuro.png")
bpy.ops.render.render(write_still=True)
bpy.data.objects["logo_fundo_plano"].hide_render = True
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = os.path.join(PASTA, "the-mega-borges-logo.png")
bpy.ops.render.render(write_still=True)
# recorta em volta do logo (no vídeo ele fica mais alto, para caber os textos embaixo)
from PIL import Image  # noqa: E402
t = Image.open(os.path.join(PASTA, "the-mega-borges-logo.png"))
x0, y0, x1, y1 = t.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
t.crop((x0 - 70, y0 - 70, x1 + 70, y1 + 70)).save(os.path.join(PASTA, "the-mega-borges-logo.png"), optimize=True)
e = Image.open(os.path.join(PASTA, "the-mega-borges-logo-fundo-escuro.png"))
e.crop((x0 - y0 - 60, 0, x1 + y0 + 60, y1 + y0)).save(os.path.join(PASTA, "the-mega-borges-logo-fundo-escuro.png"), optimize=True)
print("logo pronto em", os.path.abspath(PASTA))
