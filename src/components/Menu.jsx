import { useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { MARCAS, NOTAS } from '../data/dados.js'

// Menu (fase 6): por marca (pula para a seção) e por notas olfativas (destaca os perfumes com a nota).
// Não há divisão masculino/feminino (roteiro 5.1).
export default function Menu({ ativa, nota, setNota }) {
  const [abrirNotas, setAbrirNotas] = useState(false)
  const [busca, setBusca] = useState('')
  const lista = NOTAS.filter(([n]) => n.includes(busca.trim().toLowerCase())).slice(0, busca ? 80 : 48)

  return (
    <header className="menu">
      <div className="menu-linha">
        <a className="menu-logo" href="#topo">Perfumaí</a>
        <nav className="menu-marcas" aria-label="Marcas">
          {MARCAS.map((m) => (
            <a key={m.slug} href={`#${m.slug}`} className={ativa === m.slug ? 'ativa' : ''}>
              {m.marca}
            </a>
          ))}
        </nav>
        <button type="button" className={`menu-notas-botao ${abrirNotas || nota ? 'ativo' : ''}`} onClick={() => setAbrirNotas((v) => !v)} aria-expanded={abrirNotas}>
          Notas{nota ? `: ${nota}` : ''}
        </button>
      </div>

      <AnimatePresence>
        {abrirNotas && (
          <motion.div
            className="menu-notas"
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
          >
            <div className="menu-notas-topo">
              <input
                type="search"
                placeholder="Buscar nota (ex.: baunilha, rosa, oud)"
                value={busca}
                onChange={(e) => setBusca(e.target.value)}
                aria-label="Buscar nota olfativa"
              />
              {nota && (
                <button type="button" className="limpar" onClick={() => setNota(null)}>
                  Limpar filtro
                </button>
              )}
            </div>
            <div className="menu-notas-lista">
              {lista.map(([n, qtd]) => (
                <button
                  key={n}
                  type="button"
                  className={nota === n ? 'ativa' : ''}
                  onClick={() => {
                    setNota(nota === n ? null : n)
                    setAbrirNotas(false)
                  }}
                >
                  {n} <span>{qtd}</span>
                </button>
              ))}
              {lista.length === 0 && <p className="vazio">Nenhuma nota encontrada.</p>}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  )
}
