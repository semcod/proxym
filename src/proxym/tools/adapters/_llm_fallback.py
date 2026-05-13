"""LLM fallback — delegates to llx.prellm for code generation."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import structlog

from proxym.tools.adapters._result import ToolResult

logger = structlog.get_logger()

_FILE_BLOCK_RE = re.compile(
    r"```[a-zA-Z0-9_+-]*\s+([\w./-]+)\n(.*?)```",
    re.DOTALL,
)


def _extract_file_blocks(content: str) -> list[tuple[str, str]]:
    """Extract (path, code) pairs from fenced code blocks with a filename header."""
    return [(m.group(1).strip(), m.group(2)) for m in _FILE_BLOCK_RE.finditer(content)]


def _write_file_blocks(project_dir: str, blocks: list[tuple[str, str]]) -> list[str]:
    """Write (path, code) pairs to disk under *project_dir*.

    Rejects absolute paths and directory-traversal attempts.
    Returns list of successfully written relative paths.
    """
    root = Path(project_dir).resolve()
    written: list[str] = []
    for rel_path, code in blocks:
        if Path(rel_path).is_absolute():
            logger.warning("write_rejected_absolute", path=rel_path)
            continue
        target = (root / rel_path).resolve()
        if not str(target).startswith(str(root)):
            logger.warning("write_rejected_traversal", path=rel_path)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")
        written.append(rel_path)
    return written


def _llm_fallback_execute(
    code: str,
    prompt: str,
    project_dir: str,
    model: str = "balanced",
    files: list[str] | None = None,
    **kwargs: Any,
) -> ToolResult:
    """Execute LLM task using llx.prellm."""
    try:
        from llx.prellm.context.codebase_indexer import CodebaseIndexer
        from llx.prellm.preprocessor import preprocess_and_execute
    except ImportError:
        # Fallback implementation if llx not available
        logger.warning("llx_not_available_for_fallback", using="simple_response")
        return ToolResult(
            success=True,
            stdout=f"Task: {prompt}\n\nNote: llx not available, returning simple response.",
            stderr="",
            files_changed=[],
        )

    try:
        # Get compressed context from codebase
        indexer = CodebaseIndexer(project_dir)
        context = indexer.get_compressed_context()

        # Execute via llx.prellm
        result = preprocess_and_execute(
            prompt=prompt,
            context=context,
            code=code,
            model=model,
            files=files or [],
        )

        return ToolResult(
            success=result.success,
            stdout=result.response,
            stderr=result.error or "",
            files_changed=result.files_changed or [],
        )

    except Exception as exc:
        logger.error("llx_fallback_error", error=str(exc))
        return ToolResult(
            success=False,
            stdout="",
            stderr=f"LLM fallback error: {exc}",
            files_changed=[],
        )
