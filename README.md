# Perfumaí · perfumaria de nicho em 3D

![React](https://img.shields.io/badge/React_19-61DAFB?style=flat-square&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite_8-646CFF?style=flat-square&logo=vite&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js_+_R3F-000000?style=flat-square&logo=threedotjs&logoColor=white)
![GSAP](https://img.shields.io/badge/GSAP_ScrollTrigger-0AE448?style=flat-square&logo=greensock&logoColor=black)
![Blender](https://img.shields.io/badge/Blender-E87D0D?style=flat-square&logo=blender&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)

<a href="https://thiagocb2504.github.io/perfumaria-3d/"><img src="public/abertura.webp" alt="Abertura do Perfumaí" /></a>

Landing page de uma perfumaria de nicho fictícia com 11 casas (Amouage, BDK, Byredo, Creed, Initio, Maison Crivelli, Maison Francis Kurkdjian, Nishane, Parfums de Marly, Sospiro e Xerjoff). Cada casa tem a sua página, com o frasco do perfume campeão modelado no Blender, uma borrifada em partículas que segue a rolagem e o catálogo com 10 perfumes e a pirâmide olfativa de cada um.

**Ver online:** https://thiagocb2504.github.io/perfumaria-3d/

> Projeto de estudo e portfólio, sem fins comerciais e sem vínculo com as marcas citadas. Nomes, imagens e marcas pertencem aos seus donos.

## Destaques

- **11 frascos modelados por código no Blender:** um script Python por frasco (`blender/*.py`) monta vidro, tampa, bico e acabamentos; outro exporta o GLB já otimizado para `public/models/`
- **Vitrine renderizada:** o frasco da página de cada casa é uma sequência de quadros renderizada no Blender e convertida em WebP; a tampa sai e volta conforme a rolagem, sem carregar o three.js
- **Borrifada em 3D:** partículas com React Three Fiber saindo do bico, na cor do frasco; no celular a névoa mira em quem olha a tela
- **3D só quando precisa:** a cena three.js fica num pacote separado, baixado quando o visitante passa o mouse num link de casa ou quando a página fica parada
- **Rolagem guiada por GSAP ScrollTrigger:** abertura animada e carrossel em arco na página inicial; Motion nas animações de interface
- **Conteúdo com fonte:** histórias das casas a partir dos sites oficiais e notas olfativas do Fragrantica Brasil, montadas por scripts em `scripts/`
- **Deploy automático** no GitHub Pages a cada push na `main`

## Estrutura

```
.
├── src/
│   ├── paginas/        Inicio (carrossel das casas) e PaginaCasa (vitrine, borrifada e catálogo)
│   ├── components/     cena 3D (Palco3D, Frasco, Borrifada), vitrine, carrossel, cards e menu
│   ├── data/           casas, perfumes por marca (marcas/) e medidas das vitrines (vitrines/)
│   └── rota.js         rotas pelo "#" (#/casa/creed), sem configurar o servidor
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
npm run dev          # http://localhost:5173
```

| Comando | O que faz |
|---|---|
| `npm run dev` | servidor de desenvolvimento |
| `npm run build` | build em `dist/` (com o prefixo `/perfumaria-3d/` do GitHub Pages) |
| `npm run preview` | abre o build localmente |
| `npm run lint` | Oxlint |

Os scripts do Blender rodam dentro do próprio Blender (`exec()` no console Python) e os de `scripts/` com Python 3.

---

Feito por [Thiago Brito](https://thiagobrito.is-a.dev) · [LinkedIn](https://www.linkedin.com/in/thiago-da-costa-brito/)
