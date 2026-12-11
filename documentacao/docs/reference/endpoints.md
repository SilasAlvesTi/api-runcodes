# Referência de endpoints

## Convenções

- **URL base:** `http://localhost:8000/api/v1` em desenvolvimento. Todas as rotas terminam com `/`.
- **Formato:** requisições e respostas em JSON (`application/json`), exceto o envio de anexos e submissões (`multipart/form-data`) e os downloads (conteúdo binário).
- **IDs na URL:** `{activity_id}`, `{attachment_id}` e `{submission_id}` são os `external_id` escolhidos pela plataforma. Eles não podem conter `/`. Veja [Identificadores](../getting-started.md#identificadores-da-plataforma-external_id).
- **Datas e horas:** ISO 8601. As respostas usam o fuso do servidor com deslocamento explícito (`2026-10-01T08:00:00-03:00`).
- **Autenticação:** **P** = `X-API-Key`; **P+D** = `X-API-Key` e `X-Teacher-Token`. Veja [Autenticação](../authentication.md).
- **Paginação:** nenhuma rota é paginada.

## Resumo

| Método | Rota | Auth | Descrição |
| --- | --- | :---: | --- |
| `GET` | [`/health/`](#verificar-disponibilidade) | — | Verificar disponibilidade. |
| `GET` | [`/allowed-files/`](#listar-tipos-de-arquivo) | P | Listar tipos de arquivo aceitos em atividades. |
| `GET` | [`/runcodes/courses/`](#listar-disciplinas) | P+D | Listar disciplinas da universidade da docente. |
| `GET` | [`/runcodes/classes/`](#listar-turmas-da-docente) | P+D | Listar turmas da docente no Run.codes. |
| `POST` | [`/runcodes/classes/`](#criar-turma) | P+D | Criar turma e vinculá-la à plataforma. |
| `POST` | [`/runcodes/classes/link/`](#vincular-turma-existente) | P+D | Vincular turma existente à plataforma. |
| `GET` | [`/activities/`](#listar-atividades) | P | Listar atividades da plataforma. |
| `POST` | [`/activities/`](#criar-atividade) | P+D | Criar atividade em uma turma vinculada. |
| `GET` | [`/activities/{activity_id}/`](#consultar-atividade) | P | Consultar uma atividade. |
| `GET` | [`/activities/{activity_id}/attachments/`](#listar-anexos) | P | Listar anexos da atividade. |
| `POST` | [`/activities/{activity_id}/attachments/`](#enviar-anexo) | P | Enviar anexo de enunciado ou de compilação. |
| `GET` | [`/activities/{activity_id}/attachments/{attachment_id}/download/`](#baixar-anexo) | P | Baixar o conteúdo de um anexo. |
| `POST` | [`/activities/{activity_id}/test-cases/`](#criar-caso-de-teste) | P | Criar caso de teste. |
| `GET` | [`/activities/{activity_id}/submissions/`](#historico-do-aluno-na-atividade) | P | Listar as submissões de um aluno na atividade. |
| `POST` | [`/submissions/`](#enviar-submissao) | P | Enviar arquivo de aluno para correção. |
| `GET` | [`/submissions/{submission_id}/`](#consultar-submissao) | P | Consultar submissão e resultado. |
| `GET` | [`/submissions/{submission_id}/file/`](#baixar-arquivo-da-submissao) | P | Baixar o arquivo original enviado. |
| `GET` | [`/submissions/{submission_id}/source/`](#ver-codigo-da-submissao) | P | Obter o código enviado em JSON, para exibição. |

---

## Sistema

### Verificar disponibilidade

```http
GET /health/
```

Rota pública: não exige cabeçalhos e não conta no limite de requisições.

**`200 OK`**

```json
{"status": "ok", "service": "runcodes-evaluation-api", "version": "v1"}
```

### Listar tipos de arquivo

```http
GET /allowed-files/
```

**Auth:** P

Lista os tipos de arquivo disponíveis no formulário de exercícios do Run.codes. Os valores servem para preencher `allowed_files` em [Criar atividade](#criar-atividade).

**`200 OK`**: array ordenado com os tipos não compiláveis primeiro.

```json
[
  {"id": 9, "name": "PDF", "extension": "pdf", "compilable": false},
  {"id": 1, "name": "Python 3", "extension": "py", "compilable": true},
  {"id": 5, "name": "Makefile", "extension": "zip", "compilable": true}
]
```

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | inteiro | ID interno do tipo. |
| `name` | string | Nome exibido. Aceito em `allowed_files`. |
| `extension` | string | Extensão. Aceita em `allowed_files`. |
| `compilable` | booleano | `true`: use em atividades `compilable`; `false`: use em atividades `simple_file`. |

Os itens acima são um exemplo; a lista real depende do cadastro do Run.codes.

---

## Estrutura acadêmica

Guia: [Disciplinas e turmas](../guides/classes.md).

### Listar disciplinas

```http
GET /runcodes/courses/
```

**Auth:** P+D

Lista as disciplinas cadastradas para a universidade da docente, ordenadas por título.

**`200 OK`**

```json
{
  "courses": [
    {"course_id": 12, "code": "EDA101", "title": "Estruturas de Dados"}
  ]
}
```

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `course_id` | inteiro | ID da disciplina no Run.codes. Usado em [Criar turma](#criar-turma). |
| `code` | string | Código da disciplina. |
| `title` | string | Nome da disciplina. |

### Listar turmas da docente

```http
GET /runcodes/classes/
```

**Auth:** P+D

Lista as turmas em que a docente está matriculada como professor(a), sem banimento, vinculadas ou não a esta plataforma.

**`200 OK`**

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
      "linked": true,
      "class_id": "fctool:class:eda-2026-a"
    }
  ]
}
```

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `runcodes_class_id` | inteiro | ID da turma no Run.codes. Usado em [Vincular turma](#vincular-turma-existente). |
| `classroom` | string | Nome da turma. |
| `end_date` | data | Data de encerramento da turma. |
| `course_code`, `course_title` | string | Disciplina da turma. |
| `university_id`, `university_abbreviation`, `university_name` | inteiro / string | Universidade da disciplina. |
| `enrollment_code` | string | Código de matrícula da turma no portal. |
| `linked` | booleano | `true` se a turma já está vinculada **a esta plataforma**. |
| `class_id` | string ou `null` | `external_id` da turma nesta plataforma, quando vinculada. |

### Criar turma

```http
POST /runcodes/classes/
Content-Type: application/json
```

**Auth:** P+D

Cria uma turma no Run.codes, matricula a docente como professor(a) e vincula a turma à plataforma.

**Corpo**

| Campo | Tipo | Obrigatório | Descrição |
| --- | --- | :---: | --- |
| `external_id` | string (≤ 255) | sim | ID da turma na plataforma. |
| `course_id` | inteiro | sim | Disciplina, obtida em [Listar disciplinas](#listar-disciplinas). Deve ser da universidade da docente. |
| `classroom` | string (≤ 45) | sim | Nome da turma. Único na disciplina. |
| `end_date` | data `AAAA-MM-DD` | sim | Data de encerramento da turma. |

```json
{
  "external_id": "fctool:class:eda-2026-a",
  "course_id": 12,
  "classroom": "Turma A",
  "end_date": "2026-12-31"
}
```

**`201 Created`**: turma criada. **`200 OK`**: repetição idêntica; devolve a turma já criada.

```json
{
  "class": {"external_id": "fctool:class:eda-2026-a"},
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

`class.external_id` é o valor a usar como `class_id` em [Criar atividade](#criar-atividade). O `enrollment_code` é gerado pelo servidor.

**Erros:** `400` (disciplina inexistente, de outra universidade ou usada por outra plataforma; nome de turma repetido), `409` (mesmo `external_id` com outros dados, ou a docente não é mais professor(a) da turma). Veja [mensagens](errors.md#turmas-e-disciplinas).

### Vincular turma existente

```http
POST /runcodes/classes/link/
Content-Type: application/json
```

**Auth:** P+D

Vincula à plataforma uma turma já existente no Run.codes, sem criar registros duplicados no portal.

**Corpo**

| Campo | Tipo | Obrigatório | Descrição |
| --- | --- | :---: | --- |
| `runcodes_class_id` | inteiro | sim | Turma obtida em [Listar turmas](#listar-turmas-da-docente). A docente precisa ser professor(a) dela. |

```json
{"runcodes_class_id": 42}
```

**`201 Created`**: também é a resposta quando a turma já estava vinculada a esta plataforma.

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

Em um vínculo novo, `class.external_id` é gerado como `runcodes-class-{runcodes_class_id}`. Se a turma já estiver vinculada, devolve o `external_id` existente.

**Erros:** `400` (turma inexistente, de outra universidade ou sem a docente como professor(a); turma ou disciplina já vinculada a outra plataforma). Veja [mensagens](errors.md#turmas-e-disciplinas).

---

## Atividades

Guia: [Atividades, anexos e casos de teste](../guides/activities.md).

### Objeto Atividade

```json
{
  "external_id": "fctool:activity:42",
  "class_id": "fctool:class:eda-2026-a",
  "title": "Soma de dois números",
  "description": "Leia dois inteiros e imprima a **soma**.",
  "allowed_files": ["py"],
  "exercise_type": "compilable",
  "starts_at": "2026-10-01T08:00:00-03:00",
  "ends_at": "2026-12-31T23:59:59-03:00",
  "show_before_opening": false,
  "markdown": true,
  "test_case_count": 1,
  "created_at": "2026-09-27T12:00:00-03:00"
}
```

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `external_id` | string | ID da atividade na plataforma. |
| `class_id` | string | `external_id` da turma. |
| `title` | string | Título. |
| `description` | string | Enunciado. |
| `allowed_files` | array de strings | **Extensões** aceitas (por exemplo, `"py"`), mesmo que a criação tenha usado nomes. |
| `exercise_type` | string | `compilable` ou `simple_file`. |
| `starts_at`, `ends_at` | data-hora | Abertura e prazo de entrega. |
| `show_before_opening` | booleano | Se o exercício aparece no portal antes da abertura. |
| `markdown` | booleano | Se `description` é interpretada como Markdown no portal. |
| `test_case_count` | inteiro | Quantidade de casos de teste criados pela API. |
| `created_at` | data-hora | Criação do registro. |

### Listar atividades

```http
GET /activities/
```

**Auth:** P

**`200 OK`**: array de [Atividade](#objeto-atividade) com **todas** as atividades da plataforma, de todas as turmas e docentes. Não há filtros nem paginação.

### Criar atividade

```http
POST /activities/
Content-Type: application/json
```

**Auth:** P+D. A docente precisa ser professor(a) da turma, e a turma precisa estar vinculada a esta plataforma.

**Corpo**

| Campo | Tipo | Obrigatório | Padrão | Descrição |
| --- | --- | :---: | --- | --- |
| `external_id` | string (≤ 255) | sim | — | ID da atividade na plataforma. |
| `class_id` | string | sim | — | `class.external_id` da turma. |
| `title` | string (5–255) | sim | — | Título. |
| `description` | string | não | `""` | Enunciado. |
| `allowed_files` | array de strings | sim | — | Lista não vazia de nomes ou extensões de [tipos de arquivo](#listar-tipos-de-arquivo) compatíveis com `exercise_type`. |
| `exercise_type` | string | não | `compilable` | `compilable` (correção automática) ou `simple_file` (sem correção pela API). |
| `starts_at` | data-hora | sim | — | Abertura. Informe o fuso. |
| `ends_at` | data-hora | sim | — | Prazo. Deve ser posterior a `starts_at`. |
| `show_before_opening` | booleano | não | `false` | Mostra o exercício no portal antes da abertura. |
| `markdown` | booleano | não | `true` | Interpreta `description` como Markdown. |

**`201 Created`**: [Atividade](#objeto-atividade). Uma repetição idêntica também devolve `201`, com a atividade existente.

**Erros:** `400` (validação, turma não encontrada, docente não é professor(a) da turma, tipo de arquivo incompatível), `409` (mesmo `external_id` com outros dados). Veja [mensagens](errors.md#atividades).

### Consultar atividade

```http
GET /activities/{activity_id}/
```

**Auth:** P

**`200 OK`**: [Atividade](#objeto-atividade). **`404`**: a atividade não existe ou pertence a outra plataforma.

---

## Anexos

`activity_id` é o `external_id` da atividade e `attachment_id` é o `external_id` do anexo.

### Objeto Anexo

```json
{
  "external_id": "fctool:attachment:42:enunciado",
  "kind": "statement",
  "filename": "enunciado.pdf",
  "size_bytes": 24012,
  "created_at": "2026-09-27T12:01:00-03:00"
}
```

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `external_id` | string | ID do anexo na atividade. |
| `kind` | string | `statement` (enunciado) ou `compilation` (auxiliar de compilação). |
| `filename` | string | Nome original do arquivo. |
| `size_bytes` | inteiro | Tamanho em bytes. |
| `created_at` | data-hora | Criação do registro. |

### Listar anexos

```http
GET /activities/{activity_id}/attachments/
```

**Auth:** P

**`200 OK`**: array de [Anexo](#objeto-anexo), em ordem de criação. Uma atividade sem anexos devolve `[]`.

**`404`**: a atividade não existe ou pertence a outra plataforma.

### Enviar anexo

```http
POST /activities/{activity_id}/attachments/
Content-Type: multipart/form-data
```

**Auth:** P

**Campos do formulário**

| Campo | Obrigatório | Descrição |
| --- | :---: | --- |
| `external_id` | sim | ID do anexo, único na atividade (≤ 255). |
| `kind` | sim | `statement` ou `compilation`. |
| `file` | sim | Arquivo com até 6.000.000 bytes. O nome tem até 150 caracteres, sem `/`, `\`, caracteres de controle ou espaços nas pontas, e não pode ser `.` ou `..`. |

```sh
curl -X POST "$BASE_URL/activities/fctool:activity:42/attachments/" \
  -H "X-API-Key: $API_KEY" \
  -F "external_id=fctool:attachment:42:enunciado" \
  -F "kind=statement" \
  -F "file=@enunciado.pdf"
```

**`201 Created`**: [Anexo](#objeto-anexo). Uma repetição idêntica (mesmo `kind`, nome e bytes) também devolve `201`.

**Erros:** `400` (arquivo grande demais, nome inválido, nome repetido no mesmo `kind`), `404` (atividade), `409` (mesmo `external_id` com outros dados). Veja [mensagens](errors.md#anexos).

### Baixar anexo

```http
GET /activities/{activity_id}/attachments/{attachment_id}/download/
```

**Auth:** P

**`200 OK`**: conteúdo binário do arquivo.

| Cabeçalho | Valor |
| --- | --- |
| `Content-Type` | Deduzido da extensão do arquivo (por exemplo, `application/pdf`). |
| `Content-Disposition` | `attachment; filename="<nome original>"` |
| `Content-Length` | Tamanho em bytes, quando disponível. |

**`404`**: a atividade ou o anexo não existe ou pertence a outra plataforma.

---

## Casos de teste

### Criar caso de teste

```http
POST /activities/{activity_id}/test-cases/
Content-Type: application/json
```

**Auth:** P

**Corpo**

| Campo | Tipo | Obrigatório | Padrão | Descrição |
| --- | --- | :---: | --- | --- |
| `external_id` | string (≤ 255) | sim | — | ID do caso, único na atividade. |
| `input` | string | não | `""` | Entrada padrão do programa. Caracteres `\r` são removidos. |
| `expected_output` | string | não | `""` | Saída esperada. Caracteres `\r` são removidos. |
| `timeout_seconds` | inteiro ≥ 1 | não | `5` | Limite de tempo de CPU, em segundos. |
| `show_input` | booleano | não | `false` | Mostra a entrada ao aluno no portal. |
| `show_expected_output` | booleano | não | `false` | Mostra a saída esperada. |
| `show_user_output` | booleano | não | `false` | Mostra a saída produzida pelo aluno. |

**`201 Created`**

```json
{
  "external_id": "fctool:case:42:1",
  "activity_id": "fctool:activity:42",
  "created_at": "2026-09-27T12:02:00-03:00"
}
```

Uma repetição idêntica também devolve `201`.

**Erros:** `400` (validação), `404` (atividade), `409` (mesmo `external_id` com outros dados).

---

## Submissões

Guias: [Submissões de alunos](../guides/submissions.md) e [Resultados](../guides/results.md).

### Objeto Submissão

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

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `external_id` | string | ID da submissão. |
| `activity_id` | string | `external_id` da atividade. |
| `participant_id` | string | ID do aluno na plataforma. |
| `filename` | string | Nome do arquivo enviado, sem diretórios. |
| `created_at` | data-hora | Momento do envio. |
| `result` | objeto | Estado e resultado da correção. Campos e códigos em [Resultados](../guides/results.md#estados-resultstatus). |

### Enviar submissão

```http
POST /submissions/
Content-Type: multipart/form-data
```

**Auth:** P. Tem limite de requisições próprio (padrão `20/min` por plataforma), além do limite geral.

**Campos do formulário**

| Campo | Obrigatório | Descrição |
| --- | :---: | --- |
| `external_id` | sim | ID novo da tentativa (≤ 255). |
| `activity_id` | sim | `external_id` de uma atividade `compilable` aberta, com pelo menos um caso de teste. |
| `participant_id` | sim | ID estável do aluno (≤ 255). |
| `participant_name` | 1ª entrega | Nome do aluno (≤ 255). Obrigatório só na primeira entrega daquele `participant_id`. |
| `file` | sim | Arquivo com extensão permitida pela atividade e até 1.000.000 bytes. |

**`201 Created`**: [Submissão](#objeto-submissao), normalmente com `result.status = 0` (na fila). Uma repetição idêntica também devolve `201`, com a submissão original, mesmo depois do prazo.

**Erros:** `400` (validação; inclui atividade inexistente, fora do prazo ou sem casos de teste), `409` (mesmo `external_id` com outros dados), `429` (limite). Veja [mensagens](errors.md#submissoes).

### Consultar submissão

```http
GET /submissions/{submission_id}/
```

**Auth:** P

**`200 OK`**: [Submissão](#objeto-submissao) com o estado atual da correção. **`404`**: a submissão não existe ou pertence a outra plataforma.

### Histórico do aluno na atividade

```http
GET /activities/{activity_id}/submissions/?participant_id={participant_id}
```

**Auth:** P

| Parâmetro | Onde | Obrigatório | Descrição |
| --- | --- | :---: | --- |
| `activity_id` | caminho | sim | `external_id` da atividade. |
| `participant_id` | query string | sim | ID do aluno na plataforma. Codifique-o na URL se tiver caracteres reservados. |

**`200 OK`**

```json
{
  "activity_id": "fctool:activity:42",
  "participant_id": "fctool:student:20261234",
  "count": 1,
  "submissions": [ { "...": "objeto Submissão" } ]
}
```

`submissions` é um array de [Submissão](#objeto-submissao), da mais recente para a mais antiga. Um aluno sem entregas devolve `count: 0` e `submissions: []`.

**Erros:** `400` sem `participant_id` (`{"participant_id": ["This query parameter is required."]}`), `404` (atividade).

### Baixar arquivo da submissão

```http
GET /submissions/{submission_id}/file/
```

**Auth:** P

**`200 OK`**: os bytes originais enviados pelo aluno, sem JSON.

| Cabeçalho | Arquivo de texto (`.py`, `.c`, `.txt`...) | Outros (`.zip`...) |
| --- | --- | --- |
| `Content-Type` | `text/plain; charset=utf-8` | `application/octet-stream` |
| `Content-Disposition` | `inline; filename="<nome>"` | `attachment; filename="<nome>"` |
| `Content-Length` | tamanho, quando disponível | tamanho, quando disponível |
| `Cache-Control` | `private, no-store` | `private, no-store` |
| `X-Content-Type-Options` | `nosniff` | `nosniff` |

O tipo é deduzido da extensão do arquivo.

**`404`**: a submissão não existe, pertence a outra plataforma ou o arquivo não está no armazenamento (`{"detail": "Submission file not found."}`).

### Ver código da submissão

```http
GET /submissions/{submission_id}/source/
```

**Auth:** P

Devolve o conteúdo textual do envio, pronto para exibir num visualizador de código. Para um `.zip`, lista cada arquivo de texto interno.

**`200 OK`** (com `Cache-Control: private, no-store`)

```json
{
  "external_id": "fctool:submission:98765",
  "filename": "projeto.zip",
  "files": [
    {"path": "Makefile", "content": "all:\n\tgcc main.c -o main\n"},
    {"path": "src/main.c", "content": "#include <stdio.h>\n..."}
  ],
  "omitted_files": ["docs/diagrama.png"]
}
```

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `external_id` | string | ID da submissão. |
| `filename` | string | Nome do arquivo enviado. |
| `files` | array de `{path, content}` | Arquivos de texto. Num envio que não é ZIP, contém um único item com o próprio arquivo. |
| `omitted_files` | array de strings | Caminhos de arquivos do ZIP que não foram incluídos: binários, ilegíveis como texto ou com caminho inseguro. |

**Erros**

| Status | Situação |
| --- | --- |
| `400` | ZIP inválido ou com compressão não suportada (`Invalid or unsupported ZIP file.`). |
| `404` | Submissão não existe, pertence a outra plataforma ou o arquivo não está no armazenamento. |
| `413` | Arquivo original acima de 1.000.000 bytes, mais de 50 entradas no ZIP ou mais de 2.000.000 bytes de conteúdo descompactado. |
| `415` | Envio que não é ZIP e não pode ser lido como texto (`Submission cannot be displayed as source text.`). |
