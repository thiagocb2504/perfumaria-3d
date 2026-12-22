import { describe, expect, it } from 'vitest'
import { navegador } from './ajuda'

const nav = navegador()

describe('catálogo', () => {
  it('traz os 110 perfumes em páginas, sem repetir', async () => {
    const vistos = new Set<string>()
    const { corpo } = await nav('GET', '/produtos')
    expect(corpo).toMatchObject({ total: 110, paginas: 5 })
    for (let p = 1; p <= corpo.paginas; p++) for (const x of (await nav('GET', `/produtos?pagina=${p}`)).corpo.produtos) vistos.add(x.slug)
    expect(vistos.size).toBe(110)
  })
  it('busca sem acento e junta nome com casa', async () => {
    const { corpo } = await nav('GET', '/produtos?busca=bibliotheque%20byredo')
    expect(corpo.produtos.map((p: { slug: string }) => p.slug)).toEqual(['bibliotheque'])
    expect((await nav('GET', `/produtos?busca=${encodeURIComponent('Bibliothèque')}`)).corpo.total).toBe(1)
  })
  it('trata % e aspas como texto comum', async () => {
    expect((await nav('GET', '/produtos?busca=%25')).corpo.total).toBe(0)
    expect((await nav('GET', `/produtos?busca=${encodeURIComponent('"; DROP TABLE produtos; --')}`)).status).toBe(200)
    expect((await nav('GET', '/produtos')).corpo.total).toBe(110)
  })
  it('combina casa, nota e preço, e ordena', async () => {
    const { corpo } = await nav('GET', `/produtos?casa=creed&nota=bergamota&preco_max=1400&ordem=menor`)
    const precos = corpo.produtos.map((p: { preco_100: number }) => p.preco_100)
    expect(precos.length).toBeGreaterThan(0)
    expect(corpo.produtos.every((p: { casa_slug: string }) => p.casa_slug === 'creed')).toBe(true)
    expect(Math.max(...precos)).toBeLessThanOrEqual(140000)
    expect(precos).toEqual([...precos].sort((a, b) => a - b))
  })
  it('detalhe tem pirâmide, três tamanhos e parecidos', async () => {
    const { corpo } = await nav('GET', '/produtos/delina')
    expect(corpo.variantes.map((v: { ml: number }) => v.ml)).toEqual([5, 50, 100])
    expect(corpo.piramide.topo.length).toBeGreaterThan(0)
    expect(corpo.parecidos).toHaveLength(4)
    expect((await nav('GET', '/produtos/nao-existe')).status).toBe(404)
  })
})
