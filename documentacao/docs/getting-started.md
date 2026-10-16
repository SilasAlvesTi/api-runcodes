# Pré-requisitos e dados

Antes da primeira chamada, cada parte do fluxo deve estar no sistema responsável por ela.

## Responsabilidades

| Responsável | O que deve existir |
| --- | --- |
| Administrador da integração | Plataforma cadastrada no dashboard e token de plataforma emitido. |
| Administrador do Run.codes | Universidade e disciplinas cadastradas. |
| Professora | Conta confirmada e perfil de professora; a turma pode ser criada pela API ou pelo portal. |
| Dashboard administrativo | Credencial docente emitida para a combinação plataforma + professora. |
| Plataforma parceira | IDs estáveis para atividades, alunos, casos de teste e tentativas. |

## Dados que a plataforma escolhe

A plataforma é dona dos identificadores `external_id`. Eles são strings com até 255 caracteres. IDs de turma, atividade, aluno e submissão são únicos dentro da plataforma; o ID de caso de teste é único dentro de cada atividade.

| Dado | Exemplo | Regra |
| --- | --- | --- |
| ID da turma | `platform:class:eda-2026-a` | Um ID por turma criada pela API. |
| ID da atividade | `platform:activity:algorithms:42` | Um ID por atividade. |
| ID do caso de teste | `platform:case:42:public-1` | Único dentro da atividade. |
| ID do aluno | `platform:student:20261234` | Estável entre todas as entregas do aluno na plataforma e associado a uma universidade. |
| ID da submissão | `platform:submission:98765` | Uma nova tentativa exige um novo ID. |

!!! warning "Não reutilize IDs de submissão"

    Repetir um `external_id` de submissão retorna a tentativa já criada; não gera uma nova correção. Gere um ID novo a cada entrega do aluno.

## Dados obtidos da API

| Dado | Origem | Uso posterior |
| --- | --- | --- |
| `course_id` | `GET /runcodes/courses/` | Escolher a disciplina para criar uma turma. |
| `class.external_id` | `POST /runcodes/classes/` | Enviar como `class_id` ao criar a atividade. |
| `runcodes_class_id` | `GET /runcodes/classes/` | Escolher uma turma criada no portal, se for usar o vínculo de turma existente. |
| `class.external_id` | `POST /runcodes/classes/link/` | Enviar como `class_id` ao criar a atividade vinculada. |
| Tipos de arquivo | `GET /allowed-files/` | Preencher `allowed_files` ao criar a atividade. |
| Resultado da submissão | `GET /submissions/{external_id}/` | Exibir nota e feedback na plataforma. |

## Modelo de autorização

Há dois tokens, com finalidades diferentes:

```text
X-API-Key        identifica a plataforma e separa seus dados
X-Teacher-Token  autoriza ações ligadas à estrutura acadêmica da professora
```

O token da professora é necessário para consultar disciplinas e turmas, criar ou vincular turmas e criar exercícios. Após a criação da atividade, o token da plataforma basta para criar casos, enviar arquivos e consultar resultados.

A plataforma deve guardar os tokens somente no seu servidor, nunca no navegador do aluno. A API não oferece endpoint para recuperar um token perdido: o administrador precisa emitir outro no dashboard. Trocar o token não apaga os recursos já vinculados à mesma plataforma.

Consulte [Autenticação](authentication.md) para o contrato completo.
