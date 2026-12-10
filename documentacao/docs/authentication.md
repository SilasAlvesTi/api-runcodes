# Autenticação

A API usa dois tokens enviados em cabeçalhos HTTP. Não há sessão, cookie nem OAuth.

## Chave da plataforma — `X-API-Key`

```http
X-API-Key: <chave-da-plataforma>
```

- Exigida em todas as rotas, exceto `GET /health/`.
- Identifica a plataforma parceira. Cada plataforma só enxerga os recursos que ela própria criou ou vinculou; um ID de outra plataforma responde `404`.
- É a base dos [limites de requisição](reference/errors.md#limites-de-requisicao).
- Emitida no painel administrativo, sempre com data de expiração. Depois dessa data, a API responde `403`. A chave também pode ser desativada ou renovada no painel. Renovar a chave não afeta os recursos já criados pela plataforma.

## Token da docente — `X-Teacher-Token`

```http
X-Teacher-Token: <token-da-docente>
```

- Exigido nas operações que dependem da estrutura acadêmica da docente: listar disciplinas, listar/criar/vincular turmas e criar atividades.
- Só vale junto com a `X-API-Key` da plataforma para a qual foi emitido.
- A conta correspondente precisa estar confirmada no Run.codes e ter perfil de professor(a).
- A API identifica a docente **somente** por esse token. Não envie o e-mail dela nos payloads.

## Cabeçalhos por rota

| Método | Rota | `X-API-Key` | `X-Teacher-Token` |
| --- | --- | :---: | :---: |
| `GET` | `/health/` | — | — |
| `GET` | `/allowed-files/` | ✔ | — |
| `GET` | `/runcodes/courses/` | ✔ | ✔ |
| `GET` | `/runcodes/classes/` | ✔ | ✔ |
| `POST` | `/runcodes/classes/` | ✔ | ✔ |
| `POST` | `/runcodes/classes/link/` | ✔ | ✔ |
| `GET` | `/activities/` | ✔ | — |
| `POST` | `/activities/` | ✔ | ✔ |
| `GET` | `/activities/{activity_id}/` | ✔ | — |
| `GET` | `/activities/{activity_id}/attachments/` | ✔ | — |
| `POST` | `/activities/{activity_id}/attachments/` | ✔ | — |
| `GET` | `/activities/{activity_id}/attachments/{attachment_id}/download/` | ✔ | — |
| `POST` | `/activities/{activity_id}/test-cases/` | ✔ | — |
| `GET` | `/activities/{activity_id}/submissions/` | ✔ | — |
| `POST` | `/submissions/` | ✔ | — |
| `GET` | `/submissions/{submission_id}/` | ✔ | — |
| `GET` | `/submissions/{submission_id}/file/` | ✔ | — |
| `GET` | `/submissions/{submission_id}/source/` | ✔ | — |

Enviar `X-Teacher-Token` onde ele não é exigido não causa erro: o cabeçalho é ignorado.

!!! info "Depois de criada, a atividade pertence à plataforma"
    Anexos, casos de teste, submissões e consultas usam só a `X-API-Key`. Qualquer serviço da plataforma pode operar sobre a atividade, sem precisar do token da docente que a criou.

## Falhas de autenticação

As duas falhas respondem `403 Forbidden`. A chave da plataforma é verificada primeiro.

Chave ausente, inválida, inativa ou expirada:

```json
{"detail": "Invalid or missing API key."}
```

Token da docente ausente, inválido, revogado, emitido para outra plataforma, ou de uma conta não confirmada ou sem perfil de professor(a):

```json
{"detail": "Invalid, inactive, or mismatched teacher token."}
```

A API não tem rota para recuperar um token perdido. Nesse caso, o administrador emite um novo no painel.
