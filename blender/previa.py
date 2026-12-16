"""Gera prévias (frente e 3/4) de uma coleção e salva PNG na pasta blender/previas.

Uso dentro do Blender: definir COLECAO e rodar este arquivo com exec().
"""
import bpy, math, os
from mathutils import Vector

PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender\previas"
os.makedirs(PASTA, exist_ok=True)
COLECAO = globals().get("COLECAO", "Amouage_Jubilation40")
FUNDO = tuple(globals().get("FUNDO", (0.93, 0.88, 0.82)))  # cor do estúdio (bege padrão; cada marca pode usar a da sua foto)

sc = bpy.context.scene
try:
    sc.render.engine = "CYCLES"  # mais fiel para comparar com a foto
    sc.cycles.samples = int(globals().get('AMOSTRAS', 32))
    sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for tipo in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = tipo
                prefs.get_devices()
                if any(d.type == tipo for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    break
            except TypeError:
                continue
    except Exception as e:
        print("GPU indisponível:", e)
except TypeError:
    sc.render.engine = "BLENDER_EEVEE"
if globals().get("REBOTES"):          # vidro grosso com quinas: raios presos em reflexões internas saem pretos com poucos rebotes
    sc.cycles.max_bounces = sc.cycles.transmission_bounces = int(globals()["REBOTES"])
    sc.cycles.glossy_bounces = max(4, int(globals()["REBOTES"]) // 2)
print("motor:", sc.render.engine, getattr(sc.cycles, "device", "-"))
sc.render.resolution_x, sc.render.resolution_y = 900, 1100
sc.render.resolution_percentage = int(globals().get("ESCALA", 65))
sc.render.film_transparent = False
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = float(globals().get("EXPOSICAO", -0.8))
sc.eevee.use_raytracing = True  # necessário para o vidro refratar de verdade

# mundo: a câmera vê fundo bege claro, mas ele ilumina pouco a cena
w = sc.world or bpy.data.worlds.new("Mundo")
sc.world = w
w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
saida = nt.nodes.new("ShaderNodeOutputWorld")
mix = nt.nodes.new("ShaderNodeMixShader")
path = nt.nodes.new("ShaderNodeLightPath")
luz_amb = nt.nodes.new("ShaderNodeBackground")
luz_amb.inputs["Color"].default_value = (*FUNDO, 1)
luz_amb.inputs["Strength"].default_value = float(globals().get("L_AMB", 0.35))
fundo_cam = nt.nodes.new("ShaderNodeBackground")
fundo_cam.inputs["Color"].default_value = (*FUNDO, 1)
fundo_cam.inputs["Strength"].default_value = 2 ** -sc.view_settings.exposure  # fundo continua bege
nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
nt.links.new(luz_amb.outputs[0], mix.inputs[1])
# estúdio com laterais mais escuras (opcional): o brilho refletido cai para os lados (como num estúdio de foto)
LADOS = float(globals().get("LADOS_ESCUROS", 0.0))
if LADOS > 0:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = -LADOS
    som = nt.nodes.new("ShaderNodeMath"); som.operation = "ADD"; som.inputs[1].default_value = 1.0
    forca = nt.nodes.new("ShaderNodeMath"); forca.operation = "MULTIPLY"
    forca.inputs[1].default_value = float(globals().get("L_AMB", 0.35))
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], ab.inputs[0])
    nt.links.new(ab.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], som.inputs[0])
    nt.links.new(som.outputs[0], forca.inputs[0])
    nt.links.new(forca.outputs[0], luz_amb.inputs["Strength"])
nt.links.new(fundo_cam.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], saida.inputs["Surface"])

# luzes de estúdio (criadas uma vez)
def luz(nome, loc, energia, tamanho):
    ob = bpy.data.objects.get(nome)
    if not ob:
        ld = bpy.data.lights.new(nome, "AREA")
        ob = bpy.data.objects.new(nome, ld)
        sc.collection.objects.link(ob)
    ob.data.energy, ob.data.size = energia, tamanho
    ob.location = loc
    d = Vector((0, 0, 0.07)) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob

