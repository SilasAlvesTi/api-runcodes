# Implantação e operação — run.codes + API Silas + Painel de Integrações (NUPREDS/IFCE)

> **Documento operacional** · Ambiente `srv-sys` · Revisão: 13/10/2026  
> **Branch:** `deploy/nupreds` do repositório `SilasAlvesTi/api-runcodes`  
> **Finalidade:** instalação, configuração, atualização, segurança, backup, restauração e diagnóstico.  
> **Atenção:** este guia reflete a instalação relatada e validada durante a implantação. Confira nomes de arquivos, variáveis e caminhos na branch efetivamente publicada antes de executar comandos que alterem produção. **Não copie segredos, tokens ou senhas para o Git ou para chamados.**

## 1. Escopo e estado conhecido

Este ambiente hospeda o portal legado **run.codes** e dois componentes Django integrados ao mesmo PostgreSQL: a **API de integração** e o **painel administrativo**. O objetivo é preservar o portal original e utilizar a API sem recriar contas, exercícios ou dados acadêmicos.

Estado confirmado durante a implantação:

- Portal run.codes, API e painel administrativo executando em contêineres separados.
- API acessível em `https://nupreds.ifce.edu.br/runcodes/api/v1/health/`, com resposta JSON e HTTP 200.
- Página de login do painel, arquivos estáticos, login, sessão, CSRF e logout testados em ambiente isolado; inicialização e respostas HTTP locais verificadas na produção.
- Migrações do banco de produção aplicadas; foram verificadas **9 tabelas** de autenticação/sessões Django.
- Contagem de referência no momento da instalação: **52** registros em `users`, **14** em `exercises`, **1** em `api_clients`. Essas contagens **não são metas permanentes**; podem mudar legitimamente.
- Branch `deploy/nupreds` publicada pelo mantenedor. Este arquivo é um acréscimo documental e deverá ser incluído em um próximo commit.
- **Acesso ao painel:** a política temporária adotada no Apache foi `Require local`; isso **não equivale a liberação do navegador externo**. Validar autorização e caminho HTTPS antes de permitir operação remota.
- **Pendente de validação ponta a ponta:** submissão real, compilador, anexos no SeaweedFS, emissão/revogação de credenciais sob HTTPS externo e procedimento de recuperação cronometrado.

## 2. Arquitetura

```text
Cliente HTTPS
   |
   v
Entrada TLS institucional / proxy de borda (fora do servidor, se aplicável)
   |
   v
Apache no Ubuntu srv-sys (VirtualHost de nupreds.ifce.edu.br)
   |-- /runcodes/admin-integracoes/ --> 127.0.0.1:18082 --> runcodes-integration-admin (Gunicorn/Django)
   |-- /runcodes/api/                --> 127.0.0.1:8000  --> runcodes-api (Gunicorn/Django)
   `-- /runcodes                     --> 127.0.0.1:8090  --> runcodes-caddy --> portal run.codes
                                                                          |
Docker network: runcodes-net ----------------------------------------------+
   |-- runcodes-database (PostgreSQL; alias `database`)
   |-- runcodes-seaweed (armazenamento de objetos/S3; alias `seaweed`)
   |-- runcodes-redis
   |-- runcodes-compiler
   `-- demais serviços originais do portal
```

**Pontos de atenção:**

1. O painel e a API usam o PostgreSQL existente; não inicialize outro banco por engano.
2. O caminho público contém um prefixo que o Apache **remove** antes do encaminhamento ao Gunicorn; o Django do painel usa `FORCE_SCRIPT_NAME` para gerar as URLs públicas.
3. A instalação observada usa a porta local `18082` para o painel e `8000` para a API, ambas ligadas a `127.0.0.1`, não diretamente à internet.
4. As respostas externas HTTPS podem atravessar proxy institucional fora do Ubuntu. Não assuma que cabeçalhos de proxy ou controle de IP são confiáveis até validá-los com a equipe de rede.

### Endereços e serviços

| Serviço | URL pública | Destino interno |
|---|---|---|
| Portal | `https://nupreds.ifce.edu.br/runcodes/` | `http://127.0.0.1:8090` |
| Saúde da API | `https://nupreds.ifce.edu.br/runcodes/api/v1/health/` | `http://127.0.0.1:8000/api/v1/health/` |
| Painel | `https://nupreds.ifce.edu.br/runcodes/admin-integracoes/` | `http://127.0.0.1:18082/` |

### Diretórios e recursos

