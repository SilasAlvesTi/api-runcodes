# Fluxo de integração

Este é o caminho completo, na ordem recomendada para uma plataforma parceira.

## 1. Preparar a professora e a disciplina

A professora precisa ter uma conta confirmada no Run.codes. O administrador cadastra a universidade e suas disciplinas; a plataforma recebe a chave de API e o token da professora pelo painel administrativo.

## 2. Consultar as disciplinas

```http
GET /runcodes/courses/
X-API-Key: <platform-token>
X-Teacher-Token: <teacher-token>
```

Selecione uma disciplina da universidade da professora e guarde o `course_id`.

## 3. Criar e vincular a turma

```http
POST /runcodes/classes/
X-API-Key: <platform-token>
X-Teacher-Token: <teacher-token>
Content-Type: application/json

{
  "external_id": "plataforma:turma:eda-2026-a",
  "course_id": 12,
  "classroom": "Turma A",
  "end_date": "2026-12-31"
}
```

A resposta retorna `class.external_id`. Esse é o identificador que representa a turma no restante da integração. A turma e a matrícula da professora também aparecem no portal.

Se a turma já tiver sido criada no portal, use `GET /runcodes/classes/` para obter seu `runcodes_class_id` e `POST /runcodes/classes/link/` para vinculá-la. Nesse caminho, a professora precisa estar matriculada na turma como professora.

## 4. Criar a atividade, anexos e casos

Com o `class.external_id`, crie a atividade usando os dois tokens. Depois, se necessário, envie anexos do enunciado e arquivos auxiliares de compilação usando apenas o token da plataforma. Cadastre pelo menos um caso de teste antes de aceitar envios. Veja [Atividades e casos de teste](guides/activities.md).

## 5. Receber a entrega do aluno

Enquanto a atividade estiver aberta, envie o arquivo do aluno para `POST /submissions/` como multipart. Na primeira entrega daquele aluno, informe também o nome dele. A API cria a matrícula automaticamente, mas rejeita uma matrícula que tenha sido banida. Veja [Submissões de alunos](guides/submissions.md).

## 6. Consultar a correção

Uma submissão começa em fila. Consulte seu recurso até que `result.status` seja terminal e apresente a nota ou o feedback ao aluno. Os estados `4` e `5` já possuem nota calculada. Veja [Consultar resultados](guides/results.md).

## Visibilidade no portal

A atividade é criada na turma real do Run.codes e aparece para a professora e administradores como um exercício normal do portal. A turma criada pela API usa as mesmas tabelas do site; os vínculos da integração mantêm a correspondência entre os IDs da plataforma e os IDs internos.
