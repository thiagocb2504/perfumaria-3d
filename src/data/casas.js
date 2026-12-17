import casas from './casas.json'

// Só nome, endereço e campeão de cada casa (gerado por scripts/montar_perfumes.py).
// A página inicial, o menu e o carrossel usam este resumo; os dados completos
// (histórias e notas) ficam em dados.js, que só carrega junto com a página da casa.
export const CASAS = casas
