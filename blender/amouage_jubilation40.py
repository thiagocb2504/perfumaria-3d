"""Amouage Jubilation 40 Man (100 ml) — modelo para estudo (versão 3).

Referência: foto oficial do produto em amouage.com (JUBILATION40.jpg, 1920 x 1824).
Todas as medidas de frente vêm do contorno extraído dessa foto, pixel a pixel.
Escala: 13,5 cm = 1028 px da foto. O fundo do frasco é a linha 1411 (a v2 usava 1398, que é a aresta de dentro).
Espessura do corpo (3 cm): calculada pelo volume de 100 ml + foto oficial em 3/4.
v3: bloco dourado interno de lados côncavos dentro de vidro grosso, ombro em arco, chanfro no pé, tampa com a face
frontal em leque (aresta curva), dois frisos na base da tampa, cordão torcido com duas ponteiras e emblema do sol com o
contorno real. Forma da tampa e do sol conferidas nas fotos oficiais do mesmo molde (Decision 42 e Jubilation XXV).
ESTIMADO (nenhuma foto oficial mostra): profundidade da tampa e a curvatura da frente dela.
Texto e medalha da coroa: adesivos recortados da própria foto. Sol: preparar_amouage.py.

Rodar dentro do Blender:
    exec(open(r"\\\\wsl.localhost\\Ubuntu-26.04\\home\\thiagobrito\\perfumaria-3d\\blender\\amouage_jubilation40.py", encoding="utf-8").read())
Eixos: Z para cima, frente do frasco virada para -Y. Unidades em metros.
"""
import bpy, bmesh, json, math, os
from mathutils import Vector

NOME = "Amouage_Jubilation40"
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
S = 0.135 / 1028          # metros por pixel da foto
Y_BASE, CX = 1411, 1004.0  # linha do fundo do frasco e coluna do centro, na foto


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
G = globals()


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


M_VIDRO = mat("J40_Vidro", (1, 1, 1), 0, 0.0, 1.0)      # vidro incolor: o âmbar vem da camada da foto, dentro dele
for l_ in [l for l in M_VIDRO.node_tree.links if l.to_node.type == "BSDF_PRINCIPLED"]:
    M_VIDRO.node_tree.links.remove(l_)                 # tira o degradê âmbar das versões anteriores
M_OURO = mat("J40_OuroPolido", (0.95, 0.69, 0.375), 1, 0.05)
FORCA = float(G.get("FORCA", 2 ** 0.8))                # desfaz a exposição de -0,8 da cena: a cor sai igual à da foto


