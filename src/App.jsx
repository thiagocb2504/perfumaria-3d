import { useEffect, useLayoutEffect } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import Palco3D from './components/Palco3D.jsx'
import Navbar from './components/Navbar.jsx'
import Inicio from './paginas/Inicio.jsx'
import PaginaCasa from './paginas/PaginaCasa.jsx'
import { MARCAS } from './data/dados.js'
import { useRota } from './rota.js'
import { asset } from './asset.js'
import './App.css'

gsap.registerPlugin(ScrollTrigger, useGSAP)

export default function App() {
  const rota = useRota()
  const marca = rota.pagina === 'casa' ? MARCAS.find((m) => m.slug === rota.slug) : null

  // trocou de página: volta ao topo na hora e recalcula as animações de rolagem
  useLayoutEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' })
    ScrollTrigger.refresh()
  }, [rota.pagina, rota.slug])

  useEffect(() => {
    document.title = marca ? `${marca.marca} · Perfumaí` : 'Perfumaí'
  }, [marca])

  return (
    <>
      <Palco3D />
      <Navbar rota={rota} />
      <main>{marca ? <PaginaCasa key={marca.slug} marca={marca} /> : <Inicio ancora={rota.ancora} />}</main>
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
