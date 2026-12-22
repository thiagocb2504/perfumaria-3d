-- Dinheiro sempre em centavos (inteiro) e datas em segundos (epoch).

CREATE TABLE casas (
  slug TEXT PRIMARY KEY,
  nome TEXT NOT NULL,
  ordem INTEGER NOT NULL
);

CREATE TABLE produtos (
  slug TEXT PRIMARY KEY,
  casa_slug TEXT NOT NULL REFERENCES casas (slug),
  nome TEXT NOT NULL,
  -- nome + casa sem acento e em minúsculas, para a busca
  busca TEXT NOT NULL,
  historia TEXT NOT NULL DEFAULT '',
  foto TEXT NOT NULL,
  campeao INTEGER NOT NULL DEFAULT 0,
  sem_piramide INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX produtos_casa ON produtos (casa_slug);

CREATE TABLE produto_notas (
  produto_slug TEXT NOT NULL REFERENCES produtos (slug),
  camada TEXT NOT NULL CHECK (camada IN ('topo', 'coracao', 'fundo')),
  ordem INTEGER NOT NULL,
  nota TEXT NOT NULL,
  PRIMARY KEY (produto_slug, camada, ordem)
);
CREATE INDEX produto_notas_nota ON produto_notas (nota);

CREATE TABLE variantes (
  id TEXT PRIMARY KEY, -- "aventus-50"
  produto_slug TEXT NOT NULL REFERENCES produtos (slug),
  ml INTEGER NOT NULL,
  preco_centavos INTEGER NOT NULL CHECK (preco_centavos > 0),
  -- a trava que impede vender o que não existe: o UPDATE do pedido falha e a transação inteira volta atrás
  estoque INTEGER NOT NULL CHECK (estoque >= 0),
  estoque_inicial INTEGER NOT NULL
);
CREATE INDEX variantes_produto ON variantes (produto_slug);

CREATE TABLE cupons (
  codigo TEXT PRIMARY KEY,
  tipo TEXT NOT NULL CHECK (tipo IN ('percentual', 'frete_gratis')),
  valor INTEGER NOT NULL DEFAULT 0,
  minimo_centavos INTEGER NOT NULL DEFAULT 0
);

-- Contas de demonstração: sem e-mail, senha ou qualquer dado de contato.
CREATE TABLE clientes (
  id TEXT PRIMARY KEY,
  papel TEXT NOT NULL CHECK (papel IN ('cliente', 'admin')),
  criado_em INTEGER NOT NULL
);

CREATE TABLE sessoes (
  token_hash TEXT PRIMARY KEY, -- o token em si só existe no cookie do navegador
  cliente_id TEXT NOT NULL REFERENCES clientes (id) ON DELETE CASCADE,
  expira_em INTEGER NOT NULL
);
CREATE INDEX sessoes_cliente ON sessoes (cliente_id);

CREATE TABLE pedidos (
  id TEXT PRIMARY KEY,
  cliente_id TEXT NOT NULL REFERENCES clientes (id) ON DELETE CASCADE,
  -- mesma chave = mesmo pedido: clicar duas vezes em "pagar" não compra duas vezes
  chave TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('aguardando', 'pago', 'enviado', 'entregue', 'cancelado')),
  subtotal_centavos INTEGER NOT NULL,
  desconto_centavos INTEGER NOT NULL,
  frete_centavos INTEGER NOT NULL,
  total_centavos INTEGER NOT NULL,
  cupom TEXT,
  frete_tipo TEXT NOT NULL,
  frete_prazo INTEGER NOT NULL,
  entrega TEXT NOT NULL, -- JSON, visível só para o dono do pedido
  cidade TEXT NOT NULL,
  uf TEXT NOT NULL,
  pagamento TEXT NOT NULL CHECK (pagamento IN ('stripe', 'simulado')),
  stripe_sessao TEXT UNIQUE,
  stripe_url TEXT,
  criado_em INTEGER NOT NULL,
  expira_em INTEGER NOT NULL,
  pago_em INTEGER,
  UNIQUE (cliente_id, chave)
);
CREATE INDEX pedidos_status ON pedidos (status, expira_em);

CREATE TABLE pedido_itens (
  pedido_id TEXT NOT NULL REFERENCES pedidos (id) ON DELETE CASCADE,
  variante_id TEXT NOT NULL REFERENCES variantes (id),
  -- cópia do momento da compra: mudar o catálogo não muda pedidos antigos
  nome TEXT NOT NULL,
  casa TEXT NOT NULL,
  foto TEXT NOT NULL,
  ml INTEGER NOT NULL,
  preco_centavos INTEGER NOT NULL,
  quantidade INTEGER NOT NULL CHECK (quantidade > 0),
  PRIMARY KEY (pedido_id, variante_id)
);

-- Avisos do Stripe já tratados (ele pode mandar o mesmo mais de uma vez).
CREATE TABLE eventos_stripe (
  id TEXT PRIMARY KEY,
  recebido_em INTEGER NOT NULL
);
