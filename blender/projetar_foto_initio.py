"""Projeta a foto oficial (in_1.png) sobre o modelo da Initio pela câmera casada (Cam_FotoInitio).

Rodar depois de initio_oudforgreatness.py e camera_foto_initio.py.
- Faces que a câmera da foto enxerga sem obstrução: UV = posição na foto.
- Faces escondidas (fundo, lateral direita, ombros atrás da tampa): usam a face oposta, girada 180° em volta
  do eixo do objeto (o desenho do frasco se repete: a outra foto oficial mostra a lateral direita igual à esquerda).
- Topo (platô sob a tampa) e fundo: preto liso (a foto não mostra essas áreas sem a tampa na frente).
Material: cor = foto; metal/aspereza = in_mr.png (dourado vira metal polido).
"""
import bpy, os, math
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
sc = bpy.context.scene
cam = bpy.data.objects["Cam_FotoInitio"]
col = bpy.data.collections["Initio_OudForGreatness"]


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


# material da projeção
m = bpy.data.materials.get("IN_FotoProjetada") or bpy.data.materials.new("IN_FotoProjetada")
m.use_nodes = True
nt = m.node_tree
for n in [n for n in nt.nodes if n.type in ("TEX_IMAGE", "SEPARATE_COLOR", "UVMAP")]:
    nt.nodes.remove(n)
