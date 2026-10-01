# Run.codes API

<p class="lead">Referência para plataformas educacionais que desejam criar exercícios no Run.codes e usar sua correção automática.</p>

A API conecta uma plataforma parceira — como um LMS ou sistema acadêmico — ao fluxo real do Run.codes. A professora continua trabalhando com sua universidade, disciplina e turma no portal; a plataforma cria exercícios vinculados a essa turma, recebe os arquivos dos alunos e consulta os resultados da correção.

## O que a API resolve

| A plataforma faz | A API garante |
| --- | --- |
| Usa token docente para identificar a professora, ID real para escolher a turma e IDs próprios para atividade, aluno e tentativa. | Isolamento entre plataformas e mapeamento para os registros do Run.codes. |
| Cria exercícios e casos de teste. | Exercícios reais, visíveis no portal do Run.codes dentro da turma correta. |
| Envia um arquivo de um aluno durante o prazo da atividade. | Criação técnica do aluno e matrícula automática na primeira entrega, seguida do enfileiramento para correção. |
| Consulta uma tentativa ou seu histórico. | Estado da compilação, nota, quantidade de casos corretos e resultado por caso. |

## Fluxo em uma linha

```text
turma criada no Run.codes → vínculo da turma → atividade → casos de teste → upload → resultado
```

## Limites intencionais

!!! note "A estrutura institucional não é criada pela API"

    Universidade, disciplina, turma e matrícula da professora pertencem ao portal do Run.codes. A API não possui rotas para criá-las artificialmente.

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
