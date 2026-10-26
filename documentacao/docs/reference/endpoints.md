# Endpoints

Todas as rotas abaixo usam o prefixo `/api/v1`.

| Método | Rota | Autenticação | Finalidade |
| --- | --- | --- | --- |
| `GET` | `/health/` | pública | Verificar disponibilidade. |
| `GET` | `/allowed-files/` | plataforma | Listar formatos aceitos na criação de atividades. |
| `GET` | `/runcodes/courses/` | plataforma + professora | Listar disciplinas cadastradas para a universidade da professora. |
| `GET` | `/runcodes/classes/` | plataforma + professora | Listar as turmas reais da professora. |
| `POST` | `/runcodes/classes/` | plataforma + professora | Criar e vincular uma turma real. |
| `POST` | `/runcodes/classes/link/` | plataforma + professora | Vincular uma turma real à plataforma. |
| `GET` | `/activities/` | plataforma | Listar atividades da plataforma. |
| `POST` | `/activities/` | plataforma + professora | Criar atividade em uma turma vinculada. |
| `GET` | `/activities/{external_id}/` | plataforma | Consultar uma atividade. |
| `GET` | `/activities/{activity_id}/attachments/` | plataforma | Listar anexos do exercício. |
| `POST` | `/activities/{activity_id}/attachments/` | plataforma | Enviar anexo do enunciado ou arquivo auxiliar. |
| `GET` | `/activities/{activity_id}/attachments/{attachment_id}/download/` | plataforma | Baixar um anexo. |
| `POST` | `/activities/{activity_id}/test-cases/` | plataforma | Criar caso de teste. |
| `POST` | `/submissions/` | plataforma | Enviar arquivo para correção. |
| `GET` | `/submissions/{external_id}/` | plataforma | Consultar resultado de uma tentativa. |
| `GET` | `/submissions/{external_id}/file/` | plataforma | Obter o arquivo original enviado pelo aluno. |
| `GET` | `/submissions/{external_id}/source/` | plataforma | Obter o código enviado em JSON para exibição. |
| `GET` | `/activities/{activity_id}/submissions/` | plataforma | Consultar histórico de um aluno na atividade. |

Consulte [Autenticação](../authentication.md) para os headers de cada nível de acesso.

## Health check

```http
GET /health/
```

Resposta `200`:

```json
{"status": "ok", "service": "runcodes-evaluation-api", "version": "v1"}
```

## Listar disciplinas da professora

```http
GET /runcodes/courses/
```

Resposta `200`:

```json
{"courses": [{"course_id": 12, "code": "EDA101", "title": "Estruturas de Dados"}]}
```

Somente disciplinas já cadastradas pelo administrador e pertencentes à universidade da professora são retornadas. A API não cadastra universidades nem disciplinas.

## Criar turma

```http
POST /runcodes/classes/
Content-Type: application/json

{
  "external_id": "plataforma:turma:eda-2026-a",
  "course_id": 12,
  "classroom": "Turma A",
  "end_date": "2026-12-31"
}
```

Resposta `201`:

```json
{
  "class": {"external_id": "plataforma:turma:eda-2026-a"},
  "runcodes_class": {
    "runcodes_class_id": 42,
    "classroom": "Turma A",
    "course_code": "EDA101",
    "course_title": "Estruturas de Dados",
    "university_id": 3,
    "enrollment_code": "A3WX"
  }
}
```

A turma é criada no banco compartilhado com o portal, a professora é matriculada como professora e a turma fica vinculada à plataforma. Use `class.external_id` como `class_id` ao criar atividades. O código de matrícula é gerado pelo servidor, como no portal; o exemplo acima é ilustrativo.

O `external_id` deve ser estável e único na plataforma. Repetir o mesmo pedido retorna a mesma turma com `200`; reutilizar o ID com dados diferentes retorna `409`. O portal grava `year` e `term` como zero, e a API segue a mesma regra. Por isso, uma disciplina não pode ter duas turmas com o mesmo `classroom` nessa configuração. Uma disciplina vinculada a outra plataforma também não pode ser usada para criar turmas por esta plataforma.

## Listar turmas reais

