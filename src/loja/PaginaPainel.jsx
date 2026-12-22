import { useState } from 'react'
import { api, useDados } from './api.js'
import { data, numeroPedido, plural, reais, STATUS, tamanho } from './formato.js'
import { AvisoDemo, Carregando, Erro } from './partes.jsx'
import { useTitulo } from './useTitulo.js'

const DIA_CURTO = new Intl.DateTimeFormat('pt-BR', { weekday: 'short', timeZone: 'UTC' })
const DIA_LONGO = new Intl.DateTimeFormat('pt-BR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' })

// os 7 últimos dias no horário de Brasília, inclusive os sem venda
function semana(dias) {
  const receita = new Map(dias.map((d) => [d.dia, d.receita]))
  return Array.from({ length: 7 }, (_, i) => {
    const d = new Date(Date.now() - 3 * 3600e3 - (6 - i) * 86400e3)
    return { d, receita: receita.get(d.toISOString().slice(0, 10)) || 0 }
  })
}

function Receita({ dias }) {
  const lista = semana(dias)
  const maior = Math.max(...lista.map((x) => x.receita))
  return (
    <figure className="grafico">
      <figcaption>Receita por dia</figcaption>
      {maior === 0 ? (
        <p className="grafico-vazio">Nenhuma venda paga nos últimos 7 dias.</p>
      ) : (
        <>
          <div className="barras" aria-hidden="true">
            {lista.map(({ d, receita }) => (
              <div key={d} className="barra">
                <span className={`barra-valor ${receita === maior ? 'fixo' : ''}`}>{reais(receita)}</span>
                <span className="barra-area">
                  <span style={{ height: `${(receita / maior) * 100}%` }} />
                </span>
                <span className="barra-dia">{DIA_CURTO.format(d).replace('.', '')}</span>
              </div>
            ))}
          </div>
          <table className="so-leitor">
            <caption>Receita por dia</caption>
            <tbody>
              {lista.map(({ d, receita }) => (
                <tr key={d}>
                  <th scope="row">{DIA_LONGO.format(d)}</th>
                  <td>{reais(receita)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </figure>
  )
}

function Pedidos({ aoMudar }) {
  const { dados, erro, recarregar } = useDados('/painel/pedidos')
  const [falha, setFalha] = useState(null)
  if (erro) return <Erro erro={erro} tentar={recarregar} />
  if (!dados) return <Carregando />
  const avancar = async (id) => {
    setFalha(null)
    await api(`/painel/pedidos/${id}/avancar`, { metodo: 'POST', corpo: {} }).catch(setFalha)
    recarregar()
    aoMudar()
  }
  return (
    <>
      {falha && <p className="checkout-falha" role="alert">{falha.message}</p>}
      {dados.pedidos.length === 0 ? (
        <p className="grafico-vazio">Nenhum pedido ainda. Faça uma compra na loja e ela aparece aqui.</p>
      ) : (
        <div className="rola">
          <table className="tabela">
            <thead>
              <tr>
                <th>Pedido</th>
                <th>Itens</th>
                <th>Destino</th>
                <th className="num">Total</th>
                <th>Situação</th>
                <th>
                  <span className="so-leitor">Ação</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {dados.pedidos.map((p) => (
                <tr key={p.id}>
                  <td>
                    {numeroPedido(p.id)}
                    <small>{data(p.criado_em)}</small>
                  </td>
                  <td>{p.itens}</td>
                  <td>
                    {p.cidade}/{p.uf}
                  </td>
                  <td className="num">{reais(p.total_centavos)}</td>
                  <td>
                    <span className={`estado ${p.status}`}>{STATUS[p.status]}</span>
                  </td>
                  <td>
                    {(p.status === 'pago' || p.status === 'enviado') && (
                      <button type="button" className="link" onClick={() => avancar(p.id)}>
                        {p.status === 'pago' ? 'Marcar enviado' : 'Marcar entregue'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}

function LinhaEstoque({ v, aoSalvar }) {
  const [valor, setValor] = useState(String(v.estoque))
  const [aviso, setAviso] = useState('')
  const n = Number(valor)
  const valido = valor !== '' && Number.isInteger(n) && n >= 0 && n <= 99
  const salvar = async (e) => {
    e.preventDefault()
    try {
      await api(`/painel/estoque/${v.id}`, { metodo: 'PATCH', corpo: { estoque: n } })
      setAviso('Salvo')
      aoSalvar(v.id, n)
    } catch (erro) {
      setAviso(erro.message)
    }
  }
  return (
    <tr>
      <td>
        {v.nome}
        <small>{v.casa}</small>
      </td>
      <td>{tamanho(v.ml)}</td>
      <td className="num">{reais(v.preco_centavos)}</td>
      <td>
        <form className="estoque" onSubmit={salvar}>
          <input
            type="number"
            min={0}
            max={99}
            value={valor}
            onChange={(e) => {
              setValor(e.target.value)
              setAviso('')
            }}
            aria-label={`Estoque de ${v.nome}, ${tamanho(v.ml)}`}
          />
          <button type="submit" className="link" disabled={!valido || n === v.estoque}>
            Salvar
          </button>
          <span role="status">{aviso}</span>
        </form>
      </td>
    </tr>
  )
}

function Estoque({ aoMudar }) {
  const { dados, erro, recarregar, trocar } = useDados('/painel/estoque')
  const [busca, setBusca] = useState('')
  if (erro) return <Erro erro={erro} tentar={recarregar} />
  if (!dados) return <Carregando />
  const termo = busca.trim().toLowerCase()
  const achados = dados.variantes.filter((v) => `${v.nome} ${v.casa}`.toLowerCase().includes(termo))
  return (
    <>
      <div className="campo estoque-busca">
        <label htmlFor="busca-estoque">Buscar no estoque</label>
        <input id="busca-estoque" type="search" value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Nome ou casa" />
      </div>
      <div className="rola">
        <table className="tabela">
          <thead>
            <tr>
              <th>Perfume</th>
              <th>Tamanho</th>
              <th className="num">Preço</th>
              <th>Estoque</th>
            </tr>
          </thead>
          <tbody>
            {achados.slice(0, 30).map((v) => (
              <LinhaEstoque
                key={v.id}
                v={v}
                aoSalvar={(id, estoque) => {
                  trocar({ variantes: dados.variantes.map((x) => (x.id === id ? { ...x, estoque } : x)) })
                  aoMudar()
                }}
              />
            ))}
          </tbody>
        </table>
      </div>
      <p className="tabela-nota">
        {achados.length > 30 ? `Mostrando os 30 com menos estoque, de ${achados.length}. Use a busca para achar os outros.` : plural(achados.length, 'tamanho', 'tamanhos')}
      </p>
    </>
  )
}

export default function PaginaPainel() {
  useTitulo('Painel')
  const { dados: r, erro, recarregar } = useDados('/painel/resumo')
  if (erro?.status === 401 || erro?.status === 403)
    return (
      <div className="loja">
        <div className="loja-vazio">
          <h1>Painel da loja</h1>
          <p>{erro.message}</p>
          <a className="botao" href="#/conta">
            Ir para a entrada
          </a>
        </div>
      </div>
    )
  if (erro) return <div className="loja"><Erro erro={erro} tentar={recarregar} /></div>
  if (!r) return <div className="loja"><Carregando /></div>
  return (
    <div className="loja painel">
      <AvisoDemo />
      <header className="loja-topo">
        <p className="rotulo">Painel da loja</p>
        <h1>Últimos 7 dias</h1>
        <p className="painel-nota">Aparecem aqui os pedidos de todos os visitantes, sem nome nem endereço. O estoque volta ao normal todo dia.</p>
      </header>
      <dl className="numeros">
        <div>
          <dt>Receita</dt>
          <dd>{reais(r.receita)}</dd>
        </div>
        <div>
          <dt>Pedidos pagos</dt>
          <dd>{r.vendas}</dd>
        </div>
        <div>
          <dt>Valor médio</dt>
          <dd>{reais(r.ticket)}</dd>
        </div>
        <div>
          <dt>Tamanhos com até 3 unidades</dt>
          <dd>{r.estoque_baixo}</dd>
        </div>
      </dl>
      <div className="painel-duplo">
        <Receita dias={r.dias} />
        <section className="grafico">
          <h2>Mais vendidos</h2>
          {r.mais_vendidos.length ? (
            <ol>
              {r.mais_vendidos.map((m) => (
                <li key={`${m.casa}${m.nome}`}>
                  <span>
                    {m.nome}
                    <small>{m.casa}</small>
                  </span>
                  <strong>{m.unidades}</strong>
                </li>
              ))}
            </ol>
          ) : (
            <p className="grafico-vazio">Ainda sem vendas.</p>
          )}
        </section>
      </div>
      <section>
        <h2>Pedidos</h2>
        <Pedidos aoMudar={recarregar} />
      </section>
      <section>
        <h2>Estoque</h2>
        <Estoque aoMudar={recarregar} />
      </section>
    </div>
  )
}
