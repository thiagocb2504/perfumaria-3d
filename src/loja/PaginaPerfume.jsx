import { useState } from 'react'
import { asset } from '../asset.js'
import { linkCasa } from '../rota.js'
import { useDados } from './api.js'
import { abrirCarrinho, MAX_POR_ITEM, somar, useCarrinho } from './carrinho.js'
import { reais, tamanho } from './formato.js'
import { AvisoDemo, Carregando, CartaoPerfume, Erro, Quantidade } from './partes.jsx'
import { useTitulo } from './useTitulo.js'

const CAMADAS = [
  ['topo', 'Topo'],
  ['coracao', 'Coração'],
  ['fundo', 'Fundo'],
]

function textoEstoque(n) {
  if (n === 0) return 'Esgotado neste tamanho'
  if (n <= 3) return n === 1 ? 'Última unidade' : `Últimas ${n} unidades`
  return 'Em estoque'
}

function Compra({ p }) {
  // começa no 50 ml; se acabou, no primeiro tamanho que tiver
  const [id, setId] = useState(() => (p.variantes.find((v) => v.ml === 50 && v.estoque) || p.variantes.find((v) => v.estoque) || p.variantes[0]).id)
  const [quantidade, setQuantidade] = useState(1)
  const { itens } = useCarrinho()
  const v = p.variantes.find((x) => x.id === id)
  const noCarrinho = itens.find((i) => i.variante === id)?.quantidade || 0
  const cabem = Math.max(0, Math.min(v.estoque, MAX_POR_ITEM) - noCarrinho)

  return (
    <form
      className="compra"
      onSubmit={(e) => {
        e.preventDefault()
        somar(id, Math.min(quantidade, cabem))
        setQuantidade(1)
        abrirCarrinho()
      }}
    >
      <fieldset className="tamanhos">
        <legend>Tamanho</legend>
        {p.variantes.map((x) => (
          <label key={x.id} className={x.estoque ? '' : 'esgotado'}>
            <input
              type="radio"
              name="tamanho"
              value={x.id}
              checked={x.id === id}
              onChange={() => {
                setId(x.id)
                setQuantidade(1)
              }}
            />
            <span>
              {tamanho(x.ml)}
              <small>{reais(x.preco_centavos)}</small>
            </span>
          </label>
        ))}
      </fieldset>
      <p className="compra-preco" aria-live="polite">
        <strong>{reais(v.preco_centavos * quantidade)}</strong>
        <span className={v.estoque <= 3 ? 'pouco' : ''}>{textoEstoque(v.estoque)}</span>
      </p>
      <div className="compra-acao">
        <Quantidade nome={p.nome} valor={quantidade} max={Math.max(1, cabem)} mudar={setQuantidade} />
        <button type="submit" className="botao cheio" disabled={cabem === 0}>
          {v.estoque === 0 ? 'Esgotado' : cabem === 0 ? 'Limite no carrinho' : 'Pôr no carrinho'}
        </button>
      </div>
      {noCarrinho > 0 && (
        <p className="compra-nota">
          Você já tem {noCarrinho} no carrinho.{' '}
          <button type="button" className="link" onClick={abrirCarrinho}>
            Ver carrinho
          </button>
        </p>
      )}
    </form>
  )
}

export default function PaginaPerfume({ slug }) {
  const { dados: p, erro, recarregar } = useDados(`/produtos/${slug}`)
  useTitulo(p?.nome)
  if (erro?.status === 404)
    return (
      <div className="loja">
        <div className="loja-vazio">
          <h1>Perfume não encontrado</h1>
          <a className="botao" href="#/loja">
            Ver todos
          </a>
        </div>
      </div>
    )
  if (erro) return <div className="loja"><Erro erro={erro} tentar={recarregar} /></div>
  if (!p) return <div className="loja"><Carregando /></div>
  const camadas = p.sem_piramide ? [['coracao', 'Notas']] : CAMADAS.filter(([k]) => p.piramide[k].length)

  return (
    <div className="loja">
      <AvisoDemo />
      <nav className="migalhas" aria-label="Você está em">
        <a href="#/loja">Loja</a> <span aria-hidden="true">/</span> <a href={`#/loja?casa=${p.casa_slug}`}>{p.casa}</a>
      </nav>
      <article className="perfume">
        <div className="perfume-foto">
          <img src={asset(p.foto)} alt={`Frasco de ${p.nome}`} />
        </div>
        <div className="perfume-texto">
          <p className="rotulo">{p.casa}</p>
          <h1>{p.nome}</h1>
          {p.historia && <p className="perfume-historia">{p.historia}</p>}
          <Compra key={p.slug} p={p} />
          <section className="perfume-notas" aria-label="Notas olfativas">
            <dl className="piramide">
              {camadas.map(([k, rotulo]) => (
                <div key={k}>
                  <dt>{rotulo}</dt>
                  <dd>
                    {p.piramide[k].map((n, i) => (
                      <span key={n}>
                        {i > 0 && <span className="separador"> · </span>}
                        <a className="nota" href={`#/loja?${new URLSearchParams({ nota: n })}`}>
                          {n}
                        </a>
                      </span>
                    ))}
                  </dd>
                </div>
              ))}
            </dl>
          </section>
          <a className="casa-site" href={linkCasa(p.casa_slug)}>
            {p.campeao ? 'Ver este frasco em 3D' : `Conhecer a ${p.casa}`}
          </a>
        </div>
      </article>
      {p.parecidos.length > 0 && (
        <section className="parecidos">
          <h2>Com notas parecidas</h2>
          <div className="produtos quatro">
            {p.parecidos.map((x) => (
              <CartaoPerfume key={x.slug} p={x} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
