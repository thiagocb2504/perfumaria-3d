import { useEffect, useState } from 'react'

// true quando a tela é estreita (celular): layout empilhado e menos gotículas (fase 9)
const CONSULTA = '(max-width: 820px)'

export function useCelular() {
  const [celular, setCelular] = useState(() => window.matchMedia(CONSULTA).matches)
  useEffect(() => {
    const mq = window.matchMedia(CONSULTA)
    const muda = () => setCelular(mq.matches)
    mq.addEventListener('change', muda)
    return () => mq.removeEventListener('change', muda)
  }, [])
  return celular
}
