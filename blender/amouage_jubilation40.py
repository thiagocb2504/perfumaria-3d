"""Amouage Jubilation 40 Man (100 ml) — modelo para estudo (versão 2).

Referência: foto oficial do produto em amouage.com (JUBILATION40.jpg, 1920 x 1824).
Todas as medidas de frente vêm do contorno extraído dessa foto, pixel a pixel.
Escala: altura total de 13,5 cm = 1028 px da foto (y 370 a 1398).
Espessura do corpo (3 cm): calculada pelo volume de 100 ml + foto oficial em 3/4.
Texto, medalha da coroa e miolo do sol: adesivos recortados da própria foto (blender/texturas).

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\amouage_jubilation40.py", encoding="utf-8").read())
Eixos: Z para cima, frente do frasco virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os
from mathutils import Vector

NOME = "Amouage_Jubilation40"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
S = 0.135 / 1028          # metros por pixel da foto
Y_BASE, CX = 1398, 1002.5  # linha do fundo do frasco e coluna do centro, na foto


def Z(y):
    """Converte a linha y da foto em altura (m) a partir do fundo do frasco."""
    return (Y_BASE - y) * S


def X(x):
    return (x - CX) * S


# ---------- coleção limpa ----------
col = bpy.data.collections.get(NOME)
if col:
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    col = bpy.data.collections.new(NOME)
    bpy.context.scene.collection.children.link(col)
o = bpy.data.objects.get("Cube")
if o:
    bpy.data.objects.remove(o, do_unlink=True)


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
    return m


def mat_imagem(name, arquivo, metal=0.0, rough=0.5, cor_da_imagem=True):
    """Material de adesivo: cor e transparência vêm do PNG."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type == "TEX_IMAGE"]:
        nt.nodes.remove(n)
    p = bsdf(m)
    img = bpy.data.images.load(os.path.join(PASTA, "texturas", arquivo), check_existing=True)
    img.reload()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    if cor_da_imagem:
        nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], p.inputs["Alpha"])
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    try:
        m.surface_render_method = "BLENDED"
    except AttributeError:
        pass
    return m


M_VIDRO = mat("J40_Vidro", (1.0, 0.86, 0.62), 0, 0.03, 1.0)  # vidro com tom âmbar, como na foto
try:
    M_VIDRO.use_raytrace_refraction = True
except AttributeError:
    pass
M_CETIM = mat("J40_OuroCetim", (0.62, 0.44, 0.20), 0.9, 0.30)   # v2: cetim mais dourado e com brilho nas bordas, como a foto
M_OURO = mat("J40_OuroPolido", (0.88, 0.64, 0.30), 1, 0.10)   # v2: ouro mais fundo
M_SAFIRA = mat("J40_Safira", (0.005, 0.012, 0.12), 0, 0.04)
M_TEXTO = mat_imagem("J40_Texto", "j40_texto.png", 0, 0.6, cor_da_imagem=False)
bsdf(M_TEXTO).inputs["Base Color"].default_value = (0.006, 0.005, 0.004, 1)
bsdf(M_TEXTO).inputs["Roughness"].default_value = 1.0
bsdf(M_TEXTO).inputs["Specular IOR Level"].default_value = 0.0  # tinta preta fosca, sem reflexo
M_MEDALHA = mat_imagem("J40_MedalhaGravura", "j40_medalha.png", 0.3, 0.35)
M_SOL = mat_imagem("J40_SolGravura", "j40_sol.png", 0.3, 0.35)


# ---------- ajudantes ----------
def link(ob, m=None, smooth=True):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    col.objects.link(ob)
    if smooth and ob.type == "MESH":
        for p in ob.data.polygons:
            p.use_smooth = True
    if m:
        ob.data.materials.clear()
        ob.data.materials.append(m)
    return ob


