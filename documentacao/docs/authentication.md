# Autenticação

## Token da plataforma

Todas as rotas protegidas exigem a chave da plataforma no header abaixo:

```http
X-API-Key: <token-da-plataforma>
```

O token identifica a plataforma parceira, delimita seus registros e é a base dos limites de requisição. Ele é emitido no dashboard administrativo e pode ter data de expiração.

## Token da professora

As operações que alteram ou consultam a estrutura acadêmica exigem também:

```http
X-Teacher-Token: <token-da-professora>
```

Esse token só é válido para uma professora confirmada no Run.codes e para a plataforma que o emitiu. Ele não substitui a chave da plataforma.

## Matriz de headers

| Operação | `X-API-Key` | `X-Teacher-Token` |
| --- | :---: | :---: |
| Health check | — | — |
| Tipos de arquivo | obrigatório | — |
| Listar disciplinas; listar, criar ou vincular turmas | obrigatório | obrigatório |
| Criar atividade | obrigatório | obrigatório |
| Listar/consultar atividades | obrigatório | — |
| Criar caso de teste | obrigatório | — |
| Criar ou consultar submissão | obrigatório | — |

## Falhas de autenticação

Uma chave ausente, inválida, inativa ou expirada produz `403`:

```json
{"detail": "Invalid or missing API key."}
```

Um token docente inválido, revogado ou associado a outra plataforma também produz `403`:

```json
{"detail": "Invalid, inactive, or mismatched teacher token."}
```

!!! tip "Não envie e-mail da professora nos payloads"

    A API identifica a professora pelo `X-Teacher-Token`. O e-mail não é um mecanismo de autorização no contrato público.
