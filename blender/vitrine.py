"""Cena "Vitrine": o frasco campeão de uma casa em cima de uma prateleira de pedra, como vai aparecer no site.

O site mostra imagens renderizadas aqui (Cycles), em vez do 3D ao vivo: vidro, líquido e metal ficam iguais
às prévias aprovadas. Fundo transparente (a página creme aparece atrás) e uma sombra macia embaixo da pedra.

Uso dentro do Blender (definir antes do exec):
  COLECAO  = "MFK_BaccaratRouge540"     coleção do frasco
  ESTUDIO  = "PrevX_Ciclorama_MFK"      ciclorama de reflexos do frasco (None se não tiver)
  PEDRA    = "travertino" | "calacatta" | "emperador"
  e os mesmos ajustes de luz da prévia aprovada (L_CHAVE, L_PREENCH, L_AMB, L_CONTRA, EXPOSICAO).
"""
import bpy, math, os
from mathutils import Vector

G = globals()
PASTA = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender\previas"
# CASA = "<slug>": pega coleção, estúdio e luz aprovados de vitrine_casas.py (o que vier definido antes do exec vale mais)
if G.get("CASA"):
    _gc = {"__name__": "vitrine_casas"}
    exec(open(os.path.join(os.path.dirname(PASTA), "vitrine_casas.py"), encoding="utf-8").read(), _gc)
    _c = _gc["CASAS"][G["CASA"]]
    G.setdefault("COLECAO", _c["colecao"])
    G.setdefault("PREFIXO", _c["prefixo"])
    G.setdefault("ESTUDIO", _c["estudio"])
    for _k, _v in _c["luz"].items():
        G.setdefault(_k, _v)
COLECAO = G.get("COLECAO", "MFK_BaccaratRouge540")
ESTUDIO = G.get("ESTUDIO", ["PrevX_Ciclorama_MFK"])
if isinstance(ESTUDIO, str):
    ESTUDIO = [ESTUDIO]
PEDRA = G.get("PEDRA", "travertino")

origem = bpy.data.scenes["Scene"]
sc = bpy.data.scenes.get("Vitrine") or bpy.data.scenes.new("Vitrine")

# ---------- conteúdo: só o frasco desta casa ----------
for c in list(sc.collection.children):
    sc.collection.children.unlink(c)
sc.collection.children.link(bpy.data.collections[COLECAO])
for ob in list(sc.collection.objects):
    if not ob.name.startswith("Vit_"):
        sc.collection.objects.unlink(ob)
for _n in ESTUDIO or []:
    if _n in bpy.data.objects:
        est = bpy.data.objects[_n]
        sc.collection.objects.link(est)
        est.hide_render = False
# piso branco da prévia (só aparece através do vidro): fica dentro da pedra, que o vidro não enxerga
if G.get("PISO_BRANCO") and "Prev_PisoBranco" in bpy.data.objects:
    piso = bpy.data.objects["Prev_PisoBranco"]
    sc.collection.objects.link(piso)
    piso.hide_render = False
    piso.visible_glossy = bool(G.get("PISO_REFLEXO", False))
    piso.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"].default_value = float(G.get("L_PISO", 1.5))

# ---------- render ----------
try:
    sc.render.engine = "CYCLES"
except TypeError as e:
    print("Cycles indisponível:", e)
cy = sc.cycles
cy.samples = int(G.get("AMOSTRAS", 64))
cy.use_denoising = True
cy.device = origem.cycles.device
cy.max_bounces = cy.transmission_bounces = int(G.get("REBOTES", 32))
cy.glossy_bounces = 16
cy.filter_width = float(G.get("FILTRO", 0.8))
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = int(G.get("LARG", 1200)), int(G.get("ALT", 1000))
sc.render.resolution_percentage = int(G.get("ESCALA", 60))
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = float(G.get("EXPOSICAO", -0.8))

