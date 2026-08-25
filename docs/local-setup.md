# Ambiente local

Use esta pagina quando quiser testar a integracao em uma maquina de desenvolvimento.

## Requisitos

- Docker;
- Docker Compose;
- curl ou uma extensao como REST Client;
- Python somente se voce quiser rodar este site de documentacao localmente.

## Subir a API e dependencias

Na pasta `api`:

```sh
docker compose up --build
```

Servicos iniciados:

| Servico | URL local | Funcao |
| --- | --- | --- |
| API | `http://localhost:8000/api/v1` | Contrato HTTP publico |
| SeaweedFS | `http://localhost:8333` | Storage S3-compatible local |
| PostgreSQL | interno no Docker Compose | Banco usado pela API e pelo engine |
| compiler-engine | interno no Docker Compose | Correcao das submissoes |

## Verificar a API

```sh
curl http://localhost:8000/api/v1/health/
```

## Preparar buckets

Execute uma vez antes de criar casos de teste e submissoes:

```sh
curl -X POST http://localhost:8000/api/v1/system/storage/setup/ \
  -H "X-API-Key: dev-api-key"
```

## Rodar esta documentacao

Instale as dependencias da documentacao:

```sh
pip install -r docs/requirements.txt
```

Suba o MkDocs em uma porta diferente da API:

```sh
mkdocs serve -a 127.0.0.1:8001
```

Acesse:

```text
http://127.0.0.1:8001/
```

## Variaveis relevantes

| Variavel | Padrao local | Uso |
| --- | --- | --- |
| `RUNCODES_DB_HOST` | `database` | Host do banco |
| `RUNCODES_DB_PORT` | `5432` | Porta do banco |
| `RUNCODES_DB_USERNAME` | `runcodes` | Usuario do banco |
| `RUNCODES_DB_PASSWORD` | `asdasd33` | Senha do banco |
| `RUNCODES_DB_DATABASE` | `runcodes` | Nome do banco |
| `RUNCODES_S3_ENDPOINT` | `http://seaweed:8333` | Endpoint S3-compatible |
| `RUNCODES_S3_BUCKET_PREFIX` | `runcodes` | Prefixo dos buckets |
| `RUNCODES_RATE_LIMIT_CLIENT` | `120/min` | Limite geral por cliente |
| `RUNCODES_RATE_LIMIT_SUBMISSIONS` | `20/min` | Limite de criacao de submissoes por cliente |

## Cliente local padrao

A migration da API cria um cliente local:

```text
Name: Local development
API key: dev-api-key
```

Para criar outro cliente:

```sh
docker compose exec api python manage.py create_api_client --name "Outra plataforma"
```

## Logs uteis

Logs da API:

```sh
docker compose logs -f api
```

Logs do engine:

```sh
docker compose logs -f rcc
```

Se a submissao ficar parada em fila, os logs do `rcc` sao o primeiro lugar a verificar.