# luz como na foto oficial: grande e suave, de cima à esquerda, sem reflexo direto na frente
luz("Prev_Chave", (-0.45, -0.18, 0.10), float(globals().get("L_CHAVE", 30)), float(globals().get("L_TAM", 1.2)))
luz("Prev_Preench", (0.45, -0.22, 0.08), float(globals().get("L_PREENCH", 6)), float(globals().get("L_TAM", 1.2)))
luz("Prev_Contra", (0.0, 0.35, 0.3), float(globals().get("L_CONTRA", 15)), 0.6)
for nome_ in ("Prev_Chave", "Prev_Preench", "Prev_Contra"):   # opcional: luzes não aparecem como reflexo no metal
    bpy.data.objects[nome_].visible_glossy = bool(globals().get("LUZ_REFLEXO", True))
    bpy.data.objects[nome_].visible_transmission = bool(globals().get("LUZ_TRANSMISSAO", True))  # opcional: luzes não aparecem através do vidro
old = bpy.data.objects.get("Light")
if old:
    old.hide_render = True

# piso branco que a câmera não vê: só aparece em reflexos e refrações (vidro do fundo fica branco)
piso = bpy.data.objects.get("Prev_PisoBranco")
if not piso:
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, -0.0005))
    piso = bpy.context.active_object
    piso.name = "Prev_PisoBranco"
    for c in list(piso.users_collection):
        c.objects.unlink(piso)
    sc.collection.objects.link(piso)
    m = bpy.data.materials.new("Prev_PisoBranco")
    m.use_nodes = True
    nt2 = m.node_tree
    for n in list(nt2.nodes):
        nt2.nodes.remove(n)
    em = nt2.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1, 1, 1, 1)
    out = nt2.nodes.new("ShaderNodeOutputMaterial")
    nt2.links.new(em.outputs[0], out.inputs["Surface"])
    piso.data.materials.append(m)
    piso.visible_camera = False
    piso.visible_shadow = False
piso.visible_camera = False
piso.visible_shadow = False
piso.visible_diffuse = False         # não ilumina superfícies foscas (líquido, rótulo)
piso.visible_glossy = bool(globals().get("PISO_REFLEXO", False))  # padrão: fora dos reflexos (evita faixa clara no vidro da frente)
piso.visible_volume_scatter = False
piso.hide_render = not bool(globals().get("PISO_BRANCO", False))
piso.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"].default_value = float(globals().get("L_PISO", 1.5))

# nitidez: filtro de pixel menor deixa texto fino mais definido (padrão do Cycles = 1,5)
try:
    sc.cycles.filter_width = float(globals().get("FILTRO", 1.5))
except AttributeError:
    pass

# objetos de estúdio próprios de um frasco (PrevX_*) só entram na prévia desse frasco
for ob_ in sc.objects:
    if ob_.name.startswith("PrevX_"):
        ob_.hide_render = ob_.get("colecao") != COLECAO

# esconde outras coleções no render
for c in sc.collection.children:
    c.hide_render = c.name != COLECAO

cam = bpy.data.objects.get("Prev_Camera")
if not cam:
    cam = bpy.data.objects.new("Prev_Camera", bpy.data.cameras.new("Prev_Camera"))
    sc.collection.objects.link(cam)
cam.data.lens = float(globals().get("LENTE", 85))  # lente longa = menos perspectiva, como foto de produto
sc.camera = cam

alvo = Vector((0, 0, float(globals().get("ALVO_Z", 0.0675))))  # meia altura do frasco
VISTAS = globals().get("VISTAS", ["frente", "tres_quartos"])
ELEV = math.tan(math.radians(float(globals().get("ELEV", 0))))  # câmera um pouco acima, como na foto oficial
for nome, direcao in [v for v in [("frente", (0, -1, ELEV)), ("tres_quartos", tuple(globals().get("DIR_34", (0.7, -1, 0.35))))] if v[0] in VISTAS]:
    d = Vector(direcao).normalized()
    cam.location = alvo + d * float(globals().get("DIST", 0.45))
    cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(PASTA, f"{COLECAO}_{nome}.png")
    bpy.ops.render.render(write_still=True)
print("prévias salvas em", PASTA)
