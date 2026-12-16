"""Prepara as texturas do Parfums de Marly Delina (EDP 75 ml) — rodar no Ubuntu, com Pillow.

Entrada: referencias/pdm_duo.png (foto oficial do Delina Travel Duo, parfums-de-marly.com, 1500 x 1500, fundo transparente):
  frasco de frente em alta (x 428-877, y 302-1224, centro x=652,5) e o spray ao lado com o brasão da marca nítido.
Saídas (pasta texturas/):
  pdm_relevo_altura.png / pdm_relevo_normal.png  moldura barroca em relevo da frente; o lado direito da foto fica atrás
      dos pingentes -> usa a metade esquerda espelhada (a moldura é simétrica)
  pdm_brasao_normal.png   brasão (cavalos + escudo 1743 + faixa) em relevo, para a face plana da tampa
  pdm_franja_normal.png   fios verticais da franja dos pingentes
  pdm_trama_normal.png    trama trançada das cabeças dos pingentes e do cordão
"""
import math, os, random
from PIL import Image, ImageChops, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
REF, OUT = os.path.join(AQUI, "referencias"), os.path.join(AQUI, "texturas")
foto = Image.open(os.path.join(REF, "pdm_duo.png")).convert("RGBA")
alfa = foto.split()[3]
fundo = Image.new("RGBA", foto.size, (255, 255, 255, 255)); fundo.alpha_composite(foto)
lum = fundo.convert("L")


def normal_de_altura(alt, forca, nome):
    a = alt.load(); w, h = alt.size
    nm = Image.new("RGB", alt.size); p = nm.load()
    for y in range(h):
        for x in range(w):
            dx = (a[min(w - 1, x + 1), y] - a[max(0, x - 1), y]) / 255 * forca
            dy = (a[x, min(h - 1, y + 1)] - a[x, max(0, y - 1)]) / 255 * forca
            nx, ny, nz = -dx, dy, 1.0
            k = math.sqrt(nx * nx + ny * ny + nz * nz)
            p[x, y] = (round((nx / k * .5 + .5) * 255), round((ny / k * .5 + .5) * 255), round((nz / k * .5 + .5) * 255))
    nm.save(os.path.join(OUT, nome))


# ---------- moldura em relevo (face da frente) ----------
CX, X0, X1, Y0, Y1 = 652.5, 428, 877, 535, 1224
reg = lum.crop((X0, Y0, X1, Y1))
dentro = alfa.crop((X0, Y0, X1, Y1)).point(lambda v: 255 if v > 250 else 0).filter(ImageFilter.MinFilter(25))
suave = reg.filter(ImageFilter.GaussianBlur(10))
alto = ImageChops.subtract(reg, suave, 1, 128)                     # passa-alta: o relevo aparece como claro/escuro
# onde há ornamento, o passa-alta tem claro E escuro fortes: |passa-alta| suavizado marca o relevo; o percentil corta o
# granulado do vidro fosco
r_ = alto.load(); d_ = dentro.load()
forca_ = Image.new("L", reg.size, 0); f_ = forca_.load()
for y in range(reg.height):
    for x in range(reg.width):
        f_[x, y] = min(255, abs(r_[x, y] - 128) * 6) if d_[x, y] else 0
forca_ = forca_.filter(ImageFilter.GaussianBlur(3))
vals = sorted(forca_.getdata())
corte = vals[int(len(vals) * float(os.environ.get("PDM_PERC_RELEVO", 0.66)))]
masc = forca_.point(lambda v: 255 if v > corte else 0).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
# simetria: metade esquerda espelhada (a direita da foto está atrás dos pingentes)
meio = round(CX - X0)
esq = masc.crop((0, 0, meio, masc.height))
masc.paste(esq.transpose(Image.FLIP_LEFT_RIGHT), (masc.width - meio, 0))
base_ = masc.filter(ImageFilter.GaussianBlur(2.5))
# detalhe interno (flores, volutas): o próprio sombreado da foto, só dentro da moldura, também espelhado
det = alto.copy()
det.paste(det.crop((0, 0, meio, det.height)).transpose(Image.FLIP_LEFT_RIGHT), (det.width - meio, 0))
b_, dt_, m2_ = base_.load(), det.load(), masc.filter(ImageFilter.GaussianBlur(1.5)).load()
alt = Image.new("L", masc.size)
a_ = alt.load()
K_DET = float(os.environ.get("PDM_DETALHE", 4.0))
for y in range(masc.height):
    for x in range(masc.width):
        a_[x, y] = max(0, min(255, round(b_[x, y] * 0.75 + (dt_[x, y] - 128) * K_DET * m2_[x, y] / 255)))
