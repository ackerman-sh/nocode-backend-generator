# routes/architecture_routes.py

from flask import Blueprint, request, jsonify, session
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
from services.validation_service import ValidationService

architecture_bp = Blueprint('architecture', __name__, url_prefix='/api/architecture')
build_config_service = BuildConfigService()
validation_service = ValidationService(build_config_service)

def _safe_json():
    return request.get_json(silent=True) or {}

@architecture_bp.route('/<project_id>', methods=['GET'])
@login_required
def get_architecture(project_id):
    """
    Loads the saved React Flow canvas state (nodes and edges).
    """
    user_id = session.get('user_id')

    with db_session_scope() as db:
        # Verify the user actually owns this project
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        canvas = db.query(Architecture).filter(Architecture.project_id == project_id).first()
        if not canvas:
            return error_response("Canvas state missing", status=404, code='canvas_missing')

        return success_response(data={
            "project_id": canvas.project_id,
            "nodes": canvas.nodes_data or [],
            "edges": canvas.edges_data or [],
            "updated_at": canvas.updated_at
        }, status=200)


@architecture_bp.route('/catalog/<project_id>', methods=['GET'])
@login_required
def get_architecture_catalog(project_id):
    """
    Loads the framework-aware module catalog for the selected project.
    """
    user_id = session.get('user_id')

    with db_session_scope() as db:
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        canvas = db.query(Architecture).filter(Architecture.project_id == project_id).first()
        catalog = build_config_service.framework_catalog(
            project.framework_language,
            project.framework_choice,
        )
        resolved = build_config_service.build_resolution_summary(
            build_config_service.build_config(
                project,
                canvas.nodes_data or [],
                canvas.edges_data or [],
            ) if canvas else {
                "module_descriptors": [],
                "requirements": [],
                "env_vars": {},
            }
        )

        return success_response(data={
            "project_id": project.id,
            "framework_language": project.framework_language,
            "framework_choice": project.framework_choice,
            "catalog": catalog,
            "resolved": resolved,
        }, status=200)


@architecture_bp.route('/save', methods=['POST'])
@login_required
@csrf_protect
def save_architecture():
    """
    Saves the current React Flow state.
    Expected JSON: { "project_id": "...", "nodes": [...], "edges": [...] }
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'project_id': {'type': 'string', 'required': True, 'allow_blank': False},
            'nodes': {'type': 'list', 'required': False},
            'edges': {'type': 'list', 'required': False},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code

    project_id = payload['project_id']
    nodes = payload.get('nodes', [])
    edges = payload.get('edges', [])
    user_id = session.get('user_id')

    with db_session_scope() as db:
        # Security check: User must own the project
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        canvas = db.query(Architecture).filter(Architecture.project_id == project_id).first()
        if not canvas:
            return error_response("Canvas state missing. Database out of sync.", status=500, code='canvas_out_of_sync')

        # Update the JSON columns
        canvas.nodes_data = nodes
        canvas.edges_data = edges

        db.commit()
        build_config = build_config_service.write_build_config(project, nodes, edges)
        validation = validation_service.validate_project_architecture(project, nodes, edges)

        return success_response(data={
            "updated_at": canvas.updated_at,
            "modules_selected": len(build_config.get('module_descriptors', [])),
            "validation": validation,
            "resolved": build_config_service.build_resolution_summary(build_config),
        }, message="Architecture saved successfully", status=200)


@architecture_bp.route('/validate', methods=['POST'])
@login_required
def validate_architecture():
    """
    Validates the current architecture graph without modifying state.
    Expected JSON: { "project_id": "...", "nodes": [...], "edges": [...] }
    """
    try:
        payload = validate_payload(ensure_object_payload(_safe_json()), {
            'project_id': {'type': 'string', 'required': True, 'allow_blank': False},
            'nodes': {'type': 'list', 'required': False},
            'edges': {'type': 'list', 'required': False},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code

    project_id = payload['project_id']
    nodes = payload.get('nodes', [])
    edges = payload.get('edges', [])
    user_id = session.get('user_id')

    with db_session_scope() as db:
        project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        validation = validation_service.validate_project_architecture(project, nodes, edges)
        return success_response(data=validation, status=200)
