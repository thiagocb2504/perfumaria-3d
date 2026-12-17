"""Maison Crivelli Oud Maracujá (Extrait de Parfum 50 ml) — modelo para estudo.

Referência: packshot oficial de frente em maisoncrivelli.com (OM_FACE -> mc_2.png, 1046 x 1197) = frasco de 50 ml
(proporção corpo/altura 0,37, igual à do 50 ml em OM-50ml-BOX; o de 100 ml é mais largo, 0,44).
Contorno tirado linha a linha pelo lado ESQUERDO (a sombra azul à direita não é vidro), centro x=522,9:
  tampa de aço escovado: raio 83 px, de y=435,5 a y=243,3, topo levemente abaulado (medido)
  anel prateado polido: raio 67,9 px, de y=436 a y=444,8
  corpo de vidro azul: raio 126,2 em cima -> 124,6 embaixo, ombro arredondado (y 444,8-458), fundo y=922,5
  peça interna (válvula) vista pela lente do líquido: coluna r~38 no topo e corpo r~28 com fundo em U em y=794
  fundo interno do vidro em y~850 (linha clara na foto)
Escala pelo volume (50 ml + ~10% de ar) -> 1 px = 0,153 mm (altura ~10,4 cm, diâmetro ~3,9 cm) — estimativa.
Rótulo: preparar_crivelli_oudmaracuja.py (frente desenrolada da foto; verso sem foto oficial = papel liso, a revisar).

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\crivelli_oudmaracuja.py", encoding="utf-8").read())
Eixos: Z para cima, frente (rótulo) virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os

NOME = "Crivelli_OudMaracuja"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
G = globals()
S = 1.53e-4
Y_FUNDO = 922.5


def Zp(y):
    return Y_FUNDO - y          # linha da foto -> altura em px


col = bpy.data.collections.get(NOME)
if col:
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    col = bpy.data.collections.new(NOME)
    bpy.context.scene.collection.children.link(col)


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat(name, color, metal=0.0, rough=0.5, trans=0.0, ior=1.5, spec=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    for n in [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]:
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


def absorcao(m, cor, densidade):
    """Cor do vidro/líquido pela espessura atravessada (vidro grosso escurece mais), como no frasco real."""
    nt_ = m.node_tree
    for n in [n for n in nt_.nodes if n.type == "VOLUME_ABSORPTION"]:
        nt_.nodes.remove(n)
    va = nt_.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*cor, 1)
    va.inputs["Density"].default_value = densidade
    saida_ = next(n for n in nt_.nodes if n.type == "OUTPUT_MATERIAL")
    nt_.links.new(va.outputs[0], saida_.inputs["Volume"])


# vidro azul-marinho tingido na massa (a base, só de vidro, é a parte mais escura da foto) e líquido azul mais claro
M_VIDRO = mat("MC_VidroAzul", tuple(G.get("MC_SUP_VIDRO", (0.96, 0.97, 1.0))), 0, 0.03, 1.0)
absorcao(M_VIDRO, tuple(G.get("MC_ABS_VIDRO", (0.227, 0.227, 0.387))), float(G.get("MC_DENS_VIDRO", 220))   # v2: base maciça mais escura (foto 26, 25, 41))
# parede interna da cavidade: mesmo vidro, mas sem refração (IOR 1) -> a fina folga de ar não causa reflexão interna;
# o líquido refrata como vidro -> líquido (1,36 / 1,5), como no frasco real (líquido encostado no vidro)
# (um só material: o IOR vem do atributo de face "interno" -> 1,5 por fora, 1,0 na parede da cavidade;
#  com dois materiais o Cycles não tira o volume do vidro ao entrar na cavidade)
nt_v = M_VIDRO.node_tree
for n in [n for n in nt_v.nodes if n.type in ("ATTRIBUTE", "MAP_RANGE")]:
    nt_v.nodes.remove(n)
at_v = nt_v.nodes.new("ShaderNodeAttribute"); at_v.attribute_type = "GEOMETRY"; at_v.attribute_name = "interno"
mr_v = nt_v.nodes.new("ShaderNodeMapRange")
mr_v.inputs["To Min"].default_value, mr_v.inputs["To Max"].default_value = 1.5, 1.0
nt_v.links.new(at_v.outputs["Fac"], mr_v.inputs["Value"])
nt_v.links.new(mr_v.outputs["Result"], bsdf(M_VIDRO).inputs["IOR"])
M_LIQUIDO = mat("MC_Liquido", (1.0, 1.0, 1.0), 0, 0.02, 1.0, ior=1.36 / 1.5)
absorcao(M_LIQUIDO, tuple(G.get("MC_ABS_LIQ", (0.07, 0.13, 0.46))), float(G.get("MC_DENS_LIQ", 100)))   # v2: azul mais puro, como na foto (42, 49, 87)
M_ACO = mat("MC_AcoEscovado", tuple(G.get("MC_COR_ACO", (0.62, 0.62, 0.63))), 1, float(G.get("MC_RUG_ACO", 0.32)))
M_PRATA = mat("MC_PrataPolida", (0.92, 0.92, 0.93), 1, 0.08)
M_TUBO = mat("MC_Tubo", (0.9, 0.92, 0.97), 0, 0.15, 1.0, ior=1.02)   # v2: na foto o tubo não aparece   # dentro do líquido: quase some
M_ROTULO = mat("MC_Rotulo", (1, 1, 1), 0, 0.85, spec=0.05)
img = bpy.data.images.load(os.path.join(PASTA, "texturas", "mc_rotulo.png"), check_existing=True)
img.reload()
tex = M_ROTULO.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
M_ROTULO.node_tree.links.new(tex.outputs["Color"], bsdf(M_ROTULO).inputs["Base Color"])


def torno(name, perfil, m, seg=128, suave=True):
    """Gira um perfil [(raio_px, z_px)] de baixo para cima (raio 0 = fecha no eixo)."""
    bm = bmesh.new()
    aneis = []
    for r, z in perfil:
        if r < 1e-6:
            aneis.append([bm.verts.new((0, 0, z * S))])
        else:
            aneis.append([bm.verts.new((r * S * math.cos(2 * math.pi * i / seg), r * S * math.sin(2 * math.pi * i / seg), z * S))
                          for i in range(seg)])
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
    me.materials.append(m)
    return ob


def arco(rc, zc, raio, a0, a1, n=6):
    return [(rc + raio * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             zc + raio * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


# corpo: perfil medido na foto (raio px, linha y da foto), de baixo para cima
PERFIL_CORPO = [(0, 922.5), (80, 922.2), (98.6, 921.4), (112, 920.3), (116.9, 918.5), (119.7, 916.5), (122, 914.5),
                (123.3, 912.5), (124.0, 910.5), (124.5, 907.5), (124.6, 900), (125.0, 800), (125.5, 700), (126.0, 550),
                (126.2, 460), (126.2, 458), (125.5, 455), (124.6, 453), (123.8, 452), (122.7, 451), (120.7, 450),
                (116.9, 449), (110.8, 448), (102.7, 447), (89.4, 446), (75, 445.1), (0, 444.8)]
H_C = Zp(444.8)
R_L, Z_FL, Z_TL = 112, Zp(850), Zp(460)


def perfil_cavidade(f):
    """Cavidade interna: paredes de 14 px, fundo interno em y=850 (linha clara da foto), topo em y=458
    (a faixa acima do rótulo é mais clara que a base na foto -> pouco vidro ali); f = folga em px."""
    r, z0, z1 = R_L + f, Z_FL - f, Zp(458) + f
    return [(0, z0)] + arco(r - 10, z0 + 10, 10, -90, 0, 4) + [(r, z1 - 6)] + arco(r - 6, z1 - 6, 6, 0, 90, 3) + [(0, z1)]


corpo = torno("MC_Corpo", [(r, Zp(y)) for r, y in PERFIL_CORPO], M_VIDRO)
cav = torno("MC_Cavidade", perfil_cavidade(0.6), M_VIDRO)
bm_ = bmesh.new()
bm_.from_mesh(cav.data)
bmesh.ops.reverse_faces(bm_, faces=bm_.faces[:])   # normais para dentro da cavidade (para fora do vidro)
lay_int = bm_.faces.layers.float.new("interno")
for f_ in bm_.faces:
    f_[lay_int] = 1.0                               # parede interna
bm_.from_mesh(corpo.data)
bm_.to_mesh(corpo.data)
bm_.free()
bpy.data.objects.remove(cav, do_unlink=True)
corpo.visible_shadow = False

# líquido: enche a cavidade até perto do ombro
torno("MC_Liquido", perfil_cavidade(0.0), M_LIQUIDO)

# válvula por dentro (plástico translúcido): coluna larga no gargalo e corpo com fundo em U (y=794 na foto)
M_VALV = mat("MC_Valvula", (0.95, 0.96, 0.99), 0, 0.35, 1.0, ior=1.02)   # v2: só um contorno discreto, como na foto   # plástico cheio de perfume: só o contorno aparece
absorcao(M_VALV, tuple(G.get("MC_ABS_LIQ", (0.233, 0.31, 0.76))), float(G.get("MC_DENS_LIQ", 100)))
R_V, R_VC, Z_U = float(G.get("MC_R_VALV", 28)), float(G.get("MC_R_VALV_TOPO", 38)), Zp(794)
torno("MC_Valvula", [(0, Z_U)] + arco(0, Z_U + R_V, R_V, -90, 0, 8)[1:] + [(R_V, Zp(500)), (R_VC, Zp(500)), (R_VC, Zp(459)), (0, Zp(459))], M_VALV)
# tubo pescador até o fundo
bpy.ops.mesh.primitive_cylinder_add(radius=3 * S, depth=(Z_U - Z_FL - 2) * S, location=(0, 0, (Z_U + Z_FL + 2) / 2 * S), vertices=16)
tubo = bpy.context.active_object
tubo.name = "MC_Tubo"
for c in list(tubo.users_collection):
    c.objects.unlink(tubo)
col.objects.link(tubo)
tubo.data.materials.append(M_TUBO)

# anel prateado polido e tampa de aço escovado (perfil medido, topo levemente abaulado)
# (pontos extras perto das quinas: a lateral fica com normal reta e reflete o estúdio, não a tampa)
torno("MC_Anel", [(0, H_C - 2), (67.4, H_C - 2), (67.9, H_C - 1.5), (67.9, H_C - 1.2), (67.9, Zp(436) - 0.8),
                  (67.9, Zp(436) - 0.5), (67.4, Zp(436)), (0, Zp(436))], M_PRATA)
PERFIL_TAMPA = [(0, 435.5), (76, 435.4), (80.4, 434.2), (82.3, 433), (82.8, 431), (83.1, 400), (83.2, 330), (83.0, 282),
                (82.8, 262), (82.7, 257), (82.5, 255), (82.0, 254), (81.1, 253), (79.3, 252), (76.9, 251), (74.2, 250),
                (70.5, 249), (65.7, 248), (59.9, 247), (51.8, 246), (42.8, 245), (29.9, 244), (15, 243.5), (0, 243.3)]
tampa = torno("MC_Tampa", [(r, Zp(y)) for r, y in PERFIL_TAMPA], M_ACO)
# aço escovado: riscos verticais finos (mapa de relevo) enrolados em volta da tampa
for n_ in [n_ for n_ in M_ACO.node_tree.nodes if n_.type in ("TEX_IMAGE", "NORMAL_MAP")]:
    M_ACO.node_tree.nodes.remove(n_)
ie = bpy.data.images.load(os.path.join(PASTA, "texturas", "mc_escovado_normal.png"), check_existing=True)
ie.reload(); ie.colorspace_settings.name = "Non-Color"
te = M_ACO.node_tree.nodes.new("ShaderNodeTexImage"); te.image = ie
nm_ = M_ACO.node_tree.nodes.new("ShaderNodeNormalMap"); nm_.inputs["Strength"].default_value = 0.8
M_ACO.node_tree.links.new(te.outputs["Color"], nm_.inputs["Color"])
M_ACO.node_tree.links.new(nm_.outputs["Normal"], bsdf(M_ACO).inputs["Normal"])
# escovado: reflexo anisotrópico (espalha o brilho ao longo do eixo, como os riscos verticais da foto)
p_aco = bsdf(M_ACO)
p_aco.inputs["Anisotropic"].default_value = float(G.get("MC_ANISO", 0.6))   # v2: riscos menos marcados, como o escovado suave da foto
p_aco.inputs["Anisotropic Rotation"].default_value = 0.25   # 90°: espalha ao longo do eixo (vertical)
for n_ in [n_ for n_ in M_ACO.node_tree.nodes if n_.type == "TANGENT"]:
    M_ACO.node_tree.nodes.remove(n_)
tg = M_ACO.node_tree.nodes.new("ShaderNodeTangent")
tg.direction_type = "RADIAL"
tg.axis = "Z"
M_ACO.node_tree.links.new(tg.outputs["Tangent"], p_aco.inputs["Tangent"])
uvt = tampa.data.uv_layers.new(name="UVMap")
for poly in tampa.data.polygons:
    vs = [tampa.data.vertices[tampa.data.loops[li].vertex_index].co for li in poly.loop_indices]
    us = [(math.atan2(v.y, v.x) / (2 * math.pi)) % 1.0 for v in vs]
    if max(us) - min(us) > 0.5:
        us = [u + 1.0 if u < 0.5 else u for u in us]
    for li, u, v in zip(poly.loop_indices, us, vs):
        uvt.data[li].uv = (u * 3, v.z / (Zp(243.3) * S))

# rótulo em volta inteira (u = 0,5 na frente, -Y), y=497,4 a 740,7 da foto (plano do eixo)
R_R = 126.6
N = 160
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")
z0, z1 = Zp(740.7) * S, Zp(497.4) * S
cols = []
for k in range(N + 1):
    u = k / N
    a = 2 * math.pi * (u - 0.5) - math.pi / 2             # u = 0,5 -> ângulo -90° (frente)
    x, y = R_R * S * math.cos(a), R_R * S * math.sin(a)
    cols.append((bm.verts.new((x, y, z0)), bm.verts.new((x, y, z1)), u))
for (a0, a1, u0), (b0, b1, u1) in zip(cols, cols[1:]):
    f = bm.faces.new([a0, b0, b1, a1])
    for loop, (uu, vv) in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
        loop[uv].uv = (uu, vv)
me = bpy.data.meshes.new("MC_Rotulo")
bm.to_mesh(me)
bm.free()
rot = bpy.data.objects.new("MC_Rotulo", me)
col.objects.link(rot)
for p in me.polygons:
    p.use_smooth = True
me.materials.append(M_ROTULO)

print("ok:", len(col.objects), "objetos | altura", round(Zp(243.3) * S, 4), "| diâmetro", round(2 * 126.2 * S, 4))
