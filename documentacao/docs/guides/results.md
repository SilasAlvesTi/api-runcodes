# Consultar resultados

## Consultar uma submissão

```http
GET /submissions/{submission_external_id}/
X-API-Key: <platform-token>
```

O recurso pode ser consultado logo após o upload. Enquanto a correção ocorre, o mesmo contrato é retornado com um `result.status` diferente.

```json
{
  "external_id": "platform:submission:1001",
  "activity_id": "platform:activity:sum-1",
  "participant_id": "platform:student:20261234",
  "filename": "soma_dois_numeros.py",
  "created_at": "2026-09-27T12:10:00-03:00",
  "result": {
    "status": 5,
    "corrects": 1,
    "score": 10.0,
    "compiled": true,
    "compiled_message": "",
    "compiled_error": "",
    "cases": [
      {
        "test_case_id": "platform:case:sum-1:1",
        "status": 1,
        "status_message": "",
        "cpu_time": "0.0040",
        "memory_used": 1024,
        "error": ""
      }
    ]
  }
}
```

## Campos de resultado

| Campo | Descrição |
| --- | --- |
| `status` | Estado do commit no motor de correção. |
| `corrects` | Quantidade de casos corretos, quando calculada. |
| `score` | Nota numérica de 0 a 10 calculada pelo motor. Enquanto está em fila, o valor inicial `0.0` ainda não é nota final. |
| `compiled` | Indica se o código compilou. Pode ser `null` enquanto está em fila. |
| `compiled_message` | Mensagem de compilação, quando disponível. |
| `compiled_error` | Erro de compilação, quando existente. |
| `cases` | Resultado individual de cada caso de teste. Pode estar vazio até o processamento. |

Cada item de `cases` traz `test_case_id`, `status`, `status_message`, `cpu_time`, `memory_used` e `error`. Os códigos de `cases[].status` são `0` (incorreto), `1` (correto) e `2` (saída malformada). `cpu_time` é uma string decimal; `memory_used` é um inteiro. Campos de mensagem podem ser vazios ou nulos conforme o estágio da correção.

## Visualizar o código enviado

Para apresentar o código em uma interface, consulte:

    GET /submissions/{submission_external_id}/source/
    X-API-Key: <platform-token>

Resposta para um arquivo de código:

    {
      "external_id": "platform:submission:1001",
      "filename": "soma_dois_numeros.py",
      "files": [
        {"path": "soma_dois_numeros.py", "content": "a, b = map(int, input().split())\nprint(a + b)\n"}
      ],
      "omitted_files": []
    }

O mesmo formato é usado para ZIP: cada arquivo de texto interno aparece em `files` com seu caminho. Arquivos binários são listados em `omitted_files`. O conteúdo é devolvido como texto no JSON; a plataforma decide como apresentá-lo. Na interface, exiba esse conteúdo como texto, sem interpretá-lo como HTML.

A pré-visualização lê no máximo 1 MB do arquivo original, 2 MB do conteúdo expandido e 50 entradas de um ZIP. Arquivos acima desses limites retornam `413`. Um ZIP inválido retorna `400`; um arquivo único que não contém texto retorna `415`.

## Arquivo da submissão

Para obter o mesmo arquivo enviado pelo aluno:

    curl -H "X-API-Key: <platform-token>" \
      "http://localhost:8000/api/v1/submissions/platform:submission:1001/file/"

A resposta contém o arquivo original, sem JSON. Essa rota é opcional para uma plataforma que deseje oferecer download além da visualização. O identificador na URL é o `external_id` da submissão. A API só permite acessar arquivos de submissões pertencentes à plataforma autenticada.

## Estados da submissão

| Código | Estado | Recomendação da plataforma |
| ---: | --- | --- |
| `0` | Em fila | Continue consultando. |
| `1` | Compilando | Continue consultando. |
| `2` | Compilado | Continue consultando. |
| `3` ou `10` | Executando | Continue consultando. |
| `5` | Concluído com todos os casos corretos | Exiba a nota e os resultados. |
| `4` | Concluído com algum caso incorreto | Exiba a nota parcial e os resultados. |
| `6` | Erro | Exiba a mensagem técnica disponível. |
| `7` | Aguardando avaliação manual | Não há nota automática final; esse estado não é produzido por `POST /submissions/` para atividades `compilable`. |
| `8` | Marcado como plágio | Trate conforme a política da plataforma. |
| `9` | Erro de servidor | Permita nova tentativa ou solicite reprocessamento. |
| `11` | Inicializando | Continue consultando. |

Os estados `4`, `5`, `6`, `7`, `8` e `9` são terminais para a consulta automática. Com erro de compilação (`6`), o motor atribui nota zero. A API exige pelo menos um caso de teste antes do primeiro envio: sem essa proteção, o motor consideraria uma atividade sem casos como nota máxima.

## Histórico de um aluno

```http
GET /activities/{activity_external_id}/submissions/?participant_id={participant_id}
X-API-Key: <platform-token>
```

Resposta:

```json
{
  "activity_id": "platform:activity:sum-1",
  "participant_id": "platform:student:20261234",
  "count": 1,
  "submissions": [
    {
      "external_id": "platform:submission:1001",
      "activity_id": "platform:activity:sum-1",
      "participant_id": "platform:student:20261234",
      "filename": "soma_dois_numeros.py",
      "created_at": "2026-09-27T12:10:00-03:00",
      "result": {
        "status": 5,
        "corrects": 1,
        "score": 10.0,
        "compiled": true,
        "compiled_message": "",
        "compiled_error": "",
        "cases": [
          {
            "test_case_id": "platform:case:sum-1:1",
            "status": 1,
            "status_message": "",
            "cpu_time": "0.0040",
            "memory_used": 1024,
            "error": ""
          }
        ]
      }
    }
  ]
}
```

As submissões são ordenadas da mais recente para a mais antiga. `participant_id` é obrigatório; sem ele, a API retorna `400`.