def bevel(ob, w, ang=40, seg=5):
    b = ob.modifiers.new("Bevel", "BEVEL")
    b.width, b.segments = w, seg
    b.limit_method, b.angle_limit = "ANGLE", math.radians(ang)


def prisma_arredondado(name, w, d, h, r, z0=0.0, seg=8, nz=1):
    bm = bmesh.new()
    pts, cx, cy = [], w / 2 - r, d / 2 - r
    for sx, sy, a0 in [(1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)]:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((sx * cx + r * math.cos(a), sy * cy + r * math.sin(a)))
    n = len(pts)
    aneis = [[bm.verts.new((x, y, z0 + h * k / nz)) for x, y in pts] for k in range(nz + 1)]
    for a0, a1 in zip(aneis, aneis[1:]):
        for i in range(n):
            bm.faces.new([a0[i], a0[(i + 1) % n], a1[(i + 1) % n], a1[i]])
    bm.faces.new(list(reversed(aneis[0])))
    bm.faces.new(aneis[-1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def loft(name, secoes, n=64):
    """secoes = [(z, meia_largura, meia_profundidade, expoente)] de baixo para cima."""
    bm = bmesh.new()
    rings = []
    for z, a, b, e in secoes:
        ring = []
        for i in range(n):
            t = 2 * math.pi * i / n
            c, s = math.cos(t), math.sin(t)
            ring.append(bm.verts.new((a * math.copysign(abs(c) ** (2 / e), c),
                                      b * math.copysign(abs(s) ** (2 / e), s), z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new([r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]])
    bm.faces.new(list(reversed(rings[0])))
    topo = bm.verts.new((0, 0, secoes[-1][0] + 0.2 * S))
    for i in range(n):
        bm.faces.new([rings[-1][i], rings[-1][(i + 1) % n], topo])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def cilindro(name, r, h, loc, rot=(0, 0, 0), verts=48, m=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object
    ob.name = name
    return link(ob, m)


def esfera(name, r, loc, scale=(1, 1, 1), m=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    return link(ob, m)


def toro(name, R, r, loc, frente=False, m=None):
    rot = (math.radians(90), 0, 0) if frente else (0, 0, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=64, minor_segments=12)
    ob = bpy.context.active_object
    ob.name = name
    return link(ob, m)


def adesivo(name, largura, altura, loc, m):
    """Plano com UV virado para a frente (-Y), sem espelhar a imagem."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(math.radians(90), 0, 0))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (largura, altura, 1)
    return link(ob, m, smooth=False)


def haste(name, a, b, r, m):
    """Cilindro fino ligando os pontos a e b."""
    a, b = Vector(a), Vector(b)
    ob = cilindro(name, r, (b - a).length, (a + b) / 2, verts=12, m=m)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(b - a)
    return ob


# ---------- corpo ----------
W = 529 * S                  # largura medida
D = 0.030                    # espessura (volume de 100 ml + foto em 3/4)
H = Z(650)                   # topo do ombro
FRENTE = -D / 2
VIDRO_LADO = 0.0028          # moldura de vidro transparente nas laterais
BASE = 0.0095                # fundo de vidro grosso

corpo = link(prisma_arredondado("J40_Corpo", W, D, H, 0.006), M_VIDRO)
bevel(corpo, 0.005)
interno = link(prisma_arredondado("J40_Revestimento", W - 2 * VIDRO_LADO, D - 2 * VIDRO_LADO,
                                  H - BASE - 0.0035, 0.004, BASE, nz=24), M_CETIM)
bevel(interno, 0.003)

# Degradê do dourado, medido na foto oficial (fator de brilho por altura relativa 0 = fundo, 1 = topo)
DEGRADE = [(0.0, 0.42), (0.15, 0.47), (0.55, 0.83), (0.90, 0.62), (1.0, 0.56)]
COR_BASE = (0.42, 0.25, 0.07)  # cor anterior; os fatores já incluem o ajuste de brilho medido


def fator(h):
    for (h0, f0), (h1, f1) in zip(DEGRADE, DEGRADE[1:]):
        if h <= h1:
            t = (h - h0) / (h1 - h0)
            t = t * t * (3 - 2 * t)
            return f0 + (f1 - f0) * t
    return DEGRADE[-1][1]


me = interno.data
attr = me.color_attributes.new("Cor", "FLOAT_COLOR", "POINT")
z_min, z_max = BASE, H - 0.0035
for i, v in enumerate(me.vertices):
    f = fator((v.co.z - z_min) / (z_max - z_min))
    attr.data[i].color = (COR_BASE[0] * f, COR_BASE[1] * f, COR_BASE[2] * f, 1.0)
me.color_attributes.active_color = attr
nt = M_CETIM.node_tree
for n in [n for n in nt.nodes if n.type == "VERTEX_COLOR"]:
    nt.nodes.remove(n)
no_cor = nt.nodes.new("ShaderNodeVertexColor")
no_cor.layer_name = "Cor"
nt.links.new(no_cor.outputs["Color"], bsdf(M_CETIM).inputs["Base Color"])

# ---------- gargalo ----------
cilindro("J40_Gargalo", 91 * S, Z(620) - H, (0, 0, (H + Z(620)) / 2), m=M_OURO)

# ---------- tampa (perfil medido na foto, a cada 3 px) ----------
PERFIL = [  # (y da foto, meia-largura em px)
    (619, 100.5), (616, 101.5), (613, 99.5), (610, 102.5), (607, 102.5), (604, 100.0), (601, 102.5),
    (595, 102.5), (586, 102.5), (577, 103.5), (568, 103.5), (559, 103.5), (550, 103.5), (541, 104.5),
    (535, 104.5), (529, 105.5), (526, 106.5), (523, 107.5), (520, 108.5), (517, 110.5), (514, 113.5),
    (511, 116.5), (508, 121.5), (505, 125.5), (502, 130.5), (499, 136.5), (496, 142.5), (493, 148.5),
    (490, 155.5), (487, 164.5), (484, 174.5), (481, 179.5), (478, 180.5), (472, 182.5), (466, 184.5),
    (460, 186.5), (454, 188.5), (448, 190.5), (442, 192.5), (436, 194.5), (430, 196.5), (424, 197.5),
    (421, 197.5), (418, 193.5), (415, 186.5), (412, 180.5), (409, 173.5), (406, 165.5), (403, 158.5),
    (400, 149.5), (397, 141.5), (394, 133.5), (391, 123.5), (388, 113.5), (385, 100.5), (382, 81.5),
    (379, 66.5), (376, 46.5), (373, 40.5), (370, 25.5),
]


def suave(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


HD_TOPO = 108  # meia-profundidade das asas, em px (estimada)
secoes = []
for y, hw in PERFIL:
    if y >= 530:                                  # haste redonda
        hd, e = hw, 2.0
    elif y >= 421:                                # curva + asas
        k = suave((530 - y) / (530 - 421))
        hd, e = 104.5 + (HD_TOPO - 104.5) * k, 2.0 + 0.8 * k
    else:                                         # topo arqueado
        hd, e = HD_TOPO * (hw / 197.5) ** 0.4, 2.8
    secoes.append((Z(y), hw * S, hd * S, e))
link(loft("J40_Tampa", secoes, n=96), M_OURO)

# safira com aro dourado
z_gema = Z(445)
k = suave((530 - 445) / (530 - 421))
y_gema = -(104.5 + (HD_TOPO - 104.5) * k) * S
esfera("J40_Safira", 18 * S, (0, y_gema - 0.0006, z_gema), (1, 0.5, 1), M_SAFIRA)
toro("J40_SafiraAro", 21 * S, 4 * S, (0, y_gema - 0.0004, z_gema), frente=True, m=M_OURO)

# ---------- medalha da coroa (adesivo da foto) ----------
mx, mz, mr = X(998), Z(740), 49 * S
cilindro("J40_Medalha", mr, 0.0012, (mx, FRENTE - 0.0008, mz), (math.radians(90), 0, 0), m=M_OURO)
adesivo("J40_MedalhaGravura", 2 * mr, 2 * mr, (mx, FRENTE - 0.00142, mz), M_MEDALHA)
# borla: duas barrinhas com anel
for i, (x0, x1) in enumerate([(990, 985), (1008, 1012)]):
    topo = (X(x0), FRENTE - 0.0010, Z(792))
    pe = (X(x1), FRENTE - 0.0010, Z(858))
    haste(f"J40_Borla{i}", topo, pe, 8 * S, M_OURO)
    esfera(f"J40_BorlaPonta{i}", 9 * S, pe, (1, 1, 0.6), M_OURO)
cilindro("J40_BorlaAnel", 14 * S, 10 * S, (mx, FRENTE - 0.0010, Z(793)), m=M_OURO)
# cordão: volta no gargalo e desce em V até a medalha
toro("J40_CordaoAro", 96 * S, 3 * S, (0, 0, H + 0.0008), m=M_OURO)
topo_med = (mx, FRENTE - 0.0009, mz + mr)
for lado in (-1, 1):
    haste(f"J40_Cordao{lado}", (lado * 70 * S, -70 * S, H + 0.0008), topo_med, 3 * S, M_OURO)

# ---------- sol (miolo = adesivo da foto, raios em relevo) ----------
sx, sz, sr = X(1005), Z(1020), 74 * S
cilindro("J40_SolDisco", sr + 2 * S, 0.0012, (sx, FRENTE - 0.0006, sz), (math.radians(90), 0, 0), m=M_OURO)
adesivo("J40_SolGravura", 2 * sr, 2 * sr, (sx, FRENTE - 0.00122, sz), M_SOL)
for i in range(12):
    a = math.pi / 2 + 2 * math.pi * i / 12
    ca, sa = math.cos(a), math.sin(a)
    r0, r1 = 74 * S, 92 * S
    bpy.ops.mesh.primitive_cone_add(radius1=9 * S, radius2=3 * S, depth=r1 - r0, vertices=12,
                                    location=(sx + (r0 + r1) / 2 * ca, FRENTE - 0.0006, sz + (r0 + r1) / 2 * sa),
                                    rotation=(0, math.pi / 2 - a, 0))
    ob = link(bpy.context.active_object, M_OURO)
    ob.name, ob.scale = f"J40_SolRaio{i}", (1, 0.5, 1)
    # ponta em seta: bolinha + pontinha
    esfera(f"J40_SolBola{i}", 7 * S, (sx + 94 * S * ca, FRENTE - 0.0007, sz + 94 * S * sa), (1, 0.6, 1), M_OURO)
    bpy.ops.mesh.primitive_cone_add(radius1=6 * S, radius2=0.2 * S, depth=10 * S, vertices=10,
                                    location=(sx + 104 * S * ca, FRENTE - 0.0006, sz + 104 * S * sa),
                                    rotation=(0, math.pi / 2 - a, 0))
    ob = link(bpy.context.active_object, M_OURO)
    ob.name, ob.scale = f"J40_SolSeta{i}", (1, 0.5, 1)
    # bolinha entre os raios
    b = a + math.pi / 12
    esfera(f"J40_SolEntre{i}", 4 * S, (sx + 80 * S * math.cos(b), FRENTE - 0.0006, sz + 80 * S * math.sin(b)),
           (1, 0.6, 1), M_OURO)

# ---------- texto (adesivo com a fonte original) ----------
adesivo("J40_Texto", 310 * S, 115 * S, (X(1005), FRENTE - 0.00005, Z(1192.5)), M_TEXTO)

print("ok:", len(col.objects), "objetos | corpo", round(W, 4), "x", D, "x", round(H, 4),
      "| altura total", round(Z(370), 4))
