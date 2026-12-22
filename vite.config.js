import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
// No GitHub Pages o site fica em https://<usuário>.github.io/perfumaria-3d/ (fase 10),
// então os arquivos publicados precisam desse prefixo. No computador (npm run dev) fica na raiz.
// O build da loja (--mode loja) é servido pelo Worker, junto com a API, também na raiz.
export default defineConfig(({ command, isPreview, mode }) => ({
  plugins: [react()],
  base: mode !== 'loja' && (command === 'build' || isPreview) ? '/perfumaria-3d/' : '/',
  // npm run dev:api sobe a API na porta 8787
  server: { proxy: { '/api': 'http://127.0.0.1:8787' } },
}))
