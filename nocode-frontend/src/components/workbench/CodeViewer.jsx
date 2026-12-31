import React, { useMemo } from 'react';
import Editor, { DiffEditor } from '@monaco-editor/react';
import ReactMarkdown from 'react-markdown';

import { detectLanguage, isJsonFile, isMarkdownFile } from '../../utils/workspace';

const THEME_NAME = 'nocode-workbench';

function defineWorkbenchTheme(monaco) {
  monaco.editor.defineTheme(THEME_NAME, {
    base: 'vs-dark',
    inherit: true,
    rules: [
      { token: '', foreground: 'E6EDF7', background: '07111F' },
      { token: 'comment', foreground: '7A8CA6' },
      { token: 'keyword', foreground: '7CC7FF' },
      { token: 'string', foreground: 'B4F1D2' },
      { token: 'number', foreground: 'F6D06F' },
      { token: 'type', foreground: '8DB8FF' },
    ],
    colors: {
      'editor.background': '#07111F',
      'editor.foreground': '#E6EDF7',
      'editorLineNumber.foreground': '#5C7393',
      'editorLineNumber.activeForeground': '#CFE3FF',
      'editor.selectionBackground': '#123B66',
      'editor.inactiveSelectionBackground': '#102A47',
      'editor.lineHighlightBackground': '#0B1628',
      'editorCursor.foreground': '#8AD1FF',
      'editorIndentGuide.background1': '#0E2138',
      'editorIndentGuide.activeBackground1': '#1D4F82',
      'editorGutter.background': '#07111F',
      'editorWidget.background': '#0B1728',
    },
  });
}

function JsonTreeNode({ label, value, depth = 0 }) {
  const isObject = value && typeof value === 'object';

  return (
    <div className="json-tree-node" style={{ '--tree-depth': depth }}>
      <div className="json-tree-row">
        {label !== null && <span className="json-tree-key">{label}</span>}
        <span className={`json-tree-value json-tree-value--${Array.isArray(value) ? 'array' : typeof value}`}>
          {isObject ? (Array.isArray(value) ? `Array(${value.length})` : 'Object') : JSON.stringify(value)}
        </span>
      </div>
      {isObject && (
        <div className="json-tree-children">
          {Object.entries(value).map(([childKey, childValue]) => (
            <JsonTreeNode key={childKey} label={childKey} value={childValue} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

function JsonTreeView({ content }) {
  try {
    const parsed = JSON.parse(content || '{}');
    return (
      <div className="json-tree">
        <JsonTreeNode label={null} value={parsed} depth={0} />
      </div>
    );
  } catch (error) {
    return <div className="code-viewer__empty">JSON preview is unavailable because the file could not be parsed.</div>;
  }
}

function MarkdownView({ content }) {
  return (
    <div className="markdown-preview">
      <ReactMarkdown>{content || ''}</ReactMarkdown>
    </div>
  );
}

export default function CodeViewer({
  path = '',
  content = '',
  previousContent = '',
  mode = 'auto',
  readOnly = true,
}) {
  const effectiveMode = useMemo(() => {
    if (mode !== 'auto') {
      return mode;
    }
    if (isMarkdownFile(path)) {
      return 'preview';
    }
    if (isJsonFile(path)) {
      return 'tree';
    }
    return 'code';
  }, [mode, path]);

  if (!path) {
    return <div className="code-viewer__empty">Choose a generated file to preview its content.</div>;
  }

  if (effectiveMode === 'preview' && isMarkdownFile(path)) {
    return <MarkdownView content={content} />;
  }

  if (effectiveMode === 'tree' && isJsonFile(path)) {
    return <JsonTreeView content={content} />;
  }

  if (effectiveMode === 'diff') {
    if (!previousContent) {
      return <div className="code-viewer__empty">No previous version is available for diff view yet.</div>;
    }
    return (
      <DiffEditor
        height="100%"
        language={detectLanguage(path)}
        theme={THEME_NAME}
        original={previousContent}
        modified={content}
        beforeMount={defineWorkbenchTheme}
        options={{
          readOnly: true,
          renderSideBySide: true,
          minimap: { enabled: false },
          fontSize: 13,
          wordWrap: 'on',
          scrollBeyondLastLine: false,
        }}
      />
    );
  }

  return (
    <Editor
      height="100%"
      language={detectLanguage(path)}
      theme={THEME_NAME}
      beforeMount={defineWorkbenchTheme}
      value={content}
      options={{
        readOnly,
        minimap: { enabled: true },
        fontSize: 13,
        scrollBeyondLastLine: false,
        padding: { top: 16, bottom: 16 },
        tabSize: 2,
        wordWrap: 'on',
        renderLineHighlight: 'all',
        lineNumbersMinChars: 3,
        smoothScrolling: true,
        folding: true,
      }}
    />
  );
}
