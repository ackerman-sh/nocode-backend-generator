import ast
import json
import os
from copy import deepcopy

from config.settings import active_config
from services.generated_file_contract import GeneratedFileContract
from services.gemini_service import GeminiGenerationError, GeminiService

from .mvp_scaffold_generator import PythonMvpScaffoldGenerator
from .workspace_builder import WorkspaceBuilder


class PythonMvpOrchestrator:
    def __init__(self, workspace_path):
        self.workspace_path = workspace_path
        self.config_path = os.path.join(workspace_path, '.config', 'build_config.json')
        self.builder = WorkspaceBuilder(workspace_path)
        self.gemini_service = GeminiService()
        self.file_contract = GeneratedFileContract()
        self.scaffold_generator = PythonMvpScaffoldGenerator()

    def _load_config(self):
        if not os.path.exists(self.config_path):
            raise FileNotFoundError("build_config.json missing. Canvas must be saved before generation.")

        with open(self.config_path, 'r', encoding='utf-8') as file_obj:
            return json.load(file_obj)

    def _framework_base_dependencies(self, framework_choice):
        if framework_choice == 'fastapi':
            return [
                {"name": "fastapi", "spec": ">=0.115"},
                {"name": "uvicorn", "spec": "[standard]>=0.30"},
                {"name": "python-dotenv", "spec": ">=1.0"},
                {"name": "pydantic", "spec": ">=2.7"},
                {"name": "pydantic-settings", "spec": ">=2.4"},
            ]

        return [
            {"name": "Flask", "spec": ">=2.3"},
            {"name": "Flask-Cors", "spec": ">=4.0"},
            {"name": "python-dotenv", "spec": ">=1.0"},
            {"name": "gunicorn", "spec": ">=21.2"},
        ]

    def _framework_env_defaults(self, build_config):
        project = build_config.get('project', {})
        framework_choice = project.get('framework_choice', 'flask')
        env_vars = dict(build_config.get('env_vars') or {})

        env_vars.setdefault('PROJECT_NAME', project.get('name') or 'Generated API')
        env_vars.setdefault('ENV', 'development')
        env_vars.setdefault('DEBUG', 'true')
        env_vars.setdefault('DATABASE_URL', 'sqlite:///./dev.db')
        env_vars.setdefault('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')
        env_vars.setdefault('JWT_SECRET', 'change-me')

        if framework_choice == 'fastapi':
            env_vars.setdefault('ACCESS_TOKEN_EXPIRE_MINUTES', '30')
            env_vars.setdefault('RATE_LIMIT_PER_MINUTE', '60')
        else:
            env_vars.setdefault('ACCESS_EXP', '900')
            env_vars.setdefault('RATE_WINDOW', '60')
            env_vars.setdefault('RATE_MAX', '30')

        return env_vars

    def _validate_python_syntax(self, files):
        for file_info in files:
            if not file_info['path'].endswith('.py'):
                continue
            compile(file_info['content'], file_info['path'], 'exec')

    def _expected_logic_functions(self, config):
        endpoints = list((config.get("dynamic_nodes", {}) or {}).get("endpoints", []) or [])
        if not endpoints:
            return ["demo_logic"]
        return [self.scaffold_generator._endpoint_logic_name(endpoint) for endpoint in endpoints]

    def _function_accepts_keyword(self, function_node, keyword):
        positional_names = [arg.arg for arg in function_node.args.args]
        keyword_only_names = [arg.arg for arg in function_node.args.kwonlyargs]
        return keyword in positional_names or keyword in keyword_only_names or function_node.args.kwarg is not None

    def _generated_logic_skip_reason(self, file_info, config):
        if file_info["path"] != "app/services/generated_logic.py":
            return None

        try:
            module = ast.parse(file_info["content"], filename=file_info["path"])
        except SyntaxError as error:
            return f"Skipped due to syntax error: {error.msg} at line {error.lineno}."

        exported_functions = {}
        for node in module.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                exported_functions[node.name] = node

        missing_functions = []
        async_functions = []
        invalid_signatures = []
        for function_name in self._expected_logic_functions(config):
            function_node = exported_functions.get(function_name)
            if function_node is None:
                missing_functions.append(function_name)
                continue
            if isinstance(function_node, ast.AsyncFunctionDef):
                async_functions.append(function_name)
                continue
            if not self._function_accepts_keyword(function_node, "payload") or not self._function_accepts_keyword(function_node, "actor"):
                invalid_signatures.append(function_name)

        if missing_functions:
            names = ", ".join(missing_functions)
            return f"Skipped because the AI logic file is missing required scaffold callables: {names}."

        if async_functions:
            names = ", ".join(async_functions)
            return f"Skipped because required logic callables must be synchronous functions: {names}."

        if invalid_signatures:
            names = ", ".join(invalid_signatures)
            return (
                "Skipped because required logic callables must accept the keyword arguments "
                f"`payload` and `actor`: {names}."
            )

        internal_imports = []
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "app" or alias.name.startswith("app."):
                        internal_imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module_name = node.module or ""
                if node.level > 0 or module_name == "app" or module_name.startswith("app."):
                    import_target = f"{'.' * node.level}{module_name}".rstrip(".") or "."
                    internal_imports.append(import_target)

        if internal_imports:
            imports = ", ".join(sorted(set(internal_imports)))
            return (
                "Skipped because `app/services/generated_logic.py` must stay self-contained for the MVP overlay and "
                f"cannot import internal scaffold modules: {imports}."
            )

        return None

    def _prepare_ai_overlay_files(self, generated_files, reserved_paths, config):
        accepted = []
        skipped = []

        for file_info in generated_files:
            path = file_info['path']
            if path in reserved_paths:
                skipped.append({
                    "path": path,
                    "reason": "Skipped because the deterministic scaffold already owns this path.",
                })
                continue

            if path.endswith('.py'):
                try:
                    compile(file_info['content'], path, 'exec')
                except SyntaxError as error:
                    skipped.append({
                        "path": path,
                        "reason": f"Skipped due to syntax error: {error.msg} at line {error.lineno}.",
                    })
                    continue

            semantic_skip_reason = self._generated_logic_skip_reason(file_info, config)
            if semantic_skip_reason:
                skipped.append({
                    "path": path,
                    "reason": semantic_skip_reason,
                })
                continue

            accepted.append(file_info)

        return accepted, skipped

    def _ai_overlay_config(self, config, scaffold_files):
        framework_choice = config.get("project", {}).get("framework_choice", "flask")
        scaffold_paths = sorted({file_info["path"] for file_info in scaffold_files})
        overwrite_allowed_paths = []

        if framework_choice in {"flask", "fastapi"}:
            overwrite_allowed_paths.append("app/services/generated_logic.py")

        overlay_config = deepcopy(config)
        generator_config = dict(overlay_config.get("generator") or {})
        generator_config["mode"] = "overlay_only"
        generator_config["ai_overlay"] = {
            "mode": "overlay_only",
            "allowed_output_prefixes": [
                "app/services",
                "app/schemas",
                "app/domain",
                "app/use_cases",
                "app/repositories",
                "app/integrations",
                "tests/generated",
                "docs/generated",
            ],
            "overwrite_allowed_paths": overwrite_allowed_paths,
            "scaffold_paths": scaffold_paths,
            "reserved_paths": [path for path in scaffold_paths if path not in overwrite_allowed_paths],
        }
        overlay_config["generator"] = generator_config
        return overlay_config

    def _run_profile(self, config):
        project = config.get("project", {})
        dynamic_nodes = config.get("dynamic_nodes", {}) or {}
        runtime_profile = dynamic_nodes.get("runtime_profile", {}) or {}
        frontend_targets = dynamic_nodes.get("frontend_handoff", []) or []
        export_profile = dynamic_nodes.get("export_profile", {}) or {}
        frontend_embedded = bool(frontend_targets and frontend_targets[0].get("generate_demo_client", True))
        framework_choice = project.get("framework_choice", "flask")
        port = int(runtime_profile.get("port") or (8000 if framework_choice == "fastapi" else 5000))
        base_url = f"http://localhost:{port}"
        local_run_command = (
            f"uvicorn app.main:app --reload --host 0.0.0.0 --port {port}"
            if framework_choice == "fastapi"
            else "python app.py"
        )
        return {
            "base_url": base_url,
            "app_url": f"{base_url}/" if frontend_embedded else None,
            "api_base_url": f"{base_url}/api",
            "health_url": f"{base_url}/api/health",
            "meta_url": f"{base_url}/api/meta",
            "local_run_command": local_run_command,
            "setup_script": "bash setup_and_run.sh" if export_profile.get("include_run_scripts", True) else None,
            "windows_setup_script": ".\\setup_and_run.ps1" if export_profile.get("include_run_scripts", True) else None,
            "docker_run_command": "docker compose up --build" if export_profile.get("include_docker_compose", True) else None,
            "smoke_test_script": "bash smoke_test.sh" if export_profile.get("include_run_scripts", True) else None,
            "frontend_embedded": frontend_embedded,
        }

    def run(self):
        config = self._load_config()
        project = config.get("project", {})
        framework_choice = project.get("framework_choice", "flask")
        requirements = config.get("requirements", [])
        modules = config.get("module_descriptors", [])

        scaffold_files = self.scaffold_generator.build_files(config)
        scaffold_files = self.file_contract.validate_files(scaffold_files, config)
        self._validate_python_syntax(scaffold_files)
        ai_context_config = self._ai_overlay_config(config, scaffold_files)

        env_path = self.builder.generate_env(self._framework_env_defaults(config))
        requirements_path = self.builder.generate_requirements(
            self._framework_base_dependencies(framework_choice),
            requirements,
        )
        payload_path = self.builder.generate_gemini_payload(ai_context_config)
        architecture_values_path = self.builder.generate_architecture_values(ai_context_config)
        prompt_path = self.builder.generate_gemini_prompt(ai_context_config)
        written_scaffold_files = self.builder.write_files(scaffold_files)
        run_profile = self._run_profile(config)

        manifest = {
            "status": "prepared",
            "workspace_status": "scaffolded",
            "generator_mode": "deterministic_mvp",
            "target_model": config.get("generator", {}).get("target_model", active_config.GEMINI_MODEL),
            "framework_choice": framework_choice,
            "modules_selected": len(modules),
            "gemini_enabled": self.gemini_service.enabled,
            "artifacts": [
                os.path.relpath(env_path, self.workspace_path),
                os.path.relpath(requirements_path, self.workspace_path),
                os.path.relpath(payload_path, self.workspace_path),
                os.path.relpath(architecture_values_path, self.workspace_path),
                os.path.relpath(prompt_path, self.workspace_path),
            ],
            "scaffold_files": written_scaffold_files,
            "generated_files": list(written_scaffold_files),
            "ai_generated_files": [],
            "ai_skipped_files": [],
            "ai_overlay_status": "disabled",
            "ai_error": None,
            "ai_overlay_contract": ai_context_config.get("generator", {}).get("ai_overlay", {}),
            "run_profile": run_profile,
        }

        model_used = None
        review_model_used = None

        if self.gemini_service.enabled and active_config.GEMINI_AUTO_GENERATE:
            manifest["ai_overlay_status"] = "attempted"
            try:
                ai_files, raw_response, model_used = self.gemini_service.generate_files(ai_context_config)
                contract_filtered_files = (
                    (raw_response.get("generation") or {}).get("filtered_out_files")
                    or []
                )
                accepted_ai_files, skipped_ai_files = self._prepare_ai_overlay_files(
                    ai_files,
                    set(ai_context_config.get("generator", {}).get("ai_overlay", {}).get("reserved_paths", [])),
                    config,
                )
                skipped_ai_files = contract_filtered_files + skipped_ai_files
                written_ai_files = self.builder.write_files(accepted_ai_files)

                gemini_response_path = os.path.join(self.workspace_path, '.config', 'gemini_raw_response.json')
                with open(gemini_response_path, 'w', encoding='utf-8') as file_obj:
                    json.dump(raw_response, file_obj, indent=2)

                review_payload = raw_response.get("review") or {}
                review_model_used = review_payload.get("model_used")
                gemini_review_path = os.path.join(self.workspace_path, '.config', 'gemini_review.json')
                with open(gemini_review_path, 'w', encoding='utf-8') as file_obj:
                    json.dump(review_payload, file_obj, indent=2)

                manifest["artifacts"].append(os.path.relpath(gemini_response_path, self.workspace_path))
                manifest["artifacts"].append(os.path.relpath(gemini_review_path, self.workspace_path))
                manifest["ai_generated_files"] = written_ai_files
                manifest["ai_skipped_files"] = skipped_ai_files
                manifest["generated_files"] = written_scaffold_files + written_ai_files
                manifest["ai_overlay_status"] = "generated"
                manifest["model_used"] = model_used
                manifest["review_model_used"] = review_model_used
                manifest["review_summary"] = review_payload.get("summary", "")
                if written_ai_files:
                    manifest["status"] = "generated"
                    manifest["workspace_status"] = "generated"
            except GeminiGenerationError as error:
                manifest["ai_overlay_status"] = "failed"
                manifest["ai_failure_reason"] = self.gemini_service.error_reason(error)
                manifest["ai_error"] = str(error)
            except Exception as error:
                manifest["ai_overlay_status"] = "failed"
                manifest["ai_failure_reason"] = "provider_error"
                manifest["ai_error"] = f"Unexpected Gemini overlay failure: {error}"

        manifest_path = self.builder.generate_generation_manifest(manifest)
        manifest["artifacts"].append(os.path.relpath(manifest_path, self.workspace_path))

        return {
            "status": manifest["status"],
            "workspace_status": manifest["workspace_status"],
            "modules_selected": len(modules),
            "requirements_resolved": len(requirements),
            "artifacts": manifest["artifacts"],
            "gemini_enabled": self.gemini_service.enabled,
            "auto_generated": bool(manifest["ai_generated_files"]),
            "generated_files": manifest["generated_files"],
            "scaffold_files": manifest["scaffold_files"],
            "ai_generated_files": manifest["ai_generated_files"],
            "ai_skipped_files": manifest["ai_skipped_files"],
            "ai_overlay_status": manifest["ai_overlay_status"],
            "ai_failure_reason": manifest.get("ai_failure_reason"),
            "ai_error": manifest["ai_error"],
            "model_used": model_used,
            "review_model_used": review_model_used,
            "run_profile": run_profile,
        }
