import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
// No GitHub Pages o site fica em https://<usuário>.github.io/perfumaria-3d/ (fase 10),
// então os arquivos publicados precisam desse prefixo. No computador (npm run dev) fica na raiz.
// O build da loja (--mode loja) é servido pelo Worker, junto com a API, também na raiz.
// Endereço de cada publicação: a prévia do link (LinkedIn, WhatsApp) só aceita endereço completo.
const previa = (loja) => ({
  name: 'previa-do-link',
  transformIndexHtml: (html) =>
    html
      .replaceAll('%SITE%', loja ? 'https://perfumai.thiagodacostab2504.workers.dev/' : 'https://thiagocb2504.github.io/perfumaria-3d/')
      .replaceAll(
        '%DESCRICAO%',
        `Onze casas de perfumaria de nicho, com frascos modelados em 3D e 110 perfumes${loja ? ', e uma loja de demonstração completa' : ''}. Projeto de portfólio, sem fins comerciais.`,
      ),
})

export default defineConfig(({ command, isPreview, mode }) => ({
  plugins: [react(), previa(mode === 'loja')],
  base: mode !== 'loja' && (command === 'build' || isPreview) ? '/perfumaria-3d/' : '/',
  // npm run dev:api sobe a API na porta 8787
  server: { proxy: { '/api': 'http://127.0.0.1:8787' } },
}))
