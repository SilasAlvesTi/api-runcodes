import hashlib
import hmac
import html
import json
import mimetypes
import os
import time
from datetime import date, timedelta
from email.parser import BytesParser
from email.policy import default as email_policy
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlsplit
from urllib.request import Request, urlopen


API_URL = os.environ.get("FCTOOL_API_URL", "http://api:8000/api/v1").rstrip("/")
INTEGRATION = {
    "platform_token": os.environ.get("FCTOOL_API_KEY", ""),
    "teacher_token": os.environ.get("FCTOOL_TEACHER_TOKEN", ""),
}
SESSION_SECRET = os.environ.get("FCTOOL_SESSION_SECRET", "local-fctool-session-secret").encode()

USERS = {
    "professor": {"password": "Professor123", "name": "Mariana Costa", "role": "teacher"},
    "aluno1": {"password": "Aluno123", "name": "Ana Beatriz Souza", "role": "student", "participant_id": "fctool-student-ana-beatriz-souza"},
    "aluno2": {"password": "Aluno123", "name": "Lucas Henrique Oliveira", "role": "student", "participant_id": "fctool-student-lucas-henrique-oliveira"},
}

ACTIVITIES = []
LINKED_CLASSES = {}
ACTIVITIES_LOADED = False


def api_response(request):
    try:
        with urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(body)
        except json.JSONDecodeError:
            detail = "erro interno da API; consulte os registros do serviço"
        raise RuntimeError("API respondeu {}: {}".format(error.code, detail))
    except URLError as error:
        raise RuntimeError("Não foi possível acessar a API: {}".format(error.reason))


def api_request(method, path, payload=None, teacher_required=True):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = integration_headers(teacher_required=teacher_required)
    if data is not None:
        headers["Content-Type"] = "application/json"
    return api_response(Request(API_URL + path, data=data, headers=headers, method=method))


def api_file_request(path, fields, uploaded_file, teacher_required=True):
    """Forward the browser upload without exposing the platform API key."""
    boundary = "----FCTool{}".format(time.time_ns())
    body = bytearray()
    for name, value in fields.items():
        body.extend("--{}\r\n".format(boundary).encode("ascii"))
        body.extend(
            'Content-Disposition: form-data; name="{}"\r\n\r\n'.format(name).encode("utf-8")
        )
        body.extend(str(value).encode("utf-8"))
        body.extend(b"\r\n")

    filename = uploaded_file["filename"].replace('"', "_").replace("\r", "_").replace("\n", "_")
    content_type = uploaded_file["content_type"] or mimetypes.guess_type(filename)[0] or "application/octet-stream"
    body.extend("--{}\r\n".format(boundary).encode("ascii"))
    body.extend(
        'Content-Disposition: form-data; name="file"; filename="{}"\r\n'.format(filename).encode("utf-8")
    )
    body.extend("Content-Type: {}\r\n\r\n".format(content_type).encode("ascii"))
    body.extend(uploaded_file["content"])
    body.extend("\r\n--{}--\r\n".format(boundary).encode("ascii"))
    return api_response(
        Request(
            API_URL + path,
            data=bytes(body),
            headers={
                **integration_headers(teacher_required=teacher_required),
                "Content-Type": "multipart/form-data; boundary={}".format(boundary),
            },
            method="POST",
        )
    )


def api_file_download(path):
    """Proxy an attachment so the platform key stays on the server."""
    try:
        with urlopen(Request(API_URL + path, headers=integration_headers(teacher_required=False)), timeout=15) as response:
            return response.read()
    except HTTPError as error:
        raise RuntimeError("API respondeu {} ao baixar o anexo.".format(error.code))
    except URLError as error:
        raise RuntimeError("Não foi possível baixar o anexo: {}".format(error.reason))


def format_submission_result(result):
    """Show the structured result and any permitted output from each test case."""
    message = json.dumps(result, ensure_ascii=False, indent=2)
    outputs = [
        (case.get("test_case_id"), case.get("user_output"))
        for case in result.get("cases", [])
        if case.get("show_user_output") and case.get("user_output") is not None
    ]
    if outputs:
        message += "\n\nSaída produzida pelo aluno:"
        for test_case_id, output in outputs:
            message += "\n\nCaso {}:\n{}".format(test_case_id, output)
    return message


def integration_headers(teacher_required=True):
    if not INTEGRATION["platform_token"]:
        raise RuntimeError("Configure o token da plataforma antes de usar o Run.codes.")
    headers = {"X-API-Key": INTEGRATION["platform_token"]}
    if teacher_required:
        if not INTEGRATION["teacher_token"]:
            raise RuntimeError("Configure o token da professora para consultar turmas ou criar exercícios.")
        headers["X-Teacher-Token"] = INTEGRATION["teacher_token"]
    return headers


def make_session(username):
    signature = hmac.new(SESSION_SECRET, username.encode(), hashlib.sha256).hexdigest()
    return "{}.{}".format(username, signature)


def session_user(handler):
    cookie = SimpleCookie(handler.headers.get("Cookie"))
    raw = cookie.get("fctool_session")
    if raw is None or "." not in raw.value:
        return None
    username, signature = raw.value.rsplit(".", 1)
    if not hmac.compare_digest(signature, hmac.new(SESSION_SECRET, username.encode(), hashlib.sha256).hexdigest()):
        return None
    return username if username in USERS else None


