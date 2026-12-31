# routes/__init__.py

from .auth_routes import auth_bp
from .project_routes import project_bp
from .architecture_routes import architecture_bp
from .generator_routes import generator_bp
from .internal_routes import internal_bp

def register_routes(app):
    """
    Register all Flask blueprints here to keep app.py clean.
    """
    app.register_blueprint(auth_bp)
    app.register_blueprint(project_bp)
    app.register_blueprint(architecture_bp)
    app.register_blueprint(generator_bp)
    app.register_blueprint(internal_bp)
