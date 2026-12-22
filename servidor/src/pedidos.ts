import { Hono, type Context } from 'hono'
import { z } from 'zod'
import { Carrinho, cotar } from './cotacao'
import { abrirPagamento, cancelarPedido, clienteStripe, confirmarSessao, marcarPago } from './pagamento'
import { entrar, exigirCliente } from './sessao'
import { agora, Falha, type App, type ItemPedido, type Pedido } from './tipos'

// O Stripe exige pelo menos 30 min de validade; a folga cobre a diferença de relógio.
const VALIDADE = 35 * 60

const UFS = 'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split(' ')
const texto = (min: number, max: number, msg: string) => z.string().trim().min(min, msg).max(max, msg)

const Entrega = z.object({
  nome: texto(3, 60, 'Escreva um nome com pelo menos 3 letras.'),
  cep: z.string().regex(/^\d{8}$/, 'O CEP tem 8 números.'),
  rua: texto(3, 80, 'Escreva a rua.'),
  numero: texto(1, 10, 'Escreva o número.'),
  complemento: z.string().trim().max(40, 'Use até 40 letras.').default(''),
  cidade: texto(2, 50, 'Escreva a cidade.'),
  uf: z.string().refine((u) => UFS.includes(u), 'Escolha o estado.'),
})

const NovoPedido = Carrinho.omit({ cep: true }).extend({
  itens: Carrinho.shape.itens.refine((l) => l.length > 0, 'O carrinho está vazio.'),
  frete: z.enum(['economico', 'expresso']),
  entrega: Entrega,
  chave: z.uuid(),
  // total que a pessoa viu na tela: se o preço mudou nesse meio-tempo, avisa em vez de cobrar outro valor
  total_visto: z.number().int(),
})

export const pedidos = new Hono<App>()

pedidos.post('/carrinho/cotacao', async (c) => {
  const r = Carrinho.safeParse(await c.req.json().catch(() => null))
  if (!r.success) throw new Falha(400, 'carrinho_invalido', 'Não consegui ler o carrinho.')
  return c.json(await cotar(c.env.DB, r.data))
})

pedidos.post('/pedidos', async (c) => {
  const r = NovoPedido.safeParse(await c.req.json().catch(() => null))
  if (!r.success) {
    const campos: Record<string, string> = {}
    for (const p of r.error.issues) campos[p.path.join('.')] ??= p.message
    throw new Falha(400, 'dados_invalidos', 'Confira os campos destacados.', { campos })
  }
  const dados = r.data
  const cliente = c.get('cliente') ?? (await entrar(c, 'cliente'))
  const db = c.env.DB
  const stripe = clienteStripe(c.env)

  const repetido = await db.prepare('SELECT * FROM pedidos WHERE cliente_id = ? AND chave = ?').bind(cliente.id, dados.chave).first<Pedido>()
  if (repetido) return c.json(await prepararPagamento(c, repetido))

  const cotacao = await cotar(db, { ...dados, cep: dados.entrega.cep })
  if (cotacao.ausentes.length || cotacao.linhas.some((l) => l.falta))
    throw new Falha(409, 'sem_estoque', 'Um dos perfumes não tem mais essa quantidade.', { cotacao })
  if (cotacao.totais.total !== dados.total_visto)
    throw new Falha(409, 'total_mudou', 'O total do pedido mudou. Confira antes de pagar.', { cotacao })

  const id = crypto.randomUUID()
  const t = agora()
  const { totais, frete } = cotacao
  try {
    // o batch do D1 é uma transação: se faltar estoque de um item, nada é gravado
    await db.batch([
      db
        .prepare(
          `INSERT INTO pedidos (id, cliente_id, chave, status, subtotal_centavos, desconto_centavos, frete_centavos, total_centavos, cupom,
             frete_tipo, frete_prazo, entrega, cidade, uf, pagamento, criado_em, expira_em)
           VALUES (?, ?, ?, 'aguardando', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
        )
        .bind(
          id, cliente.id, dados.chave, totais.subtotal, totais.desconto, totais.frete, totais.total, cotacao.cupom,
          frete!.tipo, frete!.prazo, JSON.stringify(dados.entrega), dados.entrega.cidade, dados.entrega.uf,
          stripe ? 'stripe' : 'simulado', t, t + VALIDADE,
        ),
      ...cotacao.linhas.flatMap((l) => [
        db
          .prepare(
            `INSERT INTO pedido_itens (pedido_id, variante_id, nome, casa, foto, ml, preco_centavos, quantidade) VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
          )
          .bind(id, l.id, l.nome, l.casa, l.foto, l.ml, l.preco_centavos, l.quantidade),
        db.prepare('UPDATE variantes SET estoque = estoque - ? WHERE id = ?').bind(l.quantidade, l.id),
      ]),
    ])
  } catch (e) {
    const msg = String(e)
    // dois cliques ao mesmo tempo: o segundo encontra o pedido do primeiro
    if (/UNIQUE/i.test(msg)) {
      const outro = await db.prepare('SELECT * FROM pedidos WHERE cliente_id = ? AND chave = ?').bind(cliente.id, dados.chave).first<Pedido>()
      if (outro) return c.json(await prepararPagamento(c, outro))
    }
    if (/CHECK/i.test(msg))
      throw new Falha(409, 'sem_estoque', 'Alguém levou a última unidade antes de você.', {
        cotacao: await cotar(db, { ...dados, cep: dados.entrega.cep }),
      })
    throw e
  }
  const pedido = (await db.prepare('SELECT * FROM pedidos WHERE id = ?').bind(id).first<Pedido>())!
  return c.json(await prepararPagamento(c, pedido), 201)
})

