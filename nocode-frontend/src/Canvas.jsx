import React, {
  startTransition,
  useCallback,
  useDeferredValue,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ReactFlow,
  Background,
  MiniMap,
  Handle,
  Position,
  applyNodeChanges,
  applyEdgeChanges,
  addEdge,
} from '@xyflow/react';
import { Group as PanelGroup, Panel, Separator as PanelResizeHandle } from 'react-resizable-panels';
import {
  AlertCircle,
  ArrowLeft,
  Boxes,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Database,
  Download,
  ExternalLink,
  FolderOpen,
  Gauge,
  HardDriveUpload,
  Layers3,
  MonitorSmartphone,
  PackageCheck,
  Play,
  Plus,
  Route,
  Save,
  ServerCog,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wand2,
} from 'lucide-react';
import '@xyflow/react/dist/style.css';

import './Canvas.css';
import api, { getErrorData, getErrorDetails, getErrorMessage, getResponseData } from './api';
import CanvasToolbar from './components/workbench/CanvasToolbar';
import CodeViewer from './components/workbench/CodeViewer';
import ExplorerTree from './components/workbench/ExplorerTree';
import ProblemsPanel from './components/workbench/ProblemsPanel';
import RunDrawer from './components/workbench/RunDrawer';
import useHistoryState from './hooks/useHistoryState';
import useWorkbenchLayout from './hooks/useWorkbenchLayout';
import {
  buildArchitectureTree,
  buildFileTree,
  buildResolvedModuleTree,
  buildSearchResults,
  buildTemplateTree,
  formatFileSize,
  isJsonFile,
  isMarkdownFile,
} from './utils/workspace';


const EMPTY_CATALOG = {
  framework_profile: null,
  modules: [],
  node_templates: [],
  architecture_options: {},
  default_canvas: { nodes: [], edges: [] },
};

const EMPTY_RESOLVED = {
  module_descriptors: [],
  module_families: [],
  summary: {
    modules: 0,
    families: 0,
    nodes_covered: 0,
    target_files: 0,
    requirements: 0,
    env_vars: 0,
  },
  requirement_names: [],
  env_var_keys: [],
};

const NODE_ICON_MAP = {
  app: Layers3,
  server: ServerCog,
  database: Database,
  auth: ShieldCheck,
  endpoint: Route,
  frontend: MonitorSmartphone,
  integration: Sparkles,
  cache: Gauge,
  storage: HardDriveUpload,
  export: PackageCheck,
};

const STATUS_ICONS = {
  success: CheckCircle2,
  warning: AlertCircle,
  error: AlertCircle,
  info: Wand2,
};

const NODE_ORDER = {
  app: 0,
  server: 1,
  database: 2,
  auth: 3,
  endpoint: 4,
  frontend: 5,
  integration: 6,
  storage: 7,
  cache: 8,
  export: 9,
};

const CONNECTION_RULES = {
  app: {
    inputs: ['server', 'database', 'auth', 'cache', 'storage'],
    outputs: ['endpoint', 'frontend', 'integration', 'export'],
  },
  server: {
    inputs: [],
    outputs: ['app'],
  },
  database: {
    inputs: [],
    outputs: ['app'],
  },
  auth: {
    inputs: [],
    outputs: ['app', 'endpoint'],
  },
  endpoint: {
    inputs: ['app', 'auth', 'storage', 'cache'],
    outputs: ['frontend', 'integration', 'export'],
  },
  frontend: {
    inputs: ['app', 'endpoint', 'integration'],
    outputs: ['export'],
  },
  integration: {
    inputs: ['app', 'endpoint'],
    outputs: ['frontend', 'export'],
  },
  storage: {
    inputs: [],
    outputs: ['app', 'endpoint'],
  },
  cache: {
    inputs: [],
    outputs: ['app', 'endpoint'],
  },
  export: {
    inputs: ['app', 'endpoint', 'frontend', 'integration'],
    outputs: [],
  },
};

function summarizeNode(nodeData) {
  const config = nodeData?.config || {};
  switch (nodeData?.node_type) {
    case 'server':
      return [`${config.runtime || 'runtime'} on ${config.port || 'port'}`, config.deployment_target || 'deployment'];
    case 'database':
      return [config.provider || 'database', config.database_name || 'app'];
    case 'auth':
      return [config.strategy || 'public', config.guard_level || 'guard'];
    case 'endpoint':
      return [`${config.method || 'GET'} ${config.path || '/path'}`, config.description || 'Endpoint'];
    case 'frontend':
      return [config.frontend_framework || 'frontend', config.surface_name || 'surface'];
    case 'integration':
      return [config.provider || 'integration', config.trigger || 'manual'];
    case 'storage':
      return [config.storage_mode || 'storage', config.upload_dir || 'uploads'];
    case 'cache':
      return [config.provider || 'cache', `${config.ttl_seconds || 0}s ttl`];
    case 'export':
      return [config.package_format || 'zip', 'delivery'];
    default:
      return [config.domain || 'architecture', config.project_goal || nodeData?.description || ''];
  }
}

function ArchitectureNode({ data, selected }) {
  const Icon = NODE_ICON_MAP[data?.node_type] || Boxes;
  const issueCounts = data?.issueCounts || { errors: 0, warnings: 0 };
  const summary = summarizeNode(data);

  return (
    <div
      className={`flow-node flow-node--dark ${selected ? 'flow-node--selected' : ''}`}
      style={{ '--node-accent': data?.accent || '#4da3ff' }}
    >
      <Handle type="target" position={Position.Left} style={{ background: data?.accent || '#4da3ff' }} />
      <div className="flow-node__bar" />
      <div className="flow-node__body">
        <div className="flow-node__header">
          <div>
            <div className="flow-node__type">{data?.node_type || 'node'}</div>
            <div className="flow-node__title">{data?.label || 'Untitled Node'}</div>
          </div>
          <Icon size={18} color={data?.accent || '#4da3ff'} />
        </div>

        <div className="flow-node__copy">{data?.description || 'Configure this block in the inspector.'}</div>

        <div className="flow-node__meta">
          {summary.filter(Boolean).map((line) => (
            <span key={line}>{line}</span>
          ))}
          {(issueCounts.errors > 0 || issueCounts.warnings > 0) && (
            <span className="flow-node__issue-count">
              {issueCounts.errors > 0 ? `${issueCounts.errors} error(s)` : `${issueCounts.warnings} warning(s)`}
            </span>
          )}
        </div>
      </div>
      <Handle type="source" position={Position.Right} style={{ background: data?.accent || '#4da3ff' }} />
    </div>
  );
}

const nodeTypes = {
  architecture: ArchitectureNode,
};

function normalizeFieldValue(rawValue, fieldSpec) {
  const fieldType = fieldSpec?.type || 'string';
  if (fieldType === 'integer') {
    return rawValue === '' ? '' : parseInt(rawValue, 10);
  }
  if (fieldType === 'boolean') {
    return Boolean(rawValue);
  }
  return rawValue;
}

function toneClassName(tone) {
  return `status-banner status-banner--${tone || 'info'}`;
}

function buildNodeId(template, nodeCount) {
  return `${template.node_type}-${Date.now()}-${nodeCount}`;
}

function countNodeTypes(nodes) {
  const counts = {};
  for (const node of nodes) {
    const nodeType = node?.data?.node_type || 'unknown';
    counts[nodeType] = (counts[nodeType] || 0) + 1;
  }
  return counts;
}

function connectionGuidance(nodeType) {
  const rule = CONNECTION_RULES[nodeType] || { inputs: [], outputs: [] };
  return {
    inputs: rule.inputs,
    outputs: rule.outputs,
  };
}

function validateConnectionAgainstRules(connection, nodes, edges) {
  const sourceId = connection?.source;
  const targetId = connection?.target;
  if (!sourceId || !targetId) {
    return { valid: false, message: 'Both source and target are required for a connection.' };
  }
  if (sourceId === targetId) {
    return { valid: false, message: 'A node cannot connect to itself.' };
  }

  const sourceNode = (nodes || []).find((node) => node.id === sourceId);
  const targetNode = (nodes || []).find((node) => node.id === targetId);
  const sourceType = sourceNode?.data?.node_type || '';
  const targetType = targetNode?.data?.node_type || '';
  const sourceRule = CONNECTION_RULES[sourceType];
  const targetRule = CONNECTION_RULES[targetType];

  if (!sourceRule || !targetRule) {
    return { valid: true, message: '' };
  }
  if (!sourceRule.outputs.includes(targetType)) {
    return {
      valid: false,
      message: `${sourceNode?.data?.label || sourceType} should not connect to ${targetNode?.data?.label || targetType}.`,
    };
  }
  if (!targetRule.inputs.includes(sourceType)) {
    return {
      valid: false,
      message: `${targetNode?.data?.label || targetType} does not accept incoming links from ${sourceNode?.data?.label || sourceType}.`,
    };
  }
  const duplicate = (edges || []).some((edge) => edge.source === sourceId && edge.target === targetId);
  if (duplicate) {
    return { valid: false, message: 'This connection already exists on the canvas.' };
  }
  return { valid: true, message: '' };
}

