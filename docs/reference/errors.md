# Erros e status

## Erros HTTP comuns

| Status | Quando acontece |
| --- | --- |
| `400` | Payload invalido ou regra de validacao nao atendida |
| `403` | API key ausente ou invalida |
| `404` | Recurso nao encontrado |
| `429` | Rate limit excedido |
| `500` | Falha inesperada na API ou dependencia local |

## Exemplos de erro 400

Atividade com `creator_id` inexistente:

```json
{
  "creator_id": [
    "Participant not found."
  ]
}
```

Linguagem nao suportada:

```json
{
  "language": [
    "Unsupported language."
  ]
}
```

Submissao sem codigo ou arquivo:

```json
{
  "source_code": [
    "Provide source_code or file."
  ]
}
```

Arquivo com extensao nao permitida para a atividade:

```json
{
  "filename": [
    "File extension is not allowed for this activity."
  ]
}
```

## Exemplo de erro 429

Quando o cliente excede o limite de requisicoes:

```json
{
  "detail": "Rate limit exceeded.",
  "retry_after_seconds": 30
}
```

A resposta tambem pode incluir o header:

```text
Retry-After: 30
```

## Status da submissao

Os valores abaixo refletem os status legados do `commit` usados pelo `compiler-engine`.

| Valor | Nome interno | Significado |
| --- | --- | --- |
| `0` | `IN_QUEUE` | Na fila |
| `1` | `COMPILING` | Compilando |
| `2` | `COMPILED` | Compilado |
| `3` | `RUNNING` | Executando |
| `4` | `UNCOMPLETED` | Incompleto |
| `5` | `COMPLETED` | Finalizado |
| `6` | `ERROR` | Erro |
| `7` | `WAITING_MANUAL_FEEDBACK` | Aguardando avaliacao manual |
| `8` | `PLAGIARISM` | Marcado como plagio |
| `9` | `SERVER_ERROR` | Erro de servidor |
| `10` | `RUNNING_ALT` | Execucao alternativa |
| `11` | `INITIALIZING` | Inicializando |

## Status por caso

O campo `result.cases[].status` vem diretamente do resultado salvo pelo `compiler-engine`.

No MVP, a API apenas traduz o `exercise_case_id` interno para o `test_case_id` publico quando existe mapeamento em `api_test_cases`.
