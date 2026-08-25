# Visao geral da integracao

A Run.codes Evaluation API funciona como um servico de correcao automatica.

Sua plataforma continua responsavel pela experiencia do usuario: cadastro, tela da atividade, permissao, calendario, exibicao de notas e historico. A API fica responsavel por receber o codigo, executar os testes e devolver o resultado.

## Responsabilidades da sua plataforma

Sua plataforma deve:

- gerar IDs estaveis para participantes, atividades, casos de teste e submissoes;
- usar uma API key propria para isolar seus dados;
- cadastrar professores e alunos na API;
- criar atividades com linguagem e periodo de validade;
- cadastrar os casos de teste;
- enviar o codigo do aluno;
- consultar o resultado e salvar/exibir a nota.

## Responsabilidades da API

A API deve:

- aceitar recursos por IDs externos;
- aplicar rate limit por cliente;
- preparar a estrutura interna necessaria para execucao;
- salvar arquivos e casos de teste no storage local;
- colocar submissoes na fila de processamento;
- traduzir resultados internos para um contrato publico.

## Recursos principais

| Recurso | O que representa | Exemplo de `external_id` |
| --- | --- | --- |
| Participant | Professor ou aluno | `42` |
| Activity | Atividade avaliavel | `activity-100` |
| Test Case | Entrada e saida esperada | `test-case-100-1` |
| Submission | Codigo enviado por aluno | `submission-100-42-1` |

## Ordem recomendada

```text
POST /participants/                     professor
POST /participants/                     aluno
POST /activities/                       atividade
POST /activities/{id}/test-cases/       casos de teste
POST /submissions/                      submissao
GET  /submissions/{id}/                 resultado
```

## Modelo de execucao

O processamento e assincrono do ponto de vista do cliente.

Ao criar uma submissao, a API retorna imediatamente o recurso criado. O resultado pode estar em fila naquele momento. A plataforma deve consultar a submissao novamente ate encontrar um status final.
