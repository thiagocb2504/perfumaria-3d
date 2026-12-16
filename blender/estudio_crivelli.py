"""Estúdio da foto oficial do Oud Maracujá (só para a prévia de comparação; não vai para o GLB).

Medido no reflexo da tampa de aço (perfil horizontal de brilho, igual em toda a altura):
  num cilindro, a posição x = R*sen(t) reflete a direção 2t -> as faixas da tampa viram direções do estúdio:
  softbox forte de -10° a -40° (à esquerda da câmera), softbox mais fraca de +24° a +60° (pico em +35°),
  laterais escuras e fundo branco atrás (bordas claras da tampa).
Um cilindro em volta do frasco, visível só em reflexos (a câmera, o fosco e a refração não o veem).
"""
import bpy

sc = bpy.context.scene
NOME_E = "PrevX_Ciclorama_Crivelli"
ob = bpy.data.objects.get(NOME_E)
if ob:
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=1.2, location=(0, 0, 0.05), vertices=256, end_fill_type="NGON")
ob = bpy.context.active_object
ob.name = NOME_E
for c in list(ob.users_collection):
    c.objects.unlink(ob)
sc.collection.objects.link(ob)
ob["colecao"] = "Crivelli_OudMaracuja"
for att in ("visible_camera", "visible_diffuse", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
    setattr(ob, att, False)
ob.visible_glossy = True

G = globals()
FORTE, FRACA, ESCURO, ENTRE, ATRAS = (float(G.get(k, v)) for k, v in
    (("E_FORTE", 3.0), ("E_FRACA", 1.6), ("E_ESCURO", 0.17), ("E_ENTRE", 0.28), ("E_ATRAS", 2.0)))
m = bpy.data.materials.get(NOME_E) or bpy.data.materials.new(NOME_E)
m.use_nodes = True
nt = m.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
tc = nt.nodes.new("ShaderNodeTexCoord")
grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "RADIAL"
ramp = nt.nodes.new("ShaderNodeValToRGB")
em = nt.nodes.new("ShaderNodeEmission")
out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
em.inputs["Strength"].default_value = 1.0
nt.links.new(em.outputs[0], out.inputs["Surface"])
# posição na rampa = 0,25 + azimute/360 (azimute medido da câmera (-Y) para +X); atrás = 0,667..0,833
PARADAS = [(0.0, ESCURO), (0.125, ESCURO), (0.140, FORTE), (0.205, FORTE), (0.225, ENTRE), (0.29, ENTRE),
           (0.317, FRACA * 0.6), (0.347, FRACA), (0.38, FRACA * 0.75), (0.42, FRACA * 0.3), (0.46, ESCURO),
           (0.62, ESCURO), (0.68, ATRAS), (0.82, ATRAS), (0.88, ESCURO), (1.0, ESCURO)]
el = ramp.color_ramp.elements
while len(el) > 1:
    el.remove(el[-1])
el[0].position, el[0].color = PARADAS[0][0], (PARADAS[0][1],) * 3 + (1,)
for pos, v in PARADAS[1:]:
    e = el.new(pos)
    e.color = (v, v, v, 1)
ob.data.materials.clear()
ob.data.materials.append(m)
ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
# teto: softbox por cima (o topo de vidro e a tampa vistos de cima refletem luz clara, como num estúdio)
mt = bpy.data.materials.get(NOME_E + "_Teto") or bpy.data.materials.new(NOME_E + "_Teto")
mt.use_nodes = True
pt = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
pt.inputs["Base Color"].default_value = (0, 0, 0, 1)
pt.inputs["Emission Color"].default_value = (1, 1, 1, 1)
pt.inputs["Emission Strength"].default_value = float(G.get("E_TETO", 1.5))
ob.data.materials.append(mt)
for pol in ob.data.polygons:
    if pol.normal.z < -0.9 or pol.normal.z > 0.9:
        if pol.center.z > 0:
            pol.material_index = 1
            pol.use_smooth = False
print("estúdio Crivelli pronto")

# piso escuro que só a refração e o reflexo veem (na foto, a base grossa de vidro fica quase preta)
NOME_P = "PrevX_PisoEscuro_Crivelli"
op = bpy.data.objects.get(NOME_P)
if op:
    bpy.data.objects.remove(op, do_unlink=True)
bpy.ops.mesh.primitive_circle_add(radius=0.34, vertices=128, fill_type="NGON", location=(0, 0, -0.0004))
op = bpy.context.active_object
op.name = NOME_P
for c in list(op.users_collection):
    c.objects.unlink(op)
sc.collection.objects.link(op)
op["colecao"] = "Crivelli_OudMaracuja"
for att in ("visible_camera", "visible_diffuse", "visible_volume_scatter", "visible_shadow"):
    setattr(op, att, False)
op.visible_transmission = True
op.visible_glossy = True
mp = bpy.data.materials.get(NOME_P) or bpy.data.materials.new(NOME_P)
mp.use_nodes = True
em_p = next(n for n in mp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
em_p.inputs["Base Color"].default_value = (0, 0, 0, 1)
em_p.inputs["Emission Color"].default_value = (1, 1, 1, 1)
em_p.inputs["Emission Strength"].default_value = float(G.get("E_PISO", 0.05))
op.data.materials.clear()
op.data.materials.append(mp)
