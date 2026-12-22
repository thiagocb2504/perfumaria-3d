import { useEffect, useState } from 'react'
import { LOJA_ATIVA } from './loja/ativa.js'

// Rotas pelo "#" do endereço (funciona no GitHub Pages sem configurar o servidor):
//   #/            página inicial
//   #/sobre       página inicial, rolada até "Sobre"
//   #/casa/creed  página de uma casa de perfumaria
//   #/loja?casa=creed&ordem=menor, #/perfume/aventus, #/checkout, #/pagamento/<id>, #/pedido/<id>, #/conta, #/painel
const PAGINAS_LOJA = ['loja', 'perfume', 'checkout', 'pagamento', 'pedido', 'conta', 'painel']

function ler() {
  const [caminho, consulta = ''] = location.hash.replace(/^#\/?/, '').split('?')
  const [pagina, slug] = caminho.split('/')
  if (LOJA_ATIVA && PAGINAS_LOJA.includes(pagina)) return { pagina, slug, consulta, loja: true }
  if (pagina === 'casa' && slug) return { pagina: 'casa', slug }
  return { pagina: 'inicio', ancora: pagina || null }
}

export function useRota() {
  const [rota, setRota] = useState(ler)
  useEffect(() => {
    const muda = () => setRota(ler())
    window.addEventListener('hashchange', muda)
    return () => window.removeEventListener('hashchange', muda)
  }, [])
  return rota
}

export const linkCasa = (slug) => `#/casa/${slug}`

// rola até uma seção da página inicial (ex.: "sobre")
export function irPara(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })
}
