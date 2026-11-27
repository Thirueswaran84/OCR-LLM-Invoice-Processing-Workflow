import json
import logging
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):
    """Format application logs as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data, ensure_ascii=False, default=str)


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure centralized JSON logging for the application."""

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    handler_exists = any(
        getattr(handler, "_invoice_json_handler", False)
        for handler in root_logger.handlers
    )

    if not handler_exists:
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        handler._invoice_json_handler = True
        root_logger.addHandler(handler)

    return root_logger
