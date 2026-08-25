# REST Client

A raiz da API contem um arquivo pronto para a extensao REST Client:

```text
rest-client.http
```

Ele executa o fluxo completo do MVP em ordem:

1. health check;
2. preparacao do storage;
3. listagem de linguagens;
4. criacao do professor;
5. criacao do aluno;
6. criacao da atividade;
7. consulta da atividade;
8. criacao do caso de teste;
9. submissao do codigo;
10. consulta do resultado.

## Como usar

1. Suba o ambiente com `docker compose up --build`.
2. Abra `rest-client.http`.
3. Execute as requisicoes na ordem do arquivo.
4. Na consulta de resultado, aguarde alguns segundos e execute novamente se a submissao ainda estiver em fila.

## Variaveis usadas

```text
@baseUrl = http://localhost:8000/api/v1
@apiKey = dev-api-key

@teacherId = professor-demo
@studentId = aluno-demo
@activityId = atividade-soma-demo
@testCaseId = caso-soma-1
@submissionId = submissao-soma-1
```

## Erro comum: ECONNRESET

Esse erro costuma indicar que o servidor ainda nao esta pronto ou que a conexao foi encerrada enquanto o Docker inicializava os servicos.

Verifique:

```sh
docker compose ps
docker compose logs -f api
```

Depois teste:

```sh
curl http://localhost:8000/api/v1/health/
```
