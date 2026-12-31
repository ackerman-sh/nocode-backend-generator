import copy
import json
import os
import re

from config.settings import active_config


def _choice_field(label, default, options, description=''):
    return {
        "type": "string",
        "label": label,
        "default": default,
        "options": options,
        "description": description,
    }


def _text_field(label, default='', description='', multiline=False, placeholder=''):
    return {
        "type": "string",
        "label": label,
        "default": default,
        "description": description,
        "multiline": multiline,
        "placeholder": placeholder,
    }


def _bool_field(label, default=False, description=''):
    return {
        "type": "boolean",
        "label": label,
        "default": default,
        "description": description,
    }


def _integer_field(label, default=0, description='', minimum=None, maximum=None):
    field = {
        "type": "integer",
        "label": label,
        "default": default,
        "description": description,
    }
    if minimum is not None:
        field["minimum"] = minimum
    if maximum is not None:
        field["maximum"] = maximum
    return field


def _schema(required, properties):
    return {
        "type": "object",
        "required": required,
        "properties": properties,
    }


def _node_style(border, background):
    return {
        "border": f"2px solid {border}",
        "borderRadius": "22px",
        "padding": "16px",
        "background": background,
        "boxShadow": "0 16px 38px rgba(15, 23, 42, 0.08)",
    }


def _node_template(
    template_key,
    node_type,
    label,
    description,
    category,
    default_config,
    config_schema,
    icon,
    accent,
    multiple=True,
):
    return {
        "template_key": template_key,
        "node_type": node_type,
        "label": label,
        "description": description,
        "category": category,
        "default_config": default_config,
        "config_schema": config_schema,
        "icon": icon,
        "accent": accent,
        "multiple": multiple,
    }


def _architecture_options(framework_choice):
    auth_strategies = (
        [
            {"value": "none", "label": "Public"},
            {"value": "jwt", "label": "JWT"},
            {"value": "session", "label": "Session"},
            {"value": "jwt-and-session", "label": "JWT + Session"},
        ]
        if framework_choice == 'flask'
        else [
            {"value": "none", "label": "Public"},
            {"value": "jwt", "label": "JWT"},
        ]
    )
    runtimes = (
        [
            {"value": "gunicorn", "label": "Gunicorn"},
            {"value": "flask-dev", "label": "Flask Dev Server"},
        ]
        if framework_choice == 'flask'
        else [
            {"value": "uvicorn", "label": "Uvicorn"},
            {"value": "gunicorn-uvicorn", "label": "Gunicorn + Uvicorn Workers"},
        ]
    )
    return {
        "runtimes": runtimes,
        "deployment_targets": [
            {"value": "docker", "label": "Docker"},
            {"value": "local", "label": "Local VM"},
            {"value": "render", "label": "Render"},
            {"value": "railway", "label": "Railway"},
        ],
        "database_providers": [
            {"value": "sqlite", "label": "SQLite"},
            {"value": "postgres", "label": "PostgreSQL"},
            {"value": "mysql", "label": "MySQL"},
        ],
        "auth_strategies": auth_strategies,
        "guard_levels": [
            {"value": "public", "label": "Public"},
            {"value": "mixed", "label": "Mixed"},
            {"value": "protected", "label": "Protected"},
        ],
        "endpoint_methods": [
            {"value": "GET", "label": "GET"},
            {"value": "POST", "label": "POST"},
            {"value": "PUT", "label": "PUT"},
            {"value": "PATCH", "label": "PATCH"},
            {"value": "DELETE", "label": "DELETE"},
        ],
        "frontend_frameworks": [
            {"value": "react", "label": "React"},
            {"value": "nextjs", "label": "Next.js"},
            {"value": "vue", "label": "Vue"},
            {"value": "svelte", "label": "Svelte"},
        ],
        "integration_providers": [
            {"value": "none", "label": "None"},
            {"value": "gemini", "label": "Gemini"},
            {"value": "email", "label": "Email"},
            {"value": "slack", "label": "Slack"},
            {"value": "webhook", "label": "Webhook"},
            {"value": "stripe", "label": "Stripe"},
        ],
        "storage_modes": [
            {"value": "local", "label": "Local Disk"},
            {"value": "s3", "label": "Amazon S3 Compatible"},
        ],
        "cache_providers": [
            {"value": "none", "label": "None"},
            {"value": "redis", "label": "Redis"},
        ],
        "export_formats": [
            {"value": "zip", "label": "ZIP"},
            {"value": "workspace", "label": "Workspace"},
        ],
    }


