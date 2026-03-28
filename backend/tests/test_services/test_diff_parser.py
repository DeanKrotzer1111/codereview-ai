"""Tests for the diff parser service."""

from __future__ import annotations

import pytest

from app.services.diff_parser import (
    FileDiff,
    format_diff_for_llm,
    parse_unified_diff,
)

SAMPLE_DIFF = """\
diff --git a/src/main.py b/src/main.py
--- a/src/main.py
+++ b/src/main.py
@@ -1,5 +1,6 @@
 import os
 import sys
+import json

 def main():
-    print("hello")
+    print("hello, world")
diff --git a/src/utils.py b/src/utils.py
new file mode 100644
--- /dev/null
+++ b/src/utils.py
@@ -0,0 +1,3 @@
+def helper():
+    return True
+
"""


def test_parse_unified_diff_file_count() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    assert len(files) == 2


def test_parse_unified_diff_file_paths() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    assert files[0].file_path == "src/main.py"
    assert files[1].file_path == "src/utils.py"


def test_parse_unified_diff_new_file() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    assert files[0].is_new is False
    assert files[1].is_new is True


def test_parse_unified_diff_additions_deletions() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    # main.py: +2 additions (import json, print hello world), -1 deletion (print hello)
    assert files[0].additions == 2
    assert files[0].deletions == 1
    # utils.py: 3 additions
    assert files[1].additions == 3
    assert files[1].deletions == 0


def test_parse_unified_diff_language_detection() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    assert files[0].language == "python"
    assert files[1].language == "python"


def test_parse_unified_diff_hunks() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    assert len(files[0].hunks) == 1
    assert files[0].hunks[0].new_start == 1


def test_get_added_lines() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    added = files[0].get_added_lines()
    assert len(added) == 2
    assert any("json" in line.content for line in added)


def test_changed_lines_property() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    assert files[0].changed_lines == 3  # 2 additions + 1 deletion


def test_format_diff_for_llm() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    formatted = format_diff_for_llm(files)
    assert "src/main.py" in formatted
    assert "src/utils.py" in formatted
    assert "+import json" in formatted


def test_format_diff_for_llm_truncation() -> None:
    files = parse_unified_diff(SAMPLE_DIFF)
    formatted = format_diff_for_llm(files, max_chars=50)
    assert "truncated" in formatted


def test_parse_empty_diff() -> None:
    files = parse_unified_diff("")
    assert files == []


def test_parse_binary_diff() -> None:
    binary_diff = """\
diff --git a/image.png b/image.png
Binary files /dev/null and b/image.png differ
"""
    files = parse_unified_diff(binary_diff)
    assert len(files) == 1
    assert files[0].is_binary is True


def test_parse_renamed_file() -> None:
    rename_diff = """\
diff --git a/old_name.py b/new_name.py
rename from old_name.py
rename to new_name.py
"""
    files = parse_unified_diff(rename_diff)
    assert len(files) == 1
    assert files[0].is_renamed is True


def test_parse_deleted_file() -> None:
    del_diff = """\
diff --git a/removed.py b/removed.py
deleted file mode 100644
--- a/removed.py
+++ /dev/null
@@ -1,2 +0,0 @@
-def old():
-    pass
"""
    files = parse_unified_diff(del_diff)
    assert len(files) == 1
    assert files[0].is_deleted is True
    assert files[0].deletions == 2
