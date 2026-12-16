"""Logo do Perfumaí nas cores do site, a partir da arte de referência (design/logo-referencia.jpg,
traço dourado sobre preto).

O traço vira transparência (alfa) e é pintado com as cores da paleta:
  public/logo.webp         marrom #4B463F, para fundos claros (navbar)
  public/logo-creme.webp   creme #F3EDE3, para o rodapé marrom
  public/favicon-*.png     ícone da aba: logo marrom com traço reforçado sobre quadrado creme
Uso: python3 scripts/preparar_logo.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
MARROM, CREME, BEGE = (0x4B, 0x46, 0x3F), (0xF3, 0xED, 0xE3), (0xD8, 0xC9, 0xB4)

src = Image.open(RAIZ / "design" / "logo-referencia.jpg").convert("RGB")
a = np.asarray(src).astype(float)
brilho = a.max(2)
# traço dourado -> alfa suave (o fundo preto tem brilho ~14; o traço chega a ~210)
alfa = np.clip((brilho - 30) / (170 - 30), 0, 1)
ys, xs = np.where(alfa > 0.15)
m = 14
caixa = (xs.min() - m, ys.min() - m, xs.max() + m, ys.max() + m)
alfa_img = Image.fromarray((alfa * 255).astype(np.uint8)).crop(caixa)

# quadrado, com o desenho centrado
lado = max(alfa_img.size)
quad = Image.new("L", (lado, lado), 0)
quad.paste(alfa_img, ((lado - alfa_img.width) // 2, (lado - alfa_img.height) // 2))
# 512 px: nítido até ~250 px na tela em telas de alta densidade
quad = quad.resize((512, 512), Image.LANCZOS)


def pintar(mascara, cor):
    img = Image.new("RGBA", mascara.size, (*cor, 0))
    img.putalpha(mascara)
    return img


pintar(quad, MARROM).save(RAIZ / "public" / "logo.webp", quality=92, method=6)
pintar(quad, CREME).save(RAIZ / "public" / "logo-creme.webp", quality=92, method=6)

# ícone da aba: em tamanho pequeno o traço fino some, então ele é engrossado
grosso = quad.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.5))
for tam in (32, 48, 180):
    fundo = Image.new("RGBA", (tam * 4, tam * 4), (0, 0, 0, 0))
    ImageDraw.Draw(fundo).rounded_rectangle((0, 0, tam * 4 - 1, tam * 4 - 1), radius=tam * 4 // 5, fill=(*CREME, 255), outline=(*BEGE, 255), width=tam // 6 or 1)
    logo = pintar(grosso, MARROM).resize((int(tam * 4 * 0.84),) * 2, Image.LANCZOS)
    off = (tam * 4 - logo.width) // 2
    fundo.alpha_composite(logo, (off, off))
    fundo.resize((tam, tam), Image.LANCZOS).save(RAIZ / "public" / f"favicon-{tam}.png", optimize=True)
print("ok")
