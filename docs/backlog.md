# Backlog do Ciclo Box

Lista do que o back-end precisa entregar até **07/12**, organizada por fluxo. Cada pessoa pega um fluxo (ou algumas histórias dele) e faz de ponta a ponta: regra, tabela, migration, endpoint e teste.

Responsável pelo front: _a definir_. Ele vai consumir os endpoints descritos aqui, então vale manter os nomes e os formatos combinados. Se precisar mudar, avisa no grupo.

As regras de negócio vieram do protótipo em `frontend/index.html`, que foi só um ponto de partida e não é o front final. Se o grupo quiser mudar alguma regra, muda aqui primeiro.

## Fluxos

| Fluxo | Histórias | Módulo |
|---|---|---|
| Antes de começar (implementado) | T01, T02, T03 | vários |
| Login e cadastro (implementado) | HU01, HU02 | `contas` |
| Catálogo (implementado) | HU03 | `catalogo` |
| Assinar o Clube (implementado, com provisórios)| HU04, HU05, HU06 | `assinaturas` |
| Gerenciar a assinatura (implementado) | HU07, HU08, HU09, HU10, HU11 | `assinaturas` |
| Carrinho e pedidos da loja (implementado, com provisórios) | HU12, HU13, HU14, HU15 | `pedidos` |
| Compra programada (implementado) | HU16, HU17, HU18 | `pedidos` |
| Pagamentos | HU19 | `pagamentos` |

As histórias marcadas com **(se der tempo)** podem ficar de fora se o prazo apertar.

## Decisões provisórias

Escolhas feitas porque uma parte de outro fluxo ainda não existia. Cada uma diz o que fazer quando essa parte ficar pronta.

| Onde | O que foi feito | Por quê | Quando resolver |
|---|---|---|---|
||
| Fachada do `catalogo` | A função `buscar_produtos(session, ids)` foi criada pelo fluxo de pedidos, junto com `buscar_por_ids` no repositório. | O carrinho precisa de preço e nome, e a HU03 ainda não tinha sido feita. | Quem pegar a HU03 não precisa refazer: só seguir com listagem, filtros e rotas. |
| Pagamento do pedido | O pedido nasce `Pago`, mas nenhum pagamento é registrado. | O módulo `pagamentos` (HU19) ainda não existe. | Quando a HU19 existir: chamar `registrar_pagamento` no fim de `pedidos/application/finalizar_pedido.py`. |
| Pagamento da assinatura | `PagamentosProvisorio` (em `assinaturas/adapters/integracoes.py`) não grava nada: a cobrança da assinatura é só simulada. | O módulo `pagamentos` (HU19) ainda não existe. | Quando a HU19 existir: criar uma classe que chame `pagamentos.facade.registrar_pagamento` com `origem="assinatura"` e usar no lugar do `PagamentosProvisorio` em `assinaturas/adapters/rotas.py`. |


## Padrões para todos

Para o código ficar com a mesma cara, independente de quem fez:

- **Onde fica cada coisa** (o CI barra se fugir disso):
  - `domain/`: a entidade como classe Python pura (`dataclass`) e as regras. Não pode importar SQLAlchemy nem FastAPI.
  - `application/`: o caso de uso, que busca no repositório, chama a regra e salva.
  - `adapters/`: o model do SQLAlchemy (tabela), o repositório e as rotas do FastAPI.
  - `facade.py`: o que outros módulos podem chamar.
- **Rotas:** todas começam com `/api`. Nomes em português, no plural (`/api/produtos`, `/api/pedidos`).
- **Ações de estado** (pausar, pular, cancelar...) são `POST` em `/<recurso>/<ação>`.
- **Respostas de erro:**
  - `401`: sem login ou token inválido.
  - `404`: não encontrado.
  - `409`: regra de negócio impede a ação (ex.: pular caixa com a assinatura pausada). Corpo: `{"detail": "mensagem para o cliente"}`.
  - `422`: dado inválido (CEP com 7 dígitos, e-mail sem @). O FastAPI já faz isso pelo schema do Pydantic e devolve uma lista em `detail`, com o campo que deu erro em `loc`:
    ```json
    { "detail": [ { "loc": ["body", "cep"], "msg": "String should have at least 8 characters", "type": "string_too_short" } ] }
    ```
