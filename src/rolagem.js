// Estado da rolagem compartilhado entre o HTML (GSAP) e a cena 3D (useFrame).
// Fica fora do React de propósito: muda a cada quadro e não deve re-renderizar componentes.
// s = posição na sequência do frasco, em "segundos" (ver SEQUENCIA em Frasco.jsx).
export const rolagem = { s: 0 }