def page(title, content):
    return """<!doctype html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>{title}</title><style>
*{{box-sizing:border-box}}body{{background:#f3f6fa;color:#152033;font:16px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0}}a{{color:#0b6b48;font-weight:700;text-decoration:none}}a:hover{{text-decoration:underline}}h1,h2,h3,p{{margin-top:0}}h1{{font-size:clamp(1.7rem,4vw,2.35rem);letter-spacing:-.035em;margin-bottom:.45rem}}h2{{font-size:1.2rem;letter-spacing:-.015em;margin-bottom:.25rem}}h3{{font-size:1rem;margin:0}}label{{display:block;font-size:.92rem;font-weight:700;margin:1rem 0 .38rem}}input:not([type=checkbox]):not([type=radio]),textarea,select{{background:#fff;border:1px solid #cdd7e3;border-radius:8px;color:#152033;font:inherit;padding:.7rem .8rem;width:100%}}input:focus,textarea:focus,select:focus{{border-color:#16724f;box-shadow:0 0 0 3px #16724f20;outline:0}}button{{background:#126a48;border:0;border-radius:8px;color:#fff;cursor:pointer;font:700 .95rem inherit;padding:.78rem 1rem;transition:background .15s,transform .15s}}button:hover{{background:#0d573a;transform:translateY(-1px)}}button.secondary{{background:#e7eef0;color:#14533d}}.topbar{{align-items:center;background:#102f28;color:#fff;display:flex;justify-content:space-between;padding:1rem max(1.25rem,calc((100vw - 1080px)/2))}}.brand{{align-items:center;color:#fff;display:flex;font-weight:800;gap:.65rem;letter-spacing:-.02em}}.brand-mark{{align-items:center;background:#56cc91;border-radius:8px;color:#0e3127;display:inline-flex;font-size:.8rem;height:28px;justify-content:center;width:28px}}.account{{align-items:center;display:flex;font-size:.88rem;gap:.75rem}}.account a{{color:#c1f0d7}}.app-main{{margin:0 auto;max-width:1080px;padding:2.25rem 1.25rem 4rem}}.login-main{{display:grid;max-width:920px;min-height:100vh;place-items:center;margin:auto;padding:1.5rem}}.login-card{{background:#fff;border:1px solid #e2e8f0;border-radius:16px;box-shadow:0 18px 50px #17314418;display:grid;grid-template-columns:1.1fr .9fr;max-width:850px;overflow:hidden;width:100%}}.login-intro{{background:linear-gradient(150deg,#10352c,#176547);color:#fff;padding:2.5rem}}.login-intro .muted{{color:#c8ead8}}.login-form{{padding:2.5rem}}.eyebrow{{color:#16724f;font-size:.74rem;font-weight:800;letter-spacing:.1em;margin-bottom:.5rem;text-transform:uppercase}}.login-intro .eyebrow{{color:#8fe0b6}}.muted{{color:#5b6879}}.notice,.error{{border-radius:8px;margin:1rem 0;padding:.8rem 1rem}}.notice{{background:#eaf7ef;border-left:4px solid #16724f;color:#144c35}}.error{{background:#fff0f0;border-left:4px solid #c53a32;color:#7c231f}}.page-hero{{display:flex;gap:1rem;justify-content:space-between;margin-bottom:1.5rem}}.page-hero p{{margin-bottom:0;max-width:680px}}.status-pill{{align-self:flex-start;background:#e6f5ec;border-radius:999px;color:#126a48;font-size:.78rem;font-weight:800;padding:.35rem .65rem;white-space:nowrap}}.steps{{display:grid;gap:.6rem;grid-template-columns:repeat(3,1fr);margin:1.5rem 0}}.step{{border-bottom:3px solid #dce4eb;color:#627080;font-size:.85rem;padding:.55rem 0}}.step strong{{display:block;font-size:.78rem;margin-bottom:.1rem}}.step.active{{border-color:#178254;color:#152033}}.step.done{{border-color:#66c494;color:#126a48}}.card{{background:#fff;border:1px solid #dce4eb;border-radius:12px;margin:1rem 0;padding:1.25rem}}.card-header{{align-items:start;display:flex;gap:1rem;justify-content:space-between;margin-bottom:.7rem}}.card-header p{{margin:.2rem 0 0}}.card-grid{{display:grid;gap:1rem;grid-template-columns:repeat(2,minmax(0,1fr))}}.card-grid.three{{grid-template-columns:repeat(3,minmax(0,1fr))}}.info-row{{align-items:center;border:1px solid #dce4eb;border-radius:9px;display:flex;gap:.7rem;margin:.6rem 0;padding:.75rem}}.info-icon{{align-items:center;background:#eaf7ef;border-radius:7px;color:#126a48;display:flex;font-weight:800;height:30px;justify-content:center;width:30px}}.activity{{border:1px solid #dce4eb;border-radius:10px;margin:.75rem 0;padding:1rem}}.activity-meta{{color:#5b6879;font-size:.86rem;margin:.35rem 0}}.exercise-config{{background:#f8fafc;border:1px solid #dce4eb;border-radius:10px;margin:1.5rem 0;padding:1.25rem}}.config-intro{{margin:.35rem 0 1rem}}.type-grid,.file-type-grid{{display:grid;gap:.75rem;grid-template-columns:repeat(auto-fit,minmax(215px,1fr))}}.type-card,.file-type-card{{border:1px solid #cbd5e1;border-radius:9px;background:#fff;cursor:pointer;margin:0;padding:.9rem;transition:border-color .15s,box-shadow .15s}}.type-card:has(input:checked),.file-type-card:has(input:checked){{border-color:#146c43;box-shadow:0 0 0 2px #146c4320}}.type-card input,.file-type-card input{{accent-color:#146c43;float:left;height:1.1rem;margin:.15rem .6rem 0 0;width:1.1rem}}.type-card strong,.file-type-card strong{{display:block}}.type-card small,.file-type-card small{{color:#566477;display:block;font-weight:400;line-height:1.35;margin:.3rem 0 0}}.config-label{{font-size:.9rem;margin:1.25rem 0 .55rem}}.file-type-card[hidden]{{display:none}}.format-badge{{background:#e8f1eb;border-radius:999px;color:#146c43;display:inline-block;font-size:.78rem;font-weight:700;margin-top:.45rem;padding:.12rem .45rem}}.makefile-guide{{display:none;margin-top:1rem}}.makefile-guide.visible{{display:block}}.selection-summary{{color:#566477;font-size:.9rem;margin:.7rem 0 0}}.checkline{{align-items:center;display:flex;font-size:.9rem;font-weight:600;gap:.5rem;margin:.7rem 0}}.checkline input{{accent-color:#126a48;height:1rem;width:1rem}}.empty-state{{border:1px dashed #b9c7d5;border-radius:10px;color:#5b6879;padding:1.25rem;text-align:center}}.file-upload{{background:#f8fafc;border:1px dashed #aab9c9;border-radius:9px;padding:1rem}}pre{{background:#111827;border-radius:8px;color:#d1fae5;overflow:auto;padding:1rem;white-space:pre-wrap}}@media(max-width:700px){{.login-card{{grid-template-columns:1fr}}.login-intro,.login-form{{padding:1.5rem}}.topbar{{align-items:flex-start;gap:.75rem;flex-direction:column}}.page-hero,.card-header{{flex-direction:column}}.steps,.card-grid,.card-grid.three{{grid-template-columns:1fr}}.app-main{{padding:1.5rem 1rem 3rem}}}}</style></head><body>{content}</body></html>""".format(title=html.escape(title), content=content)


