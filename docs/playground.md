# Playground

Use esta pagina para executar o fluxo de integracao contra uma API real.

O playground roda no navegador. A chave informada fica somente nesta pagina e e enviada no header `X-API-Key` das chamadas protegidas.

<link rel="stylesheet" href="../assets/stylesheets/playground.css">

<div id="api-playground" class="api-playground">
  <section class="pg-section">
    <div>
      <h2>Conexao</h2>
      <p>Informe a URL base da API e a chave do ambiente que voce quer testar.</p>
    </div>
    <div class="pg-grid pg-grid-2">
      <label>
        <span>Base URL</span>
        <input id="pg-base-url" value="http://localhost:8000/api/v1">
      </label>
      <label>
        <span>API key</span>
        <input id="pg-api-key" value="dev-api-key">
      </label>
    </div>
  </section>

  <section class="pg-section">
    <div>
      <h2>Dados do exemplo</h2>
      <p>Os IDs abaixo simulam os identificadores da plataforma integradora.</p>
    </div>
    <div class="pg-grid pg-grid-2">
      <label>
        <span>ID do professor</span>
        <input id="pg-teacher-id" value="platform:user:teacher-demo">
      </label>
      <label>
        <span>Nome do professor</span>
        <input id="pg-teacher-name" value="Professor Demo">
      </label>
      <label>
        <span>ID do aluno</span>
        <input id="pg-student-id" value="platform:user:student-demo">
      </label>
      <label>
        <span>Nome do aluno</span>
        <input id="pg-student-name" value="Aluno Demo">
      </label>
      <label>
        <span>ID da atividade</span>
        <input id="pg-activity-id" value="platform:activity:sum-demo">
      </label>
      <label>
        <span>Linguagem</span>
        <input id="pg-language" value="python3">
      </label>
      <label>
        <span>Inicio</span>
        <input id="pg-starts-at" value="2026-08-23T00:00:00-03:00">
      </label>
      <label>
        <span>Fim</span>
        <input id="pg-ends-at" value="2026-12-31T23:59:59-03:00">
      </label>
    </div>
    <label>
      <span>Titulo da atividade</span>
      <input id="pg-activity-title" value="Soma de dois numeros">
    </label>
    <label>
      <span>Descricao da atividade</span>
      <textarea id="pg-activity-description" rows="2">Leia dois inteiros e imprima a soma.</textarea>
    </label>
    <div class="pg-grid pg-grid-2">
      <label>
        <span>ID do caso de teste</span>
        <input id="pg-test-case-id" value="platform:test-case:sum-demo:1">
      </label>
      <label>
        <span>Timeout em segundos</span>
        <input id="pg-timeout" type="number" min="1" value="5">
      </label>
    </div>
    <div class="pg-grid pg-grid-2">
      <label>
        <span>Entrada</span>
        <textarea id="pg-test-input" rows="3">2 3
</textarea>
      </label>
      <label>
        <span>Saida esperada</span>
        <textarea id="pg-expected-output" rows="3">5
</textarea>
      </label>
    </div>
    <div class="pg-grid pg-grid-2">
      <label>
        <span>ID da submissao</span>
        <input id="pg-submission-id" value="platform:submission:sum-demo:student-demo:attempt-1">
      </label>
      <label>
        <span>Nome do arquivo</span>
        <input id="pg-filename" value="main.py">
      </label>
    </div>
    <label>
      <span>Codigo-fonte</span>
      <textarea id="pg-source-code" rows="5">a, b = map(int, input().split())