- **Valores em dinheiro no JSON:** sempre como texto com duas casas (`"89.90"`), para não perder centavo no caminho.
- **Datas no JSON:** `"2026-12-24"` para data. Data com hora vem **em UTC, sem fração de segundo e com `Z` no fim**: `"2026-11-30T14:00:00Z"`. O front converte para o horário de Brasília na hora de mostrar (ex.: `new Date("2026-11-30T14:00:00Z").toLocaleString("pt-BR")`).
- **Dinheiro:** `Decimal` no Python e `Numeric(10, 2)` no banco. Nunca `float`.
- **Arredondamento:** todo valor calculado (desconto, frete, total) é arredondado para centavos **logo depois de cada conta**, com meio para cima (`0,005` vira `0,01`). O passo seguinte usa o valor já arredondado. Em Python:
  ```python
  from decimal import ROUND_HALF_UP, Decimal

  def arredondar(valor: Decimal) -> Decimal:
      return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
  ```
  Exemplo: 5% de R$ 189,90 = R$ 9,495 → **R$ 9,50**. O desconto de membro é calculado sobre R$ 229,70 − R$ 9,50, e não sobre R$ 229,70 − R$ 9,495.
  A função `arredondar` já existe em `ciclobox/shared/dinheiro.py`. Todos os módulos usam essa.
- **Erros de regra no `domain/`:** lançar um dos erros de `ciclobox/shared/erros.py`. A API transforma sozinha no status certo, com `{"detail": "mensagem"}`:
  - `DadoInvalidoError` → `422` (ex.: produto que não aceita compra programada).
  - `RegraDeNegocioError` → `409` (ex.: avançar pedido já entregue).
  - `NaoEncontradoError` → `404` (ex.: pedido de outro usuário).
- **Sessão de banco nas rotas:** usar o tipo `Sessao` de `ciclobox/shared/database.py` no parâmetro da rota (`session: Sessao`), não `Depends(get_session)` direto. Ele faz commit se a rota terminar bem e rollback se der erro, e o commit acontece antes de a resposta sair, então o front pode chamar outra rota logo em seguida sem ler dado velho. Exemplo em `pedidos/adapters/rotas.py`.
- **Login nas rotas:** usar `UsuarioLogado` de `ciclobox/contas/facade.py` como tipo do parâmetro (`usuario_id: UsuarioLogado`). A rota recebe o id do dono do token, ou responde `401` sozinha. Para login opcional, `UsuarioLogadoOpcional` (`None` sem token). Exemplo em `pedidos/adapters/rotas.py`.
- **Entre módulos:** guardar só o id (ex.: `usuario_id`), sem chave estrangeira para tabela de outro módulo.
- **Migration:** uma por PR. Antes do merge, atualizar a branch com a `main`; se outra migration entrou antes, regerar a sua.

## Antes de começar

**T01: Modelo de entidades** (implementado)
- [x] Desenhar o diagrama com Usuario, Produto, Assinatura, HistoricoAssinatura, Pedido, ItemPedido, CompraProgramada e Pagamento, com os campos principais. Está em [modelo-de-dados.md](modelo-de-dados.md).
- [x] Função `arredondar` em `ciclobox/shared/dinheiro.py`.
- [ ] Grupo validar a proposta antes de alguém criar tabela. Se quiser mudar algo, muda no `modelo-de-dados.md` por PR.

**T02: Criar o módulo `pedidos`** (implementado)
- [x] Criar `backend/src/ciclobox/pedidos/` com `domain/`, `application/`, `adapters/`, `ports.py` e `facade.py`, igual aos outros.
- [x] Adicionar o módulo nos contratos do import-linter no `pyproject.toml`.

**T03: Módulo de referência (Produto)** (implementado)
- [x] Fazer o Produto completo (entidade, tabela, migration e seed) para servir de exemplo para todo mundo copiar o padrão.
- [x] Seed com uma lista inicial de produtos. A lista do protótipo (`PRODUCTS` no `frontend/index.html`) serve de ponto de partida, mas o grupo pode mudar à vontade.

