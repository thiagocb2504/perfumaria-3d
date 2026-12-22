import { useEffect, useRef } from 'react'
import gsap from 'gsap'
import { useGSAP } from '@gsap/react'
import Carrossel from '../components/Carrossel.jsx'
import { CASAS } from '../data/casas.js'
import { asset } from '../asset.js'
import { LOJA_ATIVA } from '../loja/ativa.js'
import { irPara, linkCasa } from '../rota.js'

const DESTAQUES = [
  ['A história', 'De onde vem cada casa, quem a fundou e o que a torna única, segundo os sites oficiais.'],
  ['O frasco em 3D', 'O perfume mais vendido da casa, modelado em 3D: role a página e a tampa sai para ele borrifar.'],
  ['As notas', 'Dez perfumes por casa, com a pirâmide olfativa (topo, coração e fundo) e filtro por nota.'],
]

// Página inicial: a arte de abertura (fundo, "Boas-vindas ao Perfumaí", "Saiba mais")
// com o carrossel das casas em arco embaixo, e a seção "Sobre".
export default function Inicio({ ancora }) {
  const raiz = useRef()

  useGSAP(
    () => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } })
      tl.from('.inicio-fundo', { scale: 1.08, duration: 2.4, ease: 'power2.out' }, 0)
        .from('.inicio-sobretitulo', { y: 18, autoAlpha: 0, duration: 1 }, 0.3)
        // o nome aparece da esquerda para a direita, como se fosse escrito à mão
        .fromTo('.inicio-titulo', { clipPath: 'inset(-20% 100% -30% 0)' }, { clipPath: 'inset(-20% 0% -30% 0)', duration: 1.8, ease: 'power2.inOut' }, 0.5)
        .from('.inicio-texto .botao', { y: 18, autoAlpha: 0, duration: 0.9 }, 1.4)
        .from('.carrossel', { yPercent: 100, duration: 1.4, ease: 'expo.out' }, 0.9)

      gsap.from('.sobre > *', {
        y: 40,
        autoAlpha: 0,
        stagger: 0.12,
        duration: 1,
        ease: 'power3.out',
        scrollTrigger: { trigger: '.sobre', start: 'top 75%' },
      })
    },
    { scope: raiz },
  )

  useEffect(() => {
    if (ancora === 'sobre') irPara('sobre')
  }, [ancora])

  return (
    <div ref={raiz}>
      <section className="inicio">
        <div className="inicio-fundo" style={{ backgroundImage: `url(${asset('abertura.webp')})` }} />
        <div className="inicio-texto">
          <p className="inicio-sobretitulo">Boas-vindas ao</p>
          <h1 className="inicio-titulo">Perfumaí</h1>
          <button type="button" className="botao" onClick={() => irPara('sobre')}>
            Saiba mais
          </button>
        </div>
        <Carrossel />
      </section>

      <section id="sobre" className="sobre">
        <p className="rotulo">O projeto</p>
        <h2>Uma viagem por onze casas de perfumaria de nicho</h2>
        <p className="sobre-texto">
          Cada casa tem a sua página: a história da marca, o frasco do campeão de vendas em 3D e o catálogo com dez
          perfumes e as notas de cada um. Escolha uma casa no carrossel ou no menu “Casas”.
        </p>
        <ul className="sobre-destaques">
          {DESTAQUES.map(([titulo, texto], i) => (
            <li key={titulo}>
              <span>{String(i + 1).padStart(2, '0')}</span>
              <h3>{titulo}</h3>
              <p>{texto}</p>
            </li>
          ))}
        </ul>
        <a className="botao" href={linkCasa(CASAS[0].slug)}>
          Começar por {CASAS[0].marca}
        </a>
        {LOJA_ATIVA && (
          <a className="botao sobre-loja" href="#/loja">
            Ver a loja
          </a>
        )}
      </section>
    </div>
  )
}
