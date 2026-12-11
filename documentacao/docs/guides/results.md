# Resultados e código enviado

## Acompanhar a correção

A correção é assíncrona. Depois do `201` de `POST /submissions/`, consulte a submissão até que `result.status` seja final:

```http
GET /submissions/fctool:submission:98765/
X-API-Key: <chave-da-plataforma>
```

```json
{
  "external_id": "fctool:submission:98765",
  "activity_id": "fctool:activity:42",
  "participant_id": "fctool:student:20261234",
  "filename": "soma.py",
  "created_at": "2026-10-02T14:10:00-03:00",
  "result": {
    "status": 5,
    "corrects": 1,
    "score": 10.0,
    "compiled": true,
    "compiled_message": "",
    "compiled_error": "",
    "cases": [
      {
        "test_case_id": "fctool:case:42:1",
        "status": 1,
        "status_message": "",
        "cpu_time": "0.0040",
        "memory_used": 1024,
        "error": "",
        "show_user_output": true,
        "user_output": "5\n",
        "user_output_available": true
      }
    ]
  }
}
```

!!! tip "Intervalo de consulta"
    Consulte a cada poucos segundos, aumentando o intervalo progressivamente (por exemplo 2 s, 4 s, 8 s, até 30 s). As consultas contam no limite geral da plataforma (padrão `120/min`).

### Estados (`result.status`)

| Código | Estado | Final? | O que a plataforma deve fazer |
| ---: | --- | :---: | --- |
| `0` | Na fila | não | Continuar consultando. |
| `11` | Inicializando | não | Continuar consultando. |
| `1` | Compilando | não | Continuar consultando. |
| `2` | Compilado | não | Continuar consultando. |
| `3`, `10` | Executando | não | Continuar consultando. |
| `5` | Concluído, todos os casos corretos | sim | Exibir a nota e os casos. |
| `4` | Concluído, algum caso incorreto | sim | Exibir a nota parcial e os casos. |
| `6` | Erro (por exemplo, de compilação) | sim | Exibir `compiled_error`/`compiled_message`. A nota é zero. |
| `7` | Aguardando avaliação manual | sim | Não há nota automática. Não ocorre em atividades `compilable` criadas pela API. |
| `8` | Marcado como plágio | sim | Seguir a política da plataforma. |
| `9` | Erro de servidor | sim | Permitir nova tentativa (novo `external_id`) ou acionar o suporte. |

### Campos de `result`

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `status` | inteiro | Estado da correção (tabela acima). |
| `corrects` | inteiro | Quantidade de casos corretos. Vale `0` até a execução. |
| `score` | número | Nota de 0 a 10. O `0.0` inicial **não** é nota final: só confie nele em estado final. |
| `compiled` | booleano ou `null` | Se o código compilou. Vale `null` antes da compilação. |
| `compiled_message` | string ou `null` | Saída do compilador, quando houver. |
| `compiled_error` | string | Erro de compilação, quando houver. |
| `cases` | array | Resultado por caso de teste. Fica vazio até a execução. |

### Campos de `cases[]`

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `test_case_id` | string | `external_id` do caso de teste. Um caso criado direto no portal aparece com o ID interno do Run.codes. |
| `status` | inteiro | `0` incorreto, `1` correto, `2` saída malformada. |
| `status_message` | string ou `null` | Mensagem do motor para o caso. |
| `cpu_time` | string decimal | Tempo de CPU em segundos, com 4 casas (`"0.0040"`). |
| `memory_used` | inteiro | Memória usada, como informada pelo motor. |
| `error` | string | Erro de execução do caso, quando houver. |
| `show_user_output` | booleano | Se a saída produzida pode ser exibida ao aluno. |
| `user_output` | string ou `null` | Saída produzida pelo aluno quando autorizada e recuperada do armazenamento; caso contrário, `null`. |
| `user_output_available` | booleano | `true` quando a saída foi autorizada e recuperada, inclusive quando é uma string vazia. `false` indica caso oculto, arquivo ausente ou armazenamento temporariamente indisponível. |