alt.paste(0, (0, 0, alt.width, 22))                  # topo: é o cordão do gargalo, não relevo
alt = alt.resize((1024, round(1024 * alt.height / alt.width)), Image.LANCZOS)
alt.save(os.path.join(OUT, "pdm_relevo_altura.png"))
normal_de_altura(alt, float(os.environ.get("PDM_FORCA_RELEVO", 2.5)), "pdm_relevo_normal.png")
print("relevo", alt.size)

# ---------- brasão (do spray: preto sobre rosa) ----------
BR = (922, 785, 1050, 897)
br = lum.crop(BR)
br = br.point(lambda v: 255 if v < 120 else 0)
lado = max(br.size)
quad = Image.new("L", (lado, lado), 0); quad.paste(br, ((lado - br.width) // 2, (lado - br.height) // 2))
quad = quad.resize((1024, 1024), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.5))
quad.save(os.path.join(OUT, "pdm_brasao_altura.png"))
normal_de_altura(quad, 3.0, "pdm_brasao_normal.png")
print("brasão ok")

# ---------- franja e trama ----------
random.seed(3)
W, H = 512, 512
fr = Image.new("L", (W, H))
fp = fr.load()
fios = [random.random() for _ in range(W)]
for x in range(W):
    b = 0.5 + 0.5 * math.sin(x / W * 2 * math.pi * 64) * (0.6 + 0.4 * fios[x])
    for y in range(H):
        fp[x, y] = round(255 * b)
normal_de_altura(fr.filter(ImageFilter.GaussianBlur(0.8)), 4.0, "pdm_franja_normal.png")
tr = Image.new("L", (W, H)); tp = tr.load()
for y in range(H):
    for x in range(W):
        u, v = x / W * 2 * math.pi * 24, y / H * 2 * math.pi * 24
        tp[x, y] = round(127 + 127 * math.sin(u + 0.6 * math.sin(v)) * math.cos(v * 0.5 + 0.6 * math.sin(u)))
normal_de_altura(tr.filter(ImageFilter.GaussianBlur(0.8)), 3.0, "pdm_trama_normal.png")
print("franja e trama ok")

# ---------- cor do brasão: cromo com os contornos do relevo escuros (na foto as bordas do relevo refletem escuro) ----------
alt_b = Image.open(os.path.join(OUT, "pdm_brasao_altura.png")).convert("L")
ab = alt_b.load(); Wb, Hb = alt_b.size
cor_b = Image.new("RGB", alt_b.size); cb = cor_b.load()
BASE_CR = float(os.environ.get("PDM_CROMO_COR", 0.88))
for y in range(Hb):
    for x in range(Wb):
        gx = ab[min(Wb - 1, x + 2), y] - ab[max(0, x - 2), y]
        gy = ab[x, min(Hb - 1, y + 2)] - ab[x, max(0, y - 2)]
        g = min(1.0, math.hypot(gx, gy) / 80)
        v = BASE_CR * (1 - 0.9 * g)
        cb[x, y] = (round(255 * v ** (1 / 2.2)),) * 3
cor_b.save(os.path.join(OUT, "pdm_brasao_cor.png"))
print("cor do brasão ok")

# ---------- tampa: a própria foto projetada na frente do cromo (base color do metal) + relevo do brasão no mesmo enquadramento ----------
# esfera da tampa na foto: centro (652,5, 412), raio ~105; recorte quadrado; cor do metal = foto / (ambiente 1,3 x exposição 0,574)
TC, TY, TR = 652.5, 412.0, 104.0
rec_t = fundo.convert("RGB").crop((round(TC - TR), round(TY - TR), round(TC + TR), round(TY + TR))).resize((1024, 1024), Image.LANCZOS)
tp_ = rec_t.load()
K_T = float(os.environ.get("PDM_K_TAMPA", 1.3 * 0.574))
for y in range(1024):
    for x in range(1024):
        tp_[x, y] = tuple(round(255 * min(1.0, ((c / 255) ** 2.2) / K_T) ** (1 / 2.2)) for c in tp_[x, y])
rec_t.save(os.path.join(OUT, "pdm_tampa_cor.png"))
# brasão na foto da tampa: caixa x 607-690, y 357-445 (centro 648,5 / 401)
alt_t = Image.new("L", (1024, 1024), 0)
br_alt = Image.open(os.path.join(OUT, "pdm_brasao_altura.png")).convert("L")
larg = round(1024 * 88 / (2 * TR))                    # o quadrado do brasão (128 px no spray) ~ 88 px na tampa
br_alt = br_alt.resize((larg, larg), Image.LANCZOS)
cx_, cy_ = (648.5 - (TC - TR)) / (2 * TR) * 1024, (401 - (TY - TR)) / (2 * TR) * 1024
alt_t.paste(br_alt, (round(cx_ - larg / 2), round(cy_ - larg / 2)))
normal_de_altura(alt_t, 2.0, "pdm_tampa_normal.png")
print("tampa ok")

# ---------- frente do corpo: rosa calibrado x detalhe do relevo da foto (claro/escuro relativo), metade esquerda espelhada ----------
ROSA_T = tuple(int(c) for c in os.environ.get("PDM_ROSA_TEX", "182,167,169").split(","))
regc = fundo.convert("RGB").crop((X0, Y0, X1, Y1))
lum_c = regc.convert("L")
msk = alfa.crop((X0, Y0, X1, Y1)).point(lambda v: 255 if v > 200 else 0)
num = Image.composite(lum_c, Image.new("L", lum_c.size, 0), msk).filter(ImageFilter.GaussianBlur(14))
den = msk.filter(ImageFilter.GaussianBlur(14))
lp_, np_, dp_, mp2 = lum_c.load(), num.load(), den.load(), msk.load()
cor_c = Image.new("RGB", regc.size, ROSA_T); cc_ = cor_c.load()
for y in range(regc.height):
    for x in range(regc.width):
        if mp2[x, y] and dp_[x, y] > 20:
            base = np_[x, y] * 255.0 / dp_[x, y]           # média local do rosa (só dentro do frasco)
            r = max(0.55, min(1.35, lp_[x, y] / max(1.0, base)))
            cc_[x, y] = tuple(min(255, round(c * r)) for c in ROSA_T)
cor_c.paste(cor_c.crop((0, 0, meio, cor_c.height)).transpose(Image.FLIP_LEFT_RIGHT), (cor_c.width - meio, 0))
cor_c.paste(ROSA_T, (0, 0, cor_c.width, 22))
cor_c = cor_c.resize((1024, round(1024 * cor_c.height / cor_c.width)), Image.LANCZOS)
cor_c.save(os.path.join(OUT, "pdm_corpo_cor.png"))
print("cor da frente ok")

# ---------- fios torcidos (franja e cordões): listras em hélice ----------
tor = Image.new("L", (256, 256)); tq = tor.load()
for y in range(256):
    for x in range(256):
        tq[x, y] = round(127 + 127 * math.sin(2 * math.pi * (x / 256 * 2 + y / 256 * 20)))
normal_de_altura(tor.filter(ImageFilter.GaussianBlur(1.0)), 3.0, "pdm_torcido_normal.png")
print("torcido ok")
