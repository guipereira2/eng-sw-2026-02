# Ciclo Box

Loja online para cães e gatos com um clube de assinatura: o cliente compra produtos avulsos, programa a recompra do que usa todo mês e pode assinar o **Clube Ciclo Box**, uma caixa mensal de petiscos, brinquedos e acessórios. Quem assina vira membro e ganha desconto e frete grátis na loja.

Trabalho da disciplina de Engenharia de Software (2026/2).

## Funcionalidades

As 19 histórias de usuário estão em [docs/backlog.md](docs/backlog.md), cada uma com os endpoints e os exemplos de JSON de requisição e resposta.

| Fluxo | Histórias | O que dá para fazer |
|---|---|---|
| Conta | HU01, HU02 | Criar conta e entrar (token JWT). |
| Catálogo | HU03 | Ver os produtos e filtrar por pet (cão ou gato) e categoria. |
| Assinar o Clube | HU04 a HU06 | Ver os planos (mensal, trimestral, anual), simular o preço pelo porte do cão e pelo cupom, e assinar. |
| Gerenciar a assinatura | HU07 a HU11 | Pausar, retomar, pular a próxima caixa, trocar de plano, cancelar e ver o histórico. |
| Carrinho e pedidos | HU12 a HU15 | Ver os totais com descontos e frete, finalizar o pedido, listar os pedidos e acompanhar a entrega. |
| Compra programada | HU16 a HU18 | Repetir um item a cada 30, 45 ou 60 dias, com pausa, pulo, cancelamento e troca de frequência. |
| Pagamentos | HU19 | Registrar a cobrança de cada pedido e de cada assinatura. |

Algumas regras de negócio que o sistema aplica:

- Compra programada tem 5% de desconto, e membro do Clube tem mais 10%. O frete da loja (R$ 14,90) é grátis para membro a partir de R$ 150.
- O preço da caixa do Clube depende do plano e, para cão, do porte. O cupom `PRIMEIRA10` dá 10% de uma caixa.
- O cliente tem no máximo uma assinatura ativa ou pausada. Só dá para pular a caixa de uma assinatura ativa.
- O pedido e a caixa do Clube seguem a sequência Pago → Separando → Enviado → Entregue.
- Os valores em dinheiro são arredondados para centavos a cada passo da conta (meio centavo arredonda para cima).

## Como trabalhamos

- **Histórias de usuário:** o backlog foi escrito antes do código. Cada pessoa pegou um fluxo inteiro, do banco à rota.
- **Branches curtas:** uma branch por história ou grupo de histórias, saindo da `main` (`feat/...`, `fix/...`, `docs/...`).
- **Pull requests com revisão:** nada entra na `main` sem PR revisado por outra pessoa do grupo. O merge é feito com squash, então cada PR vira um commit na `main`.
- **Conventional Commits em português:** `feat: adiciona assinatura do Clube e eh_membro (HU06)`.
- **Integração contínua:** a cada PR, o GitHub Actions roda lint (ruff), checagem de tipos (pyright), as regras de dependência entre módulos (import-linter), as migrations e todos os testes contra um Postgres real.
- **Decisões registradas:** quando uma parte dependia de outra que ainda não existia, a escolha provisória foi anotada em "Decisões provisórias", no backlog, junto com quando resolver.

## Arquitetura

O back-end é um **monólito modular**: um único serviço FastAPI, dividido em módulos por assunto. Um módulo só usa outro pela `facade.py` dele, e as tabelas de módulos diferentes se ligam só pelo id, sem chave estrangeira. O CI falha se alguém importar o código interno de outro módulo.

```mermaid
flowchart LR
    front[Front-end<br>HTML, CSS e JS] -->|HTTP /api| api[API FastAPI]
    api --> contas
    api --> catalogo
    api --> pedidos
    api --> assinaturas
    pedidos -->|facade| catalogo
    pedidos -->|facade| assinaturas
    pedidos -->|facade| pagamentos
    assinaturas -->|facade| pagamentos
    contas & catalogo & pedidos & assinaturas & pagamentos --> db[(PostgreSQL)]
```

Cada módulo tem as mesmas camadas, e a dependência vai sempre de fora para dentro:

