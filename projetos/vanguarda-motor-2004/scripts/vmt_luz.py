"""Ambiente de estudio: ilumina e aparece nos reflexos; o fundo visto pela camera continua preto, como em 2004."""
import bpy
from vmt_materiais import no, lig, imagem, fita

def ambiente(sc, forca=1.0):
    w = bpy.data.worlds.new('ESTUDIO_MOTOR'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    t = no(nt, 'ShaderNodeTexEnvironment', -500, 200); t.image = imagem('estudio_motor.exr'); t.interpolation = 'Linear'
    so = no(nt, 'ShaderNodeMix', -180, 100, data_type='RGBA'); lig(nt, t.outputs[0], so.inputs[6]); tc = no(nt, 'ShaderNodeTexCoord', -700, -200); g = fita(nt, tc.outputs['Generated'], -500, -200); lig(nt, g.outputs['Onde'], so.inputs[0]); lig(nt, g.outputs['Cor'], so.inputs[7]); b = no(nt, 'ShaderNodeBackground', 20, 100); b.inputs[1].default_value = forca; lig(nt, so.outputs[2], b.inputs[0])
    p = no(nt, 'ShaderNodeBackground', 20, -80); p.inputs[0].default_value = (0, 0, 0, 1); lp = no(nt, 'ShaderNodeLightPath', 20, 420); mx = no(nt, 'ShaderNodeMixShader', 240, 0); lig(nt, lp.outputs['Is Camera Ray'], mx.inputs[0]); lig(nt, b.outputs[0], mx.inputs[1]); lig(nt, p.outputs[0], mx.inputs[2])
    o = no(nt, 'ShaderNodeOutputWorld', 440, 0); lig(nt, mx.outputs[0], o.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512; return w


def lente(sc, cam):
    """profundidade de campo controlada: o foco acompanha a peca principal; aberta nos closes, quase fechada na marca pronta"""
    import numpy as np, vmt_base as B
    from vmt_cena import chaves, FR
    d = cam.data.dof; d.use_dof = True; d.aperture_blades = 0; foco, abre = [], []
    for f in FR:
        c = B.camera(f); w = B.projetar(f, np.array([[.40, .37, B.z_pistao('G', f)], [1.39, .28, 0.]]))[1]; k = float(B.suave(f, 104, 160)); foco.append(max(.35, w[0] * (1 - k) + w[1] * k)); abre.append(float(np.interp(f, [1, 60, 110, 150, 200, 246], [26., 24., 30., 60., 140., 400.])))
    chaves(cam.data, 'dof.focus_distance', FR, foco); chaves(cam.data, 'dof.aperture_fstop', FR, abre)
