import { Hono } from 'hono'
import { z } from 'zod'
import { Falha, type App } from './tipos'

const POR_PAGINA = 24
const semAcento = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').replace(/[’']/g, '').toLowerCase()

const Filtros = z.object({
  busca: z.string().trim().max(60).optional(),
  casa: z.string().max(40).optional(),
  nota: z.string().max(60).optional(),
  preco_max: z.coerce.number().int().positive().optional(), // em reais, sobre o frasco de 100 ml
  disponivel: z.literal('1').optional(),
  ordem: z.enum(['destaque', 'menor', 'maior', 'nome']).catch('destaque'),
  pagina: z.coerce.number().int().min(1).max(50).catch(1),
})

const ORDENS = {
  destaque: 'p.campeao DESC, c.ordem, p.rowid',
  menor: 'preco_100 ASC, p.nome',
  maior: 'preco_100 DESC, p.nome',
  nome: 'p.nome COLLATE NOCASE',
}

export const catalogo = new Hono<App>()

catalogo.get('/produtos', async (c) => {
  const r = Filtros.safeParse(c.req.query())
  if (!r.success) throw new Falha(400, 'filtro_invalido', 'Filtro inválido.')
  const f = r.data
  const onde: string[] = []
  const valores: (string | number)[] = []
  // cada palavra precisa aparecer no nome ou na casa; % e _ digitados valem como letras comuns
  for (const palavra of semAcento(f.busca ?? '').split(/\s+/).filter(Boolean)) {
    onde.push(`p.busca LIKE ? ESCAPE '\\'`)
    valores.push(`%${palavra.replace(/[\\%_]/g, '\\$&')}%`)
  }
  if (f.casa) {
    onde.push('p.casa_slug = ?')
    valores.push(f.casa)
  }
  if (f.nota) {
    onde.push('EXISTS (SELECT 1 FROM produto_notas n WHERE n.produto_slug = p.slug AND n.nota = ?)')
    valores.push(f.nota)
  }
  const tendo: string[] = []
  if (f.preco_max) {
    tendo.push('preco_100 <= ?')
    valores.push(f.preco_max * 100)
  }
  if (f.disponivel) tendo.push('estoque_total > 0')

  const base = `
    SELECT p.slug, p.nome, p.casa_slug, c.nome AS casa, p.foto, p.campeao,
      MIN(v.preco_centavos) AS preco_min,
      MAX(CASE WHEN v.ml = 100 THEN v.preco_centavos END) AS preco_100,
      SUM(v.estoque) AS estoque_total
    FROM produtos p
    JOIN casas c ON c.slug = p.casa_slug
    JOIN variantes v ON v.produto_slug = p.slug
    ${onde.length ? `WHERE ${onde.join(' AND ')}` : ''}
    GROUP BY p.slug
    ${tendo.length ? `HAVING ${tendo.join(' AND ')}` : ''}`

  const [lista, conta] = await c.env.DB.batch<Record<string, unknown>>([
    c.env.DB.prepare(`${base} ORDER BY ${ORDENS[f.ordem]} LIMIT ? OFFSET ?`).bind(...valores, POR_PAGINA, (f.pagina - 1) * POR_PAGINA),
    c.env.DB.prepare(`SELECT COUNT(*) AS total FROM (${base})`).bind(...valores),
  ])
  const total = Number(conta?.results[0]?.total ?? 0)
  return c.json({ produtos: lista?.results ?? [], total, pagina: f.pagina, paginas: Math.max(1, Math.ceil(total / POR_PAGINA)) })
})

catalogo.get('/filtros', async (c) => {
  const [casas, notas] = await c.env.DB.batch([
    c.env.DB.prepare('SELECT slug, nome FROM casas ORDER BY ordem'),
    c.env.DB.prepare('SELECT nota, COUNT(DISTINCT produto_slug) AS perfumes FROM produto_notas GROUP BY nota HAVING perfumes > 1 ORDER BY perfumes DESC, nota'),
  ])
  c.header('Cache-Control', 'public, max-age=3600')
  return c.json({ casas: casas?.results, notas: notas?.results })
})

catalogo.get('/produtos/:slug', async (c) => {
  const slug = c.req.param('slug')
  const [p, notas, variantes, parecidos] = await c.env.DB.batch<Record<string, unknown>>([
    c.env.DB.prepare(
      `SELECT p.slug, p.nome, p.casa_slug, c.nome AS casa, p.historia, p.foto, p.campeao, p.sem_piramide
       FROM produtos p JOIN casas c ON c.slug = p.casa_slug WHERE p.slug = ?`,
    ).bind(slug),
    c.env.DB.prepare('SELECT camada, nota FROM produto_notas WHERE produto_slug = ? ORDER BY camada, ordem').bind(slug),
    c.env.DB.prepare('SELECT id, ml, preco_centavos, estoque FROM variantes WHERE produto_slug = ? ORDER BY ml').bind(slug),
    // parecidos: os que têm mais notas em comum
    c.env.DB.prepare(
      `SELECT p.slug, p.nome, c.nome AS casa, p.foto, COUNT(DISTINCT n.nota) AS em_comum,
         (SELECT MIN(preco_centavos) FROM variantes WHERE produto_slug = p.slug) AS preco_min
       FROM produto_notas n
       JOIN produtos p ON p.slug = n.produto_slug
       JOIN casas c ON c.slug = p.casa_slug
       WHERE n.nota IN (SELECT nota FROM produto_notas WHERE produto_slug = ?1) AND p.slug <> ?1
       GROUP BY p.slug ORDER BY em_comum DESC, p.campeao DESC, p.slug LIMIT 4`,
    ).bind(slug),
  ])
  const produto = p?.results[0]
  if (!produto) throw new Falha(404, 'nao_encontrado', 'Perfume não encontrado.')
  const piramide: Record<string, unknown[]> = { topo: [], coracao: [], fundo: [] }
  for (const n of notas?.results ?? []) piramide[String(n.camada)]?.push(n.nota)
  return c.json({ ...produto, piramide, variantes: variantes?.results, parecidos: parecidos?.results })
})
