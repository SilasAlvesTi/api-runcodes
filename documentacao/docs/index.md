# Run.codes API

A Run.codes API permite que uma plataforma educacional (LMS, sistema acadêmico, ambiente de exercícios) use a correção automática de código do Run.codes sem que docentes e alunos precisem acessar o portal.

Com a API, a plataforma parceira:

- consulta as disciplinas da universidade da docente e cria turmas, ou vincula turmas que já existem no portal;
- cria exercícios, anexos e casos de teste nessas turmas;
- envia os arquivos dos alunos para correção;
- consulta nota, compilação e resultado de cada caso de teste;
- recupera o arquivo enviado ou o código-fonte para exibição.

Tudo o que a API cria fica gravado nas mesmas tabelas e no mesmo armazenamento do portal. Uma turma ou atividade criada pela integração aparece no Run.codes como qualquer outra.

## Fluxo resumido

```text
disciplina (cadastrada pelo administrador)
  └─ turma ............ POST /runcodes/classes/  ou  POST /runcodes/classes/link/
      └─ atividade .... POST /activities/
          ├─ anexos ... POST /activities/{activity_id}/attachments/
          ├─ casos .... POST /activities/{activity_id}/test-cases/
          └─ entregas . POST /submissions/  →  GET /submissions/{submission_id}/
```

O passo a passo completo está em [Fluxo de integração](workflow.md).

## Endereço base

| Ambiente | URL base |
| --- | --- |
| Desenvolvimento local | `http://localhost:8000/api/v1` |

Todas as rotas desta documentação são relativas a essa URL e **terminam com barra** (`/activities/`, não `/activities`).

## O que a API não faz

!!! note "Universidades e disciplinas são cadastradas pelo administrador do Run.codes"
    A API cria turmas, mas só dentro de disciplinas que já existem e pertencem à universidade da docente.

!!! note "Não há edição nem exclusão"
    Turmas, atividades, anexos, casos de teste e submissões só podem ser criados e consultados. Planeje a atividade, inclusive os casos de teste, antes de abrir as entregas.

!!! note "Submissões são sempre arquivos"
    `POST /submissions/` aceita somente `multipart/form-data`. Não existe envio de código-fonte em JSON.

!!! note "O aluno não tem login"
    Na primeira entrega, a API cria um usuário técnico e a matrícula na turma. Esse usuário existe só para a correção.

## Por onde começar

1. [Pré-requisitos e identificadores](getting-started.md): o que precisa existir antes da primeira chamada.
2. [Autenticação](authentication.md): os dois tokens e quando cada um é exigido.
3. [Fluxo de integração](workflow.md): a ordem das chamadas.
4. Guias de implementação: [Turmas](guides/classes.md), [Atividades](guides/activities.md), [Submissões](guides/submissions.md) e [Resultados](guides/results.md).
5. [Referência de endpoints](reference/endpoints.md) e [Erros e limites](reference/errors.md) para consultar durante o desenvolvimento.