| Caminho | Uso |
|---|---|
| `/opt/runcodes/` | Instalação Docker original do portal |
| `/opt/runcodes/docker-compose.yml` | Compose do run.codes; preservar |
| `/opt/runcodes-api/` | Checkout da API Silas, branch `deploy/nupreds` |
| `/opt/runcodes-api/docker-compose.prod.yml` | Serviço de produção da API; confirmar configuração atual |
| `/opt/runcodes-api/docker-compose.admin.prod.yml` | Serviço de produção do painel |
| `/opt/runcodes-api/Dockerfile.prod` | Imagem de produção da API |
| `/opt/runcodes-api/Dockerfile.admin.prod` | Imagem de produção do painel |
| `/opt/runcodes-api/.env.production` | Segredos/configuração da API: **não versionar** |
| `/opt/runcodes-api/.env.admin.production` | Segredos/configuração do painel: **não versionar** |
| `/etc/apache2/sites-available/default-ssl.conf` | Configuração de proxy utilizada na implantação; confirmar `sites-enabled` |
| `/opt/runcodes/backups/` | Área local de backups; **não é cópia externa** |

## 3. Acesso e pré-requisitos

- Ubuntu com acesso administrativo via `sudo`; sessão de manutenção autorizada.
- Docker Engine e `docker compose` já instalados; Apache com módulos de proxy habilitados.
- Rede Docker externa existente `runcodes-net` e serviços originais do run.codes ativos.
- PostgreSQL existente no contêiner `runcodes-database`, banco `runcodes`, usuário `runcodes`, schema `public`.
- DNS e publicação HTTPS institucional configurados pela infraestrutura IFCE.
- Imagens da API e do painel geradas da branch `deploy/nupreds` e configurações de ambiente mantidas fora do controle de versão.
- Espaço disponível para **backup do banco e teste de restauração** antes de alterações de esquema.

Comandos de inventário, sem mudanças:

```bash
cd /opt/runcodes-api
git branch --show-current
git status --short
git log -1 --oneline
sudo docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
sudo docker network inspect runcodes-net --format '{{.Name}}'
sudo apache2ctl -S
sudo apache2ctl configtest
```

**Regra operacional:** não execute `docker compose down -v` nem `docker volume prune` no host compartilhado. Não recrie contêineres do portal legado para atualizar apenas API/painel.

## 4. Código-fonte, branches e proteção de segredos

Repositório de origem: `git@github.com:SilasAlvesTi/api-runcodes.git`. A `main` é a linha original; `deploy/nupreds` registra adaptações de produção. Ao provisionar um **novo servidor**, faça clone do repositório e checkout explícito:

```bash
git clone git@github.com:SilasAlvesTi/api-runcodes.git /opt/runcodes-api
cd /opt/runcodes-api
git switch deploy/nupreds
git status --short
```

Se `/opt/runcodes-api` já existe, **não rode novamente `git clone`**. Para auditoria do código instalado:

```bash
cd /opt/runcodes-api
git status --short
git branch -vv
git log -1 --format='%h %cs %s'
```

Verificar `.gitignore` e `.dockerignore`: arquivos `.env*`, `.api-test-key`, dumps, arquivos temporários e chaves privadas devem ficar fora de commits e do contexto de build. Revisar especialmente:

```bash
git check-ignore -v .env.production .env.admin.production .env.pgtest .api-test-key
git diff --cached --check
git diff --cached --name-only
```

**Importante:** `gitignore` não remove segredos que já tenham sido versionados ou copiados para camadas de imagens antigas. Faça auditoria e rotação das credenciais afetadas; não publique resultados de comandos que imprimam valores de `.env`.

## 5. Configuração do Django e Docker

### API

- Imagem utilizada: `nupreds/runcodes-api:local`.
- Contêiner de produção: `runcodes-api`; Gunicorn na porta interna 8000, exposta somente em `127.0.0.1:8000` no host.
- Settings: `runcodes_api/settings.py`.
- Variáveis importantes: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, `RUNCODES_DB_HOST=database`, `RUNCODES_DB_DATABASE=runcodes`, `RUNCODES_DB_USERNAME`, `RUNCODES_DB_PASSWORD`, `RUNCODES_DB_SCHEMA=public`, parâmetros S3 (`RUNCODES_S3_*`) e limites da API.
- O endpoint `/api/v1/health/` é público; demais operações estão sujeitas às credenciais/permissões implementadas no projeto.
- O renderizador padrão utilizado na implantação foi ajustado para JSON, evitando depender da interface navegável do DRF sem templates instalados.
- A migração local `core.0010_disable_development_key` desativa a credencial de desenvolvimento preexistente. Confirme a presença desse arquivo na branch antes de migrar.

