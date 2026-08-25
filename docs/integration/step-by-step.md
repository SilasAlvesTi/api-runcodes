# Passo a passo

Este guia mostra a sequencia minima para integrar uma plataforma a API.

## 1. Configure a URL base e a chave

Ambiente local:

```text
BASE_URL=http://localhost:8000/api/v1
API_KEY=dev-api-key
```

Todas as chamadas protegidas devem enviar:

```text
X-API-Key: dev-api-key
```

## 2. Verifique se a API esta online

```sh
curl "$BASE_URL/health/"
```

Resposta esperada:

```json
{
  "status": "ok",
  "service": "runcodes-evaluation-api",
  "version": "v1"
}
```

## 3. Prepare o storage

No ambiente local, execute uma vez:

```sh
curl -X POST "$BASE_URL/system/storage/setup/" \
  -H "X-API-Key: $API_KEY"
```

## 4. Consulte as linguagens disponiveis

```sh
curl "$BASE_URL/languages/" \
  -H "X-API-Key: $API_KEY"
```

Guarde o valor que sera usado no campo `language` da atividade.

## 5. Cadastre o professor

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

## 6. Cadastre o aluno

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

## 7. Crie a atividade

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

## 8. Cadastre os casos de teste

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

Repita esse endpoint para cada caso.

## 9. Envie a submissao do aluno

```sh
curl -X POST "$BASE_URL/submissions/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "platform:submission:sum-1:student-1:1",
    "activity_id": "platform:activity:sum-1",
    "participant_id": "platform:user:student-1",
    "filename": "main.py",
    "source_code": "a, b = map(int, input().split())\nprint(a + b)\n"
  }'
```

## 10. Consulte o resultado

```sh
curl "$BASE_URL/submissions/platform:submission:sum-1:student-1:1/" \
  -H "X-API-Key: $API_KEY"
```

Se `result.status` ainda nao for final, aguarde alguns segundos e consulte novamente.

Um resultado concluido com sucesso tem normalmente:

```json
{
  "result": {
    "status": 5,
    "score": "10.00",
    "compiled": true
  }
}
```
