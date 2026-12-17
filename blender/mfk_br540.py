"""Maison Francis Kurkdjian Baccarat Rouge 540 (Eau de Parfum 70 ml) — modelo para estudo.

Referências oficiais (franciskurkdjian.com):
  mfk_br540_1.png frente (2000 x 2000, fundo transparente) — contorno medido linha a linha (alfa > 128), centro x=998
  vista de cima e vista 3/4 (só vistas no navegador): tampa quadrada com monograma MFK em relevo, gola dourada
  quase redonda, ombro em pirâmide baixa, quinas verticais chanfradas; profundidade/largura ~0,85
  (medida na 3/4 pelo rótulo: giro de 20,7°, e pela tampa quadrada).
Medidas (px da foto de frente):
  tampa: 390 px de largura, y 582-808, cantos verticais arredondados (~31 px), aresta do topo ~4 px
  gola dourada polida: 345 px, y 810-948, quadrado bem arredondado (raio ~123 px de 172)
  corpo de vidro: 716 x ~608 px, chanfro vertical 26 px; ombro de y 1040 (largura total) a 948 (178 px de meia-largura);
  base chanfrada de y 1694 (largura total) a 1766 (recuo 94 px)
  parede de vidro ~40 px (faixa clara de ~45 px na borda da foto); fundo grosso (~78 px)
Escala pelo volume interno (70 ml + ar) e pelo peso: 1 px = 0,075 mm (altura ~8,9 cm, largura ~5,4 cm) — estimativa.

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\mfk_br540.py", encoding="utf-8").read())
Eixos: Z para cima, frente (rótulo) virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os

NOME = "MFK_BaccaratRouge540"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
G = globals()
S = 7.5e-5
CX, Y_FUNDO = 998.0, 1766.0
HX, HY, CH = 358.0, 304.0, 26.0          # meia-largura, meia-profundidade, chanfro das quinas verticais


def Zp(y):
    return Y_FUNDO - y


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
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type in ("TEX_IMAGE", "NORMAL_MAP", "SEPARATE_COLOR", "VOLUME_ABSORPTION",
                                                 "ATTRIBUTE", "MAP_RANGE", "UVMAP")]:
        nt.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Transmission Weight"].default_value = trans
    p.inputs["IOR"].default_value = ior
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def absorcao(m, cor, densidade):
    nt = m.node_tree
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*cor, 1)
    va.inputs["Density"].default_value = densidade
    nt.links.new(va.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Volume"])


def imagem(nome, cor=True):
    im = bpy.data.images.load(os.path.join(PASTA, "texturas", nome), check_existing=True)
    im.reload()
    if not cor:
        im.colorspace_settings.name = "Non-Color"
    return im


# ---------- materiais ----------
# vidro incolor: IOR pelo atributo de face "interno" (1,5 por fora; 1,0 na parede da cavidade, como no Crivelli)
M_VIDRO = mat("MFK_Vidro", (1, 1, 1), 0, 0.02, 1.0)
nt = M_VIDRO.node_tree
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = "interno"
mr_ = nt.nodes.new("ShaderNodeMapRange"); mr_.inputs["To Min"].default_value, mr_.inputs["To Max"].default_value = 1.5, 1.0
nt.links.new(at.outputs["Fac"], mr_.inputs["Value"]); nt.links.new(mr_.outputs["Result"], bsdf(M_VIDRO).inputs["IOR"])
# líquido âmbar-claro (creme na foto): absorção pela espessura
M_LIQ = mat("MFK_Liquido", (1, 1, 1), 0, 0.02, 1.0, ior=1.36 / 1.5)
absorcao(M_LIQ, tuple(G.get("MFK_ABS_LIQ", (0.99, 0.78, 0.07))), float(G.get("MFK_DENS_LIQ", 13)))
OURO = tuple(G.get("MFK_OURO", (0.80, 0.60, 0.27)))   # v2: ouro mais fundo, como a foto
M_TAMPA = mat("MFK_TampaOuro", OURO, 1, float(G.get("MFK_RUG_TAMPA", 0.22)))
M_GOLA = mat("MFK_GolaOuro", tuple(G.get("MFK_OURO_GOLA", (0.85, 0.62, 0.26))), 1, float(G.get("MFK_RUG_GOLA", 0.05)))   # gola polida: ouro mais saturado na foto
M_ROT = mat("MFK_Rotulo", (1, 1, 1), 0, 0.6, spec=float(G.get("MFK_SPEC_ROT", 0.0)))   # papel fosco: quase sem brilho branco
nt = M_ROT.node_tree
t_c = nt.nodes.new("ShaderNodeTexImage"); t_c.image = imagem("mfk_rotulo.png")
t_m = nt.nodes.new("ShaderNodeTexImage"); t_m.image = imagem("mfk_rotulo_mr.png", False)
sep = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(t_c.outputs["Color"], bsdf(M_ROT).inputs["Base Color"])
nt.links.new(t_m.outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Green"], bsdf(M_ROT).inputs["Roughness"])
nt.links.new(sep.outputs["Blue"], bsdf(M_ROT).inputs["Metallic"])
# monograma em relevo no topo da tampa
nt = M_TAMPA.node_tree
t_n = nt.nodes.new("ShaderNodeTexImage"); t_n.image = imagem("mfk_monograma_normal.png", False); t_n.extension = "EXTEND"
nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = float(G.get("MFK_RELEVO", 1.0))
nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"]); nt.links.new(nmap.outputs["Normal"], bsdf(M_TAMPA).inputs["Normal"])


def secao(hx, hy, c):
    """Retângulo com quinas chanfradas (8 vértices, sentido anti-horário visto de cima)."""
    return [(hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c), (-hx + c, -hy), (hx - c, -hy)]


def loft(bm, secoes, tampar=True):
    """secoes: [(y_foto, hx, hy, chanfro)] de baixo para cima -> casca fechada; devolve as faces."""
    aneis = [[bm.verts.new((x * S, y * S, Zp(yy) * S)) for x, y in secao(hx, hy, c)] for yy, hx, hy, c in secoes]
    faces = []
    for a0, a1 in zip(aneis, aneis[1:]):
        for i in range(8):
            faces.append(bm.faces.new([a0[i], a0[(i + 1) % 8], a1[(i + 1) % 8], a1[i]]))
    if tampar:
        faces.append(bm.faces.new(list(reversed(aneis[0]))))
        faces.append(bm.faces.new(aneis[-1]))
    return faces


def objeto(nome, bm, m, suave=False):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    col.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = suave
    me.materials.append(m)
    return ob


# ---------- corpo de vidro (casca com cavidade) ----------
CORPO = [(1766, HX - 94, HY - 94, CH * 0.74), (1694, HX, HY, CH), (1040, HX, HY, CH), (948, 178, 178, 13)]
PAREDE = float(G.get("MFK_PAREDE", 60))   # medido na foto de frente (y 1300): vidro incolor de 640 a ~700 px à esquerda, ~1282-1354 à direita
# cavidade com cantos ARREDONDADOS (na foto o fundo do líquido faz uma curva larga nos cantos e as quinas ficam de vidro maciço):
#   fundo do líquido em y 1652 (linha escura no centro) -> base maciça de ~114 px; raio do canto de baixo ~40 px
#   no topo o líquido acompanha o ombro por dentro e para logo abaixo da gola: anel de vidro maciço em y 954-968
Y_FUNDO_CAV, R_FUNDO, R_PLANTA = float(G.get("MFK_FUNDO_CAV", 1652)), float(G.get("MFK_R_FUNDO", 40)), float(G.get("MFK_R_PLANTA", 40))
HXW, HYW = HX - PAREDE, HY - PAREDE
CAV = []
for k in range(7):                                   # filete do fundo (de baixo para cima)
    a = math.radians(90 * k / 6)
    ins = R_FUNDO * (1 - math.sin(a))
    CAV.append((Y_FUNDO_CAV - R_FUNDO * (1 - math.cos(a)), HXW - ins, HYW - ins, max(2.0, R_PLANTA - ins)))
Y_OMBRO = 1040 + PAREDE * 0.6                        # começo do ombro por dentro (paralelo ao de fora)
for k in range(1, 5):                                # filete da parede para o ombro
    a = math.radians(90 * k / 4)
    CAV.append((Y_OMBRO - 18 * math.sin(a), HXW - 22 * (1 - math.cos(a)), HYW - 22 * (1 - math.cos(a)), R_PLANTA))
CAV += [(1012, 165, 165, 30), (992, 100, 100, 26), (980, 52, 52, 20), (970, 46, 46, 18), (966, 46, 46, 18)]


def cav(f):
    return [(y + (f if i == 0 else 0) - (f if i == len(CAV) - 1 else 0), hx + f, hy + f, c) for i, (y, hx, hy, c) in enumerate(CAV)]


def quad_secao(hx, hy, r, n=6):
    """Retângulo de cantos arredondados (4*(n+1) vértices, anti-horário visto de cima, começando no lado +X)."""
    pts = []
    for cx, cy, a0 in ((hx - r, -hy + r, -90), (hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def loft_arred(bm, secoes):
    aneis = [[bm.verts.new((x * S, y * S, Zp(yy) * S)) for x, y in quad_secao(hx, hy, r)] for yy, hx, hy, r in secoes]
    n = len(aneis[0])
    faces = []
    for a0, a1 in zip(aneis, aneis[1:]):
        for i in range(n):
            faces.append(bm.faces.new([a0[i], a0[(i + 1) % n], a1[(i + 1) % n], a1[i]]))
    faces.append(bm.faces.new(list(reversed(aneis[0]))))
    faces.append(bm.faces.new(aneis[-1]))
    return faces


bm = bmesh.new()
loft(bm, CORPO)
lay = bm.faces.layers.float.new("interno")
for f in loft_arred(bm, cav(0.6)):
    f.normal_flip()
    f[lay] = 1.0
corpo = objeto("MFK_Corpo", bm, M_VIDRO)
for p_ in corpo.data.polygons:                      # cavidade lisa (curvas), casca de fora com faces planas
    p_.use_smooth = p_.index >= 0 and corpo.data.attributes["interno"].data[p_.index].value > 0.5
corpo.visible_shadow = False
bv = corpo.modifiers.new("Arestas", "BEVEL")       # arestas de vidro levemente arredondadas (não cortantes)
bv.width, bv.segments, bv.limit_method, bv.angle_limit = float(G.get("MFK_BISEL", 7)) * S, 4, "ANGLE", math.radians(25)
bv.use_clamp_overlap = True
bv.harden_normals = False

# líquido: enche a cavidade
bm = bmesh.new()
loft_arred(bm, cav(0.0))
liq = objeto("MFK_Liquido", bm, M_LIQ, suave=True)
bv = liq.modifiers.new("Arestas", "BEVEL")
bv.width, bv.segments, bv.limit_method, bv.angle_limit = 2.0 * S, 2, "ANGLE", math.radians(25)


# ---------- gola e tampa (quadrados arredondados) ----------
def quad_arred(h, r, n=12):
    pts = []
    for cx, cy, a0 in ((h - r, -h + r, -90), (h - r, h - r, 0), (-h + r, h - r, 90), (-h + r, -h + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def prisma(nome, h, r, perfil, m, uv_topo=None):
    """perfil: [(y_foto, recuo)] de baixo para cima; recuo encolhe o quadrado (arredonda arestas)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    aneis = [[bm.verts.new((x * S, y * S, Zp(yy) * S)) for x, y in quad_arred(h - d, max(1.0, r - d))] for yy, d in perfil]
    n = len(aneis[0])
    for a0, a1 in zip(aneis, aneis[1:]):
        for i in range(n):
            bm.faces.new([a0[i], a0[(i + 1) % n], a1[(i + 1) % n], a1[i]])
    bm.faces.new(list(reversed(aneis[0])))
    topo = bm.faces.new(aneis[-1])
    for f in bm.faces:
        for lp in f.loops:
            lp[uvl].uv = (0.0, 0.0)                      # fora do monograma: canto plano da textura
    if uv_topo:
        for lp in topo.loops:
            x, y = lp.vert.co.x / S, lp.vert.co.y / S
            lp[uvl].uv = (0.5 + x / (2 * uv_topo), 0.5 + y / (2 * uv_topo))
    ob = objeto(nome, bm, m, suave=True)
    ob.data.polygons[-1].use_smooth = False
    ob.data.polygons[-2].use_smooth = False
    return ob


