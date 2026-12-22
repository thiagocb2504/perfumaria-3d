// A loja precisa da API (pasta servidor/). O GitHub Pages só serve arquivos, então nesse build ela não aparece;
// entra no computador (npm run dev) e no build servido pelo Worker (npm run build:loja).
export const LOJA_ATIVA = import.meta.env.DEV || import.meta.env.MODE === 'loja'
