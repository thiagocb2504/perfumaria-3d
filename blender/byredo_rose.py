"""Byredo Rose of No Man's Land (Eau de Parfum 100 ml) — modelo para estudo.

Referência: fotos oficiais em byredo.com (10000079_1_full_no.jpg de frente, 2801 x 2800; vista de cima e detalhe da tampa).
Contorno medido na foto de frente (câmera ~3,4° acima: alturas corrigidas pela elipse do topo).
Escala: calculada pelo volume de 100 ml -> 1 px = 0,0568 mm (diâmetro ~5,7 cm, altura ~8,3 cm).
A tampa assenta direto no topo do vidro; o colarinho prateado fica dentro do vidro grosso do topo.
Rótulo: textura desenrolada do cilindro (preparar_byredo_rose.py).

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\byredo_rose.py", encoding="utf-8").read())
Eixos: Z para cima, frente (rótulo) virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os

NOME = "Byredo_RoseNoMansLand"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
S = 5.68e-5                 # metros por pixel da foto
Y_EIXO = 2378               # linha do fundo do frasco no eixo do cilindro, na foto
R_CORPO = 504               # raio do corpo (px)
H_CORPO = 913               # altura do corpo de vidro (px): vai até a base da tampa


def Zf(y):
    """Linha y da foto -> altura em px acima do fundo."""
    return Y_EIXO - y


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
    for n in [n for n in m.node_tree.nodes if n.type in ("TEX_IMAGE", "VERTEX_COLOR")]:
        m.node_tree.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Transmission Weight"].default_value = trans
    p.inputs["IOR"].default_value = ior
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    try:
        m.use_raytrace_refraction = trans > 0
    except AttributeError:
        pass
    return m


TINTA = globals().get("TINTA_LIQUIDO", (0.92, 0.89, 0.76))     # cor do líquido (v2: creme bem claro, foto 239,237,226)
M_VIDRO = mat("BY_Vidro", (1, 1, 1), 0, 0.02, 1.0)
M_LIQUIDO = mat("BY_Liquido", TINTA, 0, 0.02, 1.0, ior=1.36)  # álcool: índice de refração ~1,36
M_PRETO = mat("BY_PretoLaca", (0.002, 0.002, 0.002), 0, 0.07, spec=0.3)
M_PRATA = mat("BY_Prata", (0.90, 0.90, 0.92), 1, 0.15)
M_ROTULO = mat("BY_Rotulo", (1, 1, 1), 0, 0.85, spec=0.05)
img = bpy.data.images.load(os.path.join(PASTA, "texturas", "by_rotulo.png"), check_existing=True)
img.reload()
tex = M_ROTULO.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
M_ROTULO.node_tree.links.new(tex.outputs["Color"], bsdf(M_ROTULO).inputs["Base Color"])


# ---------- geometria ----------
def torno(name, perfil, seg=128, m=None, suave=True):
    """Gira um perfil [(raio_px, z_px), ...] (de baixo para cima) em volta do eixo Z."""
    bm = bmesh.new()
    aneis = []
    for r, z in perfil:
        if r < 1e-6:
            aneis.append([bm.verts.new((0, 0, z * S))])
            continue
        aneis.append([bm.verts.new((r * S * math.cos(2 * math.pi * i / seg),
                                    r * S * math.sin(2 * math.pi * i / seg), z * S)) for i in range(seg)])
    for a0, a1 in zip(aneis, aneis[1:]):
        if len(a0) == 1:
            for i in range(seg):
                bm.faces.new([a0[0], a1[(i + 1) % seg], a1[i]])
        elif len(a1) == 1:
            for i in range(seg):
                bm.faces.new([a0[i], a0[(i + 1) % seg], a1[0]])
        else:
            for i in range(seg):
                bm.faces.new([a0[i], a0[(i + 1) % seg], a1[(i + 1) % seg], a1[i]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if suave:
        for p in me.polygons:
            p.use_smooth = True
    if m:
        me.materials.append(m)
    return ob


def arco(r0, z0, rc, zc, raio, a_ini, a_fim, n=6):
    """Pontos de um arco de quina arredondada (graus)."""
    return [(rc + raio * math.cos(math.radians(a_ini + (a_fim - a_ini) * k / n)),
             zc + raio * math.sin(math.radians(a_ini + (a_fim - a_ini) * k / n))) for k in range(n + 1)]


# corpo de vidro: cilindro com quinas arredondadas (fundo r=30 px, topo r=22 px)
perfil_corpo = [(0, 0)] + arco(0, 0, R_CORPO - 30, 30, 30, -90, 0) + \
               arco(0, 0, R_CORPO - 22, H_CORPO - 22, 22, 0, 90) + [(0, H_CORPO)]
corpo = torno("BY_Corpo", perfil_corpo, m=M_VIDRO)
corpo.visible_shadow = False  # só no render: o vidro não bloqueia a luz

# líquido: dentro do vidro (paredes de 24 px, fundo de 62 px, topo do líquido em z=852)
perfil_liq = [(0, 62)] + arco(0, 0, 480 - 12, 74, 12, -90, 0, 4) + [(480, 852), (0, 852)]
torno("BY_Liquido", perfil_liq, m=M_LIQUIDO)

# colarinho prateado da válvula: fica DENTRO do vidro grosso do topo (só aparece através do vidro)
Z_TAMPA = H_CORPO             # a tampa assenta direto no topo do vidro (sem pescoço aparente)
prata = [(0, 852)]
for z, r in [(852, 150), (868, 150), (870, 144), (874, 150), (888, 150), (890, 144), (894, 150), (H_CORPO - 2, 150)]:
    prata.append((r, z))
prata.append((0, H_CORPO - 2))
torno("BY_Colarinho", prata, m=M_PRATA)

# tampa: cilindro com cúpula (perfil medido na foto)
CUPULA = [(1265, 313), (1205, 311.5), (1145, 302), (1115, 292.5), (1097, 285.5), (1085, 279.5), (1073, 273.5),
          (1061, 267), (1049, 258.5), (1037, 250.5), (1025, 241), (1013, 231), (1001, 219), (995, 213), (989, 206.5),
          (983, 199.5), (977, 192.5), (971, 184.5), (965, 175.5), (959, 166.5), (953, 156), (947, 145), (941, 132),
          (935, 117), (929, 101.5), (923, 81.5), (917, 55.5), (914, 28)]
perfil_tampa = [(0, Z_TAMPA), (310, Z_TAMPA), (313, Z_TAMPA + 4)] + [(r, Zf(y)) for y, r in CUPULA] + [(0, Zf(913))]
torno("BY_Tampa", perfil_tampa, m=M_PRETO)

# rótulo: faixa no cilindro, 122° de arco, z de 125 a 787 px
R_ROT = R_CORPO + 4
PHI = math.asin(442 / 505)
N = 64
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")
z0, z1 = 125 * S, 787 * S
col_v = []
for k in range(N + 1):
    phi = -PHI + 2 * PHI * k / N
    x, y = R_ROT * S * math.sin(phi), -R_ROT * S * math.cos(phi)
    col_v.append((bm.verts.new((x, y, z0)), bm.verts.new((x, y, z1)), k / N))
for (a0, a1, u0), (b0, b1, u1) in zip(col_v, col_v[1:]):
    f = bm.faces.new([a0, b0, b1, a1])
    for loop, (u, v) in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
        loop[uv].uv = (u, v)
me = bpy.data.meshes.new("BY_Rotulo")
bm.to_mesh(me)
bm.free()
rot = bpy.data.objects.new("BY_Rotulo", me)
col.objects.link(rot)
for p in me.polygons:
    p.use_smooth = True
me.materials.append(M_ROTULO)

print("ok:", len(col.objects), "objetos | altura", round(Zf(913) * S, 4), "| diâmetro", round(2 * R_CORPO * S, 4))
