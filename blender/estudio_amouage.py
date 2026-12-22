"""Estúdio de reflexos do Amouage: cilindro que só aparece em reflexos, com as faixas que a foto oficial mostra no
ouro da tampa: parede escura atrás da câmera (faixa escura no centro), painel claro à esquerda e um mais fraco à direita.
Uso dentro do Blender: exec() (E_* opcionais mudam as forças).
"""
import bpy, bmesh

G = globals()
NOME = "PrevX_Reflexos_Amouage"
ESC, ESQ, DIR, LADO, TETO, CHAO, FUNDO = (float(G.get(k, v)) for k, v in
    (("E_ESCURO", 0.15), ("E_ESQ", 2.3), ("E_DIR", 1.5), ("E_LADO", 0.40), ("E_TETO", 0.65), ("E_CHAO", 0.15), ("E_FUNDO", 1.5)))
sc = bpy.data.scenes["Scene"]
ob = bpy.data.objects.get(NOME)
if ob:
    bpy.data.objects.remove(ob, do_unlink=True)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=256, radius1=0.4, radius2=0.4, depth=1.2)
me = bpy.data.meshes.new(NOME)
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new(NOME, me)
sc.collection.objects.link(ob)
ob.location = (0, 0, 0.1)
ob["colecao"] = "Amouage_Jubilation40"
for att in ("visible_camera", "visible_diffuse", "visible_volume_scatter", "visible_shadow"):
    setattr(ob, att, False)
m = bpy.data.materials.get(NOME) or bpy.data.materials.new(NOME)
m.use_nodes = True
nt = m.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
N, L = nt.nodes.new, nt.links.new
tc = N("ShaderNodeTexCoord")
sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
grad = N("ShaderNodeTexGradient"); grad.gradient_type = "RADIAL"; L(tc.outputs["Object"], grad.inputs["Vector"])
r = N("ShaderNodeValToRGB"); el = r.color_ramp.elements


def pos(az):                                        # az em graus: 0 = câmera, negativo = esquerda
    return 0.25 + az / 360


P = [(-90, LADO), (-89, LADO), (-54, LADO), (-47, ESQ * 0.8), (-34, ESQ), (-23, ESQ * 0.85), (-19, ESC), (21, ESC), (25, DIR), (47, DIR * 0.9), (54, LADO), (90, LADO), (130, FUNDO), (200, FUNDO)]
el[0].position, el[0].color = pos(P[0][0]), (P[0][1],) * 3 + (1,)
el[1].position, el[1].color = pos(P[-1][0]), (P[-1][1],) * 3 + (1,)
for a, v in P[1:-1]:
    e = el.new(pos(a)); e.color = (v, v, v, 1)
# borda das faixas levemente ondulada, como na foto (os painéis do estúdio não são réguas)
on = N("ShaderNodeTexNoise"); on.noise_dimensions = "1D"; on.inputs["Scale"].default_value = 32; on.inputs["Detail"].default_value = 1
L(sep.outputs["Z"], on.inputs["W"])
so_ = N("ShaderNodeMath"); so_.operation = "MULTIPLY_ADD"; so_.inputs[1].default_value = 0.05; so_.inputs[2].default_value = -0.025
L(on.outputs[0], so_.inputs[0])
ad = N("ShaderNodeMath"); ad.operation = "ADD"
L(grad.outputs["Fac"], ad.inputs[0]); L(so_.outputs[0], ad.inputs[1])
L(ad.outputs[0], r.inputs["Fac"])
alt = N("ShaderNodeMapRange"); alt.inputs["From Min"].default_value = -0.25; alt.inputs["From Max"].default_value = 0.35
L(sep.outputs["Z"], alt.inputs["Value"])
vert = N("ShaderNodeValToRGB"); ev = vert.color_ramp.elements
ev[0].position, ev[0].color = 0.0, (CHAO,) * 3 + (1,)
ev[1].position, ev[1].color = 1.0, (1.15,) * 3 + (1,)
e = ev.new(0.35); e.color = (1, 1, 1, 1)
L(alt.outputs["Result"], vert.inputs["Fac"])
mul = N("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
L(r.outputs["Color"], mul.inputs[6]); L(vert.outputs["Color"], mul.inputs[7])
cor = N("ShaderNodeMix"); cor.data_type = "RGBA"; cor.blend_type = "MULTIPLY"; cor.inputs["Factor"].default_value = 1.0
cor.inputs[7].default_value = (1.0, 0.95, 0.88, 1)   # luz levemente quente, como o fundo creme da foto
L(mul.outputs[2], cor.inputs[6])
# através do vidro o que se vê é o ambiente claro da página, nunca o chão ou a parede escura do estúdio
lp = N("ShaderNodeLightPath")
tr = N("ShaderNodeMix"); tr.data_type = "RGBA"
L(lp.outputs["Is Transmission Ray"], tr.inputs["Factor"])
L(cor.outputs[2], tr.inputs[6]); tr.inputs[7].default_value = (FUNDO, FUNDO * 0.94, FUNDO * 0.86, 1)
em = N("ShaderNodeEmission"); L(tr.outputs[2], em.inputs["Color"])
out = N("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs["Surface"])
mt = bpy.data.materials.get(NOME + "_Teto") or bpy.data.materials.new(NOME + "_Teto")
mt.use_nodes = True
pt = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
pt.inputs["Base Color"].default_value = (0, 0, 0, 1)
pt.inputs["Emission Color"].default_value = (1.0, 0.95, 0.88, 1)
pt.inputs["Emission Strength"].default_value = TETO
me.materials.append(m); me.materials.append(mt)      # o teto só entra nos reflexos de cima
for p in me.polygons:
    p.use_smooth = abs(p.normal.z) < 0.5
    p.material_index = 1 if p.normal.z > 0.9 else 0
print("estúdio de reflexos", NOME)