// Para onde a pessoa vai pagar. Se o Stripe falhar, o pedido fica reservado e dá para tentar de novo.
async function prepararPagamento(c: Context<App>, pedido: Pedido) {
  if (pedido.status !== 'aguardando') return { id: pedido.id, ir_para: `#/pedido/${pedido.id}` }
  if (pedido.pagamento === 'simulado') return { id: pedido.id, ir_para: `#/pagamento/${pedido.id}` }
  if (pedido.stripe_url) return { id: pedido.id, ir_para: pedido.stripe_url }
  const stripe = clienteStripe(c.env)
  if (!stripe) throw new Falha(502, 'pagamento_indisponivel', 'O pagamento de teste está desligado.')
  try {
    const sessao = await abrirPagamento(stripe, pedido, await itensDe(c.env.DB, pedido.id), c.req.header('origin') ?? new URL(c.req.url).origin)
    await c.env.DB.prepare('UPDATE pedidos SET stripe_sessao = ?, stripe_url = ? WHERE id = ?').bind(sessao.id, sessao.url, pedido.id).run()
    return { id: pedido.id, ir_para: sessao.url }
  } catch (e) {
    console.error('Stripe não abriu o pagamento', pedido.id, e)
    throw new Falha(502, 'pagamento_indisponivel', 'O pagamento de teste não respondeu. Tente de novo.', { pedido: pedido.id })
  }
}

const itensDe = async (db: D1Database, id: string) =>
  (await db.prepare('SELECT * FROM pedido_itens WHERE pedido_id = ? ORDER BY rowid').bind(id).all<ItemPedido>()).results

// Pedido de outra pessoa responde igual a pedido que não existe.
async function meuPedido(c: Context<App>) {
  const cliente = exigirCliente(c)
  const p = await c.env.DB.prepare('SELECT * FROM pedidos WHERE id = ? AND cliente_id = ?').bind(c.req.param('id') ?? '', cliente.id).first<Pedido>()
  if (!p) throw new Falha(404, 'nao_encontrado', 'Pedido não encontrado.')
  return p
}

async function detalhes(c: Context<App>) {
  const { cliente_id: _c, chave: _k, stripe_sessao: _s, entrega, ...p } = await meuPedido(c)
  return { ...p, entrega: JSON.parse(entrega), itens: await itensDe(c.env.DB, p.id) }
}

