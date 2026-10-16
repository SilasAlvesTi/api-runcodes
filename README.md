# Run.codes Evaluation API

API de integração para plataformas educacionais criarem exercícios em turmas reais do Run.codes, receberem arquivos de alunos e consultarem o resultado da correção automática. Este repositório contém a API Django, o painel administrativo de integrações e a documentação MkDocs. O portal Run.codes e o motor de correção são projetos separados.

> **Ambiente de desenvolvimento.** Os arquivos Compose usam credenciais de exemplo, `DEBUG=1` e, para o motor, acesso ao Docker do host. Não os publique na internet nem os use como configuração de produção.

## Pré-requisitos

- Docker com o plugin Compose (`docker compose`) e acesso para executar contêineres;
- Git, caso queira obter também o código do portal;
- portas `8000`, `8080`, `8081`, `8082` e `8333` livres, conforme os componentes que escolher executar;
- ambiente Linux para executar o `compiler-engine` com a montagem de `/var/run/docker.sock` e do diretório `exec/` prevista no Compose.

Execute os comandos a seguir na raiz deste repositório, onde está `docker-compose.yml`. As imagens do banco e do motor são baixadas de `ghcr.io`; a primeira inicialização pode demorar.

Se estiver preparando um checkout novo, mantenha o nome do diretório como `api` dentro de um workspace: o build do painel usa caminhos relativos como `../api/integration-admin`. Para obter o repositório já nesse formato, use `git clone https://github.com/SilasAlvesTi/api-runcodes.git api` a partir do workspace.

## Início rápido: API e correção automática

Para iniciar a API, o banco, o SeaweedFS e o motor de correção:

```sh
mkdir -p exec
docker compose up -d --build database seaweed api rcc
docker compose ps
curl http://localhost:8000/api/v1/health/
```

Resposta esperada:

```json
{"status":"ok","service":"runcodes-evaluation-api","version":"v1"}
```

A API fica em `http://localhost:8000/api/v1/`. O endpoint `/health/` é público; os demais exigem credenciais emitidas para uma plataforma. As migrações da API são aplicadas automaticamente quando o contêiner `api` inicia. Aguarde o SeaweedFS concluir a inicialização antes de enviar arquivos: um contêiner marcado como `Up` pode ainda não ter a interface S3 pronta.

Para criar credenciais **apenas para desenvolvimento**, existe o comando opcional abaixo. Ele também cria uma conta de professora confirmada, mas não cria disciplina nem turma:

```sh
docker compose exec api python manage.py bootstrap_test_platform
```

O comando imprime as credenciais locais e o próximo passo. Não o use para provisionar uma integração real; nesse caso, emita os tokens pelo painel administrativo. A professora precisa estar cadastrada no portal. A turma pode ser criada pela API em uma disciplina já cadastrada, ou criada no portal e depois vinculada à API.

## Executar o portal Run.codes

Para ver as atividades no site, coloque o repositório oficial `server` como irmão deste diretório:

```text
workspace/
├── api/       # este repositório
└── server/    # https://github.com/runcodes-icmc/server
```

Se ainda não tiver o `server`, a partir da raiz deste repositório execute:

```sh
git clone https://github.com/runcodes-icmc/server.git ../server
```

Depois, suba o portal e o Redis usando o arquivo Compose adicional:

```sh
docker compose -f docker-compose.yml -f docker-compose.portal.yml up -d --build \
  database seaweed api rcc redis app caddy
```

