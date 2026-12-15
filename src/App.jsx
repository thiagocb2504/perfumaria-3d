import { REVISION } from 'three'
import { version as fiberVersion } from '@react-three/fiber/package.json'
import { version as dreiVersion } from '@react-three/drei/package.json'
import gsap from 'gsap'
import { useGSAP } from '@gsap/react'
import { motion } from 'motion/react'
import './App.css'

// Página de teste da fase 1: confirma que cada biblioteca da stack carrega.
const libs = [
  { nome: 'three', versao: `r${REVISION}` },
  { nome: '@react-three/fiber', versao: fiberVersion },
  { nome: '@react-three/drei', versao: dreiVersion },
  { nome: 'gsap', versao: gsap.version },
  { nome: '@gsap/react', versao: typeof useGSAP === 'function' ? 'ok' : 'erro' },
  { nome: 'motion', versao: typeof motion.div === 'object' ? 'ok' : 'erro' },
]

export default function App() {
  return (
    <main className="teste">
      <motion.h1
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8 }}
      >
        Perfumaí
      </motion.h1>
      <p className="sub">Fase 1 · base do projeto funcionando</p>
      <ul>
        {libs.map((lib) => (
          <li key={lib.nome}>
            <span>{lib.nome}</span>
            <span className="ok">{lib.versao}</span>
          </li>
        ))}
      </ul>
      <p className="aviso">
        Projeto de estudo, sem fins comerciais e sem vínculo com as marcas.
      </p>
    </main>
  )
}