- `domain/`: entidades e regras de negócio puras, sem framework nem banco. É onde ficam os cálculos e as transições de status.
- `application/`: casos de uso, que coordenam o domínio e chamam o repositório.
- `adapters/`: rotas HTTP, esquemas do JSON, modelos e repositórios do banco, e integração com outros módulos.
- `ports.py`: as interfaces de que o caso de uso precisa (por exemplo, o repositório). Nos testes de unidade, elas são trocadas por versões em memória.
- `facade.py`: a única entrada permitida para outros módulos.

O modelo de dados, com o diagrama das tabelas, está em [docs/modelo-de-dados.md](docs/modelo-de-dados.md).

### O que é simulado

- **Pagamento:** não há gateway real. O módulo `pagamentos` aprova a cobrança e gera um código de autorização fictício, e o número do cartão é só conferido, nunca guardado.
- **Entrega:** o status do pedido e da caixa do Clube avança por um botão, no lugar de uma transportadora.

## Tecnologias

- **Back-end:** Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic, PyJWT e Argon2 (senhas).
- **Banco:** PostgreSQL 17, no Docker.
- **Front-end:** HTML, CSS e JavaScript, sem framework, servido pela própria API.
- **Qualidade:** pytest, ruff, pyright, import-linter e GitHub Actions.
- **Ferramentas:** [uv](https://docs.astral.sh/uv/) para dependências e Docker Compose para o banco.

## Como rodar

Pré-requisitos: [uv](https://docs.astral.sh/uv/) e Docker (no Windows, abra o Docker Desktop antes).

```bash
docker compose up -d --wait db
cd backend
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn ciclobox.main:app --reload
```

- Aplicação: http://localhost:8000
- Documentação da API (Swagger): http://localhost:8000/api/docs
- Saúde da API e do banco: http://localhost:8000/api/health

A migration já cadastra 16 produtos de exemplo. Para testar o Clube, crie uma conta pela tela e use o cupom `PRIMEIRA10`.

Problemas comuns:

- **Porta 5432 ocupada:** use `POSTGRES_PORT=5433 docker compose up -d db` e ajuste a porta no `backend/.env`.
- **Conexão lenta no Windows:** troque `localhost` por `127.0.0.1` no `DATABASE_URL` do `backend/.env`.
- Para parar: `Ctrl+C` na API e `docker compose stop` para o banco.

## Testes e checagens

Dentro de `backend/`, rode o mesmo que o CI:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run lint-imports
uv run pytest                      # precisa do Postgres
uv run pytest -m "not integration" # só testes sem banco
```

Os testes de unidade cobrem as regras do `domain/` e os casos de uso. Os de integração (marcados com `integration`) sobem a API contra o Postgres e desfazem tudo no fim de cada teste.

## Estrutura

```text
frontend/               Interface (HTML, CSS e JS)
backend/src/ciclobox/
  contas/               Usuários, cadastro e login
  catalogo/             Produtos
  pedidos/              Carrinho, pedidos da loja e compras programadas
  assinaturas/          Clube: planos, assinatura e ciclo da caixa
  pagamentos/           Cobranças com gateway simulado
  shared/               Configuração, banco, erros, dinheiro e saúde da aplicação
backend/migrations/     Migrations do Alembic
backend/tests/          Testes de unidade e de integração
docs/                   Backlog e modelo de dados
```

## Equipe

| Pessoa | GitHub | Fluxos |
|---|---|---|
| Gabriel Machado | [@hrmGabriel](https://github.com/hrmGabriel) | Conta (HU01 e HU02) e gerenciar a assinatura (HU07 a HU11) |
| Giuliana | [@giupradop](https://github.com/giupradop) | Backlog, modelo de dados, catálogo (HU03) e carrinho e pedidos (HU12 a HU15) |
| Guilherme | [@guipereira2](https://github.com/guipereira2) | Estrutura do back-end, compra programada (HU16 a HU18), pagamentos (HU19) e front-end |
| Gustavo Moreira Pacheco | [@GustavoMoreiraPacheco](https://github.com/GustavoMoreiraPacheco) | |
| Thaís Souza de Melo | [@ts-melo](https://github.com/ts-melo) | Assinar o Clube (HU04 a HU06) e entrega da caixa do Clube |
