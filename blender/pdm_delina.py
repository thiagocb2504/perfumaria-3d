"""Parfums de Marly Delina (Eau de Parfum 75 ml) — modelo para estudo.

Referências oficiais (parfums-de-marly.com): pdm_duo.png (Delina Travel Duo, frasco de frente em alta, 1500 x 1500,
fundo transparente, centro x=652,5) e as fotos do produto (pdm_1..3). Contorno medido pelo lado ESQUERDO (o direito
fica atrás dos pingentes) com subpixel pelo alfa.
  corpo de vidro opaco rosa fosco: ombros a partir de y 536, largura máxima 226 (y 620), cintura 180,7 (y 890),
  base y 1223,5; moldura barroca em relevo na frente (mapa de relevo tirado da foto)
  tampa: esfera cromada (raio ~105, y 311-476) com face plana na frente (brasão em relevo) e botão rosa no topo (y 303)
  base da tampa cromada com frisos (y 476-492), cordão rosa torcido com 2 voltas (y 492-535), conta prateada à direita
  dois pingentes: cabeça trançada, anel prateado e franja (frente: cabeça (767,665), franja até y 905;
  trás: cabeça (825,700), franja até y 970)
Profundidade: sem foto lateral oficial -> estimada em 0,62 da largura (a revisar).
Escala: altura total ~12,7 cm (loja: 6,35 x 12,7 cm, bate com a proporção da foto) -> 1 px = 0,1377 mm.

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\pdm_delina.py", encoding="utf-8").read())
Eixos: Z para cima, frente virada para -Y. Unidades em metros.
"""
import bpy, bmesh, math, os
from mathutils import Vector

NOME = "PdM_Delina"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
G = globals()
S = 1.377e-4
CX, Y_FUNDO = 652.5, 1223.5
LARG_MAX = 226.1
PROF = float(G.get("PDM_PROF", 0.62)) * 2 * LARG_MAX        # profundidade total (px)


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


