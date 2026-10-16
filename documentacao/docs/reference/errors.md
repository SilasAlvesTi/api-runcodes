# Erros, limites e idempotência

## Formato de erro

Erros de validação usam um objeto cujo campo aponta para a causa:

```json
{
  "class_id": ["Class not found."]
}
```

Erros de autenticação e controle de acesso usam `detail`:

```json
{
  "detail": "Invalid or missing API key."
}
```

## Status HTTP

| Status | Significado | Ação esperada |
| ---: | --- | --- |
| `200` | Consulta concluída ou criação de turma repetida com os mesmos dados. | Consumir a resposta. |
| `201` | Recurso criado ou outra operação idempotente aceita. | Guardar o ID retornado. |
| `400` | Dados inválidos ou regra de negócio não atendida. | Corrigir o payload; não repetir cegamente. |
| `403` | Token ausente, inválido, expirado ou sem autorização. | Renovar/revisar a credencial. |
| `404` | Recurso não existe ou não pertence à plataforma. | Verificar o ID externo e o token usado. |
| `409` | `external_id` já está associado a dados diferentes. | Usar um ID novo ou repetir exatamente os dados originais. |
| `429` | Limite de requisições excedido. | Respeitar `Retry-After` e tentar depois. |
| `500` | Falha inesperada da API ou dependência. | Registrar contexto e repetir com backoff. |

## Erros frequentes

| Situação | Exemplo de resposta |
| --- | --- |
| Primeiro envio sem nome do aluno | `{"participant_name": ["participant_name is required for a student's first submission."]}` |
| Arquivo não permitido | `{"filename": ["File extension is not allowed for this activity."]}` |
| Arquivo sem extensão | `{"filename": ["filename must have an extension."]}` |
| Arquivo maior que 1 MB | `{"file": ["Compilable submissions must not exceed 1000000 bytes."]}` |
| Aluno de outra universidade | `{"participant_id": ["Participant belongs to a different university."]}` |
| Matrícula banida | `{"participant_id": ["Participant enrollment is banned."]}` |
| Atividade ainda não aberta | `{"activity_id": ["Activity is not open for submissions."]}` |
| Prazo encerrado | `{"activity_id": ["Activity submission deadline has passed."]}` |
| Atividade sem casos de teste | `{"activity_id": ["Activity has no test cases."]}` |
| Professora sem matrícula na turma | `{"runcodes_class_id": ["Professor is not enrolled in this class."]}` |
| Disciplina de outra universidade | `{"course_id": ["Professor and course belong to different universities."]}` |
| Nome de turma já usado na disciplina | `{"classroom": ["A class with this name already exists for this course."]}` |
| Turma vinculada por outra plataforma | `{"runcodes_class_id": ["This class is already linked by another API platform."]}` |
| Disciplina vinculada por outra plataforma | `{"runcodes_class_id": ["This course is already linked by another API platform."]}` |
| Criar turma em disciplina vinculada por outra plataforma | `{"course_id": ["This course is already linked by another API platform."]}` |
| Anexo maior que 6 MB | `{"file": ["Attachment must not exceed 6000000 bytes."]}` |
| Nome de anexo repetido no mesmo tipo | `{"file": ["A file with this name already exists for this kind."]}` |

Um conflito de ID responde `409` com `{"detail": "external_id is already associated with different data."}`.

## Rate limit

Os limites são aplicados por plataforma, identificada pela `X-API-Key`.

| Escopo | Padrão local |
| --- | --- |
| Chamadas gerais | `120/min` |
| Criação de submissões | `20/min` |

Quando excedido, a API retorna `429` e pode informar o tempo de espera:

```http
Retry-After: 30
```

```json
{
  "detail": "Rate limit exceeded.",
  "retry_after_seconds": 30
}
```

## Idempotência

As criações usam o `external_id` como chave de idempotência no escopo da plataforma:

| Operação | Chave |
| --- | --- |
| Criar turma | `platform + external_id` |
| Criar atividade | `platform + external_id` |
| Criar caso de teste | `activity + external_id` |
| Adicionar anexo | `activity + external_id` |
| Criar submissão | `platform + external_id` |

Se uma chamada for repetida com a mesma chave **e os mesmos dados**, a API retorna o recurso existente em vez de criar outro registro. A criação de turma repetida retorna `200`; as outras operações retornam `201`. Se o conteúdo for diferente, retorna `409`; para anexos, a comparação inclui tipo, nome e bytes do arquivo; para submissões, inclui atividade, ID do aluno, nome do arquivo, bytes do arquivo e nome do aluno quando informado. Em uma repetição, `participant_name` pode ser omitido. Uma repetição idêntica da submissão é aceita mesmo após o prazo, pois não cria nova tentativa.

!!! tip "Use retentativas seguras"

    Em falhas de rede, repita a mesma requisição com o mesmo `external_id` e os mesmos dados. Para uma nova tentativa do aluno, gere outro ID.
