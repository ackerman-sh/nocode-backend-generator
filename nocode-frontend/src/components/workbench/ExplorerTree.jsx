import React from 'react';
import {
  Boxes,
  ChevronDown,
  ChevronRight,
  FileCode2,
  Folder,
  FolderOpen,
  Layers3,
  Search,
} from 'lucide-react';

function TreeRow({
  item,
  depth,
  expandedIds,
  onToggleItem,
  onSelectItem,
  selectedId,
  onDragStartItem,
}) {
  const isBranch = Array.isArray(item.children);
  const isExpanded = expandedIds.has(item.id);
  const isActive = selectedId === item.id;

  return (
    <div className="tree-row-group">
      <button
        type="button"
        className={`tree-row ${isActive ? 'tree-row--active' : ''}`}
        style={{ '--tree-depth': depth }}
        draggable={Boolean(onDragStartItem && item.type === 'template')}
        onDragStart={(event) => onDragStartItem?.(event, item)}
        onClick={() => {
          if (isBranch) {
            onToggleItem(item.id);
          }
          onSelectItem(item);
        }}
      >
        <span className="tree-row__caret">
          {isBranch ? (isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />) : null}
        </span>
        <span className="tree-row__icon">
          {item.type === 'folder' || item.type === 'group'
            ? (isExpanded ? <FolderOpen size={14} /> : <Folder size={14} />)
            : item.type === 'node'
              ? <Layers3 size={14} />
              : item.type === 'module' || item.type === 'template'
                ? <Boxes size={14} />
              : <FileCode2 size={14} />}
        </span>
        <span className="tree-row__content">
          <span className="tree-row__label">{item.label}</span>
          {item.meta?.subtitle && <span className="tree-row__meta">{item.meta.subtitle}</span>}
          {item.meta?.badges?.length > 0 && (
            <span className="tree-row__badges">
              {item.meta.badges.map((badge) => (
                <span key={badge} className="tree-row__badge">{badge}</span>
              ))}
            </span>
          )}
        </span>
      </button>

      {isBranch && isExpanded && (
        <div className="tree-row__children">
          {item.children.map((child) => (
            <TreeRow
              key={child.id}
              item={child}
              depth={depth + 1}
              expandedIds={expandedIds}
              onToggleItem={onToggleItem}
              onSelectItem={onSelectItem}
              selectedId={selectedId}
              onDragStartItem={onDragStartItem}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ExplorerSection({
  section,
  expandedSections,
  onToggleSection,
  expandedIds,
  onToggleItem,
  onSelectItem,
  selectedId,
  onDragStartItem,
}) {
  const isOpen = expandedSections[section.id] !== false;

  return (
    <section className="workbench-section">
      <button
        type="button"
        className="workbench-section__header"
        onClick={() => onToggleSection(section.id)}
      >
        <span className="workbench-section__title">{section.label}</span>
        {isOpen ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
      </button>

      {isOpen && (
        <div className="workbench-section__body">
          {section.description && <p className="workbench-section__copy">{section.description}</p>}
          {section.emptyMessage && (!section.items || section.items.length === 0) ? (
            <div className="tree-empty">{section.emptyMessage}</div>
          ) : section.render ? (
            section.render()
          ) : (
            <div className="tree-list">
              {(section.items || []).map((item) => (
                <TreeRow
                  key={item.id}
                  item={item}
                  depth={0}
                  expandedIds={expandedIds}
                  onToggleItem={onToggleItem}
                  onSelectItem={onSelectItem}
                  selectedId={selectedId}
                  onDragStartItem={onDragStartItem}
                />
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}

export default function ExplorerTree({
  searchValue,
  onSearchChange,
  searchInputRef,
  searchResults = [],
  onSelectSearchResult,
  sections = [],
  expandedSections = {},
  expandedIds = new Set(),
  onToggleSection,
  onToggleItem,
  onSelectItem,
  selectedId,
  onDragStartItem,
}) {
  return (
    <div className="explorer-tree">
      <div className="explorer-search">
        <Search size={14} />
        <input
          ref={searchInputRef}
          type="text"
          value={searchValue}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Search files, nodes, endpoints..."
        />
      </div>

      {searchValue.trim() && (
        <section className="workbench-section">
          <div className="workbench-section__header workbench-section__header--static">
            <span className="workbench-section__title">Quick Results</span>
          </div>
          <div className="workbench-section__body">
            {searchResults.length === 0 ? (
              <div className="tree-empty">No matching files, nodes, or run actions found.</div>
            ) : (
              <div className="tree-list">
                {searchResults.map((result) => (
                  <button
                    key={result.id}
                    type="button"
                    className="tree-row"
                    onClick={() => onSelectSearchResult(result)}
                  >
                    <span className="tree-row__caret" />
                    <span className="tree-row__icon">
                      {result.kind === 'node' ? <Layers3 size={14} /> : result.kind === 'module' ? <Boxes size={14} /> : <FileCode2 size={14} />}
                    </span>
                    <span className="tree-row__content">
                      <span className="tree-row__label">{result.label}</span>
                      {result.description && <span className="tree-row__meta">{result.description}</span>}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>
        </section>
      )}

      {sections.map((section) => (
        <ExplorerSection
          key={section.id}
          section={section}
          expandedSections={expandedSections}
          onToggleSection={onToggleSection}
          expandedIds={expandedIds}
          onToggleItem={onToggleItem}
          onSelectItem={onSelectItem}
          selectedId={selectedId}
          onDragStartItem={onDragStartItem}
        />
      ))}
    </div>
  );
}