def mat(name, color, metal=0.0, rough=0.5, spec=None, sheen=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type in ("TEX_IMAGE", "NORMAL_MAP", "MAPPING", "TEX_COORD")]:
        nt.nodes.remove(n)
    p = bsdf(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
    return m


def relevo(m, arquivo, forca, uv="UVMap"):
    nt = m.node_tree
    im = bpy.data.images.load(os.path.join(PASTA, "texturas", arquivo), check_existing=True)
    im.reload(); im.colorspace_settings.name = "Non-Color"
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = forca; nm.uv_map = uv
    nt.links.new(t.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf(m).inputs["Normal"])
    return t


ROSA = tuple(G.get("PDM_ROSA", (0.476, 0.395, 0.403)))
M_VIDRO = mat("PDM_VidroRosa", ROSA, 0, float(G.get("PDM_RUG", 0.55)), spec=0.4)
relevo(M_VIDRO, "pdm_relevo_normal.png", float(G.get("PDM_RELEVO", 1.6)))
# cor da frente: rosa calibrado x claro/escuro do relevo tirado da foto (contornos rosados, não cinza)
_tc = M_VIDRO.node_tree.nodes.new("ShaderNodeTexImage")
_tc.image = bpy.data.images.load(os.path.join(PASTA, "texturas", "pdm_corpo_cor.png"), check_existing=True); _tc.image.reload(); _tc.extension = "EXTEND"
M_VIDRO.node_tree.links.new(_tc.outputs["Color"], bsdf(M_VIDRO).inputs["Base Color"])
M_CROMO = mat("PDM_Cromo", tuple(G.get("PDM_CROMO", (0.86, 0.86, 0.88))), 1, float(G.get("PDM_RUG_CROMO", 0.07)))
M_CROMO_BR = mat("PDM_CromoBrasao", tuple(G.get("PDM_CROMO", (0.92, 0.92, 0.94))), 1, float(G.get("PDM_RUG_CROMO", 0.07)))
relevo(M_CROMO_BR, "pdm_tampa_normal.png", float(G.get("PDM_RELEVO_BR", 1.2)))
# a própria foto da tampa projetada de frente como cor do cromo (brasão, anel e tons iguais à foto)
_tb = M_CROMO_BR.node_tree.nodes.new("ShaderNodeTexImage")
_tb.image = bpy.data.images.load(os.path.join(PASTA, "texturas", "pdm_tampa_cor.png"), check_existing=True); _tb.image.reload(); _tb.extension = "EXTEND"
M_CROMO_BR.node_tree.links.new(_tb.outputs["Color"], bsdf(M_CROMO_BR).inputs["Base Color"])
TECIDO = tuple(G.get("PDM_TECIDO", (0.52, 0.40, 0.42)))
M_CORDAO = mat("PDM_Cordao", tuple(G.get("PDM_TECIDO_CORDAO", (0.44, 0.33, 0.35))), 0, 0.55, spec=0.3, sheen=0.5)
M_TRAMA = mat("PDM_Trama", tuple(G.get("PDM_TECIDO_CABECA", (0.60, 0.47, 0.49))), 0, 0.6, spec=0.3, sheen=0.5)
relevo(M_TRAMA, "pdm_trama_normal.png", 2.5)            # cabeça trançada (trama bem marcada na foto)
M_FRANJA = mat("PDM_Franja", tuple(G.get("PDM_FRANJA", (0.62, 0.49, 0.51))), 0, 0.6, spec=0.3, sheen=0.6)
relevo(M_FRANJA, "pdm_torcido_normal.png", 1.5)   # fios torcidos (listras em hélice ao longo de cada fio)
M_BOTAO = mat("PDM_Botao", TECIDO, 0, 0.35, spec=0.5)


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


def ret_arred(a, b, r, n=8):
    r = max(0.5, min(r, a - 0.1, b - 0.1))
    pts = []
    for cx, cy, a0 in ((a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180)):
        for k in range(n + 1):
            t = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


# ---------- corpo ----------
PERFIL = [(536, 117.2), (538, 150.7), (540, 169.9), (542, 178.7), (544, 185.0), (546, 189.8), (548, 193.9), (550, 197.4),
          (552, 200.4), (554, 203.0), (556, 205.3), (558, 207.4), (560, 209.2), (570, 215.9), (580, 220.0), (590, 222.8),
          (600, 224.7), (610, 225.8), (620, 226.1), (630, 225.4), (640, 223.4), (650, 220.8), (660, 217.9), (670, 214.9),
          (680, 211.8), (690, 208.8), (700, 205.9), (710, 203.2), (720, 200.8), (730, 198.5), (740, 196.3), (750, 194.4),
          (760, 192.6), (770, 190.9), (780, 189.3), (790, 187.9), (800, 186.6), (810, 185.5), (820, 184.5), (830, 183.5),
          (840, 182.7), (850, 182.0), (860, 181.4), (870, 181.0), (880, 180.8), (890, 180.7), (900, 180.7), (910, 181.0),
          (920, 181.3), (930, 182.0), (940, 182.8), (950, 183.7), (960, 184.8), (970, 186.0), (980, 187.5), (990, 189.0),
          (1000, 190.7), (1010, 192.5), (1020, 194.5), (1030, 196.6), (1040, 198.8), (1050, 201.1), (1060, 203.5),
          (1070, 206.0), (1080, 208.6), (1090, 211.2), (1100, 213.9), (1110, 216.5), (1120, 219.1), (1130, 221.3),
          (1140, 223.5), (1150, 224.9), (1160, 224.9), (1163, 224.5), (1166, 223.9), (1169, 223.1), (1172, 222.1),
          (1175, 220.8), (1178, 219.4), (1181, 217.8), (1184, 216.1), (1187, 214.2), (1190, 212.2), (1193, 209.9),
          (1196, 207.3), (1199, 204.4), (1202, 201.2), (1205, 197.8), (1208, 195.7), (1211, 193.5), (1214, 190.1),
          (1217, 186.5), (1220, 180.5), (1222.5, 150.0), (1223.5, 98.0)]
HALF_D = PROF / 2
W_REF = 180.7                                      # a profundidade acompanha a largura onde ela fica menor que a cintura


def secao_corpo(w):
    d = HALF_D * min(1.0, w / W_REF)
    return ret_arred(w, d, 0.55 * d)


bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
aneis = []
for y, w in reversed(PERFIL):                      # de baixo para cima
    aneis.append([bm.verts.new((x * S, yy * S, Zp(y) * S)) for x, yy in secao_corpo(w)])
n = len(aneis[0])
for a0, a1 in zip(aneis, aneis[1:]):
    for i in range(n):
        bm.faces.new([a0[i], a0[(i + 1) % n], a1[(i + 1) % n], a1[i]])
c_b = bm.verts.new((0, 0, 0))
for i in range(n):
    bm.faces.new([aneis[0][(i + 1) % n], aneis[0][i], c_b])
# topo do corpo: gargalo de vidro (escondido pelo cordão) até y 492
gar = [bm.verts.new((v.co.xy.normalized().x * 70 * S, v.co.xy.normalized().y * 70 * S, Zp(536) * S)) for v in aneis[-1]]
for i in range(n):
    bm.faces.new([aneis[-1][i], aneis[-1][(i + 1) % n], gar[(i + 1) % n], gar[i]])
c_t = bm.verts.new((0, 0, Zp(490) * S))
for i in range(n):
    bm.faces.new([gar[i], gar[(i + 1) % n], c_t])
bm.normal_update()
X0, X1, Y0, Y1 = 428 - CX, 877 - CX, 535, 1224            # região do mapa de relevo (foto)
for f in bm.faces:
    for lp in f.loops:
        x, z = lp.vert.co.x / S, lp.vert.co.z / S
        y_foto = Y_FUNDO - z
        if f.normal.y < -0.3:
            lp[uvl].uv = ((x - X0) / (X1 - X0), (Y1 - y_foto) / (Y1 - Y0))
        else:
            lp[uvl].uv = (0.01, 0.99)
corpo = objeto("PDM_Corpo", bm, M_VIDRO)


# ---------- tampa (esfera cromada) ----------
def torno(nome, perfil, m, seg=96, achatar_frente=None):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    aneis = []
    for r, z in perfil:
        if r < 1e-6:
            aneis.append([bm.verts.new((0, 0, z * S))])
        else:
            aneis.append([bm.verts.new((r * S * math.cos(2 * math.pi * i / seg), r * S * math.sin(2 * math.pi * i / seg), z * S)) for i in range(seg)])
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
    if achatar_frente:                              # face plana na frente (e atrás) para o brasão
        yc, zc, rb = achatar_frente
        for v in bm.verts:                          # face levemente abaulada (na foto ela clareia em cima e escurece embaixo)
            if abs(v.co.y) > yc * S:
                v.co.y = math.copysign(yc * S + (abs(v.co.y) - yc * S) * 0.7, v.co.y)
        bm.normal_update()
        for f in bm.faces:                          # projeção de frente (atrás espelhada) do recorte da foto da tampa
            lado = 1 if f.calc_center_median().y <= 0 else -1
            for lp in f.loops:
                lp[uvl].uv = (0.5 + lado * lp.vert.co.x / S / (2 * rb), 0.5 + (lp.vert.co.z / S - zc) / (2 * rb))
    return objeto(nome, bm, m)


CAP = [(0, Zp(311)), (26.6, Zp(311)), (34.2, Zp(313)), (40.2, Zp(315)), (45.0, Zp(317)), (51.3, Zp(320)), (66.5, Zp(330)),
       (77.0, Zp(340)), (84.8, Zp(350)), (90.9, Zp(360)), (95.9, Zp(370)), (100.1, Zp(380)), (102.9, Zp(390)),
       (104.5, Zp(400)), (105.4, Zp(410)), (105.2, Zp(420)), (103.5, Zp(430)), (100.1, Zp(440)), (94.7, Zp(450)),
       (87.9, Zp(460)), (80.1, Zp(470)), (75.0, Zp(476)), (0, Zp(476))]
R_FACE = float(G.get("PDM_R_FACE", 0.78))           # a face plana do brasão ocupa ~78% do raio (anel visível na foto)
Y_FACE = math.sqrt(1 - R_FACE ** 2) * 105.4
tampa = torno("PDM_Tampa", list(reversed(CAP)), M_CROMO_BR, achatar_frente=(Y_FACE, Zp(412), 104.0))   # recorte da foto: centro (652,5, 412), raio 104
torno("PDM_Botao", list(reversed([(0, Zp(301.5))] + [(13 * math.sin(math.radians(a)), Zp(307 - 5.5 * math.cos(math.radians(a)))) for a in range(15, 181, 15)])), M_BOTAO, seg=32)
# base cromada com frisos
torno("PDM_BaseTampa", list(reversed([(0, Zp(476)), (75.0, Zp(476)), (77.0, Zp(478)), (79.5, Zp(480)), (78.5, Zp(482)), (82.5, Zp(484)),
                        (81.5, Zp(486)), (85.5, Zp(488)), (86.5, Zp(490)), (86.0, Zp(492)), (0, Zp(492))])), M_CROMO)


# ---------- cordão torcido (2 voltas) ----------
def tubo(nome, pontos, raio, m, seg=10, torcer=0.0, fios=1, raio_fio=None):
    """Tubo ao longo de uma curva; com fios>1 faz fios torcidos em volta do eixo (corda)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    for fio in range(fios):
        anel_prev = None
        comp = 0.0
        for i, p in enumerate(pontos):
            p = Vector(p)
            t = (Vector(pontos[min(i + 1, len(pontos) - 1)]) - Vector(pontos[max(i - 1, 0)])).normalized()
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            nrm = t.cross(ref).normalized(); bnm = t.cross(nrm)
            if i > 0:
                comp += (p - Vector(pontos[i - 1])).length
            if fios > 1:
                ang = 2 * math.pi * fio / fios + comp * torcer
                centro = p + (nrm * math.cos(ang) + bnm * math.sin(ang)) * (raio - raio_fio)
                rr = raio_fio
            else:
                centro, rr = p, raio
            anel = [bm.verts.new(centro + (nrm * math.cos(2 * math.pi * k / seg) + bnm * math.sin(2 * math.pi * k / seg)) * rr)
                    for k in range(seg)]
            if anel_prev:
                for k in range(seg):
                    f = bm.faces.new([anel_prev[k], anel_prev[(k + 1) % seg], anel[(k + 1) % seg], anel[k]])
                    for lp, (u, v) in zip(f.loops, [(k / seg, i - 1), ((k + 1) / seg, i - 1), ((k + 1) / seg, i), (k / seg, i)]):
                        lp[uvl].uv = (u, v * 0.05)
            anel_prev = anel
    bm.normal_update()
    return objeto(nome, bm, m)


RC = 77.0                                           # raio do eixo do cordão no gargalo
pts = []
N_PT = 260
for k in range(N_PT + 1):
    a = 2 * math.pi * 2 * k / N_PT                  # 2 voltas
    y_f = 513 - 10.5 * (1 - 2 * k / N_PT)            # sobe de y 523 para 503
    pts.append(((RC * math.sin(a)) * S, (-RC * math.cos(a)) * S, Zp(y_f) * S))
tubo("PDM_CordaoGargalo", pts, 10.5 * S, M_CORDAO, seg=8, torcer=2 * math.pi / (26 * S), fios=2, raio_fio=6.0 * S)
# conta prateada (de onde desce o cordão dos pingentes)
ang_c = math.radians(float(G.get("PDM_ANG_CONTA", 76)))   # conta na foto em x=735 (82,5 px à direita do centro)
pc = (RC + 8) * math.sin(ang_c), -(RC + 8) * math.cos(ang_c)
bpy.ops.mesh.primitive_uv_sphere_add(radius=14 * S, location=(pc[0] * S, pc[1] * S, Zp(505) * S), segments=24, ring_count=12)
conta = bpy.context.active_object; conta.name = "PDM_Conta"
for c in list(conta.users_collection): c.objects.unlink(conta)
col.objects.link(conta); conta.data.materials.append(M_CROMO)
for p in conta.data.polygons: p.use_smooth = True


# ---------- pingentes ----------
FRENTE = -HALF_D


def pingente(nome, cx, cy, ry, rz, y_anel, y_fim, r_base, prof_extra):
    """cabeça (elipsoide trançado) + anel prateado + franja (cone) — coordenadas da foto (px)."""
    xc = cx - CX
    yc = FRENTE - prof_extra
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(xc * S, yc * S, Zp(cy) * S), segments=32, ring_count=16)
    cab = bpy.context.active_object; cab.name = nome + "_Cabeca"
    cab.scale = (ry * S, ry * S, rz * S)
    for c in list(cab.users_collection): c.objects.unlink(cab)
    col.objects.link(cab); cab.data.materials.append(M_TRAMA)
    for p in cab.data.polygons: p.use_smooth = True
    perfil_anel = [(0, Zp(y_anel + 5)), (ry * 0.80, Zp(y_anel + 5)), (ry * 0.84, Zp(y_anel)), (ry * 0.80, Zp(y_anel - 5)), (0, Zp(y_anel - 5))]
    an = torno(nome + "_Anel", perfil_anel, M_CROMO, seg=32)
    an.location = (xc * S, yc * S, 0)
    # franja: núcleo (cone) + dezenas de fios soltos que abrem embaixo, com comprimentos irregulares, como na foto
    import random as _rnd
    rng = _rnd.Random(hash(nome) % 1000)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    y_ini = y_anel + 5
    nucleo = [(ry * 0.78 * (1 - t) + r_base * 0.55 * t, y_ini + (y_fim - 25 - y_ini) * t) for t in [k / 8 for k in range(9)]]
    segc = 24
    anc = []
    for r, yy in nucleo:
        anc.append([bm.verts.new(((xc + r * math.cos(2 * math.pi * i / segc)) * S, (yc + r * math.sin(2 * math.pi * i / segc)) * S, Zp(yy) * S)) for i in range(segc)])
    for a0, a1 in zip(anc, anc[1:]):
        for i in range(segc):
            bm.faces.new([a1[i], a1[(i + 1) % segc], a0[(i + 1) % segc], a0[i]])
    N_FIOS, RF, NSEG, SEGF = int(G.get("PDM_FIOS", 150)), 3.6, 10, 6
    for k in range(N_FIOS):
        ang = 2 * math.pi * k / N_FIOS + rng.uniform(-0.05, 0.05)
        r0 = ry * 0.80
        r1 = r_base * rng.uniform(0.70, 1.0)
        y1 = y_fim + rng.uniform(-14, 8)
        prev = None
        for j in range(NSEG + 1):
            t = j / NSEG
            r = r0 + (r1 - r0) * (t ** 0.7)
            yy = y_ini + (y1 - y_ini) * t
            c = Vector(((xc + r * math.cos(ang)) * S, (yc + r * math.sin(ang)) * S, Zp(yy) * S))
            tg = Vector((math.cos(ang), math.sin(ang), 0))
            ring = [bm.verts.new(c + (tg * math.cos(2 * math.pi * q / SEGF) + Vector((-math.sin(ang), math.cos(ang), 0)) * math.sin(2 * math.pi * q / SEGF)) * RF * S)
                    for q in range(SEGF)]
            if prev:
                for q in range(SEGF):
                    f = bm.faces.new([prev[q], prev[(q + 1) % SEGF], ring[(q + 1) % SEGF], ring[q]])
                    for lp, (u, v) in zip(f.loops, [(q / SEGF, 1 - (j - 1) / NSEG), ((q + 1) / SEGF, 1 - (j - 1) / NSEG), ((q + 1) / SEGF, 1 - j / NSEG), (q / SEGF, 1 - j / NSEG)]):
                        lp[uvl].uv = (u, v)
            prev = ring
    bm.normal_update()
    return objeto(nome + "_Franja", bm, M_FRANJA)


pingente("PDM_PingenteA", 768, 672, 34, 40, 712, 905, 54, 42)
pingente("PDM_PingenteB", 818, 697, 29, 34, 743, 970, 50, 18)
# cordões da conta até as cabeças dos pingentes, apoiados no frasco: saem da conta, correm por cima do ombro em direção à
# frente, contornam a borda arredondada e descem COLADOS à face da frente pelo traçado medido na foto (x por y)
R_CORD = 10.0
TRACADOS = {"PDM_CordaoA": ([(753, 545), (757, 570), (761, 600), (764, 625), (766, 640)], 741, 750, 42),
            "PDM_CordaoB": ([(770, 545), (783, 572), (794, 602), (802, 630), (808, 655)], 746, 768, 18)}
Y_TOPO_OMBRO = 538.0                                  # topo do ombro na região do cordão (foto)
R_BORDA = 22.0                                        # arredondado da borda entre o topo e a frente (px)
for nome, (tr, x_ini, x_borda, extra) in TRACADOS.items():
    pts_c = []
    # 1) da conta até a borda da frente, por cima do ombro
    z_top = Zp(Y_TOPO_OMBRO) + R_CORD
    p_conta = Vector(((x_ini - CX), pc[1], Zp(512)))
    borda_d = -(HALF_D - R_BORDA)
    for k in range(13):
        t = k / 12
        d = p_conta.y + (borda_d - p_conta.y) * t
        z = p_conta.z + (z_top - p_conta.z) * min(1.0, t * 3)          # desce da conta até apoiar no ombro
        pts_c.append(Vector((x_ini + (x_borda - x_ini) * t - CX, d, z)))
    # 2) contorna a borda arredondada (quarto de círculo) até a face da frente
    zc_b = Zp(Y_TOPO_OMBRO) - R_BORDA
    for k in range(1, 9):
        a_ = math.radians(90 * k / 8)
        rr = R_BORDA + R_CORD
        y_f = Y_TOPO_OMBRO + R_BORDA - (R_BORDA * math.cos(a_))
        pts_c.append(Vector((x_borda + (tr[0][0] - x_borda) * k / 8 - CX, borda_d - rr * math.sin(a_), zc_b + rr * math.cos(a_))))
    # 3) desce colado à frente pelo traçado da foto; no fim afasta até o centro da cabeça do pingente
    face = -(HALF_D + R_CORD)
    for i, (x, y) in enumerate(tr):
        t = i / (len(tr) - 1)
        prof = face + (-(HALF_D + extra) - face) * (t ** 3)
        pts_c.append(Vector((x - CX, prof, Zp(y))))
    fino = []
    for a_, b_ in zip(pts_c, pts_c[1:]):
        for k in range(4):
            fino.append(a_.lerp(b_, k / 4))
    fino.append(pts_c[-1])
    tubo(nome, [tuple(v * S) for v in fino], R_CORD * S, M_CORDAO, seg=8, torcer=2 * math.pi / (20 * S), fios=2, raio_fio=5.6 * S)

print("ok:", len(col.objects), "objetos | altura", round(Zp(301.5) * S, 4), "| largura", round(2 * LARG_MAX * S, 4), "| profundidade", round(PROF * S, 4))
