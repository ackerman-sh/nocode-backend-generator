import json
import re
import urllib.error
import urllib.parse
import urllib.request

from config.settings import active_config
from services.generated_file_contract import GeneratedFileContract, GeneratedFileContractError
from services.generation_prompt_service import GenerationPromptService
from services.gemini_usage_service import GeminiUsageService

try:
    from google import genai
except ImportError:  # pragma: no cover - optional runtime dependency
    genai = None


class GeminiGenerationError(Exception):
    pass


class GeminiService:
    _key_cursor = 0

    def __init__(self, api_key=None, model=None):
        self.api_keys = self._normalize_api_keys(api_key)
        if self.api_keys:
            self.current_key_index = GeminiService._key_cursor % len(self.api_keys)
        else:
            self.current_key_index = 0
        self.model = model or active_config.GEMINI_MODEL
        self.fallback_models = list(active_config.GEMINI_FALLBACK_MODELS or [])
        self.review_model = active_config.GEMINI_REVIEW_MODEL or self.model
        self.prompt_service = GenerationPromptService()
        self.file_contract = GeneratedFileContract()
        self.usage_service = GeminiUsageService()

    @property
    def enabled(self):
        return bool(self.api_keys)

    def _normalize_api_keys(self, api_key):
        if isinstance(api_key, (list, tuple, set)):
            candidates = list(api_key)
        elif api_key:
            candidates = [api_key]
        else:
            candidates = list(active_config.GEMINI_API_KEYS or [])

        deduped = []
        for candidate in candidates:
            value = str(candidate or '').strip()
            if not value or value in deduped:
                continue
            deduped.append(value)
        return deduped

    def _current_api_key(self):
        if not self.api_keys:
            return ''
        return self.api_keys[self.current_key_index]

    def _current_api_key_label(self):
        if not self.api_keys:
            return 'key-0'
        key_value = self._current_api_key()
        return f"key-{self.current_key_index + 1}-...{key_value[-4:]}"

    def _rotate_key(self):
        if len(self.api_keys) <= 1:
            return
        self.current_key_index = (self.current_key_index + 1) % len(self.api_keys)
        GeminiService._key_cursor = self.current_key_index

    def _endpoint(self, model_name, api_key):
        model_name = urllib.parse.quote(model_name, safe='')
        api_key = urllib.parse.quote(api_key, safe='')
        return (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent?key={api_key}"
        )

    def _file_schema(self):
        return {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "path": {"type": "STRING"},
                    "description": {"type": "STRING"},
                    "content": {"type": "STRING"},
                },
                "required": ["path", "content"],
            },
        }

    def _build_prompt(self, build_config):
        return self.prompt_service.build_prompt(build_config)

    def _build_review_prompt(self, build_config, files):
        return self.prompt_service.build_review_prompt(build_config, files)

    def _build_json_repair_prompt(self, raw_text, schema):
        return self.prompt_service.build_json_repair_prompt(raw_text, schema)

    def _candidate_models(self):
        ordered_models = [self.model] + self.fallback_models
        deduped = []
        for model_name in ordered_models:
            if model_name and model_name not in deduped:
                deduped.append(model_name)
        return deduped

    def _is_retryable_quota_error(self, error):
        message = str(error)
        return (
            '429' in message
            or 'RESOURCE_EXHAUSTED' in message
            or 'quota' in message.lower()
        )

    def _is_network_error(self, error):
        message = str(error).lower()
        return (
            'connection failed' in message
            or 'temporary failure' in message
            or 'name resolution' in message
            or 'timed out' in message
            or 'timeout' in message
            or 'connection reset' in message
            or 'unreachable' in message
            or 'urlerror' in message
            or 'ssl:' in message
        )

    def _is_deprecated_or_unavailable_error(self, error):
        message = str(error).lower()
        return (
            'deprecated' in message
            or 'not found' in message
            or 'model not found' in message
            or 'unsupported' in message
            or 'unimplemented' in message
            or '404' in message
        )

    def _is_transient_provider_error(self, error):
        message = str(error).lower()
        return (
            '503' in message
            or 'unavailable' in message
            or 'high demand' in message
            or 'overloaded' in message
            or 'try again later' in message
        )

    def _should_rotate_key(self, error):
        return (
            self._is_retryable_quota_error(error)
            or self._is_network_error(error)
            or self._is_transient_provider_error(error)
        )

    def _should_try_next_model(self, error):
        return (
            self._is_retryable_quota_error(error)
            or self._is_network_error(error)
            or self._is_transient_provider_error(error)
            or self._is_deprecated_or_unavailable_error(error)
        )

    def error_reason(self, error):
        if self._is_retryable_quota_error(error):
            return 'all_keys_exhausted'
        if self._is_network_error(error):
            return 'network_error'
        if self._is_transient_provider_error(error):
            return 'provider_unavailable'
        if self._is_deprecated_or_unavailable_error(error):
            return 'provider_api_unavailable'
        return 'provider_error'

    def _usage_status_for_error(self, error):
        reason = self.error_reason(error)
        if reason == 'all_keys_exhausted':
            return 'quota_exceeded'
        if reason == 'network_error':
            return 'network_error'
        if reason == 'provider_unavailable':
            return 'provider_unavailable'
        if reason == 'provider_api_unavailable':
            return 'provider_api_unavailable'
        return 'error'

    def _review_schema(self):
        return {
            "type": "OBJECT",
            "properties": {
                "approved": {"type": "BOOLEAN"},
                "summary": {"type": "STRING"},
                "issues": {
                    "type": "ARRAY",
                    "items": {
                        "type": "OBJECT",
                        "properties": {
                            "severity": {"type": "STRING"},
                            "code": {"type": "STRING"},
                            "message": {"type": "STRING"},
                            "path": {"type": "STRING"},
                        },
                        "required": ["severity", "code", "message"],
                    },
                },
            },
            "required": ["approved", "summary", "issues"],
        }

    def _generate_via_sdk(self, prompt_text, schema, model_name, api_key):
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt_text,
            config={
                "response_mime_type": "application/json",
                "response_schema": schema,
                "temperature": 0.2,
                "max_output_tokens": 8192,
            },
        )
        return response.text or '', response

    def _generate_via_rest(self, prompt_text, schema, model_name, api_key):
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt_text},
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "temperature": 0.2,
                "maxOutputTokens": 8192,
            },
        }

        request = urllib.request.Request(
            self._endpoint(model_name, api_key),
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST',
        )

        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                response_body = response.read().decode('utf-8')
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode('utf-8', errors='replace')
            raise GeminiGenerationError(
                f"Gemini API request failed with status {exc.code}: {error_body}"
            ) from exc
        except urllib.error.URLError as exc:
            raise GeminiGenerationError(f"Gemini API connection failed: {exc}") from exc

        parsed_body = json.loads(response_body)
        parts = (
            parsed_body.get('candidates', [{}])[0]
            .get('content', {})
            .get('parts', [])
        )
        text_response = "".join(part.get('text', '') for part in parts).strip()
        return text_response, parsed_body

    def _extract_usage_metadata(self, raw_response):
        usage = None
        if isinstance(raw_response, dict):
            usage = raw_response.get('usageMetadata') or raw_response.get('usage_metadata')
        else:
            usage = getattr(raw_response, 'usage_metadata', None) or getattr(raw_response, 'usageMetadata', None)

        if usage is None:
            return {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "raw": {},
            }

        if hasattr(usage, 'to_dict'):
            raw_usage = usage.to_dict()
        elif hasattr(usage, '__dict__'):
            raw_usage = {
                key: value
                for key, value in vars(usage).items()
                if not key.startswith('_')
            }
        elif isinstance(usage, dict):
            raw_usage = usage
        else:
            raw_usage = {"value": repr(usage)}

        prompt_tokens = (
            raw_usage.get('prompt_token_count')
            or raw_usage.get('promptTokenCount')
            or raw_usage.get('input_token_count')
            or raw_usage.get('inputTokenCount')
            or 0
        )
        completion_tokens = (
            raw_usage.get('candidates_token_count')
            or raw_usage.get('candidatesTokenCount')
            or raw_usage.get('output_token_count')
            or raw_usage.get('outputTokenCount')
            or 0
        )
        total_tokens = raw_usage.get('total_token_count') or raw_usage.get('totalTokenCount') or 0
        if not total_tokens:
            total_tokens = int(prompt_tokens or 0) + int(completion_tokens or 0)

        return {
            "prompt_tokens": int(prompt_tokens or 0),
            "completion_tokens": int(completion_tokens or 0),
            "total_tokens": int(total_tokens or 0),
            "raw": raw_usage,
        }

    def _project_metadata(self, build_config):
        project = (build_config or {}).get('project', {})
        return project.get('id'), project.get('name')

    def _log_usage_event(
        self,
        *,
        operation,
        model_name,
        prompt_text,
        text_response,
        raw_response,
        status,
        build_config=None,
        error_message=None,
    ):
        project_id, project_name = self._project_metadata(build_config)
        usage = self._extract_usage_metadata(raw_response)
        self.usage_service.log_event(
            operation=operation,
            model_name=model_name,
            api_key_label=self._current_api_key_label(),
            api_key_index=self.current_key_index,
            status=status,
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
            total_tokens=usage["total_tokens"],
            request_chars=len(prompt_text or ''),
            response_chars=len(text_response or ''),
            error_message=error_message,
            usage_payload=usage["raw"],
            project_id=project_id,
            project_name=project_name,
        )

    def _generate_with_rotation(self, prompt_text, schema, model_name, operation, build_config=None):
        if not self.enabled:
            raise GeminiGenerationError("GEMINI_API_KEY is not configured.")

        key_attempts = max(1, len(self.api_keys))
        last_error = None
        for _attempt in range(key_attempts):
            api_key = self._current_api_key()
            try:
                if genai is not None:
                    text_response, raw_response = self._generate_via_sdk(prompt_text, schema, model_name, api_key)
                else:
                    text_response, raw_response = self._generate_via_rest(prompt_text, schema, model_name, api_key)

                if not text_response:
                    raise GeminiGenerationError("Gemini returned an empty response.")

                self._log_usage_event(
                    operation=operation,
                    model_name=model_name,
                    prompt_text=prompt_text,
                    text_response=text_response,
                    raw_response=raw_response,
                    status='success',
                    build_config=build_config,
                )
                GeminiService._key_cursor = (self.current_key_index + 1) % len(self.api_keys)
                return text_response, raw_response
            except GeminiGenerationError as exc:
                last_error = exc
                self._log_usage_event(
                    operation=operation,
                    model_name=model_name,
                    prompt_text=prompt_text,
                    text_response='',
                    raw_response={},
                    status=self._usage_status_for_error(exc),
                    build_config=build_config,
                    error_message=str(exc),
                )
                if self._should_rotate_key(exc) and len(self.api_keys) > 1:
                    self._rotate_key()
                    continue
                raise
            except Exception as exc:
                wrapped_error = GeminiGenerationError(str(exc))
                last_error = wrapped_error
                self._log_usage_event(
                    operation=operation,
                    model_name=model_name,
                    prompt_text=prompt_text,
                    text_response='',
                    raw_response={},
                    status=self._usage_status_for_error(wrapped_error),
                    build_config=build_config,
                    error_message=str(exc),
                )
                raise wrapped_error from exc

        if last_error:
            raise last_error
        raise GeminiGenerationError("No Gemini API keys were available.")

    def _strip_markdown_fences(self, text_response):
        stripped = (text_response or '').strip()
        if stripped.startswith('```'):
            lines = stripped.splitlines()
            if lines:
                lines = lines[1:]
            while lines and lines[-1].strip() == '```':
                lines = lines[:-1]
            stripped = "\n".join(lines).strip()
        return stripped

    def _extract_json_candidates(self, text_response):
        cleaned = self._strip_markdown_fences(text_response)
        candidates = []
        if cleaned:
            candidates.append(cleaned)

        for pattern in (r'(\[\s*.*\s*\])', r'(\{\s*.*\s*\})'):
            match = re.search(pattern, cleaned, re.DOTALL)
            if match:
                candidates.append(match.group(1).strip())

        seen = []
        for candidate in candidates:
            if candidate and candidate not in seen:
                seen.append(candidate)
        return seen

    def _empty_value_for_schema(self, schema):
        schema_type = str((schema or {}).get("type", "")).upper()
        if schema_type == "ARRAY":
            return []
        return {}

    def _filter_overlay_python_syntax(self, files):
        accepted = []
        skipped = []

        for file_info in files:
            path = file_info.get("path", "")
            if path.endswith(".py"):
                try:
                    compile(file_info.get("content", ""), path, "exec")
                except SyntaxError as error:
                    skipped.append({
                        "path": path,
                        "reason": f"Skipped due to syntax error: {error.msg} at line {error.lineno}.",
                    })
                    continue

            accepted.append(file_info)

        return accepted, skipped

    def _parse_json_response(self, text_response, schema):
        parse_errors = []
        for candidate in self._extract_json_candidates(text_response):
            try:
                return json.loads(candidate)
            except json.JSONDecodeError as exc:
                parse_errors.append(str(exc))

        if parse_errors:
            raise GeminiGenerationError(parse_errors[-1])
        raise GeminiGenerationError("Gemini returned a non-JSON response.")

    def _repair_json_response(self, text_response, schema, model_name, build_config=None):
        repair_prompt = self._build_json_repair_prompt(text_response, schema)
        repaired_text, raw_response = self._generate_with_rotation(
            repair_prompt,
            schema,
            model_name,
            operation='repair',
            build_config=build_config,
        )
        if genai is not None:
            raw_payload = {
                "sdk_response_text": repaired_text,
                "sdk_response_repr": repr(raw_response),
                "model_used": model_name,
            }
        else:
            raw_payload = dict(raw_response)
            raw_payload["model_used"] = model_name

        repaired_data = self._parse_json_response(repaired_text, schema)
        return repaired_data, raw_payload

    def _generate_structured_response(self, prompt_text, schema, model_name, operation, build_config=None):
        text_response, raw_response = self._generate_with_rotation(
            prompt_text,
            schema,
            model_name,
            operation=operation,
            build_config=build_config,
        )
        if genai is not None:
            parsed_body = {
                "sdk_response_text": text_response,
                "sdk_response_repr": repr(raw_response),
                "model_used": model_name,
                "api_key_label": self._current_api_key_label(),
            }
        else:
            parsed_body = dict(raw_response)
            parsed_body["model_used"] = model_name
            parsed_body["api_key_label"] = self._current_api_key_label()

        try:
            parsed_payload = self._parse_json_response(text_response, schema)
            parsed_body["repair_used"] = False
            return parsed_payload, parsed_body
        except GeminiGenerationError as parse_error:
            repaired_payload, repair_raw_response = self._repair_json_response(
                text_response,
                schema,
                model_name,
                build_config=build_config,
            )
            parsed_body["repair_used"] = True
            parsed_body["initial_parse_error"] = str(parse_error)
            parsed_body["repair_response"] = repair_raw_response
            return repaired_payload, parsed_body

    def _candidate_review_models(self):
        ordered_models = [self.review_model] + self.fallback_models
        deduped = []
        for model_name in ordered_models:
            if model_name and model_name not in deduped:
                deduped.append(model_name)
        return deduped

    def _run_review_gate(self, build_config, files):
        if not active_config.GEMINI_REVIEW_GENERATION:
            return {
                "approved": True,
                "summary": "Gemini review gate disabled by configuration.",
                "issues": [],
                "model_used": None,
            }

        last_error = None
        for index, model_name in enumerate(self._candidate_review_models()):
            try:
                review_payload, raw_response = self._generate_structured_response(
                    self._build_review_prompt(build_config, files),
                    self._review_schema(),
                    model_name,
                    operation='review',
                    build_config=build_config,
                )
                if not isinstance(review_payload, dict):
                    raise GeminiGenerationError("Gemini review gate did not return an object.")
                review_payload["model_used"] = model_name
                review_payload["raw_response"] = raw_response
                return review_payload
            except GeminiGenerationError as exc:
                last_error = exc
                if self._should_try_next_model(exc) and index < len(self._candidate_review_models()) - 1:
                    continue
                raise
            except Exception as exc:
                last_error = GeminiGenerationError(f"Gemini review response parsing failed: {exc}")
                raise last_error from exc

        if last_error:
            raise last_error

        raise GeminiGenerationError("No Gemini review model candidates were available.")

    def generate_files(self, build_config):
        if not self.enabled:
            raise GeminiGenerationError("GEMINI_API_KEY is not configured.")

        candidate_models = self._candidate_models()
        overlay_enabled = self.prompt_service._overlay_contract(build_config).get("enabled", False)
        last_error = None
        for index, model_name in enumerate(candidate_models):
            try:
                files, parsed_body = self._generate_structured_response(
                    self._build_prompt(build_config),
                    self._file_schema(),
                    model_name,
                    operation='generate',
                    build_config=build_config,
                )
                filtered_out_files = []
                if overlay_enabled:
                    files, filtered_out_files = self.file_contract.filter_overlay_files(files, build_config)
                    files, syntax_filtered_files = self._filter_overlay_python_syntax(files)
                    filtered_out_files.extend(syntax_filtered_files)
                    parsed_body["filtered_out_files"] = filtered_out_files
                    if not files:
                        raise GeminiGenerationError(
                            "Gemini returned no valid overlay files after contract and syntax filtering."
                        )
                validated_files = self.file_contract.validate_files(files, build_config)
                review_result = self._run_review_gate(build_config, validated_files)
                if not review_result.get('approved'):
                    issues = review_result.get('issues') or []
                    issue_summary = "; ".join(
                        issue.get('message', '') for issue in issues[:5] if issue.get('message')
                    )
                    raise GeminiGenerationError(
                        f"Gemini review gate rejected the file set. {review_result.get('summary', '')} {issue_summary}".strip()
                    )

                return validated_files, {
                    "generation": parsed_body,
                    "review": review_result,
                }, model_name
            except GeneratedFileContractError as exc:
                raise GeminiGenerationError(f"Gemini file contract validation failed: {exc}") from exc
            except GeminiGenerationError as exc:
                last_error = exc
                if self._should_try_next_model(exc) and index < len(candidate_models) - 1:
                    continue
                raise
            except Exception as exc:
                last_error = GeminiGenerationError(
                    f"Gemini response parsing failed: {exc}"
                )
                raise last_error from exc

        if last_error:
            raise last_error

        raise GeminiGenerationError("No Gemini model candidates were available.")
