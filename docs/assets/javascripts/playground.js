(function () {
  const root = document.getElementById("api-playground");
  if (!root) {
    return;
  }

  const steps = [
    "health",
    "storage",
    "languages",
    "teacher",
    "student",
    "activity",
    "testCase",
    "submission",
    "result",
  ];

  function field(id) {
    return document.getElementById(id).value;
  }

  function baseUrl() {
    return field("pg-base-url").replace(/\/+$/, "");
  }

  function authHeaders(includeAuth) {
    const headers = {};
    if (includeAuth) {
      headers["X-API-Key"] = field("pg-api-key");
    }
    return headers;
  }

  function jsonHeaders(includeAuth) {
    return Object.assign({"Content-Type": "application/json"}, authHeaders(includeAuth));
  }

  function pathForActivityTestCases() {
    return "/activities/" + encodeURIComponent(field("pg-activity-id")) + "/test-cases/";
  }

  function pathForSubmissionResult() {
    return "/submissions/" + encodeURIComponent(field("pg-submission-id")) + "/";
  }

  function payloadFor(step) {
    if (step === "teacher") {
      return {
        external_id: field("pg-teacher-id"),
        display_name: field("pg-teacher-name"),
        role: "teacher",
      };
    }

    if (step === "student") {
      return {
        external_id: field("pg-student-id"),
        display_name: field("pg-student-name"),
        role: "student",
      };
    }

    if (step === "activity") {
      return {
        external_id: field("pg-activity-id"),
        title: field("pg-activity-title"),
        description: field("pg-activity-description"),
        language: field("pg-language"),
        starts_at: field("pg-starts-at"),
        ends_at: field("pg-ends-at"),
        creator_id: field("pg-teacher-id"),
      };
    }

    if (step === "testCase") {
      return {
        external_id: field("pg-test-case-id"),
        input: field("pg-test-input"),
        expected_output: field("pg-expected-output"),
        timeout_seconds: Number(field("pg-timeout") || 5),
        show_input: true,
        show_expected_output: true,
        show_user_output: true,
      };
    }

    if (step === "submission") {
      return {
        external_id: field("pg-submission-id"),
        activity_id: field("pg-activity-id"),
        participant_id: field("pg-student-id"),
        filename: field("pg-filename"),
        source_code: field("pg-source-code"),
      };
    }

    return null;
  }

  function requestFor(step) {
    if (step === "health") {
      return {method: "GET", path: "/health/", auth: false};
    }
    if (step === "storage") {
      return {method: "POST", path: "/system/storage/setup/", auth: true};
    }
    if (step === "languages") {
      return {method: "GET", path: "/languages/", auth: true};
    }
    if (step === "teacher" || step === "student") {
      return {method: "POST", path: "/participants/", auth: true, body: payloadFor(step)};
    }
    if (step === "activity") {
      return {method: "POST", path: "/activities/", auth: true, body: payloadFor(step)};
    }
    if (step === "testCase") {
      return {method: "POST", path: pathForActivityTestCases(), auth: true, body: payloadFor(step)};
    }
    if (step === "submission") {
      return {method: "POST", path: "/submissions/", auth: true, body: payloadFor(step)};
    }
    if (step === "result") {
      return {method: "GET", path: pathForSubmissionResult(), auth: true};
    }
    throw new Error("Unknown step: " + step);
  }

  function outputEl(step) {
    return document.getElementById("pg-output-" + step);
  }

  function cardEl(step) {
    return root.querySelector('[data-step-card="' + step + '"]');
  }

  function setStatus(step, status) {
    cardEl(step).dataset.status = status;
  }

  function print(step, data) {
    outputEl(step).textContent = data;
  }

  function formatJson(value) {
    return JSON.stringify(value, null, 2);
  }

  function formatExchange(req, status, body, responseHeaders) {
    const lines = [];
    lines.push(req.method + " " + baseUrl() + req.path);
    lines.push("");
    lines.push("Request headers:");
    lines.push(formatJson(req.headers));
    if (req.body) {
      lines.push("");
      lines.push("Request body:");
      lines.push(formatJson(req.body));
    }
    lines.push("");
    lines.push("Response status: " + status);
    if (responseHeaders && Object.keys(responseHeaders).length > 0) {
      lines.push("");
      lines.push("Response headers:");
      lines.push(formatJson(responseHeaders));
    }
    lines.push("");
    lines.push("Response body:");
    lines.push(typeof body === "string" ? body : formatJson(body));
    return lines.join("\n");
  }

  function sleep(milliseconds) {
    return new Promise((resolve) => {
      window.setTimeout(resolve, milliseconds);
    });
  }

  function isFinalResult(body) {
    const status = body && body.result ? body.result.status : null;
    return [5, 6, 7, 9].includes(status);
  }

  async function runStep(step) {
    const req = requestFor(step);
    const hasBody = Object.prototype.hasOwnProperty.call(req, "body");
    req.headers = hasBody ? jsonHeaders(req.auth) : authHeaders(req.auth);

    setStatus(step, "running");
    print(step, "Enviando requisicao...");

    const options = {
      method: req.method,
      headers: req.headers,
    };

    if (hasBody) {
      options.body = JSON.stringify(req.body);
    }

    try {
      const response = await fetch(baseUrl() + req.path, options);
      const text = await response.text();
      let body = text;
      try {
        body = text ? JSON.parse(text) : {};
      } catch (_error) {
        body = text;
      }

      const responseHeaders = {};
      const retryAfter = response.headers.get("Retry-After");
      if (retryAfter) {
        responseHeaders["Retry-After"] = retryAfter;
      }

      print(step, formatExchange(req, response.status, body, responseHeaders));
      setStatus(step, response.ok ? "ok" : "error");

      if (!response.ok) {
        throw new Error("Step failed with status " + response.status);
      }

      return body;
    } catch (error) {
      setStatus(step, "error");
      print(step, formatExchange(req, "network/error", String(error)));
      throw error;
    }
  }

  async function runAll() {
    const buttons = root.querySelectorAll("button");
    buttons.forEach((button) => {
      button.disabled = true;
    });

    try {
      for (const step of steps) {
        const body = await runStep(step);
        if (step === "result" && !isFinalResult(body)) {
          for (let attempt = 2; attempt <= 10; attempt += 1) {
            print("result", "Resultado ainda nao finalizado. Nova consulta em 2 segundos...\nTentativa " + attempt + " de 10.");
            await sleep(2000);
            const nextBody = await runStep("result");
            if (isFinalResult(nextBody)) {
              break;
            }
          }
        }
      }
    } finally {
      buttons.forEach((button) => {
        button.disabled = false;
      });
    }
  }

  function resetOutputs() {
    steps.forEach((step) => {
      print(step, "");
      delete cardEl(step).dataset.status;
    });
  }

  root.querySelectorAll("[data-run-step]").forEach((button) => {
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        await runStep(button.dataset.runStep);
      } finally {
        button.disabled = false;
      }
    });
  });

  document.getElementById("pg-run-all").addEventListener("click", runAll);
  document.getElementById("pg-reset").addEventListener("click", resetOutputs);
})();