def login_page(message=""):
    alert = '<p class="error">{}</p>'.format(html.escape(message)) if message else ""
    return page("FCTool de teste", """
<main class=\"login-main\"><section class=\"login-card\"><div class=\"login-intro\"><p class=\"eyebrow\">Demonstração acadêmica</p><h1>FCTool</h1><p class=\"muted\">Uma plataforma de ensino integrada ao Run.codes para criar exercícios, receber arquivos e acompanhar a correção automática.</p><p class=\"notice\"><strong>Fluxo demonstrado</strong><br>Disciplina → turma → exercício → caso de teste → submissão → resultado.</p></div><div class=\"login-form\"><p class=\"eyebrow\">Acesso à plataforma</p><h2>Entrar</h2><p class=\"muted\">Escolha uma das contas de demonstração.</p>{alert}<form method=\"post\" action=\"/login\"><label>Usuário<input name=\"username\" required autofocus placeholder=\"Ex.: professor\"></label><label>Senha<input name=\"password\" type=\"password\" required></label><button>Entrar na demonstração</button></form><p class=\"notice\"><strong>Professora</strong><br><code>professor</code> / <code>Professor123</code><br><br><strong>Alunos</strong><br><code>aluno1</code> ou <code>aluno2</code> / <code>Aluno123</code></p></div></section></main>
""".format(alert=alert))


def layout_for(user, content):
    role = "Professora" if USERS[user]["role"] == "teacher" else "Aluno(a)"
    config_link = '<a href="/integration">Integração</a>' if USERS[user]["role"] == "teacher" else ""
    return page("FCTool", """<header class=\"topbar\"><a class=\"brand\" href=\"/\"><span class=\"brand-mark\">FT</span> FCTool <span>·</span> Run.codes</a><div class=\"account\"><span>{} · {}</span>{}<a href=\"/logout\">Sair</a></div></header><main class=\"app-main\">{}</main>""".format(html.escape(USERS[user]["name"]), role, config_link, content))


def class_label(linked_class):
    details = linked_class["runcodes_class"]
    return "{} — {} ({})".format(
        details["course_code"], details["course_title"], details["classroom"] or "Sem nome"
    )


def allowed_file_inputs():
    try:
        allowed_files = api_request("GET", "/allowed-files/", teacher_required=False)
    except RuntimeError:
        return "<p class=\"error\">Não foi possível listar os tipos de arquivo do Run.codes.</p>"
    return "".join(
        """<label class=\"file-type-card\" data-file-kind=\"{}\" data-file-name=\"{}\">
<input name=\"allowed_files\" type=\"checkbox\" value=\"{}\"{}>
<strong>{}</strong><small>{}</small><span class=\"format-badge\">.{}</span></label>""".format(
            "compilable" if item["compilable"] else "simple_file",
            html.escape(item["name"]),
            html.escape(item["name"]),
            " checked" if item["name"] == "Python 3" else "",
            html.escape(item["name"]),
            "Correção automática pelo Run.codes" if item["compilable"] else "Entrega para acompanhamento manual",
            html.escape(item["extension"]),
        )
        for item in allowed_files
    )


def exercise_configuration_section(file_inputs):
    return """<section class=\"exercise-config\" aria-labelledby=\"exercise-config-title\">
<h3 id=\"exercise-config-title\">Como o aluno fará a entrega?</h3>
<p class=\"muted config-intro\">Escolha primeiro o tipo de exercício. Em seguida, selecione um ou mais formatos que o aluno poderá enviar.</p>
<div class=\"type-grid\">
  <label class=\"type-card\"><input name=\"exercise_type\" type=\"radio\" value=\"compilable\" checked><strong>Correção automática</strong><small>O arquivo é enviado ao compilador e avaliado pelos casos de teste.</small></label>
  <label class=\"type-card\"><input name=\"exercise_type\" type=\"radio\" value=\"simple_file\"><strong>Arquivo simples</strong><small>O arquivo fica registrado no Run.codes, sem correção automática pela API.</small></label>
</div>
<p class=\"config-label\">Formatos que o aluno pode enviar</p>
<div class=\"file-type-grid\" id=\"allowed-file-types\">{}</div>
<p class=\"selection-summary\" id=\"file-selection-summary\"></p>
<div class=\"notice makefile-guide\" id=\"makefile-guide\"><strong>Entrega ZIP/Makefile:</strong> o aluno envia um <code>.zip</code> de até 1 MB, com o <code>Makefile</code> na raiz. O arquivo deve ter as regras <code>all</code> para compilar e <code>run</code> para executar.</div>
</section>
<script>
(() => {{
  const typeInputs = [...document.querySelectorAll('input[name="exercise_type"]')];
  const fileCards = [...document.querySelectorAll('.file-type-card')];
  const guide = document.getElementById('makefile-guide');
  const summary = document.getElementById('file-selection-summary');
  const syncFormats = () => {{
    const selectedType = typeInputs.find(input => input.checked).value;
    const visibleCards = fileCards.filter(card => card.dataset.fileKind === selectedType);
    fileCards.forEach(card => {{
      const enabled = card.dataset.fileKind === selectedType;
      const input = card.querySelector('input');
      card.hidden = !enabled;
      input.disabled = !enabled;
      if (!enabled) input.checked = false;
    }});
    if (!visibleCards.some(card => card.querySelector('input').checked) && visibleCards.length) {{
      visibleCards[0].querySelector('input').checked = true;
    }}
    const selected = visibleCards.filter(card => card.querySelector('input').checked).map(card => card.dataset.fileName);
    summary.textContent = selected.length ? 'Selecionados: ' + selected.join(', ') : 'Selecione ao menos um formato.';
    guide.classList.toggle('visible', selected.includes('Makefile'));
  }};
  typeInputs.forEach(input => input.addEventListener('change', syncFormats));
  fileCards.forEach(card => card.querySelector('input').addEventListener('change', syncFormats));
  syncFormats();
}})();
</script>""".format(file_inputs)