def mat_foto(name, arquivo, atras_do_vidro=False, metal_em_cima=False, brilho=0.0):
    """Cor tirada da foto oficial, projetada de frente (x, z) na peça 3D. metal_em_cima: as faces que a foto não
    mostra (viradas para cima) continuam em ouro polido de verdade."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, L = nt.nodes.new, nt.links.new
    img = bpy.data.images.load(os.path.join(PASTA, "texturas", arquivo), check_existing=True)
    img.reload()
    uv = N("ShaderNodeUVMap"); uv.uv_map = "Foto"
    tex = N("ShaderNodeTexImage"); tex.image = img; tex.interpolation = "Cubic"; tex.extension = "EXTEND"
    L(uv.outputs[0], tex.inputs["Vector"])
    em = N("ShaderNodeEmission")
    em.inputs["Strength"].default_value = FORCA * (1 / 0.96 if atras_do_vidro else 1.0) * (1 - brilho)
    L(tex.outputs["Color"], em.inputs["Color"])
    sai = em.outputs[0]
    ouro = N("ShaderNodeBsdfPrincipled")
    ouro.inputs["Base Color"].default_value = (0.45, 0.30, 0.14, 1)
    ouro.inputs["Metallic"].default_value, ouro.inputs["Roughness"].default_value = 1.0, 0.16
    if metal_em_cima:
        geo = N("ShaderNodeNewGeometry"); sep = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sep.inputs[0])
        mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.86, 0.97
        mr.inputs["To Max"].default_value = 0.35      # o topo guarda a cor da foto e ganha só um pouco de reflexo
        L(sep.outputs["Z"], mr.inputs["Value"])
        mx = N("ShaderNodeMixShader"); L(mr.outputs["Result"], mx.inputs[0]); L(sai, mx.inputs[1]); L(ouro.outputs[0], mx.inputs[2])
        sai = mx.outputs[0]
    elif brilho:                                       # um pouco de reflexo ao vivo por cima, para o relevo pegar luz
        mx = N("ShaderNodeAddShader"); lus = N("ShaderNodeMixShader"); lus.inputs[0].default_value = brilho
        L(sai, mx.inputs[0]); L(lus.outputs[0], mx.inputs[1]); L(ouro.outputs[0], lus.inputs[2])
        sai = mx.outputs[0]
    out = N("ShaderNodeOutputMaterial"); L(sai, out.inputs["Surface"])
    return m


def foto_uv(ob):
    """UV "Foto": posição de frente do vértice, em px da foto (área 700-1310 x 340-1440 do preparo)."""
    bpy.context.view_layer.update()
    me = ob.data
    lay = me.uv_layers.get("Foto") or me.uv_layers.new(name="Foto")
    mw = ob.matrix_world
    co = [mw @ v.co for v in me.vertices]
    for l in me.loops:
        c = co[l.vertex_index]
        lay.data[l.index].uv = ((c.x / S + CX - 700) / 610, 1 - ((Y_BASE - c.z / S) - 340) / 1100)


def perspectiva(ob, n=1.0):
    """A foto foi tirada de perto: o que está mais ao fundo aparece menor. Cada ponto é afastado do eixo da câmera na
    medida da sua profundidade, para o contorno visto de frente coincidir com o da foto (n = índice do meio na frente).
    Chamar depois de foto_uv e só em peças acima do eixo da câmera ou dentro do vidro."""
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy(); inv = mw.inverted()
    for v in ob.data.vertices:
        c = mw @ v.co
        k = 1 + max(-0.01, c.y + 0.015) / 0.985 / n
        v.co = inv @ Vector((c.x * k, c.y, 0.0684 + (c.z - 0.0684) * k))
    ob.data.update()


M_CETIM = mat_foto("J40_FotoCetim", "j40_f_cetim.png", atras_do_vidro=True)
M_FUNDO = mat_foto("J40_FotoVidro", "j40_f_vidro.png", atras_do_vidro=True)
M_FTAMPA = mat_foto("J40_FotoTampa", "j40_f_tampa.png", metal_em_cima=True)
M_FGOLA = mat_foto("J40_FotoGola", "j40_f_gola.png", metal_em_cima=True)
M_CORDAO = mat_foto("J40_FotoCordao", "j40_f_cordao.png")
M_PONTA = mat_foto("J40_FotoPonteira", "j40_f_ponteiras.png")
M_MEDALHA = mat_foto("J40_FotoMedalha", "j40_f_medalha.png")
M_SOL = mat_foto("J40_FotoSol", "j40_f_sol.png")
M_TEXTO = mat_imagem("J40_Texto", "j40_texto.png", 0, 0.6, cor_da_imagem=False)
bsdf(M_TEXTO).inputs["Base Color"].default_value = (0, 0, 0, 1)
bsdf(M_TEXTO).inputs["Emission Color"].default_value = (0.0069, 0.0027, 0.0009, 1)   # preto das letras na foto: (19, 9, 3)
bsdf(M_TEXTO).inputs["Emission Strength"].default_value = FORCA
bsdf(M_TEXTO).inputs["Roughness"].default_value = 1.0
bsdf(M_TEXTO).inputs["Specular IOR Level"].default_value = 0.0  # tinta preta fosca, sem reflexo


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


exec(open(os.path.join(PASTA, "amouage_medidas.py"), encoding="utf-8").read())   # contornos em px da foto


# ---------- geometria auxiliar ----------
def suave_(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def malha(name, aneis, tampa0=True, tampa1=True, m=None):
    """Liga anéis de mesmo número de pontos (em metros)."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in a] for a in aneis]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    if tampa0:
        bm.faces.new(list(reversed(vs[0])))
    if tampa1:
        bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me), m)


