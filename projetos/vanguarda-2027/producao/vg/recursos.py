"""Localiza HDRIs e texturas PBR (CC0). Ordem de busca:
1) material/recursos/ (baixados por baixar_recursos.py)
2) HDRIs do Poly Haven que já vêm dentro do Blender (1K, CC0, Greg Zaal)
Se nada existir, quem chama usa a versão procedural.
"""
import glob
import os

import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
PASTA = os.environ.get("VG_RECURSOS", os.path.join(RAIZ, "material", "recursos"))

# id no Poly Haven -> arquivo embutido no Blender com a mesma origem
EMBUTIDOS = {
    "studio_small_01": "studio.exr", "venice_sunset": "sunset.exr", "spruit_sunrise": "sunrise.exr",
    "portland_landing_pad": "city.exr", "hotel_room": "interior.exr", "moonless_golf": "night.exr",
    "ninomaru_teien": "forest.exr", "courtyard": "courtyard.exr",
}
# se o HDRI preferido não estiver baixado, usa este embutido
RESERVA = {
    "studio_small_09": "studio_small_01", "studio_small_08": "studio_small_01",
    "brown_photostudio_02": "studio_small_01", "photo_studio_loft_hall": "hotel_room",
    "studio_small_03": "studio_small_01", "monochrome_studio_02": "studio_small_01",
    "kloppenheim_06": "venice_sunset", "syferfontein_0d_clear": "spruit_sunrise",
    "moonrise": "moonless_golf", "shanghai_bund": "portland_landing_pad",
}


def hdri(ident):
    for res in ("4k", "2k", "1k"):
        for ext in ("exr", "hdr"):
            p = os.path.join(PASTA, "hdri", f"{ident}_{res}.{ext}")
            if os.path.exists(p):
                return p
    emb = EMBUTIDOS.get(ident) or EMBUTIDOS.get(RESERVA.get(ident, "studio_small_01"))
    p = os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", emb)
    return p if os.path.exists(p) else None


def pbr(ident):
    """Mapas de um material ambientCG/Poly Haven: {'cor','rug','nor','metal','alt'} (os que existirem)."""
    d = os.path.join(PASTA, "pbr", ident)
    if not os.path.isdir(d):
        return {}
    chaves = {"cor": ("Color", "_diff", "_col"), "rug": ("Roughness", "_rough"),
              "nor": ("NormalGL", "_nor_gl"), "metal": ("Metalness", "_metal"),
              "alt": ("Displacement", "_disp"), "opac": ("Opacity",)}
    out = {}
    for f in sorted(glob.glob(os.path.join(d, "*"))):
        b = os.path.basename(f)
        for k, pads in chaves.items():
            if k not in out and any(p in b for p in pads) and b.lower().endswith((".jpg", ".png", ".exr")):
                out[k] = f
    return out


def imagem(caminho, cor=False):
    im = bpy.data.images.load(caminho, check_existing=True)
    im.colorspace_settings.name = "sRGB" if cor else "Non-Color"
    return im


def textura(nome, cor=False):
    """Imagem própria da coleção (producao/texturas, criada por gera_texturas.py)."""
    return imagem(os.path.normpath(os.path.join(AQUI, "..", "texturas", nome)), cor)
