import { defineConfig, devices } from '@playwright/test'

// Compra inteira no navegador, com o site e a API servidos pelo mesmo Worker, como no ar.
// Usa um banco próprio (.wrangler/e2e), separado do de desenvolvimento.
// E2E_URL=https://... testa o site publicado em vez do local.
const PORTA = 8799
const publicado = process.env.E2E_URL
const banco = '--persist-to .wrangler/e2e'

export default defineConfig({
  testDir: 'e2e',
  timeout: 45_000,
  fullyParallel: true,
  workers: 2,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: 'list',
  use: { baseURL: publicado || `http://localhost:${PORTA}`, locale: 'pt-BR', trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  projects: [
    { name: 'computador', use: { ...devices['Desktop Chrome'] } },
    { name: 'celular', use: { ...devices['Pixel 7'] } },
  ],
  webServer: publicado ? undefined : {
    command: `npm run build:loja && npx wrangler d1 migrations apply perfumai --local ${banco} && npx wrangler dev --port ${PORTA} ${banco}`,
    url: `http://localhost:${PORTA}/api/sessao`,
    timeout: 90_000,
    reuseExistingServer: !process.env.CI,
    env: { WRANGLER_SEND_METRICS: 'false', CI: '1' },
  },
})
