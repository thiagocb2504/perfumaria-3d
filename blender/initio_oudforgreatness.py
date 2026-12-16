"""Initio Oud for Greatness (90 ml) — modelo para estudo.

Referência: packshot oficial em initioparfums.com (in_1.png, 2160 x 2160, vista 3/4 de cima).
Proporções de frente medidas numa foto frontal (in_frente.webp): corpo 1,24 W + ombro 0,126 W,
tampa 0,92 x 0,32 W, colarinho aparente 0,174 W (raio 0,22 W). Espessura, tampa (profundidade/posição) e câmera: ajuste da silhueta da foto 3/4 (98,3% de sobreposição;
ajustar_silhueta_initio.py). Antes:
  espessura D = 0,804 W, altura das faces laterais Hs = 1,40 W; câmera a 45° de elevação e 39° de giro.
Escala: W = 5,8 cm (volume de 90 ml com paredes grossas de vidro preto; caixa oficial 8,6 x 8,6 cm).

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\initio_oudforgreatness.py", encoding="utf-8").read())
Eixos: Z para cima, frente (medalhão OUD FOR GREATNESS) virada para -Y; a lateral visível na foto é a esquerda (-X).
"""
import bpy, bmesh, math, os
from mathutils import Vector

NOME = "Initio_OudForGreatness"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
G = globals()
W = G.get("IN_W", 0.058)                 # largura (m)
D = W * G.get("IN_D", 0.858)             # espessura
HS = W * G.get("IN_HS", 1.24)            # altura das faces laterais (até começar o chanfro do ombro)
CV = W * G.get("IN_CV", 0.045)           # chanfro das quinas verticais
CT = W * G.get("IN_CT", 0.126)            # chanfro do ombro (topo)
RB = W * G.get("IN_RB", 0.015)           # arredondado do fundo
# tampa: bloco octogonal acima de um colarinho dourado
TW = W * G.get("IN_TW", 0.92)            # largura da tampa
TD = W * G.get("IN_TD", 0.512)            # profundidade da tampa
TH = W * G.get("IN_TH", 0.32)            # altura da tampa
TC = W * G.get("IN_TC", 0.045)            # chanfros da tampa (quinas e topo)
GAP = W * G.get("IN_GAP", 0.174)          # altura do colarinho aparente entre corpo e tampa
CR = W * G.get("IN_CR", 0.22)            # raio do colarinho dourado
TX = W * G.get("IN_TX", -0.027)          # deslocamento da tampa (na foto ela está um pouco fora do centro)
TY = W * G.get("IN_TY", -0.029)

# ---------- coleção limpa ----------
col = bpy.data.collections.get(NOME)
if col:
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    col = bpy.data.collections.new(NOME)
    bpy.context.scene.collection.children.link(col)


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat(name, color, metal=0.0, rough=0.5, spec=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    for n in [n for n in m.node_tree.nodes if n.type in ("TEX_IMAGE", "NORMAL_MAP")]:
        m.node_tree.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


M_PRETO = mat("IN_PretoFosco", (0.006, 0.006, 0.006), 0, 0.85, spec=0.08)   # preto fosco profundo (como na foto)
M_OURO = mat("IN_Ouro", (0.95, 0.74, 0.38), 1, 0.2)


def octogono(hw, hd, c):
    return [(-hw + c, -hd), (hw - c, -hd), (hw, -hd + c), (hw, hd - c),
            (hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c)]


def bloco(name, aneis, m):
    """aneis = [(z, hw, hd, c)] de baixo para cima; seção octogonal (retângulo com quinas chanfradas)."""
    bm = bmesh.new()
    rs = [[bm.verts.new((x, y, z)) for x, y in octogono(hw, hd, c)] for z, hw, hd, c in aneis]
    for r0, r1 in zip(rs, rs[1:]):
        for i in range(8):
            bm.faces.new([r0[i], r0[(i + 1) % 8], r1[(i + 1) % 8], r1[i]])
    bm.faces.new(list(reversed(rs[0])))
    bm.faces.new(rs[-1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    me.materials.append(m)
    return ob


# corpo: fundo levemente arredondado, faces retas, ombro chanfrado até o platô do topo
aneis_corpo = [(0.0, W / 2 - RB, D / 2 - RB, CV), (RB, W / 2, D / 2, CV), (HS, W / 2, D / 2, CV)]
for k in range(1, 7):                       # ombro arredondado (quarto de círculo de raio CT), como na foto de frente
    a_ = math.pi / 2 * k / 6
    dz, din = CT * math.sin(a_), CT * (1 - math.cos(a_))
    aneis_corpo.append((HS + dz, W / 2 - din, D / 2 - din, max(0.0005, CV - din * 0.4)))
corpo = bloco("IN_Corpo", aneis_corpo, M_PRETO)
for p_ in corpo.data.polygons:
    p_.use_smooth = 0.05 < p_.normal.z < 0.99      # só o ombro fica suave; faces planas continuam retas

# colarinho dourado (cilindro) e tampa octogonal com topo chanfrado
z_top = HS + CT
# colarinho dourado: cilindro dividido em faixas (para a foto ser projetada só nas partes visíveis)
bm = bmesh.new()
N_COL, FAIXAS = 64, 8
aneis = []
for k in range(FAIXAS + 1):
    z = z_top - 0.002 + (GAP + 0.004) * k / FAIXAS
    aneis.append([bm.verts.new((CR * math.cos(2 * math.pi * i / N_COL), CR * math.sin(2 * math.pi * i / N_COL), z))
                  for i in range(N_COL)])
for r0, r1 in zip(aneis, aneis[1:]):
    for i in range(N_COL):
        bm.faces.new([r0[i], r0[(i + 1) % N_COL], r1[(i + 1) % N_COL], r1[i]])
me = bpy.data.meshes.new("IN_Colarinho")
bm.to_mesh(me)
bm.free()
colar = bpy.data.objects.new("IN_Colarinho", me)
col.objects.link(colar)
colar.data.materials.append(M_OURO)
for p_ in colar.data.polygons:
    p_.use_smooth = True

z0 = z_top + GAP
tampa = bloco("IN_Tampa", [
    (z0, TW / 2 - 0.0006, TD / 2 - 0.0006, TC),          # base da tampa: canto quase reto (foto de frente)
    (z0 + 0.0006, TW / 2, TD / 2, TC),
    (z0 + TH - TC, TW / 2, TD / 2, TC),
    (z0 + TH, TW / 2 - TC, TD / 2 - TC, TC * 0.5),
], M_PRETO)
tampa.location.x = colar.location.x = TX
tampa.location.y = colar.location.y = TY

ALTURA = z0 + TH
print("ok:", len(col.objects), "objetos | W", round(W, 4), "D", round(D, 4), "altura total", round(ALTURA, 4))
