# Run.codes Evaluation API

Servico REST de correcao automatica para plataformas educacionais. Ele usa o banco legado do Run.codes, SeaweedFS e o `compiler-engine`, mas registra dados na mesma hierarquia que o portal administrativo exibe:

```text
Universidade -> Disciplina -> Turma -> Matricula -> Atividade -> Submissao
```

O objetivo e que os recursos criados por uma plataforma aparecam no site do Run.codes como estrutura institucional real, sem alterar as tabelas legadas.

## Executar localmente

```sh
cd api
docker compose up --build
```

A API fica em `http://localhost:8000/api/v1/`. As chamadas de negócio usam a chave da plataforma (`X-API-Key`) e a credencial delegada do professor (`X-Teacher-Token`). Apenas `GET /health/` é público.

## Fluxo de uso

```text
universidade -> disciplina -> turma -> participantes -> matriculas
-> atividade -> casos de teste -> submissao -> resultado
```

Os IDs externos são isolados pela plataforma. A credencial docente identifica o professor real do Run.codes e limita as operações às turmas em que ele atua.

Regras importantes:

- participante pertence a uma universidade;
- professor é identificado por uma credencial vinculada a uma conta Run.codes já confirmada, sem criar ou alterar essa conta;
- aluno recebe um usuario tecnico e nao precisa de cadastro no portal neste escopo;
- professor precisa estar matriculado como `teacher` para criar atividade na turma;
- aluno precisa estar matriculado como `student` para submeter codigo;
- antes da submissao, a plataforma pode criar e matricular o aluno de forma explicita;
- uma turma pode conter varias atividades;
- cada nova tentativa exige novo `external_id` de submissao.

## Componentes

- Django/DRF recebe o contrato publico e cria os registros legados;
- PostgreSQL guarda estrutura institucional, commits e resultados;
- SeaweedFS guarda codigo e arquivos de casos de teste;
- `compiler-engine` consome commits em fila e grava a correcao.

## Painel administrativo

O projeto inclui o painel administrativo em `http://localhost:8082`, responsável por cadastrar plataformas, expirar/rotacionar suas chaves e emitir credenciais delegadas de professores.

Materiais de demonstração, documentação de trabalho, contexto e exemplos locais ficam em `materiais/` e não fazem parte da distribuição do repositório.
