import { lazy, Suspense, useEffect, useState } from 'react'
import { irPara } from '../rota.js'
import { asset } from '../asset.js'
import { LOJA_ATIVA } from '../loja/ativa.js'
import { abrirCarrinho, useUnidades } from '../loja/carrinho.js'

const carregarSidecar = () => import('./Sidecar.jsx')
const Sidecar = lazy(carregarSidecar)

function BotaoCarrinho() {
  const unidades = useUnidades()
  return (
    <button type="button" className="navbar-carrinho" onClick={abrirCarrinho} aria-label={`Carrinho, ${unidades} ${unidades === 1 ? 'item' : 'itens'}`}>
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
        <path d="M5 8h14l-1 12H6L5 8Z" />
        <path d="M9 10V7a3 3 0 0 1 6 0v3" />
      </svg>
      {unidades > 0 && <span>{unidades}</span>}
    </button>
  )
}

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
        <div className="navbar-direita">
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
            {LOJA_ATIVA && (
              <>
                <a href="#/loja" className={['loja', 'perfume', 'checkout', 'pagamento'].includes(rota.pagina) ? 'ativo' : ''}>
                  Loja
                </a>
                <a href="#/conta" className={['conta', 'pedido', 'painel'].includes(rota.pagina) ? 'ativo' : ''}>
                  Conta
                </a>
              </>
            )}
          </nav>
          {LOJA_ATIVA && <BotaoCarrinho />}
          <button type="button" className="navbar-menu" onClick={abrir} onPointerEnter={carregarSidecar} aria-expanded={aberto} aria-label="Abrir menu das casas">
            <span />
            <span />
            <span />
          </button>
        </div>
      </header>

      {usou && (
        <Suspense fallback={null}>
          <Sidecar aberto={aberto} fechar={fechar} sobre={sobre} rota={rota} />
        </Suspense>
      )}
    </>
  )
}