def activity_file_types(activity):
    return ", ".join(".{}".format(extension) for extension in activity.get("allowed_files", []))


def activity_accept_attribute(activity):
    return ",".join(".{}".format(extension) for extension in activity.get("allowed_files", []))


def makefile_notice(activity=None):
    if activity is not None and not activity.get("has_makefile"):
        return ""
    return """<p class=\"notice\"><strong>Entrega ZIP/Makefile:</strong> envie um arquivo <code>.zip</code> de ate 1 MB. O <code>Makefile</code> deve estar na raiz do ZIP, com as regras <code>all</code> (compilacao) e <code>run</code> (execucao). O Run.codes executa <code>make all</code> e <code>make -s run</code>.</p>"""


def attachment_links_html(activity, show_compilation=False):
    attachments = [
        item for item in activity.get("attachments", [])
        if show_compilation or item["kind"] == "statement"
    ]
    if not attachments:
        return ""
    links = "".join(
        '<a href="/attachment-download?activity_id={}&attachment_id={}">{}</a> '.format(
            quote(activity["id"], safe=""),
            quote(item["external_id"], safe=""),
            html.escape(item["filename"]),
        )
        for item in attachments
    )
    return '<div class="activity-meta"><strong>Anexos:</strong> {}</div>'.format(links)


def activities_html(show_compilation=False):
    if not ACTIVITIES:
        return "<div class=\"empty-state\"><strong>Nenhuma atividade criada ainda</strong><br>Crie o exercício e, se ele for corrigido automaticamente, adicione ao menos um caso de teste.</div>"
    return "".join(
        """<article class=\"activity\"><div class=\"card-header\"><div><strong>{}</strong><p class=\"activity-meta\">{} · abre {} · prazo {}</p></div><span class=\"status-pill\">{}</span></div><div class=\"activity-meta\"><strong>Formatos:</strong> {}</div>{}{}</article>""".format(
            html.escape(item["title"]), html.escape(item["class_label"]),
            html.escape(item["starts_at"]), html.escape(item["ends_at"]),
            "Correção automática" if item["exercise_type"] == "compilable" else "Arquivo simples",
            html.escape(activity_file_types(item)), attachment_links_html(item, show_compilation), makefile_notice(item),
        )
        for item in ACTIVITIES
    )


def refresh_activities():
    """Restore activities after the lightweight test platform is restarted."""
    global ACTIVITIES_LOADED
    restored = []
    for activity in api_request("GET", "/activities/", teacher_required=False):
        linked_class = LINKED_CLASSES.get(activity["class_id"])
        if linked_class is None:
            continue
        restored.append(
            {
                "id": activity["external_id"],
                "title": activity["title"],
                "class_id": activity["class_id"],
                "class_label": class_label(linked_class),
                "exercise_type": activity["exercise_type"],
                "allowed_files": activity["allowed_files"],
                "has_makefile": (
                    activity["exercise_type"] == "compilable"
                    and "zip" in activity["allowed_files"]
                ),
                "starts_at": activity["starts_at"],
                "ends_at": activity["ends_at"],
                "test_cases": activity["test_case_count"],
                "attachments": api_request(
                    "GET", "/activities/{}/attachments/".format(quote(activity["external_id"], safe="")),
                    teacher_required=False,
                ),
            }
        )
    ACTIVITIES[:] = restored
    ACTIVITIES_LOADED = True


def sync_linked_classes():
    """Use the API as the source of truth for classes linked to this platform."""
    classes = api_request("GET", "/runcodes/classes/")["classes"]
    linked = {}
    for item in classes:
        class_id = item.get("class_id")
        if not item.get("linked") or not class_id:
            continue
        linked[class_id] = {
            "class": {"external_id": class_id},
            "runcodes_class": {
                "runcodes_class_id": item["runcodes_class_id"],
                "classroom": item["classroom"],
                "course_code": item["course_code"],
                "course_title": item["course_title"],
                "university_id": item["university_id"],
                "enrollment_code": item["enrollment_code"],
            },
        }
    LINKED_CLASSES.clear()
    LINKED_CLASSES.update(linked)
    return classes


def student_participant_id(user, linked_class):
    """A technical student account is stable within, but never shared across, universities."""
    return "{}-{}".format(
        USERS[user]["participant_id"], linked_class["runcodes_class"]["university_id"]
    )


def student_submission_identity(user, class_id):
    """The API creates the Run.codes student and enrollment on first submission."""
    linked_class = LINKED_CLASSES.get(class_id)
    if linked_class is None:
        raise RuntimeError("A professora ainda não vinculou uma turma do Run.codes.")
    student = USERS[user]
    return student_participant_id(user, linked_class), student["name"]


def class_creation_html():
    try:
        courses = api_request("GET", "/runcodes/courses/")["courses"]
    except (KeyError, RuntimeError) as error:
        return '<section class="card"><h2>Criar turma</h2><p class="error">{}</p></section>'.format(
            html.escape(str(error))
        )
    if not courses:
        return '<section class="card"><h2>Criar turma</h2><p class="muted">Nenhuma disciplina cadastrada para esta professora. Solicite o cadastro ao administrador do Run.codes.</p></section>'
    options = "".join(
        '<option value="{}">{} — {}</option>'.format(
            int(course["course_id"]), html.escape(course["code"]), html.escape(course["title"])
        )
        for course in courses
    )
    default_end_date = (date.today() + timedelta(days=180)).isoformat()
    return """<section class="card"><div class="card-header"><div><h2>Criar turma pela API</h2><p class="muted">Escolha uma disciplina já cadastrada. A turma também aparecerá no portal Run.codes.</p></div><span class="status-pill">Nova turma</span></div><form method="post" action="/create-runcodes-class"><div class="card-grid"><label>Disciplina<select name="course_id" required>{}</select></label><label>Nome da turma<input name="classroom" maxlength="45" placeholder="Ex.: Turma B" required></label></div><label>Válida até<input name="end_date" type="date" min="{}" value="{}" required></label><button>Criar turma e vinculá-la ao FCTool</button></form></section>""".format(
        options, date.today().isoformat(), default_end_date
    )


