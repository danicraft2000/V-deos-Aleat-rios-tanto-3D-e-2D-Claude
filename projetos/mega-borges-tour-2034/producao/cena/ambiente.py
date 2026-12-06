"""Céu (dia, pôr do sol, noite), sol e configuração do Cycles."""
import bpy, math
from mathutils import Vector
from .base import cena, luz, controle, no_controle

REF = {}


NASCE, POE = 6.0, 18.7


def direcao_sol(hora):
    """Sol simplificado: nasce no leste (+X), passa alto pelo lado sul (-Y) e se põe no oeste (-X)."""
    f = (hora - NASCE) / (POE - NASCE)
    if 0 <= f <= 1:
        elev = 68.0 * math.sin(math.pi * f)
    elif f > 1:
        elev = -min(18.0, (hora - POE) * 12.0)
    else:
        elev = -min(18.0, (NASCE - hora) * 12.0)
    ang = math.pi * min(max(f, -0.1), 1.1)  # 0 = leste, pi = oeste
    h = Vector((math.cos(ang), -0.55 * math.sin(ang) - 0.25, 0)).normalized()
    e = math.radians(elev)
    d = Vector((h.x * math.cos(e), h.y * math.cos(e), math.sin(e)))
    return d.normalized(), e


def construir_ceu():
    sc = cena()
    w = bpy.data.worlds.new("ceu")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.8)
    sky.altitude = 200
    sky.air_density = 1.0
    sky.aerosol_density = 1.6
    bg_dia = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(sky.outputs[0], bg_dia.inputs["Color"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1.0
    nt.links.new(no_controle(nt, "ceu_forca"), mul.inputs[0])
    nt.links.new(mul.outputs[0], bg_dia.inputs["Strength"])
    # noite: gradiente azul-escuro com luz da cidade no horizonte + estrelas fracas
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.020, 0.016, 0.022, 1)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.0012, 0.0018, 0.005, 1)
    e = ramp.color_ramp.elements.new(0.08)
    e.color = (0.010, 0.010, 0.018, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 420
    vor.feature = "DISTANCE_TO_EDGE" if False else "F1"
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    est = nt.nodes.new("ShaderNodeMapRange")
    est.inputs["From Min"].default_value = 0.0
    est.inputs["From Max"].default_value = 0.035
    est.inputs["To Min"].default_value = 0.35
    est.inputs["To Max"].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], est.inputs["Value"])
    alt = nt.nodes.new("ShaderNodeMath")
    alt.operation = "MULTIPLY"
    nt.links.new(est.outputs[0], alt.inputs[0])
    gz = nt.nodes.new("ShaderNodeMath")
    gz.operation = "GREATER_THAN"
    gz.inputs[1].default_value = 0.08
    nt.links.new(sep.outputs["Z"], gz.inputs[0])
    nt.links.new(gz.outputs[0], alt.inputs[1])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 0.08
    nt.links.new(ramp.outputs[0], add.inputs["A"])
    nt.links.new(alt.outputs[0], add.inputs["B"])
    bg_noite = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(add.outputs["Result"], bg_noite.inputs["Color"])
    bg_noite.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(no_controle(nt, "noite"), mix.inputs["Fac"])
    nt.links.new(bg_dia.outputs[0], mix.inputs[1])
    nt.links.new(bg_noite.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    REF["sky"] = sky
    REF["sol"] = luz("sol", "SUN", (0, 0, 100), 3.0)
    controle("ceu_forca", 0.25)
    controle("noite", 0.0)
    controle("tempo", 0.0)
    return w


def definir_hora(hora):
    """Coloca o sol e o céu na hora pedida (hora decimal, 0-24)."""
    d, elev = direcao_sol(hora)
    sky = REF["sky"]
    sky.sun_elevation = max(elev, math.radians(-6))
    sky.sun_rotation = math.atan2(d.x, d.y)
    sol = REF["sol"]
    sol.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    e = math.degrees(elev)
    luz_sol = max(0.0, min(1.0, (e + 1.0) / 8.0))
    sol.data.energy = 3.4 * luz_sol
    quente = max(0.0, min(1.0, 1.0 - (e - 2) / 22))
    sol.data.color = (1.0, 0.93 - 0.32 * quente, 0.86 - 0.58 * quente)
    # céu some na noite
    sc = cena()
    noite = max(0.0, min(1.0, (-e - 1.5) / 6.0))
    sc["noite"] = noite
    sc["ceu_forca"] = 0.22 * (1 - noite)
    sol.hide_render = luz_sol <= 0.0
    return e


def configurar_render(largura=1280, altura=720, amostras=16, borrao=False):
    sc = cena()
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = amostras
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.05
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    try:
        cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        cy.denoising_prefilter = "ACCURATE"
        cy.denoising_quality = "BALANCED"
    except Exception:
        pass
    cy.max_bounces = 4
    try:
        cy.use_fast_gi = True
        cy.fast_gi_method = "REPLACE"
        cy.ao_bounces_render = 1
        if sc.world:
            sc.world.light_settings.distance = 12.0
    except Exception as e:
        print("fast gi indisponível", e)
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 2
    cy.transmission_bounces = 4
    cy.transparent_max_bounces = 24
    cy.volume_bounces = 0
    cy.volume_step_rate = 6.0
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    cy.sample_clamp_indirect = 8.0
    cy.use_light_tree = True
    sc.render.resolution_x = largura
    sc.render.resolution_y = altura
    sc.render.resolution_percentage = 100
    sc.render.fps = 24
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = borrao
    sc.render.motion_blur_shutter = 0.45
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 30
    cy.film_exposure = 1.0
