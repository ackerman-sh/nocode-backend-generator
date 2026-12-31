import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';

import Canvas from '../Canvas';
import { successResponse } from './apiTestUtils';


const { mockNavigate, apiMock } = vi.hoisted(() => ({
  mockNavigate: vi.fn(),
  apiMock: {
    defaults: {
      baseURL: 'http://localhost:5000/api',
    },
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}));


vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useParams: () => ({ projectId: 'project-1' }),
  };
});


vi.mock('@xyflow/react', () => ({
  ReactFlow: ({ children, nodes = [], onNodeClick }) => (
    <div data-testid="reactflow">
      {nodes.map((node) => (
        <button key={node.id} type="button" onClick={() => onNodeClick?.({}, node)}>
          {node.data?.label || node.id}
        </button>
      ))}
      {children}
    </div>
  ),
  Controls: () => <div data-testid="flow-controls" />,
  Background: () => <div data-testid="flow-background" />,
  MiniMap: () => <div data-testid="flow-minimap" />,
  Handle: () => <div data-testid="flow-handle" />,
  Position: {
    Left: 'left',
    Right: 'right',
  },
  applyNodeChanges: (_changes, nodes) => nodes,
  applyEdgeChanges: (_changes, edges) => edges,
  addEdge: (edge, edges) => [...edges, edge],
}));

vi.mock('react-resizable-panels', () => ({
  Group: ({ children }) => <div data-testid="panel-group">{children}</div>,
  Panel: ({ children }) => <div data-testid="panel">{children}</div>,
  Separator: () => <div data-testid="panel-separator" />,
}));

vi.mock('@monaco-editor/react', () => ({
  default: ({ value = '' }) => <div data-testid="monaco-editor">{value}</div>,
  DiffEditor: ({ modified = '' }) => <div data-testid="monaco-diff-editor">{modified}</div>,
}));


vi.mock('../api', () => ({
  default: apiMock,
  getResponseData: (response) => response?.data?.data ?? {},
  getErrorData: (error) => error?.response?.data?.data ?? null,
  getErrorMessage: (error, fallback = 'Request failed') =>
    error?.response?.data?.error?.message || error?.message || fallback,
  getErrorDetails: (error) => error?.response?.data?.error?.details,
}));


const architecturePayload = {
  project_id: 'project-1',
  nodes: [
    {
      id: 'base-app',
      position: { x: 250, y: 50 },
      data: {
        label: 'Application Core',
        node_type: 'app',
        config: {
          project_goal: 'Generate a Python MVP backend from architecture.',
          domain: 'saas',
          audience: 'judges',
          product_pitch: 'Visual architecture turns into backend code.',
        },
      },
    },
    {
      id: 'runtime-delivery',
      position: { x: 100, y: 200 },
      data: {
        label: 'Runtime & Delivery',
        node_type: 'server',
        config: {
          runtime: 'gunicorn',
          host: '0.0.0.0',
          port: 5000,
          deployment_target: 'docker',
          workers: 2,
          observability: 'structured-logs',
        },
      },
    },
    {
      id: 'endpoint-main',
      position: { x: 500, y: 220 },
      data: {
        label: 'List Projects',
        node_type: 'endpoint',
        config: {
          name: 'List Projects',
          method: 'GET',
          path: '/projects',
          description: 'Return project data.',
          auth_required: true,
          request_body: '',
          response_body: '{"items":[]}',
          tags: 'projects',
        },
      },
    },
  ],
  edges: [],
};


const catalogPayload = {
  framework_profile: {
    display_name: 'Python Flask',
    summary: 'Flask backend MVP with app-factory structure.',
    entrypoint: 'app.py',
    architecture_rules: ['Use a Flask app factory.'],
  },
  architecture_options: {
    auth_strategies: [{ value: 'jwt-and-session', label: 'JWT + Session' }],
  },
  default_canvas: architecturePayload,
  node_templates: [
    {
      template_key: 'app_core',
      node_type: 'app',
      label: 'Application Core',
      description: 'Application bootstrap and product story.',
      category: 'foundation',
      accent: '#2563eb',
      multiple: false,
      default_config: {
        project_goal: '',
        domain: '',
        audience: '',
        product_pitch: '',
      },
      config_schema: {
        properties: {
          project_goal: { type: 'string', label: 'Project Goal', multiline: true },
          domain: { type: 'string', label: 'Domain' },
          audience: { type: 'string', label: 'Audience' },
          product_pitch: { type: 'string', label: 'Pitch Narrative', multiline: true },
        },
      },
    },
    {
      template_key: 'runtime_delivery',
      node_type: 'server',
      label: 'Runtime & Delivery',
      description: 'Server runtime and deployment.',
      category: 'foundation',
      accent: '#0f766e',
      multiple: false,
      default_config: {
        runtime: 'gunicorn',
        host: '0.0.0.0',
        port: 5000,
        deployment_target: 'docker',
        workers: 2,
      },
      config_schema: {
        properties: {
          runtime: { type: 'string', label: 'Runtime', options: ['gunicorn'] },
          host: { type: 'string', label: 'Host' },
          port: { type: 'integer', label: 'Port' },
          deployment_target: { type: 'string', label: 'Deployment', options: ['docker'] },
          workers: { type: 'integer', label: 'Workers' },
        },
      },
    },
    {
      template_key: 'api_endpoint',
      node_type: 'endpoint',
      label: 'Product Endpoint',
      description: 'Business API endpoint.',
      category: 'api',
      accent: '#7c3aed',
      multiple: true,
      default_config: {
        name: '',
        method: 'GET',
        path: '/projects',
        description: '',
        auth_required: true,
        request_body: '',
        response_body: '',
        tags: '',
      },
      config_schema: {
        properties: {
          name: { type: 'string', label: 'Endpoint Name' },
          method: { type: 'string', label: 'Method', options: ['GET', 'POST'] },
          path: { type: 'string', label: 'Path' },
          description: { type: 'string', label: 'Description', multiline: true },
          auth_required: { type: 'boolean', label: 'Requires Auth' },
          request_body: { type: 'string', label: 'Request Example', multiline: true },
          response_body: { type: 'string', label: 'Response Example', multiline: true },
          tags: { type: 'string', label: 'Tags' },
        },
      },
    },
  ],
  modules: [
    {
      module_key: 'python.flask.api.blueprint_structure',
      module_name: 'blueprint_structure',
      category: 'api',
      description: 'Blueprint skeleton',
      config_schema: { properties: {} },
      dependencies: [],
    },
  ],
};


