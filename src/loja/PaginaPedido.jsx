import { useEffect, useState } from 'react'
import { asset } from '../asset.js'
import { api, useDados } from './api.js'
import { somar } from './carrinho.js'
import { data, numeroPedido, plural, reais, STATUS, tamanho } from './formato.js'
import { AvisoDemo, Carregando, Erro, Totais } from './partes.jsx'
import { useTitulo } from './useTitulo.js'

const CAMINHO = ['pago', 'enviado', 'entregue']

export default function PaginaPedido({ id }) {
  useTitulo(`Pedido ${numeroPedido(id)}`)
  const { dados: p, erro, recarregar, trocar } = useDados(`/pedidos/${id}`)
  const [ocupado, setOcupado] = useState(false)
  const [falha, setFalha] = useState(null)

  // voltou do Stripe: pergunta ao servidor, que confere com o Stripe (até 5 vezes)
  const conferir = p?.status === 'aguardando' && p.pagamento === 'stripe'
  useEffect(() => {
    if (!conferir) return
    let vezes = 0
    let t
    let vivo = true
    const ver = async () => {
      const novo = await api(`/pedidos/${id}/conferir`, { metodo: 'POST', corpo: {} }).catch(() => null)
      if (!vivo) return
      if (novo && novo.status !== 'aguardando') trocar(novo)
      else if (++vezes < 5) t = setTimeout(ver, 2500)
    }
    ver()
    return () => {
      vivo = false
      clearTimeout(t)
    }
  }, [conferir, id, trocar])

  if (erro) return <div className="loja"><Erro erro={erro} tentar={recarregar} /></div>
  if (!p) return <div className="loja"><Carregando /></div>

  const cancelar = async () => {
    setOcupado(true)
    setFalha(null)
    try {
      trocar(await api(`/pedidos/${id}/cancelar`, { metodo: 'POST', corpo: {} }))
    } catch (e) {
      setFalha(e)
    }
    setOcupado(false)
  }
  const refazer = () => {
    p.itens.forEach((i) => somar(i.variante_id, i.quantidade))
    location.hash = '#/checkout'
  }
  const feito = CAMINHO.indexOf(p.status)

  return (
    <div className="loja">
      <AvisoDemo />
      <header className="pedido-topo" role="status">
        <p className="rotulo">Pedido {numeroPedido(p.id)}</p>
        <h1>{{ aguardando: 'Falta só o pagamento', pago: 'Pedido confirmado', enviado: 'Seu pedido saiu', entregue: 'Pedido entregue', cancelado: 'Pedido cancelado' }[p.status]}</h1>
        <p>
          {p.status === 'aguardando' && `Os perfumes ficam reservados até ${data(p.expira_em)}.`}
          {p.status === 'pago' && 'É uma demonstração: nada foi cobrado e nada será enviado.'}
          {p.status === 'cancelado' && 'Os perfumes voltaram para o estoque.'}
        </p>
      </header>

      {feito >= 0 && (
        <ol className="andamento">
          {CAMINHO.map((s, i) => (
            <li key={s} className={i <= feito ? 'feito' : ''} aria-current={i === feito ? 'step' : undefined}>
              {STATUS[s]}
            </li>
          ))}
        </ol>
      )}

      {falha && (
        <p className="checkout-falha" role="alert">
          {falha.message}
        </p>
      )}
      <div className="pedido-acoes">
        {p.status === 'aguardando' && (
          <>
            <a className="botao cheio" href={p.stripe_url || `#/pagamento/${p.id}`}>
              Pagar agora (teste)
            </a>
            <button type="button" className="botao" onClick={cancelar} disabled={ocupado}>
              Cancelar pedido
            </button>
          </>
        )}
        {p.status === 'cancelado' && (
          <button type="button" className="botao cheio" onClick={refazer}>
            Comprar de novo
          </button>
        )}
      </div>

      <div className="checkout">
        <section className="pedido-itens" aria-label="Itens">
          <ul>
            {p.itens.map((i) => (
              <li key={i.variante_id}>
                <img src={asset(i.foto)} alt="" />
                <span>
                  {i.nome}
                  <small>
                    {i.casa} · {tamanho(i.ml)} · {plural(i.quantidade, 'unidade', 'unidades')}
                  </small>
                </span>
                <strong>{reais(i.preco_centavos * i.quantidade)}</strong>
              </li>
            ))}
          </ul>
        </section>
        <aside className="resumo" aria-label="Resumo">
          <Totais totais={{ subtotal: p.subtotal_centavos, desconto: p.desconto_centavos, frete: p.frete_centavos, total: p.total_centavos }} cupom={p.cupom} frete />
          <p>
            {p.entrega.nome}
            <br />
            {p.entrega.rua}, {p.entrega.numero}
            {p.entrega.complemento && `, ${p.entrega.complemento}`}
            <br />
            {p.entrega.cidade}/{p.entrega.uf}
          </p>
          <a className="link" href="#/conta">
            Ver meus pedidos
          </a>
        </aside>
      </div>
    </div>
  )
}
