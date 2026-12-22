import { Hono } from 'hono'
import { CRON_DIARIO, liberarVencidos, reporDemonstracao } from './agendado'
import { catalogo } from './catalogo'
import { painel } from './painel'
import { pedidos } from './pedidos'
import { entrar, lerSessao, sair } from './sessao'
import { Falha, type App, type Env } from './tipos'

export const app = new Hono<App>().basePath('/api')

app.onError((e, c) => {
  if (e instanceof Falha) return c.json({ erro: e.codigo, mensagem: e.message, ...e.extra }, e.status)
  console.error(e)
  return c.json({ erro: 'interno', mensagem: 'Algo deu errado no servidor. Tente de novo.' }, 500)
})
app.notFound((c) => c.json({ erro: 'nao_encontrado', mensagem: 'Endereço não encontrado.' }, 404))

app.use(async (c, next) => {
  const escrita = !['GET', 'HEAD', 'OPTIONS'].includes(c.req.method)
  const webhook = c.req.path === '/api/stripe/webhook'
  if (escrita && !webhook) {
    // Outro site não consegue mandar JSON para cá sem autorização do navegador (CORS), e a loja não autoriza ninguém.
    if (!c.req.header('content-type')?.startsWith('application/json')) throw new Falha(400, 'tipo_invalido', 'Envie os dados em JSON.')
    // a cotação só lê o banco e roda a cada clique no carrinho: não conta no limite
    const { success } =
      c.req.path === '/api/carrinho/cotacao'
        ? { success: true }
        : await c.env.LIMITE_ESCRITA.limit({ key: c.req.header('cf-connecting-ip') ?? 'local' })
    if (!success) throw new Falha(429, 'muitas_tentativas', 'Muitas tentativas seguidas. Espere um minuto.')
  }
  await next()
  if (!c.res.headers.has('Cache-Control')) c.header('Cache-Control', 'no-store')
})
app.use(lerSessao)

app.get('/sessao', (c) => c.json({ papel: c.get('cliente')?.papel ?? null, pagamento: c.env.STRIPE_SECRET_KEY ? 'stripe' : 'simulado' }))
app.post('/sessao', async (c) => {
  const { papel } = await c.req.json<{ papel?: string }>().catch(() => ({ papel: undefined }))
  if (papel !== 'cliente' && papel !== 'admin') throw new Falha(400, 'papel_invalido', 'Escolha cliente ou painel.')
  await entrar(c, papel)
  return c.json({ papel }, 201)
})
app.delete('/sessao', async (c) => {
  await sair(c)
  return c.json({ papel: null })
})

app.route('/', catalogo)
app.route('/', pedidos)
app.route('/painel', painel)

export default {
  fetch: app.fetch,
  async scheduled(evento, env) {
    await liberarVencidos(env.DB)
    if (evento.cron === CRON_DIARIO) await reporDemonstracao(env.DB)
  },
} satisfies ExportedHandler<Env>