# ---------- mundo (igual ao da prévia: só ilumina; o fundo sai transparente) ----------
w = bpy.data.worlds.get("Vit_Mundo") or bpy.data.worlds.new("Vit_Mundo")
sc.world = w
w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
bg = nt.nodes.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (*G.get("FUNDO", (1.0, 1.0, 1.0)), 1)
bg.inputs["Strength"].default_value = float(G.get("L_AMB", 1.6))
out = nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(bg.outputs[0], out.inputs["Surface"])
LADOS = float(G.get("LADOS_ESCUROS", 0.0))   # como na prévia: o brilho refletido cai para os lados
if LADOS > 0:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = -LADOS
    som = nt.nodes.new("ShaderNodeMath"); som.operation = "ADD"; som.inputs[1].default_value = 1.0
    forca = nt.nodes.new("ShaderNodeMath"); forca.operation = "MULTIPLY"
    forca.inputs[1].default_value = float(G.get("L_AMB", 1.6))
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], ab.inputs[0])
    nt.links.new(ab.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], som.inputs[0])
    nt.links.new(som.outputs[0], forca.inputs[0])
    nt.links.new(forca.outputs[0], bg.inputs["Strength"])

# ---------- luzes (mesmas posições da prévia aprovada) ----------
ALVO = Vector((0, 0, 0.07))
def luz(nome, loc, energia, tamanho, reflexo=None, transm=None):
    ob = bpy.data.objects.get(nome)
    if not ob:
        ob = bpy.data.objects.new(nome, bpy.data.lights.new(nome, "AREA"))
    if ob.name not in sc.collection.objects:
        sc.collection.objects.link(ob)
    ob.data.energy, ob.data.size = energia, tamanho
    ob.location = loc
    ob.rotation_euler = (ALVO - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_glossy = bool(G.get("LUZ_REFLEXO", False)) if reflexo is None else reflexo
    ob.visible_transmission = bool(G.get("LUZ_TRANSMISSAO", False)) if transm is None else transm
    return ob
L_TAM = float(G.get("L_TAM", 1.2))
luz("Vit_Chave", (-0.45, -0.18, 0.10), float(G.get("L_CHAVE", 45)), L_TAM)
luz("Vit_Preench", (0.45, -0.22, 0.08), float(G.get("L_PREENCH", 20)), L_TAM)
luz("Vit_Contra", (0.0, 0.35, 0.30), float(G.get("L_CONTRA", 8)), 0.6)
# luz de cima, suave: desenha o tampo da pedra e dá o brilho do polimento (não aparece no vidro)
luz("Vit_Topo", (0.02, -0.05, 0.55), float(G.get("L_TOPO", 12)), 0.8, reflexo=False, transm=False)

# ---------- prateleira ----------
LARG, PROF = float(G.get("P_LARG", 0.19)), float(G.get("P_PROF", 0.10))
ESP = {"travertino": 0.022, "calacatta": 0.026, "emperador": 0.026}.get(PEDRA, 0.024)
ESP = float(G.get("P_ESP", ESP))
X0 = float(G.get("P_X", 0.022))      # a pedra fica um pouco à direita: a tampa pousa ali
ESCALA_CENA = 1.0
# pedra e câmera do tamanho de cada frasco (mesma proporção da MFK aprovada: 19 cm de pedra para 5,4 cm de frasco)
if G.get("PREFIXO") and G["PREFIXO"] + "_Corpo" in bpy.data.objects:
    def _caixa(nomes):
        pts = [o.matrix_world @ Vector(c) for n in nomes if n in bpy.data.objects for o in [bpy.data.objects[n]] for c in o.bound_box]
        return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
    _pf = G["PREFIXO"]
    cmin_, cmax_ = _caixa([_pf + "_Corpo"])
    tmin_, tmax_ = _caixa([_pf + "_Tampa"])
    amin_, amax_ = _caixa([o.name for o in bpy.data.collections[COLECAO].objects])
    w_ = cmax_.x - cmin_.x
    pousa_dir = cmax_.x + 0.16 * w_ + (tmax_.x - tmin_.x)      # borda direita da tampa pousada (igual ao vitrine_sequencia)
    esq, dir_ = cmin_.x - 0.85 * w_, pousa_dir + 0.95 * w_
    LARG, X0 = dir_ - esq, (esq + dir_) / 2
    PROF = max(1.86 * w_, (cmax_.y - cmin_.y) + 0.04)
    ESCALA_CENA = max((amax_.z - amin_.z) / 0.0888, LARG / 0.19)
    ESP *= w_ / 0.0537 if w_ < 0.0537 else 1.0
    G.setdefault("DIST", 0.75 * ESCALA_CENA)
    G.setdefault("ALVO_Z", 0.042 * ESCALA_CENA)
    print("pedra", round(LARG, 4), "x", round(PROF, 4), "| escala da cena", round(ESCALA_CENA, 3))

def caixa(nome, dims, loc, chanfro):
    ob = bpy.data.objects.get(nome)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    me = bpy.data.meshes.new(nome)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nome, me)
    sc.collection.objects.link(ob)
    ob.location = loc
    bv = ob.modifiers.new("Chanfro", "BEVEL")
    bv.width, bv.segments, bv.limit_method = chanfro, 4, "ANGLE"
    bv.profile = 0.6
    ob.modifiers.new("Suave", "WEIGHTED_NORMAL").keep_sharp = True
    for p in me.polygons:
        p.use_smooth = True
    return ob