Depois do T03 pronto, cada um segue o mesmo caminho. O passo a passo está no fim do [modelo-de-dados.md](modelo-de-dados.md#como-uma-tabela-nova-entra-no-projeto).

## Fluxo: Login e cadastro

### HU01: Cadastro de cliente (implementado)

> Como cliente, quero criar uma conta para acompanhar meus pedidos e minha assinatura.

**Endpoint:** `POST /api/contas`

```json
// requisição
{ "nome": "Ana Souza", "email": "ana@email.com", "senha": "minhasenha123" }

// resposta 201
{ "id": 1, "nome": "Ana Souza", "email": "ana@email.com" }
```

**Regras:**
- Nome obrigatório (sem contar espaços), até 120 caracteres.
- E-mail em formato válido (`algo@algo.algo`, senão `422`) e único (senão `409`). É guardado sem espaços nas pontas e em minúsculas, então `Ana@Email.com` e `ana@email.com` são a mesma conta.
- Senha com 8 a 128 caracteres, guardada com hash (Argon2), nunca em texto puro.

**Tarefas:**
- [x] Entidade `Usuario` no `domain/`.
- [x] Tabela `usuarios` (id, nome, email único, senha_hash, criado_em) e migration.
- [x] Repositório com `salvar`, `buscar_por_email` e `buscar_por_id`.
- [x] Caso de uso `cadastrar_usuario`.
- [x] Rota e schemas Pydantic de entrada e saída. A resposta nunca devolve a senha.
- [x] Testes: cadastro ok, e-mail repetido (inclusive com outra caixa), e-mail inválido, senha curta.

### HU02: Login (implementado)

> Como cliente, quero entrar na minha conta para acessar "Minha conta".

**Endpoints:**

`POST /api/contas/login`

```json
// requisição
{ "email": "ana@email.com", "senha": "minhasenha123" }

// resposta 200
{ "access_token": "eyJhbGciOi...", "token_type": "bearer" }
```

`GET /api/contas/eu`: devolve o usuário logado. Precisa do header `Authorization: Bearer <token>`.

```json
// resposta 200
{ "id": 1, "nome": "Ana Souza", "email": "ana@email.com" }
```

**Regras:**
- E-mail ou senha errados: `401` com `"E-mail ou senha inválidos"` nos dois casos (não dizer qual está errado).
- O token vale 60 minutos e não tem refresh nem logout no servidor: para sair, o front descarta o token.
- Rota protegida sem token: `401` com `"Faça login para continuar"`. Token inválido ou expirado (ou de usuário que não existe mais, no `/eu`): `401` com `"Sessão expirada, faça login novamente"`. Os `401` vêm com o header `WWW-Authenticate: Bearer`.
- No `/api/docs`, o botão "Authorize" aceita colar o `access_token`.

**Tarefas:**
- [x] Escolher as libs de token (JWT) e de hash de senha e avisar o grupo antes de adicionar no `pyproject.toml`: `PyJWT` e `pwdlib[argon2]` (ver decisão 9 do [modelo-de-dados.md](modelo-de-dados.md)).
- [x] Caso de uso `autenticar`.
- [x] Dependência do FastAPI que lê o token: `UsuarioLogado` e `UsuarioLogadoOpcional` em `contas/facade.py`. Devolvem só o id do usuário (`int`), sem ir ao banco. Ver "Login nas rotas" nos padrões.
- [x] Rotas de login e `/eu`.
- [x] Rotas de `pedidos` usando o login de verdade, no lugar do header provisório `X-Usuario-Id`.
- [x] Tela mínima no protótipo (`frontend/index.html`): botão "Entrar" no topo, com as abas Entrar e Criar conta.
- [x] Testes: login ok, senha errada, e-mail inexistente, `/eu` ok, sem token, com token inválido e com token expirado.

## Fluxo: Catálogo

### HU03: Listar produtos com filtros (implementado)

> Como cliente, quero filtrar os produtos por pet e categoria para achar o que preciso.

**Endpoints:**

`GET /api/produtos?pet=cao&categoria=Petiscos` (os dois filtros são opcionais)

```json
// resposta 200
[
  {
    "id": 1,
    "nome": "Ração Premium Cães Adultos 10kg",
    "pet": "cao",
    "categoria": "Alimentação",
    "preco": "189.90",
    "aceita_programada": true
  }
]
```

`GET /api/produtos/{id}`

```json
// resposta 200
{
  "id": 1,
  "nome": "Ração Premium Cães Adultos 10kg",
  "pet": "cao",
  "categoria": "Alimentação",
  "preco": "189.90",
  "aceita_programada": true
}

// resposta 404
{ "detail": "Produto não encontrado" }
```

**Regras:**
- `pet` aceita `cao` ou `gato`. Sem o filtro, vem tudo.
- Produtos com `pet = "ambos"` aparecem tanto no filtro de cão quanto no de gato.
- `categoria` aceita: Alimentação, Petiscos, Brinquedos, Higiene, Acessórios.
- Valor de filtro fora dessas listas (inclusive `pet=ambos`): `422`.
- Não precisa de login. A lista vem na ordem do cadastro (id).

**Tarefas:**
- [x] Usar a entidade e a tabela do T03.
- [x] Repositório com `listar(pets, categoria)` e `buscar_por_id`.
- [x] Regra do filtro "ambos" no `domain/` (`pets_que_aparecem_no_filtro`, em `catalogo/domain/produto.py`). A consulta só recebe a lista de pets.
- [x] Rotas.
- [x] `facade.py` com `buscar_produtos(ids)`, que o fluxo de pedidos vai usar para pegar preço e se aceita programada. Feito junto com o fluxo de pedidos (ver "Decisões provisórias").
- [x] Testes: filtro por cão traz "ambos", filtro por categoria, produto inexistente.

## Fluxo: Assinar o Clube

### HU04: Listar planos (implementado)

> Como cliente, quero ver os planos do Clube para escolher o que cabe no meu bolso.

**Endpoint:** `GET /api/planos`

```json
// resposta 200
[
  { "codigo": "mensal", "nome": "Mensal", "preco_caixa": "89.90", "caixas_por_cobranca": 1, "frete_gratis": false },
  { "codigo": "trimestral", "nome": "Trimestral", "preco_caixa": "79.90", "caixas_por_cobranca": 3, "frete_gratis": false },
  { "codigo": "anual", "nome": "Anual", "preco_caixa": "69.90", "caixas_por_cobranca": 12, "frete_gratis": true }
]
```

**Tarefas:**
- [X] Planos como constante no `domain/` (não precisa de tabela, são fixos).
- [X] Rota.

### HU05: Calcular o preço da assinatura (implementado)

> Como cliente, quero ver o valor final antes de assinar.

**Endpoint:** `POST /api/assinaturas/simulacao`

```json
// requisição
{ "pet": "cao", "porte": "medio", "plano": "trimestral", "cupom": "PRIMEIRA10" }

// resposta 200
{
  "valor_por_caixa": "84.90",
  "caixas_por_cobranca": 3,
  "subtotal": "254.70",
  "frete": "29.70",
  "desconto_cupom": "8.49",
  "total": "275.91"
}
```

**Regras:**
- `valor_por_caixa` = preço do plano + adicional de porte. Adicional só para cão: pequeno R$ 0, médio R$ 5, grande R$ 10.
- `subtotal` = `valor_por_caixa` × `caixas_por_cobranca`.
- `frete` = R$ 9,90 × `caixas_por_cobranca`. No anual é R$ 0.
- `desconto_cupom`: com `PRIMEIRA10`, 10% de **uma** caixa (`valor_por_caixa` × 0,10).
- `total` = `subtotal` − `desconto_cupom` + `frete`.
- `porte` é obrigatório para cão e ignorado para gato.
- Cupom inexistente: `422` com "Cupom não encontrado".

**Tarefas:**
- [x] Função de cálculo no `domain/`, sem banco. É a parte mais fácil de testar, então caprichar nos testes.
- [x] Rota.
- [x] Testes: cada plano, cada porte, gato sem porte, com e sem cupom, frete do anual.

### HU06: Assinar o Clube (implementado)

> Como cliente, quero assinar o Clube para receber uma caixa surpresa todo mês.

**Endpoints:**

`POST /api/assinaturas` (precisa de login)

```json
// requisição
{
  "pet": "cao",
  "porte": "medio",
  "plano": "trimestral",
  "cupom": "PRIMEIRA10",
  "nome": "Ana Souza",
  "email": "ana@email.com",
  "cep": "37500000",
  "pagamento": { "forma": "cartao", "numero_cartao": "4111111111111111" }
}

// resposta 201
{
  "id": 1,
  "status": "ativa",
  "pet": "cao",
  "porte": "medio",
  "plano": "trimestral",
  "valor_por_caixa": "84.90",
  "proxima_entrega": "2026-12-24",
  "entrega_atual": { "status": "Pago" }
}
```

`GET /api/assinaturas/minha` (precisa de login)

```json
// resposta 200 (mesmo formato da resposta acima)
{
  "id": 1,
  "status": "ativa",
  "pet": "cao",
  "porte": "medio",
  "plano": "trimestral",
  "valor_por_caixa": "84.90",
  "proxima_entrega": "2026-12-24",
  "entrega_atual": { "status": "Pago" }
}

// resposta 404 (cliente sem assinatura não cancelada)
{ "detail": "Você não tem uma assinatura" }
```

Erro de assinatura duplicada:

```json
// resposta 409
{ "detail": "Você já tem uma assinatura" }
```

**Regras:**
- Nome obrigatório, e-mail válido, CEP com 8 dígitos (o front manda sem o traço).
- `forma` é `pix` ou `cartao`. Com cartão, `numero_cartao` com 16 dígitos.
- A assinatura nasce `ativa`, e a caixa atual nasce com status `Pago`.
- `proxima_entrega` = hoje + 1 mês.
- Se o cliente já tem uma assinatura não cancelada: `409`.

**Tarefas:**
- [x] Entidade `Assinatura` no `domain/` com status, plano, pet, porte, próxima entrega e status da caixa atual.
- [x] Tabela `assinaturas` e migration.
- [x] Repositório com `salvar` e `buscar_ativa_do_usuario`.
- [x] Caso de uso `assinar`, que usa o cálculo da HU05 e registra o pagamento pela fachada de `pagamentos` (HU19; enquanto não existir, deixar um ponto para ligar depois).
- [x] `facade.py` com `eh_membro(usuario_id)`, que o fluxo da loja vai usar.
- [x] Rotas.
- [x] Testes: assinatura ok, CEP inválido, cartão inválido, assinatura duplicada.

## Fluxo: Gerenciar a assinatura

Todas as rotas precisam de login e agem sobre a assinatura do usuário logado. Todas devolvem a assinatura atualizada, no mesmo formato do `GET /api/assinaturas/minha`.

### HU07: Pausar e retomar (implementado)

> Como assinante, quero pausar o Clube por um tempo sem perder minha assinatura.

**Endpoints:** `POST /api/assinaturas/minha/pausar` e `POST /api/assinaturas/minha/retomar`

Nenhum dos dois tem corpo na requisição.

```json
// resposta 200 do pausar
{
  "id": 1,
  "status": "pausada",
  "pet": "cao",
  "porte": "medio",
  "plano": "trimestral",
  "valor_por_caixa": "84.90",
  "proxima_entrega": "2026-12-24",
  "entrega_atual": { "status": "Pago" }
}

// resposta 409 (ex.: pausar uma assinatura já pausada)
{ "detail": "Só é possível pausar uma assinatura ativa" }
```

**Regras:**
- Pausar só se estiver `ativa`. Retomar só se estiver `pausada`. Fora disso: `409`.
- Ao retomar, se a próxima entrega venceu durante a pausa, ela passa a ser hoje + 1 mês. Se ainda não venceu, fica como estava.
- Sem assinatura não cancelada: `404` (o mesmo do `GET /api/assinaturas/minha`). Vale para as duas histórias.

**Tarefas:**
- [x] Métodos `pausar()` e `retomar()` na entidade, que lançam erro de regra quando não pode.
- [x] Casos de uso e rotas.
- [x] Testes de cada transição permitida e proibida.

### HU08: Pular a próxima caixa (implementado)

> Como assinante, quero pular a caixa do próximo mês.

**Endpoint:** `POST /api/assinaturas/minha/pular` (sem corpo na requisição)

```json
// resposta 200 (proxima_entrega era 2026-12-24)
{
  "id": 1,
  "status": "ativa",
  "pet": "cao",
  "porte": "medio",
  "plano": "trimestral",
  "valor_por_caixa": "84.90",
  "proxima_entrega": "2027-01-24",
  "entrega_atual": { "status": "Pago" }
}

// resposta 409
{ "detail": "Só é possível pular a caixa de uma assinatura ativa" }
```

**Regras:**
- Só com a assinatura `ativa`. Senão, `409`.
- `proxima_entrega` avança um mês. Se o dia não existir no mês seguinte (31/01), usa o último dia (28/02).

**Tarefas:**
- [x] Método `pular_caixa()` na entidade.
- [x] Caso de uso e rota.
- [x] Testes: pular ativa, pular pausada, pular cancelada (na rota, a cancelada dá `404`, porque não é mais "a minha assinatura").

### HU09: Trocar de plano (implementado)

> Como assinante, quero trocar de plano sem cancelar a assinatura.

**Endpoint:** `POST /api/assinaturas/minha/trocar-plano`

```json
// requisição
{ "plano": "anual" }

// resposta 200 (cão porte médio: 69,90 + 5,00)
{
  "id": 1,
  "status": "ativa",
  "pet": "cao",
  "porte": "medio",
  "plano": "anual",
  "valor_por_caixa": "74.90",
  "proxima_entrega": "2026-12-24",
  "entrega_atual": { "status": "Pago" }
}

// resposta 409
{ "detail": "A assinatura já está nesse plano" }
```

**Regras:**
- Não pode trocar se estiver `cancelada` (`409`, só alcançável na entidade: pela rota, a cancelada dá `404`).
- Trocar para o mesmo plano: `409`. Plano que não existe: `422`.
- O novo plano vale a partir da próxima cobrança. `valor_por_caixa` passa a ser o do novo plano.
- Pausada pode trocar e continua pausada. A próxima entrega não muda.

**Tarefas:**
- [x] Método `trocar_plano()` na entidade.
- [x] Caso de uso e rota.
- [x] Testes.

### HU10: Cancelar (implementado)

> Como assinante, quero cancelar o Clube.

**Endpoint:** `POST /api/assinaturas/minha/cancelar` (sem corpo na requisição)

```json
// resposta 200 (a caixa já paga continua com o status dela)
{
  "id": 1,
  "status": "cancelada",
  "pet": "cao",
  "porte": "medio",
  "plano": "trimestral",
  "valor_por_caixa": "84.90",
  "proxima_entrega": null,
  "entrega_atual": { "status": "Enviado" }
}

// resposta 409
{ "detail": "A assinatura já está cancelada" }
```

**Regras:**
- `ativa` ou `pausada` → `cancelada`. Cancelar o que já está cancelado: `409` na entidade. Pela rota, dá `404`, porque a cancelada não é mais "a minha assinatura".
- Não tem volta. Para voltar, o cliente assina de novo (HU06).
- A caixa já paga continua sendo entregue (o status da caixa atual não muda).

**Tarefas:**
- [x] Método `cancelar()` na entidade.
- [x] Caso de uso e rota.
- [x] Testes: cancelar ativa, cancelar pausada, cancelar de novo, assinar de novo depois de cancelar.

### HU11: Histórico da assinatura (implementado)

> Como assinante, quero ver o histórico do que fiz na assinatura.

**Endpoint:** `GET /api/assinaturas/minha/historico`

```json
// resposta 200
[
  { "acao": "assinou", "data": "2026-11-24T10:30:00Z" },
  { "acao": "pausou", "data": "2026-11-28T15:02:00Z" }
]
```

**Regras:**
- Do mais antigo para o mais novo. É o histórico da assinatura mais recente do cliente, mesmo cancelada, para o `cancelou` aparecer. Sem nenhuma assinatura, `404`. Quem assina de novo começa um histórico novo.
- Ações: `assinou`, `pausou`, `retomou`, `pulou_caixa`, `trocou_plano` e `cancelou`. Ação recusada (`409`) não entra.
- Avançar a entrega da caixa (HU15) não entra: é uma rota da demo, não uma ação do assinante.

**Tarefas:**
- [x] Tabela `historico_assinatura` e migration.
- [x] Gravar um registro em cada caso de uso das HU06 a HU10.
- [x] Rota e teste.

## Fluxo: Carrinho e pedidos da loja

O carrinho fica no front. A API só recebe os itens na hora de calcular e de fechar o pedido. Assim não precisa de tabela de carrinho.

### HU12: Calcular os totais do carrinho (implementado)

> Como cliente, quero ver descontos e frete antes de fechar o pedido.

**Endpoint:** `POST /api/carrinho/totais` (login opcional: sem login, o cliente não é membro)

```json
// requisição
{
  "itens": [
    { "produto_id": 1, "quantidade": 1, "frequencia_dias": 30 },
    { "produto_id": 7, "quantidade": 2, "frequencia_dias": null }
  ]
}

// resposta 200
{
  "subtotal": "229.70",
  "desconto_programada": "9.50",
  "desconto_membro": "22.02",
  "frete": "0.00",
  "total": "198.18",
  "membro": true
}
```

**Regras:**
- `frequencia_dias` é `30`, `45`, `60` ou `null` (compra única). Só pode ter frequência se o produto aceita programada; senão, `422`.
- `desconto_programada` = 5% sobre os itens com frequência.
- `desconto_membro` = 10% sobre (`subtotal` − `desconto_programada`). Só para membro.
- Membro é quem tem assinatura com status diferente de `cancelada` (perguntar para a fachada de `assinaturas`).
- `frete` = R$ 14,90. Grátis se for membro **e** o valor com descontos for de pelo menos R$ 150.
- Os preços vêm do banco (fachada do `catalogo`), nunca do front.

**Tarefas:**
- [x] Função de cálculo no `domain/`, sem banco.
- [x] Caso de uso que busca os produtos no `catalogo` e o status de membro em `assinaturas`.
- [x] Rota.
- [x] Testes: sem desconto, só programada, só membro, os dois juntos, frete grátis no limite de R$ 150.

### HU13: Finalizar pedido da loja (implementado, sem pagamento)

> Como cliente, quero finalizar minha compra.

**Endpoint:** `POST /api/pedidos` (precisa de login)

```json
// requisição
{
  "itens": [
    { "produto_id": 1, "quantidade": 1, "frequencia_dias": 30 },
    { "produto_id": 7, "quantidade": 2, "frequencia_dias": null }
  ],
  "cep": "37500000",
  "forma_pagamento": "pix"
}

// resposta 201
{
  "id": 10,
  "status": "Pago",
  "criado_em": "2026-11-30T14:00:00Z",
  "itens": [
    { "produto_id": 1, "nome": "Ração Premium Cães Adultos 10kg", "quantidade": 1, "preco_unitario": "189.90", "frequencia_dias": 30 }
  ],
  "subtotal": "229.70",
  "desconto_programada": "9.50",
  "desconto_membro": "22.02",
  "frete": "0.00",
  "total": "198.18"
}
```

**Regras:**
- Lista de itens vazia: `422`.
- Quantidade de 1 a 99 por item; fora disso, `422`.
- CEP com 8 dígitos.
- `forma_pagamento`: `pix`, `cartao` ou `boleto`.
- Totais calculados com a mesma função da HU12.
- O pedido nasce `Pago`.
- Cada item com frequência gera uma compra programada (HU16), com próxima entrega = hoje + frequência.

**Tarefas:**
- [x] Entidades `Pedido` e `ItemPedido` no `domain/`.
- [x] Tabelas `pedidos` e `itens_pedido` e migration.
- [x] Repositório.
- [x] Caso de uso `finalizar_pedido`: calcula, salva o pedido e cria as compras programadas.
- [ ] Registrar o pagamento (HU19), quando o módulo `pagamentos` existir.
- [x] Rota.
- [x] Testes: pedido ok, carrinho vazio, CEP inválido, item programado gera compra programada.

### HU14: Listar meus pedidos (implementado)

> Como cliente, quero ver meus pedidos e onde cada um está.

**Endpoint:** `GET /api/pedidos` (precisa de login)

Devolve a lista de pedidos do usuário, do mais novo para o mais antigo. Cada item tem o mesmo formato da resposta da HU13. Sem pedidos, devolve `[]`.

```json
// resposta 200
[
  {
    "id": 10,
    "status": "Enviado",
    "criado_em": "2026-11-30T14:00:00Z",
    "itens": [
      { "produto_id": 1, "nome": "Ração Premium Cães Adultos 10kg", "quantidade": 1, "preco_unitario": "189.90", "frequencia_dias": 30 },
      { "produto_id": 7, "nome": "Petisco Bifinho de Frango", "quantidade": 2, "preco_unitario": "19.90", "frequencia_dias": null }
    ],
    "subtotal": "229.70",
    "desconto_programada": "9.50",
    "desconto_membro": "22.02",
    "frete": "0.00",
    "total": "198.18"
  }
]
```

**Tarefas:**
- [x] Repositório com `listar_do_usuario`.
- [x] Rota.
- [x] Teste: um usuário não vê o pedido do outro.

### HU15: Avançar o status do pedido (implementado)

> Como operador da demo, quero avançar o status de um pedido para simular a entrega.

**Endpoints:**
- `POST /api/pedidos/{id}/avancar-status` para pedidos da loja.
- `POST /api/assinaturas/minha/avancar-entrega` para a caixa do Clube.

Nenhum dos dois tem corpo na requisição. Cada um devolve o recurso atualizado: o pedido (formato da HU13) ou a assinatura (formato da HU06).

```json
// resposta 200 de POST /api/pedidos/10/avancar-status (estava "Pago")
{
  "id": 10,
  "status": "Separando",
  "criado_em": "2026-11-30T14:00:00Z",
  "itens": [ ... ],
  "subtotal": "229.70",
  "desconto_programada": "9.50",
  "desconto_membro": "22.02",
  "frete": "0.00",
  "total": "198.18"
}

// resposta 200 de POST /api/assinaturas/minha/avancar-entrega (estava "Pago")
{
  "id": 1,
  "status": "ativa",
  "pet": "cao",
  "porte": "medio",
  "plano": "trimestral",
  "valor_por_caixa": "84.90",
  "proxima_entrega": "2026-12-24",
  "entrega_atual": { "status": "Separando" }
}

// resposta 409
{ "detail": "O pedido já foi entregue" }
```

**Regras:**
- Sequência fixa: `Pago` → `Separando` → `Enviado` → `Entregue`.
- `Entregue` não avança mais: `409`.

**Tarefas:**
- [x] Pedidos da loja: sequência de status e `avancar_status()` em `pedidos/domain/pedido.py`, caso de uso, rota e testes (cada passo, `409` no final e `404` para pedido de outro usuário).
- [x] Caixa do Clube: `POST /api/assinaturas/minha/avancar-entrega`, no módulo `assinaturas`.

## Fluxo: Compra programada

Fica no módulo `pedidos`. Todas as rotas precisam de login.

### HU16: Listar minhas compras programadas (implementado)

> Como cliente, quero ver minhas compras programadas e a próxima entrega de cada uma.

**Endpoint:** `GET /api/compras-programadas`

```json
// resposta 200
[
  {
    "id": 3,
    "produto_id": 1,
    "nome_produto": "Ração Premium Cães Adultos 10kg",
    "quantidade": 1,
    "frequencia_dias": 30,
    "status": "ativa",
    "proxima_entrega": "2026-12-30"
  }
]
```

**Regras:**
- Canceladas não aparecem.
- Ordem: a próxima entrega mais perto primeiro. Na mesma data, a mais antiga primeiro.

**Tarefas:**
- [x] Entidade `CompraProgramada` no `domain/` (`pedidos/domain/compra_programada.py`). Feito junto com a HU13.
- [x] Tabela `compras_programadas` e migration. Feito junto com a HU13.
- [x] Repositório: `listar_do_usuario` em `pedidos/adapters/compra_programada_repository.py`.
- [x] Rota.
- [x] Teste: cancelada não aparece.

### HU17: Pausar, retomar, pular e cancelar (implementado)

> Como cliente, quero controlar minhas compras programadas.

**Endpoints** (todos devolvem a compra programada atualizada):
- `POST /api/compras-programadas/{id}/pausar`
- `POST /api/compras-programadas/{id}/retomar`
- `POST /api/compras-programadas/{id}/pular`
- `POST /api/compras-programadas/{id}/cancelar`

Nenhum tem corpo na requisição.

```json
// resposta 200 do pular (frequência de 30 dias, proxima_entrega era 2026-12-30)
{
  "id": 3,
  "produto_id": 1,
  "nome_produto": "Ração Premium Cães Adultos 10kg",
  "quantidade": 1,
  "frequencia_dias": 30,
  "status": "ativa",
  "proxima_entrega": "2027-01-29"
}

// resposta 409 (ex.: retomar uma compra que não está pausada)
{ "detail": "Só é possível retomar uma compra programada pausada" }

// resposta 404 (não existe ou é de outro usuário)
{ "detail": "Compra programada não encontrada" }
```

**Regras:**
- `ativa` ⇄ `pausada`. `ativa` ou `pausada` → `cancelada`, sem volta. Transição inválida: `409`.
- Pular soma a frequência (30, 45 ou 60 dias) à próxima entrega. Só vale para compra ativa: pausada ou cancelada dá `409`.
- Ao retomar, se a próxima entrega venceu durante a pausa, ela passa a ser hoje + frequência. Se ainda não venceu, fica como estava.
- Compra programada de outro usuário: `404`.

**Tarefas:**
- [x] Métodos na entidade (`pausar`, `retomar`, `pular`, `cancelar` em `pedidos/domain/compra_programada.py`).
- [x] Casos de uso e rotas.
- [x] Testes de cada transição.

### HU18: Trocar a frequência (implementado)

> Como cliente, quero mudar de quanto em quanto tempo recebo um item.

**Endpoint:** `POST /api/compras-programadas/{id}/trocar-frequencia`

```json
// requisição
{ "frequencia_dias": 45 }

// resposta 200 (era 30 dias com proxima_entrega 2026-12-30; somou 15)
{
  "id": 3,
  "produto_id": 1,
  "nome_produto": "Ração Premium Cães Adultos 10kg",
  "quantidade": 1,
  "frequencia_dias": 45,
  "status": "ativa",
  "proxima_entrega": "2027-01-14"
}
```

**Regras:**
- Só 30, 45 ou 60 (senão, `422`).
- A próxima entrega muda pela diferença: de 30 para 45 dias, soma 15; de 60 para 30, subtrai 30.
- A próxima entrega nunca fica antes de amanhã: se a diferença levar para hoje ou para o passado, vira amanhã.
- Pausada pode trocar e continua pausada. Cancelada: `409`. A mesma frequência não muda nada.

**Tarefas:**
- [x] Método `trocar_frequencia()` na entidade.
- [x] Caso de uso e rota.
- [x] Testes: aumentar, diminuir, frequência inválida.

## Fluxo: Pagamentos

### HU19: Registrar pagamento simulado (se der tempo)

> Como sistema, quero registrar cada cobrança para ter o histórico de pagamentos.

**Sem endpoint público.** Os outros módulos chamam pela fachada.

```python
# pagamentos/facade.py
def registrar_pagamento(usuario_id: int, origem: str, origem_id: int, forma: str, valor: Decimal) -> int: ...
```

**Regras:**
- `origem` é `pedido` ou `assinatura`.
- `forma`: `pix`, `cartao` ou `boleto`.
- O gateway é simulado e sempre aprova.

**Tarefas:**
- [ ] Entidade `Pagamento`, tabela `pagamentos` e migration.
- [ ] Gateway simulado no `adapters/`, atrás de uma interface no `ports.py`.
- [ ] Fachada.
- [ ] Ligar nas HU06 e HU13.
- [ ] Teste do registro.

## Resumo dos endpoints

| Método | Rota | Login | História |
|---|---|---|---|
| POST | `/api/contas` | não | HU01 |
| POST | `/api/contas/login` | não | HU02 |
| GET | `/api/contas/eu` | sim | HU02 |
| GET | `/api/produtos` | não | HU03 |
| GET | `/api/produtos/{id}` | não | HU03 |
| GET | `/api/planos` | não | HU04 |
| POST | `/api/assinaturas/simulacao` | não | HU05 |
| POST | `/api/assinaturas` | sim | HU06 |
| GET | `/api/assinaturas/minha` | sim | HU06 |
| POST | `/api/assinaturas/minha/pausar` | sim | HU07 |
| POST | `/api/assinaturas/minha/retomar` | sim | HU07 |
| POST | `/api/assinaturas/minha/pular` | sim | HU08 |
| POST | `/api/assinaturas/minha/trocar-plano` | sim | HU09 |
| POST | `/api/assinaturas/minha/cancelar` | sim | HU10 |
| GET | `/api/assinaturas/minha/historico` | sim | HU11 |
| POST | `/api/assinaturas/minha/avancar-entrega` | sim | HU15 |
| POST | `/api/carrinho/totais` | opcional | HU12 |
| POST | `/api/pedidos` | sim | HU13 |
| GET | `/api/pedidos` | sim | HU14 |
| POST | `/api/pedidos/{id}/avancar-status` | sim | HU15 |
| GET | `/api/compras-programadas` | sim | HU16 |
| POST | `/api/compras-programadas/{id}/pausar` | sim | HU17 |
| POST | `/api/compras-programadas/{id}/retomar` | sim | HU17 |
| POST | `/api/compras-programadas/{id}/pular` | sim | HU17 |
| POST | `/api/compras-programadas/{id}/cancelar` | sim | HU17 |
| POST | `/api/compras-programadas/{id}/trocar-frequencia` | sim | HU18 |
