# Run.codes API

<p class="lead">Referência para plataformas educacionais que desejam criar exercícios no Run.codes e usar sua correção automática.</p>

A API conecta uma plataforma parceira — como um LMS ou sistema acadêmico — ao fluxo real do Run.codes. O administrador cadastra a universidade e as disciplinas; a professora pode criar uma turma pela API ou pelo portal. A plataforma cria exercícios vinculados à turma, recebe os arquivos dos alunos e consulta os resultados da correção.

## O que a API resolve

| A plataforma faz | A API garante |
| --- | --- |
| Usa token docente para identificar a professora, escolhe uma disciplina e cria uma turma, ou vincula uma turma existente. | Isolamento entre plataformas e mapeamento para os registros do Run.codes. |
| Cria exercícios e casos de teste. | Exercícios reais, visíveis no portal do Run.codes dentro da turma correta. |
| Envia um arquivo de um aluno durante o prazo da atividade. | Criação técnica do aluno e matrícula automática na primeira entrega, seguida do enfileiramento para correção. |
| Consulta uma tentativa ou seu histórico. | Estado da compilação, nota, quantidade de casos corretos e resultado por caso. |

## Fluxo em uma linha

```text
disciplina existente → criação ou vínculo da turma → atividade → casos de teste → upload → resultado
```

## Limites intencionais

!!! note "Universidades e disciplinas são cadastradas pelo administrador"

    A API cria turmas reais e matricula a professora nas mesmas tabelas usadas pelo portal. Também permite vincular uma turma já criada no site. Universidade e disciplina precisam existir antes da criação da turma.

!!! note "A submissão é sempre um arquivo"

    `POST /submissions/` aceita somente `multipart/form-data`. Não há envio de código-fonte em JSON.

!!! note "O aluno não precisa ter conta no portal"

    Na primeira entrega, a plataforma informa o ID e nome do aluno. A API cria o usuário técnico e a matrícula naquela turma. Esse usuário existe para a correção; o aluno não precisa acessar o portal.

## Endereço base

| Ambiente | URL |
| --- | --- |
| Desenvolvimento local | `http://localhost:8000/api/v1` |

## Próximos passos

1. Leia [Pré-requisitos e dados](getting-started.md).
2. Configure os headers em [Autenticação](authentication.md).
3. Siga o [Fluxo de integração](workflow.md).
4. Consulte [Endpoints](reference/endpoints.md) durante a implementação.