O site fica em `http://localhost:8080`. Ele compartilha o banco e o armazenamento com a API: a professora pode criar uma turma no site e vinculá-la pela API, ou criá-la diretamente pela API; em ambos os casos, os exercícios criados pela integração aparecem no portal. As disciplinas são cadastradas pelo administrador. Consulte também o [README do portal](https://github.com/runcodes-icmc/server#readme) para suas particularidades.

## Testar pelo FCTool demonstrativo

Depois de cadastrar uma disciplina para a universidade da professora de teste, inicie a plataforma demonstrativa:

```sh
docker compose up -d --build test-platform
```

Acesse `http://localhost:8081` com `professor` / `Professor123`. Na área da professora, escolha a disciplina e use **Criar turma pela API**. A turma fica imediatamente disponível para criar atividades e também aparece no portal. O formulário **Buscar minhas turmas** continua permitindo vincular uma turma criada no site.

O Compose usa `dev-api-key` e `dev-teacher-token` apenas no ambiente local, após executar `bootstrap_test_platform`. Se emitir outros tokens pelo painel, coloque `FCTOOL_API_KEY` e `FCTOOL_TEACHER_TOKEN` em um arquivo `.env` na raiz de `api/` e reinicie `test-platform`; esse arquivo é ignorado pelo Git. O bootstrap não cria disciplinas.

## Painel administrativo e credenciais

O painel em `http://localhost:8082` cadastra plataformas, emite/renova a chave `X-API-Key` e emite a credencial `X-Teacher-Token` para uma professora já existente no Run.codes. Ele não cria a conta da professora nem a turma; a turma é criada pela API ou pelo portal. Os tokens completos são exibidos quando emitidos; guarde-os no servidor da plataforma parceira.

Para construir o painel, mantenha os logos usados pelo Dockerfile no diretório pai de `api/`:

```text
../nupreds_logohorizontal.svg
../logo-runcodes.svg
```

Depois, execute:

```sh
docker compose up -d --build integration-admin
```

No Compose local, o acesso inicial ao painel é `admin` / `Admin123!`. Essas credenciais estão definidas em `docker-compose.yml` **somente para desenvolvimento**. Troque-as, assim como os segredos e senhas do banco, em qualquer ambiente compartilhado.

## Serviços e portas

| Serviço | Porta local | Função |
| --- | ---: | --- |
| `api` | `8000` | Contrato HTTP `/api/v1/` e migrações da integração. |
| `seaweed` | `8333` | Armazenamento S3 de submissões, casos e anexos. |
| `rcc` | — | Motor assíncrono de compilação e correção. |
| `database` | — | PostgreSQL compartilhado com o legado. |
| `caddy` + `app` | `8080` | Portal Run.codes com o Compose adicional. |
| `test-platform` | `8081` | FCTool demonstrativo para criar turmas e atividades pela API. |
| `integration-admin` | `8082` | Gestão de plataformas e tokens. |

## Fluxo de integração

1. O administrador cadastra a universidade e as disciplinas; a professora já possui conta confirmada no portal.
2. O administrador cadastra a plataforma e emite os dois tokens no painel.
3. A plataforma consulta as disciplinas e cria uma turma com `X-API-Key` e `X-Teacher-Token`. Se a turma já tiver sido criada no portal, consulta e vincula a turma existente.
4. A plataforma cria a atividade usando os dois tokens; depois envia anexos e casos de teste usando apenas `X-API-Key`.
5. O aluno entrega um arquivo pela plataforma. A API cria sua conta técnica e matrícula na primeira entrega, coloca a submissão na fila e permite consultar seu resultado com `X-API-Key`.

O arquivo enviado pelo aluno é diferente de um anexo do enunciado ou de um arquivo auxiliar de compilação. Submissões para correção automática exigem uma atividade compilável com pelo menos um caso de teste. O contrato completo está na [documentação de integração](documentacao/docs/index.md); comece pelo [fluxo](documentacao/docs/workflow.md) e pela [referência de endpoints](documentacao/docs/reference/endpoints.md).

## Testes automatizados

Com o serviço `database` em execução, rode a suíte em um banco temporário:

```sh
docker compose build api
docker compose run --rm --no-deps \
  -e RUNCODES_DB_USERNAME=postgres \
  -e RUNCODES_DB_PASSWORD=secret_password \
  api python manage.py test core.tests --noinput
```

Os testes cobrem o caminho de vínculo, criação, matrícula, submissão, consulta de resultado e os contratos de anexos. Eles simulam o armazenamento externo e a conclusão assíncrona do motor: passar na suíte **não** confirma que SeaweedFS e `rcc` estejam disponíveis em uma instalação real. O banco de teste é destruído ao final; o banco de desenvolvimento não é zerado.

## Documentação local

O MkDocs usa a porta `8001` para não conflitar com a API. Com Python 3 instalado:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r documentacao/requirements.txt
mkdocs serve -f documentacao/mkdocs.yml -a 127.0.0.1:8001
```

Abra `http://localhost:8001`. Para verificar links e configuração sem iniciar o servidor, execute `mkdocs build --strict -f documentacao/mkdocs.yml` no mesmo ambiente virtual.

## Operação e problemas comuns

```sh
docker compose ps
docker compose logs -f --tail=100 api seaweed rcc
docker compose up -d --build api
docker compose down
```

O último comando para os serviços do Compose principal sem apagar os volumes. Se você iniciou também o portal, use `docker compose -f docker-compose.yml -f docker-compose.portal.yml down` para parar todos os serviços do conjunto. **Não acrescente `-v` ao `down`** se quiser preservar o banco e os arquivos armazenados.

- `500` ao enviar arquivo e erro de conexão com `seaweed:8333`: confira `docker compose ps seaweed` e aguarde a interface S3 ficar disponível; o envio falho precisa ser repetido.
- Submissão permanece na fila: confira `docker compose logs rcc`, o acesso ao Docker do host e os logs do SeaweedFS.
- `403` na API: confira a validade da chave da plataforma e, nas rotas acadêmicas, o vínculo do token da professora com essa plataforma.