function findPreferredGeneratedPath(files, explicitPath = '') {
  if (explicitPath) {
    return explicitPath;
  }

  const exactCodeFirst = [
    'app.py',
    'app/main.py',
    'app/api/routes.py',
    'app/services/generated_logic.py',
    'app/api/router.py',
  ];
  for (const path of exactCodeFirst) {
    if ((files || []).some((file) => file.path === path)) {
      return path;
    }
  }

  const firstPythonFile = (files || []).find((file) => file.path?.endsWith('.py'));
  if (firstPythonFile?.path) {
    return firstPythonFile.path;
  }

  const preferredOrder = ['START_HERE.md', 'RUN_PROFILE.json', 'README.md', 'demo.http'];
  for (const path of preferredOrder) {
    if ((files || []).some((file) => file.path === path)) {
      return path;
    }
  }
  return files?.[0]?.path || '';
}

function formatGenerationReason(reason) {
  if (!reason) {
    return '';
  }
  return String(reason).replace(/_/g, ' ');
}

function shortenMessage(message, limit = 180) {
  const normalized = String(message || '').replace(/\s+/g, ' ').trim();
  if (!normalized) {
    return '';
  }
  if (normalized.length <= limit) {
    return normalized;
  }
  return `${normalized.slice(0, limit - 1)}…`;
}

function buildAutoLayout(nodes) {
  const grouped = [...(nodes || [])].sort((left, right) => {
    const leftType = NODE_ORDER[left?.data?.node_type] ?? 99;
    const rightType = NODE_ORDER[right?.data?.node_type] ?? 99;
    if (leftType !== rightType) {
      return leftType - rightType;
    }
    return (left?.data?.label || '').localeCompare(right?.data?.label || '');
  });

  return grouped.map((node, index) => ({
    ...node,
    position: {
      x: 120 + ((index % 3) * 320),
      y: 80 + (Math.floor(index / 3) * 210),
    },
  }));
}

function isEditableTarget(target) {
  if (!target) {
    return false;
  }
  if (target.isContentEditable) {
    return true;
  }
  return ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName);
}