```http
GET /runcodes/classes/
```

Resposta `200`:

```json
{
  "classes": [
    {
      "runcodes_class_id": 42,
      "classroom": "Turma A",
      "end_date": "2026-12-31",
      "course_code": "EDA101",
      "course_title": "Estruturas de Dados",
      "university_id": 3,
      "university_abbreviation": "FCTEST",
      "university_name": "Universidade de Teste",
      "enrollment_code": "A3WX",
      "linked": false,
      "class_id": null
    }
  ]
}
```

Quando `linked` for `true`, `class_id` já contém o identificador público que pode ser usado ao criar uma atividade.

`linked: false` considera apenas os vínculos da plataforma autenticada. Uma turma ou a disciplina que a contém pode já estar vinculada a outra plataforma; nesse caso, o `POST` de vínculo será recusado.

## Vincular turma

```http
POST /runcodes/classes/link/
Content-Type: application/json

{"runcodes_class_id": 42}
```

Resposta `201`:

```json
{
  "class": {"external_id": "runcodes-class-42"},
  "runcodes_class": {
    "runcodes_class_id": 42,
    "classroom": "Turma A",
    "course_code": "EDA101",
    "course_title": "Estruturas de Dados",
    "university_id": 3
  }
}
```

O vínculo é exclusivo no nível da **disciplina** (`course`), não apenas da turma: plataformas distintas não podem vincular turmas diferentes da mesma disciplina. Repetir o vínculo pela mesma plataforma retorna o mesmo `class.external_id`.

## Atividades

### Listar

```http
GET /activities/
```

Resposta `200`: array de objetos de atividade descritos em [Atividades e casos de teste](../guides/activities.md).

### Consultar uma atividade

```http
GET /activities/{external_id}/
```

Resposta `200`: objeto de atividade. A rota retorna `404` quando o ID não pertence à plataforma autenticada.

### Criar

Consulte o payload completo em [Criar atividade](../guides/activities.md#criar-atividade).

## Anexos do exercício

`activity_id` é o `external_id` da atividade e `attachment_id` é o `external_id` do anexo. O envio usa `multipart/form-data` com `external_id`, `kind` e `file`; a listagem retorna um array de metadados e o download retorna o conteúdo binário como anexo. Consulte [Adicionar anexos ao exercício](../guides/activities.md#adicionar-anexos-ao-exercicio) para campos, limites e comportamento.

## Casos de teste

```http
POST /activities/{activity_id}/test-cases/
```

`activity_id` é o `external_id` da atividade. Consulte [Criar caso de teste](../guides/activities.md#criar-caso-de-teste) para payload e retorno.

## Submissões

```http
POST /submissions/
Content-Type: multipart/form-data
```

Consulte [Submissões de alunos](../guides/submissions.md) para campos, validações e exemplo de upload.

### Consultar uma tentativa

```http
GET /submissions/{external_id}/
```

Resposta `200`: objeto de submissão com `result`. Consulte [Resultados](../guides/results.md).

### Obter o arquivo enviado

    GET /submissions/{external_id}/file/

Retorna os bytes do arquivo original, sem envoltório JSON. Arquivos de código reconhecidos como texto são servidos como `text/plain`; arquivos como ZIP são enviados para download. O acesso exige a chave da plataforma que recebeu a submissão. Consulte [Resultados](../guides/results.md#arquivo-da-submissao).

### Exibir o código enviado

    GET /submissions/{external_id}/source/

Retorna JSON com `filename`, `files` e `omitted_files`. Cada item de `files` traz o caminho e o conteúdo textual de um arquivo. Se o envio foi um ZIP, os arquivos de texto internos são listados separadamente. Consulte [Resultados](../guides/results.md#visualizar-o-codigo-enviado).

### Histórico por atividade e aluno

```http
GET /activities/{activity_id}/submissions/?participant_id={participant_id}
```

| Parâmetro | Obrigatório | Descrição |
| --- | :---: | --- |
| `activity_id` | sim | ID externo da atividade, na URL. |
| `participant_id` | sim | ID externo do aluno, na query string. |

O retorno traz `count` e `submissions`, da mais recente para a mais antiga.
