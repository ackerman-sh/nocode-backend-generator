import os
import re

from config.settings import active_config


class GeneratedFileContractError(Exception):
    pass


class GeneratedFileContract:
    RESERVED_PATHS = {
        '.env.example',
        'requirements.txt',
        'GEMINI_CONTEXT.md',
        '.config/build_config.json',
        '.config/gemini_generation_payload.json',
        '.config/architecture_values.json',
        '.config/generation_manifest.json',
        '.config/gemini_raw_response.json',
        '.config/gemini_review.json',
    }
    FORBIDDEN_SEGMENTS = {
        '.git',
        '.config',
        '__pycache__',
        'node_modules',
        'dist',
        'env',
        'venv',
        '.venv',
    }
    ALLOWED_EXTENSIONS = {
        '.py',
        '.js',
        '.jsx',
        '.css',
        '.html',
        '.http',
        '.sh',
        '.ps1',
        '.md',
        '.txt',
        '.toml',
        '.yaml',
        '.yml',
        '.ini',
        '.cfg',
        '.json',
    }
    ALLOWED_FILENAMES = {
        'Dockerfile',
        'Makefile',
        'requirements.txt',
        '.env.example',
        'alembic.ini',
    }
    SECRET_LITERAL_PATTERNS = [
        re.compile(r'(?im)\b(secret|token|password|api[_-]?key)\b\s*[:=]\s*["\'][^"\']{8,}["\']'),
        re.compile(r'(?im)\b(jwt[_-]?secret|secret[_-]?key)\b\s*[:=]\s*["\'][^"\']{8,}["\']'),
    ]

    def __init__(self, max_files=None, max_file_bytes=None):
        self.max_files = max_files or active_config.GEMINI_MAX_FILES
        self.max_file_bytes = max_file_bytes or active_config.GEMINI_MAX_FILE_BYTES

    def _overlay_contract(self, build_config):
        generator = dict((build_config or {}).get('generator', {}) or {})
        overlay = dict(generator.get('ai_overlay') or (build_config or {}).get('ai_overlay') or {})
        mode = str(generator.get('mode') or overlay.get('mode') or '').strip().lower()
        return {
            "enabled": mode in {'overlay', 'overlay_only'},
            "allowed_output_prefixes": [
                str(value).strip('/ ')
                for value in overlay.get('allowed_output_prefixes', [])
                if str(value or '').strip()
            ],
            "overwrite_allowed_paths": [
                str(value).replace('\\', '/').strip('/ ')
                for value in overlay.get('overwrite_allowed_paths', [])
                if str(value or '').strip()
            ],
        }

    def _matches_allowed_prefix(self, normalized_path, allowed_prefixes):
        for prefix in allowed_prefixes:
            if normalized_path == prefix or normalized_path.startswith(f"{prefix}/"):
                return True
        return False

    def filter_overlay_files(self, files, build_config):
        overlay_contract = self._overlay_contract(build_config)
        if not overlay_contract["enabled"]:
            return list(files or []), []

        accepted = []
        skipped = []

        for index, file_info in enumerate(files or []):
            if not isinstance(file_info, dict):
                raise GeneratedFileContractError(f"Generated file at index {index} is not an object.")

            normalized_path = self.normalize_relative_path(file_info.get('path'))
            allowed = normalized_path in overlay_contract["overwrite_allowed_paths"] or self._matches_allowed_prefix(
                normalized_path,
                overlay_contract["allowed_output_prefixes"],
            )

            if not allowed:
                skipped.append({
                    "path": normalized_path,
                    "reason": "Skipped because the path is outside the approved AI overlay contract.",
                })
                continue

            accepted.append({
                **file_info,
                "path": normalized_path,
            })

        return accepted, skipped

    def normalize_relative_path(self, raw_path, allow_reserved=False):
        relative_path = str(raw_path or '').strip().replace('\\', '/')
        if not relative_path:
            raise GeneratedFileContractError("Generated file path is blank.")
        if relative_path.startswith('/') or relative_path.startswith('../') or '/../' in f'/{relative_path}':
            raise GeneratedFileContractError(f"Generated file path '{relative_path}' is outside the workspace.")

        normalized = os.path.normpath(relative_path).replace('\\', '/')
        if normalized in {'.', ''} or normalized.startswith('../'):
            raise GeneratedFileContractError(f"Generated file path '{relative_path}' is invalid.")

        segments = normalized.split('/')
        for segment in segments[:-1]:
            if segment in self.FORBIDDEN_SEGMENTS:
                raise GeneratedFileContractError(f"Generated file path '{normalized}' targets a forbidden directory.")
            if segment.startswith('.'):
                raise GeneratedFileContractError(f"Generated file path '{normalized}' targets a hidden directory.")

        basename = segments[-1]
        if normalized in self.RESERVED_PATHS and not allow_reserved:
            raise GeneratedFileContractError(f"Generated file path '{normalized}' is reserved by the engine.")
        if basename.startswith('.') and basename not in self.ALLOWED_FILENAMES:
            raise GeneratedFileContractError(f"Generated file path '{normalized}' uses a forbidden hidden filename.")

        extension = os.path.splitext(basename)[1].lower()
        if basename not in self.ALLOWED_FILENAMES and extension not in self.ALLOWED_EXTENSIONS:
            raise GeneratedFileContractError(
                f"Generated file path '{normalized}' uses an unsupported file extension."
            )

        return normalized

    def _contains_literal_secret(self, content):
        normalized = content or ''
        if 'os.getenv(' in normalized or 'os.environ.get(' in normalized or 'BaseSettings' in normalized:
            return False
        return any(pattern.search(normalized) for pattern in self.SECRET_LITERAL_PATTERNS)

    def validate_files(self, files, build_config):
        overlay_contract = self._overlay_contract(build_config)
        if not isinstance(files, list):
            raise GeneratedFileContractError("Gemini output must be a JSON array of file objects.")
        if not files:
            raise GeneratedFileContractError("Gemini returned an empty file list.")
        if len(files) > self.max_files:
            raise GeneratedFileContractError(
                f"Gemini returned {len(files)} files; maximum allowed is {self.max_files}."
            )

        normalized_files = []
        seen_paths = set()

        for index, file_info in enumerate(files):
            if not isinstance(file_info, dict):
                raise GeneratedFileContractError(f"Generated file at index {index} is not an object.")

            normalized_path = self.normalize_relative_path(file_info.get('path'))
            if normalized_path in seen_paths:
                raise GeneratedFileContractError(f"Gemini returned duplicate file path '{normalized_path}'.")

            if overlay_contract["enabled"]:
                allowed = normalized_path in overlay_contract["overwrite_allowed_paths"] or self._matches_allowed_prefix(
                    normalized_path,
                    overlay_contract["allowed_output_prefixes"],
                )
                if not allowed:
                    raise GeneratedFileContractError(
                        f"Generated file path '{normalized_path}' is outside the approved AI overlay paths."
                    )

            content = file_info.get('content')
            if not isinstance(content, str) or not content.strip():
                raise GeneratedFileContractError(f"Generated file '{normalized_path}' has empty content.")

            file_size = len(content.encode('utf-8'))
            if file_size > self.max_file_bytes:
                raise GeneratedFileContractError(
                    f"Generated file '{normalized_path}' exceeds the maximum size of {self.max_file_bytes} bytes."
                )

            if self._contains_literal_secret(content):
                raise GeneratedFileContractError(
                    f"Generated file '{normalized_path}' appears to contain a hard-coded secret."
                )

            seen_paths.add(normalized_path)
            normalized_files.append({
                "path": normalized_path,
                "description": str(file_info.get('description') or '').strip(),
                "content": content,
            })

        project = build_config.get('project', {})
        framework_profile = build_config.get('framework_profile', {})
        entrypoint = framework_profile.get('entrypoint') or project.get('entrypoint')
        if entrypoint and not overlay_contract["enabled"] and entrypoint not in seen_paths:
            raise GeneratedFileContractError(
                f"Gemini output must include the framework entrypoint '{entrypoint}'."
            )

        python_files = [file_info for file_info in normalized_files if file_info['path'].endswith('.py')]
        if not python_files:
            raise GeneratedFileContractError("Gemini output must include at least one Python source file.")

        return normalized_files
