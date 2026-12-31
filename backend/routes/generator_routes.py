import io
import os
import zipfile
from flask import Blueprint, request, send_file, session
from config.db_config import db_session_scope
from models.project import Project
from models.architecture import Architecture
from models.generation_log import GenerationLog
from decorators.auth_decorators import login_required, csrf_protect
from services.response_service import error_response, success_response
from services.validation_service import ValidationService
from services.build_config_service import BuildConfigService

from services.generators.python.mvp_orchestrator import PythonMvpOrchestrator

generator_bp = Blueprint('generator', __name__, url_prefix='/api/generate')
validation_service = ValidationService(BuildConfigService())


def _serialize_log(log_entry):
    return {
        "id": log_entry.id,
        "project_id": log_entry.project_id,
        "status": log_entry.status,
        "error_message": log_entry.error_message,
        "created_at": log_entry.created_at,
    }


def _get_owned_project(db, user_id, project_id):
    return db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()


def _iter_workspace_files(workspace_path):
    for root, dirnames, filenames in os.walk(workspace_path):
        dirnames[:] = [
            dirname for dirname in dirnames
            if dirname not in {'.git', '__pycache__', 'node_modules', 'dist', 'env', 'venv', '.venv'}
        ]
        for filename in filenames:
            absolute_path = os.path.join(root, filename)
            relative_path = os.path.relpath(absolute_path, workspace_path).replace('\\', '/')
            if relative_path.startswith('.config/'):
                continue
            yield absolute_path, relative_path


def _workspace_listing(workspace_path):
    files = []
    for absolute_path, relative_path in _iter_workspace_files(workspace_path):
        stat_result = os.stat(absolute_path)
        files.append({
            "path": relative_path,
            "size": stat_result.st_size,
            "modified_at": stat_result.st_mtime,
        })
    files.sort(key=lambda item: item["path"])
    return files


def _safe_relative_file_path(raw_path):
    relative_path = str(raw_path or '').strip().replace('\\', '/')
    if not relative_path or relative_path.startswith('/') or relative_path.startswith('../') or '/../' in f'/{relative_path}':
        return None
    normalized = os.path.normpath(relative_path).replace('\\', '/')
    if normalized in {'.', ''} or normalized.startswith('../') or normalized.startswith('.config/'):
        return None
    return normalized

@generator_bp.route('/<project_id>', methods=['POST'])
@login_required
@csrf_protect
def run_generator(project_id):
    """
    Triggers the generation engine for a specific project.
    Reads from .config/build_config.json and outputs the codebase.
    """
    user_id = session.get('user_id')
    with db_session_scope() as db:
        # 1. Validate Project Ownership
        project = _get_owned_project(db, user_id, project_id)
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        project_db_id = project.id
        project_framework_choice = project.framework_choice
        workspace_path = project.code_base_dir

        # 2. Check if the build_config.json exists
        if not workspace_path or not os.path.exists(workspace_path):
            return error_response("Physical workspace missing on server", status=500, code='workspace_missing')

        config_path = os.path.join(workspace_path, '.config', 'build_config.json')
        if not os.path.exists(config_path):
            return error_response(
                "No build configuration found. Please save the canvas first.",
                status=400,
                code='missing_build_config',
            )

        canvas = db.query(Architecture).filter(Architecture.project_id == project_id).first()
        if canvas:
            validation = validation_service.validate_project_architecture(
                project,
                canvas.nodes_data or [],
                canvas.edges_data or [],
            )
            if not validation.get('is_valid'):
                return error_response(
                    "Architecture validation failed",
                    status=400,
                    code='architecture_validation_failed',
                    details="Resolve validation errors before generation.",
                    data={"validation": validation},
                )

        # 3. Execute the Generator Pipeline
        try:
            if project_framework_choice in {'flask', 'fastapi'}:
                orchestrator = PythonMvpOrchestrator(workspace_path)
                result = orchestrator.run()
            else:
                raise NotImplementedError(f"Framework '{project_framework_choice}' generator not yet implemented.")

            # 4. Log the Success
            log_entry = GenerationLog(
                project_id=project_db_id,
                status="success"
            )
            db.add(log_entry)
            db.commit()

            return success_response(data={
                "details": result,
                "project_id": project_db_id,
            }, message="Project generated successfully", status=200)

        except Exception as e:
            error_log = GenerationLog(
                project_id=project_db_id,
                status="failed",
                error_message=str(e)
            )
            db.add(error_log)
            db.commit()

            return error_response(
                "Code generation failed",
                status=500,
                code='generation_failed',
                details=str(e),
            )


