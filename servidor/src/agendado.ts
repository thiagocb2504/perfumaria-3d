import { cancelarPedido } from './pagamento'
import { agora } from './tipos'

const DIA = 24 * 3600
export const CRON_DIARIO = '0 6 * * *'

// Pedido que venceu sem pagamento volta para o estoque.
// Os do Stripe esperam mais 1 h, porque a confirmação dele pode chegar atrasada.
export async function liberarVencidos(db: D1Database) {
  const t = agora()
  const { results } = await db
    .prepare(`SELECT id FROM pedidos WHERE status = 'aguardando' AND expira_em + (CASE pagamento WHEN 'stripe' THEN 3600 ELSE 0 END) < ? LIMIT 100`)
    .bind(t)
    .all<{ id: string }>()
  for (const p of results) await cancelarPedido(db, p.id)
  return results.length
}

// Apaga contas e pedidos com mais de 7 dias e devolve o estoque original: a demonstração nunca fica "gasta".
export async function reporDemonstracao(db: D1Database) {
  const limite = agora() - 7 * DIA
  await db.batch([
    db.prepare('DELETE FROM pedido_itens WHERE pedido_id IN (SELECT id FROM pedidos WHERE criado_em < ?)').bind(limite),
    db.prepare('DELETE FROM pedidos WHERE criado_em < ?').bind(limite),
    db.prepare('DELETE FROM sessoes WHERE expira_em < ?').bind(agora()),
    db.prepare('DELETE FROM clientes WHERE criado_em < ? AND id NOT IN (SELECT cliente_id FROM sessoes) AND id NOT IN (SELECT cliente_id FROM pedidos)').bind(limite),
    db.prepare('DELETE FROM eventos_stripe WHERE recebido_em < ?').bind(agora() - 30 * DIA),
    // desconta o que ainda está reservado, para um cancelamento depois não passar do original
    db.prepare(
      `UPDATE variantes SET estoque = MAX(0, estoque_inicial - COALESCE((SELECT SUM(i.quantidade) FROM pedido_itens i
         JOIN pedidos p ON p.id = i.pedido_id WHERE i.variante_id = variantes.id AND p.status = 'aguardando'), 0))`,
    ),
  ])
}
