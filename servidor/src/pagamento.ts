import Stripe from 'stripe'
import { agora, Falha, type Env, type ItemPedido, type Pedido } from './tipos'

// Só chaves de teste: com uma chave real a loja se recusa a funcionar em vez de cobrar alguém.
export function clienteStripe(env: Env): Stripe | null {
  const chave = env.STRIPE_SECRET_KEY
  if (!chave) return null
  if (!/^(sk|rk)_test_/.test(chave)) throw new Error('STRIPE_SECRET_KEY precisa ser uma chave de teste (sk_test_ ou rk_test_).')
  return new Stripe(chave, { httpClient: Stripe.createFetchHttpClient() })
}

export async function abrirPagamento(stripe: Stripe, pedido: Pedido, itens: ItemPedido[], origem: string) {
  const opcoes = (parte: string) => ({ idempotencyKey: `${pedido.id}-${parte}` })
  const desconto = pedido.desconto_centavos
    ? await stripe.coupons.create(
        { amount_off: pedido.desconto_centavos, currency: 'brl', duration: 'once', name: pedido.cupom ?? 'Desconto' },
        opcoes('cupom'),
      )
    : null
  const sessao = await stripe.checkout.sessions.create(
    {
      mode: 'payment',
      locale: 'pt-BR',
      client_reference_id: pedido.id,
      metadata: { pedido: pedido.id },
      line_items: itens.map((i) => ({
        quantity: i.quantidade,
        price_data: { currency: 'brl', unit_amount: i.preco_centavos, product_data: { name: `${i.nome} · ${i.ml} ml (demonstração)` } },
      })),
      shipping_options: [
        {
          shipping_rate_data: {
            type: 'fixed_amount',
            display_name: `Entrega ${pedido.frete_tipo === 'expresso' ? 'expressa' : 'econômica'} (simulada)`,
            fixed_amount: { amount: pedido.frete_centavos, currency: 'brl' },
          },
        },
      ],
      ...(desconto && { discounts: [{ coupon: desconto.id }] }),
      expires_at: pedido.expira_em,
      success_url: `${origem}/#/pedido/${pedido.id}`,
      cancel_url: `${origem}/#/pedido/${pedido.id}`,
    },
    opcoes('sessao'),
  )
  if (!sessao.url) throw new Falha(502, 'pagamento_indisponivel', 'O pagamento de teste não respondeu. Tente de novo.')
  return { id: sessao.id, url: sessao.url }
}

// Só marca como pago se o Stripe confirmou exatamente o valor do pedido.
export async function confirmarSessao(db: D1Database, sessao: Stripe.Checkout.Session) {
  const pedido = await db.prepare('SELECT * FROM pedidos WHERE stripe_sessao = ?').bind(sessao.id).first<Pedido>()
  if (!pedido) return
  if (sessao.status === 'expired') return cancelarPedido(db, pedido.id)
  if (sessao.payment_status !== 'paid') return
  if (sessao.amount_total !== pedido.total_centavos || sessao.currency !== 'brl') {
    console.error('Valor pago diferente do pedido', { pedido: pedido.id, pago: sessao.amount_total, esperado: pedido.total_centavos })
    return
  }
  await marcarPago(db, pedido.id)
}

export async function marcarPago(db: D1Database, id: string) {
  const r = await db.prepare(`UPDATE pedidos SET status = 'pago', pago_em = ? WHERE id = ? AND status = 'aguardando'`).bind(agora(), id).run()
  return r.meta.changes > 0
}

// Devolve o estoque e cancela, na mesma transação. Repetir não devolve duas vezes: a condição do status barra.
export async function cancelarPedido(db: D1Database, id: string) {
  const [, r] = await db.batch([
    db
      .prepare(
        `UPDATE variantes SET estoque = estoque + (SELECT quantidade FROM pedido_itens i WHERE i.pedido_id = ?1 AND i.variante_id = variantes.id)
         WHERE id IN (SELECT variante_id FROM pedido_itens WHERE pedido_id = ?1)
           AND EXISTS (SELECT 1 FROM pedidos WHERE id = ?1 AND status = 'aguardando')`,
      )
      .bind(id),
    db.prepare(`UPDATE pedidos SET status = 'cancelado' WHERE id = ? AND status = 'aguardando'`).bind(id),
  ])
  return (r?.meta.changes ?? 0) > 0
}
