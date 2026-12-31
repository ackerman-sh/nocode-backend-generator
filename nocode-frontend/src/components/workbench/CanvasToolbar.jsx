import React from 'react';
import {
  Focus,
  Grid2x2,
  LayoutPanelLeft,
  LayoutPanelTop,
  Lock,
  Redo2,
  SearchCheck,
  Undo2,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';

function ToolbarButton({ title, onClick, disabled = false, active = false, icon }) {
  return (
    <button
      type="button"
      className={`toolbar-button ${active ? 'toolbar-button--active' : ''}`}
      onClick={onClick}
      disabled={disabled}
      title={title}
      aria-label={title}
    >
      {icon}
    </button>
  );
}

export default function CanvasToolbar({
  canUndo,
  canRedo,
  focusMode,
  inspectMode,
  gridVisible,
  onUndo,
  onRedo,
  onToggleFocusMode,
  onToggleInspectMode,
  onToggleGrid,
  onFitView,
  onZoomIn,
  onZoomOut,
  onAutoArrange,
  onFocusSelected,
}) {
  return (
    <div className="canvas-toolbar">
      <div className="canvas-toolbar__group">
        <ToolbarButton title="Undo" onClick={onUndo} disabled={!canUndo} icon={<Undo2 size={15} />} />
        <ToolbarButton title="Redo" onClick={onRedo} disabled={!canRedo} icon={<Redo2 size={15} />} />
      </div>

      <div className="canvas-toolbar__group">
        <ToolbarButton title="Fit View" onClick={onFitView} icon={<SearchCheck size={15} />} />
        <ToolbarButton title="Zoom In" onClick={onZoomIn} icon={<ZoomIn size={15} />} />
        <ToolbarButton title="Zoom Out" onClick={onZoomOut} icon={<ZoomOut size={15} />} />
      </div>

      <div className="canvas-toolbar__group">
        <ToolbarButton title="Focus Selected" onClick={onFocusSelected} icon={<Focus size={15} />} />
        <ToolbarButton title="Auto Arrange" onClick={onAutoArrange} icon={<LayoutPanelTop size={15} />} />
      </div>

      <div className="canvas-toolbar__group">
        <ToolbarButton
          title="Toggle Focus Mode"
          onClick={onToggleFocusMode}
          active={focusMode}
          icon={<LayoutPanelLeft size={15} />}
        />
        <ToolbarButton
          title="Inspect Mode"
          onClick={onToggleInspectMode}
          active={inspectMode}
          icon={<Lock size={15} />}
        />
        <ToolbarButton
          title="Toggle Grid"
          onClick={onToggleGrid}
          active={gridVisible}
          icon={<Grid2x2 size={15} />}
        />
      </div>
    </div>
  );
}