### Painel

- Imagem utilizada: `nupreds/runcodes-integration-admin:local`.
- Contêiner: `runcodes-integration-admin`; Gunicorn interno na porta 8000, publicado somente em `127.0.0.1:18082`.
- Settings: `integration-admin/integration_admin/settings.py`.
- Variáveis principais: `DASHBOARD_SECRET_KEY`, `DASHBOARD_DEBUG=0`, `DASHBOARD_ALLOWED_HOSTS`, `RUNCODES_DB_*`.
- Configurações adotadas: `FORCE_SCRIPT_NAME=/runcodes/admin-integracoes`, `CSRF_TRUSTED_ORIGINS` incluindo `https://nupreds.ifce.edu.br`, caminhos dos cookies de sessão e CSRF limitados ao prefixo, cookies `Secure`, cookies de sessão `HttpOnly`, `SameSite=Lax`, WhiteNoise para arquivos estáticos.
- A compilação do CSS/logotipos ocorre no build da imagem com `collectstatic`; verifique se os templates apontam aos nomes existentes em `integration-admin/static/`.
- Autenticação via `django.contrib.auth`, separada da tabela legada `users` do run.codes.
- **Não usar credenciais demonstrativas do código original**, como usuário/senha padrão do painel. Criar conta real via `createsuperuser` no ambiente correto.

### Exemplo de Compose do painel

O arquivo efetivamente versionado prevalece sobre este exemplo. **Não substitua cegamente o arquivo existente**:

```yaml
services:
  integration-admin:
    image: nupreds/runcodes-integration-admin:local
    container_name: runcodes-integration-admin
    restart: unless-stopped
    env_file:
      - .env.admin.production
    ports:
      - "127.0.0.1:18082:8000"
    networks:
      - runcodes-net
    security_opt:
      - no-new-privileges:true

networks:
  runcodes-net:
    external: true
```

Verificações de configuração **sem imprimir variáveis sensíveis**:

```bash
cd /opt/runcodes-api
sudo docker compose -f docker-compose.admin.prod.yml config --quiet
sudo docker compose -f docker-compose.prod.yml config --quiet
sudo docker inspect runcodes-integration-admin --format '{{json .NetworkSettings.Networks}}'
```

O comando `docker compose config` **sem** `--quiet` pode revelar valores das variáveis; não compartilhe sua saída integral.

## 6. Apache, prefixos e HTTPS

Na configuração de VirtualHost **realmente ativa**, as regras específicas devem vir antes da regra genérica de `/runcodes`:

```apache
# Roteamento do painel (o prefixo público é removido)
ProxyPass        /runcodes/admin-integracoes/ http://127.0.0.1:18082/
ProxyPassReverse /runcodes/admin-integracoes/ http://127.0.0.1:18082/

# Roteamento da API
ProxyPass        /runcodes/api/ http://127.0.0.1:8000/api/
ProxyPassReverse /runcodes/api/ http://127.0.0.1:8000/api/

# Portal legado
ProxyPass        /runcodes http://127.0.0.1:8090
ProxyPassReverse /runcodes http://127.0.0.1:8090
```

**Controle de acesso temporário validado na instalação:**

```apache
<Location "/runcodes/admin-integracoes/">
    Require local
</Location>
```

**Cuidado crítico:** `Require local` permite solicitações que o Apache considere locais. Em arquitetura com proxy de borda, o IP observado no Apache pode ser o IP do proxy ou até um encaminhamento local, dependendo da configuração. **Não presuma que a restrição protege contra clientes externos só porque o teste local passou.** Confirme a restrição **na camada de entrada efetivamente exposta**, junto à equipe de rede, e faça um teste negativo externo autorizado antes de liberar operações administrativas. Preferir VPN administrativa, SSO/proxy de autenticação institucional ou allowlist validada, além do login Django.

O esquema HTTPS deve ser interpretado corretamente pelo Django no caminho real; não adicione `SECURE_PROXY_SSL_HEADER` sem verificar qual proxy define o cabeçalho e se somente proxies confiáveis conseguem enviá-lo. Confirmar cookies `Secure`, `CSRF_TRUSTED_ORIGINS` e redirecionamentos. A instalação atual usa terminação TLS potencialmente anterior ao Apache; não concluir que o host está servindo TLS localmente.

