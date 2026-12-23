import { env } from 'cloudflare:workers'
import { beforeEach, describe, expect, it } from 'vitest'
import { liberarVencidos, reporDemonstracao } from '../src/agendado'
import { comprar, definirEstoque, ENTREGA, estoque, navegador } from './ajuda'

const V = 'aventus-50'
const um = [{ variante: V, quantidade: 1 }]

beforeEach(() => definirEstoque(V, 10))

describe('compra', () => {
  it('visitante compra sem cadastro: reserva o estoque, paga e vê o pedido', async () => {
    const nav = navegador()
    const r = await comprar(nav, [{ variante: V, quantidade: 2 }], { cupom: 'bemvindo10' })
    expect(r.status).toBe(201)
    expect(r.cookie).toMatch(/HttpOnly/i)
    expect(await estoque(V)).toBe(8)
    const pago = await nav('POST', `/pedidos/${r.corpo.id}/pagamento-simulado`, { aprovado: true })
    expect(pago.corpo).toMatchObject({ status: 'pago', cupom: 'BEMVINDO10', subtotal_centavos: 120000, desconto_centavos: 12000, frete_centavos: 0, total_centavos: 108000 })
    expect((await nav('GET', '/pedidos')).corpo.pedidos).toHaveLength(1)
  })

  it('a última unidade vai para uma pessoa só, mesmo com pedidos ao mesmo tempo', async () => {
    await definirEstoque(V, 1)
    const respostas = await Promise.all(Array.from({ length: 6 }, () => comprar(navegador(), um)))
    expect(respostas.map((r) => r.status).sort()).toEqual([201, 409, 409, 409, 409, 409])
    expect(await estoque(V)).toBe(0)
    expect(await env.DB.prepare('SELECT COUNT(*) AS n FROM pedido_itens WHERE variante_id = ? AND pedido_id NOT IN (SELECT id FROM pedidos)').bind(V).first('n')).toBe(0)
  })

  it('se falta um item, nada do pedido é gravado', async () => {
    await definirEstoque('delina-50', 0)
    const nav = navegador()
    expect((await comprar(nav, [...um, { variante: 'delina-50', quantidade: 1 }])).status).toBe(409)
    expect(await estoque(V)).toBe(10)
  })

  it('clique duplo cria um pedido só', async () => {
    const nav = navegador()
    await nav('POST', '/sessao', { papel: 'cliente' })
    const chave = crypto.randomUUID()
    const [a, b] = await Promise.all([comprar(nav, um, { chave }), comprar(nav, um, { chave })])
    expect(a.corpo.id).toBe(b.corpo.id)
    expect(await estoque(V)).toBe(9)
  })

  it('não aceita total, quantidade ou endereço adulterados', async () => {
    const nav = navegador()
    expect((await comprar(nav, um, { total_visto: 1 })).corpo.erro).toBe('total_mudou')
    expect((await comprar(nav, um, { itens: [{ variante: V, quantidade: -3 }] })).status).toBe(400)
    expect((await comprar(nav, um, { itens: [] })).status).toBe(400)
    const ruim = await comprar(nav, um, { entrega: { ...ENTREGA, cep: '12', uf: 'XX' } })
    expect(Object.keys(ruim.corpo.campos).sort()).toEqual(['entrega.cep', 'entrega.uf'])
    expect(await estoque(V)).toBe(10)
  })
})

describe('cancelar e vencer', () => {
  it('cancelar devolve o estoque uma vez só', async () => {
    const nav = navegador()
    const { corpo } = await comprar(nav, um)
    await Promise.all([1, 2, 3].map(() => nav('POST', `/pedidos/${corpo.id}/cancelar`, {})))
    expect(await estoque(V)).toBe(10)
    // cancelado não pode mais ser pago
    expect((await nav('POST', `/pedidos/${corpo.id}/pagamento-simulado`, { aprovado: true })).corpo.status).toBe('cancelado')
  })

  it('pedido pago não é cancelado nem vence', async () => {
    const nav = navegador()
    const { corpo } = await comprar(nav, um)
    await nav('POST', `/pedidos/${corpo.id}/pagamento-simulado`, { aprovado: true })
    await env.DB.prepare('UPDATE pedidos SET expira_em = 1 WHERE id = ?').bind(corpo.id).run()
    await liberarVencidos(env.DB)
    expect((await nav('POST', `/pedidos/${corpo.id}/cancelar`, {})).corpo.status).toBe('pago')
    expect(await estoque(V)).toBe(9)
  })

  it('pedido vencido volta para o estoque', async () => {
    const nav = navegador()
    const { corpo } = await comprar(nav, um)
    await env.DB.prepare('UPDATE pedidos SET expira_em = 1 WHERE id = ?').bind(corpo.id).run()
    await liberarVencidos(env.DB)
    expect((await nav('GET', `/pedidos/${corpo.id}`)).corpo.status).toBe('cancelado')
    expect(await estoque(V)).toBe(10)
  })

  it('a limpeza diária apaga o que é antigo e repõe o estoque sem contar reservas duas vezes', async () => {
    // tira as reservas deixadas pelos testes de cima
    await env.DB.batch([env.DB.prepare('DELETE FROM pedido_itens'), env.DB.prepare('DELETE FROM pedidos')])
    const original = (await env.DB.prepare('SELECT estoque_inicial FROM variantes WHERE id = ?').bind(V).first<number>('estoque_inicial'))!
    const [velho, novo] = [navegador(), navegador()]
    const a = await comprar(velho, um)
    const b = await comprar(novo, um)
    await env.DB.prepare('UPDATE pedidos SET criado_em = 1 WHERE id = ?').bind(a.corpo.id).run()
    await reporDemonstracao(env.DB)
    expect((await velho('GET', `/pedidos/${a.corpo.id}`)).status).toBe(404)
    await novo('POST', `/pedidos/${b.corpo.id}/cancelar`, {})
    expect(await estoque(V)).toBe(original)
  })
})

