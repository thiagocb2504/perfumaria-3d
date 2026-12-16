import { useRef } from 'react'
import gsap from 'gsap'
import { useGSAP } from '@gsap/react'
import { View } from '@react-three/drei'
import { motion } from 'motion/react'
import CenaFrasco from './CenaFrasco.jsx'
import { SEQUENCIA } from './Frasco.jsx'
import { rolagem } from '../rolagem.js'
import { useCelular } from '../useCelular.js'

// Abertura (fase 5): o palco fica preso na tela enquanto a página rola; a rolagem tira a tampa
// e a borrifada cai sobre o título.
export default function Abertura({ frasco }) {
  const abertura = useRef()
  const celular = useCelular()

  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add({ grande: '(min-width: 821px)', pequeno: '(max-width: 820px)' }, (ctx) => {
        const { grande } = ctx.conditions
        const tl = gsap.timeline({
          defaults: { ease: 'none' },
          scrollTrigger: { trigger: abertura.current, start: 'top top', end: 'bottom bottom', scrub: 0.8 },
        })
        tl.fromTo(rolagem, { s: 0 }, { s: SEQUENCIA.duracao, duration: 1 }, 0)
        tl.to(
          '.legenda',
          grande
            ? { x: () => -window.innerWidth * 0.24, y: () => window.innerHeight * 0.2, ease: 'power1.inOut', duration: 0.2 }
            : { autoAlpha: 0.9, ease: 'power1.inOut', duration: 0.2 }, // no celular o título fica no alto
          0.02,
        )
        tl.to('.dica', { autoAlpha: 0, duration: 0.05 }, 0)
      })
    },
    { scope: abertura },
  )

  return (
    <section className="abertura" ref={abertura}>
      <div className="palco">
        <View className="vista3d" index={1}>
          <CenaFrasco
            frasco={frasco}
            rolagem={rolagem}
            deslocamento={celular ? 0.35 : 1.5}
            alto={celular ? -0.06 : 0}
            tamanho={celular ? 0.72 : 1}
            jatoY={celular ? -0.35 : 0}
            gotas={celular ? 6000 : 14000}
          />
        </View>
        <div className="legenda">
          <motion.h1 initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 1.1, ease: 'easeOut' }}>
            Perfumaí
          </motion.h1>
          <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 1, delay: 0.5 }}>
            Perfumaria de nicho · 11 marcas, 110 perfumes
          </motion.p>
        </div>
        <motion.p className="dica" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 1, delay: 1.2 }}>
          role a página
        </motion.p>
      </div>
    </section>
  )
}
