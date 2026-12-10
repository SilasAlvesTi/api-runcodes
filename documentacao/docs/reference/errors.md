# Erros, limites e idempotência

## Formato dos erros

**Validação (`400`):** um objeto cujas chaves são os campos com problema, cada uma com uma lista de mensagens.

```json
{
  "title": ["Ensure this field has at least 5 characters."],
  "ends_at": ["ends_at must be after starts_at."]
}
```

**Demais erros (`403`, `404`, `409`, `413`, `415`, `429`):** um objeto com `detail`. Dois casos de `400` também usam esse formato: corpo JSON malformado e ZIP inválido em `GET /submissions/{submission_id}/source/`.

```json
{"detail": "Invalid or missing API key."}
```

As mensagens estão em inglês e servem para registro e diagnóstico. Para decidir o que fazer, use o **status HTTP** e o **campo** do erro, não o texto da mensagem.

## Status HTTP

| Status | Quando ocorre | O que fazer |
| ---: | --- | --- |
| `200` | Consulta concluída, ou repetição idêntica de `POST /runcodes/classes/`. | Usar a resposta. |
| `201` | Recurso criado, ou repetição idêntica das demais criações. | Guardar/usar o recurso devolvido. |
| `400` | Dados inválidos ou regra de negócio não atendida. Inclui referências a turma ou atividade inexistentes **dentro do corpo** da requisição. | Corrigir os dados. Repetir sem mudança não resolve. |
| `403` | `X-API-Key` ou `X-Teacher-Token` ausente, inválido, inativo ou expirado. | Revisar as credenciais. |
| `404` | Recurso **do caminho da URL** inexistente ou de outra plataforma. | Conferir o ID e a chave usados. |
| `409` | `external_id` já usado com dados diferentes. | Repetir com os dados originais ou usar outro ID. |
| `413` | Pré-visualização de código acima dos limites. | Usar `GET /submissions/{submission_id}/file/`. |
| `415` | Pré-visualização de arquivo que não é texto. | Usar `GET /submissions/{submission_id}/file/`. |
| `429` | Limite de requisições excedido. | Esperar `Retry-After` segundos. |
| `500` | Falha inesperada na API ou em dependências (banco, armazenamento). | Registrar o contexto e repetir com espera progressiva. As criações são idempotentes, então é seguro repetir. |

## Mensagens por recurso

### Autenticação

| Situação | Status | Resposta |
| --- | ---: | --- |
| Chave da plataforma ausente/inválida/expirada | `403` | `{"detail": "Invalid or missing API key."}` |
| Token da docente ausente/inválido/de outra plataforma | `403` | `{"detail": "Invalid, inactive, or mismatched teacher token."}` |

### Turmas e disciplinas

| Situação | Resposta `400` |
| --- | --- |
| Disciplina inexistente | `{"course_id": ["Run.codes course not found."]}` |
| Disciplina de outra universidade | `{"course_id": ["Professor and course belong to different universities."]}` |
| Criar turma em disciplina usada por outra plataforma | `{"course_id": ["This course is already linked by another API platform."]}` |
| Nome de turma repetido na disciplina | `{"classroom": ["A class with this name already exists for this course."]}` |
| Turma inexistente | `{"runcodes_class_id": ["Run.codes class not found."]}` |
| Turma de outra universidade | `{"runcodes_class_id": ["Professor and class belong to different universities."]}` |
| Docente não é professor(a) da turma | `{"runcodes_class_id": ["Professor is not enrolled in this class."]}` |
| Turma vinculada a outra plataforma | `{"runcodes_class_id": ["This class is already linked by another API platform."]}` |
| Disciplina da turma usada por outra plataforma | `{"runcodes_class_id": ["This course is already linked by another API platform."]}` |

### Atividades

| Situação | Resposta `400` |
| --- | --- |
| Prazo não posterior à abertura | `{"ends_at": ["ends_at must be after starts_at."]}` |
| Turma não encontrada nesta plataforma | `{"class_id": ["Class not found."]}` |
| Docente nunca vinculou/criou turma nesta plataforma | `{"class_id": ["Link this Run.codes class before creating activities."]}` |
| Docente não é professor(a) desta turma | `{"class_id": ["Teacher token is not enrolled in this class."]}` |
| Docente de outra universidade | `{"class_id": ["Teacher belongs to a different university."]}` |
| Tipo de arquivo inexistente ou incompatível com `exercise_type` | `{"allowed_files": ["Unsupported file type for this exercise type: java."]}` |

