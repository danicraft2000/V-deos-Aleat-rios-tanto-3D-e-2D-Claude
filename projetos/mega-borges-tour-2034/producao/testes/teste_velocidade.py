"""Benchmark + quadro de look: palco frontal (desenho 2) no Cycles CPU."""
import bpy, bmesh, math, sys, time, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RES = argv[0] if argv else "1280x720"
SAMPLES = int(argv[1]) if len(argv) > 1 else 64
OUT = argv[2] if len(argv) > 2 else "teste.png"
HAZE = (argv[3] if len(argv) > 3 else "1") == "1"
ENGINE = argv[4] if len(argv) > 4 else "CYCLES"
W, H = map(int, RES.split("x"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, base, rough=0.5, metal=0.0, emit=None, estr=0.0, noise=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    if noise:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.0
        n.inputs["Detail"].default_value = 8
        r = nt.nodes.new("ShaderNodeMapRange")
        r.inputs["To Min"].default_value = rough - noise; r.inputs["To Max"].default_value = rough + noise
        nt.links.new(n.outputs["Fac"], r.inputs["Value"])
        nt.links.new(r.outputs["Result"], b.inputs["Roughness"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08
        nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

M_STONE = mat("pedra", (0.78, 0.78, 0.76), 0.45, noise=0.15)
M_STONE2 = mat("pedra_media", (0.42, 0.42, 0.42), 0.55, noise=0.1)
M_DARK = mat("tela", (0.02, 0.02, 0.025), 0.15, emit=(0.05, 0.08, 0.2), estr=0.4)
M_NICHE = mat("nicho", (0.03, 0.03, 0.03), 0.7)
M_GOLD = mat("ouro", (1.0, 0.72, 0.25), 0.22, metal=1.0)
M_IRON = mat("torre", (0.12, 0.12, 0.13), 0.5, metal=0.6)
M_FLOOR = mat("chao", (0.18, 0.18, 0.18), 0.8, noise=0.1)
M_PERSON = mat("publico", (0.05, 0.05, 0.05), 0.8)
M_PHONE = mat("celular", (1, 1, 1), 0.5, emit=(0.85, 0.9, 1.0), estr=6)

def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.data.materials.append(m)
    bpy.ops.object.transform_apply(scale=True)
    bev = o.modifiers.new("bev", "BEVEL"); bev.width = 0.06; bev.segments = 2
    return o

def cyl(name, loc, r, h, m, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o

def lathe(name, prof, loc, m, scale=1.0, steps=64):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((r * scale, 0, z * scale)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=steps, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.location = loc; o.data.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    sol = o.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.06 * scale
    return o

BELL = [(0.0, 1.25), (0.18, 1.25), (0.3, 1.2), (0.38, 1.05), (0.42, 0.8), (0.46, 0.55),
        (0.55, 0.32), (0.7, 0.15), (0.8, 0.05), (0.82, 0.0)]

# ---------- palco ----------
DECK = 2.2
box("deck", (0, 4, DECK / 2), (64, 22, DECK), M_STONE2)
box("deck_frente", (0, -7.2, DECK / 2), (26, 0.6, DECK + 0.4), M_STONE)
# portico central
box("fundo_central", (0, 9, DECK + 8), (22, 1, 16), M_STONE2)
for i, x in enumerate((-6.2, 0, 6.2)):
    s = box(f"tela_c{i}", (x, 8.4, DECK + 9.2), (5.2, 0.3, 10.5), M_DARK)
    s.modifiers["bev"].width = 0.9; s.modifiers["bev"].segments = 6
box("entablamento", (0, -5.5, DECK + 17), (25, 3, 2.2), M_STONE)
box("teto_portico", (0, 2, DECK + 17.6), (25, 15, 1), M_STONE2)
# fronton (prisma triangular)
me = bpy.data.meshes.new("fronton"); bm = bmesh.new()
pts = [(-12.8, DECK + 18.1), (12.8, DECK + 18.1), (0, DECK + 25.5)]
f0 = [bm.verts.new((x, -6.8, z)) for x, z in pts]; f1 = [bm.verts.new((x, -4.2, z)) for x, z in pts]
bm.faces.new(f0[::-1]); bm.faces.new(f1)
for a in range(3):
    b = (a + 1) % 3; bm.faces.new((f0[a], f0[b], f1[b], f1[a]))
bm.normal_update(); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("fronton", me); sc.collection.objects.link(o); o.data.materials.append(M_STONE)
o.modifiers.new("b", "BEVEL").width = 0.1
# 5 sinos em nichos
for x, s in ((-7.2, 0.9), (-3.9, 1.3), (0, 1.9), (3.9, 1.3), (7.2, 0.9)):
    zb = DECK + 18.6
    n = box(f"nicho{x}", (x, -6.75, zb + 1.3 * s), (2.3 * s, 0.3, 2.6 * s), M_NICHE)
    n.modifiers["bev"].width = 0.9 * s; n.modifiers["bev"].segments = 8; n.modifiers["bev"].limit_method = "NONE"
    lathe(f"sino{x}", BELL, (x, -7.2, zb + 0.15 * s), M_GOLD, scale=1.5 * s)
    l = bpy.data.lights.new(f"luz_sino{x}", "POINT"); l.energy = 300 * s; l.color = (1, 0.75, 0.4); l.shadow_soft_size = 0.3
    lo = bpy.data.objects.new(l.name, l); sc.collection.objects.link(lo); lo.location = (x, -8.5, zb + 1.2 * s)
# colunas
for x in (-10.6, 10.6):
    cyl("coluna", (x, -5.5, DECK + 8), 0.85, 16, M_STONE)
    b = cyl("base", (x, -5.5, DECK + 0.5), 1.35, 1.0, M_STONE)
    bpy.ops.mesh.primitive_torus_add(location=(x, -5.5, DECK + 1.15), major_radius=1.05, minor_radius=0.35)
    t = bpy.context.object; t.data.materials.append(M_STONE); bpy.ops.object.shade_smooth()
    cyl("capitel", (x, -5.5, DECK + 15.6), 1.3, 0.8, M_STONE)
# alas laterais
for side in (-1, 1):
    ang = side * math.radians(-8)
    cx = side * 22.5
    w = box(f"ala{side}", (cx, 6.5, DECK + 7), (19, 1.2, 14), M_STONE)
    w.rotation_euler.z = ang
    for k, dx in enumerate((-4.6, 4.6)):
        p = Vector((dx, -0.7, 0)); p.rotate(w.rotation_euler)
        s = box(f"tela_l{side}{k}", (cx + p.x, 6.5 + p.y, DECK + 6.6), (5.2, 0.3, 9.5), M_DARK, rot=(0, 0, ang))
        s.modifiers["bev"].width = 0.7; s.modifiers["bev"].segments = 6
    for dx in (-9.3, 0, 9.3):
        p = Vector((dx, -0.9, 0)); p.rotate(w.rotation_euler)
        box("pilar", (cx + p.x, 6.5 + p.y, DECK + 7), (1.6, 0.6, 14), M_STONE2, rot=(0, 0, ang))
    box(f"torre{side}", (side * 13.6, -3.0, DECK + 20.2), (3.2, 3.2, 4.2), M_IRON)
# pista central (passarela)
box("passarela", (0, -22, DECK / 2), (5, 30, DECK), M_STONE2)
box("chao", (0, -40, -0.05), (400, 200, 0.1), M_FLOOR)

# ---------- publico (instancias) ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.22, depth=1.55, location=(0, 0, -50))
pessoa = bpy.context.object; pessoa.data.materials.append(M_PERSON)
bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.13, location=(0, 0, -50))
cel = bpy.context.object; cel.data.materials.append(M_PHONE)
random.seed(7)
pcol = bpy.data.collections.new("publico"); sc.collection.children.link(pcol)
for i in range(2500):
    x = random.uniform(-45, 45); y = random.uniform(-90, -12)
    if abs(x) < 3.5 and y > -37: continue
    o = bpy.data.objects.new("p", pessoa.data); o.location = (x, y, 0.78 + random.uniform(-0.08, 0.08)); pcol.objects.link(o)
    if random.random() < 0.35:
        c = bpy.data.objects.new("c", cel.data); c.location = (x + 0.2, y, 1.9 + random.uniform(0, 0.4)); c.scale = (0.5, 0.2, 0.8); pcol.objects.link(c)
pessoa.hide_render = cel.hide_render = True

# ---------- luzes ----------
def spot(loc, target, energy, color, size=math.radians(14)):
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = energy; l.color = color; l.spot_size = size; l.spot_blend = 0.3
    l.shadow_soft_size = 0.2
    o = bpy.data.objects.new("spot", l); sc.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
for x in (-18, -9, 9, 18):
    spot((x, 9.5, DECK + 22), (x * 0.3, -30, 0), 60000, (0.55, 0.7, 1.0), math.radians(9))
spot((0, -60, 30), (0, -4, DECK + 12), 120000, (1.0, 0.92, 0.85), math.radians(30))
spot((-40, -40, 25), (0, 0, DECK + 10), 40000, (0.9, 0.6, 1.0), math.radians(25))
spot((40, -40, 25), (0, 0, DECK + 10), 40000, (0.9, 0.6, 1.0), math.radians(25))

# mundo: noite
w = bpy.data.worlds.new("noite"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.004, 0.006, 0.014, 1); bg.inputs["Strength"].default_value = 1
if HAZE:
    vol = w.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = 0.004
    w.node_tree.links.new(vol.outputs[0], w.node_tree.nodes["World Output"].inputs["Volume"])

# camera (vista do desenho)
cam = bpy.data.cameras.new("cam"); cam.lens = 28
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, -62, 9.5); co.rotation_euler = (math.radians(87), 0, 0)

# render
sc.render.engine = ENGINE
cy = sc.cycles; cy.device = "CPU"; cy.samples = SAMPLES; cy.use_adaptive_sampling = True
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 6; cy.volume_bounces = 0; cy.volume_step_rate = 8.0
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
sc.render.filepath = OUT
t = time.time()
bpy.ops.render.render(write_still=True)
print(f"BENCH {RES} samples={SAMPLES} haze={HAZE}: {time.time() - t:.1f}s")