describe('Canvas page', () => {
  it('loads the project context, saves the architecture, and runs generation', async () => {
    apiMock.get.mockImplementation((url, config) => {
      if (url === '/architecture/project-1') {
        return Promise.resolve(successResponse(architecturePayload));
      }
      if (url === '/architecture/catalog/project-1') {
        return Promise.resolve(successResponse({ catalog: catalogPayload }));
      }
      if (url === '/generate/history/project-1') {
        return Promise.resolve(successResponse({ count: 0, logs: [] }));
      }
      if (url === '/generate/files/project-1') {
        return Promise.resolve(successResponse({
          files: [
            {
              path: 'app.py',
              size: 196,
              modified_at: 1712188801,
            },
            {
              path: 'README.md',
              size: 128,
              modified_at: 1712188800,
            },
          ],
        }));
      }
      if (url === '/generate/file/project-1') {
        const requestedPath = config?.params?.path;
        return Promise.resolve(successResponse({
          path: requestedPath || 'app.py',
          content: requestedPath === 'README.md' ? '# Generated Project\n' : 'from app import create_app\n',
        }));
      }
      throw new Error(`Unhandled canvas GET call: ${url}`);
    });

    apiMock.post.mockImplementation((url) => {
      if (url === '/projects/details') {
        return Promise.resolve(successResponse({
          project: {
            id: 'project-1',
            name: 'Canvas API',
            env_vars: { DEBUG: 'true' },
            description: 'Generated from tests',
          },
        }));
      }
      if (url === '/architecture/validate') {
        return Promise.resolve(successResponse({
          is_valid: true,
          summary: { errors: 0, warnings: 0, nodes: 3, edges: 0, modules: 3 },
          issues: [],
        }));
      }
      if (url === '/architecture/save') {
        return Promise.resolve(successResponse({
          updated_at: '2026-04-04T00:00:00Z',
          modules_selected: 3,
          validation: {
            is_valid: true,
            summary: { errors: 0, warnings: 0, nodes: 3, edges: 0, modules: 3 },
            issues: [],
          },
        }, { message: 'Architecture saved successfully' }));
      }
      if (url === '/generate/project-1') {
        return Promise.resolve(successResponse({
          project_id: 'project-1',
          details: {
            status: 'prepared',
            gemini_enabled: false,
            auto_generated: false,
            scaffold_files: [
              { path: 'README.md' },
              { path: 'app.py' },
            ],
            ai_generated_files: [],
            generated_files: [
              { path: 'README.md' },
              { path: 'app.py' },
            ],
            artifacts: ['requirements.txt', '.config/generation_manifest.json'],
          },
        }));
      }
      throw new Error(`Unhandled canvas POST call: ${url}`);
    });

    apiMock.patch.mockResolvedValue(successResponse({}));

    render(<Canvas />);

    expect(await screen.findByText('Architecture studio loaded.')).toBeInTheDocument();
    expect(screen.getAllByText('Canvas API').length).toBeGreaterThan(0);
    expect(screen.getByText(/architecture validation passed/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /save blueprint/i }));

    await waitFor(() => {
      expect(apiMock.post).toHaveBeenCalledWith('/architecture/save', expect.objectContaining({
        project_id: 'project-1',
      }));
    });

    fireEvent.click(screen.getByRole('button', { name: /generate backend/i }));

    await waitFor(() => {
      expect(apiMock.post).toHaveBeenCalledWith('/generate/project-1');
    });
    expect(
      await screen.findByText(/generated 2 backend scaffold files and export docs\./i)
    ).toBeInTheDocument();
  }, 15000);
});
