// Contas da loja, sem banco nem rede: tudo em centavos inteiros.

export const MAX_POR_ITEM = 5
export const MAX_ITENS = 20
export const FRETE_GRATIS_A_PARTIR = 100000 // só na entrega econômica

export type TipoFrete = 'economico' | 'expresso'
export type Frete = { tipo: TipoFrete; nome: string; centavos: number; prazo: number }
export type Cupom = { codigo: string; tipo: 'percentual' | 'frete_gratis'; valor: number; minimo_centavos: number }
export type Linha = { preco_centavos: number; quantidade: number }

// Frete simulado pela região do CEP (primeiro dígito), saindo de São Paulo.
const REGIOES: Record<string, [preco: number, dias: number]> = {
  0: [1490, 3], // Grande São Paulo
  1: [1690, 4], // interior de SP
  2: [2190, 5], // RJ e ES
  3: [2190, 5], // MG
  4: [2990, 8], // BA e SE
  5: [3290, 9], // PE, AL, PB e RN
  6: [3690, 11], // Norte, CE, PI e MA
  7: [2690, 7], // Centro-Oeste, AC, RO e TO
  8: [2390, 6], // PR e SC
  9: [2590, 7], // RS
}

export function calcularFretes(cep: string, subtotal: number): Frete[] {
  const regiao = REGIOES[cep[0] ?? '']
  if (!/^\d{8}$/.test(cep) || !regiao) return []
  const [preco, dias] = regiao
  return [
    { tipo: 'economico', nome: 'Econômica', centavos: subtotal >= FRETE_GRATIS_A_PARTIR ? 0 : preco, prazo: dias },
    { tipo: 'expresso', nome: 'Expressa', centavos: Math.round(preco * 1.9), prazo: Math.max(1, Math.ceil(dias / 3)) },
  ]
}

export function calcularTotais(linhas: Linha[], frete: Frete | null, cupom: Cupom | null) {
  const subtotal = linhas.reduce((s, l) => s + l.preco_centavos * l.quantidade, 0)
  const cupomValido = cupom !== null && subtotal >= cupom.minimo_centavos
  const desconto = cupomValido && cupom.tipo === 'percentual' ? Math.round((subtotal * cupom.valor) / 100) : 0
  const freteCobrado = !frete || (cupomValido && cupom.tipo === 'frete_gratis') ? 0 : frete.centavos
  return { subtotal, desconto, frete: freteCobrado, total: subtotal - desconto + freteCobrado, cupomValido }
}

// O pedido só anda para a frente, um passo por vez.
export const PROXIMO_STATUS = { pago: 'enviado', enviado: 'entregue' } as const
