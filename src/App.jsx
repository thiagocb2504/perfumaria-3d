import { lazy, Suspense, useEffect, useLayoutEffect, useState } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import Navbar from './components/Navbar.jsx'
import Inicio from './paginas/Inicio.jsx'
import { CASAS } from './data/casas.js'
import { VITRINES } from './data/vitrines.js'
import { useRota } from './rota.js'
import { asset } from './asset.js'
import './App.css'

gsap.registerPlugin(ScrollTrigger, useGSAP)

// O 3D (three.js) é a parte mais pesada do site e só aparece nas páginas das casas:
// fica num pacote separado, baixado só quando precisa (ou um pouco antes, ver abaixo).
const carregarPalco = () => import('./components/Palco3D.jsx')
const carregarCasa = () => import('./paginas/PaginaCasa.jsx')
const Palco3D = lazy(carregarPalco)
const PaginaCasa = lazy(carregarCasa)
let preparado = false
function preparar3D() {
  if (preparado) return
  preparado = true
  carregarPalco()
  carregarCasa()
}

export default function App() {
  const rota = useRota()
  const marca = rota.pagina === 'casa' ? CASAS.find((m) => m.slug === rota.slug) : null
  // o palco 3D entra na primeira casa aberta e continua montado depois (não recria o WebGL a cada troca)
  const [com3D, setCom3D] = useState(Boolean(marca))
  if (marca && !com3D) setCom3D(true)

  // adianta o download do 3D: quando o dedo/mouse chega num link de casa, ou com a página já parada
  useEffect(() => {
    const intencao = (e) => {
      if (e.target.closest?.('a[href*="#/casa/"], .navbar')) preparar3D()
    }
    const eventos = ['pointerover', 'touchstart', 'focusin']
    eventos.forEach((ev) => document.addEventListener(ev, intencao, { passive: true }))
    let id
    const ocioso = () => (id = (window.requestIdleCallback || setTimeout)(preparar3D, { timeout: 4000 }))
    const espera = setTimeout(ocioso, 3500)
    return () => {
      eventos.forEach((ev) => document.removeEventListener(ev, intencao))
      clearTimeout(espera)
      if (id) (window.cancelIdleCallback || clearTimeout)(id)
    }
  }, [])

  // trocou de página: volta ao topo na hora e recalcula as animações de rolagem
  useLayoutEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' })
    ScrollTrigger.refresh()
  }, [rota.pagina, rota.slug])

  // na página de uma casa o frasco é o maior arquivo: começa a baixar já, junto com o código
  // (casa com vitrine: a primeira imagem renderizada; senão, o modelo 3D)
  useEffect(() => {
    if (!marca?.frasco) return
    const vitrine = VITRINES[marca.slug]
    const l = document.createElement('link')
    l.rel = 'preload'
    if (vitrine) {
      l.as = 'image'
      l.fetchPriority = 'high'
      l.href = asset(`vitrine/${marca.slug}/${vitrine.modo === 'tampa' ? 'inicio' : 'q00'}.webp?v=${vitrine.versao || 1}`)
    } else {
      l.as = 'fetch'
      l.crossOrigin = 'anonymous'
      l.href = asset(marca.frasco)
    }
    document.head.appendChild(l)
    return () => l.remove()
  }, [marca])

  useEffect(() => {
    document.title = marca ? `${marca.marca} · Perfumaí` : 'Perfumaí'
  }, [marca])

  return (
    <>
      {com3D && (
        <Suspense fallback={null}>
          <Palco3D />
        </Suspense>
      )}
      <Navbar rota={rota} />
      <main>
        {marca ? (
          <Suspense fallback={<div className="carregando" aria-busy="true" />}>
            <PaginaCasa key={marca.slug} slug={marca.slug} />
          </Suspense>
        ) : (
          <Inicio ancora={rota.ancora} />
        )}
      </main>
      <footer className="rodape">
        <img className="rodape-marca" src={asset('logo-creme.webp')} alt="" />
        <p className="rodape-logo">Perfumaí</p>
        <p>
          Projeto de estudo e portfólio, sem fins comerciais e sem vínculo com as marcas citadas. Imagens, nomes e marcas
          pertencem aos seus donos e são usados apenas para estudo.
        </p>
        <p className="rodape-fontes">Histórias baseadas nos sites oficiais das marcas; notas olfativas do Fragrantica ou dos sites oficiais.</p>
      </footer>
    </>
  )
}
