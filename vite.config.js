import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
// No GitHub Pages o site fica em https://<usuário>.github.io/perfumaria-3d/ (fase 10),
// então os arquivos publicados precisam desse prefixo. No computador (npm run dev) fica na raiz.
export default defineConfig(({ command, isPreview }) => ({
  plugins: [react()],
  base: command === 'build' || isPreview ? '/perfumaria-3d/' : '/',
}))