p = bsdf(m)
img = bpy.data.images.load(os.path.join(PASTA, "texturas", "in_foto.png"), check_existing=True)
img.reload()
img_mr = bpy.data.images.load(os.path.join(PASTA, "texturas", "in_mr.png"), check_existing=True)
img_mr.reload()
img_mr.colorspace_settings.name = "Non-Color"
t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.extension = "EXTEND"
t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = img_mr; t2.extension = "EXTEND"
sep = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
nt.links.new(t2.outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Green"], p.inputs["Roughness"])
nt.links.new(sep.outputs["Blue"], p.inputs["Metallic"])
p.inputs["Specular IOR Level"].default_value = float(globals().get("IN_SPEC", 0.08))  # preto fosco: pouco reflexo
M_PRETO = bpy.data.materials["IN_PretoFosco"]

# resolução igual à da foto (world_to_camera_view usa o formato da imagem)
ant = (sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage)
sc.render.resolution_x = sc.render.resolution_y = 2160
sc.render.resolution_percentage = 100
# os outros frascos ficam no mesmo lugar do arquivo: tira-os da cena durante a projeção (senão "tapam" a câmera)
vl = bpy.context.view_layer
excluidas = []
for lc in vl.layer_collection.children:
    if lc.name != "Initio_OudForGreatness" and not lc.exclude:
        lc.exclude = True
        excluidas.append(lc)
dg = bpy.context.evaluated_depsgraph_get()


def visivel(ob, ponto, normal):
    para_cam = (cam.location - ponto)
    if normal.dot(para_cam.normalized()) < 0.03:
        return False
    hit, loc, nor, idx, obj, _ = sc.ray_cast(dg, ponto + normal * 1e-5, para_cam.normalized(), distance=para_cam.length)
    return not hit


ROT180 = Matrix.Rotation(3.141592653589793, 4, "Z")
for nome in ("IN_Corpo", "IN_Tampa"):
    ob = bpy.data.objects[nome]
    me = ob.data
    if "IN_FotoProjetada" not in [mm.name for mm in me.materials]:
        me.materials.append(m)
    i_foto = [mm.name for mm in me.materials].index("IN_FotoProjetada")
    if "IN_PretoFosco" not in [mm.name for mm in me.materials]:
        me.materials.append(M_PRETO)
    i_preto = [mm.name for mm in me.materials].index("IN_PretoFosco")
    i_ouro = [mm.name for mm in me.materials].index("IN_Ouro") if "IN_Ouro" in [mm.name for mm in me.materials] else i_preto
    uv = me.uv_layers.get("Foto") or me.uv_layers.new(name="Foto")
    me.uv_layers.active = uv
    mw = ob.matrix_world
    eixo = mw.translation.copy(); eixo.z = 0
    giro = Matrix.Translation(eixo) @ ROT180 @ Matrix.Translation(-eixo)
    n_vis = n_esc = 0
    for poly in me.polygons:
        nw = (mw.to_3x3() @ poly.normal).normalized()
        centro = mw @ poly.center
        if abs(nw.z) > 0.99 and nome == "IN_Corpo":
            poly.material_index = i_preto          # platô do topo e fundo: preto liso
            continue
        if nome == "IN_Tampa" and nw.z < 0.99:
            poly.material_index = i_preto          # tampa: laterais e chanfros são preto liso; só a placa do topo usa a foto
            continue
        poly.material_index = i_foto
        vis = visivel(ob, centro, nw)
        n_vis += vis
        n_esc += not vis
        uvs = []
        for li in poly.loop_indices:
            co = mw @ me.vertices[me.loops[li].vertex_index].co
            if not vis:
                co = giro @ co
            c = world_to_camera_view(sc, cam, co)
            uv.data[li].uv = (c.x, c.y)
            uvs.append((c.x * 2160, (1 - c.y) * 2160))
        if nome == "IN_Colarinho":
            # só vale a foto onde o anel gravado aparece de fato (entre a tampa e o corpo, na foto)
            if not all(860 <= x <= 1320 and 790 <= y <= 905 for x, y in uvs):
                poly.material_index = i_ouro
    print(nome, "faces visíveis", n_vis, "| espelhadas", n_esc)

# placa do topo da tampa: onde ela cai na foto (para pintar como ouro polido em preparar_initio.py)
tampa = bpy.data.objects["IN_Tampa"]
for poly in tampa.data.polygons:
    if (tampa.matrix_world.to_3x3() @ poly.normal).z > 0.99:
        pts = [tuple(round(v * 2160, 1) for v in (tampa.data.uv_layers["Foto"].data[li].uv[0],
                                                   1 - tampa.data.uv_layers["Foto"].data[li].uv[1]))
               for li in poly.loop_indices]
        print("PLACA_FOTO", pts)

# colarinho: gravação desenhada (preparar_initio_colarinho.py) enrolada em volta, com relevo
colar = bpy.data.objects["IN_Colarinho"]
mc = bpy.data.materials.get("IN_ColarGravado") or bpy.data.materials.new("IN_ColarGravado")
mc.use_nodes = True
ntc = mc.node_tree
for n in [n for n in ntc.nodes if n.type in ("TEX_IMAGE", "NORMAL_MAP")]:
    ntc.nodes.remove(n)
pc = bsdf(mc)
ic = bpy.data.images.load(os.path.join(PASTA, "texturas", "in_colar_cor.png"), check_existing=True); ic.reload()
inn = bpy.data.images.load(os.path.join(PASTA, "texturas", "in_colar_normal.png"), check_existing=True); inn.reload()
inn.colorspace_settings.name = "Non-Color"
tc = ntc.nodes.new("ShaderNodeTexImage"); tc.image = ic
tn = ntc.nodes.new("ShaderNodeTexImage"); tn.image = inn
nm = ntc.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
ntc.links.new(tc.outputs["Color"], pc.inputs["Base Color"])
ntc.links.new(tn.outputs["Color"], nm.inputs["Color"])
ntc.links.new(nm.outputs["Normal"], pc.inputs["Normal"])
pc.inputs["Metallic"].default_value = 1.0
pc.inputs["Roughness"].default_value = 0.22
me = colar.data
me.materials.clear()
me.materials.append(mc)
uvc = me.uv_layers.get("Volta") or me.uv_layers.new(name="Volta")
me.uv_layers.active = uvc
zs = [v.co.z for v in me.vertices]
z_min, z_max = min(zs) + 0.002, max(zs) - 0.002          # parte visível (entre o corpo e a tampa)
for poly in me.polygons:
    angs = [math.atan2(me.vertices[me.loops[li].vertex_index].co.y, me.vertices[me.loops[li].vertex_index].co.x)
            for li in poly.loop_indices]
    us = [((a + math.pi / 2) / (2 * math.pi) + 0.5) % 1.0 for a in angs]   # u = 0,5 na frente (-Y); emenda atrás
    if max(us) - min(us) > 0.5:                                         # face que cruza a emenda
        us = [u + 1.0 if u < 0.5 else u for u in us]
    for li, u in zip(poly.loop_indices, us):
        z = me.vertices[me.loops[li].vertex_index].co.z
        uvc.data[li].uv = (u, (z - z_min) / (z_max - z_min))

sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = ant
for lc in excluidas:
    lc.exclude = False
