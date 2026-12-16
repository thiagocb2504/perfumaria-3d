"""Creed Aventus Cologne (100 ml, frasco "Millésime") — modelo para estudo.

Referência: packshot oficial em creedfragrance.com (cr_1.jpg, 2000 x 2000).
Contorno de frente medido na foto (lado esquerdo, a sombra cai à direita).
Vidro: transparente e grosso por fora; a cavidade interna é espelhada em prata (forma de sino).
Escala: calculada pelo volume de 100 ml na cavidade -> 1 px = 0,0981 mm (altura ~12,3 cm, largura ~6,3 cm).
Espessura: 3,66 cm (0,57 da largura) -> cabe na caixa oficial de 4,0-4,06 cm de profundidade e fecha o volume de 100 ml.
Emblema CREED, placa e faixa: texturas tiradas da foto (preparar_creed_aventuscologne.py).

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\creed_aventuscologne.py", encoding="utf-8").read())
Eixos: Z para cima, frente (placa) virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os

NOME = "Creed_AventusCologne"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
S = 9.81e-5                 # metros por pixel da foto
Y_BASE, CX = 1800, 997      # fundo do frasco e centro, na foto
HW, PROF = 320, 0.57        # meia-largura do corpo (px) e espessura/largura
HD = HW * PROF
EXPO = 6.0                  # corte do corpo: retângulo de faces retas e quinas vivas (como o original)


def Z(y):
    return (Y_BASE - y) * S


# ---------- coleção limpa ----------
col = bpy.data.collections.get(NOME)
if col:
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    col = bpy.data.collections.new(NOME)
    bpy.context.scene.collection.children.link(col)


# ---------- materiais ----------
def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat(name, color, metal=0.0, rough=0.5, trans=0.0, ior=1.5, spec=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    for n in [n for n in m.node_tree.nodes if n.type in ("TEX_IMAGE", "VERTEX_COLOR", "TEX_COORD", "MAPPING")]:
        m.node_tree.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Transmission Weight"].default_value = trans
    p.inputs["IOR"].default_value = ior
    p.inputs["Alpha"].default_value = 1.0
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    try:
        m.use_raytrace_refraction = trans > 0
    except AttributeError:
        pass
    return m


def com_imagem(m, arquivo, alfa=False):
    img = bpy.data.images.load(os.path.join(PASTA, "texturas", arquivo), check_existing=True)
    img.reload()
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = img
    m.node_tree.links.new(t.outputs["Color"], bsdf(m).inputs["Base Color"])
    if alfa:
        m.node_tree.links.new(t.outputs["Alpha"], bsdf(m).inputs["Alpha"])
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            pass
    return m


M_VIDRO = mat("CR_Vidro", (1, 1, 1), 0, 0.02, 1.0)
M_PRATA = mat("CR_PrataEspelho", tuple(globals().get("COR_PRATA", (0.55, 0.55, 0.56))), 1, float(globals().get("RUGOSIDADE_PRATA", 0.3)))  # prata acetinada
M_CROMO = mat("CR_Cromo", (0.92, 0.92, 0.93), 1, 0.06)
M_FAIXA = com_imagem(mat("CR_Faixa", (1, 1, 1), 0, 0.8, spec=0.1), "cr_faixa.png")
M_PLACA = com_imagem(mat("CR_Placa", (1, 1, 1), 0.3, 0.3), "cr_placa.png")
M_EMBLEMA = com_imagem(mat("CR_Emblema", (1, 1, 1), 1.0, 0.15), "cr_emblema.png", alfa=True)
# relevo cromado: mapa de normais gerado do contorno das letras (exporta no GLB como normalTexture)
for n in [n for n in M_EMBLEMA.node_tree.nodes if n.type == "NORMAL_MAP"]:
    M_EMBLEMA.node_tree.nodes.remove(n)
img_n = bpy.data.images.load(os.path.join(PASTA, "texturas", "cr_emblema_normal.png"), check_existing=True)
img_n.reload()
img_n.colorspace_settings.name = "Non-Color"
t_n = M_EMBLEMA.node_tree.nodes.new("ShaderNodeTexImage")
t_n.image = img_n
nm = M_EMBLEMA.node_tree.nodes.new("ShaderNodeNormalMap")
nm.inputs["Strength"].default_value = 1.0
M_EMBLEMA.node_tree.links.new(t_n.outputs["Color"], nm.inputs["Color"])
M_EMBLEMA.node_tree.links.new(nm.outputs["Normal"], bsdf(M_EMBLEMA).inputs["Normal"])


# ---------- geometria ----------
def superelipse(a, b, e, n, fase=-math.pi / 2):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n + fase
        c, s = math.cos(t), math.sin(t)
        pts.append((a * math.copysign(abs(c) ** (2 / e), c), b * math.copysign(abs(s) ** (2 / e), s)))
    return pts


def loft(name, secoes, n=96, m=None, topo=True, base=True):
    """secoes = [(z_m, meia_largura_px, meia_prof_px, expoente)] de baixo para cima."""
    bm = bmesh.new()
    aneis = [[bm.verts.new((x * S, y * S, z)) for x, y in superelipse(a, b, e, n)] for z, a, b, e in secoes]
    for r0, r1 in zip(aneis, aneis[1:]):
        for i in range(n):
            bm.faces.new([r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]])
    if base:
        c = bm.verts.new((0, 0, secoes[0][0]))
        for i in range(n):
            bm.faces.new([aneis[0][(i + 1) % n], aneis[0][i], c])
    if topo:
        c = bm.verts.new((0, 0, secoes[-1][0]))
        for i in range(n):
            bm.faces.new([aneis[-1][i], aneis[-1][(i + 1) % n], c])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    if m:
        me.materials.append(m)
    return ob


def secao_corpo(y, hw):
    """Do gargalo (redondo) ao corpo (retângulo arredondado, mais fino na profundidade)."""
    hd = min(hw, HD) + max(0.0, hw - HW)        # o pé sai do corpo também na profundidade
    k = max(0.0, min(1.0, (hw - HD) / (HW - HD)))
    return (Z(y), hw, hd, 2.0 + (EXPO - 2.0) * k)


# corpo de vidro: fundo arredondado, corpo reto, ombros côncavos, gargalo (contorno medido)
PERFIL = [(1800, 300), (1797, 318), (1790, 331), (1780, 337), (1745, 337), (1737, 333), (1731, 324),
          (1726, 320), (1700, 320), (1300, 320), (1060, 320),   # pé ("mini base") mais largo que o corpo
          (1050, 320), (1040, 305), (1035, 281), (1030, 261), (1025, 230), (1020, 202), (1015, 190),
          (1005, 171), (990, 156), (975, 145), (960, 132), (945, 109), (935, 98), (920, 95), (890, 95)]
corpo = loft("CR_Corpo", [secao_corpo(y, hw) for y, hw in PERFIL], m=M_VIDRO)
corpo.visible_shadow = False  # só no render

# cavidade interna espelhada (prata) em forma de sino: o vidro de fora é transparente e grosso,
# a parte de dentro é revestida de prata. Contorno medido na foto (parte mais clara que o vidro).
PAREDE = 35
SINO = [(1695, 270), (1690, 285), (1066, 285), (1052, 275), (1040, 250), (1026, 208), (1010, 185), (995, 157),
        (980, 140), (965, 120), (955, 100), (945, 75), (935, 45), (925, 20)]
HD_IN = HD - PAREDE
prata = loft("CR_PrataInterna", [(Z(y), hw, min(hw, HD_IN),
                                  2.0 + (EXPO - 2.0) * max(0.0, min(1.0, (hw - HD_IN) / (285 - HD_IN))))
                                 for y, hw in SINO], m=M_PRATA)

# tampa cromada facetada: corte octogonal (face da frente plana + faces laterais a 45°), faces retas.
# Contorno de frente medido na foto; profundidade 0,7 da largura; chanfro 0,45 da meia-largura.
TAMPA = [(890, 105), (850, 106), (800, 111), (750, 116.5), (700, 121), (650, 126.5), (605, 130), (600, 127.5),
         (595, 123), (585, 117), (580, 106), (575, 98), (570, 90), (565, 81.5), (560, 76), (555, 61.5), (550, 36)]


def octogono(hw, hd, c):
    return [(-hw + c, -hd), (hw - c, -hd), (hw, -hd + c), (hw, hd - c),
            (hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c)]


bm = bmesh.new()
aneis = [[bm.verts.new((x * S, y * S, Z(yf))) for x, y in octogono(hw, hw * 0.7, hw * 0.45)] for yf, hw in TAMPA]
for r0, r1 in zip(aneis, aneis[1:]):
    for i in range(8):
        bm.faces.new([r0[i], r0[(i + 1) % 8], r1[(i + 1) % 8], r1[i]])
bm.faces.new(list(reversed(aneis[0])))
bm.faces.new(aneis[-1])
me = bpy.data.meshes.new("CR_Tampa")
bm.to_mesh(me)
bm.free()
tampa = bpy.data.objects.new("CR_Tampa", me)
col.objects.link(tampa)
me.materials.append(M_CROMO)
for p_ in me.polygons:          # faces retas, mas sem "degraus" entre os anéis da mesma face
    p_.use_smooth = False
bpy.context.view_layer.objects.active = tampa
for o_ in bpy.context.selected_objects:
    o_.select_set(False)
tampa.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.dissolve_limited(angle_limit=math.radians(3))
bpy.ops.object.mode_set(mode="OBJECT")

# ---------- faixa e adesivos que acompanham a superfície da frente ----------
def superficie_frente(x_px):
    """Profundidade (px) da frente do corpo na posição x (superelipse)."""
    u = min(1.0, abs(x_px) / HW)
    return HD * (1 - u ** EXPO) ** (1 / EXPO)


def adesivo_curvo(name, x0, x1, y_topo, y_base, afasta, m, nx=32):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    col_v = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx - CX
        yy = -(superficie_frente(x) * S + afasta)
        col_v.append((bm.verts.new((x * S, yy, Z(y_base))), bm.verts.new((x * S, yy, Z(y_topo))), i / nx))
    for (a0, a1, u0), (b0, b1, u1) in zip(col_v, col_v[1:]):
        f = bm.faces.new([a0, b0, b1, a1])
        for loop, (u, v) in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
            loop[uv].uv = (u, v)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    return ob


# faixa: dá a volta no frasco; topo em "V" (pico no centro da frente e do fundo)
E_FAIXA = 0.0003
N = 320  # pontos suficientes para o pico em "^" ficar nítido
pts = superelipse(HW + E_FAIXA / S, HD + E_FAIXA / S, EXPO, N)
perim = [0.0]
for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
    perim.append(perim[-1] + math.hypot(xb - xa, yb - ya))
TILE = 76  # largura (px da foto) de cada repetição da textura (tira de 96 px menos 20 de emenda)
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")
vb, vt = [], []
for (x, y) in pts:
    # topo medido na foto: reto em y=1281 nas laterais; a partir de 150 px do centro sobe em "^" até y=1240
    topo_y = 1281 - 41 * max(0.0, 1 - abs(x) / 150)
    vb.append(bm.verts.new((x * S, y * S, Z(1678))))
    vt.append(bm.verts.new((x * S, y * S, Z(topo_y))))
for i in range(N):
    j = (i + 1) % N
    f = bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
    u0, u1 = perim[i] / TILE, perim[i + 1] / TILE
    # v pela altura real (não esticar a textura no pico em "^": as ondas continuam horizontais)
    vi = (vt[i].co.z - vb[i].co.z) / (Z(1235) - Z(1678))   # textura vai de y=1678 (v=0) a y=1235 (v=1)
    vj = (vt[j].co.z - vb[j].co.z) / (Z(1235) - Z(1678))
    for loop, (u, v) in zip(f.loops, [(u0, 0), (u1, 0), (u1, vj), (u0, vi)]):
        loop[uv].uv = (u, v)
me = bpy.data.meshes.new("CR_Faixa")
bm.to_mesh(me)
bm.free()
faixa = bpy.data.objects.new("CR_Faixa", me)
col.objects.link(faixa)
for p in me.polygons:
    p.use_smooth = True
me.materials.append(M_FAIXA)

# placa prateada e emblema CREED
adesivo_curvo("CR_Placa", 778, 1210, 1338, 1620, E_FAIXA + 0.0004, M_PLACA)
adesivo_curvo("CR_Emblema", 790, 1204, 1095, 1292, 0.0004, M_EMBLEMA)

print("ok:", len(col.objects), "objetos | altura", round(Z(545), 4), "| largura", round(2 * HW * S, 4),
      "| espessura", round(2 * HD * S, 4))
