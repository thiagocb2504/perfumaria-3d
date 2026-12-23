# Perfumaí · perfumaria de nicho em 3D

![React](https://img.shields.io/badge/React_19-61DAFB?style=flat-square&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite_8-646CFF?style=flat-square&logo=vite&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js_+_R3F-000000?style=flat-square&logo=threedotjs&logoColor=white)
![GSAP](https://img.shields.io/badge/GSAP_ScrollTrigger-0AE448?style=flat-square&logo=greensock&logoColor=black)
![Cloudflare Workers](https://img.shields.io/badge/Cloudflare_Workers_+_D1-F38020?style=flat-square&logo=cloudflare&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white)
![Blender](https://img.shields.io/badge/Blender-E87D0D?style=flat-square&logo=blender&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)

<a href="https://thiagocb2504.github.io/perfumaria-3d/"><img src="public/abertura.webp" alt="Abertura do Perfumaí" /></a>

Landing page de uma perfumaria de nicho fictícia com 11 casas (Amouage, BDK, Byredo, Creed, Initio, Maison Crivelli, Maison Francis Kurkdjian, Nishane, Parfums de Marly, Sospiro e Xerjoff). Cada casa tem a sua página, com o frasco do perfume campeão modelado no Blender, uma borrifada em partículas que segue a rolagem e o catálogo com 10 perfumes e a pirâmide olfativa de cada um.

**Ver online:** https://perfumai.thiagodacostab2504.workers.dev (site com a loja) · https://thiagocb2504.github.io/perfumaria-3d/ (só o site)

> Projeto de estudo e portfólio, sem fins comerciais e sem vínculo com as marcas citadas. Nomes, imagens e marcas pertencem aos seus donos.

## Destaques

- **11 frascos modelados por código no Blender:** um script Python por frasco (`blender/*.py`) monta vidro, tampa, bico e acabamentos; outro exporta o GLB já otimizado para `public/models/`
- **Vitrine renderizada:** o frasco da página de cada casa é uma sequência de quadros renderizada no Blender e convertida em WebP; a tampa sai e volta conforme a rolagem, sem carregar o three.js
- **Borrifada em 3D:** partículas com React Three Fiber saindo do bico, na cor do frasco; no celular a névoa mira em quem olha a tela
- **3D só quando precisa:** a cena three.js fica num pacote separado, baixado quando o visitante passa o mouse num link de casa ou quando a página fica parada
- **Rolagem guiada por GSAP ScrollTrigger:** abertura animada e carrossel em arco na página inicial; Motion nas animações de interface
- **Conteúdo com fonte:** histórias das casas a partir dos sites oficiais e notas olfativas do Fragrantica Brasil, montadas por scripts em `scripts/`
- **Deploy automático** no GitHub Pages a cada push na `main`

## A loja (demonstração)

Um e-commerce completo sobre o catálogo dos 110 perfumes: busca e filtros, carrinho, cupom, frete por região, checkout em etapas, pagamento de teste, histórico de pedidos e painel de quem cuida da loja. **Nenhuma venda é feita**, os preços são fictícios e nenhum dado de cartão é pedido no site.

> **Experimente:** https://perfumai.thiagodacostab2504.workers.dev/#/loja (cupom `BEMVINDO10`). O GitHub Pages só serve arquivos, então lá o site aparece sem a loja.

```mermaid
flowchart LR
  N[Navegador<br/>React] -->|/api| W[Cloudflare Worker<br/>Hono + Zod]
  W --> D[(D1<br/>SQLite)]
  W -->|cria a sessão| S[Stripe<br/>modo de teste]
  S -->|webhook assinado| W
  C[Cron] -->|devolve reservas vencidas| W
```

Decisões que valem a leitura:

- **O navegador nunca define preço.** Ele manda só o tamanho e a quantidade; preço, cupom, frete e total saem do banco (`servidor/src/cotacao.ts`). Se o total mudou desde que a pessoa viu a tela, o pedido é recusado com aviso.
- **A última unidade é vendida uma vez só.** Criar o pedido e baixar o estoque é uma transação única, com `CHECK (estoque >= 0)` no banco. Um teste dispara 6 compras simultâneas da mesma unidade.
- **Clicar duas vezes não compra duas vezes:** cada tentativa leva uma chave de idempotência, única por cliente.
- **Pagamento confirmado pelo Stripe, não pela tela:** o webhook tem a assinatura conferida, o valor pago é comparado com o do pedido e avisos repetidos são ignorados. A loja recusa chave que não seja de teste. Sem chave nenhuma, entra uma tela de pagamento simulado.
- **Sem dado pessoal:** as contas não têm e-mail nem senha, o cookie de sessão é `HttpOnly` e só o hash do token vai para o banco. O painel, aberto a visitantes, mostra só o estado da entrega, nunca o que alguém digitou, e tudo é apagado depois de 7 dias.
- **Acessibilidade testada:** as telas principais passam pelo axe (WCAG 2.1 AA) em computador e celular.

## Estrutura

```
.
├── src/
│   ├── paginas/        Inicio (carrossel das casas) e PaginaCasa (vitrine, borrifada e catálogo)
│   ├── components/     cena 3D (Palco3D, Frasco, Borrifada), vitrine, carrossel, cards e menu
│   ├── loja/           loja: catálogo, produto, carrinho, checkout, conta e painel
│   ├── data/           casas, perfumes por marca (marcas/) e medidas das vitrines (vitrines/)
│   └── rota.js         rotas pelo "#" (#/casa/creed), sem configurar o servidor
├── servidor/           API da loja em TypeScript (src/), banco (migrations/) e testes
├── e2e/                compra inteira no navegador, com Playwright
├── public/             modelos GLB, quadros da vitrine, fotos recortadas e logo
├── blender/            scripts que modelam, ajustam e exportam os frascos
├── scripts/            recorte das fotos, notas do Fragrantica e conversão das imagens para WebP
├── design/             referências visuais
└── roteiro-perfumai.md roteiro do projeto, dividido em fases
```

## Como rodar

Requisito: **Node.js 20 ou mais novo** (o deploy usa o 24).

```bash
git clone https://github.com/thiagocb2504/perfumaria-3d.git
cd perfumaria-3d
npm install
npm run dev          # site em http://localhost:5173
npm run dev:api      # em outro terminal: API da loja, com banco local (não precisa de conta)
```

Para pagar pelo Stripe em modo de teste, copie `.dev.vars.exemplo` para `.dev.vars` e preencha as chaves de teste.

| Comando | O que faz |
|---|---|
| `npm run dev` | servidor de desenvolvimento |
| `npm run build` | build em `dist/` (com o prefixo `/perfumaria-3d/` do GitHub Pages) |
| `npm run build:loja` | build com a loja, para ser servido pelo Worker |
| `npm test` | testes do servidor, no motor do Cloudflare e com banco D1 de verdade |
| `npm run test:e2e` | testes da loja no navegador (antes, uma vez: `npx playwright install chromium`) |
| `npm run tipos` | confere os tipos do servidor |
| `npm run publicar:loja` | monta e publica o site com a loja no Cloudflare |
| `npm run preview` | abre o build localmente |
| `npm run lint` | Oxlint |

Os scripts do Blender rodam dentro do próprio Blender (`exec()` no console Python) e os de `scripts/` com Python 3.

---

Feito por [Thiago Brito](https://thiagobrito.is-a.dev) · [LinkedIn](https://www.linkedin.com/in/thiago-da-costa-brito/)
