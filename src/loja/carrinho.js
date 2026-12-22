import { useEffect, useState, useSyncExternalStore } from 'react'
import { api } from './api.js'

// Carrinho no navegador: guarda só o que a pessoa quer (tamanho e quantidade).
// Preço, desconto e frete vêm sempre do servidor (useCotacao).
const CHAVE = 'perfumai:carrinho'
export const MAX_POR_ITEM = 5
const VAZIO = { itens: [], cupom: '', aberto: false }

function ler() {
  try {
    const { itens, cupom } = JSON.parse(localStorage.getItem(CHAVE)) || {}
    return {
      itens: (Array.isArray(itens) ? itens : []).filter((i) => typeof i?.variante === 'string' && Number.isInteger(i.quantidade) && i.quantidade > 0 && i.quantidade <= MAX_POR_ITEM),
      cupom: typeof cupom === 'string' ? cupom : '',
      aberto: false,
    }
  } catch {
    return VAZIO
  }
}

let estado = ler()
const ouvintes = new Set()

function mudar(novo) {
  estado = { ...estado, ...novo }
  try {
    localStorage.setItem(CHAVE, JSON.stringify({ itens: estado.itens, cupom: estado.cupom }))
  } catch {
    // navegador sem armazenamento: o carrinho vale só nesta aba
  }
  ouvintes.forEach((f) => f())
}

// outra aba mexeu no carrinho
window.addEventListener('storage', (e) => {
  if (e.key !== CHAVE) return
  estado = { ...ler(), aberto: estado.aberto }
  ouvintes.forEach((f) => f())
})

const assinar = (f) => {
  ouvintes.add(f)
  return () => ouvintes.delete(f)
}
export const useCarrinho = () => useSyncExternalStore(assinar, () => estado)
export const useUnidades = () => useCarrinho().itens.reduce((s, i) => s + i.quantidade, 0)

export const abrirCarrinho = () => mudar({ aberto: true })
export const fecharCarrinho = () => mudar({ aberto: false })
export const usarCupom = (cupom) => mudar({ cupom: cupom.trim().toUpperCase() })
export const esvaziar = () => mudar({ itens: [], cupom: '' })

export function definir(variante, quantidade) {
  const q = Math.min(MAX_POR_ITEM, quantidade)
  const existe = estado.itens.some((i) => i.variante === variante)
  if (q <= 0) mudar({ itens: estado.itens.filter((i) => i.variante !== variante) })
  else if (existe) mudar({ itens: estado.itens.map((i) => (i.variante === variante ? { variante, quantidade: q } : i)) })
  else mudar({ itens: [...estado.itens, { variante, quantidade: q }] })
}
export const somar = (variante, quantidade) =>
  definir(variante, (estado.itens.find((i) => i.variante === variante)?.quantidade || 0) + quantidade)

// Pede ao servidor o valor atual do carrinho. Enquanto a resposta não chega, mantém a última.
export function useCotacao({ cep = null, frete = null, ligada = true } = {}) {
  const { itens, cupom } = useCarrinho()
  const [resposta, setResposta] = useState({ cotacao: null, erro: null, de: null })
  const [vez, setVez] = useState(0)
  const pedido = JSON.stringify({ itens, cupom: cupom || null, cep, frete })
  useEffect(() => {
    if (!ligada) return
    const controle = new AbortController()
    const espera = setTimeout(() => {
      api('/carrinho/cotacao', { metodo: 'POST', corpo: JSON.parse(pedido), sinal: controle.signal }).then(
        (cotacao) => {
          cotacao.ausentes.forEach((id) => definir(id, 0))
          setResposta({ cotacao, erro: null, de: pedido })
        },
        (erro) => erro.name !== 'AbortError' && setResposta({ cotacao: null, erro, de: pedido }),
      )
    }, 120)
    return () => {
      clearTimeout(espera)
      controle.abort()
    }
  }, [pedido, ligada, vez])
  return { cotacao: resposta.cotacao, erro: resposta.erro, atualizando: ligada && resposta.de !== pedido, recarregar: () => setVez((v) => v + 1) }
}
