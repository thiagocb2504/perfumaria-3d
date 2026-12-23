import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

// Qualquer erro no console ou exceção na página reprova o teste.
test.beforeEach(async ({ page }) => {
  page.erros = []
  page.on('pageerror', (e) => page.erros.push(e.message))
  page.on('console', (m) => m.type() === 'error' && page.erros.push(m.text()))
})
test.afterEach(({ page }) => expect(page.erros).toEqual([]))

const gaveta = (page) => page.getByRole('dialog', { name: 'Carrinho' })

async function porNoCarrinho(page, slug) {
  await page.goto(`/#/perfume/${slug}`)
  await page.getByRole('button', { name: 'Pôr no carrinho' }).click()
  await expect(gaveta(page).getByRole('link', { name: 'Finalizar pedido' })).toBeVisible()
}

test('compra inteira: do frasco ao pedido enviado', async ({ page }) => {
  // página da casa -> perfume -> carrinho com cupom
  await page.goto('/#/casa/creed')
  await page.getByRole('link', { name: 'Comprar', exact: true }).first().click()
  await expect(page.getByRole('heading', { level: 1, name: 'Aventus Cologne' })).toBeVisible()
  await expect(page).toHaveTitle('Aventus Cologne · Perfumaí')
  await page.getByRole('radio', { name: /^100 ml/ }).check()
  await expect(page.locator('.compra-preco strong')).toHaveText('R$ 1.440,00')
  await page.getByRole('button', { name: 'Pôr no carrinho' }).click()
  await gaveta(page).getByLabel('Cupom').fill('bemvindo10')
  await gaveta(page).getByRole('button', { name: 'Aplicar' }).click()
  await expect(gaveta(page).getByText('Cupom BEMVINDO10 aplicado.')).toBeVisible()
  await gaveta(page).getByRole('link', { name: 'Finalizar pedido' }).click()

  // endereço com erro não passa e leva o foco ao campo
  await expect(gaveta(page)).toBeHidden()
  await page.getByLabel('CEP').fill('123')
  await page.getByRole('button', { name: 'Escolher a entrega' }).click()
  await expect(page.getByText('O CEP tem 8 números.')).toBeVisible()
  await expect(page.getByLabel('CEP')).toBeFocused()
  await page.getByLabel('CEP').fill('69005000')
  await expect(page.getByLabel('CEP')).toHaveValue('69005-000')
  await page.getByRole('button', { name: 'Escolher a entrega' }).click()

  // 1.440 - 10% + expressa para o Norte (36,90 x 1,9)
  await page.getByRole('radio', { name: /Expressa/ }).check()
  await expect(page.locator('.resumo .totais-final dd')).toHaveText('R$ 1.366,11')
  await page.getByRole('button', { name: 'Revisar o pedido' }).click()
  await page.getByRole('button', { name: /Pagar R\$ 1\.366,11/ }).click()

  // cartão recusado mantém o pedido; aprovado confirma
  await page.getByRole('button', { name: 'Simular cartão recusado' }).click()
  await expect(page.getByRole('alert')).toContainText('recusado')
  await page.getByRole('button', { name: 'Aprovar pagamento' }).click()
  await expect(page.getByRole('heading', { name: 'Pedido confirmado' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Carrinho, 0 itens' })).toBeVisible()
  const pedido = page.url().split('/').pop()

  // quem cuida da loja envia, e o cliente vê a mudança
  await page.goto('/#/conta')
  await page.getByRole('button', { name: 'Abrir o painel' }).click()
  const linha = page.getByRole('row').filter({ hasText: pedido.slice(0, 8).toUpperCase() })
  await linha.getByRole('button', { name: 'Marcar enviado' }).click()
  await expect(linha.getByText('Enviado', { exact: true })).toBeVisible()
  await page.goto(`/#/pedido/${pedido}`)
  await expect(page.getByRole('heading', { name: 'Seu pedido saiu' })).toBeVisible()
})

test('busca e filtros ficam no endereço e o voltar funciona', async ({ page }) => {
  await page.goto('/#/loja')
  await expect(page.getByText('110 perfumes', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Página 2' }).click()
  await expect(page).toHaveURL(/pagina=2/)
  await page.reload()
  await expect(page.getByRole('button', { name: 'Página 2' })).toHaveAttribute('aria-current', 'page')
  await page.getByLabel('Casa', { exact: true }).selectOption('creed')
  await expect(page.getByText('10 perfumes', { exact: true })).toBeVisible()
  await page.getByLabel('Buscar').fill('aventus')
  await expect(page.getByText('3 perfumes', { exact: true })).toBeVisible()
  await expect(page).toHaveURL(/#\/loja\?casa=creed&busca=aventus$/)
  await page.locator('.produto').first().click()
  await expect(page.getByRole('button', { name: 'Pôr no carrinho' })).toBeVisible()
  await page.goBack()
  await expect(page.getByText('3 perfumes', { exact: true })).toBeVisible()
  await expect(page.getByLabel('Buscar')).toHaveValue('aventus')
  await page.getByLabel('Buscar').fill('zzzz')
  await expect(page.getByRole('heading', { name: 'Nenhum perfume encontrado' })).toBeVisible()
})

test('o carrinho sobrevive a recarregar a página e Esc fecha', async ({ page }) => {
  await porNoCarrinho(page, 'naxos')
  await gaveta(page).getByRole('button', { name: 'Aumentar' }).click()
  await page.keyboard.press('Escape')
  await expect(gaveta(page)).toBeHidden()
  await page.reload()
  await page.getByRole('button', { name: 'Carrinho, 2 itens' }).click()
  await gaveta(page).getByRole('button', { name: 'Tirar Naxos do carrinho' }).click()
  await expect(gaveta(page).getByText('Seu carrinho está vazio.')).toBeVisible()
})

test('pedido cancelado devolve os itens e dá para comprar de novo', async ({ page }) => {
  await porNoCarrinho(page, 'hacivat')
  await gaveta(page).getByRole('link', { name: 'Finalizar pedido' }).click()
  await page.getByRole('button', { name: 'Escolher a entrega' }).click()
  await page.getByRole('button', { name: 'Revisar o pedido' }).click()
  await page.getByRole('button', { name: /^Pagar/ }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/^R\$/)
  await page.goto(page.url().replace('pagamento', 'pedido'))
  await page.getByRole('button', { name: 'Cancelar pedido' }).click()
  await expect(page.getByRole('heading', { name: 'Pedido cancelado' })).toBeVisible()
  await page.getByRole('button', { name: 'Comprar de novo' }).click()
  await expect(page.getByRole('button', { name: 'Carrinho, 1 item' })).toBeVisible()
})

test('sem WebGL a página da casa abre inteira, só sem a borrifada', async ({ page }) => {
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (tipo, ...resto) {
      return /webgl/.test(tipo) ? null : original.call(this, tipo, ...resto)
    }
  })
  await page.goto('/#/casa/creed')
  await expect(page.getByRole('heading', { level: 1, name: 'Creed' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Os perfumes da Creed' })).toBeVisible()
  await expect(page.locator('.palco3d')).toHaveCount(0)
})

test('acessibilidade das telas da loja', async ({ page }) => {
  const problemas = async (onde) => {
    const { violations } = await new AxeBuilder({ page }).include(onde).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
    return violations.flatMap((v) => v.nodes.map((n) => `${v.id}: ${n.target} ${n.any[0]?.message ?? ''}`))
  }
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/#/loja')
  await expect(page.locator('.produto').first()).toBeVisible()
  expect.soft(await problemas('.loja'), 'loja').toEqual([])
  await porNoCarrinho(page, 'layton')
  expect.soft(await problemas('.gaveta'), 'carrinho').toEqual([])
  await page.keyboard.press('Escape')
  expect.soft(await problemas('.loja'), 'perfume').toEqual([])
  await page.goto('/#/checkout')
  await expect(page.getByLabel('CEP')).toBeVisible()
  expect.soft(await problemas('.loja'), 'checkout').toEqual([])
  await page.goto('/#/conta')
  await page.getByRole('button', { name: 'Abrir o painel' }).click()
  await expect(page.locator('.tabela').last()).toBeVisible()
  expect.soft(await problemas('.loja'), 'painel').toEqual([])
})
