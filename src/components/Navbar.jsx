import { lazy, Suspense, useEffect, useState } from 'react'
import { irPara } from '../rota.js'
import { asset } from '../asset.js'

const carregarSidecar = () => import('./Sidecar.jsx')
const Sidecar = lazy(carregarSidecar)

// Barra do topo + painel lateral ("sidecar") com as 11 casas.
export default function Navbar({ rota }) {
  const [aberto, setAberto] = useState(false)
  // o painel só é montado (e baixado) na primeira vez que vai ser usado
  const [usou, setUsou] = useState(false)
  const abrir = () => {
    setUsou(true)
    setAberto(true)
  }
  const [rolou, setRolou] = useState(false)

  useEffect(() => {
    const ver = () => setRolou(window.scrollY > 40)
    ver()
    window.addEventListener('scroll', ver, { passive: true })
    return () => window.removeEventListener('scroll', ver)
  }, [])

  // painel aberto: Esc fecha e a página atrás não rola
  useEffect(() => {
    if (!aberto) return
    const tecla = (e) => e.key === 'Escape' && setAberto(false)
    window.addEventListener('keydown', tecla)
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', tecla)
      document.body.style.overflow = ''
    }
  }, [aberto])

  const fechar = () => setAberto(false)
  // "Sobre" já na página inicial: só rola (o endereço não muda, então não há troca de rota)
  const sobre = (e) => {
    fechar()
    if (rota.pagina === 'inicio') {
      e.preventDefault()
      history.replaceState(null, '', '#/sobre')
      irPara('sobre')
    }
  }
  const solida = rolou || rota.pagina !== 'inicio'

  return (
    <>
      <header className={`navbar ${solida ? 'solida' : ''}`}>
        <a className="navbar-logo" href="#/" onClick={fechar} aria-label="Perfumaí, página inicial">
          <img src={asset('logo.webp')} alt="" />
          <span>Perfumaí</span>
        </a>
        <nav className="navbar-links" aria-label="Principal">
          <a href="#/" className={rota.pagina === 'inicio' && !rota.ancora ? 'ativo' : ''}>
            Início
          </a>
          <button type="button" className={rota.pagina === 'casa' ? 'ativo' : ''} onClick={abrir} onPointerEnter={carregarSidecar} aria-expanded={aberto}>
            Casas
          </button>
          <a href="#/sobre" onClick={sobre}>
            Sobre
          </a>
        </nav>
        <button type="button" className="navbar-menu" onClick={abrir} onPointerEnter={carregarSidecar} aria-expanded={aberto} aria-label="Abrir menu das casas">
          <span />
          <span />
          <span />
        </button>
      </header>

      {usou && (
        <Suspense fallback={null}>
          <Sidecar aberto={aberto} fechar={fechar} sobre={sobre} rota={rota} />
        </Suspense>
      )}
    </>
  )
}
