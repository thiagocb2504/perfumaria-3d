import type { Context, MiddlewareHandler } from 'hono'
import { deleteCookie, getCookie, setCookie } from 'hono/cookie'
import { agora, Falha, type App, type Cliente, type Papel } from './tipos'

const COOKIE = 'perfumai_sessao'
const DURACAO = 7 * 24 * 3600

const hex = (b: ArrayBuffer | Uint8Array) => [...new Uint8Array(b as ArrayBuffer)].map((x) => x.toString(16).padStart(2, '0')).join('')
const hash = async (token: string) => hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token)))

export const lerSessao: MiddlewareHandler<App> = async (c, next) => {
  const token = getCookie(c, COOKIE)
  c.set('cliente', null)
  if (token) {
    const cliente = await c.env.DB.prepare(
      `SELECT c.id, c.papel FROM sessoes s JOIN clientes c ON c.id = s.cliente_id WHERE s.token_hash = ? AND s.expira_em > ?`,
    )
      .bind(await hash(token), agora())
      .first<Cliente>()
    c.set('cliente', cliente)
  }
  await next()
}

// Conta de demonstração: cada visitante ganha a sua, sem senha e sem dado pessoal.
// O papel é escolhido pelo visitante de propósito (é uma demonstração); trocar mantém a conta e os pedidos dela.
export async function entrar(c: Context<App>, papel: Papel): Promise<Cliente> {
  const atual = c.get('cliente')
  if (atual) {
    await c.env.DB.prepare('UPDATE clientes SET papel = ? WHERE id = ?').bind(papel, atual.id).run()
    c.set('cliente', { ...atual, papel })
    return { ...atual, papel }
  }
  const cliente: Cliente = { id: crypto.randomUUID(), papel }
  const token = hex(crypto.getRandomValues(new Uint8Array(32)))
  const t = agora()
  await encerrar(c)
  await c.env.DB.batch([
    c.env.DB.prepare('INSERT INTO clientes (id, papel, criado_em) VALUES (?, ?, ?)').bind(cliente.id, papel, t),
    c.env.DB.prepare('INSERT INTO sessoes (token_hash, cliente_id, expira_em) VALUES (?, ?, ?)').bind(await hash(token), cliente.id, t + DURACAO),
  ])
  setCookie(c, COOKIE, token, {
    httpOnly: true,
    sameSite: 'Lax',
    secure: new URL(c.req.url).protocol === 'https:',
    path: '/',
    maxAge: DURACAO,
  })
  c.set('cliente', cliente)
  return cliente
}

// apaga a sessão no banco: o cookie antigo deixa de valer mesmo que alguém o tenha copiado
async function encerrar(c: Context<App>) {
  const token = getCookie(c, COOKIE)
  if (token) await c.env.DB.prepare('DELETE FROM sessoes WHERE token_hash = ?').bind(await hash(token)).run()
}

export async function sair(c: Context<App>) {
  await encerrar(c)
  deleteCookie(c, COOKIE, { path: '/' })
  c.set('cliente', null)
}

export function exigirCliente(c: Context<App>): Cliente {
  const cliente = c.get('cliente')
  if (!cliente) throw new Falha(401, 'sem_sessao', 'Entre com a conta de demonstração para continuar.')
  return cliente
}

export const exigirAdmin: MiddlewareHandler<App> = async (c, next) => {
  if (exigirCliente(c).papel !== 'admin') throw new Falha(403, 'sem_permissao', 'Esta área é só do painel da loja.')
  await next()
}
