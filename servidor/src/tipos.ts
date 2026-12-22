export type Env = {
  DB: D1Database
  ASSETS: Fetcher
  LIMITE_ESCRITA: RateLimit
  // Segredos opcionais: sem eles a loja usa a tela de pagamento simulado.
  STRIPE_SECRET_KEY?: string
  STRIPE_WEBHOOK_SECRET?: string
}

export type Papel = 'cliente' | 'admin'
export type Cliente = { id: string; papel: Papel }
export type App = { Bindings: Env; Variables: { cliente: Cliente | null } }

export type StatusPedido = 'aguardando' | 'pago' | 'enviado' | 'entregue' | 'cancelado'

export type Pedido = {
  id: string
  cliente_id: string
  chave: string
  status: StatusPedido
  subtotal_centavos: number
  desconto_centavos: number
  frete_centavos: number
  total_centavos: number
  cupom: string | null
  frete_tipo: string
  frete_prazo: number
  entrega: string
  cidade: string
  uf: string
  pagamento: 'stripe' | 'simulado'
  stripe_sessao: string | null
  stripe_url: string | null
  criado_em: number
  expira_em: number
  pago_em: number | null
}

export type ItemPedido = {
  variante_id: string
  nome: string
  casa: string
  foto: string
  ml: number
  preco_centavos: number
  quantidade: number
}

export const agora = () => Math.floor(Date.now() / 1000)

// Erro previsto, com mensagem que pode aparecer na tela.
export class Falha extends Error {
  constructor(
    public status: 400 | 401 | 403 | 404 | 409 | 429 | 502,
    public codigo: string,
    mensagem: string,
    public extra: Record<string, unknown> = {},
  ) {
    super(mensagem)
  }
}
