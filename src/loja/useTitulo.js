import { useEffect } from 'react'

// Título da aba nas páginas da loja (as outras são tratadas em App.jsx).
export function useTitulo(titulo) {
  useEffect(() => {
    document.title = titulo ? `${titulo} · Perfumaí` : 'Perfumaí'
  }, [titulo])
}
