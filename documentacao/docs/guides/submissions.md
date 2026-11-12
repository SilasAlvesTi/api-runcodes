# Submissões de alunos

Uma submissão é uma tentativa de um aluno em uma atividade: um único arquivo enviado para correção automática.

## Enviar

A rota aceita somente `multipart/form-data`. Não defina o cabeçalho `Content-Type` manualmente: deixe a biblioteca HTTP gerar o *boundary*.

```sh
curl -X POST "$BASE_URL/submissions/" \
  -H "X-API-Key: $API_KEY" \
  -F "external_id=fctool:submission:98765" \
  -F "activity_id=fctool:activity:42" \
  -F "participant_id=fctool:student:20261234" \
  -F "participant_name=Ana Beatriz Lima" \
  -F "file=@soma.py"
```

| Campo | Obrigatório | Descrição |
| --- | :---: | --- |
| `external_id` | sim | ID novo para esta tentativa (até 255 caracteres). |
| `activity_id` | sim | `external_id` da atividade. |
| `participant_id` | sim | ID estável do aluno na plataforma (até 255 caracteres). |
| `participant_name` | na 1ª entrega | Nome exibido do aluno. Obrigatório só na primeira entrega daquele `participant_id`. |
| `file` | sim | Arquivo do aluno, com extensão e até **1.000.000 bytes**. |

A resposta `201` é imediata e não espera a correção:

```json
{
  "external_id": "fctool:submission:98765",
  "activity_id": "fctool:activity:42",
  "participant_id": "fctool:student:20261234",
  "filename": "soma.py",
  "created_at": "2026-10-02T14:10:00-03:00",
  "result": {
    "status": 0,
    "corrects": 0,
    "score": 0.0,
    "compiled": null,
    "compiled_message": null,
    "compiled_error": "",
    "cases": []
  }
}
```

`status: 0` significa "na fila". Acompanhe a correção como descrito em [Resultados](results.md).

## Validações

Antes de colocar a submissão na fila, a API verifica, nesta ordem:

1. a atividade existe e pertence à plataforma;
2. o arquivo tem no máximo 1.000.000 bytes;
3. o nome do arquivo tem extensão e até 255 caracteres (só o nome é considerado, sem diretórios);
4. a extensão está entre os `allowed_files` da atividade;
5. se o `external_id` já existe, os dados são idênticos; nesse caso devolve a submissão original e não verifica o restante;
6. a atividade é `compilable`;
7. a atividade está aberta: já passou de `starts_at`, ainda não chegou a `ends_at` e não foi removida no portal;
8. a atividade tem pelo menos um caso de teste;
9. o aluno é da mesma universidade da turma e não tem matrícula banida.

Todas as falhas respondem `400`, exceto o conflito de ID (`409`). Inclusive uma atividade inexistente responde `400`, não `404`. Mensagens em [Erros](../reference/errors.md#submissoes).

## O aluno na primeira entrega

O aluno não é cadastrado antes. Na primeira entrega de um `participant_id`:

- a API cria um usuário técnico no Run.codes com o `participant_name` informado;
- o aluno fica associado à universidade da turma;
- a API cria a matrícula do aluno na turma.

Nas entregas seguintes, `participant_name` pode ser omitido. Se for enviado, é ignorado: o nome não é atualizado. Quando o mesmo aluno entrega em outra turma da mesma universidade, a matrícula nessa turma também é criada automaticamente. Já uma entrega em turma de **outra** universidade é recusada.

Se a docente banir o aluno da turma no portal, as novas entregas são recusadas. A API nunca reativa uma matrícula banida.

## Atividades com Makefile (ZIP)

Para uma atividade cujo tipo de arquivo é **Makefile** (extensão `zip`), envie um único `.zip` com o `Makefile` e os fontes na raiz. O motor executa `make all` para compilar e `make -s run` para cada caso de teste. Arquivos auxiliares fixos podem ser cadastrados como anexos `compilation`, para que o aluno não precise enviá-los.

## Novas tentativas e retentativas

| Situação | O que fazer |
| --- | --- |
| O aluno enviou uma nova versão | Gere um **novo** `external_id`. |
| A requisição falhou na rede e você não sabe se chegou | Repita com o **mesmo** `external_id`, os mesmos campos e os mesmos bytes do arquivo. |

Uma repetição idêntica devolve a submissão original com `201`, mesmo depois do prazo. Reutilizar o ID com outro arquivo, aluno, atividade ou nome devolve `409`.

## Limite de envio

Além do limite geral, a criação de submissões tem um limite próprio por plataforma (padrão de `20/min`). Quando o limite é atingido, a resposta é `429` com `Retry-After`. Para picos de entrega perto do prazo, use uma fila no lado da plataforma. Veja [Limites de requisição](../reference/errors.md#limites-de-requisicao).