def class_selection_html(classes=None, runcodes_email=""):
    if classes is None:
        return """<section class=\"card\"><div class=\"card-header\"><div><h2>Localizar turma</h2><p class=\"muted\">O token da professora identifica automaticamente sua conta no Run.codes.</p></div><span class=\"status-pill\">Etapa 1</span></div><form method=\"post\" action=\"/find-runcodes-classes\"><button>Buscar minhas turmas</button></form></section>"""
    if not classes:
        return """<section class=\"card\"><h2>Nenhuma turma encontrada</h2><p class=\"muted\">Crie uma turma acima pela API ou crie uma no portal Run.codes.</p></section>"""
    options = "".join(
        "<option value=\"{}\">{} · {} — {} ({})</option>".format(
            item["runcodes_class_id"],
            html.escape(item["university_abbreviation"]),
            html.escape(item["course_code"]),
            html.escape(item["course_title"]),
            html.escape(item["classroom"] or "Sem nome"),
        )
        for item in classes
    )
    return """<section class=\"card\"><div class=\"card-header\"><div><h2>Escolha a turma</h2><p class=\"muted\">Somente turmas da professora identificada pelo token aparecem aqui.</p></div><span class=\"status-pill\">Etapa 2</span></div><form method=\"post\" action=\"/link-runcodes-class\"><label>Turma encontrada<select name=\"runcodes_class_id\">{}</select></label><button>Vincular turma ao FCTool</button></form></section>""".format(options)


def teacher_page(user, message="", error="", classes=None, runcodes_email=""):
    try:
        current_classes = sync_linked_classes()
        if classes is None:
            classes = current_classes
        if not ACTIVITIES_LOADED:
            refresh_activities()
    except (KeyError, RuntimeError) as sync_error:
        error = "{} {}".format(error, sync_error).strip()
    notice = '<p class="notice">{}</p>'.format(html.escape(message)) if message else ""
    failure = '<p class="error">{}</p>'.format(html.escape(error)) if error else ""
    selection = class_selection_html(classes, runcodes_email)
    creation = class_creation_html()
    if not LINKED_CLASSES:
        return layout_for(user, """
<section class=\"page-hero\"><div><p class=\"eyebrow\">Área da professora</p><h1>Prepare sua turma</h1><p class=\"muted\">Escolha uma disciplina cadastrada pelo administrador e crie uma turma, ou vincule uma turma que já existe no portal.</p></div><span class=\"status-pill\">Configuração inicial</span></section>
<div class=\"steps\"><div class=\"step active\"><strong>1 · Turma</strong>Criar ou vincular</div><div class=\"step\"><strong>2 · Exercício</strong>Definir atividade</div><div class=\"step\"><strong>3 · Correção</strong>Adicionar casos de teste</div></div>{notice}{failure}{creation}{selection}
""".format(notice=notice, failure=failure, creation=creation, selection=selection))
    class_options = '<option value="" selected disabled>Selecione a turma de destino</option>' + "".join(
        "<option value=\"{}\">{}</option>".format(html.escape(class_id), html.escape(class_label(linked_class)))
        for class_id, linked_class in sorted(LINKED_CLASSES.items(), key=lambda item: class_label(item[1]))
    )
    linked_list = "".join(
        "<div class=\"info-row\"><span class=\"info-icon\">✓</span><div><strong>{}</strong><br><span class=\"muted\">Turma vinculada ao Run.codes · código de matrícula: {}</span></div></div>".format(
            html.escape(class_label(linked_class)),
            html.escape(linked_class["runcodes_class"].get("enrollment_code") or "consulte no portal"),
        )
        for linked_class in LINKED_CLASSES.values()
    )
    compilable_activities = [item for item in ACTIVITIES if item["exercise_type"] == "compilable"]
    attachment_form = '<div class="empty-state">Crie um exercício antes de adicionar anexos.</div>'
    if ACTIVITIES:
        attachment_options = "".join(
            '<option value="{}">{} · {}</option>'.format(
                html.escape(item["id"]), html.escape(item["class_label"]), html.escape(item["title"])
            )
            for item in ACTIVITIES
        )
        attachment_form = """<form method="post" action="/attachment" enctype="multipart/form-data"><div class="card-grid"><label>Exercício<select name="activity_id">{}</select></label><label>Tipo de anexo<select name="kind"><option value="statement">Anexo do enunciado (visível ao aluno)</option><option value="compilation">Arquivo auxiliar de compilação</option></select></label></div><label>Arquivo<div class="file-upload"><input name="file" type="file" required><p class="muted">Até 6 MB. Use nomes diferentes para arquivos do mesmo tipo.</p></div></label><button>Adicionar anexo</button></form>""".format(attachment_options)
    test_case_form = "<div class=\"empty-state\">Crie primeiro um exercício de correção automática para adicionar casos de teste.</div>"
    if compilable_activities:
        activity_options = "".join("<option value=\"{}\">{} · {}</option>".format(html.escape(item["id"]), html.escape(item["class_label"]), html.escape(item["title"])) for item in compilable_activities)
        test_case_form = """<form method=\"post\" action=\"/test-case\"><div class=\"card-grid\"><div><label>Exercício<select name=\"activity_id\">{}</select></label><label>Tempo máximo (segundos)<input name=\"timeout_seconds\" type=\"number\" min=\"1\" value=\"5\"></label></div><div><label>Entrada<textarea name=\"input\" rows=\"3\">2 3</textarea></label><label>Saída esperada<textarea name=\"expected_output\" rows=\"3\">5</textarea></label></div></div><label class=\"checkline\"><input name=\"show_input\" type=\"checkbox\" checked> Mostrar entrada ao aluno</label><label class=\"checkline\"><input name=\"show_expected_output\" type=\"checkbox\" checked> Mostrar saída esperada</label><label class=\"checkline\"><input name=\"show_user_output\" type=\"checkbox\" checked> Mostrar saída do aluno</label><button>Adicionar caso de teste</button></form>""".format(activity_options)
    file_inputs = allowed_file_inputs()
    exercise_configuration = exercise_configuration_section(file_inputs)
    return layout_for(user, """
<section class=\"page-hero\"><div><p class=\"eyebrow\">Área da professora</p><h1>Monte a atividade</h1><p class=\"muted\">A turma está vinculada. Agora configure o exercício e os testes que farão parte da correção automática.</p></div><span class=\"status-pill\">Turma conectada</span></section>
<div class=\"steps\"><div class=\"step done\"><strong>1 · Turma</strong>Vinculada ao Run.codes</div><div class=\"step active\"><strong>2 · Exercício</strong>Definir atividade</div><div class=\"step\"><strong>3 · Correção</strong>Adicionar casos de teste</div></div>{notice}{failure}
<section class=\"card\"><div class=\"card-header\"><div><h2>Turma vinculada</h2><p class=\"muted\">Os alunos serão cadastrados e matriculados na turma correta ao realizarem a primeira submissão.</p></div></div>{linked_list}</section>
{creation}
<section class=\"card\"><div class=\"card-header\"><div><h2>1. Criar exercício</h2><p class=\"muted\">Esses dados também aparecerão organizados no portal Run.codes.</p></div><span class=\"status-pill\">Nova atividade</span></div><form method=\"post\" action=\"/activity\"><div class=\"card-grid\"><div><label>Turma que receberá a atividade<select name=\"class_id\" required>{class_options}</select></label><label>Título<input name=\"title\" value=\"Soma de dois números\" required minlength=\"5\"></label></div><div><label>Data de abertura<input name=\"starts_at\" type=\"datetime-local\" value=\"2026-09-17T00:00\" required></label><label>Prazo<input name=\"ends_at\" type=\"datetime-local\" value=\"2026-12-31T23:59\" required></label></div></div><label>Descrição<textarea name=\"description\" rows=\"4\">Leia dois inteiros e imprima a soma.</textarea></label><div class=\"card-grid\"><label class=\"checkline\"><input name=\"show_before_opening\" type=\"checkbox\"> Mostrar exercício antes da abertura</label><label class=\"checkline\"><input name=\"markdown\" type=\"checkbox\" checked> Descrição em Markdown</label></div>{exercise_configuration}<button>Criar exercício</button></form></section>
<section class=\"card\"><div class=\"card-header\"><div><h2>2. Exercícios criados</h2><p class=\"muted\">Atividades geradas durante esta demonstração.</p></div></div>{activities}</section>
<section class=\"card\"><div class=\"card-header\"><div><h2>3. Anexos do exercício</h2><p class=\"muted\">O enunciado fica disponível ao aluno; o arquivo auxiliar é copiado pelo motor antes da compilação.</p></div></div>{attachment_form}</section>
<section class=\"card\"><div class=\"card-header\"><div><h2>4. Casos de teste</h2><p class=\"muted\">Cada caso define a entrada e a saída usadas para calcular a nota.</p></div></div>{test_case_form}</section>
<section class=\"card\"><details><summary><strong>Vincular uma turma criada no portal</strong></summary>{selection}</details></section>
""".format(linked_list=linked_list, class_options=class_options, notice=notice, failure=failure, activities=activities_html(show_compilation=True), attachment_form=attachment_form, test_case_form=test_case_form, creation=creation, selection=selection, exercise_configuration=exercise_configuration))


