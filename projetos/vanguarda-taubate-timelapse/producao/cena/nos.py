"""Mini-linguagem para montar materiais (nós do Cycles) em poucas linhas."""
import bpy


class No:
    """materiais por código: g = No('nome'); g.saida(g.principled(...))"""

    def __init__(self, nome, mundo=False):
        self.alvo = bpy.data.worlds.new(nome) if mundo else bpy.data.materials.new(nome)
        if self.alvo.node_tree is None:
            self.alvo.use_nodes = True
        self.t = self.alvo.node_tree
        self.t.nodes.clear()
        self.mundo = mundo

    # básicos
    def n(self, tipo, **k):
        no = self.t.nodes.new(tipo)
        for a, b in k.items():
            setattr(no, a, b)
        return no

    def liga(self, val, soq):
        if val is None:
            return
        if isinstance(val, bpy.types.NodeSocket):
            self.t.links.new(val, soq)
        elif isinstance(val, bpy.types.Node):
            self.t.links.new(val.outputs[0], soq)
        else:
            try:
                soq.default_value = val
            except (TypeError, ValueError):
                v = tuple(val)
                soq.default_value = v + (1.0,) if len(v) == 3 else v

    def saida(self, surf, disp=None, vol=None):
        o = self.n('ShaderNodeOutputWorld' if self.mundo else 'ShaderNodeOutputMaterial')
        self.liga(surf, o.inputs['Surface'])
        if disp is not None:
            self.liga(disp, o.inputs['Displacement'])
        if vol is not None:
            self.liga(vol, o.inputs['Volume'])
        return self.alvo

    # coordenadas
    def pos(self):
        return self.n('ShaderNodeNewGeometry').outputs['Position']

    def obj(self):
        return self.n('ShaderNodeTexCoord').outputs['Object']

    def uv(self):
        return self.n('ShaderNodeTexCoord').outputs['UV']

    def aleat(self):
        return self.n('ShaderNodeObjectInfo').outputs['Random']

    def cor_obj(self):
        return self.n('ShaderNodeObjectInfo').outputs['Color']

    def atributo(self, nome, saida='Color'):
        return self.n('ShaderNodeAttribute', attribute_name=nome).outputs[saida]

    def mapa(self, v, esc=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        m = self.n('ShaderNodeMapping')
        self.liga(v, m.inputs['Vector'])
        m.inputs['Scale'].default_value = esc
        m.inputs['Location'].default_value = loc
        m.inputs['Rotation'].default_value = rot
        return m.outputs[0]

    def sep(self, v):
        s = self.n('ShaderNodeSeparateXYZ')
        self.liga(v, s.inputs[0])
        return s.outputs

    def junta(self, x=0.0, y=0.0, z=0.0):
        s = self.n('ShaderNodeCombineXYZ')
        for a, b in zip((x, y, z), s.inputs):
            self.liga(a, b)
        return s.outputs[0]

    # texturas
    def ruido(self, v, esc=5.0, det=4.0, rug=0.55, dist=0.0, cor=False, lac=2.0):
        t = self.n('ShaderNodeTexNoise')
        self.liga(v, t.inputs['Vector'])
        t.inputs['Scale'].default_value = esc
        t.inputs['Detail'].default_value = det
        t.inputs['Roughness'].default_value = rug
        t.inputs['Lacunarity'].default_value = lac
        t.inputs['Distortion'].default_value = dist
        return t.outputs['Color' if cor else 0]

    def voronoi(self, v, esc=5.0, feat='F1', sai='Distance', rand=1.0, metric='EUCLIDEAN'):
        t = self.n('ShaderNodeTexVoronoi', feature=feat)
        if feat != 'DISTANCE_TO_EDGE':
            t.distance = metric
        self.liga(v, t.inputs['Vector'])
        t.inputs['Scale'].default_value = esc
        t.inputs['Randomness'].default_value = rand
        return t.outputs[sai]

    def tijolo(self, v, c1, c2, junta, esc=1.0, larg=.4, alt=.2, esp=.012, desl=.5, bias=0.0):
        t = self.n('ShaderNodeTexBrick', offset=desl)
        self.liga(v, t.inputs['Vector'])
        for k, x in (('Color1', c1), ('Color2', c2), ('Mortar', junta), ('Scale', esc), ('Mortar Size', esp),
                     ('Bias', bias), ('Brick Width', larg), ('Row Height', alt), ('Mortar Smooth', .1)):
            self.liga(x, t.inputs[k])
        return t.outputs

    def imagem(self, img, v=None, cor=True, ext='REPEAT', interp='Linear', caixa=0.0):
        t = self.n('ShaderNodeTexImage', extension=ext, interpolation=interp)
        t.image = bpy.data.images.load(img, check_existing=True) if isinstance(img, str) else img
        t.image.colorspace_settings.name = 'sRGB' if cor else 'Non-Color'
        if caixa:
            t.projection = 'BOX'
            t.projection_blend = caixa
        if v is not None:
            self.liga(v, t.inputs['Vector'])
        return t.outputs

    # matemática
    def m(self, op, a, b=None, c=None, clamp=False):
        x = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for val, s in zip((a, b, c), x.inputs):
            self.liga(val, s)
        return x.outputs[0]

    def vm(self, op, a, b=None):
        x = self.n('ShaderNodeVectorMath', operation=op)
        self.liga(a, x.inputs[0])
        self.liga(b, x.inputs[1])
        return x.outputs[0]

    def vm_len(self, a):
        x = self.n('ShaderNodeVectorMath', operation='LENGTH')
        self.liga(a, x.inputs[0])
        return x.outputs['Value']

    def faixa(self, v, a, b, c=0.0, d=1.0, tipo='SMOOTHSTEP'):
        x = self.n('ShaderNodeMapRange', interpolation_type=tipo)
        x.clamp = True
        for val, s in zip((v, a, b, c, d), x.inputs):
            self.liga(val, s)
        return x.outputs[0]

    def rampa(self, f, paradas, interp='LINEAR'):
        r = self.n('ShaderNodeValToRGB')
        self.liga(f, r.inputs[0])
        cr = r.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(paradas):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, paradas):
            e.position = p
            e.color = tuple(c) + (1.0,) if len(c) == 3 else c
        return r.outputs[0]

    def mix(self, f, a, b, modo='MIX'):
        x = self.n('ShaderNodeMix', data_type='RGBA', blend_type=modo)
        x.clamp_factor = True
        self.liga(f, x.inputs[0])
        self.liga(a, x.inputs[6])
        self.liga(b, x.inputs[7])
        return x.outputs[2]

    def hsv(self, c, h=.5, s=1.0, v=1.0):
        x = self.n('ShaderNodeHueSaturation')
        self.liga(h, x.inputs['Hue'])
        self.liga(s, x.inputs['Saturation'])
        self.liga(v, x.inputs['Value'])
        self.liga(c, x.inputs['Color'])
        return x.outputs[0]

    def bump(self, h, forca=.3, dist=.01, normal=None):
        x = self.n('ShaderNodeBump')
        self.liga(h, x.inputs['Height'])
        self.liga(forca, x.inputs['Strength'])
        self.liga(dist, x.inputs['Distance'])
        self.liga(normal, x.inputs['Normal'])
        return x.outputs[0]

    # shaders
    def principled(self, cor=(.8, .8, .8), rug=.5, metal=0.0, normal=None, spec=None, alfa=None, coat=None,
                   coat_rug=None, emi=None, emi_f=None, trans=None, ior=None, sheen=None):
        p = self.n('ShaderNodeBsdfPrincipled')
        for k, v in (('Base Color', cor), ('Roughness', rug), ('Metallic', metal), ('Normal', normal),
                     ('Specular IOR Level', spec), ('Alpha', alfa), ('Coat Weight', coat), ('Coat Roughness', coat_rug),
                     ('Emission Color', emi), ('Emission Strength', emi_f), ('Transmission Weight', trans), ('IOR', ior),
                     ('Sheen Weight', sheen)):
            if v is not None:
                self.liga(v, p.inputs[k])
        return p.outputs[0]

    def emissao(self, cor=(1, 1, 1), forca=1.0):
        e = self.n('ShaderNodeEmission')
        self.liga(cor, e.inputs[0])
        self.liga(forca, e.inputs[1])
        return e.outputs[0]

    def translucido(self, cor, normal=None):
        e = self.n('ShaderNodeBsdfTranslucent')
        self.liga(cor, e.inputs[0])
        self.liga(normal, e.inputs['Normal'])
        return e.outputs[0]

    def mistura(self, f, a, b):
        x = self.n('ShaderNodeMixShader')
        self.liga(f, x.inputs[0])
        self.liga(a, x.inputs[1])
        self.liga(b, x.inputs[2])
        return x.outputs[0]

    def soma(self, a, b):
        x = self.n('ShaderNodeAddShader')
        self.liga(a, x.inputs[0])
        self.liga(b, x.inputs[1])
        return x.outputs[0]


def srgb(h):
    """'#rrggbb' -> linear."""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
