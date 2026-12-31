# routes/project_routes.py

import os
import shutil
from flask import Blueprint, current_app, request, jsonify, session
from config.settings import active_config
from config.db_config import db_session_scope
from models.project import Project
from models.architecture import Architecture
from decorators.auth_decorators import login_required, csrf_protect
from services.build_config_service import BuildConfigService
from services.response_service import error_response, success_response
from services.request_validation import (
    RequestValidationError,
    ensure_object_payload,
    validate_payload,
    validation_error_response,
)

project_bp = Blueprint('project', __name__, url_prefix='/api/projects')

build_config_service = BuildConfigService()


# -------------------------
# Helpers
# -------------------------
def _safe_json():
    """Return parsed JSON or empty dict without raising."""
    return request.get_json(silent=True) or {}


def _project_to_meta(p):
    """Return project metadata for frontend (explicitly omit filesystem paths)."""
    return {
        "id": p.id,
        "name": p.name,
        "language": p.framework_language,
        "framework": p.framework_choice,
        "status": p.status,
        "description": p.description or "",
        "env_vars": p.environment_vars or {},
        "created_at": p.created_at,
        "last_modified": p.last_modified_at
    }


# -------------------------
# Create project
# -------------------------
@project_bp.route('/create', methods=['POST'])
@login_required
@csrf_protect
def create_project():
    """
    Create project DB record and physical scaffold:
      ./Projects/<user_id>/<project_id>/
      ./Projects/<user_id>/<project_id>/.config/
    Returns only the new project id (no filesystem info).
    """
    try:
        data = ensure_object_payload(_safe_json())
        payload = validate_payload(data, {
            'name': {'type': 'string', 'required': True, 'allow_blank': False, 'max_length': 255},
            'framework_language': {'type': 'string', 'required': False, 'allow_blank': False, 'enum': ['python']},
            'framework_choice': {'type': 'string', 'required': False, 'allow_blank': False, 'enum': ['flask', 'fastapi']},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code

    name = payload['name'].strip()
    lang = payload.get('framework_language', 'python')
    choice = payload.get('framework_choice', 'flask')

    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    workspace_path = None
    new_project_id = None

    try:
        with db_session_scope() as db:
            existing = db.query(Project).filter(Project.user_id == user_id, Project.name == name).first()
            if existing:
                return error_response(
                    "project name already exists; choose a different name",
                    status=409,
                    code='project_name_conflict',
                )

            new_project = Project(
                user_id=user_id,
                name=name,
                framework_language=lang,
                framework_choice=choice,
                status='active',
                environment_vars={},
            )
            db.add(new_project)
            db.flush()

            workspace_root = current_app.config.get('PROJECTS_ROOT', active_config.PROJECTS_ROOT)
            workspace_path = os.path.join(workspace_root, str(user_id), new_project.id)
            config_path = os.path.join(workspace_path, '.config')

            if os.path.exists(workspace_path):
                return error_response(
                    "physical workspace collision; contact administrator",
                    status=500,
                    code='workspace_collision',
                )

            os.makedirs(workspace_path, exist_ok=False)
            os.makedirs(config_path, exist_ok=True)

            new_project.code_base_dir = workspace_path

            default_canvas = build_config_service.default_canvas(
                new_project.framework_language,
                new_project.framework_choice,
            )
            blank_canvas = Architecture(
                project_id=new_project.id,
                nodes_data=default_canvas['nodes'],
                edges_data=default_canvas['edges'],
            )
            db.add(blank_canvas)

            build_config_service.write_build_config(
                new_project,
                default_canvas['nodes'],
                default_canvas['edges'],
            )

            db.commit()
            new_project_id = new_project.id
        # Return only project id (do not expose filesystem)
        return success_response(data={"project_id": new_project_id}, status=201)

    except Exception as e:
        if workspace_path and os.path.exists(workspace_path):
            shutil.rmtree(workspace_path, ignore_errors=True)
        return error_response(f"could not create project: {str(e)}", status=500, code='project_create_failed')


# -------------------------
# List active projects
# -------------------------
@project_bp.route('/list', methods=['POST'])
@login_required
def list_active_projects():
    """
    List active projects for current user.
    Requires authentication (user_id from session).
    Accepts optional post JSON { "project_id": "<id>" } to filter single project.
    Does NOT return any filesystem paths.
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'project_id': {'type': 'string', 'required': False, 'allow_blank': False},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code
    project_id_filter = payload.get('project_id')

    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    with db_session_scope() as db:
        query = db.query(Project).filter(Project.user_id == user_id, Project.status == 'active')
        if project_id_filter:
            query = query.filter(Project.id == project_id_filter)

        projects = query.order_by(Project.last_modified_at.desc()).all()

    return success_response(data={
        "count": len(projects),
        "projects": [_project_to_meta(p) for p in projects]
    }, status=200)


# -------------------------
# Trash list
# -------------------------
@project_bp.route('/trash/list', methods=['POST'])
@login_required
def list_trash_projects():
    """
    List projects in trash for current user.
    Accepts optional post JSON { "project_id": "<id>" } to filter single project.
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'project_id': {'type': 'string', 'required': False, 'allow_blank': False},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code
    project_id_filter = payload.get('project_id')

    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    with db_session_scope() as db:
        query = db.query(Project).filter(Project.user_id == user_id, Project.status == 'trash')
        if project_id_filter:
            query = query.filter(Project.id == project_id_filter)

        trash_projects = query.order_by(Project.last_modified_at.desc()).all()

    return success_response(data={
        "count": len(trash_projects),
        "projects": [_project_to_meta(p) for p in trash_projects]
    }, status=200)


# -------------------------
# Move to trash (soft delete)
# -------------------------
@project_bp.route('/trash', methods=['POST'])
@login_required
@csrf_protect
def move_to_trash():
    """
    Soft delete: change status -> 'trash'.
    Request JSON: { "project_id": "<id>" }
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'project_id': {'type': 'string', 'required': True, 'allow_blank': False},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code
    project_id = payload['project_id']

    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    with db_session_scope() as db:
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project:
            return error_response("project not found", status=404, code='project_not_found')

        project.status = 'trash'
        db.commit()
        return success_response(message=f"project '{project.name}' moved to trash", status=200)


# -------------------------
# Restore from trash
# -------------------------
@project_bp.route('/restore', methods=['POST'])
@login_required
@csrf_protect
def restore_from_trash():
    """
    Restore project from 'trash' -> 'active'.
    Request JSON: { "project_id": "<id>" }
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'project_id': {'type': 'string', 'required': True, 'allow_blank': False},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code
    project_id = payload['project_id']

    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    with db_session_scope() as db:
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project or project.status != 'trash':
            return error_response("project not found in trash", status=404, code='project_not_found_in_trash')

        project.status = 'active'
        db.commit()
        return success_response(message=f"project '{project.name}' restored", status=200)


# -------------------------
# Permanent purge (hard delete)
# -------------------------
@project_bp.route('/purge/<project_id>', methods=['DELETE'])
@login_required
@csrf_protect
def permanent_delete(project_id):
    """
    Hard delete: allowed only if project.status == 'trash'.
    Wipes DB record and removes physical workspace (internal only).
    """
    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    try:
        with db_session_scope() as db:
            project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
            if not project or project.status != 'trash':
                return error_response(
                    "only projects in trash can be purged",
                    status=400,
                    code='project_not_purgeable',
                )

            # Remove physical workspace if present (server-side only)
            if project.code_base_dir and os.path.exists(project.code_base_dir):
                shutil.rmtree(project.code_base_dir)

            db.delete(project)
            db.commit()
        return success_response(message="project purged permanently", status=200)

    except Exception as e:
        return error_response(f"purge failed: {str(e)}", status=500, code='project_purge_failed')


# -------------------------
# Get project details
# -------------------------
@project_bp.route('/details', methods=['POST'])
@login_required
def get_project_details():
    """
    Fetch project metadata (POST).
    Request JSON: { "project_id": "<id>" }
    Uses user_id from session.
    Does NOT return filesystem paths.
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'project_id': {'type': 'string', 'required': True, 'allow_blank': False},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code
    project_id = payload['project_id']

    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    with db_session_scope() as db:
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project:
            return error_response("project not found", status=404, code='project_not_found')

        return success_response(data={"project": _project_to_meta(project)}, status=200)


# -------------------------
# Update project config (description / env vars)
# -------------------------
@project_bp.route('/<project_id>/config', methods=['PATCH'])
@login_required
@csrf_protect
def update_project_config(project_id):
    """
    Update project description or environment variables.
    Project_id from URL; user validated via session.
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'environment_vars': {'type': 'dict', 'required': False},
            'description': {'type': 'string', 'required': False, 'max_length': 5000},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code

    user_id = session.get('user_id')
    if not user_id:
        return error_response("authentication required", status=401, code='authentication_required')

    with db_session_scope() as db:
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project:
            return error_response("project not found", status=404, code='project_not_found')

        updated = False
        if 'environment_vars' in payload:
            project.environment_vars = payload['environment_vars']
            updated = True
        if 'description' in payload:
            project.description = payload['description']
            updated = True

        if updated:
            db.commit()
            canvas = db.query(Architecture).filter(Architecture.project_id == project_id).first()
            resolved = None
            if canvas and project.code_base_dir:
                build_config = build_config_service.write_build_config(
                    project,
                    canvas.nodes_data or [],
                    canvas.edges_data or [],
                )
                resolved = build_config_service.build_resolution_summary(build_config)
            return success_response(data={"resolved": resolved}, message="project configuration updated", status=200)

        return success_response(message="no changes provided", status=200)
