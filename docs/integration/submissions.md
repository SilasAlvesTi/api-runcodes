# Submissoes

A API aceita submissao de codigo de duas formas:

- JSON com `source_code`;
- multipart com arquivo.

## Envio por JSON

Use JSON quando sua plataforma ja tem o codigo-fonte em texto.

```json
{
  "external_id": "platform:submission:1",
  "activity_id": "platform:activity:sum-1",
  "participant_id": "platform:user:student-1",
  "filename": "main.py",
  "source_code": "print('ok')\n"
}
```

Quando usa `source_code`, o campo `filename` e obrigatorio. A extensao do arquivo e usada para validar se o codigo pertence a linguagem permitida na atividade.

## Envio por arquivo

Use multipart quando sua plataforma recebe upload de arquivo.

```sh
curl -X POST "$BASE_URL/submissions/" \
  -H "X-API-Key: $API_KEY" \
  -F "external_id=platform:submission:1" \
  -F "activity_id=platform:activity:sum-1" \
  -F "participant_id=platform:user:student-1" \
  -F "file=@main.py"
```

Nesse formato, a API usa o nome do arquivo enviado.

## Validacoes aplicadas

A API valida:

- se a atividade existe;
- se o participante existe;
- se foi enviado `source_code` ou `file`;
- se existe nome de arquivo;
- se o arquivo tem extensao;
- se a extensao e permitida para a atividade.

## GitHub e repositorios

O MVP nao recebe `repository_url`.

Se sua plataforma usa repositorios Git, ela deve extrair ou receber o arquivo/codigo e enviar para a API como `source_code` ou `file`.

Suporte nativo a repositorios pode ser adicionado depois, mas isso envolve regras extras:

- branch;
- caminho do arquivo;
- repositorios privados;
- token de acesso;
- estrategia para projetos com multiplos arquivos.
