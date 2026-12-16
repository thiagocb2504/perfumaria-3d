"""Sospiro Vibrato (Eau de Parfum 100 ml) — modelo para estudo.

Referência: sos_1.png (foto de produto da marca via loja Venba; site oficial da Sospiro não encontrado), 1040 x 1040,
frasco de frente, centro x=528,5. Contorno medido pelo lado esquerdo com subpixel (fundo cinza 248).
  corpo de vidro revestido de veludo verde (flocado): ombros arredondados de y 342 (93,5) até a largura máxima 220,2
  (y 482-490), afinando em linha reta até 159 (y 1000), base arredondada até y 1036,5
  medalhão oval dourado na frente: x 374-674, y 494-718 (gravações + "VIBRATO" em verde, projetados da foto)
  tampa dourada polida: base "SOSPIRO" (raio 93,6 em y 342) abrindo para cima até os dois chifres (raio ~131 em y 66-78);
  borda de cima recortada: chifres nas laterais (y 66), frente e trás descem até y 150 (perfil |cos|^1,6);
  cúpula dourada por dentro (topo em y 117)
Profundidade: sem vista lateral -> 0,72 da largura (a revisar). Escala: altura ~15,5 cm (caixa 18,8 x 9,2 x 9,9 cm e
peso de ~500 g com caixa) -> 1 px = 0,1596 mm — estimativa.

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\sospiro_vibrato.py", encoding="utf-8").read())
Eixos: Z para cima, frente virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os
from mathutils import Vector

NOME = "Sospiro_Vibrato"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
G = globals()
S = 1.596e-4
CX, Y_FUNDO = 528.5, 1036.5
PROF = float(G.get("SOS_PROF", 0.72))
N_SE = float(G.get("SOS_SUPERELIPSE", 3.0))          # seção do corpo: superelipse (cantos arredondados)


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


def mat(name, color, metal=0.0, rough=0.5, spec=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type in ("TEX_IMAGE", "SEPARATE_COLOR", "NORMAL_MAP")]:
        nt.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def textura(m, arquivo, entrada="Base Color", cor=True):
    im = bpy.data.images.load(os.path.join(PASTA, "texturas", arquivo), check_existing=True)
    im.reload()
    if not cor:
        im.colorspace_settings.name = "Non-Color"
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"
    if entrada:
        m.node_tree.links.new(t.outputs["Color"], bsdf(m).inputs[entrada])
    return t


# veludo: base verde-escura + brilho de borda (sheen), como o flocado da foto (centro escuro, silhueta clara)
M_VELUDO = mat("SOS_Veludo", tuple(G.get("SOS_VERDE", (0.0011, 0.013, 0.010))), 0, 0.9, spec=0.0)
pv = bsdf(M_VELUDO)
pv.inputs["Sheen Weight"].default_value = float(G.get("SOS_SHEEN", 1.0))
pv.inputs["Sheen Roughness"].default_value = float(G.get("SOS_SHEEN_RUG", 0.45))
pv.inputs["Sheen Tint"].default_value = (*tuple(G.get("SOS_SHEEN_COR", (0.02, 0.58, 0.48))), 1)
M_OURO = mat("SOS_OuroTampa", (1, 0.8, 0.5), 1, float(G.get("SOS_RUG_OURO", 0.28)))
textura(M_OURO, "sos_tampa_cor.png")
M_PLACA = mat("SOS_Placa", (1, 0.8, 0.5), 1, 0.12)
textura(M_PLACA, "sos_placa_cor.png")
t_mr = textura(M_PLACA, "sos_placa_mr.png", None, cor=False)
sep = M_PLACA.node_tree.nodes.new("ShaderNodeSeparateColor")
M_PLACA.node_tree.links.new(t_mr.outputs["Color"], sep.inputs["Color"])
M_PLACA.node_tree.links.new(sep.outputs["Green"], bsdf(M_PLACA).inputs["Roughness"])
M_PLACA.node_tree.links.new(sep.outputs["Blue"], bsdf(M_PLACA).inputs["Metallic"])


def objeto(nome, bm, m, suave=True):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    col.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = suave
    me.materials.append(m)
    return ob


def superelipse(a, b, n, seg=96):
    pts = []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        c, s = math.cos(t), math.sin(t)
        pts.append((a * math.copysign(abs(c) ** (2 / n), c), b * math.copysign(abs(s) ** (2 / n), s)))
    return pts


# ---------- corpo ----------
PERFIL = [(342, 93.5), (344, 98.4), (346, 109.7), (348, 115.8), (350, 121.1), (352, 125.4), (354, 131.2), (356, 135.5),
          (358, 140.0), (360, 143.9), (362, 147.6), (370, 160.3), (378, 170.8), (386, 179.2), (394, 186.8), (402, 193.1),
          (410, 198.6), (418, 203.4), (426, 207.4), (434, 210.8), (442, 213.4), (450, 216.1), (458, 217.6), (466, 219.1),
          (474, 220.1), (482, 220.2), (490, 220.2), (498, 220.0), (525, 217.4), (550, 215.1), (575, 212.3), (600, 209.7),
          (625, 207.1), (650, 204.3), (675, 201.3), (700, 198.5), (725, 195.8), (750, 192.9), (775, 189.6), (800, 186.2),
          (825, 183.3), (850, 180.2), (875, 176.9), (900, 173.8), (925, 170.1), (950, 166.5), (975, 162.9), (1000, 159.1),
          (1003, 158.7), (1006, 157.9), (1009, 157.0), (1012, 156.0), (1015, 154.4), (1018, 152.4), (1021, 150.2),
          (1024, 147.0), (1027, 143.0), (1030, 136.6), (1033, 126.7), (1036, 78.8)]
W_MAX = 220.2


def meia_prof(w):
    # profundidade proporcional à largura nos ombros/base (arredonda nas duas direções), constante no resto
    return PROF * W_MAX * min(1.0, w / 190.0)


bm = bmesh.new()
aneis = []
for y, w in reversed(PERFIL):
    aneis.append([bm.verts.new((x * S, yy * S, Zp(y) * S)) for x, yy in superelipse(w, meia_prof(w), N_SE)])
n = len(aneis[0])
for a0, a1 in zip(aneis, aneis[1:]):
    for i in range(n):
        bm.faces.new([a0[i], a0[(i + 1) % n], a1[(i + 1) % n], a1[i]])
c_b = bm.verts.new((0, 0, Zp(1036.5) * S))
for i in range(n):
    bm.faces.new([aneis[0][(i + 1) % n], aneis[0][i], c_b])
c_t = bm.verts.new((0, 0, Zp(338) * S))
for i in range(n):
    bm.faces.new([aneis[-1][i], aneis[-1][(i + 1) % n], c_t])
corpo = objeto("SOS_Corpo", bm, M_VELUDO)


def frente_corpo(x, y):
    """profundidade (px, negativa) da superfície da frente do corpo no ponto (x, y) da foto."""
    w = None
    for (y0, w0), (y1, w1) in zip(PERFIL, PERFIL[1:]):
        if y0 <= y <= y1:
            w = w0 + (w1 - w0) * (y - y0) / (y1 - y0)
            break
    w = w or W_MAX
    d = meia_prof(w)
    u = min(0.999, abs(x) / w)
    return -d * (1 - u ** N_SE) ** (1 / N_SE)


# ---------- medalhão oval (segue a curva da frente, saliente ~3 px, borda chanfrada) ----------
PX0, PY0, PX1, PY1 = 370, 490, 678, 722
pc_x, pc_y, ra, rb = 524 - CX, 606, 150.0, 112.0
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
NR, NA = 14, 96
grade = []
for j in range(NR + 1):
    t = j / NR
    anel = []
    for i in range(NA):
        a_ = 2 * math.pi * i / NA
        x = pc_x + ra * t * math.cos(a_)
        y = pc_y - rb * t * math.sin(a_)
        alt = 3.0 if t < 0.94 else 3.0 * (1 - (t - 0.94) / 0.06) + 0.3
        prof = frente_corpo(x, y) - alt
        anel.append(bm.verts.new((x * S, prof * S, Zp(y) * S)))
    grade.append(anel)
for j in range(NR):
    for i in range(NA):
        f = bm.faces.new([grade[j][i], grade[j][(i + 1) % NA], grade[j + 1][(i + 1) % NA], grade[j + 1][i]])
centro = bm.verts.new(((pc_x) * S, (frente_corpo(pc_x, pc_y) - 3.0) * S, Zp(pc_y) * S))
for i in range(NA):
    bm.faces.new([centro, grade[0][(i + 1) % NA], grade[0][i]])
bm.normal_update()
for f in bm.faces:
    if f.normal.y > 0:
        f.normal_flip()
for f in bm.faces:
    for lp in f.loops:
        x, z = lp.vert.co.x / S + CX, Y_FUNDO - lp.vert.co.z / S
        lp[uvl].uv = ((x - PX0) / (PX1 - PX0), (PY1 - z) / (PY1 - PY0))
objeto("SOS_Medalhao", bm, M_PLACA)

# ---------- tampa: casca dourada que abre para cima, borda recortada com dois chifres; cúpula por dentro ----------
PERFIL_T = [(342, 93.6), (330, 93.8), (318, 93.6), (306, 94.2), (294, 95.5), (282, 98.7), (270, 101.2), (258, 103.8),
            (246, 106.7), (234, 109.3), (222, 111.9), (210, 114.4), (198, 116.8), (186, 118.6), (174, 120.9), (162, 122.5),
            (150, 124.2), (138, 125.5), (126, 127.2), (114, 128.7), (102, 129.5), (90, 130.4), (78, 131.1), (66, 131.6)]


def raio_t(y):
    for (y0, r0), (y1, r1) in zip(PERFIL_T, PERFIL_T[1:]):
        if y1 <= y <= y0:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return PERFIL_T[-1][1] if y < 66 else PERFIL_T[0][1]


def topo_t(phi):
    return 66 + 84 * abs(math.cos(phi)) ** float(G.get("SOS_EXP_CHIFRE", 1.6))


TX0, TY0, TX1, TY1 = 380, 60, 680, 348
SEG, ESP = 160, 6.0
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
cols = []
for i in range(SEG):
    phi = 2 * math.pi * i / SEG
    yt = topo_t(phi)
    s_, c_ = math.sin(phi), -math.cos(phi)
    pts = []
    for k in range(16):                              # parede de fora, de baixo (y 342) até a borda
        y = 342 + (yt + 2 - 342) * k / 15
        pts.append((raio_t(y), y))
    r_top = raio_t(yt)
    pts += [(r_top - 1.5, yt), (r_top - ESP + 1.5, yt)]
    for k in range(8):                               # parede de dentro, descendo
        y = yt + 2 + (230 - yt - 2) * k / 7
        pts.append((raio_t(y) - ESP, y))
    cols.append([bm.verts.new((r * s_ * S, r * c_ * S, Zp(y) * S)) for r, y in pts])
m_ = len(cols[0])
for c0, c1 in zip(cols, cols[1:] + cols[:1]):
    for j in range(m_ - 1):
        bm.faces.new([c0[j], c1[j], c1[j + 1], c0[j + 1]])
cb = bm.verts.new((0, 0, Zp(342) * S))
for c0, c1 in zip(cols, cols[1:] + cols[:1]):
    bm.faces.new([c1[0], c0[0], cb])
bm.normal_update()
for f in bm.faces:                                   # projeção de frente do recorte da foto (atrás espelhada)
    lado = 1 if f.normal.y <= 0 else -1
    for lp in f.loops:
        x, y = lado * lp.vert.co.x / S + CX, Y_FUNDO - lp.vert.co.z / S
        lp[uvl].uv = ((x - TX0) / (TX1 - TX0), (TY1 - y) / (TY1 - TY0))
objeto("SOS_Tampa", bm, M_OURO)
# cúpula por dentro (topo em y 117)
bpy.ops.mesh.primitive_uv_sphere_add(radius=58 * S, location=(0, 0, Zp(175) * S), segments=48, ring_count=24)
cup = bpy.context.active_object; cup.name = "SOS_Cupula"
for c in list(cup.users_collection): c.objects.unlink(cup)
col.objects.link(cup); cup.data.materials.append(M_OURO)
for p in cup.data.polygons: p.use_smooth = True
uvc = cup.data.uv_layers[0].data if cup.data.uv_layers else cup.data.uv_layers.new(name="UVMap").data
for poly in cup.data.polygons:
    for li in poly.loop_indices:
        v = cup.data.vertices[cup.data.loops[li].vertex_index].co
        x, y = v.x / S + CX, Y_FUNDO - (v.z + cup.location.z) / S
        uvc[li].uv = ((x - TX0) / (TX1 - TX0), (TY1 - y) / (TY1 - TY0))

print("ok:", len(col.objects), "objetos | altura", round(Zp(66) * S, 4), "| largura", round(2 * W_MAX * S, 4), "| profundidade", round(2 * PROF * W_MAX * S, 4))
