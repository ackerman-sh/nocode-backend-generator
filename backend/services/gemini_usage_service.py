from config.settings import active_config
from config.db_config import db_session_scope
from models.gemini_usage_log import GeminiUsageLog


class GeminiUsageService:
    HEALTHY_STATUSES = {'success'}
    DEGRADED_STATUSES = {'quota_exceeded', 'network_error'}

    def _configured_key_labels(self):
        labels = []
        for index, key in enumerate(active_config.GEMINI_API_KEYS or [], start=1):
            value = str(key or '').strip()
            if not value:
                continue
            labels.append(f"key-{index}-...{value[-4:]}")
        return labels

    def log_event(
        self,
        *,
        operation,
        model_name,
        api_key_label,
        api_key_index,
        status,
        prompt_tokens=0,
        completion_tokens=0,
        total_tokens=0,
        request_chars=0,
        response_chars=0,
        error_message=None,
        usage_payload=None,
        project_id=None,
        project_name=None,
    ):
        try:
            with db_session_scope() as db:
                db.add(
                    GeminiUsageLog(
                        project_id=project_id,
                        project_name=project_name,
                        operation=operation,
                        model_name=model_name,
                        api_key_label=api_key_label,
                        api_key_index=api_key_index,
                        status=status,
                        prompt_tokens=int(prompt_tokens or 0),
                        completion_tokens=int(completion_tokens or 0),
                        total_tokens=int(total_tokens or 0),
                        request_chars=int(request_chars or 0),
                        response_chars=int(response_chars or 0),
                        error_message=(str(error_message)[:4000] if error_message else None),
                        usage_payload=usage_payload or {},
                    )
                )
                db.commit()
        except Exception:
            return

    def recent_entries(self, limit=200):
        with db_session_scope() as db:
            rows = (
                db.query(GeminiUsageLog)
                .order_by(GeminiUsageLog.created_at.desc())
                .limit(limit)
                .all()
            )

        return [
            {
                "id": row.id,
                "project_id": row.project_id,
                "project_name": row.project_name,
                "operation": row.operation,
                "model_name": row.model_name,
                "api_key_label": row.api_key_label,
                "api_key_index": row.api_key_index,
                "status": row.status,
                "prompt_tokens": row.prompt_tokens,
                "completion_tokens": row.completion_tokens,
                "total_tokens": row.total_tokens,
                "request_chars": row.request_chars,
                "response_chars": row.response_chars,
                "error_message": row.error_message,
                "created_at": row.created_at,
            }
            for row in rows
        ]

    def summary(self, limit=200):
        rows = self.recent_entries(limit=limit)
        totals = {
            "requests": len(rows),
            "prompt_tokens": sum(row["prompt_tokens"] for row in rows),
            "completion_tokens": sum(row["completion_tokens"] for row in rows),
            "total_tokens": sum(row["total_tokens"] for row in rows),
            "request_chars": sum(row["request_chars"] for row in rows),
            "response_chars": sum(row["response_chars"] for row in rows),
        }

        by_status = {}
        by_key = {}
        by_model = {}
        model_requests = {}
        last_status_by_key = {}
        recent_failures = []
        for row in rows:
            by_status[row["status"]] = by_status.get(row["status"], 0) + 1
            key_summary = by_key.setdefault(row["api_key_label"], {
                "requests": 0,
                "total_tokens": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "last_status": row["status"],
                "last_used_at": row["created_at"],
                "health": "unknown",
            })
            key_summary["requests"] += 1
            key_summary["total_tokens"] += row["total_tokens"]
            key_summary["prompt_tokens"] += row["prompt_tokens"]
            key_summary["completion_tokens"] += row["completion_tokens"]
            key_summary["last_status"] = row["status"]
            key_summary["last_used_at"] = row["created_at"]
            by_model[row["model_name"]] = by_model.get(row["model_name"], {
                "requests": 0,
                "total_tokens": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
            })
            by_model[row["model_name"]]["requests"] += 1
            by_model[row["model_name"]]["total_tokens"] += row["total_tokens"]
            by_model[row["model_name"]]["prompt_tokens"] += row["prompt_tokens"]
            by_model[row["model_name"]]["completion_tokens"] += row["completion_tokens"]
            model_requests[row["model_name"]] = model_requests.get(row["model_name"], 0) + 1
            last_status_by_key[row["api_key_label"]] = row["status"]
            if row["status"] != 'success':
                recent_failures.append(row)

        configured_keys = self._configured_key_labels()
        used_keys = set(by_key)
        unused_keys = [label for label in configured_keys if label not in used_keys]

        key_health = {}
        for label in configured_keys:
            stats = by_key.get(label)
            if not stats:
                key_health[label] = {
                    "health": "unused",
                    "last_status": None,
                    "last_used_at": None,
                }
                continue

            status = stats["last_status"]
            if status in self.HEALTHY_STATUSES:
                health = "healthy"
            elif status in self.DEGRADED_STATUSES:
                health = "degraded"
            else:
                health = "error"

            stats["health"] = health
            key_health[label] = {
                "health": health,
                "last_status": status,
                "last_used_at": stats["last_used_at"],
            }

        return {
            "totals": totals,
            "by_status": by_status,
            "by_key": by_key,
            "by_model": by_model,
            "model_requests": model_requests,
            "configured_keys": configured_keys,
            "used_keys": sorted(used_keys),
            "unused_keys": unused_keys,
            "last_status_by_key": last_status_by_key,
            "key_health": key_health,
            "recent_failures": recent_failures[:25],
            "recent": rows,
        }
