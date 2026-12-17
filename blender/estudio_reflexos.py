"""Estúdio de reflexos genérico (para frascos sem estúdio próprio): um cilindro em volta do frasco que só
aparece em reflexos — teto claro, degradê até o chão e duas softboxes verticais (como num estúdio de foto).
Dá ao cromo, ao ouro polido e ao vidro os reflexos em faixas das fotos oficiais, em vez de um cinza chapado.

Uso dentro do Blender: NOME (objeto), COLECAO_TAG (custom prop "colecao"), E_* (forças), depois exec().
"""
import bpy

G = globals()
NOME = G.get("NOME", "PrevX_Reflexos")
sc = bpy.context.scene
ob = bpy.data.objects.get(NOME)
if ob:
    bpy.data.objects.remove(ob, do_unlink=True)
me = bpy.data.meshes.new(NOME)
import bmesh, math
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=256, radius1=0.4, radius2=0.4, depth=1.2)
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new(NOME, me)
sc.collection.objects.link(ob)
ob.location = (0, 0, 0.1)
ob["colecao"] = G.get("COLECAO_TAG", "")
for att in ("visible_camera", "visible_diffuse", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
    setattr(ob, att, False)
ob.visible_glossy = True
for p in me.polygons:
    p.use_smooth = abs(p.normal.z) < 0.5

FORTE, FRACA, BASE, TETO, CHAO = (float(G.get(k, v)) for k, v in
    (("E_FORTE", 3.5), ("E_FRACA", 2.0), ("E_BASE", 0.55), ("E_TETO", 1.6), ("E_CHAO", 0.12)))
m = bpy.data.materials.get(NOME) or bpy.data.materials.new(NOME)
m.use_nodes = True
nt = m.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
N, L = nt.nodes.new, nt.links.new
tc = N("ShaderNodeTexCoord")
sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
# azimute (0 = câmera, -Y): gradiente radial em volta do eixo Z
grad = N("ShaderNodeTexGradient"); grad.gradient_type = "RADIAL"; L(tc.outputs["Object"], grad.inputs["Vector"])
faixas = N("ShaderNodeValToRGB")
el = faixas.color_ramp.elements
# posição = 0,25 + azimute/360 (azimute medido da câmera para +X); softbox forte à esquerda (-25° a -45°),
# fraca à direita (+30° a +45°), resto em BASE
P = [(0.0, BASE), (0.12, BASE), (0.125, FORTE), (0.18, FORTE), (0.185, BASE), (0.33, BASE), (0.335, FRACA), (0.375, FRACA), (0.38, BASE), (1.0, BASE)]
el[0].position, el[0].color = P[0][0], (P[0][1],) * 3 + (1,)
el[1].position, el[1].color = P[-1][0], (P[-1][1],) * 3 + (1,)
for pos, v in P[1:-1]:
    e = el.new(pos); e.color = (v, v, v, 1)
L(grad.outputs["Fac"], faixas.inputs["Fac"])
# altura: chão escuro embaixo, faixas no meio, teto claro em cima (coordenada do objeto: -0,6 a 0,6)
alt = N("ShaderNodeMapRange"); alt.inputs["From Min"].default_value = -0.15; alt.inputs["From Max"].default_value = 0.35
L(sep.outputs["Z"], alt.inputs["Value"])
vert = N("ShaderNodeValToRGB"); ev = vert.color_ramp.elements
ev[0].position, ev[0].color = 0.0, (CHAO,) * 3 + (1,)
ev[1].position, ev[1].color = 1.0, (TETO,) * 3 + (1,)
e = ev.new(0.3); e.color = (1, 1, 1, 1)
e = ev.new(0.75); e.color = (1, 1, 1, 1)
L(alt.outputs["Result"], vert.inputs["Fac"])
mul = N("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
L(faixas.outputs["Color"], mul.inputs[6]); L(vert.outputs["Color"], mul.inputs[7])
em = N("ShaderNodeEmission"); L(mul.outputs[2], em.inputs["Color"])
out = N("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs["Surface"])
# tampas do cilindro: teto claro / chão escuro
mt = bpy.data.materials.get(NOME + "_Tampas") or bpy.data.materials.new(NOME + "_Tampas")
mt.use_nodes = True
pt = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
pt.inputs["Base Color"].default_value = (0, 0, 0, 1)
pt.inputs["Emission Color"].default_value = (1, 1, 1, 1)
pt.inputs["Emission Strength"].default_value = TETO
me.materials.append(m)
me.materials.append(mt)
for p in me.polygons:
    if p.normal.z > 0.9:
        p.material_index = 1
print("estúdio de reflexos", NOME)
