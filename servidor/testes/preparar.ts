import { applyD1Migrations, type D1Migration } from 'cloudflare:test'
import { env } from 'cloudflare:workers'
import type { Env } from '../src/tipos'

declare global {
  namespace Cloudflare {
    interface Env extends EnvLoja {
      MIGRACOES: D1Migration[]
    }
  }
}
type EnvLoja = Env

await applyD1Migrations(env.DB, env.MIGRACOES)
