// Conta da "vitrine": onde a imagem renderizada do frasco fica na tela e qual quadro mostrar.
// Sem three.js: a página da casa usa isto para desenhar o frasco na hora (o 3D só entra depois, para a borrifada).
import { SEQUENCIA } from './sequencia.js'

// 0 -> 1 entre a e b, com começo e fim bem macios (smootherstep), igual ao Frasco 3D antigo
export function rampa(s, [a, b]) {
  const x = Math.min(1, Math.max(0, (s - a) / (b - a)))
  return x * x * x * (x * (x * 6 - 15) + 10)
}

// posição da tampa na sequência: 0 = no frasco, 1 = pousada na pedra (a volta usa os mesmos quadros)
export function posicaoTampa(s) {
  return rampa(s, SEQUENCIA.tiraTampa) * (1 - rampa(s, SEQUENCIA.poeTampa))
}

/**
 * info: medidas da imagem vindas do Blender (vitrines.json); larg/alt: tamanho da área (px CSS).
 * Devolve a escala k (px da tela por px da imagem) e o canto de cima à esquerda da imagem (x0, y0).
 * PC: frasco à direita do texto, com a mesma altura na tela que o 3D antigo (43% da altura).
 * Celular: pedra centralizada e frasco na parte de cima da tela.
 */
export function enquadrar(info, larg, alt, celular) {
  const alturaFrasco = info.frasco_base[1] - info.frasco_topo[1]
  const [pEsq, pDir] = info.pedra
  const largPedra = pDir - pEsq
  if (!celular) {
    const k = Math.min((0.41 * alt) / alturaFrasco, (0.46 * larg) / largPedra)
    const baseX = larg * 0.63
    const baseY = alt * 0.7 // a tampa sobe bastante: espaço até o menu no topo
    return { k, x0: baseX - info.frasco_centro_x * k, y0: baseY - info.frasco_base[1] * k }
  }
  const k = Math.min((0.36 * alt) / alturaFrasco, (0.9 * larg) / largPedra)
  const centroY = alt * 0.33
  return { k, x0: larg / 2 - ((pEsq + pDir) / 2) * k, y0: centroY + (alturaFrasco * k) / 2 - info.frasco_base[1] * k }
}
