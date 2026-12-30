"""Montagem de cena, câmera, luz, render (Cycles/AgX/OIDN/OptiX) e pós (compositor)."""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import anim, recursos, tipos
from .materiais import NT

FPS = 30

PERFIS = {
    # nome: resolução, amostras, limiar adaptativo, saltos
    "rascunho": dict(res=(480, 270), spp=12, limiar=.2, saltos=5, vol=1),
    "quadro": dict(res=(960, 540), spp=48, limiar=.05, saltos=8, vol=1),
    "previa": dict(res=(640, 360), spp=10, limiar=.15, saltos=5, vol=1),
    "previa_hd": dict(res=(960, 540), spp=24, limiar=.08, saltos=6, vol=1),
    "final": dict(res=(1920, 1080), spp=384, limiar=.012, saltos=14, vol=3),
    "final4k": dict(res=(3840, 2160), spp=256, limiar=.015, saltos=14, vol=3),
}


class Cena:
    def __init__(self, nome, titulo, dur, fps=FPS, exposicao=0.0, look="AgX - Medium High Contrast"):
        self.nome, self.titulo, self.dur, self.fps = nome, titulo, float(dur), fps
        for grupo in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras,
                      bpy.data.materials, bpy.data.node_groups, bpy.data.actions, bpy.data.worlds):
            for d in list(grupo):
                grupo.remove(d)
        tipos._cache_malha.clear()
        s = self.sc = bpy.context.scene
        s.name = nome
        for c in list(bpy.data.collections):
            bpy.data.collections.remove(c)
        s.render.fps = fps
        s.frame_start, s.frame_end = 1, int(round(dur * fps))
        s.unit_settings.system = "NONE"
        s.view_settings.view_transform = "AgX"
        s.view_settings.look = look
        s.view_settings.exposure = exposicao
        s.render.engine = "CYCLES"
        self.pos = dict(bloom=.35, limiar=1.2, tam=.55, dispersao=.006, vinheta=.28, grao=.0, raios=None)
        self.alvo = None
        self.cam = None

    # ---------------------------------------------------------------- objetos
    def colecao(self, nome):
        c = bpy.data.collections.get(nome)
        if c is None:
            c = bpy.data.collections.new(nome)
            self.sc.collection.children.link(c)
        return c

    def add(self, o, col=None):
        (self.colecao(col) if col else self.sc.collection).objects.link(o)
        return o

    def vazio(self, nome, loc=(0, 0, 0), pai=None, tam=.3):
        o = bpy.data.objects.new(nome, None)
        o.empty_display_size = tam
        o.location = loc
        o.parent = pai
        return self.add(o)

    def malha(self, nome, verts, faces, mats=None, suave=True, col=None):
        me = bpy.data.meshes.new(nome)
        me.from_pydata(verts, [], faces)
        me.update()
        if suave:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        o = bpy.data.objects.new(nome, me)
        for m in (mats if isinstance(mats, (list, tuple)) else [mats] if mats else []):
            me.materials.append(m)
        return self.add(o, col)

    def plano(self, nome, tam=(10, 10), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, div=1):
        nx = ny = div
        vs = [((i / nx - .5) * tam[0], (j / ny - .5) * tam[1], 0) for j in range(ny + 1) for i in range(nx + 1)]
        fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
              for j in range(ny) for i in range(nx)]
        o = self.malha(nome, vs, fs, mat, suave=div > 1)
        uv = o.data.uv_layers.new(name="UV")
        for l in o.data.loops:
            v = o.data.vertices[l.vertex_index].co
            uv.data[l.index].uv = (v.x / tam[0] + .5, v.y / tam[1] + .5)
        o.location, o.rotation_euler = loc, rot
        return o

    # ---------------------------------------------------------------- luz
    def area(self, nome, loc, alvo=(0, 0, 0), tam=(2, 2), forca=200, cor=(1, 1, 1), disco=False, espalha=180,
             camera=False):
        l = bpy.data.lights.new(nome, "AREA")
        l.shape = "ELLIPSE" if disco else "RECTANGLE"
        l.size, l.size_y = tam
        l.energy, l.color = forca, cor[:3]
        l.spread = math.radians(espalha)
        o = bpy.data.objects.new(nome, l)
        o.location = loc
        self.aponta(o, alvo)
        o.visible_camera = camera
        return self.add(o, "Luzes")

    def spot(self, nome, loc, alvo=(0, 0, 0), forca=500, cor=(1, 1, 1), ang=40, mistura=.3, raio=.1):
        l = bpy.data.lights.new(nome, "SPOT")
        l.energy, l.color, l.spot_size, l.spot_blend = forca, cor[:3], math.radians(ang), mistura
        l.shadow_soft_size = raio
        o = bpy.data.objects.new(nome, l)
        o.location = loc
        self.aponta(o, alvo)
        return self.add(o, "Luzes")

    def ponto(self, nome, loc, forca=100, cor=(1, 1, 1), raio=.1):
        l = bpy.data.lights.new(nome, "POINT")
        l.energy, l.color, l.shadow_soft_size = forca, cor[:3], raio
        o = bpy.data.objects.new(nome, l)
        o.location = loc
        return self.add(o, "Luzes")

    def painel(self, nome, loc, alvo=(0, 0, 0), tam=(3, 1), forca=8.0, cor=(1, 1, 1), borda=.35, modo="caixa",
               camera=False, vazado=False):
        """Softbox com queda suave nas bordas: é o que desenha os degradês bonitos no metal.
        vazado: onde está apagado, deixa ver o que há atrás (soma luz em vez de tapar o céu ou o domo)."""
        m = bpy.data.materials.new("mat_" + nome)
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = NT(m.node_tree, limpa=True)
        out = nt.no("ShaderNodeOutputMaterial")
        uv = nt.no("ShaderNodeTexCoord").outputs["UV"]
        s = nt.no("ShaderNodeSeparateXYZ", {0: uv})
        if modo == "caixa":
            def b(v):
                return nt.conta("MULTIPLY", nt.faixa(v, 0, borda, 0, 1, "SMOOTHSTEP"),
                                nt.faixa(v, 1, 1 - borda, 0, 1, "SMOOTHSTEP"))
            f = nt.conta("MULTIPLY", b(s.outputs[0]), b(s.outputs[1]))
        elif modo == "gradiente":     # um lado aceso, outro apagado
            f = nt.faixa(s.outputs[0], 0, 1, 0, 1, "SMOOTHERSTEP")
        else:                          # disco
            d = nt.vet("LENGTH", nt.vet("SUBTRACT", uv, (.5, .5, 0)))
            f = nt.faixa(d, .5, .5 - borda * .5, 0, 1, "SMOOTHSTEP")
        e = nt.no("ShaderNodeEmission", {"Color": cor, "Strength": nt.conta("MULTIPLY", f, forca)})
        g = nt.no("ShaderNodeNewGeometry")
        tr = nt.no("ShaderNodeBsdfTransparent")
        mx = nt.no("ShaderNodeMixShader", {0: g.outputs["Backfacing"]})
        luz_ = e.outputs[0]
        if vazado:
            soma = nt.no("ShaderNodeAddShader")
            nt.t.links.new(luz_, soma.inputs[0])
            nt.t.links.new(tr.outputs[0], soma.inputs[1])
            luz_ = soma.outputs[0]
        nt.t.links.new(luz_, mx.inputs[1])
        nt.t.links.new(tr.outputs[0], mx.inputs[2])
        nt.t.links.new(mx.outputs[0], out.inputs[0])
        o = self.plano(nome, tam, loc, mat=m)
        self.aponta(o, alvo, eixo="Z")
        o.visible_camera = camera
        o.visible_shadow = False
        m["forca_no"] = [n.name for n in nt.t.nodes if n.type == "MATH"][-1]
        for c in list(o.users_collection):
            c.objects.unlink(o)
        return self.add(o, "Luzes")

    def forca_painel(self, o, func, t0=0.0):
        """Anima a potência de um painel: func(t) multiplica a força nominal."""
        m = o.data.materials[0]
        s = m.node_tree.nodes[m["forca_no"]].inputs[1]
        base = s.default_value
        anim.anima(m.node_tree, s.path_from_id("default_value"), lambda t: base * func(t), self.dur, self.fps, t0)

    @staticmethod
    def aponta(o, alvo, eixo="-Z", cima="Y"):
        d = Vector(alvo) - Vector(o.location)
        if d.length > 1e-6:
            o.rotation_mode = "XYZ"
            o.rotation_euler = d.to_track_quat(eixo, cima).to_euler()
        return o

    def mundo(self, hdri="studio_small_01", forca=.5, rot=0.0, fundo=(0, 0, 0), visivel=False, tinta=None,
              inclina=0.0, corte=0.0):
        """HDRI só para reflexos/iluminação; a câmera sempre vê preto absoluto (direção de arte: fundo preto em tudo).
        corte > 0 apaga do HDRI tudo que for mais escuro que isso: nos espelhos sobra só o sol, sobre preto."""
        w = bpy.data.worlds.new("Mundo")
        self.sc.world = w
        try:
            w.use_nodes = True
        except Exception:
            pass
        nt = self.nt_mundo = NT(w.node_tree, limpa=True)
        out = nt.no("ShaderNodeOutputWorld")
        p = recursos.hdri(hdri) if hdri else None
        if p:
            tc = nt.no("ShaderNodeTexCoord")
            mp = nt.no("ShaderNodeMapping", {"Vector": tc.outputs["Generated"], "Rotation": (inclina, 0, rot)})
            env = nt.no("ShaderNodeTexEnvironment", {"Vector": mp.outputs[0]})
            env.image = bpy.data.images.load(p, check_existing=True)
            cor = env.outputs[0]
            if corte:
                lum = nt.no("ShaderNodeRGBToBW", {0: cor}).outputs[0]
                cor = nt.mistura(1.0, cor, nt.faixa(lum, corte, corte * 4, 0, 1, "SMOOTHSTEP"), modo="MULTIPLY")
            if tinta:
                cor = nt.mistura(1.0, cor, (*tinta, 1), modo="MULTIPLY")
                self.no_tinta = cor.node.inputs[7]          # animável com anima_tinta()
            self.no_mundo_map = mp
        else:
            cor = (.05, .05, .055, 1)
        bg = self.no_mundo = nt.no("ShaderNodeBackground", {"Color": cor, "Strength": forca})
        if visivel:
            nt.t.links.new(bg.outputs[0], out.inputs[0])
        else:
            bf = self.no_fundo = nt.no("ShaderNodeBackground", {"Color": fundo, "Strength": 1.0})
            lp = nt.no("ShaderNodeLightPath")
            mx = nt.no("ShaderNodeMixShader", {0: lp.outputs["Is Camera Ray"]})
            nt.t.links.new(bg.outputs[0], mx.inputs[1])
            nt.t.links.new(bf.outputs[0], mx.inputs[2])
            nt.t.links.new(mx.outputs[0], out.inputs[0])
        self.out_mundo = out
        return w

    def domo(self, objetos, hdri="studio_small_01", forca=.3, rot=0.0, tinta=(1, 1, 1), raio=80, nome="Domo"):
        """O mesmo HDRI, só que ligado a uma lista de objetos: as peças ganham reflexos ricos e o piso polido
        continua refletindo preto. Substitui o mundo da cena."""
        import bmesh
        from . import materiais
        self.mundo(None, 0.0)
        self.no_mundo.inputs[0].default_value = (0, 0, 0, 1)
        m, nt, out = materiais.novo("mat_" + nome)
        d = nt.vet("NORMALIZE", nt.no("ShaderNodeTexCoord").outputs["Object"])
        env = nt.no("ShaderNodeTexEnvironment", {"Vector": nt.no("ShaderNodeMapping", {"Vector": d, "Rotation": (0, 0, rot)}).outputs[0]})
        env.image = bpy.data.images.load(recursos.hdri(hdri), check_existing=True)
        e = nt.no("ShaderNodeEmission", {"Color": nt.mistura(1.0, env.outputs[0], (*tinta, 1), modo="MULTIPLY"), "Strength": forca})
        nt.t.links.new(e.outputs[0], out.inputs[0])
        m.cycles.emission_sampling = "NONE"
        me = bpy.data.meshes.new(nome)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=raio)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        o = self.add(bpy.data.objects.new(nome, me), "Luzes")
        o.visible_camera = o.visible_shadow = False
        self.so_ilumina([o], objetos, nome)
        return o

    def anima_mundo(self, forca=None, tinta=None, rot=None):
        """Amanhecer/anoitecer: força, cor e giro do HDRI ao longo do tempo."""
        t = self.nt_mundo.t
        if forca:
            anim.anima(t, self.no_mundo.inputs["Strength"].path_from_id("default_value"), forca, self.dur, self.fps)
        if tinta:
            anim.anima(t, self.no_tinta.path_from_id("default_value"), lambda q: (*tinta(q), 1), self.dur, self.fps)
        if rot:
            anim.anima(t, self.no_mundo_map.inputs["Rotation"].path_from_id("default_value"),
                       lambda q: (0, 0, rot(q)), self.dur, self.fps)

    def so_ilumina(self, luzes, objetos, nome="Recebem"):
        """Light linking: estas luzes só existem para estes objetos (não aparecem em espelhos/pisos)."""
        col = bpy.data.collections.get(nome) or bpy.data.collections.new(nome)
        for o in objetos:
            if o.name not in col.objects:
                col.objects.link(o)
        for l in (luzes.values() if isinstance(luzes, dict) else luzes):
            l.light_linking.receiver_collection = col
        return col

    # ---------------------------------------------------------------- câmera
    def camera(self, lente=50, f=None, sensor=36.0):
        c = bpy.data.cameras.new("Camera")
        o = self.cam = bpy.data.objects.new("Camera", c)
        self.add(o)
        c.lens, c.sensor_width = lente, sensor
        c.clip_start, c.clip_end = .01, 2000
        if f:
            c.dof.use_dof = True
            c.dof.aperture_fstop = f
            c.dof.aperture_blades = 9
            c.dof.aperture_rotation = .3
        self.sc.camera = o
        o.rotation_mode = "QUATERNION"
        return o

    def anima_camera(self, pos, alvo, rolagem=None, foco=None, lente=None, fstop=None, treme=0.0, semente=3,
                     cima=None, cortes=()):
        """pos(t), alvo(t) -> vetores; rolagem em graus; foco(t) -> ponto 3D ou distância; cima(t) -> vetor
        "para cima"; cortes = instantes de corte seco."""
        n = int(round(self.dur * self.fps)) + 1
        T = [i / self.fps for i in range(n)]
        ru = anim.Ruido(semente)
        L, Q, F = [], [], []
        qa = None
        for t in T:
            p, a = Vector(pos(t)), Vector(alvo(t))
            if treme:
                p += Vector(ru.vec(t * .55)) * treme + Vector(ru.vec(t * 1.9 + 50)) * treme * .22
                a += Vector(ru.vec(t * .5 + 9)) * treme * .5
            if cima:
                f = (a - p).normalized()
                u = Vector(cima(t))
                d = f.cross(u)
                d = d.normalized() if d.length > 1e-5 else Vector((1, 0, 0))
                u = d.cross(f)
                q = Matrix(((d.x, u.x, -f.x), (d.y, u.y, -f.y), (d.z, u.z, -f.z))).to_quaternion()
            else:
                q = (a - p).to_track_quat("-Z", "Y")
            if rolagem:
                r = rolagem(t) if callable(rolagem) else rolagem
                q = q @ Matrix.Rotation(math.radians(r), 3, "Z").to_quaternion()
            if qa is not None and qa.dot(q) < 0:       # mesmo hemisfério: evita giro longo
                q.negate()
            qa = q.copy()
            L.append(tuple(p)); Q.append(tuple(q))
            self._traj = (T, L, Q, [lente(x) for x in T] if lente else [self.cam.data.lens] * len(T))
            if foco:
                fo = foco(t)
                if hasattr(fo, "__len__"):
                    eixo = q @ Vector((0, 0, -1))
                    fo = max(.02, (Vector(fo) - p).dot(eixo))
                F.append(fo)
        k = dict(fps=self.fps, cortes=cortes)
        anim.grava(self.cam, "location", T, L, **k)
        anim.grava(self.cam, "rotation_quaternion", T, Q, **k)
        if foco:
            anim.grava(self.cam.data, "dof.focus_distance", T, F, **k)
        if lente:
            anim.grava(self.cam.data, "lens", T, [lente(t) for t in T], **k)
        if fstop:
            anim.grava(self.cam.data, "dof.aperture_fstop", T, [fstop(t) for t in T], **k)

    def recentra(self, t0, t1, dx=0.0, dy=0.0):
        """Acerta a assinatura no quadro por deslocamento de lente: a imagem anda sem mudar perspectiva,
        movimento nem sincronia. dx, dy = fração do quadro (positivo: para a direita / para cima); entra de t0 a t1."""
        q = lambda t: anim.suave(anim.faixa(t, t0, t1))
        for eixo, v in (("shift_x", -dx), ("shift_y", -dy * 9 / 16)):          # o Blender mede em larguras de quadro
            if v:
                anim.anima(self.cam.data, eixo, lambda t, v=v: v * q(t), self.dur, self.fps)
        self._desvio = lambda t: (dx * q(t), dy * q(t))

    def raios_de(self, ponto, forca=None):
        """Feixes de sol do compositor saem sempre da posição real da fonte na tela. Chamar depois da câmera."""
        if self.sc.compositing_node_group is None:
            self.compositor()
        from mathutils import Quaternion
        T, L, Q, Le = self._traj
        P = []
        for t, l, q, f in zip(T, L, Q, Le):
            d = Quaternion(q).inverted() @ (Vector(ponto(t)) - Vector(l))
            z = max(1e-3, -d.z)
            k = f / self.cam.data.sensor_width
            sx, sy = self._desvio(t) if hasattr(self, "_desvio") else (0, 0)
            P.append((.5 + d.x / z * k + sx, .5 + d.y / z * k * 16 / 9 + sy))
        s = self.no_raios.inputs["Sun Position"]
        ng = self.sc.compositing_node_group
        anim.grava(ng, s.path_from_id("default_value"), T, np.clip(np.array(P), -2, 3), self.fps)
        if forca:
            anim.anima(ng, self.no_raios.inputs["Strength"].path_from_id("default_value"), forca, self.dur, self.fps)

    # ---------------------------------------------------------------- pós
    def compositor(self):
        s = self.sc
        ng = bpy.data.node_groups.new("Pos_" + self.nome, "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        nt = NT(ng)
        rl = nt.no("CompositorNodeRLayers")
        img = rl.outputs["Image"]
        P = self.pos
        if P.get("raios"):
            g = nt.no("CompositorNodeGlare", {"Image": img, "Type": "Sun Beams", "Threshold": P["raios"].get("limiar", 1.5),
                                              "Strength": P["raios"].get("forca", .5), "Size": P["raios"].get("tam", .3)})
            if "teto" in P["raios"]:                          # sem teto, o disco da fonte sozinho enevoa o quadro inteiro
                g.inputs["Clamp"].default_value, g.inputs["Maximum"].default_value = True, P["raios"]["teto"]
            self.no_raios = g
            g.inputs["Sun Position"].default_value = P["raios"].get("pos", (.5, .5))
            img = g.outputs["Image"]
        if P["bloom"]:
            g = nt.no("CompositorNodeGlare", {"Image": img, "Type": "Bloom", "Quality": "High", "Threshold": P["limiar"],
                                              "Smoothness": .35, "Strength": P["bloom"], "Size": P["tam"],
                                              "Saturation": 1.0, "Maximum": P.get("teto", 30.0), "Clamp": True})
            img = g.outputs["Image"]
        if P["dispersao"]:
            ld = nt.no("CompositorNodeLensdist", {"Image": img, "Distortion": 0.0, "Dispersion": P["dispersao"], "Fit": False})
            img = ld.outputs["Image"]
        if P["vinheta"]:
            el = nt.no("CompositorNodeEllipseMask", {"Size": (.98, .92)})
            bl = nt.no("CompositorNodeBlur", {"Image": el.outputs[0], "Size": (260, 260), "Type": "Fast Gaussian",
                                              "Extend Bounds": False})
            self.no_vinheta = bl
            f = nt.faixa(bl.outputs[0], 0, 1, 1 - P["vinheta"], 1.0)
            img = nt.mistura(1.0, img, f, modo="MULTIPLY")
        go = nt.no("NodeGroupOutput")
        ng.links.new(img, go.inputs[0])
        s.compositing_node_group = ng
        s.render.use_compositing = True

    # ---------------------------------------------------------------- render
    def render_config(self, perfil="previa", dispositivo="CPU", mb=True, obt=.5):
        p = PERFIS[perfil]
        s, c = self.sc, self.sc.cycles
        s.render.resolution_x, s.render.resolution_y = p["res"]
        s.render.resolution_percentage = 100
        s.render.use_motion_blur = mb
        s.render.motion_blur_shutter = obt
        s.render.motion_blur_position = "START"            # obturador abre no quadro: cortes secos ficam limpos
        # Não ligar: com "Persistent Data" + motion blur o Cycles 5.3 perde uma letra inteira por um quadro sempre que
        # uma peça para ou volta a se mexer (medido: 9 de 53 quadros com defeito no Esporte; desligado, nenhum).
        s.render.use_persistent_data = False
        s.render.film_transparent = False
        c.samples = p["spp"]
        c.use_adaptive_sampling = True
        c.adaptive_threshold = p["limiar"]
        c.adaptive_min_samples = max(4, p["spp"] // 6)
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        c.denoising_prefilter = "ACCURATE"
        c.max_bounces = p["saltos"]
        c.diffuse_bounces = min(4, p["saltos"])
        c.glossy_bounces = p["saltos"]
        c.transmission_bounces = p["saltos"] + 4
        c.transparent_max_bounces = 24
        c.volume_bounces = p["vol"]
        c.sample_clamp_indirect = 8.0
        c.sample_clamp_direct = 16.0                       # segura faísca isolada sem apagar os brilhos do metal
        c.caustics_reflective = False
        c.caustics_refractive = False
        c.blur_glossy = .3
        c.use_light_tree = True
        if p["res"][0] <= 640:                             # prévia: mar com malha mais leve
            for o in s.objects:
                for m in o.modifiers:
                    if m.type == "OCEAN":
                        m.resolution = min(m.resolution, 9)
        configura_dispositivo(s, dispositivo)
        if self.sc.compositing_node_group is None:
            self.compositor()
        self.ajusta_pos()

    def ajusta_pos(self):
        """Efeitos medidos em pixels acompanham a resolução."""
        k = self.sc.render.resolution_x / 1920
        if hasattr(self, "no_vinheta"):
            self.no_vinheta.inputs["Size"].default_value = (520 * k, 520 * k)

    def salva(self, caminho, nota=""):
        """Grava o .blend autossuficiente: imagens embutidas, sem as fontes comerciais (as letras já são malha),
        pronto para abrir e renderizar na placa de vídeo."""
        s = self.sc
        for im in bpy.data.images:
            if im.source == "FILE" and im.packed_file is None and im.users:
                im.pack()
        from . import tipos
        for cu in [q for q in bpy.data.curves if q.users == 0]:
            bpy.data.curves.remove(cu)
        for f in list(bpy.data.fonts):
            bpy.data.fonts.remove(f)
        tipos._fontes.clear()
        tx = bpy.data.texts.get("LEIA-ME") or bpy.data.texts.new("LEIA-ME")
        tx.clear()
        tx.write(nota or self.titulo)
        antes = (s.cycles.device, s.render.filepath)
        s.cycles.device = "GPU"                            # sem placa configurada o Blender usa a CPU sozinho
        s.render.filepath = f"//render/{self.nome}/"
        s.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=caminho, compress=True, copy=True, relative_remap=True)
        s.cycles.device, s.render.filepath = antes


def configura_dispositivo(s, disp="CPU"):
    """CPU, OPTIX, CUDA, HIP, METAL ou AUTO (tenta OptiX -> CUDA -> HIP -> METAL -> CPU)."""
    s.cycles.device = "CPU"
    if disp == "CPU":
        return "CPU"
    pref = bpy.context.preferences.addons["cycles"].preferences
    for tipo in (["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"] if disp == "AUTO" else [disp]):
        try:
            pref.compute_device_type = tipo
            (getattr(pref, "refresh_devices", None) or pref.get_devices)()
        except Exception:
            continue
        gpus = [d for d in pref.devices if d.type == tipo]
        if gpus:
            for d in pref.devices:
                d.use = d.type == tipo
            s.cycles.device = "GPU"
            try:
                s.cycles.denoising_use_gpu = True          # mesmo denoiser das prévias, só que na placa
            except Exception:
                pass
            print(f"Placa: {', '.join(d.name for d in gpus)} ({tipo})", flush=True)
            if not all(getattr(d, "meets_driver_requirement", True) for d in gpus):
                print("ATENÇÃO: o driver da placa é antigo para este Blender. Atualize no site da NVIDIA se o render parar.", flush=True)
            return tipo
    print("ATENÇÃO: nenhuma placa de vídeo compatível respondeu; o render vai no processador e demora muito mais. "
          "Se você tem uma NVIDIA, atualize o driver e tente de novo.", flush=True)
    return "CPU"