Mudança segura:

```bash
sudo cp -a /etc/apache2/sites-available/default-ssl.conf \
  /etc/apache2/sites-available/default-ssl.conf.bkp-$(date +%Y%m%d-%H%M%S)
sudo apache2ctl configtest
# Editar somente após identificar VirtualHost ativo (apache2ctl -S).
sudo apache2ctl configtest
sudo systemctl reload apache2
```

**Verificação de roteamento local:** com `Require local`, as respostas podem depender do VirtualHost, do IP remoto observado e da regra de autorização:

```bash
curl -i -H 'Host: nupreds.ifce.edu.br' \
  http://127.0.0.1/runcodes/api/v1/health/
curl -I -H 'Host: nupreds.ifce.edu.br' \
  http://127.0.0.1/runcodes/admin-integracoes/login/
curl -I -H 'Host: nupreds.ifce.edu.br' \
  http://127.0.0.1/runcodes/admin-integracoes/static/style.css
```

Valide também HTTPS com navegador/curl **de uma origem externa autorizada**, sem afrouxar temporariamente o acesso público. O teste deve cobrir login, logout, CSRF, `Location`, cookie de sessão e bloqueio de origem não autorizada. **Nunca exponha chaves/tokens de teste em prints.**

## 7. Instalação inicial ou reprovisionamento

> Estes passos destinam-se a um servidor novo **com a infraestrutura run.codes previamente restaurada e validada**. Em `srv-sys`, a instalação já foi realizada: não repita migrações, criação de administrador ou provisionamento do banco sem necessidade.

1. **Inventariar e fazer backup:** registrar commit do portal/da API, volumes Docker, versão do PostgreSQL, rotas, credenciais disponíveis e estado dos serviços. Garantir recuperação testada.
2. **Restaurar/provisionar o run.codes original** segundo seu procedimento próprio, inclusive PostgreSQL, SeaweedFS, Redis e compilador, preservando a rede `runcodes-net` e os dados.
3. **Fazer checkout de `deploy/nupreds`**; criar os `.env` no servidor, a partir de exemplos revisados e de segredos fornecidos pelo administrador. **Nunca usar defaults de desenvolvimento em produção**. Definir permissões restritas (`chmod 600` e proprietário compatível com a rotina de manutenção).
4. **Auditar imagens e Compose**, depois construir localmente:

   ```bash
   cd /opt/runcodes-api
   sudo docker build -f Dockerfile.prod -t nupreds/runcodes-api:local .
   sudo docker build -f Dockerfile.admin.prod -t nupreds/runcodes-integration-admin:local .
   sudo docker compose -f docker-compose.prod.yml config --quiet
   sudo docker compose -f docker-compose.admin.prod.yml config --quiet
   ```

5. **Testar migrações em cópia isolada do banco** restaurada de backup recente. Conferir `migrate --plan` para ambos os projetos e impacto sobre tabelas legadas. Não iniciar processos que migrem automaticamente a base sem revisar essa etapa.
6. **Aplicar migrações em produção somente após backup consistente e ensaio de restauração**. Para a API e para o painel, use os comandos de gerenciamento definidos nos Dockerfiles/Compose da branch, sempre com a rede e variáveis corretas. Exemplo de invocação do painel, se os nomes corresponderem:

   ```bash
   sudo docker run --rm --network runcodes-net \
     --env-file /opt/runcodes-api/.env.admin.production \
     --entrypoint python nupreds/runcodes-integration-admin:local \
     manage.py migrate --plan
   # Após validação e aprovação da janela de manutenção:
   sudo docker run --rm --network runcodes-net \
     --env-file /opt/runcodes-api/.env.admin.production \
     --entrypoint python nupreds/runcodes-integration-admin:local \
     manage.py migrate --noinput
   ```

7. **Criar superusuário do painel** no banco correto, com senha exclusiva:

   ```bash
   sudo docker run --rm -it --network runcodes-net \
     --env-file /opt/runcodes-api/.env.admin.production \
     --entrypoint python nupreds/runcodes-integration-admin:local \
     manage.py createsuperuser
   ```

8. **Iniciar API e painel sem derrubar o portal:**

   ```bash
   cd /opt/runcodes-api
   sudo docker compose -f docker-compose.prod.yml up -d --no-build
   sudo docker compose -f docker-compose.admin.prod.yml up -d --no-build
   ```

