"""Cria no Blender a câmera que reproduz a foto oficial in_1.png (ajuste de medir_camera_initio.py)
e renderiza a silhueta do modelo para sobrepor à foto (blender/previas/initio_sobreposicao.png).

Rodar depois de initio_oudforgreatness.py (usa W, D, HS do modelo).
"""
import bpy, math, os
from mathutils import Vector

G = globals()
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
YAW, PITCH = math.radians(G.get("CAM_YAW", 38.32)), math.radians(G.get("CAM_PITCH", 42.98))
DIST_W, FOCO_PX, CX, CY, LADO = G.get("CAM_DIST", 11.70), G.get("CAM_FOCO", 9472), G.get("CAM_CX", 1080), G.get("CAM_CY", 1237), 2160
W_, D_, HS_ = G["W"], G["D"], G["HS"]

alvo = Vector((0, 0, HS_ / 2))
dirc = Vector((-math.sin(YAW) * math.cos(PITCH), -math.cos(YAW) * math.cos(PITCH), math.sin(PITCH)))
cam = bpy.data.objects.get("Cam_FotoInitio")
if not cam:
    cam = bpy.data.objects.new("Cam_FotoInitio", bpy.data.cameras.new("Cam_FotoInitio"))
    bpy.context.scene.collection.objects.link(cam)
cam.location = alvo + dirc * DIST_W * W_ / G.get("IN_CAM_ESC", 1.0)   # câmera mais perto = frasco maior na imagem
cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.sensor_fit = "HORIZONTAL"
cam.data.sensor_width = 36
cam.data.lens = FOCO_PX * 36 / LADO
cam.data.shift_x = (LADO / 2 - CX) / LADO   # centro óptico à esquerda -> imagem desloca para a esquerda
cam.data.shift_y = (CY - LADO / 2) / LADO   # centro óptico abaixo do meio -> objeto aparece mais baixo
cam.data.clip_end = 100
print("câmera da foto pronta: lente", round(cam.data.lens, 1), "mm")

if G.get("RENDER_SILHUETA", True):
    sc = bpy.context.scene
    ant = (sc.camera, sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
           sc.render.resolution_percentage, sc.render.film_transparent, sc.render.filepath)
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "FLAT"
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (1, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = LADO
    sc.render.resolution_percentage = 50
    sc.render.film_transparent = True
    for c in sc.collection.children:
        c.hide_render = c.name != "Initio_OudForGreatness"
    piso = bpy.data.objects.get("Prev_PisoBranco")
    if piso:
        piso.hide_render = True
    sc.render.filepath = os.path.join(PASTA, "previas", "initio_silhueta.png")
    bpy.ops.render.render(write_still=True)
    (sc.camera, sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
     sc.render.resolution_percentage, sc.render.film_transparent, sc.render.filepath) = ant
    print("silhueta salva")
