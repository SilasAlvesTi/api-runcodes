# Fluxo de integração

Ordem recomendada das chamadas, do zero até a nota do aluno. Os exemplos usam `curl` com as variáveis abaixo:

```sh
BASE_URL=http://localhost:8000/api/v1
API_KEY=<chave-da-plataforma>
TEACHER_TOKEN=<token-da-docente>
```

## 1. Verificar a API

```sh
curl "$BASE_URL/health/"
```

```json
{"status": "ok", "service": "runcodes-evaluation-api", "version": "v1"}
```

## 2. Escolher a disciplina

```sh
curl "$BASE_URL/runcodes/courses/" \
  -H "X-API-Key: $API_KEY" \
  -H "X-Teacher-Token: $TEACHER_TOKEN"
```

Guarde o `course_id` da disciplina desejada. Só aparecem disciplinas da universidade da docente.

## 3. Criar a turma (ou vincular uma existente)

```sh
curl -X POST "$BASE_URL/runcodes/classes/" \
  -H "X-API-Key: $API_KEY" \
  -H "X-Teacher-Token: $TEACHER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
        "external_id": "fctool:class:eda-2026-a",
        "course_id": 12,
        "classroom": "Turma A",
        "end_date": "2026-12-31"
      }'
```

A partir daqui, a turma é referenciada por `class.external_id` (`fctool:class:eda-2026-a`).

Se a turma já existir no portal, use `GET /runcodes/classes/` para obter o `runcodes_class_id` e `POST /runcodes/classes/link/` para vinculá-la. Veja [Turmas](guides/classes.md).

## 4. Criar a atividade

```sh
curl "$BASE_URL/allowed-files/" -H "X-API-Key: $API_KEY"

curl -X POST "$BASE_URL/activities/" \
  -H "X-API-Key: $API_KEY" \
  -H "X-Teacher-Token: $TEACHER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
        "external_id": "fctool:activity:42",
        "class_id": "fctool:class:eda-2026-a",
        "title": "Soma de dois números",
        "description": "Leia dois inteiros e imprima a soma.",
        "allowed_files": ["py"],
        "starts_at": "2026-10-01T08:00:00-03:00",
        "ends_at": "2026-12-31T23:59:59-03:00"
      }'
```

## 5. Cadastrar casos de teste e anexos

Pelo menos um caso de teste é obrigatório antes da primeira entrega.

```sh
curl -X POST "$BASE_URL/activities/fctool:activity:42/test-cases/" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"external_id": "fctool:case:42:1", "input": "2 3\n", "expected_output": "5\n"}'
```

Anexos de enunciado e arquivos auxiliares de compilação são opcionais. Veja [Atividades, anexos e casos de teste](guides/activities.md).

## 6. Enviar a entrega do aluno

```sh
curl -X POST "$BASE_URL/submissions/" \
  -H "X-API-Key: $API_KEY" \
  -F "external_id=fctool:submission:98765" \
  -F "activity_id=fctool:activity:42" \
  -F "participant_id=fctool:student:20261234" \
  -F "participant_name=Ana Beatriz Lima" \
  -F "file=@soma.py"
```

A resposta `201` traz `result.status = 0` (na fila). Na primeira entrega do aluno, a API cria o usuário técnico e a matrícula na turma. Veja [Submissões](guides/submissions.md).

## 7. Consultar o resultado

```sh
curl "$BASE_URL/submissions/fctool:submission:98765/" -H "X-API-Key: $API_KEY"
```

Repita a consulta até `result.status` chegar a um estado final (`4`, `5`, `6`, `7`, `8` ou `9`). Para exibir o código enviado, use `GET /submissions/{submission_id}/source/`. Veja [Resultados](guides/results.md).

## O que aparece no portal

| Criado pela API | No portal Run.codes |
| --- | --- |
| Turma (`POST /runcodes/classes/`) | Turma normal da disciplina, com a docente matriculada como professor(a) e código de matrícula próprio. |
| Atividade | Exercício normal da turma, visível para a docente e para os administradores. |
| Anexo `statement` | Arquivo para download no enunciado do exercício. |
| Anexo `compilation` | Arquivo auxiliar de compilação do exercício. |
| Caso de teste | Caso de teste do exercício. |
| Aluno | Usuário técnico matriculado na turma. Ele não precisa acessar o portal. |
| Submissão | Envio (commit) do aluno, corrigido pelo motor de correção do Run.codes. |