9. **Configurar Apache em ordem específica → genérica** e proteger o painel na borda antes de expor login e funções administrativas.
10. **Executar verificações do § 10**, testar pelo HTTPS institucional e registrar resultado, responsável, data e commit implantado.

### Sobre as tabelas Django

O painel possui modelos de integração configurados com `managed=False` para estruturas pré-existentes, incluindo `api_clients`, `users` e `integration_teacher_credentials`. Isso significa que o Django não as cria na migração do painel; elas devem existir por meio do portal/API e suas respectivas migrações. Os modelos padrão `auth`, `contenttypes` e `sessions` exigem tabelas próprias (`auth_*`, `django_*`).

## 8. Atualização controlada e rollback

### 8.1 Antes de atualizar

1. Agendar janela de manutenção; comunicar responsáveis pelo portal e pela API.
2. Registrar commit e imagens atuais; verificar `git status --short`, alterações de dependências, Dockerfiles e migrações.
3. Fazer **backup PostgreSQL** e confirmar restauração isolada (ver § 9).
4. Fazer backup dos arquivos de configuração do Apache e **cópia segura externa dos `.env`** com acesso controlado; não registrá-los em Git.
5. Identificar o contêiner que será alterado; **não reiniciar `runcodes-database` ou o portal como efeito colateral**.
6. Testar atualização em clone da base com dados sanitizados quando apropriado; verificar `migrate --plan` e compatibilidade do esquema.

### 8.2 Atualizar o repositório

```bash
cd /opt/runcodes-api
git switch deploy/nupreds
git status --short
# Prosseguir apenas com árvore de trabalho limpa e origem conferida.
git fetch origin
git log --oneline HEAD..origin/deploy/nupreds
git diff --stat HEAD..origin/deploy/nupreds
# Após revisão das mudanças:
git pull --ff-only origin deploy/nupreds
```

**Não usar `git reset --hard` para descartar alterações desconhecidas no servidor.** Se a árvore não estiver limpa, investigar antes.

### 8.3 Construir com tags imutáveis

Para rollback mais confiável, criar tags com hash do commit, em vez de confiar apenas na tag mutável `:local`:

```bash
cd /opt/runcodes-api
REV=$(git rev-parse --short=12 HEAD)
sudo docker build -f Dockerfile.prod \
  -t "nupreds/runcodes-api:${REV}" -t nupreds/runcodes-api:local .
sudo docker build -f Dockerfile.admin.prod \
  -t "nupreds/runcodes-integration-admin:${REV}" \
  -t nupreds/runcodes-integration-admin:local .
```

As imagens da versão anterior devem continuar disponíveis localmente ou em um registro interno confiável. Para rollback, ajuste temporariamente os `image:` do Compose para tags imutáveis anteriores; não presuma que `:local` ainda referencia a versão antiga.

### 8.4 Verificar migrações e atualizar serviços

Conferir os planos de migração de API e painel usando as variáveis de cada serviço. Executar migrações **uma vez**, coordenadamente, após backup e ensaio. A atualização de código é feita somente no serviço afetado:

```bash
cd /opt/runcodes-api
sudo docker compose -f docker-compose.prod.yml up -d --no-build --no-deps
sudo docker compose -f docker-compose.admin.prod.yml up -d --no-build --no-deps
```

A execução de **ambos** os comandos é necessária apenas quando ambos os serviços mudaram. `up -d` usa a imagem referenciada no Compose; para garantir nova imagem, confirme a tag e o identificador de imagem do contêiner após a implantação. Um mero build de `:local` pode não substituir um contêiner sem recriação; avalie `--force-recreate` **no serviço afetado**, durante a janela aprovada, mantendo `--no-deps`.

**Rollback de aplicativo:** redeploy da imagem anterior somente se o banco permanecer compatível. **Rollback de esquema:** não reverta migrações ou restaure banco automaticamente; mudanças de esquema/dados podem ser irreversíveis ou incompatíveis. Faça plano específico, compare o estado atual e consulte os responsáveis. Restaurar backup de banco implica **perda de alterações posteriores**, inclusive no portal legado.

## 9. Backup e recuperação

### 9.1 O que precisa ser protegido

