"""JSON logging with request/job correlation and conservative redaction."""

import contextvars
import json
import logging
import os
import re
from datetime import datetime, timezone


request_id_context = contextvars.ContextVar("request_id", default=None)
job_id_context = contextvars.ContextVar("job_id", default=None)

_SECRET_PATTERN = re.compile(
    r"(?i)(password|passwd|authorization|jwt|token|api[_-]?key|secret)"
    r"""(["'=:\s]+)([^,\s}"']+)"""
)


def _redact(value: object) -> str:
    return _SECRET_PATTERN.sub(r"\1\2[REDACTED]", str(value))


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact(record.getMessage()),
        }
        request_id = getattr(record, "request_id", None) or request_id_context.get()
        job_id = getattr(record, "job_id", None) or job_id_context.get()
        if request_id:
            payload["request_id"] = request_id
        if job_id:
            payload["job_id"] = job_id
        for field in ("method", "path", "status_code", "duration_ms"):
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = _redact(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
