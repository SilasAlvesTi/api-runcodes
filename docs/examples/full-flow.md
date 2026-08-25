# Fluxo completo

Este exemplo usa `curl` e pode ser executado contra o ambiente local.

## Variaveis

```sh
BASE_URL=http://localhost:8000/api/v1
API_KEY=dev-api-key
```

## Health

```sh
curl "$BASE_URL/health/"
```

## Storage

```sh
curl -X POST "$BASE_URL/system/storage/setup/" \
  -H "X-API-Key: $API_KEY"
```

## Linguagens

```sh
curl "$BASE_URL/languages/" \
  -H "X-API-Key: $API_KEY"
```

## Professor

```sh
curl -X POST "$BASE_URL/participants/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "platform:user:teacher-1",
    "display_name": "Professor Demo",
    "role": "teacher"
  }'
```

## Aluno

```sh
curl -X POST "$BASE_URL/participants/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "platform:user:student-1",
    "display_name": "Aluno Demo",
    "role": "student"
  }'
```

## Atividade

```sh
curl -X POST "$BASE_URL/activities/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "platform:activity:sum-1",
    "title": "Soma de dois numeros",
    "description": "Leia dois inteiros e imprima a soma.",
    "language": "python3",
    "starts_at": "2026-08-23T00:00:00-03:00",
    "ends_at": "2026-12-31T23:59:59-03:00",
    "creator_id": "platform:user:teacher-1"
  }'
```

## Caso de teste

```sh
curl -X POST "$BASE_URL/activities/platform:activity:sum-1/test-cases/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "platform:test-case:sum-1:1",
    "input": "2 3\n",
    "expected_output": "5\n",
    "timeout_seconds": 5,
    "show_input": true,
    "show_expected_output": true,
    "show_user_output": true
  }'
```

## Submissao

```sh
curl -X POST "$BASE_URL/submissions/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "platform:submission:sum-1:student-1:attempt-1",
    "activity_id": "platform:activity:sum-1",
    "participant_id": "platform:user:student-1",
    "filename": "main.py",
    "source_code": "a, b = map(int, input().split())\nprint(a + b)\n"
  }'
```

## Resultado

```sh
curl "$BASE_URL/submissions/platform:submission:sum-1:student-1:attempt-1/" \
  -H "X-API-Key: $API_KEY"
```

Consulte novamente ate `result.status` indicar um estado final.
