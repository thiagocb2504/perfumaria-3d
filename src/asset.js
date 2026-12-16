// Caminho de arquivos da pasta public/ que funciona no computador e no GitHub Pages.
export const asset = (caminho) => import.meta.env.BASE_URL + caminho.replace(/^\//, '')
