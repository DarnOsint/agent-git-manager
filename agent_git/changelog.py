"""Changelog generation from Git commit history."""

from __future__ import annotations

import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class CommitEntry(BaseModel):
    """A single commit entry for the changelog."""

    hash: str = Field(description="Short commit hash")
    message: str = Field(description="Commit message")
    author: str = Field(description="Commit author")
    date: str = Field(description="Commit date")
    category: str = Field(default="other", description="Categorized type")


class Changelog(BaseModel):
    """A structured changelog."""

    title: str = Field(default="Changelog")
    entries: list[CommitEntry] = Field(default_factory=list)
    categories: dict[str, list[CommitEntry]] = Field(default_factory=dict)


class ChangelogGenerator:
    """Generates changelogs from Git commit history.

    Supports generating full changelogs, filtering by commit range,
    categorizing commits by type, and rendering to Markdown.
    """

    CATEGORY_PATTERNS: dict[str, list[str]] = {
        "feat": ["feat", "feature", "add", "new"],
        "fix": ["fix", "bug", "patch", "hotfix"],
        "docs": ["doc", "docs", "readme", "documentation"],
        "refactor": ["refactor", "restructure", "reorganize", "clean"],
        "test": ["test", "tests", "testing", "spec"],
        "chore": ["chore", "ci", "build", "deps", "dependency"],
        "style": ["style", "format", "lint"],
        "perf": ["perf", "performance", "optimize", "speed"],
    }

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

    def generate(
        self,
        since: Optional[str] = None,
        until: Optional[str] = None,
        limit: int = 100,
    ) -> Changelog:
        """Generate a full changelog from the repository.

        Args:
            since: Start reference (tag, commit, date).
            until: End reference.
            limit: Maximum number of commits to include.

        Returns:
            A Changelog object with categorized entries.
        """
        commits = self.from_commits(since=since, until=until, limit=limit)
        categorized = self.categorize(commits)
        return Changelog(
            title="Changelog",
            entries=commits,
            categories=categorized,
        )

    def from_commits(
        self,
        since: Optional[str] = None,
        until: Optional[str] = None,
        limit: int = 100,
    ) -> list[CommitEntry]:
        """Retrieve commit entries from the Git log.

        Args:
            since: Start reference.
            until: End reference.
            limit: Maximum number of commits.

        Returns:
            A list of CommitEntry objects.
        """
        cmd = ["log", f"-{limit}", "--pretty=format:%h|%s|%an|%ai"]
        if since and until:
            cmd.append(f"{since}..{until}")
        elif since:
            cmd.append(f"{since}..HEAD")

        result = self._run(*cmd, check=False)
        entries: list[CommitEntry] = []

        for line in result.stdout.strip().splitlines():
            if not line:
                continue
            parts = line.split("|", 3)
            if len(parts) < 4:
                continue
            hash_str, message, author, date = parts
            category = self._detect_category(message)
            entries.append(
                CommitEntry(
                    hash=hash_str,
                    message=message,
                    author=author,
                    date=date,
                    category=category,
                )
            )
        return entries

    def categorize(self, entries: list[CommitEntry]) -> dict[str, list[CommitEntry]]:
        """Categorize commit entries by their type.

        Args:
            entries: List of CommitEntry objects.

        Returns:
            A dict mapping category names to lists of entries.
        """
        categories: dict[str, list[CommitEntry]] = {}
        for entry in entries:
            cat = entry.category
            categories.setdefault(cat, []).append(entry)
        return categories

    def to_markdown(
        self,
        changelog: Optional[Changelog] = None,
    ) -> str:
        """Render a changelog to Markdown.

        Args:
            changelog: A Changelog object. If None, generates one first.

        Returns:
            Markdown-formatted changelog string.
        """
        if changelog is None:
            changelog = self.generate()

        lines: list[str] = [f"# {changelog.title}", ""]

        category_labels = {
            "feat": "Features",
            "fix": "Bug Fixes",
            "docs": "Documentation",
            "refactor": "Refactoring",
            "test": "Tests",
            "chore": "Chores",
            "style": "Style",
            "perf": "Performance",
            "other": "Other",
        }

        for cat, entries in changelog.categories.items():
            label = category_labels.get(cat, cat.title())
            lines.append(f"## {label}")
            lines.append("")
            for entry in entries:
                lines.append(f"- {entry.message} (`{entry.hash}`)")
            lines.append("")

        return "\n".join(lines)

    def _detect_category(self, message: str) -> str:
        """Detect the category of a commit message."""
        lower = message.lower()
        # Check for conventional commit prefix like "feat:", "fix(scope):"
        prefix_match = re.match(r"^(\w+)[\(:]", lower)
        if prefix_match:
            prefix = prefix_match.group(1)
            for cat, keywords in self.CATEGORY_PATTERNS.items():
                if prefix in keywords:
                    return cat

        # Fallback: keyword matching
        for cat, keywords in self.CATEGORY_PATTERNS.items():
            for kw in keywords:
                if kw in lower:
                    return cat
        return "other"
