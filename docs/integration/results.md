# Consulta de resultados

Depois de criar uma submissao, consulte:

```http
GET /api/v1/submissions/{external_id}/
```

## Resposta enquanto processa

Logo apos o envio, a submissao pode estar em fila:

```json
{
  "external_id": "platform:submission:1",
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

## Resposta final

Quando o processamento termina:

```json
{
  "external_id": "platform:submission:1",
  "result": {
    "status": 5,
    "corrects": 1,
    "score": "10.00",
    "compiled": true,
    "compiled_message": null,
    "compiled_error": "",
    "cases": [
      {
        "test_case_id": "platform:test-case:sum-1:1",
        "status": 1,
        "status_message": null,
        "cpu_time": "0.0100",
        "memory_used": 0,
        "error": ""
      }
    ]
  }
}
```

## Estrategia de polling

Recomendacao inicial:

1. Consulte imediatamente apos criar a submissao.
2. Se o status nao for final, aguarde 2 segundos.
3. Consulte novamente.
4. Repita por um limite controlado pela sua plataforma.

## Status final

Considere como final principalmente:

| Status | Significado |
| --- | --- |
| `5` | Processamento concluido |
| `6` | Erro |
| `7` | Aguardando feedback manual |
| `9` | Erro de servidor |

Os demais status podem indicar fila, compilacao, inicializacao ou execucao.

## O que salvar na sua plataforma

Salve pelo menos:

- `submission.external_id`;
- `result.status`;
- `result.score`;
- `result.compiled`;
- `result.compiled_error`;
- `result.cases`.

Isso permite exibir nota, diagnostico de compilacao e detalhes por caso de teste.
