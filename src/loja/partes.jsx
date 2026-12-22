import { asset } from '../asset.js'
import { MAX_POR_ITEM } from './carrinho.js'
import { reais } from './formato.js'

export function AvisoDemo() {
  return (
    <p className="loja-aviso" role="note">
      <strong>Loja de demonstração.</strong> Nenhuma venda é feita e os preços são fictícios.
    </p>
  )
}

export function Erro({ erro, tentar }) {
  return (
    <div className="loja-vazio" role="alert">
      <h2>Não deu para carregar</h2>
      <p>{erro.message}</p>
      {tentar && (
        <button type="button" className="botao" onClick={tentar}>
          Tentar de novo
        </button>
      )}
    </div>
  )
}

export const Carregando = () => <div className="loja-carregando" aria-busy="true" aria-label="Carregando" />

export function Quantidade({ valor, max = MAX_POR_ITEM, mudar, min = 1, nome }) {
  const limite = Math.min(max, MAX_POR_ITEM)
  return (
    <div className="quantidade" role="group" aria-label={`Quantidade de ${nome}`}>
      <button type="button" onClick={() => mudar(valor - 1)} disabled={valor <= min} aria-label="Diminuir">
        −
      </button>
      <output aria-live="polite">{valor}</output>
      <button type="button" onClick={() => mudar(valor + 1)} disabled={valor >= limite} aria-label="Aumentar">
        +
      </button>
    </div>
  )
}

export function CartaoPerfume({ p }) {
  const esgotado = p.estoque_total === 0
  return (
    <a className="produto" href={`#/perfume/${p.slug}`}>
      <span className="produto-foto">
        <img src={asset(p.foto)} alt="" loading="lazy" decoding="async" />
        {esgotado ? <span className="selo">Esgotado</span> : p.campeao ? <span className="selo">Campeão</span> : null}
      </span>
      <span className="produto-casa">{p.casa}</span>
      <span className="produto-nome">{p.nome}</span>
      <span className="produto-preco">
        a partir de <strong>{reais(p.preco_min)}</strong>
      </span>
    </a>
  )
}

export function Totais({ totais, cupom, frete }) {
  return (
    <dl className="totais">
      <div>
        <dt>Produtos</dt>
        <dd>{reais(totais.subtotal)}</dd>
      </div>
      {totais.desconto > 0 && (
        <div>
          <dt>Cupom {cupom}</dt>
          <dd>− {reais(totais.desconto)}</dd>
        </div>
      )}
      <div>
        <dt>Entrega</dt>
        <dd>{!frete ? 'calculada com o CEP' : totais.frete ? reais(totais.frete) : 'grátis'}</dd>
      </div>
      <div className="totais-final">
        <dt>Total</dt>
        <dd>{reais(totais.total)}</dd>
      </div>
    </dl>
  )
}
