# Roteiro do projeto: Perfumaí (landing page 3D de perfumaria de nicho)

Cole este arquivo inteiro no Claude Code, dentro da pasta do projeto, e peça: "Leia este roteiro e comece pela fase 1."

## 1. Contexto

* Thiago está aprendendo a criar sites 3D com React e Claude Code, um passo por vez.
* O projeto é uma landing page de perfumaria de nicho, com nome provisório Perfumaí.
* É um projeto de estudo e portfólio. Não será vendido e não tem vínculo com as marcas.
* Sites usados como referência para o aprendizado: Agrumea (produto que gira e troca), All Star Burgers (camadas que se separam ao rolar) e MELT (visual, opcional).

## 2. Regras de trabalho (obrigatórias)

1. Trabalhe em uma fase por vez. Não avance para a próxima sem aprovação do Thiago.
2. Antes de cada passo, explique em linguagem simples o que vai fazer e por quê.
3. Ao final de cada fase, abra o resultado no navegador e mostre para o Thiago.
4. Não invente skills, comandos ou bibliotecas. Use só o que estiver instalado e o que este roteiro listar.
5. Um commit no Git por fase concluída, somente depois da aprovação do Thiago.
6. Não altere outros projetos do Thiago (por exemplo, Vini Vinhos) sem autorização.
7. Respostas curtas e objetivas. O Thiago prefere resumos.
8. Sempre que uma decisão não estiver neste roteiro, pergunte antes de escolher.

## 3. Ambiente e stack

* Sistema: WSL Ubuntu. Node e npm já estão instalados.
* Pasta do projeto: `~/perfumaria-3d`, dentro do sistema Linux (não em `/mnt/c`), para ficar mais rápido.
* Stack:
   * Vite + React
   * three
   * @react-three/fiber
   * @react-three/drei (useGLTF para carregar o frasco)
   * gsap e @gsap/react (ScrollTrigger para a rolagem)
   * motion (animações de interface)
* Blender: opcional, só se for preciso ajustar um modelo na fase 3.
* Sculta: instalado, mas não será usado no frasco por enquanto.
* Não usar nesta versão: React Spring e Spline.

## 4. Dados do site

### 4.1 Estrutura do arquivo de dados

Criar `src/data/perfumes.json` com esta forma:

```
marca: nome da marca
slug: identificador sem espaços
historia_marca: texto curto, baseado no site oficial da marca
frasco: arquivo 3D do frasco campeão (fase 3)
cor_nevoa: cor da borrifada, seguindo o frasco (fase 4)
perfumes: lista de 10 itens, cada um com:
  - nome
  - campeao: true ou false
  - historia: texto curto, baseado no site oficial da marca
  - piramide: { topo, coracao, fundo }
  - foto_recortada: imagem do perfume sem fundo
  - fonte_notas: onde as notas foram pegas (Fragrantica ou site da marca)
```

### 4.2 Regras de conteúdo

* Histórias e notas: usar o site oficial da marca como fonte principal e o Fragrantica para as notas.
* Se não achar uma informação, marcar como `a revisar` e perguntar ao Thiago. Não inventar.
* Registrar a fonte de cada texto.
* Imagens de frascos e marcas: só para estudo, conforme autorizado pelo Thiago.

### 4.3 As 11 marcas e os 10 perfumes de cada uma

O frasco 3D de cada marca mostra o campeão de vendas dela. Os 10 perfumes de cada marca aparecem no catálogo.

