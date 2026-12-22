import { useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import { abrirCarrinho, esvaziar, useCarrinho, useCotacao } from './carrinho.js'
import { plural, reais, tamanho } from './formato.js'
import { AvisoDemo, Carregando, Erro, Totais } from './partes.jsx'
import { useTitulo } from './useTitulo.js'

const UFS = 'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split(' ')
// já vem preenchido: ninguém precisa (nem deve) escrever dados de verdade
const EXEMPLO = { nome: 'Ana Exemplo', cep: '01310-100', rua: 'Avenida Exemplo', numero: '100', complemento: 'Apto 12', cidade: 'São Paulo', uf: 'SP' }
const PASSOS = ['Endereço', 'Entrega', 'Revisão']

const soNumeros = (s) => s.replace(/\D/g, '')
const mascaraCep = (s) => soNumeros(s).slice(0, 8).replace(/^(\d{5})(\d)/, '$1-$2')

const REGRAS = {
  nome: (v) => v.trim().length < 3 && 'Escreva um nome com pelo menos 3 letras.',
  cep: (v) => soNumeros(v).length !== 8 && 'O CEP tem 8 números.',
  rua: (v) => v.trim().length < 3 && 'Escreva a rua.',
  numero: (v) => !v.trim() && 'Escreva o número.',
  cidade: (v) => v.trim().length < 2 && 'Escreva a cidade.',
  uf: (v) => !UFS.includes(v) && 'Escolha o estado.',
}

function Campo({ nome, rotulo, erro, children, className = '', ...resto }) {
  const id = `entrega-${nome}`
  const comum = { id, name: nome, 'aria-invalid': erro ? true : undefined, 'aria-describedby': erro ? `${id}-erro` : undefined, ...resto }
  return (
    <div className={`campo ${className}`}>
      <label htmlFor={id}>{rotulo}</label>
      {children ? <select {...comum}>{children}</select> : <input {...comum} autoComplete="off" />}
      {erro && (
        <p className="campo-erro" id={`${id}-erro`}>
          {erro}
        </p>
      )}
    </div>
  )
}

export default function PaginaCheckout() {
  useTitulo('Finalizar pedido')
  const { itens } = useCarrinho()
  const [passo, setPasso] = useState(0)
  const [entrega, setEntrega] = useState(EXEMPLO)
  const [erros, setErros] = useState({})
  const [frete, setFrete] = useState('economico')
  const [enviando, setEnviando] = useState(false)
  const [falha, setFalha] = useState(null)
  const { cotacao, erro, atualizando, recarregar } = useCotacao({ cep: soNumeros(entrega.cep).length === 8 ? soNumeros(entrega.cep) : null, frete })
  const titulo = useRef()
  const formulario = useRef()
  // mesma compra = mesma chave: repetir o envio não cria outro pedido
  const tentativa = useRef({ assinatura: null, chave: null })

  // ao trocar de passo, o foco vai para o título (quem usa leitor de tela percebe a mudança)
  const primeiro = useRef(true)
  useEffect(() => {
    if (primeiro.current) primeiro.current = false
    else titulo.current?.focus()
  }, [passo])

  // voltou da página de pagamento pelo botão "voltar": o navegador devolve a tela como estava
  useEffect(() => {
    const voltou = (e) => e.persisted && setEnviando(false)
    window.addEventListener('pageshow', voltou)
    return () => window.removeEventListener('pageshow', voltou)
  }, [])

  if (!itens.length && !enviando)
    return (
      <div className="loja">
        <AvisoDemo />
        <div className="loja-vazio">
          <h1>Seu carrinho está vazio</h1>
          <a className="botao" href="#/loja">
            Ver a loja
          </a>
        </div>
      </div>
    )
  if (erro) return <div className="loja"><Erro erro={erro} tentar={recarregar} /></div>
  if (!cotacao) return <div className="loja"><Carregando /></div>

  const mudar = (e) => {
    const { name, value } = e.target
    setEntrega((v) => ({ ...v, [name]: name === 'cep' ? mascaraCep(value) : value }))
    setErros((v) => ({ ...v, [name]: undefined }))
  }
  const mostrarErros = (novos) => {
    setErros(novos)
    setPasso(0)
    const primeiroErro = Object.keys(REGRAS).find((k) => novos[k])
    requestAnimationFrame(() => formulario.current?.elements[primeiroErro]?.focus())
  }
  const validar = () => {
    const novos = Object.fromEntries(Object.entries(REGRAS).map(([k, regra]) => [k, regra(entrega[k]) || undefined]))
    if (!Object.values(novos).some(Boolean)) return true
    mostrarErros(novos)
    return false
  }
  const falta = cotacao.linhas.some((l) => l.falta)

  const pagar = async () => {
    if (!validar()) return
    setEnviando(true)
    setFalha(null)
    const corpo = {
      itens,
      cupom: cotacao.cupom,
      frete,
      entrega: { ...entrega, cep: soNumeros(entrega.cep) },
      total_visto: cotacao.totais.total,
    }
    const assinatura = JSON.stringify(corpo)
    if (tentativa.current.assinatura !== assinatura) tentativa.current = { assinatura, chave: crypto.randomUUID() }
    try {
      const { ir_para } = await api('/pedidos', { metodo: 'POST', corpo: { ...corpo, chave: tentativa.current.chave } })
      esvaziar()
      location.assign(ir_para)
    } catch (e) {
      setEnviando(false)
      if (e.corpo.campos) {
        const campos = Object.fromEntries(Object.entries(e.corpo.campos).map(([k, v]) => [k.replace('entrega.', ''), v]))
        if (Object.keys(REGRAS).some((k) => campos[k])) return mostrarErros(campos)
      }
      setFalha(e)
      if (e.corpo.cotacao) recarregar()
    }
  }

  return (
    <div className="loja">
      <AvisoDemo />
      <ol className="passos" aria-label="Etapas do pedido">
        {PASSOS.map((p, i) => (
          <li key={p} className={i === passo ? 'atual' : i < passo ? 'feito' : ''} aria-current={i === passo ? 'step' : undefined}>
            <button type="button" disabled={i >= passo} onClick={() => setPasso(i)}>
              <span>{i + 1}</span> {p}
            </button>
          </li>
        ))}
      </ol>

      <div className="checkout">
        <section className="checkout-passo">
          <h1 ref={titulo} tabIndex={-1}>
            {['Para onde vai?', 'Como você quer receber?', 'Confira e pague'][passo]}
          </h1>

          {passo === 0 && (
            <form
              ref={formulario}
              noValidate
              onSubmit={(e) => {
                e.preventDefault()
                if (validar()) setPasso(1)
              }}
            >
              <p className="checkout-dica">Os dados já vêm preenchidos com um exemplo. Pode mudar, mas não use seu endereço de verdade: tudo é apagado depois de 7 dias.</p>
              <div className="campos">
                <Campo nome="nome" rotulo="Nome" value={entrega.nome} onChange={mudar} erro={erros.nome} maxLength={60} className="inteiro" />
                <Campo nome="cep" rotulo="CEP" value={entrega.cep} onChange={mudar} erro={erros.cep} inputMode="numeric" />
                <Campo nome="uf" rotulo="Estado" value={entrega.uf} onChange={mudar} erro={erros.uf}>
                  {UFS.map((u) => (
                    <option key={u}>{u}</option>
                  ))}
                </Campo>
                <Campo nome="cidade" rotulo="Cidade" value={entrega.cidade} onChange={mudar} erro={erros.cidade} maxLength={50} className="cidade" />
                <Campo nome="rua" rotulo="Rua" value={entrega.rua} onChange={mudar} erro={erros.rua} maxLength={80} className="inteiro" />
                <Campo nome="numero" rotulo="Número" value={entrega.numero} onChange={mudar} erro={erros.numero} maxLength={10} />
                <Campo nome="complemento" rotulo="Complemento" value={entrega.complemento} onChange={mudar} maxLength={40} className="dois" />
              </div>
              <button type="submit" className="botao cheio">
                Escolher a entrega
              </button>
            </form>
          )}

          {passo === 1 && (
            <form
              onSubmit={(e) => {
                e.preventDefault()
                setPasso(2)
              }}
            >
              <fieldset className="fretes" aria-busy={atualizando}>
                <legend>Entrega simulada para {entrega.cep}</legend>
                {cotacao.fretes.map((f) => (
                  <label key={f.tipo}>
                    <input type="radio" name="frete" checked={frete === f.tipo} onChange={() => setFrete(f.tipo)} />
                    <span>
                      <strong>{f.nome}</strong>
                      <small>chega em até {plural(f.prazo, 'dia útil', 'dias úteis')}</small>
                    </span>
                    <span>{f.centavos ? reais(f.centavos) : 'grátis'}</span>
                  </label>
                ))}
              </fieldset>
              <button type="submit" className="botao cheio" disabled={!cotacao.frete || atualizando}>
                Revisar o pedido
              </button>
            </form>
          )}

          {passo === 2 && (
            <>
              <dl className="revisao">
                <div>
                  <dt>Endereço</dt>
                  <dd>
                    {entrega.nome}
                    <br />
                    {entrega.rua}, {entrega.numero}
                    {entrega.complemento && `, ${entrega.complemento}`}
                    <br />
                    {entrega.cidade}/{entrega.uf} · {entrega.cep}
                  </dd>
                  <button type="button" className="link" onClick={() => setPasso(0)}>
                    Mudar
                  </button>
                </div>
                <div>
                  <dt>Entrega</dt>
                  <dd>
                    {cotacao.frete?.nome}, até {plural(cotacao.frete?.prazo, 'dia útil', 'dias úteis')}
                  </dd>
                  <button type="button" className="link" onClick={() => setPasso(1)}>
                    Mudar
                  </button>
                </div>
              </dl>
              {falha && (
                <p className="checkout-falha" role="alert">
                  {falha.message}
                </p>
              )}
              <button type="button" className="botao cheio" onClick={pagar} disabled={enviando || falta || atualizando}>
                {enviando ? 'Criando o pedido…' : `Pagar ${reais(cotacao.totais.total)} (teste)`}
              </button>
            </>
          )}
        </section>

        <aside className="resumo" aria-label="Resumo do pedido">
          <h2>Seu pedido</h2>
          <ul>
            {cotacao.linhas.map((l) => (
              <li key={l.id}>
                <span>
                  {l.quantidade}× {l.nome}
                  <small>{tamanho(l.ml)}</small>
                  {l.falta && <small className="campo-erro">{l.estoque ? `só há ${l.estoque}` : 'esgotou'}</small>}
                </span>
                <span>{reais(l.preco_centavos * l.quantidade)}</span>
              </li>
            ))}
          </ul>
          <Totais totais={cotacao.totais} cupom={cotacao.cupom} frete={cotacao.frete} />
          <button type="button" className="link" onClick={abrirCarrinho}>
            Mudar o carrinho
          </button>
        </aside>
      </div>
    </div>
  )
}
