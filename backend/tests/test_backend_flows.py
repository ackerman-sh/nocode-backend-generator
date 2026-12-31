import json
import os
import shutil
import sys
import tempfile
import unittest


BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app import create_app
from config import db_config, settings
from models.base import Base


class BackendFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.temp_dir.name, 'test.db')
        cls.projects_root = os.path.join(cls.temp_dir.name, 'Projects')
        cls.session_root = os.path.join(cls.temp_dir.name, 'sessions')
        os.makedirs(cls.projects_root, exist_ok=True)
        os.makedirs(cls.session_root, exist_ok=True)

        settings.active_config.GEMINI_API_KEY = ''
        settings.active_config.GEMINI_AUTO_GENERATE = False

        cls.app = create_app({
            'TESTING': True,
            'DATABASE_URL': f"sqlite:///{cls.db_path}",
            'PROJECTS_ROOT': cls.projects_root,
            'SESSION_FILE_DIR': cls.session_root,
            'FRONTEND_ORIGINS': ['http://localhost:5173'],
        })

    @classmethod
    def tearDownClass(cls):
        db_config.SessionLocal.remove()
        db_config.engine.dispose()
        cls.temp_dir.cleanup()

    def setUp(self):
        self._reset_directory(self.projects_root)
        self._reset_directory(self.session_root)
        Base.metadata.drop_all(bind=db_config.engine)
        Base.metadata.create_all(bind=db_config.engine)
        self.client = self.app.test_client()

    def _reset_directory(self, directory):
        os.makedirs(directory, exist_ok=True)
        for entry in os.listdir(directory):
            path = os.path.join(directory, entry)
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)

    def _json(self, response):
        return json.loads(response.get_data(as_text=True))

    def _data(self, response):
        return self._json(response)['data']

    def _error(self, response):
        return self._json(response)['error']

    def _get_initial_token(self):
        response = self.client.get('/api/auth/get_token')
        self.assertEqual(response.status_code, 200)
        return self._data(response)['csrf_token']

    def _register_and_login(self):
        register_token = self._get_initial_token()
        register_response = self.client.post(
            '/api/auth/register',
            json={
                'username': 'tester',
                'email': 'tester@example.com',
                'password': 'password123',
            },
            headers={'X-CSRF-Token': register_token},
        )
        self.assertEqual(register_response.status_code, 201, register_response.get_data(as_text=True))

        login_token = self._get_initial_token()
        login_response = self.client.post(
            '/api/auth/login',
            json={
                'username': 'tester',
                'password': 'password123',
            },
            headers={'X-CSRF-Token': login_token},
        )
        self.assertEqual(login_response.status_code, 200, login_response.get_data(as_text=True))
        body = self._data(login_response)
        return body['csrf_token'], body['user']['id']

    def test_full_project_lifecycle_generation_history_and_purge(self):
        csrf_token, user_id = self._register_and_login()

        create_response = self.client.post(
            '/api/projects/create',
            json={
                'name': 'Alpha API',
                'framework_language': 'python',
                'framework_choice': 'flask',
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(create_response.status_code, 201, create_response.get_data(as_text=True))
        project_id = self._data(create_response)['project_id']

        list_response = self.client.post('/api/projects/list', json={})
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(self._data(list_response)['count'], 1)

        details_response = self.client.post('/api/projects/details', json={'project_id': project_id})
        self.assertEqual(details_response.status_code, 200)
        self.assertEqual(self._data(details_response)['project']['framework'], 'flask')

        architecture_response = self.client.get(f'/api/architecture/{project_id}')
        self.assertEqual(architecture_response.status_code, 200)
        architecture = self._data(architecture_response)
        self.assertGreaterEqual(len(architecture['nodes']), 1)
        self.assertGreaterEqual(len(architecture['edges']), 1)

        validate_response = self.client.post(
            '/api/architecture/validate',
            json={
                'project_id': project_id,
                'nodes': architecture['nodes'],
                'edges': architecture['edges'],
            },
        )
        self.assertEqual(validate_response.status_code, 200)
        self.assertTrue(self._data(validate_response)['is_valid'], validate_response.get_data(as_text=True))

        save_response = self.client.post(
            '/api/architecture/save',
            json={
                'project_id': project_id,
                'nodes': architecture['nodes'],
                'edges': architecture['edges'],
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(save_response.status_code, 200)
        self.assertTrue(self._data(save_response)['validation']['is_valid'])

        workspace_path = os.path.join(self.projects_root, user_id, project_id)
        build_config_path = os.path.join(workspace_path, '.config', 'build_config.json')
        self.assertTrue(os.path.exists(build_config_path))

        generate_response = self.client.post(
            f'/api/generate/{project_id}',
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(generate_response.status_code, 200, generate_response.get_data(as_text=True))
        generation_details = self._data(generate_response)['details']
        self.assertEqual(generation_details['status'], 'prepared')
        self.assertTrue(os.path.exists(os.path.join(workspace_path, 'requirements.txt')))
        self.assertTrue(os.path.exists(os.path.join(workspace_path, '.config', 'generation_manifest.json')))

        history_response = self.client.get(f'/api/generate/history/{project_id}')
        self.assertEqual(history_response.status_code, 200)
        self.assertEqual(self._data(history_response)['count'], 1)
        self.assertEqual(self._data(history_response)['logs'][0]['status'], 'success')

        trash_response = self.client.post(
            '/api/projects/trash',
            json={'project_id': project_id},
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(trash_response.status_code, 200)

        trash_list_response = self.client.post('/api/projects/trash/list', json={})
        self.assertEqual(trash_list_response.status_code, 200)
        self.assertEqual(self._data(trash_list_response)['count'], 1)

        restore_response = self.client.post(
            '/api/projects/restore',
            json={'project_id': project_id},
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(restore_response.status_code, 200)

        second_trash_response = self.client.post(
            '/api/projects/trash',
            json={'project_id': project_id},
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(second_trash_response.status_code, 200)

        purge_response = self.client.delete(
            f'/api/projects/purge/{project_id}',
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(purge_response.status_code, 200)
        self.assertFalse(os.path.exists(workspace_path))

        final_list_response = self.client.post('/api/projects/list', json={})
        self.assertEqual(final_list_response.status_code, 200)
        self.assertEqual(self._data(final_list_response)['count'], 0)

    def test_invalid_architecture_is_reported_and_generation_is_blocked(self):
        csrf_token, _user_id = self._register_and_login()

        create_response = self.client.post(
            '/api/projects/create',
            json={
                'name': 'Broken API',
                'framework_language': 'python',
                'framework_choice': 'flask',
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(create_response.status_code, 201)
        project_id = self._data(create_response)['project_id']

        invalid_nodes = []
        invalid_edges = []

        save_response = self.client.post(
            '/api/architecture/save',
            json={
                'project_id': project_id,
                'nodes': invalid_nodes,
                'edges': invalid_edges,
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(save_response.status_code, 200)
        self.assertFalse(self._data(save_response)['validation']['is_valid'])

        validate_response = self.client.post(
            '/api/architecture/validate',
            json={
                'project_id': project_id,
                'nodes': invalid_nodes,
                'edges': invalid_edges,
            },
        )
        self.assertEqual(validate_response.status_code, 200)
        self.assertFalse(self._data(validate_response)['is_valid'])
        self.assertGreaterEqual(self._data(validate_response)['summary']['errors'], 1)

        generate_response = self.client.post(
            f'/api/generate/{project_id}',
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(generate_response.status_code, 400)
        self.assertEqual(self._error(generate_response)['message'], 'Architecture validation failed')

    def test_request_validation_rejects_malformed_payloads(self):
        csrf_token, _user_id = self._register_and_login()

        bad_project_response = self.client.post(
            '/api/projects/create',
            json={
                'name': '   ',
                'framework_language': 'python',
                'framework_choice': 'flask',
                'unexpected': True,
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(bad_project_response.status_code, 400)
        self.assertEqual(self._error(bad_project_response)['message'], 'Invalid request payload')

        valid_project_response = self.client.post(
            '/api/projects/create',
            json={
                'name': 'Validated API',
                'framework_language': 'python',
                'framework_choice': 'fastapi',
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(valid_project_response.status_code, 201)
        project_id = self._data(valid_project_response)['project_id']

        bad_config_response = self.client.patch(
            f'/api/projects/{project_id}/config',
            json={
                'description': 'ok',
                'environment_vars': ['not', 'an', 'object'],
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(bad_config_response.status_code, 400)

        bad_architecture_response = self.client.post(
            '/api/architecture/save',
            json={
                'project_id': project_id,
                'nodes': 'bad',
                'edges': [],
            },
            headers={'X-CSRF-Token': csrf_token},
        )
        self.assertEqual(bad_architecture_response.status_code, 400)


if __name__ == '__main__':
    unittest.main()
