"""Mapa de relevo do aço escovado da tampa do Oud Maracujá: riscos finos verticais (direção do escovado na foto).
Saída: texturas/mc_escovado_normal.png (padrão OpenGL/glTF), repete em volta da tampa."""
import math, os, random
from PIL import Image, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__))
L, A = 1024, 256
random.seed(7)
alt = Image.new("L", (L, A), 128)
px = alt.load()
linhas = [random.gauss(0, 1) for _ in range(L)]
for x in range(L):
    for y in range(A):
        px[x, y] = max(0, min(255, round(128 + 28 * linhas[x] + random.gauss(0, 4))))
alt = alt.filter(ImageFilter.BoxBlur(0.6))
ap = alt.load()
n = Image.new("RGB", (L, A))
npx = n.load()
for y in range(A):
    for x in range(L):
        dx = (ap[(x + 1) % L, y] - ap[(x - 1) % L, y]) / 255
        nx, ny, nz = -dx * 1.2, 0.0, 1.0
        k = math.sqrt(nx * nx + nz * nz)
        npx[x, y] = (round((nx / k * 0.5 + 0.5) * 255), 128, round((nz / k * 0.5 + 0.5) * 255))
n.save(os.path.join(AQUI, "texturas", "mc_escovado_normal.png"))
print("escovado pronto")
