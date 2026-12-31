import React from 'react';
import { AlertCircle, AlertTriangle, CircleCheckBig } from 'lucide-react';

function severityIcon(severity) {
  if (severity === 'error') {
    return <AlertCircle size={15} />;
  }
  if (severity === 'warning') {
    return <AlertTriangle size={15} />;
  }
  return <CircleCheckBig size={15} />;
}

export default function ProblemsPanel({ issues = [], onSelectIssue }) {
  return (
    <div className="problems-panel">
      {issues.length === 0 ? (
        <div className="tree-empty">No active architecture problems. Validation results will appear here.</div>
      ) : (
        <div className="problems-list">
          {issues.map((issue, index) => (
            <button
              key={`${issue.code}-${index}`}
              type="button"
              className={`problem-item problem-item--${issue.severity || 'info'}`}
              onClick={() => onSelectIssue(issue)}
            >
              <span className="problem-item__icon">{severityIcon(issue.severity)}</span>
              <span className="problem-item__content">
                <strong>{issue.code}</strong>
                <span>{issue.message}</span>
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
