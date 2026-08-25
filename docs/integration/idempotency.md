# Idempotencia

A API foi pensada para integracoes entre sistemas. Por isso, os endpoints de criacao usam `external_id` para evitar duplicidade quando a mesma chamada e reenviada.

## Como funciona

Se voce chamar o mesmo `POST` duas vezes com o mesmo `external_id` e a mesma `X-API-Key`, a API retorna o recurso existente.

Isso vale para:

| Recurso | Escopo de unicidade |
| --- | --- |
| Participant | `X-API-Key` + `external_id` |
| Activity | `X-API-Key` + `external_id` |
| Test Case | `external_id` dentro da atividade |
| Submission | `X-API-Key` + `external_id` |

## IDs iguais em plataformas diferentes

Plataformas diferentes podem usar o mesmo `external_id`.

Exemplo:

```text
cliente A cria participant external_id = 123
cliente B cria participant external_id = 123
```

Como cada cliente usa uma API key diferente, a API cria dois participantes separados.

## Recomendacao para gerar IDs

Use IDs deterministicos baseados nos IDs reais da sua plataforma. Como a API key ja separa os clientes, IDs sequenciais sao aceitos.

Exemplos:

```text
42
activity-100
test-case-100-1
submission-100-42-attempt-1
```

Prefixos como `platform:user:42` continuam sendo validos, mas agora sao uma escolha de organizacao da plataforma, nao uma exigencia de seguranca.

## O que sua plataforma deve guardar

Guarde os mesmos IDs enviados para a API.

No minimo:

| Na sua plataforma | Na API |
| --- | --- |
| ID do usuario | `participant.external_id` |
| ID da atividade | `activity.external_id` |
| ID do caso de teste | `test_case.external_id` |
| ID da tentativa/submissao | `submission.external_id` |

## Tentativas do aluno

Se cada tentativa deve ser corrigida separadamente, gere um novo `external_id` para cada submissao.

Exemplo:

```text
platform:submission:activity-100:user-42:attempt-1
platform:submission:activity-100:user-42:attempt-2
platform:submission:activity-100:user-42:attempt-3
```

Se voce reenviar exatamente o mesmo `external_id`, a API vai entender como repeticao da mesma submissao, nao como nova tentativa.
