import React, { startTransition, useCallback, useDeferredValue, useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, ExternalLink, FolderOpen } from 'lucide-react';
import { Group as PanelGroup, Panel, Separator as PanelResizeHandle } from 'react-resizable-panels';

import '../Canvas.css';
import api, { getErrorMessage, getResponseData } from '../api';
import CodeViewer from '../components/workbench/CodeViewer';
import ExplorerTree from '../components/workbench/ExplorerTree';
import { buildFileTree, buildSearchResults, formatFileSize, isJsonFile, isMarkdownFile } from '../utils/workspace';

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

export default function WorkspacePreview() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const requestedPath = searchParams.get('path') || '';

  const [workspaceFiles, setWorkspaceFiles] = useState([]);
  const [workspaceFileCache, setWorkspaceFileCache] = useState({});
  const [workspacePreviousVersions, setWorkspacePreviousVersions] = useState({});
  const [openTabs, setOpenTabs] = useState([]);
  const [selectedPath, setSelectedPath] = useState('');
  const [statusMessage, setStatusMessage] = useState('Loading read-only workspace preview...');
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingFile, setIsLoadingFile] = useState(false);
  const [searchValue, setSearchValue] = useState('');
  const [expandedTreeIds, setExpandedTreeIds] = useState(() => new Set());
  const [previewMode, setPreviewMode] = useState('auto');
  const deferredSearchValue = useDeferredValue(searchValue);

  const ensureTab = useCallback((path) => {
    if (!path) {
      return;
    }
    setOpenTabs((currentTabs) => (currentTabs.includes(path) ? currentTabs : [...currentTabs, path]));
    setSelectedPath(path);
  }, []);

  const loadFileContent = useCallback(async (path, options = {}) => {
    const { force = false } = options;
    if (!path) {
      return '';
    }
    ensureTab(path);
    if (!force && workspaceFileCache[path]) {
      return workspaceFileCache[path];
    }
    setIsLoadingFile(true);
    try {
      const response = await api.get(`/generate/file/${projectId}`, {
        params: { path },
      });
      const data = getResponseData(response);
      const resolvedPath = data.path || path;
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
      ensureTab(resolvedPath);
      setStatusMessage(`Previewing ${resolvedPath}`);
      return nextContent;
    } catch (error) {
      setStatusMessage(`Failed to load file: ${getErrorMessage(error)}`);
      return '';
    } finally {
      setIsLoadingFile(false);
    }
  }, [ensureTab, projectId, workspaceFileCache]);

  const loadWorkspace = useCallback(async () => {
    setIsLoading(true);
    try {
      const response = await api.get(`/generate/files/${projectId}`);
      const files = getResponseData(response).files || [];
      setWorkspaceFiles(files);
      const preferredPath = findPreferredGeneratedPath(files, requestedPath);
      if (preferredPath) {
        ensureTab(preferredPath);
        await loadFileContent(preferredPath);
      } else {
        setStatusMessage('No generated files are available yet.');
      }
    } catch (error) {
      setStatusMessage(`Failed to load workspace preview: ${getErrorMessage(error)}`);
    } finally {
      setIsLoading(false);
    }
  }, [ensureTab, loadFileContent, projectId, requestedPath]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const fileTree = useMemo(
    () => buildFileTree(workspaceFiles, deferredSearchValue),
    [deferredSearchValue, workspaceFiles],
  );

  const searchResults = useMemo(
    () => buildSearchResults({ files: workspaceFiles, nodes: [], generationDetails: null, query: deferredSearchValue }),
    [deferredSearchValue, workspaceFiles],
  );

  const activeContent = selectedPath ? workspaceFileCache[selectedPath] || '' : '';
  const previousContent = selectedPath ? workspacePreviousVersions[selectedPath] || '' : '';
  const previewModes = [
    { key: 'auto', label: 'Auto' },
    { key: 'code', label: 'Code' },
    ...(isMarkdownFile(selectedPath) ? [{ key: 'preview', label: 'Preview' }] : []),
    ...(isJsonFile(selectedPath) ? [{ key: 'tree', label: 'JSON Tree' }] : []),
    ...(previousContent ? [{ key: 'diff', label: 'Diff' }] : []),
  ];

  return (
    <div className="studio-shell studio-shell--dark">
      <div className="studio-topbar studio-topbar--workbench">
        <div className="topbar-left">
          <button type="button" className="studio-back studio-back--dark" onClick={() => navigate(`/project/${projectId}`)}>
            <ArrowLeft size={16} />
            Back To Studio
          </button>
          <div className="studio-top-meta">
            <span className="studio-badge studio-badge--dark">Read-Only Preview</span>
            <span className="studio-badge studio-badge--dark">{projectId}</span>
          </div>
        </div>

        <div className="topbar-actions">
          <button type="button" className="topbar-icon-button" onClick={loadWorkspace} title="Refresh Preview">
            <ExternalLink size={15} />
          </button>
        </div>
      </div>

      <div className="status-banner status-banner--info">
        <FolderOpen size={18} />
        <span>{statusMessage}</span>
      </div>

      <PanelGroup orientation="horizontal" className="workbench-shell">
        <Panel defaultSize={22} minSize={16}>
          <aside className="sidebar-shell">
            <div className="sidebar-tabs">
              <button type="button" className="sidebar-tab sidebar-tab--active">Explorer</button>
            </div>
            <div className="sidebar-body">
              <ExplorerTree
                searchValue={searchValue}
                onSearchChange={(value) => startTransition(() => setSearchValue(value))}
                searchResults={searchResults}
                onSelectSearchResult={(result) => loadFileContent(result.value)}
                sections={[
                  {
                    id: 'files',
                    label: 'Files',
                    description: 'Generated backend package in a read-only explorer.',
                    items: fileTree,
                    emptyMessage: 'No generated files available.',
                  },
                ]}
                expandedSections={{ files: true }}
                expandedIds={expandedTreeIds}
                onToggleSection={() => {}}
                onToggleItem={(itemId) => {
                  setExpandedTreeIds((currentIds) => {
                    const nextIds = new Set(currentIds);
                    if (nextIds.has(itemId)) {
                      nextIds.delete(itemId);
                    } else {
                      nextIds.add(itemId);
                    }
                    return nextIds;
                  });
                }}
                onSelectItem={(item) => {
                  if (item.type === 'file') {
                    loadFileContent(item.path);
                  }
                }}
                selectedId={selectedPath ? `file:${selectedPath}` : ''}
              />
            </div>
          </aside>
        </Panel>

        <PanelResizeHandle className="workbench-resize-handle" />

        <Panel minSize={40}>
          <section className="preview-panel">
            <div className="preview-panel__header">
              <div>
                <h2 className="studio-panel__title">Workspace Code Preview</h2>
                <p className="studio-panel__copy">Standalone editor-style view for judges, demos, and read-only inspection.</p>
              </div>
              <div className="preview-panel__actions">
                {previewModes.map((mode) => (
                  <button
                    key={mode.key}
                    type="button"
                    className={`mode-chip ${previewMode === mode.key ? 'mode-chip--active' : ''}`}
                    onClick={() => setPreviewMode(mode.key)}
                  >
                    {mode.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="preview-tabs">
              {openTabs.length === 0 ? (
                <div className="tree-empty">Open a generated file to preview it.</div>
              ) : openTabs.map((path) => (
                <div key={path} className={`preview-tab ${selectedPath === path ? 'preview-tab--active' : ''}`}>
                  <button type="button" className="preview-tab__button" onClick={() => loadFileContent(path)}>
                    {path}
                  </button>
                </div>
              ))}
            </div>

            <div className="preview-meta">
              <span>{selectedPath || 'No file selected'}</span>
              {selectedPath && (
                <span>{formatFileSize(workspaceFiles.find((file) => file.path === selectedPath)?.size || 0)}</span>
              )}
            </div>

            <div className="preview-viewer">
              {isLoading || isLoadingFile ? (
                <div className="code-viewer__empty">Loading file content...</div>
              ) : (
                <CodeViewer
                  path={selectedPath}
                  content={activeContent}
                  previousContent={previousContent}
                  mode={previewMode}
                  readOnly
                />
              )}
            </div>
          </section>
        </Panel>
      </PanelGroup>
    </div>
  );
}