print(a + b)
</textarea>
    </label>
  </section>

  <section class="pg-toolbar">
    <button type="button" id="pg-run-all">Executar fluxo completo</button>
    <button type="button" id="pg-reset">Limpar respostas</button>
  </section>

  <section class="pg-steps" aria-label="Passos da integracao">
    <article class="pg-step" data-step-card="health">
      <header>
        <span class="pg-badge">1</span>
        <div>
          <h3>Health</h3>
          <p>Confirma se a API esta online.</p>
        </div>
        <button type="button" data-run-step="health">Enviar</button>
      </header>
      <pre id="pg-output-health"></pre>
    </article>

    <article class="pg-step" data-step-card="storage">
      <header>
        <span class="pg-badge">2</span>
        <div>
          <h3>Storage</h3>
          <p>Cria ou valida os buckets locais.</p>
        </div>
        <button type="button" data-run-step="storage">Enviar</button>
      </header>
      <pre id="pg-output-storage"></pre>
    </article>

    <article class="pg-step" data-step-card="languages">
      <header>
        <span class="pg-badge">3</span>
        <div>
          <h3>Linguagens</h3>
          <p>Lista linguagens compilaveis disponiveis.</p>
        </div>
        <button type="button" data-run-step="languages">Enviar</button>
      </header>
      <pre id="pg-output-languages"></pre>
    </article>

    <article class="pg-step" data-step-card="teacher">
      <header>
        <span class="pg-badge">4</span>
        <div>
          <h3>Professor</h3>
          <p>Cria ou retorna o participante professor.</p>
        </div>
        <button type="button" data-run-step="teacher">Enviar</button>
      </header>
      <pre id="pg-output-teacher"></pre>
    </article>

    <article class="pg-step" data-step-card="student">
      <header>
        <span class="pg-badge">5</span>
        <div>
          <h3>Aluno</h3>
          <p>Cria ou retorna o participante aluno.</p>
        </div>
        <button type="button" data-run-step="student">Enviar</button>
      </header>
      <pre id="pg-output-student"></pre>
    </article>

    <article class="pg-step" data-step-card="activity">
      <header>
        <span class="pg-badge">6</span>
        <div>
          <h3>Atividade</h3>
          <p>Cria a atividade usando o ID do professor.</p>
        </div>
        <button type="button" data-run-step="activity">Enviar</button>
      </header>
      <pre id="pg-output-activity"></pre>
    </article>

    <article class="pg-step" data-step-card="testCase">
      <header>
        <span class="pg-badge">7</span>
        <div>
          <h3>Caso de teste</h3>
          <p>Cadastra entrada e saida esperada da atividade.</p>
        </div>
        <button type="button" data-run-step="testCase">Enviar</button>
      </header>
      <pre id="pg-output-testCase"></pre>
    </article>

    <article class="pg-step" data-step-card="submission">
      <header>
        <span class="pg-badge">8</span>
        <div>
          <h3>Submissao</h3>
          <p>Envia o codigo do aluno para correcao.</p>
        </div>
        <button type="button" data-run-step="submission">Enviar</button>
      </header>
      <pre id="pg-output-submission"></pre>
    </article>

    <article class="pg-step" data-step-card="result">
      <header>
        <span class="pg-badge">9</span>
        <div>
          <h3>Resultado</h3>
          <p>Consulta a submissao e mostra o estado atual. No fluxo completo, o playground aguarda um status final por alguns segundos.</p>
        </div>
        <button type="button" data-run-step="result">Enviar</button>
      </header>
      <pre id="pg-output-result"></pre>
    </article>
  </section>
</div>

<script src="../assets/javascripts/playground.js" defer></script>

## Problemas comuns

### Algum passo retorna 429

`429 Too Many Requests` significa que o cliente autenticado pela `X-API-Key` excedeu o rate limit.

Quando isso acontecer, veja `retry_after_seconds` no corpo da resposta ou o header `Retry-After`, aguarde esse tempo e tente novamente.

### Health funciona, mas os outros passos falham com NetworkError

Isso normalmente indica bloqueio de CORS no navegador.

Os endpoints protegidos usam o header `X-API-Key`. Antes de enviar esses requests, o navegador faz uma chamada `OPTIONS` de preflight. A API precisa permitir esse header em `Access-Control-Allow-Headers`.

No ambiente local desta API, o header `x-api-key` ja esta liberado.

Depois de alterar configuracoes de CORS, reinicie o container da API:

```sh
docker compose up -d --build api
```
