# Run.codes Evaluation API

API generica de avaliacao automatica de codigo. Ela expoe um contrato publico em `/api/v1` e usa internamente o banco legado do run.codes, SeaweedFS e o `compiler-engine`.

Os consumidores da API nao precisam conhecer conceitos internos como `offering`, `exercise`, `commit`, `allowed_file_id` ou buckets. Eles lidam com:

- participantes
- atividades
- casos de teste
- submissoes
- resultados

## Subir localmente

```sh
cd api
docker compose up --build
```

A API fica em:

```text
http://localhost:8000/api/v1/
```

O storage local e SeaweedFS com API compativel com S3:

```text
http://localhost:8333
```

## Autenticacao do MVP

Todos os endpoints, exceto `health`, exigem:

```text
X-API-Key: dev-api-key
```

No ambiente local, a migration cria um cliente padrao com essa chave.

Cada API key identifica um cliente integrador. Os `external_id` sao unicos dentro do cliente autenticado, entao plataformas diferentes podem usar o mesmo ID externo sem colisao.

O ambiente local tambem aplica rate limit por cliente:

```text
RUNCODES_RATE_LIMIT_CLIENT=120/min
RUNCODES_RATE_LIMIT_SUBMISSIONS=20/min
```

Para criar uma chave para outro cliente:

```sh
docker compose exec api python manage.py create_api_client --name "Minha plataforma"
```

## Fluxo minimo

### Health

```sh
curl http://localhost:8000/api/v1/health/
```

### Preparar storage local

```sh
curl -X POST http://localhost:8000/api/v1/system/storage/setup/ \
  -H "X-API-Key: dev-api-key"
```

### Criar participantes

```sh
curl -X POST http://localhost:8000/api/v1/participants/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key" \
  -d '{
    "external_id": "professor-demo",
    "display_name": "Professor Demo",
    "role": "teacher"
  }'
```

```sh
curl -X POST http://localhost:8000/api/v1/participants/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key" \
  -d '{
    "external_id": "aluno-demo",
    "display_name": "Aluno Demo",
    "role": "student"
  }'
```

### Criar atividade

```sh
curl -X POST http://localhost:8000/api/v1/activities/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key" \
  -d '{
    "external_id": "atividade-soma-demo",
    "title": "Soma de dois numeros",
    "description": "Leia dois inteiros e imprima a soma.",
    "language": "python3",
    "starts_at": "2026-08-23T00:00:00-03:00",
    "ends_at": "2026-12-31T23:59:59-03:00",
    "creator_id": "professor-demo"
  }'
```

### Criar caso de teste

```sh
curl -X POST http://localhost:8000/api/v1/activities/atividade-soma-demo/test-cases/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key" \
  -d '{
    "external_id": "caso-soma-1",
    "input": "2 3\n",
    "expected_output": "5\n",
    "timeout_seconds": 5
  }'
```

### Submeter codigo-fonte

```sh
curl -X POST http://localhost:8000/api/v1/submissions/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key" \
  -d '{
    "external_id": "submissao-soma-1",
    "activity_id": "atividade-soma-demo",
    "participant_id": "aluno-demo",
    "filename": "main.py",
    "source_code": "a, b = map(int, input().split())\nprint(a + b)\n"
  }'
```

### Consultar resultado

```sh
curl http://localhost:8000/api/v1/submissions/submissao-soma-1/ \
  -H "X-API-Key: dev-api-key"
```

Um resultado bem-sucedido deve trazer `score` como `10.00`, `compiled` como `true` e `status` como `5`.

## Arquivo REST Client

O arquivo [rest-client.http](rest-client.http) executa o fluxo completo do MVP em ordem.

## Documentacao

A documentacao completa em MkDocs fica em [docs](docs).

Para rodar localmente:

```sh
pip install -r docs/requirements.txt
mkdocs serve -a 127.0.0.1:8001
```

O arquivo de configuracao do site e [mkdocs.yml](mkdocs.yml).

## Contrato interno com o legado

A API cria tabelas proprias para mapear IDs externos para IDs legados:

- `api_participants`
- `api_activities`
- `api_test_cases`
- `api_submissions`
- `api_clients`

Por baixo, ela continua criando registros nas tabelas legadas que o `compiler-engine` entende:

- `users`
- `courses`
- `offerings`
- `enrollments`
- `exercises`
- `exercise_cases`
- `commits`
- `commits_exercise_cases`

O `compiler-engine` nao e chamado diretamente. Ele encontra submissao em fila pelo banco, baixa arquivos do SeaweedFS e grava os resultados no banco.