def normais_por_area(ob, ang=None):
    if ang:
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang):
                e.smooth = False
        bm.to_mesh(me); bm.free()
    w = ob.modifiers.new("Normais", "WEIGHTED_NORMAL")
    w.keep_sharp = True


def reamostrar(pts, n):
    """n pontos igualmente espaçados ao longo do contorno fechado."""
    ac = [0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ac.append(ac[-1] + math.dist(a, b))
    fechado = pts + pts[:1]
    out, i = [], 0
    for k in range(n):
        alvo = ac[-1] * k / n
        while ac[i + 1] < alvo:
            i += 1
        t = (alvo - ac[i]) / max(1e-12, ac[i + 1] - ac[i])
        out.append((fechado[i][0] + (fechado[i + 1][0] - fechado[i][0]) * t, fechado[i][1] + (fechado[i + 1][1] - fechado[i][1]) * t))
    return out


def recuar(pts, d):
    """Contorno (anti-horário) recuado d para dentro."""
    n, out = len(pts), []
    for i in range(n):
        a, p, b = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1 = Vector((p[0] - a[0], p[1] - a[1])).normalized(); e2 = Vector((b[0] - p[0], b[1] - p[1])).normalized()
        n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
        m_ = (n1 + n2).normalized()
        k = d / max(0.4, m_.dot(n1))
        out.append((p[0] + m_.x * k, p[1] + m_.y * k))
    return out


# ---------- corpo: silhueta medida (px relativos ao centro; y da foto), extrudada na profundidade ----------
D = 0.030                    # espessura (volume de 100 ml + foto em 3/4)
FRENTE = -D / 2
def silhueta(d=0.0):
    return [(x * S, Z(y)) for x, y in reversed(silhueta_px(d))]


sil = silhueta()
aneis = []
RB, NB = 15.0, 9                                   # quina arredondada da frente e de trás (px)
for lado in (-1, 1):
    fila = []
    for k in range(NB + 1):
        f = math.pi / 2 * k / NB
        fila.append([(x, lado * (D / 2 - RB * S + RB * S * math.sin(f)), z) for x, z in silhueta(RB * (1 - math.cos(f)))])
    aneis += list(reversed(fila)) if lado == -1 else fila
corpo = malha("J40_Corpo", aneis, m=M_VIDRO)
# quinas, laterais, ombro e pé: camada da foto; só a face plana da frente é vidro transparente, com o dourado atrás
corpo.data.materials.append(mat_foto("J40_FotoQuina", "j40_f_vidro.png"))
nf_ = len(aneis[0]) * (len(aneis) - 1)
for f_ in corpo.data.polygons:
    f_.material_index = 0 if f_.index == nf_ else 1
foto_uv(corpo)
# topo do ombro (a foto, tirada de frente, não mostra): continua com o âmbar que aparece logo abaixo da quina
lay_ = corpo.data.uv_layers["Foto"]
for l_ in corpo.data.loops:
    c_ = corpo.data.vertices[l_.vertex_index].co
    d_ = (Y_BASE - c_.z / S) - interp(OMBRO, min(HW, abs(c_.x / S)))      # px abaixo da linha do ombro
    if d_ < 7 and c_.z > 0.09:
        rec = max(0.0, min(1.0, (c_.y + D / 2 - 0.6 * RB * S) / (2.2 * RB * S)))
        lay_.data[l_.index].uv[1] -= rec * (15 - d_) / 1100
corpo.visible_shadow = False                        # a luz chega no dourado de dentro (o Cycles não faz a cáustica do vidro)
normais_por_area(corpo, 30)
H = max(z for _, z in sil)

# ---------- bloco dourado (cavidade revestida por dentro): lados côncavos, medidos na foto ----------
oc = reamostrar([(x * S, Z(y)) for x, y in reversed(ouro_px())], 400)
DI = D / 2 - 0.0026                                # meia-profundidade no centro (vidro de ~2,6 mm na frente)
BOJO = 0.0006                                      # a face da frente é levemente abaulada (degradê do dourado na foto)
RQ, PQ = 0.10, 0.0012                              # quina: fração do raio e profundidade do arredondado
c_z = sum(z for _, z in oc) / len(oc)
meio = []                                          # anéis encolhendo para o centro (sem dobrar nos cantos)
for k in range(34):
    f = 1 - (1 - k / 33) ** 1.0
    r = RQ * (1 - math.cos(math.pi / 2 * k / 14)) if k <= 14 else RQ + (0.985 - RQ) * (k - 14) / 19
    q_ = min(1.0, r / RQ)
    prof = DI - BOJO - PQ + PQ * (1 - (1 - q_) ** 2.2) ** (1 / 2.2) + BOJO * (1 - (1 - r) ** 2)
    meio.append(([(x * (1 - r), c_z + (z - c_z) * (1 - r)) for x, z in oc], prof))
aneis = [[(x, -y, z) for x, z in a] for a, y in reversed(meio)] + [[(x, y, z) for x, z in a] for a, y in meio]
interno = malha("J40_Revestimento", aneis, m=M_CETIM)
foto_uv(interno)
perspectiva(interno, 1.5)
# camada do vidro: o que a foto mostra através das laterais, do ombro e do pé, num plano dentro do vidro, encostado na borda do dourado
sil_ = silhueta(RB - 6)
yf = -(DI - BOJO - PQ) + 0.0001
fundo = malha("J40_FundoVidro", [[(x, yf, z) for x, z in sil_], [(x, yf + 0.0002, z) for x, z in sil_]], m=M_FUNDO)
fundo.visible_shadow = False
foto_uv(fundo)
perspectiva(fundo, 1.5)

# ---------- gola ----------
def torno(name, perfil_, m, n=128, loc=(0, 0, 0)):
    ob = malha(name, [[(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)] for r, z in perfil_], m=m)
    ob.location = loc
    normais_por_area(ob, 40)
    return ob


XC = 1.0 * S                                       # a gola e a tampa ficam 1 px à direita do centro do corpo (x 1005)
torno("J40_Gargalo", [(93 * S, H - 0.001), (93 * S, Z(647)), (93 * S, Z(624)), (91.5 * S, Z(622.5))], M_FGOLA, loc=(XC, 0, 0))
foto_uv(bpy.data.objects["J40_Gargalo"])
perspectiva(bpy.data.objects["J40_Gargalo"])

# ---------- tampa: haste redonda + face frontal em leque ----------
# silhueta (y da foto, meia-largura) e aresta da face frontal (meia-largura w)
ARESTA = [(372, 197), (478, 179.5), (484, 160), (490, 143), (500, 122), (510, 106), (526, 84), (546, 68), (560, 65.5), (580, 67), (600, 72)]
R0 = 104.0
# face da frente (ESTIMADA pelos reflexos): no centro tem a curvatura da haste (na foto a faixa escura refletida tem a
# mesma largura na haste e no leque) e abre quase reta para as asas (hipérbole)
KA, KB = 12.0, 35.0
N1, N3 = 44, 44


def secao(y, s, arco):
    """Anel da tampa na linha y com meia-largura s (px)."""
    p = suave_((604 - y) / 62)                      # 0 = só a haste redonda, 1 = face frontal inteira
    w = s - 1.2 if arco else min(interp(ARESTA, y), s - 1.2)

    def frente(x):
        rr = min(s, R0 + 1)
        circ = math.sqrt(max(0.0, rr * rr - x * x)) if y >= 480 else 0
        placa = R0 - KA * (math.sqrt(1 + (x / KB) ** 2) - 1) - 6 * (abs(x) / 198) ** 10
        return max(placa, 0) * p + circ * (1 - p) if p < 1 else placa
    q = [(w * i / N1, frente(w * i / N1)) for i in range(N1 + 1)]
    yw = q[-1][1]
    yr = R0 * math.sqrt(max(0.0, 1 - (w / s) ** 2)) * (s / R0 if s < R0 else 1)
    k = suave_((s - w) / 40)                        # 1 = degrau da haste; 0 = lateral reta das asas
    exp = 1 + 3.2 * k
    th0 = math.acos(min(1, w / s))
    for i in range(1, N3 + 1):
        v = i / N3
        th = th0 * (1 - v)
        q.append((s * math.cos(th), yr * math.sin(th) / max(1e-6, math.sin(th0)) + (yw - yr) * (1 - v) ** exp))
    meia = q + [(x, -d) for x, d in reversed(q[:-1])]            # frente -> lado -> trás (metade direita)
    return meia + [(-x, d) for x, d in reversed(meia[1:-1])]


ys_ = [622, 620.8, 608.5, 607, 605.5, 604, 601.2, 600, 598.8, 597.4] + [597.4 - 1.2 * i for i in range(1, 95)] + \
      [483.2, 481.5, 478, 472, 466, 457, 448, 439, 430, 425, 423, 421.2]
aneis = [[(x * S, -d * S, Z(y)) for x, d in secao(y, interp(sorted(SILH), y), False)] for y in ys_]
for i in range(1, 41):                               # topo em arco (barril): a meia-largura encolhe até o centro
    hw = 197.3 * (1 - (i / 40) ** 1.0) + 3 * (i / 40)
    y = interp(sorted([(b, a) for a, b in ARCO]), hw)
    aneis.append([(x * S, -d * S, Z(y)) for x, d in secao(y, hw, True)])
tampa = malha("J40_Tampa", aneis, m=M_FTAMPA)
# botão liso no topo (na foto aparece como um disco baixo de 96 px); entra na mesma malha
disco = torno("J40_TampaDisco", [(48.5 * S, Z(381)), (48.5 * S, Z(371.2)), (47 * S, Z(369.8)), (0.5 * S, Z(369.4))], M_FTAMPA)
bpy.context.view_layer.objects.active = tampa
for o_ in bpy.context.selected_objects:
    o_.select_set(False)
disco.modifiers.clear()
disco.select_set(True); tampa.select_set(True)
bpy.ops.object.join()
bv = tampa.modifiers.new("Bevel", "BEVEL")
bv.width, bv.segments, bv.limit_method = 1.6 * S, 3, "WEIGHT"
bm = bmesh.new(); bm.from_mesh(tampa.data)            # só as arestas do leque e do topo são arredondadas; os frisos ficam vivos
peso = bm.edges.layers.float.get("bevel_weight_edge") or bm.edges.layers.float.new("bevel_weight_edge")
for e in bm.edges:
    if len(e.link_faces) == 2:
        a_, zm = e.calc_face_angle(0), (e.verts[0].co.z + e.verts[1].co.z) / 2
        if zm > Z(530) and a_ > math.radians(45):
            e[peso] = 1.0
        elif zm < Z(590) and a_ > math.radians(35):
            e.smooth = False
bm.to_mesh(tampa.data); bm.free()
bv.use_clamp_overlap = True
bv.harden_normals = False
normais_por_area(tampa)
tampa.location.x = XC
foto_uv(tampa)
perspectiva(tampa)

# ---------- cristal azul lapidado com aro ----------
xg, zg = X(1006.5), Z(443)
yg = -R0 * S
bm = bmesh.new()
NF = 10
an = []
for r_, prof, giro in [(18.5, 0.0, 0), (17.5, 2.0, 0), (12.0, 6.5, 0.5), (8.0, 9.0, 0)]:
    an.append([bm.verts.new((xg + r_ * S * math.sin(2 * math.pi * (i + giro) / NF), yg - (prof + 0.5) * S, zg + r_ * S * math.cos(2 * math.pi * (i + giro) / NF)))
               for i in range(NF)])
for a, b in zip(an[:1], an[1:2]):
    for i in range(NF):
        bm.faces.new([a[i], a[(i + 1) % NF], b[(i + 1) % NF], b[i]])
for a, b, d in ((an[1], an[2], 0), (an[2], an[3], 1)):            # facetas em triângulos, como cristal lapidado
    for i in range(NF):
        j = (i + 1) % NF
        if d == 0:
            bm.faces.new([a[i], a[j], b[i]]); bm.faces.new([a[j], b[j], b[i]])
        else:
            bm.faces.new([a[i], a[j], b[j]]); bm.faces.new([a[i], b[j], b[i]])
bm.faces.new(an[3])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("J40_Safira"); bm.to_mesh(me); bm.free()
foto_uv(link(bpy.data.objects.new("J40_Safira", me), M_FTAMPA, smooth=False))
foto_uv(toro("J40_SafiraAro", 23 * S, 4.2 * S, (xg, yg - 0.4 * S, zg), frente=True, m=M_FTAMPA))

# ---------- medalha da coroa ----------
mx, mz, mr = X(MEDALHA[0]), Z(MEDALHA[1]), MEDALHA[2] * S
med = torno("J40_Medalha", [(mr - 3 * S, 0), (mr, 1.5 * S), (mr, 8 * S), (mr - 2 * S, 10 * S), (mr - 5 * S, 10 * S), (mr - 7 * S, 8.4 * S), (0.5 * S, 8.4 * S)], M_MEDALHA)
med.rotation_euler = (math.radians(90), 0, 0)
med.location = (mx, FRENTE - 0.0009, mz)
foto_uv(med)


# ---------- cordão torcido: dá a volta na gola, desce em V, passa atrás da medalha e termina em duas ponteiras ----------
def cordao(name, pts, r, m, passo=0.0016, n=10, fios=2):
    """Tubo torcido (seção de dois fios) ao longo de uma curva suave."""
    curva = []
    P_ = [Vector(p) for p in pts]
    for i in range(len(P_) - 1):
        p0, p1, p2, p3 = P_[max(0, i - 1)], P_[i], P_[i + 1], P_[min(len(P_) - 1, i + 2)]
        for k in range(24):
            t = k / 24
            curva.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    curva.append(P_[-1])
    # pontos igualmente espaçados (8 por volta da torção)
    fino, resto = [curva[0]], 0.0
    dp = passo / 9
    for a, b in zip(curva, curva[1:]):
        L_ = (b - a).length
        d_ = dp - resto
        while d_ < L_:
            fino.append(a.lerp(b, d_ / L_)); d_ += dp
        resto = L_ - (d_ - dp)
    up = Vector((0.13, -1, 0.21)).normalized()
    N_ = 16
    aneis_ = []
    for i, p in enumerate(fino):
        t = (fino[min(i + 1, len(fino) - 1)] - fino[max(i - 1, 0)]).normalized()
        u = (up - t * up.dot(t)).normalized(); up = u
        v = t.cross(u)
        giro_ = 2 * math.pi * i * dp / passo / fios
        aneis_.append([tuple(p + (u * math.cos(a) + v * math.sin(a)) * r * (0.86 + 0.14 * abs(math.cos(fios * (a - giro_) / 1)) ** 0.6))
                       for a in [2 * math.pi * k / N_ for k in range(N_)]])
    return malha(name, aneis_, m=m)


rc = 5.6 * S
zc = Z(643)
rg = 99 * S
volta = [(XC + rg * math.sin(a), rg * -math.cos(a), zc) for a in [math.radians(g) for g in range(84, 277, 12)]]
yv = FRENTE - rc - 0.0002


def queda(pts):
    """Desce da gola até a medalha encostado na gola e na quina arredondada do ombro (raio RB), sem entrar no vidro."""
    R_ = (RB + 0.6) * S + rc
    out = []
    for k in range(43):
        f = k / 42 * (len(pts) - 1); i = min(int(f), len(pts) - 2); q0, q1, q2, q3 = (pts[max(0, min(len(pts) - 1, i + d))] for d in (-1, 0, 1, 2))
        u = f - i
        x, y = (0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(q0, q1, q2, q3))
        gx = X(x) - XC
        d_ = -math.sqrt(max(0.0, rg * rg - gx * gx)) if y < 662 else 0.0      # por fora da gola
        dv = RB * S - (y - interp(OMBRO, abs(x - CXV))) * S          # altura sobre o centro da quina
        if dv <= 0:
            d_ = yv
        elif dv < R_:
            d_ = min(d_, -(D / 2 - RB * S) - math.sqrt(R_ * R_ - dv * dv))
        out.append((X(x), max(d_, yv - 0.0006), Z(y)))
    return out


cord_ = cordao("J40_Cordao0", list(reversed(queda(CORDAO_DIR))) + volta[1:-1] + queda(CORDAO_ESQ), rc, M_CORDAO)
foto_uv(cord_)
# a volta por trás da gola não aparece na foto: usa a trama do trecho reto da corda (indo e voltando por ele)
qa, qb = Vector((1040, 651)), Vector((1016, 673))
Lq = (qb - qa).length; dq = (qb - qa) / Lq; nq_ = Vector((-dq.y, dq.x))
lay_ = cord_.data.uv_layers["Foto"]
for l_ in cord_.data.loops:
    c_ = cord_.data.vertices[l_.vertex_index].co
    if c_.y > -0.0085 and c_.z > Z(650):
        i_, k_ = divmod(l_.vertex_index, 16)
        s_ = (i_ * 0.0016 / 9 / S) % (2 * Lq); s_ = s_ if s_ < Lq else 2 * Lq - s_
        p_ = qa + dq * s_ + nq_ * (4.2 * math.cos(2 * math.pi * k_ / 16))
        lay_.data[l_.index].uv = ((p_.x - 700) / 610, 1 - (p_.y - 340) / 1100)
perspectiva(cord_)
for i, (fio, (a_, b_)) in enumerate(zip(FIOS, PONTEIRAS)):
    foto_uv(cordao(f"J40_CordaoPonta{i}", [(X(x), yv, Z(y)) for x, y in fio], 4.8 * S, M_CORDAO))
    a = Vector((X(a_[0]), FRENTE - 9.6 * S, Z(a_[1]))); b = Vector((X(b_[0]), FRENTE - 9.6 * S, Z(b_[1])))
    pt = torno(f"J40_Ponteira{i}", [(5 * S, 0), (8 * S, 0), (9.1 * S, 1 * S), (9.1 * S, (b - a).length - 1 * S), (8 * S, (b - a).length)], M_PONTA, n=40)
    pt.rotation_mode = "QUATERNION"
    pt.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(b - a)
    pt.location = a
    foto_uv(pt)

# ---------- emblema do sol: contorno real em relevo, com a gravação da foto ----------
pts = json.load(open(os.path.join(PASTA, "texturas", "j40_sol_contorno.json")))
sx, sz = X(1005), Z(1023)
ESP_SOL = 0.0013
bm = bmesh.new()
from mathutils.geometry import tessellate_polygon
q = [(x * S, y * S) for x, y in pts]


def anel(p, y):
    return [bm.verts.new((sx + a, FRENTE - y, sz + b)) for a, b in p]


a0, a1, a2 = anel(q, 0.0), anel(q, ESP_SOL * 0.6), anel(recuar(q, 1.1 * S), ESP_SOL)
nq = len(q)
for a, b in ((a0, a1), (a1, a2)):
    for i in range(nq):
        bm.faces.new([a[i], a[(i + 1) % nq], b[(i + 1) % nq], b[i]])
for t in tessellate_polygon([[Vector((v.co.x, v.co.z, 0)) for v in a2]]):
    bm.faces.new([a2[i] for i in t])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
uv = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    f.smooth = True
    for l in f.loops:
        l[uv].uv = (((l.vert.co.x - sx) / S + 115) / 230, ((l.vert.co.z - sz) / S + 115) / 230)
me = bpy.data.meshes.new("J40_SolGravura"); bm.to_mesh(me); bm.free()
sol = link(bpy.data.objects.new("J40_SolGravura", me), M_SOL)
foto_uv(sol)
normais_por_area(sol, 40)

# ---------- texto (adesivo com a fonte original) ----------
adesivo("J40_Texto", 310 * S, 115 * S, (X(1005), FRENTE - 0.00005, Z(1192.5)), M_TEXTO)

bpy.context.view_layer.update()                     # sem isto a vitrine mede o adesivo na escala errada
print("ok:", len(col.objects), "objetos | corpo", round(2 * HW * S, 4), "x", D, "x", round(H, 4),
      "| altura total", round(Z(369.4), 4), "| base da tampa", round(Z(622) * 1000, 1), "mm")
