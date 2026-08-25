# Decisoes Arquiteturais

## 1. API publica generica

A API deixou de expor diretamente conceitos do run.codes legado. O contrato publico agora esta em `/api/v1` e usa termos genericos:

- participantes
- atividades
- casos de teste
- submissoes
- resultados

Essa decisao permite que plataformas diferentes, como o fctool ou outras ferramentas educacionais, consumam a API sem conhecer a estrutura interna do run.codes.

## 2. Legado como implementacao interna

O banco legado, o SeaweedFS e o `compiler-engine` continuam sendo reaproveitados, mas ficam escondidos atras da API.

O consumidor nao precisa enviar `offering_id`, `allowed_file_id`, `user_email`, `exercise_id` ou `commit_id`. A API recebe IDs externos e cria os registros legados necessarios por baixo.

## 3. Tabelas proprias de mapeamento

A API cria tabelas proprias para mapear o mundo externo para o mundo legado:

- `api_clients`
- `api_participants`
- `api_activities`
- `api_test_cases`
- `api_submissions`

Essas tabelas pertencem a API. Elas nao substituem o schema legado; apenas guardam a relacao entre cliente, `external_id` e IDs internos do run.codes.

## 3.1. Escopo por cliente

Cada `X-API-Key` identifica um cliente em `api_clients`.

Os recursos publicos sao unicos por cliente, nao globalmente:

```text
client_id + external_id
```

Isso permite que plataformas diferentes usem IDs sequenciais iguais sem colisao.

## 3.2. Rate limit por cliente

A API aplica rate limit baseado no cliente autenticado pela `X-API-Key`.

Existem dois limites iniciais:

- limite geral por cliente;
- limite especifico para criacao de submissoes.

Essa decisao protege banco, storage e `compiler-engine` contra excesso de chamadas de uma unica plataforma.

## 4. Django + Django REST Framework

A implementacao usa Django 4.2 LTS e Django REST Framework.

O Django 4.2 foi escolhido para manter compatibilidade com o PostgreSQL 12 usado pela imagem legada de desenvolvimento do run.codes.

## 5. Migrations apenas para tabelas da API

Os models legados continuam com `managed = False`, porque a API nao deve assumir propriedade do schema existente do run.codes.

As migrations do Django criam apenas as tabelas `api_*`, que sao metadados da camada nova.

## 6. Reaproveitamento do compiler-engine

O `compiler-engine` nao e chamado por HTTP.

O fluxo permanece:

1. API recebe uma submissao.
2. API grava arquivo no SeaweedFS.
3. API cria `commit` legado com `status = 0`.
4. `compiler-engine` encontra o commit em fila.
5. `compiler-engine` executa e grava resultados.
6. API consulta e traduz o resultado para o contrato `/api/v1`.

## 7. Storage local com SeaweedFS

Nao sera usada AWS no MVP.

A solucao local usa SeaweedFS expondo API S3-compatible, como o ambiente atual do run.codes.

Mesmo sem AWS, a API usa `boto3` para falar com o storage S3-compatible. Isso mantem compatibilidade com o `compiler-engine`, que tambem usa provider S3.

## 8. Paridade com o legado

A API deve evitar criar validacoes adicionais que nao existem no fluxo legado e que possam bloquear dados aceitos pelo run.codes.

Exemplo: campos legados chamados `user_email` sao tratados internamente como identificadores textuais, nao como e-mails obrigatoriamente validos. Na API publica, esse detalhe nem aparece; o consumidor usa `participant_id`.

## 9. Linguagens por nome publico

O consumidor informa `language`, como `python3`, e nao `allowed_file_id`.

A API resolve esse nome para o registro legado correspondente em `allowed_files`.

## 10. Escopo atual do MVP

O MVP cobre:

- health check
- preparacao de buckets locais
- listagem de linguagens
- criacao de participante
- criacao de atividade
- criacao de caso de teste
- submissao por `source_code` ou arquivo
- consulta de resultado

O fluxo demonstrado e:

```text
participant -> activity -> test case -> submission -> compiler-engine -> result
```

## 11. Fora do escopo inicial

Ficaram fora desta etapa:

- autenticacao por usuario final
- quotas e limites de uso
- webhook de resultado
- reprocessamento
- remocao/edicao completa de atividades e casos
- gestao completa de turmas visivel ao consumidor

Esses pontos podem evoluir depois que o contrato minimo estiver estavel.
