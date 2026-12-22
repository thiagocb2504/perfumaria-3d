import { useState } from 'react'
import { api, useDados } from './api.js'
import { numeroPedido, reais } from './formato.js'
import { AvisoDemo, Carregando, Erro } from './partes.jsx'
import { useTitulo } from './useTitulo.js'

// Faz o papel do banco quando o Stripe não está configurado. Nenhum campo de cartão: não há o que digitar.
export default function PaginaPagamento({ id }) {
  useTitulo('Pagamento simulado')
  const { dados: p, erro, recarregar } = useDados(`/pedidos/${id}`)
  const [recusado, setRecusado] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [falha, setFalha] = useState(null)
  if (erro) return <div className="loja"><Erro erro={erro} tentar={recarregar} /></div>
  if (!p) return <div className="loja"><Carregando /></div>

  const responder = async (aprovado) => {
    setEnviando(true)
    setFalha(null)
    try {
      await api(`/pedidos/${id}/pagamento-simulado`, { metodo: 'POST', corpo: { aprovado } })
      if (aprovado) location.replace(`#/pedido/${id}`)
      else setRecusado(true)
    } catch (e) {
      setFalha(e)
    }
    setEnviando(false)
  }

  return (
    <div className="loja">
      <AvisoDemo />
      <section className="pagamento">
        <p className="rotulo">Pagamento simulado</p>
        <h1>{reais(p.total_centavos)}</h1>
        <p>Pedido {numeroPedido(p.id)}</p>
        <div className="cartao" aria-label="Cartão fictício com final 4242">
          <span>Cartão fictício</span>
          <strong>•••• •••• •••• 4242</strong>
          <span>{p.entrega.nome}</span>
        </div>
        {p.status !== 'aguardando' ? (
          <a className="botao cheio" href={`#/pedido/${id}`}>
            Ver o pedido
          </a>
        ) : (
          <>
            {recusado && (
              <p className="checkout-falha" role="alert">
                O cartão fictício foi recusado. Seu pedido continua reservado: tente de novo.
              </p>
            )}
            {falha && (
              <p className="checkout-falha" role="alert">
                {falha.message}
              </p>
            )}
            <button type="button" className="botao cheio" disabled={enviando} onClick={() => responder(true)}>
              Aprovar pagamento
            </button>
            <button type="button" className="botao" disabled={enviando} onClick={() => responder(false)}>
              Simular cartão recusado
            </button>
          </>
        )}
      </section>
    </div>
  )
}
