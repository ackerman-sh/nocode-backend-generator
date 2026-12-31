import json
import re


FRAMEWORK_PROMPT_RULES = {
    ('python', 'flask'): [
        "Use Flask app factory conventions where appropriate.",
        "Prefer blueprints, service modules, and SQLAlchemy session management.",
        "Return JSON APIs and keep route handlers thin.",
        "Use environment-driven config and production-safe defaults.",
    ],
    ('python', 'fastapi'): [
        "Use FastAPI router modules and dependency injection.",
        "Use Pydantic models for request and response schemas.",
        "Prefer async endpoints for I/O paths and uvicorn-ready startup.",
        "Use environment-driven config and production-safe defaults.",
    ],
}


class GenerationPromptService:
    def _logic_function_names(self, build_config):
        endpoints = list((build_config.get('dynamic_nodes', {}) or {}).get('endpoints', []) or [])
        if not endpoints:
            return ['demo_logic']

        names = []
        for endpoint in endpoints:
            raw_value = endpoint.get('handler_name') or endpoint.get('name') or 'generated_endpoint'
            normalized = re.sub(r'[^a-zA-Z0-9]+', '_', str(raw_value).strip()).strip('_').lower()
            names.append(f"{normalized or 'generated_endpoint'}_logic")
        return names

    def _overlay_contract(self, build_config):
        generator = dict(build_config.get('generator', {}) or {})
        overlay = dict(generator.get('ai_overlay') or build_config.get('ai_overlay') or {})
        mode = str(generator.get('mode') or overlay.get('mode') or '').strip().lower()
        return {
            "enabled": mode in {'overlay', 'overlay_only'},
            "mode": mode or 'full_generation',
            "allowed_output_prefixes": list(overlay.get('allowed_output_prefixes') or []),
            "overwrite_allowed_paths": list(overlay.get('overwrite_allowed_paths') or []),
            "reserved_paths": list(overlay.get('reserved_paths') or []),
            "scaffold_paths": list(overlay.get('scaffold_paths') or []),
        }

    def build_architecture_values(self, build_config):
        project = build_config.get('project', {})
        framework_profile = build_config.get('framework_profile', {})
        architecture = build_config.get('architecture', {})
        module_descriptors = build_config.get('module_descriptors', [])
        dynamic_nodes = build_config.get('dynamic_nodes', {})
        style_reference = build_config.get('style_reference', {})

        return {
            "project": project,
            "framework_profile": framework_profile,
            "architecture_summary": build_config.get('architecture_summary', {}),
            "dynamic_nodes": dynamic_nodes,
            "environment_values": build_config.get('env_vars', {}),
            "requirements": build_config.get('requirements', []),
            "style_reference": style_reference,
            "module_values": [
                {
                    "module_key": descriptor.get('module_key'),
                    "category": descriptor.get('category'),
                    "description": descriptor.get('description'),
                    "values": descriptor.get('values', {}),
                    "dependencies": descriptor.get('dependencies', []),
                }
                for descriptor in module_descriptors
            ],
            "canvas": {
                "nodes": architecture.get('nodes', []),
                "edges": architecture.get('edges', []),
            },
        }

    def build_prompt(self, build_config):
        project = build_config.get('project', {})
        framework_language = project.get('framework_language', 'python')
        framework_choice = project.get('framework_choice', 'flask')
        framework_profile = build_config.get('framework_profile', {})
        architecture_values = self.build_architecture_values(build_config)
        module_descriptors = build_config.get('module_descriptors', [])
        overlay_contract = self._overlay_contract(build_config)
        logic_function_names = self._logic_function_names(build_config)

        framework_rules = FRAMEWORK_PROMPT_RULES.get(
            (framework_language, framework_choice),
            FRAMEWORK_PROMPT_RULES[('python', 'flask')],
        )

        lines = ["# Initial Generation Prompt", ""]
        if overlay_contract["enabled"]:
            lines.extend([
                "You are generating additive AI overlay files for an already scaffolded backend workspace.",
                "Treat the provided architecture values as the source of truth.",
                "The deterministic scaffold already created the entrypoint, framework wiring, config, database layer, auth layer, docs, and run scripts.",
                "Generate only focused implementation add-ons or approved overwrite files that deepen the business logic without rebuilding the base project.",
                "Do not invent modules outside the declared framework unless needed for the additive logic.",
                "Do not overwrite engine-managed artifacts such as `.env.example`, `requirements.txt`, `GEMINI_CONTEXT.md`, or anything under `.config/`.",
            ])
        else:
            lines.extend([
                "You are generating a production-oriented backend codebase from a strict architecture contract.",
                "Treat the provided architecture values as the source of truth.",
                "Do not invent modules outside the declared framework unless needed for framework wiring.",
                "Do not ignore declared environment variables, dependencies, or architecture edges.",
                "Do not overwrite engine-managed artifacts such as `.env.example`, `requirements.txt`, `GEMINI_CONTEXT.md`, or anything under `.config/`.",
            ])

        lines.extend([
            "",
            "## Hard Rules",
            "1. Output JSON only.",
            "2. Return an array of file objects with `path`, `description`, and `content`.",
            "3. Keep every `path` relative to the workspace root.",
            "4. Do not use markdown fences in file content.",
            "5. Do not include secrets or concrete credentials in generated files.",
            "6. Respect the selected framework and module descriptors.",
            "7. Generate only files relevant to this project workspace.",
            (
                "8. Do not regenerate the framework entrypoint or deterministic scaffold files unless a path is explicitly listed in `overwrite_allowed_paths`."
                if overlay_contract["enabled"]
                else "8. Include the framework entrypoint file in the response."
            ),
            "9. Do not return duplicate file paths.",
            "10. Do not target hidden folders, `.config`, `node_modules`, `dist`, `env`, or `venv`.",
            "",
            "## Project",
            f"- Name: {project.get('name', '')}",
            f"- Description: {project.get('description', '')}",
            f"- Language: {framework_language}",
            f"- Framework: {framework_choice}",
            f"- Display profile: {framework_profile.get('display_name', '')}",
            f"- Entrypoint target: {framework_profile.get('entrypoint', '')}",
            "",
            "## Framework Rules",
        ])

        for rule in framework_rules:
            lines.append(f"- {rule}")

        lines.extend([
            "",
            "## Required Outputs",
        ])
        for target in framework_profile.get('required_outputs', []):
            lines.append(f"- {target}")

        lines.extend([
            "",
            "## Architecture Rules",
        ])
        for rule in framework_profile.get('architecture_rules', []):
            lines.append(f"- {rule}")

        if overlay_contract["enabled"]:
            lines.extend([
                "",
                "## Overlay Contract",
                f"- Mode: {overlay_contract['mode']}",
                "- This is not a full-project rewrite. The workspace already exists and should keep running from the deterministic scaffold.",
                "- Prefer business logic files, schemas, repositories, integrations, tests, and technical docs that fit the existing scaffold.",
                "- Prefer the AI-owned slot file `app/services/generated_logic.py` when business behavior can be upgraded there.",
                "- Keep `app/services/generated_logic.py` self-contained for this MVP overlay. Do not import internal scaffold modules such as `app.api.*`, `app.auth.*`, `app.database.*`, `app.db.*`, or `app.core.*`.",
                "- Do not rewrite route shell files such as `app/api/routes.py`, `app/api/router.py`, `app.py`, or `app/main.py` unless they are explicitly listed as overwrite-allowed paths.",
            ])
            if logic_function_names:
                lines.append("- If you return `app/services/generated_logic.py`, it must preserve these exact callable names:")
                for function_name in logic_function_names:
                    lines.append(f"  - {function_name}(payload=None, actor=None)")
            for prefix in overlay_contract["allowed_output_prefixes"]:
                lines.append(f"- Allowed prefix: {prefix}")
            for path in overlay_contract["overwrite_allowed_paths"]:
                lines.append(f"- Overwrite allowed: {path}")
            for path in overlay_contract["reserved_paths"][:24]:
                lines.append(f"- Reserved scaffold path: {path}")

        lines.extend([
            "",
            "## Selected Modules",
        ])
        if module_descriptors:
            for descriptor in module_descriptors:
                lines.append(f"- {descriptor.get('module_key')}: {descriptor.get('description', '')}")
                lines.append(f"  values: {json.dumps(descriptor.get('values', {}), ensure_ascii=True)}")
                lines.append(f"  dependencies: {json.dumps(descriptor.get('dependencies', []), ensure_ascii=True)}")
        else:
            lines.append("- No modules selected.")

        lines.extend([
            "",
            "## Architecture Values",
            "```json",
            json.dumps(architecture_values, indent=2),
            "```",
            "",
            "## Output Contract",
            "- Return only a JSON array.",
            "- Each object must include `path` and `content`; `description` is recommended.",
            (
                "- Prefer focused implementation add-ons that enrich the existing scaffold and its AI-owned extension points."
                if overlay_contract["enabled"]
                else "- Prefer a complete runnable backend skeleton for the selected framework."
            ),
            (
                "- Prioritize `app/services/generated_logic.py` before inventing broader file sets, then add helpers only under the allowed prefixes."
                if overlay_contract["enabled"]
                else "- Include the framework entrypoint, config, API, auth, and database layers when supported by the architecture."
            ),
            "- Do not include files already generated by the engine: `.env.example`, `requirements.txt`, `GEMINI_CONTEXT.md`, or `.config/*`.",
        ])

        return "\n".join(lines) + "\n"

    def build_review_prompt(self, build_config, files):
        project = build_config.get('project', {})
        framework_profile = build_config.get('framework_profile', {})
        overlay_contract = self._overlay_contract(build_config)
        logic_function_names = self._logic_function_names(build_config)

        payload = {
            "project": project,
            "framework_profile": framework_profile,
            "architecture_values": self.build_architecture_values(build_config),
            "generated_files": files,
        }
        if overlay_contract["enabled"]:
            payload["overlay_contract"] = overlay_contract
            payload["required_logic_functions"] = logic_function_names

        lines = [
            "# Generation Review Prompt",
            "",
            (
                "You are reviewing additive backend overlay files against a strict architecture and security contract."
                if overlay_contract["enabled"]
                else "You are reviewing a generated backend file set against a strict architecture and security contract."
            ),
            "Reject outputs that violate the framework contract, architecture, path rules, or security rules.",
            "",
            "## Review Rules",
            "1. Output JSON only.",
            "2. Return one object with `approved`, `summary`, and `issues`.",
            "3. Set `approved` to false if there is any critical path, architecture, or security issue.",
            "4. Each issue must include `severity`, `code`, and `message`; include `path` when relevant.",
            (
                "5. Reject hard-coded secrets, invalid file paths, duplicate responsibilities, scaffold rewrites outside the approved overwrite list, and files unrelated to the architecture."
                if overlay_contract["enabled"]
                else "5. Reject hard-coded secrets, invalid file paths, missing entrypoints, duplicate responsibilities, and files unrelated to the architecture."
            ),
            "6. Reject attempts to write `.config/*`, `.env.example`, `requirements.txt`, or `GEMINI_CONTEXT.md`.",
            (
                "7. Approve focused additive files even if they are not a full application, as long as they stay within the overlay contract and improve the existing scaffold."
                if overlay_contract["enabled"]
                else "7. Reject incomplete file sets that cannot serve as the selected framework's base application."
            ),
            "",
            "## Review Payload",
            "```json",
            json.dumps(payload, indent=2),
            "```",
            "",
            "## Output Contract",
            '- Return only: {"approved": true|false, "summary": "...", "issues": [...]}',
        ]

        return "\n".join(lines) + "\n"

    def build_json_repair_prompt(self, raw_text, schema):
        payload = {
            "schema": schema,
            "malformed_response": raw_text,
        }

        lines = [
            "# JSON Repair Prompt",
            "",
            "You are repairing a malformed JSON response from a backend code generator.",
            "Return valid JSON only.",
            "Do not add markdown fences, commentary, or explanations.",
            "Preserve the original structure and values as closely as possible.",
            "Fix escaping, quoting, commas, and truncation artifacts when possible.",
            "If the malformed response cannot be repaired into a valid structure matching the schema, return an empty value of the correct type.",
            "",
            "## Required Schema",
            "```json",
            json.dumps(schema, indent=2),
            "```",
            "",
            "## Malformed Response",
            "```text",
            raw_text,
            "```",
        ]

        return "\n".join(lines) + "\n"
