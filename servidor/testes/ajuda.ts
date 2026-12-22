import { env } from 'cloudflare:workers'
import { app } from '../src/index'

// Um navegador de mentira: guarda o cookie de sessão entre os pedidos.
let visitante = 0
export function navegador(extra: Record<string, unknown> = {}) {
  let cookie = ''
  const ip = `10.0.0.${++visitante}`
  return async (metodo: string, caminho: string, corpo?: unknown) => {
    const resposta = await app.fetch(
      new Request(`http://loja.teste/api${caminho}`, {
        method: metodo,
        headers: { 'content-type': 'application/json', 'cf-connecting-ip': ip, cookie },
        body: corpo === undefined ? undefined : JSON.stringify(corpo),
      }),
      { ...env, ...extra },
    )
    const novo = resposta.headers.get('set-cookie')
    if (novo) cookie = novo.split(';')[0]!
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return { status: resposta.status, corpo: (await resposta.json()) as any, cookie: novo }
  }
}
export type Navegador = ReturnType<typeof navegador>

export const ENTREGA = { nome: 'Ana Exemplo', cep: '01310100', rua: 'Avenida Exemplo', numero: '100', complemento: '', cidade: 'São Paulo', uf: 'SP' }

export const estoque = async (id: string) => (await env.DB.prepare('SELECT estoque FROM variantes WHERE id = ?').bind(id).first<number>('estoque'))!
export const definirEstoque = (id: string, n: number) => env.DB.prepare('UPDATE variantes SET estoque = ? WHERE id = ?').bind(n, id).run()

export async function comprar(nav: Navegador, itens: { variante: string; quantidade: number }[], mais: Record<string, unknown> = {}) {
  const cupom = mais.cupom as string | undefined
  const cotacao = await nav('POST', '/carrinho/cotacao', { itens, cupom, cep: ENTREGA.cep, frete: 'economico' })
  return nav('POST', '/pedidos', {
    itens,
    frete: 'economico',
    entrega: ENTREGA,
    chave: crypto.randomUUID(),
    total_visto: cotacao.corpo.totais.total,
    ...mais,
  })
}
