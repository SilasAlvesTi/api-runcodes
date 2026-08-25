# Como a API processa

Esta pagina descreve o funcionamento interno apenas no nivel necessario para diagnostico e operacao.

## Componentes

| Componente | Responsabilidade |
| --- | --- |
| Django API | Recebe chamadas HTTP e cria registros de integracao |
| PostgreSQL legado | Guarda atividades, commits e resultados |
| SeaweedFS | Guarda arquivos submetidos e arquivos dos casos de teste |
| compiler-engine | Executa codigo e grava resultados |

## Criacao de atividade

Quando a API recebe uma atividade, ela cria internamente:

- `course`;
- `offering`;
- `exercise`;
- vinculo com a linguagem permitida.

O cliente externo continua vendo apenas `activity`.

Todas as buscas por participantes, atividades e submissoes sao filtradas pelo cliente autenticado via `X-API-Key`.

## Criacao de caso de teste

Quando a API recebe um caso de teste, ela:

1. cria um `exercise_case`;
2. calcula os hashes de entrada e saida;
3. salva entrada e saida no bucket de casos;
4. atualiza a atividade interna para indicar mudanca nos casos.

## Criacao de submissao

Quando a API recebe uma submissao, ela:

1. valida participante, atividade e extensao;
2. garante que o aluno esta matriculado na oferta interna;
3. cria um `commit`;
4. salva o arquivo no bucket de commits;
5. coloca o commit em fila.

O `compiler-engine` identifica a fila pelo banco, processa o arquivo e grava o resultado.

## Consulta

Ao consultar uma submissao, a API le o `commit` e os resultados por caso. Quando possivel, traduz IDs internos dos casos para os `external_id` enviados pelo cliente.
