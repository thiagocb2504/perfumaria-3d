import { useRef, useState } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import { motion } from 'motion/react'
import Cena from './components/Cena.jsx'
import { SEQUENCIA } from './components/Frasco.jsx'
import { FRASCOS } from './frascos.js'
import { rolagem } from './rolagem.js'
import './App.css'

gsap.registerPlugin(ScrollTrigger, useGSAP)

export default function App() {
  const [atual, setAtual] = useState(FRASCOS[0])
  const abertura = useRef()

  // Abertura (fase 5): a área fica presa na tela (sticky) enquanto a página rola;
  // a rolagem dentro dela comanda a sequência do frasco e leva o título para a esquerda,
  // onde a borrifada cai.
  useGSAP(
    () => {
      const tl = gsap.timeline({
        defaults: { ease: 'none' },
        scrollTrigger: { trigger: abertura.current, start: 'top top', end: 'bottom bottom', scrub: 0.8 },
      })
      tl.to(rolagem, { s: SEQUENCIA.duracao, duration: 1 }, 0)
      tl.to(
        '.legenda',
        { x: () => -window.innerWidth * 0.24, y: () => window.innerHeight * 0.2, ease: 'power1.inOut', duration: 0.2 },
        0.02,
      )
      tl.to('.dica', { autoAlpha: 0, duration: 0.05 }, 0)
    },
    { scope: abertura },
  )

  return (
    <main>
      <section className="abertura" ref={abertura}>
        <div className="palco">
          <Cena frasco={atual} />
          <div className="legenda">
            <motion.h1 initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 1.1, ease: 'easeOut' }}>
              Perfumaí
            </motion.h1>
            <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 1, delay: 0.5 }}>
              {atual.marca} · {atual.nome}
            </motion.p>
          </div>
          <motion.p className="dica" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 1, delay: 1.2 }}>
            role a página
          </motion.p>
          <nav className="marcas" aria-label="Escolher marca">
            {FRASCOS.map((f) => (
              <button
                key={f.id}
                type="button"
                className={f.id === atual.id ? 'ativo' : ''}
                aria-pressed={f.id === atual.id}
                onClick={() => setAtual(f)}
              >
                {f.marca}
              </button>
            ))}
          </nav>
        </div>
      </section>
      {/* espaço para as próximas fases (menu e seções de marcas, fase 6) */}
      <section className="depois" />
    </main>
  )
}
