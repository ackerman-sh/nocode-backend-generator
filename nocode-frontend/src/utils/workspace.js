const LANGUAGE_BY_EXTENSION = {
  '.py': 'python',
  '.js': 'javascript',
  '.jsx': 'javascript',
  '.ts': 'typescript',
  '.tsx': 'typescript',
  '.json': 'json',
  '.md': 'markdown',
  '.yml': 'yaml',
  '.yaml': 'yaml',
  '.toml': 'ini',
  '.ini': 'ini',
  '.cfg': 'ini',
  '.env': 'shell',
  '.sh': 'shell',
  '.ps1': 'powershell',
  '.html': 'html',
  '.css': 'css',
  '.txt': 'plaintext',
  '.http': 'http',
};

const TEMPLATE_GROUP_ORDER = [
  'foundation',
  'api',
  'data',
  'security',
  'storage',
  'performance',
  'integration',
  'experience',
  'delivery',
];

const TEMPLATE_GROUP_LABELS = {
  foundation: 'Foundation',
  api: 'API',
  data: 'Data',
  security: 'Security',
  storage: 'Storage',
  performance: 'Performance',
  integration: 'Integrations',
  experience: 'Experience',
  delivery: 'Delivery',
};

const MODULE_FAMILY_ORDER = [
  'skeleton',
  'server',
  'api',
  'data',
  'security',
  'storage',
  'cache',
  'integrations',
  'frontend',
  'observability',
  'delivery',
  'quality',
];

export function splitPath(path) {
  return String(path || '')
    .split('/')
    .filter(Boolean);
}

export function getFileExtension(path) {
  const filename = splitPath(path).pop() || '';
  const dotIndex = filename.lastIndexOf('.');
  if (dotIndex <= 0) {
    return '';
  }
  return filename.slice(dotIndex).toLowerCase();
}

export function detectLanguage(path) {
  const filename = splitPath(path).pop() || '';
  if (filename === 'Dockerfile') {
    return 'dockerfile';
  }
  if (filename === 'Makefile') {
    return 'makefile';
  }
  return LANGUAGE_BY_EXTENSION[getFileExtension(path)] || 'plaintext';
}

export function isMarkdownFile(path) {
  return getFileExtension(path) === '.md';
}

export function isJsonFile(path) {
  return getFileExtension(path) === '.json';
}

export function isPreviewableFile(path) {
  return Boolean(detectLanguage(path));
}

export function formatFileSize(bytes) {
  const size = Number(bytes) || 0;
  if (size < 1024) {
    return `${Math.max(1, size)} B`;
  }
  if (size < 1024 * 1024) {
    return `${Math.max(1, Math.round(size / 1024))} KB`;
  }
  return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}

export function buildFileTree(files, searchQuery = '') {
  const root = [];
  const folderMap = new Map();
  const normalizedSearch = String(searchQuery || '').trim().toLowerCase();

  const ensureFolder = (segments, depth) => {
    const key = segments.slice(0, depth + 1).join('/');
    if (folderMap.has(key)) {
      return folderMap.get(key);
    }

    const parent = depth === 0 ? null : ensureFolder(segments, depth - 1);
    const folder = {
      id: `folder:${key}`,
      type: 'folder',
      label: segments[depth],
      path: key,
      children: [],
    };

    if (parent) {
      parent.children.push(folder);
    } else {
      root.push(folder);
    }

    folderMap.set(key, folder);
    return folder;
  };

  for (const file of files || []) {
    const segments = splitPath(file.path);
    if (segments.length === 0) {
      continue;
    }

    const filename = segments[segments.length - 1];
    const parentFolder = segments.length > 1 ? ensureFolder(segments, segments.length - 2) : null;
    const fileNode = {
      id: `file:${file.path}`,
      type: 'file',
      label: filename,
      path: file.path,
      meta: {
        size: file.size || 0,
        modifiedAt: file.modified_at || null,
      },
    };

    if (parentFolder) {
      parentFolder.children.push(fileNode);
    } else {
      root.push(fileNode);
    }
  }

  const sortTree = (entries) => {
    entries.sort((left, right) => {
      if (left.type !== right.type) {
        return left.type === 'folder' ? -1 : 1;
      }
      return left.label.localeCompare(right.label);
    });
    for (const entry of entries) {
      if (entry.children) {
        sortTree(entry.children);
      }
    }
  };

  sortTree(root);

  if (!normalizedSearch) {
    return root;
  }

  const filterTree = (entries) => {
    const filtered = [];
    for (const entry of entries) {
      const matches = `${entry.label} ${entry.path}`.toLowerCase().includes(normalizedSearch);
      if (entry.children) {
        const children = filterTree(entry.children);
        if (matches || children.length > 0) {
          filtered.push({ ...entry, children });
        }
      } else if (matches) {
        filtered.push(entry);
      }
    }
    return filtered;
  };

  return filterTree(root);
}

