# Conceitos

## Participant

Um participante representa uma pessoa conhecida pelo sistema consumidor.

Pode ter papel:

| Role | Uso |
| --- | --- |
| `teacher` | Cria atividades |
| `student` | Envia submissoes |

O consumidor envia um `external_id`. A API cria internamente um usuario legado compativel com o banco do run.codes.

Esse `external_id` e interpretado dentro do cliente autenticado pela `X-API-Key`.

## Activity

Uma atividade representa uma tarefa de programacao avaliavel automaticamente.

Ela possui:

- titulo;
- descricao;
- linguagem;
- data de abertura;
- data de encerramento;
- professor criador.

Internamente, a API cria `course`, `offering`, `exercise` e `allowed_files_exercises`, mas esses conceitos nao aparecem no contrato publico.

## Test Case

Um caso de teste contem entrada e saida esperada.

No contrato publico, ele pertence a uma atividade.

Internamente, a API cria um `exercise_case` legado e salva os arquivos de entrada/saida no SeaweedFS.

## Submission

Uma submissao representa o codigo enviado por um participante para uma atividade.

A API aceita:

- `source_code` em JSON junto com `filename`; ou
- upload de arquivo via multipart.

Internamente, a API cria um `commit` legado, salva o arquivo no storage e coloca o commit na fila para o `compiler-engine`.

## Result

O resultado e consultado pela submissao.

Enquanto o `compiler-engine` ainda nao finalizou, o resultado pode aparecer em fila, compilando ou executando.

Quando finaliza, a API retorna:

- status geral;
- quantidade de casos corretos;
- nota;
- informacoes de compilacao;
- resultado por caso de teste.

## External ID

`external_id` e o identificador controlado pelo sistema consumidor.

Ele deve ser estavel dentro da plataforma que esta integrando. Exemplos:

```text
3
activity-205
submission-205-3-1
```

A API usa esse ID junto com a API key para garantir idempotencia nas criacoes.

Isso significa que dois clientes diferentes podem usar o mesmo `external_id` sem colisao.