### Anexos

| Situação | Resposta `400` |
| --- | --- |
| Arquivo acima de 6.000.000 bytes | `{"file": ["Attachment must not exceed 6000000 bytes."]}` |
| Nome de arquivo inválido ou longo demais | `{"file": ["Invalid or too long filename (maximum 150 characters)."]}` |
| Nome repetido no mesmo `kind` | `{"file": ["A file with this name already exists for this kind."]}` |

### Submissões

| Situação | Resposta `400` |
| --- | --- |
| Atividade não encontrada nesta plataforma | `{"activity_id": ["Activity not found."]}` |
| Arquivo acima de 1.000.000 bytes | `{"file": ["Compilable submissions must not exceed 1000000 bytes."]}` |
| Nome de arquivo com mais de 255 caracteres | `{"filename": ["filename must not exceed 255 characters."]}` |
| Arquivo sem extensão | `{"filename": ["filename must have an extension."]}` |
| Extensão não permitida | `{"filename": ["File extension is not allowed for this activity."]}` |
| Atividade `simple_file` | `{"activity_id": ["Simple-file activities do not support automatic correction."]}` |
| Antes da abertura ou atividade removida no portal | `{"activity_id": ["Activity is not open for submissions."]}` |
| Depois do prazo | `{"activity_id": ["Activity submission deadline has passed."]}` |
| Atividade sem casos de teste | `{"activity_id": ["Activity has no test cases."]}` |
| Primeira entrega sem nome | `{"participant_name": ["participant_name is required for a student's first submission."]}` |
| Aluno associado a outra universidade | `{"participant_id": ["Participant belongs to a different university."]}` |
| Matrícula banida | `{"participant_id": ["Participant enrollment is banned."]}` |
| `participant_id` ausente no histórico | `{"participant_id": ["This query parameter is required."]}` |

### Conflito de ID

Qualquer criação com um `external_id` já usado e dados diferentes responde:

```json
{"detail": "external_id is already associated with different data."}
```

com status `409`.

## Limites de requisição

Os limites são contados por plataforma (por `X-API-Key`), em janelas de um minuto.

| Escopo | Rotas | Padrão |
| --- | --- | --- |
| Geral | Todas as rotas autenticadas, inclusive `POST /submissions/` | `120/min` |
| Submissões | `POST /submissions/` | `20/min` |

Os valores podem ser alterados pela configuração do servidor (`RUNCODES_RATE_LIMIT_CLIENT` e `RUNCODES_RATE_LIMIT_SUBMISSIONS`). `GET /health/` não tem limite.

Ao exceder um limite, a resposta é `429`:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 30
```

```json
{"detail": "Rate limit exceeded.", "retry_after_seconds": 30}
```

## Idempotência

Toda criação usa o `external_id` como chave de idempotência. Repetir a chamada com a mesma chave **e os mesmos dados** devolve o recurso existente, sem criar outro. Com dados diferentes, devolve `409`.

| Operação | Escopo da chave | Repetição idêntica | O que é comparado |
| --- | --- | :---: | --- |
| Criar turma | plataforma | `200` | `course_id`, `classroom`, `end_date` e se a docente ainda é professor(a) da turma |
| Vincular turma | turma do Run.codes | `201` | — (sempre devolve o vínculo existente) |
| Criar atividade | plataforma | `201` | turma, docente, título, descrição, datas, tipo, `show_before_opening`, `markdown` e `allowed_files` |
| Enviar anexo | atividade | `201` | `kind`, nome, tamanho e conteúdo (SHA-256) do arquivo |
| Criar caso de teste | atividade | `201` | `input`, `expected_output` (sem `\r`), `timeout_seconds` e opções `show_*` |
| Enviar submissão | plataforma | `201` | atividade, `participant_id`, nome e conteúdo (SHA-256) do arquivo e, se enviado, `participant_name` |

Uma repetição idêntica de submissão é aceita mesmo depois do prazo, porque não cria uma nova tentativa.

!!! tip "Retentativas seguras"
    Depois de uma falha de rede ou de um `500`, repita a mesma requisição com o mesmo `external_id` e os mesmos dados. Para uma **nova** tentativa do aluno, gere um ID novo.
