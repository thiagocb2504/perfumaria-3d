import { useEffect, useState } from 'react'

// Rotas pelo "#" do endereço (funciona no GitHub Pages sem configurar o servidor):
//   #/            página inicial
//   #/sobre       página inicial, rolada até "Sobre"
//   #/casa/creed  página de uma casa de perfumaria
function ler() {
  const [pagina, slug] = location.hash.replace(/^#\/?/, '').split('/')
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
