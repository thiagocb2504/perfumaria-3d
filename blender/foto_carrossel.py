"""Fotos do carrossel: o campeão de cada casa de frente, com fundo transparente.

Usa o estúdio de previa.py (luzes e mundo) sem renderizar as prévias, e troca a câmera por uma
ortográfica de frente, sem perspectiva, como foto de catálogo. O vidro também fica transparente.

Uso dentro do Blender: definir COLECOES (lista de nomes) e rodar este arquivo com exec().
Saída: public/carrossel/<slug>.png (depois convertido para .webp)
"""
import os

import bpy
from mathutils import Vector

RAIZ = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d"
PASTA = os.path.join(RAIZ, "public", "carrossel")
os.makedirs(PASTA, exist_ok=True)

SLUGS = {
    "Amouage_Jubilation40": "amouage",
    "BDK_GrisCharnel": "bdk",
    "Byredo_RoseNoMansLand": "byredo",
    "Creed_AventusCologne": "creed",
    "Initio_OudForGreatness": "initio",
    "Crivelli_OudMaracuja": "crivelli",
    "MFK_BaccaratRouge540": "mfk",
    "Nishane_Hacivat": "nishane",
    "PdM_Delina": "pdm",
    "Sospiro_Vibrato": "sospiro",
    "Xerjoff_ErbaPura": "xerjoff",
}
COLECOES = globals().get("COLECOES", list(SLUGS))
LARG, ALT = 600, 800

for colecao in COLECOES:
    # estúdio da prévia, sem renderizar nada
    g = {"COLECAO": colecao, "VISTAS": [], "AMOSTRAS": globals().get("AMOSTRAS", 64)}
    exec(open(os.path.join(RAIZ, "blender", "previa.py"), encoding="utf-8").read(), g)

    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.cycles.film_transparent_glass = True  # o fundo da página aparece através do vidro
    sc.render.resolution_x, sc.render.resolution_y = LARG, ALT
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"

    # caixa do frasco (com a tampa) para enquadrar
    mn, mx = Vector((9, 9, 9)), Vector((-9, -9, -9))
    for o in bpy.data.collections[colecao].all_objects:
        if o.type != "MESH" or o.hide_render:
            continue
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
    centro = (mn + mx) / 2
    altura, largura = mx.z - mn.z, mx.x - mn.x

    cam = sc.camera
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(altura, largura * ALT / LARG) * 1.06
    cam.location = (centro.x, mn.y - 0.4, centro.z)
    cam.rotation_euler = Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = 2

    sc.render.filepath = os.path.join(PASTA, f"{SLUGS[colecao]}.png")
    bpy.ops.render.render(write_still=True)
    cam.data.type = "PERSP"  # devolve a câmera das prévias como estava
    print("salvo", sc.render.filepath)
