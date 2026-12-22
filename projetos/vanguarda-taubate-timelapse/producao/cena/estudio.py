"""Render: motor, câmeras, sol real (azimute/elevação) e céu."""
import math
import os
import bpy
from mathutils import Vector
from .nos import No

GIRO = 20.2      # eixo X da cena (Rua Marechal Rondon) está a 20,2° do leste


def ang_local(az):
    """azimute geográfico (graus, horário a partir do norte) -> ângulo no plano XY da cena (rad)."""
    return math.radians(90 - az - GIRO)


def dir_sol(az, el):
    a, e = ang_local(az), math.radians(el)
    return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))


def motor(w=1280, h=720, spp=32, denoise=True, bounces=5, passes=False, qualidade='HIGH'):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    c = s.cycles
    c.samples = spp
    c.use_adaptive_sampling = False
    c.use_denoising = denoise
    if denoise:
        c.denoiser = 'OPENIMAGEDENOISE'
        c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        c.denoising_prefilter = 'ACCURATE'
        c.denoising_quality = qualidade
    c.max_bounces = bounces
    c.diffuse_bounces = min(3, bounces)
    c.glossy_bounces = min(3, bounces)
    c.transmission_bounces = 4
    c.transparent_max_bounces = 12
    c.sample_clamp_indirect = 6.0
    c.sample_clamp_direct = 0.0
    c.caustics_reflective = c.caustics_refractive = False
    c.use_light_tree = True
    c.blur_glossy = 1.0
    s.render.use_persistent_data = False
    s.render.film_transparent = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.use_motion_blur = False
    return s


def camera(nome, pos, alvo, lente=28.0, sensor=36.0):
    c = bpy.data.cameras.new(nome)
    o = bpy.data.objects.new(nome, c)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    d = Vector(alvo) - Vector(pos)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    c.lens, c.sensor_width = lente, sensor
    c.clip_start, c.clip_end = .1, 90000
    bpy.context.scene.camera = o
    return o


def camera_pano(nome, pos, az_centro, long_min, long_max, lat_min, lat_max):
    """panorama equirretangular: az_centro = ângulo local (graus) do centro; longitudes relativas."""
    c = bpy.data.cameras.new(nome)
    c.type = 'PANO'
    c.panorama_type = 'EQUIRECTANGULAR'
    c.longitude_min, c.longitude_max = math.radians(long_min), math.radians(long_max)
    c.latitude_min, c.latitude_max = math.radians(lat_min), math.radians(lat_max)
    c.clip_start, c.clip_end = .1, 90000
    o = bpy.data.objects.new(nome, c)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (math.pi / 2, 0, math.radians(az_centro - 90))
    bpy.context.scene.camera = o
    return o


def sol(az, el, forca=4.0, cor=(1, .95, .88), ang=.55, nome='sol'):
    l = bpy.data.lights.new(nome, 'SUN')
    l.energy, l.color, l.angle = forca, cor, math.radians(ang)
    o = bpy.data.objects.new(nome, l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = dir_sol(az, el).to_track_quat('Z', 'Y').to_euler()
    return o


def mundo_ceu(az=60, el=35, forca=.12, disco=False, ar=1.0, poeira=1.0, visivel=True):
    """céu físico (espalhamento múltiplo)."""
    g = No('ceu', mundo=True)
    s = g.n('ShaderNodeTexSky')
    s.sky_type = 'MULTIPLE_SCATTERING'
    s.sun_disc = disco
    s.sun_elevation = math.radians(max(-5, el))
    s.sun_rotation = math.radians(90) - ang_local(az)
    s.altitude = 650
    s.air_density, s.aerosol_density, s.ozone_density = ar, poeira, 1.0
    b = g.n('ShaderNodeBackground')
    g.liga(s.outputs[0], b.inputs[0])
    b.inputs[1].default_value = forca
    bpy.context.scene.world = g.saida(b.outputs[0])
    bpy.context.scene.world.cycles_visibility.camera = visivel
    return s


def mundo_domo(zen=(1, 1, 1), hor=(.8, .8, .8), forca=1.0, chao=(.25, .24, .22)):
    """domo nublado: gradiente zênite/horizonte."""
    g = No('domo', mundo=True)
    v = g.n('ShaderNodeTexCoord').outputs['Generated']
    z = g.sep(v)[2]
    c = g.mix(g.faixa(z, 0, .9), hor, zen)
    c = g.mix(g.faixa(z, -.03, .0, 1, 0), c, chao)
    b = g.n('ShaderNodeBackground')
    g.liga(c, b.inputs[0])
    b.inputs[1].default_value = forca
    bpy.context.scene.world = g.saida(b.outputs[0])


def renderiza(caminho, fmt='PNG'):
    s = bpy.context.scene
    im = s.render.image_settings
    if fmt == 'EXR':
        im.media_type = 'MULTI_LAYER_IMAGE'
        im.file_format = 'OPEN_EXR_MULTILAYER'
        im.color_depth = '16'
        im.exr_codec = 'DWAA'
    else:
        im.media_type = 'IMAGE'
        im.file_format = 'PNG'
        im.color_mode = 'RGB'
        im.color_depth = '8'
    s.render.filepath = os.path.abspath(caminho)
    bpy.ops.render.render(write_still=True)


def limpa():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from . import materiais
    materiais.limpa_cache()