export function buildArchitectureTree(nodes, searchQuery = '') {
  const normalizedSearch = String(searchQuery || '').trim().toLowerCase();
  const grouped = new Map();

  for (const node of nodes || []) {
    const type = node?.data?.node_type || 'other';
    if (!grouped.has(type)) {
      grouped.set(type, []);
    }
    grouped.get(type).push({
      id: `node:${node.id}`,
      type: 'node',
      label: node.data?.label || node.id,
      path: node.id,
      meta: {
        subtitle: node.data?.description || '',
      },
      raw: node,
    });
  }

  const tree = Array.from(grouped.entries())
    .sort(([left], [right]) => left.localeCompare(right))
    .map(([type, children]) => ({
      id: `group:${type}`,
      type: 'group',
      label: type,
      path: type,
      children: children.sort((left, right) => left.label.localeCompare(right.label)),
    }));

  if (!normalizedSearch) {
    return tree;
  }

  return tree
    .map((entry) => ({
      ...entry,
      children: (entry.children || []).filter((child) => {
        return `${child.label} ${child.meta?.subtitle || ''} ${entry.label}`.toLowerCase().includes(normalizedSearch);
      }),
    }))
    .filter((entry) => entry.children.length > 0 || entry.label.toLowerCase().includes(normalizedSearch));
}

export function buildTemplateTree(nodeTemplates, searchQuery = '') {
  const normalizedSearch = String(searchQuery || '').trim().toLowerCase();
  const grouped = new Map();

  for (const template of nodeTemplates || []) {
    const category = template.category || 'other';
    if (!grouped.has(category)) {
      grouped.set(category, []);
    }

    grouped.get(category).push({
      id: `template:${template.template_key}`,
      type: 'template',
      label: template.label,
      path: template.template_key,
      meta: {
        subtitle: template.description || '',
        badges: [template.node_type, template.multiple ? 'multi' : 'singleton'],
      },
      raw: template,
    });
  }

  const orderedCategories = Array.from(grouped.keys()).sort((left, right) => {
    const leftIndex = TEMPLATE_GROUP_ORDER.indexOf(left);
    const rightIndex = TEMPLATE_GROUP_ORDER.indexOf(right);
    return (leftIndex === -1 ? TEMPLATE_GROUP_ORDER.length : leftIndex)
      - (rightIndex === -1 ? TEMPLATE_GROUP_ORDER.length : rightIndex)
      || left.localeCompare(right);
  });

  const tree = orderedCategories.map((category) => ({
    id: `template-group:${category}`,
    type: 'group',
    label: TEMPLATE_GROUP_LABELS[category] || category,
    path: category,
    children: grouped.get(category).sort((left, right) => left.label.localeCompare(right.label)),
  }));

  if (!normalizedSearch) {
    return tree;
  }

  return tree
    .map((entry) => ({
      ...entry,
      children: entry.children.filter((child) => (
        `${entry.label} ${child.label} ${child.meta?.subtitle || ''} ${(child.meta?.badges || []).join(' ')}`
          .toLowerCase()
          .includes(normalizedSearch)
      )),
    }))
    .filter((entry) => entry.children.length > 0 || entry.label.toLowerCase().includes(normalizedSearch));
}

