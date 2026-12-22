import { env } from 'cloudflare:workers'
import Stripe from 'stripe'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { app } from '../src/index'
import { comprar, definirEstoque, estoque, navegador } from './ajuda'

// Nenhum teste fala com o Stripe de verdade: as respostas dele são imitadas; a assinatura do aviso é conferida de fato.
const SEGREDO = 'whsec_teste'
const COM_STRIPE = { STRIPE_SECRET_KEY: 'sk_test_123', STRIPE_WEBHOOK_SECRET: SEGREDO }
const V = 'layton-50'
const um = [{ variante: V, quantidade: 1 }]
let chamadas: { url: string; corpo: URLSearchParams }[] = []
let n = 0

beforeEach(async () => {
  await definirEstoque(V, 10)
  chamadas = []
  vi.stubGlobal('fetch', async (url: string, init: RequestInit) => {
    chamadas.push({ url: String(url), corpo: new URLSearchParams(String(init.body ?? '')) })
    const id = `cs_test_${++n}`
    return Response.json(String(url).includes('/coupons') ? { id: 'cupom_1' } : { id, url: `https://checkout.stripe.com/c/${id}` })
  })
})
afterEach(() => vi.unstubAllGlobals())

const pedidoDe = (id: string) => env.DB.prepare('SELECT * FROM pedidos WHERE id = ?').bind(id).first<{ status: string; total_centavos: number; stripe_sessao: string }>()

async function avisar(tipo: string, sessao: object, { segredo = SEGREDO, evento = `evt_${++n}` } = {}) {
  const corpo = JSON.stringify({ id: evento, object: 'event', type: tipo, data: { object: sessao } })
  const assinatura = await new Stripe('sk_test_123').webhooks.generateTestHeaderStringAsync({ payload: corpo, secret: segredo })
  return (await app.fetch(new Request('http://loja.teste/api/stripe/webhook', { method: 'POST', headers: { 'stripe-signature': assinatura }, body: corpo }), { ...env, ...COM_STRIPE })).status
}

describe('Stripe em modo de teste', () => {
  it('manda o preço do servidor e a soma bate com o total do pedido', async () => {
    const r = await comprar(navegador(COM_STRIPE), um, { cupom: 'BEMVINDO10' })
    expect(r.corpo.ir_para).toMatch(/^https:\/\/checkout\.stripe\.com/)
    const cupom = chamadas.find((c) => c.url.includes('/coupons'))!.corpo
    const s = chamadas.find((c) => c.url.includes('/checkout/sessions'))!.corpo
    const soma =
      Number(s.get('line_items[0][price_data][unit_amount]')) * Number(s.get('line_items[0][quantity]')) +
      Number(s.get('shipping_options[0][shipping_rate_data][fixed_amount][amount]')) -
      Number(cupom.get('amount_off'))
    expect(soma).toBe((await pedidoDe(r.corpo.id))!.total_centavos)
  })

  it('aviso assinado e com o valor certo marca como pago, e repetido não muda nada', async () => {
    const r = await comprar(navegador(COM_STRIPE), um)
    const p = (await pedidoDe(r.corpo.id))!
    const sessao = { id: p.stripe_sessao, status: 'complete', payment_status: 'paid', amount_total: p.total_centavos, currency: 'brl' }
    expect(await avisar('checkout.session.completed', sessao, { evento: 'evt_igual' })).toBe(200)
    expect(await avisar('checkout.session.completed', sessao, { evento: 'evt_igual' })).toBe(200)
    expect((await pedidoDe(r.corpo.id))!.status).toBe('pago')
    expect(await estoque(V)).toBe(9)
  })

  it('recusa aviso com assinatura falsa e pagamento de valor diferente', async () => {
    const r = await comprar(navegador(COM_STRIPE), um)
    const p = (await pedidoDe(r.corpo.id))!
    const sessao = { id: p.stripe_sessao, status: 'complete', payment_status: 'paid', amount_total: p.total_centavos, currency: 'brl' }
    expect(await avisar('checkout.session.completed', sessao, { segredo: 'whsec_falso' })).toBe(400)
    expect(await avisar('checkout.session.completed', { ...sessao, amount_total: 1 })).toBe(200)
    expect((await pedidoDe(r.corpo.id))!.status).toBe('aguardando')
  })

  it('página de pagamento vencida devolve o estoque', async () => {
    const r = await comprar(navegador(COM_STRIPE), um)
    const p = (await pedidoDe(r.corpo.id))!
    await avisar('checkout.session.expired', { id: p.stripe_sessao, status: 'expired', payment_status: 'unpaid' })
    expect((await pedidoDe(r.corpo.id))!.status).toBe('cancelado')
    expect(await estoque(V)).toBe(10)
  })

  it('pedido do Stripe não aceita o pagamento simulado', async () => {
    const nav = navegador(COM_STRIPE)
    const r = await comprar(nav, um)
    expect((await nav('POST', `/pedidos/${r.corpo.id}/pagamento-simulado`, { aprovado: true })).status).toBe(403)
  })

  it('com uma chave de verdade a loja se recusa a vender', async () => {
    const r = await comprar(navegador({ STRIPE_SECRET_KEY: 'sk_live_123' }), um)
    expect(r.status).toBe(500)
    expect(await estoque(V)).toBe(10)
  })
})
