"""OBSOLETO: o fundo agora é a foto original sem texto (design/abertura-original.webp, copiada para
public/abertura.webp). Rodar este script substituiria a foto original pela versão remendada.

Prepara o fundo da página inicial a partir da arte de referência (design/abertura-referencia.png).

Tira o texto fixo ("BOAS-VINDAS AO", "Perfumaí", botão "SAIBA MAIS") e os riscos do desenho
do carrossel, preenchendo com o mármore em volta. O texto e o botão passam a ser HTML de verdade.

Uso: python3 scripts/limpar_abertura.py
Saída: public/abertura.webp
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "design" / "abertura-referencia.png"
SAIDA = RAIZ / "public" / "abertura.webp"
FADE_INICIO, FADE_FIM = 470, 615   # px da arte (768 de altura): começo e fim do degradê para o creme


def desfoque(a, sigma):
    """Desfoque gaussiano por FFT (bordas espelhadas), canal a canal."""
    p = int(sigma * 3) + 1
    h, w = a.shape[:2]
    pad = np.pad(a, ((p, p), (p, p)) + ((0, 0),) * (a.ndim - 2), mode="reflect")
    H, W = pad.shape[:2]
    fy = np.fft.fftfreq(H)[:, None]
    fx = np.fft.rfftfreq(W)[None, :]
    nucleo = np.exp(-2 * (np.pi * sigma) ** 2 * (fx**2 + fy**2))
    if a.ndim == 2:
        out = np.fft.irfft2(np.fft.rfft2(pad) * nucleo, s=(H, W))
    else:
        out = np.stack([np.fft.irfft2(np.fft.rfft2(pad[..., c]) * nucleo, s=(H, W)) for c in range(a.shape[2])], -1)
    return out[p : p + h, p : p + w]


def main():
    img = np.asarray(Image.open(ENTRADA).convert("RGB")).astype(np.float64)
    h, w = img.shape[:2]
    lum = img @ [0.299, 0.587, 0.114]
    yy, xx = np.mgrid[0:h, 0:w]
    r, g, b = img[..., 0], img[..., 1], img[..., 2]

    mascara = np.zeros((h, w), bool)
    # texto escuro sobre o mármore claro
    for x0, y0, x1, y1 in [(820, 168, 1135, 212), (712, 240, 1260, 455)]:
        caixa = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        mascara |= caixa & (lum < 212)
    # botão inteiro (borda, fundo branco e texto)
    mascara |= (xx >= 866) & (xx < 1092) & (yy >= 541) & (yy < 597)
    # riscos vermelhos e linhas pretas do desenho do carrossel
    mascara |= (r - g > 95) & (r - b > 95)
    mascara |= (lum < 48) & (yy > 588)

    m = Image.fromarray((mascara * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
    mascara = np.asarray(m) > 0

    # preenche de fora para dentro, em escalas crescentes (convolução normalizada)
    conhecido = (~mascara).astype(np.float64)
    resultado = img * conhecido[..., None]
    for sigma in [2, 4, 8, 16, 32, 64, 128]:
        peso = desfoque(conhecido, sigma)
        soma = desfoque(resultado, sigma)
        pode = (conhecido == 0) & (peso > 0.2)
        resultado[pode] = soma[pode] / peso[pode][:, None]
        conhecido[pode] = 1
    falta = conhecido == 0
    if falta.any():
        resultado[falta] = img[~mascara].mean(0)

    # devolve o grão do mármore à área preenchida
    rng = np.random.default_rng(7)
    grao = rng.normal(0, 1.6, (h, w, 1))
    resultado[mascara] += grao[mascara]

    # a faixa de baixo (y 586-768) estava coberta pelo esboço do carrossel: preenchida, fica borrada onde havia
    # frascos e flores. Ela some num degradê para o creme do site (o carrossel fica por cima dessa faixa).
    CREME = np.array([243, 237, 227], float)
    t = np.clip((yy - FADE_INICIO) / (FADE_FIM - FADE_INICIO), 0, 1)
    t = (t * t * (3 - 2 * t))[..., None]
    resultado = resultado * (1 - t) + (CREME + grao * 0.6) * t

    Image.fromarray(np.clip(resultado, 0, 255).astype(np.uint8)).save(SAIDA, quality=90, method=6)
    print(f"salvo {SAIDA.relative_to(RAIZ)} ({SAIDA.stat().st_size // 1024} KB), {mascara.mean():.1%} preenchido")


if __name__ == "__main__":
    main()
