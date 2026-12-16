import { useEffect, useMemo, useRef, useState } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import { View } from '@react-three/drei'
import CenaFrasco from './CenaFrasco.jsx'
import Card from './Card.jsx'
import { SEQUENCIA } from './Frasco.jsx'
import { useCelular } from '../useCelular.js'

// Seção de uma marca (fases 6, 7 e 8): história à esquerda, frasco 3D do campeão à direita
// com a borrifada caindo sobre o texto, e o catálogo de 10 perfumes em 2 colunas x 5 linhas.
export default function SecaoMarca({ marca, indice, total, nota, onAtiva }) {
  const secao = useRef()
  const topo = useRef()
  const rolagem = useMemo(() => ({ s: 0 }), [])
  const [perto, setPerto] = useState(false)
  const celular = useCelular()
  const campeao = marca.perfumes.find((p) => p.campeao) || marca.perfumes[0]

  // só carrega o frasco 3D quando a seção chega perto da tela (fase 9)
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => e.isIntersecting && setPerto(true), { rootMargin: '120% 0px' })
    io.observe(secao.current)
    return () => io.disconnect()
  }, [])

  useGSAP(
    () => {
      // a rolagem pela seção tira a tampa, borrifa e fecha de novo
      gsap.fromTo(
        rolagem,
        { s: 0 },
        {
          s: SEQUENCIA.duracao,
          ease: 'none',
          scrollTrigger: { trigger: topo.current, start: 'top 65%', end: 'bottom 15%', scrub: 0.6 },
        },
      )
      // texto entra subindo
      gsap.from('.marca-texto > *', {
        y: 36,
        autoAlpha: 0,
        stagger: 0.08,
        duration: 0.9,
        ease: 'power3.out',
        scrollTrigger: { trigger: topo.current, start: 'top 75%' },
      })
      // cards entram em sequência ao aparecer
      const cards = gsap.utils.toArray('.card', secao.current)
      gsap.set(cards, { autoAlpha: 0, y: 48 })
      ScrollTrigger.batch(cards, {
        start: 'top 88%',
        once: true,
        onEnter: (lote) => gsap.to(lote, { autoAlpha: 1, y: 0, stagger: 0.1, duration: 0.8, ease: 'power3.out' }),
      })
      // marca ativa no menu
      ScrollTrigger.create({
        trigger: secao.current,
        start: 'top 45%',
        end: 'bottom 45%',
        onToggle: (st) => st.isActive && onAtiva(marca.slug),
      })
    },
    { scope: secao },
  )

  return (
    <section id={marca.slug} className="marca" ref={secao} style={{ '--cor-marca': marca.cor_nevoa }}>
      <div className="marca-topo" ref={topo}>
        <View className="vista3d" index={indice + 2}>
          {perto && (
            <CenaFrasco
              frasco={marca}
              rolagem={rolagem}
              lado={celular ? 0.12 : 0.17}
              afastaTampa={0.7}
              alto={0.03}
              centroPx={celular ? window.innerHeight * 0.31 : undefined}
              tamanho={celular ? 0.8 : 1}
              jatoY={celular ? -0.75 : 0}
              gotas={celular ? 6000 : 12000}
            />
          )}
        </View>
        <div className="marca-texto">
          <p className="marca-numero">
            {String(indice + 1).padStart(2, '0')} <span>/ {total}</span>
          </p>
          <h2>{marca.marca}</h2>
          <p className={marca.historia_marca ? 'marca-historia' : 'marca-historia pendente'}>
            {marca.historia_marca || 'História da marca a revisar.'}
          </p>
          <p className="marca-campeao">
            Campeão de vendas: <strong>{campeao.nome}</strong>
          </p>
          {marca.site_oficial && (
            <a className="marca-site" href={marca.site_oficial} target="_blank" rel="noreferrer">
              Site oficial ↗
            </a>
          )}
        </div>
      </div>

      <div className="catalogo">
        {marca.perfumes.map((p) => (
          <Card key={p.slug} perfume={p} nota={nota} />
        ))}
      </div>
    </section>
  )
}