- **PostgreSQL `runcodes`**: dados do portal, API, autenticação do painel, histórico de migrações.
- **Armazenamento SeaweedFS/S3 e volumes associados**: anexos e objetos; um dump SQL sozinho **não** restaura objetos.
- **Arquivos de configuração e segredos**, guardados em cofre ou backup criptografado com controle de acesso (não em Git).
- **Compose, configurações Apache, certificados/terminação TLS** se a administração estiver sob controle local; rotas/DNS e configuração da borda institucional.
- **Registro de versão:** commit Git, tags/digests das imagens, versões do Docker e do PostgreSQL, data/hora e identificação do responsável.

Recomendação: cópias automáticas, cifradas e externas ao próprio `srv-sys`, retenção definida pela instituição, monitoramento de falhas e testes periódicos de restauração. Definir RPO/RTO com os responsáveis; não declarar metas sem acordo.

### 9.2 Dump do banco (lógico, formato custom)

A coleta abaixo usa `pg_dump -Fc` **dentro** do contêiner PostgreSQL. Use `set -o pipefail` para que falhas de `pg_dump` não passem despercebidas. Atenção a permissões e espaço livre:

```bash
sudo install -d -m 0700 /opt/runcodes/backups/integration-admin
BACKUP="/opt/runcodes/backups/integration-admin/runcodes-$(date +%Y%m%d-%H%M%S).dump"
set -o pipefail
sudo docker exec runcodes-database \
  pg_dump -U runcodes -d runcodes -Fc \
  | sudo tee "$BACKUP" >/dev/null
printf 'Backup criado em: %s\n' "$BACKUP"
sudo test -s "$BACKUP"
sudo docker exec -i runcodes-database pg_restore -l < "$BACKUP" >/dev/null
sudo sha256sum "$BACKUP"
```

`pg_restore -l` valida que o catálogo pode ser lido, **mas não demonstra recuperação integral**. Guardar checksum no inventário e copiar backup para armazenamento externo seguro. O dump captura um snapshot consistente do PostgreSQL, mas **não é snapshot sincronizado do SeaweedFS**; planeje coordenação de objetos e banco para recuperação consistente de anexos.

### 9.3 Teste de restauração isolada (obrigatório antes de mudanças críticas)

A operação a seguir usa um **contêiner descartável independente**, em rede separada, para evitar sobrescrever produção. Não há porta publicada no host. As credenciais do banco isolado são temporárias e exclusivas desse teste, armazenadas no arquivo de ambiente protegido que **não será versionado**. Execute em diretório apropriado e não reutilize a senha de produção.

Exemplo de preparação (a versão do PostgreSQL deve corresponder à versão de origem ou ser compatível; na instalação observada, PostgreSQL **12.22**):

```bash
sudo docker network create nupreds-restore-test
# Preparar manualmente arquivo temporário protegido, por exemplo:
# /opt/runcodes-api/.env.pgtest com POSTGRES_USER, POSTGRES_PASSWORD,
# POSTGRES_DB=runcodes_restore (todos exclusivos do teste).
sudo chmod 600 /opt/runcodes-api/.env.pgtest
sudo docker run -d --name nupreds-postgres-restore \
  --network nupreds-restore-test \
  --env-file /opt/runcodes-api/.env.pgtest \
  postgres:12
```

Aguarde a inicialização e confirme conexão. Copie o dump **para o contêiner de teste**, não para `runcodes-database`. Um exemplo, assumindo que o arquivo `.env.pgtest` define `POSTGRES_USER` e `POSTGRES_DB`:

```bash
sudo docker cp "$BACKUP" nupreds-postgres-restore:/tmp/restore.dump
sudo docker exec nupreds-postgres-restore sh -ec '
  pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" &&
  pg_restore --verbose --exit-on-error --no-owner --no-privileges \
    -U "$POSTGRES_USER" -d "$POSTGRES_DB" /tmp/restore.dump
'
```

O destino precisa ser **banco vazio e recém-criado**. Se houver falha, capture os erros e **não faça retry sobre banco parcialmente restaurado**: recrie o ambiente isolado. Após restaurar, compare tabelas e contagens de referência com dados **capturados no momento do backup**, confira migrações e execute consultas de integridade e testes da aplicação conectada a esse clone. Não use contagens antigas como critério exclusivo de sucesso.

**Descarte do ensaio, somente após conferir os nomes dos recursos:**

```bash
sudo docker rm -f nupreds-postgres-restore
sudo docker network rm nupreds-restore-test
# Eliminar o arquivo .env.pgtest apenas se não for necessário a outros testes.
```

**Nunca** aponte o aplicativo em produção para o banco de teste ou o restore para `runcodes-database`.

