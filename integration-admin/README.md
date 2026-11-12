# Painel administrativo de integrações

Projeto Django separado do portal legado. Ele administra as duas credenciais necessárias para uma integração:

- a chave da **plataforma** (`X-API-Key`): exigida em todas as rotas da API, exceto `/health/`. Ela isola os dados da plataforma e é a base do rate limit. No painel, toda chave é emitida com data de expiração;
- a credencial **docente + plataforma** (`X-Teacher-Token`): exigida apenas nas rotas de disciplinas e turmas e na criação de atividades. Anexos, casos de teste, submissões e consultas usam só a `X-API-Key`.

O painel não cria contas no Run.codes. Para emitir uma credencial docente, a conta precisa existir, estar confirmada e possuir perfil de professor no portal.

Na interface, o cadastro principal é apresentado como **universidade parceira** e a identificação da credencial docente como **nome da plataforma**. Essa é apenas uma escolha de apresentação: o token e o isolamento da API continuam associados ao mesmo registro de plataforma (`api_clients`).

Os valores completos das chaves são exibidos uma única vez. O banco armazena apenas hashes SHA-256. Uma chave de plataforma expirada é recusada pela API com `403`. Chaves sem expiração só existem quando criadas fora do painel, como pelo comando de desenvolvimento `bootstrap_test_platform`.

## Desenvolvimento

Com os serviços da API ativos, o painel é iniciado pelo `docker compose` principal e fica em `http://localhost:8082`.

Credenciais locais padrão: `admin` / `Admin123!`. Altere `DASHBOARD_ADMIN_USERNAME`, `DASHBOARD_ADMIN_PASSWORD` e `DASHBOARD_SECRET_KEY` fora do ambiente de desenvolvimento.
