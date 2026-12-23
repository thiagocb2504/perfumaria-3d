import { Hono } from 'hono'
import { z } from 'zod'
import { PROXIMO_STATUS } from './regras'
import { exigirAdmin } from './sessao'
import { agora, Falha, type App } from './tipos'

const ESTOQUE_BAIXO = 3
const VENDIDO = `('pago', 'enviado', 'entregue')`

// O painel é aberto a qualquer visitante da demonstração: por isso nunca mostra nada que alguém digitou (nome, endereço, cidade), só o estado, que vem de uma lista.
export const painel = new Hono<App>()
painel.use(exigirAdmin)

painel.get('/resumo', async (c) => {
  const desde = agora() - 7 * 24 * 3600
  const [geral, baixo, mais, dias] = await c.env.DB.batch<Record<string, number>>([
    c.env.DB.prepare(
      `SELECT COUNT(*) AS vendas, COALESCE(SUM(total_centavos), 0) AS receita, COALESCE(ROUND(AVG(total_centavos)), 0) AS ticket
       FROM pedidos WHERE status IN ${VENDIDO} AND criado_em > ?`,
    ).bind(desde),
    c.env.DB.prepare('SELECT COUNT(*) AS total FROM variantes WHERE estoque <= ?').bind(ESTOQUE_BAIXO),
    c.env.DB.prepare(
      `SELECT i.nome, i.casa, SUM(i.quantidade) AS unidades FROM pedido_itens i JOIN pedidos p ON p.id = i.pedido_id
       WHERE p.status IN ${VENDIDO} AND p.criado_em > ? GROUP BY i.nome, i.casa ORDER BY unidades DESC, i.nome LIMIT 5`,
    ).bind(desde),
    // dias no horário de Brasília (UTC-3)
    c.env.DB.prepare(
      `SELECT date(criado_em - 10800, 'unixepoch') AS dia, SUM(total_centavos) AS receita FROM pedidos
       WHERE status IN ${VENDIDO} AND criado_em > ? GROUP BY dia ORDER BY dia`,
    ).bind(desde),
  ])
  return c.json({ ...geral?.results[0], estoque_baixo: baixo?.results[0]?.total, mais_vendidos: mais?.results, dias: dias?.results })
})

painel.get('/pedidos', async (c) => {
  const { results } = await c.env.DB.prepare(
    `SELECT p.id, p.status, p.total_centavos, p.uf, p.criado_em, SUM(i.quantidade) AS unidades,
       GROUP_CONCAT(i.quantidade || '× ' || i.nome || ' ' || i.ml || ' ml', ', ') AS itens
     FROM pedidos p JOIN pedido_itens i ON i.pedido_id = p.id GROUP BY p.id ORDER BY p.criado_em DESC, p.rowid DESC LIMIT 50`,
  ).all()
  return c.json({ pedidos: results })
})

painel.post('/pedidos/:id/avancar', async (c) => {
  const id = c.req.param('id')
  const p = await c.env.DB.prepare('SELECT status FROM pedidos WHERE id = ?').bind(id).first<{ status: string }>()
  if (!p) throw new Falha(404, 'nao_encontrado', 'Pedido não encontrado.')
  const novo = PROXIMO_STATUS[p.status as keyof typeof PROXIMO_STATUS]
  if (!novo) throw new Falha(409, 'nao_avanca', 'Este pedido não pode avançar agora.')
  await c.env.DB.prepare('UPDATE pedidos SET status = ? WHERE id = ? AND status = ?').bind(novo, id, p.status).run()
  return c.json({ id, status: novo })
})

painel.get('/estoque', async (c) => {
  const { results } = await c.env.DB.prepare(
    `SELECT v.id, v.ml, v.estoque, v.preco_centavos, p.nome, c.nome AS casa FROM variantes v
     JOIN produtos p ON p.slug = v.produto_slug JOIN casas c ON c.slug = p.casa_slug
     ORDER BY v.estoque, p.nome, v.ml`,
  ).all()
  return c.json({ variantes: results })
})

painel.patch('/estoque/:id', async (c) => {
  const r = z.object({ estoque: z.number().int().min(0).max(99) }).safeParse(await c.req.json().catch(() => null))
  if (!r.success) throw new Falha(400, 'estoque_invalido', 'O estoque vai de 0 a 99.')
  const { meta } = await c.env.DB.prepare('UPDATE variantes SET estoque = ? WHERE id = ?').bind(r.data.estoque, c.req.param('id')).run()
  if (!meta.changes) throw new Falha(404, 'nao_encontrado', 'Tamanho não encontrado.')
  return c.json({ id: c.req.param('id'), estoque: r.data.estoque })
})
