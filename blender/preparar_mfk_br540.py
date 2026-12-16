"""Prepara as texturas do Maison Francis Kurkdjian Baccarat Rouge 540 (EDP 70 ml) — rodar no Ubuntu, com Pillow.

Entradas:
  referencias/mfk_br540_1.png  packshot oficial de frente (franciskurkdjian.com, 2000 x 2000, fundo transparente)
  monograma MFK: caminho vetorial oficial do logo do site (viewBox 66 x 66), copiado abaixo
Saídas (pasta texturas/):
  mfk_rotulo.png      rótulo da frente recortado da foto (face plana: sem desenrolar)
  mfk_rotulo_mr.png   glTF metal/rugosidade (G = rugosidade, B = metal): ouro em folha = metal, papel vermelho = fosco
  mfk_monograma_normal.png  relevo do monograma no topo da tampa (padrão OpenGL/glTF)
"""
import math, os, re
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")

# ---------- rótulo ----------
# medido: papel vermelho x 768-1221 / y 1136-1591; borda dourada de ~15 px em volta -> rótulo 752-1237 / 1119-1608
ROT = (752, 1119, 1237, 1608)
foto = Image.open(os.path.join(REF, "mfk_br540_1.png")).convert("RGBA")
fundo = Image.new("RGBA", foto.size, (255, 255, 255, 255))
fundo.alpha_composite(foto)
rot = fundo.convert("RGB").crop(ROT).resize((1024, round(1024 * (ROT[3] - ROT[1]) / (ROT[2] - ROT[0]))), Image.LANCZOS)

G_PAPEL = float(os.environ.get("MFK_G_PAPEL", "1.0"))    # ganho do papel vermelho (calibrado pela prévia)
G_OURO = float(os.environ.get("MFK_G_OURO", "1.0"))      # ganho do ouro (metal: cor = refletância)
px = rot.load()
mr = Image.new("RGB", rot.size)
mp = mr.load()
w, h = rot.size


def e_ouro(p):
    r, g, b = p
    return r > 120 and g > 0.55 * r and r - b > 60


for y in range(h):
    for x in range(w):
        p = px[x, y]
        if e_ouro(p):
            k = G_OURO
            mp[x, y] = (0, round(0.30 * 255), 255)
        else:
            k = G_PAPEL
            mp[x, y] = (0, round(0.65 * 255), 0)
        px[x, y] = tuple(min(255, round(v * k)) for v in p)
mr = mr.filter(ImageFilter.GaussianBlur(0.6))
rot.save(os.path.join(OUT, "mfk_rotulo.png"))
mr.save(os.path.join(OUT, "mfk_rotulo_mr.png"))
print("rótulo", rot.size)

# ---------- monograma (relevo) ----------
CAMINHO = ("M65.895 0v65.896H0V0h65.895zm-.752.753H.753v64.39h64.39V.753zM14.117 11.145l14.781 19.039V13.843h-8.102"
           "v-2.698h10.807l-.004 43.613h-2.7V32.23L15.157 54.741H7.865l14.82-24.327-14.78-19.269h6.212zm30.991 0v2.698"
           "h-8.103v16.342L51.8 11.145h6.21L43.22 30.414l14.805 24.327h-7.32l-13.7-22.46v22.477h-2.701l-.001-43.613h10.805z")


def contornos(d):
    """Lê um caminho SVG só de retas (M m L l H h V v Z z) e devolve a lista de polígonos."""
    toks = re.findall(r"[MmLlHhVvZz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    polys, cur, x, y, i, cmd, inicio = [], [], 0.0, 0.0, 0, None, (0.0, 0.0)
    while i < len(toks):
        t = toks[i]
        if re.fullmatch(r"[A-Za-z]", t):
            cmd = t
            i += 1
            if cmd in "Zz":
                if cur:
                    polys.append(cur)
                cur, (x, y) = [], inicio
            continue
        n = lambda k: float(toks[i + k])
        if cmd in "Mm":
            if cur:
                polys.append(cur)
            x, y = (n(0), n(1)) if cmd == "M" else (x + n(0), y + n(1))
            inicio, cur = (x, y), [(x, y)]
            cmd = "L" if cmd == "M" else "l"
            i += 2
        elif cmd in "Ll":
            x, y = (n(0), n(1)) if cmd == "L" else (x + n(0), y + n(1))
            cur.append((x, y)); i += 2
        elif cmd in "Hh":
            x = n(0) if cmd == "H" else x + n(0)
            cur.append((x, y)); i += 1
        elif cmd in "Vv":
            y = n(0) if cmd == "V" else y + n(0)
            cur.append((x, y)); i += 1
    if cur:
        polys.append(cur)
    return polys


N = 1024
MARGEM = 0.04                     # o monograma ocupa toda a textura (o tamanho na tampa é dado pelo UV)
esc = N * (1 - 2 * MARGEM) / 65.9
alt = Image.new("L", (N, N), 0)
dr = ImageDraw.Draw(alt)
polys = contornos(CAMINHO)
# 0 e 1 = moldura quadrada (linha fina no logo; na tampa a moldura é um filete em relevo mais largo, ver foto de cima)
quadro = [(N * MARGEM + px_ * esc, N * MARGEM + py_ * esc) for px_, py_ in polys[0]]
lado = max(p[0] for p in quadro) - min(p[0] for p in quadro)
esp = lado * 0.035
x0q, y0q = min(p[0] for p in quadro), min(p[1] for p in quadro)
dr.rectangle([x0q, y0q, x0q + lado, y0q + lado], fill=255)
dr.rectangle([x0q + esp, y0q + esp, x0q + lado - esp, y0q + lado - esp], fill=0)
for pg in polys[2:]:                                  # as duas letras K espelhadas
    dr.polygon([(N * MARGEM + px_ * esc, N * MARGEM + py_ * esc) for px_, py_ in pg], fill=255)
alt = alt.filter(ImageFilter.GaussianBlur(2.2))       # cantos levemente arredondados da gravação
a = alt.load()
nm = Image.new("RGB", (N, N))
nmp = nm.load()
FORCA = 3.0
for yy in range(N):
    for xx in range(N):
        dx = (a[min(N - 1, xx + 1), yy] - a[max(0, xx - 1), yy]) / 255 * FORCA
        dy = (a[xx, min(N - 1, yy + 1)] - a[xx, max(0, yy - 1)]) / 255 * FORCA
        nx, ny, nz = -dx, dy, 1.0                     # OpenGL: +Y para cima (linha da imagem cresce para baixo)
        k = math.sqrt(nx * nx + ny * ny + nz * nz)
        nmp[xx, yy] = (round((nx / k * 0.5 + 0.5) * 255), round((ny / k * 0.5 + 0.5) * 255), round((nz / k * 0.5 + 0.5) * 255))
nm.save(os.path.join(OUT, "mfk_monograma_normal.png"))
alt.save(os.path.join(OUT, "mfk_monograma_altura.png"))
print("monograma", len(polys), "contornos")
