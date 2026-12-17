"""Sequência da vitrine: a tampa sai do frasco, faz um arco e pousa em pé na pedra (o site troca as imagens
conforme a rolagem; a volta da tampa usa as mesmas imagens ao contrário).

Rodar dentro do Blender DEPOIS do vitrine.py (cena "Vitrine" pronta). Definir antes do exec:
  PREFIXO = "MFK"            prefixo dos objetos do frasco (<PREFIXO>_Tampa, <PREFIXO>_Bico)
  SLUG    = "mfk"            pasta de saída: blender/sequencias/<SLUG>/
  QUADROS = 24               quantos quadros de u = 0 (tampa no lugar) até u = 1 (tampa pousada)
Caminho da tampa como na mão: sobe devagar até soltar do bico, arco macio para o lado, paira e assenta devagar.
Os quadros são renderizados um por vez por um timer (o Blender continua respondendo entre um e outro);
cada quadro vira <SLUG>/q<NN>.png e no fim sai <SLUG>/info.json com as medidas para o site.
"""
import bpy, json, math, os
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

G = globals()
PREFIXO = G.get("PREFIXO", "MFK")
SLUG = G.get("SLUG", "mfk")
QUADROS = int(G.get("QUADROS", 24))
SO = G.get("SO")                       # opcional: lista de índices a renderizar (testes)
BASE = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender\sequencias"
PASTA = os.path.join(BASE, SLUG)
os.makedirs(PASTA, exist_ok=True)

sc = bpy.data.scenes["Vitrine"]
sc.view_layers[0].update()          # câmera recém-movida: sem isto a projeção usa a posição antiga
tampa = bpy.data.objects[PREFIXO + "_Tampa"]
bico = bpy.data.objects.get(PREFIXO + "_Bico")
corpo = bpy.data.objects[PREFIXO + "_Corpo"]

# peças que saem junto com a tampa (pedra preciosa, aba, botão... — ver TAMPAS em bicos_atomizadores.py)
PECAS = [bpy.data.objects[n] for n in G.get("PECAS_TAMPA", [PREFIXO + "_Tampa"]) if n in bpy.data.objects]
for ob_ in PECAS:
    if "_vit_m0" not in ob_:
        ob_["_vit_m0"] = [v for linha in ob_.matrix_world for v in linha]
    ob_.matrix_world = Matrix([ob_["_vit_m0"][i * 4:(i + 1) * 4] for i in range(4)])
M0 = Matrix([tampa["_vit_m0"][i * 4:(i + 1) * 4] for i in range(4)])


def colocar(delta):
    for ob_ in PECAS:
        ob_.matrix_world = delta @ Matrix([ob_["_vit_m0"][i * 4:(i + 1) * 4] for i in range(4)])


