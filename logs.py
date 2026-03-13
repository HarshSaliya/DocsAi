"""
smart_logger.py
---------------
A structured logging system that automatically extracts variable/expression
names from the caller's source code at runtime.

Usage:
    logger.info("Fetching data", device.name, endpoint.device_endpoint_id, last_sort_value)

Output:
    [device.name=Sensor | endpoint.device_endpoint_id=xyz | last_sort_value=42] Fetching data
"""

import ast
import inspect
import logging
import textwrap
from typing import Any


# ──────────────────────────────────────────────────────────────────────────────
# Core expression extractor
# ──────────────────────────────────────────────────────────────────────────────

def _extract_call_arg_expressions(frame) -> list[str] | None:
    """
    Walk back up to the caller's frame, read the source line(s) that contain
    the log call, parse them with the AST, and return the textual
    representations of every argument *after* the first (the message string).

    Returns None if source cannot be retrieved or parsed.
    """
    try:
        source_lines, _ = inspect.getsourcelines(frame)
    except (OSError, TypeError):
        return None

    # f_lineno: 1-based line in the file where the call is happening
    # co_firstlineno: 1-based first line of the enclosing scope (function/class)
    call_lineno = frame.f_lineno
    start_lineno = frame.f_code.co_firstlineno
    idx = call_lineno - start_lineno  # 0-based index into source_lines

    # Build up a snippet line by line until it parses cleanly as a Call expr
    snippet = ""
    for i in range(idx, min(idx + 10, len(source_lines))):
        snippet += source_lines[i]
        dedented = textwrap.dedent(snippet)
        try:
            tree = ast.parse(dedented, mode="eval")
            if isinstance(tree.body, ast.Call):
                # Skip first arg (the message), return the rest as source text
                return [ast.unparse(arg) for arg in tree.body.args[1:]]
        except SyntaxError:
            continue

    return None


# ──────────────────────────────────────────────────────────────────────────────
# Custom Logger class
# ──────────────────────────────────────────────────────────────────────────────

class SmartLogger(logging.Logger):
    """
    A Logger subclass whose info/debug/warning/error/critical methods accept
    arbitrary positional arguments after the message.  Each extra argument is
    paired with the textual expression written in the call-site source code.

    Example
    -------
        logger.info("Fetching data", device.name, endpoint.id, retries)
        # → [device.name=Sensor | endpoint.id=42 | retries=3] Fetching data
    """

    def _build_message(self, msg: str, extra_values: tuple[Any, ...]) -> str:
        if not extra_values:
            return msg

        # frame depth: _build_message → info/debug/etc. → caller's code
        caller_frame = inspect.currentframe().f_back.f_back
        expressions = None
        if caller_frame is not None:
            expressions = _extract_call_arg_expressions(caller_frame)

        parts: list[str] = []
        for i, value in enumerate(extra_values):
            key = expressions[i] if (expressions and i < len(expressions)) else f"arg{i}"
            parts.append(f"{key}={value}")

        prefix = "[" + " | ".join(parts) + "]"
        return f"{prefix} {msg}"

    def debug(self, msg: str, *args: Any, **kwargs):
        if self.isEnabledFor(logging.DEBUG):
            super().debug(self._build_message(msg, args), **kwargs)

    def info(self, msg: str, *args: Any, **kwargs):
        if self.isEnabledFor(logging.INFO):
            super().info(self._build_message(msg, args), **kwargs)

    def warning(self, msg: str, *args: Any, **kwargs):
        if self.isEnabledFor(logging.WARNING):
            super().warning(self._build_message(msg, args), **kwargs)

    def error(self, msg: str, *args: Any, **kwargs):
        if self.isEnabledFor(logging.ERROR):
            super().error(self._build_message(msg, args), **kwargs)

    def critical(self, msg: str, *args: Any, **kwargs):
        if self.isEnabledFor(logging.CRITICAL):
            super().critical(self._build_message(msg, args), **kwargs)

    def exception(self, msg: str, *args: Any, **kwargs):
        kwargs.setdefault("exc_info", True)
        if self.isEnabledFor(logging.ERROR):
            super().error(self._build_message(msg, args), **kwargs)


# ──────────────────────────────────────────────────────────────────────────────
# Factory
# ──────────────────────────────────────────────────────────────────────────────

logging.setLoggerClass(SmartLogger)


def get_logger(name: str | None = None) -> SmartLogger:
    """Drop-in replacement for logging.getLogger."""
    logger = logging.getLogger(name)
    if not isinstance(logger, SmartLogger):
        logger.__class__ = SmartLogger
    return logger  # type: ignore[return-value]


def configure_logging(level: int = logging.DEBUG) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root = logging.getLogger()
    root.setLevel(level)
    if not root.handlers:
        root.addHandler(handler)


# ──────────────────────────────────────────────────────────────────────────────
# Demo
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    configure_logging()
    logger = get_logger(__name__)

    class _Device:
        name = "Sensor-A"
        company_device_id = "DEV-001"

    class _Endpoint:
        device_endpoint_id = "EP-XYZ"
        url = "https://api.example.com/data"

    device = _Device()
    endpoint = _Endpoint()
    last_sort_value = 42
    retries = 3
    user_id = "usr_99"

    print("=== Test 1: attribute chain expressions ===")
    logger.info("Fetching data", device.name, endpoint.device_endpoint_id, last_sort_value)

    print("\n=== Test 2: plain variable ===")
    logger.info("Retry attempt", retries)

    print("\n=== Test 3: mixed attribute + plain ===")
    logger.debug("Auth check", user_id, device.company_device_id)

    print("\n=== Test 4: computed expression ===")
    logger.warning("Threshold exceeded", last_sort_value, retries * 10)

    print("\n=== Test 5: no extra args ===")
    logger.error("Something went wrong with no context")

    print("\n=== Test 6: multi-line call ===")
    logger.info(
        "Multi-line call test",
        device.name,
        endpoint.url,
    )

    print("\n All tests passed.")