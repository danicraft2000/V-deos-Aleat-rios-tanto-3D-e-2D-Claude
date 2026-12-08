"""Materiais realistas (PBR) feitos só com nós procedurais do Cycles.

Cada função devolve o material pronto e guarda em cache (chamar de novo devolve o mesmo).
As texturas usam a posição no mundo (1 unidade = 1 metro) para manter a escala certa
em paredes, pisos e gramados, ou a coordenada do objeto em peças instanciadas.
"""
import bpy

_cache = {}


# ----------------------------------------------------------------------------- utilidades de nós

def _sock(lista, nome):
    for s in lista:
        if s.identifier == nome:
            return s
    for s in lista:
        if s.name == nome and getattr(s, 'enabled', True):
            return s
    for s in lista:
        if s.name == nome:
            return s
    raise KeyError(nome)


class NT:
    """Ajudante para montar árvores de nós com pouco código."""

    def __init__(self, mat):
        if mat.node_tree is None:
            mat.use_nodes = True
        self.nt = mat.node_tree
        for n in list(self.nt.nodes):
            self.nt.nodes.remove(n)
        self.saida = self.no('ShaderNodeOutputMaterial')

    def no(self, tipo, **props):
        n = self.nt.nodes.new(tipo)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def lig(self, a, b):
        self.nt.links.new(a, b)

    @staticmethod
    def i(n, nome):
        return _sock(n.inputs, nome)

    @staticmethod
    def o(n, nome):
        return _sock(n.outputs, nome)

    def val(self, n, nome, v):
        _sock(n.inputs, nome).default_value = v

    # -- blocos prontos
    def coord(self, tipo='mundo', escala=1.0):
        """Vetor de coordenadas: 'mundo' (posição), 'objeto' ou 'gerada'."""
        if tipo == 'mundo':
            g = self.no('ShaderNodeNewGeometry')
            v = self.o(g, 'Position')
        else:
            tc = self.no('ShaderNodeTexCoord')
            v = self.o(tc, {'objeto': 'Object', 'gerada': 'Generated', 'uv': 'UV'}[tipo])
        if escala != 1.0:
            m = self.no('ShaderNodeVectorMath', operation='SCALE')
            self.lig(v, m.inputs[0])
            self.val(m, 'Scale', escala)
            v = self.o(m, 'Vector')
        return v

    def ruido(self, vetor, escala=5.0, detalhe=4.0, aspereza=0.55, distorcao=0.0, dim='3D', w=None):
        n = self.no('ShaderNodeTexNoise', noise_dimensions=dim)
        self.lig(vetor, self.i(n, 'Vector'))
        self.val(n, 'Scale', escala)
        self.val(n, 'Detail', detalhe)
        self.val(n, 'Roughness', aspereza)
        self.val(n, 'Distortion', distorcao)
        if w is not None and dim == '4D':
            if isinstance(w, (int, float)):
                self.val(n, 'W', w)
            else:
                self.lig(w, self.i(n, 'W'))
        return n

    def rampa(self, fac, paradas, interp='LINEAR'):
        """Mapeia um valor 0..1 em cor. paradas = [(posição, (r,g,b)), ...]"""
        r = self.no('ShaderNodeValToRGB')
        r.color_ramp.interpolation = interp
        els = r.color_ramp.elements
        while len(els) > len(paradas):
            els.remove(els[-1])
        while len(els) < len(paradas):
            els.new(0.5)
        for e, (pos, cor) in zip(els, paradas):
            e.position = pos
            e.color = (*cor[:3], 1.0) if len(cor) == 3 else cor
        self.lig(fac, self.i(r, 'Fac'))
        return self.o(r, 'Color')

    def mapa(self, fac, de0, de1, para0, para1, clamp=True):
        m = self.no('ShaderNodeMapRange', clamp=clamp)
        self.lig(fac, self.i(m, 'Value'))
        self.val(m, 'From Min', de0)
        self.val(m, 'From Max', de1)
        self.val(m, 'To Min', para0)
        self.val(m, 'To Max', para1)
        return self.o(m, 'Result')

    def relevo(self, altura, forca=0.1, distancia=0.02, normal=None):
        b = self.no('ShaderNodeBump')
        self.lig(altura, self.i(b, 'Height'))
        self.val(b, 'Strength', forca)
        self.val(b, 'Distance', distancia)
        if normal is not None:
            self.lig(normal, self.i(b, 'Normal'))
        return self.o(b, 'Normal')

    def mistura_cor(self, fac, a, b):
        m = self.no('ShaderNodeMix', data_type='RGBA', blend_type='MIX')
        if isinstance(fac, (int, float)):
            self.val(m, 'Factor_Float', fac)
        else:
            self.lig(fac, self.i(m, 'Factor_Float'))
        for nome, c in (('A_Color', a), ('B_Color', b)):
            if isinstance(c, tuple):
                self.i(m, nome).default_value = (*c[:3], 1.0)
            else:
                self.lig(c, self.i(m, nome))
        return self.o(m, 'Result_Color')

    def multiplica_cor(self, a, b):
        m = self.no('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        self.val(m, 'Factor_Float', 1.0)
        for nome, c in (('A_Color', a), ('B_Color', b)):
            if isinstance(c, tuple):
                self.i(m, nome).default_value = (*c[:3], 1.0)
            else:
                self.lig(c, self.i(m, nome))
        return self.o(m, 'Result_Color')

    def principled(self, **v):
        p = self.no('ShaderNodeBsdfPrincipled')
        nomes = {
            'cor': 'Base Color', 'metal': 'Metallic', 'aspereza': 'Roughness', 'ior': 'IOR',
            'alfa': 'Alpha', 'normal': 'Normal', 'sss': 'Subsurface Weight', 'sss_raio': 'Subsurface Radius',
            'sss_escala': 'Subsurface Scale', 'especular': 'Specular IOR Level', 'transmissao': 'Transmission Weight',
            'verniz': 'Coat Weight', 'verniz_aspereza': 'Coat Roughness', 'verniz_normal': 'Coat Normal',
            'brilho_tecido': 'Sheen Weight', 'brilho_tecido_cor': 'Sheen Tint', 'emissao_cor': 'Emission Color',
            'emissao': 'Emission Strength', 'parede_fina': 'Thin Wall', 'anisotropia': 'Anisotropic',
        }
        for k, x in v.items():
            s = self.i(p, nomes.get(k, k))
            if hasattr(x, 'is_output') or (hasattr(x, 'node') and hasattr(x, 'links')):
                self.lig(x, s)
            else:
                if isinstance(x, tuple) and len(x) == 3 and s.type == 'RGBA':
                    x = (*x, 1.0)
                s.default_value = x
        return p

    def fim(self, shader_saida):
        self.lig(shader_saida, self.i(self.saida, 'Surface'))


def _novo(nome):
    m = bpy.data.materials.new(nome)
    _cache[nome] = m
    return m, NT(m)


def _c(nome):
    return _cache.get(nome)


def _driver_tempo(socket, divisor=48.0):
    """Faz o valor do socket andar com o tempo (para água e folhas balançando)."""
    fc = socket.driver_add('default_value')
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = f'frame/{divisor}'


# ----------------------------------------------------------------------------- materiais simples

def simples(nome, cor, aspereza=0.5, metal=0.0, **extra):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    p = t.principled(cor=cor, aspereza=aspereza, metal=metal, **extra)
    t.fim(t.o(p, 'BSDF'))
    m.diffuse_color = (*cor[:3], 1)
    return m


def emissao(nome, cor=(1.0, 0.82, 0.6), forca=10.0):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    e = t.no('ShaderNodeEmission')
    t.val(e, 'Color', (*cor, 1))
    t.val(e, 'Strength', forca)
    t.fim(t.o(e, 'Emission'))
    return m


def metal_escuro():
    return simples('metal_escuro', (0.022, 0.022, 0.025), 0.32, 1.0)


def metal_bronze():
    return simples('metal_bronze', (0.12, 0.085, 0.06), 0.3, 1.0)


def inox():
    if _c('inox'):
        return _c('inox')
    m, t = _novo('inox')
    v = t.coord('mundo')
    rz = t.ruido(v, 60, 2, 0.5)
    asp = t.mapa(t.o(rz, 'Fac'), 0.3, 0.7, 0.14, 0.24)
    p = t.principled(cor=(0.78, 0.78, 0.79), metal=1.0, aspereza=asp)
    t.fim(t.o(p, 'BSDF'))
    return m


def cromado():
    return simples('cromado', (0.92, 0.92, 0.93), 0.04, 1.0)


def dourado():
    return simples('dourado', (1.0, 0.72, 0.32), 0.18, 1.0)


def borracha():
    return simples('borracha', (0.018, 0.018, 0.02), 0.72, 0.0)


def plastico(nome, cor, aspereza=0.35):
    return simples(nome, cor, aspereza, 0.0)


# ----------------------------------------------------------------------------- arquitetura

def reboco_branco():
    """Concreto pintado de branco (lajes e paredes da mansão)."""
    if _c('reboco_branco'):
        return _c('reboco_branco')
    m, t = _novo('reboco_branco')
    v = t.coord('mundo')
    grande = t.ruido(v, 0.35, 3, 0.5)
    cor = t.rampa(t.o(grande, 'Fac'), [(0.35, (0.74, 0.735, 0.71)), (0.65, (0.83, 0.825, 0.80))])
    fino = t.ruido(v, 28, 8, 0.6)
    asp = t.mapa(t.o(fino, 'Fac'), 0.3, 0.7, 0.5, 0.72)
    nrm = t.relevo(t.o(fino, 'Fac'), 0.035, 0.01)
    p = t.principled(cor=cor, aspereza=asp, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    m.diffuse_color = (0.8, 0.8, 0.78, 1)
    return m


def concreto():
    if _c('concreto'):
        return _c('concreto')
    m, t = _novo('concreto')
    v = t.coord('mundo')
    a = t.ruido(v, 0.8, 6, 0.6)
    cor = t.rampa(t.o(a, 'Fac'), [(0.3, (0.30, 0.295, 0.285)), (0.7, (0.47, 0.46, 0.44))])
    f = t.ruido(v, 40, 10, 0.65)
    nrm = t.relevo(t.o(f, 'Fac'), 0.12, 0.01)
    p = t.principled(cor=cor, aspereza=0.82, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


def vidro(nome='vidro', tinta=(0.62, 0.72, 0.72), reflexo_ior=1.6, aspereza=0.0):
    """Vidro de fachada (lâmina fina): reflete o céu e deixa a luz passar sem distorcer."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    fr = t.no('ShaderNodeFresnel')
    t.val(fr, 'IOR', reflexo_ior)
    tr = t.no('ShaderNodeBsdfTransparent')
    t.val(tr, 'Color', (*tinta, 1))
    gl = t.no('ShaderNodeBsdfGlossy')
    t.val(gl, 'Roughness', aspereza)
    t.val(gl, 'Color', (0.95, 0.97, 0.98, 1))
    mx = t.no('ShaderNodeMixShader')
    t.lig(t.o(fr, 'Fac'), mx.inputs[0])
    t.lig(t.o(tr, 'BSDF'), mx.inputs[1])
    t.lig(t.o(gl, 'BSDF'), mx.inputs[2])
    t.fim(mx.outputs[0])
    m.diffuse_color = (*tinta, 0.3)
    return m


def vidro_escuro():
    return vidro('vidro_escuro', (0.2, 0.23, 0.24), 1.75)


def vidro_carro():
    return vidro('vidro_carro', (0.06, 0.065, 0.07), 1.8)


def vidro_solido(nome='vidro_solido', cor=(0.95, 0.98, 0.98), aspereza=0.0):
    """Vidro com espessura (copos, vitrines, peças maciças)."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    p = t.principled(cor=cor, aspereza=aspereza, transmissao=1.0, ior=1.5)
    t.fim(t.o(p, 'BSDF'))
    return m


def piso_pedra(nome='piso_pedra', c1=(0.66, 0.60, 0.50), c2=(0.58, 0.53, 0.44), rejunte=(0.36, 0.33, 0.29),
               ladrilho=(0.8, 0.8), aspereza=0.55):
    """Piso externo em placas de pedra (travertino) com rejunte."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    br = t.no('ShaderNodeTexBrick', offset=0.5, offset_frequency=2, squash=1.0, squash_frequency=2)
    t.lig(v, t.i(br, 'Vector'))
    t.val(br, 'Scale', 1.0)
    t.val(br, 'Mortar Size', 0.006)
    t.val(br, 'Mortar Smooth', 0.2)
    t.val(br, 'Bias', 0.0)
    t.val(br, 'Brick Width', ladrilho[0])
    t.val(br, 'Row Height', ladrilho[1])
    t.val(br, 'Color1', (*c1, 1))
    t.val(br, 'Color2', (*c2, 1))
    t.val(br, 'Mortar', (*rejunte, 1))
    pedra = t.ruido(v, 3.0, 8, 0.6)
    var = t.rampa(t.o(pedra, 'Fac'), [(0.3, (0.88, 0.88, 0.88)), (0.7, (1.08, 1.06, 1.04))])
    cor = t.multiplica_cor(t.o(br, 'Color'), var)
    poro = t.ruido(v, 90, 3, 0.5)
    alt = t.no('ShaderNodeMath', operation='MULTIPLY_ADD')
    t.lig(t.o(br, 'Fac'), alt.inputs[0])
    alt.inputs[1].default_value = -1.0
    t.lig(t.o(poro, 'Fac'), alt.inputs[2])
    nrm = t.relevo(alt.outputs[0], 0.25, 0.006)
    asp = t.mapa(t.o(pedra, 'Fac'), 0.3, 0.7, aspereza - 0.1, aspereza + 0.1)
    p = t.principled(cor=cor, aspereza=asp, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


def travertino_parede():
    return piso_pedra('travertino_parede', (0.74, 0.68, 0.57), (0.68, 0.62, 0.52), (0.55, 0.5, 0.42),
                      (1.2, 0.6), 0.6)


def porcelanato(nome='porcelanato', cor=(0.80, 0.77, 0.72), tamanho=1.2, aspereza=0.12):
    """Piso interno polido em placas grandes."""
    if _c(nome):
        return _c(nome)
    return piso_pedra(nome, cor, tuple(c * 0.97 for c in cor), tuple(c * 0.8 for c in cor),
                      (tamanho, tamanho), aspereza)


def marmore(nome='marmore_branco', base=(0.86, 0.85, 0.83), veio=(0.42, 0.42, 0.44), aspereza=0.1, escala=0.6):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo', escala)
    dist = t.ruido(v, 1.5, 6, 0.6, distorcao=2.5)
    wv = t.no('ShaderNodeTexWave', wave_type='BANDS', bands_direction='DIAGONAL', wave_profile='SIN')
    t.lig(t.o(dist, 'Color'), t.i(wv, 'Vector'))
    t.val(wv, 'Scale', 2.0)
    t.val(wv, 'Distortion', 12.0)
    t.val(wv, 'Detail', 6.0)
    cor = t.rampa(t.o(wv, 'Fac'), [(0.0, veio), (0.06, base), (0.94, base), (1.0, veio)])
    p = t.principled(cor=cor, aspereza=aspereza, verniz=0.3, verniz_aspereza=0.05)
    t.fim(t.o(p, 'BSDF'))
    return m


def madeira(nome='madeira_cumaru', escuro=(0.16, 0.075, 0.03), claro=(0.38, 0.19, 0.085), aspereza=0.42,
            direcao='X', escala=1.0, verniz=0.0):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo', escala)
    dist = t.ruido(v, 0.8, 3, 0.5)
    mixv = t.no('ShaderNodeVectorMath', operation='ADD')
    t.lig(v, mixv.inputs[0])
    t.lig(t.o(dist, 'Color'), mixv.inputs[1])
    wv = t.no('ShaderNodeTexWave', wave_type='BANDS', bands_direction=direcao, wave_profile='SAW')
    t.lig(mixv.outputs[0], t.i(wv, 'Vector'))
    t.val(wv, 'Scale', 7.0)
    t.val(wv, 'Distortion', 6.0)
    t.val(wv, 'Detail', 3.0)
    fibra = t.ruido(v, 2.0, 8, 0.7)
    f = t.no('ShaderNodeMath', operation='MULTIPLY')
    t.lig(t.o(wv, 'Fac'), f.inputs[0])
    t.lig(t.o(fibra, 'Fac'), f.inputs[1])
    cor = t.rampa(f.outputs[0], [(0.05, escuro), (0.45, claro), (0.8, tuple(min(1, c * 1.15) for c in claro))])
    nrm = t.relevo(f.outputs[0], 0.05, 0.004)
    p = t.principled(cor=cor, aspereza=aspereza, normal=nrm, verniz=verniz, verniz_aspereza=0.08)
    t.fim(t.o(p, 'BSDF'))
    return m


def asfalto():
    if _c('asfalto'):
        return _c('asfalto')
    m, t = _novo('asfalto')
    v = t.coord('mundo')
    a = t.ruido(v, 1.2, 4, 0.5)
    cor = t.rampa(t.o(a, 'Fac'), [(0.3, (0.045, 0.045, 0.048)), (0.7, (0.085, 0.083, 0.08))])
    f = t.ruido(v, 160, 2, 0.5)
    nrm = t.relevo(t.o(f, 'Fac'), 0.3, 0.004)
    p = t.principled(cor=cor, aspereza=0.88, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


def tinta(nome, cor, aspereza=0.6):
    """Parede pintada com leve variação."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    a = t.ruido(v, 0.5, 3, 0.5)
    c = t.rampa(t.o(a, 'Fac'), [(0.3, tuple(x * 0.93 for x in cor)), (0.7, cor)])
    f = t.ruido(v, 35, 6, 0.6)
    nrm = t.relevo(t.o(f, 'Fac'), 0.02, 0.01)
    p = t.principled(cor=c, aspereza=aspereza, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


def telhado_ardosia():
    if _c('telhado_ardosia'):
        return _c('telhado_ardosia')
    m, t = _novo('telhado_ardosia')
    v = t.coord('mundo')
    br = t.no('ShaderNodeTexBrick', offset=0.5, offset_frequency=2)
    t.lig(v, t.i(br, 'Vector'))
    t.val(br, 'Scale', 1.0)
    t.val(br, 'Mortar Size', 0.008)
    t.val(br, 'Brick Width', 0.3)
    t.val(br, 'Row Height', 0.18)
    t.val(br, 'Color1', (0.10, 0.11, 0.13, 1))
    t.val(br, 'Color2', (0.13, 0.14, 0.16, 1))
    t.val(br, 'Mortar', (0.05, 0.05, 0.06, 1))
    nrm = t.relevo(t.o(br, 'Fac'), 0.3, 0.01)
    p = t.principled(cor=t.o(br, 'Color'), aspereza=0.45, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


# ----------------------------------------------------------------------------- água

def agua_piscina(nome='agua_piscina', cor=(0.78, 0.93, 0.95), ondas=1.0):
    """Superfície da água: refrata, reflete o céu, ondula com o tempo e deixa a luz chegar ao fundo."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    rz = t.ruido(v, 1.6, 3, 0.45, dim='4D', w=0.0)
    _driver_tempo(t.i(rz, 'W'), 60.0)
    rz2 = t.ruido(v, 7.0, 2, 0.4, dim='4D', w=0.0)
    _driver_tempo(t.i(rz2, 'W'), 30.0)
    soma = t.no('ShaderNodeMath', operation='ADD')
    t.lig(t.o(rz, 'Fac'), soma.inputs[0])
    t.lig(t.o(rz2, 'Fac'), soma.inputs[1])
    nrm = t.relevo(soma.outputs[0], 0.25 * ondas, 0.05)
    gl = t.no('ShaderNodeBsdfGlass')
    t.val(gl, 'Color', (*cor, 1))
    t.val(gl, 'IOR', 1.333)
    t.val(gl, 'Roughness', 0.0)
    t.lig(nrm, t.i(gl, 'Normal'))
    lp = t.no('ShaderNodeLightPath')
    tr = t.no('ShaderNodeBsdfTransparent')
    t.val(tr, 'Color', (*cor, 1))
    mx = t.no('ShaderNodeMixShader')
    t.lig(t.o(lp, 'Is Shadow Ray'), mx.inputs[0])
    t.lig(t.o(gl, 'BSDF'), mx.inputs[1])
    t.lig(t.o(tr, 'BSDF'), mx.inputs[2])
    t.fim(mx.outputs[0])
    return m


def pastilha_piscina(nome='pastilha_piscina', c1=(0.20, 0.55, 0.66), c2=(0.30, 0.66, 0.74), tam=0.05):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    br = t.no('ShaderNodeTexBrick', offset=0.0, offset_frequency=1)
    t.lig(v, t.i(br, 'Vector'))
    t.val(br, 'Scale', 1.0)
    t.val(br, 'Mortar Size', tam * 0.08)
    t.val(br, 'Brick Width', tam)
    t.val(br, 'Row Height', tam)
    t.val(br, 'Color1', (*c1, 1))
    t.val(br, 'Color2', (*c2, 1))
    t.val(br, 'Mortar', (0.75, 0.8, 0.8, 1))
    nrm = t.relevo(t.o(br, 'Fac'), 0.2, 0.003)
    p = t.principled(cor=t.o(br, 'Color'), aspereza=0.12, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


# ----------------------------------------------------------------------------- natureza

def grama(nome='grama', listras=True):
    """Gramado bem cuidado, com faixas de corte (como nos jardins de mansões)."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    a = t.ruido(v, 0.08, 4, 0.6)
    b = t.ruido(v, 0.9, 5, 0.6)
    base = t.rampa(t.o(a, 'Fac'), [(0.3, (0.035, 0.11, 0.018)), (0.5, (0.06, 0.16, 0.03)), (0.75, (0.11, 0.21, 0.045))])
    det = t.rampa(t.o(b, 'Fac'), [(0.3, (0.82, 0.82, 0.82)), (0.7, (1.12, 1.12, 1.05))])
    cor = t.multiplica_cor(base, det)
    if listras:
        wv = t.no('ShaderNodeTexWave', wave_type='BANDS', bands_direction='X', wave_profile='SIN')
        t.lig(v, t.i(wv, 'Vector'))
        t.val(wv, 'Scale', 0.045)
        t.val(wv, 'Distortion', 0.0)
        t.val(wv, 'Detail', 0.0)
        faixa = t.mapa(t.o(wv, 'Fac'), 0.45, 0.55, 0.0, 1.0)
        clara = t.multiplica_cor(cor, (1.22, 1.25, 1.1))
        cor = t.mistura_cor(faixa, cor, clara)
    fio = t.ruido(v, 260, 2, 0.5)
    nrm = t.relevo(t.o(fio, 'Fac'), 0.55, 0.01)
    p = t.principled(cor=cor, aspereza=0.82, normal=nrm, brilho_tecido=0.5,
                     brilho_tecido_cor=(0.55, 0.75, 0.35), especular=0.35)
    t.fim(t.o(p, 'BSDF'))
    m.diffuse_color = (0.06, 0.16, 0.03, 1)
    return m


def terra(nome='terra'):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    a = t.ruido(v, 2.0, 6, 0.6)
    cor = t.rampa(t.o(a, 'Fac'), [(0.3, (0.075, 0.045, 0.025)), (0.7, (0.16, 0.10, 0.06))])
    f = t.ruido(v, 30, 8, 0.7)
    nrm = t.relevo(t.o(f, 'Fac'), 0.6, 0.02)
    p = t.principled(cor=cor, aspereza=0.95, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


def folha(nome='folha', c1=(0.05, 0.17, 0.025), c2=(0.12, 0.25, 0.04), translucidez=0.35, aspereza=0.42):
    """Folha fina: cor varia por planta e deixa a luz do sol atravessar."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    info = t.no('ShaderNodeObjectInfo')
    v = t.coord('objeto')
    rz = t.ruido(v, 3.0, 3, 0.5)
    soma = t.no('ShaderNodeMath', operation='ADD')
    t.lig(t.o(info, 'Random'), soma.inputs[0])
    t.lig(t.o(rz, 'Fac'), soma.inputs[1])
    fr = t.no('ShaderNodeMath', operation='FRACT')
    t.lig(soma.outputs[0], fr.inputs[0])
    cor = t.rampa(fr.outputs[0], [(0.0, c1), (0.5, c2), (1.0, c1)])
    p = t.principled(cor=cor, aspereza=aspereza, especular=0.4)
    tl = t.no('ShaderNodeBsdfTranslucent')
    lc = t.multiplica_cor(cor, (1.6, 1.9, 0.9))
    t.lig(lc, t.i(tl, 'Color'))
    mx = t.no('ShaderNodeMixShader')
    mx.inputs[0].default_value = translucidez
    t.lig(t.o(p, 'BSDF'), mx.inputs[1])
    t.lig(t.o(tl, 'BSDF'), mx.inputs[2])
    t.fim(mx.outputs[0])
    m.diffuse_color = (*c1, 1)
    return m


def sebe(nome='sebe', c1=(0.03, 0.10, 0.02), c2=(0.08, 0.19, 0.035)):
    """Cerca viva (buxinho) aparada: textura de folhinhas com relevo forte."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    vo = t.no('ShaderNodeTexVoronoi', feature='F1', distance='EUCLIDEAN')
    t.lig(v, t.i(vo, 'Vector'))
    t.val(vo, 'Scale', 28.0)
    rz = t.ruido(v, 1.5, 5, 0.6)
    cor = t.rampa(t.o(rz, 'Fac'), [(0.3, c1), (0.7, c2)])
    clar = t.rampa(t.o(vo, 'Distance'), [(0.0, (1.25, 1.25, 1.1)), (0.6, (0.55, 0.55, 0.55))])
    cor = t.multiplica_cor(cor, clar)
    nrm = t.relevo(t.o(vo, 'Distance'), 0.9, 0.05)
    p = t.principled(cor=cor, aspereza=0.55, normal=nrm, sss=0.15, sss_raio=(0.2, 0.4, 0.1))
    t.fim(t.o(p, 'BSDF'))
    return m


def tronco(nome='tronco_palmeira', c1=(0.20, 0.18, 0.15), c2=(0.36, 0.32, 0.27), aneis=9.0):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('objeto')
    rz = t.ruido(v, 4.0, 6, 0.6)
    wv = t.no('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Z', wave_profile='SIN')
    t.lig(v, t.i(wv, 'Vector'))
    t.val(wv, 'Scale', aneis)
    t.val(wv, 'Distortion', 2.0)
    t.val(wv, 'Detail', 2.0)
    cor = t.rampa(t.o(rz, 'Fac'), [(0.3, c1), (0.7, c2)])
    escurece = t.rampa(t.o(wv, 'Fac'), [(0.0, (0.7, 0.7, 0.7)), (0.5, (1, 1, 1))])
    cor = t.multiplica_cor(cor, escurece)
    soma = t.no('ShaderNodeMath', operation='ADD')
    t.lig(t.o(wv, 'Fac'), soma.inputs[0])
    t.lig(t.o(rz, 'Fac'), soma.inputs[1])
    nrm = t.relevo(soma.outputs[0], 0.5, 0.02)
    p = t.principled(cor=cor, aspereza=0.85, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


def montanha():
    """Serra ao fundo: mata atlântica vista de longe, com névoa."""
    if _c('montanha'):
        return _c('montanha')
    m, t = _novo('montanha')
    v = t.coord('mundo')
    a = t.ruido(v, 0.004, 6, 0.6)
    b = t.ruido(v, 0.05, 8, 0.65)
    cor = t.rampa(t.o(a, 'Fac'), [(0.35, (0.035, 0.075, 0.03)), (0.65, (0.07, 0.11, 0.045))])
    det = t.rampa(t.o(b, 'Fac'), [(0.3, (0.7, 0.7, 0.7)), (0.7, (1.2, 1.2, 1.1))])
    cor = t.multiplica_cor(cor, det)
    nrm = t.relevo(t.o(b, 'Fac'), 0.8, 2.0)
    p = t.principled(cor=cor, aspereza=0.9, normal=nrm)
    t.fim(t.o(p, 'BSDF'))
    return m


# ----------------------------------------------------------------------------- tecidos e acabamentos

def tecido(nome, cor, aspereza=0.85, brilho=0.6):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('mundo')
    tr = t.ruido(v, 220, 2, 0.5)
    nrm = t.relevo(t.o(tr, 'Fac'), 0.15, 0.002)
    p = t.principled(cor=cor, aspereza=aspereza, normal=nrm, brilho_tecido=brilho,
                     brilho_tecido_cor=(1, 1, 1))
    t.fim(t.o(p, 'BSDF'))
    m.diffuse_color = (*cor, 1)
    return m


def cortina(nome='cortina_voil', cor=(0.92, 0.9, 0.86)):
    """Cortina de voil: translúcida, a luz de dentro atravessa."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    p = t.principled(cor=cor, aspereza=0.8, brilho_tecido=0.4)
    tl = t.no('ShaderNodeBsdfTranslucent')
    t.val(tl, 'Color', (*cor, 1))
    tr = t.no('ShaderNodeBsdfTransparent')
    m1 = t.no('ShaderNodeMixShader')
    m1.inputs[0].default_value = 0.45
    t.lig(t.o(p, 'BSDF'), m1.inputs[1])
    t.lig(t.o(tl, 'BSDF'), m1.inputs[2])
    m2 = t.no('ShaderNodeMixShader')
    m2.inputs[0].default_value = 0.35
    t.lig(m1.outputs[0], m2.inputs[1])
    t.lig(t.o(tr, 'BSDF'), m2.inputs[2])
    t.fim(m2.outputs[0])
    return m


def pintura_carro(nome, cor, metal=0.55, aspereza=0.32):
    """Pintura automotiva: base metálica com verniz espelhado por cima."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('objeto')
    flocos = t.no('ShaderNodeTexVoronoi', feature='F1')
    t.lig(v, t.i(flocos, 'Vector'))
    t.val(flocos, 'Scale', 900.0)
    nrm = t.relevo(t.o(flocos, 'Distance'), 0.06, 0.001)
    p = t.principled(cor=cor, metal=metal, aspereza=aspereza, normal=nrm, verniz=1.0, verniz_aspereza=0.015)
    t.fim(t.o(p, 'BSDF'))
    m.diffuse_color = (*cor, 1)
    return m


def fibra_carbono(nome='fibra_carbono', cor=(0.02, 0.02, 0.025)):
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord('objeto', 1.0)
    ck = t.no('ShaderNodeTexChecker')
    t.lig(v, t.i(ck, 'Vector'))
    t.val(ck, 'Scale', 180.0)
    t.val(ck, 'Color1', (*cor, 1))
    t.val(ck, 'Color2', tuple(min(1, c * 3.0) for c in cor) + (1,))
    p = t.principled(cor=t.o(ck, 'Color'), metal=0.3, aspereza=0.3, verniz=1.0, verniz_aspereza=0.02,
                     anisotropia=0.5)
    t.fim(t.o(p, 'BSDF'))
    return m


def arco_iris(nome='arco_iris_vanguarda', paradas=None, eixo='Z', brilho=0.6, coord='gerada'):
    """Degradê arco-íris das colunas da Vanguarda (acrílico iluminado por dentro)."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    v = t.coord(coord)
    sep = t.no('ShaderNodeSeparateXYZ')
    t.lig(v, sep.inputs[0])
    canal = {'X': 0, 'Y': 1, 'Z': 2}[eixo]
    paradas = paradas or [
        (0.0, (0.85, 0.05, 0.45)), (0.18, (0.95, 0.15, 0.08)), (0.36, (1.0, 0.55, 0.02)),
        (0.52, (0.98, 0.88, 0.03)), (0.68, (0.15, 0.75, 0.15)), (0.84, (0.03, 0.55, 0.85)),
        (1.0, (0.12, 0.25, 0.85)),
    ]
    cor = t.rampa(sep.outputs[canal], paradas)
    p = t.principled(cor=cor, aspereza=0.15, verniz=1.0, verniz_aspereza=0.02, emissao_cor=cor, emissao=brilho)
    t.fim(t.o(p, 'BSDF'))
    return m


def tela_imagem(nome, caminho, brilho=1.2):
    """Tela de TV/painel com uma imagem (emite luz como uma tela de verdade)."""
    if _c(nome):
        return _c(nome)
    m, t = _novo(nome)
    tc = t.no('ShaderNodeTexCoord')
    im = t.no('ShaderNodeTexImage')
    im.image = bpy.data.images.load(caminho, check_existing=True)
    t.lig(t.o(tc, 'UV'), t.i(im, 'Vector'))
    e = t.no('ShaderNodeEmission')
    t.lig(t.o(im, 'Color'), t.i(e, 'Color'))
    t.val(e, 'Strength', brilho)
    gl = t.no('ShaderNodeBsdfGlossy')
    t.val(gl, 'Roughness', 0.05)
    fr = t.no('ShaderNodeFresnel')
    t.val(fr, 'IOR', 1.5)
    add = t.no('ShaderNodeMixShader')
    t.lig(t.o(fr, 'Fac'), add.inputs[0])
    t.lig(t.o(e, 'Emission'), add.inputs[1])
    t.lig(t.o(gl, 'BSDF'), add.inputs[2])
    t.fim(add.outputs[0])
    return m
