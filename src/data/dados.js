import dados from './perfumes.json'
import { asset } from '../asset.js'

// Dados do site (src/data/perfumes.json), com os caminhos já prontos para o computador e o GitHub Pages.
export const MARCAS = dados.marcas.map((m) => ({
  ...m,
  frasco: asset(m.frasco),
  perfumes: m.perfumes.map((p) => ({ ...p, foto: p.foto_recortada ? asset(p.foto_recortada) : '' })),
}))

export const notasDe = (p) => [...p.piramide.topo, ...p.piramide.coracao, ...p.piramide.fundo]

// Notas do menu: as que aparecem em mais perfumes primeiro
const contagem = new Map()
MARCAS.forEach((m) => m.perfumes.forEach((p) => new Set(notasDe(p)).forEach((n) => contagem.set(n, (contagem.get(n) || 0) + 1))))
export const NOTAS = [...contagem.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'pt-BR'))
