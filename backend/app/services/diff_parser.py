"""Parse unified diffs from GitHub PRs into structured data."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DiffLine:
    """A single line within a diff hunk."""

    content: str
    old_lineno: int | None
    new_lineno: int | None
    is_addition: bool = False
    is_deletion: bool = False
    is_context: bool = False


@dataclass(frozen=True)
class DiffHunk:
    """A contiguous block of changes within a file."""

    header: str
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: tuple[DiffLine, ...] = ()


@dataclass(frozen=True)
class FileDiff:
    """Represents all changes to a single file."""

    file_path: str
    old_path: str | None = None
    is_new: bool = False
    is_deleted: bool = False
    is_renamed: bool = False
    is_binary: bool = False
    hunks: tuple[DiffHunk, ...] = ()
    additions: int = 0
    deletions: int = 0
    language: str | None = None

    @property
    def changed_lines(self) -> int:
        return self.additions + self.deletions

    def get_added_lines(self) -> list[DiffLine]:
        """Return only added lines across all hunks."""
        result: list[DiffLine] = []
        for hunk in self.hunks:
            result.extend(line for line in hunk.lines if line.is_addition)
        return result


def _detect_language(file_path: str) -> str | None:
    """Guess programming language from file extension."""
    ext_map: dict[str, str] = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".java": "java",
        ".go": "go",
        ".rs": "rust",
        ".rb": "ruby",
        ".cpp": "cpp",
        ".c": "c",
        ".cs": "csharp",
        ".php": "php",
        ".swift": "swift",
        ".kt": "kotlin",
        ".scala": "scala",
        ".sh": "shell",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".json": "json",
        ".toml": "toml",
        ".md": "markdown",
        ".sql": "sql",
        ".html": "html",
        ".css": "css",
        ".scss": "scss",
    }
    for ext, lang in ext_map.items():
        if file_path.endswith(ext):
            return lang
    return None


def _parse_hunk_header(header: str) -> tuple[int, int, int, int]:
    """Parse '@@ -old_start,old_count +new_start,new_count @@' header."""
    parts = header.split("@@")
    if len(parts) < 2:
        return 0, 0, 0, 0
    range_info = parts[1].strip()
    old_part, new_part = range_info.split(" ")

    def parse_range(s: str) -> tuple[int, int]:
        s = s.lstrip("+-")
        if "," in s:
            start_str, count_str = s.split(",")
            return int(start_str), int(count_str)
        return int(s), 1

    old_start, old_count = parse_range(old_part)
    new_start, new_count = parse_range(new_part)
    return old_start, old_count, new_start, new_count


def parse_unified_diff(diff_text: str) -> list[FileDiff]:
    """Parse a unified diff string into a list of FileDiff objects.

    Handles standard `git diff` / GitHub PR diff format.
    """
    files: list[FileDiff] = []
    current_file: str | None = None
    old_path: str | None = None
    hunks: list[DiffHunk] = []
    is_new = False
    is_deleted = False
    is_renamed = False
    is_binary = False
    additions = 0
    deletions = 0

    current_hunk_lines: list[DiffLine] = []
    current_hunk_header: str | None = None
    h_old_start = h_old_count = h_new_start = h_new_count = 0
    old_lineno = 0
    new_lineno = 0

    def _flush_hunk() -> None:
        nonlocal current_hunk_header, current_hunk_lines
        if current_hunk_header is not None:
            hunks.append(
                DiffHunk(
                    header=current_hunk_header,
                    old_start=h_old_start,
                    old_count=h_old_count,
                    new_start=h_new_start,
                    new_count=h_new_count,
                    lines=tuple(current_hunk_lines),
                )
            )
        current_hunk_header = None
        current_hunk_lines = []

    def _flush_file() -> None:
        nonlocal hunks, is_new, is_deleted, is_renamed, is_binary, additions, deletions
        _flush_hunk()
        if current_file is not None:
            files.append(
                FileDiff(
                    file_path=current_file,
                    old_path=old_path,
                    is_new=is_new,
                    is_deleted=is_deleted,
                    is_renamed=is_renamed,
                    is_binary=is_binary,
                    hunks=tuple(hunks),
                    additions=additions,
                    deletions=deletions,
                    language=_detect_language(current_file),
                )
            )
        hunks = []
        is_new = False
        is_deleted = False
        is_renamed = False
        is_binary = False
        additions = 0
        deletions = 0

    for raw_line in diff_text.splitlines():
        # New file header
        if raw_line.startswith("diff --git"):
            _flush_file()
            parts = raw_line.split(" b/", 1)
            current_file = parts[1] if len(parts) > 1 else None
            old_path = None
            continue

        if raw_line.startswith("--- a/"):
            old_path = raw_line[6:]
            continue
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:]
            continue
        if raw_line.startswith("new file"):
            is_new = True
            continue
        if raw_line.startswith("deleted file"):
            is_deleted = True
            continue
        if raw_line.startswith("rename from"):
            is_renamed = True
            old_path = raw_line.split("rename from ", 1)[1] if " " in raw_line else old_path
            continue
        if raw_line.startswith("rename to"):
            is_renamed = True
            continue
        if raw_line.startswith("Binary files"):
            is_binary = True
            continue

        # Hunk header
        if raw_line.startswith("@@"):
            _flush_hunk()
            current_hunk_header = raw_line
            h_old_start, h_old_count, h_new_start, h_new_count = _parse_hunk_header(raw_line)
            old_lineno = h_old_start
            new_lineno = h_new_start
            continue

        if current_hunk_header is None:
            continue

        if raw_line.startswith("+"):
            current_hunk_lines.append(
                DiffLine(
                    content=raw_line[1:],
                    old_lineno=None,
                    new_lineno=new_lineno,
                    is_addition=True,
                )
            )
            additions += 1
            new_lineno += 1
        elif raw_line.startswith("-"):
            current_hunk_lines.append(
                DiffLine(
                    content=raw_line[1:],
                    old_lineno=old_lineno,
                    new_lineno=None,
                    is_deletion=True,
                )
            )
            deletions += 1
            old_lineno += 1
        else:
            # Context line (may start with a space)
            content = raw_line[1:] if raw_line.startswith(" ") else raw_line
            current_hunk_lines.append(
                DiffLine(
                    content=content,
                    old_lineno=old_lineno,
                    new_lineno=new_lineno,
                    is_context=True,
                )
            )
            old_lineno += 1
            new_lineno += 1

    _flush_file()
    return files


def format_diff_for_llm(file_diffs: list[FileDiff], max_chars: int = 50_000) -> str:
    """Format parsed diffs into a concise text representation for LLM consumption.

    Truncates at ``max_chars`` to stay within token budgets.
    """
    parts: list[str] = []
    total = 0

    for fd in file_diffs:
        if fd.is_binary:
            continue

        header = f"\n### File: {fd.file_path}"
        if fd.language:
            header += f" ({fd.language})"
        header += f" | +{fd.additions} -{fd.deletions}\n"
        parts.append(header)
        total += len(header)

        for hunk in fd.hunks:
            for line in hunk.lines:
                if line.is_addition:
                    prefix = "+"
                elif line.is_deletion:
                    prefix = "-"
                else:
                    prefix = " "
                entry = f"{prefix}{line.content}\n"
                total += len(entry)
                if total > max_chars:
                    parts.append("\n... (diff truncated due to size) ...\n")
                    return "".join(parts)
                parts.append(entry)

    return "".join(parts)
