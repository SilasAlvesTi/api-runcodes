# Run.codes Evaluation API

Integre avaliacao automatica de codigo a sua plataforma sem precisar conhecer a estrutura interna do run.codes.

A API recebe participantes, atividades, casos de teste e submissoes. Depois disso, processa o codigo com o `compiler-engine` e disponibiliza o resultado por HTTP.

## Para quem e esta documentacao

Esta documentacao foi escrita para desenvolvedores que querem conectar uma plataforma educacional, LMS, sistema interno de cursos ou ferramenta academica a API de avaliacao.

Voce deve conseguir responder rapidamente:

- quais endpoints chamar;
- em qual ordem chamar;
- quais campos enviar;
- como tratar respostas e erros;
- como consultar o resultado de uma submissao;
- o que sua plataforma precisa armazenar.

## Fluxo de integracao

```text
1. Cadastrar participantes
2. Criar atividade
3. Cadastrar casos de teste
4. Enviar submissao
5. Consultar resultado
```

## URL base local

```text
http://localhost:8000/api/v1
```

## Comece por aqui

1. Leia a [visao geral da integracao](integration/overview.md).
2. Execute o [passo a passo](integration/step-by-step.md).
3. Teste chamadas reais no [playground](playground.md).
4. Consulte os [contratos](reference/contracts.md) durante a implementacao.
5. Use o [fluxo completo](examples/full-flow.md) como referencia pratica.

## Estado atual da API

O MVP ja permite:

- criar participantes;
- criar atividades de programacao;
- cadastrar casos de teste;
- enviar codigo-fonte por JSON;
- enviar arquivo por multipart;
- consultar resultado final e resultados por caso.

No momento, a API nao clona repositorios GitHub automaticamente. A plataforma integradora deve enviar o codigo-fonte ou o arquivo da submissao.