def _common_node_templates(framework_choice):
    server_runtime = "uvicorn" if framework_choice == 'fastapi' else "gunicorn"
    server_port = 8000 if framework_choice == 'fastapi' else 5000
    auth_default = "jwt" if framework_choice == 'fastapi' else "jwt-and-session"

    return [
        _node_template(
            template_key="app_core",
            node_type="app",
            label="Application Core",
            description="Central product story, domain context, and framework bootstrap rules.",
            category="foundation",
            default_config={
                "project_goal": "Pitch a no-code backend generator that creates a secure Python MVP.",
                "domain": "saas-operations",
                "audience": "conference reviewers and engineering judges",
                "product_pitch": "Users describe architecture in the UI and the platform generates the backend plus an AI-ready frontend handoff.",
            },
            config_schema=_schema(
                required=["project_goal", "product_pitch"],
                properties={
                    "project_goal": _text_field("Project Goal", description="What the generated backend should prove.", multiline=True),
                    "domain": _text_field("Domain", description="Business domain or product area."),
                    "audience": _text_field("Audience", description="Who will review or use this MVP."),
                    "product_pitch": _text_field("Pitch Narrative", description="One-paragraph product story for generation context.", multiline=True),
                },
            ),
            icon="Layers3",
            accent="#2563eb",
            multiple=False,
        ),
        _node_template(
            template_key="runtime_delivery",
            node_type="server",
            label="Runtime & Delivery",
            description="Backend server runtime, port, worker strategy, and deployment target.",
            category="foundation",
            default_config={
                "runtime": server_runtime,
                "host": "0.0.0.0",
                "port": server_port,
                "deployment_target": "docker",
                "workers": 2,
                "observability": "structured-logs",
            },
            config_schema=_schema(
                required=["runtime", "port"],
                properties={
                    "runtime": _choice_field("Runtime", server_runtime, [option["value"] for option in _architecture_options(framework_choice)["runtimes"]]),
                    "host": _text_field("Host", default="0.0.0.0"),
                    "port": _integer_field("Port", default=server_port, minimum=1, maximum=65535),
                    "deployment_target": _choice_field("Deployment Target", "docker", ["docker", "local", "render", "railway"]),
                    "workers": _integer_field("Workers", default=2, minimum=1, maximum=16),
                    "observability": _choice_field("Observability", "structured-logs", ["structured-logs", "basic-logs"]),
                },
            ),
            icon="ServerCog",
            accent="#0f766e",
            multiple=False,
        ),
        _node_template(
            template_key="database_primary",
            node_type="database",
            label="Primary Database",
            description="Main relational database provider and persistence strategy.",
            category="data",
            default_config={
                "provider": "sqlite",
                "database_name": "mvp_app",
                "connection_mode": "local",
                "orm": "sqlalchemy",
                "include_migrations": True,
            },
            config_schema=_schema(
                required=["provider", "database_name"],
                properties={
                    "provider": _choice_field("Database", "sqlite", ["sqlite", "postgres", "mysql"]),
                    "database_name": _text_field("Database Name", default="mvp_app"),
                    "connection_mode": _choice_field("Connection Mode", "local", ["local", "managed", "container"]),
                    "orm": _choice_field("ORM", "sqlalchemy", ["sqlalchemy"]),
                    "include_migrations": _bool_field("Include Alembic", default=True),
                },
            ),
            icon="Database",
            accent="#d97706",
            multiple=False,
        ),
        _node_template(
            template_key="auth_identity",
            node_type="auth",
            label="Identity & Access",
            description="Authentication strategy, access model, and role posture.",
            category="security",
            default_config={
                "strategy": auth_default,
                "roles": "admin,operator,viewer",
                "guard_level": "protected",
                "access_ttl_minutes": 30,
                "session_storage": "filesystem",
            },
            config_schema=_schema(
                required=["strategy"],
                properties={
                    "strategy": _choice_field("Strategy", auth_default, [option["value"] for option in _architecture_options(framework_choice)["auth_strategies"]]),
                    "roles": _text_field("Roles", default="admin,operator,viewer", description="Comma-separated roles."),
                    "guard_level": _choice_field("Guard Level", "protected", ["public", "mixed", "protected"]),
                    "access_ttl_minutes": _integer_field("Access TTL (Minutes)", default=30, minimum=5, maximum=1440),
                    "session_storage": _choice_field("Session Storage", "filesystem", ["filesystem", "signed-cookie"]),
                },
            ),
            icon="ShieldCheck",
            accent="#16a34a",
            multiple=False,
        ),
        _node_template(
            template_key="api_endpoint",
            node_type="endpoint",
            label="Product Endpoint",
            description="A business endpoint with method, path, summary, and request/response examples.",
            category="api",
            default_config={
                "name": "List Projects",
                "method": "GET",
                "path": "/projects",
                "description": "Return the generated project catalog for the dashboard.",
                "auth_required": True,
                "request_body": "",
                "response_body": "{\"items\": [], \"count\": 0}",
                "tags": "projects,dashboard",
            },
            config_schema=_schema(
                required=["name", "method", "path", "description"],
                properties={
                    "name": _text_field("Endpoint Name", description="Friendly business action name."),
                    "method": _choice_field("Method", "GET", ["GET", "POST", "PUT", "PATCH", "DELETE"]),
                    "path": _text_field("Path", default="/projects", description="HTTP path beginning with '/'."),
                    "description": _text_field("Description", description="What this endpoint does.", multiline=True),
                    "auth_required": _bool_field("Requires Auth", default=True),
                    "request_body": _text_field("Request Example", description="JSON example or notes.", multiline=True),
                    "response_body": _text_field("Response Example", description="JSON example or notes.", multiline=True),
                    "tags": _text_field("Tags", default="projects,dashboard", description="Comma-separated tags."),
                },
            ),
            icon="Route",
            accent="#7c3aed",
            multiple=True,
        ),
        _node_template(
            template_key="cache_layer",
            node_type="cache",
            label="Cache Layer",
            description="Optional cache for hot reads and rate limiting support.",
            category="performance",
            default_config={
                "provider": "none",
                "ttl_seconds": 300,
                "purpose": "Read acceleration",
            },
            config_schema=_schema(
                required=["provider"],
                properties={
                    "provider": _choice_field("Provider", "none", ["none", "redis"]),
                    "ttl_seconds": _integer_field("TTL Seconds", default=300, minimum=30, maximum=86400),
                    "purpose": _text_field("Purpose", default="Read acceleration"),
                },
            ),
            icon="Gauge",
            accent="#b45309",
            multiple=False,
        ),
        _node_template(
            template_key="storage_files",
            node_type="storage",
            label="File & Asset Storage",
            description="Uploads or attachments generated as part of the backend scaffold.",
            category="storage",
            default_config={
                "storage_mode": "local",
                "upload_dir": "uploads",
                "public_access": False,
            },
            config_schema=_schema(
                required=["storage_mode"],
                properties={
                    "storage_mode": _choice_field("Storage Mode", "local", ["local", "s3"]),
                    "upload_dir": _text_field("Upload Directory", default="uploads"),
                    "public_access": _bool_field("Public Access", default=False),
                },
            ),
            icon="HardDriveUpload",
            accent="#0891b2",
            multiple=False,
        ),
        _node_template(
            template_key="integration_service",
            node_type="integration",
            label="Integration / AI Service",
            description="External service consumed by the backend or used in the orchestration story.",
            category="integration",
            default_config={
                "provider": "gemini",
                "purpose": "Generate frontend UI from the architecture handoff.",
                "trigger": "manual",
                "config_summary": "Rotate API keys automatically and keep usage history.",
            },
            config_schema=_schema(
                required=["provider", "purpose"],
                properties={
                    "provider": _choice_field("Provider", "gemini", ["none", "gemini", "email", "slack", "webhook", "stripe"]),
                    "purpose": _text_field("Purpose", description="Why this service exists.", multiline=True),
                    "trigger": _choice_field("Trigger", "manual", ["manual", "per-request", "scheduled"]),
                    "config_summary": _text_field("Config Summary", description="How it is configured or secured.", multiline=True),
                },
            ),
            icon="Sparkles",
            accent="#db2777",
            multiple=True,
        ),
        _node_template(
            template_key="frontend_handoff",
            node_type="frontend",
            label="AI Frontend Handoff",
            description="Defines the frontend target, page list, visual direction, and backend consumption story.",
            category="experience",
            default_config={
                "surface_name": "Operations Dashboard",
                "frontend_framework": "react",
                "pages": "Landing, Login, Dashboard, API Explorer, Settings",
                "design_direction": "Conference-demo product UI with large typography, visual hierarchy, and architecture storytelling.",
                "ai_prompt": "Create a polished frontend that consumes the generated backend endpoints and showcases the architecture builder workflow.",
                "consumer_origin": "http://localhost:5173",
                "generate_demo_client": True,
            },
            config_schema=_schema(
                required=["surface_name", "frontend_framework"],
                properties={
                    "surface_name": _text_field("Surface Name", default="Operations Dashboard"),
                    "frontend_framework": _choice_field("Frontend Framework", "react", ["react", "nextjs", "vue", "svelte"]),
                    "pages": _text_field("Pages", description="Comma-separated page list.", multiline=True),
                    "design_direction": _text_field("Design Direction", description="Visual and UX instructions.", multiline=True),
                    "ai_prompt": _text_field("AI Prompt", description="Prompt fragment for downstream AI UI generation.", multiline=True),
                    "consumer_origin": _text_field("Frontend Origin", default="http://localhost:5173"),
                    "generate_demo_client": _bool_field("Embed Demo Client", default=True, description="Generate a static full-stack demo UI served by the backend."),
                },
            ),
            icon="MonitorSmartphone",
            accent="#be185d",
            multiple=False,
        ),
        _node_template(
            template_key="export_bundle",
            node_type="export",
            label="Export & Handoff",
            description="Controls what is packaged for submission or delivery.",
            category="delivery",
            default_config={
                "package_format": "zip",
                "include_architecture_json": True,
                "include_frontend_brief": True,
                "include_demo_notes": True,
                "include_run_scripts": True,
                "include_docker_compose": True,
                "include_api_examples": True,
            },
            config_schema=_schema(
                required=["package_format"],
                properties={
                    "package_format": _choice_field("Package Format", "zip", ["zip", "workspace"]),
                    "include_architecture_json": _bool_field("Include Architecture JSON", default=True),
                    "include_frontend_brief": _bool_field("Include Frontend Brief", default=True),
                    "include_demo_notes": _bool_field("Include Demo Notes", default=True),
                    "include_run_scripts": _bool_field("Include Run Scripts", default=True),
                    "include_docker_compose": _bool_field("Include Docker Compose", default=True),
                    "include_api_examples": _bool_field("Include API Examples", default=True),
                },
            ),
            icon="PackageCheck",
            accent="#4338ca",
            multiple=False,
        ),
    ]


