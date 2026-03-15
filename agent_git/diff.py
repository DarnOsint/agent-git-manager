"""Diff analysis utilities for Git repositories."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class HunkInfo(BaseModel):
    """Represents a single hunk in a diff."""

    file: str = Field(description="File path")
    old_start: int = Field(description="Starting line in the old file")
    old_count: int = Field(description="Number of lines in the old file")
    new_start: int = Field(description="Starting line in the new file")
    new_count: int = Field(description="Number of lines in the new file")
    content: str = Field(description="Raw hunk content")


class DiffStats(BaseModel):
    """Aggregate statistics for a diff."""

    files_changed: int = Field(default=0)
    insertions: int = Field(default=0)
    deletions: int = Field(default=0)
    files: list[str] = Field(default_factory=list)


class ChangeSummary(BaseModel):
    """Human-readable summary of changes."""

    total_files: int = Field(default=0)
    total_insertions: int = Field(default=0)
    total_deletions: int = Field(default=0)
    description: str = Field(default="")


class DiffAnalyzer:
    """Analyzes diffs in a Git repository.

    Provides diff retrieval, hunk parsing, change summarization,
    and statistics gathering.
    """

    def __init__(self, repo_path: str | Path) -> None:
        self.repo_path = Path(repo_path).resolve()

    def _run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
            check=check,
        )

    def get_diff(
        self,
        ref_a: Optional[str] = None,
        ref_b: Optional[str] = None,
        staged: bool = False,
        path: Optional[str] = None,
    ) -> str:
        """Get the diff output.

        Args:
            ref_a: First reference (commit, branch, tag).
            ref_b: Second reference to compare against.
            staged: If True, show staged changes.
            path: Limit diff to a specific file path.

        Returns:
            Raw diff output as a string.
        """
        cmd = ["diff"]
        if staged:
            cmd.append("--cached")
        if ref_a:
            cmd.append(ref_a)
        if ref_b:
            cmd.append(ref_b)
        if path:
            cmd.extend(["--", path])
        result = self._run(*cmd)
        return result.stdout

    def parse_hunks(self, diff_text: Optional[str] = None) -> list[HunkInfo]:
        """Parse diff text into individual hunks.

        Args:
            diff_text: Raw diff text. If None, uses unstaged changes.

        Returns:
            A list of HunkInfo objects.
        """
        if diff_text is None:
            diff_text = self.get_diff()

        hunks: list[HunkInfo] = []
        current_file = "unknown"
        hunk_pattern = re.compile(r"^@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@(.*)$")

        lines = diff_text.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith("diff --git"):
                parts = line.split(" b/")
                if len(parts) >= 2:
                    current_file = parts[-1]
            elif (match := hunk_pattern.match(line)):
                old_start = int(match.group(1))
                old_count = int(match.group(2)) if match.group(2) else 1
                new_start = int(match.group(3))
                new_count = int(match.group(4)) if match.group(4) else 1

                # Collect hunk content
                content_lines = [line]
                i += 1
                while i < len(lines) and not lines[i].startswith(("diff --git", "@@")):
                    content_lines.append(lines[i])
                    i += 1
                hunks.append(
                    HunkInfo(
                        file=current_file,
                        old_start=old_start,
                        old_count=old_count,
                        new_start=new_start,
                        new_count=new_count,
                        content="\n".join(content_lines),
                    )
                )
                continue
            i += 1

        return hunks

    def summarize_changes(
        self,
        ref_a: Optional[str] = None,
        ref_b: Optional[str] = None,
    ) -> ChangeSummary:
        """Produce a human-readable summary of changes.

        Args:
            ref_a: First reference.
            ref_b: Second reference.

        Returns:
            A ChangeSummary object.
        """
        stats = self.get_stats(ref_a, ref_b)
        parts: list[str] = []
        if stats.insertions:
            parts.append(f"{stats.insertions} insertion(s)")
        if stats.deletions:
            parts.append(f"{stats.deletions} deletion(s)")
        description = (
            f"{stats.files_changed} file(s) changed"
            + (f" with {', '.join(parts)}" if parts else "")
        )
        return ChangeSummary(
            total_files=stats.files_changed,
            total_insertions=stats.insertions,
            total_deletions=stats.deletions,
            description=description,
        )

    def get_stats(
        self,
        ref_a: Optional[str] = None,
        ref_b: Optional[str] = None,
    ) -> DiffStats:
        """Get aggregate diff statistics.

        Args:
            ref_a: First reference.
            ref_b: Second reference.

        Returns:
            A DiffStats object with counts and file list.
        """
        cmd = ["diff", "--stat"]
        if ref_a:
            cmd.append(ref_a)
        if ref_b:
            cmd.append(ref_b)
        result = self._run(*cmd)

        files: list[str] = []
        insertions = 0
        deletions = 0

        for line in result.stdout.strip().splitlines():
            if "|" in line:
                filename = line.split("|")[0].strip()
                files.append(filename)
            elif "changed" in line:
                ins_match = re.search(r"(\d+) insertion", line)
                del_match = re.search(r"(\d+) deletion", line)
                if ins_match:
                    insertions = int(ins_match.group(1))
                if del_match:
                    deletions = int(del_match.group(1))

        return DiffStats(
            files_changed=len(files),
            insertions=insertions,
            deletions=deletions,
            files=files,
        )
