import { z } from 'zod'
import { calcularFretes, calcularTotais, MAX_ITENS, MAX_POR_ITEM, type Cupom, type TipoFrete } from './regras'

export const Itens = z
  .array(z.object({ variante: z.string().max(80), quantidade: z.number().int().min(1).max(MAX_POR_ITEM) }))
  .max(MAX_ITENS)
  .refine((l) => new Set(l.map((i) => i.variante)).size === l.length, 'Item repetido.')

export const Carrinho = z.object({
  itens: Itens,
  cupom: z.string().trim().toUpperCase().max(30).nullish(),
  cep: z.string().regex(/^\d{8}$/).nullish(),
  frete: z.enum(['economico', 'expresso']).nullish(),
})
export type Carrinho = z.infer<typeof Carrinho>

type Variante = {
  id: string
  ml: number
  preco_centavos: number
  estoque: number
  slug: string
  nome: string
  casa: string
  foto: string
}

// Preço, estoque, cupom e frete saem sempre do banco: o navegador só manda o que quer e quanto.
export async function cotar(db: D1Database, pedido: Carrinho) {
  const ids = pedido.itens.map((i) => i.variante)
  const variantes = ids.length
    ? (
        await db
          .prepare(
            `SELECT v.id, v.ml, v.preco_centavos, v.estoque, p.slug, p.nome, c.nome AS casa, p.foto
             FROM variantes v JOIN produtos p ON p.slug = v.produto_slug JOIN casas c ON c.slug = p.casa_slug
             WHERE v.id IN (${ids.map(() => '?').join(',')})`,
          )
          .bind(...ids)
          .all<Variante>()
      ).results
    : []
  const porId = new Map(variantes.map((v) => [v.id, v]))
  const linhas = pedido.itens.flatMap((i) => {
    const v = porId.get(i.variante)
    return v ? [{ ...v, quantidade: i.quantidade, falta: i.quantidade > v.estoque }] : []
  })

  const cupom = pedido.cupom ? await db.prepare('SELECT * FROM cupons WHERE codigo = ?').bind(pedido.cupom).first<Cupom>() : null
  const subtotal = linhas.reduce((s, l) => s + l.preco_centavos * l.quantidade, 0)
  const fretes = pedido.cep ? calcularFretes(pedido.cep, subtotal) : []
  const escolhido: TipoFrete = pedido.frete ?? 'economico'
  const frete = fretes.find((f) => f.tipo === escolhido) ?? null
  const { cupomValido, ...totais } = calcularTotais(linhas, frete, cupom)

  let avisoCupom: string | null = null
  if (pedido.cupom && !cupom) avisoCupom = 'Este cupom não existe.'
  else if (cupom && !cupomValido)
    avisoCupom = `Este cupom vale a partir de ${(cupom.minimo_centavos / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}.`

  return {
    linhas,
    // saíram do catálogo ou nunca existiram
    ausentes: ids.filter((id) => !porId.has(id)),
    fretes,
    frete,
    cupom: cupomValido ? cupom!.codigo : null,
    avisoCupom,
    totais,
  }
}