export function buildResolvedModuleTree(moduleDescriptors, searchQuery = '') {
  const normalizedSearch = String(searchQuery || '').trim().toLowerCase();
  const familyMap = new Map();
  const familyLabels = new Map();

  for (const descriptor of moduleDescriptors || []) {
    const family = descriptor.spec_family || 'quality';
    if (!familyMap.has(family)) {
      familyMap.set(family, new Map());
    }
    if (!familyLabels.has(family)) {
      familyLabels.set(family, descriptor.spec_family_label || family);
    }
    const familyNodes = familyMap.get(family);
    const nodeId = descriptor.node_id || descriptor.module_key;
    if (!familyNodes.has(nodeId)) {
      familyNodes.set(nodeId, {
        id: `module-node:${family}:${nodeId}`,
        type: 'group',
        label: descriptor.node_label || descriptor.node_type || nodeId,
        path: nodeId,
        meta: {
          subtitle: descriptor.node_type || '',
          nodeId,
        },
        children: [],
      });
    }

    familyNodes.get(nodeId).children.push({
      id: `module:${descriptor.node_id || 'global'}:${descriptor.module_key}`,
      type: 'module',
      label: descriptor.spec_name || descriptor.module_name || descriptor.module_key,
      path: descriptor.module_key,
      meta: {
        subtitle: descriptor.description || '',
        badges: [descriptor.module_name || '', descriptor.category || ''].filter(Boolean),
        nodeId: descriptor.node_id || null,
        targetFiles: descriptor.target_files || [],
      },
      raw: descriptor,
      children: (descriptor.target_files || []).map((path) => ({
        id: `module-file:${descriptor.module_key}:${path}`,
        type: 'file',
        label: splitPath(path).pop() || path,
        path,
        meta: {
          subtitle: path,
          nodeId: descriptor.node_id || null,
          moduleKey: descriptor.module_key,
        },
        raw: descriptor,
      })),
    });
  }

  const tree = MODULE_FAMILY_ORDER
    .filter((family) => familyMap.has(family))
    .map((family) => ({
      id: `module-family:${family}`,
      type: 'group',
      label: familyLabels.get(family) || family,
      path: family,
      children: Array.from(familyMap.get(family).values())
        .map((nodeGroup) => ({
          ...nodeGroup,
          children: (nodeGroup.children || []).sort((left, right) => left.label.localeCompare(right.label)),
        }))
        .sort((left, right) => left.label.localeCompare(right.label)),
    }));

  if (!normalizedSearch) {
    return tree;
  }

  const filterTree = (entries) => {
    const filtered = [];
    for (const entry of entries) {
      const matches = `${entry.label} ${entry.path} ${entry.meta?.subtitle || ''} ${(entry.meta?.badges || []).join(' ')}`
        .toLowerCase()
        .includes(normalizedSearch);
      const children = Array.isArray(entry.children) ? filterTree(entry.children) : [];
      if (matches || children.length > 0) {
        filtered.push({ ...entry, children });
      }
    }
    return filtered;
  };

  return filterTree(tree);
}

export function buildSearchResults({ files = [], nodes = [], moduleDescriptors = [], generationDetails = null, query = '' }) {
  const normalizedQuery = String(query || '').trim().toLowerCase();
  if (!normalizedQuery) {
    return [];
  }

  const results = [];

  for (const file of files) {
    if (`${file.path}`.toLowerCase().includes(normalizedQuery)) {
      results.push({
        id: `result:file:${file.path}`,
        kind: 'file',
        label: file.path,
        description: 'Generated file',
        value: file.path,
      });
    }
  }

  for (const node of nodes) {
    const label = node?.data?.label || node.id;
    const description = node?.data?.description || '';
    const haystack = `${label} ${description} ${node?.data?.node_type || ''}`;
    if (haystack.toLowerCase().includes(normalizedQuery)) {
      results.push({
        id: `result:node:${node.id}`,
        kind: 'node',
        label,
        description: node?.data?.node_type || 'node',
        value: node.id,
      });
    }
  }

  for (const descriptor of moduleDescriptors) {
    const targetFiles = descriptor.target_files || [];
    const haystack = [
      descriptor.spec_family_label,
      descriptor.spec_name,
      descriptor.module_key,
      descriptor.description,
      descriptor.node_label,
      descriptor.node_type,
      ...targetFiles,
    ].join(' ');
    if (haystack.toLowerCase().includes(normalizedQuery)) {
      results.push({
        id: `result:module:${descriptor.module_key}:${descriptor.node_id || 'global'}`,
        kind: 'module',
        label: `${descriptor.spec_family_label || descriptor.spec_family}: ${descriptor.spec_name || descriptor.module_name}`,
        description: descriptor.node_label || descriptor.module_key,
        value: descriptor.module_key,
        nodeId: descriptor.node_id || null,
      });
    }
  }

  const runProfile = generationDetails?.run_profile || {};
  for (const [key, value] of Object.entries(runProfile)) {
    if (value && `${key} ${value}`.toLowerCase().includes(normalizedQuery)) {
      results.push({
        id: `result:run:${key}`,
        kind: 'run',
        label: key,
        description: String(value),
        value: key,
      });
    }
  }

  return results.slice(0, 24);
}
