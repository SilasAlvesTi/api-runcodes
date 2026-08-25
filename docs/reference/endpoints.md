# Endpoints

URL base local:

```text
http://localhost:8000/api/v1
```

## Health

| Metodo | Caminho | Auth | Descricao |
| --- | --- | --- | --- |
| `GET` | `/health/` | Nao | Verifica se a API esta respondendo |

## Sistema

| Metodo | Caminho | Auth | Descricao |
| --- | --- | --- | --- |
| `POST` | `/system/storage/setup/` | Sim | Cria ou valida os buckets locais |

## Linguagens

| Metodo | Caminho | Auth | Descricao |
| --- | --- | --- | --- |
| `GET` | `/languages/` | Sim | Lista linguagens compilaveis disponiveis |

## Participantes

| Metodo | Caminho | Auth | Descricao |
| --- | --- | --- | --- |
| `POST` | `/participants/` | Sim | Cria ou retorna um participante pelo `external_id` |
| `GET` | `/participants/{external_id}/` | Sim | Consulta um participante |

## Atividades

| Metodo | Caminho | Auth | Descricao |
| --- | --- | --- | --- |
| `POST` | `/activities/` | Sim | Cria ou retorna uma atividade pelo `external_id` |
| `GET` | `/activities/{external_id}/` | Sim | Consulta uma atividade |

## Casos de teste

| Metodo | Caminho | Auth | Descricao |
| --- | --- | --- | --- |
| `POST` | `/activities/{activity_id}/test-cases/` | Sim | Cria ou retorna um caso de teste pelo `external_id` dentro da atividade |

## Submissoes

| Metodo | Caminho | Auth | Descricao |
| --- | --- | --- | --- |
| `POST` | `/submissions/` | Sim | Cria ou retorna uma submissao pelo `external_id` |
| `GET` | `/submissions/{external_id}/` | Sim | Consulta uma submissao e seu resultado |
