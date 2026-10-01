# Submissões de alunos

## Contrato de upload

Submissões usam exclusivamente `multipart/form-data`. Não defina manualmente o header `Content-Type`: sua biblioteca HTTP deve gerar o boundary multipart.

```sh
curl -X POST "http://localhost:8000/api/v1/submissions/" \
  -H "X-API-Key: <platform-token>" \
  -F "external_id=platform:submission:1001" \
  -F "activity_id=platform:activity:sum-1" \
  -F "participant_id=platform:student:20261234" \
  -F "participant_name=Ana Beatriz Lima" \
  -F "file=@soma_dois_numeros.py"
```

| Campo | Obrigatório | Descrição |
| --- | :---: | --- |
| `external_id` | sim | ID único daquela tentativa. |
| `activity_id` | sim | `external_id` da atividade. |
| `participant_id` | sim | ID estável do aluno na plataforma. |
| `participant_name` | primeira entrega | Nome usado para criar o aluno técnico. Pode ser omitido nas demais. |
| `file` | sim | Arquivo enviado pelo aluno. |

## Validações

A API verifica, antes de colocar a submissão na fila:

- existência da atividade e compatibilidade com correção automática;
- extensão do arquivo contra `allowed_files` da atividade;
- arquivo com extensão e tamanho máximo de **1 MB** para atividades compiláveis;
- janela de abertura e encerramento, atividade não removida e existência de pelo menos um caso de teste;
- identidade e universidade do aluno;
- matrícula ativa e não banida do aluno na turma.

Na primeira entrega de um `participant_id`, a matrícula é criada automaticamente. Caso o mesmo aluno tente entregar uma atividade de outra universidade, a API retorna `400`.

O `participant_id` identifica o aluno apenas no escopo da plataforma. Ele deve permanecer igual entre turmas da mesma universidade. A API não usa o nome como chave de identidade nem oferece login ao aluno. Submissões novas antes da abertura ou após o prazo retornam `400`; uma repetição idêntica de uma submissão já aceita ainda retorna o registro original.

## Makefile e ZIP

Para uma atividade compilável configurada com o tipo `Makefile`, envie um único arquivo `.zip`. Na raiz do ZIP devem estar o `Makefile` e os fontes. O motor executa `make all` para compilar e `make -s run` para cada caso de teste.

## Resposta inicial

A criação retorna `201` mesmo que a correção ainda esteja aguardando processamento:

```json
{
  "external_id": "platform:submission:1001",
  "activity_id": "platform:activity:sum-1",
  "participant_id": "platform:student:20261234",
  "filename": "soma_dois_numeros.py",
  "created_at": "2026-09-27T12:10:00-03:00",
  "result": {
    "status": 0,
    "corrects": 0,
    "score": 0.0,
    "compiled": null,
    "compiled_message": null,
    "compiled_error": "",
    "cases": []
  }
}
```

O campo `result.status` igual a `0` significa que a submissão entrou na fila. Consulte o recurso de submissão até a conclusão.

O `external_id` de cada tentativa deve ser novo. Para repetir uma chamada após falha de rede, envie o mesmo ID **e os mesmos dados e bytes do arquivo**. Reutilizar o ID com dados diferentes retorna `409`.
