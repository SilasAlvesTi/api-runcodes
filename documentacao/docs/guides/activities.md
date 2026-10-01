# Atividades e casos de teste

## Consultar tipos de arquivo

Use esta rota antes de construir a tela de criação de atividade:

```http
GET /allowed-files/
X-API-Key: <platform-token>
```

Resposta:

```json
[
  {"id": 1, "name": "Python 3", "extension": "py", "compilable": true},
  {"id": 2, "name": "C", "extension": "c", "compilable": true},
  {"id": 5, "name": "Makefile", "extension": "zip", "compilable": true}
]
```

Filtre os formatos pelo campo `compilable`: use `true` para atividades `compilable` e `false` para `simple_file`. Envie em `allowed_files` o nome exibido ou a extensão, por exemplo `"Python 3"` ou `"py"`.

## Criar atividade

```http
POST /activities/
X-API-Key: <platform-token>
X-Teacher-Token: <teacher-token>
Content-Type: application/json
```

```json
{
  "external_id": "platform:activity:sum-1",
  "class_id": "runcodes-class-42",
  "title": "Soma de dois números",
  "description": "Leia dois inteiros e imprima a soma.",
  "allowed_files": ["py"],
  "exercise_type": "compilable",
  "starts_at": "2026-10-01T08:00:00-03:00",
  "ends_at": "2026-12-31T23:59:59-03:00",
  "show_before_opening": false,
  "markdown": true
}
```

| Campo | Obrigatório | Descrição |
| --- | :---: | --- |
| `external_id` | sim | ID estável da atividade na plataforma. |
| `class_id` | sim | `class.external_id` retornado pelo vínculo da turma. |
| `title` | sim | Título, entre 5 e 255 caracteres. |
| `description` | não | Enunciado da atividade. Padrão: vazio. |
| `allowed_files` | sim | Lista não vazia de formatos aceitos. |
| `exercise_type` | não | `compilable` (padrão) ou `simple_file`. |
| `starts_at` | sim | Abertura em ISO 8601 com deslocamento de fuso, por exemplo `-03:00`. |
| `ends_at` | sim | Encerramento em ISO 8601 com deslocamento de fuso; deve ser posterior à abertura. |
| `show_before_opening` | não | Mostra atividade antes da abertura. Padrão: `false`. |
| `markdown` | não | Interpreta descrição como Markdown. Padrão: `true`. |

Resposta `201`:

```json
{
  "external_id": "platform:activity:sum-1",
  "class_id": "runcodes-class-42",
  "title": "Soma de dois números",
  "description": "Leia dois inteiros e imprima a soma.",
  "allowed_files": ["py"],
  "exercise_type": "compilable",
  "starts_at": "2026-10-01T08:00:00-03:00",
  "ends_at": "2026-12-31T23:59:59-03:00",
  "show_before_opening": false,
  "markdown": true,
  "test_case_count": 0,
  "created_at": "2026-09-27T12:00:00-03:00"
}
```

!!! warning "Atividades `simple_file`"

    Esse tipo cria o exercício no portal, mas `POST /submissions/` desta API não aceita envios para ele. Para receber e corrigir submissões pela integração, use `compilable`.

Horários são armazenados no fuso configurado do Run.codes e devolvidos com deslocamento explícito. Se a entrada não trouxer deslocamento, a API a interpreta no fuso local configurado; prefira sempre informar o fuso.

A API não oferece alteração nem exclusão de atividades. Planeje os casos de teste e os arquivos auxiliares antes de começar a receber submissões; a API também não oferece alteração ou exclusão deles.

## Adicionar anexos ao exercício

Depois de criar a atividade, envie os arquivos separadamente. O token da professora não é necessário nesta etapa.

```http
POST /activities/{activity_id}/attachments/
X-API-Key: <platform-token>
Content-Type: multipart/form-data
```

| Campo | Obrigatório | Descrição |
| --- | :---: | --- |
| `external_id` | sim | ID estável do anexo dentro da atividade, definido pela plataforma. |
| `kind` | sim | `statement` para anexo do enunciado ou `compilation` para arquivo auxiliar de compilação. |
| `file` | sim | Arquivo binário, com nome de até 150 caracteres e tamanho máximo de 6.000.000 bytes. |

`activity_id` é o `external_id` da atividade. Exemplo com `curl`:

```bash
curl -X POST "$BASE_URL/activities/platform:activity:sum-1/attachments/" \
  -H "X-API-Key: $PLATFORM_TOKEN" \
  -F 'external_id=platform:attachment:sum-1:guide' \
  -F 'kind=statement' \
  -F 'file=@guia.pdf'
```

Resposta `201`:

```json
{
  "external_id": "platform:attachment:sum-1:guide",
  "kind": "statement",
  "filename": "guia.pdf",
  "size_bytes": 24012,
  "created_at": "2026-10-01T12:00:00-03:00"
}
```

Os anexos `statement` são registrados no exercício do portal e aparecem para download no enunciado. Os arquivos `compilation` são registrados como auxiliares e o motor os copia para o diretório da submissão antes da compilação; por exemplo, um `Makefile` ou código de apoio. Eles não são uma submissão do aluno e não alteram os formatos de entrega escolhidos em `allowed_files`. Use um nome de arquivo único por tipo e atividade. A API não substitui nem exclui anexos: repetir o mesmo `external_id` com os mesmos bytes e metadados retorna `201`, enquanto mudar qualquer dado retorna `409`.

Para exibir os anexos na plataforma, consulte `GET /activities/{activity_id}/attachments/` (array com os mesmos campos da resposta acima) e faça o download autenticado por `GET /activities/{activity_id}/attachments/{attachment_id}/download/`. A plataforma deve intermediar o download para o aluno, sem expor sua chave de API no navegador. Exiba ao aluno apenas anexos `statement`; arquivos `compilation` são operacionais.

## Criar caso de teste

```http
POST /activities/{activity_id}/test-cases/
X-API-Key: <platform-token>
Content-Type: application/json
```

```json
{
  "external_id": "platform:case:sum-1:1",
  "input": "2 3\n",
  "expected_output": "5\n",
  "timeout_seconds": 5,
  "show_input": true,
  "show_expected_output": true,
  "show_user_output": true
}
```

| Campo | Obrigatório | Padrão | Descrição |
| --- | :---: | --- | --- |
| `external_id` | sim | — | ID do caso dentro da atividade. |
| `input` | não | `""` | Entrada enviada ao programa. |
| `expected_output` | não | `""` | Saída esperada. |
| `timeout_seconds` | não | `5` | Limite de CPU do caso, em segundos; inteiro maior ou igual a `1`. |
| `show_input` | não | `false` | Exibe a entrada ao aluno. |
| `show_expected_output` | não | `false` | Exibe a saída esperada. |
| `show_user_output` | não | `false` | Exibe a saída produzida pelo aluno. |

Resposta `201`:

```json
{
  "external_id": "platform:case:sum-1:1",
  "activity_id": "platform:activity:sum-1",
  "created_at": "2026-09-27T12:02:00-03:00"
}
```
