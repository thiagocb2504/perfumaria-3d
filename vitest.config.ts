import { cloudflareTest, readD1Migrations } from '@cloudflare/vitest-plugin'
import { defineConfig } from 'vitest/config'

// Os testes do servidor rodam no mesmo motor do Cloudflare (workerd), com um banco D1 de verdade e vazio.
export default defineConfig({
  plugins: [
    cloudflareTest(async () => ({
      wrangler: { configPath: './wrangler.jsonc' },
      miniflare: { bindings: { MIGRACOES: await readD1Migrations('servidor/migrations') } },
    })),
  ],
  test: { include: ['servidor/testes/**/*.test.ts'], setupFiles: ['servidor/testes/preparar.ts'] },
})