def _default_canvas(framework_choice):
    app_style = _node_style("#2563eb", "#eff6ff")
    server_style = _node_style("#0f766e", "#ecfeff")
    db_style = _node_style("#d97706", "#fff7ed")
    auth_style = _node_style("#16a34a", "#ecfdf5")
    endpoint_style = _node_style("#7c3aed", "#f5f3ff")
    frontend_style = _node_style("#be185d", "#fdf2f8")
    integration_style = _node_style("#db2777", "#fff1f2")
    export_style = _node_style("#4338ca", "#eef2ff")

    server_defaults = {
        "runtime": "uvicorn" if framework_choice == 'fastapi' else "gunicorn",
        "host": "0.0.0.0",
        "port": 8000 if framework_choice == 'fastapi' else 5000,
        "deployment_target": "docker",
        "workers": 2,
        "observability": "structured-logs",
    }
    auth_defaults = {
        "strategy": "jwt" if framework_choice == 'fastapi' else "jwt-and-session",
        "roles": "admin,operator,viewer",
        "guard_level": "protected",
        "access_ttl_minutes": 30,
        "session_storage": "filesystem",
    }

    return {
        "nodes": [
            {
                "id": "base-app",
                "position": {"x": 420, "y": 70},
                "type": "input",
                "data": {
                    "label": "Application Core",
                    "node_type": "app",
                    "category": "foundation",
                    "config": {
                        "project_goal": "Pitch a no-code backend generator that creates a secure Python MVP.",
                        "domain": "saas-operations",
                        "audience": "conference reviewers and engineering judges",
                        "product_pitch": "Users configure architecture in a drag-and-drop UI, then the system generates a backend scaffold and an AI-ready frontend brief.",
                    },
                },
                "style": app_style,
            },
            {
                "id": "runtime-delivery",
                "position": {"x": 90, "y": 250},
                "data": {
                    "label": "Runtime & Delivery",
                    "node_type": "server",
                    "category": "foundation",
                    "config": server_defaults,
                },
                "style": server_style,
            },
            {
                "id": "db-primary",
                "position": {"x": 370, "y": 280},
                "data": {
                    "label": "Primary Database",
                    "node_type": "database",
                    "category": "data",
                    "config": {
                        "provider": "sqlite",
                        "database_name": "mvp_app",
                        "connection_mode": "local",
                        "orm": "sqlalchemy",
                        "include_migrations": True,
                    },
                },
                "style": db_style,
            },
            {
                "id": "auth-identity",
                "position": {"x": 690, "y": 250},
                "data": {
                    "label": "Identity & Access",
                    "node_type": "auth",
                    "category": "security",
                    "config": auth_defaults,
                },
                "style": auth_style,
            },
            {
                "id": "endpoint-project-list",
                "position": {"x": 1010, "y": 90},
                "data": {
                    "label": "List Projects",
                    "node_type": "endpoint",
                    "category": "api",
                    "config": {
                        "name": "List Projects",
                        "method": "GET",
                        "path": "/projects",
                        "description": "Return the generated project catalog for the dashboard.",
                        "auth_required": True,
                        "request_body": "",
                        "response_body": "{\"items\": [], \"count\": 0}",
                        "tags": "projects,dashboard",
                    },
                },
                "style": endpoint_style,
            },
            {
                "id": "endpoint-project-create",
                "position": {"x": 1000, "y": 270},
                "data": {
                    "label": "Create Project",
                    "node_type": "endpoint",
                    "category": "api",
                    "config": {
                        "name": "Create Project",
                        "method": "POST",
                        "path": "/projects",
                        "description": "Create a new project definition from the architecture form.",
                        "auth_required": True,
                        "request_body": "{\"name\": \"Demo Backend\", \"framework\": \"flask\"}",
                        "response_body": "{\"project_id\": \"...\", \"status\": \"created\"}",
                        "tags": "projects,create",
                    },
                },
                "style": endpoint_style,
            },
            {
                "id": "frontend-handoff",
                "position": {"x": 1320, "y": 90},
                "data": {
                    "label": "AI Frontend Handoff",
                    "node_type": "frontend",
                    "category": "experience",
                    "config": {
                        "surface_name": "Operations Dashboard",
                        "frontend_framework": "react",
                        "pages": "Landing, Login, Dashboard, API Explorer, Settings",
                        "design_direction": "Conference-demo product UI with large typography, visual hierarchy, and architecture storytelling.",
                        "ai_prompt": "Create a polished frontend that consumes the generated backend endpoints and showcases the architecture builder workflow.",
                        "consumer_origin": "http://localhost:5173",
                        "generate_demo_client": True,
                    },
                },
                "style": frontend_style,
            },
            {
                "id": "integration-ai",
                "position": {"x": 1320, "y": 290},
                "data": {
                    "label": "Gemini Integration",
                    "node_type": "integration",
                    "category": "integration",
                    "config": {
                        "provider": "gemini",
                        "purpose": "Generate the frontend after the backend architecture is locked.",
                        "trigger": "manual",
                        "config_summary": "Rotate free-tier keys automatically and keep a hidden usage dashboard.",
                    },
                },
                "style": integration_style,
            },
            {
                "id": "export-bundle",
                "position": {"x": 1630, "y": 170},
                "data": {
                    "label": "Export & Handoff",
                    "node_type": "export",
                    "category": "delivery",
                    "config": {
                        "package_format": "zip",
                        "include_architecture_json": True,
                        "include_frontend_brief": True,
                        "include_demo_notes": True,
                        "include_run_scripts": True,
                        "include_docker_compose": True,
                        "include_api_examples": True,
                    },
                },
                "style": export_style,
            },
        ],
        "edges": [
            {"id": "edge-runtime-app", "source": "runtime-delivery", "target": "base-app", "animated": True},
            {"id": "edge-db-app", "source": "db-primary", "target": "base-app", "animated": True},
            {"id": "edge-auth-app", "source": "auth-identity", "target": "base-app", "animated": True},
            {"id": "edge-app-endpoint-list", "source": "base-app", "target": "endpoint-project-list", "animated": True},
            {"id": "edge-app-endpoint-create", "source": "base-app", "target": "endpoint-project-create", "animated": True},
            {"id": "edge-endpoint-list-frontend", "source": "endpoint-project-list", "target": "frontend-handoff", "animated": True},
            {"id": "edge-endpoint-create-frontend", "source": "endpoint-project-create", "target": "frontend-handoff", "animated": True},
            {"id": "edge-frontend-export", "source": "frontend-handoff", "target": "export-bundle", "animated": True},
            {"id": "edge-integration-export", "source": "integration-ai", "target": "export-bundle", "animated": True},
        ],
    }