def caixa(ob, m=None):
    m = m or ob.matrix_world
    pts = [m @ Vector(c) for c in ob.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


cmin, cmax = caixa(corpo)
tmin, tmax = caixa(tampa, M0)
centro_t = (tmin + tmax) / 2
larg_corpo = cmax.x - cmin.x
larg_tampa = tmax.x - tmin.x
folga = larg_corpo * 0.16                               # igual ao site antigo
DX = cmax.x + folga + larg_tampa / 2 - centro_t.x       # pousa à direita do frasco
DZ = -(tmin.z - cmin.z)                                 # base da tampa na altura da base do frasco (tampo da pedra)
SUB = float(G.get("SUBIDA", 0.03))


def bezier(t, a, b, c, d):
    u = 1 - t
    return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c + t * t * t * d


def suave(a, b, u):
    x = min(1.0, max(0.0, (u - a) / (b - a)))
    return x * x * x * (x * (x * 6 - 15) + 10)


SOLTA = float(G.get("SOLTA", 0.014))    # quanto a tampa sobe reto antes de ir para o lado (passa do bico: ~8 mm)
PAIRA = float(G.get("PAIRA", 0.005))    # para um pouco acima da pedra e desce devagar no fim
ARCO = float(G.get("ARCO", 0.010))      # altura extra do arco


def pose(u):
    """Movimento de mão: puxa devagar para cima (u 0-0,32), leva para o lado num arco macio e para
    alguns mm acima da pedra (0,28-0,86), depois desce devagar e assenta (0,84-1). Inclina pouco no caminho."""
    t = suave(0.28, 0.86, u)                            # parte lateral
    x = DX * t
    z = SOLTA * suave(0.0, 0.32, u)
    z += ARCO * math.sin(math.pi * t)                   # arco
    z += (DZ + PAIRA - SOLTA) * suave(0.48, 0.86, u)    # só desce depois de estar longe do bico
    z -= PAIRA * suave(0.84, 1.0, u)                    # assenta
    giro = -0.10 * math.sin(math.pi * t)                # inclina um pouco no caminho, como na mão
    # gira em torno do centro da tampa (o site gira em -Z da tela = em torno do eixo Y do Blender, frente -Y)
    return (Matrix.Translation(centro_t + Vector((x, 0, z))) @ Matrix.Rotation(-giro, 4, "Y")
            @ Matrix.Translation(-centro_t))


def px(p):
    v = world_to_camera_view(sc, sc.camera, p)
    r = sc.render
    w, h = r.resolution_x * r.resolution_percentage / 100, r.resolution_y * r.resolution_percentage / 100
    return [round(v.x * w, 1), round((1 - v.y) * h, 1)]


# medidas para o site: tamanho da imagem, base e topo do frasco, furo do bico e direção do jato (em px)
r = sc.render
info = {
    "quadros": QUADROS,
    "largura": round(r.resolution_x * r.resolution_percentage / 100),
    "altura": round(r.resolution_y * r.resolution_percentage / 100),
    "frasco_base": px(Vector((0, cmin.y, cmin.z))),
    "frasco_topo": px(Vector((0, tmin.y, tmax.z))),
    "frasco_centro_x": px(Vector(((cmin.x + cmax.x) / 2, cmin.y, cmin.z)))[0],
}
pedra = bpy.data.objects.get("Vit_Pedra")
if pedra:
    pmin, pmax = caixa(pedra)
    info["pedra"] = [px(Vector((pmin.x, pmin.y, pmin.z)))[0], px(Vector((pmax.x, pmin.y, pmin.z)))[0],
                     px(Vector((pmin.x, pmin.y, pmin.z)))[1]]          # esquerda, direita e base (px)
b = Vector(bico["bocal_mm"]) * 0.001 if bico and "bocal_mm" in bico else None   # furo do bico (bicos_atomizadores.py)
if b is None and bico:
    bmin, bmax = caixa(bico)
    b = Vector((bmin.x, (bmin.y + bmax.y) / 2, bmax.z - (bmax.z - bmin.z) * 0.3))
if b is not None:
    info["bico"] = px(b)
    info["bico_ponta"] = px(b + Vector((-0.01, 0, 0)))   # 1 cm para a esquerda (direção do furo)
    info["px_por_metro"] = round(math.dist(info["bico"], info["bico_ponta"]) * 100, 1)
with open(os.path.join(PASTA, "info.json"), "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
print("info", info)

# região que muda entre os quadros: o caminho todo da tampa + o tampo da pedra embaixo dela (sombra e reflexo).
# O quadro 0 sai inteiro; os outros só nessa região (bem mais rápido) e o script do site junta com o quadro 0.
pts = []
for i in range(41):
    mu = pose(i / 40) @ M0
    a_, b_ = caixa(tampa, mu)
    for x in (a_.x, b_.x):
        for z in (a_.z, b_.z):
            pts.append(px(Vector((x, cmin.y, z))))
            pts.append(px(Vector((x, -cmin.y, z))))
if pedra:
    for x in (tmin.x, cmax.x + folga + larg_tampa + 0.01):
        pts.append(px(Vector((x, pmin.y, pmax.z))))            # borda da frente do tampo
M = 14
W, H = info["largura"], info["altura"]
reg = [max(0, min(p[0] for p in pts) - M), max(0, min(p[1] for p in pts) - M),
       min(W, max(p[0] for p in pts) + M), min(H, max(p[1] for p in pts) + M)]
info["regiao"] = [round(v) for v in reg]
with open(os.path.join(PASTA, "info.json"), "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
print("região", info["regiao"])

fila = list(SO) if SO is not None else list(range(QUADROS))
bpy.app.driver_namespace["vit_fila"] = fila             # para parar: bpy.app.driver_namespace["vit_fila"].clear()
AMOSTRAS_REG = int(G.get("AMOSTRAS_REG", sc.cycles.samples))
AMOSTRAS_0 = sc.cycles.samples
if G.get("RENDER", True):
    def proximo():
        if not fila:
            colocar(Matrix.Identity(4))
            sc.render.use_border = False
            sc.cycles.samples = AMOSTRAS_0
            print("sequência pronta em", PASTA)
            return None
        k = fila.pop(0)
        u = k / (QUADROS - 1)
        colocar(pose(u))
        inteiro = k == 0 or G.get("INTEIRO", False)
        sc.render.use_border = not inteiro
        sc.render.use_crop_to_border = False
        sc.cycles.samples = AMOSTRAS_0 if inteiro else AMOSTRAS_REG
        x0_, y0_, x1_, y1_ = info["regiao"]
        sc.render.border_min_x, sc.render.border_max_x = x0_ / W, x1_ / W
        sc.render.border_min_y, sc.render.border_max_y = 1 - y1_ / H, 1 - y0_ / H
        sc.render.filepath = os.path.join(PASTA, f"q{k:02d}.png")
        bpy.ops.render.render(write_still=True, scene=sc.name)
        return 0.05
    bpy.app.driver_namespace["vit_proximo"] = proximo
    bpy.app.timers.register(proximo, first_interval=0.1)