### 9.4 Recuperação real de incidente

1. Declarar incidente e comunicar a equipe; determinar perda/corrupção, RPO/RTO, integridade dos objetos e sistemas impactados.
2. Suspender **escritas** nos serviços afetados, evitando novos dados durante a recuperação; preservar evidências e cópia do estado atual.
3. Selecionar conjunto consistente de backups de **banco, objetos e configuração**; validar checksum, catálogo e teste de restauração.
4. Restaurar primeiramente em ambiente isolado e executar validações de integridade, migrações e aplicativo.
5. Decidir em conjunto com responsáveis a janela de corte e se haverá perda dos dados após o backup. Documentar aprovação.
6. Só então restaurar no destino de produção, com plano de execução específico para o incidente e backups dos estados anteriores. **Não há comando genérico seguro para sobrescrever o PostgreSQL compartilhado**; evitar instruções destrutivas automáticas no runbook.
7. Restabelecer serviços gradualmente; validar portal, API, painel, compilador e objetos; registrar incidente e lições aprendidas.

### 9.5 Backup do Apache e configuração

```bash
sudo apache2ctl configtest
sudo cp -a /etc/apache2/sites-available/default-ssl.conf \
  /etc/apache2/sites-available/default-ssl.conf.bkp-$(date +%Y%m%d-%H%M%S)
```

Arquivar junto ao inventário a configuração **ativa** e as dependências de certificados/proxy de borda, em local protegido. Não salve chaves privadas TLS em repositórios Git.

## 10. Checklist de validação pós-instalação ou atualização

**Infraestrutura e disponibilidade**

```bash
sudo docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
sudo docker logs --tail 80 runcodes-api
sudo docker logs --tail 80 runcodes-integration-admin
sudo apache2ctl configtest
curl -fsS -H 'Accept: application/json' \
  http://127.0.0.1:8000/api/v1/health/
curl -I http://127.0.0.1:18082/login/
curl -I http://127.0.0.1:18082/static/style.css
```

**Banco:** conferir com consultas somente leitura a presença de `auth_user`, `django_session`, `django_migrations`, `api_clients`, `users`, `exercises`, `integration_teacher_credentials` e as migrações esperadas. Consultas já utilizadas na implantação:

```bash
sudo docker exec runcodes-database psql -U runcodes -d runcodes -c \
  "SELECT (SELECT COUNT(*) FROM users) AS usuarios_runcodes,
          (SELECT COUNT(*) FROM exercises) AS exercicios,
          (SELECT COUNT(*) FROM api_clients) AS clientes_api;"

sudo docker exec runcodes-database psql -U runcodes -d runcodes -c \
  "SELECT table_name FROM information_schema.tables
    WHERE table_schema='public'
      AND (table_name LIKE 'auth\_%' ESCAPE '\' OR table_name LIKE 'django\_%' ESCAPE '\')
    ORDER BY table_name;"
```

**Fluxos funcionais a testar com credenciais temporárias e autorização:**

- HTTPS institucional: redirecionamento, certificados, cabeçalhos, caminhos públicos e arquivos estáticos.
- Conta administrativa dedicada: login, sessão, logout, CSRF em POST, bloqueio quando desautenticado, bloqueio por rede/origem não autorizada.
- Gestão de credenciais: criar, validar escopo, expiração, revogar, garantir não exposição de token em log e verificar permissões.
- API: `/health/`, resposta JSON, requisições sem chave rejeitadas, chave válida com permissões corretas.
- Fluxo de integração autorizado: consulta/criação de atividades, envio de código, estado da submissão, execução do compilador, retorno do resultado, anexos via S3.
- Regressão do portal legado: login do run.codes, listagens, atividades e submissões originais.
- Observabilidade: ausência de erros 5xx relevantes nos logs, latência aceitável, espaço em disco e consumo de memória.

Registrar data, operador, commit/tag, backup escolhido, resultados e anomalias. **Não publicar saídas que contenham cookies ou chaves.**

## 11. Diagnóstico de problemas comuns

