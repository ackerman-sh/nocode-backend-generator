import os
import sys
import tempfile
import unittest
from types import SimpleNamespace


BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from services.generated_file_contract import GeneratedFileContract, GeneratedFileContractError
from services.generators.python.mvp_orchestrator import PythonMvpOrchestrator
from services.gemini_service import GeminiGenerationError, GeminiService
from services.generation_prompt_service import GenerationPromptService


class GeminiContractTests(unittest.TestCase):
    def setUp(self):
        self.contract = GeneratedFileContract(max_files=8, max_file_bytes=10_000)
        self.prompt_service = GenerationPromptService()
        self.gemini_service = GeminiService(api_key='test-key', model='gemini-test')
        self.build_config = {
            "project": {
                "name": "Contract API",
                "framework_language": "python",
                "framework_choice": "flask",
            },
            "framework_profile": {
                "display_name": "Python Flask",
                "entrypoint": "app.py",
                "required_outputs": ["app.py", "app/api"],
                "architecture_rules": ["Keep route handlers thin."],
            },
            "module_descriptors": [
                {
                    "module_key": "python.flask.api.blueprint_structure",
                    "category": "api",
                    "description": "Blueprint skeleton",
                    "values": {},
                    "dependencies": [],
                }
            ],
            "architecture": {
                "nodes": [],
                "edges": [],
            },
            "architecture_summary": {},
            "env_vars": {},
            "requirements": [],
        }
        self.overlay_build_config = {
            **self.build_config,
            "dynamic_nodes": {
                "endpoints": [
                    {
                        "name": "List Projects",
                        "method": "GET",
                        "path": "/api/projects",
                    }
                ],
            },
            "generator": {
                "mode": "overlay_only",
                "ai_overlay": {
                    "mode": "overlay_only",
                    "allowed_output_prefixes": ["app/services", "docs/generated"],
                    "overwrite_allowed_paths": ["app/services/generated_logic.py"],
                    "reserved_paths": ["app.py"],
                },
            },
        }

    def test_contract_accepts_valid_python_file_set(self):
        files = [
            {
                "path": "app.py",
                "description": "Flask entrypoint",
                "content": "from app.api.routes import router\n",
            },
            {
                "path": "app/api/routes.py",
                "description": "Routes",
                "content": "def router():\n    return None\n",
            },
        ]

        validated = self.contract.validate_files(files, self.build_config)
        self.assertEqual(len(validated), 2)
        self.assertEqual(validated[0]["path"], "app.py")

    def test_contract_rejects_reserved_or_unsafe_paths(self):
        files = [
            {
                "path": ".config/evil.json",
                "description": "Bad",
                "content": "{}",
            },
            {
                "path": "app.py",
                "description": "Entrypoint",
                "content": "print('ok')\n",
            },
        ]

        with self.assertRaises(GeneratedFileContractError):
            self.contract.validate_files(files, self.build_config)

    def test_contract_rejects_missing_entrypoint(self):
        files = [
            {
                "path": "app/api/routes.py",
                "description": "Routes",
                "content": "def router():\n    return None\n",
            },
        ]

        with self.assertRaises(GeneratedFileContractError):
            self.contract.validate_files(files, self.build_config)

    def test_overlay_contract_accepts_ai_slot_without_entrypoint(self):
        files = [
            {
                "path": "app/services/generated_logic.py",
                "description": "AI-upgraded endpoint logic",
                "content": "def generated_endpoint_logic(payload=None, actor=None):\n    return {'success': True}\n",
            },
        ]

        validated = self.contract.validate_files(files, self.overlay_build_config)
        self.assertEqual(len(validated), 1)
        self.assertEqual(validated[0]["path"], "app/services/generated_logic.py")

    def test_overlay_filter_drops_scaffold_owned_paths_but_keeps_allowed_additions(self):
        files = [
            {
                "path": "app/services/generated_logic.py",
                "description": "Allowed service slot",
                "content": "def generated_endpoint_logic(payload=None, actor=None):\n    return {'success': True}\n",
            },
            {
                "path": "docs/generated/API_SPEC.md",
                "description": "Allowed generated docs",
                "content": "# API Spec\n",
            },
            {
                "path": "app/api/routes.py",
                "description": "Disallowed scaffold route overwrite",
                "content": "print('nope')\n",
            },
        ]

        accepted, skipped = self.contract.filter_overlay_files(files, self.overlay_build_config)
        self.assertEqual([file_info["path"] for file_info in accepted], [
            "app/services/generated_logic.py",
            "docs/generated/API_SPEC.md",
        ])
        self.assertEqual(skipped[0]["path"], "app/api/routes.py")

    def test_overlay_prompt_mentions_ai_owned_slot(self):
        prompt = self.prompt_service.build_prompt(self.overlay_build_config)

        self.assertIn("additive AI overlay files", prompt)
        self.assertIn("app/services/generated_logic.py", prompt)
        self.assertIn("List Projects".lower().replace(" ", "_") + "_logic", prompt)

    def test_review_prompt_includes_review_contract(self):
        prompt = self.prompt_service.build_review_prompt(self.build_config, [
            {"path": "app.py", "description": "Entrypoint", "content": "print('ok')\n"},
        ])

        self.assertIn("Return one object with `approved`, `summary`, and `issues`.", prompt)
        self.assertIn('"generated_files"', prompt)

    def test_parse_json_response_accepts_markdown_wrapped_json(self):
        payload = """```json
[
  {
    "path": "app.py",
    "content": "print('ok')\\n"
  }
]
```"""

        parsed = self.gemini_service._parse_json_response(payload, self.gemini_service._file_schema())
        self.assertEqual(parsed[0]["path"], "app.py")

    def test_parse_json_response_raises_for_invalid_json(self):
        payload = '[{"path":"app.py","content":"print("oops")"}]'

        with self.assertRaises(GeminiGenerationError):
            self.gemini_service._parse_json_response(payload, self.gemini_service._file_schema())

    def test_json_repair_prompt_mentions_repair_contract(self):
        prompt = self.prompt_service.build_json_repair_prompt(
            '[{"path":"app.py","content":"print("oops")"}]',
            self.gemini_service._file_schema(),
        )

        self.assertIn("Return valid JSON only.", prompt)
        self.assertIn("## Malformed Response", prompt)

    def test_service_collects_multiple_api_keys(self):
        service = GeminiService(api_key=['key-a', 'key-b', 'key-a'])
        self.assertEqual(service.api_keys, ['key-a', 'key-b'])
        self.assertTrue(service.enabled)

    def test_extract_usage_metadata_from_sdk_like_response(self):
        usage = SimpleNamespace(
            prompt_token_count=21,
            candidates_token_count=34,
            total_token_count=55,
        )
        payload = self.gemini_service._extract_usage_metadata(SimpleNamespace(usage_metadata=usage))
        self.assertEqual(payload['prompt_tokens'], 21)
        self.assertEqual(payload['completion_tokens'], 34)
        self.assertEqual(payload['total_tokens'], 55)

    def test_overlay_python_syntax_filter_drops_invalid_python_files(self):
        accepted, skipped = self.gemini_service._filter_overlay_python_syntax([
            {
                "path": "tests/generated/test_projects.py",
                "description": "Broken generated test",
                "content": "def test_projects(:\n    assert True\n",
            },
            {
                "path": "docs/generated/API_SPEC.md",
                "description": "Generated docs",
                "content": "# API Spec\n",
            },
        ])

        self.assertEqual([file_info["path"] for file_info in accepted], ["docs/generated/API_SPEC.md"])
        self.assertEqual(skipped[0]["path"], "tests/generated/test_projects.py")

    def test_orchestrator_skips_generated_logic_when_required_callables_are_missing(self):
        with tempfile.TemporaryDirectory() as workspace_path:
            orchestrator = PythonMvpOrchestrator(workspace_path)
            accepted, skipped = orchestrator._prepare_ai_overlay_files(
                [
                    {
                        "path": "app/services/generated_logic.py",
                        "description": "Broken AI logic slot",
                        "content": "def create_project_logic(payload=None, actor=None):\n    return {'ok': True}\n",
                    }
                ],
                set(),
                self.overlay_build_config,
            )

        self.assertEqual(accepted, [])
        self.assertEqual(skipped[0]["path"], "app/services/generated_logic.py")
        self.assertIn("missing required scaffold callables", skipped[0]["reason"])

    def test_orchestrator_skips_generated_logic_with_internal_scaffold_imports(self):
        with tempfile.TemporaryDirectory() as workspace_path:
            orchestrator = PythonMvpOrchestrator(workspace_path)
            accepted, skipped = orchestrator._prepare_ai_overlay_files(
                [
                    {
                        "path": "app/services/generated_logic.py",
                        "description": "AI logic slot with forbidden scaffold dependency",
                        "content": (
                            "from app.database.sqlalchemy_connector import db\n\n"
                            "def list_projects_logic(payload=None, actor=None):\n"
                            "    return {'ok': True}\n"
                        ),
                    }
                ],
                set(),
                self.overlay_build_config,
            )

        self.assertEqual(accepted, [])
        self.assertEqual(skipped[0]["path"], "app/services/generated_logic.py")
        self.assertIn("must stay self-contained", skipped[0]["reason"])


if __name__ == '__main__':
    unittest.main()