export default function Canvas() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const flowShellRef = useRef(null);
  const didHydrateRef = useRef(false);
  const searchInputRef = useRef(null);

  const [catalog, setCatalog] = useState(EMPTY_CATALOG);
  const [resolvedSummary, setResolvedSummary] = useState(EMPTY_RESOLVED);
  const [workspaceState, setWorkspaceState, history] = useHistoryState({
    nodes: [],
    edges: [],
    projectSettings: {
      name: '',
      description: '',
      envVarRows: [],
    },
  });
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [statusInfo, setStatusInfo] = useState({ tone: 'info', message: '' });
  const [generationDetails, setGenerationDetails] = useState(null);
  const [generationHistory, setGenerationHistory] = useState([]);
  const [workspaceFiles, setWorkspaceFiles] = useState([]);
  const [workspaceFileCache, setWorkspaceFileCache] = useState({});
  const [workspacePreviousVersions, setWorkspacePreviousVersions] = useState({});
  const [openPreviewTabs, setOpenPreviewTabs] = useState([]);
  const [selectedWorkspaceFilePath, setSelectedWorkspaceFilePath] = useState('');
  const [isLoadingWorkspaceFiles, setIsLoadingWorkspaceFiles] = useState(false);
  const [isLoadingWorkspaceFileContent, setIsLoadingWorkspaceFileContent] = useState(false);
  const [validationResult, setValidationResult] = useState(null);
  const [saveState, setSaveState] = useState('idle');
  const [lastSavedAt, setLastSavedAt] = useState(null);
  const [reactFlowInstance, setReactFlowInstance] = useState(null);
  const [gridVisible, setGridVisible] = useState(true);
  const [sidebarSearch, setSidebarSearch] = useState('');
  const [expandedTreeIds, setExpandedTreeIds] = useState(() => new Set([
    'group:app',
    'group:server',
    'group:database',
    'group:auth',
    'group:endpoint',
    'group:frontend',
    'group:integration',
    'group:export',
    'template-group:foundation',
    'template-group:api',
    'template-group:data',
    'template-group:security',
    'template-group:experience',
    'template-group:delivery',
    'module-family:skeleton',
    'module-family:server',
    'module-family:api',
    'module-family:data',
    'module-family:security',
    'module-family:frontend',
    'module-family:delivery',
  ]));
  const deferredSidebarSearch = useDeferredValue(sidebarSearch);
  const { canUndo, canRedo, undo, redo, replaceState } = history;
  const [layout, , layoutHelpers] = useWorkbenchLayout(`workbench:${projectId}`);
  const selectionStorageKey = `workbench-selection:${projectId}`;

  const { nodes, edges, projectSettings } = workspaceState;

  const setStatus = useCallback((tone, message) => {
    setStatusInfo({ tone, message });
  }, []);

  const markDirty = useCallback(() => {
    if (didHydrateRef.current) {
      setSaveState('dirty');
    }
  }, []);

  const readStoredSelection = useCallback(() => {
    if (typeof window === 'undefined') {
      return {};
    }
    try {
      return JSON.parse(window.localStorage.getItem(selectionStorageKey) || '{}');
    } catch (error) {
      return {};
    }
  }, [selectionStorageKey]);

  const commitWorkspace = useCallback((updater, options = {}) => {
    const { track = true, dirty = true } = options;
    setWorkspaceState((currentState) => updater(currentState), { track });
    if (dirty) {
      markDirty();
    }
  }, [markDirty, setWorkspaceState]);

  const findTemplate = useCallback((catalogData, templateKeyOrType) => {
    return (catalogData.node_templates || []).find(
      (template) => template.template_key === templateKeyOrType || template.node_type === templateKeyOrType
    ) || null;
  }, []);

  const decorateNode = useCallback((node, catalogData) => {
    const nodeData = node.data || {};
    const template = findTemplate(catalogData, nodeData.template_key || nodeData.node_type) || {};
    const defaultConfig = template.default_config || {};
    const accent = nodeData.accent || template.accent || '#4da3ff';

    return {
      ...node,
      type: 'architecture',
      draggable: true,
      selectable: true,
      data: {
        label: nodeData.label || template.label || 'Architecture Node',
        node_type: nodeData.node_type || template.node_type || 'app',
        category: nodeData.category || template.category || 'foundation',
        template_key: nodeData.template_key || template.template_key || '',
        accent,
        description: nodeData.description || template.description || '',
        config: {
          ...defaultConfig,
          ...(nodeData.config || {}),
        },
        issueCounts: nodeData.issueCounts || { errors: 0, warnings: 0 },
      },
    };
  }, [findTemplate]);

  const decorateNodes = useCallback((rawNodes, catalogData) => {
    return (rawNodes || []).map((node) => decorateNode(node, catalogData));
  }, [decorateNode]);

  const buildNodeFromTemplate = useCallback((templateKey, position) => {
    const template = findTemplate(catalog, templateKey);
    if (!template) {
      return null;
    }

    const nextIndex = nodes.filter((node) => node.data?.node_type === template.node_type).length + 1;
    const labelSuffix = template.multiple ? ` ${nextIndex}` : '';

    return {
      id: buildNodeId(template, nodes.length),
      position: position || {
        x: 160 + ((nodes.length % 3) * 260),
        y: 120 + (Math.floor(nodes.length / 3) * 170),
      },
      type: 'architecture',
      data: {
        label: `${template.label}${labelSuffix}`.trim(),
        node_type: template.node_type,
        category: template.category,
        template_key: template.template_key,
        accent: template.accent,
        description: template.description,
        config: { ...(template.default_config || {}) },
        issueCounts: { errors: 0, warnings: 0 },
      },
    };
  }, [catalog, findTemplate, nodes]);

  const validateArchitecture = useCallback(async (nextNodes, nextEdges) => {
    try {
      const response = await api.post('/architecture/validate', {
        project_id: projectId,
        nodes: nextNodes,
        edges: nextEdges,
      });
      const data = getResponseData(response);
      setValidationResult(data);
      return data;
    } catch (error) {
      setStatus('error', `Validation failed: ${getErrorMessage(error)}`);
      return null;
    }
  }, [projectId, setStatus]);

  const ensureOpenPreviewTab = useCallback((filePath) => {
    if (!filePath) {
      return;
    }
    setOpenPreviewTabs((currentTabs) => (
      currentTabs.includes(filePath) ? currentTabs : [...currentTabs, filePath]
    ));
    setSelectedWorkspaceFilePath(filePath);
  }, []);

  const loadGenerationHistory = useCallback(async () => {
    try {
      const response = await api.get(`/generate/history/${projectId}`);
      setGenerationHistory(getResponseData(response).logs || []);
    } catch (error) {
      if (error.response?.status === 404) {
        setGenerationHistory([]);
        return;
      }
      setStatus('error', `Failed to load generation history: ${getErrorMessage(error)}`);
    }
  }, [projectId, setStatus]);

  const loadWorkspaceFiles = useCallback(async (preferredPath = '') => {
    setIsLoadingWorkspaceFiles(true);
    try {
      const response = await api.get(`/generate/files/${projectId}`);
      const files = getResponseData(response).files || [];
      setWorkspaceFiles(files);

      const currentPaths = new Set(files.map((file) => file.path));
      setOpenPreviewTabs((currentTabs) => currentTabs.filter((path) => currentPaths.has(path)));

      const nextPath = findPreferredGeneratedPath(files, preferredPath || selectedWorkspaceFilePath);
      if (nextPath) {
        ensureOpenPreviewTab(nextPath);
      } else {
        setSelectedWorkspaceFilePath('');
      }
      return files;
    } catch (error) {
      setWorkspaceFiles([]);
      if (error.response?.status !== 404) {
        setStatus('error', `Failed to load generated files: ${getErrorMessage(error)}`);
      }
      return [];
    } finally {
      setIsLoadingWorkspaceFiles(false);
    }
  }, [ensureOpenPreviewTab, projectId, selectedWorkspaceFilePath, setStatus]);

  const loadWorkspaceFileContent = useCallback(async (filePath, options = {}) => {
    const { force = false, activate = true } = options;
    if (!filePath) {
      return '';
    }

    if (activate) {
      ensureOpenPreviewTab(filePath);
    }

    if (!force && workspaceFileCache[filePath]) {
      return workspaceFileCache[filePath];
    }

    setIsLoadingWorkspaceFileContent(true);
    try {
      const response = await api.get(`/generate/file/${projectId}`, {
        params: { path: filePath },
      });
      const data = getResponseData(response);
      const resolvedPath = data.path || filePath;
      const nextContent = data.content || '';

      setWorkspaceFileCache((currentCache) => {
        const previousContent = currentCache[resolvedPath];
        if (previousContent && previousContent !== nextContent) {
          setWorkspacePreviousVersions((currentVersions) => ({
            ...currentVersions,
            [resolvedPath]: previousContent,
          }));
        }
        return {
          ...currentCache,
          [resolvedPath]: nextContent,
        };
      });

      if (activate) {
        ensureOpenPreviewTab(resolvedPath);
      }
      return nextContent;
    } catch (error) {
      setStatus('error', `Failed to load file content: ${getErrorMessage(error)}`);
      return '';
    } finally {
      setIsLoadingWorkspaceFileContent(false);
    }
  }, [ensureOpenPreviewTab, projectId, setStatus, workspaceFileCache]);

  useEffect(() => {
    const loadProjectContext = async () => {
      try {
        const [architectureRes, catalogRes, projectRes] = await Promise.all([
          api.get(`/architecture/${projectId}`),
          api.get(`/architecture/catalog/${projectId}`),
          api.post('/projects/details', { project_id: projectId }),
        ]);

        const architectureData = getResponseData(architectureRes);
        const catalogPayload = getResponseData(catalogRes);
        const catalogData = catalogPayload.catalog || EMPTY_CATALOG;
        const resolvedData = catalogPayload.resolved || EMPTY_RESOLVED;
        const projectData = getResponseData(projectRes);
        const project = projectData.project || {};
        const envVarRows = Object.entries(project.env_vars || {}).map(([key, value]) => ({
          key,
          value: String(value ?? ''),
        }));

        const loadedNodes = architectureData.nodes?.length
          ? decorateNodes(architectureData.nodes, catalogData)
          : decorateNodes(catalogData.default_canvas?.nodes || [], catalogData);
        const loadedEdges = architectureData.edges?.length
          ? architectureData.edges
          : catalogData.default_canvas?.edges || [];
        const storedSelection = readStoredSelection();
        const initialNodeId = loadedNodes.some((node) => node.id === storedSelection.selectedNodeId)
          ? storedSelection.selectedNodeId
          : loadedNodes[0]?.id || null;
        const preferredWorkspacePath = storedSelection.selectedWorkspaceFilePath || '';

        setCatalog(catalogData);
        setResolvedSummary(resolvedData);
        replaceState({
          nodes: loadedNodes,
          edges: loadedEdges,
          projectSettings: {
            name: project.name || '',
            description: project.description || '',
            envVarRows,
          },
        });
        setSelectedNodeId(initialNodeId);
        didHydrateRef.current = true;
        setSaveState('saved');
        setStatus('success', 'Architecture studio loaded.');
        await validateArchitecture(loadedNodes, loadedEdges);
        await loadGenerationHistory();
        const files = await loadWorkspaceFiles(preferredWorkspacePath);
        const initialPreviewPath = findPreferredGeneratedPath(files, preferredWorkspacePath);
        if (initialPreviewPath) {
          ensureOpenPreviewTab(initialPreviewPath);
          await loadWorkspaceFileContent(initialPreviewPath, { activate: true });
        }
      } catch (error) {
        if (error.response?.status === 401) {
          navigate('/auth');
          return;
        }

        if (error.response?.status === 404) {
          didHydrateRef.current = true;
          setSaveState('dirty');
          setStatus('warning', 'Project metadata is incomplete. Start by dropping architecture blocks onto the blueprint.');
        } else {
          setStatus('error', `Failed to load project: ${getErrorMessage(error)}`);
        }
      } finally {
        setIsLoading(false);
      }
    };

    loadProjectContext();
  }, [
    decorateNodes,
    ensureOpenPreviewTab,
    loadGenerationHistory,
    loadWorkspaceFileContent,
    loadWorkspaceFiles,
    navigate,
    projectId,
    readStoredSelection,
    replaceState,
    setStatus,
    validateArchitecture,
  ]);

  const onNodesChange = useCallback((changes) => {
    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: applyNodeChanges(changes, currentState.nodes),
    }));
  }, [commitWorkspace]);

  const onEdgesChange = useCallback((changes) => {
    commitWorkspace((currentState) => ({
      ...currentState,
      edges: applyEdgeChanges(changes, currentState.edges),
    }));
  }, [commitWorkspace]);

  const onConnect = useCallback((params) => {
    const verdict = validateConnectionAgainstRules(params, nodes, edges);
    if (!verdict.valid) {
      setStatus('warning', verdict.message);
      return;
    }
    commitWorkspace((currentState) => ({
      ...currentState,
      edges: addEdge({ ...params, animated: true }, currentState.edges),
    }));
    setStatus('success', 'Connection added to the architecture graph.');
  }, [commitWorkspace, edges, nodes, setStatus]);

  const isValidConnection = useCallback((connection) => {
    return validateConnectionAgainstRules(connection, nodes, edges).valid;
  }, [edges, nodes]);

  const handleValidate = useCallback(async () => {
    const result = await validateArchitecture(nodes, edges);
    if (!result) {
      return;
    }
    if (result.is_valid) {
      setStatus('success', 'Architecture validation passed.');
    } else {
      setStatus('warning', `Architecture validation found ${result.summary.errors} error(s) and ${result.summary.warnings} warning(s).`);
    }
  }, [edges, nodes, setStatus, validateArchitecture]);

  const handleSave = useCallback(async () => {
    try {
      setSaveState('saving');
      const response = await api.post('/architecture/save', {
        project_id: projectId,
        nodes,
        edges,
      });
      const data = getResponseData(response);
      setValidationResult(data.validation || null);
      setResolvedSummary(data.resolved || EMPTY_RESOLVED);
      setSaveState('saved');
      setLastSavedAt(new Date());
      setStatus('success', `Architecture saved. ${data.modules_selected || 0} Python modules mapped into build config.`);
    } catch (error) {
      setSaveState('dirty');
      setStatus('error', `Save failed: ${getErrorMessage(error)}`);
    }
  }, [edges, nodes, projectId, setStatus]);

  const handleGenerate = useCallback(async () => {
    setIsGenerating(true);
    setStatus('info', 'Generating backend scaffold from the current architecture...');
    try {
      const response = await api.post(`/generate/${projectId}`);
      const details = getResponseData(response).details || {};
      const scaffoldFileCount = details.scaffold_files?.length || 0;
      const aiFileCount = details.ai_generated_files?.length || 0;
      const preferredPath = findPreferredGeneratedPath(details.generated_files || details.scaffold_files || []);

      setGenerationDetails(details);

      if (aiFileCount > 0) {
        const modelMessage = details.model_used ? ` via ${details.model_used}` : '';
        setStatus('success', `Generated ${scaffoldFileCount} scaffold files and ${aiFileCount} AI add-on files${modelMessage}.`);
      } else if (scaffoldFileCount > 0 && details.ai_overlay_status === 'failed') {
        const reason = formatGenerationReason(details.ai_failure_reason);
        const detail = shortenMessage(details.ai_error);
        const detailSuffix = detail ? ` ${detail}` : '';
        setStatus(
          'warning',
          `Generated ${scaffoldFileCount} runnable scaffold files. AI overlay failed${reason ? ` (${reason})` : ''}.${detailSuffix}`
        );
      } else if (scaffoldFileCount > 0) {
        setStatus('success', `Generated ${scaffoldFileCount} backend scaffold files and export docs.`);
      } else {
        setStatus('warning', 'Build context prepared, but no backend files were returned.');
      }

      await loadGenerationHistory();
      const files = await loadWorkspaceFiles(preferredPath);
      if (preferredPath) {
        await loadWorkspaceFileContent(preferredPath, { activate: true, force: true });
      } else if (files[0]?.path) {
        await loadWorkspaceFileContent(files[0].path, { activate: true, force: true });
      }
    } catch (error) {
      setGenerationDetails(null);
      const errorData = getErrorData(error);
      if (errorData?.validation) {
        setValidationResult(errorData.validation);
      }
      setStatus('error', `Generation failed: ${getErrorDetails(error) || getErrorMessage(error)}`);
    } finally {
      setIsGenerating(false);
    }
  }, [loadGenerationHistory, loadWorkspaceFileContent, loadWorkspaceFiles, projectId, setStatus]);

  const handleDownloadWorkspace = useCallback(() => {
    const downloadUrl = `${api.defaults.baseURL}/generate/download/${projectId}`;
    window.open(downloadUrl, '_blank', 'noopener,noreferrer');
  }, [projectId]);

  const handleOpenPreviewWorkspace = useCallback(() => {
    const previewUrl = new URL(`${window.location.origin}/project/${projectId}/preview`);
    if (selectedWorkspaceFilePath) {
      previewUrl.searchParams.set('path', selectedWorkspaceFilePath);
    }
    window.open(previewUrl.toString(), '_blank', 'noopener,noreferrer');
  }, [projectId, selectedWorkspaceFilePath]);

  const handleCopyValue = useCallback(async (value) => {
    if (!value) {
      return;
    }
    try {
      await navigator.clipboard.writeText(value);
      setStatus('success', 'Copied to clipboard.');
    } catch (error) {
      setStatus('warning', 'Clipboard copy is not available in this browser context.');
    }
  }, [setStatus]);

  const handleOpenUrl = useCallback((url) => {
    if (!url) {
      return;
    }
    window.open(url, '_blank', 'noopener,noreferrer');
  }, []);

  const handleSaveProjectSettings = useCallback(async () => {
    const environmentVars = {};
    for (const row of projectSettings.envVarRows) {
      const key = row.key.trim();
      if (!key) {
        continue;
      }
      environmentVars[key] = row.value;
    }

    try {
      const response = await api.patch(`/projects/${projectId}/config`, {
        description: projectSettings.description,
        environment_vars: environmentVars,
      });
      const data = getResponseData(response);
      if (data?.resolved) {
        setResolvedSummary(data.resolved);
      }
      setSaveState('saved');
      setLastSavedAt(new Date());
      setStatus('success', 'Project settings saved and synced into the build config.');
    } catch (error) {
      setSaveState('dirty');
      setStatus('error', `Project settings save failed: ${getErrorMessage(error)}`);
    }
  }, [projectId, projectSettings.description, projectSettings.envVarRows, setStatus]);

  const handleTemplateDrop = useCallback((event) => {
    event.preventDefault();
    const templateKey = event.dataTransfer.getData('application/x-nocode-template');
    if (!templateKey) {
      return;
    }
    const bounds = flowShellRef.current?.getBoundingClientRect();
    const position = bounds
      ? { x: Math.max(event.clientX - bounds.left - 120, 40), y: Math.max(event.clientY - bounds.top - 60, 40) }
      : undefined;
    const nextNode = buildNodeFromTemplate(templateKey, position);
    if (!nextNode) {
      return;
    }

    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: [...currentState.nodes, nextNode],
    }));
    setSelectedNodeId(nextNode.id);
    setStatus('info', `Added ${nextNode.data.label} to the blueprint.`);
  }, [buildNodeFromTemplate, commitWorkspace, setStatus]);

  const handleAddNodeFromTemplate = useCallback((templateKey) => {
    const nextNode = buildNodeFromTemplate(templateKey);
    if (!nextNode) {
      return;
    }
    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: [...currentState.nodes, nextNode],
    }));
    setSelectedNodeId(nextNode.id);
    setStatus('info', `Added ${nextNode.data.label} to the blueprint.`);
  }, [buildNodeFromTemplate, commitWorkspace, setStatus]);

  const handleTemplateDragStart = useCallback((event, templateKey) => {
    event.dataTransfer.setData('application/x-nocode-template', templateKey);
    event.dataTransfer.effectAllowed = 'copy';
  }, []);

  const updateSelectedNodeConfig = useCallback((fieldName, fieldSpec, rawValue) => {
    if (!selectedNodeId) {
      return;
    }
    const value = normalizeFieldValue(rawValue, fieldSpec);
    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: currentState.nodes.map((node) => {
        if (node.id !== selectedNodeId) {
          return node;
        }
        return {
          ...node,
          data: {
            ...node.data,
            config: {
              ...(node.data?.config || {}),
              [fieldName]: value,
            },
          },
        };
      }),
    }));
  }, [commitWorkspace, selectedNodeId]);

  const updateSelectedNodeLabel = useCallback((label) => {
    if (!selectedNodeId) {
      return;
    }
    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: currentState.nodes.map((node) => (
        node.id === selectedNodeId
          ? { ...node, data: { ...node.data, label } }
          : node
      )),
    }));
  }, [commitWorkspace, selectedNodeId]);

  const handleDeleteSelectedNode = useCallback(() => {
    if (!selectedNodeId) {
      return;
    }
    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: currentState.nodes.filter((node) => node.id !== selectedNodeId),
      edges: currentState.edges.filter((edge) => edge.source !== selectedNodeId && edge.target !== selectedNodeId),
    }));
    setSelectedNodeId(null);
    setStatus('warning', 'Removed the selected node from the blueprint.');
  }, [commitWorkspace, selectedNodeId, setStatus]);

  const handleDisconnectSelectedNode = useCallback(() => {
    if (!selectedNodeId) {
      return;
    }
    commitWorkspace((currentState) => ({
      ...currentState,
      edges: currentState.edges.filter((edge) => edge.source !== selectedNodeId && edge.target !== selectedNodeId),
    }));
    setStatus('warning', 'Disconnected all links from the selected node.');
  }, [commitWorkspace, selectedNodeId, setStatus]);

  const handleDuplicateSelectedNode = useCallback(() => {
    const selectedNode = nodes.find((node) => node.id === selectedNodeId);
    if (!selectedNode) {
      return;
    }
    const clonedNode = {
      ...selectedNode,
      id: `${selectedNode.id}-copy-${Date.now()}`,
      position: {
        x: (selectedNode.position?.x || 0) + 36,
        y: (selectedNode.position?.y || 0) + 36,
      },
      data: {
        ...selectedNode.data,
        label: `${selectedNode.data?.label || 'Node'} Copy`,
      },
    };
    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: [...currentState.nodes, clonedNode],
    }));
    setSelectedNodeId(clonedNode.id);
    setStatus('info', `Duplicated ${selectedNode.data?.label || 'node'}.`);
  }, [commitWorkspace, nodes, selectedNodeId, setStatus]);

  const handleProjectSettingChange = useCallback((field, value) => {
    commitWorkspace((currentState) => ({
      ...currentState,
      projectSettings: {
        ...currentState.projectSettings,
        [field]: value,
      },
    }));
  }, [commitWorkspace]);

  const handleAddEnvVarRow = useCallback(() => {
    commitWorkspace((currentState) => ({
      ...currentState,
      projectSettings: {
        ...currentState.projectSettings,
        envVarRows: [...currentState.projectSettings.envVarRows, { key: '', value: '' }],
      },
    }));
  }, [commitWorkspace]);

  const handleEnvVarChange = useCallback((index, field, value) => {
    commitWorkspace((currentState) => ({
      ...currentState,
      projectSettings: {
        ...currentState.projectSettings,
        envVarRows: currentState.projectSettings.envVarRows.map((row, rowIndex) => (
          rowIndex === index ? { ...row, [field]: value } : row
        )),
      },
    }));
  }, [commitWorkspace]);

  const handleRemoveEnvVarRow = useCallback((index) => {
    commitWorkspace((currentState) => ({
      ...currentState,
      projectSettings: {
        ...currentState.projectSettings,
        envVarRows: currentState.projectSettings.envVarRows.filter((_, rowIndex) => rowIndex !== index),
      },
    }));
  }, [commitWorkspace]);

  const handleSelectWorkspaceFile = useCallback(async (filePath) => {
    ensureOpenPreviewTab(filePath);
    await loadWorkspaceFileContent(filePath, { activate: true });
  }, [ensureOpenPreviewTab, loadWorkspaceFileContent]);

  const handleClosePreviewTab = useCallback((filePath) => {
    setOpenPreviewTabs((currentTabs) => {
      const nextTabs = currentTabs.filter((path) => path !== filePath);
      if (selectedWorkspaceFilePath === filePath) {
        setSelectedWorkspaceFilePath(nextTabs[nextTabs.length - 1] || '');
      }
      return nextTabs;
    });
  }, [selectedWorkspaceFilePath]);

  const handlePreviewModeChange = useCallback((mode) => {
    layoutHelpers.setFlag('previewMode', mode);
  }, [layoutHelpers]);

  const handleToggleTreeId = useCallback((itemId) => {
    setExpandedTreeIds((currentIds) => {
      const nextIds = new Set(currentIds);
      if (nextIds.has(itemId)) {
        nextIds.delete(itemId);
      } else {
        nextIds.add(itemId);
      }
      return nextIds;
    });
  }, []);

  const focusNodeById = useCallback((nodeId) => {
    if (!nodeId || !reactFlowInstance) {
      return;
    }
    const node = nodes.find((entry) => entry.id === nodeId);
    if (!node) {
      return;
    }
    const x = (node.position?.x || 0) + 130;
    const y = (node.position?.y || 0) + 80;
    if (reactFlowInstance.setCenter) {
      reactFlowInstance.setCenter(x, y, { zoom: 1.08, duration: 260 });
    } else {
      reactFlowInstance.fitView?.({ padding: 0.2, duration: 260 });
    }
  }, [nodes, reactFlowInstance]);

  const handleSelectExplorerItem = useCallback(async (item) => {
    if (item.type === 'file') {
      if (workspaceFiles.some((file) => file.path === item.path)) {
        await handleSelectWorkspaceFile(item.path);
        return;
      }
      const moduleNodeId = item.meta?.nodeId || item.raw?.node_id;
      if (moduleNodeId) {
        setSelectedNodeId(moduleNodeId);
        layoutHelpers.setFlag('activeRightSection', 'inspector');
        focusNodeById(moduleNodeId);
        setStatus('info', `${item.path} is part of the resolved module plan but is not generated in the current workspace yet.`);
      }
      return;
    }
    if (item.type === 'template') {
      const nextNode = buildNodeFromTemplate(item.raw?.template_key);
      if (!nextNode) {
        return;
      }
      commitWorkspace((currentState) => ({
        ...currentState,
        nodes: [...currentState.nodes, nextNode],
      }));
      setSelectedNodeId(nextNode.id);
      layoutHelpers.setFlag('activeRightSection', 'inspector');
      focusNodeById(nextNode.id);
      setStatus('success', `${item.label} added to the blueprint.`);
      return;
    }
    if (item.type === 'node' || item.type === 'module' || (item.type === 'group' && item.meta?.nodeId)) {
      const targetNodeId = item.raw?.id || item.meta?.nodeId || item.raw?.node_id || item.path;
      setSelectedNodeId(targetNodeId);
      layoutHelpers.setFlag('activeRightSection', 'inspector');
      focusNodeById(targetNodeId);
    }
  }, [buildNodeFromTemplate, commitWorkspace, focusNodeById, handleSelectWorkspaceFile, layoutHelpers, setStatus, workspaceFiles]);

  const handleSelectSearchResult = useCallback(async (result) => {
    if (result.kind === 'file') {
      await handleSelectWorkspaceFile(result.value);
      return;
    }
    if (result.kind === 'node') {
      setSelectedNodeId(result.value);
      layoutHelpers.setFlag('activeRightSection', 'inspector');
      focusNodeById(result.value);
      return;
    }
    if (result.kind === 'module' && result.nodeId) {
      setSelectedNodeId(result.nodeId);
      layoutHelpers.setFlag('activeRightSection', 'inspector');
      focusNodeById(result.nodeId);
      return;
    }
    layoutHelpers.setFlag('activeRightSection', 'run');
  }, [focusNodeById, handleSelectWorkspaceFile, layoutHelpers]);

  const handleAutoArrange = useCallback(() => {
    commitWorkspace((currentState) => ({
      ...currentState,
      nodes: buildAutoLayout(currentState.nodes),
    }));
    setStatus('success', 'Canvas auto-arranged for readability.');
  }, [commitWorkspace, setStatus]);

  const handleFitView = useCallback(() => {
    reactFlowInstance?.fitView?.({ padding: 0.16, duration: 280 });
  }, [reactFlowInstance]);

  const handleZoomIn = useCallback(() => {
    reactFlowInstance?.zoomIn?.({ duration: 180 });
  }, [reactFlowInstance]);

  const handleZoomOut = useCallback(() => {
    reactFlowInstance?.zoomOut?.({ duration: 180 });
  }, [reactFlowInstance]);

  const selectedNode = nodes.find((node) => node.id === selectedNodeId) || null;
  const handleFocusSelected = useCallback(() => {
    if (!selectedNode || !reactFlowInstance) {
      reactFlowInstance?.fitView?.({ padding: 0.16, duration: 280 });
      return;
    }
    focusNodeById(selectedNode.id);
  }, [focusNodeById, reactFlowInstance, selectedNode]);

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }
    window.localStorage.setItem(selectionStorageKey, JSON.stringify({
      selectedNodeId,
      selectedWorkspaceFilePath,
      openPreviewTabs,
    }));
  }, [openPreviewTabs, selectedNodeId, selectedWorkspaceFilePath, selectionStorageKey]);

  useEffect(() => {
    const handleKeyDown = (event) => {
      if (isEditableTarget(event.target)) {
        return;
      }
      const modifier = event.metaKey || event.ctrlKey;
      const key = event.key.toLowerCase();

      if (modifier && key === 'z' && !event.shiftKey) {
        event.preventDefault();
        undo();
        return;
      }
      if (modifier && ((event.shiftKey && key === 'z') || key === 'y')) {
        event.preventDefault();
        redo();
        return;
      }
      if (modifier && event.shiftKey && key === 'b') {
        event.preventDefault();
        layoutHelpers.setFlag('inspectorVisible', !layout.inspectorVisible);
        return;
      }
      if (modifier && key === 'b') {
        event.preventDefault();
        layoutHelpers.setFlag('explorerVisible', !layout.explorerVisible);
        return;
      }
      if (modifier && key === 'k') {
        event.preventDefault();
        layoutHelpers.setFlag('activeSidebarSection', 'explorer');
        layoutHelpers.setFlag('explorerVisible', true);
        searchInputRef.current?.focus();
        return;
      }
      if (key === '/') {
        event.preventDefault();
        layoutHelpers.setFlag('activeSidebarSection', 'explorer');
        layoutHelpers.setFlag('explorerVisible', true);
        searchInputRef.current?.focus();
        return;
      }
      if (key === 'delete' || key === 'backspace') {
        event.preventDefault();
        handleDeleteSelectedNode();
        return;
      }
      if (key === 'escape') {
        event.preventDefault();
        setSelectedNodeId(null);
        return;
      }
      if (key === 'f') {
        event.preventDefault();
        handleFitView();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [
    handleDeleteSelectedNode,
    handleFitView,
    layout.explorerVisible,
    layout.inspectorVisible,
    layoutHelpers,
    redo,
    undo,
  ]);

  const selectedTemplate = selectedNode ? findTemplate(catalog, selectedNode.data?.template_key || selectedNode.data?.node_type) : null;
  const SelectedNodeIcon = NODE_ICON_MAP[selectedNode?.data?.node_type] || Boxes;
  const nodeCounts = countNodeTypes(nodes);

  const nodeIssueMap = {};
  for (const issue of validationResult?.issues || []) {
    if (!issue.node_id) {
      continue;
    }
    if (!nodeIssueMap[issue.node_id]) {
      nodeIssueMap[issue.node_id] = { errors: 0, warnings: 0 };
    }
    if (issue.severity === 'error') {
      nodeIssueMap[issue.node_id].errors += 1;
    } else {
      nodeIssueMap[issue.node_id].warnings += 1;
    }
  }

  const displayNodes = useMemo(() => nodes.map((node) => ({
    ...node,
    data: {
      ...node.data,
      issueCounts: nodeIssueMap[node.id] || { errors: 0, warnings: 0 },
    },
  })), [nodes, validationResult]);

  const templateTree = useMemo(
    () => buildTemplateTree(catalog.node_templates || [], deferredSidebarSearch),
    [catalog.node_templates, deferredSidebarSearch],
  );

  const fileTree = useMemo(
    () => buildFileTree(workspaceFiles, deferredSidebarSearch),
    [deferredSidebarSearch, workspaceFiles],
  );

  const architectureTree = useMemo(
    () => buildArchitectureTree(displayNodes, deferredSidebarSearch),
    [deferredSidebarSearch, displayNodes],
  );

  const resolvedModuleTree = useMemo(
    () => buildResolvedModuleTree(resolvedSummary.module_descriptors || [], deferredSidebarSearch),
    [deferredSidebarSearch, resolvedSummary.module_descriptors],
  );

  const searchResults = useMemo(
    () => buildSearchResults({
      files: workspaceFiles,
      nodes: displayNodes,
      moduleDescriptors: resolvedSummary.module_descriptors || [],
      generationDetails,
      query: deferredSidebarSearch,
    }),
    [deferredSidebarSearch, displayNodes, generationDetails, resolvedSummary.module_descriptors, workspaceFiles],
  );

  const activePreviewContent = selectedWorkspaceFilePath ? workspaceFileCache[selectedWorkspaceFilePath] || '' : '';
  const previousPreviewContent = selectedWorkspaceFilePath ? workspacePreviousVersions[selectedWorkspaceFilePath] || '' : '';

  const validationMessage = validationResult
    ? validationResult.is_valid
      ? 'Architecture validation passed.'
      : `Validation found ${validationResult.summary.errors} error(s) and ${validationResult.summary.warnings} warning(s).`
    : 'Validate the architecture to see issues and guidance.';

  const selectedNodeIssues = (validationResult?.issues || []).filter((issue) => issue.node_id === selectedNodeId);
  const selectedNodeModules = (resolvedSummary.module_descriptors || []).filter((descriptor) => descriptor.node_id === selectedNodeId);
  const selectedNodeGuidance = connectionGuidance(selectedNode?.data?.node_type);
  const StatusIcon = STATUS_ICONS[statusInfo.tone] || STATUS_ICONS.info;
  const saveStateLabel = {
    idle: 'Idle',
    dirty: 'Unsaved changes',
    saving: 'Saving...',
    saved: 'Saved',
  };

  const previewModes = [
    { key: 'auto', label: 'Auto' },
    { key: 'code', label: 'Code' },
    ...(isMarkdownFile(selectedWorkspaceFilePath) ? [{ key: 'preview', label: 'Preview' }] : []),
    ...(isJsonFile(selectedWorkspaceFilePath) ? [{ key: 'tree', label: 'JSON Tree' }] : []),
    ...(previousPreviewContent ? [{ key: 'diff', label: 'Diff' }] : []),
  ];

  const explorerSections = [
    {
      id: 'files',
      label: 'Files',
      description: 'Generated backend workspace in a tree layout.',
      items: fileTree,
      emptyMessage: 'Generate a backend package to populate the workspace explorer.',
    },
    {
      id: 'nodes',
      label: 'Architecture',
      description: 'Outline of the blueprint grouped by node type.',
      items: architectureTree,
      emptyMessage: 'No architecture nodes are loaded.',
    },
    {
      id: 'modules',
      label: 'Resolved Modules',
      description: 'Saved architecture mapped into concrete stub-backed module ownership.',
      items: resolvedModuleTree,
      emptyMessage: 'Save the blueprint to resolve modules and target files.',
    },
    {
      id: 'artifacts',
      label: 'Run Artifacts',
      render: () => (
        <div className="artifact-list">
          {!generationDetails?.artifacts?.length ? (
            <div className="tree-empty">Generation manifests and docs will appear here after a run.</div>
          ) : generationDetails.artifacts.map((artifact) => (
            <button
              key={artifact}
              type="button"
              className="artifact-item"
              onClick={() => {
                layoutHelpers.setFlag('activeRightSection', 'run');
                if (workspaceFiles.some((file) => file.path === artifact)) {
                  handleSelectWorkspaceFile(artifact);
                }
              }}
            >
              <FolderOpen size={14} />
              <span>{artifact}</span>
            </button>
          ))}
        </div>
      ),
    },
  ];

  if (isLoading) {
    return (
      <div className="studio-shell studio-shell--dark">
        <div className="studio-topbar studio-topbar--workbench">
          <button type="button" className="studio-back studio-back--dark" onClick={() => navigate('/dashboard')}>
            <ArrowLeft size={16} />
            Back To Dashboard
          </button>
        </div>
        <div className="status-banner status-banner--info" style={{ marginTop: '1.2rem' }}>
          <Wand2 size={18} />
          Loading architecture studio...
        </div>
      </div>
    );
  }

  return (
    <div className={`studio-shell studio-shell--dark ${layout.focusMode ? 'studio-shell--focus' : ''}`}>
      <div className="studio-topbar studio-topbar--workbench">
        <div className="topbar-left">
          <button type="button" className="studio-back studio-back--dark" onClick={() => navigate('/dashboard')}>
            <ArrowLeft size={16} />
            Back To Dashboard
          </button>
          <div className="studio-top-meta">
            <span className="studio-badge studio-badge--dark">{catalog.framework_profile?.display_name || 'Python Project'}</span>
            <span className="studio-badge studio-badge--dark">{saveStateLabel[saveState]}</span>
            <span className="studio-badge studio-badge--dark">{projectSettings.name || projectId}</span>
          </div>
        </div>

        <div className="topbar-actions">
          <button
            type="button"
            className="topbar-icon-button"
            onClick={() => layoutHelpers.setFlag('explorerVisible', !layout.explorerVisible)}
            title="Toggle Explorer"
            aria-label="Toggle Explorer"
          >
            {layout.explorerVisible ? <ChevronLeft size={16} /> : <ChevronRight size={16} />}
          </button>
          <button
            type="button"
            className="topbar-icon-button"
            onClick={() => layoutHelpers.setFlag('inspectorVisible', !layout.inspectorVisible)}
            title="Toggle Inspector"
            aria-label="Toggle Inspector"
          >
            {layout.inspectorVisible ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
        </div>
      </div>

      <div className="studio-commandbar">
        <div className="studio-commandbar__copy">
          <div className="studio-overline">Architecture Studio</div>
          <h1 className="studio-commandbar__title">Blueprint canvas, generated workspace, and run commands in one editor.</h1>
          <p className="studio-commandbar__text">
            Configure runtime, database, auth, endpoints, frontend handoff, and export intent in a graph.
            The generator turns that contract into a runnable Flask or FastAPI MVP package.
          </p>
        </div>

        <div className="studio-actions studio-actions--workbench">
          <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleValidate}>
            <CheckCircle2 size={16} />
            Validate Blueprint
          </button>
          <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleSave}>
            <Save size={16} />
            Save Blueprint
          </button>
          <button type="button" className="studio-button studio-button--primary" onClick={handleGenerate} disabled={isGenerating}>
            <Play size={16} />
            {isGenerating ? 'Generating...' : 'Generate Backend'}
          </button>
          <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleDownloadWorkspace}>
            <Download size={16} />
            Export ZIP
          </button>
          <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleOpenPreviewWorkspace}>
            <ExternalLink size={16} />
            Open Read-Only Preview
          </button>
        </div>
      </div>

      <div className={toneClassName(statusInfo.tone)}>
        <StatusIcon size={18} />
        <span>{statusInfo.message || 'Architecture studio ready.'}</span>
      </div>

      <div className="studio-stat-strip">
        <div className="studio-stat-card studio-stat-card--dark">
          <span className="studio-stat-label">Entrypoint</span>
          <div className="studio-stat-value studio-stat-value--compact">{catalog.framework_profile?.entrypoint || 'app.py'}</div>
        </div>
        <div className="studio-stat-card studio-stat-card--dark">
          <span className="studio-stat-label">Endpoints</span>
          <div className="studio-stat-value studio-stat-value--compact">{nodeCounts.endpoint || 0}</div>
        </div>
        <div className="studio-stat-card studio-stat-card--dark">
          <span className="studio-stat-label">Modules</span>
          <div className="studio-stat-value studio-stat-value--compact">{validationResult?.summary?.modules || 0}</div>
        </div>
        <div className="studio-stat-card studio-stat-card--dark">
          <span className="studio-stat-label">Validation</span>
          <div className="studio-stat-value studio-stat-value--compact">{validationMessage}</div>
        </div>
      </div>

      <PanelGroup orientation="horizontal" className="workbench-shell">
        {layout.explorerVisible && !layout.focusMode && (
          <>
            <Panel defaultSize={20} minSize={15} className="workbench-panel workbench-panel--sidebar">
              <aside className="sidebar-shell">
                <div className="sidebar-tabs">
                  <button
                    type="button"
                    className={`sidebar-tab ${layout.activeSidebarSection === 'explorer' ? 'sidebar-tab--active' : ''}`}
                    onClick={() => layoutHelpers.setFlag('activeSidebarSection', 'explorer')}
                  >
                    Explorer
                  </button>
                  <button
                    type="button"
                    className={`sidebar-tab ${layout.activeSidebarSection === 'palette' ? 'sidebar-tab--active' : ''}`}
                    onClick={() => layoutHelpers.setFlag('activeSidebarSection', 'palette')}
                  >
                    Palette
                  </button>
                </div>

                <div className="sidebar-body">
                  {layout.activeSidebarSection === 'explorer' ? (
                    <ExplorerTree
                      searchValue={sidebarSearch}
                      searchInputRef={searchInputRef}
                      onSearchChange={(value) => startTransition(() => setSidebarSearch(value))}
                      searchResults={searchResults}
                      onSelectSearchResult={handleSelectSearchResult}
                      sections={explorerSections}
                      expandedSections={layout.explorerSections}
                      expandedIds={expandedTreeIds}
                      onToggleSection={layoutHelpers.toggleSection}
                      onToggleItem={handleToggleTreeId}
                      onSelectItem={handleSelectExplorerItem}
                      selectedId={selectedWorkspaceFilePath ? `file:${selectedWorkspaceFilePath}` : selectedNodeId ? `node:${selectedNodeId}` : ''}
                    />
                  ) : (
                    <ExplorerTree
                      searchValue={sidebarSearch}
                      searchInputRef={searchInputRef}
                      onSearchChange={(value) => startTransition(() => setSidebarSearch(value))}
                      searchResults={searchResults.filter((result) => result.kind !== 'file')}
                      onSelectSearchResult={handleSelectSearchResult}
                      sections={[
                        {
                          id: 'palette-components',
                          label: 'Architecture Components',
                          description: 'Tree-structured palette. Click to add a block, or drag it onto the canvas.',
                          items: templateTree,
                          emptyMessage: 'No framework-aware node templates are available for this project.',
                        },
                      ]}
                      expandedSections={layout.explorerSections}
                      expandedIds={expandedTreeIds}
                      onToggleSection={layoutHelpers.toggleSection}
                      onToggleItem={handleToggleTreeId}
                      onSelectItem={handleSelectExplorerItem}
                      onDragStartItem={(event, item) => handleTemplateDragStart(event, item.raw?.template_key)}
                      selectedId=""
                    />
                  )}
                </div>
              </aside>
            </Panel>
            <PanelResizeHandle className="workbench-resize-handle" />
          </>
        )}

        <Panel minSize={35} className="workbench-panel workbench-panel--center">
          {layout.focusMode ? (
            <div className="canvas-panel canvas-panel--focus">
              <div className="canvas-panel__header">
                <div>
                  <h2 className="studio-panel__title">Blueprint Canvas</h2>
                  <p className="studio-panel__copy">Focus mode hides the sidebars and preview so you can edit the architecture without noise.</p>
                </div>
              </div>

              <CanvasToolbar
                canUndo={canUndo}
                canRedo={canRedo}
                focusMode={layout.focusMode}
                inspectMode={layout.inspectMode}
                gridVisible={gridVisible}
                onUndo={undo}
                onRedo={redo}
                onToggleFocusMode={() => layoutHelpers.setFlag('focusMode', !layout.focusMode)}
                onToggleInspectMode={() => layoutHelpers.setFlag('inspectMode', !layout.inspectMode)}
                onToggleGrid={() => setGridVisible((current) => !current)}
                onFitView={handleFitView}
                onZoomIn={handleZoomIn}
                onZoomOut={handleZoomOut}
                onAutoArrange={handleAutoArrange}
                onFocusSelected={handleFocusSelected}
              />

              <div
                ref={flowShellRef}
                className="blueprint-dropzone blueprint-dropzone--dark blueprint-dropzone--focus"
                onDrop={handleTemplateDrop}
                onDragOver={(event) => {
                  event.preventDefault();
                  event.dataTransfer.dropEffect = 'copy';
                }}
              >
                <ReactFlow
                  nodes={displayNodes}
                  edges={edges}
                  nodeTypes={nodeTypes}
                  onNodesChange={onNodesChange}
                  onEdgesChange={onEdgesChange}
                  onConnect={onConnect}
                  isValidConnection={isValidConnection}
                  onNodeClick={(_event, node) => setSelectedNodeId(node.id)}
                  onPaneClick={() => setSelectedNodeId(null)}
                  onInit={setReactFlowInstance}
                  fitView
                  nodesDraggable={!layout.inspectMode}
                  nodesConnectable={!layout.inspectMode}
                  elementsSelectable
                  proOptions={{ hideAttribution: true }}
                >
                  {gridVisible && <Background gap={24} color="rgba(52, 119, 191, 0.22)" />}
                  <MiniMap pannable zoomable />
                </ReactFlow>
              </div>
            </div>
          ) : (
            <PanelGroup orientation="vertical" className="workbench-center-stack">
              <Panel defaultSize={58} minSize={34}>
                <section className="canvas-panel">
                  <div className="canvas-panel__header">
                    <div>
                      <h2 className="studio-panel__title">Blueprint Canvas</h2>
                      <p className="studio-panel__copy">
                        Drag blocks from the palette, connect them, and use the inspector to configure the selected node.
                      </p>
                    </div>
                    <div className="pill-row">
                      <span className="pill">{displayNodes.length} nodes</span>
                      <span className="pill pill--neutral">{edges.length} connections</span>
                    </div>
                  </div>

                  <CanvasToolbar
                    canUndo={canUndo}
                    canRedo={canRedo}
                    focusMode={layout.focusMode}
                    inspectMode={layout.inspectMode}
                    gridVisible={gridVisible}
                    onUndo={undo}
                    onRedo={redo}
                    onToggleFocusMode={() => layoutHelpers.setFlag('focusMode', !layout.focusMode)}
                    onToggleInspectMode={() => layoutHelpers.setFlag('inspectMode', !layout.inspectMode)}
                    onToggleGrid={() => setGridVisible((current) => !current)}
                    onFitView={handleFitView}
                    onZoomIn={handleZoomIn}
                    onZoomOut={handleZoomOut}
                    onAutoArrange={handleAutoArrange}
                    onFocusSelected={handleFocusSelected}
                  />

                  <div
                    ref={flowShellRef}
                    className="blueprint-dropzone blueprint-dropzone--dark"
                    onDrop={handleTemplateDrop}
                    onDragOver={(event) => {
                      event.preventDefault();
                      event.dataTransfer.dropEffect = 'copy';
                    }}
                  >
                    <ReactFlow
                      nodes={displayNodes}
                      edges={edges}
                      nodeTypes={nodeTypes}
                      onNodesChange={onNodesChange}
                      onEdgesChange={onEdgesChange}
                      onConnect={onConnect}
                      isValidConnection={isValidConnection}
                      onNodeClick={(_event, node) => setSelectedNodeId(node.id)}
                      onPaneClick={() => setSelectedNodeId(null)}
                      onInit={setReactFlowInstance}
                      fitView
                      nodesDraggable={!layout.inspectMode}
                      nodesConnectable={!layout.inspectMode}
                      elementsSelectable
                      proOptions={{ hideAttribution: true }}
                    >
                      {gridVisible && <Background gap={24} color="rgba(52, 119, 191, 0.22)" />}
                      <MiniMap pannable zoomable />
                    </ReactFlow>
                  </div>
                </section>
              </Panel>

              <PanelResizeHandle className="workbench-resize-handle workbench-resize-handle--horizontal" />

              <Panel defaultSize={42} minSize={22}>
                <section className="preview-panel">
                  <div className="preview-panel__header">
                    <div>
                      <h2 className="studio-panel__title">Generated Workspace Preview</h2>
                      <p className="studio-panel__copy">
                        Read-only code explorer with editor tabs, preview modes, and standalone preview tab support.
                      </p>
                    </div>

                    <div className="preview-panel__actions">
                      {previewModes.map((mode) => (
                        <button
                          key={mode.key}
                          type="button"
                          className={`mode-chip ${layout.previewMode === mode.key ? 'mode-chip--active' : ''}`}
                          onClick={() => handlePreviewModeChange(mode.key)}
                        >
                          {mode.label}
                        </button>
                      ))}
                      <button type="button" className="topbar-icon-button" onClick={handleOpenPreviewWorkspace} title="Open Read-Only Preview">
                        <ExternalLink size={15} />
                      </button>
                    </div>
                  </div>

                  <div className="preview-tabs">
                    {openPreviewTabs.length === 0 ? (
                      <div className="tree-empty">Choose a generated file from the explorer to open it here.</div>
                    ) : openPreviewTabs.map((path) => (
                      <div key={path} className={`preview-tab ${selectedWorkspaceFilePath === path ? 'preview-tab--active' : ''}`}>
                        <button type="button" className="preview-tab__button" onClick={() => handleSelectWorkspaceFile(path)}>
                          {path}
                        </button>
                        <button type="button" className="preview-tab__close" onClick={() => handleClosePreviewTab(path)} aria-label={`Close ${path}`}>
                          ×
                        </button>
                      </div>
                    ))}
                  </div>

                  <div className="preview-meta">
                    <span>{selectedWorkspaceFilePath || 'No file selected'}</span>
                    {selectedWorkspaceFilePath && (
                      <span>{formatFileSize(workspaceFiles.find((file) => file.path === selectedWorkspaceFilePath)?.size || 0)}</span>
                    )}
                  </div>

                  <div className="preview-viewer">
                    {isLoadingWorkspaceFileContent ? (
                      <div className="code-viewer__empty">Loading file content...</div>
                    ) : (
                      <CodeViewer
                        path={selectedWorkspaceFilePath}
                        content={activePreviewContent}
                        previousContent={previousPreviewContent}
                        mode={layout.previewMode}
                        readOnly
                      />
                    )}
                  </div>
                </section>
              </Panel>
            </PanelGroup>
          )}
        </Panel>

        {layout.inspectorVisible && !layout.focusMode && (
          <>
            <PanelResizeHandle className="workbench-resize-handle" />
            <Panel defaultSize={24} minSize={18} className="workbench-panel workbench-panel--sidebar">
              <aside className="sidebar-shell sidebar-shell--right">
                <div className="sidebar-tabs">
                  <button
                    type="button"
                    className={`sidebar-tab ${layout.activeRightSection === 'inspector' ? 'sidebar-tab--active' : ''}`}
                    onClick={() => layoutHelpers.setFlag('activeRightSection', 'inspector')}
                  >
                    Inspector
                  </button>
                  <button
                    type="button"
                    className={`sidebar-tab ${layout.activeRightSection === 'project' ? 'sidebar-tab--active' : ''}`}
                    onClick={() => layoutHelpers.setFlag('activeRightSection', 'project')}
                  >
                    Project
                  </button>
                  <button
                    type="button"
                    className={`sidebar-tab ${layout.activeRightSection === 'problems' ? 'sidebar-tab--active' : ''}`}
                    onClick={() => layoutHelpers.setFlag('activeRightSection', 'problems')}
                  >
                    Problems
                  </button>
                  <button
                    type="button"
                    className={`sidebar-tab ${layout.activeRightSection === 'run' ? 'sidebar-tab--active' : ''}`}
                    onClick={() => layoutHelpers.setFlag('activeRightSection', 'run')}
                  >
                    Run
                  </button>
                </div>

                <div className="sidebar-body">
                  {layout.activeRightSection === 'inspector' && (
                    <div className="section-stack">
                      {selectedNode ? (
                        <div className="info-card info-card--dark">
                          <div className="palette-card__top">
                            <div>
                              <h3 className="studio-panel__title">{selectedNode.data?.label}</h3>
                              <p className="studio-panel__copy">{selectedNode.data?.description}</p>
                            </div>
                            <SelectedNodeIcon size={18} color={selectedNode.data?.accent || '#4da3ff'} />
                          </div>

                          <div className="inspector-actions" style={{ marginTop: '1rem' }}>
                            <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleDuplicateSelectedNode}>
                              <Plus size={16} />
                              Duplicate
                            </button>
                            <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleDisconnectSelectedNode}>
                              <FolderOpen size={16} />
                              Disconnect
                            </button>
                            <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleDeleteSelectedNode}>
                              <Trash2 size={16} />
                              Remove
                            </button>
                          </div>

                          <div className="studio-form">
                            <div className="form-field">
                              <label htmlFor="node-label">Node Label</label>
                              <input
                                id="node-label"
                                className="studio-input studio-input--dark"
                                value={selectedNode.data?.label || ''}
                                onChange={(event) => updateSelectedNodeLabel(event.target.value)}
                              />
                            </div>

                            {Object.entries(selectedTemplate?.config_schema?.properties || {}).map(([fieldName, fieldSpec]) => {
                              const currentValue = selectedNode.data?.config?.[fieldName];
                              const inputId = `${selectedNode.id}-${fieldName}`;

                              if (fieldSpec.type === 'boolean') {
                                return (
                                  <div key={fieldName} className="checkbox-row checkbox-row--dark">
                                    <input
                                      id={inputId}
                                      type="checkbox"
                                      checked={Boolean(currentValue)}
                                      onChange={(event) => updateSelectedNodeConfig(fieldName, fieldSpec, event.target.checked)}
                                    />
                                    <label htmlFor={inputId}>{fieldSpec.label || fieldName}</label>
                                  </div>
                                );
                              }

                              if (fieldSpec.options?.length) {
                                return (
                                  <div key={fieldName} className="form-field">
                                    <label htmlFor={inputId}>{fieldSpec.label || fieldName}</label>
                                    <select
                                      id={inputId}
                                      className="studio-select studio-input--dark"
                                      value={currentValue ?? fieldSpec.default ?? ''}
                                      onChange={(event) => updateSelectedNodeConfig(fieldName, fieldSpec, event.target.value)}
                                    >
                                      {fieldSpec.options.map((option) => (
                                        <option key={option} value={option}>{option}</option>
                                      ))}
                                    </select>
                                  </div>
                                );
                              }

                              if (fieldSpec.multiline) {
                                return (
                                  <div key={fieldName} className="form-field">
                                    <label htmlFor={inputId}>{fieldSpec.label || fieldName}</label>
                                    <textarea
                                      id={inputId}
                                      className="studio-textarea studio-input--dark"
                                      value={currentValue ?? ''}
                                      onChange={(event) => updateSelectedNodeConfig(fieldName, fieldSpec, event.target.value)}
                                    />
                                  </div>
                                );
                              }

                              return (
                                <div key={fieldName} className="form-field">
                                  <label htmlFor={inputId}>{fieldSpec.label || fieldName}</label>
                                  <input
                                    id={inputId}
                                    className="studio-input studio-input--dark"
                                    type={fieldSpec.type === 'integer' ? 'number' : 'text'}
                                    value={currentValue ?? ''}
                                    onChange={(event) => updateSelectedNodeConfig(fieldName, fieldSpec, event.target.value)}
                                  />
                                </div>
                              );
                            })}
                          </div>

                          <div className="info-card info-card--dark ownership-card">
                            <div className="palette-card__top">
                              <div>
                                <h3 className="studio-panel__title">Resolved Module Ownership</h3>
                                <p className="studio-panel__copy">These modules and target files are currently mapped from the saved blueprint.</p>
                              </div>
                              <span className="pill pill--neutral">{selectedNodeModules.length} mapped</span>
                            </div>

                            {selectedNodeModules.length === 0 ? (
                              <div className="tree-empty">Save the blueprint to resolve modules for this node.</div>
                            ) : (
                              <div className="issue-list">
                                {selectedNodeModules.map((descriptor) => (
                                  <div key={`${descriptor.node_id}-${descriptor.module_key}`} className="issue-card ownership-card__module">
                                    <div className="palette-card__top">
                                      <div>
                                        <strong>{descriptor.spec_name || descriptor.module_name}</strong>
                                        <p className="muted-copy">{descriptor.description}</p>
                                      </div>
                                      <span className="pill">{descriptor.spec_family_label || descriptor.spec_family}</span>
                                    </div>
                                    <div className="pill-row">
                                      <span className="pill pill--neutral">{descriptor.module_key}</span>
                                      {descriptor.target_files?.length > 0 && (
                                        <span className="pill pill--neutral">{descriptor.target_files.length} file target(s)</span>
                                      )}
                                    </div>
                                    {descriptor.target_files?.length > 0 && (
                                      <div className="ownership-card__files">
                                        {descriptor.target_files.map((path) => (
                                          <button
                                            key={path}
                                            type="button"
                                            className="artifact-item ownership-card__file"
                                            onClick={() => handleSelectExplorerItem({
                                              type: 'file',
                                              path,
                                              meta: { nodeId: selectedNode.id },
                                              raw: descriptor,
                                            })}
                                          >
                                            <FolderOpen size={14} />
                                            <span>{path}</span>
                                          </button>
                                        ))}
                                      </div>
                                    )}
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>

                          <div className="info-card info-card--dark ownership-card">
                            <h3 className="studio-panel__title">Connection Guidance</h3>
                            <p className="studio-panel__copy">Suggested links are enforced during new connections to reduce broken graphs.</p>
                            <div className="pill-row">
                              <span className="pill">Incoming: {selectedNodeGuidance.inputs.join(', ') || 'none'}</span>
                              <span className="pill pill--neutral">Outgoing: {selectedNodeGuidance.outputs.join(', ') || 'none'}</span>
                            </div>
                          </div>

                          {selectedNodeIssues.length > 0 && (
                            <div className="issue-list">
                              {selectedNodeIssues.map((issue, index) => (
                                <div key={`${issue.code}-${index}`} className={`issue-card issue-card--${issue.severity}`}>
                                  <p className="muted-copy" style={{ margin: 0 }}>{issue.message}</p>
                                  <span className="issue-code">{issue.code}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      ) : (
                        <div className="empty-state empty-state--dark">
                          Select a node in the blueprint to edit its configuration. Drag a block from the palette if the canvas is empty.
                        </div>
                      )}
                    </div>
                  )}

                  {layout.activeRightSection === 'project' && (
                    <div className="section-stack">
                      <div className="info-card info-card--dark">
                        <h3 className="studio-panel__title">Project Brief</h3>
                        <div className="studio-form">
                          <div className="form-field">
                            <label htmlFor="project-name">Project Name</label>
                            <input
                              id="project-name"
                              className="studio-input studio-input--dark"
                              value={projectSettings.name}
                              readOnly
                            />
                          </div>

                          <div className="form-field">
                            <label htmlFor="project-description">Description</label>
                            <textarea
                              id="project-description"
                              className="studio-textarea studio-input--dark"
                              value={projectSettings.description}
                              onChange={(event) => handleProjectSettingChange('description', event.target.value)}
                            />
                          </div>

                          <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={handleSaveProjectSettings}>
                            <Save size={16} />
                            Save Project Settings
                          </button>
                        </div>
                      </div>

                      <div className="info-card info-card--dark">
                        <div className="palette-card__top">
                          <div>
                            <h3 className="studio-panel__title">Environment Variables</h3>
                            <p className="studio-panel__copy">Overrides merged into the generated build config.</p>
                          </div>
                          <button type="button" className="studio-link-button" onClick={handleAddEnvVarRow}>
                            Add Row
                          </button>
                        </div>
                        <div className="env-grid">
                          {projectSettings.envVarRows.length === 0 ? (
                            <div className="empty-state empty-state--dark">No custom environment variables yet.</div>
                          ) : projectSettings.envVarRows.map((row, index) => (
                            <div key={`${row.key}-${index}`} className="env-row">
                              <input
                                className="studio-input studio-input--dark"
                                placeholder="KEY"
                                value={row.key}
                                onChange={(event) => handleEnvVarChange(index, 'key', event.target.value)}
                              />
                              <input
                                className="studio-input studio-input--dark"
                                placeholder="value"
                                value={row.value}
                                onChange={(event) => handleEnvVarChange(index, 'value', event.target.value)}
                              />
                              <button type="button" className="studio-button studio-button--secondary studio-button--dark" onClick={() => handleRemoveEnvVarRow(index)}>
                                <Trash2 size={16} />
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {layout.activeRightSection === 'problems' && (
                    <div className="section-stack">
                      <div className="info-card info-card--dark">
                        <h3 className="studio-panel__title">Problems</h3>
                        <ProblemsPanel
                          issues={validationResult?.issues || []}
                          onSelectIssue={(issue) => {
                            if (issue.node_id) {
                              setSelectedNodeId(issue.node_id);
                              layoutHelpers.setFlag('activeRightSection', 'inspector');
                              focusNodeById(issue.node_id);
                            }
                          }}
                        />
                      </div>

                      <div className="info-card info-card--dark">
                        <h3 className="studio-panel__title">Framework Rules</h3>
                        <div className="issue-list">
                          {(catalog.framework_profile?.architecture_rules || []).map((rule) => (
                            <div key={rule} className="issue-card">
                              <p className="muted-copy" style={{ margin: 0 }}>{rule}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {layout.activeRightSection === 'run' && (
                    <div className="section-stack">
                      <div className="info-card info-card--dark">
                        <h3 className="studio-panel__title">Run & Preview</h3>
                        <RunDrawer
                          generationDetails={generationDetails}
                          onCopyValue={handleCopyValue}
                          onOpenUrl={handleOpenUrl}
                          onDownload={handleDownloadWorkspace}
                          onOpenPreview={handleOpenPreviewWorkspace}
                        />
                      </div>

                      <div className="info-card info-card--dark">
                        <h3 className="studio-panel__title">Generation History</h3>
                        <div className="history-list">
                          {generationHistory.length === 0 ? (
                            <div className="empty-state empty-state--dark">No generation runs recorded yet.</div>
                          ) : generationHistory.map((entry) => (
                            <button
                              key={entry.id}
                              type="button"
                              className="history-card history-card--dark"
                              onClick={() => {
                                layoutHelpers.setFlag('activeSidebarSection', 'explorer');
                                layoutHelpers.setFlag('explorerVisible', true);
                              }}
                            >
                              <div className="palette-card__top">
                                <div>
                                  <h4 className="workspace-item__title">{entry.status}</h4>
                                  <p className="workspace-item__meta">
                                    {entry.created_at ? new Date(entry.created_at).toLocaleString() : 'Unknown time'}
                                  </p>
                                </div>
                                <span className={`pill ${entry.status === 'success' ? '' : 'pill--neutral'}`}>{entry.status}</span>
                              </div>
                              {entry.error_message && <p className="muted-copy">{entry.error_message}</p>}
                            </button>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </aside>
            </Panel>
          </>
        )}
      </PanelGroup>
    </div>
  );
}
