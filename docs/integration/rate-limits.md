# Rate limits

A API aplica limites de requisicao por cliente integrador.

O cliente e identificado pela chave enviada em:

```text
X-API-Key
```

Isso significa que uma plataforma nao consome o limite de outra.

## Limites locais padrao

| Limite | Padrao | Aplicacao |
| --- | --- | --- |
| Geral por cliente | `120/min` | Todos os endpoints protegidos |
| Submissoes por cliente | `20/min` | `POST /submissions/` |

O endpoint `GET /health/` nao exige API key e nao usa o limite por cliente.

## Quando o limite e excedido

A API retorna:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 30
```

```json
{
  "detail": "Rate limit exceeded.",
  "retry_after_seconds": 30
}
```

## Como o cliente deve reagir

Ao receber `429`, a plataforma deve:

1. ler `retry_after_seconds` ou o header `Retry-After`;
2. aguardar esse tempo;
3. reenviar a requisicao se ainda fizer sentido para o usuario.

Para polling de resultado, evite consultar em intervalos muito curtos. Uma boa estrategia inicial e aguardar 2 segundos entre consultas.

## Configuracao

Os limites podem ser ajustados por variaveis de ambiente:

```text
RUNCODES_RATE_LIMIT_CLIENT=120/min
RUNCODES_RATE_LIMIT_SUBMISSIONS=20/min
```

Formatos aceitos seguem o padrao do Django REST Framework, como:

```text
60/min
1000/hour
5000/day
```
