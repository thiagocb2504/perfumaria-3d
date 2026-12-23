// Tempos da animação do frasco (em "segundos de rolagem"), compartilhados entre
// a página (GSAP, que leva a rolagem de 0 até a duração), o frasco (FrascoVitrine) e a borrifada em 3D.
// Fica num arquivo sem three.js para a página não precisar esperar o 3D carregar.
export const SEQUENCIA = {
  duracao: 12,
  desloca: [0.2, 2.4], // frasco vai para a direita, abrindo espaço para o texto à esquerda
  tiraTampa: [0.4, 5.0], // tampa sobe devagar, faz um arco e pousa em pé na bancada (bem lento: como na mão)
  disparos: [5.7, 7.1], // duas apertadas no bico
  poeTampa: [8.2, 11.8], // tampa volta pelo mesmo caminho e encaixa
}
