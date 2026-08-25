# Autenticacao

A API usa uma chave enviada no header `X-API-Key`.

Essa chave identifica o cliente integrador. Todos os recursos criados pela plataforma ficam associados ao cliente autenticado.

```text
X-API-Key: dev-api-key
```

No ambiente local, a migration cria um cliente de desenvolvimento com a chave:

```text
dev-api-key
```

Todos os endpoints exigem esse header, exceto:

```text
GET /api/v1/health/
```

## Exemplo

```sh
curl http://localhost:8000/api/v1/languages/ \
  -H "X-API-Key: dev-api-key"
```

## Resposta quando a chave esta ausente ou invalida

```json
{
  "detail": "Invalid or missing API key."
}
```

## Escopo dos dados

O mesmo `external_id` pode existir em clientes diferentes.

Exemplo:

```text
cliente A + external_id 123
cliente B + external_id 123
```

Esses dois registros sao diferentes, porque a API sempre filtra os dados pelo cliente associado a chave.

## Criar um novo cliente

Para criar uma chave para outra plataforma:

```sh
docker compose exec api python manage.py create_api_client --name "Minha plataforma"
```

O comando imprime a chave gerada. Guarde essa chave com seguranca, porque a API armazena apenas o hash.

Tambem e possivel informar uma chave manualmente:

```sh
docker compose exec api python manage.py create_api_client \
  --name "Minha plataforma" \
  --api-key "minha-chave-secreta"
```
