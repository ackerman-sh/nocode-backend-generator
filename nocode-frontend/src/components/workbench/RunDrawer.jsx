import React from 'react';
import { Copy, ExternalLink, FolderDown, Play } from 'lucide-react';

function ActionButton({ label, onClick, icon, disabled = false }) {
  return (
    <button type="button" className="action-button" onClick={onClick} disabled={disabled}>
      {icon}
      <span>{label}</span>
    </button>
  );
}

export default function RunDrawer({
  generationDetails,
  onCopyValue,
  onOpenUrl,
  onDownload,
  onOpenPreview,
}) {
  const runProfile = generationDetails?.run_profile || null;
  const aiFailureReason = generationDetails?.ai_failure_reason
    ? String(generationDetails.ai_failure_reason).replace(/_/g, ' ')
    : '';
  const aiFailureMessage = generationDetails?.ai_error
    ? String(generationDetails.ai_error).replace(/\s+/g, ' ').trim()
    : '';

  return (
    <div className="run-drawer">
      {!generationDetails ? (
        <div className="tree-empty">Generate a backend package to unlock run commands, URLs, and preview actions.</div>
      ) : (
        <>
          <div className="run-drawer__actions">
            <ActionButton label="Export ZIP" onClick={onDownload} icon={<FolderDown size={14} />} />
            <ActionButton label="Open Read-Only Preview" onClick={onOpenPreview} icon={<ExternalLink size={14} />} />
          </div>

          <div className="run-drawer__cards">
            <div className="run-card">
              <span className="run-card__label">Generation Status</span>
              <strong>{generationDetails.status || 'prepared'}</strong>
              <span className="run-card__meta">{generationDetails.ai_overlay_status || 'disabled'}</span>
            </div>

            {(generationDetails?.model_used || generationDetails?.review_model_used) && (
              <div className="run-card">
                <span className="run-card__label">AI Models</span>
                <code>{generationDetails.model_used || 'not recorded'}</code>
                {generationDetails.review_model_used && (
                  <span className="run-card__meta">Review: {generationDetails.review_model_used}</span>
                )}
              </div>
            )}

            {generationDetails?.ai_overlay_status === 'failed' && (
              <div className="run-card">
                <span className="run-card__label">AI Overlay Failure</span>
                <strong>{aiFailureReason || 'provider error'}</strong>
                {aiFailureMessage && <span className="run-card__meta">{aiFailureMessage}</span>}
              </div>
            )}

            {runProfile?.setup_script && (
              <div className="run-card">
                <span className="run-card__label">Local Setup</span>
                <code>{runProfile.setup_script}</code>
                <div className="run-card__actions">
                  <ActionButton label="Copy" onClick={() => onCopyValue(runProfile.setup_script)} icon={<Copy size={14} />} />
                </div>
              </div>
            )}

            {runProfile?.docker_run_command && (
              <div className="run-card">
                <span className="run-card__label">Docker</span>
                <code>{runProfile.docker_run_command}</code>
                <div className="run-card__actions">
                  <ActionButton label="Copy" onClick={() => onCopyValue(runProfile.docker_run_command)} icon={<Copy size={14} />} />
                </div>
              </div>
            )}

            {runProfile?.health_url && (
              <div className="run-card">
                <span className="run-card__label">Health URL</span>
                <code>{runProfile.health_url}</code>
                <div className="run-card__actions">
                  <ActionButton label="Open" onClick={() => onOpenUrl(runProfile.health_url)} icon={<Play size={14} />} />
                  <ActionButton label="Copy" onClick={() => onCopyValue(runProfile.health_url)} icon={<Copy size={14} />} />
                </div>
              </div>
            )}

            {runProfile?.meta_url && (
              <div className="run-card">
                <span className="run-card__label">Metadata URL</span>
                <code>{runProfile.meta_url}</code>
                <div className="run-card__actions">
                  <ActionButton label="Open" onClick={() => onOpenUrl(runProfile.meta_url)} icon={<Play size={14} />} />
                  <ActionButton label="Copy" onClick={() => onCopyValue(runProfile.meta_url)} icon={<Copy size={14} />} />
                </div>
              </div>
            )}

            {runProfile?.app_url && (
              <div className="run-card">
                <span className="run-card__label">Demo App URL</span>
                <code>{runProfile.app_url}</code>
                <div className="run-card__actions">
                  <ActionButton label="Open" onClick={() => onOpenUrl(runProfile.app_url)} icon={<Play size={14} />} />
                  <ActionButton label="Copy" onClick={() => onCopyValue(runProfile.app_url)} icon={<Copy size={14} />} />
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
