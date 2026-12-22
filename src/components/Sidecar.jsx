// LazyMotion + m: só o pacote de animação básico do motion
import { AnimatePresence, LazyMotion, domAnimation, m as motion } from 'motion/react'
import { CASAS } from '../data/casas.js'
import { linkCasa } from '../rota.js'
import { asset } from '../asset.js'
import { LOJA_ATIVA } from '../loja/ativa.js'

// Painel lateral com as 11 casas. Fica num pacote à parte (com a biblioteca de animação),
// baixado só quando o menu vai ser usado, para não pesar na abertura do site.
export default function Sidecar({ aberto, fechar, sobre, rota }) {
  return (
    <>
      <LazyMotion features={domAnimation} strict>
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
                {LOJA_ATIVA && (
                  <>
                    <a href="#/loja" onClick={fechar}>
                      Loja
                    </a>
                    <a href="#/conta" onClick={fechar}>
                      Conta
                    </a>
                  </>
                )}
              </nav>
              <motion.ul
                className="sidecar-lista"
                initial="fora"
                animate="dentro"
                variants={{ dentro: { transition: { staggerChildren: 0.04, delayChildren: 0.15 } } }}
              >
                {CASAS.map((m, i) => {
                  return (
                    <motion.li
                      key={m.slug}
                      variants={{ fora: { opacity: 0, x: 24 }, dentro: { opacity: 1, x: 0, transition: { duration: 0.45, ease: [0.22, 1, 0.36, 1] } } }}
                    >
                      <a href={linkCasa(m.slug)} onClick={fechar} className={rota.slug === m.slug ? 'ativa' : ''}>
                        <span className="sidecar-num">{String(i + 1).padStart(2, '0')}</span>
                        <span className="sidecar-nome">
                          {m.marca}
                          <small>{m.campeao}</small>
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
      </LazyMotion>
    </>
  )
}