pedidos.get('/pedidos', async (c) => {
  const cliente = exigirCliente(c)
  const { results } = await c.env.DB.prepare(
    `SELECT p.id, p.status, p.total_centavos, p.criado_em, SUM(i.quantidade) AS unidades, GROUP_CONCAT(i.nome, ', ') AS nomes, MIN(i.foto) AS foto
     FROM pedidos p JOIN pedido_itens i ON i.pedido_id = p.id WHERE p.cliente_id = ? GROUP BY p.id ORDER BY p.criado_em DESC, p.rowid DESC LIMIT 50`,
  )
    .bind(cliente.id)
    .all()
  return c.json({ pedidos: results })
})

pedidos.get('/pedidos/:id', async (c) => c.json(await detalhes(c)))

// Volta do Stripe: confere direto com ele, sem depender de o aviso (webhook) já ter chegado.
pedidos.post('/pedidos/:id/conferir', async (c) => {
  const p = await meuPedido(c)
  const stripe = clienteStripe(c.env)
  if (p.status === 'aguardando' && p.stripe_sessao && stripe) await confirmarSessao(c.env.DB, await stripe.checkout.sessions.retrieve(p.stripe_sessao))
  return c.json(await detalhes(c))
})

pedidos.post('/pedidos/:id/cancelar', async (c) => {
  const p = await meuPedido(c)
  const stripe = clienteStripe(c.env)
  if (p.status === 'aguardando' && p.stripe_sessao && stripe) {
    // fecha a página de pagamento antes de devolver o estoque; se ela já foi paga, o Stripe recusa e o pedido vira pago
    const sessao = await stripe.checkout.sessions.expire(p.stripe_sessao).catch(() => stripe.checkout.sessions.retrieve(p.stripe_sessao!))
    await confirmarSessao(c.env.DB, sessao)
  } else await cancelarPedido(c.env.DB, p.id)
  return c.json(await detalhes(c))
})

pedidos.post('/pedidos/:id/pagamento-simulado', async (c) => {
  const p = await meuPedido(c)
  if (p.pagamento !== 'simulado') throw new Falha(403, 'so_simulado', 'Este pedido é pago pelo Stripe.')
  const r = z.object({ aprovado: z.boolean() }).safeParse(await c.req.json().catch(() => null))
  if (!r.success) throw new Falha(400, 'dados_invalidos', 'Escolha aprovar ou recusar.')
  if (r.data.aprovado && p.expira_em > agora()) await marcarPago(c.env.DB, p.id)
  return c.json(await detalhes(c))
})

// Aviso do Stripe. A assinatura prova que veio dele; o corpo precisa ser lido sem alterar nada.
pedidos.post('/stripe/webhook', async (c) => {
  const stripe = clienteStripe(c.env)
  const assinatura = c.req.header('stripe-signature')
  if (!stripe || !c.env.STRIPE_WEBHOOK_SECRET || !assinatura) throw new Falha(400, 'webhook_invalido', 'Aviso recusado.')
  let evento
  try {
    evento = await stripe.webhooks.constructEventAsync(await c.req.text(), assinatura, c.env.STRIPE_WEBHOOK_SECRET)
  } catch {
    throw new Falha(400, 'webhook_invalido', 'Aviso recusado.')
  }
  const jaVisto = await c.env.DB.prepare('SELECT 1 FROM eventos_stripe WHERE id = ?').bind(evento.id).first()
  if (!jaVisto) {
    if (evento.type === 'checkout.session.completed' || evento.type === 'checkout.session.expired' || evento.type === 'checkout.session.async_payment_succeeded')
      await confirmarSessao(c.env.DB, evento.data.object)
    // só anota depois de tratar: se algo falhar no meio, o Stripe manda de novo
    await c.env.DB.prepare('INSERT OR IGNORE INTO eventos_stripe (id, recebido_em) VALUES (?, ?)').bind(evento.id, agora()).run()
  }
  return c.json({ recebido: true })
})