describe('acesso', () => {
  it('ninguém vê nem mexe no pedido de outra pessoa', async () => {
    const [dona, outra] = [navegador(), navegador()]
    const { corpo } = await comprar(dona, um)
    await outra('POST', '/sessao', { papel: 'cliente' })
    expect((await outra('GET', `/pedidos/${corpo.id}`)).status).toBe(404)
    expect((await outra('POST', `/pedidos/${corpo.id}/cancelar`, {})).status).toBe(404)
    expect((await navegador()('GET', '/pedidos')).status).toBe(401)
  })

  it('o painel só abre para admin e nunca mostra o que alguém digitou na entrega', async () => {
    const [cliente, admin] = [navegador(), navegador()]
    const { corpo } = await comprar(cliente, um)
    expect((await cliente('GET', '/painel/pedidos')).status).toBe(403)
    expect((await navegador()('GET', '/painel/resumo')).status).toBe(401)
    await admin('POST', '/sessao', { papel: 'admin' })
    const lista = JSON.stringify((await admin('GET', '/painel/pedidos')).corpo)
    expect(lista).toContain(corpo.id)
    expect(lista).not.toContain(ENTREGA.nome)
    expect(lista).not.toContain(ENTREGA.rua)
    expect(lista).not.toContain(ENTREGA.cidade)
  })

  it('o painel avança o pedido na ordem e ajusta o estoque', async () => {
    const [cliente, admin] = [navegador(), navegador()]
    const { corpo } = await comprar(cliente, um)
    await admin('POST', '/sessao', { papel: 'admin' })
    const avancar = () => admin('POST', `/painel/pedidos/${corpo.id}/avancar`, {})
    expect((await avancar()).status).toBe(409) // ainda não foi pago
    await cliente('POST', `/pedidos/${corpo.id}/pagamento-simulado`, { aprovado: true })
    expect((await avancar()).corpo.status).toBe('enviado')
    expect((await avancar()).corpo.status).toBe('entregue')
    expect((await avancar()).status).toBe(409)
    expect((await admin('GET', '/painel/resumo')).corpo.vendas).toBeGreaterThan(0)
    await admin('PATCH', `/painel/estoque/${V}`, { estoque: 42 })
    expect(await estoque(V)).toBe(42)
    expect((await admin('PATCH', `/painel/estoque/${V}`, { estoque: -1 })).status).toBe(400)
  })

  it('abrir o painel e voltar mantém os pedidos da conta', async () => {
    const nav = navegador()
    const { corpo } = await comprar(nav, um)
    await nav('POST', '/sessao', { papel: 'admin' })
    expect((await nav('GET', '/painel/pedidos')).status).toBe(200)
    await nav('POST', '/sessao', { papel: 'cliente' })
    expect((await nav('GET', '/painel/pedidos')).status).toBe(403)
    expect((await nav('GET', `/pedidos/${corpo.id}`)).status).toBe(200)
  })

  it('sair encerra a sessão no servidor', async () => {
    const nav = navegador()
    await nav('POST', '/sessao', { papel: 'cliente' })
    expect((await nav('GET', '/sessao')).corpo.papel).toBe('cliente')
    await nav('DELETE', '/sessao')
    expect((await nav('GET', '/sessao')).corpo.papel).toBe(null)
  })

  it('segura quem tenta demais', async () => {
    const nav = navegador()
    const status = []
    for (let i = 0; i < 45; i++) status.push((await nav('POST', '/sessao', { papel: 'cliente' })).status)
    expect(status[0]).toBe(201)
    expect(status.at(-1)).toBe(429)
  })
})