1. BDK Parfums (campeão: Gris Charnel) Gris Charnel (campeão), Gris Charnel Extrait, Rouge Smoking, Pas ce Soir, Pas ce Soir Extrait, Tabac Rose, Crème de Cuir, Bouquet de Hongrie, Villa Néroli, Sel d'Argent
2. Nishane (campeão: Hacivat) Hacivat (campeão), Ani, Hundred Silent Ways, Wulong Cha, Fan Your Flames, Ani X, Nefs, Tero, Ege, Sultan Vetiver
3. Byredo (campeão: Rose of No Man's Land) Rose of No Man's Land (campeão), Bal d'Afrique, Gypsy Water, Mojave Ghost, Blanche, Bibliothèque, Black Saffron, Super Cedar, La Tulipe, Mixed Emotions
4. Maison Crivelli (campeão: Oud Maracujá) Oud Maracujá (campeão), Hibiscus Mahajád, Iris Malikhân, Papyrus Moléculaire, Santal Volcanique, Citrus Batikanga, Rose Saltifolia, Tubéreuse Astrale, Oud Cadenza, Patchouli Magnetik
5. Amouage (campeão: Jubilation 40) Jubilation 40 (campeão), Guidance, Guidance 46, Reflection Man, Reflection 45, Interlude Man, Jubilation XXV, Honour Woman, Outlands, Purpose
6. Initio Parfums Privés (campeão: Oud for Greatness) Oud for Greatness (campeão), Side Effect, Musk Therapy, Rehab, Paragon, Atomic Rose, Absolute Aphrodisiac, Blessed Baraka, Narcotic Delight, High Frequency
7. Xerjoff (campeão: Erba Pura) Erba Pura (campeão), Naxos, Torino21, Alexandria II, 40 Knots, Renaissance, Uden, Accento, Ivory Route, More Than Words
8. Parfums de Marly (campeão: Delina) Delina (campeão), Layton, Althaïr, Herod, Percival, Carlisle, Haltane, Sedley, Greenley, Valaya
9. Maison Francis Kurkdjian (campeão: Baccarat Rouge 540) Baccarat Rouge 540 (campeão), Baccarat Rouge 540 Extrait, Gentle Fluidity Gold, Gentle Fluidity Silver, Grand Soir, Oud Satin Mood, Oud Silk Mood, Amyris Homme, Aqua Universalis, Masculin Pluriel
10. Sospiro (campeão: Vibrato) Vibrato (campeão), Accento, Dolce Melodia, Opera, Muse, Erba Pura Magica, Il Padrino, Cadenza, Bel Canto, Wardasina
11. Creed (campeão: Aventus Cologne) Aventus Cologne (campeão), Aventus, Aventus for Her, Silver Mountain Water, Green Irish Tweed, Millésime Impérial, Viking, Original Santal, Virgin Island Water, Himalaya

## 5. Layout e navegação

### 5.1 Ordem da página

1. Abertura: frasco em cena + borrifada que acompanha a rolagem.
2. Menu por marca e por notas olfativas (não há divisão masculino e feminino).
3. Uma seção por marca, com:
   * Topo: história da marca à esquerda, frasco 3D do campeão à direita com a borrifada apontando para o texto.
   * Abaixo: grade de 2 colunas e 5 linhas (10 cards).
4. Cada card tem: foto recortada, nome, história e pirâmide olfativa (topo, coração e fundo).
5. Rodapé com aviso: projeto de estudo, sem fins comerciais e sem vínculo com as marcas.

### 5.2 Regras visuais

* Frasco virado para a esquerda, para a borrifada cair sobre o texto.
* Cor da névoa segue o frasco de cada marca.
* No celular: empilhar. Frasco em cima, depois o texto e por último a grade, que vira 1 coluna.

### 5.3 Fotos

* Usar a melhor foto de cada perfume, sem fundo, para o catálogo.
* Usar a mesma foto recortada ao lado do frasco 3D na cena, quando fizer sentido.
* Não tentar reconstruir em 3D a partir de uma foto. A modelagem 3D é só para os 11 frascos.

## 6. Fases do projeto

Cada fase termina com: mostrar no navegador, explicar as decisões, pedir aprovação e fazer um commit.

### Fase 1: Base do projeto

* Criar o projeto Vite + React em `~/perfumaria-3d`.
* Instalar as bibliotecas da stack.
* Iniciar o Git e criar o primeiro commit.
* Entrega: página de teste rodando no navegador.

### Fase 2: Cena 3D

* Skills: react-three-fiber, threejs-fundamentals, threejs-lighting.
* Criar o canvas 3D, a câmera, a luz e um objeto de teste.
* Entrega: cena 3D visível no navegador.

### Fase 3: Modelo do frasco

* Skills: blender-web-pipeline, threejs-loaders, threejs-model-optimize.
* Carregar um frasco GLB com useGLTF.
* Blender só se precisar ajustar o modelo. Para as 11 marcas, primeiro encontrar os modelos e checar licença.
* Entrega: frasco do campeão aparecendo na cena, com a troca entre marcas funcionando.

### Fase 4: Borrifada

* Skills: threejs-geometry, threejs-shaders.
* Criar as partículas da borrifada, com a cor de cada frasco.
* Entrega: borrifada aparecendo ao lado do frasco.

### Fase 5: Abertura com rolagem

* Skills: gsap-scrolltrigger, motion-framer.
* A borrifada acompanha a rolagem da página.
* Entrega: abertura da página animada ao rolar.

### Fase 6: Menu e seções de marcas

* Skill: frontend-design.
* Menu por marca e por notas. Seção de cada marca com história e frasco.
* Entrega: 11 seções navegáveis.

### Fase 7: Catálogo

* Skill: frontend-design.
* Grade de 2 colunas por 5 linhas, com 10 cards por marca.
* Cada card: foto recortada, história e pirâmide olfativa.
* Entrega: catálogo completo das 11 marcas.

### Fase 8: Rolagem em toda a página

* Skills: threejs-scroll, gsap-scrolltrigger.
* Animações ao rolar em todas as seções.
* Entrega: página inteira animada.

### Fase 9: Desempenho e celular

* Skill: threejs-performance.
* Ajustar para rodar bem no celular. Layout empilhado.
* Entrega: página fluida em celular.

### Fase 10: Publicação

* Publicar o site. Forma de publicação a confirmar com o Thiago antes de começar (o conector da Cloudflare está disponível).
* Entrega: link público para o portfólio.

## 7. Pendências que dependem do Thiago

* Aprovação de cada história de marca e de perfume antes de ir para o site.
* Lista final das fotos recortadas (uma por perfume).
* Cor da borrifada de cada um dos 11 frascos.
* Confirmação de quais modelos de frasco serão usados.

## 8. Primeiro passo (copie isto no Claude Code)

"Leia o roteiro em `roteiro-perfumai.md`. Explique em 5 linhas o que vai fazer na fase 1. Depois crie o projeto em `~/perfumaria-3d`, mostre no navegador e espere minha aprovação antes do commit."
