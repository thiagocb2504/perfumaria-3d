import { useEffect, useRef, useState } from 'react'
import { asset } from '../asset.js'
import { definir, fecharCarrinho, useCarrinho, useCotacao, usarCupom } from './carrinho.js'
import { reais, tamanho } from './formato.js'
import { AvisoDemo, Quantidade, Totais } from './partes.jsx'
import './loja.css'

// Carrinho lateral. <dialog> nativo: o foco fica preso dentro, Esc fecha e o resto da página fica inerte.
export default function Gaveta() {
  const { aberto, itens, cupom } = useCarrinho()
  const { cotacao, erro, atualizando, recarregar } = useCotacao({ ligada: aberto })
  const [digitado, setDigitado] = useState(cupom)
  const ref = useRef()

  useEffect(() => {
    const d = ref.current
    if (aberto && !d.open) d.showModal()
    if (!aberto && d.open) d.close()
    document.body.style.overflow = aberto ? 'hidden' : ''
    return () => {
      document.body.style.overflow = ''
    }
  }, [aberto])

  // trocar de página (inclusive pelo botão voltar) fecha o carrinho
  useEffect(() => {
    window.addEventListener('hashchange', fecharCarrinho)
    return () => window.removeEventListener('hashchange', fecharCarrinho)
  }, [])

  const linhas = (cotacao?.linhas || []).filter((l) => itens.some((i) => i.variante === l.id))
  const falta = linhas.some((l) => l.falta)

  return (
    <dialog ref={ref} className="gaveta" aria-labelledby="gaveta-titulo" onClose={fecharCarrinho} onClick={(e) => e.target === ref.current && fecharCarrinho()}>
      <div className="gaveta-dentro">
        <header className="gaveta-topo">
          <h2 id="gaveta-titulo">Carrinho</h2>
          <button type="button" onClick={fecharCarrinho} aria-label="Fechar carrinho">
            ×
          </button>
        </header>

        {itens.length === 0 ? (
          <div className="loja-vazio">
            <p>Seu carrinho está vazio.</p>
            <a className="botao" href="#/loja" onClick={fecharCarrinho}>
              Ver a loja
            </a>
          </div>
        ) : erro ? (
          <div className="loja-vazio" role="alert">
            <p>{erro.message}</p>
            <button type="button" className="botao" onClick={recarregar}>
              Tentar de novo
            </button>
          </div>
        ) : (
          <>
            <ul className="gaveta-lista" aria-busy={atualizando}>
              {linhas.map((l) => {
                const quantidade = itens.find((i) => i.variante === l.id).quantidade
                return (
                  <li key={l.id}>
                    <img src={asset(l.foto)} alt="" />
                    <div>
                      <a href={`#/perfume/${l.slug}`}>{l.nome}</a>
                      <p>
                        {l.casa} · {tamanho(l.ml)}
                      </p>
                      <div className="gaveta-linha">
                        <Quantidade nome={l.nome} valor={quantidade} max={l.estoque} mudar={(q) => definir(l.id, q)} />
                        <strong>{reais(l.preco_centavos * quantidade)}</strong>
                      </div>
                      {l.falta && (
                        <p className="campo-erro" role="alert">
                          {l.estoque ? `Só há ${l.estoque} em estoque. ` : 'Esgotou. '}
                          <button type="button" onClick={() => definir(l.id, l.estoque)}>
                            {l.estoque ? `Ficar com ${l.estoque}` : 'Tirar do carrinho'}
                          </button>
                        </p>
                      )}
                    </div>
                    <button type="button" className="gaveta-tirar" onClick={() => definir(l.id, 0)} aria-label={`Tirar ${l.nome} do carrinho`}>
                      ×
                    </button>
                  </li>
                )
              })}
            </ul>

            <footer className="gaveta-fim">
              <form
                className="cupom"
                onSubmit={(e) => {
                  e.preventDefault()
                  usarCupom(digitado)
                }}
              >
                <label htmlFor="cupom">Cupom</label>
                <input id="cupom" value={digitado} onChange={(e) => setDigitado(e.target.value)} placeholder="BEMVINDO10" autoComplete="off" maxLength={30} aria-describedby="cupom-aviso" />
                <button type="submit">Aplicar</button>
              </form>
              <p id="cupom-aviso" className={cotacao?.avisoCupom ? 'campo-erro' : 'cupom-ok'} aria-live="polite">
                {cotacao?.avisoCupom || (cotacao?.cupom ? `Cupom ${cotacao.cupom} aplicado.` : '')}
              </p>
              {cotacao && <Totais totais={cotacao.totais} cupom={cotacao.cupom} frete={cotacao.frete} />}
              {falta || !cotacao ? (
                <button type="button" className="botao cheio" disabled>
                  Finalizar pedido
                </button>
              ) : (
                <a className="botao cheio" href="#/checkout">
                  Finalizar pedido
                </a>
              )}
              <AvisoDemo />
            </footer>
          </>
        )}
      </div>
    </dialog>
  )
}
