"""Quadro de teste do exterior: monta a cena e renderiza um still.
Uso: /opt/bvenv/bin/python teste.py --cam x,y,z --alvo x,y,z --lente 24 --res 960 --spp 16 --saida arquivo.png"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402


def vetor(s):
    return tuple(float(v) for v in s.split(","))


ap = argparse.ArgumentParser()
ap.add_argument("--cam", type=vetor, default=(-2.0, -14.0, 1.6))
ap.add_argument("--alvo", type=vetor, default=(-2.0, 0.0, 3.2))
ap.add_argument("--lente", type=float, default=24.0)
ap.add_argument("--res", type=int, default=960)
ap.add_argument("--spp", type=int, default=16)
ap.add_argument("--saida", default="/tmp/teste.png")
ap.add_argument("--sem-vegetacao", action="store_true")
ap.add_argument("--sem-vizinhanca", action="store_true")
ap.add_argument("--elev", type=float, default=74.0)
ap.add_argument("--az", type=float, default=-130.0)
ap.add_argument("--sol", type=float, default=4.6)
ap.add_argument("--ceu", type=float, default=0.06)
ap.add_argument("--expo", type=float, default=0.0)
ap.add_argument("--look", default="AgX - Medium High Contrast")
ap.add_argument("--blend", default="")
ap.add_argument("--quadros", type=int, default=1)
ap.add_argument("--vistas", default="", help="cx,cy,cz|ax,ay,az|lente;...")
ap.add_argument("--fastgi", action="store_true")
ap.add_argument("--bounces", type=int, default=6)
ap.add_argument("--detalhe-max", type=float, default=0.0)
ap.add_argument("--limiar", type=float, default=0.02)
ap.add_argument("--interior", action="store_true")
ap.add_argument("--ao", type=int, default=1)
args = ap.parse_args()

t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

import exterior  # noqa: E402
import vegetacao  # noqa: E402

if args.sem_vizinhanca:
    exterior.vizinhanca = lambda M, col: None
M, portoes = exterior.construir(sc)
if args.interior:
    import interior  # noqa: E402
    INT = interior.construir(sc, M)
    INT["porta"].rotation_euler = (0, 0, math.radians(80))
    INT["porta_rd"].rotation_euler = (0, 0, math.radians(-75))
if not args.sem_vegetacao:
    VEG = vegetacao.construir(bpy.data.collections["EXTERIOR"])
    if not args.sem_vizinhanca:
        import cidade  # noqa: E402
        cidade.mat_chao_urbano(M)
        cidade.construir(M, VEG, bpy.data.collections["EXTERIOR"])
exterior.ceu(sc, elevacao=args.elev, azimute=args.az, forca_ceu=args.ceu, forca_sol=args.sol)
if args.detalhe_max > 0:
    for mt in list(bpy.data.materials) + list(bpy.data.worlds):
        if mt.node_tree:
            for nd in mt.node_tree.nodes:
                if nd.bl_idname == "ShaderNodeTexNoise" and nd.inputs["Detail"].default_value > args.detalhe_max:
                    nd.inputs["Detail"].default_value = args.detalhe_max
t1 = time.time()
print(f"[teste] cena montada em {t1 - t0:.1f} s; objetos: {len(bpy.data.objects)}")

cam_d = bpy.data.cameras.new("Câmera teste")
cam_d.lens = args.lente
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.05
cam_d.clip_end = 20000.0
cam = bpy.data.objects.new("Câmera teste", cam_d)
sc.collection.objects.link(cam)
cam.location = args.cam
d = Vector(args.alvo) - Vector(args.cam)
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

r = sc.render
r.engine = "CYCLES"
r.resolution_x = args.res
r.resolution_y = round(args.res * 9 / 16)
r.resolution_percentage = 100
r.film_transparent = False
cy = sc.cycles
cy.device = "CPU"
cy.samples = args.spp
cy.use_adaptive_sampling = True
cy.adaptive_threshold = args.limiar
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.denoising_prefilter = "ACCURATE"
cy.max_bounces = args.bounces
cy.diffuse_bounces = min(3, args.bounces)
cy.glossy_bounces = min(3, args.bounces)
cy.use_fast_gi = False
if args.fastgi:
    cy.use_fast_gi = True
    cy.fast_gi_method = "REPLACE"
    cy.ao_bounces_render = args.ao
r.use_persistent_data = True
cy.transmission_bounces = 6
cy.transparent_max_bounces = 8
cy.sample_clamp_indirect = 8.0
cy.use_light_tree = True
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = args.look
except TypeError:
    print("[teste] look indisponível:", args.look)
sc.view_settings.exposure = args.expo
r.image_settings.file_format = "OPEN_EXR" if args.saida.endswith(".exr") else "PNG"
r.filepath = args.saida
if args.blend:
    bpy.ops.wm.save_as_mainfile(filepath=args.blend)
if args.vistas:
    for k, v in enumerate(args.vistas.split(";")):
        c, a, l = v.split("|")
        cam.location = vetor(c)
        cam.rotation_euler = (Vector(vetor(a)) - Vector(vetor(c))).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = float(l)
        base_, ext_ = os.path.splitext(args.saida)
        r.filepath = f"{base_}_{k}{ext_}"
        tq = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[teste] vista {k}: {time.time() - tq:.1f} s")
    sys.exit(0)
for q in range(args.quadros):
    if q:
        cam.location.x += 0.05
        r.filepath = args.saida.replace(".", f"_{q}.", 1) if "." in os.path.basename(args.saida) else args.saida
    tq = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[teste] quadro {q}: {time.time() - tq:.1f} s")
t2 = time.time()
print(f"[teste] render {r.resolution_x}x{r.resolution_y} {args.spp} spp em {t2 - t1:.1f} s -> {args.saida}")
