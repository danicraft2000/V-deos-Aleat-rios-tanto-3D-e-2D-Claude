"""Monta a cena completa (ou só as partes de um plano) e aplica as configurações de render."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import exterior  # noqa: E402
import vegetacao  # noqa: E402


def montar(partes=("exterior",)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ctx = {"partes": partes}
    M = None
    if "exterior" in partes or "interior" in partes:
        M, portoes = exterior.construir(sc)
        ctx.update(M=M, portoes=portoes)
        col = bpy.data.collections["EXTERIOR"]
        if "exterior" in partes:
            import cidade
            VEG = vegetacao.construir(col)
            cidade.mat_chao_urbano(M)
            cidade.construir(M, VEG, col)
            ctx["VEG"] = VEG
    if "exterior" in partes or "interior" in partes:
        exterior.ceu(sc)
    if "interior" in partes:
        import interior
        ctx["interior"] = interior.construir(sc, M)
    if "estudio" in partes:
        import estudio
        ctx["estudio"] = estudio.construir(sc)
    # simplifica o ruído procedural (sem diferença visível na resolução final, ~25% mais rápido)
    for mt in list(bpy.data.materials) + list(bpy.data.worlds):
        if mt.node_tree:
            for nd in mt.node_tree.nodes:
                if nd.bl_idname == "ShaderNodeTexNoise" and nd.inputs["Detail"].default_value > 3.0:
                    nd.inputs["Detail"].default_value = 3.0
    return sc, ctx


def config_render(sc, res=1280, spp=12, limiar=0.03, bounces=4, fastgi=True, motion_blur=True, look="AgX - Medium High Contrast",
                  exposicao=0.0, ao=1):
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x = res
    r.resolution_y = round(res * 9 / 16)
    r.resolution_percentage = 100
    r.fps = 24
    r.use_persistent_data = True
    r.use_motion_blur = motion_blur
    r.motion_blur_shutter = 0.5
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "16"
    r.image_settings.compression = 30
    r.use_overwrite = False
    r.use_placeholder = True
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = spp
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = limiar
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_prefilter = "ACCURATE"
    cy.max_bounces = bounces
    cy.diffuse_bounces = min(3, bounces)
    cy.glossy_bounces = min(3, bounces)
    cy.transmission_bounces = max(4, bounces)
    cy.transparent_max_bounces = 8
    cy.sample_clamp_indirect = 8.0
    cy.blur_glossy = 1.0
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.use_light_tree = True
    if fastgi:
        cy.use_fast_gi = True
        cy.fast_gi_method = "REPLACE"
        cy.ao_bounces_render = ao
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = look
    sc.view_settings.exposure = exposicao
