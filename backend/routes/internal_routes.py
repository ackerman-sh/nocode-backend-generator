import html

from flask import Blueprint, Response, current_app

from decorators.auth_decorators import login_required
from services.gemini_usage_service import GeminiUsageService
from services.response_service import error_response, success_response


internal_bp = Blueprint('internal', __name__)
usage_service = GeminiUsageService()


def _dashboard_key_matches(candidate):
    expected = current_app.config.get('GEMINI_USAGE_DASHBOARD_KEY', '')
    return bool(expected) and candidate == expected


@internal_bp.route('/api/internal/gemini-usage/<dashboard_key>', methods=['GET'])
@login_required
def gemini_usage_json(dashboard_key):
    if not _dashboard_key_matches(dashboard_key):
        return error_response("Dashboard not found", status=404, code='dashboard_not_found')

    return success_response(data=usage_service.summary(limit=500), status=200)


@internal_bp.route('/internal/gemini-usage/<dashboard_key>', methods=['GET'])
@login_required
def gemini_usage_dashboard(dashboard_key):
    if not _dashboard_key_matches(dashboard_key):
        return error_response("Dashboard not found", status=404, code='dashboard_not_found')

    payload = usage_service.summary(limit=500)
    totals = payload["totals"]
    rows = payload["recent"]
    configured_keys = payload["configured_keys"]
    unused_keys = payload["unused_keys"]
    by_key = payload["by_key"]
    by_model = payload["by_model"]
    key_health = payload["key_health"]
    recent_failures = payload["recent_failures"]

    table_rows = "\n".join(
        f"""
        <tr>
          <td>{html.escape(str(row['created_at'] or ''))}</td>
          <td>{html.escape(row['operation'])}</td>
          <td>{html.escape(row['model_name'])}</td>
          <td>{html.escape(row['api_key_label'])}</td>
          <td>{html.escape(row['status'])}</td>
          <td>{row['prompt_tokens']}</td>
          <td>{row['completion_tokens']}</td>
          <td>{row['total_tokens']}</td>
          <td>{row['request_chars']}</td>
          <td>{row['response_chars']}</td>
          <td>{html.escape(row['project_name'] or '')}</td>
          <td>{html.escape((row['error_message'] or '')[:160])}</td>
        </tr>
        """
        for row in rows
    )

    key_rows = "\n".join(
        f"""
        <tr>
          <td>{html.escape(label)}</td>
          <td>{stats['requests']}</td>
          <td>{stats['prompt_tokens']}</td>
          <td>{stats['completion_tokens']}</td>
          <td>{stats['total_tokens']}</td>
          <td>{html.escape(str(stats.get('health') or 'unknown'))}</td>
          <td>{html.escape(str(stats['last_status']))}</td>
          <td>{html.escape(str(stats['last_used_at'] or ''))}</td>
        </tr>
        """
        for label, stats in by_key.items()
    )

    model_rows = "\n".join(
        f"""
        <tr>
          <td>{html.escape(model_name)}</td>
          <td>{stats['requests']}</td>
          <td>{stats['prompt_tokens']}</td>
          <td>{stats['completion_tokens']}</td>
          <td>{stats['total_tokens']}</td>
        </tr>
        """
        for model_name, stats in by_model.items()
    )

    failure_rows = "\n".join(
        f"""
        <tr>
          <td>{html.escape(str(row['created_at'] or ''))}</td>
          <td>{html.escape(row['model_name'])}</td>
          <td>{html.escape(row['api_key_label'])}</td>
          <td>{html.escape(row['status'])}</td>
          <td>{html.escape((row['error_message'] or '')[:200])}</td>
        </tr>
        """
        for row in recent_failures
    )

    html_body = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Gemini Usage Dashboard</title>
    <style>
      body {{ font-family: Arial, sans-serif; margin: 24px; background: #0f172a; color: #e2e8f0; }}
      .cards {{ display: grid; grid-template-columns: repeat(5, minmax(120px, 1fr)); gap: 12px; margin-bottom: 20px; }}
      .card {{ background: #111827; border: 1px solid #334155; border-radius: 12px; padding: 14px; }}
      .card h2 {{ margin: 0 0 8px; font-size: 12px; color: #94a3b8; text-transform: uppercase; }}
      .card p {{ margin: 0; font-size: 22px; font-weight: 700; }}
      table {{ width: 100%; border-collapse: collapse; background: #111827; }}
      th, td {{ border: 1px solid #334155; padding: 8px; vertical-align: top; font-size: 12px; }}
      th {{ background: #1e293b; position: sticky; top: 0; }}
      .meta {{ margin-bottom: 16px; color: #94a3b8; }}
      .section {{ margin-top: 24px; }}
      .pill {{ display: inline-block; margin-right: 8px; margin-bottom: 8px; padding: 6px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155; font-size: 12px; }}
      a {{ color: #38bdf8; }}
    </style>
  </head>
  <body>
    <h1>Gemini Usage Dashboard</h1>
    <p class="meta">Hidden route key accepted. JSON endpoint: <code>/api/internal/gemini-usage/{html.escape(dashboard_key)}</code></p>
    <div class="cards">
      <div class="card"><h2>Requests</h2><p>{totals['requests']}</p></div>
      <div class="card"><h2>Prompt Tokens</h2><p>{totals['prompt_tokens']}</p></div>
      <div class="card"><h2>Completion Tokens</h2><p>{totals['completion_tokens']}</p></div>
      <div class="card"><h2>Total Tokens</h2><p>{totals['total_tokens']}</p></div>
      <div class="card"><h2>Total Chars</h2><p>{totals['request_chars'] + totals['response_chars']}</p></div>
    </div>
    <div class="section">
      <h2>Configured Keys</h2>
      {''.join(f'<span class="pill">{html.escape(label)}</span>' for label in configured_keys) or '<p>No keys configured.</p>'}
    </div>
    <div class="section">
      <h2>Unused Keys</h2>
      {''.join(f'<span class="pill">{html.escape(label)}</span>' for label in unused_keys) or '<p>Every configured key has at least one usage event.</p>'}
    </div>
    <div class="section">
      <h2>Key Health</h2>
      {''.join(f'<span class="pill">{html.escape(label)}: {html.escape(info["health"])}</span>' for label, info in key_health.items()) or '<p>No key health data available.</p>'}
    </div>
    <div class="section">
      <h2>Per-Key Summary</h2>
      <table>
        <thead>
          <tr>
            <th>API Key</th>
            <th>Requests</th>
            <th>Prompt</th>
            <th>Completion</th>
            <th>Total</th>
            <th>Health</th>
            <th>Last Status</th>
            <th>Last Used</th>
          </tr>
        </thead>
        <tbody>
          {key_rows}
        </tbody>
      </table>
    </div>
    <div class="section">
      <h2>Per-Model Summary</h2>
      <table>
        <thead>
          <tr>
            <th>Model</th>
            <th>Requests</th>
            <th>Prompt</th>
            <th>Completion</th>
            <th>Total</th>
          </tr>
        </thead>
        <tbody>
          {model_rows}
        </tbody>
      </table>
    </div>
    <div class="section">
      <h2>Recent Failures</h2>
      <table>
        <thead>
          <tr>
            <th>Created</th>
            <th>Model</th>
            <th>API Key</th>
            <th>Status</th>
            <th>Error</th>
          </tr>
        </thead>
        <tbody>
          {failure_rows or '<tr><td colspan="5">No recent Gemini failures.</td></tr>'}
        </tbody>
      </table>
    </div>
    <div class="section">
      <h2>Recent Usage</h2>
    </div>
    <table>
      <thead>
        <tr>
          <th>Created</th>
          <th>Operation</th>
          <th>Model</th>
          <th>API Key</th>
          <th>Status</th>
          <th>Prompt</th>
          <th>Completion</th>
          <th>Total</th>
          <th>Req Chars</th>
          <th>Res Chars</th>
          <th>Project</th>
          <th>Error</th>
        </tr>
      </thead>
      <tbody>
        {table_rows}
      </tbody>
    </table>
  </body>
</html>"""

    return Response(html_body, mimetype='text/html')
