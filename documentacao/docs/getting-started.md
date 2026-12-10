# Pré-requisitos e identificadores

## O que precisa existir antes da primeira chamada

| Responsável | O que deve existir |
| --- | --- |
| Administrador do Run.codes | Universidade e disciplinas cadastradas no portal. |
| Docente | Conta confirmada no Run.codes, com perfil de professor(a), na universidade da disciplina. |
| Administrador da integração | Plataforma cadastrada no painel administrativo, com uma chave `X-API-Key` emitida. |
| Administrador da integração | Credencial `X-Teacher-Token` emitida para a combinação plataforma + docente. |
| Plataforma parceira | Um esquema de IDs estáveis para turmas, atividades, anexos, casos de teste, alunos e submissões. |

A turma **não** precisa existir: ela pode ser criada pela API ou criada no portal e depois vinculada.

## Identificadores da plataforma (`external_id`)

A plataforma escolhe os identificadores dos recursos que cria. Eles são strings de até 255 caracteres e são a forma de referenciar o recurso em todas as chamadas seguintes.

| Recurso | Exemplo | Escopo de unicidade |
| --- | --- | --- |
| Turma | `fctool:class:eda-2026-a` | Plataforma |
| Atividade | `fctool:activity:42` | Plataforma |
| Anexo | `fctool:attachment:42:enunciado` | Atividade |
| Caso de teste | `fctool:case:42:1` | Atividade |
| Aluno | `fctool:student:20261234` | Plataforma |
| Submissão | `fctool:submission:98765` | Plataforma |

Regras práticas:

- **Não use `/`** nos IDs. Vários IDs aparecem no caminho da URL (`/activities/{activity_id}/`) e uma barra, mesmo codificada como `%2F`, impede o roteamento. Caracteres como `:`, `-`, `_` e `.` funcionam sem codificação; outros caracteres reservados (espaço, `?`, `#`, `%`) precisam ser codificados na URL.
- **IDs são chaves de idempotência.** Repetir uma criação com o mesmo ID e os mesmos dados devolve o recurso existente; com dados diferentes, devolve `409`. Veja [Idempotência](reference/errors.md#idempotencia).
- **Cada tentativa do aluno precisa de um ID de submissão novo.** Reutilizar o ID devolve a tentativa antiga e não gera nova correção.
- **O ID do aluno deve ser o mesmo em todas as turmas da mesma universidade.** O aluno fica associado à universidade da primeira entrega.

## Identificadores obtidos da API

| Dado | Onde obter | Para que serve |
| --- | --- | --- |
| `course_id` | [`GET /runcodes/courses/`](reference/endpoints.md#listar-disciplinas) | Criar uma turma. |
| `runcodes_class_id` | [`GET /runcodes/classes/`](reference/endpoints.md#listar-turmas-da-docente) | Vincular uma turma criada no portal. |
| `class.external_id` | [`POST /runcodes/classes/`](reference/endpoints.md#criar-turma) ou [`POST /runcodes/classes/link/`](reference/endpoints.md#vincular-turma-existente) | Enviar como `class_id` ao criar atividades. |
| Tipos de arquivo | [`GET /allowed-files/`](reference/endpoints.md#listar-tipos-de-arquivo) | Preencher `allowed_files` da atividade. |

## Tokens

A integração usa dois tokens, emitidos no painel administrativo:

```text
X-API-Key        identifica a plataforma; exigido em todas as rotas, exceto /health/
X-Teacher-Token  identifica a docente; exigido nas rotas de disciplinas, turmas e criação de atividade
```

Os tokens devem ficar **somente no servidor** da plataforma, nunca no navegador ou no aplicativo do aluno. Detalhes em [Autenticação](authentication.md).
