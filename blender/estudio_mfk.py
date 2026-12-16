"""Estúdio da foto oficial do MFK Baccarat Rouge 540 (só para a prévia de comparação; não vai para o GLB).
Adaptado de estudio_crivelli.py. Lido no ouro da gola/tampa da foto: lado esquerdo e fundo-esquerdo escuros
(borda esquerda da gola 153), frente e direita claras (gola centro 252, direita 246), tampa mais escura em cima à esquerda.
--- texto original do estúdio Crivelli: ---

Medido no reflexo da tampa de aço (perfil horizontal de brilho, igual em toda a altura):
  num cilindro, a posição x = R*sen(t) reflete a direção 2t -> as faixas da tampa viram direções do estúdio:
  softbox forte de -10° a -40° (à esquerda da câmera), softbox mais fraca de +24° a +60° (pico em +35°),
  laterais escuras e fundo branco atrás (bordas claras da tampa).
Um cilindro em volta do frasco, visível só em reflexos (a câmera, o fosco e a refração não o veem).
"""
import bpy

sc = bpy.context.scene
NOME_E = "PrevX_Ciclorama_MFK"
ob = bpy.data.objects.get(NOME_E)
if ob:
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=1.2, location=(0, 0, 0.05), vertices=256, end_fill_type="NGON")
ob = bpy.context.active_object
ob.name = NOME_E
for c in list(ob.users_collection):
    c.objects.unlink(ob)
sc.collection.objects.link(ob)
ob["colecao"] = "MFK_BaccaratRouge540"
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
FRENTE, DIREITA, LADO_E, FUNDO_E = (float(G.get(k, v)) for k, v in
    (("E_FRENTE", 2.0), ("E_DIREITA", 1.5), ("E_LADO_E", 0.5), ("E_FUNDO_E", 0.12)))
# posição = 0,25 + azimute/360 (azimute da câmera (-Y) para +X): esquerda-fundo escuro, esquerda média, frente e direita claras
# listra escura estreita a ~50-60° à direita: é a faixa preta da gola polida na foto 3/4
PARADAS = [(0.0, LADO_E), (0.03, LADO_E), (0.05, 1.0), (0.12, 1.0), (0.15, FRENTE), (0.385, FRENTE), (0.392, 0.08), (0.41, 0.08), (0.418, DIREITA), (0.72, DIREITA),
           (0.78, FUNDO_E), (0.95, FUNDO_E), (0.965, LADO_E), (1.0, LADO_E)]   # LADO_E: faixa clara estreita a -90° (quinas chanfradas do vidro)
el = ramp.color_ramp.elements
while len(el) > 1:
    el.remove(el[-1])
el[0].position, el[0].color = PARADAS[0][0], (PARADAS[0][1],) * 3 + (1,)
for pos, v in PARADAS[1:]:
    e = el.new(pos)
    e.color = (v, v, v, 1)
# acima da altura do corpo (gola e tampa) a faixa clara da esquerda some: na foto a gola é escura à esquerda,
# enquanto as quinas do vidro (mais baixas) refletem claro
Z_CORTE = float(G.get("E_Z_CORTE", 0.0615)) - 0.05          # coordenada do objeto (o cilindro está em z = 0,05)
ramp2 = nt.nodes.new("ShaderNodeValToRGB")
el2 = ramp2.color_ramp.elements
while len(el2) > 1:
    el2.remove(el2[-1])
el2[0].position, el2[0].color = PARADAS[0][0], ((FUNDO_E if PARADAS[0][1] == LADO_E else PARADAS[0][1]),) * 3 + (1,)
for pos, v in PARADAS[1:]:
    v2 = FUNDO_E if v == LADO_E else v
    e = el2.new(pos); e.color = (v2, v2, v2, 1)
nt.links.new(grad.outputs["Fac"], ramp2.inputs["Fac"])
sxyz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sxyz.inputs["Vector"])
maior = nt.nodes.new("ShaderNodeMath"); maior.operation = "GREATER_THAN"; maior.inputs[1].default_value = Z_CORTE
nt.links.new(sxyz.outputs["Z"], maior.inputs[0])
mixc = nt.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"
nt.links.new(maior.outputs[0], mixc.inputs["Factor"])
nt.links.new(ramp.outputs["Color"], mixc.inputs[6]); nt.links.new(ramp2.outputs["Color"], mixc.inputs[7])
nt.links.new(mixc.outputs[2], em.inputs["Color"])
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
print("estúdio MFK pronto")

# piso escuro que só a refração e o reflexo veem (na foto, a base grossa de vidro fica quase preta)
NOME_P = "PrevX_PisoEscuro_MFK"
op = bpy.data.objects.get(NOME_P)
if op:
    bpy.data.objects.remove(op, do_unlink=True)
bpy.ops.mesh.primitive_circle_add(radius=0.34, vertices=128, fill_type="NGON", location=(0, 0, -0.0004))
op = bpy.context.active_object
op.name = NOME_P
for c in list(op.users_collection):
    c.objects.unlink(op)
sc.collection.objects.link(op)
op["colecao"] = "MFK_BaccaratRouge540"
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

# MFK: sem piso claro/escuro (o piso aparecia por reflexão interna como faixa branca sob o ombro; a foto é creme ali)
if bool(G.get("SEM_PISO", True)):
    bpy.data.objects.remove(op, do_unlink=True)
