"""Xerjoff Erba Pura (Eau de Parfum 100 ml) — modelo para estudo.

Referências oficiais (xerjoff.com): xj_1.png (galeria, frente, 1604 x 1604, fundo transparente, centro x=795) e
xj_angulo.jpg (dois frascos girados: facetas e tampa). Contorno medido pelo lado esquerdo (alfa, subpixel).
  corpo de vidro laqueado turquesa, seção OCTOGONAL (face da frente = metade da largura, medido nas arestas da foto),
  ombros de y 588 até a largura máxima 306,8 (y 840), afinando até 196 (y 1440), pezinho e base até y 1482
  placa dourada trapezoidal com "X" gravado (x 712-889 em cima, 738-870 embaixo, y 878-1150), "ERBA PURA" impresso
  tampa dourada: ponta facetada (y 128-320, quina para a frente), corpo cônico (raio 123 -> 102, y 320-496),
  faixa "XERJOFF" (raio 124, y 508-552) e anel (raio 116,5, y 556-586)
Escala: altura 13,62 cm (loja) -> 1 px = 0,1005 mm (largura ~6,2 cm). Profundidade: sem vista lateral -> 0,72 da largura.

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\xerjoff_erbapura.py", encoding="utf-8").read())
Eixos: Z para cima, frente virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os

NOME = "Xerjoff_ErbaPura"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
G = globals()
S = 1.005e-4
CX, Y_FUNDO = 795.0, 1482.0
PROF = float(G.get("XJ_PROF", 0.72))
FACE = 0.5                                            # meia-largura da face da frente / meia-largura total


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
    for n in [n for n in nt.nodes if n.type == "TEX_IMAGE"]:
        nt.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def textura(m, arquivo):
    im = bpy.data.images.load(os.path.join(PASTA, "texturas", arquivo), check_existing=True)
    im.reload()
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"
    m.node_tree.links.new(t.outputs["Color"], bsdf(m).inputs["Base Color"])


M_LACA = mat("XJ_LacaTurquesa", (1, 1, 1), 0, float(G.get("XJ_RUG", 0.12)), spec=float(G.get("XJ_SPEC", 0.4)))
textura(M_LACA, "xj_frente.png")
M_PLACA = mat("XJ_Placa", (1, 0.8, 0.5), 1, 0.15)
textura(M_PLACA, "xj_placa_cor.png")
M_TAMPA = mat("XJ_Tampa", (1, 0.8, 0.5), 1, float(G.get("XJ_RUG_OURO", 0.22)))
textura(M_TAMPA, "xj_tampa_cor.png")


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


def octogono(w, d, r=5.0, nc=3, frente=FACE):
    """seção octogonal (cantos levemente arredondados): face da frente/trás com meia-largura frente*w, diagonais e laterais."""
    f = frente * w
    c = min(w - f, d * 0.98)
    vs = [(f, -d), (w, -d + c), (w, d - c), (f, d), (-f, d), (-w, d - c), (-w, -d + c), (-f, -d)]
    pts = []
    n = len(vs)
    for i in range(n):
        p0, p1, p2 = vs[i - 1], vs[i], vs[(i + 1) % n]
        a = (p0[0] - p1[0], p0[1] - p1[1]); b = (p2[0] - p1[0], p2[1] - p1[1])
        la, lb = math.hypot(*a), math.hypot(*b)
        rr = min(r, la * 0.3, lb * 0.3)
        a1 = (p1[0] + a[0] / la * rr, p1[1] + a[1] / la * rr); b1 = (p1[0] + b[0] / lb * rr, p1[1] + b[1] / lb * rr)
        for k in range(nc + 1):                       # canto arredondado (Bézier quadrática pelo vértice)
            t = k / nc
            pts.append(((1 - t) ** 2 * a1[0] + 2 * (1 - t) * t * p1[0] + t * t * b1[0],
                        (1 - t) ** 2 * a1[1] + 2 * (1 - t) * t * p1[1] + t * t * b1[1]))
    return pts


# ---------- corpo ----------
PERFIL = [(588, 136.9), (590, 140.7), (592, 144.9), (594, 148.6), (596, 152.4), (598, 155.9), (600, 159.4), (610, 176.0),
          (620, 190.6), (630, 203.9), (640, 215.6), (650, 226.1), (660, 235.8), (670, 244.8), (680, 253.2), (690, 260.6),
          (700, 267.6), (710, 273.9), (720, 279.6), (750, 294.2), (780, 302.8), (810, 306.5), (840, 306.8), (870, 306.2),
          (900, 304.8), (930, 303.3), (960, 301.4), (990, 298.6), (1020, 295.3), (1050, 291.4), (1080, 287.1), (1110, 282.7),
          (1140, 278.1), (1170, 273.0), (1200, 267.4), (1230, 260.9), (1260, 254.1), (1290, 246.4), (1320, 237.5),
          (1350, 227.8), (1380, 217.8), (1410, 207.2), (1440, 196.2), (1446, 193.8), (1452, 189.9), (1458, 189.0),
          (1464, 186.0), (1467, 178.0), (1470, 168.0), (1473, 151.0), (1476, 127.0), (1479, 91.0)]
W_MAX = 306.8


def meia_prof(w):
    return PROF * W_MAX * min(1.0, w / 230.0)


FX0, FY0, FX1, FY1 = 595 - CX, 590, 995 - CX, 1485          # textura da frente (foto)
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
aneis = []
for y, w in reversed(PERFIL):
    aneis.append([bm.verts.new((x * S, yy * S, Zp(y) * S)) for x, yy in octogono(w, meia_prof(w))])
n = len(aneis[0])
for a0, a1 in zip(aneis, aneis[1:]):
    for i in range(n):
        bm.faces.new([a0[i], a0[(i + 1) % n], a1[(i + 1) % n], a1[i]])
cb = bm.verts.new((0, 0, 0))
for i in range(n):
    bm.faces.new([aneis[0][(i + 1) % n], aneis[0][i], cb])
ct = bm.verts.new((0, 0, Zp(582) * S))
for i in range(n):
    bm.faces.new([aneis[-1][i], aneis[-1][(i + 1) % n], ct])
bm.normal_update()
for f in bm.faces:
    frente = f.normal.y < -0.85
    for lp in f.loops:
        x, z = lp.vert.co.x / S, lp.vert.co.z / S
        lp[uvl].uv = ((x - FX0) / (FX1 - FX0), (FY1 - (Y_FUNDO - z)) / (FY1 - FY0)) if frente else (0.02, 0.98)
objeto("XJ_Corpo", bm, M_LACA)


def frente_em(y):
    """profundidade (px, negativa) da face da frente na altura y da foto."""
    for (y0, w0), (y1, w1) in zip(PERFIL, PERFIL[1:]):
        if y0 <= y <= y1:
            return -meia_prof(w0 + (w1 - w0) * (y - y0) / (y1 - y0))
    return -meia_prof(W_MAX)


# ---------- placa dourada (trapézio saliente, borda chanfrada) ----------
PX0, PY0, PX1, PY1 = 706, 872, 896, 1156
cantos = [(712, 878), (889, 878), (870, 1150), (738, 1150)]
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
ESP = 4.0
NL = 24
def borda_pt(t):
    """ponto no contorno do trapézio, t de 0 a 4."""
    i = int(t) % 4; u = t - int(t)
    a, b = cantos[i], cantos[(i + 1) % 4]
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
cx_p, cy_p = sum(c[0] for c in cantos) / 4, sum(c[1] for c in cantos) / 4
aneis = []
for esc, alt in ((1.0, 0.3), (0.985, ESP * 0.8), (0.97, ESP), (0.0, ESP)):
    anel = []
    for k in range(4 * NL):
        x, y = borda_pt(k / NL)
        x, y = cx_p + (x - cx_p) * esc, cy_p + (y - cy_p) * esc
        anel.append(bm.verts.new(((x - CX) * S, (frente_em(y) - alt) * S, Zp(y) * S)))
    aneis.append(anel)
m_ = len(aneis[0])
for a0, a1 in zip(aneis[:-2], aneis[1:-1]):
    for i in range(m_):
        bm.faces.new([a0[i], a0[(i + 1) % m_], a1[(i + 1) % m_], a1[i]])
bm.faces.new(aneis[2])                                    # topo plano da placa
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.normal_update()
for f in bm.faces:
    if f.normal.y > 0.3:
        f.normal_flip()
    for lp in f.loops:
        x, z = lp.vert.co.x / S + CX, Y_FUNDO - lp.vert.co.z / S
        lp[uvl].uv = ((x - PX0) / (PX1 - PX0), (PY1 - z) / (PY1 - PY0))
objeto("XJ_Placa", bm, M_PLACA)

# ---------- tampa ----------
TX0, TY0, TX1, TY1 = 665, 120, 930, 592
TAMPA = [(127.2, 4.0), (128, 7.5), (131, 13.5), (134, 17.0), (137, 19.5), (140, 21.5), (155, 29.9), (170, 38.5), (185, 46.8), (200, 55.2),
         (215, 63.5), (230, 72.3), (245, 81.2), (260, 90.6), (275, 100.9), (290, 111.6), (305, 120.0), (320, 123.1),
         (330, 122.7), (350, 121.7), (370, 120.3), (390, 118.5), (410, 116.6), (430, 113.7), (450, 110.1), (470, 106.1),
         (490, 101.9), (496, 101.7), (502, 109.4), (508, 116.5), (514, 121.5), (520, 123.4), (532, 123.8), (544, 123.9),
         (550, 123.3), (556, 118.6), (562, 115.1), (568, 116.5), (580, 116.7), (588, 116.7)]
SEG = 64
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
aneis = []
for y, r in TAMPA:
    if False:             # (a ponta é um cone liso na foto; a aresta da frente vem da textura projetada)
        pts = [(r * math.sin(2 * math.pi * k / 8), -r * math.cos(2 * math.pi * k / 8)) for k in range(8)]
        ring = []
        for k in range(SEG):
            t = k / SEG * 8
            i = int(t); u = t - i
            a, b = pts[i % 8], pts[(i + 1) % 8]
            ring.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    else:
        ring = [(r * math.sin(2 * math.pi * k / SEG), -r * math.cos(2 * math.pi * k / SEG)) for k in range(SEG)]
    dx = 8.0 * max(0.0, (320 - y) / (320 - 128)) ** 1.5 if y <= 320 else 0.0   # a ponta inclina para a direita (foto)
    aneis.append([bm.verts.new(((x + dx) * S, yy * S, Zp(y) * S)) for x, yy in ring])
topo = bm.verts.new((8.0 * S, 0, Zp(127) * S))
for i in range(SEG):
    bm.faces.new([topo, aneis[0][(i + 1) % SEG], aneis[0][i]])
for a0, a1 in zip(aneis, aneis[1:]):
    for i in range(SEG):
        bm.faces.new([a0[i], a0[(i + 1) % SEG], a1[(i + 1) % SEG], a1[i]])
bmesh.ops.reverse_faces(bm, faces=bm.faces[:])        # o perfil vai de cima para baixo: normais para fora
bm.normal_update()
for f in bm.faces:
    lado = 1 if f.calc_center_median().y <= 0 else -1
    for lp in f.loops:
        x, y = lado * lp.vert.co.x / S + CX, Y_FUNDO - lp.vert.co.z / S
        lp[uvl].uv = ((x - TX0) / (TX1 - TX0), (TY1 - y) / (TY1 - TY0))
tampa = objeto("XJ_Tampa", bm, M_TAMPA)

print("ok:", len(col.objects), "objetos | altura", round(Zp(126) * S, 4), "| largura", round(2 * W_MAX * S, 4), "| profundidade", round(2 * PROF * W_MAX * S, 4))