prisma("MFK_Gola", 172.5, float(G.get("MFK_R_GOLA", 123)), [(952, 2.5), (950.5, 0.8), (948.5, 0), (810, 0)], M_GOLA)
R_TAMPA = float(G.get("MFK_R_TAMPA", 31))
EMBLEMA = float(G.get("MFK_EMBLEMA", 0.36)) * 390 / 2 / (1 - 2 * 0.04)   # meia-largura do UV (a textura tem 4% de margem)
prisma("MFK_Tampa", 195, R_TAMPA, [(809, 5), (807.5, 2), (805, 0.4), (803, 0), (590, 0), (586.5, 1.0), (584, 2.8), (582.5, 5.0), (582, 6.5)], M_TAMPA, uv_topo=EMBLEMA)

# ---------- rótulo (face da frente, por fora do vidro) ----------
X0, X1, Y0, Y1 = 752 - CX, 1237 - CX, 1119, 1608
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
yv = -(HY + 0.4) * S
vs = [bm.verts.new((X0 * S, yv, Zp(Y1) * S)), bm.verts.new((X1 * S, yv, Zp(Y1) * S)),
      bm.verts.new((X1 * S, yv, Zp(Y0) * S)), bm.verts.new((X0 * S, yv, Zp(Y0) * S))]
f = bm.faces.new(vs)
for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
    lp[uvl].uv = uv
if f.normal.y > 0:
    f.normal_flip()
objeto("MFK_Rotulo", bm, M_ROT)

print("ok:", len(col.objects), "objetos | altura", round(Zp(582) * S, 4), "| largura", round(2 * HX * S, 4), "| profundidade", round(2 * HY * S, 4))