Ao mostrar resultados ao aluno, respeite as opções `show_input`, `show_expected_output` e `show_user_output` definidas em cada caso de teste.

As saídas produzidas são recuperadas do arquivo ZIP da submissão no armazenamento do Run.codes. A API lê no máximo 50 MiB por ZIP e 2 MiB por saída individual, sem extrair arquivos para o disco. Durante a execução, antes de o ZIP existir, ou quando o arquivo estiver indisponível, os demais dados do resultado continuam sendo retornados e `user_output_available` fica `false`.

## Histórico de um aluno na atividade

```http
GET /activities/fctool:activity:42/submissions/?participant_id=fctool:student:20261234
```

```json
{
  "activity_id": "fctool:activity:42",
  "participant_id": "fctool:student:20261234",
  "count": 1,
  "submissions": [
    {
      "external_id": "fctool:submission:98765",
      "activity_id": "fctool:activity:42",
      "participant_id": "fctool:student:20261234",
      "filename": "soma.py",
      "created_at": "2026-10-02T14:10:00-03:00",
      "result": {"status": 5, "corrects": 1, "score": 10.0, "...": "..."}
    }
  ]
}
```

As submissões vêm da mais recente para a mais antiga, no mesmo formato de `GET /submissions/{submission_id}/`. Sem `participant_id`, a API responde `400`. Um aluno que nunca entregou devolve `count: 0`.

## Exibir o código enviado

`GET /submissions/{submission_id}/source/` devolve o conteúdo textual do envio em JSON, pronto para um visualizador de código:

```http
GET /submissions/fctool:submission:98765/source/
```

```json
{
  "external_id": "fctool:submission:98765",
  "filename": "soma.py",
  "files": [
    {"path": "soma.py", "content": "a, b = map(int, input().split())\nprint(a + b)\n"}
  ],
  "omitted_files": []
}
```

Para um `.zip`, cada arquivo de texto interno vira um item de `files` com seu caminho relativo (`src/main.c`). Imagens, binários, arquivos com caminho inseguro (absoluto ou com `..`) e arquivos que não podem ser lidos como texto aparecem apenas pelo nome em `omitted_files`. Diretórios são ignorados.

O texto é lido como UTF-8 (com ou sem BOM) ou, se isso falhar, como Latin-1.

!!! danger "Exiba como texto"
    `content` é texto enviado pelo aluno. Renderize-o como texto puro (por exemplo, em `<pre>` ou num editor de código), nunca como HTML.

Limites da pré-visualização:

| Limite | Valor | Resposta se excedido |
| --- | --- | --- |
| Tamanho do arquivo original | 1.000.000 bytes | `413` |
| Conteúdo descompactado lido de um ZIP | 2.000.000 bytes | `413` |
| Entradas em um ZIP (incluindo diretórios) | 50 | `413` |
| ZIP corrompido ou com compressão não suportada | — | `400` |
| Arquivo único que não é texto | — | `415` |

## Baixar o arquivo original

`GET /submissions/{submission_id}/file/` devolve exatamente os bytes enviados pelo aluno, sem JSON:

```sh
curl -OJ "$BASE_URL/submissions/fctool:submission:98765/file/" -H "X-API-Key: $API_KEY"
```

- Arquivos reconhecidos como texto (`.py`, `.c`, `.txt` etc.) são servidos como `text/plain; charset=utf-8`, com `Content-Disposition: inline`.
- Os demais (por exemplo `.zip`) são servidos como `application/octet-stream`, com `Content-Disposition: attachment`.
- A resposta sempre traz `Cache-Control: private, no-store` e `X-Content-Type-Options: nosniff`.

Como as demais rotas, ela exige `X-API-Key`. Para oferecer download ao aluno ou à docente, o servidor da plataforma deve intermediar a requisição.
