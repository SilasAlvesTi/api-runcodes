# Disciplinas e turmas

Toda atividade pertence a uma turma, e toda turma pertence a uma disciplina. A API não cadastra disciplinas, mas oferece dois caminhos para chegar a uma turma utilizável:

| Caminho | Quando usar | Rotas |
| --- | --- | --- |
| **Criar** | A turma ainda não existe. | `GET /runcodes/courses/` → `POST /runcodes/classes/` |
| **Vincular** | A docente já criou a turma no portal. | `GET /runcodes/classes/` → `POST /runcodes/classes/link/` |

Os dois caminhos devolvem `class.external_id`, que é enviado como `class_id` ao criar atividades. Todas as rotas desta página exigem `X-API-Key` e `X-Teacher-Token`.

## Criar uma turma

### 1. Listar as disciplinas

```http
GET /runcodes/courses/
```

```json
{
  "courses": [
    {"course_id": 12, "code": "EDA101", "title": "Estruturas de Dados"}
  ]
}
```

Só aparecem as disciplinas da universidade da docente.

### 2. Criar a turma

```http
POST /runcodes/classes/
Content-Type: application/json

{
  "external_id": "fctool:class:eda-2026-a",
  "course_id": 12,
  "classroom": "Turma A",
  "end_date": "2026-12-31"
}
```

A API cria a turma no Run.codes, matricula a docente como professor(a), gera um código de matrícula e vincula a turma à plataforma com o `external_id` informado. A resposta é `201` e traz o `enrollment_code` gerado.

Pontos de atenção:

- `classroom` tem no máximo 45 caracteres e **não pode repetir** o nome de outra turma da mesma disciplina. Como no portal, a turma é gravada com ano e semestre zerados, e o nome é o que diferencia as turmas.
- Repetir a chamada com os mesmos dados devolve a mesma turma com `200`. Mudar `course_id`, `classroom` ou `end_date` com o mesmo `external_id` devolve `409`.
- Uma disciplina já usada por **outra** plataforma não pode receber turmas desta plataforma (`400`).

## Vincular uma turma criada no portal

### 1. Listar as turmas da docente

```http
GET /runcodes/classes/
```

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
      "university_abbreviation": "UNI",
      "university_name": "Universidade Exemplo",
      "enrollment_code": "A3WX",
      "linked": false,
      "class_id": null
    }
  ]
}
```

A lista traz todas as turmas em que a docente está matriculada como professor(a), com ou sem vínculo. Quando `linked` é `true`, a turma já está vinculada a esta plataforma e `class_id` já pode ser usado para criar atividades.

### 2. Vincular

```http
POST /runcodes/classes/link/
Content-Type: application/json

{"runcodes_class_id": 42}
```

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

No vínculo, a API gera o `external_id` no formato `runcodes-class-{runcodes_class_id}`; a plataforma não o escolhe. Se a turma já estiver vinculada a esta plataforma, a chamada é idempotente e devolve o `external_id` existente (inclusive o ID escolhido em `POST /runcodes/classes/`).

O vínculo é exclusivo **por disciplina**: depois que uma plataforma vincula ou cria uma turma em uma disciplina, outras plataformas não podem usar turmas dessa disciplina. `linked: false` na listagem considera só os vínculos desta plataforma, então o vínculo ainda pode ser recusado.

## Erros comuns

| Situação | Resposta `400` |
| --- | --- |
| Disciplina inexistente | `{"course_id": ["Run.codes course not found."]}` |
| Disciplina de outra universidade | `{"course_id": ["Professor and course belong to different universities."]}` |
| Disciplina já usada por outra plataforma (criação) | `{"course_id": ["This course is already linked by another API platform."]}` |
| Nome de turma repetido na disciplina | `{"classroom": ["A class with this name already exists for this course."]}` |
| Turma inexistente | `{"runcodes_class_id": ["Run.codes class not found."]}` |
| Turma de outra universidade | `{"runcodes_class_id": ["Professor and class belong to different universities."]}` |
| Docente não é professor(a) da turma | `{"runcodes_class_id": ["Professor is not enrolled in this class."]}` |
| Turma já vinculada por outra plataforma | `{"runcodes_class_id": ["This class is already linked by another API platform."]}` |
| Disciplina já usada por outra plataforma (vínculo) | `{"runcodes_class_id": ["This course is already linked by another API platform."]}` |

Especificação completa em [Referência: Estrutura acadêmica](../reference/endpoints.md#estrutura-academica).
