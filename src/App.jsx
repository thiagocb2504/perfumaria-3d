import { useState } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import Palco3D from './components/Palco3D.jsx'
import Abertura from './components/Abertura.jsx'
import Menu from './components/Menu.jsx'
import SecaoMarca from './components/SecaoMarca.jsx'
import { MARCAS } from './data/dados.js'
import './App.css'

gsap.registerPlugin(ScrollTrigger, useGSAP)

export default function App() {
  const [ativa, setAtiva] = useState(null)
  const [nota, setNota] = useState(null)

  return (
    <>
      <Palco3D />
      <main id="topo">
        <Abertura frasco={MARCAS[0]} />
        <Menu ativa={ativa} nota={nota} setNota={setNota} />
        {nota && (
          <p className="filtro-aviso">
            Destacando perfumes com <strong>{nota}</strong>.{' '}
            <button type="button" onClick={() => setNota(null)}>
              Limpar
            </button>
          </p>
        )}
        {MARCAS.map((m, i) => (
          <SecaoMarca key={m.slug} marca={m} indice={i} total={MARCAS.length} nota={nota} onAtiva={setAtiva} />
        ))}
        <footer className="rodape">
          <p className="rodape-logo">Perfumaí</p>
          <p>
            Projeto de estudo e portfólio, sem fins comerciais e sem vínculo com as marcas citadas. Imagens, nomes e
            marcas pertencem aos seus donos e são usados apenas para estudo.
          </p>
          <p className="rodape-fontes">Histórias baseadas nos sites oficiais das marcas; notas olfativas do Fragrantica ou dos sites oficiais.</p>
        </footer>
      </main>
    </>
  )
}