@generator_bp.route('/history/<project_id>', methods=['GET'])
@login_required
def generation_history(project_id):
    """
    Returns generation log history for a single project.
    """
    user_id = session.get('user_id')
    with db_session_scope() as db:
        project = _get_owned_project(db, user_id, project_id)
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        logs = (
            db.query(GenerationLog)
            .filter(GenerationLog.project_id == project_id)
            .order_by(GenerationLog.created_at.desc())
            .all()
        )

        return success_response(data={
            "project_id": project_id,
            "count": len(logs),
            "logs": [_serialize_log(log) for log in logs],
        }, status=200)


@generator_bp.route('/files/<project_id>', methods=['GET'])
@login_required
def generation_files(project_id):
    user_id = session.get('user_id')
    with db_session_scope() as db:
        project = _get_owned_project(db, user_id, project_id)
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        workspace_path = project.code_base_dir
        if not workspace_path or not os.path.exists(workspace_path):
            return error_response("Physical workspace missing on server", status=500, code='workspace_missing')

        return success_response(data={
            "project_id": project_id,
            "files": _workspace_listing(workspace_path),
        }, status=200)


@generator_bp.route('/file/<project_id>', methods=['GET'])
@login_required
def generation_file_content(project_id):
    relative_path = _safe_relative_file_path(request.args.get('path'))
    if not relative_path:
        return error_response("A valid relative file path is required.", status=400, code='invalid_file_path')

    user_id = session.get('user_id')
    with db_session_scope() as db:
        project = _get_owned_project(db, user_id, project_id)
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        workspace_path = project.code_base_dir
        if not workspace_path or not os.path.exists(workspace_path):
            return error_response("Physical workspace missing on server", status=500, code='workspace_missing')

        target_path = os.path.normpath(os.path.join(workspace_path, relative_path))
        if not target_path.startswith(os.path.normpath(workspace_path)) or not os.path.isfile(target_path):
            return error_response("Requested file was not found.", status=404, code='file_not_found')

        try:
            with open(target_path, 'r', encoding='utf-8') as file_obj:
                content = file_obj.read()
        except UnicodeDecodeError:
            return error_response("Requested file is not a UTF-8 text file.", status=400, code='non_text_file')

        return success_response(data={
            "project_id": project_id,
            "path": relative_path,
            "content": content,
        }, status=200)


@generator_bp.route('/download/<project_id>', methods=['GET'])
@login_required
def generation_download(project_id):
    user_id = session.get('user_id')
    with db_session_scope() as db:
        project = _get_owned_project(db, user_id, project_id)
        if not project:
            return error_response("Project not found or unauthorized", status=404, code='project_not_found')

        workspace_path = project.code_base_dir
        if not workspace_path or not os.path.exists(workspace_path):
            return error_response("Physical workspace missing on server", status=500, code='workspace_missing')

        memory_file = io.BytesIO()
        with zipfile.ZipFile(memory_file, mode='w', compression=zipfile.ZIP_DEFLATED) as archive:
            for absolute_path, relative_path in _iter_workspace_files(workspace_path):
                archive.write(absolute_path, arcname=relative_path)

        memory_file.seek(0)
        download_name = f"{project.name.replace(' ', '_') or 'generated_project'}.zip"
        return send_file(
            memory_file,
            as_attachment=True,
            download_name=download_name,
            mimetype='application/zip',
        )
