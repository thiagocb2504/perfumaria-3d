import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { MARCAS } from '../data/dados.js'
import { irPara, linkCasa } from '../rota.js'
import { asset } from '../asset.js'

const campeaoDe = (m) => m.perfumes.find((p) => p.campeao) || m.perfumes[0]

// Barra do topo + painel lateral ("sidecar") com as 11 casas.
export default function Navbar({ rota }) {
  const [aberto, setAberto] = useState(false)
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
          <button type="button" className={rota.pagina === 'casa' ? 'ativo' : ''} onClick={() => setAberto(true)} aria-expanded={aberto}>
            Casas
          </button>
          <a href="#/sobre" onClick={sobre}>
            Sobre
          </a>
        </nav>
        <button type="button" className="navbar-menu" onClick={() => setAberto(true)} aria-expanded={aberto} aria-label="Abrir menu das casas">
          <span />
          <span />
          <span />
        </button>
      </header>

      <AnimatePresence>
        {aberto && (
          <>
            <motion.div
              key="fundo"
              className="sidecar-fundo"
              onClick={fechar}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.35 }}
            />
            <motion.aside
              key="painel"
              className="sidecar"
              aria-label="Casas de perfumaria"
              initial={{ x: '100%' }}
              animate={{ x: 0 }}
              exit={{ x: '100%' }}
              transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            >
              <div className="sidecar-topo">
                <p>As casas</p>
                <button type="button" onClick={fechar} aria-label="Fechar">
                  ×
                </button>
              </div>
              <nav className="sidecar-atalhos">
                <a href="#/" onClick={fechar}>
                  Início
                </a>
                <a href="#/sobre" onClick={sobre}>
                  Sobre
                </a>
              </nav>
              <motion.ul
                className="sidecar-lista"
                initial="fora"
                animate="dentro"
                variants={{ dentro: { transition: { staggerChildren: 0.04, delayChildren: 0.15 } } }}
              >
                {MARCAS.map((m, i) => {
                  const c = campeaoDe(m)
                  return (
                    <motion.li
                      key={m.slug}
                      variants={{ fora: { opacity: 0, x: 24 }, dentro: { opacity: 1, x: 0, transition: { duration: 0.45, ease: [0.22, 1, 0.36, 1] } } }}
                    >
                      <a href={linkCasa(m.slug)} onClick={fechar} className={rota.slug === m.slug ? 'ativa' : ''}>
                        <span className="sidecar-num">{String(i + 1).padStart(2, '0')}</span>
                        <span className="sidecar-nome">
                          {m.marca}
                          <small>{c.nome}</small>
                        </span>
                        <img src={asset(`carrossel/${m.slug}.webp`)} alt="" loading="lazy" />
                      </a>
                    </motion.li>
                  )
                })}
              </motion.ul>
            </motion.aside>
          </>
        )}
      </AnimatePresence>
    </>
  )
}
