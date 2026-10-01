# Fluxo de integração

Este é o caminho completo, na ordem recomendada para uma plataforma parceira.

## 1. Preparar a professora e a turma

A professora entra no portal Run.codes, cria ou utiliza sua turma e precisa estar matriculada nela como professora. Essas informações não são enviadas pela API.

## 2. Consultar as turmas reais

```http
GET /runcodes/classes/
X-API-Key: <platform-token>
X-Teacher-Token: <teacher-token>
```

Selecione um item da resposta e guarde o `runcodes_class_id`.

## 3. Vincular a turma

```http
POST /runcodes/classes/link/
X-API-Key: <platform-token>
X-Teacher-Token: <teacher-token>
Content-Type: application/json

{"runcodes_class_id": 42}
```

A resposta retorna `class.external_id`. Esse é o identificador que representa a turma no restante da integração.

## 4. Criar a atividade, anexos e casos

Com o `class.external_id`, crie a atividade usando os dois tokens. Depois, se necessário, envie anexos do enunciado e arquivos auxiliares de compilação usando apenas o token da plataforma. Cadastre pelo menos um caso de teste antes de aceitar envios. Veja [Atividades e casos de teste](guides/activities.md).

## 5. Receber a entrega do aluno

Enquanto a atividade estiver aberta, envie o arquivo do aluno para `POST /submissions/` como multipart. Na primeira entrega daquele aluno, informe também o nome dele. A API cria a matrícula automaticamente, mas rejeita uma matrícula que tenha sido banida. Veja [Submissões de alunos](guides/submissions.md).

## 6. Consultar a correção

Uma submissão começa em fila. Consulte seu recurso até que `result.status` seja terminal e apresente a nota ou o feedback ao aluno. Os estados `4` e `5` já possuem nota calculada. Veja [Consultar resultados](guides/results.md).

## Visibilidade no portal

A atividade é criada na turma real do Run.codes e aparece para a professora e administradores como um exercício normal do portal. A integração mantém apenas referências entre os IDs da plataforma e os IDs internos; ela não cria turmas fictícias.
