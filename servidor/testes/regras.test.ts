import { describe, expect, it } from 'vitest'
import { calcularFretes, calcularTotais } from '../src/regras'

const linhas = [
  { preco_centavos: 9900, quantidade: 2 },
  { preco_centavos: 60000, quantidade: 1 },
]
const frete = { tipo: 'economico', nome: 'Econômica', centavos: 1490, prazo: 3 } as const

describe('totais', () => {
  it('soma itens e frete', () => {
    expect(calcularTotais(linhas, frete, null)).toMatchObject({ subtotal: 79800, desconto: 0, frete: 1490, total: 81290 })
  })
  it('cupom percentual desconta dos produtos, não do frete, e arredonda para centavo inteiro', () => {
    const r = calcularTotais([{ preco_centavos: 9999, quantidade: 1 }], frete, { codigo: 'X', tipo: 'percentual', valor: 10, minimo_centavos: 0 })
    expect(r).toMatchObject({ desconto: 1000, total: 9999 - 1000 + 1490 })
  })
  it('cupom de frete zera só o frete e respeita o valor mínimo', () => {
    const cupom = { codigo: 'X', tipo: 'frete_gratis', valor: 0, minimo_centavos: 79800 } as const
    expect(calcularTotais(linhas, frete, cupom)).toMatchObject({ frete: 0, total: 79800, cupomValido: true })
    expect(calcularTotais(linhas, frete, { ...cupom, minimo_centavos: 79801 })).toMatchObject({ frete: 1490, cupomValido: false })
  })
})

describe('frete', () => {
  it('muda com a região do CEP', () => {
    const [sp] = calcularFretes('01310100', 1000)
    const [am] = calcularFretes('69005000', 1000)
    expect(am!.centavos).toBeGreaterThan(sp!.centavos)
    expect(am!.prazo).toBeGreaterThan(sp!.prazo)
  })
  it('econômica fica grátis a partir de R$ 1.000; expressa não', () => {
    expect(calcularFretes('01310100', 99999)[0]!.centavos).toBe(1490)
    expect(calcularFretes('01310100', 100000).map((f) => f.centavos > 0)).toEqual([false, true])
  })
  it('CEP incompleto não tem frete', () => {
    expect(calcularFretes('0131010', 1000)).toEqual([])
  })
})
