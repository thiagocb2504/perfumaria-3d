import { useState } from 'react'
import Cena from './components/Cena.jsx'
import { FRASCOS } from './frascos.js'
import './App.css'

export default function App() {
  const [atual, setAtual] = useState(FRASCOS[0])

  return (
    <main className="palco">
      <Cena url={atual.url} />
      <div className="legenda">
        <h1>Perfumaí</h1>
        <p>
          {atual.marca} · {atual.nome} <span>(arraste para girar)</span>
        </p>
      </div>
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
    </main>
  )
}
