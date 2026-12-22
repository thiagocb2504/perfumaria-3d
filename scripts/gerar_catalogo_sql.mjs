// Gera servidor/migrations/0002_catalogo.sql a partir de src/data/perfumes.json.
// Os preços e os estoques são FICTÍCIOS: saem de uma conta sobre o nome do perfume, sempre com o mesmo resultado.
//   node scripts/gerar_catalogo_sql.mjs
import { readFileSync, writeFileSync } from 'node:fs'

const { marcas } = JSON.parse(readFileSync(new URL('../src/data/perfumes.json', import.meta.url), 'utf8'))
const txt = (v) => `'${String(v ?? '').replaceAll("'", "''")}'`
const semAcento = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').replace(/[’']/g, '').toLowerCase()

// número entre 0 e 1 que depende só do texto (FNV-1a)
function sorte(s) {
  let h = 2166136261
  for (const c of s) h = Math.imul(h ^ c.codePointAt(0), 16777619)
  h = Math.imul(h ^ (h >>> 15), 2246822507)
  return ((h ^ (h >>> 13)) >>> 0) / 2 ** 32
}

const casas = []
const produtos = []
const notas = []
const variantes = []

marcas.forEach((m, i) => {
  casas.push(`(${txt(m.slug)}, ${txt(m.marca)}, ${i})`)
  for (const p of m.perfumes) {
    const busca = semAcento(`${p.nome} ${m.marca}`)
    produtos.push(
      `(${[txt(p.slug), txt(m.slug), txt(p.nome), txt(busca), txt(p.historia), txt(p.foto_recortada), p.campeao ? 1 : 0, p.sem_piramide ? 1 : 0].join(', ')})`,
    )
    for (const camada of ['topo', 'coracao', 'fundo'])
      p.piramide[camada].forEach((n, k) => notas.push(`(${txt(p.slug)}, ${txt(camada)}, ${k}, ${txt(n)})`))

    const base = 900 + Math.round(sorte(p.slug) * 90) * 10 // 100 ml: de R$ 900 a R$ 1.800
    const precos = { 5: Math.round(base * 0.075), 50: Math.round((base * 0.62) / 10) * 10, 100: base }
    for (const [ml, preco] of Object.entries(precos)) {
      const id = `${p.slug}-${ml}`
      const r = sorte(`estoque ${id}`)
      const estoque = r < 0.06 ? 0 : r < 0.18 ? 1 + Math.floor(r * 16) : 6 + Math.floor(r * 18)
      variantes.push(`(${txt(id)}, ${txt(p.slug)}, ${ml}, ${preco * 100}, ${estoque}, ${estoque})`)
    }
  }
})

// o D1 limita o tamanho de cada comando: insere em lotes
const inserir = (tabela, linhas, lote = 40) => {
  const saida = []
  for (let i = 0; i < linhas.length; i += lote) saida.push(`INSERT INTO ${tabela} VALUES\n${linhas.slice(i, i + lote).join(',\n')};`)
  return saida.join('\n')
}

const sql = [
  '-- Gerado por scripts/gerar_catalogo_sql.mjs. Preços e estoques fictícios.',
  inserir('casas', casas),
  inserir('produtos', produtos, 20),
  inserir('produto_notas', notas, 100),
  inserir('variantes', variantes, 100),
  inserir('cupons', ["('BEMVINDO10', 'percentual', 10, 0)", "('FRETEGRATIS', 'frete_gratis', 0, 30000)"]),
  '',
].join('\n\n')
writeFileSync(new URL('../servidor/migrations/0002_catalogo.sql', import.meta.url), sql)
console.log(`${casas.length} casas, ${produtos.length} perfumes, ${variantes.length} tamanhos, ${notas.length} notas`)
