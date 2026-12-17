// Casas cujo frasco já é mostrado com as imagens renderizadas no Blender (cena "Vitrine").
// Cada vitrines/<slug>.json sai do blender/vitrine_sequencia.py (medidas em px da imagem).
const arquivos = import.meta.glob('./vitrines/*.json', { eager: true, import: 'default' })
export const VITRINES = Object.fromEntries(
  Object.entries(arquivos).map(([caminho, info]) => [caminho.match(/([^/]+)\.json$/)[1], info]),
)