def _make_framework_profile(framework_choice):
    if framework_choice == 'fastapi':
        return {
            "display_name": "Python FastAPI",
            "entrypoint": "app/main.py",
            "summary": "Async-ready FastAPI backend with explicit API contracts, endpoint manifests, and frontend handoff files.",
            "required_outputs": [
                "app/main.py",
                "app/api/routes.py",
                "app/core/config.py",
                "app/db/session.py",
                "requirements.txt",
                ".env.example",
                "FRONTEND_HANDOFF.md",
                "ARCHITECTURE_BLUEPRINT.json",
            ],
            "architecture_rules": [
                "Use router-driven FastAPI structure with clear dependency boundaries.",
                "Keep generated endpoints explicit and JSON-first.",
                "Use SQLAlchemy for persistence wiring and Pydantic-style request handling patterns.",
                "Keep secrets in environment variables and align code layout with stub-backed conventions.",
            ],
            "node_templates": _common_node_templates('fastapi'),
            "default_canvas": _default_canvas('fastapi'),
            "architecture_options": _architecture_options('fastapi'),
        }

    return {
        "display_name": "Python Flask",
        "entrypoint": "app.py",
        "summary": "Flask backend MVP with app-factory structure, endpoint manifests, and frontend handoff files.",
        "required_outputs": [
            "app.py",
            "app/api/routes.py",
            "app/config/env_loader.py",
            "app/database/sqlalchemy_connector.py",
            "requirements.txt",
            ".env.example",
            "FRONTEND_HANDOFF.md",
            "ARCHITECTURE_BLUEPRINT.json",
        ],
        "architecture_rules": [
            "Use a Flask app factory and modular route registration.",
            "Keep generated endpoints explicit and JSON-first.",
            "Use SQLAlchemy for persistence wiring and environment-driven config.",
            "Keep secrets in environment variables and align code layout with stub-backed conventions.",
        ],
        "node_templates": _common_node_templates('flask'),
        "default_canvas": _default_canvas('flask'),
        "architecture_options": _architecture_options('flask'),
    }


FRAMEWORK_PROFILES = {
    ('python', 'flask'): _make_framework_profile('flask'),
    ('python', 'fastapi'): _make_framework_profile('fastapi'),
}

MODULE_FAMILY_ORDER = [
    'skeleton',
    'server',
    'api',
    'data',
    'security',
    'storage',
    'cache',
    'integrations',
    'frontend',
    'observability',
    'delivery',
    'quality',
]

MODULE_FAMILY_LABELS = {
    'skeleton': 'Skeleton',
    'server': 'Server',
    'api': 'API',
    'data': 'Data',
    'security': 'Security',
    'storage': 'Storage',
    'cache': 'Cache',
    'integrations': 'Integrations',
    'frontend': 'Frontend',
    'observability': 'Observability',
    'delivery': 'Delivery',
    'quality': 'Quality',
}

CATEGORY_TO_MODULE_FAMILY = {
    'config': 'skeleton',
    'skeleton': 'skeleton',
    'server': 'server',
    'api': 'api',
    'database': 'data',
    'data': 'data',
    'auth': 'security',
    'security': 'security',
    'file_handling': 'storage',
    'storage': 'storage',
    'cache': 'cache',
    'integration': 'integrations',
    'frontend': 'frontend',
    'logger': 'observability',
    'observability': 'observability',
    'delivery': 'delivery',
    'quality': 'quality',
}


