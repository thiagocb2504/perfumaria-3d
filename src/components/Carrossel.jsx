import { useEffect, useRef, useState } from 'react'
import gsap from 'gsap'
import { CASAS as TODAS } from '../data/casas.js'
import { linkCasa } from '../rota.js'
import { asset } from '../asset.js'

const VELOCIDADE = 16 // px por segundo: passa sozinho, devagar
// as casas em ordem alfabética
const CASAS = [...TODAS].sort((a, b) => a.marca.localeCompare(b.marca, 'pt-BR'))
const N = CASAS.length

// Carrossel da página inicial: as casas em células lado a lado sobre um arco (como o desenho),
// passando sozinho, devagar: o campeão de vendas de frente (foto do modelo 3D, sem fundo) e o nome
// de cada casa, em ordem alfabética. Dá para arrastar; clicar abre a página da casa.
// Cada célula gira em torno de um centro bem abaixo da tela: o topo de todas forma o arco.
export default function Carrossel() {
  const faixa = useRef()
  const celulas = useRef([])
  const linhas = useRef([])
  const [copias, setCopias] = useState(2)
  const st = useRef({ desloc: 0, vel: 0, arrastando: false, moveu: false, x0: 0, d0: 0, ux: 0, ut: 0 })

  useEffect(() => {
    const el = faixa.current
    const s = st.current
    const reduzido = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let w = 140
    let raio = 6000

    const medir = () => {
      w = celulas.current[0]?.offsetWidth || w
      raio = Math.max(window.innerWidth, 640) * 4.3
      el.style.setProperty('--raio', `${raio}px`)
      // células suficientes para cobrir a tela inteira com folga (o laço nunca mostra buraco)
      setCopias(Math.max(2, Math.ceil((window.innerWidth + 3 * w) / (N * w))))
    }
    medir()

    const total = N * copias
    const quadro = (_, dt) => {
      const seg = Math.min(dt, 64) / 1000
      if (!s.arrastando) {
        s.desloc += s.vel * seg
        s.vel *= Math.pow(0.03, seg) // inércia depois de soltar
        if (!reduzido) s.desloc -= VELOCIDADE * seg
      }
      const L = total * w
      for (let i = 0; i < total; i++) {
        const c = celulas.current[i]
        if (!c) continue
        let x = (((i * w + s.desloc) % L) + L) % L
        if (x > L / 2) x -= L
        c.style.transform = `rotate(${x / raio}rad)`
        // divisória na fronteira esquerda da célula, por cima de todas (nítida e sem ser coberta)
        const d = linhas.current[i]
        if (d) d.style.transform = `rotate(${(x - w / 2) / raio}rad)`
      }
    }
    gsap.ticker.add(quadro)
    window.addEventListener('resize', medir)
    return () => {
      gsap.ticker.remove(quadro)
      window.removeEventListener('resize', medir)
    }
  }, [copias])

  const s = st.current
  const eventos = {
    onPointerDown: (e) => {
      s.arrastando = true
      s.moveu = false
      s.x0 = s.ux = e.clientX
      s.ut = performance.now()
      s.d0 = s.desloc
      s.vel = 0
    },
    onPointerMove: (e) => {
      if (!s.arrastando) return
      const dx = e.clientX - s.x0
      if (!s.moveu && Math.abs(dx) > 6) {
        s.moveu = true
        faixa.current.setPointerCapture(e.pointerId) // só agora: um clique simples ainda abre o link
      }
      if (!s.moveu) return
      const agora = performance.now()
      const v = ((e.clientX - s.ux) / Math.max(agora - s.ut, 1)) * 1000
      s.vel = s.vel * 0.6 + v * 0.4
      s.ux = e.clientX
      s.ut = agora
      s.desloc = s.d0 + dx
    },
    onPointerUp: () => {
      s.arrastando = false
      if (performance.now() - s.ut > 120) s.vel = 0
    },
    onPointerCancel: () => {
      s.arrastando = false
    },
    // depois de arrastar, soltar em cima de uma célula não abre a página
    onClickCapture: (e) => {
      if (s.moveu) {
        e.preventDefault()
        e.stopPropagation()
        s.moveu = false
      }
    },
  }

  return (
    <nav className="carrossel" ref={faixa} aria-label="Casas de perfumaria" {...eventos}>
      {Array.from({ length: copias }, (_, k) =>
        CASAS.map((m, i) => {
          const idx = k * N + i
          return (
            <a
              key={`${k}-${m.slug}`}
              ref={(el) => (celulas.current[idx] = el)}
              className="carrossel-celula"
              href={linkCasa(m.slug)}
              draggable={false}
              aria-hidden={k > 0 || undefined}
              tabIndex={k > 0 ? -1 : undefined}
            >
              <span className="carrossel-conteudo">
                <img src={asset(`carrossel/${m.slug}.webp`)} alt="" draggable={false} />
                <span className="carrossel-nome">{m.marca}</span>
              </span>
            </a>
          )
        }),
      )}
      {Array.from({ length: copias * N }, (_, i) => (
        <span key={`linha-${i}`} ref={(el) => (linhas.current[i] = el)} className="carrossel-linha" aria-hidden="true" />
      ))}
    </nav>
  )
}
