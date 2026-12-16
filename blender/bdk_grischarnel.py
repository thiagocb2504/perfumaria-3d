"""BDK Parfums Gris Charnel (Eau de Parfum 100 ml) — modelo para estudo.

Referência: packshots oficiais em bdkparfums.com (frente "Nom" e fundo "Logo", 1600 x 2100, sem fundo).
Contorno de frente medido pixel a pixel no recorte (canal alfa) da foto.
Escala: calculada pelo volume de 100 ml -> 1 px = 0,117 mm (altura total ~13,3 cm).
Espessura: estimada em 0,62 da largura (não há foto lateral oficial).
Rótulo: textura "desenrolada" montada a partir das duas fotos (preparar_bdk_grischarnel.py).

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\bdk_grischarnel.py", encoding="utf-8").read())
Eixos: Z para cima, frente (rótulo GRIS CHARNEL) virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os, json

NOME = "BDK_GrisCharnel"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
S = 1.17e-4                 # metros por pixel da foto
Y_BASE, CX = 1616, 799      # fundo do frasco e centro, na foto
HW, HD, C = 226, 140, 52    # meia-largura, meia-espessura e chanfro do corpo (px)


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


def mat(name, color, metal=0.0, rough=0.5, trans=0.0, ior=1.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Transmission Weight"].default_value = trans
    p.inputs["IOR"].default_value = ior
    for n in [n for n in m.node_tree.nodes if n.type in ("TEX_IMAGE", "VERTEX_COLOR")]:
        m.node_tree.nodes.remove(n)
    return m


M_VIDRO = mat("GC_Vidro", (1.0, 1.0, 1.0), 0, 0.02, 1.0)
try:
    M_VIDRO.use_raytrace_refraction = True
except AttributeError:
    pass
M_PRETO = mat("GC_PretoLaca", (0.002, 0.002, 0.002), 0, 0.07)
bsdf(M_PRETO).inputs["Specular IOR Level"].default_value = 0.3  # laca preta: reflexo mais contido
M_LIQUIDO = mat("GC_Liquido", (1, 1, 1), 0, 1.0)
bsdf(M_LIQUIDO).inputs["Specular IOR Level"].default_value = 0.0  # líquido encosta no vidro: sem reflexo próprio
no = M_LIQUIDO.node_tree.nodes.new("ShaderNodeVertexColor")
no.layer_name = "Cor"
M_LIQUIDO.node_tree.links.new(no.outputs["Color"], bsdf(M_LIQUIDO).inputs["Base Color"])
M_ROTULO = mat("GC_Rotulo", (1, 1, 1), 0, 0.9)
bsdf(M_ROTULO).inputs["Specular IOR Level"].default_value = 0.05  # papel fosco: tinta preta sem véu de reflexo
img = bpy.data.images.load(os.path.join(PASTA, "texturas", "gc_rotulo.png"), check_existing=True)
img.reload()
tex = M_ROTULO.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
M_ROTULO.node_tree.links.new(tex.outputs["Color"], bsdf(M_ROTULO).inputs["Base Color"])


# ---------- geometria ----------
def octogono(hw, hd, c, sub=1):
    """Retângulo com quinas chanfradas a 45° (visto de cima), com 'sub' pontos por lado."""
    cantos = [(-hw + c, -hd), (hw - c, -hd), (hw, -hd + c), (hw, hd - c),
              (hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c)]
    pts = []
    for i in range(8):
        (x0, y0), (x1, y1) = cantos[i], cantos[(i + 1) % 8]
        for k in range(sub):
            t = k / sub
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    return pts


def superelipse(a, b, e, n):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n - math.pi / 2
        c, s = math.cos(t), math.sin(t)
        pts.append((a * math.copysign(abs(c) ** (2 / e), c), b * math.copysign(abs(s) ** (2 / e), s)))
    return pts


def loft(name, aneis, fechar_topo="face", fechar_base=True):
    """aneis = [(z, [(x, y), ...]), ...] de baixo para cima, todos com o mesmo número de pontos."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for x, y in pts] for z, pts in aneis]
    n = len(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new([r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]])
    if fechar_base:
        bm.faces.new(list(reversed(rings[0])))
    if fechar_topo == "face":
        bm.faces.new(rings[-1])
    elif fechar_topo == "leque":
        topo = bm.verts.new((0, 0, aneis[-1][0] + 0.3 * S))
        for i in range(n):
            bm.faces.new([rings[-1][i], rings[-1][(i + 1) % n], topo])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def suavizar(ob, angulo=35):
    for p in ob.data.polygons:
        p.use_smooth = True
    try:
        ob.modifiers.new("Suavizar", "SMOOTH_BY_ANGLE")
    except Exception:
        pass
    m = ob.modifiers.get("Suavizar")
    if m and "Input_1" in m.keys():
        m["Input_1"] = math.radians(angulo)


def px_m(pts):
    return [(x * S, y * S) for x, y in pts]


# ---------- corpo de vidro (bordas facetadas em cima e embaixo) ----------
def anel_corpo(inset, sub=1):
    return px_m(octogono(HW - inset, HD - inset, C - inset * 0.41, sub))


