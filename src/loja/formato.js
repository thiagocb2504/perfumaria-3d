const REAIS = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const DATA = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })

export const reais = (centavos) => REAIS.format(centavos / 100)
export const data = (segundos) => DATA.format(segundos * 1000)
export const numeroPedido = (id) => id.slice(0, 8).toUpperCase()
export const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`
export const tamanho = (ml) => (ml === 5 ? 'Decant 5 ml' : `${ml} ml`)

export const STATUS = {
  aguardando: 'Aguardando pagamento',
  pago: 'Pago',
  enviado: 'Enviado',
  entregue: 'Entregue',
  cancelado: 'Cancelado',
}
