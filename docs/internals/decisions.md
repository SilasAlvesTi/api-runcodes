# Decisoes tecnicas

Esta pagina registra decisoes relevantes para manutencao da API. Ela nao e necessaria para executar a integracao.

## Contrato publico generico

A API usa participantes, atividades, casos de teste, submissoes e resultados em vez de expor tabelas legadas diretamente.

## Reaproveitamento do legado

O banco legado, o SeaweedFS e o `compiler-engine` sao reaproveitados como implementacao interna.

## Tabelas de mapeamento

A API cria tabelas proprias:

- `api_clients`;
- `api_participants`;
- `api_activities`;
- `api_test_cases`;
- `api_submissions`.

Essas tabelas mapeiam clientes e IDs externos para IDs internos.

## Escopo por cliente

Cada `X-API-Key` pertence a um registro em `api_clients`.

Participantes, atividades e submissoes sao unicos por cliente:

```text
client_id + external_id
```

Esse escopo permite que plataformas diferentes usem IDs sequenciais iguais sem colisao.

## Rate limit

A API aplica limite geral por cliente e limite especifico para criacao de submissoes.

O objetivo e proteger banco, storage e `compiler-engine` de picos acidentais ou integracoes mal configuradas.

## Django 4.2 LTS

Django 4.2 foi escolhido para manter compatibilidade com o PostgreSQL 12 usado pela imagem de desenvolvimento do banco legado.

## Storage local

O MVP nao usa AWS. O ambiente local usa SeaweedFS com API S3-compatible.

## Paridade com o legado

A API evita regras extras que nao existem no fluxo web atual, para reduzir divergencias entre a nova camada HTTP e o comportamento ja validado pelo run.codes.
