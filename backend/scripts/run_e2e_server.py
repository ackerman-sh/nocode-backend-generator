import os
import shutil
import sys


BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app import create_app


E2E_ROOT = '/tmp/nocode_backend_engine_e2e'
DATABASE_PATH = os.path.join(E2E_ROOT, 'e2e.db')
PROJECTS_ROOT = os.path.join(E2E_ROOT, 'Projects')
SESSION_ROOT = os.path.join(E2E_ROOT, 'sessions')


def prepare_directories():
    if os.path.exists(E2E_ROOT):
        shutil.rmtree(E2E_ROOT, ignore_errors=True)

    os.makedirs(PROJECTS_ROOT, exist_ok=True)
    os.makedirs(SESSION_ROOT, exist_ok=True)


def main():
    prepare_directories()

    app = create_app({
        'TESTING': False,
        'DATABASE_URL': f'sqlite:///{DATABASE_PATH}',
        'PROJECTS_ROOT': PROJECTS_ROOT,
        'SESSION_FILE_DIR': SESSION_ROOT,
        'FRONTEND_ORIGINS': ['http://127.0.0.1:4173'],
        'GEMINI_API_KEY': '',
        'GEMINI_AUTO_GENERATE': False,
    })
    app.run(host='127.0.0.1', port=5001, debug=False, use_reloader=False)


if __name__ == '__main__':
    main()
