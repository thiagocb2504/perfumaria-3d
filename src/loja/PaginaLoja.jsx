import { useEffect, useRef, useState } from 'react'
import { useDados } from './api.js'
import { plural, reais } from './formato.js'
import { AvisoDemo, Carregando, CartaoPerfume, Erro } from './partes.jsx'
import { useTitulo } from './useTitulo.js'

const PRECO_TETO = 1800
const ORDENS = [
  ['destaque', 'Destaques'],
  ['menor', 'Menor preço'],
  ['maior', 'Maior preço'],
  ['nome', 'Nome'],
]

// Catálogo com busca e filtros. Tudo fica no endereço: dá para compartilhar e voltar.
export default function PaginaLoja({ consulta }) {
  useTitulo('Loja')
  const filtros = new URLSearchParams(consulta)
  const ler = (k) => filtros.get(k) || ''
  const { dados, erro, carregando, recarregar } = useDados(`/produtos${consulta ? `?${consulta}` : ''}`)
  const { dados: opcoes } = useDados('/filtros')
  const [busca, setBusca] = useState(ler('busca'))
  const [precoMax, setPrecoMax] = useState(Number(ler('preco_max')) || PRECO_TETO)
  const topo = useRef()

  // replace: mexer num filtro não enche o histórico do navegador; mudar de página, sim
  const aplicar = (mudancas, { historico = false } = {}) => {
    const novos = new URLSearchParams(location.hash.split('?')[1])
    const mudou = Object.entries(mudancas).filter(([k, v]) => (novos.get(k) || '') !== v)
    if (!mudou.length || !location.hash.startsWith('#/loja')) return
    if (!('pagina' in mudancas)) novos.delete('pagina') // filtro novo começa da primeira página
    for (const [k, v] of mudou) {
      if (v) novos.set(k, v)
      else novos.delete(k)
    }
    const destino = `#/loja${novos.size ? `?${novos}` : ''}`
    if (historico) location.hash = destino
    else location.replace(destino)
  }

  // endereço mudou por fora (voltar, limpar): os campos acompanham
  const buscaUrl = ler('busca')
  const precoUrl = Number(ler('preco_max')) || PRECO_TETO
  const [vistos, setVistos] = useState({ buscaUrl, precoUrl })
  if (vistos.buscaUrl !== buscaUrl || vistos.precoUrl !== precoUrl) {
    setVistos({ buscaUrl, precoUrl })
    if (buscaUrl !== busca.trim()) setBusca(buscaUrl)
    setPrecoMax(precoUrl)
  }

  useEffect(() => {
    const t = setTimeout(() => aplicar({ busca: busca.trim() }), 300)
    return () => clearTimeout(t)
  }, [busca])
  useEffect(() => {
    const t = setTimeout(() => aplicar({ preco_max: precoMax < PRECO_TETO ? String(precoMax) : '' }), 250)
    return () => clearTimeout(t)
  }, [precoMax])

  const irPagina = (n) => {
    aplicar({ pagina: n > 1 ? String(n) : '' }, { historico: true })
    topo.current?.scrollIntoView({ behavior: 'instant' })
  }
  const filtrando = [...filtros.keys()].some((k) => k !== 'ordem' && k !== 'pagina')

  return (
    <div className="loja">
      <AvisoDemo />
      <header className="loja-topo">
        <p className="rotulo">A loja</p>
        <h1>Todos os perfumes</h1>
      </header>

      <div className="loja-corpo" ref={topo}>
        <form className="filtros" role="search" onSubmit={(e) => e.preventDefault()}>
          <div className="campo">
            <label htmlFor="busca">Buscar</label>
            <input id="busca" type="search" value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Nome ou casa" maxLength={60} />
          </div>
          <div className="campo">
            <label htmlFor="casa">Casa</label>
            <select id="casa" value={ler('casa')} onChange={(e) => aplicar({ casa: e.target.value })}>
              <option value="">Todas</option>
              {opcoes?.casas.map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.nome}
                </option>
              ))}
            </select>
          </div>
          <div className="campo">
            <label htmlFor="nota">Nota olfativa</label>
            <select id="nota" value={ler('nota')} onChange={(e) => aplicar({ nota: e.target.value })}>
              <option value="">Todas</option>
              {opcoes?.notas.map((n) => (
                <option key={n.nota} value={n.nota}>
                  {n.nota} ({n.perfumes})
                </option>
              ))}
            </select>
          </div>
          <div className="campo">
            <label htmlFor="preco">
              100 ml até <strong>{precoMax < PRECO_TETO ? reais(precoMax * 100) : 'qualquer preço'}</strong>
            </label>
            <input id="preco" type="range" min={900} max={PRECO_TETO} step={50} value={precoMax} onChange={(e) => setPrecoMax(Number(e.target.value))} />
          </div>
          <label className="marcar">
            <input type="checkbox" checked={ler('disponivel') === '1'} onChange={(e) => aplicar({ disponivel: e.target.checked ? '1' : '' })} />
            Só com estoque
          </label>
          {filtrando && (
            <button type="button" className="link" onClick={() => location.replace('#/loja')}>
              Limpar filtros
            </button>
          )}
        </form>

        <section className="loja-lista" aria-label="Perfumes">
          <div className="loja-barra">
            <p aria-live="polite">{dados ? plural(dados.total, 'perfume', 'perfumes') : ' '}</p>
            <label>
              Ordenar{' '}
              <select value={ler('ordem') || 'destaque'} onChange={(e) => aplicar({ ordem: e.target.value === 'destaque' ? '' : e.target.value })}>
                {ORDENS.map(([v, t]) => (
                  <option key={v} value={v}>
                    {t}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {erro ? (
            <Erro erro={erro} tentar={recarregar} />
          ) : !dados ? (
            <Carregando />
          ) : dados.total === 0 ? (
            <div className="loja-vazio">
              <h2>Nenhum perfume encontrado</h2>
              <p>Tente outra palavra ou tire algum filtro.</p>
              <button type="button" className="botao" onClick={() => location.replace('#/loja')}>
                Limpar filtros
              </button>
            </div>
          ) : (
            <>
              <div className={`produtos ${carregando ? 'trocando' : ''}`} aria-busy={carregando}>
                {dados.produtos.map((p) => (
                  <CartaoPerfume key={p.slug} p={p} />
                ))}
              </div>
              {dados.paginas > 1 && (
                <nav className="paginas" aria-label="Páginas">
                  {Array.from({ length: dados.paginas }, (_, i) => i + 1).map((n) => (
                    <button key={n} type="button" onClick={() => irPagina(n)} aria-current={n === dados.pagina ? 'page' : undefined} aria-label={`Página ${n}`}>
                      {n}
                    </button>
                  ))}
                </nav>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  )
}