def student_page(user, message="", error=""):
    if "\n" in message:
        notice = '<pre class="notice">{}</pre>'.format(html.escape(message))
    else:
        notice = '<p class="notice">{}</p>'.format(html.escape(message)) if message else ""
    failure = '<p class="error">{}</p>'.format(html.escape(error)) if error else ""
    evaluable_activities = [item for item in ACTIVITIES if item["exercise_type"] == "compilable" and item["test_cases"]]
    options = "".join(
        "<option value=\"{}\" data-accept=\"{}\">{} · {} · aceita {}</option>".format(
            html.escape(item["id"]),
            html.escape(activity_accept_attribute(item)),
            html.escape(item["class_label"]),
            html.escape(item["title"]),
            html.escape(activity_file_types(item)),
        )
        for item in evaluable_activities
    )
    form = "<div class=\"empty-state\">A professora ainda precisa vincular uma turma do Run.codes.</div>"
    if LINKED_CLASSES:
        form = "<div class=\"empty-state\">Aguarde a professora criar uma atividade e adicionar os casos de teste.</div>"
    if LINKED_CLASSES and evaluable_activities:
        first_accept = activity_accept_attribute(evaluable_activities[0])
        makefile_help = makefile_notice() if any(item["has_makefile"] for item in evaluable_activities) else ""
        form = """<form method=\"post\" action=\"/submission\" enctype=\"multipart/form-data\"><label>Atividade<select name=\"activity_id\" onchange=\"document.getElementById('submission-file').accept=this.selectedOptions[0].dataset.accept\">{}</select></label><label>Arquivo da entrega<div class=\"file-upload\"><input id=\"submission-file\" name=\"file\" type=\"file\" accept=\"{}\" required><p class=\"muted\">Envie um arquivo nos formatos aceitos pela atividade selecionada. A validação final é feita pelo Run.codes.</p></div></label>{}<button>Enviar para correção</button></form>""".format(options, html.escape(first_accept), makefile_help)
    return layout_for(user, """<section class=\"page-hero\"><div><p class=\"eyebrow\">Área do aluno</p><h1>Suas atividades</h1><p class=\"muted\">Escolha uma atividade, envie seu arquivo e acompanhe o retorno da correção automática.</p></div><span class=\"status-pill\">Turma FCTool</span></section>{notice}{failure}<section class=\"card\"><div class=\"card-header\"><div><h2>Atividades disponíveis</h2><p class=\"muted\">Cada atividade informa os formatos de arquivo que pode receber.</p></div></div>{activities}</section><section class=\"card\"><div class=\"card-header\"><div><h2>Enviar para correção</h2><p class=\"muted\">No primeiro envio, seu cadastro e matrícula são criados automaticamente no Run.codes.</p></div><span class=\"status-pill\">Envio de arquivo</span></div>{form}</section>""".format(notice=notice, failure=failure, activities=activities_html(), form=form))


