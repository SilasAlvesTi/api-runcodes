# Painel administrativo de integrações

Projeto Django separado do portal legado. Ele administra as duas credenciais necessárias para uma integração:

- a chave da **plataforma**, compatível com a `X-API-Key`, usada para rate limit e com expiração obrigatória;
- a credencial de **professor + plataforma**, exigida pela API em cada chamada de negócio.

O painel não cria contas no Run.codes. Para emitir uma credencial docente, a conta precisa existir, estar confirmada e possuir perfil de professor no portal.

Na interface, o cadastro principal é apresentado como **universidade parceira** e a identificação da credencial docente como **nome da plataforma**. Essa é apenas uma escolha de apresentação: o token e o isolamento da API continuam associados ao mesmo registro de plataforma (`api_clients`).

Os valores completos das chaves são exibidos uma única vez. O banco armazena apenas hashes SHA-256. Uma chave de plataforma expirada é recusada pela API.

## Desenvolvimento

Com os serviços da API ativos, o painel é iniciado pelo `docker compose` principal e fica em `http://localhost:8082`.

Credenciais locais padrão: `admin` / `Admin123!`. Altere `DASHBOARD_ADMIN_USERNAME`, `DASHBOARD_ADMIN_PASSWORD` e `DASHBOARD_SECRET_KEY` fora do ambiente de desenvolvimento.
