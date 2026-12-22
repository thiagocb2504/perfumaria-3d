import { useState } from 'react'
import { asset } from '../asset.js'
import { api, useDados } from './api.js'
import { data, plural, reais, STATUS } from './formato.js'
import { AvisoDemo, Carregando, Erro } from './partes.jsx'
import { useTitulo } from './useTitulo.js'

function Pedidos() {
  const { dados, erro, recarregar } = useDados('/pedidos')
  if (erro) return <Erro erro={erro} tentar={recarregar} />
  if (!dados) return <Carregando />
  if (!dados.pedidos.length)
    return (
      <div className="loja-vazio">
        <p>Você ainda não fez nenhum pedido.</p>
        <a className="botao" href="#/loja">
          Ver a loja
        </a>
      </div>
    )
  return (
    <ul className="meus-pedidos">
      {dados.pedidos.map((p) => (
        <li key={p.id}>
          <a href={`#/pedido/${p.id}`}>
            <img src={asset(p.foto)} alt="" />
            <span>
              {p.nomes}
              <small>
                {data(p.criado_em)} · {plural(p.unidades, 'unidade', 'unidades')}
              </small>
            </span>
            <span className={`estado ${p.status}`}>{STATUS[p.status]}</span>
            <strong>{reais(p.total_centavos)}</strong>
          </a>
        </li>
      ))}
    </ul>
  )
}

export default function PaginaConta() {
  useTitulo('Minha conta')
  const { dados: sessao, erro, recarregar } = useDados('/sessao')
  const [falha, setFalha] = useState(null)
  const trocar = async (metodo, corpo, destino) => {
    setFalha(null)
    try {
      await api('/sessao', { metodo, corpo })
      if (destino) location.hash = destino
      else recarregar()
    } catch (e) {
      setFalha(e)
    }
  }
  if (erro) return <div className="loja"><Erro erro={erro} tentar={recarregar} /></div>
  if (!sessao) return <div className="loja"><Carregando /></div>

  return (
    <div className="loja">
      <AvisoDemo />
      <header className="loja-topo">
        <p className="rotulo">Conta de demonstração</p>
        <h1>{sessao.papel ? 'Meus pedidos' : 'Entre sem cadastro'}</h1>
      </header>
      {falha && (
        <p className="checkout-falha" role="alert">
          {falha.message}
        </p>
      )}
      {sessao.papel && <Pedidos />}
      <div className="entradas">
        {!sessao.papel && (
          <section>
            <h2>Cliente</h2>
            <p>Compre, acompanhe e cancele pedidos. Não pede e-mail nem senha.</p>
            <button type="button" className="botao" onClick={() => trocar('POST', { papel: 'cliente' })}>
              Entrar como cliente
            </button>
          </section>
        )}
        <section>
          <h2>Painel da loja</h2>
          <p>Veja as vendas, envie os pedidos e ajuste o estoque, como quem cuida da loja.</p>
          <button type="button" className="botao" onClick={() => trocar('POST', { papel: 'admin' }, '#/painel')}>
            Abrir o painel
          </button>
        </section>
      </div>
      {sessao.papel && (
        <p className="conta-sair">
          <button type="button" className="link" onClick={() => trocar('DELETE')}>
            Sair desta conta
          </button>{' '}
          (sem senha, não dá para voltar a ela)
        </p>
      )}
    </div>
  )
}