def integration_page(user, message="", error=""):
    notice = '<p class="notice">{}</p>'.format(html.escape(message)) if message else ""
    failure = '<p class="error">{}</p>'.format(html.escape(error)) if error else ""
    platform_status = "configurado" if INTEGRATION["platform_token"] else "não configurado"
    teacher_status = "configurado" if INTEGRATION["teacher_token"] else "não configurado"
    return layout_for(user, """<section class=\"page-hero\"><div><p class=\"eyebrow\">Configuração da integração</p><h1>Conectar FCTool ao Run.codes</h1><p class=\"muted\">Informe as duas credenciais emitidas pelo painel administrativo. Elas ficam apenas no servidor do FCTool de demonstração e nunca são enviadas ao navegador.</p></div><span class=\"status-pill\">Acesso seguro</span></section>{notice}{failure}<section class=\"card\"><div class=\"card-grid\"><div><h2>1. Token da plataforma</h2><p class=\"muted\">Identifica o FCTool, aplica rate limit e possui data de expiração.</p><p class=\"activity-meta\"><strong>Status:</strong> {platform_status}</p></div><div><h2>2. Token da professora</h2><p class=\"muted\">Autoriza o FCTool a operar somente nas turmas desta professora.</p><p class=\"activity-meta\"><strong>Status:</strong> {teacher_status}</p></div></div><form method=\"post\" action=\"/integration\"><label>Token da plataforma<input name=\"platform_token\" type=\"password\" autocomplete=\"off\" required></label><label>Token da professora<input name=\"teacher_token\" type=\"password\" autocomplete=\"off\" required></label><button>Validar e salvar configuração</button></form></section><section class=\"card\"><h2>Como testar</h2><p class=\"muted\">No painel administrativo, abra a plataforma FCTool, gere ou renove o token da plataforma e emita a credencial para <code>professor.fctool@example.test</code>. Cole os dois valores aqui. A partir daí, a busca de turmas não pede e-mail: a API descobre a professora pelo token.</p></section>""".format(notice=notice, failure=failure, platform_status=platform_status, teacher_status=teacher_status))


