"""Monta o mundo inteiro e cuida do relógio global (controles por quadro)."""
import bpy, math
from mathutils import Vector
from . import base, ambiente, palco, estadio, publico


def evitar_publico(x, y):
    if abs(x) < 3.9 and y > -46.5:                      # pista central
        return True
    if math.hypot(x, y + 51.5) < 8.2:                   # palco redondo
        return True
    for s in (-1, 1):                                    # alas curvas + plataformas
        if math.hypot(x - s * 32.5, y + 31.0) < 6.4:
            return True
        for i in range(41):
            t = i / 40
            px = (1 - t) ** 2 * s * 19.0 + 2 * (1 - t) * t * s * 26.0 + t * t * s * 31.5
            py = (1 - t) ** 2 * (-7.5) + 2 * (1 - t) * t * (-15.0) + t * t * (-27.5)
            if math.hypot(x - px, y - py) < 3.6:
                return True
    if abs(x) < 6.5 and abs(y + 88) < 4.8:              # torre FOH
        return True
    if abs(abs(x) - 30) < 1.6 and abs(y + 82) < 1.6:    # torres de delay
        return True
    if y > -10.0:                                        # fosso na frente do palco
        return True
    return False


def construir(publico_campo=True, densidade=2.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    ambiente.construir_ceu()
    palco.construir()
    estadio.construir()
    if publico_campo:
        publico.construir_campo(evitar_publico, densidade)
    cam = bpy.data.cameras.new("camera")
    cam.lens = 30
    cam.clip_end = 6000
    co = bpy.data.objects.new("camera", cam)
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co
    return co