| Sintoma | Verificação / ação segura |
|---|---|
| `502/503` no Apache | `docker ps`, logs do contêiner, portas loopback, `ProxyPass` e ordem das regras; `apache2ctl configtest`. |
| `404` em `/runcodes/admin-integracoes/login/` | Confirmar que Apache **remove** prefixo; internamente o Gunicorn atende `/login/`, enquanto `FORCE_SCRIPT_NAME` gera URLs públicas. |
| CSS ou logos ausentes | Confirmar `collectstatic`, WhiteNoise, `STATIC_URL`, arquivos existentes e URLs nos templates; rebuild da imagem após corrigir. |
| Login retorna `403` | Verificar CSRF cookie, `Origin`/`Referer` HTTPS, `CSRF_TRUSTED_ORIGINS`, prefixo dos cookies e proxy; **não desabilitar CSRF**. |
| Logout `404` em teste Django | `reverse('logout')` incorpora prefixo público; `django.test.Client` diretamente na aplicação usa `/logout/` interno. |
| `DisallowedHost` | Ajustar allowlist ao hostname real; não utilizar wildcard indiscriminado. |
| Erros `relation does not exist` | Conferir host/banco/schema e migrações, especialmente tabela legada `integration_teacher_credentials`; não executar `migrate` às cegas. |
| API em HTML/erro no navegador | Verificar renderizador JSON, headers `Accept`, logs e versão de imagem. |
| Erros Seaweed/S3 | Conferir contêiner, alias `seaweed`, endpoint, bucket, credenciais e disponibilidade real da API S3; não logar segredo. |
| Submissões presas | Investigar compilador, fila/Redis, mensagens, limites e conectividade; não apagar dados de fila sem análise. |
| `docker compose` mostra config indevida | Usar `config --quiet` e comparar nomes de redes, env_file e portas; **não compartilhar** configuração expandida contendo senhas. |

## 12. Segurança e pendências de aceite

1. **Restrição administrativa externa:** verificar o efeito real de `Require local` com o proxy de borda e instituir política de VPN/allowlist/SSO por origem confiável. O sucesso do teste via `127.0.0.1` não prova bloqueio externo.
2. **Segredos:** remover senhas/defaults de desenvolvimento dos caminhos de produção, revisar `.env` e histórico Git/imagens antigas. Rotacionar credenciais potencialmente expostas; coordenar rotação de DB/S3/chaves da API para evitar indisponibilidade.
3. **Privilégios:** usuário Docker não-root sempre que aplicável; acesso mínimo ao banco e ao painel; revisar atribuição de superusuários Django.
4. **TLS/CSRF:** validar terminação HTTPS real, `Origin`/`Referer`, cookies `Secure`, `HttpOnly`, `SameSite` e escopo de caminhos. Não confiar em `X-Forwarded-*` de fontes arbitrárias.
5. **Dependências e versões:** avaliar atualizações de segurança de Python, Django, PostgreSQL, Gunicorn e imagens base. PostgreSQL 12 está fora do suporte upstream; planejar atualização compatível com o portal legado e ensaio de recuperação.
6. **Backups:** implementar cópias externas criptografadas, teste de restauração agendado, retenção e monitoramento, incluindo SeaweedFS.
7. **Validação funcional:** executar teste ponta a ponta de submissão/compilação/S3 e confirmar acessos por papéis e revogação de credenciais.
8. **Auditoria:** logs acessíveis apenas a mantenedores, rotação de logs, alertas e histórico de alterações.

## 13. Registro de manutenção (modelo)

| Campo | Preenchimento |
|---|---|
| Data/hora e responsável | — |
| Chamado / motivo | — |
| Commit Git antes/depois | — |
| Digest/tag da API antes/depois | — |
| Digest/tag do painel antes/depois | — |
| Banco/schema afetados | — |
| Caminho e checksum do backup verificado | — |
| Teste de restauração isolada (resultado) | — |
| Migrações planejadas/aplicadas | — |
| Regras Apache alteradas | — |
| Testes portal / API / painel / submissão | — |
| Incidentes, rollback e aprovações | — |

## 14. Contatos e responsabilidade

Preencher em inventário interno (não público): administradores do Ubuntu/Docker, responsáveis pelo run.codes legado, responsáveis pela API/painel, equipe de rede e TLS institucional, responsáveis pelo banco/S3 e pelo plano de continuidade. Nunca registrar dados pessoais desnecessários ou senhas neste documento.

---

**Critério de encerramento de implantação:** código e imagens identificados; backup e restauração testados; esquema conferido; API, painel e portal operacionais; fluxo real de submissão testado; proteção administrativa validada **de fora**; credenciais revisadas; plano de recuperação e responsáveis formalizados. A instalação atual atingiu os itens de infraestrutura descritos no § 1, mas os testes funcionais e algumas verificações de segurança ainda dependem de aceite operacional.