class FCToolHandler(BaseHTTPRequestHandler):
    def send_html(self, content, status=200, cookie=None):
        encoded = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(encoded)

    def redirect(self, path, cookie=None):
        self.send_response(303)
        self.send_header("Location", path)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def form_data(self):
        if self.headers.get("Content-Type", "").startswith("multipart/form-data"):
            size = int(self.headers.get("Content-Length", "0"))
            raw_form = self.rfile.read(size)
            message = BytesParser(policy=email_policy).parsebytes(
                b"Content-Type: " + self.headers["Content-Type"].encode("ascii")
                + b"\r\nMIME-Version: 1.0\r\n\r\n"
                + raw_form
            )
            data = {}
            for field in message.iter_parts():
                key = field.get_param("name", header="content-disposition")
                if not key:
                    continue
                if key == "file" and field.get_filename():
                    data[key] = {
                        "filename": field.get_filename(),
                        "content_type": field.get_content_type(),
                        "content": field.get_payload(decode=True) or b"",
                    }
                elif key != "file":
                    data[key] = (field.get_payload(decode=True) or b"").decode("utf-8")
            return data
        size = int(self.headers.get("Content-Length", "0"))
        parsed = parse_qs(self.rfile.read(size).decode("utf-8"))
        return {
            key: values if key == "allowed_files" else values[0]
            for key, values in parsed.items()
        }

    def do_GET(self):
        user = session_user(self)
        parsed = urlsplit(self.path)
        if parsed.path == "/logout":
            self.redirect("/", "fctool_session=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax")
            return
        if not user:
            self.send_html(login_page())
        elif parsed.path == "/attachment-download":
            query = parse_qs(parsed.query)
            activity_id = query.get("activity_id", [""])[0]
            attachment_id = query.get("attachment_id", [""])[0]
            activity = next((item for item in ACTIVITIES if item["id"] == activity_id), None)
            attachment = next(
                (item for item in activity.get("attachments", []) if item["external_id"] == attachment_id),
                None,
            ) if activity else None
            if attachment is None or (
                USERS[user]["role"] == "student" and attachment["kind"] != "statement"
            ):
                self.send_html(layout_for(user, '<p class="error">Anexo não encontrado.</p>'), 404)
                return
            try:
                content = api_file_download(
                    "/activities/{}/attachments/{}/download/".format(
                        quote(activity_id, safe=""), quote(attachment_id, safe="")
                    )
                )
            except RuntimeError as error:
                self.send_html(layout_for(user, '<p class="error">{}</p>'.format(html.escape(str(error)))), 502)
                return
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(attachment["filename"])[0] or "application/octet-stream")
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''{}".format(quote(attachment["filename"])))
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "private, no-store")
            self.end_headers()
            self.wfile.write(content)
        elif parsed.path == "/integration" and USERS[user]["role"] == "teacher":
            self.send_html(integration_page(user))
        elif USERS[user]["role"] == "teacher":
            message = "Turma criada e vinculada. Você pode criar outra turma ou adicionar atividades." if parse_qs(parsed.query).get("created") else ""
            self.send_html(teacher_page(user, message=message))
        else:
            self.send_html(student_page(user))

    def do_POST(self):
        global LINKED_CLASSES
        data = self.form_data()
        user = session_user(self)
        if self.path == "/login":
            username = data.get("username", "")
            if username in USERS and hmac.compare_digest(USERS[username]["password"], data.get("password", "")):
                self.redirect("/", "fctool_session={}; Path=/; HttpOnly; SameSite=Lax".format(make_session(username)))
            else:
                self.send_html(login_page("Usuário ou senha inválidos."), 401)
            return
        if not user:
            self.redirect("/")
            return
        if self.path == "/integration" and USERS[user]["role"] == "teacher":
            old = dict(INTEGRATION)
            INTEGRATION["platform_token"] = data.get("platform_token", "").strip()
            INTEGRATION["teacher_token"] = data.get("teacher_token", "").strip()
            try:
                api_request("GET", "/runcodes/classes/")
                self.send_html(integration_page(user, "Integração validada. Agora busque suas turmas."))
            except RuntimeError as error:
                INTEGRATION.update(old)
                self.send_html(integration_page(user, error=str(error)), 400)
            return
        if self.path == "/find-runcodes-classes" and USERS[user]["role"] == "teacher":
            try:
                result = api_request("GET", "/runcodes/classes/")
                self.send_html(teacher_page(user, classes=result["classes"]))
            except RuntimeError as error:
                self.send_html(teacher_page(user, error=str(error)), 400)
            return
        if self.path == "/create-runcodes-class" and USERS[user]["role"] == "teacher":
            try:
                course_id = int(data["course_id"])
                classroom = data["classroom"].strip()
                if not classroom:
                    raise ValueError("Informe o nome da turma.")
                identity = "{}:{}".format(course_id, classroom)
                external_id = "fctool-class-{}".format(
                    hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
                )
                created_class = api_request("POST", "/runcodes/classes/", {
                    "external_id": external_id,
                    "course_id": course_id,
                    "classroom": classroom,
                    "end_date": data["end_date"],
                })
                LINKED_CLASSES[created_class["class"]["external_id"]] = created_class
                refresh_activities()
                self.redirect("/?created=1")
            except (KeyError, ValueError, RuntimeError) as error:
                self.send_html(teacher_page(user, error=str(error)), 400)
            return
        if self.path == "/link-runcodes-class" and USERS[user]["role"] == "teacher":
            try:
                linked_class = api_request("POST", "/runcodes/classes/link/", {
                    "runcodes_class_id": int(data["runcodes_class_id"]),
                })
                LINKED_CLASSES[linked_class["class"]["external_id"]] = linked_class
                refresh_activities()
                self.send_html(teacher_page(user, "Turma Run.codes vinculada. Você já pode criar atividades."))
            except (KeyError, ValueError, RuntimeError) as error:
                self.send_html(teacher_page(user, error=str(error)), 400)
            return
        if self.path == "/activity" and USERS[user]["role"] == "teacher":
            if not data.get("class_id"):
                self.send_html(teacher_page(user, error="Selecione a turma que receberá a atividade."), 400)
                return
            try:
                sync_linked_classes()
            except (KeyError, RuntimeError) as error:
                self.send_html(teacher_page(user, error=str(error)), 502)
                return
            linked_class = LINKED_CLASSES.get(data.get("class_id"))
            if linked_class is None:
                self.send_html(teacher_page(user, error="Selecione uma turma vinculada ao FCTool."), 400)
                return
            activity_id = "fctool-activity-{}".format(time.time_ns())
            try:
                exercise_type = data.get("exercise_type", "compilable")
                created_activity = api_request("POST", "/activities/", {"external_id": activity_id, "class_id": linked_class["class"]["external_id"], "title": data["title"], "description": data.get("description", ""), "allowed_files": data.get("allowed_files", []), "exercise_type": exercise_type, "starts_at": data["starts_at"], "ends_at": data["ends_at"], "show_before_opening": "show_before_opening" in data, "markdown": "markdown" in data})
                ACTIVITIES.append({"id": activity_id, "title": data["title"], "class_id": linked_class["class"]["external_id"], "class_label": class_label(linked_class), "exercise_type": exercise_type, "allowed_files": created_activity["allowed_files"], "has_makefile": "Makefile" in data.get("allowed_files", []), "starts_at": data["starts_at"], "ends_at": data["ends_at"], "test_cases": 0, "attachments": []})
                self.send_html(teacher_page(user, "Exercício criado. Agora adicione os casos de teste."))
            except (KeyError, RuntimeError) as error:
                self.send_html(teacher_page(user, error=str(error)), 400)
            return
        if self.path == "/attachment" and USERS[user]["role"] == "teacher":
            activity = next((item for item in ACTIVITIES if item["id"] == data.get("activity_id")), None)
            if activity is None or data.get("file") is None:
                self.send_html(teacher_page(user, error="Escolha um exercício e um arquivo."), 400)
                return
            try:
                attachment = api_file_request(
                    "/activities/{}/attachments/".format(quote(activity["id"], safe="")),
                    {"external_id": "fctool-attachment-{}".format(time.time_ns()), "kind": data.get("kind", "statement")},
                    data["file"], teacher_required=False,
                )
                activity["attachments"].append(attachment)
                self.send_html(teacher_page(user, "Anexo adicionado ao exercício."))
            except RuntimeError as error:
                self.send_html(teacher_page(user, error=str(error)), 400)
            return
        if self.path == "/test-case" and USERS[user]["role"] == "teacher":
            activity = next((item for item in ACTIVITIES if item["id"] == data.get("activity_id")), None)
            if activity is None or activity["exercise_type"] != "compilable":
                self.send_html(teacher_page(user, error="Escolha um exercício compilável válido."), 400)
                return
            try:
                api_request("POST", "/activities/{}/test-cases/".format(activity["id"]), {"external_id": "case-{}".format(time.time_ns()), "input": data.get("input", "") + "\n", "expected_output": data.get("expected_output", "") + "\n", "timeout_seconds": int(data.get("timeout_seconds", "5")), "show_input": "show_input" in data, "show_expected_output": "show_expected_output" in data, "show_user_output": "show_user_output" in data}, teacher_required=False)
                activity["test_cases"] += 1
                self.send_html(teacher_page(user, "Caso de teste adicionado. O exercício já pode receber submissões."))
            except (ValueError, RuntimeError) as error:
                self.send_html(teacher_page(user, error=str(error)), 400)
            return
        if self.path == "/submission" and USERS[user]["role"] == "student":
            activity_id = data.get("activity_id", "")
            activity = next((item for item in ACTIVITIES if item["id"] == activity_id), None)
            if activity is None:
                self.send_html(student_page(user, error="Atividade inválida."), 400)
                return
            uploaded_file = data.get("file")
            if uploaded_file is None:
                self.send_html(student_page(user, error="Selecione um arquivo para enviar."), 400)
                return
            submission_id = "fctool-submission-{}".format(time.time_ns())
            try:
                participant_id, participant_name = student_submission_identity(user, activity["class_id"])
                api_file_request("/submissions/", {"external_id": submission_id, "activity_id": activity_id, "participant_id": participant_id, "participant_name": participant_name}, uploaded_file, teacher_required=False)
                result = None
                for _attempt in range(20):
                    time.sleep(1)
                    result = api_request("GET", "/submissions/{}/".format(submission_id), teacher_required=False)
                    if result["result"]["status"] in [5, 6, 7, 9]:
                        break
                self.send_html(student_page(user, "Resultado da correção:\n" + format_submission_result(result["result"])))
            except RuntimeError as error:
                self.send_html(student_page(user, error=str(error)), 400)
            return
        self.send_html(layout_for(user, "<p class=\"error\">Ação não permitida.</p>"), 403)

    def log_message(self, _format, *_args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), FCToolHandler).serve_forever()
