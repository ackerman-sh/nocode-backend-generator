import json
import os

from services.generation_prompt_service import GenerationPromptService


class WorkspaceBuilder:
    def __init__(self, workspace_path):
        self.workspace_path = workspace_path
        self.config_dir = os.path.join(workspace_path, '.config')
        self.prompt_service = GenerationPromptService()

    def _write_text(self, target_path, content):
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        with open(target_path, 'w', encoding='utf-8') as file_obj:
            file_obj.write(content)
        if target_path.endswith('.sh'):
            os.chmod(target_path, 0o755)

    def _write_json(self, target_path, payload):
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        with open(target_path, 'w', encoding='utf-8') as file_obj:
            json.dump(payload, file_obj, indent=2)

    def generate_env(self, env_vars):
        env_path = os.path.join(self.workspace_path, '.env.example')
        lines = ["# Auto-generated environment variables for the generated backend"]
        for key in sorted(env_vars):
            lines.append(f"{key}={env_vars[key]}")
        self._write_text(env_path, "\n".join(lines) + "\n")
        return env_path

    def generate_requirements(self, base_deps, module_deps):
        req_path = os.path.join(self.workspace_path, 'requirements.txt')
        merged_deps = {}

        for dep in base_deps + module_deps:
            name = dep.get("name")
            spec = dep.get("spec", "")
            if name:
                merged_deps[name] = spec

        lines = ["# Auto-generated requirements for the selected Python modules"]
        for name in sorted(merged_deps):
            lines.append(f"{name}{merged_deps[name]}")

        self._write_text(req_path, "\n".join(lines) + "\n")
        return req_path

    def generate_gemini_payload(self, build_config):
        payload_path = os.path.join(self.config_dir, 'gemini_generation_payload.json')
        self._write_json(payload_path, build_config)
        return payload_path

    def generate_architecture_values(self, build_config):
        values_path = os.path.join(self.config_dir, 'architecture_values.json')
        self._write_json(values_path, self.prompt_service.build_architecture_values(build_config))
        return values_path

    def generate_gemini_prompt(self, build_config):
        prompt_path = os.path.join(self.workspace_path, 'GEMINI_CONTEXT.md')
        self._write_text(prompt_path, self.prompt_service.build_prompt(build_config))
        return prompt_path

    def generate_generation_manifest(self, manifest_payload):
        manifest_path = os.path.join(self.config_dir, 'generation_manifest.json')
        self._write_json(manifest_path, manifest_payload)
        return manifest_path

    def write_files(self, files):
        written_files = []

        for file_info in files:
            relative_path = file_info['path']
            target_path = os.path.normpath(os.path.join(self.workspace_path, relative_path))
            if not target_path.startswith(os.path.normpath(self.workspace_path)):
                continue

            self._write_text(target_path, file_info.get('content', ''))
            written_files.append({
                "path": relative_path,
                "description": file_info.get('description', ''),
            })

        return written_files
