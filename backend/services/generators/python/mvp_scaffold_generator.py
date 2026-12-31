import json
import re
from textwrap import dedent, indent


class PythonMvpScaffoldGenerator:
    WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

    def build_files(self, build_config):
        project = build_config.get('project', {})
        framework_choice = project.get('framework_choice', 'flask')

        if framework_choice == 'fastapi':
            return self._build_fastapi_files(build_config)
        return self._build_flask_files(build_config)

    def _slugify(self, raw_value, fallback='item'):
        normalized = re.sub(r'[^a-zA-Z0-9]+', '_', str(raw_value or '').strip()).strip('_').lower()
        return normalized or fallback

    def _python_literal(self, value):
        return repr(value)

    def _join_lines(self, lines):
        return "\n".join(line.rstrip() for line in lines) + "\n"

    def _status_code_for_method(self, method):
        return 201 if method == 'POST' else 200

    def _runtime_profile(self, build_config):
        return (build_config.get('dynamic_nodes', {}) or {}).get('runtime_profile', {})

    def _database_profile(self, build_config):
        return (build_config.get('dynamic_nodes', {}) or {}).get('database_profile', {})

    def _auth_profile(self, build_config):
        return (build_config.get('dynamic_nodes', {}) or {}).get('auth_profile', {})

    def _endpoint_descriptors(self, build_config):
        return list((build_config.get('dynamic_nodes', {}) or {}).get('endpoints', []) or [])

    def _frontend_handoff(self, build_config):
        return list((build_config.get('dynamic_nodes', {}) or {}).get('frontend_handoff', []) or [])

    def _integration_descriptors(self, build_config):
        return list((build_config.get('dynamic_nodes', {}) or {}).get('integrations', []) or [])

    def _export_profile(self, build_config):
        return dict((build_config.get('dynamic_nodes', {}) or {}).get('export_profile', {}) or {})

    def _application_profile(self, build_config):
        return dict((build_config.get('dynamic_nodes', {}) or {}).get('application_profile', {}) or {})

    def _architecture_blueprint_json(self, build_config):
        payload = {
            "project": build_config.get('project', {}),
            "framework_profile": build_config.get('framework_profile', {}),
            "architecture_summary": build_config.get('architecture_summary', {}),
            "dynamic_nodes": build_config.get('dynamic_nodes', {}),
            "style_reference": build_config.get('style_reference', {}),
        }
        return json.dumps(payload, indent=2) + "\n"

    def _endpoint_manifest_markdown(self, build_config):
        endpoints = self._endpoint_descriptors(build_config)
        if not endpoints:
            return "# Endpoint Manifest\n\nNo endpoints configured.\n"

        lines = ["# Endpoint Manifest", ""]
        for endpoint in endpoints:
            lines.extend([
                f"## {endpoint['method']} {endpoint['path']}",
                f"- Name: {endpoint['name']}",
                f"- Auth required: {'yes' if endpoint.get('auth_required') else 'no'}",
                f"- Tags: {', '.join(endpoint.get('tags') or []) or 'none'}",
                f"- Description: {endpoint.get('description') or 'No description provided.'}",
                f"- Request example: {endpoint.get('request_body') or 'None'}",
                f"- Response example: {endpoint.get('response_body') or 'None'}",
                "",
            ])
        return "\n".join(lines).strip() + "\n"

    def _frontend_handoff_markdown(self, build_config):
        frontend_targets = self._frontend_handoff(build_config)
        integrations = self._integration_descriptors(build_config)
        endpoints = self._endpoint_descriptors(build_config)
        if not frontend_targets:
            return "# Frontend Handoff\n\nNo frontend handoff configured.\n"

        primary = frontend_targets[0]
        lines = [
            "# Frontend Handoff",
            "",
            f"## Surface",
            f"- Name: {primary.get('surface_name')}",
            f"- Framework target: {primary.get('frontend_framework')}",
            f"- Consumer origin: {primary.get('consumer_origin')}",
            f"- Pages: {', '.join(primary.get('pages') or []) or 'Not specified'}",
            "",
            "## Visual Direction",
            primary.get('design_direction') or "No design direction provided.",
            "",
            "## AI Prompt Seed",
            primary.get('ai_prompt') or "No prompt seed provided.",
            "",
            "## Backend Endpoints",
        ]
        for endpoint in endpoints:
            lines.append(f"- {endpoint['method']} {endpoint['path']}: {endpoint['description']}")
        if not endpoints:
            lines.append("- No endpoints configured.")

        lines.extend([
            "",
            "## Related Integrations",
        ])
        if integrations:
            for integration in integrations:
                lines.append(
                    f"- {integration.get('provider')}: {integration.get('purpose')} ({integration.get('trigger')})"
                )
        else:
            lines.append("- No external integrations configured.")

        return "\n".join(lines) + "\n"

    def _demo_notes_markdown(self, build_config):
        runtime = self._runtime_profile(build_config)
        database = self._database_profile(build_config)
        application = self._application_profile(build_config)
        return dedent(f"""\
            # Demo Notes

            This generated repository is optimized for an MVP pitch. It demonstrates a workflow where:

            1. Architecture is configured visually in the UI.
            2. A deterministic backend scaffold is generated from that architecture contract.
            3. AI can optionally consume the generated handoff files to build the frontend.

            ## Product Story

            {application.get('product_pitch') or 'No pitch summary provided.'}

            ## Runtime

            - Runtime: {runtime.get('runtime')}
            - Host: {runtime.get('host')}
            - Port: {runtime.get('port')}
            - Deployment target: {runtime.get('deployment_target')}

            ## Database

            - Provider: {database.get('provider')}
            - Database name: {database.get('database_name')}
            - URL: {database.get('database_url')}
            """)

    def _endpoint_logic_name(self, endpoint):
        function_name = self._slugify(endpoint.get('handler_name') or endpoint.get('name'), fallback='generated_endpoint')
        return f"{function_name}_logic"

    def _generated_logic_module(self, endpoints):
        lines = [
            '"""AI-ready business logic slots for generated endpoints."""',
            "",
            "",
            "def _logic_payload(endpoint_meta, request_example, response_example, payload=None, actor=None):",
            "    response_body = {",
            '        "success": True,',
            '        "implementation": {',
            '            "source": "deterministic_scaffold",',
            '            "ai_ready": True,',
            '            "next_step": "Replace this function with domain-specific logic generated from the architecture contract.",',
            "        },",
            '        "endpoint": endpoint_meta,',
            '        "data": {',
            '            "request_example": request_example,',
            '            "response_example": response_example,',
            '            "received_payload": payload,',
            "        },",
            "    }",
            "    if actor is not None:",
            '        response_body["actor"] = actor',
            "    return response_body",
            "",
        ]

        if not endpoints:
            lines.extend([
                "def demo_logic(payload=None, actor=None):",
                "    return _logic_payload(",
                '        {"name": "Demo", "method": "GET", "path": "/api/demo", "description": "Fallback demo endpoint.", "tags": [], "auth_required": False},',
                '        "",',
                '        "",',
                "        payload=payload,",
                "        actor=actor,",
                "    )",
            ])
            return "\n".join(lines) + "\n"

        for endpoint in endpoints:
            endpoint_meta = {
                "name": endpoint.get('name'),
                "method": endpoint.get('method'),
                "path": endpoint.get('path'),
                "description": endpoint.get('description'),
                "tags": endpoint.get('tags') or [],
                "auth_required": bool(endpoint.get('auth_required')),
            }
            lines.extend([
                f"def {self._endpoint_logic_name(endpoint)}(payload=None, actor=None):",
                "    return _logic_payload(",
                f"        {self._python_literal(endpoint_meta)},",
                f"        {self._python_literal(endpoint.get('request_body') or '')},",
                f"        {self._python_literal(endpoint.get('response_body') or '')},",
                "        payload=payload,",
                "        actor=actor,",
                "    )",
                "",
            ])

        return "\n".join(lines).rstrip() + "\n"

    def _dockerfile(self, framework_choice, runtime_profile):
        port = runtime_profile.get('port', 8000 if framework_choice == 'fastapi' else 5000)
        if framework_choice == 'fastapi':
            command = f'CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "{port}"]'
        else:
            command = 'CMD ["python", "app.py"]'
        return dedent(f"""\
            FROM python:3.12-slim

            WORKDIR /app
            ENV PYTHONDONTWRITEBYTECODE=1
            ENV PYTHONUNBUFFERED=1

            COPY requirements.txt requirements.txt
            RUN pip install --no-cache-dir -r requirements.txt

            COPY . .

            EXPOSE {port}

            {command}
            """)

    def _makefile(self, framework_choice, runtime_profile=None):
        runtime = runtime_profile or {"port": 8000 if framework_choice == 'fastapi' else 5000}
        run_command = self._local_run_command(framework_choice, runtime)
        return dedent(f"""\
            .PHONY: install run smoke docker-run

            install:
            \tpip install -r requirements.txt

            run:
            \t{run_command}

            smoke:
            \tbash smoke_test.sh

            docker-run:
            \tdocker compose up --build
            """)

    def _frontend_demo_target(self, build_config):
        frontend_targets = self._frontend_handoff(build_config)
        if not frontend_targets:
            return None
        primary = frontend_targets[0]
        if primary.get('generate_demo_client', True) is False:
            return None
        return primary

    def _local_run_command(self, framework_choice, runtime_profile):
        port = runtime_profile.get('port', 8000 if framework_choice == 'fastapi' else 5000)
        if framework_choice == 'fastapi':
            return f'uvicorn app.main:app --reload --host 0.0.0.0 --port {port}'
        return 'python app.py'

    def _run_profile(self, build_config):
        project = build_config.get('project', {})
        framework_choice = project.get('framework_choice', 'flask')
        runtime = self._runtime_profile(build_config)
        export_profile = self._export_profile(build_config)
        port = runtime.get('port', 8000 if framework_choice == 'fastapi' else 5000)
        base_url = f"http://localhost:{port}"
        frontend_demo = self._frontend_demo_target(build_config)
        return {
            "framework_choice": framework_choice,
            "base_url": base_url,
            "app_url": f"{base_url}/" if frontend_demo else None,
            "api_base_url": f"{base_url}/api",
            "health_url": f"{base_url}/api/health",
            "meta_url": f"{base_url}/api/meta",
            "local_run_command": self._local_run_command(framework_choice, runtime),
            "docker_run_command": "docker compose up --build" if export_profile.get('include_docker_compose', True) else None,
            "setup_script": "bash setup_and_run.sh" if export_profile.get('include_run_scripts', True) else None,
            "smoke_test_script": "bash smoke_test.sh" if export_profile.get('include_run_scripts', True) else None,
            "windows_setup_script": ".\\setup_and_run.ps1" if export_profile.get('include_run_scripts', True) else None,
            "frontend_embedded": bool(frontend_demo),
        }

    def _start_here_markdown(self, build_config):
        project = build_config.get('project', {})
        export_profile = self._export_profile(build_config)
        run_profile = self._run_profile(build_config)
        frontend_demo = self._frontend_demo_target(build_config)
        lines = [
            f"# Start Here: {project.get('name') or 'Generated Demo'}",
            "",
            "This package is generated to be runnable with minimal setup.",
            "",
            "## URLs",
            f"- API health: `{run_profile['health_url']}`",
            f"- API metadata: `{run_profile['meta_url']}`",
        ]
        if frontend_demo:
            lines.append(f"- Demo app: `{run_profile['app_url']}`")

        if run_profile["docker_run_command"]:
            lines.extend([
                "",
                "## Option A: Docker Demo",
                "Recommended for judges and demos because it avoids local Python setup issues.",
                "",
                "```bash",
                "cp .env.example .env",
                run_profile["docker_run_command"],
                "```",
            ])

        if run_profile["setup_script"]:
            lines.extend([
                "",
                "## Option B: Local Setup",
                "```bash",
                run_profile["setup_script"],
                "```",
            ])

        lines.extend([
            "",
            "## Quick Verification",
            "```bash",
            run_profile["smoke_test_script"] or "curl -fsS http://localhost:5000/api/health",
            "```",
            "",
            "## Included Launch Files",
        ])
        if export_profile.get('include_run_scripts', True):
            lines.extend([
                "- `setup_and_run.sh`",
                "- `setup_and_run.ps1`",
                "- `smoke_test.sh`",
            ])
        if export_profile.get('include_docker_compose', True):
            lines.append("- `docker-compose.yml`")
        if export_profile.get('include_api_examples', True):
            lines.append("- `demo.http`")
        return "\n".join(lines) + "\n"

    def _docker_compose(self, build_config):
        run_profile = self._run_profile(build_config)
        port = self._runtime_profile(build_config).get('port', 8000 if run_profile['framework_choice'] == 'fastapi' else 5000)
        return dedent(f"""\
            services:
              app:
                build: .
                ports:
                  - "{port}:{port}"
                env_file:
                  - .env
            """)

    def _setup_script(self, build_config):
        run_profile = self._run_profile(build_config)
        return dedent(f"""\
            #!/usr/bin/env bash
            set -euo pipefail

            ROOT_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
            cd "$ROOT_DIR"

            if [ ! -f .env ]; then
              cp .env.example .env
            fi

            if [ ! -d .venv ]; then
              python3 -m venv .venv
            fi

            source .venv/bin/activate
            python -m pip install --upgrade pip
            pip install -r requirements.txt

            exec {run_profile['local_run_command']}
            """)

    def _setup_script_powershell(self, build_config):
        run_profile = self._run_profile(build_config)
        return dedent(f"""\
            $ErrorActionPreference = "Stop"
            Set-Location $PSScriptRoot

            if (-not (Test-Path ".env")) {{
              Copy-Item ".env.example" ".env"
            }}

            if (-not (Test-Path ".venv")) {{
              python -m venv .venv
            }}

            .\\.venv\\Scripts\\Activate.ps1
            python -m pip install --upgrade pip
            pip install -r requirements.txt
            {run_profile['local_run_command']}
            """)

    def _smoke_test_script(self, build_config):
        run_profile = self._run_profile(build_config)
        return dedent(f"""\
            #!/usr/bin/env bash
            set -euo pipefail

            BASE_URL="${{1:-{run_profile['base_url']}}}"

            echo "Checking $BASE_URL/api/health"
            curl -fsS "$BASE_URL/api/health"
            echo
            echo "Checking $BASE_URL/api/meta"
            curl -fsS "$BASE_URL/api/meta"
            echo
            """)

    def _demo_http(self, build_config):
        run_profile = self._run_profile(build_config)
        endpoints = self._endpoint_descriptors(build_config)
        blocks = [
            f"### Health\nGET {run_profile['health_url']}\n",
            f"### Meta\nGET {run_profile['meta_url']}\n",
        ]
        for endpoint in endpoints:
            blocks.append(f"### {endpoint['name']}\n{endpoint['method']} {run_profile['base_url']}{endpoint['path']}\n")
            if endpoint['method'] in self.WRITE_METHODS:
                sample_body = endpoint.get('request_body') or "{}"
                blocks.append("Content-Type: application/json\n")
                blocks.append(f"{sample_body}\n")
            blocks.append("\n")
        return "".join(blocks)

    def _frontend_demo_payload(self, build_config):
        project = build_config.get('project', {})
        runtime = self._runtime_profile(build_config)
        database = self._database_profile(build_config)
        auth = self._auth_profile(build_config)
        frontend_target = self._frontend_demo_target(build_config) or {}
        application = self._application_profile(build_config)
        run_profile = self._run_profile(build_config)
        return {
            "project_name": project.get('name') or 'Generated Demo',
            "project_description": project.get('description') or 'Generated by the no-code backend generator MVP.',
            "surface_name": frontend_target.get('surface_name') or 'Generated Demo Client',
            "frontend_framework": frontend_target.get('frontend_framework') or 'static',
            "pages": frontend_target.get('pages') or [],
            "design_direction": frontend_target.get('design_direction') or '',
            "product_pitch": application.get('product_pitch') or '',
            "framework": project.get('framework_choice', 'flask'),
            "runtime": runtime,
            "database": database,
            "auth": auth,
            "api": run_profile,
            "endpoints": self._endpoint_descriptors(build_config),
        }

    def _frontend_demo_html(self, build_config):
        payload_literal = json.dumps(self._frontend_demo_payload(build_config), indent=2)
        return dedent(f"""\
            <!doctype html>
            <html lang="en">
              <head>
                <meta charset="utf-8" />
                <meta name="viewport" content="width=device-width, initial-scale=1" />
                <title>Generated Demo Client</title>
                <link rel="stylesheet" href="/assets/styles.css" />
              </head>
              <body>
                <div class="demo-shell">
                  <header class="hero">
                    <p class="eyebrow">Run-Ready Generated Demo</p>
                    <h1 id="hero-title"></h1>
                    <p id="hero-copy"></p>
                    <div class="hero-actions">
                      <button id="health-button" type="button">Ping Health</button>
                      <a id="meta-link" href="/api/meta" target="_blank" rel="noreferrer">Open API Meta</a>
                    </div>
                  </header>

                  <section class="panel-grid">
                    <section class="panel">
                      <h2>Project Snapshot</h2>
                      <div id="snapshot-grid" class="stat-grid"></div>
                    </section>

                    <section class="panel">
                      <h2>Live Health</h2>
                      <pre id="health-output">Waiting for request...</pre>
                    </section>
                  </section>

                  <section class="panel">
                    <h2>Generated Endpoints</h2>
                    <div id="endpoint-grid" class="endpoint-grid"></div>
                  </section>

                  <section class="panel">
                    <h2>Architecture Feed</h2>
                    <pre id="meta-output">Loading architecture metadata...</pre>
                  </section>
                </div>

                <script>
                  window.__GENERATED_DEMO__ = {payload_literal};
                </script>
                <script src="/assets/app.js"></script>
              </body>
            </html>
            """)

    def _frontend_demo_css(self):
        return dedent("""\
            :root {
              color-scheme: light;
              --bg: #f3eadb;
              --panel: rgba(255, 252, 245, 0.9);
              --ink: #1d1916;
              --muted: #5f554b;
              --line: rgba(97, 81, 63, 0.14);
              --accent: #0f766e;
              --accent-2: #7c3aed;
            }

            * { box-sizing: border-box; }

            body {
              margin: 0;
              font-family: "Space Grotesk", "Segoe UI", sans-serif;
              color: var(--ink);
              background:
                radial-gradient(circle at top left, rgba(249, 168, 37, 0.22), transparent 22%),
                radial-gradient(circle at top right, rgba(124, 58, 237, 0.16), transparent 18%),
                linear-gradient(180deg, #fbf5eb 0%, var(--bg) 100%);
            }

            .demo-shell {
              max-width: 1240px;
              margin: 0 auto;
              padding: 32px 20px 48px;
            }

            .hero,
            .panel {
              border: 1px solid var(--line);
              border-radius: 28px;
              background: var(--panel);
              box-shadow: 0 24px 54px rgba(71, 56, 36, 0.1);
            }

            .hero {
              padding: 28px;
              margin-bottom: 18px;
            }

            .eyebrow {
              margin: 0 0 12px;
              font-size: 12px;
              font-weight: 700;
              letter-spacing: 0.16em;
              text-transform: uppercase;
              color: var(--accent);
            }

            h1 {
              margin: 0;
              font-size: clamp(2.4rem, 6vw, 4.5rem);
              line-height: 0.92;
              max-width: 12ch;
            }

            .hero p:last-of-type {
              max-width: 70ch;
              color: var(--muted);
              line-height: 1.7;
            }

            .hero-actions {
              display: flex;
              flex-wrap: wrap;
              gap: 12px;
              margin-top: 18px;
            }

            button,
            a.action-link,
            #meta-link {
              display: inline-flex;
              align-items: center;
              justify-content: center;
              gap: 8px;
              border-radius: 14px;
              padding: 12px 16px;
              border: 1px solid transparent;
              font: inherit;
              font-weight: 700;
              cursor: pointer;
              text-decoration: none;
            }

            button {
              background: linear-gradient(135deg, var(--accent), #115e59);
              color: white;
            }

            #meta-link {
              background: rgba(255, 255, 255, 0.85);
              border-color: rgba(15, 118, 110, 0.18);
              color: var(--ink);
            }

            .panel-grid {
              display: grid;
              grid-template-columns: 1.1fr 0.9fr;
              gap: 18px;
              margin-bottom: 18px;
            }

            .panel {
              padding: 22px;
              margin-bottom: 18px;
            }

            .panel h2 {
              margin: 0 0 16px;
            }

            .stat-grid,
            .endpoint-grid {
              display: grid;
              gap: 14px;
            }

            .stat-grid {
              grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
            }

            .stat-card,
            .endpoint-card {
              border-radius: 18px;
              border: 1px solid var(--line);
              background: rgba(255, 255, 255, 0.82);
              padding: 14px;
            }

            .stat-card span,
            .endpoint-card .meta {
              display: block;
              color: var(--muted);
              font-size: 12px;
              text-transform: uppercase;
              letter-spacing: 0.08em;
            }

            .stat-card strong {
              display: block;
              margin-top: 8px;
              font-size: 1.35rem;
            }

            .endpoint-grid {
              grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            }

            .endpoint-card h3 {
              margin: 10px 0 8px;
              font-size: 1rem;
            }

            .endpoint-card p {
              margin: 0 0 10px;
              color: var(--muted);
              line-height: 1.6;
            }

            .method-pill {
              display: inline-flex;
              border-radius: 999px;
              padding: 6px 10px;
              font-weight: 700;
              font-size: 12px;
              background: rgba(15, 118, 110, 0.1);
              color: var(--accent);
            }

            pre {
              margin: 0;
              white-space: pre-wrap;
              word-break: break-word;
              border-radius: 18px;
              background: #181614;
              color: #f9f3eb;
              padding: 16px;
              font-family: "IBM Plex Mono", monospace;
              line-height: 1.6;
              min-height: 120px;
            }

            @media (max-width: 900px) {
              .panel-grid {
                grid-template-columns: 1fr;
              }
            }
            """)

    def _frontend_demo_js(self):
        return dedent("""\
            const config = window.__GENERATED_DEMO__ || {};

            function pretty(value) {
              return JSON.stringify(value, null, 2);
            }

            function renderSnapshot() {
              const container = document.getElementById("snapshot-grid");
              if (!container) return;

              const cards = [
                ["Surface", config.surface_name || "Generated Demo"],
                ["Framework", config.framework || "python"],
                ["Runtime", config.runtime?.runtime || "runtime"],
                ["Database", config.database?.provider || "database"],
                ["Auth", config.auth?.strategy || "public"],
                ["Endpoints", String((config.endpoints || []).length)],
              ];

              container.innerHTML = cards
                .map(([label, value]) => `
                  <div class="stat-card">
                    <span>${label}</span>
                    <strong>${value}</strong>
                  </div>
                `)
                .join("");
            }

            function renderEndpoints() {
              const container = document.getElementById("endpoint-grid");
              if (!container) return;

              const endpoints = config.endpoints || [];
              if (!endpoints.length) {
                container.innerHTML = '<div class="endpoint-card"><p>No endpoints were generated.</p></div>';
                return;
              }

              container.innerHTML = endpoints
                .map((endpoint) => `
                  <article class="endpoint-card">
                    <span class="method-pill">${endpoint.method}</span>
                    <h3>${endpoint.name}</h3>
                    <div class="meta">${endpoint.path}</div>
                    <p>${endpoint.description || "Generated endpoint"}</p>
                    <div class="meta">Auth required: ${endpoint.auth_required ? "yes" : "no"}</div>
                    <div class="meta">Tags: ${(endpoint.tags || []).join(", ") || "none"}</div>
                  </article>
                `)
                .join("");
            }

            async function loadHealth() {
              const output = document.getElementById("health-output");
              if (!output) return;
              output.textContent = "Pinging health endpoint...";
              try {
                const response = await fetch("/api/health");
                const data = await response.json();
                output.textContent = pretty(data);
              } catch (error) {
                output.textContent = `Health check failed: ${error}`;
              }
            }

            async function loadMeta() {
              const output = document.getElementById("meta-output");
              if (!output) return;
              try {
                const response = await fetch("/api/meta");
                const data = await response.json();
                output.textContent = pretty(data);
              } catch (error) {
                output.textContent = `Meta endpoint failed: ${error}`;
              }
            }

            function boot() {
              const title = document.getElementById("hero-title");
              const copy = document.getElementById("hero-copy");
              const healthButton = document.getElementById("health-button");

              if (title) title.textContent = config.project_name || "Generated Demo";
              if (copy) copy.textContent = config.product_pitch || config.project_description || "Generated full-stack demo.";
              if (healthButton) healthButton.addEventListener("click", loadHealth);

              renderSnapshot();
              renderEndpoints();
              loadHealth();
              loadMeta();
            }

            document.addEventListener("DOMContentLoaded", boot);
            """)

    def _readme(self, build_config):
        project = build_config.get('project', {})
        runtime = self._runtime_profile(build_config)
        database = self._database_profile(build_config)
        auth = self._auth_profile(build_config)
        export_profile = self._export_profile(build_config)
        framework_choice = project.get('framework_choice', 'flask')
        endpoints = self._endpoint_descriptors(build_config)
        frontend_targets = self._frontend_handoff(build_config)
        frontend_demo = self._frontend_demo_target(build_config)
        run_profile = self._run_profile(build_config)

        lines = [
            f"# {project.get('name') or 'Generated API'}",
            "",
            project.get('description') or "Generated by the no-code backend generator MVP.",
            "",
            "This package is generated from an architecture contract and is runnable without the optional AI overlay.",
            "",
            "## Quick Start",
            "",
            "```bash",
            "cp .env.example .env",
            run_profile["docker_run_command"],
            "```",
            "",
            "Or locally:",
            "",
            "```bash",
            run_profile["setup_script"],
            "```",
            "",
            "## URLs",
            f"- API base: `{run_profile['api_base_url']}`",
            f"- Health: `{run_profile['health_url']}`",
            f"- Metadata: `{run_profile['meta_url']}`",
        ]
        if frontend_demo:
            lines.append(f"- Demo app: `{run_profile['app_url']}`")

        lines.extend([
            "",
            "## Runtime Profile",
            f"- Framework: {framework_choice}",
            f"- Runtime: {runtime.get('runtime')}",
            f"- Host: {runtime.get('host')}",
            f"- Port: {runtime.get('port')}",
            f"- Deployment target: {runtime.get('deployment_target')}",
            "",
            "## Database",
            f"- Provider: {database.get('provider')}",
            f"- Database name: {database.get('database_name')}",
            f"- URL: {database.get('database_url')}",
            "",
            "## Auth",
            f"- Strategy: {auth.get('strategy')}",
            f"- Guard level: {auth.get('guard_level')}",
            f"- Roles: {', '.join(auth.get('roles') or []) or 'none'}",
            "",
            "## Business Endpoints",
        ])
        for endpoint in endpoints:
            lines.append(f"- `{endpoint['method']} {endpoint['path']}`: {endpoint['description']}")
        if not endpoints:
            lines.append("- No endpoints configured.")

        lines.extend([
            "",
            "## Frontend Handoff",
        ])
        if frontend_targets:
            primary = frontend_targets[0]
            lines.append(
                f"- {primary.get('surface_name')} targeting {primary.get('frontend_framework')} with pages: {', '.join(primary.get('pages') or [])}"
            )
            if frontend_demo:
                lines.append("- A static demo client is embedded and served directly by the backend at `/`.")
        else:
            lines.append("- No frontend handoff configured.")

        lines.extend([
            "",
            "## Included Artifacts",
            "- `START_HERE.md`",
            "- `ARCHITECTURE_BLUEPRINT.json`",
            "- `ENDPOINT_MANIFEST.md`",
            "- `FRONTEND_HANDOFF.md`",
            "- `GEMINI_CONTEXT.md`",
        ])
        if export_profile.get('include_run_scripts', True):
            lines.extend([
                "- `setup_and_run.sh`",
                "- `setup_and_run.ps1`",
                "- `smoke_test.sh`",
            ])
        if export_profile.get('include_docker_compose', True):
            lines.append("- `docker-compose.yml`")
        if export_profile.get('include_api_examples', True):
            lines.append("- `demo.http`")

        return "\n".join(lines) + "\n"

    def _flask_route_functions(self, endpoints, auth_profile, has_rate_limit):
        blocks = []
        for endpoint in endpoints:
            function_name = self._slugify(endpoint.get('handler_name') or endpoint.get('name'), fallback='generated_endpoint')
            logic_name = self._endpoint_logic_name(endpoint)
            route_path = endpoint['path']
            method = endpoint['method']
            status_code = self._status_code_for_method(method)

            decorators = [f'@api_bp.route("{route_path}", methods=["{method}"])']
            if endpoint.get('auth_required') and auth_profile.get('enabled'):
                decorators.append('@auth_required()')
            if has_rate_limit:
                decorators.append('@rate_limit()')

            body_lines = []
            body_lines.extend(decorators)
            body_lines.append(f'def {function_name}():')
            if method in self.WRITE_METHODS:
                body_lines.append('    payload = request.get_json(silent=True) or {}')
                body_lines.append(f'    response_body = {logic_name}(payload=payload)')
                body_lines.append(f'    return jsonify(response_body), {status_code}')
            else:
                body_lines.append(f'    response_body = {logic_name}()')
                body_lines.append(f'    return jsonify(response_body), {status_code}')

            blocks.append("\n".join(body_lines))
        return "\n\n".join(blocks)

    def _build_flask_files(self, build_config):
        project = build_config.get('project', {})
        runtime = self._runtime_profile(build_config)
        database = self._database_profile(build_config)
        auth = self._auth_profile(build_config)
        endpoints = self._endpoint_descriptors(build_config)
        export_profile = self._export_profile(build_config)
        frontend_demo = self._frontend_demo_target(build_config)
        run_profile = self._run_profile(build_config)
        architecture_summary_literal = self._python_literal(build_config.get('architecture_summary', {}))
        database_url = database.get('database_url', 'sqlite:///./mvp_app.db')
        project_name = project.get('name') or 'Generated Flask API'
        project_description = project.get('description') or 'Generated by the no-code backend generator MVP.'
        has_rate_limit = auth.get('enabled')
        has_session = auth.get('supports_session')
        has_jwt = auth.get('supports_jwt')
        endpoint_functions = self._flask_route_functions(endpoints, auth, has_rate_limit)
        endpoint_logic_imports = ", ".join(self._endpoint_logic_name(endpoint) for endpoint in endpoints) if endpoints else "demo_logic"
        rate_limit_import = 'from app.security.rate_limit import rate_limit\n' if has_rate_limit else ''
        auth_import = 'from app.auth.guards import auth_required\n' if auth.get('enabled') else ''
        session_config = ''
        if has_session:
            session_config = '    app.config["SESSION_COOKIE_HTTPONLY"] = True\n    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"\n'

        files = [
            {
                "path": "README.md",
                "description": "Workspace guide for the generated Flask backend",
                "content": self._readme(build_config),
            },
            {
                "path": "START_HERE.md",
                "description": "Run-ready quick start guide",
                "content": self._start_here_markdown(build_config),
            },
            {
                "path": "RUN_PROFILE.json",
                "description": "Launch profile for the generated demo",
                "content": json.dumps(run_profile, indent=2) + "\n",
            },
            {
                "path": "ARCHITECTURE_BLUEPRINT.json",
                "description": "Architecture export for submission and downstream AI tooling",
                "content": self._architecture_blueprint_json(build_config),
            },
            {
                "path": "ENDPOINT_MANIFEST.md",
                "description": "Business endpoint contract summary",
                "content": self._endpoint_manifest_markdown(build_config),
            },
            {
                "path": "FRONTEND_HANDOFF.md",
                "description": "Frontend generation brief",
                "content": self._frontend_handoff_markdown(build_config),
            },
            {
                "path": "Dockerfile",
                "description": "Container runtime for the generated backend",
                "content": self._dockerfile('flask', runtime),
            },
            {
                "path": "Makefile",
                "description": "Common local commands",
                "content": self._makefile('flask', runtime),
            },
            {
                "path": "app.py",
                "description": "Flask entrypoint",
                "content": dedent(f"""\
                    from app import create_app


                    app = create_app()


                    if __name__ == "__main__":
                        app.run(host=app.config.get("APP_HOST", "0.0.0.0"), port=app.config.get("APP_PORT", 5000), debug=app.config.get("DEBUG", False))
                    """),
            },
            {
                "path": "app/__init__.py",
                "description": "Flask app factory",
                "content": self._join_lines([
                    "from flask import Flask, jsonify",
                    "from flask_cors import CORS",
                    "",
                    "from .api.blueprint_structure import register_api_blueprints",
                    "from .api.error_handler import register_error_handlers",
                    "from .config.env_loader import init_config",
                    "from .database.sqlalchemy_connector import init_db",
                    "from .web.routes import register_web_blueprint" if frontend_demo else "",
                    "",
                    "",
                    "def create_app():",
                    "    app = Flask(__name__)",
                    "    init_config(app)",
                    '    app.config["SESSION_COOKIE_HTTPONLY"] = True' if has_session else "",
                    '    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"' if has_session else "",
                    "    CORS(",
                    "        app,",
                    '        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", [])}},',
                    "        supports_credentials=True,",
                    "    )",
                    "    register_error_handlers(app)",
                    "    init_db()",
                    "    register_api_blueprints(app)",
                    "    register_web_blueprint(app)" if frontend_demo else "",
                    "",
                    '    @app.get("/status")' if frontend_demo else '    @app.get("/")',
                    "    def index():" if not frontend_demo else "    def status():",
                    '        return jsonify({',
                    '            "project": app.config.get("PROJECT_NAME"),',
                    '            "framework": "flask",',
                    '            "status": "running",',
                    '            "runtime": app.config.get("RUNTIME"),',
                    '        })',
                    "",
                    "    return app",
                ]),
            },
            {
                "path": "app/api/__init__.py",
                "description": "API package marker",
                "content": "\"\"\"API package.\"\"\"\n",
            },
            {
                "path": "app/services/__init__.py",
                "description": "Service layer package marker",
                "content": "\"\"\"Business logic service package.\"\"\"\n",
            },
            {
                "path": "app/services/generated_logic.py",
                "description": "AI-ready business logic extension points",
                "content": self._generated_logic_module(endpoints),
            },
            {
                "path": "app/api/blueprint_structure.py",
                "description": "Blueprint registration for API and auth routes",
                "content": self._join_lines([
                    "from .routes import api_bp",
                    "from app.auth.routes import auth_bp" if auth.get('enabled') else "",
                    "",
                    "",
                    "def register_api_blueprints(app):",
                    "    app.register_blueprint(api_bp)",
                    "    app.register_blueprint(auth_bp)" if auth.get('enabled') else "",
                ]),
            },
            {
                "path": "app/api/error_handler.py",
                "description": "JSON error handling for Flask",
                "content": dedent("""\
                    from flask import jsonify
                    from werkzeug.exceptions import HTTPException


                    def register_error_handlers(app):
                        @app.errorhandler(HTTPException)
                        def handle_http_exception(error):
                            return jsonify({
                                "success": False,
                                "error": {
                                    "code": error.name.lower().replace(" ", "_"),
                                    "message": error.description,
                                },
                            }), error.code

                        @app.errorhandler(Exception)
                        def handle_unexpected_error(error):
                            app.logger.exception("Unhandled application error")
                            return jsonify({
                                "success": False,
                                "error": {
                                    "code": "internal_server_error",
                                    "message": str(error),
                                },
                            }), 500
                    """),
            },
            {
                "path": "app/api/routes.py",
                "description": "Generated business routes",
                "content": self._join_lines([
                    "from flask import Blueprint, current_app, jsonify, request",
                    "",
                    "from app.database.sqlalchemy_connector import database_health",
                    f"from app.services.generated_logic import {endpoint_logic_imports}",
                    "from app.security.rate_limit import rate_limit" if has_rate_limit else "",
                    "from app.auth.guards import auth_required" if auth.get('enabled') else "",
                    "",
                    "",
                    'api_bp = Blueprint("api", __name__, url_prefix="/api")',
                    "",
                    "",
                    '@api_bp.get("/health")',
                    "def health():",
                    "    return jsonify({",
                    '        "success": True,',
                    '        "project": current_app.config.get("PROJECT_NAME"),',
                    '        "database": database_health(),',
                    "    })",
                    "",
                    "",
                    '@api_bp.get("/meta")',
                    "def meta():",
                    "    return jsonify({",
                    '        "success": True,',
                    f"        'architecture': {architecture_summary_literal},",
                    "    })",
                    "",
                    "",
                    endpoint_functions if endpoint_functions else '@api_bp.get("/demo")\ndef demo():\n    return jsonify(demo_logic()), 200',
                ]),
            },
            {
                "path": "app/config/__init__.py",
                "description": "Config package marker",
                "content": "\"\"\"Config package.\"\"\"\n",
            },
            {
                "path": "app/config/env_loader.py",
                "description": "Environment-aware Flask configuration",
                "content": dedent(f"""\
                    import os

                    from dotenv import load_dotenv


                    load_dotenv()


                    def _parse_bool(value, default=False):
                        if value is None:
                            return default
                        return str(value).strip().lower() in {{"1", "true", "yes", "on"}}


                    def _parse_csv(value, fallback=""):
                        raw_value = fallback if value is None else value
                        return [item.strip() for item in str(raw_value).split(",") if item.strip()]


                    class Config:
                        PROJECT_NAME = os.getenv("PROJECT_NAME", {project_name!r})
                        PROJECT_DESCRIPTION = os.getenv("PROJECT_DESCRIPTION", {project_description!r})
                        ENV = os.getenv("ENV", "development")
                        DEBUG = _parse_bool(os.getenv("DEBUG", "true"), default=True)
                        APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
                        APP_PORT = int(os.getenv("APP_PORT", {str(runtime.get('port', 5000))!r}))
                        RUNTIME = os.getenv("RUNTIME", {runtime.get('runtime', 'gunicorn')!r})
                        SECRET_KEY = os.getenv("FLASK_SECRET_KEY", os.getenv("SECRET_KEY", "change-me"))
                        DATABASE_URL = os.getenv("DATABASE_URL", {database_url!r})
                        CORS_ORIGINS = _parse_csv(os.getenv("CORS_ORIGINS"), fallback="http://localhost:5173,http://127.0.0.1:5173")
                        JWT_SECRET = os.getenv("JWT_SECRET", "change-me")
                        ACCESS_EXP = int(os.getenv("ACCESS_EXP", "1800"))
                        RATE_WINDOW = int(os.getenv("RATE_WINDOW", "60"))
                        RATE_MAX = int(os.getenv("RATE_MAX", "30"))


                    def init_config(app):
                        app.config.from_object(Config)
                    """),
            },
            {
                "path": "app/database/__init__.py",
                "description": "Database package marker",
                "content": "\"\"\"Database package.\"\"\"\n",
            },
            {
                "path": "app/database/models.py",
                "description": "Sample SQLAlchemy model",
                "content": dedent("""\
                    from datetime import datetime

                    from sqlalchemy import DateTime, Integer, String, Text
                    from sqlalchemy.orm import Mapped, mapped_column

                    from .sqlalchemy_connector import Base


                    class AuditEvent(Base):
                        __tablename__ = "audit_events"

                        id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
                        event_type: Mapped[str] = mapped_column(String(120), nullable=False)
                        payload: Mapped[str | None] = mapped_column(Text, nullable=True)
                        created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
                    """),
            },
            {
                "path": "app/database/sqlalchemy_connector.py",
                "description": "SQLAlchemy engine, session factory, and health helpers",
                "content": dedent(f"""\
                    from sqlalchemy import create_engine, text
                    from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

                    from app.config.env_loader import Config


                    DATABASE_URL = Config.DATABASE_URL
                    engine_kwargs = {{}}
                    if DATABASE_URL.startswith("sqlite"):
                        engine_kwargs["connect_args"] = {{"check_same_thread": False}}

                    engine = create_engine(DATABASE_URL, pool_pre_ping=True, **engine_kwargs)
                    SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))
                    Base = declarative_base()


                    def get_db():
                        db = SessionLocal()
                        try:
                            yield db
                        finally:
                            db.close()


                    def init_db():
                        from . import models  # noqa: F401

                        Base.metadata.create_all(bind=engine)


                    def database_health():
                        try:
                            with engine.connect() as connection:
                                connection.execute(text("SELECT 1"))
                            return {{"status": "ok", "url": DATABASE_URL}}
                        except Exception as error:
                            return {{"status": "error", "message": str(error)}}
                    """),
            },
            {
                "path": "app/security/__init__.py",
                "description": "Security package marker",
                "content": "\"\"\"Security package.\"\"\"\n",
            },
            {
                "path": "app/security/csrf_protection.py",
                "description": "Minimal CSRF helper for demo parity with the stub layout",
                "content": dedent("""\
                    SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


                    def is_safe_method(method):
                        return str(method or "").upper() in SAFE_METHODS
                    """),
            },
            {
                "path": "app/security/rate_limit.py",
                "description": "In-memory demo rate limiter",
                "content": dedent("""\
                    import time
                    from collections import defaultdict, deque
                    from functools import wraps

                    from flask import current_app, jsonify, request


                    REQUEST_BUCKETS = defaultdict(deque)


                    def rate_limit():
                        def decorator(view_func):
                            @wraps(view_func)
                            def wrapper(*args, **kwargs):
                                window = int(current_app.config.get("RATE_WINDOW", 60))
                                maximum = int(current_app.config.get("RATE_MAX", 30))
                                bucket_key = (request.remote_addr or "anonymous", request.endpoint)
                                now = time.time()
                                bucket = REQUEST_BUCKETS[bucket_key]

                                while bucket and now - bucket[0] > window:
                                    bucket.popleft()

                                if len(bucket) >= maximum:
                                    return jsonify({
                                        "success": False,
                                        "error": {
                                            "code": "rate_limit_exceeded",
                                            "message": "Too many requests for this endpoint.",
                                        },
                                    }), 429

                                bucket.append(now)
                                return view_func(*args, **kwargs)

                            return wrapper

                        return decorator
                    """),
            },
        ]

        if export_profile.get('include_run_scripts', True):
            files.extend([
                {
                    "path": "setup_and_run.sh",
                    "description": "Local setup and run script for Unix-like systems",
                    "content": self._setup_script(build_config),
                },
                {
                    "path": "setup_and_run.ps1",
                    "description": "Local setup and run script for Windows PowerShell",
                    "content": self._setup_script_powershell(build_config),
                },
                {
                    "path": "smoke_test.sh",
                    "description": "Smoke test script for generated endpoints",
                    "content": self._smoke_test_script(build_config),
                },
            ])

        if export_profile.get('include_docker_compose', True):
            files.append({
                "path": "docker-compose.yml",
                "description": "Single-command demo runtime",
                "content": self._docker_compose(build_config),
            })

        if export_profile.get('include_api_examples', True):
            files.append({
                "path": "demo.http",
                "description": "Ready-to-run HTTP request examples",
                "content": self._demo_http(build_config),
            })

        if frontend_demo:
            files.extend([
                {
                    "path": "app/web/__init__.py",
                    "description": "Web package marker",
                    "content": "\"\"\"Generated demo web frontend.\"\"\"\n",
                },
                {
                    "path": "app/web/routes.py",
                    "description": "Frontend demo route registration",
                    "content": self._join_lines([
                        "from pathlib import Path",
                        "",
                        "from flask import Blueprint, send_from_directory",
                        "",
                        "",
                        'web_bp = Blueprint("web", __name__, static_folder="static", static_url_path="/assets")',
                        "STATIC_ROOT = Path(__file__).resolve().parent / \"static\"",
                        "",
                        "",
                        '@web_bp.get("/")',
                        "def index():",
                        '    return send_from_directory(STATIC_ROOT, "index.html")',
                        "",
                        "",
                        "def register_web_blueprint(app):",
                        "    app.register_blueprint(web_bp)",
                    ]),
                },
                {
                    "path": "app/web/static/index.html",
                    "description": "Embedded run-ready demo frontend",
                    "content": self._frontend_demo_html(build_config),
                },
                {
                    "path": "app/web/static/styles.css",
                    "description": "Demo frontend styles",
                    "content": self._frontend_demo_css(),
                },
                {
                    "path": "app/web/static/app.js",
                    "description": "Demo frontend behavior",
                    "content": self._frontend_demo_js(),
                },
            ])

        if auth.get('enabled'):
            files.extend([
                {
                    "path": "app/auth/__init__.py",
                    "description": "Auth package marker",
                    "content": "\"\"\"Auth package.\"\"\"\n",
                },
                {
                    "path": "app/auth/jwt_auth.py",
                    "description": "JWT issue and verification helpers",
                    "content": dedent("""\
                        import time

                        import jwt
                        from flask import current_app


                        JWT_ALGORITHM = "HS256"


                        def issue_access_token(subject, extra=None):
                            now = int(time.time())
                            payload = {
                                "sub": subject,
                                "iat": now,
                                "exp": now + int(current_app.config.get("ACCESS_EXP", 1800)),
                                **(extra or {}),
                            }
                            return jwt.encode(payload, current_app.config.get("JWT_SECRET"), algorithm=JWT_ALGORITHM)


                        def verify_access_token(token):
                            return jwt.decode(
                                token,
                                current_app.config.get("JWT_SECRET"),
                                algorithms=[JWT_ALGORITHM],
                            )
                        """),
                },
                {
                    "path": "app/auth/session_auth.py",
                    "description": "Session helpers for the generated demo app",
                    "content": dedent("""\
                        from flask import session


                        def login_session(actor):
                            session["demo_user"] = actor


                        def logout_session():
                            session.pop("demo_user", None)


                        def current_session_actor():
                            return session.get("demo_user")
                        """),
                },
                {
                    "path": "app/auth/guards.py",
                    "description": "Authentication decorators and helpers",
                    "content": self._join_lines([
                        "from functools import wraps",
                        "",
                        "from flask import jsonify, request",
                        "",
                        "from .jwt_auth import verify_access_token" if has_jwt else "",
                        "from .session_auth import current_session_actor" if has_session else "",
                        "",
                        "",
                        "def resolve_actor():",
                        "    actor = current_session_actor()" if has_session else "",
                        "    if actor:" if has_session else "",
                        "        return actor" if has_session else "",
                        '    authorization = request.headers.get("Authorization", "")' if has_jwt else "",
                        '    if authorization.lower().startswith("bearer "):' if has_jwt else "",
                        '        token = authorization.split(" ", 1)[1].strip()' if has_jwt else "",
                        "        if token:" if has_jwt else "",
                        "            return verify_access_token(token)" if has_jwt else "",
                        "    return None",
                        "",
                        "",
                        "def auth_required():",
                        "    def decorator(view_func):",
                        "        @wraps(view_func)",
                        "        def wrapper(*args, **kwargs):",
                        "            actor = resolve_actor()",
                        "            if not actor:",
                        "                return jsonify({",
                        '                    "success": False,',
                        '                    "error": {',
                        '                        "code": "unauthorized",',
                        '                        "message": "Provide a valid session or bearer token.",',
                        "                    },",
                        "                }), 401",
                        "            return view_func(*args, **kwargs)",
                        "",
                        "        return wrapper",
                        "",
                        "    return decorator",
                    ]),
                },
                {
                    "path": "app/auth/routes.py",
                    "description": "Auth blueprint for demo login flow",
                    "content": self._join_lines([
                        "from flask import Blueprint, jsonify, request",
                        "",
                        "from .jwt_auth import issue_access_token" if has_jwt else "",
                        "from .guards import resolve_actor",
                        "from .session_auth import login_session, logout_session" if has_session else "",
                        "",
                        "",
                        'auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")',
                        "",
                        "",
                        '@auth_bp.post("/token")',
                        "def token():",
                        "    payload = request.get_json(silent=True) or {}",
                        '    username = payload.get("username") or "demo-user"',
                        "    actor = {",
                        '        "id": "demo-user",',
                        '        "username": username,',
                        f"        'roles': {self._python_literal(auth.get('roles') or ['admin'])},",
                        "    }",
                        "    login_session(actor)" if has_session else "",
                        '    token_value = issue_access_token(actor["id"], {"username": actor["username"], "roles": actor["roles"]})' if has_jwt else '    token_value = ""',
                        "    return jsonify({",
                        '        "success": True,',
                        '        "actor": actor,',
                        '        "access_token": token_value,',
                        "    }), 200",
                        "",
                        "",
                        '@auth_bp.get("/me")',
                        "def me():",
                        "    actor = resolve_actor()",
                        "    if not actor:",
                        "        return jsonify({",
                        '            "success": False,',
                        '            "error": {',
                        '                "code": "unauthorized",',
                        '                "message": "No active actor was found.",',
                        "            },",
                        "        }), 401",
                        '    return jsonify({"success": True, "actor": actor})',
                        "",
                        "",
                        '@auth_bp.post("/logout")',
                        "def logout():",
                        "    logout_session()" if has_session else "",
                        '    return jsonify({"success": True, "message": "Session cleared."})',
                    ]),
                },
            ])

        if export_profile.get('include_demo_notes', True):
            files.append({
                "path": "DEMO_NOTES.md",
                "description": "Pitch-ready demo notes",
                "content": self._demo_notes_markdown(build_config),
            })

        return files

    def _fastapi_endpoint_functions(self, endpoints, auth_profile):
        route_blocks = []
        for endpoint in endpoints:
            function_name = self._slugify(endpoint.get('handler_name') or endpoint.get('name'), fallback='generated_endpoint')
            logic_name = self._endpoint_logic_name(endpoint)
            method = endpoint['method']
            route_path = endpoint['path']
            decorator = method.lower()
            status_code = self._status_code_for_method(method)
            auth_dependency = ''
            logic_invocation = f'{logic_name}()'
            if endpoint.get('auth_required') and auth_profile.get('enabled'):
                auth_dependency = ', actor: dict = Depends(require_actor)'
                logic_invocation = f'{logic_name}(actor=actor)'

            body_arg = ', payload: dict | None = Body(default=None)' if method in self.WRITE_METHODS else ''
            if method in self.WRITE_METHODS:
                logic_invocation = (
                    f'{logic_name}(payload=payload, actor=actor)'
                    if endpoint.get('auth_required') and auth_profile.get('enabled')
                    else f'{logic_name}(payload=payload)'
                )

            lines = [
                f'@router.{decorator}("{route_path}", status_code={status_code})',
                f'async def {function_name}(request: Request{body_arg}{auth_dependency}):',
                f'    response_body = {logic_invocation}',
            ]
            lines.append('    return response_body')
            route_blocks.append("\n".join(lines))
        return "\n\n".join(route_blocks)

    def _build_fastapi_files(self, build_config):
        project = build_config.get('project', {})
        runtime = self._runtime_profile(build_config)
        database = self._database_profile(build_config)
        auth = self._auth_profile(build_config)
        endpoints = self._endpoint_descriptors(build_config)
        export_profile = self._export_profile(build_config)
        frontend_demo = self._frontend_demo_target(build_config)
        run_profile = self._run_profile(build_config)
        architecture_summary_literal = self._python_literal(build_config.get('architecture_summary', {}))
        database_url = database.get('database_url', 'sqlite:///./mvp_app.db')
        project_name = project.get('name') or 'Generated FastAPI'
        project_description = project.get('description') or 'Generated by the no-code backend generator MVP.'
        route_blocks = self._fastapi_endpoint_functions(endpoints, auth)
        endpoint_logic_imports = ", ".join(self._endpoint_logic_name(endpoint) for endpoint in endpoints) if endpoints else "demo_logic"

        security_import = 'from app.core.security import issue_access_token, require_actor, resolve_actor' if auth.get('enabled') else ''
        dependency_import = 'from fastapi import Body, Depends, Request' if auth.get('enabled') else 'from fastapi import Body, Request'

        files = [
            {
                "path": "README.md",
                "description": "Workspace guide for the generated FastAPI backend",
                "content": self._readme(build_config),
            },
            {
                "path": "START_HERE.md",
                "description": "Run-ready quick start guide",
                "content": self._start_here_markdown(build_config),
            },
            {
                "path": "RUN_PROFILE.json",
                "description": "Launch profile for the generated demo",
                "content": json.dumps(run_profile, indent=2) + "\n",
            },
            {
                "path": "ARCHITECTURE_BLUEPRINT.json",
                "description": "Architecture export for submission and downstream AI tooling",
                "content": self._architecture_blueprint_json(build_config),
            },
            {
                "path": "ENDPOINT_MANIFEST.md",
                "description": "Business endpoint contract summary",
                "content": self._endpoint_manifest_markdown(build_config),
            },
            {
                "path": "FRONTEND_HANDOFF.md",
                "description": "Frontend generation brief",
                "content": self._frontend_handoff_markdown(build_config),
            },
            {
                "path": "Dockerfile",
                "description": "Container runtime for the generated backend",
                "content": self._dockerfile('fastapi', runtime),
            },
            {
                "path": "Makefile",
                "description": "Common local commands",
                "content": self._makefile('fastapi', runtime),
            },
            {
                "path": "app/__init__.py",
                "description": "App package marker",
                "content": "\"\"\"Generated FastAPI application.\"\"\"\n",
            },
            {
                "path": "app/main.py",
                "description": "FastAPI entrypoint",
                "content": self._join_lines([
                    "from fastapi import FastAPI",
                    "from fastapi.middleware.cors import CORSMiddleware",
                    "",
                    "from app.api.router import api_router",
                    "from app.core.config import settings",
                    "from app.core.errors import register_exception_handlers",
                    "from app.db.session import init_db",
                    "from app.web.routes import mount_web" if frontend_demo else "",
                    "",
                    "",
                    "app = FastAPI(",
                    "    title=settings.project_name,",
                    "    description=settings.project_description,",
                    '    version="0.1.0",',
                    ")",
                    "",
                    "app.add_middleware(",
                    "    CORSMiddleware,",
                    "    allow_origins=settings.cors_origins,",
                    "    allow_credentials=True,",
                    '    allow_methods=["*"],',
                    '    allow_headers=["*"],',
                    ")",
                    "app.include_router(api_router)",
                    "register_exception_handlers(app)",
                    "mount_web(app)" if frontend_demo else "",
                    "",
                    '@app.on_event("startup")',
                    "def startup_event():",
                    "    init_db()",
                    "",
                    '@app.get("/")' if not frontend_demo else "",
                    "async def root():" if not frontend_demo else "",
                    "    return {" if not frontend_demo else "",
                    '        "project": settings.project_name,' if not frontend_demo else "",
                    '        "framework": "fastapi",' if not frontend_demo else "",
                    '        "status": "running",' if not frontend_demo else "",
                    '        "runtime": settings.runtime,' if not frontend_demo else "",
                    "    }" if not frontend_demo else "",
                ]),
            },
            {
                "path": "app/api/__init__.py",
                "description": "API package marker",
                "content": "\"\"\"API package.\"\"\"\n",
            },
            {
                "path": "app/services/__init__.py",
                "description": "Service layer package marker",
                "content": "\"\"\"Business logic service package.\"\"\"\n",
            },
            {
                "path": "app/services/generated_logic.py",
                "description": "AI-ready business logic extension points",
                "content": self._generated_logic_module(endpoints),
            },
            {
                "path": "app/api/router.py",
                "description": "Root API router",
                "content": self._join_lines([
                    "from fastapi import APIRouter",
                    "",
                    "from .routes import router as generated_router",
                    "from .auth import router as auth_router" if auth.get('enabled') else "",
                    "",
                    "",
                    "api_router = APIRouter()",
                    "api_router.include_router(generated_router)",
                    "api_router.include_router(auth_router)" if auth.get('enabled') else "",
                ]),
            },
            {
                "path": "app/api/routes.py",
                "description": "Generated business routes",
                "content": self._join_lines([
                    "from fastapi import APIRouter",
                    dependency_import,
                    "",
                    "from app.db.session import database_health",
                    f"from app.services.generated_logic import {endpoint_logic_imports}",
                    security_import,
                    "",
                    "",
                    'router = APIRouter(prefix="/api", tags=["generated-api"])',
                    "",
                    "",
                    '@router.get("/health")',
                    "async def health():",
                    "    return {",
                    '        "success": True,',
                    f"        'project': {project_name!r},",
                    '        "database": database_health(),',
                    "    }",
                    "",
                    "",
                    '@router.get("/meta")',
                    "async def meta():",
                    "    return {",
                    '        "success": True,',
                    f"        'architecture': {architecture_summary_literal},",
                    "    }",
                    "",
                    "",
                    route_blocks if route_blocks else '@router.get("/demo")\nasync def demo():\n    return demo_logic()',
                ]),
            },
            {
                "path": "app/core/__init__.py",
                "description": "Core package marker",
                "content": "\"\"\"Core settings and security package.\"\"\"\n",
            },
            {
                "path": "app/core/config.py",
                "description": "Environment-aware FastAPI settings",
                "content": dedent(f"""\
                    import os

                    from dotenv import load_dotenv


                    load_dotenv()


                    def _parse_bool(value, default=False):
                        if value is None:
                            return default
                        return str(value).strip().lower() in {{"1", "true", "yes", "on"}}


                    def _parse_csv(value, fallback=""):
                        raw_value = fallback if value is None else value
                        return [item.strip() for item in str(raw_value).split(",") if item.strip()]


                    class Settings:
                        project_name = os.getenv("PROJECT_NAME", {project_name!r})
                        project_description = os.getenv("PROJECT_DESCRIPTION", {project_description!r})
                        debug = _parse_bool(os.getenv("DEBUG", "true"), default=True)
                        app_host = os.getenv("APP_HOST", "0.0.0.0")
                        app_port = int(os.getenv("APP_PORT", {str(runtime.get('port', 8000))!r}))
                        runtime = os.getenv("RUNTIME", {runtime.get('runtime', 'uvicorn')!r})
                        database_url = os.getenv("DATABASE_URL", {database_url!r})
                        cors_origins = _parse_csv(os.getenv("CORS_ORIGINS"), fallback="http://localhost:5173,http://127.0.0.1:5173")
                        jwt_secret = os.getenv("JWT_SECRET", "change-me")
                        access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
                        rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))


                    settings = Settings()
                    """),
            },
            {
                "path": "app/core/errors.py",
                "description": "Exception handlers for FastAPI",
                "content": dedent("""\
                    from fastapi import Request
                    from fastapi.responses import JSONResponse
                    from starlette.exceptions import HTTPException as StarletteHTTPException


                    def register_exception_handlers(app):
                        @app.exception_handler(StarletteHTTPException)
                        async def http_exception_handler(_request: Request, error: StarletteHTTPException):
                            return JSONResponse(
                                status_code=error.status_code,
                                content={
                                    "success": False,
                                    "error": {
                                        "code": str(error.status_code),
                                        "message": error.detail,
                                    },
                                },
                            )

                        @app.exception_handler(Exception)
                        async def unexpected_exception_handler(_request: Request, error: Exception):
                            return JSONResponse(
                                status_code=500,
                                content={
                                    "success": False,
                                    "error": {
                                        "code": "internal_server_error",
                                        "message": str(error),
                                    },
                                },
                            )
                    """),
            },
            {
                "path": "app/core/security.py",
                "description": "Security helpers for FastAPI auth flows",
                "content": dedent("""\
                    import time
                    from typing import Any, Dict

                    import jwt
                    from fastapi import HTTPException, Request, status

                    from app.core.config import settings


                    JWT_ALGORITHM = "HS256"


                    def issue_access_token(subject: str, extra: Dict[str, Any] | None = None) -> str:
                        now = int(time.time())
                        payload = {
                            "sub": subject,
                            "iat": now,
                            "exp": now + (settings.access_token_expire_minutes * 60),
                            **(extra or {}),
                        }
                        return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


                    def decode_access_token(token: str) -> Dict[str, Any]:
                        return jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])


                    def resolve_actor(request: Request):
                        authorization = request.headers.get("Authorization", "")
                        if not authorization.lower().startswith("bearer "):
                            return None
                        token = authorization.split(" ", 1)[1].strip()
                        if not token:
                            return None
                        try:
                            return decode_access_token(token)
                        except jwt.PyJWTError as error:
                            raise HTTPException(
                                status_code=status.HTTP_401_UNAUTHORIZED,
                                detail=str(error),
                            ) from error


                    def require_actor(request: Request):
                        actor = resolve_actor(request)
                        if not actor:
                            raise HTTPException(
                                status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Provide a valid bearer token.",
                            )
                        return actor
                    """),
            },
            {
                "path": "app/db/__init__.py",
                "description": "Database package marker",
                "content": "\"\"\"Database package.\"\"\"\n",
            },
            {
                "path": "app/db/models.py",
                "description": "Sample SQLAlchemy model",
                "content": dedent("""\
                    from datetime import datetime

                    from sqlalchemy import DateTime, Integer, String, Text
                    from sqlalchemy.orm import Mapped, mapped_column

                    from .session import Base


                    class AuditEvent(Base):
                        __tablename__ = "audit_events"

                        id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
                        event_type: Mapped[str] = mapped_column(String(120), nullable=False)
                        payload: Mapped[str | None] = mapped_column(Text, nullable=True)
                        created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
                    """),
            },
            {
                "path": "app/db/session.py",
                "description": "SQLAlchemy engine, session dependency, and health helpers",
                "content": dedent(f"""\
                    from sqlalchemy import create_engine, text
                    from sqlalchemy.orm import declarative_base, sessionmaker

                    from app.core.config import settings


                    engine_kwargs = {{}}
                    if settings.database_url.startswith("sqlite"):
                        engine_kwargs["connect_args"] = {{"check_same_thread": False}}

                    engine = create_engine(settings.database_url, pool_pre_ping=True, **engine_kwargs)
                    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
                    Base = declarative_base()


                    def get_db():
                        db = SessionLocal()
                        try:
                            yield db
                        finally:
                            db.close()


                    def init_db():
                        from . import models  # noqa: F401

                        Base.metadata.create_all(bind=engine)


                    def database_health():
                        try:
                            with engine.connect() as connection:
                                connection.execute(text("SELECT 1"))
                            return {{"status": "ok", "url": settings.database_url}}
                        except Exception as error:
                            return {{"status": "error", "message": str(error)}}
                    """),
            },
        ]

        if export_profile.get('include_run_scripts', True):
            files.extend([
                {
                    "path": "setup_and_run.sh",
                    "description": "Local setup and run script for Unix-like systems",
                    "content": self._setup_script(build_config),
                },
                {
                    "path": "setup_and_run.ps1",
                    "description": "Local setup and run script for Windows PowerShell",
                    "content": self._setup_script_powershell(build_config),
                },
                {
                    "path": "smoke_test.sh",
                    "description": "Smoke test script for generated endpoints",
                    "content": self._smoke_test_script(build_config),
                },
            ])

        if export_profile.get('include_docker_compose', True):
            files.append({
                "path": "docker-compose.yml",
                "description": "Single-command demo runtime",
                "content": self._docker_compose(build_config),
            })

        if export_profile.get('include_api_examples', True):
            files.append({
                "path": "demo.http",
                "description": "Ready-to-run HTTP request examples",
                "content": self._demo_http(build_config),
            })

        if frontend_demo:
            files.extend([
                {
                    "path": "app/web/__init__.py",
                    "description": "Web package marker",
                    "content": "\"\"\"Generated demo web frontend.\"\"\"\n",
                },
                {
                    "path": "app/web/routes.py",
                    "description": "Frontend demo mounting helpers",
                    "content": dedent("""\
                        import os

                        from fastapi.responses import FileResponse
                        from fastapi.staticfiles import StaticFiles


                        STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


                        def mount_web(app):
                            app.mount("/assets", StaticFiles(directory=STATIC_DIR), name="assets")

                            @app.get("/", include_in_schema=False)
                            async def index():
                                return FileResponse(os.path.join(STATIC_DIR, "index.html"))
                        """),
                },
                {
                    "path": "app/web/static/index.html",
                    "description": "Embedded run-ready demo frontend",
                    "content": self._frontend_demo_html(build_config),
                },
                {
                    "path": "app/web/static/styles.css",
                    "description": "Demo frontend styles",
                    "content": self._frontend_demo_css(),
                },
                {
                    "path": "app/web/static/app.js",
                    "description": "Demo frontend behavior",
                    "content": self._frontend_demo_js(),
                },
            ])

        if auth.get('enabled'):
            files.append({
                "path": "app/api/auth.py",
                "description": "Auth router for demo login flow",
                "content": dedent(f"""\
                    from fastapi import APIRouter, Body, Request

                    from app.core.security import issue_access_token, resolve_actor


                    router = APIRouter(prefix="/api/auth", tags=["auth"])


                    @router.post("/token")
                    async def token(payload: dict | None = Body(default=None)):
                        payload = payload or {{}}
                        username = payload.get("username") or "demo-user"
                        actor = {{
                            "id": "demo-user",
                            "username": username,
                            "roles": {self._python_literal(auth.get('roles') or ['admin'])},
                        }}
                        token_value = issue_access_token(actor["id"], {{
                            "username": actor["username"],
                            "roles": actor["roles"],
                        }})
                        return {{
                            "success": True,
                            "actor": actor,
                            "access_token": token_value,
                        }}


                    @router.get("/me")
                    async def me(request: Request):
                        actor = resolve_actor(request)
                        if not actor:
                            return {{
                                "success": False,
                                "error": {{
                                    "code": "unauthorized",
                                    "message": "No bearer token provided.",
                                }},
                            }}
                        return {{"success": True, "actor": actor}}
                    """),
            })

        if export_profile.get('include_demo_notes', True):
            files.append({
                "path": "DEMO_NOTES.md",
                "description": "Pitch-ready demo notes",
                "content": self._demo_notes_markdown(build_config),
            })

        return files