pedra = caixa("Vit_Pedra", (LARG, PROF, ESP), (X0, 0.0, -ESP / 2), 0.0022)

def mat_pedra(tipo):
    m = bpy.data.materials.get("Vit_" + tipo) or bpy.data.materials.new("Vit_" + tipo)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N = nt.nodes.new
    L = nt.links.new
    out = N("ShaderNodeOutputMaterial")
    bs = N("ShaderNodeBsdfPrincipled")
    L(bs.outputs[0], out.inputs["Surface"])
    tc = N("ShaderNodeTexCoord")
    mp = N("ShaderNodeMapping")
    L(tc.outputs["Object"], mp.inputs["Vector"])
    def rampa(fac, paradas):
        r = N("ShaderNodeValToRGB")
        el = r.color_ramp.elements
        el[0].position, el[0].color = paradas[0][0], (*paradas[0][1], 1)
        el[1].position, el[1].color = paradas[-1][0], (*paradas[-1][1], 1)
        for pos, cor in paradas[1:-1]:
            e = el.new(pos); e.color = (*cor, 1)
        L(fac, r.inputs["Fac"])
        return r
    def ruido(escala, detalhe, rug, vetor=None, dim="3D"):
        t = N("ShaderNodeTexNoise")
        t.noise_dimensions = dim
        t.inputs["Scale"].default_value = escala
        t.inputs["Detail"].default_value = detalhe
        t.inputs["Roughness"].default_value = rug
        L(vetor or mp.outputs[0], t.inputs["Vector"])
        return t

    if tipo == "travertino":
        # camadas horizontais (o travertino tem veios deitados), poros escuros e tom creme-areia
        mp.inputs["Scale"].default_value = (1.0, 1.0, 9.0)      # estica o ruído na horizontal
        camadas = ruido(14, 8, 0.62)
        cor = rampa(camadas.outputs["Fac"], [(0.30, (0.56, 0.47, 0.36)), (0.50, (0.74, 0.65, 0.53)),
                                             (0.62, (0.80, 0.72, 0.60)), (0.80, (0.70, 0.60, 0.47))])
        poros = N("ShaderNodeTexVoronoi"); poros.feature = "F1"
        poros.inputs["Scale"].default_value = 260
        L(mp.outputs[0], poros.inputs["Vector"])
        furo = rampa(poros.outputs["Distance"], [(0.0, (0.0, 0.0, 0.0)), (0.10, (1.0, 1.0, 1.0))])
        mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.45
        L(cor.outputs["Color"], mix.inputs[6]); L(furo.outputs["Color"], mix.inputs[7])
        L(mix.outputs[2], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = 0.42
        bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.0004
        L(furo.outputs["Color"], bump.inputs["Height"]); L(bump.outputs[0], bs.inputs["Normal"])
    elif tipo == "calacatta":
        # mármore branco polido com veios cinza-dourados finos e ondulados
        mp.inputs["Scale"].default_value = (14.0, 14.0, 14.0)
        dist = ruido(2.2, 8, 0.6)
        onda = N("ShaderNodeTexWave"); onda.wave_type = "BANDS"; onda.bands_direction = "DIAGONAL"
        onda.inputs["Scale"].default_value = float(G.get("V_ESCALA", 0.6))
        onda.inputs["Distortion"].default_value = float(G.get("V_DIST", 14.0))
        onda.inputs["Detail"].default_value = 8
        onda.inputs["Detail Scale"].default_value = 1.6
        L(mp.outputs[0], onda.inputs["Vector"])
        veio = rampa(onda.outputs["Fac"], [(0.0, (0.0, 0.0, 0.0)), (0.012, (0.35, 0.35, 0.35)), (0.03, (1, 1, 1)), (1.0, (1, 1, 1))])
        base = rampa(dist.outputs["Fac"], [(0.3, (0.86, 0.85, 0.82)), (0.7, (0.95, 0.94, 0.91))])
        mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MIX"
        L(veio.outputs["Color"], mix.inputs["Factor"])
        mix.inputs[6].default_value = (0.42, 0.37, 0.30, 1)       # veio: cinza quente
        L(base.outputs["Color"], mix.inputs[7])
        L(mix.outputs[2], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = 0.08
        bs.inputs["Coat Weight"].default_value = 0.5
        bs.inputs["Coat Roughness"].default_value = 0.03
        bs.inputs["Subsurface Weight"].default_value = 0.08
        bs.inputs["Subsurface Radius"].default_value = (0.004, 0.004, 0.004)
    else:  # emperador: mármore marrom-café polido (o marrom da paleta), nuvens mais claras e veios finos creme
        mp.inputs["Scale"].default_value = (12.0, 12.0, 12.0)
        nuvem = ruido(1.6, 10, 0.68)
        base = rampa(nuvem.outputs["Fac"], [(0.25, (0.045, 0.028, 0.018)), (0.5, (0.11, 0.07, 0.042)),
                                           (0.66, (0.19, 0.125, 0.075)), (0.8, (0.08, 0.05, 0.03))])
        def veios(escala, dist, espessura, cor, desloc):
            mv = N("ShaderNodeMapping"); mv.inputs["Location"].default_value = desloc
            L(mp.outputs[0], mv.inputs["Vector"])
            onda = N("ShaderNodeTexWave"); onda.wave_type = "BANDS"; onda.bands_direction = "DIAGONAL"
            onda.inputs["Scale"].default_value = escala
            onda.inputs["Distortion"].default_value = dist
            onda.inputs["Detail"].default_value = 9
            onda.inputs["Detail Scale"].default_value = 1.8
            L(mv.outputs[0], onda.inputs["Vector"])
            return rampa(onda.outputs["Fac"], [(0.0, cor), (espessura, (0, 0, 0)), (1.0, (0, 0, 0))])
        v1 = veios(0.9, 16.0, 0.018, (0.62, 0.50, 0.36), (0, 0, 0))
        v2 = veios(2.2, 20.0, 0.010, (0.30, 0.22, 0.15), (3.1, 1.7, 0.4))
        m1 = N("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "SCREEN"; m1.inputs["Factor"].default_value = 1.0
        L(base.outputs["Color"], m1.inputs[6]); L(v1.outputs["Color"], m1.inputs[7])
        m2 = N("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "SCREEN"; m2.inputs["Factor"].default_value = 1.0
        L(m1.outputs[2], m2.inputs[6]); L(v2.outputs["Color"], m2.inputs[7])
        L(m2.outputs[2], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = 0.12
        bs.inputs["Specular IOR Level"].default_value = 0.35
        bs.inputs["Coat Weight"].default_value = 0.15
        bs.inputs["Coat Roughness"].default_value = 0.06
    # brilho geral da pedra (o mundo claro da prévia estoura superfícies foscas)
    k = float(G.get("P_BRILHO", 1.0))
    if k != 1.0:
        lk = bs.inputs["Base Color"].links[0]
        mul = N("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs[7].default_value = (k, k, k, 1)
        L(lk.from_socket, mul.inputs[6])
        L(mul.outputs[2], bs.inputs["Base Color"])
    return m

pedra.data.materials.clear()
pedra.data.materials.append(mat_pedra(PEDRA))
# o vidro não "enxerga" a pedra clara por transmissão: sem isso a luz rebatida da pedra entra pela base
# e o líquido âmbar fica branco (a cor do frasco tem que ser a da prévia aprovada); o reflexo continua
pedra.visible_transmission = False
# a luz de cima só ilumina a pedra (não estoura o frasco)
so = bpy.data.collections.get("Vit_SoPedra") or bpy.data.collections.new("Vit_SoPedra")
for o in list(so.objects):
    so.objects.unlink(o)
so.objects.link(pedra)
bpy.data.objects["Vit_Topo"].light_linking.receiver_collection = so

# ---------- a pedra tem sempre a mesma luz (a da MFK aprovada), seja qual for a luz do frasco ----------
# As luzes do frasco (que em algumas casas aparecem em reflexos) só iluminam o frasco; a pedra ganha cópias
# delas com a energia da MFK e sem reflexo, e o "céu" que falta (ou sobra) em relação ao mundo da MFK.
so_frasco = bpy.data.collections[COLECAO]
for n in ("Vit_Chave", "Vit_Preench", "Vit_Contra"):
    bpy.data.objects[n].light_linking.receiver_collection = so_frasco
luz("Vit_PedraChave", (-0.45, -0.18, 0.10), 45.0, 1.2, reflexo=False, transm=False)
luz("Vit_PedraPreench", (0.45, -0.22, 0.08), 20.0, 1.2, reflexo=False, transm=False)
luz("Vit_PedraContra", (0.0, 0.35, 0.30), 8.0, 0.6, reflexo=False, transm=False)
fundo_ = G.get("FUNDO", (1.0, 1.0, 1.0))
amb = float(G.get("L_AMB", 1.6)) * sum(fundo_) / 3 * (1 - 0.5 * float(G.get("LADOS_ESCUROS", 0.0)))
ceu = bpy.data.objects.get("Vit_PedraCeu")
if not ceu:
    ceu = bpy.data.objects.new("Vit_PedraCeu", bpy.data.lights.new("Vit_PedraCeu", "AREA"))
if ceu.name not in sc.collection.objects:
    sc.collection.objects.link(ceu)
ceu.data.size = 1.5
ceu.location = (X0, 0, 0.6)
ceu.rotation_euler = (0, 0, 0)            # aponta para baixo
ceu.data.energy = max(0.0, 1.6 - amb) * float(G.get("K_CEU", 7.0))
ceu.visible_glossy = ceu.visible_transmission = False
for n in ("Vit_PedraChave", "Vit_PedraPreench", "Vit_PedraContra", "Vit_PedraCeu"):
    bpy.data.objects[n].light_linking.receiver_collection = so
if amb > 1.6:                              # mundo mais claro que o da MFK: escurece a pedra na mesma proporção
    k_ = 1.6 / amb
    bs_ = next(n for n in pedra.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    nt_ = pedra.data.materials[0].node_tree
    mul_ = nt_.nodes.new("ShaderNodeMix"); mul_.data_type = "RGBA"; mul_.blend_type = "MULTIPLY"
    mul_.inputs["Factor"].default_value = 1.0; mul_.inputs[7].default_value = (k_, k_, k_, 1)
    nt_.links.new(bs_.inputs["Base Color"].links[0].from_socket, mul_.inputs[6])
    nt_.links.new(mul_.outputs[2], bs_.inputs["Base Color"])
print("pedra: mundo equivalente", round(amb, 2), "| céu extra", round(ceu.data.energy, 1))

# chão invisível que só recebe a sombra da pedra (sai como sombra transparente sobre a página)
chao = bpy.data.objects.get("Vit_Chao")
if not chao:
    me = bpy.data.meshes.new("Vit_Chao")
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    chao = bpy.data.objects.new("Vit_Chao", me)
    sc.collection.objects.link(chao)
chao.location = (X0, 0, -ESP)
chao.scale = (LARG / 2 + 0.03, PROF / 2 + 0.03, 1)      # só em volta da pedra (um chão enorme pegava sombra do céu e escurecia o fundo)
chao.is_shadow_catcher = True
# só a câmera vê o chão de sombra: se o vidro o enxergasse por transmissão, o líquido ficava branco
for att in ("visible_glossy", "visible_transmission", "visible_diffuse", "visible_volume_scatter"):
    setattr(chao, att, False)

# ---------- câmera: de frente, um pouco acima (aparece o tampo da pedra) ----------
cam = bpy.data.objects.get("Vit_Camera")
if not cam:
    cam = bpy.data.objects.new("Vit_Camera", bpy.data.cameras.new("Vit_Camera"))
    sc.collection.objects.link(cam)
cam.data.lens = float(G.get("LENTE", 120))
alvo = Vector((X0, 0, float(G.get("ALVO_Z", 0.036))))
elev = math.radians(float(G.get("ELEV", 9)))
d = Vector((0, -math.cos(elev), math.sin(elev)))
cam.location = alvo + d * float(G.get("DIST", 0.95))
cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

if G.get("RENDER", True):
    sc.render.filepath = os.path.join(PASTA, G.get("ARQUIVO", f"vitrine_{PEDRA}.png"))
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print("salvo", sc.render.filepath)