corpo = loft("GC_Corpo", [
    (Z(1616), anel_corpo(22)),
    (Z(1594), anel_corpo(0)),
    (Z(838), anel_corpo(0)),
    (Z(826), anel_corpo(10)),
])
corpo.data.materials.append(M_VIDRO)
corpo.visible_shadow = False  # só no render: o vidro não bloqueia a luz que chega ao líquido

# ---------- líquido (cor medida na foto, por altura e por posição horizontal) ----------
PAREDE = 17
sub = 12
aneis = []
for y in range(1515, 879, -15):
    aneis.append((Z(y), px_m(octogono(HW - PAREDE, HD - PAREDE, C - PAREDE * 0.41, sub))))
liquido = loft("GC_Liquido", aneis)
liquido.data.materials.append(M_LIQUIDO)

dados = json.load(open(os.path.join(PASTA, "texturas", "gc_liquido.json")))
B = dados["brilho"]   # ajuste da foto: centro claro e quente, bordas malva
K = float(globals().get("K_LIQUIDO", 1.6))   # a luz do render clareia; a cor base fica mais escura


def lin(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def brilho(x, y):
    dy = (y - B["y0"]) / (B["sobe"] if y < B["y0"] else B["desce"])
    dx = (x - B["x0"]) / B["sx"]
    return math.exp(-((dx * dx + dy * dy) ** B["pot"]))


attr = liquido.data.color_attributes.new("Cor", "FLOAT_COLOR", "POINT")
for i, v in enumerate(liquido.data.vertices):
    g = brilho(CX + v.co.x / S, Y_BASE - v.co.z / S)
    cor = [cb + (cc - cb) * g for cb, cc in zip(B["cor_borda"], B["cor_centro"])]
    attr.data[i].color = (*[lin(c) / K for c in cor], 1.0)
liquido.data.color_attributes.active_color = attr

# ---------- rótulo: faixa que contorna frente -> lateral direita -> fundo ----------
E = 0.00025  # afastamento do vidro
caminho = [(-83, -HD), (HW - C, -HD), (HW, -HD + C), (HW, HD - C), (HW - C, HD), (-63, HD)]
larguras_tex = [257, 74, 176, 74, 237]  # mesmos trechos da textura (px)
us = [0.0]
for w in larguras_tex:
    us.append(us[-1] + w / sum(larguras_tex))
normais = [(0, -1), (0.7071, -0.7071), (1, 0), (0.7071, 0.7071), (0, 1)]
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")
z0, z1 = Z(1369), Z(1004)
for k in range(5):
    (xa, ya), (xb, yb) = caminho[k], caminho[k + 1]
    nx, ny = normais[k]
    a = (xa * S + nx * E, ya * S + ny * E)
    b = (xb * S + nx * E, yb * S + ny * E)
    vs = [bm.verts.new((a[0], a[1], z0)), bm.verts.new((b[0], b[1], z0)),
          bm.verts.new((b[0], b[1], z1)), bm.verts.new((a[0], a[1], z1))]
    f = bm.faces.new(vs)
    for loop, (u, vv) in zip(f.loops, [(us[k], 0), (us[k + 1], 0), (us[k + 1], 1), (us[k], 1)]):
        loop[uv].uv = (u, vv)
me = bpy.data.meshes.new("GC_Rotulo")
bm.to_mesh(me)
bm.free()
rotulo = bpy.data.objects.new("GC_Rotulo", me)
col.objects.link(rotulo)
rotulo.data.materials.append(M_ROTULO)

# ---------- colarinho e tampa pretos ----------
COLARINHO = [(824, 116), (820, 114), (816, 110), (812, 108), (808, 105), (804, 107.5), (800, 108.5),
             (772, 109.5), (768, 110.5), (764, 114.5), (762, 116)]
colarinho = loft("GC_Colarinho", [(Z(y), px_m(superelipse(hw, hw, 2.0, 64))) for y, hw in COLARINHO])
colarinho.data.materials.append(M_PRETO)
suavizar(colarinho, 60)

TAMPA = [(762, 193.5), (720, 193.5), (680, 192.5), (640, 191.5), (624, 190.5), (616, 189.5), (608, 188.5),
         (600, 186.5), (592, 185.5), (584, 183.5), (576, 181.5), (568, 179), (560, 176.5), (552, 172.5),
         (544, 168.5), (536, 162.5), (528, 154.5), (520, 145.5), (512, 133.5), (504, 120.5), (496, 103.5),
         (492, 92.5), (488, 80.5), (484, 65), (482, 50), (481, 32)]
PROF_TAMPA = 0.68  # profundidade / largura da tampa (estimada)
tampa = loft("GC_Tampa", [(Z(y), px_m(superelipse(hw, hw * PROF_TAMPA, 4.0, 96))) for y, hw in TAMPA],
             fechar_topo="leque")
tampa.data.materials.append(M_PRETO)
suavizar(tampa, 60)

print("ok:", len(col.objects), "objetos | altura", round(Z(481), 4), "| largura", round(2 * HW * S, 4),
      "| espessura", round(2 * HD * S, 4))