class BuildConfigService:
    def __init__(self, stubs_root=None):
        self.stubs_root = stubs_root or active_config.STUBS_ROOT
        self._metadata_cache = {}

    def _load_json(self, file_path):
        if not os.path.exists(file_path):
            return {}
        with open(file_path, 'r', encoding='utf-8') as file_obj:
            return json.load(file_obj)

    def _write_json(self, file_path, payload):
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as file_obj:
            json.dump(payload, file_obj, indent=2)

    def _framework_key(self, framework_language='python', framework_choice='flask'):
        return (framework_language or 'python', framework_choice or 'flask')

    def get_framework_profile(self, framework_language='python', framework_choice='flask'):
        return FRAMEWORK_PROFILES.get(
            self._framework_key(framework_language, framework_choice),
            FRAMEWORK_PROFILES[('python', 'flask')],
        )

    def _metadata_path(self, framework_language='python', framework_choice='flask'):
        return os.path.join(
            self.stubs_root,
            framework_language,
            framework_choice,
            'stub_metadata.json',
        )

    def get_stub_metadata(self, framework_language='python', framework_choice='flask'):
        framework_key = self._framework_key(framework_language, framework_choice)
        if framework_key not in self._metadata_cache:
            self._metadata_cache[framework_key] = self._load_json(
                self._metadata_path(framework_language, framework_choice)
            )
        return self._metadata_cache[framework_key]

    def framework_catalog(self, framework_language='python', framework_choice='flask'):
        profile = self.get_framework_profile(framework_language, framework_choice)
        metadata = self.get_stub_metadata(framework_language, framework_choice)

        modules = []
        for module_key, module_info in sorted(
            metadata.items(),
            key=lambda item: (
                item[1].get('category', ''),
                -int(item[1].get('priority', 0)),
                item[0],
            ),
        ):
            normalized_module = self._normalize_module_descriptor({
                "module_key": module_key,
                "module_name": module_info.get('module_name', module_key),
                "category": module_info.get('category', 'unknown'),
                "description": module_info.get('description', ''),
                "dependencies": module_info.get('dependencies', []),
                "config_schema": module_info.get('config_schema', {}),
                "priority": module_info.get('priority', 0),
                "is_optional": bool(module_info.get('is_optional', False)),
                "stub_path": module_info.get('stub_path', ''),
                "stub_references": module_info.get('file_templates', []),
                "spec_family": module_info.get('spec_family'),
                "spec_name": module_info.get('spec_name'),
            })
            modules.append({
                **normalized_module,
                "config_schema": module_info.get('config_schema', {}),
                "priority": module_info.get('priority', 0),
                "is_optional": bool(module_info.get('is_optional', False)),
            })

        return {
            "framework_profile": {
                "display_name": profile.get('display_name', ''),
                "entrypoint": profile.get('entrypoint', ''),
                "summary": profile.get('summary', ''),
                "required_outputs": profile.get('required_outputs', []),
                "architecture_rules": profile.get('architecture_rules', []),
            },
            "modules": modules,
            "node_templates": copy.deepcopy(profile.get('node_templates', [])),
            "architecture_options": copy.deepcopy(profile.get('architecture_options', {})),
            "default_canvas": copy.deepcopy(profile.get('default_canvas', {"nodes": [], "edges": []})),
        }

    def default_canvas(self, framework_language='python', framework_choice='flask'):
        profile = self.get_framework_profile(framework_language, framework_choice)
        return copy.deepcopy(profile['default_canvas'])

    def _module_defaults(self, module_info):
        schema_props = module_info.get('config_schema', {}).get('properties', {})
        return {
            key: value.get('default', '')
            for key, value in schema_props.items()
        }

    def _node_config(self, node):
        node_data = node.get('data') or {}
        return dict(node_data.get('config') or node_data.get('custom_values') or {})

    def _nodes_by_type(self, nodes, node_type):
        return [
            node for node in (nodes or [])
            if (node.get('data') or {}).get('node_type') == node_type
        ]

    def _slugify(self, raw_value, fallback='item'):
        normalized = re.sub(r'[^a-zA-Z0-9]+', '_', str(raw_value or '').strip()).strip('_').lower()
        return normalized or fallback

    def _parse_csv(self, value):
        if value in (None, ''):
            return []
        return [item.strip() for item in str(value).split(',') if item.strip()]

    def _module_family(self, descriptor):
        family = str(
            descriptor.get('spec_family')
            or CATEGORY_TO_MODULE_FAMILY.get(descriptor.get('category'), '')
            or 'quality'
        ).strip().lower()
        return family if family in MODULE_FAMILY_LABELS else 'quality'

    def _module_family_label(self, family):
        return MODULE_FAMILY_LABELS.get(family, 'Quality')

    def _module_spec_name(self, descriptor):
        explicit_name = str(descriptor.get('spec_name') or '').strip()
        if explicit_name:
            return explicit_name
        module_name = str(descriptor.get('module_name') or '').strip()
        if module_name:
            return module_name
        return str(descriptor.get('module_key') or '').split('.')[-1]

    def _module_target_files(self, descriptor):
        references = descriptor.get('stub_references') or descriptor.get('file_templates') or []
        target_files = []
        for reference in references:
            target_path = str(reference.get('target_path') or '').strip()
            if target_path and target_path not in target_files:
                target_files.append(target_path)
        return target_files

    def _normalize_module_descriptor(self, descriptor):
        family = self._module_family(descriptor)
        return {
            "module_key": descriptor.get('module_key'),
            "module_name": descriptor.get('module_name', descriptor.get('module_key')),
            "category": descriptor.get('category', 'unknown'),
            "description": descriptor.get('description', ''),
            "dependencies": descriptor.get('dependencies', []),
            "stub_path": descriptor.get('stub_path', ''),
            "spec_family": family,
            "spec_family_label": self._module_family_label(family),
            "spec_name": self._module_spec_name(descriptor),
            "target_files": self._module_target_files(descriptor),
        }

    def _resolve_node_modules(self, node, framework_language, framework_choice):
        metadata = self.get_stub_metadata(framework_language, framework_choice)
        node_data = node.get('data') or {}
        node_type = node_data.get('node_type') or 'module'
        config = self._node_config(node)

        inferred = []

        if node_type == 'app':
            if framework_choice == 'fastapi':
                inferred.extend([
                    'python.fastapi.skeleton.app_bootstrap',
                    'python.fastapi.config.env_loader',
                    'python.fastapi.api.router_structure',
                    'python.fastapi.api.error_handler',
                    'python.fastapi.security.cors_setup',
                ])
            else:
                inferred.extend([
                    'python.flask.skeleton.app_bootstrap',
                    'python.flask.config.env_loader',
                    'python.flask.api.blueprint_structure',
                    'python.flask.api.error_handler',
                    'python.flask.security.csrf_protection',
                ])

        elif node_type == 'server':
            inferred.append(f'python.{framework_choice}.server.runtime_profile')
            if framework_choice == 'flask':
                inferred.append('python.flask.logger.logging_setup')

        elif node_type == 'database':
            db_modules = [
                f'python.{framework_choice}.database.sqlalchemy_connector',
                f'python.{framework_choice}.database.migration_alembic',
            ]
            if config.get('include_migrations', True):
                inferred.extend(db_modules)
            else:
                inferred.append(db_modules[0])

        elif node_type == 'auth':
            strategy = str(config.get('strategy') or 'none').lower()
            if framework_choice == 'fastapi':
                if strategy == 'jwt':
                    inferred.extend([
                        'python.fastapi.auth.jwt_auth',
                        'python.fastapi.security.rate_limit',
                    ])
            else:
                if strategy in {'jwt', 'jwt-and-session'}:
                    inferred.append('python.flask.auth.jwt_auth')
                if strategy in {'session', 'jwt-and-session'}:
                    inferred.append('python.flask.auth.session_auth')
                if strategy != 'none':
                    inferred.append('python.flask.security.rate_limit')

        elif node_type == 'cache':
            provider = str(config.get('provider') or 'none').lower()
            if framework_choice == 'flask' and provider == 'redis':
                inferred.append('python.flask.cache.redis_cache')

        elif node_type == 'storage':
            if framework_choice == 'flask':
                inferred.append('python.flask.file_handling.file_upload')

        elif node_type == 'frontend':
            inferred.append(f'python.{framework_choice}.frontend.api_contract')

        elif node_type == 'export':
            inferred.extend([
                f'python.{framework_choice}.delivery.run_bundle',
                f'python.{framework_choice}.quality.smoke_suite',
            ])

        explicit = node_data.get('module_keys') or node.get('module_keys') or []
        if isinstance(explicit, str):
            explicit = [explicit]

        ordered_keys = []
        for key in inferred + list(explicit):
            if key in metadata and key not in ordered_keys:
                ordered_keys.append(key)
        return ordered_keys

    def _coerce_module_keys(self, node, framework_language, framework_choice):
        return self._resolve_node_modules(node, framework_language, framework_choice)

    def _application_profile(self, nodes):
        app_nodes = self._nodes_by_type(nodes, 'app')
        config = self._node_config(app_nodes[0]) if app_nodes else {}
        defaults = {
            "project_goal": "Launch a backend MVP that proves no-code backend generation is possible.",
            "domain": "saas",
            "audience": "judges and internal reviewers",
            "product_pitch": "Architecture is configured visually, backend code is scaffolded deterministically, and AI can generate the frontend from the handoff.",
        }
        return {**defaults, **config}

    def _runtime_profile(self, framework_choice, nodes):
        server_nodes = self._nodes_by_type(nodes, 'server')
        config = self._node_config(server_nodes[0]) if server_nodes else {}
        defaults = {
            "runtime": "uvicorn" if framework_choice == 'fastapi' else "gunicorn",
            "host": "0.0.0.0",
            "port": 8000 if framework_choice == 'fastapi' else 5000,
            "deployment_target": "docker",
            "workers": 2,
            "observability": "structured-logs",
        }
        profile = {**defaults, **config}
        profile["port"] = int(profile.get("port") or defaults["port"])
        profile["workers"] = int(profile.get("workers") or defaults["workers"])
        return profile

    def _database_profile(self, framework_choice, nodes):
        database_nodes = self._nodes_by_type(nodes, 'database')
        config = self._node_config(database_nodes[0]) if database_nodes else {}
        defaults = {
            "provider": "sqlite",
            "database_name": "mvp_app",
            "connection_mode": "local",
            "orm": "sqlalchemy",
            "include_migrations": True,
        }
        profile = {**defaults, **config}
        provider = str(profile.get('provider') or 'sqlite').lower()
        database_name = str(profile.get('database_name') or 'mvp_app').strip() or 'mvp_app'

        if provider == 'postgres':
            profile["database_url"] = f"postgresql+psycopg://postgres:postgres@localhost/{database_name}"
        elif provider == 'mysql':
            profile["database_url"] = f"mysql+pymysql://root:password@localhost/{database_name}"
        else:
            profile["provider"] = 'sqlite'
            profile["database_url"] = f"sqlite:///./{database_name}.db"

        profile["framework_choice"] = framework_choice
        return profile

    def _auth_profile(self, framework_choice, nodes):
        auth_nodes = self._nodes_by_type(nodes, 'auth')
        config = self._node_config(auth_nodes[0]) if auth_nodes else {}
        defaults = {
            "strategy": "jwt" if framework_choice == 'fastapi' else "jwt-and-session",
            "roles": "admin,operator,viewer",
            "guard_level": "protected",
            "access_ttl_minutes": 30,
            "session_storage": "filesystem",
        }
        profile = {**defaults, **config}
        strategy = str(profile.get("strategy") or "none").lower()
        profile["strategy"] = strategy
        profile["enabled"] = strategy != 'none'
        profile["roles"] = self._parse_csv(profile.get("roles"))
        profile["access_ttl_minutes"] = int(profile.get("access_ttl_minutes") or 30)
        profile["supports_session"] = strategy in {'session', 'jwt-and-session'}
        profile["supports_jwt"] = strategy in {'jwt', 'jwt-and-session'}
        return profile

    def _cache_profiles(self, nodes):
        profiles = []
        for node in self._nodes_by_type(nodes, 'cache'):
            config = self._node_config(node)
            provider = str(config.get('provider') or 'none').lower()
            if provider == 'none':
                continue
            profiles.append({
                "node_id": node.get('id'),
                "label": (node.get('data') or {}).get('label', ''),
                "provider": provider,
                "ttl_seconds": int(config.get('ttl_seconds') or 300),
                "purpose": str(config.get('purpose') or 'Read acceleration').strip(),
            })
        return profiles

    def _storage_profiles(self, nodes):
        profiles = []
        for node in self._nodes_by_type(nodes, 'storage'):
            config = self._node_config(node)
            profiles.append({
                "node_id": node.get('id'),
                "label": (node.get('data') or {}).get('label', ''),
                "storage_mode": str(config.get('storage_mode') or 'local').lower(),
                "upload_dir": str(config.get('upload_dir') or 'uploads').strip() or 'uploads',
                "public_access": bool(config.get('public_access')),
            })
        return profiles

    def _integration_descriptors(self, nodes):
        descriptors = []
        for node in self._nodes_by_type(nodes, 'integration'):
            config = self._node_config(node)
            provider = str(config.get('provider') or 'none').lower()
            if provider == 'none':
                continue
            descriptors.append({
                "node_id": node.get('id'),
                "label": (node.get('data') or {}).get('label', ''),
                "provider": provider,
                "purpose": str(config.get('purpose') or '').strip(),
                "trigger": str(config.get('trigger') or 'manual').strip(),
                "config_summary": str(config.get('config_summary') or '').strip(),
            })
        return descriptors

    def _endpoint_descriptors(self, nodes):
        descriptors = []
        for index, node in enumerate(self._nodes_by_type(nodes, 'endpoint'), start=1):
            config = self._node_config(node)
            method = str(config.get('method') or 'GET').upper()
            path = str(config.get('path') or '/endpoint').strip() or '/endpoint'
            if not path.startswith('/'):
                path = f"/{path}"

            name = str(config.get('name') or (node.get('data') or {}).get('label') or f'Endpoint {index}').strip()
            descriptor = {
                "node_id": node.get('id'),
                "label": (node.get('data') or {}).get('label', ''),
                "name": name,
                "method": method,
                "path": path,
                "description": str(config.get('description') or '').strip(),
                "auth_required": bool(config.get('auth_required')),
                "request_body": str(config.get('request_body') or '').strip(),
                "response_body": str(config.get('response_body') or '').strip(),
                "tags": self._parse_csv(config.get('tags')),
                "handler_name": self._slugify(name, fallback=f'endpoint_{index}'),
            }
            descriptors.append(descriptor)

        descriptors.sort(key=lambda item: (item['path'], item['method'], item['name']))
        return descriptors

    def _frontend_handoff(self, nodes):
        descriptors = []
        for node in self._nodes_by_type(nodes, 'frontend'):
            config = self._node_config(node)
            descriptors.append({
                "node_id": node.get('id'),
                "label": (node.get('data') or {}).get('label', ''),
                "surface_name": str(config.get('surface_name') or 'Frontend Surface').strip(),
                "frontend_framework": str(config.get('frontend_framework') or 'react').strip(),
                "pages": self._parse_csv(config.get('pages')),
                "design_direction": str(config.get('design_direction') or '').strip(),
                "ai_prompt": str(config.get('ai_prompt') or '').strip(),
                "consumer_origin": str(config.get('consumer_origin') or 'http://localhost:5173').strip(),
                "generate_demo_client": bool(config.get('generate_demo_client', True)),
            })
        return descriptors

    def _export_profile(self, nodes):
        export_nodes = self._nodes_by_type(nodes, 'export')
        config = self._node_config(export_nodes[0]) if export_nodes else {}
        defaults = {
            "package_format": "zip",
            "include_architecture_json": True,
            "include_frontend_brief": True,
            "include_demo_notes": True,
        }
        return {**defaults, **config}

    def _collect_env_vars(
        self,
        module_descriptors,
        project_env,
        project_name,
        runtime_profile,
        database_profile,
        auth_profile,
        frontend_handoff,
        cache_profiles,
        storage_profiles,
    ):
        env_vars = dict(project_env or {})
        env_vars.setdefault('PROJECT_NAME', project_name or 'Generated API')
        env_vars.setdefault('ENV', 'development')
        env_vars.setdefault('DEBUG', 'true')
        env_vars.setdefault('APP_HOST', runtime_profile.get('host'))
        env_vars.setdefault('APP_PORT', runtime_profile.get('port'))
        env_vars.setdefault('DATABASE_URL', database_profile.get('database_url'))

        consumer_origins = [descriptor.get('consumer_origin') for descriptor in frontend_handoff if descriptor.get('consumer_origin')]
        env_vars.setdefault(
            'CORS_ORIGINS',
            ",".join(consumer_origins) if consumer_origins else 'http://localhost:5173,http://127.0.0.1:5173',
        )

        for descriptor in module_descriptors:
            for key, value in descriptor['values'].items():
                if key.endswith('_ENV') and value:
                    env_vars.setdefault(value, '')
                    continue

                if not isinstance(value, (str, int, float, bool)):
                    continue

                if key.isupper():
                    env_vars.setdefault(key, value)

        if auth_profile.get('supports_jwt'):
            env_vars.setdefault('JWT_SECRET', 'change-me')
            env_vars.setdefault('ACCESS_TOKEN_EXPIRE_MINUTES', auth_profile.get('access_ttl_minutes'))
            env_vars.setdefault('ACCESS_EXP', auth_profile.get('access_ttl_minutes', 30) * 60)

        if auth_profile.get('enabled'):
            env_vars.setdefault('RATE_LIMIT_PER_MINUTE', 60)
            env_vars.setdefault('RATE_WINDOW', 60)
            env_vars.setdefault('RATE_MAX', 30)

        if auth_profile.get('supports_session'):
            env_vars.setdefault('SESSION_FILE_DIR', '.flask_sessions')

        for cache_profile in cache_profiles:
            if cache_profile.get('provider') == 'redis':
                env_vars.setdefault('REDIS_URL', 'redis://localhost:6379/0')

        for storage_profile in storage_profiles:
            env_vars.setdefault('UPLOAD_DIR', storage_profile.get('upload_dir', 'uploads'))

        return env_vars

    def _architecture_summary(
        self,
        project,
        nodes,
        edges,
        module_descriptors,
        endpoint_descriptors,
        runtime_profile,
        database_profile,
        auth_profile,
        frontend_handoff,
        integration_descriptors,
        export_profile,
    ):
        categories = {}
        for descriptor in module_descriptors:
            category = descriptor.get('category', 'unknown')
            categories[category] = categories.get(category, 0) + 1

        node_types = {}
        for node in nodes:
            node_type = ((node.get('data') or {}).get('node_type') or 'module').lower()
            node_types[node_type] = node_types.get(node_type, 0) + 1

        return {
            "project_name": getattr(project, 'name', ''),
            "node_count": len(nodes),
            "edge_count": len(edges),
            "module_count": len(module_descriptors),
            "endpoint_count": len(endpoint_descriptors),
            "node_type_counts": node_types,
            "module_categories": categories,
            "runtime": {
                "runtime": runtime_profile.get('runtime'),
                "port": runtime_profile.get('port'),
                "deployment_target": runtime_profile.get('deployment_target'),
            },
            "database": {
                "provider": database_profile.get('provider'),
                "database_name": database_profile.get('database_name'),
            },
            "auth": {
                "strategy": auth_profile.get('strategy'),
                "guard_level": auth_profile.get('guard_level'),
                "enabled": auth_profile.get('enabled'),
            },
            "frontend_targets": [
                {
                    "surface_name": descriptor.get('surface_name'),
                    "frontend_framework": descriptor.get('frontend_framework'),
                    "pages": descriptor.get('pages'),
                }
                for descriptor in frontend_handoff
            ],
            "integrations": [
                {
                    "provider": descriptor.get('provider'),
                    "purpose": descriptor.get('purpose'),
                    "trigger": descriptor.get('trigger'),
                }
                for descriptor in integration_descriptors
            ],
            "export_profile": export_profile,
            "endpoints": endpoint_descriptors,
            "edges": [
                {
                    "id": edge.get('id'),
                    "source": edge.get('source'),
                    "target": edge.get('target'),
                }
                for edge in edges
            ],
        }

    def build_config(self, project, nodes, edges):
        framework_language = project.framework_language or 'python'
        framework_choice = project.framework_choice or 'flask'
        profile = self.get_framework_profile(framework_language, framework_choice)
        metadata = self.get_stub_metadata(framework_language, framework_choice)

        nodes = nodes or []
        edges = edges or []
        module_descriptors = []

        for node in nodes:
            node_data = node.get('data') or {}
            shared_values = self._node_config(node)
            config_by_module = node_data.get('config_by_module') or {}

            for module_key in self._resolve_node_modules(node, framework_language, framework_choice):
                module_info = metadata.get(module_key)
                if not module_info:
                    continue

                defaults = self._module_defaults(module_info)
                module_specific_values = config_by_module.get(module_key) or {}
                values = {**defaults, **shared_values, **module_specific_values}

                module_descriptors.append({
                    "node_id": node.get('id'),
                    "node_label": node_data.get('label', ''),
                    "node_type": node_data.get('node_type', ''),
                    "module_key": module_key,
                    "module_name": module_info.get('module_name', module_key),
                    "category": module_info.get('category', 'unknown'),
                    "description": module_info.get('description', ''),
                    "dependencies": module_info.get('dependencies', []),
                    "values": values,
                    "stub_references": module_info.get('file_templates', []),
                    "stub_path": module_info.get('stub_path', ''),
                    "spec_family": self._module_family(module_info),
                    "spec_family_label": self._module_family_label(self._module_family(module_info)),
                    "spec_name": self._module_spec_name(module_info),
                    "target_files": self._module_target_files(module_info),
                })

        runtime_profile = self._runtime_profile(framework_choice, nodes)
        database_profile = self._database_profile(framework_choice, nodes)
        auth_profile = self._auth_profile(framework_choice, nodes)
        endpoint_descriptors = self._endpoint_descriptors(nodes)
        frontend_handoff = self._frontend_handoff(nodes)
        integration_descriptors = self._integration_descriptors(nodes)
        cache_profiles = self._cache_profiles(nodes)
        storage_profiles = self._storage_profiles(nodes)
        export_profile = self._export_profile(nodes)
        application_profile = self._application_profile(nodes)

        env_vars = self._collect_env_vars(
            module_descriptors,
            getattr(project, 'environment_vars', None) or {},
            project.name,
            runtime_profile,
            database_profile,
            auth_profile,
            frontend_handoff,
            cache_profiles,
            storage_profiles,
        )

        requirements = []
        seen_requirements = set()
        for descriptor in module_descriptors:
            for dependency in descriptor.get('dependencies', []):
                dep_key = (
                    dependency.get('name'),
                    dependency.get('spec', ''),
                    dependency.get('ecosystem', 'pip'),
                )
                if dep_key in seen_requirements:
                    continue
                requirements.append(dependency)
                seen_requirements.add(dep_key)

        if database_profile.get('provider') == 'postgres':
            extra_dependency = {"name": "psycopg", "spec": ">=3.2", "ecosystem": "pip"}
            dep_key = (extra_dependency["name"], extra_dependency["spec"], extra_dependency["ecosystem"])
            if dep_key not in seen_requirements:
                requirements.append(extra_dependency)
                seen_requirements.add(dep_key)
        elif database_profile.get('provider') == 'mysql':
            extra_dependency = {"name": "PyMySQL", "spec": ">=1.1", "ecosystem": "pip"}
            dep_key = (extra_dependency["name"], extra_dependency["spec"], extra_dependency["ecosystem"])
            if dep_key not in seen_requirements:
                requirements.append(extra_dependency)
                seen_requirements.add(dep_key)

        architecture_summary = self._architecture_summary(
            project,
            nodes,
            edges,
            module_descriptors,
            endpoint_descriptors,
            runtime_profile,
            database_profile,
            auth_profile,
            frontend_handoff,
            integration_descriptors,
            export_profile,
        )

        style_reference = {
            "source": "stub_metadata",
            "notes": [
                "Generated scaffold follows stub-backed conventions for config, auth, database, and route layout.",
                "Stub metadata is used to choose dependencies and canonical file responsibilities.",
            ],
            "modules": [
                {
                    "module_key": descriptor["module_key"],
                    "module_name": descriptor["module_name"],
                    "stub_path": descriptor.get("stub_path", ''),
                    "target_files": [
                        reference.get('target_path')
                        for reference in descriptor.get('stub_references', [])
                    ],
                }
                for descriptor in module_descriptors
            ],
        }

        return {
            "project": {
                "id": project.id,
                "name": project.name,
                "framework_language": framework_language,
                "framework_choice": framework_choice,
                "description": project.description or "",
            },
            "framework_profile": {
                "display_name": profile.get('display_name', ''),
                "entrypoint": profile.get('entrypoint', ''),
                "summary": profile.get('summary', ''),
                "required_outputs": profile.get('required_outputs', []),
                "architecture_rules": profile.get('architecture_rules', []),
            },
            "generator": {
                "mode": "gemini_blueprint",
                "provider": "google_gemini",
                "target_model": active_config.GEMINI_MODEL,
            },
            "architecture": {
                "nodes": nodes,
                "edges": edges,
            },
            "architecture_summary": architecture_summary,
            "module_descriptors": module_descriptors,
            "requirements": requirements,
            "env_vars": env_vars,
            "style_reference": style_reference,
            "stub_nodes": {
                f"{descriptor['node_id']}::{descriptor['module_key']}": {
                    "module_key": descriptor["module_key"],
                    "custom_values": descriptor["values"],
                }
                for descriptor in module_descriptors
            },
            "dynamic_nodes": {
                "application_profile": application_profile,
                "env_vars": env_vars,
                "runtime_profile": runtime_profile,
                "database_profile": database_profile,
                "auth_profile": auth_profile,
                "cache_profiles": cache_profiles,
                "storage_profiles": storage_profiles,
                "endpoints": endpoint_descriptors,
                "frontend_handoff": frontend_handoff,
                "integrations": integration_descriptors,
                "export_profile": export_profile,
            },
        }

    def build_resolution_summary(self, build_config):
        module_descriptors = [
            {
                **descriptor,
                **self._normalize_module_descriptor(descriptor),
            }
            for descriptor in (build_config or {}).get('module_descriptors', [])
        ]

        family_counts = {}
        node_ids = set()
        target_files = set()
        for descriptor in module_descriptors:
            family = descriptor.get('spec_family') or 'quality'
            family_counts[family] = family_counts.get(family, 0) + 1
            node_id = descriptor.get('node_id')
            if node_id:
                node_ids.add(node_id)
            for path in descriptor.get('target_files', []):
                target_files.add(path)

        ordered_families = [
            {
                "id": family,
                "label": self._module_family_label(family),
                "count": family_counts[family],
            }
            for family in MODULE_FAMILY_ORDER
            if family_counts.get(family)
        ]

        return {
            "module_descriptors": module_descriptors,
            "module_families": ordered_families,
            "summary": {
                "modules": len(module_descriptors),
                "families": len(ordered_families),
                "nodes_covered": len(node_ids),
                "target_files": len(target_files),
                "requirements": len((build_config or {}).get('requirements', [])),
                "env_vars": len((build_config or {}).get('env_vars', {})),
            },
            "requirement_names": [
                dependency.get('name')
                for dependency in (build_config or {}).get('requirements', [])
                if dependency.get('name')
            ],
            "env_var_keys": sorted((build_config or {}).get('env_vars', {}).keys()),
        }

    def build_config_path(self, project):
        workspace_path = project.code_base_dir
        return os.path.join(workspace_path, '.config', 'build_config.json')

    def write_build_config(self, project, nodes, edges):
        config = self.build_config(project, nodes, edges)
        self._write_json(self.build_config_path(project), config)
        return config
