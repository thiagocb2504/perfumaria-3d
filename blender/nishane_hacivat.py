"""Nishane Hacivat (Extrait de Parfum 50 ml) — modelo para estudo.

Referências oficiais:
  ni_1.jpg (nishane.com, frente, 1459 x 1920) — contorno medido linha a linha, centro x=725
  imagem 3D oficial do kit de presente (nishane.com) e fotos 3/4 de cima (loja Myer): tampa cilíndrica dourada
  polida com borda de cima cortada inclinada (alta à esquerda, baixa à direita) e uma aba que sobe à direita
  (chapa enrolada: degrau vertical na emenda), disco marrom afundado no topo com "NISHANE" em cobre,
  base da tampa chanfrada; corpo de vidro pintado creme (opaco), quase cúbico, com topo levemente abaulado.
Medidas (px da foto de frente):
  corpo 565 x 565 (x 443-1008, y 838-1403), profundidade ~355 (0,63 da largura, medida na 3/4 pela palavra NISHANE:
  giro de ~41°, escala pelo diâmetro da tampa); topo abaulado: cai 12 px até a borda (perfil |u|^4,25)
  tampa: cilindro de raio 162,5 (x 562-887), da base y≈838 ao topo; chanfro embaixo de y 809 a 836 (recuo ~35)
  borda de cima: plano inclinado y = 524 (x=600) -> 541 (x=790); aba de x 800 a 887 com pico em y 504 (x=840)
Escala: largura do corpo ~7,2 cm (proporção + peso de ~200 g) -> 1 px = 0,1274 mm (altura ~11,5 cm) — estimativa.

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\nishane_hacivat.py", encoding="utf-8").read())
Eixos: Z para cima, frente (textos) virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os

NOME = "Nishane_Hacivat"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
G = globals()
S = 1.274e-4
CX, Y_FUNDO = 725.0, 1403.0
A, B = 282.5, float(G.get("NI_PROF", 355)) / 2      # meia-largura e meia-profundidade do corpo
H = 1403 - 838                                       # altura do corpo no centro (px)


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
    for n in [n for n in nt.nodes if n.type in ("TEX_IMAGE", "NORMAL_MAP")]:
        nt.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def com_textura(m, arquivo):
    im = bpy.data.images.load(os.path.join(PASTA, "texturas", arquivo), check_existing=True)
    im.reload()
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"
    m.node_tree.links.new(t.outputs["Color"], bsdf(m).inputs["Base Color"])
    return m


M_CORPO = com_textura(mat("NI_PinturaCreme", (1, 1, 1), 0, float(G.get("NI_RUG", 0.38)), spec=float(G.get("NI_SPEC", 0.5))), "ni_frente.png")
OURO = tuple(G.get("NI_OURO", (1.0, 0.77, 0.36)))
M_OURO = mat("NI_Ouro", OURO, 1, float(G.get("NI_RUG_OURO", 0.06)))
M_DISCO = com_textura(mat("NI_Disco", (1, 1, 1), 0, 0.55, spec=0.3), "ni_disco.png")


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


def ret_arred(a, b, r, n=10):
    pts = []
    for cx, cy, a0 in ((a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180)):
        for k in range(n + 1):
            t = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


# ---------- corpo (vidro pintado creme, opaco) ----------
R_V = float(G.get("NI_R_QUINA", 28))           # quinas verticais arredondadas
R_B = 6.0                                       # aresta de baixo
aneis = []                                      # (z_px, escala_ou_recuo)
for k in range(5):                              # base arredondada
    t = math.radians(90 * k / 4)
    aneis.append((R_B * (1 - math.cos(t)), ("recuo", R_B * (1 - math.sin(t)))))
aneis.append((H - 12, ("recuo", 0.0)))
for d in (9, 6, 4, 2.5, 1.3, 0.6, 0.2):          # topo abaulado: cai 12 px até a borda com perfil |u|^4,25
    aneis.append((H - d, ("escala", (d / 12) ** (1 / 4.25))))
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
vs_anel = []
for z, (tipo, v) in aneis:
    if tipo == "recuo":
        pts = ret_arred(A - v, B - v, max(1.0, R_V - v))
    else:
        pts = [(x * v, y * v) for x, y in ret_arred(A, B, R_V)]
    vs_anel.append([bm.verts.new((x * S, y * S, z * S)) for x, y in pts])
n = len(vs_anel[0])
for a0, a1 in zip(vs_anel, vs_anel[1:]):
    for i in range(n):
        bm.faces.new([a0[i], a0[(i + 1) % n], a1[(i + 1) % n], a1[i]])
bm.faces.new(list(reversed(vs_anel[0])))
topo = bm.verts.new((0, 0, H * S))
for i in range(n):
    bm.faces.new([vs_anel[-1][i], vs_anel[-1][(i + 1) % n], topo])
bm.normal_update()
for f in bm.faces:                               # textos só na face da frente; o resto pega o creme liso do canto
    frente = f.normal.y < -0.9
    for lp in f.loops:
        x, z = lp.vert.co.x / S, lp.vert.co.z / S
        lp[uvl].uv = ((x + A) / (2 * A), z / H) if frente else (0.02, 0.97)
corpo = objeto("NI_Corpo", bm, M_CORPO)

# ---------- tampa (cilindro dourado com borda cortada e aba) ----------
R_T, CXT = 162.5, 724.5 - CX
Y_BASE_T = 838.0


def borda_y(x):
    """Altura da borda de cima (linha y da foto) vista de frente, por x da foto."""
    plano = 524 + (x - 600) * (541 - 524) / (790 - 600)
    aba = [(800, 538), (810, 527), (820, 514), (830, 505), (840, 504), (850, 505), (860, 508), (870, 511), (880, 516), (887, 522)]
    if x >= 800:
        for (x0, y0), (x1, y1) in zip(aba, aba[1:]):
            if x0 <= x <= x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return 522
    return plano


FUNDO_D = float(G.get("NI_FUNDO_DISCO", 12))   # disco do topo paralelo ao corte inclinado, 12 px abaixo da borda (texto inteiro visível na 3/4)
PHI_ABA = math.degrees(math.asin((800 - 724.5) / R_T))     # emenda da aba (~27,7° à direita da frente)
SEG = 192
PAREDE = 6.0
DEGRAU = float(G.get("NI_DEGRAU", 6.0))                     # a aba é a ponta de fora da chapa enrolada


def raio_ext(phi):
    return R_T


def topo_phi(phi):
    """Altura da borda (y da foto) num ângulo phi (0 = frente, +90 = direita)."""
    x = 724.5 + R_T * math.sin(math.radians(phi))
    return 524 + (x - 600) * (541 - 524) / (790 - 600)      # plano inclinado (a aba é a peça reta abaixo)


def base_aba(phi):
    """Borda de baixo da aba (y da foto): sobe em diagonal até o canto direito (ponta dobrada), como na foto."""
    x = 724.5 + R_T * math.sin(math.radians(min(phi, 90)))
    if not (PHI_ABA <= phi <= 100):
        return 800.0
    if x <= 840:
        return 804.0
    return 804.0 - (804.0 - 790.0) * min(1.0, (x - 840) / (887 - 840))


# perfil vertical da parede de fora (de baixo para cima): chanfro da base y 836 -> 809
PERFIL = [(836.0, 35.0), (830.0, 24.0), (824.0, 14.5), (818.0, 6.5), (812.0, 1.5), (809.0, 0.0)]
bm = bmesh.new()
angs = [-180 + 360 * i / SEG for i in range(SEG)]
if PHI_ABA not in angs:
    angs = sorted(angs + [PHI_ABA - 0.01, PHI_ABA + 0.01, 100 - 0.01, 100 + 0.01])
colunas = []
for phi in angs:
    rr = raio_ext(phi)
    s_, c_ = math.sin(math.radians(phi)), -math.cos(math.radians(phi))   # phi 0 -> -Y (frente)
    yt = topo_phi(phi)
    # linhas de apoio logo acima do chanfro e logo abaixo da borda: sem elas a suavização entorta a parede inteira
    # (reflexo em forma de "tigela" que não existe na foto)
    pts = ([(R_T - rec, Zp(y)) for y, rec in PERFIL] + [(R_T, Zp(807.5)), (R_T, Zp(805.5))] +
           [(rr, Zp(800))] +
           [(rr, Zp(yt) - 5), (rr, Zp(yt) - 3), (rr, Zp(yt) - 2), (rr - 1.5, Zp(yt)), (rr - PAREDE + 1.5, Zp(yt)),
            (rr - PAREDE, Zp(yt) - 2), (rr - PAREDE, Zp(yt) - 3.5), (rr - PAREDE, Zp(yt + FUNDO_D - 2)), (rr - PAREDE, Zp(yt + FUNDO_D))])
    colunas.append([bm.verts.new(((CXT + r * s_) * S, r * c_ * S, z * S)) for r, z in pts])
m_ = len(colunas[0])
for c0, c1 in zip(colunas, colunas[1:] + colunas[:1]):
    for j in range(m_ - 1):
        bm.faces.new([c0[j], c1[j], c1[j + 1], c0[j + 1]])
# fundo da tampa e disco do topo (afundado abaixo da borda mais baixa)
centro_b = bm.verts.new((CXT * S, 0, Zp(836) * S))
for c0, c1 in zip(colunas, colunas[1:] + colunas[:1]):
    bm.faces.new([c1[0], c0[0], centro_b])
tampa = objeto("NI_Tampa", bm, M_OURO)

# aba: ponta solta da chapa enrolada — sai RETA (tangente ao cilindro) a partir da emenda e forma uma quina na
# frente-direita (vista de cima, foto da loja); de frente vai de x=800 a 887, topo com pico em y 504, base sobe em diagonal
ESP_ABA = float(G.get("NI_ESP_ABA", 6.0))
f0 = math.radians(PHI_ABA)
P0 = (CXT + (R_T + ESP_ABA) * math.sin(f0), -(R_T + ESP_ABA) * math.cos(f0))   # a aba é a camada de fora: degrau na emenda
T_ = (math.cos(f0), math.sin(f0))                     # direção tangente (para a direita e para trás)
N_ = (math.sin(f0), -math.cos(f0))                    # normal de fora da aba (frente-direita)
R_ABA, R_PONTA = float(G.get("NI_R_ABA", 300)), float(G.get("NI_R_PONTA", 9))   # aba levemente curva + ponta enrolada
# caminho da aba (vista de cima): arco largo a partir da emenda; perto da borda direita (x~878) enrola com raio pequeno
caminho = []
th, px_, py_ = f0, P0[0], P0[1]
ds = 1.0
while True:
    xf = 724.5 + px_ + 0.5                                 # x da foto (CXT = -0,5)
    caminho.append((px_, py_, th, xf))
    r_ = R_ABA if xf < 887 - R_PONTA else R_PONTA
    th += ds / r_
    px_ += ds * math.cos(th); py_ += ds * math.sin(th)
    if th - f0 > math.radians(150) or len(caminho) > 400:
        break
    if r_ == R_PONTA and th > math.radians(95):
        caminho.append((px_, py_, th, 724.5 + px_ + 0.5))
        break
NS = 0
bm = bmesh.new()
secs = []
for i_, (cx_, cy_, th_, xf) in enumerate(caminho[::2] + ([caminho[-1]] if len(caminho) % 2 == 0 else [])):
    xq = min(xf, 887.0)
    yt = borda_y(xq)
    yb = 804.0 if xq <= 840 else 804.0 - 14.0 * min(1.0, (xq - 840) / 47)
    nx_, ny_ = math.sin(th_), -math.cos(th_)            # normal de fora da aba
    col_ = []
    for (off, y) in ((0, yb), (0, yb - 3), (0, yt + 3), (0, yt + 1), (-1.2, yt), (-ESP_ABA + 1.2, yt), (-ESP_ABA, yt + 1),
                     (-ESP_ABA, yt + 3), (-ESP_ABA, yb - 3), (-ESP_ABA, yb)):
        col_.append(bm.verts.new(((cx_ + off * nx_) * S, (cy_ + off * ny_) * S, Zp(y) * S)))
    secs.append(col_)
NS = len(secs) - 1
for c0, c1 in zip(secs, secs[1:]):
    for j in range(len(c0)):
        jn = (j + 1) % len(c0)
        bm.faces.new([c0[j], c1[j], c1[jn], c0[jn]])
bm.faces.new(list(reversed(secs[0])))
bm.faces.new(secs[-1])
bm.normal_update()
if sum(f.normal.dot(__import__("mathutils").Vector((N_[0], N_[1], 0))) for f in bm.faces[:NS]) < 0:
    for f in bm.faces:
        f.normal_flip()
aba = objeto("NI_Aba", bm, M_OURO)

R_D = R_T - PAREDE - 0.3
bm = bmesh.new()
uvd = bm.loops.layers.uv.new("UVMap")
anel = [bm.verts.new(((CXT + R_D * math.sin(math.radians(a))) * S, -R_D * math.cos(math.radians(a)) * S, Zp(topo_phi(a) + FUNDO_D) * S)) for a in angs]
f = bm.faces.new(anel)
if f.normal.z < 0:
    f.normal_flip()
for lp in f.loops:
    x, y = lp.vert.co.x / S - CXT, lp.vert.co.y / S
    lp[uvd].uv = (0.5 + x / (2 * R_D), 0.5 + y / (2 * R_D))
objeto("NI_Disco", bm, M_DISCO, suave=False)

print("ok:", len(col.objects), "objetos | altura", round(Zp(504) * S, 4), "| largura", round(2 * A * S, 4), "| profundidade", round(2 * B * S, 4))
