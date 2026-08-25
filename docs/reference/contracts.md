# Contratos

## GET /health/

### Resposta 200

```json
{
  "status": "ok",
  "service": "runcodes-evaluation-api",
  "version": "v1"
}
```

## POST /system/storage/setup/

Cria ou valida os buckets usados pelo storage local.

### Resposta 200

```json
{
  "status": "ok",
  "message": "Local storage buckets checked."
}
```

## GET /languages/

Lista linguagens disponiveis no banco legado em `allowed_files`.

### Resposta 200

```json
[
  {
    "id": "py",
    "name": "Python 3",
    "extension": "py",
    "compilable": true
  }
]
```

## POST /participants/

Cria um participante. A criacao e idempotente por `external_id`.

### Request

| Campo | Tipo | Obrigatorio | Observacao |
| --- | --- | --- | --- |
| `external_id` | string | Sim | ID estavel no sistema consumidor |
| `display_name` | string | Sim | Nome para exibicao |
| `role` | string | Sim | `teacher` ou `student` |

```json
{
  "external_id": "aluno-demo",
  "display_name": "Aluno Demo",
  "role": "student"
}
```

### Resposta 201

```json
{
  "external_id": "aluno-demo",
  "display_name": "Aluno Demo",
  "role": "student",
  "created_at": "2026-08-25T10:00:00"
}
```

## GET /participants/{external_id}/

### Resposta 200

```json
{
  "external_id": "aluno-demo",
  "display_name": "Aluno Demo",
  "role": "student",
  "created_at": "2026-08-25T10:00:00"
}
```

## POST /activities/

Cria uma atividade avaliavel. A criacao e idempotente por `external_id`.

### Request

| Campo | Tipo | Obrigatorio | Observacao |
| --- | --- | --- | --- |
| `external_id` | string | Sim | ID estavel no sistema consumidor |
| `title` | string | Sim | Titulo da atividade |
| `description` | string | Nao | Descricao da atividade |
| `language` | string | Sim | Linguagem publica, como `python3`, `c`, `cpp` |
| `starts_at` | datetime | Sim | Data/hora de abertura |
| `ends_at` | datetime | Sim | Data/hora de encerramento |
| `creator_id` | string | Sim | `external_id` de um participante professor |

```json
{
  "external_id": "atividade-soma-demo",
  "title": "Soma de dois numeros",
  "description": "Leia dois inteiros e imprima a soma.",
  "language": "python3",
  "starts_at": "2026-08-23T00:00:00-03:00",
  "ends_at": "2026-12-31T23:59:59-03:00",
  "creator_id": "professor-demo"
}
```

### Resposta 201

```json
{
  "external_id": "atividade-soma-demo",
  "title": "Soma de dois numeros",
  "description": "Leia dois inteiros e imprima a soma.",
  "language": "python3",
  "starts_at": "2026-08-23T00:00:00",
  "ends_at": "2026-12-31T23:59:59",
  "creator_id": "professor-demo",
  "created_at": "2026-08-25T10:00:00"
}
```

## GET /activities/{external_id}/

### Resposta 200

```json
{
  "external_id": "atividade-soma-demo",
  "title": "Soma de dois numeros",
  "description": "Leia dois inteiros e imprima a soma.",
  "language": "python3",
  "starts_at": "2026-08-23T00:00:00",
  "ends_at": "2026-12-31T23:59:59",
  "creator_id": "professor-demo",
  "created_at": "2026-08-25T10:00:00"
}
```

## POST /activities/{activity_id}/test-cases/

Cria um caso de teste dentro de uma atividade. A criacao e idempotente por `external_id` dentro da atividade.

### Request

| Campo | Tipo | Obrigatorio | Padrao | Observacao |
| --- | --- | --- | --- | --- |
| `external_id` | string | Sim | - | ID estavel do caso |
| `input` | string | Nao | `""` | Entrada enviada ao programa |
| `expected_output` | string | Nao | `""` | Saida esperada |
| `timeout_seconds` | integer | Nao | `5` | Tempo maximo de CPU |
| `show_input` | boolean | Nao | `false` | Mostra entrada ao aluno |
| `show_expected_output` | boolean | Nao | `false` | Mostra saida esperada ao aluno |
| `show_user_output` | boolean | Nao | `false` | Mostra saida do aluno |

```json
{
  "external_id": "caso-soma-1",
  "input": "2 3\n",
  "expected_output": "5\n",
  "timeout_seconds": 5,
  "show_input": true,
  "show_expected_output": true,
  "show_user_output": true
}
```

### Resposta 201

```json
{
  "external_id": "caso-soma-1",
  "activity_id": "atividade-soma-demo",
  "created_at": "2026-08-25T10:00:00"
}
```

## POST /submissions/

Cria uma submissao e coloca o processamento na fila. A criacao e idempotente por `external_id`.

### Request JSON com source_code

| Campo | Tipo | Obrigatorio | Observacao |
| --- | --- | --- | --- |
| `external_id` | string | Sim | ID estavel da submissao |
| `activity_id` | string | Sim | `external_id` da atividade |
| `participant_id` | string | Sim | `external_id` do aluno |
| `filename` | string | Sim | Obrigatorio quando usa `source_code` |
| `source_code` | string | Sim | Codigo-fonte |

```json
{
  "external_id": "submissao-soma-1",
  "activity_id": "atividade-soma-demo",
  "participant_id": "aluno-demo",
  "filename": "main.py",
  "source_code": "a, b = map(int, input().split())\nprint(a + b)\n"
}
```

### Request multipart com arquivo

```sh
curl -X POST http://localhost:8000/api/v1/submissions/ \
  -H "X-API-Key: dev-api-key" \
  -F "external_id=submissao-soma-1" \
  -F "activity_id=atividade-soma-demo" \
  -F "participant_id=aluno-demo" \
  -F "file=@main.py"
```

### Resposta 201

```json
{
  "external_id": "submissao-soma-1",
  "activity_id": "atividade-soma-demo",
  "participant_id": "aluno-demo",
  "filename": "main.py",
  "created_at": "2026-08-25T10:00:00",
  "result": {
    "status": 0,
    "corrects": 0,
    "score": "0.00",
    "compiled": null,
    "compiled_message": null,
    "compiled_error": "",
    "cases": []
  }
}
```

## GET /submissions/{external_id}/

Consulta a submissao e o resultado gravado pelo `compiler-engine`.

### Resposta 200

```json
{
  "external_id": "submissao-soma-1",
  "activity_id": "atividade-soma-demo",
  "participant_id": "aluno-demo",
  "filename": "main.py",
  "created_at": "2026-08-25T10:00:00",
  "result": {
    "status": 5,
    "corrects": 1,
    "score": "10.00",
    "compiled": true,
    "compiled_message": null,
    "compiled_error": "",
    "cases": [
      {
        "test_case_id": "caso-soma-1",
        "status": 1,
        "status_message": null,
        "cpu_time": "0.0100",
        "memory_used": 0,
        "error": ""
      }
    ]
  }
}
