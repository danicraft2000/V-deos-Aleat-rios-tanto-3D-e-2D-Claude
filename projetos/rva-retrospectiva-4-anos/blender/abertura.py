"""Abertura fotorrealista em Cycles: quarto escuro, a TV de tubo acende sozinha e a câmera mergulha na tela.

  python blender/abertura.py tela                 gera os quadros que passam na TV
  python blender/abertura.py quadro 200 saida.png um quadro de teste
  python blender/abertura.py render               quadros-chave (pula os que já existem)
  python blender/abertura.py placa                interpola os quadros-chave por fluxo óptico -> cache/trechos/placa_abertura.npy
  python blender/abertura.py salvar               grava blender/abertura.blend
"""
import math, pathlib, sys
import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "blender"), str(RAIZ / "motor")]
CACHE = RAIZ / "cache" / "abertura"
N = 360
CHAVES = sorted({*range(0, 280, 4), *range(280, N, 2), N - 1})      # câmera lenta: 1 a cada 4; mergulho: 1 a cada 2


def placa():
    """Preenche os quadros entre as chaves (a imagem da TV é desenhada depois, pelo motor GLSL, presa à mesma câmera)."""
    import cv2, json
    d = CACHE / "render"; le = lambda f: cv2.imread(str(d / f"{f:04d}.png"))
    h, w = le(0).shape[:2]; saida = RAIZ / "cache/trechos/placa_abertura.npy"
    a = np.lib.format.open_memmap(saida, "w+", np.uint8, (N, h, w, 3)); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    gx, gy = np.meshgrid(np.arange(w, dtype="f4"), np.arange(h, dtype="f4"))
    claro = lambda im: cv2.createCLAHE(3, (8, 8)).apply(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))          # o quarto é escuro: realça para o fluxo achar as bordas
    for f0, f1 in zip(CHAVES, CHAVES[1:]):
        A, B = le(f0), le(f1); a[f0], a[f1] = A, B
        if f1 - f0 < 2:
            continue
        ga, gb = claro(A), claro(B); ab, ba = (cv2.GaussianBlur(dis.calc(x, y, None), (0, 0), 3) for x, y in ((ga, gb), (gb, ga)))
        for f in range(f0 + 1, f1):
            k = (f - f0) / (f1 - f0)
            pa = cv2.remap(A, gx - k * ab[..., 0], gy - k * ab[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            pb = cv2.remap(B, gx - (1 - k) * ba[..., 0], gy - (1 - k) * ba[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            a[f] = cv2.addWeighted(pa, 1 - k, pb, k, 0)
    a.flush()
    t = np.stack([cv2.imread(str(CACHE / "tela" / f"{f:04d}.png")) for f in range(N)]); np.save(RAIZ / "cache/trechos/placa_tela.npy", t)
    i = RAIZ / "cache/trechos/indice.json"; j = json.loads(i.read_text()); j["placa_abertura"] = [N, h, w, 3]; j["placa_tela"] = [N, 480, 640, 3]; i.write_text(json.dumps(j))
    print("placa:", a.shape)


def tela():
    import cv2
    d = CACHE / "tela"; d.mkdir(parents=True, exist_ok=True)
    v = np.load(RAIZ / "cache/trechos/rva_vinheta.npy", mmap_mode="r"); r = np.random.default_rng(1)
    barras = np.zeros((480, 640, 3), np.uint8)
    for i, c in enumerate([(191, 191, 191), (0, 191, 191), (191, 191, 0), (0, 191, 0), (191, 0, 191), (0, 0, 191), (191, 0, 0)]):
        barras[:, i * 640 // 7:(i + 1) * 640 // 7] = c
    barras[360:] = (18, 18, 18); barras[360:, 91:182] = (235, 235, 235); barras[360:, :91] = (76, 33, 0)
    yy = np.arange(480)[:, None, None]
    for f in range(N):
        t = f / 30
        chi = cv2.resize(np.repeat(r.integers(0, 256, (240, 320, 1), np.uint8), 3, 2), (640, 480), interpolation=cv2.INTER_LINEAR).astype(float)
        if t < 4.7: im = np.zeros((480, 640, 3))
        elif t < 6.4: im = chi * .8
        elif t < 7.8:
            m = max(0, 1 - (t - 6.4) * 4); im = barras * (1 - m) + chi * m + r.normal(0, 6, (480, 640, 1))
        else:
            m = max(0, 1 - (t - 7.8) * 5); q = cv2.resize(v[min(int((t - 7.8) * 30 * 1.75) + 78, len(v) - 1)], (640, 480), interpolation=cv2.INTER_CUBIC)
            im = q * (1 - m) + chi * m + r.normal(0, 4, (480, 640, 1))
        im = im * (.90 + .10 * np.sin(yy * math.pi / 1.5)) + 9 * (np.abs(((yy / 480 - t * .35) % 1) - .5) < .05)
        if 4.7 <= t < 5.15:                                  # liga: ponto -> linha -> quadro
            k = (t - 4.7) / .45; h = max(3, int(480 * max(0, (k - .4) / .6) ** 2)); w = max(8, int(640 * min(1, k / .4)))
            p = cv2.resize(np.clip(im + 90 * (1 - k), 0, 255), (w, h)); im = np.zeros((480, 640, 3)); im[240 - h // 2:240 - h // 2 + h, 320 - w // 2:320 - w // 2 + w] = np.clip(p + 160 * (1 - k), 0, 255)
        cv2.imwrite(str(d / f"{f:04d}.png"), np.clip(im, 0, 255).astype(np.uint8))
    print("tela:", N, "quadros")


def cena():
    import bpy
    import logos as L, tv as T
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    def madeira(nome, a, b, esc=(1, 9, 9), rug=.32):
        m = L.material(nome, a, 0, rug, .25); nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        tc, mp, ns, cr, bp = (nt.nodes.new(x) for x in ('ShaderNodeTexCoord', 'ShaderNodeMapping', 'ShaderNodeTexNoise', 'ShaderNodeValToRGB', 'ShaderNodeBump'))
        mp.inputs['Scale'].default_value = esc; ns.inputs['Scale'].default_value = 2.2; ns.inputs['Detail'].default_value = 7; ns.inputs['Distortion'].default_value = 1.1
        cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = L.cor(a), L.cor(b); cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .35, .68
        bp.inputs['Strength'].default_value = .12
        for x, y in ((tc.outputs['Object'], mp.inputs[0]), (mp.outputs[0], ns.inputs['Vector']), (ns.outputs[0], cr.inputs[0]), (cr.outputs[0], p.inputs['Base Color']), (ns.outputs[0], bp.inputs['Height']), (bp.outputs[0], p.inputs['Normal'])):
            nt.links.new(x, y)
        return m
    # tela: vídeo emissivo
    mt = L.material('tela_video', '000000', 0, .06, 1); nt = mt.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    im = bpy.data.images.load(str(CACHE / 'tela' / '0000.png')); im.source = 'SEQUENCE'
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.image_user.frame_duration = N; tx.image_user.frame_start = 1; tx.image_user.frame_offset = -1; tx.image_user.use_auto_refresh = True; tx.extension = 'EXTEND'
    nt.links.new(tx.outputs[0], p.inputs['Emission Color'])
    lp, mr = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMapRange')          # a câmera vê a tela correta; o quarto recebe mais luz dela
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 9.0, 1.05
    nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs['Value']); nt.links.new(mr.outputs[0], p.inputs['Emission Strength'])
    dono = L.pai('MOVEL')
    esc, clara = madeira('imbuia', '1C0E07', '4A2814'), madeira('assoalho', '1A100A', '3C2616', (9, 1, 1), .4)
    T.caixa('tampo', (5.6, 2.3, .12), (0, 0, -.06), esc, dono, .025, 3)
    T.caixa('frente', (5.4, 2.1, 1.5), (0, .05, -.87), esc, dono, .02, 2)
    for x in (-1.32, 1.32):
        T.caixa('gaveta', (2.5, .05, 1.2), (x, -1.02, -.86), esc, dono, .03, 3); T.caixa('puxador', (.5, .05, .04), (x, -1.08, -.55), L.material('latao', 'B08A3C', 1, .28), dono, .012, 2)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -1.65)); bpy.context.object.data.materials.append(clara)
    par = madeira('parede', '232833', '2C3240', (1, 1, 1), .85)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 1.6, 4), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(par)
    v = T.videocassete(); v.location, v.scale = (0, .05, .215), (.98, .98, .98)
    t = T.tv(mt); t.location = (0, .1, .42 + .93); bpy.data.objects['tela'].location.y -= .03
    for i in range(5):
        f = T.fita(f'fita{i}', ['E8E2D2', 'D9C27A', 'C8D4E0', 'E3C6B8', 'E8E2D2'][i]); f.scale = (.62,) * 3
        f.location, f.rotation_euler = (2.02 + .03 * math.sin(i * 7), -.25 + .03 * math.cos(i * 5), .08 + i * .157), (0, 0, -.32 + .1 * math.sin(i * 3.1)); f.rotation_euler.x = -math.pi / 2; f.rotation_euler.rotate_axis('Y', 0)
        f.rotation_mode = 'XYZ'; f.rotation_euler = (-math.pi / 2, 0, -.32 + .12 * math.sin(i * 3.1))
    f = T.fita('fita_pe'); f.scale, f.location, f.rotation_euler = (.62,) * 3, (-2.05, -.1, .33), (-.16, 0, .42)
    # visor do videocassete piscando
    cu = bpy.data.curves.new('hora', 'FONT'); cu.body = '30:01:23'; cu.size = .13; cu.align_x = 'CENTER'; cu.font = bpy.data.fonts.load(str(RAIZ / 'fontes/tipografia/VT323.ttf')); cu.materials.append(L.material('verde', '18FFB0', 0, .5, 0, 7))
    o = bpy.data.objects.new('hora', cu); sc.collection.objects.link(o); o.location, o.rotation_euler = (.765, -.70, .225), (math.pi / 2, 0, 0)
    # luar pela persiana
    pers = L.material('persiana', '050505', 0, .9)
    for i in range(16):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-6.2, -4.6, 2.6 + i * .24)); o = bpy.context.object; o.scale, o.rotation_euler = (3.6, .02, .12), (0, 0, .9); o.data.materials.append(pers)
    def area(nome, pos, alvo, tam, e, c):
        l = bpy.data.lights.new(nome, 'AREA'); l.energy, l.size, l.color = e, tam, c; o = bpy.data.objects.new(nome, l); sc.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    area('luar', (-9.5, -7.4, 6.8), (1.2, 1.6, 1.4), .5, 1500, (.42, .58, 1)); area('contra', (3.8, 1.2, 4.4), (0, 0, 1), 1.2, 26, (.5, .62, 1)); area('quente', (5.5, -3.5, 2.2), (0, 0, .6), .8, 14, (1, .55, .28))
    w = bpy.data.worlds.new('noite'); sc.world = w
    if not w.node_tree: w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.0012, .0016, .003, 1)
    cam = L.camera(sc, (1.4, -7.2, 1.7), lente=42); cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = .9
    L.cycles(sc, 1600, 900, 16); sc.cycles.max_bounces = 5; sc.cycles.sample_clamp_indirect = 3; sc.view_settings.view_transform = 'Standard'; sc.render.fps = 30
    sc.frame_start, sc.frame_end = 1, N
    sys.path.insert(0, str(RAIZ / 'motor'))
    from curvas import trilho, suave, parte, chega
    zc = 1.35 + .06; dc = .63 / math.tan(math.atan(18 / 42 * 9 / 16))
    ch = [(0, ((2.6, -6.6, 1.15), (.5, 0, .75))), (4.6, ((1.5, -6.0, 1.5), (.05, 0, 1.05)), suave), (9.4, ((.5, -4.2, 1.52), (-.1, 0, 1.33)), suave), (12.0, ((-.16, -.43 - dc * .80, zc), (-.16, 0, zc)), parte)]
    for f in range(N):
        a, b = trilho(f / 30, ch); cam.location = a; cam.rotation_euler = (Vector(b) - Vector(a)).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_euler', frame=f + 1)
        cam.data.dof.focus_distance = float(np.linalg.norm(a - np.array([-.16, -.4, 1.4]))); cam.data.dof.keyframe_insert('focus_distance', frame=f + 1)
    return sc


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "tela":
        tela(); sys.exit()
    if cmd == "placa":
        placa(); sys.exit()
    import bpy
    sc = cena()
    if cmd == "salvar":
        bpy.ops.wm.save_as_mainfile(filepath=str(RAIZ / "blender/abertura.blend"), compress=True); sys.exit()
    fs = [int(sys.argv[2])] if cmd == "quadro" else [*CHAVES[::-1]] if len(sys.argv) > 2 else CHAVES
    d = CACHE / "render"; d.mkdir(parents=True, exist_ok=True)
    if cmd == "quadro":
        sc.render.resolution_percentage = 50
    for f in fs:
        alvo = pathlib.Path(sys.argv[3]).resolve() if cmd == "quadro" else d / f"{f:04d}.png"
        if cmd == "render" and alvo.exists():
            continue
        sc.frame_set(f + 1); tmp = alvo.with_name("tmp_" + alvo.name); sc.render.filepath = str(tmp); bpy.ops.render.render(write_still=True); tmp.rename(alvo)
        if f % 8 == 0 or cmd == "quadro":
            print(f"abertura {f}/{N}", flush=True)
