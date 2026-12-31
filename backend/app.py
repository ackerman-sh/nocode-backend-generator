import logging
import os
from flask import Flask, session
from cachelib.file import FileSystemCache
from flask_session import Session
from flask_cors import CORS

from config.settings import active_config
from config.db_config import configure_database, init_db
from routes import register_routes
from services.response_service import success_response


def create_app(config_overrides=None):
    app = Flask(__name__)

    app.config.from_object(active_config)
    if config_overrides:
        app.config.update(config_overrides)

    configure_database(app.config['DATABASE_URL'])

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": app.config['FRONTEND_ORIGINS'],
                "supports_credentials": True,
            }
        },
    )

    app.config.setdefault('PROJECTS_ROOT', active_config.PROJECTS_ROOT)
    app.config.setdefault('STUBS_ROOT', active_config.STUBS_ROOT)

    for directory in (
        app.config['SESSION_FILE_DIR'],
        app.config['PROJECTS_ROOT'],
        app.config['STUBS_ROOT'],
    ):
        if directory:
            os.makedirs(directory, exist_ok=True)

    if app.config.get('SESSION_TYPE') == 'cachelib':
        app.config['SESSION_CACHELIB'] = FileSystemCache(
            cache_dir=app.config['SESSION_FILE_DIR'],
            threshold=app.config.get('SESSION_FILE_THRESHOLD', 500),
            mode=app.config.get('SESSION_FILE_MODE', 0o600),
        )

    Session(app)
    logging.basicConfig(level=logging.INFO)

    with app.app_context():
        try:
            init_db(app)
        except Exception as e:
            app.logger.error(f"Failed to initialize database: {e}")

    register_routes(app)

    @app.route('/health', methods=['GET'])
    def health_check():
        session['visits'] = session.get('visits', 0) + 1
        return success_response(data={
            "status": "online",
            "environment": app.config.get('ENV'),
            "visits": session['visits']
        }, message="Engine is running. DB is mapped. Config loaded cleanly.", status=200)

    return app

if __name__ == '__main__':
    app = create_app()
    is_debug = app.config.get('DEBUG', False)
    app.run(host='0.0.0.0', port=5000, debug=is_debug)
