import { lazy, Suspense, useMemo, useRef, useState } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import Card from '../components/Card.jsx'
import { SEQUENCIA } from '../components/sequencia.js'
import { SeFalhar, temWebGL } from '../components/tresD.jsx'
import FrascoVitrine from '../components/FrascoVitrine.jsx'
import { MARCAS, notasDe } from '../data/dados.js'
import { VITRINES } from '../data/vitrines.js'
import { linkCasa } from '../rota.js'
import { LOJA_ATIVA } from '../loja/ativa.js'
import { useDados } from '../loja/api.js'
import { useCelular } from '../useCelular.js'

const NOTAS_VISIVEIS = 14
const Vista3D = lazy(() => import('../components/Vista3D.jsx'))
const VistaBorrifada = lazy(() => import('../components/VistaBorrifada.jsx'))

// Página de uma casa: palco fixo com a história e o frasco 3D do campeão (a rolagem tira a tampa,
// borrifa e fecha), depois o catálogo de 10 perfumes com filtro por nota e as casas vizinhas.
export default function PaginaCasa({ slug }) {
  const marca = MARCAS.find((m) => m.slug === slug)
  const raiz = useRef()
  const palco = useRef()
  const rolagem = useMemo(() => ({ s: 0 }), [])
  const [nota, setNota] = useState(null)
  const [todas, setTodas] = useState(false)
  const celular = useCelular()
  // sem a API a página continua inteira: só ficam faltando os preços
  const { dados: loja } = useDados(LOJA_ATIVA ? `/produtos?casa=${slug}` : null)
  const precoDe = (p) => loja?.produtos.find((x) => x.slug === p.slug)?.preco_min

  const indice = MARCAS.indexOf(marca)
  const total = MARCAS.length
  const anterior = MARCAS[(indice - 1 + total) % total]
  const proxima = MARCAS[(indice + 1) % total]
  const campeao = marca.perfumes.find((p) => p.campeao) || marca.perfumes[0]
  const vitrine = VITRINES[marca.slug]

  // notas desta casa, das mais frequentes para as menos
  const notas = useMemo(() => {
    const conta = new Map()
    marca.perfumes.forEach((p) => new Set(notasDe(p)).forEach((n) => conta.set(n, (conta.get(n) || 0) + 1)))
    return [...conta.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'pt-BR'))
  }, [marca])

  useGSAP(
    () => {
      // rolar pelo palco tira a tampa, borrifa e fecha de novo (o palco fica parado na tela enquanto isso)
      gsap.fromTo(
        rolagem,
        { s: 0 },
        {
          s: SEQUENCIA.duracao,
          ease: 'none',
          scrollTrigger: { trigger: palco.current, start: 'top top', end: 'bottom bottom', scrub: 1.4 },
        },
      )
      gsap.from('.casa-texto > *', { y: 36, autoAlpha: 0, stagger: 0.08, duration: 0.9, ease: 'power3.out', delay: 0.1 })
      gsap.from('.casa-solta', { y: 30, autoAlpha: 0, duration: 0.9, ease: 'power3.out', scrollTrigger: { trigger: '.casa-solta', start: 'top 85%' } })
      // cards entram em sequência ao aparecer
      const cards = gsap.utils.toArray('.card')
      gsap.set(cards, { autoAlpha: 0, y: 48 })
      ScrollTrigger.batch(cards, {
        start: 'top 90%',
        once: true,
        onEnter: (lote) => gsap.to(lote, { autoAlpha: 1, y: 0, stagger: 0.1, duration: 0.8, ease: 'power3.out' }),
      })
    },
    { scope: raiz },
  )

  const historia = (
    <p className={marca.historia_marca ? 'casa-historia' : 'casa-historia pendente'}>
      {marca.historia_marca || 'História da marca a revisar.'}
    </p>
  )
  const listaNotas = todas ? notas : notas.slice(0, NOTAS_VISIVEIS)

  return (
    <div ref={raiz} className="casa" style={{ '--cor-marca': marca.cor_nevoa }}>
      <section className="casa-palco" ref={palco}>
        <div className="casa-cena">
          {vitrine ? (
            <>
              {/* frasco renderizado no Blender (aparece na hora); a borrifada em 3D entra depois, por cima */}
              <FrascoVitrine slug={marca.slug} info={vitrine} rolagem={rolagem} celular={celular} nome={campeao.nome} />
              {temWebGL() && (
                <SeFalhar>
                  <Suspense fallback={null}>
                    <VistaBorrifada
                      info={vitrine}
                      rolagem={rolagem}
                      celular={celular}
                      cor={marca.cor_nevoa}
                      direcao={celular ? 'pessoa' : [-1, 0, 0.12]}
                      gotas={12000}
                    />
                  </Suspense>
                </SeFalhar>
              )}
            </>
          ) : (
            <Suspense fallback={<div className="vista3d" />}>
              <Vista3D
                frasco={marca}
                rolagem={rolagem}
                lado={celular ? 0 : 0.13}
                alto={celular ? 0 : 0.05}
                centroPx={celular ? window.innerHeight * 0.33 : undefined}
                tamanho={celular ? 0.72 : 0.85}
                ocupa={celular ? 0.86 : 0.42}
                centrarBancada={celular}
                jatoY={celular ? -0.75 : 0}
                gotas={celular ? 6000 : 12000}
              />
            </Suspense>
          )}
          <div className="casa-texto">
            <p className="rotulo">
              Casa {String(indice + 1).padStart(2, '0')} <span>/ {total}</span>
            </p>
            <h1>{marca.marca}</h1>
            {!celular && historia}
            <p className="casa-campeao">
              Campeão de vendas: <strong>{campeao.nome}</strong>
            </p>
            {marca.site_oficial && (
              <a className="casa-site" href={marca.site_oficial} target="_blank" rel="noreferrer">
                Site oficial ↗
              </a>
            )}
            {LOJA_ATIVA && (
              <a className="casa-site casa-comprar" href={`#/perfume/${campeao.slug}`}>
                Comprar
              </a>
            )}
            <p className="casa-dica">Role para abrir o frasco</p>
          </div>
        </div>
      </section>

      {celular && <div className="casa-solta">{historia}</div>}

      <section className="casa-catalogo">
        <header className="catalogo-topo">
          <p className="rotulo">Catálogo</p>
          <h2>Os perfumes da {marca.marca}</h2>
          <div className="filtro-notas" role="group" aria-label="Filtrar por nota">
            {listaNotas.map(([n, qtd]) => (
              <button key={n} type="button" className={nota === n ? 'ativa' : ''} onClick={() => setNota(nota === n ? null : n)} aria-pressed={nota === n}>
                {n} <span>{qtd}</span>
              </button>
            ))}
            {notas.length > NOTAS_VISIVEIS && (
              <button type="button" className="mais" onClick={() => setTodas((v) => !v)}>
                {todas ? 'menos notas' : `+ ${notas.length - NOTAS_VISIVEIS} notas`}
              </button>
            )}
          </div>
          {nota && (
            <p className="filtro-aviso">
              Destacando perfumes com <strong>{nota}</strong>.{' '}
              <button type="button" onClick={() => setNota(null)}>
                Limpar
              </button>
            </p>
          )}
        </header>
        <div className="catalogo">
          {marca.perfumes.map((p, i) => (
            <Card key={p.slug} perfume={p} nota={nota} numero={i + 1} preco={precoDe(p)} />
          ))}
        </div>
      </section>

      <nav className="casa-vizinhas" aria-label="Outras casas">
        <a href={linkCasa(anterior.slug)}>
          <span>← Casa anterior</span>
          {anterior.marca}
        </a>
        <a href={linkCasa(proxima.slug)} className="proxima">
          <span>Próxima casa →</span>
          {proxima.marca}
        </a>
      </nav>
    </div>
  )
}
