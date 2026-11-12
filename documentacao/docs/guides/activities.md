# Atividades, anexos e casos de teste

Uma atividade corresponde a um exercício do Run.codes dentro de uma turma vinculada. Depois de criada, recebe anexos (opcionais) e casos de teste (pelo menos um, antes das entregas).

!!! warning "Não há edição nem exclusão"
    A API não altera nem remove atividades, anexos ou casos de teste. Revise tudo antes de abrir a atividade para os alunos.

## 1. Escolher os tipos de arquivo

```http
GET /allowed-files/
X-API-Key: <chave-da-plataforma>
```

```json
[
  {"id": 1, "name": "Python 3", "extension": "py", "compilable": true},
  {"id": 2, "name": "C", "extension": "c", "compilable": true},
  {"id": 5, "name": "Makefile", "extension": "zip", "compilable": true},
  {"id": 9, "name": "PDF", "extension": "pdf", "compilable": false}
]
```

Use os itens com `compilable: true` em atividades `compilable` e os com `compilable: false` em atividades `simple_file`. Em `allowed_files`, envie o `name` ou a `extension` de cada tipo (`"Python 3"` ou `"py"`), sem diferenciar maiúsculas de minúsculas.

## 2. Criar a atividade

Exige `X-API-Key` **e** `X-Teacher-Token`. A docente precisa ser professor(a) da turma informada.

```http
POST /activities/
Content-Type: application/json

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
  "markdown": true
}
```

Os campos estão detalhados na [referência](../reference/endpoints.md#criar-atividade). Alguns comportamentos importantes:

- **Datas:** envie sempre com fuso (`-03:00`). Sem fuso, a data é interpretada no fuso do servidor. As respostas trazem o horário no fuso do servidor, com deslocamento explícito.
- **Tipo `simple_file`:** cria o exercício no portal, mas `POST /submissions/` recusa entregas para ele. Para correção automática, use `compilable` (padrão).
- **Repetição:** repetir a criação com os mesmos dados devolve a atividade existente com `201`. Qualquer diferença com o mesmo `external_id` devolve `409`.

Depois de criada, a atividade pode ser consultada com `GET /activities/{activity_id}/` e aparece em `GET /activities/`, que lista todas as atividades da plataforma.

## 3. Adicionar anexos (opcional)

Há dois tipos de anexo, enviados pela mesma rota:

| `kind` | Uso | Quem vê |
| --- | --- | --- |
| `statement` | Material do enunciado (PDF, imagem, dados de exemplo). Aparece para download no exercício do portal. | Alunos |
| `compilation` | Arquivo auxiliar que o motor copia para o diretório da submissão antes de compilar (`Makefile`, biblioteca, código de apoio). | Só o motor de correção |

```sh
curl -X POST "$BASE_URL/activities/fctool:activity:42/attachments/" \
  -H "X-API-Key: $API_KEY" \
  -F "external_id=fctool:attachment:42:enunciado" \
  -F "kind=statement" \
  -F "file=@enunciado.pdf"
```

```json
{
  "external_id": "fctool:attachment:42:enunciado",
  "kind": "statement",
  "filename": "enunciado.pdf",
  "size_bytes": 24012,
  "created_at": "2026-09-27T12:01:00-03:00"
}
```

Regras:

- tamanho máximo de **6.000.000 bytes**;
- nome de arquivo com até 150 caracteres, sem `/`, `\`, quebras de linha, caracteres de controle ou espaços nas pontas;
- o nome do arquivo não pode se repetir dentro do mesmo `kind` na atividade, pois é ele que identifica o arquivo no portal e no motor;
- anexos `compilation` não mudam os formatos aceitos em `allowed_files`.

### Listar e baixar anexos

```http
GET /activities/fctool:activity:42/attachments/
GET /activities/fctool:activity:42/attachments/fctool:attachment:42:enunciado/download/
```

A listagem devolve um array com os metadados de cada anexo, em ordem de criação. O download devolve o conteúdo binário com `Content-Disposition: attachment` e o nome original do arquivo.

!!! tip "Intermedeie o download"
    O download exige `X-API-Key`, então o navegador do aluno não pode chamá-lo diretamente. O servidor da plataforma deve baixar o arquivo e repassá-lo. Mostre ao aluno apenas os anexos `statement`.

## 4. Cadastrar casos de teste

```http
POST /activities/fctool:activity:42/test-cases/
Content-Type: application/json

{
  "external_id": "fctool:case:42:1",
  "input": "2 3\n",
  "expected_output": "5\n",
  "timeout_seconds": 5,
  "show_input": true,
  "show_expected_output": true,
  "show_user_output": true
}
```

```json
{
  "external_id": "fctool:case:42:1",
  "activity_id": "fctool:activity:42",
  "created_at": "2026-09-27T12:02:00-03:00"
}
```

- O programa do aluno recebe `input` pela entrada padrão, e sua saída é comparada com `expected_output`.
- Caracteres `\r` são removidos da entrada e da saída esperada. Use `\n` como quebra de linha.
- `timeout_seconds` é o limite de tempo de CPU do caso (inteiro, mínimo `1`, padrão `5`).
- As opções `show_*` controlam o que o aluno vê no portal. Elas valem `false` por padrão.
- Não existe rota para listar os casos; o total aparece em `test_case_count` da atividade.

!!! warning "Pelo menos um caso de teste"
    A API recusa entregas para atividades sem casos de teste. Sem essa proteção, o motor daria nota máxima a qualquer envio.
