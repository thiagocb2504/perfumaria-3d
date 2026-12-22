"""Vitrine com a tampa SEPARADA (versão 2 da animação): em vez de um quadro inteiro por posição, sai
  inicio.png  frasco com a tampa no lugar (u = 0)          sem.png  frasco sem a tampa (só o bico)
  fim.png     tampa pousada na pedra, com reflexo (u = 1)   tNN.png  só a tampa, recortada, em N posições
e o caminho exato da tampa na imagem (centro e inclinação em px, 201 pontos). O site desenha o frasco sem
tampa e move/gira o recorte da tampa pelo caminho contínuo: sem saltos e sem "tampa dupla" em nenhuma rolagem.

Rodar dentro do Blender DEPOIS do vitrine.py (cena "Vitrine" pronta). Definir antes do exec:
  PREFIXO, SLUG, PECAS_TAMPA (como no vitrine_sequencia.py), N_TAMPAS = 24
Renderiza um arquivo por vez num timer (o Blender continua respondendo entre um e outro).
"""
import bpy, json, math, os
from mathutils import Matrix, Vector

G = globals()
P = r"\\wsl.localhost\Ubuntu-26.04\home\thiagobrito\perfumaria-3d\blender"
N = int(G.get("N_TAMPAS", 24))
g = dict(__name__="s", PREFIXO=G["PREFIXO"], SLUG=G["SLUG"], QUADROS=2, RENDER=False,
         PECAS_TAMPA=G.get("PECAS_TAMPA", [G["PREFIXO"] + "_Tampa"]))
exec(open(P + r"\vitrine_sequencia.py", encoding="utf-8").read(), g)
sc, pose, px, colocar, PECAS, M0, info, PASTA = (g[k] for k in ("sc", "pose", "px", "colocar", "PECAS", "M0", "info", "PASTA"))
centro_t, tmin, tmax = g["centro_t"], g["tmin"], g["tmax"]
for f in os.listdir(PASTA):
    if f.endswith(".png"):
        os.remove(os.path.join(PASTA, f))
W, H = info["largura"], info["altura"]
EIXO = Vector((0, 0, (tmax.z - tmin.z) / 2))


def centro_e_angulo(u):
    """Centro da tampa (px) e inclinação na tela (graus, horário = positivo, como no canvas)."""
    d = pose(u)
    c = px(d @ centro_t)
    e = px(d @ (centro_t + EIXO))
    return c, math.degrees(math.atan2(e[0] - c[0], c[1] - e[1]))


# caminho contínuo para o site
caminho = {"u": [], "x": [], "y": [], "a": []}
for j in range(201):
    u = j / 200
    c, a = centro_e_angulo(u)
    caminho["u"].append(round(u, 4)); caminho["x"].append(c[0]); caminho["y"].append(c[1]); caminho["a"].append(round(a, 3))

# posições dos recortes: espaçadas pelo comprimento do caminho na tela (onde a tampa anda rápido, mais recortes)
fino = [j / 1000 for j in range(1001)]
pts = [centro_e_angulo(u)[0] for u in fino]
acum = [0.0]
for p0, p1 in zip(pts, pts[1:]):
    acum.append(acum[-1] + math.dist(p0, p1) + 0.0001)
us_t = []
for k in range(N):
    alvo = acum[-1] * k / (N - 1)
    i = min(range(len(acum)), key=lambda i: abs(acum[i] - alvo))
    us_t.append(fino[i])


def caixa_px(u):
    """Retângulo (px inteiros) que contém todas as peças da tampa na pose u, com folga."""
    d = pose(u)
    xs, ys = [], []
    for ob in PECAS:
        m = d @ Matrix([ob["_vit_m0"][i * 4:(i + 1) * 4] for i in range(4)])
        for cnt in ob.bound_box:
            q = px(m @ Vector(cnt))
            xs.append(q[0]); ys.append(q[1])
    F = 10
    return [max(0, int(min(xs)) - F), max(0, int(min(ys)) - F), min(W, int(max(xs)) + F + 1), min(H, int(max(ys)) + F + 1)]


tampas = []
for k, u in enumerate(us_t):
    c, a = centro_e_angulo(u)
    x0, y0, x1, y1 = caixa_px(u)
    tampas.append(dict(u=round(u, 4), x=c[0], y=c[1], a=round(a, 3), ox=x0, oy=y0, w=x1 - x0, h=y1 - y0))
info.update(modo="tampa", caminho=caminho, tampas=tampas)
info.pop("regiao", None)
info.pop("quadros", None)
with open(os.path.join(PASTA, "info.json"), "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False)
print("tampa: caminho e", N, "recortes medidos")

# ---------- fila de renders ----------
chao = bpy.data.objects.get("Vit_Chao")
AMOSTRAS = sc.cycles.samples
AMOSTRAS_T = int(G.get("AMOSTRAS_TAMPA", 32))
fila = [("inicio", 0.0, "inteiro"), ("sem", 0.0, "sem"), ("fim", 1.0, "inteiro")] + [(f"t{k:02d}", u, "tampa") for k, u in enumerate(us_t)]
bpy.app.driver_namespace["vit_fila"] = fila if G.get("RENDER", True) else []


def render(nome, u, tipo):
    colocar(pose(u))
    r = sc.render
    r.use_border = False
    r.use_crop_to_border = False
    sc.cycles.samples = AMOSTRAS
    escondidos, cam_off = [], []
    if tipo == "sem":
        for ob in PECAS:
            escondidos.append((ob, ob.hide_render)); ob.hide_render = True
    if tipo == "tampa":
        # só a tampa aparece para a câmera; o resto continua nos reflexos e na luz
        for ob in sc.objects:
            if ob in PECAS or ob.type != "MESH":
                continue
            cam_off.append((ob, ob.visible_camera)); ob.visible_camera = False
        if chao:
            escondidos.append((chao, chao.hide_render)); chao.hide_render = True
        x0, y0, x1, y1 = caixa_px(u)
        r.use_border = True
        r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = x0 / W, x1 / W
        r.border_min_y, r.border_max_y = 1 - y1 / H, 1 - y0 / H
        sc.cycles.samples = AMOSTRAS_T
    r.filepath = os.path.join(PASTA, nome + ".png")
    try:
        bpy.ops.render.render(write_still=True, scene=sc.name)
    finally:
        for ob, v in escondidos:
            ob.hide_render = v
        for ob, v in cam_off:
            ob.visible_camera = v
        r.use_border = False
        r.use_crop_to_border = False


if G.get("RENDER", True):
    def proximo():
        if not fila:
            colocar(Matrix.Identity(4))
            sc.cycles.samples = AMOSTRAS
            print("tampa pronta em", PASTA)
            return None
        render(*fila.pop(0))
        return 0.05
    bpy.app.driver_namespace["vit_proximo"] = proximo
    bpy.app.timers.register(proximo, first_interval=0.1)
